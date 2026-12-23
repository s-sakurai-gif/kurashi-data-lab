"""No.23 画像を大きく拡大してA4で分割印刷（/poster-tile-print/）。

計算は np_data/p23/calc.js、画面は app.js。
pdf-lib 1.17.1（MIT）を np_data/p23/vendor/ から遅延読み込みで使う。
出典は np_data/p23/SOURCES.md。アフィリエイトリンクは書かない。
"""
import json
import pathlib
import re

SLUG = "poster-tile-print"
NAME = "画像を大きく拡大してA4で分割印刷（ポスター分割PDF）"
H1 = "画像を大きく拡大してA4で分割印刷"
TITLE = "画像をA4で分割印刷｜ポスター・横断幕を原寸で貼り合わせPDF｜くらしデータラボ"
DESC = ("画像を選んで仕上がりの大きさを決めると、A4などに分割した原寸PDFを作成。"
        "のりしろ・切り取り線・ページ番号つきで貼り合わせできます。"
        "画像は端末の外へ送りません。")
HUB = "work-image"
DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p23"
PDFLIB_URL = "https://pdf-lib.js.org/"

FAQ = [
    ("画像はサーバーに送られますか？",
     "送られません。画像の読み込み、分割、PDF作成はすべてこの端末のブラウザの中で行います。"
     "このページのプログラムは、選んだ画像や入力を外部へ送信しません。"),
    ("貼り合わせるときののりしろはどう使いますか？",
     "隣り合う枚は、のりしろの分だけ同じ絵柄が重なって印刷されます。破線（合わせマーク）に合わせて重ね、"
     "下の枚ののりしろ部分にのりをつけて貼ってください。番号は左上から右へ、段ごとに振ってあります"
     "（PDFの下余白に R2-C3 のように段と列も書きます）。最後の列と段の余りは切り落としてください。"),
    ("印刷したら大きさが合いません。なぜですか？",
     "プリンタやPDFビューアが「用紙に合わせる」倍率で印刷している場合があります。"
     "印刷設定で倍率を100%（実際のサイズ）にしてください。また、プリンタが印刷できない縁の幅は機種で違うため、"
     "余白の設定（初期値5mm）が足りない場合は、余白を大きくして作り直してください。"),
    ("大きくすると粗くなりますか？",
     "仕上がりが大きいほど、画像の解像度（dpi）は下がります。目安として、150dpi以上は良好、"
     "100〜149dpiは実用的、72〜99dpiは近くで見ると粗く、72dpi未満はかなり粗くなります。"
     "結果の表示に解像度と区分が出るので、仕上がりの大きさと見比べてください。"
     "遠くから見るポスターや横断幕では、低い解像度でも気になりにくい場合があります。"),
    ("他人の写真やイラストを大きく印刷してもよいですか？",
     "著作物は、私的な利用の範囲を超える掲示・販売・配布では、権利者の許諾が必要な場合があります。"
     "自分で撮影・制作した画像か、利用が認められた画像を使ってください。"
     "個別のケースの判断は、このページでは行いません。"),
]

CSS = r"""
.pt-form fieldset{border:1px solid var(--line);border-radius:var(--radius);margin:.9rem 0;padding:.6rem .9rem .9rem}
.pt-form legend{font-weight:700;padding:0 .4rem}
.pt-field{margin:.55rem 0}
.pt-field>label{display:block}
.pt-inline{display:inline-block;margin-right:.9rem;font-weight:600}
.pt-inline input{width:auto}
.pt-note{color:var(--sub);font-size:.92rem}
.pt-warn{color:#a12622;font-weight:700}
#err{color:#a12622;font-weight:700}
#pt-drop{display:block;border:2px dashed var(--line);border-radius:var(--radius);padding:1.2rem;text-align:center;cursor:pointer;font-weight:700}
#pt-drop.pt-over{border-color:var(--accent)}
#pt-preview{width:100%;max-width:800px;height:auto;border:1px solid var(--line)}
#pt-thumb{max-width:240px;height:auto;border:1px solid var(--line)}
"""


def _body(esc):
    faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
    return f"""<style>{CSS}</style>
<h1>{esc(H1)}</h1>
<p>画像を選んで仕上がりの大きさを決めると、A4などの用紙に分割した原寸のPDFを作ります。のりしろ・切り取り線・合わせマーク・ページ番号つきで、印刷して貼り合わせると大きなポスターや横断幕になります。画像は端末の外へ送りません。</p>
<form class="pt-form" id="pt-form" onsubmit="return false" novalidate>
<div class="pt-field">
<label id="pt-drop" for="pt-file">画像をここにドロップ、またはクリックして選ぶ（JPEG・PNG・WebP）</label>
<input id="pt-file" type="file" accept="image/jpeg,image/png,image/webp">
<p class="pt-note" id="pt-fileinfo">まだ画像が選ばれていません（50MBまで）</p>
<canvas id="pt-thumb" hidden></canvas>
</div>
<fieldset><legend>仕上がりと印刷の設定</legend>
<div class="pt-field"><span>仕上がりの決め方</span><br>
<label class="pt-inline"><input type="radio" name="pt-mode" value="width" checked> 幅を指定</label>
<label class="pt-inline"><input type="radio" name="pt-mode" value="paper"> 用紙サイズに収める</label></div>
<div class="pt-field" id="pt-width-wrap"><label for="pt-width">仕上がり幅（cm）</label>
<input id="pt-width" type="number" step="1" value="90"></div>
<div class="pt-field" id="pt-paper-wrap" hidden><label for="pt-finish-paper">仕上がり用紙</label>
<select id="pt-finish-paper"><option>A3</option><option>A2</option><option selected>A1</option><option>A0</option><option>B3</option><option>B2</option><option>B1</option><option>B0</option></select></div>
<div class="pt-field"><label for="pt-paper">印刷用紙</label>
<select id="pt-paper"><option selected>A4</option><option>A3</option><option>B5</option><option>B4</option></select>
<label for="pt-orientation">用紙の向き</label>
<select id="pt-orientation"><option value="auto" selected>自動（枚数が少ない方）</option><option value="portrait">縦</option><option value="landscape">横</option></select></div>
<div class="pt-field"><label for="pt-margin">プリンタ余白（mm）</label>
<input id="pt-margin" type="number" step="1" value="5">
<label for="pt-overlap">のりしろ（mm）</label>
<input id="pt-overlap" type="number" step="1" value="10">
<label for="pt-dpi">出力解像度の上限（dpi）</label>
<select id="pt-dpi"><option>100</option><option selected>150</option><option>200</option></select></div>
<div class="pt-field">
<label class="pt-inline"><input type="checkbox" id="pt-cutline" checked> 切り取り線（四隅）</label>
<label class="pt-inline"><input type="checkbox" id="pt-marks" checked> 合わせマーク（破線）</label>
<label class="pt-inline"><input type="checkbox" id="pt-pagenum" checked> ページ番号</label></div>
</fieldset>
<p><button type="button" id="pt-make" disabled>PDFを作る</button>
<button type="button" id="pt-cancel" hidden>中止</button></p>
<p id="pt-progress" aria-live="polite"></p>
<p class="pt-note">このページのプログラムは、選んだ画像や入力を送信しません。PDFはブラウザの中で作ります。</p>
</form>
<div id="err" role="alert"></div>
<div id="r" aria-live="polite"></div>
<canvas id="pt-preview" hidden role="img" aria-label="分割のプレビュー"></canvas>
<div id="pt-print"></div>
<noscript><p>このツールの利用にはJavaScriptが必要です。</p></noscript>
<h2>使い方</h2>
<ol>
<li>画像をドロップするか、クリックして選びます（JPEG・PNG・WebP、50MBまで）。</li>
<li>仕上がりの決め方を選びます。「幅を指定」は仕上がり幅（cm）から高さを自動で決め、「用紙サイズに収める」はA1などの用紙に収まる大きさにします。</li>
<li>印刷用紙と向き、プリンタ余白、のりしろを決めます。枚数と解像度、分割プレビューが表示されます。赤い枠が1枚分、斜線がのりしろの重なり、数字が貼る順番です。</li>
<li>「PDFを作る」を押して保存し、倍率100%（実際のサイズ）で印刷します。番号順に、破線に合わせて重ねて貼ってください。</li>
</ol>
<h2>式と前提</h2>
<p>計算はすべてmmで行います。印刷できる範囲は、用紙の寸法から上下左右の余白を引いた大きさです。たとえばA4（210×297mm）で余白5mmなら、印刷範囲は200×287mmです。隣り合う枚はのりしろの分だけ重なるため、1枚進むごとに印刷範囲−のりしろ（この例では190×277mm）ずつ進みます。枚数は「仕上がりが印刷範囲に収まれば1枚、収まらなければ 1＋切り上げ（（仕上がり−印刷範囲）÷（印刷範囲−のりしろ））」で求めます。用紙の向きが自動の場合は、枚数が少ない方を選び、同数なら無駄な面積が小さい方、それも同じなら縦向きにします。</p>
<p>画像の解像度は「画像の横ピクセル数÷（仕上がり幅mm÷25.4）」で求めるdpiです。出力解像度は、選んだ上限と画像の解像度の小さい方に合わせます。大きくしても元の画像より細かくはならないためです。各枚はJPEG（品質0.85）としてPDFに実寸で配置します。透過のあるPNGは白い背景になります。PDFの大きさの目安は、総ピクセル数×0.3バイトという経験値で、実際の大きさとは差があります。</p>
<p>上限は、ファイル50MB、総画素5,000万（スマートフォンでは1,600万）、枚数100枚までです。これらは端末のメモリを守るための仮の上限です。40枚を超えると、作成に時間とメモリがかかります。</p>
<h2>具体例</h2>
<h3>例1: A1ポスターをA4で12枚</h3>
<p>仕上がりを「用紙サイズに収める」でA1（594×841mm）にし、A4・余白5mm・のりしろ10mmで分割すると、縦向きで横4枚×縦3枚＝12枚です。横向きでは15枚になるため、自動では縦向きが選ばれます。画像が3000×4000pxなら、解像度は約128dpiで「実用的」の区分です。</p>
<h3>例2: 幅120cmの横長画像</h3>
<p>4000×3000pxの画像を幅120cm（1200×900mm）にすると、A4縦向きでは28枚、横向きでは25枚になり、自動で横向きが選ばれます。解像度は約85dpiで「近くで見ると粗い」区分です。近くで見る用途なら仕上がりを小さくし、遠くから見る横断幕ならこのままでも使える場合があります。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>PDFの作成には、pdf-lib 1.17.1（MITライセンス、<a href="{PDFLIB_URL}" target="_blank" rel="noopener">pdf-lib</a>）をこのサイト内に同梱して使っています。外部のサーバーからは読み込みません。用紙の寸法（A4は210×297mmなど）は、JISで定められた定義値として使っています（2026年12月24日確認。JISの原文は未確認です）。</p>
<h2>注意書き</h2>
<ul>
<li>印刷は倍率100%（実際のサイズ）で行ってください。「用紙に合わせる」設定では大きさが変わります。</li>
<li>著作物は、私的な利用の範囲を超える掲示・販売・配布では、権利者の許諾が必要な場合があります。</li>
<li>このページのプログラムは、選んだ画像や入力を送信しません。</li>
</ul>
<h2>あわせて使うツール</h2>
<ul>
<li><a href="/image-print-size/">画像の印刷サイズ・解像度換算</a></li>
<li><a href="/print-paper/">印刷用紙サイズ早見表</a></li>
<li><a href="/banner-resize/">バナーサイズ変換</a></li>
<li><a href="/pdf-merge-split/">PDFの結合・分割</a></li>
</ul>
<script src="calc.js"></script>
<script src="app.js"></script>
"""


def register(ctx):
    esc = ctx["esc"]

    def build(site):
        webapp = {"@type": "WebApplication", "name": NAME,
                  "applicationCategory": "UtilitiesApplication",
                  "operatingSystem": "Web", "inLanguage": "ja",
                  "url": f"https://kurashidatalab.com/{SLUG}/",
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"},
                  "featureList": ["A4などへの分割印刷PDF", "のりしろ・合わせマーク",
                                  "解像度dpiの表示", "画像を送信しない"]}
        h = ctx["page"](site, NAME, DESC, _body(esc), "", jsonld=webapp,
                        hub=HUB, full_title=TITLE)
        faq_ld = {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}

        def add_faq(m):
            d = json.loads(m.group(1))
            d["@graph"].append(faq_ld)
            return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>"
        h = re.sub(r'<script type="application/ld\+json">(.*?)</script>', add_faq, h, count=1, flags=re.S)
        return {"index.html": h,
                "calc.js": (DATA / "calc.js").read_text(encoding="utf-8"),
                "app.js": (DATA / "app.js").read_text(encoding="utf-8"),
                "vendor/pdf-lib-1.17.1/pdf-lib.min.js":
                    (DATA / "vendor" / "pdf-lib.min.js").read_text(encoding="utf-8"),
                "vendor/pdf-lib-1.17.1/LICENSE.txt":
                    (DATA / "vendor" / "LICENSE-pdf-lib.txt").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "PDF作成はpdf-lib 1.17.1（MIT）を同梱。用紙寸法はJISの定義値"
                      "（2026-12-24確認、JIS原文は未確認）",
            "licence": "pdf-libはMITライセンス（LICENSE.txtを同梱）",
            "note": "印刷は倍率100%（実際のサイズ）で行ってください。"
                    "著作物の掲示・販売・配布は権利者の許諾が必要な場合があります。"}
    return [site], {SLUG: (NAME, "画像をA4などに分割した原寸PDFを作成。のりしろ付きで貼り合わせ")}
