"""No.37 木材・合板の規格サイズ早見表（/lumber-plywood-size-chart/）。

仕様書 batch-08 No.37 の実装。データ正本は np_data/p37/lumber.json
（JAS表1・合板標準寸法・気乾密度を一次資料から写し、未確認は明記）。
"""
import json
import pathlib

SLUG = "lumber-plywood-size-chart"
NAME = "木材・合板の規格サイズ早見表（2×4・サブロク・厚み・重さ）"
TITLE = "2×4材・合板の規格サイズ早見表｜サブロク・シハチ・厚みと重さの目安 | くらしデータラボ"
DESC = ("2×4材（204）の実寸38×89mm、サブロク910×1820mm・シハチ1220×2440mmなど"
        "木材と合板の規格サイズを一覧に。材積と重さの目安、積載量との比較も計算できます。")
HUB = "living"
DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p37"
JAS_URL = "https://www.maff.go.jp/j/jas/jas_kikaku/pdf/kikaku_46_270309-2.pdf"
PLY_URL = "https://www.jpic-ew.net/info/pdf/pamph03.pdf"
DENSITY_URL = "https://committees.jsce.or.jp/mokuzai/system/files/007.pdf"

FAQ = [
    ("2×4の実際の寸法はどれくらいですか？",
     "乾燥材で厚さ38mm×幅89mmです。呼びの2×4インチは50.8×101.6mmで、"
     "乾燥と仕上げ加工で小さくなります。未乾燥材の規定寸法は40×90mmです。"),
    ("サブロクとシハチの違いは何ですか？",
     "サブロクは910×1820mm（3尺×6尺）、シハチは1220×2440mm（4フィート×8フィート）です。"
     "サブロクは尺基準、シハチはフィート基準の寸法です。"),
    ("合板1枚の重さはどれくらいですか？",
     "12mm厚のサブロクで約11kgです（密度0.55 g/cm³で計算した目安）。"
     "厚み・樹種・含水率で変わるため、計算欄で条件を変えて確かめてください。"),
    ("コンパネとは何ですか？",
     "コンクリート型枠用の合板で、900×1800mmの寸法が標準寸法の表にあります。"
     "12mm厚が一般的とされますが、その点は一次資料で確認できていないため未確認としています。"),
    ("軽トラに積める重さはどれくらいですか？",
     "軽貨物自動車の最大積載量は350kgが上限とされます。ご自身の車の値は車検証で確認してください。"
     "荷台の寸法は車種で違うため、重さだけでなく長さと幅も確かめてください。"),
]

TOOLS = [
    ("diy-calc", "DIY計算ツール集"),
    ("tsubo-tatami", "坪・畳・㎡の換算"),
    ("unit-convert", "汎用単位換算"),
    ("moving-calc", "引っ越し・収納計算"),
    ("curtain-size", "カーテンサイズ計算"),
    ("paper-envelope", "紙・封筒サイズ早見"),
]

CSS = r"""
.tool{border:1px solid var(--line);border-radius:var(--radius);padding:1rem;margin:1rem 0;background:#f7f9f9}
.err{color:#b12704;font-size:.9rem;margin:.2rem 0}
.note{color:var(--sub);font-size:.9rem}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(12rem,1fr));gap:.6rem 1rem}
.grid label{display:block;font-size:.92rem}
.grid input,.grid select{width:100%;min-height:44px;box-sizing:border-box}
.check{display:flex;gap:.5rem;align-items:center;margin:.5rem 0}
.check input{width:1.3rem;height:1.3rem;flex:none}
.tabs{display:flex;gap:.5rem;flex-wrap:wrap;margin:.8rem 0}
.tabs button{min-height:44px}
.tabs button[aria-selected=true]{font-weight:700;text-decoration:underline}
#tbl-lumber tbody tr{cursor:pointer}
@media (prefers-color-scheme:dark){.tool{background:#1d242c}}
"""


def _tables(esc, data):
    lumber_rows = "".join(
        f'<tr tabindex="0" data-spec="{esc(r["spec"])}"><td>{esc(r["call"])}</td>'
        f'<td>{esc(r["spec"])}</td><td>{r["t"]}×{r["w"]}</td>'
        f'<td>{r["t"] * r["w"] / 100:.2f}</td>'
        f'<td>{(str(r["green_t"]) + "×" + str(r["green_w"])) if r["green_t"] else "—"}</td>'
        f'<td>{esc(r["note"])}</td></tr>' for r in data["lumber"])
    ply_rows = "".join(
        f'<tr><td>{esc(r["name"])}</td><td>{r["w"]}×{r["l"]}</td><td>{esc(r["conv"])}</td>'
        f'<td>{r["w"] * r["l"] / 1e6:.4f}</td><td>{esc(r["note"])}</td></tr>'
        for r in data["plywood_sizes"])
    thick_rows = "".join(
        f'<tr><td>{r["t"]}</td><td>{esc(r["use"])}</td><td>{r["t"] / 12:.2f}</td></tr>'
        for r in data["plywood_thickness"])
    return f"""
<div class="tabs" role="tablist">
<button type="button" role="tab" data-tab="panel-lumber" data-tab-name="lumber" aria-selected="true">角材・板（製材）</button>
<button type="button" role="tab" data-tab="panel-ply-size" data-tab-name="ply_size" aria-selected="false">合板のサイズ</button>
<button type="button" role="tab" data-tab="panel-ply-t" data-tab-name="ply_t" aria-selected="false">合板の厚み</button>
</div>
<div id="panel-lumber">
<div class="twrap"><table id="tbl-lumber"><thead><tr><th>呼び</th><th>寸法型式</th>
<th>乾燥材の実寸（厚×幅 mm）</th><th>断面積（cm²）</th><th>未乾燥材（参考）</th><th>備考</th></tr></thead>
<tbody>{lumber_rows}</tbody></table></div>
<p class="note">行を押すと、下の計算欄の寸法型式が選ばれます。乾燥材・未乾燥材の区別は含水率によるもので、実際の寸法は現物で確かめてください。</p>
</div>
<div id="panel-ply-size">
<div class="twrap"><table id="tbl-ply-size"><thead><tr><th>呼び名</th><th>寸法（mm）</th>
<th>尺・フィート換算</th><th>面積（㎡）</th><th>備考</th></tr></thead>
<tbody>{ply_rows}</tbody></table></div>
</div>
<div id="panel-ply-t">
<div class="twrap"><table id="tbl-ply-t"><thead><tr><th>厚み（mm）</th><th>使われ方の目安</th>
<th>12mmを1.00とした重さの比</th></tr></thead><tbody>{thick_rows}</tbody></table></div>
<p class="note">代表的な厚みの一覧で、他の厚みもあります（構造用合板の標準寸法には7.5mmや28mmなども含まれます）。使われ方の目安は一般的な傾向で、公的資料との照合は未確認です。</p>
</div>
"""


def _body(esc, data):
    faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
    tools = "".join(f'<li><a href="/{s}/">{esc(n)}</a></li>' for s, n in TOOLS)
    spec_options = "".join(
        f'<option value="{esc(r["spec"])}"{" selected" if r["spec"] == "204" else ""}>'
        f'{esc(r["call"])}（{esc(r["spec"])}）{r["t"]}×{r["w"]}mm</option>'
        for r in data["lumber"])
    size_options = "".join(
        f'<option value="{i}">{esc(r["name"])} {r["w"]}×{r["l"]}mm</option>'
        for i, r in enumerate(data["plywood_sizes"]))
    thick_options = "".join(
        f'<option value="{r["t"]}"{" selected" if r["t"] == 12 else ""}>{r["t"]}mm</option>'
        for r in data["plywood_thickness"])
    species_options = "".join(
        f'<option value="{esc(s["id"])}"{" selected" if s["id"] == "spf" else ""}>'
        f'{esc(s["name"])}（密度{s["rho"]}）</option>' for s in data["species"])
    return f"""
<style>{CSS}</style>
<h1>{esc(NAME)}</h1>
<p>2×4やサブロクといった呼び名と、実際の寸法は違います。ホームセンターに行く前や設計図を引くときに、実寸と重さの目安を確かめられる早見表です。入力した寸法はこの端末の中だけで計算し、外部へ送信しません。</p>
<h2>答えの早見表</h2>
<ul>
<li>2×4材（204）の実寸は38×89mmです（乾燥材）。</li>
<li>サブロク板は910×1820mm、シハチ板は1220×2440mmです。</li>
<li>12mm厚のサブロク合板1枚は約11kgです（密度0.55 g/cm³で計算した目安）。</li>
</ul>
{_tables(esc, data)}
<h2>材積と重さの計算</h2>
<form id="calc" class="tool">
<fieldset><legend>種類</legend>
<div class="check"><input type="radio" name="kind" id="kind-lumber" value="lumber" checked>
<label for="kind-lumber">製材（規格から選ぶ）</label></div>
<div class="check"><input type="radio" name="kind" id="kind-plywood" value="plywood">
<label for="kind-plywood">合板</label></div>
<div class="check"><input type="radio" name="kind" id="kind-custom" value="custom">
<label for="kind-custom">寸法を自分で入れる</label></div>
</fieldset>
<div class="grid" id="fields-lumber">
<div><label for="spec">寸法型式</label><select id="spec">{spec_options}</select></div>
<div><label for="len">長さ（mm、100〜12000）</label>
<input id="len" type="text" inputmode="numeric" value="2438">
<p><button type="button" data-len="1829">6ft=1829</button>
<button type="button" data-len="2438">8ft=2438</button>
<button type="button" data-len="3048">10ft=3048</button>
<button type="button" data-len="3658">12ft=3658</button></p></div>
</div>
<div class="grid" id="fields-plywood" hidden>
<div><label for="psize">合板のサイズ</label><select id="psize">{size_options}</select></div>
<div><label for="pt">厚み（mm）</label><select id="pt">{thick_options}</select></div>
</div>
<div class="grid" id="fields-custom" hidden>
<div><label for="ct">厚さ（mm）</label><input id="ct" type="text" inputmode="decimal"></div>
<div><label for="cw">幅（mm）</label><input id="cw" type="text" inputmode="decimal"></div>
<div><label for="cl">長さ（mm）</label><input id="cl" type="text" inputmode="decimal"></div>
</div>
<div class="grid">
<div><label for="qty">本数・枚数（1〜999）</label>
<input id="qty" type="text" inputmode="numeric" value="1"></div>
<div><label for="species">樹種（密度の目安）</label><select id="species">{species_options}</select></div>
<div><label for="rho">密度（g/cm³、0.2〜1.2）</label>
<input id="rho" type="text" inputmode="decimal" value="0.42">
<p class="note" id="rho-note"></p></div>
<div><label for="cap">積む車の最大積載量（kg）</label>
<input id="cap" type="text" inputmode="numeric" value="350">
<p class="note">軽貨物自動車の最大積載量は350kgが上限とされます。車検証でご自身の車の値を確認してください。</p></div>
</div>
<p><button type="submit" id="go">計算する</button></p>
<div id="r" aria-live="polite"></div>
<canvas id="cv" width="320" height="220" role="img" aria-label="断面図"></canvas>
</form>
<h2>使い方</h2>
<p>まず表で呼び名から実寸を確かめます。製材の行を押すと計算欄にその寸法型式が入ります。長さ・本数・樹種を選んで「計算する」を押すと、断面積、材積、重さの目安と、積載量に対する割合が出ます。合板はサイズと厚みを選び、規格にない寸法は「寸法を自分で入れる」で厚さ・幅・長さを直接入れてください。</p>
<h2>規格と前提</h2>
<p>製材の寸法型式と規定寸法は、枠組壁工法構造用製材の日本農林規格（JAS）の表1の値です。2×4の呼びは2インチ×4インチ＝50.8×101.6mmですが、乾燥材の実寸38×89mmはその約75%×88%で、乾燥と仕上げ加工で小さくなります。合板のサブロクは尺基準（3尺×6尺）、シハチはフィート基準（4フィート×8フィート）の寸法です。長さのフィート表記は1フィート＝304.8mmから換算しています（6ft＝1829mm、8ft＝2438mm、10ft＝3048mm、12ft＝3658mm）。</p>
<ul>
<li>材積（m³）＝厚さ×幅×長さ÷1,000,000,000（寸法はmm）。断面積（cm²）＝厚さ×幅÷100。</li>
<li>重さ（kg）＝材積×密度（g/cm³）×1,000。合計は、丸める前の1本分に本数を掛けてから丸めます。</li>
<li>積載率（％）＝合計の重さ÷最大積載量×100。</li>
<li>密度は気乾の目安で、含水率や個体差で変わります。SPF・ホワイトウッド・合板の密度は暫定値（未確認）です。製品の表示があればそちらを優先してください。</li>
</ul>
<h2>具体例</h2>
<h3>例1: 2×4の8フィート材を10本</h3>
<p>実寸38×89mm、長さ2438mmの材積は38×89×2438÷10⁹＝約0.00825m³です。10本で約0.08245m³、スギ（密度0.38）なら重さは約31.3kgです。樹種を変えると重さは密度に比例して変わります。</p>
<h3>例2: 24mmシハチ合板5枚を軽トラへ</h3>
<p>1220×2440mm、厚み24mmの合板は1枚の材積が約0.07144m³、密度0.55で約39.3kgです。5枚で約196.5kg、最大積載量350kgに対する割合は56.1%です。人や工具の重さは含まないため、余裕を見て積んでください。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>製材の寸法は農林水産省「<a href="{JAS_URL}" rel="noopener" target="_blank">枠組壁工法構造用製材及び枠組壁工法構造用たて継ぎ材の日本農林規格</a>」表1、合板の標準寸法は日本合板工業組合連合会「<a href="{PLY_URL}" rel="noopener" target="_blank">構造用合板及び化粧ばり構造用合板の日本農林規格の概要</a>」、樹種の密度は土木学会木材工学委員会の資料の「平均的な気乾密度」（<a href="{DENSITY_URL}" rel="noopener" target="_blank">資料PDF</a>）から写しました（いずれも2026-12-24に確認）。2×2、ヨンロク、サンパチの長さ、SPF・ホワイトウッド・合板の密度は一次資料で確認できていないため、表と計算欄に未確認・要確認と表示しています。</p>
<h2>注意書き</h2>
<ul>
<li>重さと積載率は目安です。購入・施工・積載の最終判断は製品表示・販売店・車検証で行ってください。</li>
<li>構造計算には使わないでください。構造材はJASの等級や強度の表示を確かめてください。</li>
<li>入力した寸法は送信されません。</li>
</ul>
<h2>あわせて使うツール</h2>
<ul>{tools}</ul>
<script>window.KdlLumberData={json.dumps(data, ensure_ascii=False)};</script>
<script src="calc.js"></script>
<script src="app.js"></script>
"""


def _faq_ld():
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q,
         "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}


def register(ctx):
    esc = ctx["esc"]
    data = json.loads((DATA / "lumber.json").read_text(encoding="utf-8"))

    def build(site):
        webapp = {"@type": "WebApplication", "name": NAME,
                  "applicationCategory": "UtilitiesApplication",
                  "operatingSystem": "Any (Web browser)", "inLanguage": "ja",
                  "url": f"https://kurashidatalab.com/{SLUG}/", "description": DESC,
                  "isAccessibleForFree": True,
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        dataset = {"@type": "Dataset", "name": "木材・合板の規格サイズと密度の目安",
                   "description": DESC,
                   "creator": {"@type": "Organization", "name": "くらしデータラボ"},
                   "distribution": [{"@type": "DataDownload",
                                     "encodingFormat": "application/json",
                                     "contentUrl": f"https://kurashidatalab.com/{SLUG}/data/lumber.json"}],
                   "isBasedOn": JAS_URL}
        body = _body(esc, data)
        body += ('<script type="application/ld+json">'
                 + json.dumps(_faq_ld(), ensure_ascii=False) + "</script>")
        body += ('<script type="application/ld+json">'
                 + json.dumps({"@context": "https://schema.org", **dataset},
                              ensure_ascii=False) + "</script>")
        html = ctx["page"](site, NAME, DESC, body, "", jsonld=webapp,
                           hub=HUB, full_title=TITLE)
        return {"index.html": html,
                "calc.js": (DATA / "calc.js").read_text(encoding="utf-8"),
                "app.js": (DATA / "app.js").read_text(encoding="utf-8"),
                "data/lumber.json": (DATA / "lumber.json").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "農林水産省JAS表1・合板標準寸法・土木学会資料の気乾密度（2026-12-24確認）。未確認の値は明記",
            "licence": "出典を表示して利用",
            "note": "重さは目安です。製品表示と車検証を優先し、構造計算には使わないでください。"}
    desc = {SLUG: (NAME, DESC)}
    return [site], desc
