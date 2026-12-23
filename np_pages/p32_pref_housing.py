"""No.32 都道府県別 家賃・持ち家率・空き家率の一覧（/pref-housing-rent-vacancy/）。

データは総務省統計局の結果概要PDF（2023年確報の付表、2018年の参考表）から
np_data/p32/data.json に写したもの。都道府県別の2023年家賃・延べ面積は
一次表の現物を確認できなかったため未掲載とし、画面に明記する。
"""
import html
import json
import pathlib
import re

DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p32"
SLUG = "pref-housing-rent-vacancy"
NAME = "都道府県別 家賃・持ち家率・空き家率の一覧"
TITLE = "都道府県別 空き家率・持ち家率の一覧（2023年住宅・土地統計調査） | くらしデータラボ"
DESC = ("総務省の住宅・土地統計調査（2023年）から、都道府県別の空き家率と持ち家率を"
        "並べ替えできる一覧にしました。前回2018年との差や家賃の参考値も載せています。")
SHORT = (NAME, "2023年住宅・土地統計調査の都道府県別空き家率・持ち家率を、並べ替え・検索・CSV保存できる"
               "一覧にしました。前回2018年との差と出典つきで、募集相場との違いも説明します。")
HUB = "prefecture"
BASE = "https://kurashidatalab.com"
SRC23 = "https://www.stat.go.jp/data/jyutaku/2023/pdf/kihon_gaiyou.pdf"
SRC18 = "https://www.stat.go.jp/data/jyutaku/2018/pdf/kihon_gaiyou.pdf"
LINKS = [("municipality-code", "都道府県・市区町村コード"), ("rent-tsubo", "賃料坪単価計算"),
         ("moving-calc", "引っ越し・収納計算"), ("mortgage-calc", "住宅ローン返済額"),
         ("population-trend", "人口推計の推移")]
FAQ = [
    ("家賃の数字は今の相場ですか？",
     "いいえ。住宅・土地統計調査の家賃は、調査時点で借家に住んでいる世帯が支払っている家賃の平均で、"
     "今募集されている物件の賃料ではありません。長く住んでいる世帯も含むため、募集賃料とは水準が異なります。"
     "このページの都道府県別家賃は前回2018年の参考値で、2023年の都道府県別は未掲載です。"),
    ("空き家率が高い県は住みにくいのですか？",
     "そうとは限りません。空き家には賃貸用・売却用の住宅や別荘などの二次的住宅も含まれます。"
     "表の「賃貸・売却用及び二次的住宅を除く空き家率」をあわせて見ると、長期不在や取り壊し予定などを含む"
     "空き家の割合が分かります。住みやすさはこの数字だけでは判断できません。"),
    ("いつの数字ですか。更新はいつですか？",
     "2023年10月1日時点の調査で、結果は2024年9月25日に公表されました。住宅・土地統計調査は5年ごとの調査のため、"
     "次の調査は2028年、結果の公表は2029年ごろが見込まれます（公表時期は未確認です）。"),
    ("市区町村の数字は見られますか？",
     "このページでは都道府県別のみを扱います。市区町村別の表は統計局の統計表にありますが、このページには未掲載です。"),
    ("数字の元の表はどこですか？",
     "総務省統計局の「令和5年住宅・土地統計調査 住宅及び世帯に関する基本集計（確報集計）結果」の付表と、"
     "「平成30年住宅・土地統計調査」の結果概要の参考表です。出典の節にリンクを置いています。"),
]
CSS = """
.tool{margin:1rem 0}.ph-controls{display:grid;grid-template-columns:repeat(auto-fit,minmax(13rem,1fr));gap:.5rem 1.2rem}
.ph-controls label{display:flex;flex-direction:column;gap:.15rem}
.ph-table th:first-child,.ph-table td:first-child{position:sticky;left:0;background:#fff;min-width:3em}
.ph-table th:nth-child(2),.ph-table td:nth-child(2){position:sticky;left:3em;background:#fff}
.ph-rate{background:linear-gradient(to right,#cfe3f5 var(--w,0%),transparent var(--w,0%))}
.ph-national{font-weight:700;background:#f2f6fa}
@media(prefers-color-scheme:dark){.ph-table th:first-child,.ph-table td:first-child,
.ph-table th:nth-child(2),.ph-table td:nth-child(2){background:#1d242c}.ph-national{background:#243040}}
@media print{.tool .ph-controls,.tool button{display:none}.ph-table{font-size:.75rem}}
"""


def _e(x):
    return html.escape(str(x), quote=True)


def _load():
    return json.loads((DATA / "data.json").read_text(encoding="utf-8"))


def _row(it, max_rate, national=False):
    diff = round(it["vacant_rate"] * 10) - round(it["prev"]["vacant_rate"] * 10)
    diff_s = f"{diff / 10:+.1f}"
    bar = round(it["vacant_rate"] / max_rate * 100)
    cls = ' class="ph-national"' if national else ""
    return (f"<tr{cls}><td>－</td><th>{_e(it['name'])}</th>"
            f"<td>{it['total_h_k']:,}</td><td>{it['vacant_k']:,}</td>"
            f'<td class="ph-rate" style="--w:{bar}%">{it["vacant_rate"]:.1f}</td>'
            f"<td data-prev-col>{diff_s}</td>"
            f"<td>{it['excl_vacant_rate']:.1f}</td><td>{it['owner_rate']:.1f}</td>"
            f"<td data-prev-col>{it['prev']['rent']:,}</td>"
            f"<td data-prev-col>{it['prev']['floor_area']:.2f}</td></tr>")


def _body(data):
    items, nat = data["items"], data["national"]
    max_rate = max(i["vacant_rate"] for i in items)
    rows = "".join(_row(i, max_rate) for i in items)
    top = sorted(items, key=lambda i: -i["vacant_rate"])[:5]
    top_s = "、".join(f"{i['name']}{i['vacant_rate']:.1f}%" for i in top)
    faq = "".join(f"<details><summary>{_e(q)}</summary><p>{_e(a)}</p></details>" for q, a in FAQ)
    links = "".join(f'<li><a href="/{s}/">{_e(n)}</a></li>' for s, n in LINKS)
    data_json = json.dumps(data, ensure_ascii=False)
    return f"""<h1>{NAME}</h1>
<p>総務省統計局の住宅・土地統計調査（2023年10月1日時点）から、都道府県別の空き家率と持ち家率を一覧にしました。並べ替え、都道府県名や読みでの検索、地域での絞り込み、CSV保存ができます。前回2018年との空き家率の差も表示します。</p>
<p>出典: 総務省統計局『令和5年住宅・土地統計調査』住宅及び世帯に関する基本集計（確報集計）結果の付表（取得日 2026-12-24）。総住宅数と空き家数は公表単位の千戸、空き家率と持ち家率は公表値です。この調査の家賃は、借家に住む世帯が支払っている家賃の平均で、今募集されている物件の相場とは別の数字です。</p>
<p><strong>未掲載の項目:</strong> 都道府県別の2023年の家賃と1住宅当たり延べ面積は、一次表の現物を確認できなかったため、このページには載せていません（未確認）。表の家賃と延べ面積は前回2018年の参考値です。全国の2023年の値は、借家（専用住宅）の1か月当たり家賃59,656円、専用住宅の1住宅当たり延べ面積90.86㎡です。</p>
<style>{CSS}</style>
<section class="tool" aria-label="都道府県別住宅統計の一覧">
<div class="ph-controls">
<label for="sortkey">並べ替え項目
<select id="sortkey">
<option value="code" selected>都道府県コード順</option>
<option value="vacant_rate">空き家率（2023年）</option>
<option value="vacant_k">空き家数（2023年）</option>
<option value="owner_rate">持ち家率（2023年）</option>
<option value="vacant_diff">空き家率の前回との差</option>
<option value="rent">借家の家賃（2018年・参考）</option>
<option value="floor_area">1住宅当たり延べ面積（2018年・参考）</option>
</select></label>
<label for="region">地域区分
<select id="region"><option selected>すべて</option><option>北海道</option><option>東北</option>
<option>関東</option><option>中部</option><option>近畿</option><option>中国</option>
<option>四国</option><option>九州沖縄</option></select></label>
<label for="q">都道府県名・読みで検索<input type="text" id="q" placeholder="例: 島、とくしま"></label>
</div>
<p>順序:
<label><input type="radio" name="sortdir" value="desc"> 降順</label>
<label><input type="radio" name="sortdir" value="asc" checked> 昇順</label>
<label><input type="checkbox" id="showprev" checked> 前回（2018年）との比較と参考値を表示</label>
<button type="button" id="csv">CSVで保存</button></p>
<p id="count" aria-live="polite">47件を表示しています。</p>
<div class="twrap"><table class="ph-table">
<thead><tr><th>順位</th><th>都道府県</th><th>総住宅数（千戸）</th>
<th data-sort="vacant_k">空き家数（千戸）</th><th data-sort="vacant_rate">空き家率（％）</th>
<th data-prev-col data-sort="vacant_diff">前回との差（ポイント）</th>
<th>賃貸・売却用及び二次的住宅を除く空き家率（％）</th>
<th data-sort="owner_rate">持ち家率（％）</th>
<th data-prev-col data-sort="rent">借家の家賃2018（円/月・参考）</th>
<th data-prev-col data-sort="floor_area">延べ面積2018（㎡・参考）</th></tr></thead>
<tbody id="tbody">{rows}</tbody>
<tfoot>{_row(nat, max_rate, national=True)}</tfoot>
</table></div>
<p>表の最下段は全国の値です。列見出しを押しても並べ替えできます。空き家率の列の横棒は、最も高い県に対する割合です。</p>
</section>
<h2>使い方</h2>
<p>並べ替え項目を選ぶと、順位つきで並び替わります。同率の県は同じ順位になり、次の順位は飛びます。検索欄には都道府県名の一部（例:「島」）や、ひらがな・カタカナの読みの先頭（例:「とくしま」）を入れられます。地域区分と組み合わせることもできます。CSV保存では、全国と47都道府県の全項目を保存します。表示中の絞り込み状態はURLの末尾に記録されるため、そのまま共有できます。</p>
<h2>数字の定義と前提</h2>
<p>空き家率は、空き家数を総住宅数で割った割合です。空き家には、賃貸用・売却用の住宅、別荘などの二次的住宅、それ以外の空き家（転勤や入院で長期不在の住宅、取り壊し予定の住宅など）が含まれます。持ち家率は、居住世帯のある住宅のうち持ち家の割合です。総住宅数と空き家数は千戸単位で公表されているため、表の数から空き家率を再計算すると、公表値と0.1〜0.2ポイントずれる県があります。このページでは率に公表値を使っています。</p>
<p>住宅・土地統計調査は、すべての住宅を数える調査ではなく、選んだ住戸を調べて全体を推計する標本調査です。そのため数字には推計に伴う誤差があり、小さな率の差や順位の前後は目安として読んでください。前回との差は、小数1位に丸めた公表値同士の差です。</p>
<p>家賃の参考値（2018年）は、借家（専用住宅）の1か月当たり家賃で、持ち家は含みません。延べ面積の参考値（2018年）は、専用住宅の1住宅当たり延べ面積です。2023年の都道府県別は未掲載のため、家賃や広さの県同士の比較は2018年時点のものとして読んでください。</p>
<h2>具体例</h2>
<p>空き家率を降順に並べると、上位は{top_s}です。全国は13.8%で、前回2018年の13.6%から0.2ポイント上がっています。徳島県は21.3%、和歌山県は21.2%です。速報の段階では両県とも21.2%と公表されていましたが、確報では徳島県が21.3%になっています。このページは確報の値を使っています。</p>
<p>持ち家率で並べ替えると、秋田県77.1%が最も高く、沖縄県42.6%、東京都44.7%が低くなっています。持ち家率と空き家率は別の分母で計算されるため、単純な足し算では比べられません。引っ越し先の検討では、空き家率の高さだけで住みにくさを判断せず、賃貸用などを除いた空き家率や、実際の募集物件の状況とあわせて見てください。</p>
<h2>よくある質問</h2>
{faq}
<h2>出典</h2>
<p>総務省統計局「令和5年住宅・土地統計調査 住宅及び世帯に関する基本集計（確報集計）結果」（2024年9月25日公表）付表 都道府県別の主な指標、および「平成30年住宅・土地統計調査 住宅及び世帯に関する基本集計 結果の概要」参考 都道府県別の主な指標から写しました。取得日は2026-12-24です。</p>
<ul>
<li><a href="{SRC23}">令和5年住宅・土地統計調査 基本集計（確報）結果（PDF）</a></li>
<li><a href="{SRC18}">平成30年住宅・土地統計調査 基本集計 結果の概要（PDF）</a></li>
<li><a href="https://www.stat.go.jp/data/jyutaku/2023/tyousake.htm">統計局 令和5年住宅・土地統計調査 調査の結果</a></li>
</ul>
<p>このページは不動産や投資の助言ではありません。集計の定義は統計局の公表に従います。</p>
<h2>あわせて使うツール</h2>
<ul>{links}</ul>
<script type="application/json" id="housingData">{data_json}</script>
<script src="lib.js"></script>
<script src="app.js"></script>"""


def register(ctx):
    data = _load()

    def build(site):
        faq_ld = {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
        dataset = {"@type": "Dataset", "name": "都道府県別の住宅統計（2023年）",
                   "description": DESC, "url": f"{BASE}/{SLUG}/", "inLanguage": "ja",
                   "temporalCoverage": "2023-10-01", "spatialCoverage": "日本（都道府県）",
                   "creator": {"@type": "Organization", "name": "総務省統計局"},
                   "isBasedOn": SRC23}
        h = ctx["page"](site, NAME, DESC, _body(data), "", hub=HUB, full_title=TITLE)
        m = re.search(r'<script type="application/ld\+json">(.*?)</script>', h, re.S)
        ld = json.loads(m.group(1))
        ld["@graph"] += [dataset, faq_ld]
        h = h[:m.start()] + '<script type="application/ld+json">' + \
            json.dumps(ld, ensure_ascii=False) + "</script>" + h[m.end():]
        return {"index.html": h,
                "lib.js": (DATA / "lib.js").read_text(encoding="utf-8"),
                "app.js": (DATA / "app.js").read_text(encoding="utf-8"),
                "data.json": (DATA / "data.json").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "総務省統計局「令和5年住宅・土地統計調査」基本集計（確報）付表、"
                      "「平成30年住宅・土地統計調査」結果概要の参考表（取得日 2026-12-24）",
            "licence": "出典を表示して利用",
            "note": "家賃は調査時点の借家の平均で、募集相場とは別の数字です。"
                    "都道府県別の2023年家賃・延べ面積は未掲載です。"}
    return [site], {SLUG: SHORT}
