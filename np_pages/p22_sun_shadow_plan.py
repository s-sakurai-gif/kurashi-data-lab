"""No.22 季節ごとの日当たり・影の長さシミュレーター（/sun-shadow-plan/）。

計算は np_data/p22/calc.js（NOAA式の自前実装）、画面は app.js。
位置情報は使わない。出典は np_data/p22/SOURCES.md。アフィリエイトリンクは書かない。
"""
import json
import pathlib
import re

SLUG = "sun-shadow-plan"
NAME = "季節ごとの日当たり・影の長さシミュレーター"
H1 = "季節ごとの日当たり・影の長さシミュレーター"
TITLE = "日当たりシミュレーター 冬至・夏至の影の長さと日照時間｜くらしデータラボ"
DESC = ("場所と建物の高さ・幅・奥行・向きを入れると、春分・夏至・秋分・冬至の影の形と長さ、"
        "調べる地点の日向・日陰時間を図と表で表示。位置情報は使わず、入力は端末の外へ送りません。")
HUB = "travel"
DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p22"
NAO_URL = "https://eco.mtk.nao.ac.jp/koyomi/dni/2026/s0012.html"

FAQ = [
    ("位置情報は使いますか？",
     "使いません。場所は都道府県（庁所在地の概略座標）を選ぶか、緯度と経度を手で入力してください。"
     "端末の位置情報を読み取る機能は、このページにありません。入力した緯度経度も外部へ送信しません。"),
    ("影の長さはどう計算していますか？",
     "太陽の高度を計算し、影の長さ＝建物の高さ÷tan（高度）で求めます。影の向きは太陽の方位の反対側です。"
     "建物は底面が長方形の箱として扱い、底面の四隅と、影の分だけ平行移動した四隅を結んだ範囲を影とします。"
     "太陽位置は外部ライブラリを使わず、NOAA（米国海洋大気庁）の公開計算式に基づく自前の計算で求めています。"),
    ("日の出の時刻と、日向の集計が合わないのはなぜですか？",
     "日の出・日の入りは、太陽の中心が地平線の下0.833度に来る時刻として計算しています"
     "（太陽の見かけの大きさと大気の屈折を織り込んだ定義です）。一方、日向・日陰の集計は、"
     "初期値で太陽高度5度以上を数えます。高度が低い朝夕は、建物や地形の影響を受けやすく、"
     "影も非常に長くなるためです。最低高度は0〜20度の範囲で変更できます。"),
    ("日影規制の判定や、家の購入判断に使えますか？",
     "使えません。このツールは、周囲の建物・樹木・地形・庇を含まない単純な計算です。"
     "日影規制には測定面の高さや敷地境界からの距離など、法令で定められた条件があります。"
     "住まい選びの参考として季節の違いを見る用途にとどめ、重要な判断は専門家や公式情報で確かめてください。"),
    ("都道府県の座標は正確ですか？",
     "都道府県庁所在地の概略座標（小数第3位まで）を使っています。県内の場所によっては、"
     "日の出や影の向きが少し変わります。正確な地点で見たい場合は、「緯度経度を入力」を選び、"
     "地図で調べた緯度と経度を入れてください。座標表は、国土地理院公開データから抜粋とされる"
     "表を写したもので、一次資料での全件照合は未了です。"),
]

CSS = r"""
.ss-form fieldset{border:1px solid var(--line);border-radius:var(--radius);margin:.9rem 0;padding:.6rem .9rem .9rem}
.ss-form legend{font-weight:700;padding:0 .4rem}
.ss-field{margin:.55rem 0}
.ss-field>label{display:block}
.ss-note{color:var(--sub);font-size:.92rem}
#err{color:#a12622;font-weight:700}
#ss-canvas{width:100%;max-width:640px;height:auto;border:1px solid var(--line);border-radius:var(--radius);background:#fdfcf7}
input[type=range]{width:100%}
"""


def _body(esc):
    faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
    return f"""<style>{CSS}</style>
<h1>{esc(H1)}</h1>
<p>場所と建物の寸法を入れると、春分・夏至・秋分・冬至の影の形と長さ、調べる地点（庭や窓の位置など）の日向・日陰時間を、真上から見た図と表で表示します。時刻のスライダーを動かすと、その時刻の影が描かれます。薄い影は同じ日の8時から16時まで1時間ごとの輪郭です。位置情報は使いません。</p>
<form class="ss-form" id="ss-form" onsubmit="return false" novalidate>
<fieldset><legend>場所</legend>
<div class="ss-field"><label for="ss-place">場所（都道府県庁所在地の概略座標）</label>
<select id="ss-place"></select></div>
<div class="ss-field" id="ss-latlon" hidden>
<label for="ss-lat">緯度（24〜46）</label><input id="ss-lat" type="number" step="0.0001" value="35.6895">
<label for="ss-lon">経度（122〜154）</label><input id="ss-lon" type="number" step="0.0001" value="139.6917">
<p class="ss-note">地図で調べた緯度・経度を入れてください。このページは位置情報を読み取りません。</p></div>
</fieldset>
<fieldset><legend>建物と調べる地点</legend>
<div class="ss-field"><label for="ss-height">建物の高さ（m）</label><input id="ss-height" type="number" step="0.1" value="10">
<label for="ss-width">建物の幅・東西（m）</label><input id="ss-width" type="number" step="0.1" value="10">
<label for="ss-depth">建物の奥行・南北（m）</label><input id="ss-depth" type="number" step="0.1" value="10">
<label for="ss-rot">建物の向き（北から時計回りに何度回すか）</label><input id="ss-rot" type="number" step="1" value="0"></div>
<div class="ss-field"><label for="ss-px">調べる地点の東西位置（m、建物中心が原点、東が＋）</label><input id="ss-px" type="number" step="0.5" value="0">
<label for="ss-py">調べる地点の南北位置（m、北が＋）</label><input id="ss-py" type="number" step="0.5" value="8"></div>
</fieldset>
<fieldset><legend>日付と時刻</legend>
<div class="ss-field"><label for="ss-date">日付</label>
<select id="ss-date"><option value="shunbun">春分（3月20日）</option><option value="geshi">夏至（6月21日）</option><option value="shuubun">秋分（9月23日）</option><option value="toji" selected>冬至（12月22日）</option><option value="custom">日付を指定</option></select>
<span id="ss-custom-wrap" hidden><label for="ss-custom-date">指定日</label><input id="ss-custom-date" type="date" value="2026-12-22"></span></div>
<div class="ss-field"><label for="ss-time">時刻（日本時間）<span id="ss-time-label">12:00</span></label>
<input id="ss-time" type="range" min="0" max="1435" step="5" value="720"></div>
<div class="ss-field"><label for="ss-minalt">日向と数える最低の太陽高度（度）</label><input id="ss-minalt" type="number" step="1" value="5"></div>
</fieldset>
<p><button type="button" id="ss-run">計算する</button>
<button type="button" id="ss-save-png">図をPNGで保存</button></p>
<p class="ss-note">太陽位置は自前の計算式（NOAAの公開計算式に基づく）で求めています。外部ライブラリは使っていません。このページのプログラムは入力を送信しません。</p>
</form>
<div id="err" role="alert"></div>
<canvas id="ss-canvas" width="640" height="640" role="img" aria-label="建物と影を真上から見た図"></canvas>
<div id="r" aria-live="polite"></div>
<noscript><p>このツールの利用にはJavaScriptが必要です。</p></noscript>
<h2>使い方</h2>
<ol>
<li>場所を選びます。都道府県は庁所在地の概略座標です。正確な地点で見たい場合は「緯度経度を入力」を選んでください。</li>
<li>影を作る建物の高さ・幅・奥行・向きを入れます。隣の建物や、自分の家の影を調べる場合はその建物の寸法です。</li>
<li>調べる地点を、建物の中心から見た東西・南北の距離（m）で入れます。北側の庭なら南北位置を＋、南側なら−にします。図の赤い点がその地点です。</li>
<li>日付と時刻を選ぶと、図と結果が表示されます。「季節の比較」の表で、春分・夏至・秋分・冬至の日向時間を比べられます。</li>
</ol>
<h2>式と前提</h2>
<p>太陽の高度と方位は、NOAA（米国海洋大気庁）が公開している計算式に基づいて自前で計算しています。外部ライブラリは使っていません。方位は北を0度として東回りに表します。時刻は日本時間（UTC+9）で固定し、端末のタイムゾーン設定には依存しません。日の出・日の入りは、太陽の中心が地平線の下0.833度に来る時刻です。</p>
<p>影の長さは「建物の高さ÷tan（太陽高度）」です。たとえば高さ10mの建物で太陽高度が30度なら、影は約17.3mです。影の向きは太陽方位の反対側です。建物は底面が長方形の箱として扱い、底面の四隅と、影の分だけ平行移動した四隅を結んだ範囲を影とします。屋根の形、庇、ベランダは含みません。周囲の建物・樹木・地形も含みません。</p>
<p>調べる地点の日向・日陰時間は、0時から24時まで5分刻みで太陽位置を計算し、高度が最低高度（初期値5度）以上で、地点が影の範囲の外なら日向、内側なら日陰として数えます。5分刻みのため、境界の前後で±5分程度の誤差があります。春分・夏至・秋分・冬至の代表日は、2026年の3月20日・6月21日・9月23日・12月22日に固定しています。年によって実際の節気の日は前後します。</p>
<h2>具体例</h2>
<h3>例1: 東京・高さ10mの建物の北側8mの地点</h3>
<p>初期値のまま（東京、建物は高さ10m・幅10m・奥行10m、地点は北に8m）で冬至を見ると、地点は日向0分・日陰約8時間35分です。冬は太陽が南の低い位置を通り、影が北へ長く伸びるためです。同じ地点でも夏至は日向約13時間30分になります。季節の比較表で、この差を確かめられます。</p>
<h3>例2: 南側と東側の違い</h3>
<p>調べる地点を南に8m（南北位置−8）にすると、冬至でも日向約8時間35分です。東に8m（東西位置＋8）の地点は、冬至で日向約6時間20分・日陰約2時間15分です。午前中は建物の影に入り、昼過ぎから日が当たります。建物の向きを45度に回すと、東側の地点の冬至の日向は約7時間50分に増えます。向きと地点を変えて比べてください。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>太陽位置の計算式は、NOAA（米国海洋大気庁）が公開している太陽位置計算の式に基づきます。計算の照合として、札幌（北緯43.0667度・東経141.3500度）の2026年12月22日の日の出・南中・日の入りが、国立天文台「<a href="{NAO_URL}" target="_blank" rel="noopener">暦計算室</a>」の公表値（日の出7時3分、南中11時33分・高度23.5度、日の入り16時3分）と一致することを確認しました（2026年12月24日確認）。都道府県庁所在地の座標は、国土地理院公開データから抜粋とされる表を写した概略座標で、一次資料での全件照合は未了です。</p>
<h2>注意書き</h2>
<ul>
<li>周囲の建物・樹木・地形・庇は含みません。実際の日当たりは現地の条件で変わります。</li>
<li>日影規制の判定や不動産の判断には使えません。</li>
<li>このページは位置情報を使いません。プログラムは入力を送信しません。</li>
</ul>
<h2>あわせて使うツール</h2>
<ul>
<li><a href="/star-sky/">星空・月齢カレンダー</a></li>
<li><a href="/sekki-calendar/">二十四節気カレンダー</a></li>
<li><a href="/garden/">家庭菜園カレンダー</a></li>
<li><a href="/lumen-tatami/">部屋の明るさ・畳数換算</a></li>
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
                  "featureList": ["季節ごとの影の図", "地点の日向・日陰時間",
                                  "日の出・南中・日の入り", "位置情報不使用"]}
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
                "app.js": (DATA / "app.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "太陽位置はNOAAの公開計算式に基づく自前実装。"
                      "札幌の日の出等を国立天文台暦計算室の公表値と照合（2026-12-24確認）。"
                      "都道府県座標は概略値（一次資料での全件照合は未了）",
            "licence": "出典を表示して利用",
            "note": "周囲の建物・樹木・地形は含みません。日影規制の判定や不動産の判断には使えません。"}
    return [site], {SLUG: (NAME, "建物の寸法と場所から、季節ごとの影の長さと地点の日向時間を図で表示")}
