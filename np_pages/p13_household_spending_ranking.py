"""No.13 品目別 消費額ランキング（/household-spending-ranking/）。

実データ: 総務省統計局「家計調査（家計収支編）二人以上の世帯 品目別ランキング
（県庁所在市および政令指定都市）」rank01〜14.xlsx（2026-12-24取得）を
np_data/p13/build_data.py で取り込み・検証して data.json（別ファイル）にしたもの。
代表品目の表と本文の数字は data.json から生成する（手書きしない）。
"""
import html
import json
import pathlib

SLUG = "household-spending-ranking"
NAME = "品目別 消費額ランキング（家計調査）"
HUB = "society-data"
SRC = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p13"
SOURCE_URL = "https://www.stat.go.jp/data/kakei/5.html"
LICENCE_URL = "https://www.stat.go.jp/info/riyou.htm"

FAQ = [
    ("1位の市は、本当にその品目の消費が多いのですか。",
     "このデータの順位では1位です。ただし家計調査は標本調査で、市の世帯数が"
     "小さいため、2位以下との差が誤差の範囲ということがあります。"
     "順位だけでなく、金額と全国平均との比もあわせて見てください。"),
    ("なぜ3年平均なのですか。",
     "統計局はこのランキングを3年平均で公表しています（期間は元ファイルの表記のとおりです）。"
     "理由の公式説明はこのページでは確認していないため、公表の形として3年平均であることだけを"
     "書いています。"),
    ("金額と数量で順位が違うのはなぜですか。",
     "価格や買う種類・量の違いで、同じ品目でも支出額と購入量の順位は一致しません。"
     "たとえば米は、金額では浜松市、数量では福島市が1位です（2023〜2025年平均）。"),
    ("東京都が「東京都区部」なのはなぜですか。",
     "元データの区分に従っています。対象は都道府県庁所在市と政令指定都市の52市で、"
     "東京は区部として集計されています。"),
    ("自分の市の順位がありません。",
     "対象は都道府県庁所在市と政令指定都市の52市だけです。それ以外の市町村の"
     "品目別ランキングは、この公表資料には含まれていません。"),
]

CSS = """
.hs-note{background:#fff8e6;border:1px solid #f3a847;border-radius:var(--radius);padding:.6rem .9rem;margin:.8rem 0}
.hs-tabs{display:flex;gap:.5rem;margin:.8rem 0}
.hs-tabs button[aria-selected="true"]{background:#f7ca00;font-weight:700}
#suggest{list-style:none;padding:0;margin:.3rem 0;border:1px solid var(--line);border-radius:6px;max-width:28rem}
#suggest:empty{border:0}
#suggest li{padding:.55rem .8rem;cursor:pointer;min-height:44px}
#suggest li.hs-active{background:#f0f2f2}
#suggest li.hs-none{cursor:default;color:var(--sub)}
.hs-chip{margin:.1rem}
.hs-bar{display:inline-block;height:.8em;background:#007185;margin-right:.5rem;vertical-align:-.05em;min-width:2px}
#r td,#cityResult td{white-space:nowrap}
.hs-featured button{margin:.1rem}
"""


def _load():
    return json.loads((SRC / "data.json").read_text(encoding="utf-8"))


def _item(data, name, metric="amount"):
    for it in data["items"]:
        if it["name"] == name and it["metric"] == metric:
            return it
    raise KeyError(name)


def _top(data, name, metric="amount", n=3):
    it = _item(data, name, metric)
    return it, [(data["cities"][ci], v) for ci, v in it["ranks"][:n]]


def _ratio(v, national):
    return f"{v / national * 100:.1f}%"


def _featured_table(data, esc):
    rows = []
    for name in data["featured"]:
        it, top = _top(data, name, n=1)
        city, v = top[0]
        # 同値で1位が複数なら併記
        ties = [data["cities"][ci] for ci, val in it["ranks"] if val == v]
        rows.append(
            f'<tr><td><button type="button" data-item="{esc(name)}">{esc(name)}</button></td>'
            f"<td>{esc('・'.join(ties))}</td><td>{v:,}円</td>"
            f"<td>{_ratio(v, it['national'])}</td></tr>")
    return ('<div class="twrap"><table><thead><tr><th>品目</th><th>1位の市</th>'
            "<th>年間支出額</th><th>全国平均との比</th></tr></thead><tbody>"
            + "".join(rows) + "</tbody></table></div>")


def _body(data, esc):
    label = data["meta"]["label"]
    period = data["meta"]["period"].replace("-", "〜")
    item_count = len({it["name"] for it in data["items"]})
    pan, pan_top = _top(data, "パン")
    kome, kome_top = _top(data, "米")
    kome_q, kome_q_top = _top(data, "米", "qty", n=1)
    gyoza, gyoza_top = _top(data, "ぎょうざ", n=1)
    faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q,
         "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
    return f"""<style>{CSS}</style>
<h1>品目別 消費額ランキング（県庁所在市・政令指定都市）</h1>
<p>総務省統計局「家計調査」の品目別ランキング（{esc(label)}、二人以上の世帯）を、
品目名で検索できるようにしました。県庁所在市・政令指定都市の52市について、
順位と年間支出額（品目によっては購入数量）、全国平均との比を表示します。
全{item_count}品目を収録しています。</p>
<div class="hs-note">ランキングは「その市の世帯の支出」であり、価格や1人あたりの消費量の
全国比較とは限りません。標本が小さいため、順位の差が誤差の範囲のことがあります。
検索語はこのページのプログラムが送信しません。</div>
<div class="hs-tabs" role="tablist">
<button type="button" id="tabItem" role="tab" aria-selected="true">品目から見る</button>
<button type="button" id="tabCity" role="tab" aria-selected="false">市から見る</button>
</div>
<div id="viewItem">
<label for="q">品目名で探す</label>
<input type="search" id="q" placeholder="例: ぎょうざ、食パン、納豆" autocomplete="off"
 aria-label="品目名で探す">
<ul id="suggest" role="listbox" aria-label="品目の候補"></ul>
<p><label><input type="radio" name="metric" value="amount" checked> 年間支出額（円）</label>
<span id="metricQtyWrap"><label><input type="radio" name="metric" value="qty"> 購入数量</label></span></p>
<div id="r" aria-live="polite"></div>
</div>
<div id="viewCity" hidden>
<label for="city">市を選ぶ</label>
<select id="city"></select>
<div id="cityResult" aria-live="polite"></div>
</div>
<h2>代表的な品目の1位（{esc(label)}）</h2>
<p>品目名を押すと、その品目の52市の順位を表示します。JavaScriptが使えない環境でも、
この表は読めます。</p>
{_featured_table(data, esc)}
<h2>使い方</h2>
<ol>
<li>「品目から見る」で品目名の一部を入力し、候補から選びます。ひらがな・カタカナの
違いは吸収します（「ぱん」でパン・食パンなどが出ます）。</li>
<li>金額と購入数量の両方がある品目は、指標を切り替えられます。初期表示は上位10市で、
「52市すべて見る」で全件を表示します。</li>
<li>「市から見る」では、市を選ぶと、その市が金額で1位の品目と上位3位以内の品目を
全国平均との比の高い順に表示します。</li>
</ol>
<h2>式と前提</h2>
<ul>
<li>全国平均との比 = その市の値 ÷ 全国平均 × 100（小数第1位に四捨五入）。</li>
<li>順位は競争順位です。値が同じ市は同じ順位番号になり、次の順位はその分飛びます
（例: 100、100、90なら1位、1位、3位）。</li>
<li>対象は52市（47都道府県庁所在市と、川崎市・相模原市・浜松市・堺市・北九州市。
東京は「東京都区部」）です。世帯は二人以上の世帯で、値は{esc(label)}です。</li>
<li>単位は金額が円（年間の支出額）、数量は品目ごとにkg・gなど元データの単位です。
数量の値は小数第2位に丸めています。</li>
<li>家計調査は標本調査です。市ごとの標本は小さく、順位の差が小さい場合は
統計的に差があるとは言えません。世帯の構成の違いも支出額に影響します。</li>
</ul>
<h2>具体例1: パンの年間支出額</h2>
<p>{period}年平均で、パンの年間支出額の1位は{pan_top[0][0]}（{pan_top[0][1]:,}円、
全国平均{pan['national']:,}円との比{_ratio(pan_top[0][1], pan['national'])}）、
2位は{pan_top[1][0]}（{pan_top[1][1]:,}円）、3位は{pan_top[2][0]}（{pan_top[2][1]:,}円）です。
ぎょうざは{gyoza_top[0][0]}が1位で{gyoza_top[0][1]:,}円、全国平均{gyoza['national']:,}円との比は
{_ratio(gyoza_top[0][1], gyoza['national'])}です。</p>
<h2>具体例2: 米は金額と数量で1位の市が違う</h2>
<p>米の年間支出額は{kome_top[0][0]}が1位（{kome_top[0][1]:,}円、全国平均{kome['national']:,}円との比
{_ratio(kome_top[0][1], kome['national'])}）ですが、購入数量は{kome_q_top[0][0]}が1位
（{kome_q_top[0][1]}kg、全国平均{kome_q['national']}kgとの比
{_ratio(kome_q_top[0][1], kome_q['national'])}）です。支出額は買う量だけでなく、
価格や品種にも左右されるため、金額と数量の順位は一致しません。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>出典: 「家計調査（家計収支編）二人以上の世帯 品目別ランキング
（県庁所在市および政令指定都市）」（総務省統計局）
（<a href="{SOURCE_URL}" rel="noopener" target="_blank">{SOURCE_URL}</a>）を加工して作成。
取得日: 2026-12-24。加工の内容は、14ファイルの品目を1つのJSONにまとめ、
順位（競争順位）と全国平均との比を計算して付け加えたことです。
利用条件は統計局の<a href="{LICENCE_URL}" rel="noopener" target="_blank">サイトの利用について</a>
（公共データ利用規約（第1.0版））に従います。更新日: 2026-12-24。</p>
<h2>注意書き</h2>
<ul>
<li>順位の差が小さい場合は、統計的に差があるとは言えません。</li>
<li>この表は統計局の公表値を加工したもので、国の作成物ではありません。</li>
<li>次の期間の公表が出たら、データを更新します。古い期間の値で判断しないでください。</li>
</ul>
<h2>あわせて使うツール</h2>
<ul>
<li><a href="/pref-specialty-restaurants/">都道府県別・特化型飲食店の一覧</a></li>
<li><a href="/seasonal-food/">旬の食材カレンダー</a></li>
<li><a href="/cpi-trend/">消費者物価指数の推移</a></li>
<li><a href="/municipality-code/">都道府県・市区町村コードと人口</a></li>
</ul>
<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>
<script src="core.js"></script>
<script src="app.js"></script>
"""


def register(ctx):
    esc = ctx["esc"]
    data = _load()
    period = data["meta"]["period"].replace("-", "〜")
    title = (f"品目別 消費額ランキング｜ぎょうざ・パン・米の1位の市は？"
             f"（家計調査{period}年平均） | くらしデータラボ")
    desc = (f"総務省統計局「家計調査」の品目別ランキング（{period}年平均）を、品目名で検索できます。"
            "県庁所在市・政令指定都市の52市の順位と年間支出額、全国平均との比を表示します。")

    def build(site):
        dataset = {"@type": "Dataset",
                   "name": "家計調査 品目別ランキング（県庁所在市・政令指定都市）",
                   "description": "総務省統計局の公表値を加工して作成。" + desc,
                   "creator": {"@type": "Organization", "name": "総務省統計局"},
                   "temporalCoverage": data["meta"]["period"].replace("-", "/"),
                   "spatialCoverage": "日本（県庁所在市・政令指定都市52市）",
                   "license": LICENCE_URL, "isBasedOn": SOURCE_URL,
                   "distribution": {"@type": "DataDownload",
                                    "encodingFormat": "application/json",
                                    "contentUrl": f"https://kurashidatalab.com/{SLUG}/data.json"}}
        html = ctx["page"](site, NAME, desc, _body(data, esc), "",
                           jsonld=dataset, hub=HUB, full_title=title)
        return {"index.html": html,
                "data.json": (SRC / "data.json").read_text(encoding="utf-8"),
                "core.js": (SRC / "core.js").read_text(encoding="utf-8"),
                "app.js": (SRC / "app.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "総務省統計局「家計調査」品目別ランキング（取得日2026-12-24）を加工して作成",
            "licence": "公共データ利用規約（第1.0版）。出典と加工の明示",
            "note": "標本が小さく、順位の差が誤差の範囲のことがあります。"}
    short = {SLUG: (NAME, "家計調査の品目ごとに52市の順位と年間支出額を検索")}
    return [site], short
