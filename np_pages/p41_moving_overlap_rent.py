"""No.41 引っ越しの二重家賃を最小にする日付（/moving-overlap-rent/）。仕様書 batch-09。

計算は np_data/p41/src/calc.js（純粋関数）、画面は app.js。外部ライブラリなし。
入力は端末内だけで計算する。
"""
import json
import pathlib

SLUG = "moving-overlap-rent"
NAME = "引っ越しの二重家賃を最小にする日付"
H1 = "引っ越しの二重家賃の計算と解約通知の期限"
TITLE = "引っ越しの二重家賃はいくら？解約通知の期限と日割り計算 | くらしデータラボ"
DESC = ("旧居の退去日と新居の入居日、解約予告期間を入れると、二重家賃の日数と金額、"
        "解約通知の期限日が分かります。入居日をずらした場合の差額も一覧にします。入力はブラウザ内だけで計算します。")
SHORT_DESC = ("旧居の退去日・新居の入居日・解約予告期間から、二重家賃の日数と金額、"
              "解約通知の期限を計算し、入居日や通知日をずらした場合の差も一覧にします。")
HUB = "living"
SRC = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p41" / "src"
EGOV_URL = "https://laws.e-gov.go.jp/law/129AC0000000089"

FAQ = [
    ("解約予告1か月前だといつまでに連絡すればよいですか？",
     "通知の翌日から1か月を数える方式では、月末退去なら前月末（たとえば3月31日退去なら2月28日）が"
     "目安です。ただし、通知が届いた日で数えるか、書面が必要かなどの条件は契約書で決まります。"
     "このページの期限は目安として、契約書と管理会社の案内を確認してください。"),
    ("日割りと月割りはどちらが一般的ですか？",
     "契約によります。日割りは退去日までの日数分、月割りは退去月が満額です。契約書の賃料の"
     "計算方法の条項を見て、このページの「賃料の計算方法」を合わせてください。"),
    ("二重家賃を減らすにはどうすればよいですか？",
     "新居の賃料発生日を遅らせる、フリーレントを相談する、解約通知を早める、といった方法で"
     "重なる日数を減らせる場合があります。「入居日をずらした場合」の表で、ずらす日数ごとの"
     "金額の差を確認できます。交渉の結果を保証するものではありません。"),
    ("敷金・原状回復・更新料は含まれますか？",
     "含まれません。このページは旧居の賃料のうち、新居の賃料発生日以降に当たる分だけを計算します。"
     "敷金の精算や原状回復の費用は別に確認してください。"),
    ("電話の連絡でも解約になりますか？",
     "契約書が指定する方法に従ってください。書面や所定のフォームが必要な契約もあります。"
     "この道具は個別の契約の法律上の判断をするものではありません。"),
]

CSS = r"""
.mo-form{max-width:34rem}
.mo-row{margin:.6rem 0}
.mo-row label{display:block;font-weight:600;margin:.1rem 0}
.mo-row .unit{margin-left:.4rem;color:var(--sub);font-size:.92rem}
.mo-row input,.mo-row select{max-width:100%}
.mo-row .hint{color:var(--sub);font-size:.86rem;margin:.1rem 0 0}
.mo-form .err,#r .err{color:#b12704;font-size:.9rem;margin:.15rem 0 0;font-weight:600}
.mo-form .err:empty{display:none}
.mo-btns{display:flex;flex-wrap:wrap;gap:.6rem;margin:.8rem 0}
.mo-btns .sub{background:#fff;border:1px solid #888c8c}
#r .warn{background:#fff8e6;border:1px solid #f3a847;border-radius:6px;padding:.5rem .8rem}
#r .mo-head{font-size:1.08rem}
#r td{text-align:right;white-space:nowrap}
#r tr.sum th,#r tr.sum td{background:#f0f2f2;font-weight:700}
#r table.cal td{text-align:center;min-width:2.2rem}
#r table.cal td.ov{background:#ffe1b3}
#r .mk{display:block;font-size:.75rem}
.twrap{overflow-x:auto}
"""

# id, ラベル, 型, 単位・補足
FIELDS = [
    ("rentOld", "旧居の月額賃料", "number", "円（共益費込みで入れてください）"),
    ("endWant", "旧居を出る日（鍵を返す日）", "date", "賃料を止めたい最終日"),
    ("notice", "解約を通知する日", "date", "連絡した日、または連絡する予定の日（届く日）"),
    ("noticeN", "解約予告期間", "number", ""),
    ("noticeU", "予告の単位", "select-month-day", ""),
    ("endRule", "解約日のルール", "select-endrule", "契約が月末解約のみなら「月末のみ」"),
    ("calcMode", "賃料の計算方法", "select-calcmode", ""),
    ("basis", "日割りの分母", "select-basis", "日割りのときだけ使います"),
    ("moveIn", "新居の入居日", "date", "新居の契約開始日・鍵を受け取る日"),
    ("free", "フリーレント", "number", "か月（入居日から賃料が発生しない月数）"),
]

TOOLS = [
    ("moving-calc", "引っ越し荷物量の計算"), ("rent-tsubo", "賃料の坪単価"),
    ("tsubo-tatami", "坪・畳・平方メートルの換算"), ("garbage-dictionary", "ごみの分別辞典"),
    ("mortgage-calc", "住宅ローン返済額シミュレーター"), ("holiday-calc", "祝日・営業日計算"),
    ("kichijitsu", "吉日カレンダー"), ("rokuyo-calendar", "六曜・暦注カレンダー"),
]


def _fields_html():
    out = []
    for fid, label, typ, hint in FIELDS:
        if typ.startswith("select"):
            opts = {
                "select-month-day": '<option value="month" selected>か月</option><option value="day">日</option>',
                "select-endrule": '<option value="any" selected>任意の日</option><option value="monthEnd">月末のみ</option>',
                "select-calcmode": '<option value="daily" selected>日割り</option><option value="monthly">月割り（退去月は満額）</option>',
                "select-basis": '<option value="actual" selected>その月の実日数</option><option value="fixed30">30日固定</option>',
            }[typ]
            control = f'<select id="{fid}" name="{fid}" aria-describedby="err-{fid}">{opts}</select>'
        elif typ == "date":
            control = (f'<input type="date" id="{fid}" name="{fid}" placeholder="yyyy-mm-dd" '
                       f'pattern="\\d{{4}}-\\d{{2}}-\\d{{2}}" aria-describedby="err-{fid}">')
        else:
            control = (f'<input type="number" id="{fid}" name="{fid}" inputmode="numeric" '
                       f'aria-describedby="err-{fid}">')
        out.append(f'<div class="mo-row"><label for="{fid}">{label}</label>{control}'
                   + (f'<span class="unit">{hint}</span>' if hint else "")
                   + f'<p class="err" id="err-{fid}" role="alert"></p></div>')
    return "".join(out)


def _body(esc):
    faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
    faq_ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage",
                         "mainEntity": [{"@type": "Question", "name": q,
                                         "acceptedAnswer": {"@type": "Answer", "text": a}}
                                        for q, a in FAQ]}, ensure_ascii=False)
    tools = "".join(f'<li><a href="/{s}/">{esc(n)}</a></li>' for s, n in TOOLS)
    return f"""<style>{CSS}</style>
<h1>{H1}</h1>
<p>旧居の退去日と新居の入居日、解約予告期間を入れると、二重家賃の日数と金額、解約通知の期限の
目安が分かります。計算は端末の中だけで行い、入力は送信しません。契約書の定めが優先されるため、
結果は目安として使ってください。</p>
<form class="mo-form" id="f" onsubmit="return false" novalidate>
{_fields_html()}
<p id="rent-start" aria-live="polite"></p>
<div class="mo-btns">
<button type="button" id="go">計算する</button>
<button type="button" id="btn-copy" class="sub">結果をコピー</button>
<button type="button" id="btn-ics" class="sub">解約通知の期限をカレンダーに保存（.ics）</button>
<button type="button" id="reset" class="sub">入力を初期値に戻す</button>
</div>
<p id="save-msg" aria-live="polite"></p>
</form>
<div id="r" aria-live="polite"></div>
<noscript><p>計算にはJavaScriptが必要です。</p></noscript>
<h2>使い方</h2>
<ol>
<li>旧居の月額賃料（共益費込み）、旧居を出る日、解約を通知する日（相手に届く日）を入れます。</li>
<li>契約書を見て、解約予告期間（1か月など）、解約日のルール（任意の日／月末のみ）、
賃料の計算方法（日割り／月割り）と日割りの分母を合わせます。</li>
<li>新居の入居日とフリーレントを入れて「計算する」を押すと、二重家賃の日数と金額、
旧居の賃料が止まる日、解約通知の最終期限の目安が出ます。1回計算したあとは、入力を変えると
自動で再計算します。</li>
<li>「新居の入居日をずらした場合」と「解約通知を遅らせた場合」の表で、日付の決め方による
金額の差を見比べられます。期限は「カレンダーに保存」で .ics ファイルにできます
（1日前に通知が付きます）。</li>
</ol>
<h2>式と前提</h2>
<ul>
<li><strong>予告の満了日</strong>: 単位が「か月」のときは、通知の翌日を起算日として暦で数えます。
たとえば2月10日に通知して予告1か月なら、満了は3月10日です。月末に通知した場合は、
翌月の末日が満了になることがあります（1月31日通知・1か月なら2月28日）。単位が「日」のときは
通知日にその日数を足します。これは民法の期間計算（初日を算入しない、月で定めた期間は暦に従う）
に沿う数え方です。</li>
<li><strong>旧居の賃料が止まる日</strong>は、「旧居を出る日」と「予告の満了日」の遅いほうです。
「月末のみ」の契約では、その月の末日まで延びます。</li>
<li><strong>二重家賃</strong>は、旧居の賃料のうち新居の賃料発生日以降に当たる分です。月ごとに区切り、
区間の日数÷分母（その月の実日数、または30日固定）で按分し、区間ごとに切り捨てます。
月割りの契約では退去月は満額を払うため、課金の終わりは退去月の末日として按分します。</li>
<li><strong>新居の賃料発生日</strong>は入居日にフリーレントの月数を足した日です。足した先の月に
同じ日がなければ、その月の末日になります。</li>
<li><strong>解約通知の最終期限</strong>は、希望の退去日に賃料を止められる通知日のうち、最も遅い日です。</li>
<li>契約書の特約、管理会社の運用、通知が届いた日の扱いが優先されます。「解約日の何日前までに到達」
「前月末日までに」といった契約の書き方では、このページの数え方と合わない場合があります。
通知の効力は相手に届いた日で決まるのが原則とされるため、発送日ではなく届く日を入力してください。</li>
</ul>
<h2>具体例</h2>
<h3>例1: 通知が遅れて旧居の賃料が延びる場合</h3>
<p>旧居の賃料80,000円、解約予告1か月、2月10日に通知し、新居の入居日が3月1日、旧居を出る希望日が
3月5日の場合、予告の満了は3月10日なので、旧居の賃料は3月10日まで続きます。二重家賃は3月1日から
3月10日までの10日分で、80,000円×10÷31を切り捨てた25,806円です。</p>
<h3>例2: 入居日を遅らせて二重家賃を減らす場合</h3>
<p>旧居の賃料80,000円、旧居を出る日が3月31日、新居の賃料発生日が3月16日の場合、二重家賃は16日分で
41,290円です。入居日を7日遅らせて賃料発生日を3月23日にすると9日分・23,225円になり、
18,065円の差になります。引っ越しの日程を決める前に、表で差を確認できます。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>期間の数え方は、民法第138条から第143条（期間の計算）の規定に沿っています。条文は
e-Gov法令検索「<a href="{EGOV_URL}" rel="noopener" target="_blank">民法</a>」で確認できます
（2026-12-24に確認。第140条は初日を算入しないこと、第143条は月で定めた期間を暦に従って
計算することを定めています）。賃料の按分の式はこのページ独自のもので、本文に全文を載せています。
契約ごとの扱いは契約書と管理会社の案内が優先されます。</p>
<h2>注意書き</h2>
<p>個別の契約の判断や法律相談ではありません。期限と金額は目安です。解約の連絡方法や期限の数え方は
契約書で確認し、余裕を持って連絡してください。入力した日付や金額は端末の中だけで計算され、
外部へ送信されません。</p>
<h2>あわせて使うツール</h2>
<ul>{tools}</ul>
<script type="application/ld+json">{faq_ld}</script>
<script src="calc.js"></script>
<script src="app.js"></script>
"""


def register(ctx):
    esc = ctx["esc"]

    def build(site):
        webapp = {"@type": "WebApplication", "name": NAME,
                  "applicationCategory": "UtilitiesApplication", "operatingSystem": "Any",
                  "inLanguage": "ja", "url": f"https://kurashidatalab.com/{SLUG}/",
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        html = ctx["page"](site, H1, DESC, _body(esc), "", jsonld=webapp,
                           hub=HUB, full_title=TITLE)
        return {"index.html": html,
                "calc.js": (SRC / "calc.js").read_text(encoding="utf-8"),
                "app.js": (SRC / "app.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "期間の数え方は民法第138〜143条（e-Gov法令検索、2026-12-24に確認）。"
                      "賃料の按分の式は自作（ページ内に全文）",
            "licence": "前提条件をページ内に表示",
            "note": "期限と金額は目安です。契約書の定めと管理会社の案内が優先されます。"}
    return [site], {SLUG: (NAME, SHORT_DESC)}
