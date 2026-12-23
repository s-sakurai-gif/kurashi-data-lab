"""No.33 スマホ 4年間の実質総額を比べる（/smartphone-plan-total-cost/）。

仕様書 batch-07 第33章の実装。計算は np_data/p33/src/calc.js（純粋関数）、
画面は app.js。料金表は持たず、初期値は計算の例（実在のプランの料金ではない）。
"""
import json
import pathlib

SLUG = "smartphone-plan-total-cost"
NAME = "スマホ 4年間の実質総額を比べる"
TITLE = "スマホ4年間の実質総額を比べる｜返却・割引・還元の計算 | くらしデータラボ"
DESC = ("端末代・分割・返却プログラム・回線料金・割引・還元を入れて、4年間の総額と月あたりの"
        "実質負担を計算します。返却できなかったときの追加負担も別に表示します。")
HUB = "living"
SRC = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p33" / "src"

# key, ラベル, 単位, 初期値A, 初期値B, 補足
FIELDS = [
    ("P", "端末の本体価格", "円", 144000, 144000, ""),
    ("d", "頭金", "円", 0, 0, ""),
    ("fee", "分割の手数料の総額", "円", 0, 0, ""),
    ("n", "分割回数（一括は1）", "回", 48, 24, ""),
    ("k", "返却する月（その回数の支払いの後）", "か月", 24, "", ""),
    ("g", "返却時の手続き費用", "円", 0, "", ""),
    ("f", "返却できない場合の追加負担（残りの支払いに加えて）", "円", 22000, "", ""),
    ("resale", "手放すときの買い取り見込み額", "円", 0, 0, "返却しない場合に引きます"),
    ("m", "回線の月額料金", "円/月", 3000, 3000, ""),
    ("q", "月額割引", "円/月", 1000, 0, ""),
    ("L", "割引の期間", "か月", 12, 0, ""),
    ("o", "オプションの月額", "円/月", 0, 0, ""),
    ("O", "オプションの期間", "か月", 0, 0, ""),
    ("s", "事務手数料などの初期費用", "円", 3850, 3850, ""),
    ("x", "乗り換えの際にかかった費用", "円", 0, 0, "転出手数料など"),
    ("cb", "キャッシュバック（受け取れる）", "円", 10000, 0, ""),
    ("pt", "ポイント還元の合計", "ポイント", 0, 0, ""),
    ("pv", "ポイント1つの価値", "％", 100, 100, "1ポイント=1円なら100"),
]

FAQ = [
    ("「実質◯円」とは何ですか？",
     "返却を前提に、残りの支払いが免除された後の負担額を指すことが多い表示です。"
     "免除の条件（返却すること、端末の状態、期間など）を満たさなければ、残りの支払いが残ります。"
     "このページでは、返却できた場合とできなかった場合の合計を分けて表示します。"),
    ("返却しない場合はどうなりますか？",
     "残債（残りの分割金）の支払いに加えて、各社の定める追加負担がかかる場合があります。"
     "「返却できない場合の追加負担」の欄にその額を入れると、合計がどう変わるか確かめられます。"),
    ("乗り換えのキャッシュバックは誰でも受け取れますか？",
     "申し込み経路、利用期間、オプション加入など、各社の条件によります。"
     "このツールは「受け取れる」前提の金額を入れる作りなので、条件を満たせない場合は"
     "キャッシュバックを0にして計算し直してください。"),
    ("4年より短い・長い期間で比べたいのですが？",
     "比べる期間は12〜72か月の範囲で変えられます。返却する月より短い期間を選ぶと、"
     "返却はまだ起きないものとして、端末代は全額を計上します。残債は将来払う義務があるためです。"),
    ("どの会社が安いですか？",
     "このページは料金表を持たないため、会社やプランの評価はしません。"
     "検討中のプランの数字をご自身で入れて、同じ期間・同じ条件で比べてください。"),
]

TOOLS = [
    ("tax-discount", "税込・税抜・割引の計算"),
    ("warikan", "割り勘・端数調整"),
    ("electricity-cost", "家電の電気代"),
    ("commuter-pass", "定期代と回数券の損益分岐"),
    ("wage-convert", "時給・月給・年収の換算"),
    ("furusato-tax", "ふるさと納税 控除上限の目安"),
]

CSS = r"""
.tool{border:1px solid var(--line);border-radius:var(--radius);padding:1rem;margin:1rem 0;background:#f7f9f9}
.err{color:#b12704;font-size:.9rem;margin:.2rem 0}
.note{color:var(--sub);font-size:.9rem}
.plans{display:grid;grid-template-columns:repeat(auto-fit,minmax(16rem,1fr));gap:1rem}
.plan fieldset{border:1px solid var(--line);border-radius:var(--radius);padding:.6rem .9rem .9rem;margin:0}
.plan label{display:block;margin:.55rem 0 .15rem;font-size:.92rem}
.plan input[type=text],.plan input[type=number]{width:100%;min-height:44px;box-sizing:border-box}
.plan .check{display:flex;gap:.5rem;align-items:flex-start;margin:.7rem 0}
.plan .check input{width:1.3rem;height:1.3rem;flex:none}
.badge{display:inline-block;background:#e7f5ec;color:#0a5c2e;border:1px solid #0a5c2e;border-radius:999px;padding:.05rem .55rem;font-size:.8rem;font-weight:700}
@media (prefers-color-scheme:dark){.tool{background:#1d242c}.badge{background:#12301e;color:#8fd9a8}}
"""


def _plan_html(esc, pid, defaults_idx):
    rows = []
    for key, label, unit, va, vb, hint in FIELDS:
        val = (va, vb, "")[defaults_idx]
        hint_html = f' <span class="note">（{esc(hint)}）</span>' if hint else ""
        rows.append(
            f'<label for="{key}_{pid}">{esc(label)}（{esc(unit)}）{hint_html}</label>'
            f'<input id="{key}_{pid}" name="{key}_{pid}" type="text" inputmode="numeric" '
            f'value="{val}" autocomplete="off">'
            f'<p class="err" id="err_{key}_{pid}" role="alert" hidden></p>')
        if key == "n":
            checked = " checked" if pid == "A" else ""
            rows.append(
                f'<div class="check"><input type="checkbox" id="prog_{pid}"{checked}>'
                f'<label for="prog_{pid}">返却プログラムを使う</label></div>')
        if key == "f":
            rows.append(
                f'<div class="check"><input type="checkbox" id="rebuy_{pid}">'
                f'<label for="rebuy_{pid}">返却後は同じ条件で次の端末を買う</label></div>')
    hidden = " hidden" if pid == "C" else ""
    return (f'<section class="plan" id="plan-{pid}"{hidden}><fieldset>'
            f'<legend><label for="name_{pid}">プラン名</label> '
            f'<input id="name_{pid}" type="text" value="プラン{pid}" maxlength="12"></legend>'
            + "".join(rows) + "</fieldset></section>")


def _body(esc):
    plans = "".join(_plan_html(esc, pid, i) for i, pid in enumerate("ABC"))
    faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
    tools = "".join(f'<li><a href="/{s}/">{esc(n)}</a></li>' for s, n in TOOLS)
    return f"""
<style>{CSS}</style>
<h1>{esc(NAME)}</h1>
<p>「実質◯円」という表示は、返却や割引、還元の条件がそろったときの足し算です。条件が1つ外れると合計は大きく変わります。このページでは、検討中のプランの数字を入れて、比べる期間（初期は48か月＝4年間）の総額と月あたりの実質負担を計算します。返却できなかった場合の合計も分けて出すので、条件を満たせなかったときの負担まで見比べられます。</p>
<p class="note">入力欄の最初の数字は計算の例で、実在のプランの料金ではありません。数字はすべて税込で入れてください。各社の条件は公式の案内で確認してください。入力した数字はこの端末の中だけで計算し、外部へ送信しません。ブラウザの開発者ツールのネットワーク欄を開いたまま実行して、通信が増えないことを確認できます。</p>
<form id="calc-form" class="tool" novalidate>
<p><label for="H">比べる期間（か月、12〜72）</label>
<input id="H" type="text" inputmode="numeric" value="48" autocomplete="off"></p>
<p class="err" id="err_H" role="alert" hidden></p>
<div class="plans">{plans}</div>
<p><button type="button" id="add-c">プランCを追加</button>
<button type="submit" id="go">計算する</button>
<button type="button" id="reset">入力をリセット</button></p>
<div id="r" aria-live="polite"></div>
</form>
<h2>使い方</h2>
<ol>
<li>比べる期間を決めます。買い替えの周期に合わせるなら48か月、2年で見直すなら24か月が目安です。</li>
<li>プランごとに、本体価格・頭金・分割回数を入れます。返却プログラムを使う場合はチェックを入れ、返却する月と、返却できない場合の追加負担を入れます。</li>
<li>回線の月額料金と割引（額と期間）、オプション、初期費用、キャッシュバックやポイント還元を入れます。ポイントは「1つの価値」を％で入れます（1ポイント=1円なら100、半分の価値で見るなら50）。</li>
<li>「計算する」を押すと、内訳と合計、月あたりの実質負担が出ます。3つ比べたいときは「プランCを追加」を押してください。全欄を空にしたプランは比較から外れます。</li>
</ol>
<h2>式と前提</h2>
<p>金額はすべて整数の円（税込）です。分割払いの対象額は「本体価格−頭金＋分割の手数料の総額」で、1回あたりの分割金は対象額を分割回数で割った商（切り捨て）、端数は初回に上乗せします。手数料を分割金に上乗せする扱いは近似で、実際の按分は各社で異なります。</p>
<ul>
<li>返却プログラムなし: 端末代＝本体価格＋手数料−買い取り見込み額。比べる期間が分割回数より短くても、残債は将来払う義務があるため全額を計上します。</li>
<li>返却プログラムあり: 1周期の端末代＝頭金＋返却する月までの支払い済み額＋手続き費用。返却できなかった場合は、残債と追加負担が加わります。</li>
<li>「返却後は同じ条件で次の端末を買う」を入れると、比べる期間の中に周期が何回入るかを数えて掛けます。最後に周期の途中まで進んだ端末は、返却の月数に達していないため価格全額（買い取り見込み額を引いた額）を計上します。</li>
<li>回線料金は月ごとに「月額−割引（割引期間内だけ）」を足し、割引が月額を上回る月は0円で打ち止めにします。オプションは月額×期間（比べる期間まで）です。</li>
<li>合計＝端末代＋回線料金＋オプション＋初期費用・乗り換え費用−キャッシュバック−ポイント換算額。月あたりは合計を比べる期間で割り、四捨五入します。</li>
</ul>
<p>含まないもの: 解約金、故障・修理、保険料、下取り額の変動、返却後の次の端末の費用（「同じ条件で次の端末を買う」を入れていない場合）。買い取り見込み額は将来の価格の約束ではないため、0で計算した場合もあわせて見てください。</p>
<h2>具体例</h2>
<h3>例1: 初期値のプランAとプランB</h3>
<p>プランAは本体144,000円を48回払い、24か月目に返却する例です。1回あたり3,000円なので、返却までに払うのは72,000円。回線は月3,000円で最初の12か月は1,000円割引のため132,000円、初期費用3,850円、キャッシュバック10,000円を引いて、合計は197,850円、月あたり4,122円です。ただし返却後の端末代は含まれていないため、このままではプランBと条件がそろわず、「合計が最小」の印は出ません。返却できなかった場合は残債72,000円と追加負担22,000円が加わり、合計291,850円（月あたり6,080円）になります。</p>
<p>プランBは同じ本体を24回払いで買い切り、割引も還元もない例です。端末代144,000円、回線144,000円、初期費用3,850円で合計291,850円、月あたり6,080円。プランAで返却できなかった場合と同額になるのは、この例の数字の組み合わせによるものです。</p>
<h3>例2: 返却のたびに同じ条件で買い替える場合</h3>
<p>プランAで「返却後は同じ条件で次の端末を買う」を入れると、48か月の間に24か月の周期が2回入ります。端末代は72,000円×2＝144,000円、合計は269,850円、月あたり5,622円です。2回とも返却できなかった場合の追加負担は94,000円×2＝188,000円で、合計457,850円（月あたり9,539円）まで増えます。返却を前提にした表示ほど、返却できない場合の数字も並べて見ることが大切です。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>計算式はこのページの「式と前提」に全文を載せた自前の整理で、公的な統計や規格に基づくものではありません。料金・条件の実データは持たず、初期値は計算の例です（2026-12-24に作成）。各社の返却プログラムの免除条件や端数の扱いは未確認のため、実際の計算と差が出る場合があります。契約の条件は各社の公式の案内で確認してください。</p>
<h2>注意書き</h2>
<ul>
<li>結果は目安の計算であり、特定の会社・プランの評価や、契約の助言ではありません。</li>
<li>還元は条件を満たして受け取れる前提の金額を入れてください。受け取れない場合は0で計算し直してください。</li>
<li>入力した数字は送信も保存もされません。個人を特定する情報は入力しないでください。</li>
</ul>
<h2>あわせて使うツール</h2>
<ul>{tools}</ul>
<script src="calc.js"></script>
<script src="app.js"></script>
"""


def _faq_ld():
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q,
         "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}


def register(ctx):
    esc = ctx["esc"]

    def build(site):
        webapp = {"@type": "WebApplication", "name": NAME,
                  "applicationCategory": "UtilitiesApplication",
                  "operatingSystem": "Any (Web browser)", "inLanguage": "ja",
                  "url": f"https://kurashidatalab.com/{SLUG}/", "description": DESC,
                  "isAccessibleForFree": True,
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        body = _body(esc) + ('<script type="application/ld+json">'
                             + json.dumps(_faq_ld(), ensure_ascii=False) + "</script>")
        html = ctx["page"](site, NAME, DESC, body, "", jsonld=webapp,
                           hub=HUB, full_title=TITLE)
        return {"index.html": html,
                "calc.js": (SRC / "calc.js").read_text(encoding="utf-8"),
                "app.js": (SRC / "app.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "計算式は自前の整理（ページ内に全文）。料金の実データは持たず初期値は計算の例（2026-12-24作成）",
            "licence": "契約条件は利用者の入力",
            "note": "結果は目安の計算です。各社の条件は公式の案内で確認してください。入力は送信されません。"}
    desc = {SLUG: (NAME, DESC)}
    return [site], desc
