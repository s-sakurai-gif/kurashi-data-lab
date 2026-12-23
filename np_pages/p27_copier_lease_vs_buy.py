"""No.27 複合機のリースと購入 5年総額比較（/copier-lease-vs-buy/）。"""
import html
import json
import pathlib
import re

DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p27"
SLUG = "copier-lease-vs-buy"
NAME = "複合機のリースと購入 5年総額比較"
TITLE = "複合機のリースと購入を5年総額で比較｜カウンター料金・分岐枚数つき | くらしデータラボ"
DESC = ("見積書の月額・カウンター料金・月間印刷枚数を入れると、リースと購入の総額と"
        "1枚あたり単価を並べて比べられます。印刷枚数が変わったときの分岐点も表示します。")
SHORT = (NAME, "複合機のリース月額・カウンター単価・印刷枚数と購入価格を入れると、期間中の総額・"
               "1枚あたり単価・枚数が増えたときの分岐点を同じ条件で比べられます。")
HUB = "industry"
BASE = "https://kurashidatalab.com"
LINKS = [("mitsumori-pdf", "見積書PDF作成"), ("print-paper", "印刷用紙の必要枚数"),
         ("tax-discount", "消費税・割引計算"), ("mortgage-calc", "住宅ローン返済額"),
         ("warikan", "割り勘計算")]
FAQ = [
    ("カウンター料金とは何ですか？",
     "複合機で印刷した枚数に応じて課金される、1枚あたりの単価のことです。白黒とカラーで単価が分かれている見積もりが多く、"
     "トナーや保守部品の費用が単価に含まれている場合があります。月ごとの無料枚数が決まっている契約では、その枚数を超えた分だけが課金されます。"),
    ("保守料がカウンター料金に含まれる見積もりはどう入れますか？",
     "固定の保守料の欄を0にして、カウンター単価にそのまま見積書の単価を入れてください。反対に、保守料が月額の固定額として"
     "別に書かれている見積もりでは、固定額の欄にその金額を入れます。同じ費用を両方に入れると二重に数えてしまうため、"
     "見積書の内訳を確認してから入れてください。"),
    ("購入した場合、途中の故障はどうなりますか？",
     "保守契約の内容によります。この計算では、購入側の費用を保守契約の固定額とカウンター単価で近似しています。"
     "部品交換や出張修理が契約に含まれるか、含まれない修理にいくらかかるかは、契約書や見積書の条件で確認してください。"),
    ("リース満了後はどうなりますか？",
     "再リース、返却、買取などの選択肢があるのが一般的ですが、この計算には満了後の費用を含めていません。"
     "期間を長くして比べたい場合は、期間の欄を延ばし、再リース料の見込みを月額に反映するなどして試算してください。"),
    ("この結果で契約を決めてよいですか？",
     "このページは金額の目安をそろえて比べるための計算です。実際の損得は、契約条件、中途解約の扱い、保守の品質、"
     "会計・税務の処理によって変わります。契約の判断は、見積書の条件を確認したうえで、担当者や専門家にも相談してください。"),
]
CSS = """
.tool{margin:1rem 0}.tool fieldset{margin:.8rem 0;border:1px solid var(--line);border-radius:var(--radius)}
.cp-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(14rem,1fr));gap:.5rem 1.2rem}
.cp-grid label{display:flex;flex-direction:column;gap:.15rem}.cp-grid small{color:var(--sub)}
.err{color:#b12704;font-size:.9rem;min-height:1.2em}
.cp-badge{font-size:.8rem;font-weight:700;color:#0a5c2e;border:1px solid #0a5c2e;background:#e7f5ec;border-radius:999px;padding:0 .5rem}
.cp-sum{font-weight:700;font-size:1.05rem}#chart{max-width:100%;height:auto;background:#fff;border:1px solid var(--line)}
@media(prefers-color-scheme:dark){#chart{background:#1d242c}}
"""


def _e(x):
    return html.escape(str(x), quote=True)


def _field(key, label, value, unit, step="1", hint=""):
    return (f'<label for="{key}">{label}（{unit}）'
            f'<input type="text" inputmode="decimal" id="{key}" value="{value}" step="{step}" '
            f'aria-describedby="err-{key}">'
            + (f"<small>{hint}</small>" if hint else "")
            + f'<span class="err" id="err-{key}" role="alert"></span></label>')


def _body():
    faq = "".join(f"<details><summary>{_e(q)}</summary><p>{_e(a)}</p></details>" for q, a in FAQ)
    links = "".join(f'<li><a href="/{s}/">{_e(n)}</a></li>' for s, n in LINKS)
    common = "".join([
        _field("term", "期間", 60, "か月", hint="12〜84か月。5年なら60"),
        _field("sb", "月の白黒印刷枚数", 3000, "枚"),
        _field("sc", "月のカラー印刷枚数", 500, "枚"),
        _field("taxRate", "税率", 10, "%", "0.1"),
    ])
    lease = "".join([
        _field("L", "月額リース料", 20000, "円"),
        _field("fixL", "月の保守料（固定額）", 0, "円", hint="カウンター料金と別立ての場合のみ"),
        _field("pbL", "白黒1枚の単価", 1, "円", "0.01"),
        _field("pcL", "カラー1枚の単価", 10, "円", "0.01"),
        _field("fbL", "月の白黒無料枚数", 0, "枚"),
        _field("fcL", "月のカラー無料枚数", 0, "枚"),
    ])
    buy = "".join([
        _field("P", "本体価格", 900000, "円"),
        _field("fixB", "月の保守契約（固定額）", 3000, "円"),
        _field("pbB", "白黒1枚の単価", 1, "円", "0.01"),
        _field("pcB", "カラー1枚の単価", 10, "円", "0.01"),
        _field("fbB", "月の白黒無料枚数", 0, "枚"),
        _field("fcB", "月のカラー無料枚数", 0, "枚"),
        _field("R", "期間満了時の売却見込み額", 0, "円", hint="本体価格以下。見込みがなければ0"),
    ])
    return f"""<h1>複合機のリースと購入を5年総額で比較する</h1>
<p>複合機の見積もりは、会社によって書き方が違います。リースは月額とカウンター料金（印刷1枚あたりの単価）、購入は本体価格と保守契約、というように項目が分かれているため、そのままでは比べにくくなります。このページでは、見積書の数字を同じ条件にそろえ、期間中の総額、月あたり、1枚あたり単価を並べて表示します。印刷枚数が増減したときにどちらが有利になるかの分岐点も計算します。</p>
<p>入力した金額はこの端末の中だけで処理し、外部へ送信しません。初期値の金額は計算の例示であり、実在の見積額ではありません。リース会計や税務の判断は行いません。</p>
<style>{CSS}</style>
<section class="tool" aria-label="複合機の総額比較">
<fieldset><legend>共通条件</legend><div class="cp-grid">{common}</div>
<p>入力した金額は
<label><input type="radio" name="taxMode" value="ex" checked> 税抜</label>
<label><input type="radio" name="taxMode" value="in"> 税込</label>
として扱います。全角数字やカンマ入りの数字も受け付けます。</p></fieldset>
<fieldset><legend>リース条件</legend><div class="cp-grid">{lease}</div></fieldset>
<fieldset><legend>購入条件</legend><div class="cp-grid">{buy}</div></fieldset>
<p><button type="button" id="run">比べる</button></p>
<div id="r" aria-live="polite"></div>
</section>
<h2>使い方</h2>
<p>見積書の数字を欄ごとに移します。リース月額は「月額リース料」、印刷1枚あたりの単価は白黒・カラー別に「1枚の単価」へ入れます。保守料がカウンター単価に含まれている見積もりでは、固定の保守料を0にしてください。月の無料枚数が決まっている場合は、その枚数を無料枚数の欄に入れると、超えた分だけが課金される計算になります。購入側は本体価格と保守契約の固定額・単価を入れ、期間の終わりに売れる見込みがある場合は売却見込み額も入れます。</p>
<p>金額が税込で書かれた見積書の場合は「税込」を選んでください。内部では税抜に直して計算し、結果は税抜・税込の両方を表示します。税抜と税込のどちらで入れても、安い方の判定は変わりません。</p>
<h2>計算式と前提</h2>
<p>リース総額は「（月額リース料＋保守固定額）×期間＋期間×（無料枚数を超えた白黒枚数×白黒単価＋無料枚数を超えたカラー枚数×カラー単価）」です。購入総額は「本体価格＋保守固定額×期間＋カウンター料金の合計−売却見込み額」です。月あたりは総額を期間で割り、1枚あたりは総額を期間中の総印刷枚数で割ります。計算の途中で丸めず、表示のときに円未満を四捨五入します（1枚あたりは小数第2位まで）。</p>
<p>分岐点は、月間枚数の倍率を0倍から10倍まで細かく変えながら両方の総額を比べ、安い方が入れ替わる倍率を探して求めます。無料枚数があると総額の増え方が途中で変わるため、式を解くのではなく走査で求めています。</p>
<p>含めていない費用があります。本体の故障や入れ替え、保守契約に含まれないトナー代・用紙代、設置・撤去費、中途解約の費用、期間満了後の再リース料、リース会計・税務の扱い、購入資金の金利や分割払いの手数料は計算に入っていません。見積書にこれらの項目がある場合は、金額に上乗せするなどして試算してください。</p>
<h2>具体例</h2>
<p>例1は初期値の条件です。月額リース料20,000円、60か月、白黒3,000枚・カラー500枚、カウンター単価は白黒1円・カラー10円で、購入は本体900,000円に月3,000円の保守契約です。カウンター料金は月8,000円で両方式とも同じため、リース総額は1,680,000円、購入総額は1,560,000円となり、購入が120,000円安い計算です。単価が同じなので、印刷枚数が変わっても差は変わらず、分岐点はありません。1枚あたりはリース8.00円、購入7.43円です（いずれも税抜）。</p>
<p>例2は印刷枚数が少ない場合です。月額リース料12,000円、白黒500枚・カラー50枚、リースの単価は白黒3円・カラー15円、購入は本体700,000円、保守月2,000円、単価は白黒1.5円・カラー12円とします。60か月の総額はリース855,000円、購入901,000円でリースが安くなります。ただし単価は購入側が安いため、月間枚数が約1.85倍（白黒約926枚・カラー約93枚）を超えると購入が有利に変わります。枚数の見込みが読みにくい場合は、この分岐点と現在の枚数との距離が判断材料になります。</p>
<h2>よくある質問</h2>
{faq}
<h2>出典と前提</h2>
<p>計算式は総額の合計という一般的な考え方によるもので、金額は利用者が見積書から入れた値を使います。固有の統計データは使っていません。結果は目安であり、個別の契約判断や会計処理の代わりにはなりません。</p>
<h2>あわせて使うツール</h2>
<ul>{links}</ul>
<script src="lib.js"></script>
<script src="app.js"></script>"""


def register(ctx):
    def build(site):
        faq_ld = {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
        webapp = {"@type": "WebApplication", "name": NAME, "url": f"{BASE}/{SLUG}/",
                  "applicationCategory": "BusinessApplication",
                  "operatingSystem": "Any (Web browser)", "inLanguage": "ja",
                  "description": DESC, "isAccessibleForFree": True,
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        h = ctx["page"](site, NAME, DESC, _body(), "", hub=HUB, full_title=TITLE)
        m = re.search(r'<script type="application/ld\+json">(.*?)</script>', h, re.S)
        ld = json.loads(m.group(1))
        ld["@graph"] += [webapp, faq_ld]
        h = h[:m.start()] + '<script type="application/ld+json">' + \
            json.dumps(ld, ensure_ascii=False) + "</script>" + h[m.end():]
        return {"index.html": h,
                "lib.js": (DATA / "lib.js").read_text(encoding="utf-8"),
                "app.js": (DATA / "app.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "自前の計算ロジック（総額の合計）。金額は利用者の見積書による",
            "licence": "前提条件をページ内に表示",
            "note": "結果は目安です。契約条件・会計処理は担当者や専門家に確認してください。"}
    return [site], {SLUG: SHORT}
