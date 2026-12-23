"""No.9 年忌法要の早見表（一周忌・三回忌・七回忌はいつ）（/nenki-hoyo-table/）。

日付計算は np_data/p09/core.js（純粋な関数）。外部ライブラリなし。
数え方の出典は浄土宗公式サイト（取得日 2026-12-24）。詳細は np_data/p09/SOURCES.md。
"""
import json
import pathlib
import re

DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p09"
SLUG = "nenki-hoyo-table"
NAME = "年忌法要の早見表（一周忌・三回忌・七回忌はいつ）"
TITLE = "年忌法要の早見表｜一周忌・三回忌・七回忌はいつ？命日から日付を計算 | くらしデータラボ"
DESC = ("亡くなった日を入れると、四十九日・百か日から五十回忌までの日付を一覧に。"
        "三回忌は満2年後など数え方の違いと、命日より前の直近の土日候補も表示します。宗派・地域で異なる目安です。")
HUB = "living"
BASE = "https://kurashidatalab.com"
JODO_URL = "https://jodo.or.jp/faq/"

CSS = r"""
.t-note{background:#fff4e5;border:1px solid #f3a847;border-radius:8px;padding:.7rem .9rem;margin:.8rem 0}
.t-err{color:#a12622;font-weight:700;min-height:1.4em}
.t-form{display:grid;gap:.7rem;margin:1rem 0}
.t-form label{font-weight:600}
.t-btns{display:flex;flex-wrap:wrap;gap:.6rem;margin:.8rem 0}
.t-btns button{min-height:44px}
@media print{.t-form,.t-btns{display:none}}
"""

FAQ = [
    ("三回忌は3年後ではないのですか。",
     "満2年後の命日です。仏事では数え年を用い、亡くなった年を1回目として数えるため、二年目が三回忌になります。"
     "浄土宗の公式サイトにも「仏事では数え年を用いるので、二年目が三回忌、六年目が七回忌」と説明があります。"
     "一周忌だけは満1年後で、回忌の数字と経過年数が一致します。三回忌からは「回忌の数字から1を引いた年数」が経過年数です。"),
    ("法要は命日の当日に行わないといけませんか。",
     "当日でなくてもよいとされ、家族や参列者の都合で命日より前の土日に行うことが多いとされます。"
     "このページの「週末候補」は、命日以前で最も近い土曜と日曜を目安として出したものです。"
     "後ろにずらす候補は出していません。実際の日取りは、菩提寺や親族と相談して決めてください。"),
    ("四十九日はいつですか。",
     "亡くなった日を1日目として数えた49日目です。日付の計算では命日に48日を足した日になります。"
     "初七日は7日目（命日+6日）、百か日は100日目（命日+99日）で、同じ数え方です。"
     "地域によっては逆に数える・早める慣習もあるとされるため、お寺の案内と違う場合はそちらに合わせてください。"),
    ("何回忌まで行うものですか。",
     "三十三回忌または五十回忌で「弔い上げ」とする例があるとされますが、家や宗派によって異なります。"
     "浄土宗の公式サイトでは、三十三回忌もしくは五十回忌が済むと先祖になると信じられてきたことから、"
     "五十回忌の後は五十年ごとに法要を行うと説明されています。このページでは五十回忌までを表示しています。"),
    ("宗派や地域で違いはありますか。",
     "あります。営む回忌の並びや意味づけは宗派・地域・菩提寺で異なります。"
     "たとえば二十五回忌は、地域・宗派で行う場合がある法要として、このページでは任意表示にしています。"
     "ここでの表は一般的な数え方の目安であり、宗教的な判断や個別の助言ではありません。最終確認は菩提寺にお願いします。"),
]

LINKS = [
    ("manner", "冠婚葬祭の表書き・マナー", "香典・お祝いなどの表書きを作成"),
    ("funeral-estimate", "葬儀費用の見積もり", "葬儀の費用項目を積み上げて試算"),
    ("wareki", "和暦・西暦・年齢・干支の換算", "元号と西暦を相互に変換"),
    ("rokuyo-calendar", "六曜・暦注カレンダー", "大安・仏滅などを月ごとに確認"),
    ("kichijitsu", "吉日カレンダー", "一粒万倍日・天赦日などを月ごとに調べる"),
    ("kanji-numbers", "漢数字・大字の変換", "金額の漢数字表記を作成"),
]


def register(ctx):
    esc = ctx["esc"]

    def build(site):
        faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
        links = "".join(f'<li><a href="/{s}/"><strong>{esc(n)}</strong><span>{esc(d)}</span></a></li>'
                        for s, n, d in LINKS)
        body = f"""<h1>{esc(NAME)}</h1>
<p>家族の法要の日取りを決める前に、年忌の年と日付を確かめるための早見表です。亡くなった日（命日）を入れると、初七日から四十九日・百か日までの忌日法要と、一周忌から五十回忌までの年忌法要の日付を、曜日と和暦つきで一覧にします。ここでの数え方は慣習の目安であり、宗派・地域・菩提寺によって異なります。入力した日付はこのページのプログラムが端末の中でだけ処理し、外部へ送ったり保存したりしません。</p>
<style>{CSS}</style>
<div class="t-form">
<p><label for="deathDate">亡くなった日（命日）</label><br>
<input type="date" id="deathDate" min="1900-01-01" max="2100-12-31"></p>
<p><label><input type="checkbox" id="showOptional"> 地域・宗派で行う場合がある法要（二十五回忌）も表示する</label><br>
<label><input type="checkbox" id="weekend" checked> 命日以前の直近の土日の候補も表示する</label></p>
<p class="t-err" id="err" role="alert"></p>
</div>
<div class="t-btns">
<button type="button" id="run">早見表を作る</button>
<button type="button" id="copy">表をコピー</button>
<button type="button" id="csv">CSVで保存</button>
<button type="button" id="print">印刷</button>
</div>
<div id="r" aria-live="polite"></div>
<noscript><p>この早見表の計算にはJavaScriptが必要です。本文の数え方の説明はそのまま読めます。</p></noscript>
<h2>使い方</h2>
<p>命日を入れて「早見表を作る」を押すと、忌日法要と年忌法要の2つの表が出ます。初期表示は、命日が2023年4月10日の場合の例です。表は「表をコピー」で文章として貼り付けたり、「CSVで保存」で表計算ソフト用のファイルにしたりできます。印刷では入力欄が隠れ、表だけが出ます。親戚への案内の前に年だけを確かめたいときは、年忌法要の表の「日付」の年を見てください。</p>
<h2>数え方と前提</h2>
<p>忌日法要（初七日〜四十九日・百か日）は、命日を1日目として数えます。初七日は7日目なので命日に6日を足した日、四十九日は49日目なので48日を足した日、百か日は100日目なので99日を足した日です。年忌法要は満年数で数えます。一周忌は満1年後、三回忌は満2年後、七回忌は満6年後で、三回忌からは「回忌の数字から1を引いた年数」が経過年数になります。これは、亡くなった年を1回目として数える数え年の考え方によるものです。</p>
<p>年忌の日付は、命日の年に満年数を足した年の同じ月日です。命日が2月29日で、対象の年が平年の場合は、その月の末日である2月28日で表示し、備考にその旨を書きます。週末候補は、日付以前で最も近い土曜と日曜です。法要は命日より前に行うのが一般的とされる慣習に合わせ、後ろにずらす候補は出していません。候補が命日以前になる場合（初七日などで起こります）は、その候補を表示しません。</p>
<p>和暦は、明治・大正・昭和・平成・令和の開始日から換算しています。将来の改元は考慮しておらず、先の年の和暦は令和が続くものとして表示します。営む回忌の並びは宗派で異なります。二十五回忌は地域・宗派で行う場合があるため任意表示にし、三十三回忌・五十回忌には弔い上げの目安である旨を備考に書いています。</p>
<h2>具体例</h2>
<h3>例1　命日が2023年4月10日の場合</h3>
<p>初七日は2023年4月16日（日）、四十九日は2023年5月28日（日）、百か日は2023年7月18日（火）です。一周忌は2024年4月10日（水）、三回忌は2025年4月10日（木）、七回忌は2029年4月10日（火）になります。三回忌が2026年ではなく2025年である点が、間違えやすいところです。</p>
<h3>例2　命日が2024年2月29日の場合</h3>
<p>一周忌は2025年2月28日（金）で表示します。2025年には2月29日がないため、月の末日に置き換えています。三回忌は2026年2月28日（土）、十三回忌はうるう年の2036年2月29日（金）です。置き換えた行には備考に「2月29日のため28日で表示」と出ます。実際にどの日に営むかは、お寺や家族の取り決めで決めてください。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>数え方の根拠は、浄土宗公式サイト「よくあるご質問」の「年回法要とはなんですか？」「中陰表ってどんなものですか？」です（<a href="{JODO_URL}" rel="noopener" target="_blank">jodo.or.jp/faq/</a>、取得日 2026-12-24）。同ページには、亡くなって一年目を一周忌とし、仏事では数え年を用いるので二年目が三回忌・六年目が七回忌であること、亡くなってから七日目を初七日とすることが書かれています。元号の開始日（明治1868年1月25日・大正1912年7月30日・昭和1926年12月25日・平成1989年1月8日・令和2019年5月1日）は、内閣府「元号について」の元号一覧を参照先としていますが、このページの作成時には同ページを直接取得できなかったため、開始日の一次資料での確認は未確認です。外部ライブラリは使っていません。</p>
<h2>注意書き</h2>
<p>この表は一般的な数え方の目安であり、宗教的な判断や個別の助言ではありません。営む回忌、日取り、作法は宗派・地域・菩提寺・家庭で異なります。案内状を出す前に、菩提寺や親族に日付をご確認ください。入力した命日は端末の中だけで処理し、このページのプログラムは外部へ送信しません。</p>
<h2>あわせて使うツール</h2>
<ul class="cards">{links}</ul>
<script src="core.js"></script>
<script src="app.js"></script>"""
        webapp = {"@type": "WebApplication", "name": NAME, "url": f"{BASE}/{SLUG}/",
                  "applicationCategory": "UtilitiesApplication", "operatingSystem": "Web browser",
                  "inLanguage": "ja", "description": DESC,
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        h = ctx["page"](site, NAME, DESC, body, "", jsonld=webapp, hub=HUB, full_title=TITLE)
        faq_ld = {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in FAQ]}

        def add_faq(m):
            d = json.loads(m.group(1))
            d["@graph"].append(faq_ld)
            return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>"

        h = re.sub(r'<script type="application/ld\+json">(.*?)</script>', add_faq, h, count=1, flags=re.S)
        return {"index.html": h,
                "core.js": (DATA / "core.js").read_text(encoding="utf-8"),
                "app.js": (DATA / "app.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "浄土宗公式サイト「よくあるご質問」（年回法要・中陰表の数え方、取得日 2026-12-24）",
            "licence": "数え方の事実のみ参照・外部ライブラリなし",
            "note": "慣習の目安です。宗派・地域・菩提寺で異なるため、日取りは菩提寺や親族に確認してください。"}
    return [site], {SLUG: (NAME, DESC)}
