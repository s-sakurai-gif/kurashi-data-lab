"""No.15 給湯器の買い替え 10年総額で比較（/water-heater-total-cost/）。

計算は np_data/p15/core.js（純粋関数）、画面は app.js。別ファイルとして配る。
初期値は説明用の例で、実勢価格の統計ではない（画面と本文に明記）。
"""
import json
import pathlib

SLUG = "water-heater-total-cost"
NAME = "給湯器の買い替え 10年・15年の総額比較"
TITLE = "給湯器の買い替え 10年・15年の総額比較｜ガス・エコキュート・ハイブリッド | くらしデータラボ"
DESC = ("本体・工事費、世帯人数と湯量から出した年間の光熱費、耐用年数を入れて、ガス給湯器・"
        "エコキュート・ハイブリッドの10年・15年の総額を比べます。単価と効率は自分の数字に置き換えられます。")
HUB = "living"
SRC = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p15"

FAQ = [
    ("エコキュートは何年で元が取れますか。",
     "初期値の例では、本体・工事費の差額350,000円を年間の光熱費の差"
     "（73,982円−44,371円で約29,612円）だけで回収するには約11.8年かかります。"
     "ただし総額の比較では、ガス給湯器の買い替え費250,000円が入る11年目から"
     "エコキュートの総額が下回ります。入力の数字で変わるため、自分の見積もりと"
     "検針票の単価で比べ直してください。"),
    ("光熱費の単価は何を入れればいいですか。",
     "検針票の従量単価を入れます。ガスは円/㎥、電気は給湯に使う時間帯の平均の"
     "円/kWhです。基本料金は含めません。ガスをやめることで基本料金が下がる場合は、"
     "その年間額を「ガス解約で減る年間基本料金」に入れてください。"),
    ("年間給湯効率（APF）とは何ですか。",
     "1年を通じて、投入した電力量に対して得られる給湯熱量の比です。"
     "カタログに載る機種の値を入れてください。保温の電気代を含むかどうかは"
     "機種の表示の定義によるため、カタログの注記も確認してください。"),
    ("補助金はどう入れますか。",
     "制度は国・自治体で条件と金額が変わるため、このページでは金額を自動では"
     "取りません。自分で調べた金額を「補助金など」に入れてください。"
     "補助金は初回の負担からだけ引き、買い替え時には引いていません。"),
    ("耐用年数を過ぎたらどう計算しますか。",
     "同じ本体・工事費で買い替えると仮定して、耐用年数を過ぎた翌年に費用を足します。"
     "物価の上昇は入れていません。比べる年数が耐用年数以下なら買い替え費は0円です。"),
]

CSS = """
.wh-form fieldset{border:1px solid var(--line);border-radius:var(--radius);margin:.9rem 0;padding:.6rem .9rem .9rem}
.wh-form legend{font-weight:700;padding:0 .4rem}
.wh-row{margin:.55rem 0}
.wh-row label{display:block;margin:.1rem 0}
.wh-row input,.wh-row select{width:12rem}
.wh-row .unit{margin-left:.4rem;color:var(--sub);font-size:.92rem}
.wh-form .err{color:#b12704;font-size:.9rem;margin:.15rem 0 0;font-weight:600}
.wh-form .err:empty{display:none}
.wh-note{background:#fff8e6;border:1px solid #f3a847;border-radius:var(--radius);padding:.6rem .9rem;margin:.8rem 0}
.wh-warn{background:#fdecea;border:1px solid #b12704;border-radius:6px;padding:.4rem .7rem;color:#8a1f03}
.wh-best td,.wh-best th{background:#fff3c4}
.wh-legend{font-size:.92rem}
#r td{text-align:right;white-space:nowrap}
#r th[scope=row]{text-align:left}
.wh-form table input{width:8.5rem}
@media(max-width:640px){.wh-row input,.wh-row select{width:100%}.wh-form table input{width:7rem}}
"""

# id, ラベル, 初期値, 単位, 範囲表示
FIELDS1 = [
    ("people", "世帯人数", 4, "人", "1〜10"),
    ("liters", "1人1日の湯量（給湯温度での量）", 115, "L/人/日", "5〜300"),
    ("thot", "給湯温度", 40, "℃", "30〜60"),
    ("tin", "給水温度（年平均）", 15, "℃", "0〜30"),
]
FIELDS2 = [
    ("gasprice", "ガスの従量単価", 180, "円/㎥（または円/kg）", "0〜1,000"),
    ("geff", "ガス給湯器の熱効率", 95, "%", "50〜100"),
    ("eprice", "電気の単価（給湯に使う時間帯の平均）", 30, "円/kWh", "0〜100"),
    ("cope", "エコキュートの年間給湯効率（APF）", "3.3", "", "1.0〜6.0"),
    ("hpshare", "ハイブリッドのヒートポンプ負担率", 70, "%", "0〜100"),
    ("coph", "ハイブリッドのヒートポンプ効率", "3.0", "", "1.0〜6.0"),
    ("growth", "光熱費の年上昇率", 0, "%/年", "−5〜10"),
]
WAYS = [("A", "ガス給湯器", 250000, 10), ("B", "エコキュート", 600000, 15),
        ("C", "ハイブリッド", 700000, 15)]


def _row(fid, label, val, unit, rng):
    return (f'<div class="wh-row"><label for="{fid}">{label}</label>'
            f'<input type="text" id="{fid}" name="{fid}" inputmode="decimal" '
            f'value="{val}" aria-describedby="err-{fid}">'
            f'<span class="unit">{unit}（{rng}）</span>'
            f'<p class="err" id="err-{fid}" role="alert"></p></div>')


def _form():
    out = ['<form class="wh-form" onsubmit="return false" novalidate>']
    out.append("<fieldset><legend>① お湯の使い方</legend>")
    out += [_row(*f) for f in FIELDS1]
    out.append("<p>初期値は、4人世帯・1日460L（115L×4人）の例です。</p></fieldset>")
    out.append("<fieldset><legend>② エネルギーの単価・効率</legend>")
    out.append('<div class="wh-row"><label for="gastype">ガスの種類</label>'
               '<select id="gastype"><option value="city" selected>都市ガス'
               '（熱量45MJ/㎥として計算）</option><option value="manual">手入力</option>'
               "</select></div>")
    out.append(_row("gasmj", "ガスの熱量", 45, "MJ/㎥（またはMJ/kg。単価と同じ単位）", "20〜130")
               .replace('value="45"', 'value="45" readonly'))
    out += [_row(*f) for f in FIELDS2]
    out.append("</fieldset>")
    out.append("<fieldset><legend>③ 3つの方式の費用</legend>")
    out.append("<p>初期値の価格・耐用年数は説明用の例です（実勢の統計ではありません）。"
               "見積書の数字に置き換えてください。</p>")
    out.append('<div class="twrap"><table><thead><tr><th>項目</th>')
    for x, name, _init, _life in WAYS:
        out.append(f'<th><label for="name{x}">方式{x}の名称</label>'
                   f'<input type="text" id="name{x}" value="{name}"></th>')
    out.append("</tr></thead><tbody>")
    rows = [("init", "本体＋工事費（円）", 2), ("sub", "補助金など（円）", None),
            ("main", "年間メンテ費（円）", None), ("life", "耐用年数（年）", 3)]
    for key, label, idx in rows:
        out.append(f'<tr><th scope="row">{label}</th>')
        for way in WAYS:
            val = way[idx] if idx else 0
            fid = f"{key}{way[0]}"
            out.append(f'<td><input type="text" id="{fid}" inputmode="numeric" value="{val}" '
                       f'aria-label="{way[1]} {label}" aria-describedby="err-{fid}">'
                       f'<p class="err" id="err-{fid}" role="alert"></p></td>')
        out.append("</tr>")
    out.append("</tbody></table></div>")
    out.append(_row("gasbase", "ガス解約で減る年間基本料金（Bのみ）", 0, "円/年", "0〜100,000"))
    out.append("</fieldset>")
    out.append("<fieldset><legend>④ 比べる年数</legend>")
    out.append(_row("years", "比べる年数", 10, "年", "1〜30"))
    out.append("</fieldset>")
    out.append('<p><button type="button" id="run">総額を比べる</button> '
               '<button type="button" id="reset">初期値に戻す</button></p>')
    out.append("</form>")
    return "".join(out)


def _body(esc):
    faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q,
         "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
    return f"""<style>{CSS}</style>
<h1>給湯器の買い替え 10年・15年の総額を比べる</h1>
<p>ガス給湯器（高効率）、エコキュート（自然冷媒ヒートポンプ給湯機）、
ハイブリッド給湯器の3方式について、本体・工事費と年間の光熱費、耐用年数を過ぎたときの
買い替え費まで入れた総額を比べます。何年目に総額の順位が入れ替わるかも表示します。</p>
<div class="wh-note"><strong>初期値は説明用の例です。</strong>
見積書・検針票・カタログの数字に置き換えてください。補助金は制度ごとに条件と金額が
変わるため、自分で調べた金額を入れてください。このページのプログラムは入力を送信しません。
入力は保存もされません。</div>
{_form()}
<div id="r" aria-live="polite"></div>
<noscript><p>このツールの利用にはJavaScriptが必要です。</p></noscript>
<h2>使い方</h2>
<ol>
<li>①に世帯人数と1人1日の湯量、給湯温度と給水温度を入れます。湯量は風呂・シャワー・台所の
給湯をまとめた量です。</li>
<li>②に検針票の従量単価と、カタログの効率の値を入れます。都市ガスの熱量は45MJ/㎥として
計算する初期値で、手入力に切り替えると変えられます。プロパンガスは単価と熱量を
同じ単位（円/kgとMJ/kg）で入れてください。</li>
<li>③に見積書の本体＋工事費、調べた補助金の金額、年間メンテ費、想定する耐用年数を入れます。</li>
<li>④で比べる年数を決めて「総額を比べる」を押すと、年間の光熱費、指定年数・10年・15年の
総額、1〜30年の推移グラフ、順位が入れ替わる年が出ます。</li>
</ol>
<h2>式と前提</h2>
<p>年間の給湯熱量 Q（MJ/年）は、世帯人数×1人1日の湯量（L）×4.186×（給湯温度−給水温度）
÷1000×365 で出します。4.186は水の比熱（kJ/(kg・K)）で、水1Lを1kgとしています。
電力量への換算は1kWh=3.6MJです。</p>
<ul>
<li>ガス給湯器: ガス使用量 = Q ÷（熱効率 × ガスの熱量）。年間光熱費 = ガス使用量 × 従量単価。</li>
<li>エコキュート: 電力量 =（Q÷3.6）÷ 年間給湯効率。年間光熱費 = 電力量 × 電気単価
− ガス解約で減る年間基本料金（0円未満にはしません）。</li>
<li>ハイブリッド: 給湯熱量のうちヒートポンプ負担率の分を電気、残りをガスでまかなうとして、
それぞれの使用量に単価を掛けて合計します。</li>
<li>総額 =（本体＋工事費 − 補助金など。0円未満にはしません）＋ 年間光熱費の累計
（年上昇率を入れた場合は等比級数で計算）＋ 年間メンテ費×年数 ＋ 買い替え費。
買い替え費は、耐用年数を過ぎるたびに本体＋工事費を1回分足します（補助金は初回のみ）。</li>
</ul>
<p>含めていないもの: 暖房、風呂の追い焚き、太陽光発電の自家消費、料金プランの段階制や
時間帯別の単価の細部、基本料金（ガス解約分を除く）、設置場所の工事条件の違い。
実際の光熱費は使い方と設置条件で変わるため、結果は目安です。</p>
<h2>具体例1: 4人世帯・1日460Lの初期値</h2>
<p>初期値（給湯40℃・給水15℃、ガス180円/㎥・熱効率95%、電気30円/kWh、
年間給湯効率3.3）の年間給湯熱量は17,570.7MJで、年間の光熱費はガス給湯器73,982円、
エコキュート44,371円、ハイブリッド56,360円です。10年の総額はガス給湯器989,820円、
エコキュート1,043,705円、ハイブリッド1,263,599円で、この条件ではガス給湯器が低くなります。
15年ではガス給湯器の買い替え費が加わり、ガス給湯器1,609,731円、エコキュート1,265,558円、
ハイブリッド1,545,399円と順位が入れ替わります。比べる年数で結論が変わる点が、この計算の要点です。</p>
<h2>具体例2: 1人世帯・1日60Lの場合</h2>
<p>1人・60L・給水10℃（他は初期値）では年間給湯熱量は2,750.2MJで、年間の光熱費は
ガス給湯器11,580円、エコキュート6,945円、ハイブリッド8,822円です。
湯量が少ないと光熱費の差そのものが小さくなり、本体・工事費の差が総額に効いてきます。
人数と湯量を自分の家庭に合わせて入れ直すことが大切です。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>水の比熱4.186kJ/(kg・K)と1kWh=3.6MJは物理の定数・換算です。都市ガスの熱量45MJ/㎥と
初期値の単価・効率・価格・耐用年数は説明用の例で、出典のある統計ではありません
（未確認の値を実勢のように扱わないため、画面でも「例」と表示しています）。
単価・効率・価格は利用者が入力した値を使います。更新日: 2026-12-24。</p>
<h2>注意書き</h2>
<ul>
<li>結果は入力した条件での目安であり、購入の判断を保証するものではありません。
見積もりの内訳と設置条件は事業者に確認してください。</li>
<li>補助金の制度名・金額はこのページに載せていません。国・自治体の公式案内で確認してください。</li>
<li>「エコキュート」は事業者・団体が使う名称です。一般名称は自然冷媒ヒートポンプ給湯機です。</li>
</ul>
<h2>あわせて使うツール</h2>
<ul>
<li><a href="/electricity-cost/">家電の電気代を計算</a></li>
<li><a href="/fuel-cost/">燃費・ガソリン代の計算</a></li>
<li><a href="/payback-period/">回収期間（ペイバック）の計算</a></li>
<li><a href="/subsidy-list/">補助金・助成金の公募一覧</a></li>
</ul>
<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>
<script src="core.js"></script>
<script src="app.js"></script>
"""


def register(ctx):
    esc = ctx["esc"]

    def build(site):
        webapp = {"@type": "WebApplication", "name": NAME,
                  "applicationCategory": "UtilitiesApplication",
                  "operatingSystem": "Web", "inLanguage": "ja",
                  "url": f"https://kurashidatalab.com/{SLUG}/",
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        html = ctx["page"](site, NAME, DESC, _body(esc), "", jsonld=webapp,
                           hub=HUB, full_title=TITLE)
        return {"index.html": html,
                "core.js": (SRC / "core.js").read_text(encoding="utf-8"),
                "app.js": (SRC / "app.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "計算式はページ内に全文。初期値は説明用の例（実勢の統計ではない）",
            "licence": "単価・効率・価格は利用者の入力",
            "note": "結果は入力した条件での目安です。見積もりと補助金の公式案内を確認してください。"}
    desc = {SLUG: (NAME, "本体・工事費と光熱費、買い替え費まで入れた10年・15年の総額を3方式で比較")}
    return [site], desc
