"""No.38 賃貸と購入の総額比較（/rent-vs-buy-total-cost/）。仕様書 batch-08。

計算は np_data/p38/src/calc.js（純粋関数）、画面は app.js。早見表は下の
Python 実装（同じ式）でビルド時に生成し、calc.js との一致は np_tests/p38 で検算する。
外部ライブラリなし。入力は端末内だけで計算する。
"""
import json
import pathlib

SLUG = "rent-vs-buy-total-cost"
NAME = "賃貸と購入の総額比較（何年住むと購入が有利になるか）"
TITLE = "賃貸と購入、何年住むなら得？総額の分かれ目（分岐年）を比較 | くらしデータラボ"
DESC = ("家賃・購入価格・頭金・金利・固定資産税・修繕費・売却費用を入れると、住んだ年数ごとの"
        "総支出を賃貸と購入で比べ、購入のほうが少なくなる分岐年を式つきで出します。前提は全部画面に表示。")
SHORT_DESC = ("家賃と物件価格・頭金・金利・税・修繕費・売却費用などを入れると、住む年数ごとの"
              "賃貸と購入の総額を比べ、購入の総額が賃貸を下回る分岐年を前提と式つきで表示します。")
HUB = "living"
SRC = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p38" / "src"
SOUMU_URL = "https://www.soumu.go.jp/main_sosiki/jichi_zeisei/czaisei/czaisei_seido/149767_08.html"

DEFAULTS = dict(rent=120000, rentGrowth=0, renewMonths=1.0, initMonths=3.0,
                price=45000000, down=4500000, closePct=5.0, rate=1.0, years=35,
                tax=150000, mnt=30000, appr=-1.0, sellPct=4.0, opp=0, ded=0, dedYears=0)

# id, ラベル, 初期値, 最小, 最大, 単位, 補足
GROUPS = [
    ("賃貸", [
        ("rent", "家賃（月額）", 120000, 10000, 2000000, "円", ""),
        ("rentGrowth", "家賃の年上昇率", 0, -5, 10, "%", "毎年この率で家賃が変わる仮定です。"),
        ("renewMonths", "更新料（2年ごと、家賃の何か月分か）", 1.0, 0, 3, "か月", ""),
        ("initMonths", "入居時に戻らない費用（礼金・仲介手数料など、家賃の何か月分か）", 3.0, 0, 10, "か月",
         "敷金は戻る前提のため含めません。"),
    ]),
    ("購入", [
        ("price", "物件価格", 45000000, 1000000, 500000000, "円", ""),
        ("down", "頭金", 4500000, 0, 500000000, "円", "物件価格以下にしてください。"),
        ("closePct", "購入時の諸費用（仲介・登記・ローン手数料・保険・取得税など）", 5.0, 0, 15, "物件価格の%",
         "初期値5%は一般的な目安として置いた仮の値です。見積りがあれば差し替えてください。"),
        ("rate", "ローン金利（全期間一定）", 1.0, 0, 10, "年%",
         "初期値1.0%は仮の値です。実際の金利は金融機関・条件で変わるため、見積りの値を入れてください。"),
        ("years", "返済期間", 35, 1, 50, "年", ""),
        ("tax", "固定資産税・都市計画税（年額、一定）", 150000, 0, 3000000, "円", ""),
        ("mnt", "管理費・修繕積立金（戸建ては修繕の積立。月額、一定）", 30000, 0, 500000, "円", ""),
    ]),
    ("売却と価格の仮定", [
        ("appr", "物件価格の年変動率（仮定。予想ではありません）", -1.0, -10, 10, "%", ""),
        ("sellPct", "売却時の費用（仲介・登記など）", 4.0, 0, 10, "売却価格の%",
         "初期値4%は仮の値です。"),
    ]),
    ("詳細（任意）", [
        ("opp", "手元資金の運用利回り（機会費用。0なら考慮しません）", 0, 0, 10, "年%",
         "運用を勧めるものではなく、仮定の数字です。頭金・諸費用・入居時費用にだけ掛けます。"),
        ("ded", "購入側の税の戻り（住宅ローン控除など。自分で計算した額）", 0, 0, 1000000, "円/年",
         "自動計算はしません。見積もった年額を入れてください。"),
        ("dedYears", "その適用年数", 0, 0, 20, "年", ""),
    ]),
]

FAQ = [
    ("賃貸と購入はどちらが得ですか？",
     "住む年数・家賃・金利・価格の変動の仮定で変わります。このページは入れた前提どおりに総額を"
     "計算するだけで、どちらかを勧めるものではありません。前提を変えて、分岐年がどう動くかを見てください。"),
    ("分岐年が長いと何が問題になりますか？",
     "短い期間で住み替える可能性がある場合、分岐年より前に売ることになり、購入時の諸費用や"
     "売却時の費用を回収できないことがあります。住む見込みの年数と分岐年を並べて考えてください。"),
    ("住宅ローン控除は入っていますか？",
     "自動では入れていません。制度の適用は条件で変わるため、自分で見積もった年額と適用年数を"
     "「詳細（任意）」の欄に入れてください。入れなければ0円として計算します。"),
    ("金利が上がったらどうなりますか？",
     "このページは金利が全期間一定という前提です。変動金利の上昇の影響を見たいときは、金利の欄を"
     "高めの値にして計算し直すと、分岐年がどれだけ延びるかを確認できます。早見表2にも金利を"
     "動かした場合の分岐年を載せています。"),
    ("頭金を多くしたほうが得ですか？",
     "借入額が減って利息は減りますが、手元資金も減ります。「手元資金の運用利回り」に仮定の率を"
     "入れると、頭金と諸費用を使うことの機会費用を加味した比較ができます。運用を勧める欄では"
     "ありません。"),
]

CSS = r"""
.rb-form fieldset{border:1px solid var(--line);border-radius:var(--radius);margin:.9rem 0;padding:.6rem .9rem .9rem}
.rb-form legend{font-weight:700;padding:0 .4rem}
.rb-row{margin:.55rem 0}
.rb-row label{display:block;margin:.1rem 0}
.rb-row .unit{margin-left:.4rem;color:var(--sub);font-size:.92rem}
.rb-row input{width:12rem;max-width:100%}
.rb-row .hint{color:var(--sub);font-size:.86rem;margin:.1rem 0 0}
.rb-form .err,#r .err{color:#b12704;font-size:.9rem;margin:.15rem 0 0;font-weight:600}
.rb-form .err:empty{display:none}
.rb-btns{display:flex;flex-wrap:wrap;gap:.6rem;margin:.8rem 0}
.rb-btns .sub{background:#fff;border:1px solid #888c8c}
#r .warn{background:#fff8e6;border:1px solid #f3a847;border-radius:6px;padding:.5rem .8rem}
#r .rb-head{font-size:1.08rem}
#r td{text-align:right;white-space:nowrap}
#r th[scope=row]{font-weight:600;text-align:left}
#r tr.sum th,#r tr.sum td{background:#f0f2f2;font-weight:700}
#r tr.min td{background:#fff3c4;font-weight:700}
#r canvas{border:1px solid var(--line);border-radius:6px;background:#fff}
.twrap{overflow-x:auto}
"""

TOOLS = [
    ("mortgage-calc", "住宅ローン返済額シミュレーター（毎月の返済額だけを見たいときはこちら）"),
    ("rent-tsubo", "賃料の坪単価"), ("moving-calc", "引っ越し荷物量の計算"),
    ("tax-discount", "税込・税抜・割引の計算"), ("furusato-tax", "ふるさと納税 控除上限の目安"),
    ("tsubo-tatami", "坪・畳・平方メートルの換算"),
]


def _monthly(p):
    loan = p["price"] - p["down"]
    n = 12 * p["years"]
    r = p["rate"] / 100 / 12
    if loan <= 0:
        return 0.0
    return loan / n if r == 0 else loan * r / (1 - (1 + r) ** -n)


def _balance(p, k):
    loan = p["price"] - p["down"]
    n = 12 * p["years"]
    r = p["rate"] / 100 / 12
    kk = min(k, n)
    if loan <= 0:
        return 0.0
    b = loan - _monthly(p) * kk if r == 0 else \
        loan * (1 + r) ** kk - _monthly(p) * ((1 + r) ** kk - 1) / r
    return 0.0 if abs(b) < 0.5 else b


def _diff(p, t):
    g, q = p["rentGrowth"] / 100, p["opp"] / 100
    init = p["initMonths"] * p["rent"]
    nr = init + sum(12 * p["rent"] * (1 + g) ** (y - 1) for y in range(1, t + 1)) \
        + sum(p["renewMonths"] * p["rent"] * (1 + g) ** (2 * k)
              for k in range(1, (t - 1) // 2 + 1)) \
        + init * ((1 + q) ** t - 1)
    close = p["closePct"] / 100 * p["price"]
    sell_net = p["price"] * (1 + p["appr"] / 100) ** t * (1 - p["sellPct"] / 100) - _balance(p, 12 * t)
    nb = p["down"] + close + 12 * _monthly(p) * min(t, p["years"]) + p["tax"] * t \
        + 12 * p["mnt"] * t - p["ded"] * min(t, p["dedYears"]) \
        + (p["down"] + close) * ((1 + q) ** t - 1) - sell_net
    return nb - nr


def _breakeven(**over):
    p = dict(DEFAULTS, **over)
    for t in range(1, 41):
        if _diff(p, t) <= 0:
            return f"{t}年"
    return "40年超"


def _hayami():
    rents = [80000, 100000, 120000, 150000, 180000]
    rows = "".join(
        f'<tr><th scope="row">{r // 10000}万円</th>' +
        "".join(f"<td>{_breakeven(rent=r, appr=a)}</td>" for a in (-2, -1, 0, 1)) + "</tr>"
        for r in rents)
    table1 = ('<div class="twrap"><table><thead><tr><th>家賃（月）＼物件価格の年変動率</th>'
              '<th>−2%</th><th>−1%</th><th>0%</th><th>+1%</th></tr></thead><tbody>'
              + rows + "</tbody></table></div>")
    combos = [(120000, -1), (120000, 0), (150000, -1), (150000, 0)]
    rows2 = "".join(
        f'<tr><th scope="row">{rate}%{"（初期値）" if rate == 1.0 else ""}</th>' +
        "".join(f"<td>{_breakeven(rent=r, appr=a, rate=rate)}</td>" for r, a in combos) + "</tr>"
        for rate in (1.0, 1.5, 2.0, 2.5))
    table2 = ('<div class="twrap"><table><thead><tr><th>ローン金利（全期間一定）</th>'
              '<th>家賃12万円・価格−1%</th><th>家賃12万円・価格0%</th>'
              '<th>家賃15万円・価格−1%</th><th>家賃15万円・価格0%</th></tr></thead><tbody>'
              + rows2 + "</tbody></table></div>")
    return table1, table2


def _fields_html():
    out = []
    for legend, fields in GROUPS:
        rows = []
        for fid, label, d, mn, mx, unit, hint in fields:
            rows.append(
                f'<div class="rb-row"><label for="{fid}">{label}</label>'
                f'<input type="text" id="{fid}" name="{fid}" inputmode="decimal" autocomplete="off" '
                f'value="{d}" aria-describedby="err-{fid}">'
                f'<span class="unit">{unit}（{mn:,}〜{mx:,}）</span>'
                + (f'<p class="hint">{hint}</p>' if hint else "")
                + f'<p class="err" id="err-{fid}" role="alert"></p></div>')
        inner = "".join(rows)
        if legend == "詳細（任意）":
            out.append(f"<fieldset><legend>{legend}</legend><details><summary>開いて入力する</summary>{inner}</details></fieldset>")
        else:
            out.append(f"<fieldset><legend>{legend}</legend>{inner}</fieldset>")
    return "".join(out)


def _body(esc):
    t1, t2 = _hayami()
    faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
    faq_ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage",
                         "mainEntity": [{"@type": "Question", "name": q,
                                         "acceptedAnswer": {"@type": "Answer", "text": a}}
                                        for q, a in FAQ]}, ensure_ascii=False)
    tools = "".join(f'<li><a href="/{s}/">{esc(n)}</a></li>' for s, n in TOOLS)
    return f"""<style>{CSS}</style>
<h1>賃貸と購入の総額比較（何年住むと購入が有利になるか）</h1>
<p>家賃と物件価格などを入れると、住んだ年数ごとの総支出を賃貸と購入で並べ、購入の総額が賃貸を
下回る分岐年を出します。これは将来の価格や金利の予想ではなく、入れた前提どおりに計算する道具です。
購入・借入・運用の助言ではありません。入力は端末の中だけで計算し、送信も保存もしません。</p>
<h2>答えの早見表</h2>
<p>家賃と物件価格の変動率ごとの分岐年です（他の前提は初期値）。「40年超」は40年以内に分岐しない
という意味です。</p>
{t1}
<p>前提: 物件価格4,500万円・頭金450万円・金利年1.0%・35年返済・諸費用5%・固定資産税年15万円・
管理修繕費月3万円・売却費用4%。値は一例で、金利や価格の仮定が変われば結果は変わります。
金利の初期値1.0%は仮の値で、実際の全期間固定型の水準とは異なる場合があります（現在の水準は
このページでは確認していません）。</p>
<p>金利を動かした場合の分岐年も並べます。金利が上がるだけで分岐年は大きく延びます。</p>
{t2}
<p>初期値は、手元資金の運用利回り0%（頭金・諸費用を使うことの機会費用を見ない）、金利一定、
修繕の突発費用なし、住宅ローン控除なし、価格の年変動−1%（仮定）を含みます。機会費用・金利上昇・
突発の修繕を見ていない分、購入の総額は小さく出やすい前提です。</p>
<h2>入力して比べる</h2>
<form class="rb-form" id="f" onsubmit="return false" novalidate>
{_fields_html()}
<div class="rb-btns"><button type="button" id="go">比べる</button>
<button type="button" id="reset" class="sub">初期値に戻す</button></div>
</form>
<div id="r" aria-live="polite"></div>
<noscript><p>計算にはJavaScriptが必要です。上の早見表はJavaScriptなしでも読めます。</p></noscript>
<h2>使い方</h2>
<ol>
<li>今の家賃（または住みたい賃貸の家賃）と、検討している物件価格・頭金・金利・返済期間を入れます。</li>
<li>固定資産税と管理費・修繕積立金、売却時の費用、物件価格の年変動率（仮定）を入れます。</li>
<li>「比べる」を押すと、分岐年、年数ごとの総額の表とグラフ、選んだ年数での内訳が出ます。</li>
<li>前提を変えて何度か計算し、分岐年がどれだけ動くかを見てください。結果はコピーやCSV保存ができます。</li>
</ol>
<h2>計算の式と前提</h2>
<p>賃貸は払った分が戻りません。購入は、払ったお金の合計から、売ったときに手元に残るお金を引いた
ものが実質の総額になります。この違いを、住む年数 t（1〜40年）ごとに計算しています。</p>
<ul>
<li><strong>毎月返済額</strong>は元利均等で、借入額×月利÷（1−（1＋月利）のマイナス返済月数乗）です。
金利0%のときは借入額÷返済月数です。金利は全期間一定とします。</li>
<li><strong>賃貸の総額</strong>＝入居時に戻らない費用＋家賃の合計（年上昇率で段階的に変わる）＋
更新料（2年ごと、更新時点の家賃で計算）＋入居時費用の機会費用。</li>
<li><strong>購入の実質総額</strong>＝頭金＋購入時の諸費用＋返済の合計＋固定資産税の合計＋
管理費・修繕積立金の合計−税の戻り＋頭金・諸費用の機会費用−売却手取り。</li>
<li><strong>売却手取り</strong>＝仮定した売却価格×（1−売却費用率）−その時点の残りローン。
売却額が残債に届かない場合は負になり、不足分が購入の総額に加わります。</li>
<li><strong>分岐年</strong>は、購入の総額−賃貸の総額が0以下になる最初の年です。判定は丸める前の
値で行い、補間はしません。一度下回ったあと再び上回る年があれば、その旨も表示します。</li>
<li>金額の表示は円未満を四捨五入し、万円表示は小数第1位までです。</li>
</ul>
<h2>含めていないもの</h2>
<p>住宅ローン控除の自動計算（自分で入れた額だけ反映します）、修繕の突発費用、金利の変動、
ボーナス返済、繰り上げ返済、団体信用生命保険料の別建て、火災・地震保険の更新、家賃の値上げ交渉、
住み替えに伴う引っ越し費用、売却益の税金、家具・家電、相続は含めていません。手元資金の運用利回りは
頭金・諸費用・入居時費用の一括分にだけ掛け、月々の差額の再投資は計算しません。諸費用5%・
売却費用4%・維持費などの初期値は、公的な統計で裏付けた値ではなく、目安として置いた仮の値です。
見積りがあれば差し替えてください。</p>
<h2>具体例</h2>
<h3>例1: 初期値のまま（家賃12万円・価格4,500万円・価格変動−1%）</h3>
<p>毎月の返済額は約114,326円で、購入の総額が賃貸を下回るのは15年目からです。10年で売る場合は
購入のほうが約159.5万円多く（賃貸15,240,000円に対して購入16,835,164円）、15年では購入が
約11.7万円少なくなります。住む見込みが10年前後なら、この前提では賃貸の総額が小さいという結果です。</p>
<h3>例2: 家賃15万円で価格が横ばいの場合</h3>
<p>他の前提を初期値のまま、家賃15万円・物件価格の年変動率0%にすると分岐年は4年です。家賃が
高いほど、また価格の下落を小さく仮定するほど、分岐年は早くなります。逆に価格変動を−2%にすると、
家賃12万円では分岐年は33年まで延びます（早見表）。結論は前提で大きく変わるため、1つの数字だけで
決めず、前提を動かして幅を見てください。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>元利均等返済の式は金融の標準的な計算式で、このページの式は本文に全文を載せた自作の実装です。
固定資産税の仕組み（土地・家屋などの所有者に課税されること、標準税率など）は総務省
「<a href="{SOUMU_URL}" rel="noopener" target="_blank">固定資産税の概要</a>」で確認できます
（2026-12-24に確認）。税額そのものは利用者の入力で、このページは税制を計算に組み込んでいません。
諸費用・売却費用・維持費の初期値は仮の値であり、出典のある統計値ではありません（未確認）。</p>
<h2>注意書き</h2>
<p>特定の物件・借入・運用を勧める内容ではなく、将来の価格や金利を予想するものでもありません。
実際の返済額は金融機関の端数処理や手数料で変わります。契約・借入の前に、金融機関・不動産会社・
税理士などに条件を確認してください。入力した金額は端末の中だけで計算され、外部へ送信されません。</p>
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
                  "applicationCategory": "UtilityApplication", "operatingSystem": "Any",
                  "inLanguage": "ja", "url": f"https://kurashidatalab.com/{SLUG}/",
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        html = ctx["page"](site, NAME, DESC, _body(esc), "", jsonld=webapp,
                           hub=HUB, full_title=TITLE)
        return {"index.html": html,
                "calc.js": (SRC / "calc.js").read_text(encoding="utf-8"),
                "app.js": (SRC / "app.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "計算式は自作（ページ内に全文）。固定資産税の仕組みは総務省「固定資産税の概要」"
                      "（2026-12-24に確認）。初期値は仮の値",
            "licence": "前提条件をページ内に表示",
            "note": "入れた前提どおりの計算であり、将来の予想や購入・借入の助言ではありません。"
                    "契約・借入の前に金融機関などに条件を確認してください。"}
    return [site], {SLUG: (NAME, SHORT_DESC)}
