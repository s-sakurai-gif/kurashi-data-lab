"""Niche industry tools (part A): 10 browser-only calculators.

建設・農業・印刷・物流・飲食・美容・自動車整備・電気工事・配管向け。
計算はすべてブラウザ内JS。定数・早見表の出典と前提は各ページ内に明示し、
結果は目安として表示する。build.py への登録は親が行う。
"""
import json

from sites100_common import esc
from sites_ai import JS, btn, inp, sel

JS_EXTRA = r"""
const f=(n,d)=>Number(n).toLocaleString('ja-JP',{minimumFractionDigits:(d==null?2:d),maximumFractionDigits:(d==null?2:d)});
const pos=(...ids)=>ids.every(id=>N(id)>0);
function tbl(head,rows){let h='<div class="twrap"><table><tr>'+head.map(c=>'<th>'+c+'</th>').join('')+'</tr>';
 for(const r of rows)h+='<tr>'+r.map(c=>'<td>'+c+'</td>').join('')+'</tr>';return h+'</table></div>';}
"""

def tool(ctx, site, title, desc, intro, form, example, premises, js, extra=""):
    prem = "".join(f"<li>{p}</li>" for p in premises)
    body = (f"<h1>{esc(site['name'])}</h1><p>{intro}</p>{form}"
            '<div id="r" aria-live="polite"></div>'
            f"{extra}"
            f"<h2>使い方と検算例</h2><p>{example}</p>"
            f"<h2>前提・出典・注意</h2><ul>{prem}"
            "<li>結果は目安です。前提条件が変わると結果も変わります。</li></ul>"
            "<p>入力内容はこの端末の中で処理し、送信しません。更新日: 2026-12-23。</p>"
            f"<script>{JS}{JS_EXTRA}{js}</script>")
    return {"index.html": ctx["page"](site, title, desc, body, "")}

def static_table(head, rows):
    th = "".join(f"<th>{esc(c)}</th>" for c in head)
    trs = "".join("<tr>" + "".join(f"<td>{esc(str(c))}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="twrap"><table><tr>{th}</tr>{trs}</table></div>'

# 鉄筋: (呼び径, 単位質量の表示, 単位質量 kg/m) JIS G 3112 公称値として知られる値
REBAR = [("D10", "0.560", 0.560), ("D13", "0.995", 0.995), ("D16", "1.56", 1.56),
         ("D19", "2.25", 2.25), ("D22", "3.04", 3.04), ("D25", "3.98", 3.98),
         ("D29", "5.04", 5.04), ("D32", "6.23", 6.23), ("D35", "7.51", 7.51),
         ("D38", "8.95", 8.95), ("D41", "10.5", 10.5), ("D51", "16.0", 16.0)]

# 電線許容電流 (A): 周囲温度30℃以下の一般に知られる値のみ
# vv: VVケーブル(VVF・VVR等)3心以下 / iv: IV等絶縁電線がいし引き
WIRE = {
    "vv": [["単線 1.6mm", 19], ["単線 2.0mm", 24], ["単線 2.6mm", 33], ["単線 3.2mm", 43],
           ["より線 5.5mm²", 34], ["より線 8mm²", 42], ["より線 14mm²", 61], ["より線 22mm²", 80]],
    "iv": [["単線 1.6mm", 27], ["単線 2.0mm", 35], ["単線 2.6mm", 48], ["単線 3.2mm", 62],
           ["より線 2mm²", 27], ["より線 3.5mm²", 37], ["より線 5.5mm²", 49], ["より線 8mm²", 61],
           ["より線 14mm²", 88], ["より線 22mm²", 115], ["より線 38mm²", 162]],
}

def register(ctx):
    sites, desc = [], {}
    def add(slug, name, blurb, source, note, build):
        sites.append({"slug": slug, "name": name, "build": build, "needs": None,
                      "source": source, "licence": "前提条件をページ内に表示", "note": note})
        desc[slug] = (name, blurb)

    # 1 rebar-weight（建設）
    def b1(site):
        opts = [(str(u), f"{d}（{disp} kg/m）") for d, disp, u in REBAR]
        form = (sel("dia", "呼び径", opts, "0.995")
                + inp("len", "1本の長さ", "4", "m", "number")
                + inp("cnt", "本数", "100", "本", "number")
                + inp("waste", "ロス率（継手・切断くず等を見込む場合）", "3", "%", "number")
                + btn("run", "重量を計算する"))
        rows = [(d, disp, f"{u * 4:.2f}") for d, disp, u in REBAR]
        extra = ("<h2>単位質量早見表</h2>"
                 + static_table(["呼び径", "単位質量 (kg/m)", "4m・1本の重量 (kg)"], rows))
        js = r"""
function run(){const unit=parseFloat(V('dia'));
 if(!pos('len','cnt')||N('waste')<0){out('<p>長さと本数に正の数、ロス率に0以上の数を入力してください。</p>');return;}
 const per=unit*N('len'),total=per*N('cnt'),withW=total*(1+N('waste')/100);
 out('<p>1本あたり: <strong>'+f(per)+' kg</strong>（単位質量 '+unit+' kg/m × '+fmt(N('len'))+' m）</p>'
  +'<p>合計（'+fmt(N('cnt'))+'本）: <strong>'+f(total)+' kg</strong>（約 '+f(total/1000,3)+' t）</p>'
  +'<p>ロス率 '+fmt(N('waste'))+'% を見込む場合: <strong>'+f(withW)+' kg</strong>（約 '+f(withW/1000,3)+' t）</p>'
  +'<p>式: 単位質量 × 長さ × 本数。結果は目安です。</p>');}
"""
        return tool(ctx, site, "鉄筋の重量を呼び径・長さ・本数から計算する",
                    "D10〜D51の単位質量早見表付き。長さと本数、ロス率から鉄筋重量の目安を計算します",
                    "異形鉄筋の呼び径（D10〜D51）・1本の長さ・本数から、重量の目安を計算します。単位質量の早見表も載せています。",
                    form,
                    "初期値の検算例: D13（0.995 kg/m）・長さ4m・100本では、1本3.98 kg、合計398.00 kgです。"
                    "ロス率3%を見込むと409.94 kgになります。",
                    ["単位質量は、JIS G 3112（鉄筋コンクリート用棒鋼）の公称値として一般に知られる値を"
                     "使っています（D10 0.560、D13 0.995、D16 1.56、D19 2.25、D22 3.04、D25 3.98、"
                     "D29 5.04、D32 6.23、D35 7.51、D38 8.95、D41 10.5、D51 16.0 kg/m）。",
                     "実際の質量には規格上の許容差があります。フック・継手・定尺の切りくずは、"
                     "ロス率に入力した分だけ見込んでいます。",
                     "発注数量は図面と鉄筋拾い表で確認してください。"],
                    js, extra)
    add("rebar-weight", "鉄筋重量計算", "呼び径・長さ・本数から重量を計算、単位質量早見表付き",
        "JIS G 3112の公称単位質量として一般に知られる値（ページ内に明示）",
        "重量は目安です。発注は図面・拾い表で確認してください。", b1)

    # 2 fertilizer-calc（農業）
    def b2(site):
        form = (inp("target", "目標成分量（10aあたり）", "8", "kg/10a", "number")
                + inp("pct", "肥料の成分含有率（袋表示の値）", "14", "%", "number")
                + inp("area", "面積", "30", "", "number")
                + sel("aunit", "面積の単位", [("a", "a（アール）"), ("10a", "10a"), ("ha", "ha"),
                                               ("m2", "m²"), ("tsubo", "坪")])
                + inp("bag", "1袋の重さ", "20", "kg", "number")
                + btn("run", "必要量を計算する"))
        js = r"""
function run(){if(!pos('target','pct','area')||N('pct')>100){
  out('<p>目標成分量・面積に正の数、成分含有率に100以下の正の数を入力してください。</p>');return;}
 const to10a={a:0.1,'10a':1,ha:10,m2:0.001,tsubo:3.30579/1000}[V('aunit')];
 const area10=N('area')*to10a,per10=N('target')/(N('pct')/100),total=per10*area10;
 let h='<p>面積の換算: '+fmt(N('area'))+' '+V('aunit')+' ＝ '+f(area10*1000,0)+' m²（10aの '+f(area10)+' 倍）</p>'
  +'<p>10aあたり必要量: <strong>'+f(per10)+' kg</strong>'
  +'（目標成分 '+fmt(N('target'))+' kg ÷ 成分 '+fmt(N('pct'))+'%）</p>'
  +'<p>全体の必要量: <strong>'+f(total)+' kg</strong></p>';
 if(N('bag')>0)h+='<p>'+fmt(N('bag'))+' kg袋換算: '+f(total/N('bag'))+' 袋分'
  +'（購入の目安は切り上げて '+Math.ceil(total/N('bag'))+' 袋）</p>';
 out(h+'<p>結果は目安です。</p>');}
"""
        return tool(ctx, site, "施肥量を成分量と成分%から計算する",
                    "10aあたり目標成分量と肥料の成分%から必要量を計算し、面積換算と袋数も表示します",
                    "10aあたりに施したい成分量（窒素・リン酸・カリなど）と、肥料袋に表示された成分含有率から、"
                    "必要な肥料の量を計算します。面積はa・ha・m²・坪で入力できます。",
                    form,
                    "初期値の検算例: 目標成分8 kg/10a・成分14%では、10aあたり 8÷0.14＝57.14 kgです。"
                    "面積30a（＝10aの3倍）では全体171.43 kg、20 kg袋で8.57袋分（切り上げ9袋）になります。",
                    ["成分含有率は肥料袋の表示値を使ってください。計算式は「必要量＝目標成分量÷成分含有率」です。",
                     "目標成分量そのものは、作物・土壌・地域の施肥基準や栽培指導で決まるものです。"
                     "このページは量の換算だけを行い、施肥量を推奨しません。",
                     "1坪＝3.30579 m²、1a＝100 m²、10a＝1,000 m²、1ha＝10,000 m²として換算しています。"],
                    js)
    add("fertilizer-calc", "施肥量計算", "成分量と成分%から必要量と袋数を計算",
        "自前の計算式（ページ内に明示）。成分%は利用者が袋表示を入力",
        "換算のみで、施肥量の推奨はしません。", b2)

    # 3 pesticide-dilution（農業）
    def b3(site):
        form = (inp("ratio", "希釈倍率（ラベル表示の値）", "1000", "倍", "number")
                + inp("vol", "作る散布液の総量", "300", "L", "number")
                + inp("tank", "タンク容量（1回分）", "100", "L", "number")
                + sel("form", "剤の形", [("liquid", "液剤（mlで表示）"), ("powder", "粉剤・水和剤（gで表示）")])
                + btn("run", "薬剤量と水量を計算する"))
        js = r"""
function run(){if(!pos('ratio','vol')||N('ratio')<1){
  out('<p>希釈倍率（1以上）と散布液の総量に正の数を入力してください。</p>');return;}
 const agentMl=N('vol')*1000/N('ratio'),water=N('vol')-agentMl/1000;
 const unit=V('form')==='powder'?'g':'ml';
 let h='<p>薬剤量: <strong>'+f(agentMl,1)+' '+unit+'</strong>'
  +'（散布液 '+fmt(N('vol'))+' L ÷ '+fmt(N('ratio'))+' 倍）</p>'
  +'<p>水量: <strong>'+f(water,1)+' L</strong>（散布液総量 − 薬剤量）</p>';
 if(N('tank')>0&&N('tank')<N('vol')){
  const perTank=N('tank')*1000/N('ratio'),full=Math.floor(N('vol')/N('tank')),
        rest=N('vol')-full*N('tank');
  h+='<p>タンク1回分（'+fmt(N('tank'))+' L）: 薬剤 '+f(perTank,1)+' '+unit
   +' ＋ 水 '+f(N('tank')-perTank/1000,1)+' L。これを '+full+' 回'
   +(rest>0?'、残り '+f(rest,1)+' L分（薬剤 '+f(rest*1000/N('ratio'),1)+' '+unit+'）':'')
   +' 作ります。</p>';}
 out(h+'<p>結果は目安です。使用前にラベル表示を確認してください。</p>');}
"""
        return tool(ctx, site, "農薬の希釈倍率から薬剤量と水量を計算する",
                    "希釈倍率と散布液量から薬剤量・水量・タンク1回分を計算します",
                    "希釈倍率と、作りたい散布液の総量から、入れる薬剤量と水量を計算します。"
                    "タンク容量を入れると、1回分ずつの量にも分けます。",
                    form,
                    "初期値の検算例: 1,000倍で散布液300 Lを作る場合、薬剤量は300÷1,000＝0.3 L＝300.0 ml、"
                    "水量は299.7 Lです。100 Lタンクなら1回分は薬剤100.0 ml＋水99.9 Lで、3回分になります。",
                    ["計算は「薬剤量＝散布液総量÷希釈倍率」「水量＝散布液総量−薬剤量」という前提です。"
                     "粉剤・水和剤は、同じ数値をgとして表示しています。",
                     "使用できる作物・病害虫、希釈倍率、使用時期・回数、収穫前日数などは、"
                     "農薬のラベル表示と登録内容で確認してください。表示と異なる使い方はできません。",
                     "このページは量の換算だけを行い、薬剤の選択や使用を推奨しません。"],
                    js)
    add("pesticide-dilution", "農薬希釈計算", "希釈倍率と散布量から薬剤量・水量を計算",
        "自前の計算式（ページ内に明示）。倍率は利用者がラベル表示を入力",
        "換算のみで、薬剤の推奨はしません。ラベル表示を確認してください。", b3)

    # 4 print-paper（印刷）
    def b4(site):
        form = (sel("sheet", "全紙の種類",
                    [("788x1091", "四六全判 788×1,091mm"), ("636x939", "菊全判 636×939mm"),
                     ("841x1189", "A列全判（A0）841×1,189mm"), ("1030x1456", "B列全判（B0）1,030×1,456mm"),
                     ("custom", "その他（下に入力）")])
                + inp("cw", "全紙の幅（「その他」のとき）", "788", "mm", "number")
                + inp("ch", "全紙の高さ（「その他」のとき）", "1091", "mm", "number")
                + inp("pw", "仕上がり幅", "182", "mm", "number")
                + inp("ph", "仕上がり高さ", "257", "mm", "number")
                + inp("margin", "1枚あたりに加える断裁しろ（幅・高さそれぞれの合計）", "0", "mm", "number")
                + inp("qty", "必要な仕上がり枚数", "10000", "枚", "number")
                + inp("spare", "予備率", "3", "%", "number")
                + btn("run", "取り数と必要枚数を計算する"))
        extra = ("<h2>全紙寸法の早見表</h2>" + static_table(
            ["種類", "寸法 (mm)", "備考"],
            [["菊全判", "636×939", "書籍・雑誌で使われる判型の原紙"],
             ["四六全判", "788×1,091", "チラシ・パンフレットなどで使われる原紙"],
             ["A列全判（A0）", "841×1,189", "A列（A4・A3など）の原紙"],
             ["B列全判（B0）", "1,030×1,456", "B列（B5・B4など）の原紙"]]))
        js = r"""
function run(){let SW,SH;
 if(V('sheet')==='custom'){SW=N('cw');SH=N('ch');}
 else{const p=V('sheet').split('x');SW=parseFloat(p[0]);SH=parseFloat(p[1]);}
 if(!(SW>0&&SH>0&&pos('pw','ph','qty'))||N('margin')<0||N('spare')<0){
  out('<p>寸法と枚数に正の数、断裁しろと予備率に0以上の数を入力してください。</p>');return;}
 const ew=N('pw')+N('margin'),eh=N('ph')+N('margin');
 const aCols=Math.floor(SW/ew),aRows=Math.floor(SH/eh),a=aCols*aRows;
 const bCols=Math.floor(SW/eh),bRows=Math.floor(SH/ew),b=bCols*bRows;
 const take=Math.max(a,b);
 if(take<1){out('<p>この仕上がり寸法は全紙に入りません。寸法を確認してください。</p>');return;}
 const rot=b>a,cols=rot?bCols:aCols,rows=rot?bRows:aRows;
 const need=Math.ceil(N('qty')*(1+N('spare')/100)),sheets=Math.ceil(need/take);
 const util=take*N('pw')*N('ph')/(SW*SH)*100;
 out('<p>取り数: <strong>'+take+' 取り</strong>（'+(rot?'仕上がりを90度回して':'そのままの向きで')
  +' 横'+cols+'×縦'+rows+'。回さない向きは'+a+'取り、回す向きは'+b+'取り）</p>'
  +'<p>予備込みの必要枚数: '+fmt(need)+' 枚 → 全紙 <strong>'+fmt(sheets)+' 枚</strong>'
  +'（仕上がり '+fmt(sheets*take)+' 枚分）</p>'
  +'<p>用紙の使用率（仕上がり面積÷全紙面積）: 約 '+f(util,1)+'%</p>'
  +'<p>結果は目安です。</p>');}
"""
        return tool(ctx, site, "印刷用紙の取り数と必要枚数を計算する",
                    "全紙寸法と仕上がり寸法から取り数・必要枚数・予備込み枚数を計算します",
                    "全紙（菊全判・四六全判・A列・B列など）と仕上がり寸法から、1枚の全紙から何枚取れるか"
                    "（取り数）と、予備率込みで必要な全紙の枚数を計算します。",
                    form,
                    "初期値の検算例: 四六全判788×1,091mmにB5（182×257mm）は、横4×縦4＝16取りです"
                    "（90度回すと15取り）。必要10,000枚に予備3%を足すと10,300枚で、全紙は644枚、"
                    "用紙の使用率は約87.1%になります。",
                    ["全紙寸法は、菊全判636×939mm・四六全判788×1,091mmという印刷業界で一般に使われる寸法と、"
                     "JIS P 0138のA列・B列の全判（A0 841×1,189mm、B0 1,030×1,456mm）を使っています。",
                     "取り数は、仕上がりを格子状に並べる幾何計算です。紙目、印刷機のくわえ（咥え）、"
                     "塗り足し、面付けの都合は含みません。断裁しろは入力した分だけ見込みます。",
                     "実際の発注枚数は、印刷会社と面付け・予備の条件を確認してください。"],
                    js, extra)
    add("print-paper", "印刷用紙・断裁計算", "全紙から取り数と必要枚数を計算",
        "全紙寸法は業界で一般に使われる寸法とJIS P 0138のA0・B0（ページ内に明示）",
        "取り数は幾何計算の目安です。面付けは印刷会社に確認してください。", b4)

    # 5 pallet-load（物流）
    def b5(site):
        form = (inp("cw", "ケースの幅", "480", "mm", "number")
                + inp("cd", "ケースの奥行き", "380", "mm", "number")
                + inp("ch", "ケースの高さ", "300", "mm", "number")
                + inp("cwt", "ケース1個の重さ", "10", "kg", "number")
                + sel("pallet", "パレット寸法",
                      [("1200x1000", "1,200×1,000mm"), ("1100x1100", "1,100×1,100mm"),
                       ("1200x800", "1,200×800mm"), ("custom", "その他（下に入力）")])
                + inp("pw", "パレットの幅（「その他」のとき）", "1100", "mm", "number")
                + inp("pd", "パレットの奥行き（「その他」のとき）", "1100", "mm", "number")
                + inp("pwt", "パレット自体の重さ", "15", "kg", "number")
                + inp("maxh", "積載高さの上限（パレットの高さを除く）", "1500", "mm", "number")
                + inp("maxw", "総重量の上限（0で制限なし）", "1000", "kg", "number")
                + sel("div", "容積重量の除数", [("6000", "6,000除数"), ("5000", "5,000除数")])
                + btn("run", "積載数を計算する"))
        js = r"""
function run(){let PW,PD;
 if(V('pallet')==='custom'){PW=N('pw');PD=N('pd');}
 else{const p=V('pallet').split('x');PW=parseFloat(p[0]);PD=parseFloat(p[1]);}
 if(!(PW>0&&PD>0&&pos('cw','cd','ch','cwt','maxh'))||N('pwt')<0||N('maxw')<0){
  out('<p>寸法・重さ・高さ上限に正の数を入力してください。</p>');return;}
 const aCols=Math.floor(PW/N('cw')),aRows=Math.floor(PD/N('cd')),a=aCols*aRows;
 const bCols=Math.floor(PW/N('cd')),bRows=Math.floor(PD/N('cw')),b=bCols*bRows;
 const per=Math.max(a,b);
 if(per<1){out('<p>ケースがパレットに載りません。寸法を確認してください。</p>');return;}
 const rot=b>a,cols=rot?bCols:aCols,rows=rot?bRows:aRows;
 const layersH=Math.floor(N('maxh')/N('ch'));
 const layersW=N('maxw')>0?Math.floor((N('maxw')-N('pwt'))/(per*N('cwt'))):Infinity;
 const layers=Math.min(layersH,layersW);
 if(layers<1){out('<p>高さまたは重量の上限では1段も積めません。上限を確認してください。</p>');return;}
 const total=per*layers,goods=total*N('cwt'),gross=goods+N('pwt');
 const util=per*N('cw')*N('cd')/(PW*PD)*100;
 const vwPer=(N('cw')/10)*(N('cd')/10)*(N('ch')/10)/parseFloat(V('div')),vw=vwPer*total;
 out('<p>1段あたり: <strong>'+per+' 個</strong>（'+(rot?'ケースを90度回して':'そのままの向きで')
  +' 横'+cols+'×縦'+rows+'。回さない向きは'+a+'個、回す向きは'+b+'個）</p>'
  +'<p>段数: <strong>'+layers+' 段</strong>（高さ上限では'+layersH+'段'
  +(N('maxw')>0?'、重量上限では'+layersW+'段':'')+'）→ 総個数 <strong>'+fmt(total)+' 個</strong></p>'
  +'<p>積載高さ: '+fmt(layers*N('ch'))+' mm（パレットの高さを除く）。'
  +'パレット面の利用率: 約 '+f(util,1)+'%</p>'
  +'<p>総重量: 荷物 '+f(goods,1)+' kg、パレット込み <strong>'+f(gross,1)+' kg</strong></p>'
  +'<p>容積重量（'+fmt(parseFloat(V('div')))+'除数）: 1個 '+f(vwPer)+' kg、合計 <strong>'+f(vw,1)+' kg</strong>。'
  +'実重量（パレット込み）と比べて大きい方は '+f(Math.max(gross,vw),1)+' kg です。</p>'
  +'<p>結果は目安です。</p>');}
"""
        return tool(ctx, site, "パレットへのケース積載数と容積重量を計算する",
                    "ケースとパレットの寸法から段あたり個数・段数・総重量・容積重量を計算します",
                    "ケース寸法とパレット寸法（1,100×1,100mmなど）から、1段あたりの個数、積める段数、"
                    "総個数と総重量を計算します。容積重量は6,000除数・5,000除数を切り替えられます。",
                    form,
                    "初期値の検算例: ケース480×380×300mm・10 kgを1,200×1,000mmパレットに積むと、"
                    "ケースを90度回して横3×縦2＝1段6個（回さないと4個）です。高さ上限1,500mmでは5段、"
                    "総30個、荷物300.0 kg・パレット込み315.0 kg、面の利用率は約91.2%。"
                    "容積重量は6,000除数で1個9.12 kg、合計273.6 kgになります。",
                    ["積み方は、同じ向きで格子状に並べる前提です。交互積み（レンガ積み）、はみ出し、"
                     "ケースの強度、荷崩れ対策は含みません。",
                     "容積重量は「縦cm×横cm×高さcm÷除数」で計算しています。除数や課金重量の決め方は"
                     "運送会社・契約条件で異なるため、利用先の条件を確認してください。",
                     "高さ・重量の上限は、倉庫や車両、パレット自体の条件に合わせて入力してください。"],
                    js)
    add("pallet-load", "パレット積載計算", "段あたり個数・段数・総重量・容積重量を計算",
        "自前の計算式（ページ内に明示）。除数は利用者が選択",
        "格子積みの目安です。課金条件は運送会社に確認してください。", b5)

    # 6 restaurant-fl（飲食）
    def b6(site):
        form = (inp("sales", "売上（月）", "3000000", "円", "number")
                + inp("food", "食材費（月）", "900000", "円", "number")
                + inp("labor", "人件費（月）", "900000", "円", "number")
                + inp("target", "目標FL比率", "55", "%", "number")
                + btn("run", "FL比率を計算する"))
        js = r"""
function run(){if(!pos('sales')||N('food')<0||N('labor')<0||!(N('target')>0&&N('target')<100)){
  out('<p>売上に正の数、目標FL比率に0より大きく100未満の数を入力してください。</p>');return;}
 const s=N('sales'),fl=N('food')+N('labor');
 const allow=s*N('target')/100,diff=fl-allow,req=fl/(N('target')/100);
 let h='<p>原価率（F）: <strong>'+f(N('food')/s*100,1)+'%</strong>、'
  +'人件費率（L）: <strong>'+f(N('labor')/s*100,1)+'%</strong>、'
  +'FL比率: <strong>'+f(fl/s*100,1)+'%</strong>（F+L＝'+fmt(fl)+' 円）</p>'
  +'<p>目標FL比率 '+fmt(N('target'))+'% での許容額（F+L）: <strong>'+fmt(Math.round(allow))+' 円</strong>。'
  +(diff>0?'現在は '+fmt(Math.round(diff))+' 円 超過しています。'
    :'現在は '+fmt(Math.round(-diff))+' 円 の余裕があります。')+'</p>';
 if(fl>0)h+='<p>許容額を現在のFとLの割合で分けると、食材費 約 '+fmt(Math.round(allow*N('food')/fl))
  +' 円、人件費 約 '+fmt(Math.round(allow*N('labor')/fl))+' 円です。</p>'
  +'<p>F+Lを現在の金額のまま目標比率にするには、売上 約 <strong>'+fmt(Math.round(req))+' 円</strong> が必要です。</p>';
 out(h+'<p>結果は目安です。</p>');}
"""
        return tool(ctx, site, "飲食店のFLコスト比率と目標逆算を計算する",
                    "売上・食材費・人件費から原価率・人件費率・FL比率と目標達成の条件を計算します",
                    "売上・食材費・人件費から、原価率（F）・人件費率（L）・FL比率を計算します。"
                    "目標FL比率を入れると、許容できるF+Lの金額と、必要な売上も逆算します。",
                    form,
                    "初期値の検算例: 売上300万円・食材費90万円・人件費90万円では、原価率30.0%・"
                    "人件費率30.0%・FL比率60.0%です。目標55%での許容額は165万円で15万円の超過、"
                    "F+Lを180万円のままなら必要な売上は約327.3万円になります。",
                    ["食材費は「期首在庫＋仕入−期末在庫」で求めた金額、人件費は給与に法定福利費などを"
                     "含めるかどうかを決めて、毎月同じ定義で入力してください。定義が変わると比率も変わります。",
                     "目標FL比率は業態・立地・価格帯で変わるため、このページでは適正値を断定しません。"
                     "自店の目標値を入力してください。",
                     "家賃・水道光熱費・その他経費は含みません。利益の判断にはそれらも合わせて見てください。"],
                    js)
    add("restaurant-fl", "飲食店FLコスト計算", "原価率・人件費率・FL比率と目標逆算",
        "自前の計算式（ページ内に明示）",
        "比率は入力定義によります。目標値は自店で設定してください。", b6)

    # 7 salon-color（美容）
    def b7(site):
        form = (sel("mode", "基準の決め方",
                    [("total", "総量（1剤＋2剤）から分ける"), ("first", "1剤の量から2剤を求める")])
                + inp("amount", "基準量", "120", "g", "number")
                + inp("r1", "混合比 1剤", "1", "", "number")
                + inp("r2", "混合比 2剤", "1", "", "number")
                + btn("run", "配合量を計算する"))
        js = r"""
function run(){if(!pos('amount','r1','r2')){
  out('<p>基準量と混合比に正の数を入力してください。</p>');return;}
 let first,second,total;
 if(V('mode')==='total'){total=N('amount');
  first=total*N('r1')/(N('r1')+N('r2'));second=total*N('r2')/(N('r1')+N('r2'));}
 else{first=N('amount');second=first*N('r2')/N('r1');total=first+second;}
 const rows=[30,60,90,120].map(t=>[t+' g',f(t*N('r1')/(N('r1')+N('r2')),1)+' g',
  f(t*N('r2')/(N('r1')+N('r2')),1)+' g']);
 out('<p>1剤: <strong>'+f(first,1)+' g</strong>、2剤: <strong>'+f(second,1)+' g</strong>'
  +'（合計 '+f(total,1)+' g、混合比 '+fmt(N('r1'))+' : '+fmt(N('r2'))+'）</p>'
  +'<p>同じ混合比での早見表:</p>'+tbl(['総量','1剤','2剤'],rows)
  +'<p>結果は目安です。</p>');}
"""
        return tool(ctx, site, "ヘアカラー1剤・2剤の配合量を混合比から計算する",
                    "総量と混合比から1剤・2剤の量を計算し、総量別の早見表も表示します",
                    "カラー剤の1剤と2剤の混合比から、必要な総量に対する各剤の量を計算します。"
                    "1剤の量を決めて2剤を求める使い方もできます。",
                    form,
                    "初期値の検算例: 総量120 g・混合比1:1では、1剤60.0 g・2剤60.0 gです。"
                    "混合比1:1.5で総量100 gなら、1剤40.0 g・2剤60.0 gになります。",
                    ["混合比は、使用する製品の表示やメーカーの指示にある値を入力してください。"
                     "製品ごとに指定が異なる場合があります。",
                     "量は重量（g）前提です。mlで量る場合は、製品の密度によって数値が変わります。",
                     "使用方法・放置時間・注意事項は製品の指示に従ってください。"
                     "このページは配合量の換算だけを行います。"],
                    js)
    add("salon-color", "美容室カラー配合計算", "混合比と総量から1剤・2剤の量を計算",
        "自前の計算式（ページ内に明示）。混合比は利用者が製品表示を入力",
        "配合量の換算のみです。製品の指示に従ってください。", b7)

    # 8 torque-convert（自動車整備）
    def b8(site):
        form = (inp("val", "トルクの値", "100", "", "number")
                + sel("unit", "単位", [("nm", "N·m（ニュートンメートル）"),
                                        ("kgfm", "kgf·m（キログラムメートル）"),
                                        ("lbfft", "lbf·ft（ポンドフィート）")])
                + btn("run", "換算する"))
        rows = [(f"{nm}", f"{nm / 9.80665:.2f}", f"{nm / 1.3558179483314004:.2f}")
                for nm in (10, 20, 30, 40, 50, 60, 80, 100, 120, 150, 200)]
        extra = ("<h2>早見表</h2>" + static_table(["N·m", "kgf·m", "lbf·ft"], rows))
        js = r"""
function run(){if(!pos('val')){out('<p>トルクの値に正の数を入力してください。</p>');return;}
 const toNm={nm:1,kgfm:9.80665,lbfft:1.3558179483314004}[V('unit')];
 const nm=N('val')*toNm;
 out(tbl(['単位','換算結果'],[
  ['N·m','<strong>'+f(nm)+' N·m</strong>'],
  ['kgf·m','<strong>'+f(nm/9.80665)+' kgf·m</strong>'],
  ['lbf·ft','<strong>'+f(nm/1.3558179483314004)+' lbf·ft</strong>']])
  +'<p>結果は目安です。</p>');}
"""
        return tool(ctx, site, "トルクをN·m・kgf·m・lbf·ftで相互換算する",
                    "締付トルクの単位換算と早見表。整備書の指定単位に合わせられます",
                    "トルクの単位 N·m・kgf·m・lbf·ft を相互に換算します。"
                    "整備書の指定値と、手元のトルクレンチの単位が違うときに使えます。",
                    form,
                    "初期値の検算例: 100 N·m は、100÷9.80665＝約10.20 kgf·m、"
                    "100÷1.355818＝約73.76 lbf·ft です。",
                    ["換算定数は、1 kgf·m＝9.80665 N·m（標準重力加速度による定義）、"
                     "1 lbf·ft＝約1.355818 N·m を使っています。",
                     "締付トルクの指定値そのものは、車両メーカーの整備書で単位とあわせて確認してください。"
                     "このページは単位の換算だけを行い、締付値を推奨しません。"],
                    js, extra)
    add("torque-convert", "トルク換算", "N·m・kgf·m・lbf·ftの相互換算と早見表",
        "換算定数の定義（ページ内に明示）",
        "単位換算のみです。指定値は整備書で確認してください。", b8)

    # 9 wire-ampacity（電気工事）
    def b9(site):
        form = (inp("load", "負荷電流", "20", "A", "number")
                + sel("kind", "電線の種類・条件",
                      [("vv", "VVケーブル（VVF・VVR等）3心以下"),
                       ("iv", "IV等 絶縁電線 がいし引き")])
                + inp("margin", "余裕率（必要な許容電流に上乗せ）", "0", "%", "number")
                + btn("run", "太さの目安を探す"))
        extra = ("<h2>許容電流の早見表（周囲温度30℃以下）</h2>"
                 "<h3>VVケーブル（VVF・VVR等）3心以下</h3>"
                 + static_table(["太さ", "許容電流 (A)"], WIRE["vv"])
                 + "<h3>IV等 絶縁電線 がいし引き</h3>"
                 + static_table(["太さ", "許容電流 (A)"], WIRE["iv"]))
        js = (r"""
const WIRE=__WIRE__;
function run(){if(!pos('load')||N('margin')<0){
  out('<p>負荷電流に正の数、余裕率に0以上の数を入力してください。</p>');return;}
 const req=N('load')*(1+N('margin')/100),data=WIRE[V('kind')];
 const ok=data.filter(d=>d[1]>=req);
 let h='<p>必要な許容電流: <strong>'+f(req,1)+' A 以上</strong>'
  +'（負荷 '+fmt(N('load'))+' A、余裕率 '+fmt(N('margin'))+'%）</p>';
 if(ok.length){const minA=Math.min(...ok.map(d=>d[1]));
  h+='<p>この表の範囲で足りる最小の太さ（目安）: <strong>'
   +ok.filter(d=>d[1]===minA).map(d=>d[0]).join('、')+'（許容電流 '+minA+' A）</strong></p>';}
 else h+='<p>この表の範囲では足りる太さがありません。表の範囲外の太さや別の電線種別を、'
  +'規程・メーカー資料で確認してください。</p>';
 h+=tbl(['太さ','許容電流','判定'],data.map(d=>[d[0],d[1]+' A',d[1]>=req?'足りる':'不足']));
 out(h+'<p>結果は目安です。施工の判断は有資格者が規程と内規で確認してください。</p>');}
""").replace("__WIRE__", json.dumps(WIRE, ensure_ascii=False))
        return tool(ctx, site, "電線の許容電流早見と負荷電流からの太さ目安",
                    "IV・VVF等の太さ別許容電流の目安表と、負荷電流から太さを探す検索",
                    "IV・VVFなど電線の太さ別の許容電流の目安表です。負荷電流を入れると、"
                    "表の範囲で許容電流が足りる太さの目安を探せます。",
                    form,
                    "初期値の検算例: 負荷電流20 A・余裕率0%では、必要な許容電流は20.0 A以上です。"
                    "VVケーブル3心以下では単線1.6mm（19 A）は不足し、単線2.0mm（24 A）が"
                    "表の範囲で足りる最小の太さになります。",
                    ["表の値は、内線規程の許容電流表（周囲温度30℃以下）として一般に知られる値を"
                     "抜粋したものです。VVケーブル3心以下は単線1.6mm 19 A・2.0mm 24 A・2.6mm 33 A・"
                     "3.2mm 43 A、より線5.5mm² 34 A・8mm² 42 A・14mm² 61 A・22mm² 80 A。"
                     "IV等のがいし引きは単線1.6mm 27 A・2.0mm 35 A・2.6mm 48 A・3.2mm 62 A、"
                     "より線2mm² 27 A・3.5mm² 37 A・5.5mm² 49 A・8mm² 61 A・14mm² 88 A・"
                     "22mm² 115 A・38mm² 162 Aです。",
                     "許容電流は、周囲温度、同じ管に入れる本数、施設方法、心数などで下がります。"
                     "基準温度の違うメーカーカタログ値とは混ぜて使わないでください。",
                     "太さの決定には、遮断器の定格、電圧降下、内線規程の最新版と現場の内規の確認が"
                     "必要です。施工の判断は電気工事士など有資格者が行ってください。"
                     "この表だけで太さを決めないでください。"],
                    js, extra)
    add("wire-ampacity", "電線許容電流早見", "IV・VVF等の許容電流表と太さ目安検索",
        "内線規程の許容電流表として一般に知られる値の抜粋（ページ内に明示）",
        "目安表です。施工判断は有資格者が規程・内規で確認してください。", b9)

    # 10 pipe-flow（配管）
    def b10(site):
        form = (inp("dia", "管の内径", "50", "mm", "number")
                + inp("vel", "流速", "1.5", "m/s", "number")
                + inp("flow", "流量（流速を求める場合）", "180", "L/min", "number")
                + btn("run", "流量と流速を計算する"))
        rows = []
        for d in (13, 20, 25, 32, 40, 50, 65, 75, 100):
            area_mm2 = 3.141592653589793 * d * d / 4
            rows.append((f"{d}", f"{area_mm2 / 100:.2f}", f"{area_mm2 * 0.06:.1f}"))
        extra = ("<h2>内径別の早見表（流速1 m/sのとき）</h2>"
                 + static_table(["内径 (mm)", "断面積 (cm²)", "流量 (L/min)"], rows))
        js = r"""
function run(){if(!pos('dia')){out('<p>管の内径に正の数を入力してください。</p>');return;}
 const area=Math.PI*Math.pow(N('dia')/1000,2)/4;
 let h='<p>断面積: <strong>'+f(area*10000)+' cm²</strong>（'+f(area,6)+' m²）</p>';
 if(N('vel')>0){const q=area*N('vel');
  h+='<p>流速 '+fmt(N('vel'))+' m/s のときの流量: <strong>'+f(q*60000)+' L/min</strong>'
   +'（'+f(q*3600)+' m³/h、'+f(q*1000)+' L/s）</p>';}
 if(N('flow')>0)h+='<p>流量 '+fmt(N('flow'))+' L/min のときの流速: <strong>'
  +f((N('flow')/60000)/area)+' m/s</strong></p>';
 out(h+'<p>式: 断面積＝π×内径²÷4、流量＝断面積×流速。結果は目安です。</p>');}
"""
        return tool(ctx, site, "配管の流量と流速を内径から計算する",
                    "管の内径と流速から流量、流量から流速を計算。断面積と早見表付き",
                    "管の内径から断面積を求め、流速から流量を、流量から流速を計算します。"
                    "内径別の早見表も載せています。",
                    form,
                    "初期値の検算例: 内径50mmでは断面積は約19.63 cm²です。流速1.5 m/sでは"
                    "流量は約176.71 L/min（約10.60 m³/h）、流量180 L/minでは流速は約1.53 m/sになります。",
                    ["内径は実内径を入力してください。呼び径（A・B表記）と実内径は、管種やスケジュール"
                     "（肉厚）によって異なります。",
                     "管内が液体で満たされ、断面平均の流速で流れる前提の計算です。"
                     "圧力損失、継手・弁の抵抗、粘度の影響は含みません。",
                     "ポンプや配管の選定には、圧力損失の計算とメーカー資料の確認が必要です。"],
                    js, extra)
    add("pipe-flow", "配管流量・流速計算", "内径・流速・流量の相互計算と早見表",
        "自前の計算式（ページ内に明示）",
        "満管・平均流速前提の目安です。圧力損失は含みません。", b10)

    return sites, desc
