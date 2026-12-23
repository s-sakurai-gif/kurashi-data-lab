"""No.5 ChatGPTの回答をWord・Excelにする（/ai-answer-to-docx/）。

Markdown解析とDOCX/XLSX生成は自前実装（np_data/p05/core.js）。
仕様書の marked / docx / exceljs は使わず、縮小点（数式・脚注・画像の取り込みなし等）を画面に明記。
"""
import json
import pathlib
import re

DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p05"
SLUG = "ai-answer-to-docx"
NAME = "ChatGPTの回答をWord・Excelにする"
TITLE = "ChatGPTの回答をWord・Excel・PDFにする｜記号を消して書式つきで保存 | くらしデータラボ"
DESC = ("ChatGPTなどAIの回答（Markdown）を貼ると、見出し・箇条書き・表の書式を保ったまま"
        "Word（.docx）・Excel（.xlsx）・PDFにできます。「**」「##」が残りません。変換は端末内で完結します。")
HUB = "ai"
BASE = "https://kurashidatalab.com"

CSS = r"""
.t-note{background:#fff4e5;border:1px solid #f3a847;border-radius:8px;padding:.7rem .9rem;margin:.8rem 0}
.t-err{color:#a12622;font-weight:700;min-height:1.4em}
#a-in{width:100%;box-sizing:border-box}
.t-row{display:flex;flex-wrap:wrap;gap:.6rem;align-items:center;margin:.6rem 0}
.t-row button{min-height:44px}
#a-prev{border:1px solid var(--line);border-radius:8px;padding:1rem;margin:.8rem 0;overflow-wrap:anywhere}
#a-prev pre{background:#f2f2f2;padding:.7rem;overflow-x:auto}
#a-prev blockquote{border-left:4px solid #999;margin-left:0;padding-left:1rem;color:#595959}
@media print{
 header.site,footer.site,.kdl-pop,article>*:not(#a-prev-wrap){display:none!important}
 #a-prev{border:none;padding:0}
}
"""

FAQ = [
    ("「**」や「##」はなぜ出るのですか。消えますか。",
     "AIの回答はMarkdownという記法で書かれることが多く、「##」は見出し、「**」は太字を表す記号です。"
     "そのままWordに貼ると記号が残りますが、このページで変換すると見出しや太字の書式になり、記号は文書に残りません。"),
    ("表が崩れる・表が見つからない場合はどうすればよいですか。",
     "Markdownの表には、見出し行の下に「|---|---|」のような区切り行が必要です。区切り行が無い表は段落として扱われ、"
     "Excelボタンも使えません。AIに「Markdownの表で出してください」と頼み直すと、区切り行つきで返ることが多いです。"),
    ("Wordで見出しが使えますか（ナビゲーションに出ますか）。",
     "見出しはWordの見出しスタイル（見出し1〜6）で出すため、ナビゲーションウィンドウや目次の自動作成に使えます。"
     "先頭の見出しをタイトルにする設定をONにすると、最初の「#」見出しは中央寄せのタイトルスタイルになります。"),
    ("数字がExcelで文字になる・勝手に数字になるのを避けるにはどうしますか。",
     "設定の「数字を数値のセルにする」で切り替えます。ONのときは「1,234」は数値1234、「12.5%」は0.125（表示12.5%）になります。"
     "「007」のように先頭が0のもの、日付・電話番号・郵便番号のような表記は、文字列のままにします。"
     "「=1+1」のように等号で始まる文字も、数式にはならず文字列として入ります。"),
    ("入力した文章は送信されますか。",
     "このページのプログラムは、入力した文章を端末の外へ送りません。変換はブラウザの中で行い、下書きの保存もしていません。"
     "確かめる場合は、機内モードにするか、ブラウザの開発者ツールの通信一覧を開いたまま変換し、"
     "文章を含む通信が無いことをご確認ください。"),
]

LINKS = [
    ("markdown-table-convert", "Markdown表変換", "Markdownの表をCSV・TSVなどに変換"),
    ("ai-text-cleaner", "AI出力テキスト整形", "AIの回答の記号や空白を整える"),
    ("citation-check", "AI回答の出典点検", "出典と数字の確認を助ける"),
    ("ai-output-json", "AI出力JSON整形", "AIが出力したJSONを整形・検査"),
    ("gijiroku-seikei", "議事録整形", "議事録の体裁を整える"),
    ("meeting-prompt", "議事録指示文生成", "議事録作成の指示文を作る"),
    ("pdf-merge-split", "PDFの結合・分割", "ページ範囲を指定してPDFを扱う"),
    ("text-tools", "文字ツール集", "文字数・変換などの小道具"),
]


def register(ctx):
    esc = ctx["esc"]

    def build(site):
        faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
        links = "".join(f'<li><a href="/{s}/"><strong>{esc(n)}</strong><span>{esc(d)}</span></a></li>'
                        for s, n, d in LINKS)
        body = f"""<h1>{esc(NAME)}</h1>
<p>AIの回答を会議資料・報告書・表計算に使いたいときに、コピーすると「**」「##」や「|---|」が残って困る場面のための変換ページです。回答を貼ると、見出し・箇条書き・表の書式を保ったままWord（.docx）・Excel（.xlsx）・PDF（印刷）にできます。変換はこのページのプログラムが端末の中で行い、入力した文章を外部へ送ったり保存したりしません。</p>
<style>{CSS}</style>
<div class="t-note"><strong>縮小の明記:</strong> 変換は外部ライブラリを使わない自前実装です。数式・脚注・HTMLの解釈はせず文字として出し、画像は取り込まず「[画像: 代替テキスト]」と表示します。大きな入力のWeb Worker処理も初版では行いません（上限は20万字）。</div>
<p><label for="a-in">AIの回答（Markdown）を貼り付けてください</label></p>
<textarea id="a-in" rows="14" maxlength="200000" placeholder="ここにAIの回答を貼り付けてください"></textarea>
<p><span id="a-count">0 / 200,000字</span></p>
<div class="t-row">
<button type="button" id="a-sample">サンプルを入れる</button>
<button type="button" id="a-clear">クリア</button>
<label for="a-file">ファイルから読み込む（.md / .txt、1MBまで）</label>
<input type="file" id="a-file" accept=".md,.markdown,.txt,text/markdown,text/plain">
</div>
<details open>
<summary>変換の設定</summary>
<div class="t-row">
<label for="a-font">文書のフォント</label>
<select id="a-font"><option value="Yu Gothic" selected>游ゴシック</option><option value="Meiryo">メイリオ</option><option value="MS Mincho">MS 明朝</option></select>
<label for="a-paper">用紙</label>
<select id="a-paper"><option value="a4p" selected>A4 縦</option><option value="a4l">A4 横</option><option value="letter">レター 縦</option></select>
<label><input type="checkbox" id="a-border" checked> 表の罫線</label>
<label><input type="checkbox" id="a-title" checked> 先頭の見出しをタイトルにする</label>
</div>
<div class="t-row">
<span>Excelのシート分け:</span>
<label><input type="radio" name="a-sheets" value="split" checked> 表ごとにシートを分ける</label>
<label><input type="radio" name="a-sheets" value="one"> 1枚に縦に並べる</label>
<label><input type="checkbox" id="a-num" checked> 数字を数値のセルにする</label>
<label><input type="checkbox" id="a-head" checked> 先頭行を見出しにする（太字・固定・絞り込み）</label>
</div>
</details>
<p id="a-stat" aria-live="polite"></p>
<div class="t-row">
<button type="button" id="a-docx">Word（.docx）で保存</button>
<button type="button" id="a-xlsx">Excel（.xlsx）で保存</button>
<button type="button" id="a-pdf">PDFにする（印刷）</button>
</div>
<p class="t-err" id="a-err" role="alert"></p>
<div class="t-note">AIの回答には誤りが含まれることがあります。数字・固有名詞・出典は確認してください。出典と数字の確認は<a href="/citation-check/">AI回答の出典点検</a>もご利用ください。スマホでは、保存したファイルをWord・Excelアプリで開いてください。</div>
<div id="a-prev-wrap">
<h2>プレビュー</h2>
<div id="a-prev"></div>
</div>
<noscript><p>この変換にはJavaScriptが必要です。</p></noscript>
<h2>使い方</h2>
<p>AIの回答を貼り付け、設定を確かめて、Word・Excel・PDFのいずれかのボタンを押します。貼り付けると、見出し・表・箇条書きの個数とプレビューがすぐに出るので、表が認識されているかを保存前に確かめられます。PDFはブラウザの印刷画面から「PDFに保存」を選ぶ方式です。保存ファイル名は日付つきの英数字で付けます（日本語の見出しから作ると文字化けする場合があるためです）。</p>
<h2>式と前提（変換の規則）</h2>
<p>Markdownは、文章の構造を記号で表す書き方です。「#」は見出し、「-」は箇条書き、「|」で区切る行は表、「**」は太字を表します。このページは記号を読み取り、Wordでは見出しスタイル・太字・斜体・取り消し線・表の罫線などに、Excelではシートとセルに変換します。リンクは http・https・mailto のものだけをリンクにし、それ以外は文字だけにします。画像は取り込まず、代替テキストを「[画像: ○○]」と出します。HTML・数式・脚注は解釈せず、文字としてそのまま出します。</p>
<p>Excelで数値にする規則は次のとおりです。「1,234」は数値1234（桁区切り表示）、「12.5%」は0.125（パーセント表示）、「¥1,000」や「1,000円」は金額の表示形式つきの数値になります。「007」のように先頭が0で2桁以上のもの、有効桁が16桁を超えるもの、日付・電話番号・郵便番号のような表記は文字列のままです。等号で始まる文字も数式にはなりません。シート名は表の直前の見出しから作り、使えない文字を取り除いて31文字以内にし、重複したら末尾に番号を付けます。</p>
<p>上限は、入力20万字、表30個・各表200行×50列、1セル5,000字です。超えた場合は変換せず、どの上限を超えたかを表示します（先頭を黙って切り詰めることはしません）。</p>
<h2>具体例</h2>
<h3>例1　回答を見出し・箇条書き・表つきでWordの報告書にする</h3>
<p>「# 会議メモ」「**決定事項**」「- 予算は120万円まで」のような回答を貼ってWordで保存すると、「会議メモ」はタイトル、「決定事項」は太字、箇条書きはWordのリストになります。記号は文書に残りません。サンプルを入れるボタンで、見出し・箇条書き・表・コードを含む例を試せます。</p>
<h3>例2　売上の表をExcelにして数値で扱う</h3>
<p>品名・数量・率の表では、「1,234」は数値1234、「12.5%」は0.125になり、Excelで合計や平均の計算にそのまま使えます。「007」は文字列のまま残るため、商品コードのような先頭0の値が崩れません。見出し行は太字になり、行の固定と絞り込みも付きます。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>Markdownの表記は、GitHub Flavored Markdown の仕様（<a href="https://github.github.com/gfm/" rel="noopener" target="_blank">github.github.com/gfm/</a>）のうち、見出し・箇条書き・表・コード・引用・リンクなどの基本部分を自前で実装しています。Word・Excelのファイル形式は Office Open XML で、生成も自前実装です。外部ライブラリは使っていません。確認日は2026-12-24です。</p>
<h2>注意書き</h2>
<p>AIの回答は誤りを含みうるため、数字・固有名詞・出典は確認してから使ってください。変換は書式の目安であり、WordやExcelでの最終調整が必要な場合があります。絵文字や特殊文字は、開く環境のフォントによって表示が変わることがあります。ChatGPTはOpenAIの商標です。当サイトは各AIサービスの提供元とは関係がありません。</p>
<h2>あわせて使うツール</h2>
<ul class="cards">{links}</ul>
<script src="core.js"></script>
<script src="app.js"></script>"""
        webapp = {"@type": "WebApplication", "name": NAME, "url": f"{BASE}/{SLUG}/",
                  "applicationCategory": "BusinessApplication", "operatingSystem": "Web browser",
                  "inLanguage": "ja", "description": DESC,
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"},
                  "isAccessibleForFree": True}
        h = ctx["page"](site, NAME, DESC, body, "", jsonld=webapp, hub=HUB, full_title=TITLE)
        faq_ld = {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in FAQ]}

        def add_faq(m):
            d = json.loads(m.group(1))
            d["@graph"].append(faq_ld)
            return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>"

        h = re.sub(r'<script type="application/ld\+json">(.*?)</script>', add_faq, h, count=1, flags=re.S)
        return {"index.html": h,
                "core.js": (DATA / "core.js").read_text(encoding="utf-8"),
                "app.js": (DATA / "app.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "GitHub Flavored Markdown仕様の基本部分とOffice Open XMLの自前実装（確認日 2026-12-24）",
            "licence": "外部ライブラリなし・入力は端末内で処理",
            "note": "AIの回答の誤りは変換では直りません。数字・出典を確認してください。"}
    return [site], {SLUG: (NAME, DESC)}
