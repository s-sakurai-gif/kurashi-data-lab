"""No.36 年別の行事日早見表（/year-events-dates/）。

仕様書 batch-08 No.36 の実装。データは np_data/p36/build_events.py が
自前の天文計算で生成した events.json（2027年分は暦要項と照合済み）。
"""
import datetime as dt
import json
import pathlib

SLUG = "year-events-dates"
NAME = "年別の行事日早見表（節分・彼岸・土用の丑・十五夜・冬至）"
TITLE = "節分・彼岸・土用の丑・十五夜・冬至はいつ？年別の行事日早見表 | くらしデータラボ"
DESC = ("節分と恵方、春と秋の彼岸、土用の丑の日、十五夜、冬至の日付を2020〜2040年の年別に一覧。"
        "年を選ぶと曜日つきで分かり、比較表とカレンダー用ファイルも使えます。")
HUB = "calendar"
DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p36"
NAOJ_URL = "https://eco.mtk.nao.ac.jp/koyomi/yoko/pdf/yoko2027.pdf"

FAQ = [
    ("土用の丑の日は年に何回ありますか？",
     "夏の土用は18〜19日間で、丑の日は12日ごとに回ってくるため、1回の年と2回の年があります。"
     "2026年は7月26日の1回、2027年は7月21日と8月2日の2回です。"
     "このページの土用の丑の日は夏の土用に限ります。"),
    ("十五夜と満月は同じ日ですか？",
     "同じとは限りません。十五夜は旧暦8月15日で、新月からの日数で数えます。"
     "満月は月と太陽が正反対になる瞬間の日です。2026年は十五夜が9月25日、満月はその2日後ごろ、"
     "2027年は十五夜が9月15日で、満月と1日ほどずれます。"),
    ("節分は毎年2月3日ですか？",
     "節分は立春の前日なので、年によって2月2日の年と3日の年があります。"
     "2025年・2029年・2033年・2037年は2月2日、2026〜2028年は2月3日です。"),
    ("彼岸は何日間ですか？",
     "春分の日・秋分の日を中日として、前後3日ずつの7日間です。"
     "入りが中日の3日前、明けが3日後になります。"),
    ("冬至は毎年12月22日ですか？",
     "21日の年もあります。2028年は12月21日、2025〜2027年は12月22日です。"
     "このページでは、太陽黄経が270度になる瞬間の日本時間の日付で決めています。"),
]

TOOLS = [
    ("sekki-calendar", "二十四節気・七十二候カレンダー"),
    ("rokuyo-calendar", "六曜・暦注カレンダー"),
    ("kichijitsu", "吉日カレンダー"),
    ("holiday-calc", "祝日・営業日計算"),
    ("wareki", "和暦・西暦・年齢・干支の換算"),
    ("birth-moon", "誕生日の月齢・月の形"),
    ("festival-calendar", "全国の祭りカレンダー"),
]

CSS = r"""
.tool{border:1px solid var(--line);border-radius:var(--radius);padding:1rem;margin:1rem 0;background:#f7f9f9}
.note{color:var(--sub);font-size:.9rem}
td.sel,th.sel{background:#fff4e5;font-weight:700}
select{min-height:44px}
@media (prefers-color-scheme:dark){.tool{background:#1d242c}td.sel,th.sel{background:#3a2a12}}
"""

WDAY = "月火水木金土日"


def _fmt(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.year}年{d.month}月{d.day}日（{WDAY[d.weekday()]}）"


def _static_multi(data, years=range(2026, 2031)):
    names = [("節分", lambda e: e["setsubun"]), ("春の彼岸入り", lambda e: e["haru"]["in"]),
             ("春分の日", lambda e: e["haru"]["mid"]), ("夏の土用入り", lambda e: e["doyo"]["in"]),
             ("十五夜", lambda e: e["jugoya"]), ("秋の彼岸入り", lambda e: e["aki"]["in"]),
             ("秋分の日", lambda e: e["aki"]["mid"]), ("冬至", lambda e: e["toji"])]
    head = "".join(f"<th>{y}年</th>" for y in years)
    rows = []
    for name, get in names:
        cells = ""
        for y in years:
            d = dt.date.fromisoformat(get(data["years"][str(y)]))
            cells += f"<td>{d.month}/{d.day}</td>"
        rows.append(f"<tr><th>{name}</th>{cells}</tr>")
    ushi_cells = ""
    for y in years:
        ushi_cells += "<td>" + "・".join(
            f"{dt.date.fromisoformat(u).month}/{dt.date.fromisoformat(u).day}"
            for u in data["years"][str(y)]["doyo"]["ushi"]) + "</td>"
    rows.insert(4, f"<tr><th>土用の丑の日</th>{ushi_cells}</tr>")
    return (f'<div class="twrap" id="tbl-multi"><table><thead><tr><th>行事</th>{head}</tr></thead>'
            f"<tbody>{''.join(rows)}</tbody></table></div>")


def _body(esc, data):
    faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
    tools = "".join(f'<li><a href="/{s}/">{esc(n)}</a></li>' for s, n in TOOLS)
    options = "".join(f'<option value="{y}">{y}年</option>' for y in range(2020, 2041))
    e27 = data["years"]["2027"]
    return f"""
<style>{CSS}</style>
<h1>{esc(NAME)}</h1>
<p>節分、彼岸、土用の丑の日、十五夜、冬至の日付は年ごとに動きます。このページでは2020年から2040年までの行事日を年別に並べました。日付は太陽と月の位置から計算した値で、2027年の節分・彼岸・土用入り・冬至などは国立天文台の暦要項と照合済みです。それ以外の年と、十五夜・土用の丑の日は計算値（算出値）と表示しています。</p>
<div id="next"></div>
<div class="tool">
<p><label for="year">年を選ぶ</label>
<select id="year">{options}</select>
<button type="button" id="prev-year">前の年</button>
<button type="button" id="next-year">次の年</button></p>
<p class="note" id="msg" role="status"></p>
<div class="twrap" id="tbl-year"></div>
<p><button type="button" id="btn-copy">この年の一覧をコピー</button>
<button type="button" id="btn-ics">カレンダー用ファイル（.ics）を保存</button></p>
<p class="note">.ics は端末内で作られ、送信されません。</p>
</div>
<h2>答えの早見表（2027年）</h2>
<p>2027年は、節分が{_fmt(e27['setsubun'])}（恵方は{e27['eho']['dir']}）、春の彼岸は{_fmt(e27['haru']['in'])}から{_fmt(e27['haru']['out'])}、夏の土用は{_fmt(e27['doyo']['in'])}から{_fmt(e27['doyo']['out'])}で、土用の丑の日は{_fmt(e27['doyo']['ushi'][0])}と{_fmt(e27['doyo']['ushi'][1])}の2回、十五夜は{_fmt(e27['jugoya'])}、秋の彼岸は{_fmt(e27['aki']['in'])}から{_fmt(e27['aki']['out'])}、冬至は{_fmt(e27['toji'])}です。</p>
<h2>年を横に並べた比較表</h2>
{_static_multi(data)}
<p class="note">上の表は2026〜2030年分です。年を選ぶと、選んだ年を含む5年分に切り替わります（JavaScriptが使えない環境ではこの表のまま表示されます）。</p>
<h2>使い方</h2>
<p>年を選ぶと、その年の行事が曜日つきの一覧になります。「前の年」「次の年」で1年ずつ動かせます。URLの <code>?y=2027</code> の部分を変えると、その年を開いた状態で共有できます。「この年の一覧をコピー」で表計算ソフトに貼れる形でコピーでき、「カレンダー用ファイル（.ics）を保存」でカレンダーアプリに取り込めるファイルが作れます。</p>
<h2>日付の決め方と前提</h2>
<ul>
<li>節分は立春（太陽黄経315度）の前日、春分の日は黄経0度、秋分の日は180度、冬至は270度、夏の土用入りは117度、土用明けは立秋（135度）の前日です。いずれも、その瞬間の日本時間の日付です。</li>
<li>彼岸は春分の日・秋分の日を中日とする前後3日ずつです。</li>
<li>土用の丑の日は、夏の土用の期間の中で、日の十二支が丑になる日です。十二支は12日周期で回ります。</li>
<li>十五夜は旧暦8月15日です。旧暦では秋分を含む月が8月になるため、その月の朔（新月）の日から14日後を十五夜としています。</li>
<li>恵方は、その年の十干で決まる方角です（甲・己は東北東、乙・庚は西南西、丙・戊・辛・癸は南南東、丁・壬は北北西）。</li>
<li>春分の日・秋分の日は祝日で、国立天文台が前年に公表して官報で告示される日が正式です。ここでの計算値は目安です。</li>
</ul>
<h2>具体例</h2>
<h3>例1: 2027年の土用の丑の日</h3>
<p>2027年の夏の土用は7月20日から8月7日までの19日間です。丑の日は12日おきなので、期間のはじめの6〜7日以内に丑の日があると、12日後の2回目も期間に入ります。2027年は7月21日と8月2日の2回です。2026年は土用が7月20日から8月6日で、丑の日は7月26日の1回だけです。</p>
<h3>例2: 十五夜と満月のずれ</h3>
<p>十五夜は新月から数えた旧暦の日付で、満月は月と太陽の位置関係で決まるため、同じ日とは限りません。2026年の十五夜は9月25日で満月は2日後ごろ、2027年は十五夜が9月15日で満月と1日ほどずれます。月見の計画では、十五夜の日付と満月の日付を分けて確かめてください。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>国立天文台 暦計算室「<a href="{NAOJ_URL}" rel="noopener" target="_blank">令和9年（2027）暦要項</a>」の二十四節気および雑節（立春2027年2月4日10時46分、節分2月3日、春の彼岸入り3月18日、春分の日3月21日、夏の土用入り7月20日6時37分、立秋8月8日2時27分、秋の彼岸入り9月20日、秋分の日9月23日、冬至12月22日11時42分）と照合しました（2026-12-24に確認）。日付の計算は自前の天文計算で、2027年の上記の時刻とは数分以内の差でした。十五夜と土用の丑の日は暦要項に載らないため、全年で算出値と表示しています。2020〜2026年の暦要項との照合は未実施で、2028年以降は公式発表前の計算値です。</p>
<h2>注意書き</h2>
<ul>
<li>照合済みなのは2027年の節分・彼岸・土用入り・土用明け・冬至だけです。他の年・項目は計算値です。</li>
<li>販促や行事の日程の最終確認は、公式の公表で行ってください。</li>
<li>二十四節気そのものの一覧は二十四節気カレンダーへ。吉日・六曜は吉日カレンダー・六曜カレンダーへ。</li>
</ul>
<h2>あわせて使うツール</h2>
<ul>{tools}</ul>
<script>window.KdlEventsData={json.dumps(data, ensure_ascii=False)};</script>
<script src="app.js"></script>
"""


def _faq_ld():
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q,
         "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}


def register(ctx):
    esc = ctx["esc"]
    data = json.loads((DATA / "events.json").read_text(encoding="utf-8"))

    def build(site):
        webapp = {"@type": "WebApplication", "name": NAME,
                  "applicationCategory": "UtilitiesApplication",
                  "operatingSystem": "Any (Web browser)", "inLanguage": "ja",
                  "url": f"https://kurashidatalab.com/{SLUG}/", "description": DESC,
                  "isAccessibleForFree": True,
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        dataset = {"@type": "Dataset", "name": "行事日の年別データ（2020〜2040年）",
                   "description": DESC, "temporalCoverage": "2020-01-01/2040-12-31",
                   "spatialCoverage": "日本",
                   "creator": {"@type": "Organization", "name": "くらしデータラボ"},
                   "distribution": [{"@type": "DataDownload",
                                     "encodingFormat": "application/json",
                                     "contentUrl": f"https://kurashidatalab.com/{SLUG}/data/events.json"}],
                   "isBasedOn": NAOJ_URL}
        body = _body(esc, data)
        body += ('<script type="application/ld+json">'
                 + json.dumps(_faq_ld(), ensure_ascii=False) + "</script>")
        body += ('<script type="application/ld+json">'
                 + json.dumps({"@context": "https://schema.org", **dataset},
                              ensure_ascii=False) + "</script>")
        html = ctx["page"](site, NAME, DESC, body, "", jsonld=webapp,
                           hub=HUB, full_title=TITLE)
        return {"index.html": html,
                "app.js": (DATA / "app.js").read_text(encoding="utf-8"),
                "data/events.json": (DATA / "events.json").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "国立天文台「令和9年(2027)暦要項」と照合（2026-12-24確認）。日付は自前の天文計算",
            "licence": "出典を表示して利用",
            "note": "照合済みは2027年の一部項目のみ。他の年と十五夜・土用の丑は計算値です。最終確認は公式の公表で。"}
    desc = {SLUG: (NAME, DESC)}
    return [site], desc
