"""No.1-25 calculator sites for the 100-site expansion.

Each build function returns {"index.html": ctx["page"](...)} via
sites100_common.calc_site. All calculation runs in the browser; worked
examples below are computed in Python from the same formulas as the JS.
"""
import math
from datetime import date, timedelta

from sites100_common import calc_site, esc, table
import evergreen

JS_HEAD = ("const $=id=>document.getElementById(id);"
           "const num=id=>parseFloat($(id).value)||0;"
           "const dval=id=>{const v=$(id).value;return v?new Date(v+'T00:00:00Z'):null;};"
           "const fmtD=d=>d.toISOString().slice(0,10);"
           "const addD=(d,n)=>new Date(d.getTime()+n*86400000);")


def inp(i, label, value, unit="", typ="number", step="any"):
    return (f'<p><label for="{i}">{esc(label)}</label> '
            f'<input id="{i}" type="{typ}" value="{esc(value)}" step="{step}"> {esc(unit)}</p>')


def sel(i, label, options, value=None):
    opts = "".join(
        f'<option value="{esc(v)}"{" selected" if str(v) == str(value) else ""}>{esc(t)}</option>'
        for v, t in options)
    return f'<p><label for="{i}">{esc(label)}</label> <select id="{i}">{opts}</select></p>'


def btn(fn, label="計算する"):
    return f'<p><button onclick="{fn}()">{esc(label)}</button></p>'


def register(ctx):
    sites, desc = [], {}

    def add(slug, name, blurb, source, note, build):
        sites.append({"slug": slug, "name": name, "build": build, "needs": None,
                      "source": source, "licence": "前提条件をページ内に表示", "note": note})
        desc[slug] = (name, blurb)

    # 1 wareki -------------------------------------------------------------
    def build_wareki(site):
        eras = table(["元号", "期間（目安）", "西暦への換算"],
                     [["明治", "1868-09-08〜1912-07-29", "明治n年 = 1867+n年"],
                      ["大正", "1912-07-30〜1926-12-24", "大正n年 = 1911+n年"],
                      ["昭和", "1926-12-25〜1989-01-07", "昭和n年 = 1925+n年"],
                      ["平成", "1989-01-08〜2019-04-30", "平成n年 = 1988+n年"],
                      ["令和", "2019-05-01〜", "令和n年 = 2018+n年"]])
        form = (inp("birth", "生年月日（換算したい日付）", "1990-04-01", typ="date")
                + inp("ref", "年齢を求める基準日", "2026-12-22", typ="date")
                + btn("calcWareki") + "<h2>元号の早見表</h2>" + eras)
        js = JS_HEAD + """
function calcWareki(){const b=dval('birth'),r=dval('ref');if(!b||!r){$('r').textContent='日付を入力してください';return;}
 const eras=[['令和','2019-05-01',2018],['平成','1989-01-08',1988],['昭和','1926-12-25',1925],
  ['大正','1912-07-30',1911],['明治','1868-09-08',1867]];
 let w='明治より前';for(const e of eras){if(b>=new Date(e[1]+'T00:00:00Z')){w=e[0]+(b.getUTCFullYear()-e[2])+'年';break;}}
 let age=r.getUTCFullYear()-b.getUTCFullYear();
 if(r.getUTCMonth()<b.getUTCMonth()||(r.getUTCMonth()===b.getUTCMonth()&&r.getUTCDate()<b.getUTCDate()))age--;
 const eto='子丑寅卯辰巳午未申酉戌亥'[(b.getUTCFullYear()-4)%12];
 $('r').textContent=`${fmtD(b)} は ${w} / 基準日の満年齢 ${age}歳 / 干支（1月1日区切り） ${eto}`;}
"""
        return calc_site(ctx, site, "和暦・西暦・年齢・干支を換算",
                         "生年月日から和暦・満年齢・干支を計算する換算ツール",
                         "日付を入れると、その日の和暦、基準日時点の満年齢、干支を表示します。書類の記入や年齢の確認に使えます。",
                         form, "r",
                         "1990-04-01生まれ、基準日2026-12-22の場合、平成2年、満36歳、干支は午です。",
                         ["元号の切り替わり日は上表のとおりとして計算します（改元日の扱いは手続き先の案内を確認してください）。",
                          "干支は西暦年の1月1日区切りで求める簡易換算です。立春区切りで数える流儀とは年初にずれる場合があります。",
                          "満年齢は誕生日を迎えた時点で加算する一般的な数え方です。"], js)
    add("wareki", "和暦・西暦・年齢・干支の換算", "日付から和暦・満年齢・干支を換算",
        "自前の換算ロジック（元号の期間表をページ内に表示）",
        "干支は1月1日区切りの簡易換算です。", build_wareki)

    # 2 anniversary-counter -------------------------------------------------
    def build_anniversary(site):
        diff = (date(2026, 12, 22) - date(2025, 1, 1)).days  # 720
        form = (inp("start", "記念日の起点日", "2025-01-01", typ="date")
                + inp("target", "数える基準日（空欄なら今日）", "2026-12-22", typ="date")
                + btn("calcAnniv"))
        js = JS_HEAD + """
function calcAnniv(){const s=dval('start');let t=dval('target');
 if(!t){const n=new Date();t=new Date(Date.UTC(n.getFullYear(),n.getMonth(),n.getDate()));}
 if(!s){$('r').textContent='起点日を入力してください';return;}
 const diff=Math.round((t-s)/86400000);
 const miles=[100,200,300,500,1000,1500,2000,3000,5000,10000];
 const next=miles.find(m=>m>diff+1);
 let ann=new Date(Date.UTC(t.getUTCFullYear(),s.getUTCMonth(),s.getUTCDate()));
 if(ann<=t)ann=new Date(Date.UTC(t.getUTCFullYear()+1,s.getUTCMonth(),s.getUTCDate()));
 $('r').textContent=`起点日から ${diff}日経過（起点日を1日目として ${diff+1}日目、約${(diff/7).toFixed(1)}週間）`
  +(next?` / 次の節目 ${next}日目は ${fmtD(addD(s,next-1))}`:'')
  +` / 次の年次記念日は ${fmtD(ann)}`;}
"""
        return calc_site(ctx, site, "○日目と次の節目日を計算",
                         "起点日から何日目か、次の100日・1000日などの節目日を計算",
                         "付き合い始めた日や結婚した日などを入れると、基準日が何日目かと、次の節目日の日付を表示します。",
                         form, "r",
                         f"起点日2025-01-01、基準日2026-12-22の場合、{diff}日経過で{diff+1}日目、"
                         f"次の節目1000日目は{date(2025,1,1)+timedelta(days=999)}、次の年次記念日は2027-01-01です。",
                         ["「○日目」は起点日を1日目として数えます。経過日数はその値から1を引いた数です。",
                          "節目は100・200・300・500・1000・1500・2000・3000・5000・10000日目を表示します。",
                          "うるう日を含む実際の暦日数で計算します。"], js)
    add("anniversary-counter", "記念日カウンター", "起点日から何日目かと次の節目日を計算",
        "自前の日付計算ロジック", "日数は起点日を1日目として数えます。", build_anniversary)

    # 3 warikan -------------------------------------------------------------
    def build_warikan(site):
        total, people, unit = 12345, 4, 100
        per = math.ceil(total / people / unit) * unit
        organizer = total - per * (people - 1)
        form = (inp("total", "合計金額", total, "円") + inp("people", "人数（幹事を含む）", people, "人")
                + sel("unit", "1人分の丸め単位", [(1, "1円"), (10, "10円"), (100, "100円"),
                                                  (500, "500円"), (1000, "1000円")], unit)
                + btn("calcWarikan"))
        js = JS_HEAD + """
function calcWarikan(){const t=num('total'),n=Math.max(1,Math.round(num('people'))),u=num('unit');
 const per=Math.ceil(t/n/u)*u, org=t-per*(n-1);
 $('r').textContent=`幹事以外の1人分 ${per.toLocaleString()}円 × ${n-1}人 / 幹事の負担 ${org.toLocaleString()}円`
  +`（合計 ${t.toLocaleString()}円、1人あたり平均 ${(t/n).toFixed(1)}円）`;}
"""
        return calc_site(ctx, site, "割り勘の端数調整を計算",
                         "合計と人数から、丸めた1人分と幹事の負担額を計算",
                         "合計金額と人数、丸め単位を入れると、幹事以外の1人分を切り上げてそろえ、端数を幹事の負担で調整した内訳を表示します。",
                         form, "r",
                         f"合計{total:,}円を{people}人で割り、{unit}円単位に切り上げると、幹事以外の1人分は{per:,}円、"
                         f"幹事の負担は{organizer:,}円です（平均は{total/people:,.1f}円）。",
                         ["1人分は指定した単位へ切り上げ、差額は幹事の負担額で調整する方式です。",
                          "幹事の負担が大きく下がる場合は、丸め単位を小さくして再計算してください。"], js)
    add("warikan", "割り勘・端数調整", "合計と人数から丸めた1人分と幹事負担を計算",
        "自前の計算ロジック", "端数は幹事の負担で調整する方式です。", build_warikan)

    # 4 tax-discount --------------------------------------------------------
    def build_tax(site):
        price, disc, rate = 10000, 20, 10
        after = math.floor(price * (1 - disc / 100))
        tax = math.floor(after * rate / 100)
        form = (inp("price", "税抜の本体価格", price, "円")
                + inp("disc", "割引率", disc, "％（3割引なら30）")
                + sel("rate", "消費税率", [(10, "10％"), (8, "8％（軽減税率）")], rate)
                + btn("calcTax"))
        js = JS_HEAD + """
function calcTax(){const p=num('price'),d=num('disc'),r=num('rate');
 const after=Math.floor(p*(1-d/100)),tax=Math.floor(after*r/100);
 $('r').textContent=`割引後の税抜 ${after.toLocaleString()}円 / 消費税 ${tax.toLocaleString()}円`
  +` / 税込の支払額 ${(after+tax).toLocaleString()}円（割引なしの税込は ${(p+Math.floor(p*r/100)).toLocaleString()}円）`;}
"""
        return calc_site(ctx, site, "税込・税抜・割引を計算",
                         "本体価格・割引率・税率から税込の支払額を計算",
                         "税抜の本体価格、割引率、消費税率を入れると、割引後の税抜価格・消費税額・税込の支払額を表示します。",
                         form, "r",
                         f"本体{price:,}円を{disc}％割引し税率{rate}％の場合、割引後の税抜は{after:,}円、"
                         f"消費税は{tax:,}円、税込の支払額は{after+tax:,}円です。",
                         ["税率は標準10％と軽減税率8％から選べます。対象品目の税率は店舗の表示を確認してください。",
                          "円未満は切り捨てて計算します。店舗により端数処理が異なる場合があります。",
                          "割引は税抜価格に対して適用する前提です。"], js, extra=evergreen.tax())
    add("tax-discount", "税込・税抜・割引の計算", "本体価格と割引率・税率から税込額を計算",
        "自前の計算ロジック（税率10％・8％）", "端数処理は店舗により異なる場合があります。", build_tax)

    # 5 tsubo-tatami --------------------------------------------------------
    def build_tsubo(site):
        m2 = 66
        tsubo = m2 / (400 / 121)
        form = (inp("m2", "面積", m2, "㎡")
                + sel("tatami", "畳の種類", [("1.548", "江戸間（約1.548㎡/畳）"),
                                            ("1.656", "中京間（約1.656㎡/畳）"),
                                            ("1.824", "京間（約1.824㎡/畳）"),
                                            ("1.62", "不動産表示の1畳（1.62㎡）")], "1.548")
                + btn("calcTsubo") + "<h2>尺貫法の長さ・体積の早見表</h2>"
                + table(["単位", "換算（目安）"],
                        [["1寸", "約3.03cm"], ["1尺", "約30.3cm"], ["1間", "約1.818m"],
                         ["1町", "約109.1m"], ["1里", "約3.927km"], ["1合", "約180ml"],
                         ["1升", "約1.804L"], ["1坪", "約3.306㎡（400/121㎡）"]]))
        js = JS_HEAD + """
function calcTsubo(){const a=num('m2'),t=parseFloat($('tatami').value);
 $('r').textContent=`${a}㎡ は 約${(a/(400/121)).toFixed(2)}坪 / 約${(a/t).toFixed(1)}畳`
  +`（選んだ畳1枚=${t}㎡換算、1坪の価格換算の分母は ${(a/(400/121)).toFixed(2)}）`;}
"""
        return calc_site(ctx, site, "坪・畳・㎡と尺貫法を換算",
                         "㎡から坪と畳数へ換算し、尺貫法の早見表も掲載",
                         "面積（㎡）と畳の種類を選ぶと、坪数と畳数に換算します。間取り図や物件情報の広さの把握に使えます。",
                         form, "r",
                         f"{m2}㎡は約{tsubo:.2f}坪で、江戸間（1畳約1.548㎡）では約{m2/1.548:.1f}畳です。",
                         ["1坪は400/121㎡（約3.306㎡）として換算します。",
                          "畳1枚の広さは地域・規格で異なります。不動産広告では1畳=1.62㎡以上とされる扱いがあります。",
                          "尺貫法の値は1尺=10/33mを基準とした換算です。"], js)
    add("tsubo-tatami", "坪・畳・㎡・尺貫法の換算", "㎡から坪・畳数へ換算する早見付きツール",
        "自前の換算ロジック（1坪=400/121㎡等）", "畳の広さは規格により異なります。", build_tsubo)

    # 6 cooking-measure -----------------------------------------------------
    FOODS = [("水", 15), ("しょうゆ", 18), ("みりん", 18), ("酒", 15), ("酢", 15),
             ("油", 12), ("はちみつ", 21), ("みそ", 18), ("上白糖", 9), ("食塩", 18),
             ("小麦粉（薄力粉）", 9), ("片栗粉", 9), ("パン粉", 4), ("すりごま", 9)]
    def build_cooking(site):
        rows = [[name, f"{g}g", f"{g/3:g}g"] for name, g in FOODS]
        opts = [(str(g), f"{name}（大さじ1で約{g}g）") for name, g in FOODS]
        form = (sel("food", "食材", opts, "18")
                + inp("amt", "分量", 2)
                + sel("unit", "単位", [("tbsp", "大さじ"), ("tsp", "小さじ"),
                                       ("cup", "カップ（200ml）"), ("ml", "ml・cc"), ("g", "g")], "tbsp")
                + btn("calcCook") + "<h2>食材別の重さの目安表（自作）</h2>"
                + table(["食材", "大さじ1（15ml）", "小さじ1（5ml）"], rows))
        js = JS_HEAD + """
function calcCook(){const gPerTbsp=parseFloat($('food').value),a=num('amt'),u=$('unit').value;
 let ml;if(u==='tbsp')ml=a*15;else if(u==='tsp')ml=a*5;else if(u==='cup')ml=a*200;
 else if(u==='ml')ml=a;else ml=a/gPerTbsp*15;
 const g=ml/15*gPerTbsp;
 $('r').textContent=`約 ${ml.toFixed(1)}ml（大さじ ${(ml/15).toFixed(2)} / 小さじ ${(ml/5).toFixed(2)}`
  +` / カップ ${(ml/200).toFixed(3)}）で、重さは約 ${g.toFixed(1)}g です`;}
"""
        return calc_site(ctx, site, "大さじ・小さじ・cc・gを換算",
                         "食材別の比重目安で大さじ・小さじ・ml・gを相互換算",
                         "食材と分量・単位を選ぶと、ml・大さじ・小さじ・カップ・gに換算します。レシピの単位をそろえるのに使えます。",
                         form, "r",
                         "しょうゆ大さじ2は30.0mlで約36.0g、小さじ6に相当します。",
                         ["大さじ1=15ml、小さじ1=5ml、1カップ=200mlとして換算します。",
                          "食材別の重さは、一般的な調理の目安として広く使われる値を基に自作した目安表です。すくい方・銘柄・温度で変わります。",
                          "粉類はすり切り、液体は表面張力で盛らない量を前提としています。"], js)
    add("cooking-measure", "料理の計量換算", "食材別に大さじ・小さじ・ml・gを換算",
        "自作の食材別比重目安表（ページ内に表示）", "重さはすくい方などで変わる目安です。", build_cooking)

    # 7 rice-water ----------------------------------------------------------
    def build_rice(site):
        go = 2
        form = (inp("go", "米の量", go, "合")
                + sel("kind", "米の種類", [("200", "白米（1合に水約200ml）"),
                                          ("220", "無洗米（1合に水約220ml）"),
                                          ("270", "玄米（1合に水約270ml）"),
                                          ("180", "もち米・炊き込み（1合に水約180ml）")], "200")
                + btn("calcRice"))
        js = JS_HEAD + """
function calcRice(){const go=num('go'),per=parseFloat($('kind').value);
 $('r').textContent=`米 ${go}合（約${Math.round(go*150)}g、容積約${Math.round(go*180)}ml）に対して`
  +` 水は約 ${Math.round(go*per)}ml（カップ約${(go*per/200).toFixed(2)}杯）です`;}
"""
        return calc_site(ctx, site, "炊飯の水加減を計算",
                         "合数と米の種類から水の量（ml）を計算",
                         "米の合数と種類を選ぶと、米の重さと水の量の目安を表示します。鍋炊きや計量カップがない場面で使えます。",
                         form, "r",
                         f"白米{go}合（約{go*150}g）に対して水は約{go*200}ml、カップ約{go*200/200:.2f}杯です。",
                         ["1合は米約150g・容積約180mlとして換算します。",
                          "水の量は種類ごとの一般的な目安です。炊飯器の目盛りや米袋の表示がある場合はそちらを優先してください。",
                          "新米・古米や好みの硬さで水量は変わります。"], js, extra=evergreen.rice())
    add("rice-water", "炊飯の水加減", "合数と米の種類から水の量を計算",
        "自前の換算目安（1合=約150g等）", "炊飯器の目盛り・米袋の表示を優先してください。", build_rice)

    # 8 bakers-percent ------------------------------------------------------
    def build_bakers(site):
        flour, water, salt, yeast, sugar, butter = 500, 65, 2, 1, 5, 5
        total = flour * (1 + (water + salt + yeast + sugar + butter) / 100)
        form = (inp("flour", "粉の重さ", flour, "g")
                + inp("water", "水（ベーカーズ％）", water, "％")
                + inp("salt", "塩（ベーカーズ％）", salt, "％")
                + inp("yeast", "イースト（ベーカーズ％）", yeast, "％")
                + inp("sugar", "砂糖（ベーカーズ％）", sugar, "％")
                + inp("butter", "バター等の油脂（ベーカーズ％）", butter, "％")
                + btn("calcBakers"))
        js = JS_HEAD + """
function calcBakers(){const f=num('flour');const p=id=>num(id);
 const g=id=>Math.round(f*p(id)/100*10)/10;
 const tot=f*(1+(p('water')+p('salt')+p('yeast')+p('sugar')+p('butter'))/100);
 $('r').textContent=`水 ${g('water')}g / 塩 ${g('salt')}g / イースト ${g('yeast')}g / 砂糖 ${g('sugar')}g`
  +` / 油脂 ${g('butter')}g / 生地の合計 約${tot.toFixed(1)}g（加水率 ${p('water')}％）`;}
"""
        return calc_site(ctx, site, "ベーカーズパーセントから分量を計算",
                         "粉の重さと各材料の％からグラム数を計算",
                         "粉の重さを100％として、各材料のベーカーズパーセントを入れるとグラム数と生地の合計を表示します。レシピの倍量・半量にも使えます。",
                         form, "r",
                         f"粉{flour}g、水{water}％・塩{salt}％・イースト{yeast}％・砂糖{sugar}％・油脂{butter}％の場合、"
                         f"水{flour*water/100:.1f}g、塩{flour*salt/100:.1f}g、イースト{flour*yeast/100:.1f}g、"
                         f"砂糖{flour*sugar/100:.1f}g、油脂{flour*butter/100:.1f}g、生地の合計は約{total:.1f}gです。",
                         ["ベーカーズパーセントは粉の総量を100％とする製パンで一般的な表し方です。",
                          "全粒粉など粉を混ぜる場合は、粉の合計を「粉の重さ」に入れてください。",
                          "卵や牛乳などの水分を含む材料は、レシピの指示に合わせて水の％に含めるかどうかを決めてください。"], js)
    add("bakers-percent", "パンのベーカーズパーセント", "粉量と％から各材料のグラム数を計算",
        "自前の計算ロジック（粉=100％）", "水分を含む材料の扱いはレシピに合わせてください。", build_bakers)

    # 9 coffee-ratio --------------------------------------------------------
    def build_coffee(site):
        bean, ratio, cup = 20, 15, 150
        form = (inp("bean", "コーヒー豆（粉）の量", bean, "g")
                + inp("ratio", "湯と粉の比率（湯÷粉）", ratio, "倍")
                + inp("cup", "1杯の量", cup, "ml")
                + btn("calcCoffee"))
        js = JS_HEAD + """
function calcCoffee(){const b=num('bean'),r=num('ratio'),c=num('cup')||150;
 const water=b*r,extract=Math.max(0,water-b*2);
 $('r').textContent=`湯は約 ${water.toFixed(0)}ml（${(water/c).toFixed(1)}杯分）`
  +` / 抽出液の目安は約 ${extract.toFixed(0)}ml です`;}
"""
        return calc_site(ctx, site, "コーヒーの粉と湯の比率を計算",
                         "豆の量と比率から湯の量と杯数を計算",
                         "豆（粉）の量と湯の比率を入れると、必要な湯の量と杯数を表示します。比率は湯÷粉で、15倍なら粉20gに湯300mlです。",
                         form, "r",
                         f"粉{bean}g・比率{ratio}倍の場合、湯は約{bean*ratio}mlで{cup}mlカップ{bean*ratio/cup:.1f}杯分、"
                         f"抽出液の目安は約{bean*ratio-bean*2}mlです。",
                         ["比率は湯の重さ（ml）÷粉の重さ（g）です。好みや抽出器具で調整してください。",
                          "抽出液の目安は、粉が自重の約2倍の湯を含むとして差し引いた概算です。器具や挽き目で変わります。"], js)
    add("coffee-ratio", "コーヒーの粉と湯の比率", "豆の量と比率から湯量と杯数を計算",
        "自前の計算ロジック", "抽出液量は概算です。", build_coffee)

    # 10 pure-alcohol -------------------------------------------------------
    def build_alcohol(site):
        vol, abv = 500, 5
        grams = vol * abv / 100 * 0.8
        form = (inp("vol", "飲んだ量", vol, "ml")
                + inp("abv", "アルコール度数", abv, "％")
                + btn("calcAlcohol") + "<h2>代表的な量での計算例</h2>"
                + table(["例", "量と度数", "純アルコール量"],
                        [["ビール", "500ml・5％", "20.0g"], ["日本酒", "180ml・15％", "21.6g"],
                         ["ワイン", "120ml・12％", "11.5g"], ["焼酎", "100ml・25％", "20.0g"],
                         ["ウイスキー", "30ml・40％", "9.6g"]]))
        js = JS_HEAD + """
function calcAlcohol(){const v=num('vol'),a=num('abv');
 $('r').textContent=`純アルコール量は約 ${(v*a/100*0.8).toFixed(1)}g です`;}
"""
        return calc_site(ctx, site, "純アルコール量を計算",
                         "量と度数から純アルコール量（g）を数値計算",
                         "飲んだ量とアルコール度数を入れると、純アルコール量をグラムで表示します。本ページは数値の計算のみを行います。",
                         form, "r",
                         f"{vol}ml・度数{abv}％の場合、純アルコール量は約{grams:.1f}gです。",
                         ["計算式は「量(ml)×度数(％)÷100×0.8」で、0.8はエタノールの比重（g/ml）です。",
                          "度数は製品表示の値を使ってください。割り方により実際の量は変わります。",
                          "本ページは数値計算のみで、飲酒に関する助言は行いません。"], js)
    add("pure-alcohol", "お酒の純アルコール量", "量と度数から純アルコール量を計算",
        "自前の計算ロジック（量×度数×0.8）", "数値計算のみで、飲酒の助言は行いません。", build_alcohol)

    # 11 pet-age ------------------------------------------------------------
    def build_pet(site):
        form = (sel("kind", "種類・大きさ",
                    [("4d", "犬・小型"), ("5", "犬・中型"), ("6", "犬・大型"), ("4c", "猫")], "5")
                + inp("age", "年齢", 5, "歳（小数可）")
                + btn("calcPet"))
        js = JS_HEAD + """
function calcPet(){const inc=parseFloat($('kind').value),a=num('age');let h;
 if(a<=1)h=a*15;else if(a<=2)h=15+(a-1)*9;else h=24+(a-2)*inc;
 $('r').textContent=`人間の年齢に換算すると約 ${h.toFixed(1)}歳 相当です（目安式による換算）`;}
"""
        return calc_site(ctx, site, "犬・猫の年齢を人間に換算",
                         "一般的な目安式で犬・猫の年齢を人間の年齢に換算",
                         "種類・大きさと年齢を入れると、人間の年齢に換算した目安を表示します。",
                         form, "r",
                         "中型犬5歳の場合、24＋(5−2)×5＝39.0歳相当です。猫5歳の場合は24＋(5−2)×4＝36.0歳相当です。",
                         ["換算式は、米国獣医師会（AVMA）などが紹介する一般的な目安式（1歳で約15歳相当、2歳で約24歳相当、"
                          "その後は1年ごとに数歳分を加算）を基にしています。犬は大きさで加算分を変える自前の目安です。",
                          "個体差が大きく、健康状態を示す数値ではありません。"], js, extra=evergreen.pet())
    add("pet-age", "犬・猫の年齢換算", "目安式で犬・猫の年齢を人間に換算",
        "一般的な目安式（AVMAなどが紹介する換算）を基に自前で整理",
        "個体差のある目安換算です。", build_pet)

    # 12 baby-months --------------------------------------------------------
    def build_baby(site):
        birth, ref = date(2026, 1, 15), date(2026, 12, 22)
        days = (ref - birth).days
        form = (inp("birth", "生年月日", birth.isoformat(), typ="date")
                + inp("ref", "基準日", ref.isoformat(), typ="date")
                + btn("calcBaby"))
        js = JS_HEAD + """
function addMonths(d,m){const y=d.getUTCFullYear(),mo=d.getUTCMonth()+m;
 const last=new Date(Date.UTC(y,mo+1,0)).getUTCDate();
 return new Date(Date.UTC(y,mo,Math.min(d.getUTCDate(),last)));}
function calcBaby(){const b=dval('birth'),r=dval('ref');if(!b||!r){$('r').textContent='日付を入力してください';return;}
 const days=Math.round((r-b)/86400000);
 let months=(r.getUTCFullYear()-b.getUTCFullYear())*12+(r.getUTCMonth()-b.getUTCMonth());
 if(addMonths(b,months)>r)months--;
 const rest=Math.round((r-addMonths(b,months))/86400000);
 $('r').textContent=`生後 ${days}日 / ${months}か月${rest}日`
  +` / 次の月齢の節目（${months+1}か月）は ${fmtD(addMonths(b,months+1))}`
  +` / 生後100日は ${fmtD(addD(b,100))} / 1歳の誕生日は ${fmtD(addMonths(b,12))}`;}
"""
        return calc_site(ctx, site, "月齢と節目の日付を計算",
                         "生年月日から月齢・日数・節目の日付を計算",
                         "生年月日と基準日を入れると、生後日数、月齢（○か月○日）、次の月齢の節目や生後100日・1歳の誕生日の日付を表示します。本ページは日付の計算のみを行います。",
                         form, "r",
                         f"生年月日{birth}、基準日{ref}の場合、生後{days}日で11か月7日、"
                         f"12か月の節目は2027-01-15、生後100日は{birth+timedelta(days=100)}です。",
                         ["月齢は生年月日の同日を1か月の節目として数えます。月末生まれは月末日に繰り上げて数えます。",
                          "本ページは日付計算のみで、育児や離乳食の進め方に関する助言は行いません。"], js, extra=evergreen.baby())
    add("baby-months", "離乳食・月齢カレンダー", "生年月日から月齢と節目の日付を計算",
        "自前の日付計算ロジック", "日付計算のみで、育児の助言は行いません。", build_baby)

    # 13 due-date -----------------------------------------------------------
    def build_due(site):
        lmp, ref = date(2026, 4, 1), date(2026, 12, 22)
        due = lmp + timedelta(days=280)
        elapsed = (ref - lmp).days
        form = (inp("lmp", "最終月経の開始日", lmp.isoformat(), typ="date")
                + inp("cycle", "月経周期", 28, "日")
                + inp("ref", "週数を求める基準日", ref.isoformat(), typ="date")
                + btn("calcDue"))
        js = JS_HEAD + """
function calcDue(){const l=dval('lmp'),r=dval('ref'),c=num('cycle')||28;
 if(!l||!r){$('r').textContent='日付を入力してください';return;}
 const adj=addD(l,c-28),due=addD(adj,280),el=Math.round((r-adj)/86400000);
 $('r').textContent=`出産予定日（40週0日）は ${fmtD(due)} / 基準日は ${Math.floor(el/7)}週${el%7}日`
  +`（経過 ${el}日、予定日まで ${Math.round((due-r)/86400000)}日）`;}
"""
        return calc_site(ctx, site, "出産予定日と妊娠週数を日付計算",
                         "最終月経開始日と周期から予定日と週数を計算",
                         "最終月経の開始日と月経周期を入れると、出産予定日（40週0日）と、基準日の週数・日数を表示します。本ページは日付の計算のみを行います。",
                         form, "r",
                         f"最終月経開始日{lmp}・周期28日の場合、出産予定日は{due}、"
                         f"基準日{ref}は{elapsed//7}週{elapsed%7}日で、予定日まで{(due-ref).days}日です。",
                         ["予定日は最終月経開始日に280日を加える数え方（ネーゲレ法則）で、周期が28日と異なる場合はその差分だけずらします。",
                          "本ページは日付計算のみです。実際の予定日は医療機関の診断で決まります。"], js, extra=evergreen.due())
    add("due-date", "出産予定日・妊娠週数の日付計算", "最終月経開始日から予定日と週数を計算",
        "自前の日付計算ロジック（280日加算）", "日付計算のみです。予定日は医療機関の診断を確認してください。",
        build_due)

    # 14 electricity-cost ---------------------------------------------------
    def build_electricity(site):
        w, hours, days, price = 1000, 5, 30, 31
        kwh = w / 1000 * hours * days
        form = (inp("watt", "消費電力", w, "W") + inp("hours", "1日の使用時間", hours, "時間")
                + inp("days", "使用日数", days, "日")
                + inp("price", "電気料金の単価", price, "円/kWh（検針票などで確認）")
                + btn("calcElec"))
        js = JS_HEAD + """
function calcElec(){const w=num('watt'),h=num('hours'),d=num('days'),p=num('price');
 const kwh=w/1000*h*d;
 $('r').textContent=`使用量 約${kwh.toFixed(2)}kWh / 電気代 約${Math.round(kwh*p).toLocaleString()}円`
  +`（1時間あたり 約${(w/1000*p).toFixed(1)}円）`;}
"""
        return calc_site(ctx, site, "家電の電気代を計算",
                         "消費電力・使用時間・単価から電気代を計算",
                         "消費電力（W）、使用時間、電気料金の単価を入れると、使用量（kWh）と電気代の目安を表示します。",
                         form, "r",
                         f"{w}Wを1日{hours}時間・{days}日使い単価{price}円/kWhの場合、使用量は約{kwh:.2f}kWh、"
                         f"電気代は約{round(kwh*price):,}円です。",
                         ["単価は契約プラン・燃料費調整・再エネ賦課金などで変わるため、入力式にしています。検針票や契約内容で確認してください。",
                          "消費電力は定格値と実際の使用時の値が異なる場合があります（エアコン・冷蔵庫など）。"], js, extra=evergreen.electricity())
    add("electricity-cost", "家電の電気代", "消費電力と使用時間・単価から電気代を計算",
        "自前の計算ロジック（単価は入力式）", "単価は契約内容で確認してください。", build_electricity)

    # 15 lumen-tatami -------------------------------------------------------
    def build_lumen(site):
        tatami = 8
        rows = [[f"{t}畳", f"約{int(t*450):,}〜{int(t*550):,}lm"] for t in (4.5, 6, 8, 10, 12, 14)]
        form = (inp("tatami", "部屋の広さ", tatami, "畳")
                + sel("use", "明るさの好み", [("0.8", "くつろぎ（控えめ）"), ("1", "標準"),
                                             ("1.2", "作業・勉強（明るめ）")], "1")
                + btn("calcLumen") + "<h2>畳数とルーメンの目安表（標準）</h2>"
                + table(["広さ", "明るさの目安"], rows))
        js = JS_HEAD + """
function calcLumen(){const t=num('tatami'),k=parseFloat($('use').value);
 $('r').textContent=`${t}畳では 約${Math.round(t*450*k).toLocaleString()}〜${Math.round(t*550*k).toLocaleString()}lm`
  +`（中心の目安 約${Math.round(t*500*k).toLocaleString()}lm）です`;}
"""
        return calc_site(ctx, site, "照明のルーメンと畳数の目安",
                         "畳数から照明の明るさ（ルーメン）の目安を計算",
                         "部屋の広さ（畳）と明るさの好みを選ぶと、照明器具の明るさ（ルーメン）の目安の範囲を表示します。",
                         form, "r",
                         f"{tatami}畳・標準の場合、目安は約{tatami*450:,}〜{tatami*550:,}lm、中心は約{tatami*500:,}lmです。",
                         ["1畳あたり450〜550lmを標準とする、照明器具の畳数表示で一般的な目安を基にしています。",
                          "壁・床の色、天井の高さ、器具の配光で体感の明るさは変わります。器具の「〜畳用」表示も合わせて確認してください。"], js)
    add("lumen-tatami", "照明のルーメンと畳数", "畳数からルーメンの目安を計算",
        "自前の目安表（1畳あたり450〜550lm）", "体感の明るさは部屋の条件で変わります。", build_lumen)

    # 16 curtain-size -------------------------------------------------------
    def build_curtain(site):
        rail, length, panels = 180, 200, 2
        total_w = rail * 1.05
        form = (inp("rail", "カーテンレールの幅", rail, "cm")
                + inp("length", "レールから床（または窓下）までの長さ", length, "cm")
                + sel("panels", "枚数", [(1, "1枚"), (2, "2枚（両開き）")], panels)
                + btn("calcCurtain"))
        js = JS_HEAD + """
function calcCurtain(){const rail=num('rail'),len=num('length'),n=parseFloat($('panels').value);
 const total=rail*1.05;
 $('r').textContent=`仕上がり幅の合計 約${total.toFixed(1)}cm（1枚あたり 約${(total/n).toFixed(1)}cm）`
  +` / 丈の目安 約${(len-2).toFixed(0)}cm（測った長さから2cm引いた値）です`;}
"""
        return calc_site(ctx, site, "カーテンのサイズを計算",
                         "レール幅と長さから仕上がり幅・丈の目安を計算",
                         "カーテンレールの幅と、レールから床までの長さを測って入れると、仕上がり幅と丈の目安を表示します。",
                         form, "r",
                         f"レール幅{rail}cm・長さ{length}cm・{panels}枚の場合、仕上がり幅の合計は約{total_w:.1f}cm"
                         f"（1枚あたり約{total_w/panels:.1f}cm）、丈の目安は約{length-2}cmです。",
                         ["仕上がり幅はレール幅の1.05倍（ゆとり分）として計算します。ヒダの倍率指定がある場合は販売店の案内を優先してください。",
                          "丈は床に触れないよう測った長さから2cm引く目安です。フックの位置やレールの種類で変わります。",
                          "注文前に実測値と販売店の測り方の案内を確認してください。"], js)
    add("curtain-size", "カーテンのサイズ計算", "レール幅と長さから仕上がりサイズを計算",
        "自前の計算目安（幅はレールの1.05倍等）", "注文前に実測と販売店の案内を確認してください。",
        build_curtain)

    # 17 detergent-amount ---------------------------------------------------
    def build_detergent(site):
        water, base_water, base_amt, cap = 45, 30, 25, 25
        amt = base_amt * water / base_water
        form = (inp("water", "洗濯の水量", water, "L")
                + inp("baseWater", "製品表示の基準水量", base_water, "L")
                + inp("baseAmt", "製品表示の基準量", base_amt, "ml")
                + inp("cap", "キャップ1杯の量", cap, "ml（不明なら基準量と同じ値）")
                + btn("calcDetergent"))
        js = JS_HEAD + """
function calcDetergent(){const w=num('water'),bw=num('baseWater')||30,ba=num('baseAmt'),cap=num('cap')||ba;
 const amt=ba*w/bw;
 $('r').textContent=`比例計算では約 ${amt.toFixed(1)}ml（キャップ約${(amt/cap).toFixed(2)}杯）です`;}
"""
        return calc_site(ctx, site, "洗剤・柔軟剤の量を比例計算",
                         "水量と製品表示の基準量から使用量を比例計算",
                         "洗濯の水量と、製品表示にある基準水量・基準量を入れると、水量に比例した使用量の目安を表示します。洗剤にも柔軟剤にも使えます。",
                         form, "r",
                         f"水量{water}L、製品表示が{base_water}Lに{base_amt}mlの場合、比例計算では約{amt:.1f}ml、"
                         f"キャップ（{cap}ml）約{amt/cap:.2f}杯です。",
                         ["製品表示（水量・衣類量ごとの使用量の表）を優先してください。本ページの比例計算は、表示の区分に当てはめにくい場合の目安です。",
                          "汚れの程度、水温、洗濯機の種類で適量は変わります。入れすぎはすすぎ不足の原因になる場合があります。"], js)
    add("detergent-amount", "洗剤・柔軟剤の量", "水量と製品表示の基準から使用量を計算",
        "自前の比例計算ロジック（基準量は入力式）", "製品表示を優先してください。", build_detergent)

    # 18 fuel-cost ----------------------------------------------------------
    def build_fuel(site):
        dist, eco, price = 300, 15, 170
        litres = dist / eco
        form = (inp("dist", "走行距離", dist, "km") + inp("eco", "燃費", eco, "km/L")
                + inp("price", "燃料の価格", price, "円/L") + btn("calcFuel"))
        js = JS_HEAD + """
function calcFuel(){const d=num('dist'),e=num('eco')||1,p=num('price');const l=d/e;
 $('r').textContent=`燃料は約 ${l.toFixed(1)}L / 費用は約 ${Math.round(l*p).toLocaleString()}円`
  +`（1kmあたり約${(l*p/d).toFixed(1)}円）です`;}
"""
        return calc_site(ctx, site, "燃費とガソリン代を計算",
                         "距離・燃費・燃料価格から使用量と費用を計算",
                         "走行距離、燃費、燃料の価格を入れると、必要な燃料の量と費用の目安を表示します。ドライブの予算見積もりに使えます。",
                         form, "r",
                         f"{dist}kmを燃費{eco}km/L・{price}円/Lで走る場合、燃料は約{litres:.1f}L、"
                         f"費用は約{round(litres*price):,}円（1kmあたり約{litres*price/dist:.1f}円）です。",
                         ["燃費は走行条件で変わります。実際の給油量と走行距離から求めた実燃費を使うと見積もりに近づきます。",
                          "高速料金・駐車場代などは含みません。"], js, extra=evergreen.fuel())
    add("fuel-cost", "燃費・ガソリン代", "距離と燃費・価格から燃料代を計算",
        "自前の計算ロジック", "燃費は走行条件で変わります。", build_fuel)

    # 19 commuter-pass ------------------------------------------------------
    def build_commuter(site):
        fare, days, pass_price, coupon_set, coupon_n = 300, 20, 10000, 2700, 10
        normal = fare * 2 * days
        coupon_unit = coupon_set / coupon_n
        coupon_month = coupon_unit * 2 * days
        be_normal = math.ceil(pass_price / (fare * 2))
        be_coupon = math.ceil(pass_price / (coupon_unit * 2))
        form = (inp("fare", "片道運賃", fare, "円") + inp("days", "月の往復日数", days, "日")
                + inp("pass", "定期券の価格（1か月）", pass_price, "円")
                + inp("couponSet", "回数券セットの価格", coupon_set, "円")
                + inp("couponN", "回数券の枚数", coupon_n, "枚")
                + btn("calcCommuter"))
        js = JS_HEAD + """
function calcCommuter(){const f=num('fare'),d=num('days'),p=num('pass');
 const cu=num('couponSet')/(num('couponN')||1);
 $('r').textContent=`通常運賃では月 ${(f*2*d).toLocaleString()}円 / 回数券では月 ${Math.round(cu*2*d).toLocaleString()}円`
  +`（1枚あたり${cu.toFixed(0)}円）/ 定期 ${p.toLocaleString()}円は、通常運賃比で月${Math.ceil(p/(f*2))}日、`
  +`回数券比で月${Math.ceil(p/(cu*2))}日の往復で元が取れる計算です`;}
"""
        return calc_site(ctx, site, "定期代と回数券の損益分岐を計算",
                         "運賃・往復日数・定期代から損益分岐の日数を計算",
                         "片道運賃、月の往復日数、定期券と回数券の価格を入れると、それぞれの月額と、定期券の元が取れる往復日数を表示します。",
                         form, "r",
                         f"片道{fare}円・月{days}日往復の場合、通常運賃は月{normal:,}円、回数券（1枚{coupon_unit:.0f}円）は"
                         f"月{coupon_month:,.0f}円です。定期{pass_price:,}円は通常運賃比で月{be_normal}日、"
                         f"回数券比で月{be_coupon}日の往復で元が取れる計算です。",
                         ["運賃・定期代・回数券の価格は入力式です。利用する事業者の表示で確認してください。",
                          "定期券の有効期間中の休日利用や、回数券の有効期限・払い戻し条件は含みません。"], js)
    add("commuter-pass", "定期代と回数券の損益分岐", "運賃と往復日数から定期の損益分岐を計算",
        "自前の計算ロジック（運賃は入力式）", "有効期限などの条件は事業者の表示を確認してください。",
        build_commuter)

    # 20 tire-size ----------------------------------------------------------
    def build_tire(site):
        def dia(w, a, r):
            return r * 25.4 + 2 * w * a / 100
        old, new = dia(195, 65, 15), dia(205, 55, 16)
        form = (inp("ow", "現在のタイヤ幅", 195, "mm") + inp("oa", "現在の扁平率", 65, "％")
                + inp("orim", "現在のリム径", 15, "インチ")
                + inp("nw", "交換後のタイヤ幅", 205, "mm") + inp("na", "交換後の扁平率", 55, "％")
                + inp("nrim", "交換後のリム径", 16, "インチ") + btn("calcTire"))
        js = JS_HEAD + """
function calcTire(){const dia=(w,a,r)=>r*25.4+2*w*a/100;
 const o=dia(num('ow'),num('oa'),num('orim')),n=dia(num('nw'),num('na'),num('nrim'));
 $('r').textContent=`外径は現在 約${o.toFixed(1)}mm → 交換後 約${n.toFixed(1)}mm`
  +`（差 ${(n-o).toFixed(1)}mm、${((n/o-1)*100).toFixed(2)}％）`
  +` / 速度計60km/h表示時の実際の速度は約 ${(60*n/o).toFixed(1)}km/h です`;}
"""
        return calc_site(ctx, site, "タイヤ外径と速度計誤差を計算",
                         "タイヤサイズ表記から外径と速度計の誤差を計算",
                         "現在と交換後のタイヤサイズ（幅・扁平率・リム径）を入れると、外径の差と速度計表示とのずれの目安を表示します。例: 195/65R15 は幅195mm・扁平率65％・15インチです。",
                         form, "r",
                         f"195/65R15の外径は約{old:.1f}mm、205/55R16は約{new:.1f}mmで、差は{new-old:.1f}mm"
                         f"（{(new/old-1)*100:.2f}％）です。速度計60km/h表示時の実際の速度は約{60*new/old:.1f}km/hです。",
                         ["外径は「リム径×25.4＋幅×扁平率×2」で求める計算値です。実際のタイヤは銘柄・空気圧・摩耗で変わります。",
                          "本ページは寸法の計算のみで、装着の可否は判断しません。荷重指数や車両側の指定はメーカー・販売店の表示を確認してください。"], js)
    add("tire-size", "タイヤサイズの外径・速度計誤差", "タイヤ表記から外径と速度計誤差を計算",
        "自前の計算ロジック", "装着可否は判断しません。メーカー・販売店の表示を確認してください。",
        build_tire)

    # 21 bike-gear ----------------------------------------------------------
    def build_bike(site):
        ring, cog, circ, cadence = 50, 16, 2105, 90
        ratio = ring / cog
        dev = ratio * circ / 1000
        speed = dev * cadence * 60 / 1000
        form = (inp("ring", "チェーンリングの歯数", ring, "T")
                + inp("cog", "スプロケットの歯数", cog, "T")
                + inp("circ", "タイヤの外周", circ, "mm（700×25Cで約2105mm）")
                + inp("cadence", "ケイデンス", cadence, "rpm") + btn("calcBike"))
        js = JS_HEAD + """
function calcBike(){const ratio=num('ring')/(num('cog')||1),dev=ratio*num('circ')/1000;
 const speed=dev*num('cadence')*60/1000;
 $('r').textContent=`ギア比 ${ratio.toFixed(2)} / ペダル1回転で進む距離 約${dev.toFixed(2)}m`
  +` / ケイデンス${num('cadence')}rpmでの速度 約${speed.toFixed(1)}km/h です`;}
"""
        return calc_site(ctx, site, "自転車のギア比と速度を計算",
                         "歯数・タイヤ外周・ケイデンスからギア比と速度を計算",
                         "チェーンリングとスプロケットの歯数、タイヤの外周、ケイデンスを入れると、ギア比、ペダル1回転で進む距離、速度の目安を表示します。",
                         form, "r",
                         f"チェーンリング{ring}T・スプロケット{cog}T・外周{circ}mm・ケイデンス{cadence}rpmの場合、"
                         f"ギア比{ratio:.2f}、1回転で約{dev:.2f}m、速度は約{speed:.1f}km/hです。",
                         ["タイヤ外周は銘柄・空気圧で変わります。実測値（タイヤに印を付けて1回転転がす方法など）を使うと精度が上がります。",
                          "速度は平地で一定ケイデンスを保った場合の計算値です。"], js)
    add("bike-gear", "自転車のギア比・速度", "歯数とケイデンスからギア比・速度を計算",
        "自前の計算ロジック", "タイヤ外周は実測で変わります。", build_bike)

    # 22 marathon-pace ------------------------------------------------------
    def build_marathon(site):
        dist, hours, mins = 42.195, 4, 0
        pace_min = (hours * 60 + mins) / dist
        p_sec = round(pace_min * 60)
        form = (inp("dist", "距離", dist, "km（フル42.195／ハーフ21.0975）")
                + inp("hours", "目標タイム（時間）", hours, "時間")
                + inp("mins", "目標タイム（分）", mins, "分")
                + inp("secs", "目標タイム（秒）", 0, "秒") + btn("calcMarathon"))
        js = JS_HEAD + """
function calcMarathon(){const d=num('dist')||1,total=num('hours')*3600+num('mins')*60+num('secs');
 const pace=total/d,mm=Math.floor(pace/60),ss=Math.round(pace%60);
 const five=pace*5,fm=Math.floor(five/60),fs=Math.round(five%60);
 $('r').textContent=`1kmあたり ${mm}分${String(ss).padStart(2,'0')}秒ペース`
  +` / 5kmごとに ${fm}分${String(fs).padStart(2,'0')}秒 / 平均速度 ${(d/(total/3600)).toFixed(2)}km/h です`;}
"""
        return calc_site(ctx, site, "マラソンのペースと完走タイムを計算",
                         "距離と目標タイムから1kmペースと5kmラップを計算",
                         "距離と目標タイムを入れると、1kmあたりのペース、5kmごとのラップ、平均速度を表示します。",
                         form, "r",
                         f"フルマラソン{dist}kmを{hours}時間で走る場合、1kmあたり{p_sec//60}分{p_sec%60:02d}秒ペース、"
                         f"5kmごとに{round(pace_min*5*60)//60}分{round(pace_min*5*60)%60:02d}秒、"
                         f"平均速度は{dist/hours:.2f}km/hです。",
                         ["全区間を均等なペースで走る前提の計算です。給水や坂での減速は含みません。",
                          "距離は入力式です。大会のコース距離は主催者の案内を確認してください。"], js)
    add("marathon-pace", "マラソンのペース・完走タイム", "距離と目標タイムからペースを計算",
        "自前の計算ロジック", "均等ペース前提の計算です。", build_marathon)

    # 23 hiking-time --------------------------------------------------------
    def build_hiking(site):
        dist, up, down, rest = 10, 800, 600, 20
        walk = dist / 4 + up / 600 + down / 1200
        total = walk * (1 + rest / 100)
        form = (inp("dist", "コースの距離（片道または周回）", dist, "km")
                + inp("up", "累積の登り", up, "m") + inp("down", "累積の下り", down, "m")
                + inp("rest", "休憩の割合", rest, "％（行動時間に対して）")
                + btn("calcHiking"))
        js = JS_HEAD + """
function hm(h){const m=Math.round(h*60);return Math.floor(m/60)+'時間'+String(m%60).padStart(2,'0')+'分';}
function calcHiking(){const walk=num('dist')/4+num('up')/600+num('down')/1200;
 const total=walk*(1+num('rest')/100);
 $('r').textContent=`行動時間の目安 約${hm(walk)} / 休憩込み 約${hm(total)} です`;}
"""
        return calc_site(ctx, site, "登山のコースタイムを計算",
                         "距離と標高差から行動時間と休憩込みの目安を計算",
                         "コースの距離、累積の登り・下り、休憩の割合を入れると、行動時間と休憩込みの所要時間の目安を表示します。",
                         form, "r",
                         f"距離{dist}km・登り{up}m・下り{down}m・休憩{rest}％の場合、行動時間は約{int(walk)}時間"
                         f"{round((walk-int(walk))*60):02d}分、休憩込みは約{int(total)}時間"
                         f"{round((total-int(total))*60):02d}分です。",
                         ["計算式は「距離÷4km/h＋登り÷600m/h＋下り÷1200m/h」の自前の目安式です。体力・天候・路面・混雑で大きく変わります。",
                          "本ページは時間の計算のみで、登山の可否や安全の判断は行いません。公式のコースタイム案内や現地の情報を確認してください。"], js)
    add("hiking-time", "登山のコースタイム", "距離と標高差から休憩込みの所要時間を計算",
        "自前の目安式（ページ内に表示）", "安全判断は行いません。公式案内を確認してください。",
        build_hiking)

    # 24 camp-supplies ------------------------------------------------------
    def build_camp(site):
        people, nights, fire_h, meals = 4, 2, 3, 4
        gas = math.ceil(people * nights * 0.25)
        wood = math.ceil(fire_h * nights * 0.5)
        rice_go = people * meals * 0.5
        water = people * (nights + 1) * 3
        form = (inp("people", "人数", people, "人") + inp("nights", "泊数", nights, "泊")
                + inp("fire", "焚き火の時間（1泊あたり）", fire_h, "時間")
                + inp("meals", "自炊する食事の回数（合計）", meals, "回")
                + btn("calcCamp"))
        js = JS_HEAD + """
function calcCamp(){const p=num('people'),n=num('nights'),f=num('fire'),m=num('meals');
 $('r').textContent=`ガス缶（250g）約${Math.ceil(p*n*0.25)}本 / 薪 約${Math.ceil(f*n*0.5)}束`
  +` / 米 約${(p*m*0.5).toFixed(1)}合（約${Math.round(p*m*0.5*150)}g）`
  +` / 水 約${p*(n+1)*3}L が目安です`;}
"""
        return calc_site(ctx, site, "キャンプの燃料・薪・食材量を計算",
                         "人数・泊数からガス缶・薪・米・水の目安を計算",
                         "人数、泊数、焚き火の時間、自炊の回数を入れると、ガス缶・薪・米・水の量の目安を表示します。",
                         form, "r",
                         f"{people}人・{nights}泊・焚き火1泊{fire_h}時間・自炊{meals}回の場合、ガス缶約{gas}本、"
                         f"薪約{wood}束、米約{rice_go:.1f}合（約{round(rice_go*150)}g）、水約{water}Lが目安です。",
                         ["ガス缶は1人1泊あたり0.25本、薪は焚き火1時間あたり0.5束、米は1人1食0.5合、水は1人1日3Lとする自前の目安です。",
                          "季節・装備・調理内容で必要量は変わります。現地での薪の販売や焚き火のルールはキャンプ場の案内を確認してください。"], js)
    add("camp-supplies", "キャンプの燃料・薪・食材量", "人数と泊数から燃料・薪・食材の目安を計算",
        "自前の目安表（ページ内に表示）", "目安です。現地のルールを確認してください。", build_camp)

    # 25 bbq-amount ---------------------------------------------------------
    def build_bbq(site):
        people = 6
        form = (inp("people", "人数", people, "人")
                + sel("appetite", "食べる量の目安", [("0.8", "少なめ（0.8倍）"),
                                                    ("1", "標準"), ("1.2", "多め（1.2倍）")], "1")
                + btn("calcBbq"))
        js = JS_HEAD + """
function calcBbq(){const p=num('people'),k=parseFloat($('appetite').value);
 $('r').textContent=`肉 合計約${Math.round(p*300*k)}g（牛・豚・鶏を各約${Math.round(p*100*k)}g）`
  +` / 野菜 約${Math.round(p*200*k)}g / おにぎり 約${Math.round(p*2*k)}個`
  +` / 飲み物 約${(p*0.5*k).toFixed(1)}L / 炭 約${(p*0.5).toFixed(1)}kg が目安です`;}
"""
        return calc_site(ctx, site, "BBQの食材量を計算",
                         "人数から肉・野菜・主食・飲み物・炭の目安を計算",
                         "人数と食べる量の目安を選ぶと、肉・野菜・おにぎり・飲み物・炭の量の目安を表示します。",
                         form, "r",
                         f"{people}人・標準の場合、肉は合計約{people*300}g（牛・豚・鶏を各約{people*100}g）、"
                         f"野菜約{people*200}g、おにぎり約{people*2}個、飲み物約{people*0.5:.1f}L、"
                         f"炭約{people*0.5:.1f}kgが目安です。",
                         ["肉は1人300g、野菜は1人200g、おにぎりは1人2個、飲み物は1人0.5L、炭は1人0.5kgとする自前の目安です。",
                          "年齢構成や他のメニュー（焼きそば・デザートなど）で必要量は変わります。"], js)
    add("bbq-amount", "BBQの食材量", "人数から食材と炭の目安を計算",
        "自前の目安表（ページ内に表示）", "目安です。構成やメニューで調整してください。", build_bbq)

    return sites, desc
