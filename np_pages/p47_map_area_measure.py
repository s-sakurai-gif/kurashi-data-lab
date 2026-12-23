"""No.47 座標入力で面積・距離を測る（/map-area-measure/）。

縮小実装: 地図タイル・現在地は使わず、手入力の座標と模式図だけで測る。
計算は np_data/p47/geo.js、画面は app.js。座標は端末内だけで処理する。
"""
import html
import json
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p47"
SLUG = "map-area-measure"
NAME = "座標入力で面積・距離を測る（㎡・坪・畝・反）"
TITLE = "座標入力で面積・距離を測る｜㎡・坪・畝・反への換算 | くらしデータラボ"
DESC = ("緯度・経度を手で入力するか模式図に点を打つと、囲んだ土地の面積を㎡・坪・畝・反で表示し、"
        "なぞった線の距離と徒歩の目安も出します。地図タイルや現在地は使わず、座標は送信しません。")
HUB = "living"
BASE = "https://kurashidatalab.com"
NGA_URL = "https://earth-info.nga.mil/"
OBTAINED = "2026-12-24"

EXAMPLE = "35.000000,139.000000\n35.000000,139.001000\n35.001000,139.001000\n35.001000,139.000000"

LINKS = [
    ("tsubo-tatami", "坪・畳・㎡換算", "坪と畳と㎡を相互に換算"),
    ("garden", "家庭菜園の計画", "面積から畝と株数を出す"),
    ("rent-tsubo", "賃料の坪単価", "家賃を坪あたりに換算"),
    ("hiking-time", "登山の所要時間", "距離と高低差から時間を出す"),
]

FAQ = [
    ("登記簿の面積と違うのはなぜですか？",
     "登記簿の面積は、土地家屋調査士などが測量した結果です。ここでは入力した座標を結んだ図形の面積を計算するだけなので、"
     "入力の精度や結び方で結果が変わります。売買や申請に使う数値は、登記簿や測量の成果で確認してください。"),
    ("地図が表示されないのはなぜですか？",
     "このツールは地図タイルを読み込まず、手入力の座標と模式図だけで測る作りにしています。"
     "位置情報を取得することもありません。座標は、地図アプリなどで調べた緯度・経度を貼り付けてください。"),
    ("坪や畝は正式な単位ですか？",
     "坪・畝・反は昔からの土地の単位で、換算は1坪＝約3.306㎡として計算しています。"
     "計量法では、取引や証明には法定計量単位（㎡など）を使うこととされているため、ここでは参考表示にしています。"),
    ("囲んだ線が交差したらどうなりますか？",
     "辺同士が交差していると、面積は計算上の値になり、実際の広さとは一致しません。"
     "その場合は画面に警告が出ます。土地の外形に沿う順番で点を入れてください。"),
    ("座標の順番は緯度と経度のどちらが先ですか？",
     "1行に「緯度,経度」の順で入れてください。GeoJSONで書き出すときは、仕様どおり「経度,緯度」の順に並べ替えます。"
     "全角の数字や全角のコンマも受け付けます。"),
]

CSS = r"""
.ma-controls{display:flex;flex-wrap:wrap;gap:.7rem;align-items:end;margin:.8rem 0}
.ma-controls label{display:block;font-weight:600}
.ma-controls button{min-height:44px}
#ma-coords{width:100%;min-height:8rem;font-family:monospace}
#ma-canvas{width:100%;height:auto;border:1px solid var(--line);border-radius:var(--radius);touch-action:none}
.ma-warn{color:#b12704;font-weight:700}
.ma-note{color:var(--sub);font-size:.92rem}
#ma-error{color:#b12704;font-weight:700}
#ma-error:empty{display:none}
#ma-geojson-text{width:100%;min-height:6rem}
"""


def _e(x):
    return html.escape(str(x), quote=True)


def register(ctx):
    def build(site):
        faq_html = "".join(f"<h3>{_e(q)}</h3><p>{_e(a)}</p>" for q, a in FAQ)
        faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
        webapp = {"@type": "WebApplication", "name": NAME, "url": f"{BASE}/{SLUG}/",
                  "applicationCategory": "UtilitiesApplication",
                  "operatingSystem": "Any (web browser)", "inLanguage": "ja",
                  "description": DESC, "browserRequirements": "JavaScript が必要",
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        links = "".join(
            f'<li><a href="/{s}/"><strong>{_e(n)}</strong><span>{_e(d)}</span></a></li>'
            for s, n, d in LINKS)
        body = f"""<h1>座標入力で面積・距離を測る（㎡・坪・畝・反）</h1>
<p>土地や畑の面積、道のりの距離を、緯度・経度の手入力から計算します。面積は㎡・a・haに加えて、坪・畝・反でも表示します。<strong>このツールは地図タイルを読み込まず、現在地の取得もしません。</strong>座標を入力欄に貼り付けるか、模式図の上で点を打って測る作りにしています。入力した座標はこの端末のブラウザの中だけで計算し、外部へは送りません。</p>
<style>{CSS}</style>
<fieldset>
<legend>測るもの</legend>
<label><input type="radio" name="ma-mode" value="area" checked> 面積（点を囲む）</label>
<label><input type="radio" name="ma-mode" value="distance"> 距離（点をなぞる）</label>
</fieldset>
<label for="ma-coords">座標（1行に1点、「緯度,経度」の順。最大500点）</label>
<textarea id="ma-coords">{EXAMPLE}</textarea>
<p class="ma-note">上の4点は例です。緯度・経度の幅が0.001度ずつの長方形で、面積は約10,128㎡になります。</p>
<p id="ma-error" role="alert"></p>
<div class="ma-controls">
<button type="button" id="ma-apply">座標を反映して測る</button>
<button type="button" id="ma-undo">1点戻す</button>
<button type="button" id="ma-clear">全部消す</button>
<button type="button" id="ma-png">模式図を画像で保存</button>
<button type="button" id="ma-geojson">GeoJSONをコピー</button>
</div>
<canvas id="ma-canvas" width="880" height="520" aria-label="模式図。クリックまたはタップで点を追加でき、点はドラッグで動かせます"></canvas>
<div id="r" aria-live="polite"></div>
<div id="ma-geojson-wrap" hidden>
<label for="ma-geojson-text">GeoJSON（経度,緯度の順）</label>
<textarea id="ma-geojson-text" readonly></textarea>
</div>
<h2>使い方</h2>
<p>面積を測るときは、土地の外形に沿う順番で角の座標を1行ずつ入れ、「座標を反映して測る」を押します。3点以上で面積が出ます。座標が分からない場合は、まず例の座標で反映してから、模式図の上で点をドラッグしたり、クリックで点を追加したりして形を整える方法もあります。ただし模式図は実際の地図ではないので、形の確認用として使ってください。距離を測るときは「距離」を選び、通る順番に点を入れます。区間の数と徒歩の目安（1分80mとして計算）も出ます。座標は地図アプリやGPS機器で調べた値を貼り付けてください。全角の数字や全角のコンマも受け付けます。</p>
<h2>式と前提</h2>
<p>面積は、地球の形をWGS84（世界測地系）の楕円体として、頂点を基準点の周りの平面に写してから多角形の面積を計算しています。範囲が広いほど写し方の誤差が出るため、緯度・経度の幅が5度を超える場合は面積を表示しません。距離は楕円体上の最短距離（Vincentyの逆解法）で計算し、収束しない場合は球の式に切り替えます。単位の換算は、1坪＝400÷121㎡（約3.306㎡）、1畝＝30坪、1反＝300坪、1a＝100㎡、1ha＝10,000㎡です。坪・畝・反は参考表示で、取引や証明には法定計量単位が使われます。入力する座標は、世界測地系（WGS84）または日本測地系2011の緯度・経度を想定しています。古い日本測地系（Tokyo Datum）の座標を入れると、場所がずれて計算されます。</p>
<h2>単位の早見表</h2>
<div class="twrap"><table>
<thead><tr><th>単位</th><th>㎡</th><th>坪</th></tr></thead>
<tbody>
<tr><td>1坪</td><td>約3.306</td><td>1</td></tr>
<tr><td>1畝</td><td>約99.17</td><td>30</td></tr>
<tr><td>1反</td><td>約991.7</td><td>300</td></tr>
<tr><td>1a</td><td>100</td><td>約30.25</td></tr>
<tr><td>1ha</td><td>10,000</td><td>約3,025</td></tr>
</tbody></table></div>
<h2>具体例</h2>
<h3>例1: 0.001度四方の長方形</h3>
<p>緯度35度付近で、緯度・経度とも0.001度ずつの長方形（初期表示の例）は、面積が約10,128㎡、坪では約3,064坪、畝では約102畝、反では約10.2反、周囲は約404mです。1反が約992㎡なので、10反で約1haになることが分かります。</p>
<h3>例2: 100m四方に近い区画</h3>
<p>同じ緯度で緯度の幅を約0.0009度、経度の幅を約0.0011度にすると、1辺が約100mの正方形に近くなり、面積は約10,000㎡（1ha）です。畑の区画を反で数えるときは、表示された反の値を目安にしてください。</p>
<h2>よくある質問</h2>
<div class="faq">{faq_html}</div>
<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>
<h2>出典</h2>
<p>楕円体の定義値は、米国国家地理空間情報局（NGA）のWGS84（長半径6,378,137m、扁平率の逆数298.257223563）を使っています（<a href="{NGA_URL}" rel="noopener" target="_blank">NGA</a>、確認日 {OBTAINED}）。坪の換算は、1尺＝10÷33m、1坪＝6尺四方という度量衡法以来の定義（400÷121㎡）によります。徒歩の目安（1分80m）の一次資料は確認できていないため、参考値として表示しています。</p>
<h2>注意書き</h2>
<p>参考値です。登記簿の面積や測量の成果とは一致しません。売買・申請・境界の判断には使えません。入力座標の精度（小数点以下の桁数）によって、結果は変わります。緯度・経度の小数第5位は約1m、第6位は約0.1mの違いにあたります。</p>
<h2>あわせて使うツール</h2>
<ul class="cards">{links}</ul>
<script src="geo.js" defer></script>
<script src="app.js" defer></script>
<noscript><p>このツールの利用にはJavaScriptが必要です。</p></noscript>"""
        return {
            "index.html": ctx["page"](site, NAME, DESC, body, "",
                                      jsonld=webapp, hub=HUB, full_title=TITLE),
            "geo.js": (DATA / "geo.js").read_text(encoding="utf-8"),
            "app.js": (DATA / "app.js").read_text(encoding="utf-8"),
        }

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": f"NGA WGS84の定義値、度量衡法以来の坪の換算（確認日 {OBTAINED}）",
            "licence": "入力は端末内だけで処理。地図タイル・現在地は不使用",
            "note": "参考値です。登記簿の面積や測量の成果とは一致しません。"}
    short = (NAME, "緯度・経度を手入力するか模式図に点を打つと、囲んだ土地の面積を㎡・坪・畝・反で表示します。なぞった線の距離と徒歩の目安も出ます。座標は送信しません。")
    return [site], {SLUG: short}
