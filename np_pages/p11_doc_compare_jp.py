"""11番 文書の新旧比較（/doc-compare-jp/）。

比較・抽出・docx読み取りは自前実装（np_data/p11/core.js、Worker実行）。
PDF読み取りのみ pdf.js 6.5.438（Apache-2.0、No.2と同版）を自サイトから配信。
仕様書の mammoth / jsdiff は使わず縮小した旨を画面に明記。
"""
import json
import pathlib
import re

DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p11"
SLUG = "doc-compare-jp"
NAME = "文書の新旧比較（金額・日付・数量の変更を抜き出す）"
TITLE = "文書の新旧比較｜Word・PDFの金額・日付・数量の変更を一覧 | くらしデータラボ"
DESC = ("Word・PDF・貼り付けた文章の旧版と新版を比べ、変わった箇所を並べて表示します。"
        "金額・日付・数量の変更は別の一覧に抜き出します。ファイルは端末の外へ送りません。")
HUB = "work-office"
BASE = "https://kurashidatalab.com"
PDFJS_VER = "6.5.438"

CSS = r"""
.t-note{background:#fff4e5;border:1px solid #f3a847;border-radius:8px;padding:.7rem .9rem;margin:.8rem 0}
.t-err{color:#a12622;font-weight:700;min-height:1.4em}
.t-cols{display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin:1rem 0}
.t-cols textarea{width:100%;box-sizing:border-box}
.t-btns{display:flex;flex-wrap:wrap;gap:.6rem;margin:.8rem 0}
.t-btns button{min-height:44px}
.t-diff{display:grid;grid-template-columns:1fr 1fr;gap:1rem}
.t-col{border:1px solid var(--line);border-radius:8px;padding:.8rem;max-height:70vh;overflow:auto;overflow-wrap:anywhere}
.t-col del{background:#fdecea;color:#a12622}
.t-col ins{background:#e7f5ec;color:#0a5c2e;text-decoration:underline}
.t-add{background:#e7f5ec}
.t-del{background:#fdecea;text-decoration:line-through}
@media(max-width:640px){.t-cols,.t-diff{grid-template-columns:1fr}}
@media print{
 body.print-list header.site,body.print-list footer.site,body.print-list .kdl-pop,
 body.print-list article>*:not(#r){display:none!important}
 body.print-list #r>*:not(#entityList){display:none!important}
}
"""

FAQ = [
    ("契約書の新旧比較で、何を見ればよいですか。",
     "金額・期間・日付・解約条件・数量の順に確認するのが目安です。このページは数字・日付・数量の違いを別の一覧にしますが、"
     "条文の意味の変化（義務の範囲や例外条件など）は読み手が判断する必要があります。"
     "一覧に無い変更も全文の違いに出るため、両方を見てください。"),
    ("ファイルは外部に送られますか。",
     "このページのプログラムは、選んだファイルや貼り付けた文章を端末の外へ送りません。比較はブラウザの中（Web Worker）で行います。"
     "確かめる場合は、ブラウザの開発者ツールの通信一覧を開いたまま比較し、文書の内容を含む通信が無いことをご確認ください。"
     "なお、PDFの文字コード表が必要な場合だけ、配布元から固定した版のデータを読み込むことがあります（文書の内容を送る通信ではありません）。"),
    ("PDFの比較が崩れるのはなぜですか。",
     "PDFは文字を画面の位置で持っているため、段組みや表では読む順番が崩れることがあります。"
     "Word版があれば、Wordで比べるほうが正確です。スキャン画像のPDFは文字を取り出せないため対象外です。"
     "縦書きのPDFも順序が崩れる場合があります。"),
    ("「表記のみ違う」とは何ですか。",
     "値は同じで書き方だけが違う場合です。たとえば「百二十万円」と「1,200,000円」、「1.5万円」と「15,000円」は同じ値として扱い、"
     "変更件数には数えません。一覧には灰色の区別として残すので、表記の統一が必要な場合は確認してください。"),
    ("Wordの表や画像の中の文字は比べられますか。",
     "Wordの表は行ごとに比べられます（セルは「 | 」でつないで表示します）。"
     "画像の中の文字、Excelファイル、ヘッダー・フッター・テキストボックス・コメントは対象外です。"
     "変更履歴（追跡された変更）が付いた文書は、変更を承諾してから保存した版を使ってください。"),
]

LINKS = [
    ("sheet-diff", "表の差分", "2つの表の違いを確認"),
    ("contract-key-points", "契約書の要点抜き出し", "契約書の要点を整理"),
    ("pdf-table-to-sheet", "PDFの表をシートへ", "コピーした文字を列に分ける"),
    ("hyoki-yure-check", "表記ゆれ検出", "表記の揺れを見つける"),
    ("image-diff", "画像の差分", "2枚の画像の違いを確認"),
    ("pdf-merge-split", "PDFの結合・分割", "ページ範囲を指定してPDFを扱う"),
    ("mitsumori-pdf", "見積書作成", "税率別の消費税を計算してPDF保存"),
    ("text-tools", "文字ツール集", "文字数・変換などの小道具"),
]


def register(ctx):
    esc = ctx["esc"]

    def build(site):
        faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
        links = "".join(f'<li><a href="/{s}/"><strong>{esc(n)}</strong><span>{esc(d)}</span></a></li>'
                        for s, n, d in LINKS)
        body = f"""<h1>{esc(NAME)}</h1>
<p>契約書・見積書・規程・募集要項の旧版と新版が届き、変わった所だけを確かめたいときのためのページです。Word（.docx）・PDF・貼り付けた文章を比べ、変わった箇所を並べて表示し、金額・日付・数量の変更は別の一覧に抜き出します。社外秘の文書でも使えるよう、ファイルや文章はこのページのプログラムが端末の外へ送ることはありません。</p>
<style>{CSS}</style>
<div class="t-note">見落としを減らすための補助です。法的な判断はしません。重要な文書は、原本どうしでの目視確認もあわせて行ってください。</div>
<div class="t-note"><strong>縮小の明記:</strong> Wordの読み取りと比較処理は自前実装です。ヘッダー・フッター・テキストボックス・コメント・画像内の文字は取り出せません。PDFの読み取りにはpdf.js（版{PDFJS_VER}、Apache-2.0）を自サイトから配信して使います。</div>
<div class="t-cols">
<section>
<h2>旧版（前の版）</h2>
<p><label for="oldFile">旧版のファイル（Word .docx / PDF / テキスト、20MBまで）</label><br>
<input type="file" id="oldFile" accept=".docx,.pdf,.txt"></p>
<p id="oldInfo" aria-live="polite"></p>
<p><label for="oldText">または文章を貼り付け（30万字まで）</label><br>
<textarea id="oldText" rows="8"></textarea></p>
</section>
<section>
<h2>新版（後の版）</h2>
<p><label for="newFile">新版のファイル（Word .docx / PDF / テキスト、20MBまで）</label><br>
<input type="file" id="newFile" accept=".docx,.pdf,.txt"></p>
<p id="newInfo" aria-live="polite"></p>
<p><label for="newText">または文章を貼り付け（30万字まで）</label><br>
<textarea id="newText" rows="8"></textarea></p>
</section>
</div>
<p>ファイルと貼り付けの両方がある場合は、ファイルを使います。</p>
<div class="t-btns">
<label><input type="checkbox" id="optSpace" checked> 空白・改行の違いを無視する</label>
<label><input type="checkbox" id="optWidth" checked> 全角・半角、英字の大小の違いを無視する</label>
<label><input type="checkbox" id="optPageNo" checked> PDFのページ番号だけの行を無視する</label>
</div>
<div class="t-btns">
<button type="button" id="run">比較する</button>
<button type="button" id="sample">例を入れる</button>
<button type="button" id="clear">入力を消す</button>
</div>
<p id="progWrap" hidden><progress id="prog"></progress> <span id="progText" aria-live="polite"></span>
<button type="button" id="cancel">中止</button></p>
<p class="t-err" id="err" role="alert"></p>
<div id="r" aria-live="polite"></div>
<noscript><p>この比較にはJavaScriptが必要です。</p></noscript>
<h2>使い方</h2>
<p>旧版と新版に、それぞれファイルを選ぶか文章を貼り付け、「比較する」を押します。結果は、追加・削除・変更の件数、金額・日付・数量の変更一覧、全文の違い（左が旧版、右が新版。削除は赤と取り消し線、追加は緑と下線）の順に出ます。変更一覧はCSVで保存したり、一覧だけを印刷したりできます。オプションでは、空白・改行の違い、全角・半角と英字の大小の違い、PDFのページ番号だけの行を無視するかどうかを選べます。</p>
<h2>式と前提（読み取りと比較の規則）</h2>
<p>比較の前に、文章を整えます。全角・半角の統一（NFKC）と英字の小文字化、連続する空白の整理を行い、PDFではページ番号だけの行を除き、折り返しによる途中の改行をつなぎます。次に段落どうしを比べ、似ている段落は対応づけて語の単位で違いを出し、対応づかない段落は追加・削除として扱います。</p>
<p>数値の読み取り規則は次のとおりです。金額は「100,000円」「120万円」「1.5万円」「百二十万円」「¥1,000」の形を読み取り、万円・千円などの倍率と漢数字を数に直します。日付は西暦・和暦（令和6年4月1日、R6.4.1など）・漢数字（2024年を漢数字で書いた形）・年なしの月日を読み取り、差は日数で出します。割合は「10%」「3割」を読み取り、差はポイントで出します。数量は「30日」「5mm」「3か月」のように数と単位の組を読み取ります。条番号（第3条など）は数量に数えません。電話番号・型番のような数字は拾わないため、一覧に出ない数字の変更は全文の違いで確認してください。差の率は「（新−旧）÷旧×100」を小数1位に丸めた値です。</p>
<p>上限は、ファイル20MB、PDF100ページ、文字は旧・新それぞれ30万字です。比較はWeb Workerで行い、20秒で終わらない場合は中止して、章ごとに分ける案内を出します。テキストファイルはUTF-8のみ対応です（Shift_JISは未対応）。</p>
<h2>具体例</h2>
<h3>例1　契約書の報酬と開始日</h3>
<p>旧版「報酬は月額100,000円とし、令和6年4月1日から支払う。解約は30日前までに申し出る。」と新版「報酬は月額120,000円とし、令和7年4月1日から支払う。解約は60日前までに申し出る。」を比べると、一覧には金額+20,000円（+20.0%）、日付+365日、期間+30日（+100.0%）の3件が出ます。「例を入れる」ボタンで試せます。</p>
<h3>例2　表記だけが違う金額</h3>
<p>旧版「代金は百二十万円とする。」と新版「代金は1,200,000円とする。」は、値が同じため「表記のみ違う」として一覧に出ますが、変更件数には数えません。見積書で数量だけが変わった場合は、期間・数量の変更として差と率が出ます。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>PDFの読み取りにはpdf.js（Mozilla、Apache-2.0、版{PDFJS_VER}）を使い、自サイトから配信しています。ライセンス文は<a href="vendor/pdfjs-{PDFJS_VER}/LICENSE.txt">vendor/pdfjs-{PDFJS_VER}/LICENSE.txt</a>に同梱しています。Wordの読み取り・比較・数値抽出は自前実装で、和暦の換算は元号の開始年（令和は2018+年、平成は1988+年、昭和は1925+年）から計算しています。確認日は2026-12-24です。</p>
<h2>注意書き</h2>
<p>このページは法的な判断をしません。PDFは文字の抽出順が崩れる場合があり、数値の抽出にも拾う範囲の限界があります。重要な文書は原本どうしで目視確認してください。ファイルや文章はこのページのプログラムが端末の外へ送ることはありませんが、PDFの文字コード表が必要な場合だけ配布元から固定した版のデータを読み込むことがあります。</p>
<h2>あわせて使うツール</h2>
<ul class="cards">{links}</ul>
<script src="core.js"></script>
<script src="app.js"></script>"""
        webapp = {"@type": "WebApplication", "name": NAME, "url": f"{BASE}/{SLUG}/",
                  "applicationCategory": "BusinessApplication", "operatingSystem": "Web browser",
                  "inLanguage": "ja", "description": DESC,
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        h = ctx["page"](site, NAME, DESC, body, "", jsonld=webapp, hub=HUB, full_title=TITLE)
        faq_ld = {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in FAQ]}

        def add_faq(m):
            d = json.loads(m.group(1))
            d["@graph"].append(faq_ld)
            return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>"

        h = re.sub(r'<script type="application/ld\+json">(.*?)</script>', add_faq, h, count=1, flags=re.S)
        v = DATA / "vendor"
        return {"index.html": h,
                "core.js": (DATA / "core.js").read_text(encoding="utf-8"),
                "app.js": (DATA / "app.js").read_text(encoding="utf-8"),
                "worker.js": (DATA / "worker.js").read_text(encoding="utf-8"),
                f"vendor/pdfjs-{PDFJS_VER}/pdf.min.js": (v / "pdf.min.js").read_text(encoding="utf-8"),
                f"vendor/pdfjs-{PDFJS_VER}/pdf.worker.min.js": (v / "pdf.worker.min.js").read_text(encoding="utf-8"),
                f"vendor/pdfjs-{PDFJS_VER}/LICENSE.txt": (v / "LICENSE-pdfjs.txt").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": f"pdf.js {PDFJS_VER}（Mozilla・Apache-2.0）によるPDF読み取り、比較と数値抽出は自前実装（確認日 2026-12-24）",
            "licence": "ライブラリのライセンス文は同梱・文書は端末内で処理",
            "note": "法的な判断はしません。重要な文書は原本で目視確認してください。"}
    return [site], {SLUG: (NAME, DESC)}
