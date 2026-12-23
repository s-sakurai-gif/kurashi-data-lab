"""No.42 家電の買い替え年数 平均と設計上の標準使用期間（/appliance-replacement-years/）。

仕様書 batch-09。実データは np_data/p42/data.json が正本で、静的な一覧表は
このモジュールが data.json から生成する。比較は np_data/p42/src/calc.js。
出典と取得日は np_data/p42/SOURCES.md と画面の両方に記載。
"""
import html
import json
import pathlib

SLUG = "appliance-replacement-years"
NAME = "家電の買い替え年数 平均と設計上の標準使用期間"
H1 = "家電の買い替え年数 平均使用年数と標準使用期間"
TITLE = "家電の買い替え年数｜平均使用年数と標準使用期間を出典つきで比較 | くらしデータラボ"
DESC = ("冷蔵庫・洗濯機・エアコンなど品目別に、買い替えた世帯の平均使用年数（内閣府の調査）と"
        "設計上の標準使用期間（経産省の制度）を並べました。自宅の使用年数を入れて位置を見られます。")
SHORT_DESC = ("品目別に、買い替えた世帯の平均使用年数（内閣府2026年3月調査）と設計上の"
              "標準使用期間の制度の対象を並べ、自宅の使用年数の位置を比べられます。")
HUB = "living"
BASE_DIR = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p42"
SRC = BASE_DIR / "src"
DATA = json.loads((BASE_DIR / "data.json").read_text(encoding="utf-8"))
META = DATA["meta"]

FAQ = [
    ("平均使用年数は寿命ですか？",
     "いいえ。2025年4月から2026年3月の間に買い替えをした二人以上の世帯が、それまで使っていた"
     "年数の平均です。使い続けている世帯は含まれず、故障する前に買い替えた例も含みます。"
     "「この年数で壊れる」という期限ではありません。"),
    ("標準使用期間を過ぎたらすぐ危険ですか？",
     "直ちに故障や事故になるわけではありません。設計上の標準使用期間は、標準的な使用条件で"
     "使った場合に安全上支障なく使用できる標準的な期間として、メーカーが機種ごとに設定したものです。"
     "超えた場合は点検や買い替えの検討材料にし、個別の安全判断はメーカー・販売店に確認してください。"
     "異音・異臭・発熱などの異常があるときは、年数にかかわらず使用を止めて相談してください。"),
    ("全部の家電に標準使用期間はありますか？",
     "表示制度（長期使用製品安全表示制度）の対象は、扇風機・換気扇・エアコン・洗濯機"
     "（乾燥装置を有するものを除く）・ブラウン管テレビの5品目です。電気冷蔵庫や薄型テレビ、"
     "電気掃除機などは対象外で、標準使用期間の表示はありません。"),
    ("買い替えの理由で一番多いのは何ですか？",
     "内閣府の調査では、11品目のいずれも「故障」が最も多い理由です。たとえば電気洗濯機は"
     "買い替え理由の76.2%、テレビは70.8%、ルームエアコンは66.6%が故障でした"
     "（2026年3月調査・二人以上の世帯）。"),
    ("電気代で買い替えを判断できますか？",
     "消費電力と使用時間から年間の電気代の目安を計算するページがあります。"
     "あわせて使うツールの「電気代の計算」で、新旧の消費電力を入れて差を見てください。"
     "実際の電気代は契約や使い方で変わります。"),
]

CSS = r"""
.ap-row{margin:.6rem 0}
.ap-row label{display:block;font-weight:600;margin:.1rem 0}
.ap-row .err,#r .err{color:#b12704;font-size:.9rem;margin:.15rem 0 0;font-weight:600}
.ap-row .err:empty{display:none}
.ap-bar{position:relative;height:3.2rem;margin:1.4rem .5rem .4rem;border-bottom:3px solid #888}
.ap-mark{position:absolute;bottom:0;transform:translateX(-50%);text-align:center;font-size:.8rem;white-space:nowrap}
.ap-mark span{display:block}
.ap-mark.you{color:#b12704;font-weight:700}
.ap-mark.avg{color:#007185}
.ap-mark.design{color:#5a3d00}
#r .legend{color:var(--sub);font-size:.88rem}
.twrap{overflow-x:auto}
.ap-sort{display:flex;gap:.6rem;flex-wrap:wrap;margin:.6rem 0}
.ap-sort button{background:#fff;border:1px solid #888c8c}
"""

TOOLS = [
    ("electricity-cost", "電気代の計算"), ("moving-calc", "引っ越し荷物量の計算"),
    ("garbage-dictionary", "ごみの分別辞典"), ("curtain-size", "カーテンサイズの計算"),
    ("lumen-tatami", "照明の明るさ（ルーメン）と畳数"),
]


def _e(x):
    return html.escape(str(x), quote=True)


def _table_html():
    rows = []
    for it in DATA["items"]:
        avg = "—" if it["avgYears"] is None else f'{it["avgYears"]:.1f}年'
        design = "対象（年数は機種ごとに表示）" if it["designTarget"] \
            else "制度の対象外（標準使用期間の表示なし）"
        rows.append(f'<tr><td>{_e(it["name"])}</td><td>{avg}</td>'
                    f'<td>{_e(META["surveyMonth"])}</td><td>{design}</td>'
                    f'<td>{_e(it["note"])}</td></tr>')
    return ('<div class="twrap"><table id="ap-table"><thead><tr><th>品目</th>'
            '<th>平均使用年数</th><th>調査月</th><th>設計上の標準使用期間</th><th>備考</th>'
            '</tr></thead><tbody>' + "".join(rows) + "</tbody></table></div>")


def _body(esc):
    faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
    faq_ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage",
                         "mainEntity": [{"@type": "Question", "name": q,
                                         "acceptedAnswer": {"@type": "Answer", "text": a}}
                                        for q, a in FAQ]}, ensure_ascii=False)
    tools = "".join(f'<li><a href="/{s}/">{esc(n)}</a></li>' for s, n in TOOLS)
    options = "".join(f'<option value="{_e(it["id"])}">{_e(it["name"])}</option>'
                      for it in DATA["items"])
    return f"""<style>{CSS}</style>
<h1>{H1}</h1>
<p>冷蔵庫・洗濯機・エアコンなど品目別に、買い替えた世帯の平均使用年数と、設計上の標準使用期間を
表示する制度の対象かどうかを並べました。平均使用年数は寿命ではなく、買い替えた世帯の使用年数の
平均です。自宅の使用年数を入れると、平均と比べてどの位置にあるかを見られます。入力は端末の
中だけで処理し、送信しません。</p>
<h2>自宅の使用年数を比べる</h2>
<form id="f" onsubmit="return false" novalidate>
<div class="ap-row"><label for="item">品目</label>
<select id="item" name="item">{options}</select></div>
<fieldset><legend>入力方法</legend>
<label><input type="radio" name="mode" value="years" checked> 使用年数で入れる</label>
<label><input type="radio" name="mode" value="bought"> 購入した年月で入れる</label>
</fieldset>
<div class="ap-row" id="row-years"><label for="years">使用年数（年）</label>
<input type="number" id="years" name="years" min="0" max="50" step="0.5" inputmode="decimal"
 aria-describedby="err-years">
<p class="err" id="err-years" role="alert"></p></div>
<div class="ap-row" id="row-bought" hidden><label for="bought">購入した年月</label>
<input type="month" id="bought" name="bought" min="1970-01" aria-describedby="err-bought">
<p class="err" id="err-bought" role="alert"></p></div>
<div class="ap-row" id="row-design" hidden><label for="designYears">
本体に表示された設計上の標準使用期間（年・任意）</label>
<input type="number" id="designYears" name="designYears" min="1" max="50" step="1" inputmode="numeric">
<p>年数は機種・メーカーで異なります。本体や取扱説明書の表示を優先してください。</p></div>
<p><button type="button" id="go">比べる</button></p>
</form>
<div id="r" aria-live="polite"></div>
<noscript><p>比べる機能にはJavaScriptが必要です。下の一覧表はそのまま読めます。</p></noscript>
<h2>品目別の一覧</h2>
<p>平均使用年数は、内閣府「消費動向調査（令和8年3月実施分）」第5表の値です。2025年4月から
2026年3月の間に買替えをした二人以上の世帯について、買替え前に使用していたものの平均使用年数です。
調査月は{META["surveyMonth"]}、取得日は{META["updated"]}です。</p>
<div class="ap-sort">
<button type="button" id="sort-name">調査表の品目順</button>
<button type="button" id="sort-avg">平均使用年数の長い順</button>
</div>
{_table_html()}
<p>設計上の標準使用期間の年数は、対象品目でも機種ごとにメーカーが設定するため、この表には
載せていません。本体や取扱説明書の表示を優先してください。</p>
<h2>使い方</h2>
<ol>
<li>品目を選びます。</li>
<li>使用年数を直接入れるか、購入した年月を入れます。表示制度の対象品目では、本体に表示された
設計上の標準使用期間の年数も入れられます（任意）。</li>
<li>「比べる」を押すと、帯グラフに平均・標準使用期間・あなたの使用年数の印が出て、
平均より何年長いか短いかが文章で表示されます。</li>
</ol>
<h2>式と前提</h2>
<ul>
<li><strong>平均使用年数</strong>は、買い替えた世帯のみを分母として算出された平均です
（調査表の注記）。使い続けている世帯は含まれないため、製品の寿命ではありません。
対象は二人以上の世帯で、単身世帯の値はこのページには載せていません。</li>
<li><strong>設計上の標準使用期間</strong>は、長期使用製品安全表示制度の対象品目
（扇風機・換気扇・エアコン・洗濯機（乾燥装置を有するものを除く）・ブラウン管テレビ）について、
標準的な使用条件で使った場合に安全上支障なく使用できる標準的な期間として、製造・輸入事業者が
機種ごとに設定し、本体に表示するものです。保証期間とは別です。</li>
<li>2つの数字は意味が違います。平均は「買い替えた人たちが使っていた年数」、標準使用期間は
「安全面の目安として設定された期間」です。比べられるのは位置の目安だけです。</li>
<li>購入年月で入れた場合の使用年数は、（今年×12＋今月）−（購入年×12＋購入月）の月数を
12で割り、小数第1位に丸めた値です。差も小数第1位に丸めて表示します。</li>
<li>帯グラフの軸は、表示する値の最大値に1.1を掛け、5年刻みで切り上げた年数までです。</li>
</ul>
<h2>具体例</h2>
<h3>例1: 電気冷蔵庫を10年使っている場合</h3>
<p>電気冷蔵庫の平均使用年数は13.1年なので、10年は平均より3.1年短い使用年数です。冷蔵庫は
表示制度の対象外のため、標準使用期間との比較は出ません。平均より短いこと自体は、
故障しないことの保証ではありません。</p>
<h3>例2: ルームエアコンを14年使っている場合</h3>
<p>ルームエアコンの平均使用年数は13.4年なので、14年は平均より0.6年長く使っていることになります。
エアコンは表示制度の対象です。本体に表示された設計上の標準使用期間（たとえば10年と表示されて
いる機種なら4年超過）を入れると、その位置も比べられます。超えたからといって直ちに故障や事故に
なるわけではありませんが、点検や買い替えの検討材料にしてください。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>平均使用年数と買い替え理由の割合は、内閣府経済社会総合研究所「消費動向調査
（令和8年3月実施調査結果）」第5表 主要耐久消費財の買替え状況（二人以上の世帯）から写しました
（<a href="{META["avgSourceUrl"]}" rel="noopener" target="_blank">調査結果のPDF</a>、
調査月{META["surveyMonth"]}、取得日{META["updated"]}）。品目名は調査表の表記のままです。
表示制度の対象品目は、経済産業省「長期使用製品安全点検・表示制度」のページで確認しました
（<a href="{META["designSourceUrl"]}" rel="noopener" target="_blank">経済産業省のページ</a>、
取得日{META["updated"]}）。設計上の標準使用期間の年数は機種ごとに異なるため載せていません。
データは<a href="data.json">data.json</a>でも公開しています。</p>
<h2>注意書き</h2>
<p>故障の予測や安全の保証ではありません。個々の製品については、取扱説明書とメーカーの案内を
優先してください。異常があるときは年数にかかわらず使用を止め、販売店やメーカーに相談してください。
入力した年数は端末の中だけで処理され、外部へ送信されません。</p>
<h2>あわせて使うツール</h2>
<ul>{tools}</ul>
<script type="application/ld+json">{faq_ld}</script>
<script src="calc.js"></script>
<script src="app.js"></script>
"""


def register(ctx):
    esc = ctx["esc"]

    def build(site):
        dataset = {"@type": "Dataset",
                   "name": "主要耐久消費財の平均使用年数（消費動向調査2026年3月）",
                   "description": DESC, "inLanguage": "ja",
                   "temporalCoverage": META["surveyMonth"],
                   "creator": {"@type": "Organization", "name": "内閣府経済社会総合研究所"},
                   "isBasedOn": [META["avgSourceUrl"], META["designSourceUrl"]],
                   "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json",
                                     "contentUrl":
                                     f"https://kurashidatalab.com/{SLUG}/data.json"}]}
        html_out = ctx["page"](site, H1, DESC, _body(esc), "", jsonld=dataset,
                               hub=HUB, full_title=TITLE)
        return {"index.html": html_out,
                "data.json": (BASE_DIR / "data.json").read_text(encoding="utf-8"),
                "calc.js": (SRC / "calc.js").read_text(encoding="utf-8"),
                "app.js": (SRC / "app.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "内閣府「消費動向調査（令和8年3月実施分）」第5表と、経済産業省"
                      "「長期使用製品安全点検・表示制度」（取得日2026-12-24）",
            "licence": "出典を表示して利用",
            "note": "平均使用年数は寿命ではありません。設計上の標準使用期間の年数は機種ごとに"
                    "異なるため、本体や取扱説明書の表示を優先してください。"}
    return [site], {SLUG: (NAME, SHORT_DESC)}
