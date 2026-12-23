"""No.6 光回線 乗り換え・解約月の実質負担シミュレーター（/fiber-internet-cancel-cost/）。

計算は np_data/p06/src/calc.js（純粋関数）、画面は app.js。どちらも別ファイルとして配る。
"""
import json
import pathlib

SLUG = "fiber-internet-cancel-cost"
NAME = "光回線 乗り換え・解約月の実質負担シミュレーター"
H1 = "光回線 乗り換え・解約月の実質負担シミュレーター"
TITLE = "光回線の乗り換えはいつ得？解約月ごとの実質負担を計算｜くらしデータラボ"
DESC = ("月額・工事費の残り・違約金・キャッシュバックを入れると、何か月後に乗り換えると総支出が最も小さいかを"
        "折れ線で表示。入力は端末内だけで計算し送信しません。契約条件は各社の公式で確認してください。")
HUB = "living"
SRC = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p06" / "src"
SOUMU_URL = "https://www.soumu.go.jp/main_content/000924295.pdf"

# id, ラベル, 初期値, 最小, 最大, 単位, 補足
GROUPS = [
    ("今の回線", [
        ("curFee", "今の月額（工事費の割引を引いた後の請求額）", 5500, 0, 100000, "円/月",
         "請求書に載る、割引適用後の合計額を入れてください。工事費の割引前の額は入れないでください。"),
        ("ctorTotal", "工事費の総額", 26400, 0, 200000, "円", ""),
        ("ctorN", "工事費の分割回数（一括・無しは0）", 24, 0, 60, "回", ""),
        ("ctorPaid", "支払い済みの回数", 12, 0, 60, "回", "分割回数以下の数を入れてください。"),
        ("penalty", "解約違約金（契約期間内に解約したとき）", 4000, 0, 100000, "円", ""),
        ("freeFrom", "違約金がかからなくなる時期（今から。0＝すでに不要）", 6, 0, 120, "か月後", ""),
    ]),
    ("乗り換え先", [
        ("newFee", "新しい月額（割引適用後）", 4400, 0, 100000, "円/月", ""),
        ("initCost", "初期費用（事務手数料・機器代など）", 3300, 0, 200000, "円",
         "新旧の二重払い期間がある場合は、その分もここに含めてください。"),
        ("newCtor", "工事費の自己負担（実質無料なら0）", 0, 0, 200000, "円", ""),
        ("cashback", "キャッシュバック・還元の合計", 30000, 0, 300000, "円", ""),
        ("cbMonth", "還元を受け取る時期（乗り換え後）", 1, 1, 60, "か月目", ""),
    ]),
]
HORIZONS = [12, 24, 36, 48, 60]

FAQ = [
    ("工事費の残債はなぜ一括で請求されるの？",
     "「工事費実質無料」は、工事費を分割払いにして、毎月の割引で分割金を打ち消す仕組みで実現されているのが一般的です。"
     "途中で解約すると割引が止まり、残りの分割金の請求だけが残ります。扱いは各社の約款で異なるため、"
     "解約前に公式の案内か問い合わせ窓口で確認してください。"),
    ("更新月に解約すれば違約金は0円になる？",
     "更新月（契約期間の満了月など）だけ違約金がかからない契約が多いものの、無料になる期間の長さや条件は各社で異なります。"
     "このツールでは「違約金がかからなくなる時期」に、今から何か月後に無料になるかを入れて試せます。"),
    ("キャッシュバックはいつもらえる？",
     "申請の期限や受け取る時期は、各社の条件で決まっています。受け取り時期を遅く入れて、"
     "比べる期間の中に受け取れない場合（その場合は還元を引かない計算になります）を試すことができます。"),
    ("引っ越し先で同じ回線を使う場合は？",
     "引っ越し先で同じ事業者の回線を使う「移転」は、解約にあたらないことが多くあります。"
     "このツールは、今の回線を解約して別の回線に乗り換える場合の計算です。移転の扱いは契約先に確認してください。"),
    ("計算結果は確実？",
     "税込・日割りなし・還元は全額受け取れる、という前提での目安です。実際の請求額は契約内容で変わるため、"
     "申込みの前に公式の見積りで確認してください。"),
]

CSS = r"""
.fc-form fieldset{border:1px solid var(--line);border-radius:var(--radius);margin:.9rem 0;padding:.6rem .9rem .9rem}
.fc-form legend{font-weight:700;padding:0 .4rem}
.fc-row{margin:.55rem 0}
.fc-row label{display:block;margin:.1rem 0}
.fc-row .unit{margin-left:.4rem;color:var(--sub);font-size:.92rem}
.fc-row input,.fc-row select{width:12rem}
.fc-row .hint{color:var(--sub);font-size:.86rem;margin:.1rem 0 0}
.fc-form .err{color:#b12704;font-size:.9rem;margin:.15rem 0 0;font-weight:600}
.fc-form .err:empty{display:none}
.fc-btns{display:flex;flex-wrap:wrap;gap:.6rem;margin:.8rem 0}
.fc-btns .sub{background:#fff;border:1px solid #888c8c}
.fc-premise{background:#fff8e6;border:1px solid #f3a847;border-radius:var(--radius);padding:.6rem .9rem;margin:.8rem 0;font-size:.94rem}
#r .muted,.fc-form .muted{color:var(--sub);font-size:.9rem}
#r .warn{background:#fdecea;border:1px solid #b12704;border-radius:6px;padding:.4rem .7rem;color:#8a1f03}
.chartwrap{margin:.8rem 0}
.chartwrap canvas{display:block;width:100%;height:auto;background:#fff;border:1px solid var(--line);border-radius:6px}
.legend{font-size:.86rem;color:var(--sub)}
.legend .k1,.legend .k2{display:inline-block;width:1.4rem;height:0;border-top:3px solid #007185;vertical-align:middle;margin-right:.3rem}
.legend .k2{border-top:3px dashed #b12704}
#r input[type=range]{width:100%;padding:0;min-height:32px}
#r tr.sum th,#r tr.sum td{background:#f0f2f2;font-weight:700}
#r tr.min td{background:#fff3c4;font-weight:700}
#r details{margin:.8rem 0}
#r summary{cursor:pointer;font-weight:600;min-height:44px;display:flex;align-items:center}
#r td{text-align:right;white-space:nowrap}
#r th[scope=row]{font-weight:600;background:#fafafa}
"""


def _fields_html():
    out = []
    for legend, fields in GROUPS:
        rows = []
        for fid, label, d, mn, mx, unit, hint in fields:
            rows.append(
                f'<div class="fc-row"><label for="{fid}">{label}</label>'
                f'<input type="text" id="{fid}" name="{fid}" inputmode="numeric" autocomplete="off" '
                f'value="{d}" data-fc="1" data-def="{d}" data-min="{mn}" data-max="{mx}" '
                f'aria-describedby="err-{fid}"><span class="unit">{unit}（{mn:,}〜{mx:,}）</span>'
                + (f'<p class="hint">{hint}</p>' if hint else "")
                + f'<p class="err" id="err-{fid}" role="alert"></p></div>')
        out.append(f'<fieldset><legend>{legend}</legend>{"".join(rows)}')
        if legend == "乗り換え先":
            pass
        out.append("</fieldset>")
    hz = "".join(f'<option value="{h}"{" selected" if h == 36 else ""}>{h}</option>' for h in HORIZONS)
    out.append(
        '<fieldset><legend>比べる期間</legend><div class="fc-row"><label for="horizon">何か月分で比べるか</label>'
        f'<select id="horizon" name="horizon" data-fc="1" data-def="36" data-min="12" data-max="60" '
        f'aria-describedby="err-horizon">{hz}</select><span class="unit">か月</span>'
        '<p class="err" id="err-horizon" role="alert"></p></div></fieldset>')
    return "".join(out)


def _faq_html():
    return "".join(f"<h3>{q}</h3><p>{a}</p>" for q, a in FAQ)


def _body(esc):
    return f"""<style>{CSS}</style>
<h1>{esc(H1)}</h1>
<p>このツールは、光回線を別の回線に乗り換えるとき「今から何か月後に解約すると、比べる期間の総支出がいちばん小さくなるか」を、解約月ごとに計算して折れ線で並べます。契約の条件は事業者ごとに異なるため、結果は入力した条件での目安です。申込みや解約の前に、各社の公式の見積りや約款で確認してください。</p>
<div class="fc-premise"><strong>工事費が毎月の割引で相殺されている契約向け</strong>です。工事費の分割金が割引で打ち消されている前提で、今の月額には割引後の請求額を入れます。割引で相殺されず別に請求されている契約は対象外です（乗り換えない場合にも分割金が掛かるため、このツールの式では乗り換え有利に偏ります）。</div>
<form class="fc-form" id="fc-form" onsubmit="return false" novalidate>
{_fields_html()}
<div class="fc-btns"><button type="button" id="run">計算する</button><button type="button" id="reset" class="sub">入力を初期値に戻す</button></div>
<p class="muted">入力を変えたあとは「計算する」を押してください（自動では再計算しません）。個人情報・契約番号は入力しないでください。</p>
</form>
<div id="r" aria-live="polite"></div>
<noscript><p>このツールの利用にはJavaScriptが必要です。</p></noscript>
<h2>使い方</h2>
<ol>
<li>今の回線の月額（割引後の請求額）、工事費の総額・分割回数・支払い済みの回数、違約金とそれがかからなくなる時期を入れます。</li>
<li>乗り換え先の月額、初期費用、工事費の自己負担、キャッシュバックの合計と受け取る時期を入れ、比べる期間（12〜60か月）を選びます。</li>
<li>「計算する」を押すと、最も負担が小さい解約月と、乗り換えない場合との差が出ます。</li>
<li>折れ線グラフの横軸は「今から何か月後に解約するか」、縦軸は比べる期間全体の総支出です。赤の破線は乗り換えない場合、黄色い丸は最小の月です。</li>
<li>スライダーで解約月を動かすと、その月に解約した場合の内訳（月額・工事費の残り・違約金など）を確認できます。月別の全表はCSVで保存できます。</li>
</ol>
<h2>式と前提</h2>
<p>今から t か月分の今の月額を払った時点で解約し、比べる期間の合計が H か月（12〜60）だとして、乗り換える場合の総支出 Sw(t) は次の式で出します。t＝0 は今すぐ解約する場合で、t は 0 から H−1 まで計算します。</p>
<p><strong>Sw(t) ＝ 今の月額×t ＋ 工事費の残り R(t) ＋ 違約金 P(t) ＋ 初期費用 ＋ 工事費の自己負担 ＋ 新しい月額×(H−t) − 還元</strong></p>
<ul>
<li>工事費の残り R(t)：工事費の総額×（分割回数−支払い済み回数−t）÷分割回数 を、0以上の範囲で計算し、四捨五入します（0.5は切り上げ）。分割金をすべて払い終えた後は0円です。</li>
<li>違約金 P(t)：t が「違約金がかからなくなる時期」より前なら入力した違約金、その時期以降は0円です。</li>
<li>還元：受け取る時期が比べる期間の中に収まる場合（t＋受け取る月 ≦ H）だけ引きます。期間外になる場合は引きません。</li>
<li>乗り換えない場合の総支出：今の月額×H。工事費は割引で打ち消されている前提のため足しません。</li>
</ul>
<p>「工事費が実質無料」は、工事費を分割払いにし、毎月の割引でその分割金を打ち消す仕組みで実現されているのが一般的です。途中で解約すると割引が止まり、残りの分割金の請求が残ります。総務省の公開資料には、解約に伴って請求できる工事費は契約期間に応じて低減した額とする考え方や、違約金等は月額料金に相当する額を超えて請求できないという規律の概要が示されています（出典は下記）。ただし細かい扱いは各社の約款で異なります。</p>
<p>前提：税込、日割りなし、解約月の月額は満額、新旧の二重払い期間は「乗り換え先の初期費用」に含めて入力、各社の約款で違う細部は反映しません。違約金の上限に関する制度は一般論にとどめ、金額は断定しません。</p>
<h2>具体例① 6か月後〜12か月後が最も負担が小さい場合</h2>
<p>今の月額5,500円、工事費26,400円を24回払いで12回支払い済み、違約金4,000円（6か月後からは不要）。乗り換え先は月額4,400円、初期費用3,300円、キャッシュバック30,000円（1か月目に受け取り）で、36か月で比べた例です。</p>
<p>今すぐ乗り換えると総支出は148,900円です。違約金がかからなくなる6か月後から12か月後までは144,900円で同額になり、今すぐより4,000円低くなります。乗り換えない場合は198,000円なので、この条件では最小の場合で53,100円の差になります。12か月後で工事費の残りがなくなると、その後は1か月待つごとに月額の差1,100円ぶん高くなり、13か月後には146,000円です。待ちすぎると、また高くなる点に注意してください。</p>
<h2>具体例② 違約金が大きくても今乗り換える方が低い場合</h2>
<p>今の月額6,000円、違約金10,000円（12か月後から不要）、乗り換え先の月額4,000円、工事費の残りや初期費用、還元は無し、24か月で比べた例です。今すぐ乗り換えると総支出は106,000円、12か月待って違約金を避けると120,000円、乗り換えない場合は144,000円です。違約金が大きくても、待って月額の差（月2,000円）を払い続けるより、今払った方が低くなる場合があります。</p>
<h2>よくある質問</h2>
{_faq_html()}
<h2>出典</h2>
<p>計算式はこのページの「式と前提」に全文を載せた自作のものです。契約条件（月額・工事費・違約金・還元など）は利用者が入力した値で、このツールは保存も送信もしません。制度の一般情報については、総務省「電気通信事業法施行規則の一部を改正する省令（令和４年総務省令第６号）の一部改正について（諮問第3177号）」（令和6年1月付の資料、<a href="{SOUMU_URL}" target="_blank" rel="noopener">総務省の公開資料</a>）の「規律の概要」をご覧ください。内容は令和6年1月付の資料（2026年12月24日に取得）にもとづく一般論で、その後に制度が変わっている場合があるため、契約ごとの扱いは各社の約款で確認してください。</p>
<h2>注意書き</h2>
<ul>
<li>結果は目安であり、契約・申込みの助言ではありません。</li>
<li>最新の条件は、各事業者の公式サイトや契約書面で確認してください。</li>
<li>入力した内容はこの端末の中だけで計算し、外部へ送信しません。個人情報や契約番号は入力しないでください。</li>
</ul>
<script type="application/ld+json">{json.dumps(_faq_ld(), ensure_ascii=False)}</script>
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
        webapp = {"@type": "WebApplication", "name": NAME, "applicationCategory": "FinanceApplication",
                  "operatingSystem": "Web", "inLanguage": "ja",
                  "url": f"https://kurashidatalab.com/{SLUG}/",
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        html = ctx["page"](site, TITLE.split("｜")[0], DESC, _body(esc), "", jsonld=webapp,
                           hub=HUB, full_title=TITLE)
        return {"index.html": html,
                "calc.js": (SRC / "calc.js").read_text(encoding="utf-8"),
                "app.js": (SRC / "app.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "計算式は自作（ページ内に全文）。制度の一般情報は総務省の公開資料",
            "licence": "契約条件は利用者の入力",
            "note": "結果は目安であり、契約・申込みの助言ではありません。最新の条件は各事業者の公式で確認してください。"}
    desc = {SLUG: (NAME, "解約月ごとの総支出を折れ線で比べ、乗り換えの得な時期を探す")}
    return [site], desc
