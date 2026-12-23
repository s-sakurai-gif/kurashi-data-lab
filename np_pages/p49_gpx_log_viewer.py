"""No.49 登山・ランのログ（GPX）を分析（/gpx-log-viewer/）。

解析は np_data/p49/core.js（距離計算は np_data/p47/geo.js を同梱）、画面は app.js。
ファイルは端末内だけで読み、地図は表示しない。
"""
import html
import json
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p49"
GEO = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p47" / "geo.js"
SLUG = "gpx-log-viewer"
NAME = "登山・ランのログ（GPX）を分析"
TITLE = "GPXログ分析｜距離・累積標高・ペースと区間表 | くらしデータラボ"
DESC = ("GPXファイルを選ぶと、距離・累積の登りと下り・移動時間・平均ペース・区間表と標高グラフを"
        "端末内だけで計算します。地図は表示せず、ファイルは送信しません。")
HUB = "travel"
BASE = "https://kurashidatalab.com"
GPX_URL = "https://www.topografix.com/GPX/1/1/gpx.xsd"
OBTAINED = "2026-12-24"

LINKS = [
    ("hiking-time", "登山の所要時間", "距離と高低差から時間を出す"),
    ("marathon-pace", "マラソンのペース計算", "目標タイムからペースを出す"),
    ("hyakumeizan", "日本百名山一覧", "百名山の標高と場所の一覧"),
    ("weekly-weather", "週間天気", "1週間の天気予報"),
]

FAQ = [
    ("GPXファイルはどこかに送られますか？",
     "送られません。ファイルはこの端末のブラウザの中だけで読み、計算も端末内で行います。"
     "地図も表示しないので、記録した場所が外に出ることはありません。"),
    ("累積標高がアプリの表示と違うのはなぜですか？",
     "標高の記録には細かい揺れ（ノイズ）があり、そのまま足すと登りも下りも大きく出ます。"
     "このツールは中央値でならしてから、小さな上下を数えない方法で合計します。平滑化の強さを変えると値も変わります。"
     "平滑化なしの合計もあわせて表示するので、差の大きさを確認できます。"),
    ("FITやTCXのファイルは読めますか？",
     "読めません。GPX形式のファイルだけに対応しています。時計やアプリの設定でGPXとして書き出してから選んでください。"),
    ("移動時間と経過時間の違いは何ですか？",
     "経過時間は記録の最初から最後まで、移動時間は速さが設定値（初期値0.5m/s）以上の区間だけを足した時間です。"
     "休憩時間は経過時間から移動時間を引いた値です。記録が途切れた区間は、どちらにも入れません。"),
    ("コースタイムの計画との比較は何の式ですか？",
     "歩行時間（時）＝距離km÷4＋登りm÷600＋下りm÷1200という自前の目安の式です。"
     "公式のコースタイムとは別物で、体力や安全の判断には使えません。"),
]

CSS = r"""
.gx-field{margin:.6rem 0}
.gx-field label{display:block;font-weight:600;margin:.1rem 0}
.gx-field input,.gx-field select{min-height:44px;max-width:100%}
#gx-drop{border:2px dashed var(--line);border-radius:var(--radius);padding:1.2rem;text-align:center;margin:.8rem 0}
#gx-drop.gx-over{background:#eef4fb}
.gx-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:.6rem;margin:.8rem 0}
.gx-card{border:1px solid var(--line);border-radius:var(--radius);padding:.6rem .8rem}
.gx-card span{display:block;color:var(--sub);font-size:.9rem}
.gx-card strong{font-size:1.15rem}
.gx-note{color:var(--sub);font-size:.92rem}
.gx-btns{display:flex;flex-wrap:wrap;gap:.6rem;margin:.8rem 0}
.gx-btns button{min-height:44px}
#gx-error{color:#b12704;font-weight:700}
#gx-error:empty{display:none}
#gx-chart{width:100%;height:auto;border:1px solid var(--line);border-radius:var(--radius)}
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
                  "applicationCategory": "HealthApplication",
                  "operatingSystem": "Any (web browser)", "inLanguage": "ja",
                  "description": DESC, "browserRequirements": "JavaScript が必要",
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        links = "".join(
            f'<li><a href="/{s}/"><strong>{_e(n)}</strong><span>{_e(d)}</span></a></li>'
            for s, n, d in LINKS)
        body = f"""<h1>登山・ランのログ（GPX）を分析</h1>
<p>GPS時計やアプリで記録したGPXファイルを選ぶと、距離・累積の登りと下り・最高点と最低点・経過時間と移動時間・平均ペース・区間表・標高グラフを計算します。ファイルはこの端末のブラウザの中だけで読みます。<strong>地図は表示しません。</strong>記録した場所を外部の地図サービスに送らないための作りです。</p>
<style>{CSS}</style>
<p id="gx-error" role="alert"></p>
<div id="gx-drop">
<p>GPXファイルをここにドラッグ＆ドロップ（20MBまで）</p>
<label for="gx-file">またはファイルを選ぶ</label>
<input id="gx-file" type="file" accept=".gpx,application/gpx+xml">
<p class="gx-note">FIT・TCX形式は読めません。GPXとして書き出したファイルを選んでください。</p>
</div>
<div class="gx-field"><label for="gx-activity">活動の種類（外れ値の上限が変わります）</label>
<select id="gx-activity"><option value="walk">歩く・登山</option>
<option value="run">ラン</option><option value="bike">自転車</option></select></div>
<div class="gx-field"><label for="gx-smooth">標高の平滑化</label>
<select id="gx-smooth"><option value="0">なし</option><option value="2">弱（2m）</option>
<option value="3" selected>標準（3m）</option><option value="5">強（5m）</option>
<option value="10">とても強（10m）</option></select></div>
<div class="gx-field"><label for="gx-seglen">区間の長さ</label>
<select id="gx-seglen"><option value="100">100m</option><option value="250">250m</option>
<option value="500" selected>500m</option><option value="1000">1km</option></select></div>
<div class="gx-field"><label for="gx-rest">止まっているとみなす速さの上限（m/s）</label>
<input id="gx-rest" type="number" min="0" max="5" step="0.1" value="0.5"></div>
<div class="gx-field"><label for="gx-gap">記録の途切れとみなす間隔（秒）</label>
<input id="gx-gap" type="number" min="10" max="86400" step="10" value="600"></div>
<div class="gx-field"><label for="gx-restpct">計画の休憩割合（%）</label>
<input id="gx-restpct" type="number" min="0" max="200" step="1" value="20"></div>
<div class="gx-field"><label for="gx-plantotal">自分の計画の合計（分・任意）</label>
<input id="gx-plantotal" type="number" min="0" step="1"></div>
<div class="gx-field"><label for="gx-targetpace">目標ペース（秒/km・任意）</label>
<input id="gx-targetpace" type="number" min="0" step="1"></div>
<div id="r" aria-live="polite"><p>GPXファイルを選ぶと、ここに結果が出ます。</p></div>
<div class="gx-btns">
<button type="button" id="gx-csv">区間表をCSVで保存</button>
<button type="button" id="gx-png">標高グラフを画像で保存</button>
</div>
<h2>使い方</h2>
<p>GPXファイルをドラッグ＆ドロップするか、「ファイルを選ぶ」から選んでください。結果はその場で表示されます。活動の種類・平滑化・区間の長さなどを変えると、読み込んだ記録のまま計算し直します。標高グラフは、線の色が勾配の区分（急な登り・登り・平ら・下り・急な下り）を表します。グラフをタップするか、グラフにフォーカスして左右の矢印キーを押すと、その位置の距離と標高が表示されます。区間表はCSV、グラフは画像として保存できます。</p>
<h2>式と前提</h2>
<p>距離は、記録点の間を楕円体（WGS84）上の距離として足し上げます。セグメントのつなぎ目と、記録が途切れた区間（初期値600秒超）の距離は足しません。速さが活動ごとの上限（歩く6m/s、ラン10m/s、自転車25m/s）を超える区間は、位置の飛びとして除き、件数を表示します。累積の登りと下りは、標高を5点の移動中央値でならしてから、しきい値（標準3m）以上の上下だけを数える方法で合計します。しきい値を大きくすると合計は小さくなります。移動時間は、速さが設定値以上の区間の時間の合計です。区間表は、選んだ長さごとに境界を線形補間して切り分け、最後の余りが区間の2割未満なら直前の区間に合流させます。勾配の区分（平ら±3%未満など）は自前の目安です。計画との比較は、歩行時間（時）＝距離km÷4＋登りm÷600＋下りm÷1200という自前の目安の式で、公式のコースタイムとは別物です。</p>
<h2>具体例</h2>
<h3>例1: 直線1kmの記録</h3>
<p>緯度35度で経度方向に0.0122度、11点を10秒間隔で記録した例では、距離は約1,109m、経過時間は100秒、平均ペースは約9分01秒/kmになります。標高が100mから200mまで一定に上がる記録なら、累積の登りは100m、下りは0mです。</p>
<h3>例2: 標高の揺れがある記録</h3>
<p>平らな道でも、標高の記録が上下に1〜2m揺れると、平滑化なしの合計では登りと下りがそれぞれ数十mになることがあります。標準（3m）の平滑化では、その揺れは数えられず、合計は小さくなります。結果画面には平滑化なしの合計も出すので、差を見て強さを選んでください。</p>
<h2>よくある質問</h2>
<div class="faq">{faq_html}</div>
<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>
<h2>出典</h2>
<p>GPXはTopoGrafixが定めたXML形式で、現行は1.1です。緯度・経度はWGS84の度、標高はメートル、時刻はUTCで記録されます（<a href="{GPX_URL}" rel="noopener" target="_blank">GPX 1.1 スキーマ</a>、確認日 {OBTAINED}）。勾配の区分、平滑化のしきい値、コースタイムの目安式は自前の仮置きです。</p>
<h2>注意書き</h2>
<p>この分析は記録の振り返り用です。山行の計画や安全の判断には、公式の地図やコースタイム、最新の気象情報を使ってください。記録の精度は機器や受信状態で変わり、距離や標高は実際の値と異なることがあります。</p>
<h2>あわせて使うツール</h2>
<ul class="cards">{links}</ul>
<script src="geo.js" defer></script>
<script src="core.js" defer></script>
<script src="app.js" defer></script>
<noscript><p>このツールの利用にはJavaScriptが必要です。</p></noscript>"""
        return {
            "index.html": ctx["page"](site, NAME, DESC, body, "",
                                      jsonld=webapp, hub=HUB, full_title=TITLE),
            "geo.js": GEO.read_text(encoding="utf-8"),
            "core.js": (DATA / "core.js").read_text(encoding="utf-8"),
            "app.js": (DATA / "app.js").read_text(encoding="utf-8"),
        }

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": f"GPX 1.1（TopoGrafix）の形式（確認日 {OBTAINED}）。勾配区分・目安式は自前の仮置き",
            "licence": "ファイルは端末内だけで処理。地図は表示しない",
            "note": "記録の振り返り用です。計画や安全の判断には公式の地図・コースタイムを使ってください。"}
    short = (NAME, "GPXファイルを選ぶと、距離・累積の登りと下り・移動時間・平均ペース・区間表と標高グラフを端末内だけで計算します。地図は表示せず、ファイルは送信しません。")
    return [site], {SLUG: short}
