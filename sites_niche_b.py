"""Niche-industry practical tools, batch B: 10 browser-only calculators.

Same contract as sites_ai.py: register(ctx) -> (sites, desc).
Helpers (JS, inp, sel, btn) are imported from sites_ai.
No external data, no API calls; every figure is computed in the browser
from user-entered values and labelled as a 目安 (estimate).
Rates/standards that vary by operator, municipality or facility type are
either user-entered or shown as editable defaults with sources noted.
"""
from sites100_common import esc
from sites_ai import JS, inp, sel, btn


def tool(ctx, site, title, desc, intro, form, example, premises, js):
    prem = "".join(f"<li>{p}</li>" for p in premises)
    body = (f"<h1>{esc(site['name'])}</h1><p>{intro}</p>{form}"
            '<div id="r" aria-live="polite"></div>'
            f"<h2>使い方と検算例</h2><p>{example}</p>"
            f"<h2>前提・出典・できないこと</h2><ul>{prem}</ul>"
            "<p>入力内容はこの端末の中で処理し、送信しません。"
            "結果は目安です。更新日: 2026-12-23。</p>"
            f"<script>{JS}{js}</script>")
    return {"index.html": ctx["page"](site, title, desc, body, "")}


COMMON = ["結果は目安です。実際の金額・人数・日数は契約書、公式基準、担当者の確認を優先してください。",
          "出典は自前の計算式です（各ページ内に明示）。入力した値は送信されません。"]


def register(ctx):
    sites, desc = [], {}

    def add(slug, name, blurb, source, note, build):
        sites.append({"slug": slug, "name": name, "build": build, "needs": None,
                      "source": source, "licence": "前提条件をページ内に表示", "note": note})
        desc[slug] = (name, blurb)

    # 1 rent-tsubo（不動産）
    def b1(site):
        form = (inp("rent", "月額賃料", "330000", "円", "number")
                + inp("common", "月額共益費・管理費（なければ0）", "33000", "円", "number")
                + inp("area", "面積", "33", "", "number")
                + sel("unit", "面積の単位", [("tsubo", "坪"), ("m2", "㎡")])
                + btn("run", "坪単価・㎡単価を計算する"))
        js = r"""
function run(){const rent=N('rent'),com=N('common'),a=N('area');
 if(rent<=0||a<=0){out('<p>月額賃料と面積を入力してください。</p>');return;}
 const tsubo=V('unit')==='tsubo'?a:a*121/400;
 const m2=V('unit')==='tsubo'?a*400/121:a;
 const yen=n=>'約'+fmt(Math.round(n))+'円';
 out('<p>面積: '+fmt(tsubo)+'坪（'+fmt(m2)+'㎡）</p>'
  +'<p>賃料のみ: 坪単価 <strong>'+yen(rent/tsubo)+'/坪</strong>、㎡単価 <strong>'+yen(rent/m2)+'/㎡</strong>（目安）</p>'
  +'<p>共益費込み（月'+yen(rent+com)+'）: 坪単価 <strong>'+yen((rent+com)/tsubo)+'/坪</strong>、'
  +'㎡単価 <strong>'+yen((rent+com)/m2)+'/㎡</strong>（目安）</p>'
  +'<p>共益費込みの年額: '+yen((rent+com)*12)+'（目安）</p>'
  +'<p>換算: 1坪＝400/121㎡（約3.3058㎡）。単価は月額÷面積です。</p>');}
"""
        return tool(ctx, site, "賃料の坪単価・㎡単価を計算する",
            "月額賃料と面積から坪単価・㎡単価を共益費込み／別で計算（不動産）",
            "不動産の賃貸物件について、月額賃料と面積から坪単価・㎡単価を計算します。共益費込みと賃料のみの両方を表示するので、物件同士の比較に使えます。",
            form,
            "検算例（初期値のまま計算）: 賃料330,000円・共益費33,000円・33坪（約109.09㎡）なら、賃料のみ坪単価10,000円/坪・㎡単価約3,025円/㎡、共益費込み坪単価11,000円/坪・㎡単価約3,328円/㎡です。",
            ["面積は契約書の表示（専有面積・契約面積など）で結果が変わります。どの面積かを確認して入力してください。",
             "敷金・礼金・更新料・駐車場代などは含みません。"] + COMMON, js)
    add("rent-tsubo", "賃料坪単価計算", "賃料と面積から坪単価・㎡単価を計算（不動産）",
        "自前の計算式（1坪＝400/121㎡）", "結果は目安です。契約書の面積表示を確認してください。", b1)

    # 2 takt-oee（工場）
    def b2(site):
        form = (inp("mins", "稼働時間（1日・1直あたり）", "450", "分", "number")
                + inp("need", "必要生産数", "900", "個", "number")
                + inp("timeRate", "時間稼働率", "90", "%", "number")
                + inp("perfRate", "性能稼働率", "95", "%", "number")
                + inp("qualRate", "良品率", "99", "%", "number")
                + btn("run", "タクトタイムとOEEを計算する"))
        js = r"""
function run(){const mins=N('mins'),need=N('need');
 if(mins<=0||need<=0){out('<p>稼働時間と必要生産数を入力してください。</p>');return;}
 const takt=mins*60/need;
 const oee=N('timeRate')/100*(N('perfRate')/100)*(N('qualRate')/100)*100;
 out('<p>タクトタイム: <strong>約'+fmt(takt)+'秒/個</strong>（目安）</p>'
  +'<p>式: 稼働時間'+fmt(mins)+'分×60÷必要生産数'+fmt(need)+'個。'
  +'1時間あたりの必要生産数は約'+fmt(need/(mins/60))+'個です。</p>'
  +'<p>OEE（設備総合効率）: <strong>約'+fmt(oee)+'%</strong>（目安）</p>'
  +'<p>式: 時間稼働率'+fmt(N('timeRate'))+'%×性能稼働率'+fmt(N('perfRate'))+'%×良品率'+fmt(N('qualRate'))+'%。'
  +'時間稼働率＝稼働時間÷計画稼働時間、性能稼働率＝実生産数÷理論生産数、良品率＝良品数÷実生産数として求めた値を入れてください。</p>');}
"""
        return tool(ctx, site, "タクトタイムとOEE（設備総合効率）を計算する",
            "稼働時間と必要生産数からタクトタイム、3つの率からOEEを計算（工場）",
            "工場の生産計画向けに、稼働時間と必要生産数からタクトタイム（1個あたりに使える時間）を、時間稼働率×性能稼働率×良品率からOEE（設備総合効率）を計算します。",
            form,
            "検算例（初期値のまま計算）: 稼働時間450分・必要生産数900個ならタクトタイムは30秒/個。時間稼働率90%×性能稼働率95%×良品率99%ならOEEは約84.6%です。",
            ["稼働時間は休憩・段取り替えなどを除くかどうかで結果が変わります。自社の定義に合わせて入力してください。",
             "OEEの各率の定義は会社・設備で異なる場合があります。"] + COMMON, js)
    add("takt-oee", "タクトタイム・OEE計算", "タクトタイムと設備総合効率を計算（工場）",
        "自前の計算式（ページ内に明示）", "結果は目安です。稼働時間の定義を確認してください。", b2)

    # 3 inventory-turnover（倉庫・小売）
    def b3(site):
        form = (inp("cogs", "売上原価（対象期間）", "12000000", "円", "number")
                + inp("inv", "平均在庫金額", "2000000", "円", "number")
                + inp("gross", "粗利益額（対象期間・GMROI用）", "6000000", "円", "number")
                + inp("days", "対象期間の日数", "365", "日", "number")
                + btn("run", "在庫回転率を計算する"))
        js = r"""
function run(){const cogs=N('cogs'),inv=N('inv'),gross=N('gross'),days=N('days')||365;
 if(cogs<=0||inv<=0){out('<p>売上原価と平均在庫金額を入力してください。</p>');return;}
 const turn=cogs/inv,gmroi=gross/inv;
 out('<p>在庫回転率: <strong>約'+fmt(turn)+'回</strong>（対象期間あたり・目安）</p>'
  +'<p>在庫回転日数: <strong>約'+fmt(days/turn)+'日</strong>（目安）</p>'
  +'<p>GMROI（粗利益÷平均在庫）: <strong>約'+fmt(gmroi)+'（約'+fmt(gmroi*100)+'%）</strong>（目安）</p>'
  +'<p>式: 回転率＝売上原価÷平均在庫金額、回転日数＝対象日数÷回転率、GMROI＝粗利益額÷平均在庫金額。</p>');}
"""
        return tool(ctx, site, "在庫回転率・回転日数・GMROIを計算する",
            "売上原価と平均在庫から回転率・回転日数・GMROIを計算（倉庫・小売）",
            "倉庫・小売の在庫管理向けに、売上原価と平均在庫金額から在庫回転率と回転日数を、粗利益額からGMROI（在庫投資に対する粗利益の割合）を計算します。",
            form,
            "検算例（初期値のまま計算）: 売上原価12,000,000円・平均在庫2,000,000円・365日なら回転率6回・回転日数約60.8日。粗利益6,000,000円ならGMROIは3.0（300%）です。",
            ["平均在庫は（期首在庫＋期末在庫）÷2などの自社の算定方法で求めた値を入れてください。評価方法（原価・売価）でも結果が変わります。",
             "季節変動の大きい商品は、期間を分けて計算すると実態に近づきます。"] + COMMON, js)
    add("inventory-turnover", "在庫回転率計算", "回転率・回転日数・GMROIを計算（倉庫・小売）",
        "自前の計算式（ページ内に明示）", "結果は目安です。在庫の評価方法を確認してください。", b3)

    # 4 ec-fee（EC運営）
    def b4(site):
        form = (inp("price", "販売価格（1個）", "5000", "円", "number")
                + inp("cost", "商品原価（1個）", "2000", "円", "number")
                + inp("rate", "販売手数料率（価格に対する割合）", "10", "%", "number")
                + inp("ship", "送料の出店者負担（1個）", "800", "円", "number")
                + inp("fixed", "その他固定費（1個あたり）", "100", "円", "number")
                + btn("run", "利益と損益分岐価格を計算する"))
        js = r"""
function run(){const price=N('price'),cost=N('cost'),rate=N('rate')/100,ship=N('ship'),fixed=N('fixed');
 if(price<=0||rate>=1){out('<p>販売価格と、手数料率（100%未満）を入力してください。</p>');return;}
 const fee=price*rate,profit=price-cost-fee-ship-fixed;
 const be=(cost+ship+fixed)/(1-rate);
 const yen=n=>'約'+fmt(Math.round(n))+'円';
 out('<p>販売手数料: '+yen(fee)+'（目安）</p>'
  +'<p>1個あたり利益: <strong>'+yen(profit)+'</strong>、利益率 <strong>約'+fmt(profit/price*100)+'%</strong>（目安）</p>'
  +'<p>損益分岐価格: <strong>約'+fmt(Math.ceil(be))+'円</strong>（この価格で利益がほぼ0になります・目安）</p>'
  +'<p>式: 利益＝価格−原価−価格×手数料率−送料負担−固定費。損益分岐価格＝（原価＋送料負担＋固定費）÷（1−手数料率）。</p>');}
"""
        return tool(ctx, site, "ECの手数料・利益・損益分岐価格を計算する",
            "価格・原価・手数料率・送料から利益と損益分岐価格を計算（EC運営）",
            "EC運営向けに、販売価格・原価・手数料率・送料負担から1個あたりの利益と利益率、利益が0になる損益分岐価格を計算します。手数料率は利用先の契約条件の値を入力してください。",
            form,
            "検算例（初期値のまま計算）: 価格5,000円・原価2,000円・手数料率10%・送料負担800円・固定費100円なら、手数料500円、利益1,600円（利益率32%）、損益分岐価格は約3,223円です。",
            ["特定のモール・サービスの料率は掲載していません。手数料の対象（税込価格か、送料込みか等）は契約条件で異なるため、利用先の条件を確認して入力してください。",
             "広告費・返品・決済手数料などは、含める場合は固定費に足して入力してください。"] + COMMON, js)
    add("ec-fee", "EC手数料・利益計算", "手数料と利益・損益分岐価格を計算（EC運営）",
        "自前の計算式（料率は利用者入力）", "結果は目安です。契約条件の料率を確認してください。", b4)

    # 5 ad-breakeven（広告運用）
    def b5(site):
        form = (inp("aov", "客単価（1件あたり売上）", "10000", "円", "number")
                + inp("margin", "粗利率", "40", "%", "number")
                + inp("cpa", "実績CPA（1件あたり広告費）", "3200", "円", "number")
                + btn("run", "許容CPAと損益分岐ROASを計算する"))
        js = r"""
function run(){const aov=N('aov'),m=N('margin')/100,cpa=N('cpa');
 if(aov<=0||m<=0){out('<p>客単価と粗利率を入力してください。</p>');return;}
 const allow=aov*m,beRoas=aov/allow*100;
 const yen=n=>'約'+fmt(Math.round(n))+'円';
 let h='<p>1件あたり粗利: '+yen(allow)+'</p>'
  +'<p>許容CPA（粗利ベース）: <strong>'+yen(allow)+'</strong>（目安）</p>'
  +'<p>損益分岐ROAS: <strong>約'+fmt(beRoas)+'%（約'+fmt(beRoas/100)+'倍）</strong>（目安）</p>';
 if(cpa>0){h+='<p>実績CPA '+yen(cpa)+' は許容CPAの約'+fmt(cpa/allow*100)+'%で、差は'+yen(allow-cpa)
   +'。実績ROASは約'+fmt(aov/cpa*100)+'%です（目安）。</p>';}
 h+='<p>式: 許容CPA＝客単価×粗利率、損益分岐ROAS＝客単価÷許容CPA×100、実績ROAS＝客単価÷実績CPA×100。</p>';
 out(h);}
"""
        return tool(ctx, site, "広告の許容CPAと損益分岐ROASを計算する",
            "客単価と粗利率から許容CPA・損益分岐ROASを計算し実績と比較（広告運用）",
            "広告運用向けに、客単価と粗利率から、粗利でまかなえる上限の許容CPAと損益分岐ROASを計算し、実績CPAと比較します。",
            form,
            "検算例（初期値のまま計算）: 客単価10,000円・粗利率40%なら許容CPAは4,000円、損益分岐ROASは250%（2.5倍）。実績CPA3,200円なら許容の80%で、実績ROASは312.5%です。",
            ["許容CPAは粗利ベースの目安です。人件費・システム費などの固定費や、リピート購入（LTV）は含みません。含める場合は粗利率を調整して入力してください。",
             "広告の成果は計測方法（アトリビューション等）で変わります。"] + COMMON, js)
    add("ad-breakeven", "広告CPA・ROAS損益分岐計算", "許容CPAと損益分岐ROASを計算（広告運用）",
        "自前の計算式（ページ内に明示）", "結果は目安です。固定費とLTVは含みません。", b5)

    # 6 childcare-ratio（保育）
    def b6(site):
        form = (inp("n0", "0歳児の人数", "6", "人", "number")
                + inp("n1", "1歳児の人数", "12", "人", "number")
                + inp("n2", "2歳児の人数", "12", "人", "number")
                + inp("n3", "3歳児の人数", "20", "人", "number")
                + inp("n4", "4歳児の人数", "30", "人", "number")
                + inp("n5", "5歳児の人数", "30", "人", "number")
                + inp("r0", "配置の目安 0歳（園児○人に保育士1人）", "3", "人", "number")
                + inp("r12", "配置の目安 1〜2歳", "6", "人", "number")
                + inp("r3", "配置の目安 3歳", "20", "人", "number")
                + inp("r45", "配置の目安 4〜5歳", "30", "人", "number")
                + btn("run", "必要保育士数の目安を計算する"))
        js = r"""
function run(){const bands=[
  ['0歳',N('n0'),N('r0')],['1〜2歳',N('n1')+N('n2'),N('r12')],
  ['3歳',N('n3'),N('r3')],['4〜5歳',N('n4')+N('n5'),N('r45')]];
 if(bands.some(b=>b[2]<=0)){out('<p>配置の目安（園児の人数）を入力してください。</p>');return;}
 let total=0,rows='';
 for(const b of bands){const need=b[1]>0?Math.ceil(b[1]/b[2]):0;total+=need;
  rows+='<tr><td>'+b[0]+'</td><td>'+fmt(b[1])+'人</td><td>'+fmt(b[2])+':1</td><td>'+fmt(need)+'人</td></tr>';}
 out('<div class="twrap"><table><tr><th>年齢区分</th><th>園児数</th><th>配置の目安</th><th>必要保育士数</th></tr>'
  +rows+'</table></div>'
  +'<p>合計の目安: <strong>'+fmt(total)+'人</strong>（年齢区分ごとに切り上げて合計した簡易計算です）</p>');}
"""
        return tool(ctx, site, "保育士の配置基準から必要人数の目安を計算する",
            "年齢別園児数から必要保育士数の目安を計算（保育）",
            "保育施設向けに、年齢別の園児数と配置の目安（園児何人に保育士1人か）から、必要保育士数の目安を計算します。配置の目安は変更できるので、自治体の条例や園の方針に合わせて入力してください。",
            form,
            "検算例（初期値のまま計算）: 0歳6人（3:1で2人）、1〜2歳24人（6:1で4人）、3歳20人（20:1で1人）、4〜5歳60人（30:1で2人）で、合計の目安は9人です。",
            ["初期値の配置の目安（0歳3:1、1〜2歳6:1、3歳20:1、4〜5歳30:1）は、国の基準として知られてきた値です。2024年4月からは3歳15:1、4〜5歳25:1への改善と経過措置が設けられており、自治体の条例でも差があります。適用される基準を確認し、目安の数値を書き換えて計算してください。出典の考え方: 児童福祉施設の設備及び運営に関する基準と自治体条例。",
             "開所時間、休憩・休暇の代替、加配、常勤換算、端数処理の扱いは含みません。実際の配置は施設の基準と自治体の確認を優先してください。"] + COMMON, js)
    add("childcare-ratio", "保育士配置基準計算", "年齢別園児数から必要保育士数の目安を計算（保育）",
        "国の基準として知られる配置の目安（自治体差・経過措置をページ内に明記）",
        "結果は目安です。自治体の条例と適用基準を確認してください。", b6)

    # 7 care-staff（介護）
    def b7(site):
        form = (inp("residents", "入所者数", "90", "人", "number")
                + inp("fulltime", "常勤の介護・看護職員数", "25", "人", "number")
                + inp("partHours", "非常勤職員の週勤務時間の合計", "200", "時間/週", "number")
                + inp("fullHours", "常勤職員の週勤務時間", "40", "時間/週", "number")
                + inp("target", "目標とする配置比率（入所者○人に職員1人）", "3", "人", "number")
                + btn("run", "配置比率の目安を計算する"))
        js = r"""
function run(){const res=N('residents'),fh=N('fullHours'),target=N('target');
 if(res<=0||fh<=0||target<=0){out('<p>入所者数、常勤の週勤務時間、目標比率を入力してください。</p>');return;}
 const fte=N('fulltime')+N('partHours')/fh;
 const need=res/target;
 out('<p>常勤換算の職員数: <strong>約'+fmt(fte)+'人</strong>（目安）</p>'
  +'<p>現在の配置比率: 入所者 約'+fmt(fte>0?res/fte:0)+'人に職員1人（目安）</p>'
  +'<p>目標比率'+fmt(target)+':1に必要な常勤換算: 約'+fmt(need)+'人。現在の差は約'+fmt(fte-need)+'人です（目安）。</p>'
  +'<p>式: 常勤換算＝常勤者数＋非常勤の週勤務時間合計÷常勤の週勤務時間。配置比率＝入所者数÷常勤換算職員数。</p>');}
"""
        return tool(ctx, site, "介護職員の配置比率と常勤換算の目安を計算する",
            "入所者数と常勤換算から配置比率の目安を計算（介護）",
            "介護施設向けに、入所者数と介護・看護職員の常勤換算から配置比率の目安を計算します。目標比率は施設の種別や方針に合わせて入力してください。",
            form,
            "検算例（初期値のまま計算）: 入所者90人、常勤25人＋非常勤週200時間÷40時間＝常勤換算30人なら、配置比率は入所者3人に職員1人。目標3:1に必要な常勤換算も30人で、差は0人です。",
            ["初期値の目標比率3:1は、介護保険施設等の人員配置で目安として知られる値です。施設の種別、加算、夜勤体制、職種ごとの基準で扱いが異なるため、基準を満たすかどうかの判定には使えません。出典の考え方: 介護保険法に基づく施設・事業所の人員基準と自治体の指定基準。",
             "看護職員と介護職員の内訳、資格要件、勤務形態の細部は含みません。実際の配置は指定基準と自治体の確認を優先してください。"] + COMMON, js)
    add("care-staff", "介護人員配置計算", "入所者数と常勤換算から配置比率の目安を計算（介護）",
        "配置比率の目安として知られる値（施設種別差をページ内に明記）",
        "結果は目安です。指定基準と自治体の確認を優先してください。", b7)

    # 8 vet-dose（獣医・動物）
    def b8(site):
        form = (inp("weight", "動物の体重", "5", "kg", "number")
                + inp("perKg", "獣医師に指示された用量", "10", "mg/kg", "number")
                + inp("conc", "薬液の濃度（分かる場合のみ・任意）", "50", "mg/mL", "number")
                + inp("times", "1日あたりの回数（指示がある場合）", "2", "回", "number")
                + btn("run", "投与量を計算する"))
        js = r"""
function run(){const w=N('weight'),d=N('perKg'),c=N('conc'),t=N('times');
 if(w<=0||d<=0){out('<p>体重と、獣医師に指示された用量（mg/kg）を入力してください。</p>');return;}
 const mg=w*d;
 let h='<p>1回あたりの投与量: <strong>約'+fmt(mg)+'mg</strong>（計算結果です）</p>';
 if(c>0)h+='<p>濃度'+fmt(c)+'mg/mLの場合の液量: <strong>約'+fmt(mg/c)+'mL</strong>（計算結果です）</p>';
 if(t>0)h+='<p>1日あたり（'+fmt(t)+'回）: 約'+fmt(mg*t)+'mg（計算結果です）</p>';
 h+='<p>式: 投与量＝体重×用量（mg/kg）、液量＝投与量÷濃度。</p>';
 out(h);}
"""
        return tool(ctx, site, "体重とmg/kgから動物の投与量を計算する",
            "体重×指示されたmg/kgで投与量と液量を計算（獣医・動物）",
            "獣医師から指示された用量（mg/kg）と動物の体重から、1回あたりの投与量を計算するだけのツールです。用量そのものは決めません。",
            form,
            "検算例（初期値のまま計算）: 体重5kg×用量10mg/kgなら1回50mg。濃度50mg/mLなら液量1mL、1日2回なら1日量100mgです。",
            ["薬剤名や推奨用量は掲載していません。用量・回数・濃度は、獣医師の指示と処方内容を確認して入力してください。動物の種類、年齢、体調、他の薬との組み合わせで扱いが変わります。",
             "計算結果は目安です。実際に投与する前に、指示した獣医師に量を確認してください。人の薬を動物に使う判断には使えません。"] + COMMON, js)
    add("vet-dose", "動物の薬用量計算", "体重×mg/kgで投与量を計算（獣医・動物）",
        "自前の計算式（用量は利用者入力）", "計算のみです。獣医師の指示を確認してください。", b8)

    # 9 pharmacy-days（薬局）
    def b9(site):
        form = (inp("start", "服薬開始日", "2026-01-01", "", "date")
                + inp("days", "処方日数", "14", "日分", "number")
                + inp("remain", "手元の残薬の量", "30", "錠など", "number")
                + inp("perDay", "1日あたりの使用量", "3", "錠など", "number")
                + inp("base", "残薬を使い始める日", "2026-01-15", "", "date")
                + btn("run", "終了日と残薬の日数を計算する"))
        js = r"""
function parseD(s){const p=s.split('-').map(Number);
 if(p.length!==3||p.some(isNaN))return null;return Date.UTC(p[0],p[1]-1,p[2]);}
function fmtD(t){const d=new Date(t);const z=n=>String(n).padStart(2,'0');
 return d.getUTCFullYear()+'-'+z(d.getUTCMonth()+1)+'-'+z(d.getUTCDate());}
function run(){const s=parseD(V('start')),days=N('days');
 if(s===null||days<=0){out('<p>服薬開始日と処方日数を入力してください。</p>');return;}
 let h='<p>処方の終了日: <strong>'+fmtD(s+(days-1)*86400000)+'</strong>'
  +'（開始日を1日目として'+fmt(days)+'日分・目安）</p>';
 const rem=N('remain'),per=N('perDay'),base=parseD(V('base'));
 if(rem>0&&per>0){const cover=Math.floor(rem/per),rest=rem-cover*per;
  h+='<p>残薬は約'+fmt(cover)+'日分（余り約'+fmt(rest)+'）です（目安）。</p>';
  if(base!==null&&cover>0)h+='<p>残薬を使い始める日を1日目とすると、使い終わる日は <strong>'
   +fmtD(base+(cover-1)*86400000)+'</strong> です（目安）。</p>';}
 out(h);}
"""
        return tool(ctx, site, "処方日数から終了日と残薬の日数を計算する",
            "開始日と処方日数から終了日、残量から残薬日数を計算（薬局）",
            "薬局・服薬管理向けに、服薬開始日と処方日数から終了日を、手元の残薬の量と1日あたりの使用量から残薬が何日分あるかを計算します。",
            form,
            "検算例（初期値のまま計算）: 2026-01-01開始・14日分なら終了日は2026-01-14。残薬30錠・1日3錠なら10日分で、2026-01-15から使うと使い終わる日は2026-01-24です。",
            ["開始日を1日目として数えます。飲み忘れ、頓服、用量の変更、複数の薬で日数が異なる場合は扱いが変わります。",
             "服薬の可否や飲み方の指導は行いません。残薬の扱いや受診・再調剤の時期は、処方箋と薬剤師・医師の確認を優先してください。"] + COMMON, js)
    add("pharmacy-days", "薬局 調剤日数・残薬計算", "処方日数の終了日と残薬日数を計算（薬局）",
        "自前の日付計算（開始日を1日目）", "結果は目安です。薬剤師・医師に確認してください。", b9)

    # 10 funeral-estimate（葬儀）
    def b10(site):
        form = (inp("basic", "基本一式（祭壇・棺・骨壺など）", "800000", "円", "number")
                + inp("hall", "式場料", "200000", "円", "number")
                + inp("crem", "火葬料・搬送など", "100000", "円", "number")
                + inp("food", "飲食・接待", "150000", "円", "number")
                + inp("other", "その他（花・写真・宗教者へのお礼など）", "50000", "円", "number")
                + inp("guests", "参列者数", "50", "人", "number")
                + inp("returnUnit", "香典返し1件あたりの金額", "3000", "円", "number")
                + inp("returnRate", "香典返しを送る割合", "80", "%", "number")
                + btn("run", "合計の目安を計算する"))
        js = r"""
function run(){const items=[['基本一式',N('basic')],['式場料',N('hall')],
  ['火葬料・搬送など',N('crem')],['飲食・接待',N('food')],['その他',N('other')]];
 const sub=items.reduce((a,x)=>a+x[1],0);
 const guests=N('guests'),ret=Math.round(guests*N('returnRate')/100);
 const retCost=ret*N('returnUnit'),total=sub+retCost;
 const yen=n=>'約'+fmt(Math.round(n))+'円';
 let rows=items.map(x=>'<tr><td>'+x[0]+'</td><td>'+yen(x[1])+'</td></tr>').join('');
 out('<div class="twrap"><table><tr><th>項目</th><th>金額</th></tr>'+rows
  +'<tr><td>小計</td><td>'+yen(sub)+'</td></tr>'
  +'<tr><td>香典返し（約'+fmt(ret)+'件×'+yen(N('returnUnit'))+'）</td><td>'+yen(retCost)+'</td></tr>'
  +'</table></div>'
  +'<p>合計の目安: <strong>'+yen(total)+'</strong></p>'
  +(guests>0?'<p>参列者1人あたりに換算すると '+yen(total/guests)+' です（目安）。</p>':'')
  +'<p>式: 合計＝項目の小計＋香典返し件数（参列者数×割合、四捨五入）×単価。香典の収入は差し引いていません。</p>');}
"""
        return tool(ctx, site, "葬儀費用の項目別合計と香典返しの目安を計算する",
            "項目別入力の合計と香典返しの目安を計算（葬儀）",
            "葬儀の見積もり向けに、項目別に入力した金額の合計と、参列者数から香典返しの件数・金額の目安を計算します。金額は見積もり書や希望に合わせて入力してください。",
            form,
            "検算例（初期値のまま計算）: 基本一式800,000円・式場料200,000円・火葬料と搬送100,000円・飲食150,000円・その他50,000円の小計は1,300,000円。参列者50人の80%＝40件×3,000円＝120,000円で、合計の目安は1,420,000円です。",
            ["費用の相場は掲載していません。金額は地域、式場、内容、人数で大きく変わるため、見積もり書の項目を確認して入力してください。初期値は計算例です。",
             "香典返しの割合・単価は家庭や地域の慣習で異なります。香典の収入、保険金、葬祭費の給付などは含みません。"] + COMMON, js)
    add("funeral-estimate", "葬儀費用見積もり計算", "項目別合計と香典返しの目安を計算（葬儀）",
        "自前の計算式（金額は利用者入力）", "結果は目安です。見積もり書を確認してください。", b10)

    return sites, desc
