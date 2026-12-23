"""No.12 原稿用紙に文章を流し込んで印刷（/genkou-yoshi-pdf/）。

配置・寸法・PDF組み立ては np_data/p12/core.js、画面は app.js。
縮小した実装: Webフォントと外部ライブラリは使わず、端末の明朝体で描き、
PDFは各ページを画像として埋め込む（画面に明記）。
"""
import json
import pathlib

SLUG = "genkou-yoshi-pdf"
NAME = "原稿用紙に文章を流し込んで印刷"
TITLE = "原稿用紙に文章を流し込んで印刷｜縦書き400字詰めをPDFで | くらしデータラボ"
DESC = ("作文・感想文・手紙の文章を貼ると、縦書きの原稿用紙（400字詰め・200字詰め）に"
        "禁則処理をして配置し、PDFと画像で保存できます。このページのプログラムは入力した文章を送信しません。")
HUB = "study"
SRC = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p12"

FAQ = [
    ("原稿用紙で、句読点が行の最初に来そうなときはどうしますか。",
     "行の頭には書かず、前の行の最後のマスに一緒に入れるか、マスの外に出します。"
     "どちらを使うかは学校や応募先で異なるため、このページでは設定で選べます。"
     "指定がある場合はそちらを優先してください。"),
    ("数字は縦書きでどう書きますか。",
     "漢数字に直す書き方が一般的です。2桁までを1マスに2字入れる方法もあります。"
     "このページでは「漢数字に直す」「そのまま1マス1字」「2桁までは1マスに2字」から選べます。"
     "英字に隣り合う数字（A4など）は変換しません。"),
    ("400字詰めの原稿用紙で、何枚になりますか。",
     "字数を400で割って切り上げた枚数が目安です。ただし段落の頭を1マス空けるため、"
     "字数がちょうど400字でも行数が増えて2枚目にはみ出すことがあります。"
     "題名・氏名を入れる設定では、1枚目の先頭4行も使われます。"),
    ("題名と氏名はどこに書きますか。",
     "作文の例として、1行目を空け、2行目に題名、3行目に氏名（最後の文字が下から"
     "2マス目に来る位置）を置き、4行目を空けて5行目から本文にしています。"
     "学校や応募先の指示がある場合はそちらを優先してください。"),
    ("入力した文章はどこかに送られますか。",
     "このページのプログラムは入力した文章を送信しません。保存もしないため、"
     "ページを閉じると消えます。ブラウザの開発者ツールのネットワーク表示を開いたまま"
     "操作すると、文章の入力後に新しい通信が出ないことを確かめられます。"),
]

CSS = """
.gy-form fieldset{border:1px solid var(--line);border-radius:var(--radius);margin:.9rem 0;padding:.6rem .9rem .9rem}
.gy-form legend{font-weight:700;padding:0 .4rem}
.gy-row{margin:.55rem 0}
.gy-row label{display:block;margin:.1rem 0}
.gy-form textarea{width:100%}
.gy-note{background:#fff8e6;border:1px solid #f3a847;border-radius:var(--radius);padding:.6rem .9rem;margin:.8rem 0}
#warn{color:#8a1f03;font-weight:600}
#pv{width:100%;height:auto;border:1px solid var(--line);background:#fff}
.gy-btns{display:flex;flex-wrap:wrap;gap:.6rem;margin:.8rem 0;align-items:center}
"""


def _body(esc):
    faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q,
         "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
    return f"""<style>{CSS}</style>
<h1>原稿用紙に文章を流し込んで印刷（縦書き・禁則処理つき）</h1>
<p>作文・読書感想文・手紙の文章を貼ると、縦書きの原稿用紙の升目に1字ずつ配置して、
PDFと画像（PNG）で保存できます。句読点が行の頭に来ないようにする禁則処理、
段落の頭の1マス下げ、数字の漢数字への変換に対応しています。
手書きで写す前の下書きとして、行の区切りを確かめる使い方もできます。</p>
<div class="gy-note">このページのプログラムは入力した文章を送信しません。保存もされません。
書体は端末に入っている明朝体で描きます（Webフォントは読み込みません）。
PDFの中の文字は画像になるため、文字の選択や検索はできません。
書き方の指定が学校・応募先にある場合は、その指定を優先してください。</div>
<form class="gy-form" onsubmit="return false">
<fieldset><legend>文章</legend>
<div class="gy-row"><label for="src">文章（改行で段落が分かれます。5,000字まで）</label>
<textarea id="src" rows="10"></textarea></div>
<p><button type="button" id="example">例を入れる</button>
<span id="count">字数: 0字 / 1枚</span></p>
<div class="gy-row"><label for="title">題名（任意）</label>
<input type="text" id="title"></div>
<div class="gy-row"><label for="name">氏名（任意）</label>
<input type="text" id="name"></div>
</fieldset>
<fieldset><legend>設定</legend>
<div class="gy-row"><label for="format">原稿用紙の種類</label>
<select id="format"><option value="400" selected>400字詰め（20字×20行）</option>
<option value="200">200字詰め（10字×20行）</option></select></div>
<div class="gy-row"><label for="head">題名・氏名の書き方</label>
<select id="head"><option value="sakubun" selected>作文の例（1行目を空け、2行目に題名、3行目に氏名）</option>
<option value="none">題名・氏名を入れない（1行目から本文）</option></select></div>
<div class="gy-row"><label><input type="checkbox" id="indent" checked> 段落の頭を1マス空ける</label></div>
<div class="gy-row"><label for="kinsoku">行の頭に来る句読点</label>
<select id="kinsoku"><option value="join" selected>行の最後のマスに一緒に入れる</option>
<option value="hang">最後のマスの外に出す（ぶら下げ）</option></select></div>
<div class="gy-row"><label for="digits">数字</label>
<select id="digits"><option value="kanji" selected>漢数字に直す</option>
<option value="plain">そのまま（1マス1字）</option>
<option value="pair">2桁までは1マスに2字</option></select></div>
<div class="gy-row"><label><input type="checkbox" id="lower" checked> 英字の小文字は1マスに2字</label></div>
<div class="gy-row"><label for="paper">用紙</label>
<select id="paper"><option value="A4" selected>A4（横）</option>
<option value="B4">B4（横）</option></select></div>
<div class="gy-row"><label for="line">罫線の色</label>
<select id="line"><option value="#4a9a6a" selected>緑</option>
<option value="#e08a3c">オレンジ</option><option value="#999999">グレー</option></select></div>
<div class="gy-row"><label><input type="checkbox" id="grid" checked> 升目を描く</label>
（外すと文字だけになります。既製の原稿用紙に重ねて印刷する用途ですが、位置合わせは保証しません）</div>
</fieldset>
</form>
<canvas id="pv" width="900" height="636" aria-label="原稿用紙のプレビュー"></canvas>
<div class="gy-btns">
<button type="button" id="prev">前のページ</button>
<span id="pageInfo">1 / 1</span>
<button type="button" id="next">次のページ</button>
</div>
<div class="gy-btns">
<button type="button" id="savePdf">PDFで保存</button>
<button type="button" id="savePng">画像（PNG）で保存（表示中の1枚）</button>
</div>
<p id="warn" role="alert"></p>
<noscript><p>このツールの利用にはJavaScriptが必要です。</p></noscript>
<h2>使い方</h2>
<ol>
<li>文章を貼り付けます。改行したところで段落が分かれ、空行は空の行になります。</li>
<li>原稿用紙の種類、用紙、句読点の扱いなどを選びます。プレビューは入力に合わせて変わります。</li>
<li>「PDFで保存」で全ページ分のPDF、「画像（PNG）で保存」で表示中の1枚を保存します。</li>
<li>印刷するときは、プリンタの設定で「実際のサイズ」（倍率100%）を選んでください。
用紙に合わせて拡大・縮小すると升目の大きさが変わります。</li>
</ol>
<h2>式と前提（禁則と配置のルール）</h2>
<p>1行のマス数は400字詰めで20、200字詰めで10、1枚は20行です。
マスの一辺は、用紙の短い辺から上下の余白30mmを引いて20で割り、0.1mm単位に切り捨てます。
A4横では9.0mm、B4横では11.3mmです。画像は300dpiで作ります（A4横は3508×2480ピクセル）。</p>
<ul>
<li>行頭禁止: 、。．）」』！？ー・：；や小書きの仮名などは行の頭に置きません。
句読点（、。，．）が2つまでなら前の行の最後のマスに一緒に入れるか、マスの外に出します。
それ以外の文字は、直前の1字ごと次の行へ送ります（追い出し）。</li>
<li>行末禁止: 「『（などの開き括弧が行の最後のマスに来る場合は、そのマスを空けて
次の行の頭に置きます。</li>
<li>段落の頭は1マス空けます。ただし「で始まる会話文の段落は空けません。</li>
<li>数字は設定により漢数字に直します（2024は二〇二四、3.5は三・五）。
英字の小文字は2字を1マスに入れる設定が初期値です。長い英単語は行の途中で切れることがあります。</li>
<li>半角カタカナは全角に、半角の ! ? ( ) は全角に直します。絵文字など表示できない文字は
空マスにして、画面に一覧を出します。</li>
</ul>
<p>禁則の文字の一覧は、JIS X 4051の考え方に沿った実用上の一覧です。
細部は学校・応募先ごとに異なることがあります。</p>
<h2>具体例1: 400字の感想文は何枚になるか</h2>
<p>本文400字を1段落で書いた場合、段落の頭の1マス下げがあると21行になり、
400字詰めでは2枚目にはみ出します。字下げをしない設定なら20行で1枚に収まります。
さらに題名・氏名を入れる初期設定では1枚目の先頭4行が題名などに使われるため、
本文は5行目から始まり、合計24行で2枚になります。1枚に収めたい場合は
「題名・氏名を入れない」を選ぶか、本文を少し短くしてください。</p>
<h2>具体例2: 句読点が行の頭に来る場合</h2>
<p>「あ」が20字続いた直後に「。」が来ると、「。」は次の行の頭には置かず、
前の行の最後のマスに一緒に入るか、そのマスの下（外）に出ます。
一方「」」が来る場合は、直前の「あ」ごと次の行へ送られ、前の行は19マスで終わります。
入力の仕方で句読点の位置が変わると行の区切りも変わるため、清書の前に
プレビューで確かめてください。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>配置と禁則のルールはこのページの「式と前提」に書いた自作の実装です。
外部ライブラリとWebフォントは使っていません。書体は端末の明朝体を使います。
更新日: 2026-12-24。</p>
<h2>注意書き</h2>
<ul>
<li>原稿用紙の書き方は学校・応募先で異なることがあります。指定を優先してください。</li>
<li>印刷は倍率100%（実際のサイズ）で行ってください。プリンタの余白で端が切れる場合は、
用紙設定を確認してください。</li>
<li>PDFと画像の中の文字は画像です。あとから文字を直すことはできません。</li>
</ul>
<h2>あわせて使うツール</h2>
<ul>
<li><a href="/text-tools/">文字数・原稿用紙換算・読了時間</a></li>
<li><a href="/yomiage-jikan/">読み上げ時間の計算</a></li>
<li><a href="/hyoki-yure-check/">表記ゆれの検出</a></li>
<li><a href="/kanji-numbers/">漢数字・大字の変換</a></li>
</ul>
<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>
<script src="core.js"></script>
<script src="app.js"></script>
"""


def register(ctx):
    esc = ctx["esc"]

    def build(site):
        webapp = {"@type": "WebApplication", "name": NAME,
                  "applicationCategory": "UtilitiesApplication",
                  "operatingSystem": "Web", "inLanguage": "ja",
                  "url": f"https://kurashidatalab.com/{SLUG}/",
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        html = ctx["page"](site, NAME, DESC, _body(esc), "", jsonld=webapp,
                           hub=HUB, full_title=TITLE)
        return {"index.html": html,
                "core.js": (SRC / "core.js").read_text(encoding="utf-8"),
                "app.js": (SRC / "app.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "配置・禁則のルールはページ内に全文。外部ライブラリ・Webフォント不使用",
            "licence": "入力した文章は利用者のもの",
            "note": "書き方は学校・応募先の指定を優先してください。印刷は倍率100%で。"}
    desc = {SLUG: (NAME, "縦書き原稿用紙に禁則処理をして配置し、PDFとPNGで保存")}
    return [site], desc
