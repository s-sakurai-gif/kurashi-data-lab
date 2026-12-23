"""No.25 年別の連休カレンダー（三連休以上・有給を足した連休）。

仕様書 batch-05 の第25章の実装。表の中身（10年分）と本文に埋める数字は、
np_data/p25/build-renkyu.js が holiday-rules.js（祝日の規則の唯一の実装）から作る generated.json。
このモジュールは generated.json を読んで index.html を組み立てるだけで、祝日の規則を持たない。
更新（年1回）の手順は np_data/p25/build-renkyu.js の先頭コメントにある。
"""
import html
import json
import pathlib
import re

DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p25"
SLUG = "renkyu-calendar-by-year"
NAME = "年別の連休カレンダー（三連休以上・有給を足した連休）"
BASE = "https://kurashidatalab.com"
CAO_URL = "https://www8.cao.go.jp/chosei/shukujitsu/gaiyou.html"
NAOJ_URL = "https://www.nao.ac.jp/faq/a0301.html"

TOOLS = [
    ("holiday-calc", "祝日・営業日計算"),
    ("world-holidays", "世界の祝日カレンダー"),
    ("kichijitsu", "吉日カレンダー 一粒万倍日・天赦日・寅の日を月ごとに調べる"),
    ("rokuyo-calendar", "六曜・暦注カレンダー"),
    ("sekki-calendar", "二十四節気・七十二候カレンダー"),
    ("wareki", "和暦・西暦・年齢・干支の換算"),
    ("festival-calendar", "全国の祭りカレンダー（月別）"),
    ("camp", "キャンプ場ガイド（所在地と特徴の一覧）"),
]

CSS = r"""
[hidden]{display:none!important}
.cr-years{list-style:none;display:flex;flex-wrap:wrap;gap:.45rem;padding:0;margin:.6rem 0}
.cr-years li{margin:0}
.cr-years a{display:inline-block;padding:.45rem .8rem;border:1px solid var(--line);border-radius:999px;background:#fff;min-height:44px;line-height:1.7}
.cr-filter{margin:.8rem 0 .2rem}
.cr-filter select{min-width:11rem}
.cr-year{scroll-margin-top:.6rem}
.cr-badge{display:inline-block;font-size:.8rem;font-weight:700;padding:.05rem .55rem;border-radius:999px;vertical-align:.12rem;border:1px solid}
.cr-ok{color:#0a5c2e;border-color:#0a5c2e;background:#e7f5ec}
.cr-prov{color:#8a4b00;border-color:#8a4b00;background:#fff4e5}
.cr-sum{font-weight:700;margin:.4rem 0}
.cr-block table{min-width:30rem}
.cr-block h3{margin-top:1rem}
.cr-year td small{color:var(--sub)}
.cr-count table{min-width:26rem}
@media (prefers-color-scheme:dark){
.cr-years a{background:#1d242c}
.cr-ok{color:#8fd9a8;background:#12301e;border-color:#8fd9a8}
.cr-prov{color:#ffd08a;background:#3a2a12;border-color:#ffd08a}
}
"""


def _e(x):
    return html.escape(str(x), quote=True)


def _load():
    gen = json.loads((DATA / "generated.json").read_text(encoding="utf-8"))
    return gen["fragment"], gen["vars"]


def _counts_table(stats):
    rows = "".join(
        f'<tr><td>{s["year"]}年</td><td>{s["n3"]}回</td><td>{s["n4"]}回</td>'
        f'<td>{s["maxDays"]}連休</td><td>{"確定" if s["confirmed"] else "暫定"}</td></tr>'
        for s in stats)
    return ('<div class="twrap cr-count"><table><thead><tr><th>年</th><th>三連休以上</th>'
            '<th>4連休以上</th><th>最長</th><th>区分</th></tr></thead><tbody>' + rows +
            '</tbody></table></div>')


def make_texts(v):
    """見出し・説明・FAQ の文言（数字は generated.json の vars から）。"""
    s0, s1 = v["startYear"], v["endYear"]
    prov = v["firstProv"]
    prov_txt = f"{prov}年以降は暫定" if prov else "すべて確定"
    title = f"連休カレンダー{s0}〜{s1}｜三連休以上と有給を足した連休の一覧 | くらしデータラボ"
    desc = (f"{s0}年から{s1}年までの三連休以上を年別に一覧。有給を1日・2日足すと何連休になるかも表で。"
            f"祝日は内閣府の公表と法律の規則で計算（{prov_txt}）。")
    st = v["stats"]
    n_min = min(x["n3"] for x in st)
    n_max = max(x["n3"] for x in st)
    list_txt = "、".join(f'{x["year"]}年{x["n3"]}回' for x in st)
    return title, desc, st, n_min, n_max, list_txt


def build_body(v, fragment):
    s0, s1 = v["startYear"], v["endYear"]
    prov = v["firstProv"]
    title, desc, st, n_min, n_max, list_txt = make_texts(v)
    gw, gw1, gw2, kk = v["gw"], v["gw1"], v["gw2"], v["kokumin"]
    conf = "・".join(f"{y}年" for y in v["confirmedYears"])
    prov_s = f"{prov}年以降" if prov else "確定していない年"
    ky = "・".join(f"{y}年" for y in v["kokuminYears"])

    nav = "".join(f'<li><a href="#y{x["year"]}">{x["year"]}</a></li>' for x in st)
    tools = "".join(f'<li><a href="/{s}/">{_e(n)}</a></li>' for s, n in TOOLS)

    faq = [
        (f"来年は三連休以上が何回ありますか？",
         f"{s0}年は{st[0]['n3']}回、{s0 + 1}年は{st[1]['n3']}回など、年によって{n_min}〜{n_max}回ほどの差があります。"
         f"{s0}年から{s1}年までの回数は、{list_txt}です（開始日の年で数えます）。",
         "counts"),
        (f"{prov}年以降の祝日は確定していますか？" if prov else "先の年の祝日は確定していますか？",
         f"内閣府は翌年分の国民の祝日を毎年2月ごろに公表します。{prov_s}は、現行の「国民の祝日に関する法律」の規則で"
         "計算した暫定の日付です。法律が改正されたり、臨時に祝日が動いたりすると変わる場合があります。"
         "春分の日・秋分の日も、国立天文台が前年に官報で公表する日と一致しない可能性があります。",
         None),
        ("振替休日と国民の休日の違いは何ですか？",
         "国民の祝日が日曜日に当たると、その日の後で最も近い祝日でない日（多くは翌日の月曜日）が振替休日になります。"
         "国民の休日は、前日と翌日がどちらも国民の祝日になっている平日で、祝日と祝日にはさまれたときに休日になります。"
         "どちらも休みの日として数えています。",
         None),
        ("有給はどの日に取ると得ですか？",
         "各年の表の「有給にする日」の列に書いた日です。連休の前後に1日か2日足すだけで、連休が長くなる並びを探した結果です。"
         "有給を取れるかどうか、取る時期は、会社の休暇制度と業務の都合によります。",
         None),
        ("年末年始は連休に含まれますか？",
         "含めていません。12月29日から1月3日は法律上の祝日ではなく、会社ごとに休業日が違うためです。"
         "1月1日は元日（祝日）なので、元日をふくむ並びは表に出ます。",
         None),
    ]
    faq_html = "".join(
        f"<h3>{_e(q)}</h3><p>{_e(a)}</p>" + (_counts_table(st) if extra == "counts" else "")
        for q, a, extra in faq)
    faq_ld = {
        "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a, _ in faq]}

    ex1 = (f"{v['gwYear']}年のゴールデンウィークは、{gw['range']}の{gw['days']}連休です。"
           f"{gw1['leave']}に有給を1日足すと、{gw1['range']}の{gw1['days']}連休になります。"
           f"さらに{gw2['leave']}も休むと、{gw2['range']}の{gw2['days']}連休です。"
           "連休の前後の平日を休みにするだけで、連休が大きく長くなる年があります。")
    ex2 = (f"{kk['year']}年は{kk['range']}が{kk['days']}連休です。{kk['date']}は、前日が敬老の日、翌日が秋分の日にはさまれた平日で、"
           f"国民の休日になります。国民の休日が出る年は、{ky}です（規則で計算した結果）。"
           "敬老の日と秋分の日の間が、ちょうど1日だけ空く年に起こります。")

    body = (
        f'<h1>年別の連休カレンダー（三連休以上だけ一覧）</h1>'
        f'<p>土日と祝日が休みの人向けに、三連休以上になる並びだけを年別に抜き出しました。有給を足したときの連休も載せています。'
        f'年末年始（12/29〜1/3）は法律上の祝日ではないので含めていません。{s0}年から{s1}年までの10年分を、1ページで見られます。</p>'
        f'<nav aria-label="年"><ul class="cr-years">{nav}</ul></nav>'
        '<div class="cr-filter"><label for="cr-min">連休の長さ</label> '
        '<select id="cr-min"><option value="3" selected>3日以上（すべて）</option>'
        '<option value="4">4日以上</option><option value="5">5日以上</option></select></div>'
        '<div id="r" aria-live="polite"></div>'
        '<!-- RENKYU:START -->' + fragment + '<!-- RENKYU:END -->'
        '<h2>使い方</h2>'
        '<p>上の「年」のリンクから、見たい年のセクションへ移動します。各年には、三連休以上の並び、有給を1日足した並び、'
        '有給を2日足した並びの表があります。期間の欄は「開始日〜終了日」の順で、曜日もつけています。'
        '「連休の長さ」で4日以上・5日以上を選ぶと、短い連休の行が隠れます（JavaScriptが使えない環境では、すべての行が表示されたままです）。'
        '有給の表では、「有給にする日」の列に書いた日だけ休みを取れば、期間の欄の日数の連休になります。</p>'
        '<h2>式と前提（祝日と連休の数え方）</h2>'
        '<p>休みの日は、土曜日・日曜日・祝日（振替休日と国民の休日をふくむ）です。祝日は、国民の祝日に関する法律の規則で計算しています。</p>'
        '<ul>'
        '<li>固定日: 元日1/1、建国記念の日2/11、天皇誕生日2/23、昭和の日4/29、憲法記念日5/3、みどりの日5/4、こどもの日5/5、山の日8/11、文化の日11/3、勤労感謝の日11/23。</li>'
        '<li>第n月曜日（ハッピーマンデー）: 成人の日は1月の第2月曜日、海の日は7月の第3月曜日、敬老の日は9月の第3月曜日、スポーツの日は10月の第2月曜日。</li>'
        '<li>春分の日・秋分の日: 1980〜2099年に使える近似式で計算します。春分の日は 20.8431＋0.242194×(年−1980)−(年−1980を4で割った整数部分) の整数部分が3月の日、'
        '秋分の日は 23.2488＋0.242194×(年−1980)−(年−1980を4で割った整数部分) の整数部分が9月の日です。</li>'
        '<li>振替休日: 祝日が日曜日に当たるとき、その日以後で最も近い祝日でない日を休みにします。祝日が続くときは、その並びを飛ばして次の空いた日になります。</li>'
        '<li>国民の休日: 前日と翌日がどちらも国民の祝日で、自分は祝日でも日曜日でもない平日を休みにします（振替休日は前日・翌日に数えません）。</li>'
        '</ul>'
        '<p>有給をk日足した並び（kは1か2）は、休みでない日（出勤日）のうち連続するk日を有給にしたとき、その前の出勤日の翌日から、'
        'k日を過ぎた次の出勤日の前日までを1つの連休として数えたものです。祝日を1日以上ふくむ並びだけを載せ、'
        '有給1日の表は4日以上、2日の表は6日以上の並びが対象です。日付が重なる並びは1グループにまとめて最も長いものを代表に出し、'
        '同じ長さで取り方が違うものは「別の取り方」として添えています。</p>'
        f'<p>確定と暫定: 内閣府が公表した年（{conf}）は「確定」、それ以外の年は法律の規則による計算なので「暫定」と表示しています。'
        '会社の休業日、土曜出勤、年末年始は対象外です。</p>'
        '<h2>具体例</h2>'
        f'<h3>例1: {v["gwYear"]}年のゴールデンウィーク</h3><p>{_e(ex1)}</p>'
        f'<h3>例2: {kk["year"]}年の秋の連休</h3><p>{_e(ex2)}</p>'
        '<h2>よくある質問</h2>' + faq_html +
        '<h2>出典</h2>'
        f'<p>内閣府「<a href="{CAO_URL}" rel="noopener" target="_blank">国民の祝日について</a>」（祝日CSV）、'
        f'国立天文台「<a href="{NAOJ_URL}" rel="noopener" target="_blank">何年後かの春分の日・秋分の日はわかるの？</a>」（春分日・秋分日の計算表）、'
        '国民の祝日に関する法律（昭和23年法律第178号）。確認日は2026-12-24です。</p>'
        '<h2>注意書き</h2>'
        f'<p>{_e(prov_s)}の祝日は暫定で、法改正などで変わる場合があります。会社や学校の休みは別に決まっているため、予定を立てる前に勤務先の休日カレンダーを確かめてください。'
        '祝日の最新の発表は、内閣府のページで確認できます。この表は目安であり、宿・交通機関の予約や休暇の取得を保証するものではありません。</p>'
        '<h2>あわせて使うツール</h2><ul>' + tools + '</ul>'
        '<script src="app.js" defer></script>'
    )
    return title, desc, body, faq_ld


def register(ctx):
    fragment, v = _load()
    title, desc, *_ = make_texts(v)
    s0, s1 = v["startYear"], v["endYear"]

    def build(site):
        t, d, body, faq_ld = build_body(v, fragment)
        body = f"<style>{CSS}</style>" + body
        h = ctx["page"](site, NAME, d, body, "", hub="calendar", full_title=t)
        # page() は構造化データを1件しか足せないので、Dataset と FAQPage を @graph へ足す
        m = re.search(r'<script type="application/ld\+json">(.*?)</script>', h, re.S)
        ld = json.loads(m.group(1))
        ld["@graph"].append({
            "@type": "Dataset",
            "name": f"{s0}〜{s1}年の三連休以上の一覧",
            "description": d,
            "url": f"{BASE}/{SLUG}/",
            "inLanguage": "ja",
            "temporalCoverage": f"{s0}/{s1}",
            "creator": {"@type": "Organization", "name": "くらしデータラボ", "url": BASE + "/"},
            "isBasedOn": CAO_URL,
        })
        ld["@graph"].append(faq_ld)
        new = '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>"
        h = h[:m.start()] + new + h[m.end():]
        return {
            "index.html": h,
            "app.js": (DATA / "app.js").read_text(encoding="utf-8"),
            "holiday-rules.js": (DATA / "holiday-rules.js").read_text(encoding="utf-8"),
        }

    site = {
        "slug": SLUG, "name": NAME, "build": build, "needs": None,
        "source": "内閣府「国民の祝日について」の祝日CSV、国立天文台の春分日・秋分日の計算表、国民の祝日に関する法律"
                  "（確認日 2026-12-24）",
        "licence": "出典を表示して利用",
        "note": "祝日の暫定の年は法改正などで変わる場合があります。会社の休日は別に決まっているため、"
                "予定を立てる前に勤務先の休日カレンダーと内閣府の発表を確認してください。",
    }
    short = (NAME, f"{s0}〜{s1}年の三連休以上と、有給を1〜2日足した連休を年別に一覧")
    return [site], {SLUG: short}
