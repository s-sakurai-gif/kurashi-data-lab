"""No.24 家具が搬入できる？ドア・階段・廊下の判定（/furniture-delivery-fit/）。

計算は np_data/p24/calc.js、画面は app.js。ライブラリなし。
出典は np_data/p24/SOURCES.md。アフィリエイトリンクは書かない。
"""
import json
import pathlib
import re

SLUG = "furniture-delivery-fit"
NAME = "家具が搬入できる？ドア・階段・廊下の判定"
H1 = "家具が搬入できる？ドア・階段・廊下の判定"
TITLE = "家具が搬入できるか判定｜ドア・廊下の曲がり角・階段・エレベーター｜くらしデータラボ"
DESC = ("家具の寸法と、ドア・廊下の曲がり角・階段・エレベーターの寸法を入れると、"
        "傾けて通す場合も含めて搬入できるか判定。余裕や不足のcm数も表示します。"
        "入力は端末の外へ送りません。")
HUB = "living"
DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p24"

FAQ = [
    ("判定が○なら、搬入できると考えてよいですか？",
     "保証ではありません。この判定は、家具を直方体として、平らな床で回す・開口部で傾ける動きだけを"
     "計算しています。持ち上げて傾ける動き、取っ手や脚の出っ張り、壁の傷を避けるための余裕は"
     "含みません。「余裕」の入力（初期値2cm）を大きめにし、△（ぎりぎり）の場合は搬入業者に"
     "相談してください。"),
    ("ドアの有効幅はどう測りますか？",
     "ドアを開けた状態で、ドアの厚みや取っ手を除いた、実際に通れる幅を測ってください。"
     "開口部の枠の内側の寸法ではなく、通れる部分の最小の幅と高さです。"
     "玄関ドアでは、ドアを開けた角度によって有効幅が変わる場合があります。"),
    ("曲がり角で「運べる最大の高さ」とは何ですか？",
     "廊下の天井や梁までの高さのうち、家具を縦にして運べる上限です。"
     "家具の3つの寸法のうち、この高さ以下のものを縦方向に選んで判定します。"
     "天井が低かったり、照明や梁があったりする場合は、その分を引いて入れてください。"),
    ("分解できる家具や、窓からの搬入は判定できますか？",
     "できません。分解、窓搬入、クレーン（吊り上げ）は対象外です。"
     "分解できる場合は、分解後の部品ごとに判定してください。"
     "窓やベランダからの搬入は、搬入業者に相談してください。"),
    ("プリセットの寸法は実在の商品ですか？",
     "入力例であり、特定商品の実寸ではありません。3人掛けソファ200×90×85cmなど、"
     "よくある大きさの例として置いています。購入前には、商品の実寸（梱包寸法も含む）を"
     "販売店で確かめて、その数値で判定してください。"),
]

CSS = r"""
.ff-form fieldset{border:1px solid var(--line);border-radius:var(--radius);margin:.9rem 0;padding:.6rem .9rem .9rem}
.ff-form legend{font-weight:700;padding:0 .4rem}
.ff-field{margin:.55rem 0}
.ff-field>label{display:block}
.ff-inline{display:inline-block;margin-right:.9rem;font-weight:600}
.ff-inline input{width:auto}
.ff-note{color:var(--sub);font-size:.92rem}
#err{color:#a12622;font-weight:700}
.ff-card{border:1px solid var(--line);border-radius:var(--radius);padding:.6rem .9rem;margin:.9rem 0}
.ff-verdict{font-size:1.15rem;font-weight:800}
.ff-ok{color:#1d6b3c}.ff-warn{color:#9a6200}.ff-ng{color:#a12622}
"""


def _body(esc):
    faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
    return f"""<style>{CSS}</style>
<h1>{esc(H1)}</h1>
<p>家具の寸法と、経路にあるドア・廊下の曲がり角・階段・エレベーターの寸法を入れると、傾けて通す場合も含めて搬入できるかを判定します。結果は部品ごとに「○通れます／△ぎりぎり／×通れません」と、余裕や不足のcm数で表示します。プリセットの寸法は入力例で、特定商品の実寸ではありません。</p>
<form class="ff-form" id="ff-form" onsubmit="return false" novalidate>
<fieldset><legend>家具の寸法（cm）</legend>
<div class="ff-field"><label for="ff-preset">プリセット（入力例）</label>
<select id="ff-preset"><option value="">選ぶと寸法が入ります</option><option value="sofa">3人掛けソファ 200×90×85</option><option value="fridge">冷蔵庫 60×70×180</option><option value="mattress">シングルベッドのマットレス 195×97×25</option><option value="shelf">本棚 80×30×180</option></select></div>
<div class="ff-field"><label for="ff-d1">寸法1（cm）</label><input id="ff-d1" type="number" step="0.5" value="200">
<label for="ff-d2">寸法2（cm）</label><input id="ff-d2" type="number" step="0.5" value="90">
<label for="ff-d3">寸法3（cm）</label><input id="ff-d3" type="number" step="0.5" value="85">
<label for="ff-margin">余裕（cm、片側。各寸法に余裕×2を足して判定）</label><input id="ff-margin" type="number" step="0.5" value="2"></div>
</fieldset>
<fieldset><legend>A. ドア・開口部</legend>
<div class="ff-field"><label class="ff-inline"><input type="checkbox" id="ff-use-door" checked> 経路にある</label></div>
<div class="ff-field"><label for="ff-door-w">有効幅（cm）</label><input id="ff-door-w" type="number" step="0.5" value="80">
<label for="ff-door-h">有効高さ（cm）</label><input id="ff-door-h" type="number" step="0.5" value="200"></div>
</fieldset>
<fieldset><legend>B. 直角の曲がり角</legend>
<div class="ff-field"><label class="ff-inline"><input type="checkbox" id="ff-use-corner" checked> 経路にある</label></div>
<div class="ff-field"><label for="ff-corner-a">手前の廊下幅（cm）</label><input id="ff-corner-a" type="number" step="0.5" value="90">
<label for="ff-corner-b">先の廊下幅（cm）</label><input id="ff-corner-b" type="number" step="0.5" value="90">
<label for="ff-corner-vmax">運べる最大の高さ（cm）</label><input id="ff-corner-vmax" type="number" step="1" value="230"></div>
</fieldset>
<fieldset><legend>C. 階段</legend>
<div class="ff-field"><label class="ff-inline"><input type="checkbox" id="ff-use-stairs"> 経路にある</label>
<label class="ff-inline"><input type="checkbox" id="ff-stairs-corner"> 階段に直角の曲がりがある</label></div>
<div class="ff-field"><label for="ff-stairs-w">階段の幅（cm）</label><input id="ff-stairs-w" type="number" step="0.5" value="80">
<label for="ff-stairs-rise">蹴上げ（cm）</label><input id="ff-stairs-rise" type="number" step="0.5" value="18">
<label for="ff-stairs-run">踏面（cm）</label><input id="ff-stairs-run" type="number" step="0.5" value="24">
<label for="ff-stairs-head">頭上の高さ（cm、段の先端から垂直に測る）</label><input id="ff-stairs-head" type="number" step="1" value="200"></div>
</fieldset>
<fieldset><legend>D. エレベーター</legend>
<div class="ff-field"><label class="ff-inline"><input type="checkbox" id="ff-use-elev"> 経路にある</label></div>
<div class="ff-field"><label for="ff-elev-w">かごの幅（cm）</label><input id="ff-elev-w" type="number" step="1" value="110">
<label for="ff-elev-d">かごの奥行（cm）</label><input id="ff-elev-d" type="number" step="1" value="140">
<label for="ff-elev-h">かごの高さ（cm）</label><input id="ff-elev-h" type="number" step="1" value="220">
<label for="ff-elev-door-w">出入口の幅（cm）</label><input id="ff-elev-door-w" type="number" step="0.5" value="80">
<label for="ff-elev-door-h">出入口の高さ（cm）</label><input id="ff-elev-door-h" type="number" step="0.5" value="210"></div>
</fieldset>
<p><button type="button" id="ff-run">判定する</button>
<button type="button" id="ff-reset">初期値に戻す</button></p>
<p class="ff-note">このページのプログラムは入力を送信しません。判定はブラウザの中で行います。</p>
</form>
<div id="err" role="alert"></div>
<div id="r" aria-live="polite"></div>
<noscript><p>このツールの利用にはJavaScriptが必要です。</p></noscript>
<h2>使い方</h2>
<ol>
<li>家具の3つの寸法（cm）を入れます。向きは問いません。梱包されたまま運ぶ場合は、梱包寸法で判定してください。</li>
<li>「余裕」は、壁や家具を傷つけないための隙間です。片側の値で、各寸法に余裕×2が足されます。初期値は2cmです。</li>
<li>経路にある部品（ドア、曲がり角、階段、エレベーター）にチェックを入れ、それぞれの寸法を実測して入れます。</li>
<li>「判定する」を押すと、総合判定と部品ごとの結果・図が出ます。×の場合は「あと何cm」が表示されます。</li>
</ol>
<h2>式と前提</h2>
<p>家具は直方体として扱います。開口部の判定では、進行方向の寸法を3通り選び、残りの断面（長方形）が開口部（長方形）を、傾けてよい条件で通るかを見ます。断面の辺をp≥q、開口部の辺をa≥bとすると、まっすぐ通る場合はp≤aかつq≤bです。傾ける場合は、((a+b)/(p+q))²＋((a−b)/(p−q))²≥2 のときに通ります。余裕と不足は、開口部の幅と高さを同じ量だけ変えたときに通るようになる境目から求めます。</p>
<p>曲がり角の判定では、家具の1つの寸法を縦にし、床面の長さLと厚みtで考えます。回さずに通る場合と、回しながら通す場合の両方を見ます。回す場合に通せる最大の長さは、手前の廊下幅a・先の廊下幅b・厚みtから、角度θについて (a·cosθ＋b·sinθ−t)/(sinθ·cosθ) の最小値として求めます。階段は、勾配の角度から斜面に垂直な高さを求め、その高さと階段の幅を開口部として判定します。エレベーターは、出入口の判定と、かごの中に収まるかの判定の両方を行います。</p>
<p>区分は、通れて余裕3cm以上が○、通れるが余裕3cm未満が△、通れない場合が×です。3cmという境目は仮の目安です。持ち上げて傾ける動き、分解、窓搬入、クレーンは対象外です。取っ手・脚・背もたれの出っ張りは、寸法に含めて入れてください。</p>
<h2>具体例</h2>
<h3>例1: 3人掛けソファとドア80×200cm</h3>
<p>200×90×85cmのソファを、余裕0cmでドア（有効幅80cm・高さ200cm）に通す判定では×で、「あと約5.0cm」です。断面90×85cmが幅80cmに収まらないためです。余裕2cm（204×94×89cmとして判定）では、あと約9.0cmになります。ドアが90cm幅なら通る計算です。実際のソファは背もたれや脚の形で通し方が変わるため、△や×の場合は販売店や搬入業者に相談してください。</p>
<h3>例2: 冷蔵庫と階段</h3>
<p>60×70×180cmの冷蔵庫を、幅80cm・蹴上げ18cm・踏面24cm・頭上200cmの階段で判定すると、勾配は約36.9度、斜面に垂直な高さは約160cmで、余裕約20cmの○です。同じ階段で上記のソファは×で、あと約5.0cmです。階段の曲がりがある場合は「階段に直角の曲がりがある」にもチェックを入れてください。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>注意書き</h2>
<ul>
<li>判定は保証ではありません。持ち上げて傾ける動き、分解、窓搬入、クレーンは対象外です。</li>
<li>寸法は実測し、梱包寸法や出っ張りを含めて入れてください。△の場合は搬入業者に相談してください。</li>
<li>このページのプログラムは入力を送信しません。</li>
</ul>
<h2>あわせて使うツール</h2>
<ul>
<li><a href="/moving-calc/">引っ越し・収納計算</a></li>
<li><a href="/curtain-size/">カーテンサイズ計算</a></li>
<li><a href="/tsubo-tatami/">坪・畳・平米換算</a></li>
<li><a href="/size-convert/">サイズ換算</a></li>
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
                  "featureList": ["ドア・曲がり角・階段・エレベーターの判定",
                                  "傾けて通す場合を含む", "余裕・不足のcm表示"]}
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
            "source": "幾何計算（自前実装）。長方形が長方形を通る判定式は仕様書の式を使用し、"
                      "角度総当たりとの一致を乱数3,000組で確認（2026-12-24）",
            "licence": "出典を表示して利用",
            "note": "判定は保証ではありません。持ち上げて傾ける動き・分解・窓搬入・クレーンは対象外です。"}
    return [site], {SLUG: (NAME, "家具の寸法から、ドア・曲がり角・階段・エレベーターを通れるか判定")}
