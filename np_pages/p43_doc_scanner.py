"""No.43 書類をスマホで撮って台形補正・PDF化（/doc-scanner/）。仕様書 batch-09。

カメラ・マイク・位置情報は使わず、ファイル選択のみ。処理は np_data/p43/src/core.js
（四隅検出・射影変換・補正・PDF書き出し）と app.js（画面）。外部ライブラリなし。
書類の写真・PDFは端末の外へ送信しない。
"""
import json
import pathlib

SLUG = "doc-scanner"
NAME = "書類をスマホで撮って台形補正・PDF化"
TITLE = "書類をスマホで撮ってPDFに｜台形補正つき・端末の外へ送りません | くらしデータラボ"
DESC = ("書類の写真の四隅を自動で見つけて正面から見た形に補正し、くっきり・白黒の補正をかけて、"
        "複数枚を1つのPDFにまとめます。処理はブラウザの中だけで行い、写真は送信しません。")
SHORT_DESC = ("書類の写真ファイルの四隅を自動で検出して台形補正し、くっきり・白黒・グレーの"
              "補正をかけて複数枚を1つのPDFにまとめます。写真は端末の外へ送信しません。")
HUB = "work-office"
SRC = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p43" / "src"

FAQ = [
    ("写真はどこかに送られますか？",
     "書類の写真と作ったPDFは送信されません。処理はブラウザの中だけで行います。"
     "ページを開いたあとにネットワークを切っても、写真の選択からPDF保存まで使えます。"
     "なお、サイト共通のアクセス解析などの通信は別に動く場合があります。"),
    ("四隅が合わないときはどうしますか？",
     "「自動で四隅を探す」を押すか、丸いハンドルをドラッグして紙の角に合わせてください。"
     "紙と背景の明るさが近いと自動検出は外れやすくなります。暗い机の上に置く、影を避ける、"
     "真上から撮ると検出しやすくなります。紙が背景より暗い場合は、そのチェックを入れてください。"),
    ("PDFが大きすぎるときはどうしますか？",
     "画質を150dpiに下げるとファイルは小さくなります。ページ数が多い場合は、PDFを分けて"
     "保存してください。白黒補正にすると、文字の書類では読みやすさと容量のバランスが取りやすいです。"),
    ("文字は検索できますか？",
     "できません。このページのPDFは画像のPDFで、文字のデータは入っていません。"
     "文字起こしが必要な場合は、あわせて使うツールの「画像から文字起こし」を使ってください。"),
    ("iPhone・Androidで動きますか？",
     "主要ブラウザの最新版での利用を想定しています。カメラは使わず、写真ファイルの選択で"
     "読み込みます。HEIC形式はブラウザが読める場合のみ扱えます。読めない場合はJPEGかPNGに"
     "変換してから選んでください。実機での確認結果は未確認です。"),
]

CSS = r"""
.ds-row{margin:.6rem 0}
.ds-row label{font-weight:600}
.ds-btns{display:flex;flex-wrap:wrap;gap:.6rem;margin:.8rem 0}
.ds-btns .sub,button.sub{background:#fff;border:1px solid #888c8c}
#editor{max-width:100%;height:auto;border:1px solid var(--line);touch-action:none}
.ds-compare{position:relative;max-width:720px}
.ds-compare canvas{max-width:100%;height:auto;display:block}
#preview-before{position:absolute;inset:0}
#pages{list-style:none;padding:0;display:flex;flex-wrap:wrap;gap:.8rem}
#pages li{display:flex;flex-direction:column;gap:.3rem;align-items:center}
#msg{font-weight:600}
#quad-msg{color:#b12704;font-weight:600}
"""

TOOLS = [
    ("pdf-merge-split", "PDFの結合・分割"), ("image-compress", "画像の圧縮"),
    ("image-to-text", "画像から文字起こし"), ("image-print-size", "画像の印刷サイズ"),
    ("mitsumori-pdf", "見積書PDFの作成"), ("print-paper", "印刷用紙サイズ早見表"),
]


def _body(esc):
    faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
    faq_ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage",
                         "mainEntity": [{"@type": "Question", "name": q,
                                         "acceptedAnswer": {"@type": "Answer", "text": a}}
                                        for q, a in FAQ]}, ensure_ascii=False)
    tools = "".join(f'<li><a href="/{s}/">{esc(n)}</a></li>' for s, n in TOOLS)
    return f"""<style>{CSS}</style>
<h1>{NAME}</h1>
<p>書類の写真ファイルを選ぶと、四隅を自動で見つけて正面から見た形に補正し、くっきり・白黒の
補正をかけて、複数枚を1つのPDFにまとめます。書類の写真・PDFは送信しません。カメラは使わず、
ファイル選択のみで読み込みます。処理はブラウザの中だけで行います。</p>
<p><strong>縮小した点:</strong> このページではカメラ撮影と、処理を別スレッド（Worker）で行う
方式は実装していません。写真はファイル選択で読み込み、補正は画面のスレッドで処理します。
大きい画像では補正に数秒かかる場合があります。自動検出は自前の簡易な方式（明るさの二値化と
最大の領域の四隅）で、紙と背景の明るさが近いと外れることがあります。その場合はハンドルで
手で合わせてください。</p>
<div class="ds-row">
<label for="files">書類の写真ファイルを選んでください（JPEG・PNG・WebP、複数選択できます）</label>
<p><input type="file" id="files" accept="image/jpeg,image/png,image/webp,image/heic" multiple></p>
<p>1枚30MBまで、長辺4096pxに縮小して扱います。最大30ページ、合計150MBまでです。</p>
</div>
<p id="msg" aria-live="polite"></p>
<div id="editor-wrap" hidden>
<h2>四隅を合わせる</h2>
<canvas id="editor" aria-label="書類の写真と四隅のハンドル"></canvas>
<p id="quad-msg" role="alert"></p>
<div class="ds-btns">
<button type="button" id="detect" class="sub">自動で四隅を探す</button>
<button type="button" id="rotate" class="sub">90度回転</button>
<label><input type="checkbox" id="dark-paper"> 紙が背景より暗い</label>
</div>
<div class="ds-row"><label for="paper">用紙の形</label>
<select id="paper"><option value="auto">自動</option><option value="a4" selected>A4</option>
<option value="asis">そのまま</option></select>
<label for="orient">向き</label>
<select id="orient"><option value="auto" selected>自動</option>
<option value="portrait">縦</option><option value="landscape">横</option></select>
<label for="dpi">画質</label>
<select id="dpi"><option value="150">150dpi</option>
<option value="200" selected>200dpi</option><option value="300">300dpi</option></select></div>
<fieldset><legend>補正の種類</legend>
<label><input type="radio" name="filter" value="color"> 原本（カラー）</label>
<label><input type="radio" name="filter" value="crisp" checked> くっきり</label>
<label><input type="radio" name="filter" value="mono"> 白黒</label>
<label><input type="radio" name="filter" value="gray"> グレー</label>
</fieldset>
<div class="ds-row" id="row-mono" hidden>
<label for="mono-strength">白黒の強さ（%）</label>
<input type="range" id="mono-strength" min="5" max="25" value="10"></div>
<div class="ds-btns">
<button type="button" id="preview" class="sub">補正プレビュー</button>
<button type="button" id="add-page">このページを追加</button>
</div>
<div class="ds-compare">
<canvas id="preview-after" aria-label="補正後のプレビュー"></canvas>
<canvas id="preview-before" aria-label="補正前のプレビュー"></canvas>
</div>
<div class="ds-row"><label for="compare">補正前後の比べ方（左が補正前）</label>
<input type="range" id="compare" min="0" max="100" value="50"></div>
</div>
<h2>ページ一覧</h2>
<p id="page-count"></p>
<ul id="pages"></ul>
<div class="ds-btns">
<button type="button" id="save-pdf" disabled>PDFを保存</button>
<button type="button" id="save-png" class="sub" disabled>PNGとして保存（1ページ目）</button>
</div>
<noscript><p>このツールの利用にはJavaScriptが必要です。</p></noscript>
<h2>使い方</h2>
<ol>
<li>書類の写真ファイルを選ぶと、四隅の自動検出を試みます。ずれている場合は丸いハンドルを
ドラッグして紙の角に合わせます。</li>
<li>用紙の形（A4／そのまま／自動）、向き、画質（150〜300dpi）、補正の種類を選びます。
「補正プレビュー」で結果を確認し、スライダーで補正前後を比べられます。</li>
<li>「このページを追加」を押すとページ一覧に入ります。複数ファイルを選んだ場合は1枚ずつ順に
編集します。ページは並べ替え・回転・削除ができます。</li>
<li>「PDFを保存」で全ページを1つのPDFにします。撮影のコツは、暗い背景に置く、影を避ける、
真上から撮ることです。</li>
</ol>
<h2>式と前提</h2>
<ul>
<li><strong>四隅の検出</strong>: 画像を長辺320pxに縮小し、明るさ（0.299R＋0.587G＋0.114B）を
大津の方法で二値化して、最も大きい領域の四隅（左上は x＋y が最小、右下は最大、右上は x−y が
最大、左下は最小）を取ります。領域が画像の15%未満または98%超のときは「見つかりません」とし、
各辺から5%内側の四角形を初期値にします。</li>
<li><strong>台形補正（射影変換）</strong>: 出力画像の四隅を写真の四隅へ写す変換を求め、
出力の各画素について元の位置を逆算して、周囲の画素から補間します。用紙がA4の場合の画素数は
150dpiで1240×1754、200dpiで1654×2339、300dpiで2480×3508です。</li>
<li><strong>くっきり補正</strong>: 周囲の平均の明るさを背景として割り、照明のムラを弱めたうえで
コントラストを伸ばします。<strong>白黒</strong>は周囲の平均より一定割合暗い画素を黒にします。
<strong>グレー</strong>は明るさだけの画像にします。</li>
<li><strong>PDF</strong>は各ページをJPEG画像として埋め込んだ自前の書き出しです。文字のデータは
入っていません。ファイルサイズの目安は画質とページ数で変わります。</li>
<li>自動検出の限界: 紙と背景の明るさが近い、影が強い、紙が画面いっぱいの場合は外れやすく
なります。外部ライブラリは使っていないため、検出精度は専用アプリより劣る場合があります。</li>
</ul>
<h2>具体例</h2>
<h3>例1: 机の上のA4プリント</h3>
<p>斜めから撮ったA4のプリントの写真を選ぶと、四隅が検出され、200dpiのA4（1654×2339px）に
正面の形で補正されます。「くっきり」を選ぶと照明のムラが弱まり、文字が読みやすくなります。</p>
<h3>例2: レシート3枚を1つのPDFに</h3>
<p>レシートの写真3枚をまとめて選び、用紙の形を「そのまま」、補正を「白黒」にして1枚ずつ追加すると、
3ページのPDFとして保存できます。レシートのような細長い紙は、A4に引き伸ばさない「そのまま」が
向いています。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>射影変換と大津の二値化は一般的な数式で、このページの実装は自作です（式は本文に記載）。
PDFの構造はPDF仕様に沿って自前で書き出しています。外部ライブラリは使っていません。
実データの掲載はありません（2026-12-24時点の実装）。</p>
<h2>注意書き</h2>
<p>契約書など重要書類は原本を保管してください。補正で文字が読みにくくなる場合があるため、
保存したPDFの内容を確認してください。このページのPDFは、領収書・請求書などを電子帳簿保存法の
スキャナ保存の要件（タイムスタンプ等）で保存する用途には対応していません。書籍・雑誌などの
著作物の複製は著作権法の範囲で行ってください。身分証や個人情報を含む書類は、端末内に画像や
PDFが残るため取り扱いに注意してください。</p>
<h2>あわせて使うツール</h2>
<ul>{tools}</ul>
<script type="application/ld+json">{faq_ld}</script>
<script src="core.js"></script>
<script src="app.js"></script>
"""


def register(ctx):
    esc = ctx["esc"]

    def build(site):
        webapp = {"@type": "WebApplication", "name": NAME,
                  "applicationCategory": "BusinessApplication", "operatingSystem": "Any",
                  "browserRequirements": "JavaScript と Canvas が使えるブラウザ",
                  "inLanguage": "ja", "url": f"https://kurashidatalab.com/{SLUG}/",
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        html = ctx["page"](site, NAME, DESC, _body(esc), "", jsonld=webapp,
                           hub=HUB, full_title=TITLE)
        return {"index.html": html,
                "core.js": (SRC / "core.js").read_text(encoding="utf-8"),
                "app.js": (SRC / "app.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "自前の実装（四隅検出・射影変換・補正・PDF書き出し。外部ライブラリなし）",
            "licence": "前提条件をページ内に表示",
            "note": "書類の写真・PDFは端末の外へ送信しません。重要書類は原本を保管し、"
                    "保存したPDFの内容を確認してください。"}
    return [site], {SLUG: (NAME, SHORT_DESC)}
