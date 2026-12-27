"""Sites No.26-50 for the 100-site expansion.

register(ctx) -> (sites, desc). ctx: page/esc/load_snap/snap_note from build.py.
All calculators run in the browser; fixed tables are hand-made in this file.
"""
import json, math
from sites100_common import calc_site, list_site, table, search_box, table_with_id, esc
import evergreen

J = ("const $=id=>document.getElementById(id),num=id=>parseFloat($(id).value)||0,"
     "fmt=n=>Math.round(n).toLocaleString('ja-JP');")


def _inp(id_, label, value, step="any", min_=None):
    m = f' min="{min_}"' if min_ is not None else ""
    return (f'<label for="{id_}">{label}</label> '
            f'<input id="{id_}" type="number" value="{value}" step="{step}"{m}> ')


# ---------------- 26 party-drinks ----------------
def build_party(ctx, site):
    adults, kids, hours = 8, 2, 3
    drink_ml = (adults * 500 + kids * 300) * hours
    beer = math.ceil(adults * 0.6 * 500 * hours / 350)
    soft = math.ceil((adults * 0.4 * 500 + kids * 300) * hours / 500)
    food_kg = (adults * 450 + kids * 250) / 1000
    ice = math.ceil(drink_ml / 1000 * 0.3 * 2) / 2
    form = ("<p>" + _inp("pd-a", "大人（人）", adults, "1", 0) + _inp("pd-k", "子ども（人）", kids, "1", 0)
            + _inp("pd-h", "時間（時間）", hours, "0.5", 0)
            + _inp("pd-r", "大人の飲酒割合（%）", 60, "5", 0)
            + '<button onclick="calcParty()">量を計算する</button></p>')
    js = J + """
function calcParty(){const a=num('pd-a'),k=num('pd-k'),h=num('pd-h'),r=Math.min(100,Math.max(0,num('pd-r')))/100;
 const beer=Math.ceil(a*r*500*h/350),soft=Math.ceil((a*(1-r)*500+k*300)*h/500);
 const food=(a*450+k*250)/1000,ice=Math.ceil((a*500+k*300)*h/1000*0.3*2)/2;
 $('party-r').textContent=`ビール350ml缶換算 約${beer}本 / ソフトドリンク500ml 約${soft}本 / 料理 約${food.toFixed(1)}kg / 氷 約${ice.toFixed(1)}kg（予備は別途）`;}
"""
    return calc_site(ctx, site, "人数と時間から飲み会・パーティーの飲食量を計算",
        "人数・時間・飲酒割合からドリンク本数、料理の重さ、氷の量の目安を計算",
        "飲み会やホームパーティーの買い出し量の目安を、人数と時間から計算します。"
        "飲み物の種類をビール缶とソフトドリンクに換算して表示します。",
        form, "party-r",
        f"大人{adults}人・子ども{kids}人・{hours}時間・飲酒割合60%なら、ビール350ml缶換算約{beer}本、"
        f"ソフトドリンク500ml約{soft}本、料理約{food_kg:.1f}kg、氷約{ice:.1f}kgです。",
        ["飲み物は大人1人1時間あたり500ml、子ども300mlとして計算しています（自前の目安）。",
         "料理は大人450g・子ども250g（前菜から主食まで含む総量の目安）、氷は飲み物量の3割として計算しています。",
         "季節・料理の品数・参加者の好みで量は変わります。余りやすいものは少なめから調整してください。",
         "お酒の量の判断は行いません。飲酒は20歳になってから、体調と場のルールに合わせてください。"],
        js)


# ---------------- 27 world-clock ----------------
CITIES = [("東京", "Asia/Tokyo"), ("ソウル", "Asia/Seoul"), ("北京・上海", "Asia/Shanghai"),
          ("台北", "Asia/Taipei"), ("バンコク", "Asia/Bangkok"), ("デリー", "Asia/Kolkata"),
          ("ドバイ", "Asia/Dubai"), ("ロンドン", "Europe/London"), ("パリ・ベルリン", "Europe/Paris"),
          ("ニューヨーク", "America/New_York"), ("シカゴ", "America/Chicago"),
          ("ロサンゼルス", "America/Los_Angeles"), ("シドニー", "Australia/Sydney"),
          ("オークランド", "Pacific/Auckland"), ("ホノルル", "Pacific/Honolulu")]


def build_world_clock(ctx, site):
    opts = "".join(f'<option value="{tz}">{esc(name)}</option>' for name, tz in CITIES)
    form = (f'<p><label for="wc-dt">基準日時</label> <input id="wc-dt" type="datetime-local"> '
            f'<label for="wc-tz">基準の都市</label> <select id="wc-tz">{opts}</select> '
            '<button onclick="calcClock()">各都市の時刻を表示</button></p>'
            '<div class="twrap"><table id="wc-table"><tr><th>都市</th><th>現地時刻</th><th>東京との時差</th></tr></table></div>')
    js = J + f"""
const CITIES={json.dumps(CITIES, ensure_ascii=False)};
function tzOffsetMs(date,tz){{const s=date.toLocaleString('en-US',{{timeZone:tz,hour12:false}});
 return new Date(s)-date;}}
function calcClock(){{const v=$('wc-dt').value;if(!v){{$('clock-r').textContent='日時を入力してください';return;}}
 const baseTz=$('wc-tz').value;
 const naive=new Date(v);
 const utc=new Date(naive.getTime()-tzOffsetMs(naive,baseTz));
 const tokyoOff=tzOffsetMs(utc,'Asia/Tokyo');
 let rows='<tr><th>都市</th><th>現地時刻</th><th>東京との時差</th></tr>';
 for(const [name,tz] of CITIES){{const t=utc.toLocaleString('ja-JP',{{timeZone:tz,month:'numeric',day:'numeric',weekday:'short',hour:'2-digit',minute:'2-digit',hour12:false}});
  const diff=(tzOffsetMs(utc,tz)-tokyoOff)/3600000;
  rows+=`<tr><td>${{name}}</td><td>${{t}}</td><td>${{diff===0?'±0時間':(diff>0?'+':'')+diff+'時間'}}</td></tr>`;}}
 $('wc-table').innerHTML=rows;
 $('clock-r').textContent='基準日時を各都市の現地時刻に換算しました（夏時間はブラウザの時刻情報で判定）。';}}
"""
    return calc_site(ctx, site, "時差計算・世界時計（会議時間の調整に）",
        "基準日時と都市を選ぶと主要都市の現地時刻と東京との時差を一覧表示",
        "海外との会議時間の調整に使える時差計算です。基準日時とその都市を選ぶと、"
        "主要15都市の現地時刻を一覧表示します。",
        form, "clock-r",
        "東京の2026年1月1日12:00は、ロンドン同日03:00（東京比-9時間）、ニューヨーク前日22:00（東京比-14時間）、"
        "ロサンゼルス前日19:00（東京比-17時間）、シドニー同日14:00（東京比+2時間、夏時間中）です。",
        ["時刻換算と夏時間の判定はブラウザ標準の時刻情報（Intl）を使っています。",
         "夏時間の開始・終了日は国ごとに異なり、法改正で変わる場合があります。重要な予定は相手先でも確認してください。",
         "表示は分単位です。日付が前後する都市は月日もあわせて確認してください。"],
        js)


# ---------------- 28 image-print-size ----------------
def build_image_print(ctx, site):
    w, h, dpi = 3000, 2000, 300
    cm_w, cm_h = w / dpi * 2.54, h / dpi * 2.54
    a4 = (round(210 / 25.4 * 300), round(297 / 25.4 * 300))
    lban = (round(89 / 25.4 * 300), round(127 / 25.4 * 300))
    rows = [(name, f"{mm_w}×{mm_h}mm",
             f"{round(mm_w/25.4*150):,}×{round(mm_h/25.4*150):,}px",
             f"{round(mm_w/25.4*300):,}×{round(mm_h/25.4*300):,}px")
            for name, mm_w, mm_h in [("L判", 89, 127), ("2L判", 127, 178), ("A5", 148, 210),
                                     ("A4", 210, 297), ("A3", 297, 420), ("B5", 182, 257), ("B4", 257, 364)]]
    form = ("<p>" + _inp("ip-w", "画像の横（px）", w, "1", 1) + _inp("ip-h", "縦（px）", h, "1", 1)
            + _inp("ip-d", "解像度（dpi）", dpi, "1", 1)
            + '<button onclick="calcImg()">印刷サイズを計算する</button></p>'
            + "<h2>用紙別に必要なピクセル数</h2>"
            + table(["用紙", "寸法", "150dpi", "300dpi"], [[esc(c) for c in r] for r in rows]))
    js = J + """
function calcImg(){const w=num('ip-w'),h=num('ip-h'),d=num('ip-d')||300;
 $('img-r').textContent=`${d}dpiで約${(w/d*2.54).toFixed(1)}×${(h/d*2.54).toFixed(1)}cm / ${(w*h/1e6).toFixed(1)}メガピクセル / A4(300dpi)必要pxの${Math.round(w/2480*100)}%（横）`;}
"""
    return calc_site(ctx, site, "画像のピクセル数と印刷サイズ・dpi換算",
        "ピクセル数とdpiから印刷できる大きさ、用紙別に必要なピクセル数を計算",
        "写真や画像が何cmまで印刷できるか、ピクセル数と解像度（dpi）から計算します。"
        "L判・A4など用紙別に必要なピクセル数の早見表も付けています。",
        form, "img-r",
        f"{w:,}×{h:,}pxを{dpi}dpiで印刷すると約{cm_w:.1f}×{cm_h:.1f}cmです。"
        f"A4を300dpiで印刷するには約{a4[0]:,}×{a4[1]:,}px、L判は約{lban[0]:,}×{lban[1]:,}pxが目安です。",
        ["1インチ=25.4mmとして換算しています。必要px=用紙のmm÷25.4×dpi（四捨五入）。",
         "300dpiは写真印刷の一般的な目安、150dpiは離れて見るポスター等の目安です。仕上がりは印刷機・用紙・画像の内容で変わります。",
         "画像の縦横比と用紙の縦横比が違う場合、余白やトリミングが発生します。"],
        js)


# ---------------- 29 paper-envelope ----------------
PAPERS = [("A3", 297, 420), ("A4", 210, 297), ("A5", 148, 210), ("A6", 105, 148),
          ("B4", 257, 364), ("B5", 182, 257), ("B6", 128, 182), ("はがき", 100, 148),
          ("L判写真", 89, 127), ("名刺（日本）", 55, 91)]
ENVELOPES = [("長形3号", 120, 235), ("長形4号", 90, 205), ("角形2号", 240, 332),
             ("角形3号", 216, 277), ("角形6号", 162, 229), ("洋形2号", 114, 162),
             ("洋形3号", 98, 148), ("洋形4号", 105, 235)]


def build_paper(ctx, site):
    paper_opts = "".join(f'<option value="{w}x{h}">{name}（{w}×{h}mm）</option>' for name, w, h in PAPERS)
    env_opts = "".join(f'<option value="{w}x{h}">{name}（{w}×{h}mm）</option>' for name, w, h in ENVELOPES)
    rows = [[esc(n), f"{w}×{h}mm"] for n, w, h in PAPERS] + [[esc(n), f"{w}×{h}mm"] for n, w, h in ENVELOPES]
    form = (f'<p><label for="pe-p">入れる紙</label> <select id="pe-p">{paper_opts}</select> '
            f'<label for="pe-f">折り方</label> <select id="pe-f">'
            '<option value="1">折らない</option><option value="2">二つ折り</option>'
            '<option value="3" selected>三つ折り</option></select> '
            f'<label for="pe-e">封筒</label> <select id="pe-e">{env_opts}</select> '
            '<button onclick="calcPaper()">入るか確認する</button></p>'
            + "<h2>紙・封筒サイズ早見表</h2>" + table(["種類", "寸法（短辺×長辺）"], rows))
    js = J + """
function calcPaper(){const [pw,ph]=$('pe-p').value.split('x').map(Number);
 const [ew,eh]=$('pe-e').value.split('x').map(Number),f=parseInt($('pe-f').value);
 const fw=pw,fh=Math.ceil(ph/f);
 const fits=(fw<=ew-4&&fh<=eh-4)||(fh<=ew-4&&fw<=eh-4);
 $('paper-r').textContent=`折った後の大きさ約${fw}×${fh}mm。封筒${ew}×${eh}mmに${fits?'入る見込みです（余白4mmで判定）':'入らない見込みです'}。`;}
"""
    return calc_site(ctx, site, "紙・封筒サイズ早見と封入チェック",
        "A判・B判・封筒の寸法早見表と、折った紙が封筒に入るかの確認",
        "A判・B判・はがき・封筒の寸法早見表です。紙と折り方と封筒を選ぶと、封入できるかを確認できます。",
        form, "paper-r",
        "A4（210×297mm）を三つ折りすると約210×99mmとなり、長形3号（120×235mm）に入ります。"
        "A4を折らずに入れる場合は角形2号（240×332mm）が目安です。",
        ["A判・B判はJIS規格の寸法、封筒は一般に流通する規格寸法です。メーカーにより数mm差があります。",
         "封入判定は封筒の内寸から余白4mmを引いて計算しています。厚みのある同封物は別途確認してください。",
         "郵便料金・定形郵便の条件は日本郵便の公式案内を確認してください。"],
        js)


# ---------------- 30 qr-code (hand-written QR encoder, byte mode / EC-M / v1-10) ----------------
QR_JS = r"""
// Hand-written QR encoder: byte mode, error-correction level M, versions 1-10,
// fixed mask 0 (mask choice is an optimisation; any mask is readable when the
// format bits name it). No external library, no network.
const QR_TBL={1:[26,10,[[1,16]]],2:[44,16,[[1,28]]],3:[70,26,[[1,44]]],4:[100,18,[[2,32]]],
5:[134,24,[[2,43]]],6:[172,16,[[4,27]]],7:[196,18,[[4,31]]],8:[242,22,[[2,38],[2,39]]],
9:[292,22,[[3,36],[2,37]]],10:[346,26,[[4,43],[1,44]]]};
const QR_ALIGN={1:[],2:[6,18],3:[6,22],4:[6,26],5:[6,30],6:[6,34],7:[6,22,38],8:[6,24,42],9:[6,26,46],10:[6,28,50]};
const QR_REM={1:0,2:7,3:7,4:7,5:7,6:7,7:0,8:0,9:0,10:0};
const GF_EXP=new Array(512),GF_LOG=new Array(256);
(function(){let x=1;for(let i=0;i<255;i++){GF_EXP[i]=x;GF_LOG[x]=i;x<<=1;if(x&0x100)x^=0x11d;}
 for(let i=255;i<512;i++)GF_EXP[i]=GF_EXP[i-255];})();
function gfMul(a,b){return(a&&b)?GF_EXP[GF_LOG[a]+GF_LOG[b]]:0;}
function rsDivisor(deg){const r=new Array(deg).fill(0);r[deg-1]=1;let root=1;
 for(let i=0;i<deg;i++){for(let j=0;j<r.length;j++){r[j]=gfMul(r[j],root);
  if(j+1<r.length)r[j]^=r[j+1];}root=gfMul(root,2);}return r;}
function rsRemainder(data,div){const r=new Array(div.length).fill(0);
 for(const b of data){const f=b^r.shift();r.push(0);
  for(let i=0;i<div.length;i++)r[i]^=gfMul(div[i],f);}return r;}
function qrDataCodewords(bytes,ver,totalData){
 const bits=[];const push=(v,n)=>{for(let i=n-1;i>=0;i--)bits.push((v>>>i)&1);};
 push(0x4,4);push(bytes.length,ver<=9?8:16);
 for(const b of bytes)push(b,8);
 const cap=totalData*8;
 for(let i=0;i<4&&bits.length<cap;i++)bits.push(0);
 while(bits.length%8)bits.push(0);
 for(let pad=0xec;bits.length<cap;pad^=0xec^0x11)push(pad,8);
 const out=[];for(let i=0;i<bits.length;i+=8){let v=0;
  for(let j=0;j<8;j++)v=(v<<1)|bits[i+j];out.push(v);}return out;}
function qrEncode(text){
 const bytes=Array.from(new TextEncoder().encode(text));
 let ver=0,totalData=0;
 for(let v=1;v<=10;v++){const td=QR_TBL[v][2].reduce((s,[n,d])=>s+n*d,0);
  const need=4+(v<=9?8:16)+bytes.length*8;
  if(need<=td*8){ver=v;totalData=td;break;}}
 if(!ver)return null;
 const data=qrDataCodewords(bytes,ver,totalData);
 const [total,eccLen,groups]=QR_TBL[ver];
 const div=rsDivisor(eccLen),blocks=[];let k=0;
 for(const [n,dlen] of groups)for(let i=0;i<n;i++){
  const block=data.slice(k,k+dlen);k+=dlen;
  blocks.push([block,rsRemainder(block,div)]);}
 const result=[];
 const maxData=Math.max(...blocks.map(b=>b[0].length));
 for(let i=0;i<maxData;i++)for(const b of blocks)if(i<b[0].length)result.push(b[0][i]);
 for(let i=0;i<eccLen;i++)for(const b of blocks)result.push(b[1][i]);
 // matrix
 const size=ver*4+17;
 const mod=Array.from({length:size},()=>new Array(size).fill(false));
 const fn=Array.from({length:size},()=>new Array(size).fill(false));
 const setF=(x,y,v)=>{if(0<=x&&x<size&&0<=y&&y<size){mod[y][x]=!!v;fn[y][x]=true;}};
 for(let i=0;i<size;i++){setF(6,i,i%2===0);setF(i,6,i%2===0);}
 const finder=(cx,cy)=>{for(let dy=-4;dy<=4;dy++)for(let dx=-4;dx<=4;dx++){
   const d=Math.max(Math.abs(dx),Math.abs(dy));
   setF(cx+dx,cy+dy,d!==2&&d!==4);}};
 finder(3,3);finder(size-4,3);finder(3,size-4);
 const align=QR_ALIGN[ver];
 for(let i=0;i<align.length;i++)for(let j=0;j<align.length;j++){
  if((i===0&&j===0)||(i===0&&j===align.length-1)||(i===align.length-1&&j===0))continue;
  const cx=align[j],cy=align[i];
  for(let dy=-2;dy<=2;dy++)for(let dx=-2;dx<=2;dx++)
   setF(cx+dx,cy+dy,Math.max(Math.abs(dx),Math.abs(dy))!==1);}
 const drawFormat=mask=>{
  const data5=(0<<3)|mask;let rem=data5;
  for(let i=0;i<10;i++)rem=(rem<<1)^(((rem>>>9)&1)*0x537);
  const bits=((data5<<10)|(rem&0x3ff))^0x5412;
  const bit=i=>((bits>>>i)&1)!==0;
  for(let i=0;i<=5;i++)setF(8,i,bit(i));
  setF(8,7,bit(6));setF(8,8,bit(7));setF(7,8,bit(8));
  for(let i=9;i<15;i++)setF(14-i,8,bit(i));
  for(let i=0;i<8;i++)setF(size-1-i,8,bit(i));
  for(let i=8;i<15;i++)setF(8,size-15+i,bit(i));
  setF(8,size-8,true);};
 drawFormat(0);
 if(ver>=7){let rem=ver;
  for(let i=0;i<12;i++)rem=(rem<<1)^(((rem>>>11)&1)*0x1f25);
  const bits=(ver<<12)|(rem&0xfff);
  for(let i=0;i<18;i++){const b=((bits>>>i)&1)!==0;
   setF(size-11+(i%3),Math.floor(i/3),b);
   setF(Math.floor(i/3),size-11+(i%3),b);}}
 // place data bits (mask 0: invert where (x+y) even)
 const allBits=[];
 for(const b of result)for(let i=7;i>=0;i--)allBits.push((b>>>i)&1);
 for(let i=0;i<QR_REM[ver];i++)allBits.push(0);
 let idx=0;
 for(let right=size-1;right>=1;right-=2){
  if(right===6)right=5;
  for(let vert=0;vert<size;vert++)for(let j=0;j<2;j++){
   const x=right-j,up=((right+1)&2)===0,y=up?size-1-vert:vert;
   if(!fn[y][x]&&idx<allBits.length){
    let v=allBits[idx++]===1;
    if((x+y)%2===0)v=!v;
    mod[y][x]=v;}}}
 return {size:mod.length,modules:mod,version:ver,bytes:bytes.length};
}
function makeQr(){const text=document.getElementById('qr-t').value;
 const out=document.getElementById('qr-r'),cv=document.getElementById('qr-cv');
 if(!text){out.textContent='テキストを入力してください';return;}
 const qr=qrEncode(text);
 if(!qr){out.textContent='長すぎます（誤り訂正M・最大版10ではUTF-8で約213バイトまで）。短くしてください。';return;}
 const scale=8,quiet=4,dim=(qr.size+quiet*2)*scale;
 cv.width=dim;cv.height=dim;
 const g=cv.getContext('2d');g.fillStyle='#fff';g.fillRect(0,0,dim,dim);g.fillStyle='#000';
 for(let y=0;y<qr.size;y++)for(let x=0;x<qr.size;x++)
  if(qr.modules[y][x])g.fillRect((x+quiet)*scale,(y+quiet)*scale,scale,scale);
 const link=document.getElementById('qr-dl');
 link.href=cv.toDataURL('image/png');link.style.display='inline';
 out.textContent=`生成しました（版${qr.version}・${qr.size}×${qr.size}モジュール・UTF-8 ${qr.bytes}バイト）。読み取りテストをしてから使ってください。`;}
function qrCapacity(){const t=document.getElementById('qr-t').value;
 const n=new TextEncoder().encode(t).length;
 document.getElementById('qr-cap').textContent=
  `現在の入力はUTF-8で${n}バイトです（上限の目安213バイト）。`;}
"""


def build_qr(ctx, site):
    caps = []
    for v in range(1, 11):
        groups = {1: [(1, 16)], 2: [(1, 28)], 3: [(1, 44)], 4: [(2, 32)], 5: [(2, 43)],
                  6: [(4, 27)], 7: [(4, 31)], 8: [(2, 38), (2, 39)], 9: [(3, 36), (2, 37)],
                  10: [(4, 43), (1, 44)]}[v]
        td = sum(n * d for n, d in groups)
        cap = (td * 8 - 4 - (8 if v <= 9 else 16)) // 8
        caps.append((f"版{v}", f"{v*4+17}×{v*4+17}", f"{cap}バイト"))
    form = ('<p><label for="qr-t">QRコードにするテキスト・URL</label><br>'
            '<textarea id="qr-t" rows="3" cols="50" style="max-width:100%" '
            'oninput="qrCapacity()">https://kurashidatalab.com/</textarea></p>'
            '<p id="qr-cap"></p>'
            '<p><button onclick="makeQr()">QRコードを生成する</button> '
            '<a id="qr-dl" download="qrcode.png" style="display:none">PNGを保存</a></p>'
            '<p><canvas id="qr-cv" width="232" height="232" aria-label="生成したQRコード"></canvas></p>'
            + "<h2>容量早見（バイトモード・誤り訂正レベルM）</h2>"
            + table(["型番", "モジュール数", "入るバイト数"], [[esc(c) for c in r] for r in caps]))
    return calc_site(ctx, site, "QRコード生成（ブラウザ内・送信なし）",
        "テキストやURLからQRコードをブラウザ内で生成。容量早見表付き",
        "テキストやURLをQRコードに変換します。生成処理はこのページ内の自前実装で完結し、"
        "入力内容は送信されません。外部ライブラリも読み込んでいません。",
        form, "qr-r",
        "「https://kurashidatalab.com/」は27バイトで、版3（29×29モジュール、容量42バイト）に収まります。"
        "日本語はUTF-8で1文字3バイト程度になるため、文字数ではなくバイト数で容量を数えます。",
        ["方式: バイトモード・誤り訂正レベルM・型番1〜10を自動選択・マスクは固定（形式情報に明記されるため読み取り可）。",
         "上限はUTF-8で213バイトです。それより長い内容は短縮URL等で短くしてください。",
         "生成後はスマートフォン等で実際に読み取れるか確認してから印刷・配布してください。",
         "QRコードはデンソーウェーブ株式会社の登録商標です。"],
        QR_JS)


# ---------------- 31 password-gen ----------------
def build_password(ctx, site):
    entropy = 16 * math.log2(26 + 26 + 10)
    form = ("<p>" + _inp("pw-l", "長さ（文字）", 16, "1", 4) + _inp("pw-n", "個数", 5, "1", 1)
            + '<label for="pw-sym">記号を含める</label> <input id="pw-sym" type="checkbox"> '
            + '<label for="pw-amb">紛らわしい文字（l,1,O,0等）を除く</label> <input id="pw-amb" type="checkbox" checked> '
            + '<button onclick="genPw()">パスワードを生成する</button></p>'
            + '<p><button onclick="genUser()">ユーザー名候補を生成する</button></p>'
            + '<div id="pw-out"></div>')
    js = J + """
function randInt(n){const a=new Uint32Array(1);const limit=Math.floor(4294967296/n)*n;
 do{crypto.getRandomValues(a);}while(a[0]>=limit);return a[0]%n;}
function genPw(){let chars='abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789';
 if(!$('pw-amb').checked)chars='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
 if($('pw-sym').checked)chars+='!#$%&*+-=?@_';
 const len=Math.min(128,Math.max(4,parseInt($('pw-l').value)||16));
 const count=Math.min(50,Math.max(1,parseInt($('pw-n').value)||5));
 const lines=[];
 for(let i=0;i<count;i++){let s='';for(let j=0;j<len;j++)s+=chars[randInt(chars.length)];lines.push(s);}
 const bits=(len*Math.log2(chars.length)).toFixed(0);
 $('pw-out').innerHTML='<pre>'+lines.join('\\n')+'</pre>';
 $('pw-r').textContent=`文字種${chars.length}種・${len}文字で、組み合わせの大きさは約2の${bits}乗通りです。`;}
function genUser(){const a=['ao','sora','hana','yuki','kaze','umi','mori','hoshi','tsuki','ame','haru','natsu','aki','fuyu','kawa','yama'];
 const b=['lab','note','works','base','log','room','field','craft','days','line'];
 const lines=[];for(let i=0;i<5;i++)lines.push(a[randInt(a.length)]+'_'+b[randInt(b.length)]+randInt(100));
 $('pw-out').innerHTML='<pre>'+lines.join('\\n')+'</pre>';
 $('pw-r').textContent='ユーザー名候補を生成しました。利用可否は各サービスで確認してください。';}
"""
    return calc_site(ctx, site, "パスワード・ユーザー名生成（送信なし）",
        "ブラウザの暗号用乱数でパスワードとユーザー名候補を生成",
        "パスワードとユーザー名候補を生成します。乱数はブラウザの暗号用乱数"
        "（crypto.getRandomValues）を使い、生成結果は送信されません。",
        form, "pw-r",
        f"英大小文字と数字62種から16文字を選ぶ場合、組み合わせは2の約{entropy:.0f}乗通りです。"
        "長くするほど組み合わせは増えます。",
        ["生成はブラウザ内で完結し、結果は送信・保存されません。ページを閉じると表示も消えます。",
         "同じパスワードを複数のサービスで使い回さないでください。保管はパスワード管理ツールの利用を検討してください。",
         "サービスごとに使える文字種・長さの制限があります。登録画面の条件を確認してください。"],
        js)


# ---------------- 32 color-code ----------------
def build_color(ctx, site):
    form = ('<p><label for="cc-a">色1（#RRGGBB）</label> <input id="cc-a" value="#336699" size="9"> '
            '<label for="cc-b">色2（背景など）</label> <input id="cc-b" value="#FFFFFF" size="9"> '
            '<button onclick="calcColor()">変換・コントラスト比を計算</button></p>'
            '<p><span id="cc-sw-a" style="display:inline-block;width:3rem;height:2rem;border:1px solid #888"></span> '
            '<span id="cc-sw-b" style="display:inline-block;width:3rem;height:2rem;border:1px solid #888"></span></p>')
    js = J + """
function parseHex(s){s=s.trim().replace(/^#/,'');
 if(/^[0-9a-fA-F]{3}$/.test(s))s=s.split('').map(c=>c+c).join('');
 if(!/^[0-9a-fA-F]{6}$/.test(s))return null;
 return [0,2,4].map(i=>parseInt(s.slice(i,i+2),16));}
function toHsl(r,g,b){r/=255;g/=255;b/=255;const mx=Math.max(r,g,b),mn=Math.min(r,g,b);
 let h=0;const l=(mx+mn)/2,d=mx-mn;
 if(d){if(mx===r)h=((g-b)/d)%6;else if(mx===g)h=(b-r)/d+2;else h=(r-g)/d+4;h*=60;if(h<0)h+=360;}
 const s=d?d/(1-Math.abs(2*l-1)):0;
 return [Math.round(h),Math.round(s*100),Math.round(l*100)];}
function luminance(rgb){const f=c=>{c/=255;return c<=0.03928?c/12.92:Math.pow((c+0.055)/1.055,2.4);};
 return 0.2126*f(rgb[0])+0.7152*f(rgb[1])+0.0722*f(rgb[2]);}
function calcColor(){const a=parseHex($('cc-a').value),b=parseHex($('cc-b').value);
 if(!a||!b){$('color-r').textContent='#RRGGBB形式で入力してください';return;}
 const hsl=toHsl(...a),la=luminance(a),lb=luminance(b);
 const ratio=(Math.max(la,lb)+0.05)/(Math.min(la,lb)+0.05);
 $('cc-sw-a').style.background=`rgb(${a.join(',')})`;
 $('cc-sw-b').style.background=`rgb(${b.join(',')})`;
 $('color-r').textContent=`色1 RGB(${a.join(', ')}) / HSL(${hsl[0]}, ${hsl[1]}%, ${hsl[2]}%) / 色2とのコントラスト比 ${ratio.toFixed(2)}:1`;}
"""
    return calc_site(ctx, site, "カラーコード変換・コントラスト比計算",
        "HEX・RGB・HSL変換と、2色のコントラスト比（WCAG式）を計算",
        "カラーコード（#RRGGBB）をRGB・HSLに変換し、2色のコントラスト比を計算します。"
        "文字色と背景色の組み合わせ確認に使えます。",
        form, "color-r",
        "#336699はRGB(51, 102, 153)、HSL(210, 50%, 40%)です。白（#FFFFFF）とのコントラスト比は約6.00:1、"
        "黒との比は約3.50:1です。",
        ["コントラスト比はWCAGの相対輝度式で計算しています（比は1:1〜21:1）。",
         "WCAGでは通常の文字で4.5:1、大きな文字で3:1が目安とされています。達成を保証するものではありません。",
         "画面の表示色は端末・設定で変わります。印刷物の色はCMYK変換と色校正を別途確認してください。"],
        js)


# ---------------- 33 json-base64 ----------------
def build_json_b64(ctx, site):
    form = ('<p><label for="jb-t">テキスト</label><br>'
            '<textarea id="jb-t" rows="8" cols="60" style="max-width:100%">{"name":"sample","values":[1,2,3]}</textarea></p>'
            '<p><button onclick="jbFormat()">JSONを整形</button> '
            '<button onclick="jbMinify()">JSONを圧縮</button> '
            '<button onclick="jbEnc()">Base64に変換</button> '
            '<button onclick="jbDec()">Base64から戻す</button></p>')
    js = J + """
function jbShow(msg){$('jb-r').textContent=msg;}
function jbFormat(){try{const o=JSON.parse($('jb-t').value);
 $('jb-t').value=JSON.stringify(o,null,2);jbShow('JSONとして正しい形式です。整形しました。');}
 catch(e){jbShow('JSONの解析エラー: '+e.message);}}
function jbMinify(){try{const o=JSON.parse($('jb-t').value);
 $('jb-t').value=JSON.stringify(o);jbShow('圧縮しました（'+$('jb-t').value.length+'文字）。');}
 catch(e){jbShow('JSONの解析エラー: '+e.message);}}
function jbEnc(){const bytes=new TextEncoder().encode($('jb-t').value);
 let bin='';for(let i=0;i<bytes.length;i+=8192)
  bin+=String.fromCharCode(...bytes.subarray(i,i+8192));
 $('jb-t').value=btoa(bin);jbShow('Base64に変換しました。');}
function jbDec(){try{const bin=atob($('jb-t').value.trim());
 const bytes=Uint8Array.from(bin,c=>c.charCodeAt(0));
 $('jb-t').value=new TextDecoder().decode(bytes);jbShow('Base64から戻しました。');}
 catch(e){jbShow('Base64として読み取れませんでした。');}}
"""
    return calc_site(ctx, site, "JSON整形・検証とBase64変換",
        "JSONの整形・圧縮・構文チェックと、UTF-8対応のBase64変換",
        "JSONの整形・圧縮・構文チェックと、テキストとBase64の相互変換を行います。"
        "日本語を含むテキストもUTF-8で変換します。入力は送信されません。",
        form, "jb-r",
        "「こんにちは」をUTF-8でBase64に変換すると「44GT44KT44Gr44Gh44Gv」です。"
        "Base64は暗号化ではなく、誰でも元の文字列に戻せる符号化です。",
        ["JSON整形は2スペースインデントです。キーの順序は入力の順序を保ちます。",
         "Base64変換はUTF-8バイト列に対して行います。改行を含むBase64の復号は、改行を取り除いてから行ってください。",
         "機密情報を含むテキストを貼る場合も送信はされませんが、画面共有中などは表示に注意してください。"],
        js)


# ---------------- 34 regex-tester ----------------
def build_regex(ctx, site):
    form = ('<p><label for="rx-p">正規表現パターン</label> '
            '<input id="rx-p" value="\\d{4}-\\d{2}-\\d{2}" size="30"> '
            '<label for="rx-f">フラグ（g,i,m等）</label> <input id="rx-f" value="g" size="6"></p>'
            '<p><label for="rx-t">テスト文字列</label><br>'
            '<textarea id="rx-t" rows="5" cols="60" style="max-width:100%">'
            '締切は2026-12-31、開始は2027-01-05です。</textarea></p>'
            '<p><label for="rx-rep">置換文字列（$1等）</label> <input id="rx-rep" value="" size="20"> '
            '<button onclick="testRegex()">マッチを確認する</button></p>'
            '<pre id="rx-out"></pre>')
    js = J + r"""
function testRegex(){let re;const flags=$('rx-f').value.replace(/[^gimsuy]/g,'');
 try{re=new RegExp($('rx-p').value,flags.includes('g')?flags:flags+'g');}
 catch(e){$('rx-r').textContent='パターンのエラー: '+e.message;$('rx-out').textContent='';return;}
 const text=$('rx-t').value,lines=[];let m,count=0;
 while((m=re.exec(text))!==null){count++;
  lines.push(`${count}. 「${m[0]}」（位置${m.index}）`+
   (m.length>1?' グループ: '+m.slice(1).map(g=>g===undefined?'(なし)':g).join(' / '):''));
  if(m[0]==='')re.lastIndex++;
  if(count>=200){lines.push('（200件で打ち切り）');break;}}
 let msg=`${count}件マッチしました。`;
 if($('rx-rep').value){const replaced=text.replace(re,$('rx-rep').value);
  lines.push('置換結果: '+replaced);}
 $('rx-r').textContent=msg;$('rx-out').textContent=lines.join('\n');}
"""
    return calc_site(ctx, site, "正規表現テスター（マッチ・置換確認）",
        "正規表現パターンのマッチ箇所・キャプチャグループ・置換結果を確認",
        "正規表現のパターンをテスト文字列に当て、マッチした箇所とキャプチャグループを表示します。"
        "ブラウザ標準のRegExpを使うため、JavaScriptの正規表現仕様で判定します。",
        form, "rx-r",
        r"パターン「\d{4}-\d{2}-\d{2}」は「締切は2026-12-31、開始は2027-01-05です。」に2件マッチします。",
        ["判定はJavaScriptのRegExp仕様です。Python・PHP等とは記法が一部異なります。",
         "マッチ表示は最大200件までです。極端に重いパターンはブラウザが遅くなる場合があります。",
         "入力した文字列は送信されません。"],
        js)


# ---------------- 35 furusato-tax ----------------
def _salary_deduction(income):
    if income <= 1_625_000: return 550_000
    if income <= 1_800_000: return income * 0.4 - 100_000
    if income <= 3_600_000: return income * 0.3 + 80_000
    if income <= 6_600_000: return income * 0.2 + 440_000
    if income <= 8_500_000: return income * 0.1 + 1_100_000
    return 1_950_000


def _furusato_limit(income, spouse, dependents, social_rate=0.14):
    salary_income = max(0, income - _salary_deduction(income))
    social = income * social_rate
    taxable_it = max(0, salary_income - social - 480_000
                     - (380_000 if spouse else 0) - 380_000 * dependents)
    taxable_rt = max(0, salary_income - social - 430_000
                     - (330_000 if spouse else 0) - 330_000 * dependents)
    brackets = [(1_950_000, .05), (3_300_000, .10), (6_950_000, .20), (9_000_000, .23),
                (18_000_000, .33), (40_000_000, .40), (float("inf"), .45)]
    rate = next(r for lim, r in brackets if taxable_it <= lim)
    levy = taxable_rt * 0.10
    if levy <= 0:
        return 0, rate, levy
    return levy * 0.20 / (0.90 - rate * 1.021) + 2_000, rate, levy


def build_furusato(ctx, site):
    limit, rate, levy = _furusato_limit(5_000_000, False, 0)
    form = ("<p>" + _inp("ft-inc", "給与収入（円）", 5000000, "100000", 0)
            + '<label for="ft-sp">配偶者控除の対象がいる</label> <input id="ft-sp" type="checkbox"> '
            + _inp("ft-dep", "扶養親族（16歳以上・人）", 0, "1", 0)
            + _inp("ft-soc", "社会保険料の割合（収入比%）", 14, "1", 0)
            + '<button onclick="calcFurusato()">控除上限の目安を計算</button></p>')
    js = J + """
function salaryDeduction(x){if(x<=1625000)return 550000;
 if(x<=1800000)return x*0.4-100000;if(x<=3600000)return x*0.3+80000;
 if(x<=6600000)return x*0.2+440000;if(x<=8500000)return x*0.1+1100000;return 1950000;}
function calcFurusato(){const inc=num('ft-inc'),sp=$('ft-sp').checked,
 dep=Math.max(0,parseInt($('ft-dep').value)||0),soc=inc*num('ft-soc')/100;
 const si=Math.max(0,inc-salaryDeduction(inc));
 const tit=Math.max(0,si-soc-480000-(sp?380000:0)-380000*dep);
 const trt=Math.max(0,si-soc-430000-(sp?330000:0)-330000*dep);
 const br=[[1950000,.05],[3300000,.10],[6950000,.20],[9000000,.23],[18000000,.33],[40000000,.40],[Infinity,.45]];
 const rate=br.find(([lim])=>tit<=lim)[1],levy=trt*0.10;
 if(levy<=0){$('ft-r').textContent='この前提では住民税所得割が0円のため、控除の目安は算出できません。';return;}
 const limit=levy*0.20/(0.90-rate*1.021)+2000;
 $('ft-r').textContent=`自己負担2,000円で済む寄付額の上限の目安は約${fmt(limit)}円です（住民税所得割 約${fmt(levy)}円・所得税率${rate*100}%で試算）。`;}
"""
    return calc_site(ctx, site, "ふるさと納税 控除上限の目安（概算）",
        "給与収入と家族構成から、自己負担2,000円で済む寄付額上限の概算を計算",
        "総務省が公表している考え方に基づき、給与収入と家族構成から控除上限の目安を概算します。"
        "寄付の可否や金額を勧めるものではありません。",
        form, "ft-r",
        f"給与収入500万円・独身（配偶者控除なし）・扶養なし・社会保険料を収入の14%と仮定すると、"
        f"住民税所得割は約{levy:,.0f}円、所得税率{rate*100:.0f}%で、上限の目安は約{limit:,.0f}円です。",
        ["概算です。式は「住民税所得割額×20%÷（90%-所得税率×1.021）+2,000円」（総務省の公表式の考え方）を使っています。",
         "給与所得控除・基礎控除（所得税48万円/住民税43万円）・配偶者控除・扶養控除（16歳以上）のみを反映し、"
         "住宅ローン控除・医療費控除・調整控除・所得金額調整控除等は含みません。実際の上限は前後します。",
         "社会保険料は入力した割合で仮定しています。源泉徴収票の社会保険料等の金額に合わせて調整してください。",
         "正確な金額は自治体・税務署・勤務先の案内や確定申告の計算で確認してください。制度・控除額は法改正で変わります。"],
        js,
        extra=('<p class="notice" role="note" style="border:2px solid #b45309;background:#fffbeb;'
               'padding:12px;border-radius:8px;font-weight:bold">'
               '2026年分の控除額の改正を反映していないため、実際の上限はこれより低い場合があります。'
               '寄付の前に、公的な案内か寄付先サイトの最新の計算で確認してください</p>'))


# ---------------- 36 mortgage-calc ----------------
def _mortgage(principal, annual_rate, years):
    r, n = annual_rate / 100 / 12, years * 12
    monthly = principal / n if r == 0 else principal * r / (1 - (1 + r) ** -n)
    return monthly, monthly * n


def build_mortgage(ctx, site):
    monthly, total = _mortgage(30_000_000, 1.0, 35)
    form = ("<p>" + _inp("mg-p", "借入額（円）", 30000000, "1000000", 0)
            + _inp("mg-r", "年利（%）", 1.0, "0.1", 0)
            + _inp("mg-y", "返済期間（年）", 35, "1", 1)
            + '<button onclick="calcMortgage()">毎月返済額を計算</button></p>')
    js = J + """
function calcMortgage(){const p=num('mg-p'),r=num('mg-r')/100/12,n=Math.max(1,num('mg-y'))*12;
 const m=r===0?p/n:p*r/(1-Math.pow(1+r,-n));
 $('mg-r2').textContent=`毎月返済額 約${fmt(m)}円 / 総返済額 約${fmt(m*n)}円 / 利息分 約${fmt(m*n-p)}円（元利均等・ボーナス返済なし）`;}
"""
    return calc_site(ctx, site, "住宅ローン返済額シミュレーター（元利均等）",
        "借入額・金利・期間から毎月返済額と総返済額の概算を計算",
        "元利均等返済の毎月返済額と総返済額を概算します。金融商品の推奨や借入判断を行うものではありません。",
        form, "mg-r2",
        f"借入額3,000万円・年利1.0%・35年返済では、毎月返済額は約{monthly:,.0f}円、"
        f"総返済額は約{total:,.0f}円（利息分約{total-30_000_000:,.0f}円）です。",
        ["概算です。元利均等・毎月返済・ボーナス返済なし・金利は期間中一定として計算しています。",
         "保証料・手数料・団体信用生命保険料・繰上返済は含みません。変動金利では返済額が変わります。",
         "実際の返済額は金融機関の審査・契約条件で決まります。契約前に金融機関の返済予定表を確認してください。"],
        js, extra=evergreen.mortgage())


# ---------------- 37 wage-convert ----------------
def build_wage(ctx, site):
    hourly, hours, days = 1200, 8, 21
    monthly = hourly * hours * days
    yearly = monthly * 12
    form = ("<p>" + _inp("wg-h", "時給（円）", hourly, "10", 0)
            + _inp("wg-hr", "1日の労働時間", hours, "0.5", 0)
            + _inp("wg-d", "月の勤務日数", days, "1", 0)
            + _inp("wg-b", "賞与（月給の何か月分）", 0, "0.5", 0)
            + _inp("wg-rate", "控除率の仮定（%）", 20, "1", 0)
            + '<button onclick="calcWage()">換算する</button></p>')
    js = J + """
function calcWage(){const h=num('wg-h'),hr=num('wg-hr'),d=num('wg-d'),b=num('wg-b');
 const m=h*hr*d,y=m*12+m*b,rate=Math.min(90,Math.max(0,num('wg-rate')))/100;
 $('wg-r').textContent=`月給換算 約${fmt(m)}円 / 年収換算 約${fmt(y)}円 / 控除率${(rate*100).toFixed(0)}%と仮定した手取りの目安 月約${fmt(m*(1-rate))}円・年約${fmt(y*(1-rate))}円`;}
"""
    return calc_site(ctx, site, "時給・月給・年収の換算",
        "時給と勤務時間・日数から月給・年収換算と手取りの目安を計算",
        "時給から月給・年収への換算を、労働時間と勤務日数の前提を明示して計算します。"
        "月給から時給へ戻す場合は、月給÷（1日の時間×月の日数）で計算してください。",
        form, "wg-r",
        f"時給{hourly:,}円・1日{hours}時間・月{days}日なら月給換算は{monthly:,}円、"
        f"賞与なしの年収換算は{yearly:,}円です。控除率20%と仮定すると手取りの目安は月約{monthly*0.8:,.0f}円です。",
        ["換算は単純な掛け算です。残業代・各種手当・交通費・有給休暇の扱いは含みません。",
         "手取りは入力した控除率をそのまま掛けた仮定値です。実際の税金・社会保険料は収入・扶養・自治体等で決まるため、"
         "この数値で断定はできません。給与明細や勤務先の案内で確認してください。",
         "賞与は月給換算額に月数を掛けて加えています。支給の有無・額は勤務先の条件によります。"],
        js)


# ---------------- 38 sleep-cycle ----------------
def build_sleep(ctx, site):
    form = ('<p><label for="sl-mode">計算の向き</label> <select id="sl-mode">'
            '<option value="wake">起床時刻から就寝時刻</option>'
            '<option value="bed">就寝時刻から起床時刻</option></select> '
            '<label for="sl-t">時刻</label> <input id="sl-t" type="time" value="07:00"> '
            + _inp("sl-lat", "寝付くまでの時間（分）", 15, "5", 0)
            + '<button onclick="calcSleep()">時刻を計算する</button></p>')
    js = J + """
function fmtTime(mins){mins=((mins%1440)+1440)%1440;
 return String(Math.floor(mins/60)).padStart(2,'0')+':'+String(mins%60).padStart(2,'0');}
function calcSleep(){const v=$('sl-t').value;if(!v){$('sl-r').textContent='時刻を入力してください';return;}
 const [hh,mm]=v.split(':').map(Number),base=hh*60+mm,lat=num('sl-lat');
 const parts=[];
 for(const cycles of [6,5,4]){const span=cycles*90+lat;
  const t=$('sl-mode').value==='wake'?base-span:base+span;
  parts.push(`${cycles}周期（${(cycles*1.5).toFixed(1)}時間）: ${fmtTime(t)}`);}
 $('sl-r').textContent=($('sl-mode').value==='wake'?'就寝時刻の候補 ':'起床時刻の候補 ')+parts.join(' / ');}
"""
    return calc_site(ctx, site, "睡眠サイクルから就寝・起床時刻の目安",
        "90分周期の目安で、起床時刻から就寝時刻（またはその逆）を計算",
        "睡眠の周期を90分として、起床時刻から就寝時刻の候補（またはその逆）を計算します。"
        "時刻の目安を出すだけの計算で、健康に関する助言は行いません。",
        form, "sl-r",
        "7:00起床・寝付くまで15分なら、6周期（9時間）で21:45、5周期（7.5時間）で23:15、"
        "4周期（6時間）で0:45が就寝時刻の候補です。",
        ["周期90分は一般に紹介される目安です。実際の周期には個人差があり、同じ人でも日によって変わります。",
         "寝付くまでの時間は入力値をそのまま加えています。必要な睡眠時間の判断は行いません。",
         "眠気や体調に不安がある場合は、医療機関に相談してください。"],
        js)


# ---------------- 39 reading-pace ----------------
def build_reading(ctx, site):
    total, done, days, speed = 360, 60, 30, 20
    per_day = math.ceil((total - done) / days)
    mins = per_day / speed * 60
    form = ("<p>" + _inp("rd-total", "全体のページ数（または問題数）", total, "1", 1)
            + _inp("rd-done", "済んだ分", done, "1", 0)
            + _inp("rd-days", "残りの日数", days, "1", 1)
            + _inp("rd-speed", "1時間あたりのペース（ページ）", speed, "1", 1)
            + '<button onclick="calcReading()">1日あたりを計算</button></p>')
    js = J + """
function calcReading(){const total=num('rd-total'),done=num('rd-done'),
 days=Math.max(1,num('rd-days')),speed=Math.max(1,num('rd-speed'));
 const rest=Math.max(0,total-done),perDay=Math.ceil(rest/days);
 $('rd-r').textContent=`残り${fmt(rest)}ページ。1日あたり${perDay}ページ（1時間${speed}ページなら約${Math.ceil(perDay/speed*60)}分）で${days}日後に終わる計算です。`;}
"""
    return calc_site(ctx, site, "読書・勉強の1日あたりペース計算",
        "残りページ数と日数から、1日あたりのページ数と所要時間を計算",
        "本や参考書の残りページ数を残りの日数で割り、1日あたりのペースと所要時間を計算します。",
        form, "rd-r",
        f"全{total}ページ中{done}ページ済み、残り{days}日なら、残り{total-done}ページを1日{per_day}ページずつ進める計算です。"
        f"1時間{speed}ページのペースなら1日約{mins:.0f}分です。",
        ["1日あたりは切り上げで計算しています。休む日を作る場合は、その分を残りの日数から引いて入力してください。",
         "ページごとの難易度や復習の時間は含みません。ペースは自分の実測に合わせて調整してください。"],
        js)


# ---------------- 40 municipality-code ----------------
PREFS = [("01", "北海道", "札幌市", 522), ("02", "青森県", "青森市", 124), ("03", "岩手県", "盛岡市", 121),
         ("04", "宮城県", "仙台市", 230), ("05", "秋田県", "秋田市", 96), ("06", "山形県", "山形市", 107),
         ("07", "福島県", "福島市", 183), ("08", "茨城県", "水戸市", 287), ("09", "栃木県", "宇都宮市", 193),
         ("10", "群馬県", "前橋市", 194), ("11", "埼玉県", "さいたま市", 734), ("12", "千葉県", "千葉市", 628),
         ("13", "東京都", "新宿区", 1405), ("14", "神奈川県", "横浜市", 924), ("15", "新潟県", "新潟市", 220),
         ("16", "富山県", "富山市", 104), ("17", "石川県", "金沢市", 113), ("18", "福井県", "福井市", 77),
         ("19", "山梨県", "甲府市", 81), ("20", "長野県", "長野市", 205), ("21", "岐阜県", "岐阜市", 198),
         ("22", "静岡県", "静岡市", 363), ("23", "愛知県", "名古屋市", 754), ("24", "三重県", "津市", 177),
         ("25", "滋賀県", "大津市", 141), ("26", "京都府", "京都市", 258), ("27", "大阪府", "大阪市", 884),
         ("28", "兵庫県", "神戸市", 547), ("29", "奈良県", "奈良市", 132), ("30", "和歌山県", "和歌山市", 92),
         ("31", "鳥取県", "鳥取市", 55), ("32", "島根県", "松江市", 67), ("33", "岡山県", "岡山市", 189),
         ("34", "広島県", "広島市", 280), ("35", "山口県", "山口市", 134), ("36", "徳島県", "徳島市", 72),
         ("37", "香川県", "高松市", 95), ("38", "愛媛県", "松山市", 133), ("39", "高知県", "高知市", 69),
         ("40", "福岡県", "福岡市", 514), ("41", "佐賀県", "佐賀市", 81), ("42", "長崎県", "長崎市", 131),
         ("43", "熊本県", "熊本市", 174), ("44", "大分県", "大分市", 112), ("45", "宮崎県", "宮崎市", 107),
         ("46", "鹿児島県", "鹿児島市", 159), ("47", "沖縄県", "那覇市", 147)]
CITIES_CODE = [("01100", "札幌市", "北海道", 197), ("04100", "仙台市", "宮城県", 110),
               ("11100", "さいたま市", "埼玉県", 132), ("12100", "千葉市", "千葉県", 98),
               ("13104", "新宿区", "東京都", 35), ("14100", "横浜市", "神奈川県", 378),
               ("14130", "川崎市", "神奈川県", 154), ("14150", "相模原市", "神奈川県", 73),
               ("15100", "新潟市", "新潟県", 79), ("17201", "金沢市", "石川県", 47),
               ("20201", "長野市", "長野県", 37), ("21201", "岐阜市", "岐阜県", 40),
               ("22100", "静岡市", "静岡県", 69), ("22130", "浜松市", "静岡県", 79),
               ("23100", "名古屋市", "愛知県", 233), ("25201", "大津市", "滋賀県", 34),
               ("26100", "京都市", "京都府", 146), ("27100", "大阪市", "大阪府", 275),
               ("27140", "堺市", "大阪府", 83), ("28100", "神戸市", "兵庫県", 153),
               ("29201", "奈良市", "奈良県", 35), ("30201", "和歌山市", "和歌山県", 36),
               ("33100", "岡山市", "岡山県", 72), ("34100", "広島市", "広島県", 120),
               ("38201", "松山市", "愛媛県", 51), ("40100", "北九州市", "福岡県", 94),
               ("40130", "福岡市", "福岡県", 161), ("43100", "熊本市", "熊本県", 74),
               ("46201", "鹿児島市", "鹿児島県", 59), ("47201", "那覇市", "沖縄県", 32)]


def build_municipality(ctx, site):
    rows = [[code, esc(name), esc(cap), f"約{pop:,}万人"] for code, name, cap, pop in PREFS]
    rows += [[code, esc(name), esc(pref), f"約{pop:,}万人"] for code, name, pref, pop in CITIES_CODE]
    return list_site(ctx, site, "都道府県・市区町村コードと人口の早見",
        "47都道府県コードと主要市区町村コード、人口の概数の一覧",
        "都道府県コード（01〜47）と、政令指定都市を中心とした主要市区町村の団体コードの一覧です。"
        "コードは先頭2桁が都道府県コードになっています。市区町村は主要なもののみで、全国の市区町村を網羅したものではありません。",
        ["コード", "都道府県・市区町村", "県庁所在地・所属都道府県", "人口（概数）"], rows,
        notes=["人口は2020年国勢調査の結果をもとにした万人単位の概数です（2026年12月時点の表）。最新の人口は総務省統計局・e-Statの公表値を確認してください。",
               "団体コードは総務省の全国地方公共団体コードに基づきます。合併等でコードが変わる場合があるため、"
               "手続きに使う場合は総務省の最新一覧を確認してください。"])


# ---------------- 41 garbage-dictionary ----------------
GARBAGE = [("ペットボトル", "資源ごみ（本体）", "キャップとラベルは外してプラスチック類へ。中をすすぐのが一般的な案内"),
           ("飲料缶（アルミ・スチール）", "資源ごみ（缶）", "中をすすぐ。つぶすかどうかは自治体の案内による"),
           ("ガラスびん", "資源ごみ（びん）", "キャップを外す。割れたびんは不燃・危険ごみ扱いの自治体もある"),
           ("新聞紙・チラシ", "資源ごみ（古紙）", "ひもで束ねるのが一般的。雨の日は出さない案内も多い"),
           ("段ボール", "資源ごみ（古紙）", "テープや伝票は外す。畳んで束ねる"),
           ("牛乳パック", "資源ごみ（古紙）", "洗って開いて乾かす。内側が銀色のものは可燃扱いが多い"),
           ("食品トレイ（白色）", "資源ごみ（プラスチック）", "洗って乾かす。色付きトレイの扱いは自治体で異なる"),
           ("レジ袋・食品の袋", "プラスチック類", "汚れが落ちないものは可燃ごみ扱いの自治体もある"),
           ("生ごみ", "可燃ごみ", "水気を切る。自治体により堆肥化の案内がある"),
           ("割り箸・爪楊枝", "可燃ごみ", "先を折る・包む等の案内がある自治体もある"),
           ("衣類", "資源ごみ（古布）／可燃", "自治体で扱いが大きく異なる。汚れたものは可燃が多い"),
           ("靴・バッグ", "可燃ごみ／不燃ごみ", "素材と自治体で異なる"),
           ("傘", "不燃ごみ／粗大ごみ", "骨と布を分ける案内の自治体もある"),
           ("フライパン・鍋", "不燃ごみ（金属）", "サイズにより粗大ごみになる場合がある"),
           ("包丁・刃物", "不燃ごみ（危険）", "刃を紙等で包んで表示する案内が一般的"),
           ("割れたガラス・陶器", "不燃ごみ（危険）", "紙に包んで中身を表示する案内が一般的"),
           ("乾電池", "有害ごみ／拠点回収", "自治体の回収日・回収ボックスを確認"),
           ("蛍光灯・電球", "有害ごみ／不燃ごみ", "割らずに出す。LED電球は不燃扱いが多い"),
           ("スプレー缶", "資源ごみ（缶）／危険ごみ", "中身を使い切る。穴あけの要否は自治体の案内に従う"),
           ("カセットボンベ", "資源ごみ（缶）／危険ごみ", "中身を使い切り、火気のない場所で扱う"),
           ("ライター", "危険ごみ／可燃ごみ", "ガスを使い切ってから出す案内が一般的"),
           ("小型家電（ドライヤー等）", "不燃ごみ／小型家電回収", "自治体の回収ボックスがある場合がある"),
           ("携帯電話・スマートフォン", "小型家電回収／店舗回収", "個人情報の消去をしてから出す"),
           ("モバイルバッテリー", "拠点回収（リサイクル）", "発火の恐れがあるため可燃・不燃に混ぜない案内が一般的"),
           ("パソコン", "メーカー回収（PCリサイクル）", "自治体の粗大ごみでは扱わない場合が多い"),
           ("テレビ・冷蔵庫・洗濯機・エアコン", "家電リサイクル法の対象", "購入店・指定引取場所等で手続きする"),
           ("自転車", "粗大ごみ", "防犯登録の抹消手続きが別途必要な場合がある"),
           ("布団・マットレス", "粗大ごみ", "自治体により有料・申込制"),
           ("タイヤ", "自治体では回収不可が多い", "販売店・専門業者へ"),
           ("消火器", "自治体では回収不可が多い", "販売店・専門業者へ"),
           ("塗料・薬品", "自治体では回収不可が多い", "販売店・専門業者へ。流しに流さない"),
           ("注射針・医療系廃棄物", "医療機関・薬局等へ", "家庭ごみに混ぜない案内が一般的"),
           ("ペットのトイレ砂", "可燃ごみ／不燃ごみ", "素材（紙・鉱物系）で扱いが異なる"),
           ("落ち葉・剪定枝", "可燃ごみ", "袋に入れる・束ねる等のサイズ条件がある"),
           ("CD・DVD", "可燃ごみ／プラスチック類", "自治体で異なる。ケースも同様"),
           ("ぬいぐるみ", "可燃ごみ", "サイズにより粗大ごみになる場合がある"),
           ("鏡・姿見", "不燃ごみ／粗大ごみ", "割れ防止の包み方を自治体の案内で確認"),
           ("カーペット・ラグ", "粗大ごみ／可燃ごみ", "畳んだサイズで扱いが変わる自治体がある")]


def build_garbage(ctx, site):
    rows = [[esc(a), esc(b), esc(c)] for a, b, c in GARBAGE]
    return list_site(ctx, site, "ゴミ分別の品目辞典（一般的な分類）",
        "品目ごとの一般的なゴミ分類と出し方の注意の一覧",
        f"家庭で出やすい{GARBAGE.__len__()}品目について、一般的な分類の傾向を自前で整理した辞典です。"
        "分類の名称・回収方法は自治体ごとに異なります。実際に捨てる前に、住んでいる自治体の分別案内を確認してください。",
        ["品目", "一般的な分類", "出し方の注意"], rows,
        notes=["この表は自治体の公式分別表ではありません。「資源ごみ」「不燃ごみ」等の区分名自体が自治体で異なります。",
               "引っ越し直後は自治体の分別アプリ・冊子・ホームページで品目検索するのが確実です（2026年12月時点の整理）。"])


# ---------------- 42 kanji-quiz ----------------
KANJI = [("薔薇", "ばら", "花の名前"), ("檸檬", "れもん", "果物の名前"), ("海豚", "いるか", "海の哺乳類"),
         ("河豚", "ふぐ", "魚の名前"), ("土竜", "もぐら", "地中に住む動物"), ("山葵", "わさび", "薬味"),
         ("蒲公英", "たんぽぽ", "花の名前"), ("紫陽花", "あじさい", "花の名前"), ("無花果", "いちじく", "果物の名前"),
         ("石榴", "ざくろ", "果物の名前"), ("枇杷", "びわ", "果物の名前"), ("蜜柑", "みかん", "果物の名前"),
         ("葡萄", "ぶどう", "果物の名前"), ("林檎", "りんご", "果物の名前"), ("西瓜", "すいか", "果物の名前"),
         ("南瓜", "かぼちゃ", "野菜の名前"), ("胡瓜", "きゅうり", "野菜の名前"), ("大蒜", "にんにく", "野菜の名前"),
         ("生姜", "しょうが", "薬味・野菜"), ("玉葱", "たまねぎ", "野菜の名前"), ("牛蒡", "ごぼう", "野菜の名前"),
         ("蓮根", "れんこん", "野菜の名前"), ("沢庵", "たくあん", "漬物の名前"), ("蕎麦", "そば", "麺の名前"),
         ("饂飩", "うどん", "麺の名前"), ("餃子", "ぎょうざ", "料理の名前"), ("焼売", "しゅうまい", "料理の名前"),
         ("雲呑", "わんたん", "料理の名前"), ("贔屓", "ひいき", "目をかけること"), ("顰蹙", "ひんしゅく", "顔をしかめること"),
         ("咄嗟", "とっさ", "その場の瞬間"), ("逼迫", "ひっぱく", "差し迫ること"), ("逡巡", "しゅんじゅん", "ためらうこと"),
         ("傲慢", "ごうまん", "おごり高ぶること"), ("嫉妬", "しっと", "ねたむこと"), ("彷徨う", "さまよう", "あてもなく歩き回ること")]


def build_kanji(ctx, site):
    rows = [[esc(k), f'<span class="ans" style="display:none">{esc(r)}</span>', esc(h)]
            for k, r, h in KANJI]
    body = (f"<h1>{esc(site['name'])}</h1><p>読みにくい漢字{KANJI.__len__()}問のクイズです。"
            "ヒントを見て読みを考え、「答えを表示/隠す」で確認してください。"
            "問題と読みは自作で、一般的な辞書の表記に基づいています。食品名などは当て字が多く、"
            "表記にはゆれがあります。</p>"
            + search_box()
            + '<p><button onclick="toggleAns()">答えを表示/隠す</button></p>'
            + table_with_id("data-table", ["漢字", "読み", "ヒント"], rows)
            + "<p>出典: 自作（読みは一般的な国語辞書の表記に基づく、2026年12月時点）。</p>"
            + "<script>function toggleAns(){document.querySelectorAll('.ans').forEach(s=>{"
              "s.style.display=s.style.display==='none'?'inline':'none';});}</script>")
    return {"index.html": ctx["page"](site, "難読漢字クイズ（答え表示付き）",
            "難読漢字の読みクイズ。ヒント付き・答え表示切替", body, "")}


# ---------------- 43 world-holidays ----------------
HOLIDAYS = [("アメリカ", "元日", "1月1日", "固定"), ("アメリカ", "独立記念日", "7月4日", "固定"),
            ("アメリカ", "感謝祭", "11月第4木曜日", "変動（曜日基準）"), ("アメリカ", "クリスマス", "12月25日", "固定"),
            ("カナダ", "カナダ・デー", "7月1日", "固定"), ("カナダ", "感謝祭", "10月第2月曜日", "変動（曜日基準）"),
            ("イギリス", "元日", "1月1日", "固定"), ("イギリス", "クリスマス", "12月25日", "固定"),
            ("イギリス", "ボクシング・デー", "12月26日", "固定"),
            ("フランス", "革命記念日", "7月14日", "固定"), ("フランス", "終戦記念日", "11月11日", "固定"),
            ("ドイツ", "ドイツ統一の日", "10月3日", "固定"), ("ドイツ", "クリスマス", "12月25日・26日", "固定"),
            ("イタリア", "共和国記念日", "6月2日", "固定"), ("イタリア", "聖母被昇天祭", "8月15日", "固定"),
            ("スペイン", "ナショナル・デー", "10月12日", "固定"),
            ("オーストラリア", "オーストラリア・デー", "1月26日", "固定"),
            ("オーストラリア", "ANZACデー", "4月25日", "固定"),
            ("韓国", "三一節", "3月1日", "固定"), ("韓国", "光復節", "8月15日", "固定"),
            ("韓国", "開天節", "10月3日", "固定"), ("韓国", "旧正月・秋夕", "旧暦1月1日・8月15日前後", "変動（旧暦基準）"),
            ("中国", "元日", "1月1日", "固定"), ("中国", "春節", "旧暦1月1日前後", "変動（旧暦基準）"),
            ("中国", "国慶節", "10月1日前後", "固定日＋連休調整あり"),
            ("台湾", "元日", "1月1日", "固定"), ("台湾", "双十節", "10月10日", "固定"),
            ("インド", "共和国記念日", "1月26日", "固定"), ("インド", "独立記念日", "8月15日", "固定"),
            ("ブラジル", "独立記念日", "9月7日", "固定"),
            ("メキシコ", "独立記念日", "9月16日", "固定"),
            ("日本", "元日", "1月1日", "固定"), ("日本", "建国記念の日", "2月11日", "固定"),
            ("日本", "憲法記念日", "5月3日", "固定"), ("日本", "山の日", "8月11日", "固定"),
            ("日本", "文化の日", "11月3日", "固定"), ("日本", "勤労感謝の日", "11月23日", "固定"),
            ("各国共通", "イースター（復活祭）関連", "春分後の満月の次の日曜日等", "変動（年により3〜4月）"),
            ("各国共通", "クリスマス", "12月25日", "多くの国で固定")]


def build_holidays(ctx, site):
    rows = [[esc(a), esc(b), esc(c), esc(d)] for a, b, c, d in HOLIDAYS]
    return list_site(ctx, site, "世界の祝日・休暇カレンダー（主要国の固定祝日）",
        "主要国の祝日の日付と、変動祝日の決まり方の一覧",
        "主要国の代表的な祝日を自前の固定表で整理しました。海外との連絡・旅行・配送の日程調整の目安に使えます。"
        "すべての祝日を網羅したものではありません。",
        ["国", "祝日", "日付", "固定/変動"], rows,
        notes=["変動祝日（感謝祭・旧正月・イースター等）は年ごとに日付が変わります。表の「決まり方」は目安で、"
               "その年の正確な日付は各国の公式発表を確認してください。",
               "祝日が週末に当たる場合の振替休日や、州・地域ごとの祝日は含みません（2026年12月時点の整理）。"])


# ---------------- 44 country-quiz ----------------
COUNTRIES = [("日本", "東京", "円（JPY）", "東アジア"), ("韓国", "ソウル", "ウォン（KRW）", "東アジア"),
             ("中国", "北京", "人民元（CNY）", "東アジア"), ("台湾", "台北", "台湾ドル（TWD）", "東アジア"),
             ("タイ", "バンコク", "バーツ（THB）", "東南アジア"), ("ベトナム", "ハノイ", "ドン（VND）", "東南アジア"),
             ("インドネシア", "ジャカルタ", "ルピア（IDR）", "東南アジア"),
             ("マレーシア", "クアラルンプール", "リンギット（MYR）", "東南アジア"),
             ("シンガポール", "シンガポール", "シンガポール・ドル（SGD）", "東南アジア"),
             ("フィリピン", "マニラ", "ペソ（PHP）", "東南アジア"),
             ("インド", "ニューデリー", "ルピー（INR）", "南アジア"),
             ("オーストラリア", "キャンベラ", "豪ドル（AUD）", "オセアニア"),
             ("ニュージーランド", "ウェリントン", "NZドル（NZD）", "オセアニア"),
             ("アメリカ", "ワシントンD.C.", "米ドル（USD）", "北アメリカ"),
             ("カナダ", "オタワ", "カナダ・ドル（CAD）", "北アメリカ"),
             ("メキシコ", "メキシコシティ", "ペソ（MXN）", "北アメリカ"),
             ("ブラジル", "ブラジリア", "レアル（BRL）", "南アメリカ"),
             ("アルゼンチン", "ブエノスアイレス", "ペソ（ARS）", "南アメリカ"),
             ("チリ", "サンティアゴ", "ペソ（CLP）", "南アメリカ"),
             ("ペルー", "リマ", "ソル（PEN）", "南アメリカ"),
             ("イギリス", "ロンドン", "ポンド（GBP）", "ヨーロッパ"),
             ("アイルランド", "ダブリン", "ユーロ（EUR）", "ヨーロッパ"),
             ("フランス", "パリ", "ユーロ（EUR）", "ヨーロッパ"),
             ("ドイツ", "ベルリン", "ユーロ（EUR）", "ヨーロッパ"),
             ("イタリア", "ローマ", "ユーロ（EUR）", "ヨーロッパ"),
             ("スペイン", "マドリード", "ユーロ（EUR）", "ヨーロッパ"),
             ("ポルトガル", "リスボン", "ユーロ（EUR）", "ヨーロッパ"),
             ("オランダ", "アムステルダム", "ユーロ（EUR）", "ヨーロッパ"),
             ("ベルギー", "ブリュッセル", "ユーロ（EUR）", "ヨーロッパ"),
             ("スイス", "ベルン（事実上の首都）", "スイス・フラン（CHF）", "ヨーロッパ"),
             ("オーストリア", "ウィーン", "ユーロ（EUR）", "ヨーロッパ"),
             ("スウェーデン", "ストックホルム", "クローナ（SEK）", "ヨーロッパ"),
             ("ノルウェー", "オスロ", "クローネ（NOK）", "ヨーロッパ"),
             ("デンマーク", "コペンハーゲン", "クローネ（DKK）", "ヨーロッパ"),
             ("フィンランド", "ヘルシンキ", "ユーロ（EUR）", "ヨーロッパ"),
             ("ポーランド", "ワルシャワ", "ズウォティ（PLN）", "ヨーロッパ"),
             ("チェコ", "プラハ", "コルナ（CZK）", "ヨーロッパ"),
             ("ハンガリー", "ブダペスト", "フォリント（HUF）", "ヨーロッパ"),
             ("ギリシャ", "アテネ", "ユーロ（EUR）", "ヨーロッパ"),
             ("トルコ", "アンカラ", "リラ（TRY）", "ヨーロッパ・アジア"),
             ("アイスランド", "レイキャビク", "クローナ（ISK）", "ヨーロッパ"),
             ("クロアチア", "ザグレブ", "ユーロ（EUR）", "ヨーロッパ"),
             ("ルーマニア", "ブカレスト", "レウ（RON）", "ヨーロッパ"),
             ("エジプト", "カイロ", "エジプト・ポンド（EGP）", "アフリカ"),
             ("南アフリカ", "プレトリア（行政首都）", "ランド（ZAR）", "アフリカ"),
             ("ケニア", "ナイロビ", "ケニア・シリング（KES）", "アフリカ"),
             ("ナイジェリア", "アブジャ", "ナイラ（NGN）", "アフリカ"),
             ("モロッコ", "ラバト", "ディルハム（MAD）", "アフリカ"),
             ("アラブ首長国連邦", "アブダビ", "ディルハム（AED）", "中東"),
             ("サウジアラビア", "リヤド", "リヤル（SAR）", "中東")]


def build_country(ctx, site):
    rows = [[esc(a), esc(b), esc(c), esc(d)] for a, b, c, d in COUNTRIES]
    quiz = ('<h2>首都クイズ</h2><p id="cq-q"></p><p id="cq-opts"></p>'
            '<p><button onclick="nextCountryQuiz()">次の問題</button></p>'
            '<span class="result" id="cq-r"></span>')
    js = ("<script>const COUNTRIES=" + json.dumps([list(c) for c in COUNTRIES], ensure_ascii=False) + ";"
          "let cqAns='';"
          "function nextCountryQuiz(){const i=Math.floor(Math.random()*COUNTRIES.length);"
          "cqAns=COUNTRIES[i][1];"
          "document.getElementById('cq-q').textContent=COUNTRIES[i][0]+'の首都はどこでしょう？';"
          "const opts=new Set([cqAns]);"
          "while(opts.size<4)opts.add(COUNTRIES[Math.floor(Math.random()*COUNTRIES.length)][1]);"
          "const arr=[...opts].sort(()=>Math.random()-0.5);"
          "document.getElementById('cq-opts').innerHTML=arr.map(o=>"
          "'<button onclick=\"answerCountry(this)\">'+o+'</button> ').join('');"
          "document.getElementById('cq-r').textContent='';}"
          "function answerCountry(btn){document.getElementById('cq-r').textContent="
          "btn.textContent===cqAns?'正解です。':'不正解です。正解は'+cqAns+'です。';}"
          "nextCountryQuiz();</script>")
    body = (f"<h1>{esc(site['name'])}</h1><p>{COUNTRIES.__len__()}か国の首都と通貨の一覧です。"
            "国旗の絵文字は使わず、国名・首都・通貨・地域で整理しています。"
            "下のクイズで首都を4択で出題します。</p>"
            + search_box() + table_with_id("data-table", ["国", "首都", "通貨", "地域"], rows)
            + quiz
            + "<p>首都・通貨は一般的な公表情報に基づく自前の表です（2026年12月時点）。"
              "首都機能が複数都市に分かれる国は注記しています。通貨の改称・ユーロ導入等で変わる場合があります。</p>"
            + js)
    return {"index.html": ctx["page"](site, "国名・首都・通貨の一覧と首都クイズ",
            "主要国の首都と通貨の一覧、4択の首都クイズ付き", body, "")}


# ---------------- 45 periodic-table ----------------
ELEMENTS = ("H 水素,He ヘリウム,Li リチウム,Be ベリリウム,B ホウ素,C 炭素,N 窒素,O 酸素,F フッ素,Ne ネオン,"
            "Na ナトリウム,Mg マグネシウム,Al アルミニウム,Si ケイ素,P リン,S 硫黄,Cl 塩素,Ar アルゴン,"
            "K カリウム,Ca カルシウム,Sc スカンジウム,Ti チタン,V バナジウム,Cr クロム,Mn マンガン,Fe 鉄,"
            "Co コバルト,Ni ニッケル,Cu 銅,Zn 亜鉛,Ga ガリウム,Ge ゲルマニウム,As ヒ素,Se セレン,Br 臭素,"
            "Kr クリプトン,Rb ルビジウム,Sr ストロンチウム,Y イットリウム,Zr ジルコニウム,Nb ニオブ,"
            "Mo モリブデン,Tc テクネチウム,Ru ルテニウム,Rh ロジウム,Pd パラジウム,Ag 銀,Cd カドミウム,"
            "In インジウム,Sn スズ,Sb アンチモン,Te テルル,I ヨウ素,Xe キセノン,Cs セシウム,Ba バリウム,"
            "La ランタン,Ce セリウム,Pr プラセオジム,Nd ネオジム,Pm プロメチウム,Sm サマリウム,"
            "Eu ユーロピウム,Gd ガドリニウム,Tb テルビウム,Dy ジスプロシウム,Ho ホルミウム,Er エルビウム,"
            "Tm ツリウム,Yb イッテルビウム,Lu ルテチウム,Hf ハフニウム,Ta タンタル,W タングステン,"
            "Re レニウム,Os オスミウム,Ir イリジウム,Pt 白金,Au 金,Hg 水銀,Tl タリウム,Pb 鉛,Bi ビスマス,"
            "Po ポロニウム,At アスタチン,Rn ラドン,Fr フランシウム,Ra ラジウム,Ac アクチニウム,Th トリウム,"
            "Pa プロタクチニウム,U ウラン,Np ネプツニウム,Pu プルトニウム,Am アメリシウム,Cm キュリウム,"
            "Bk バークリウム,Cf カリホルニウム,Es アインスタイニウム,Fm フェルミウム,Md メンデレビウム,"
            "No ノーベリウム,Lr ローレンシウム,Rf ラザホージウム,Db ドブニウム,Sg シーボーギウム,"
            "Bh ボーリウム,Hs ハッシウム,Mt マイトネリウム,Ds ダームスタチウム,Rg レントゲニウム,"
            "Cn コペルニシウム,Nh ニホニウム,Fl フレロビウム,Mc モスコビウム,Lv リバモリウム,"
            "Ts テネシン,Og オガネソン")


def build_periodic(ctx, site):
    items = [s.strip().split(" ") for s in ELEMENTS.split(",")]
    rows = [[str(i + 1), esc(sym), esc(name)] for i, (sym, name) in enumerate(items)]
    return list_site(ctx, site, "元素周期表（118元素の一覧）",
        "原子番号順に118元素の元素記号と日本語名を検索できる一覧",
        f"原子番号1から{len(items)}までの元素記号と日本語名の一覧です。"
        "検索欄に記号（例: Fe）や名前（例: 鉄）を入れて絞り込めます。",
        ["原子番号", "元素記号", "名前"], rows,
        notes=["元素記号と名前はIUPACの命名に基づく一般的な表記です（2026年12月時点の整理）。",
               "周期表の族・周期の配置図ではなく、原子番号順の一覧です。性質や用途の判断には専門資料を確認してください。"])


# ---------------- 46 birthstone-flower ----------------
BIRTH = [("1月", "ガーネット", "カーネーション／スノードロップ", "やぎ座（〜1/19頃）・みずがめ座（1/20頃〜）"),
         ("2月", "アメシスト", "バイオレット／アイリス", "みずがめ座（〜2/18頃）・うお座（2/19頃〜）"),
         ("3月", "アクアマリン／ブラッドストーン", "桜／スイートピー", "うお座（〜3/20頃）・おひつじ座（3/21頃〜）"),
         ("4月", "ダイヤモンド", "スイートピー／デイジー", "おひつじ座（〜4/19頃）・おうし座（4/20頃〜）"),
         ("5月", "エメラルド", "すずらん／カーネーション", "おうし座（〜5/20頃）・ふたご座（5/21頃〜）"),
         ("6月", "パール／アレキサンドライト／ムーンストーン", "バラ／あじさい", "ふたご座（〜6/21頃）・かに座（6/22頃〜）"),
         ("7月", "ルビー", "ユリ／スイレン", "かに座（〜7/22頃）・しし座（7/23頃〜）"),
         ("8月", "ペリドット／サードニクス", "ひまわり／グラジオラス", "しし座（〜8/22頃）・おとめ座（8/23頃〜）"),
         ("9月", "サファイア", "アスター／コスモス", "おとめ座（〜9/22頃）・てんびん座（9/23頃〜）"),
         ("10月", "オパール／トルマリン", "マリーゴールド／コスモス", "てんびん座（〜10/23頃）・さそり座（10/24頃〜）"),
         ("11月", "トパーズ／シトリン", "菊", "さそり座（〜11/22頃）・いて座（11/23頃〜）"),
         ("12月", "ターコイズ／タンザナイト／ラピスラズリ", "ポインセチア／ヒイラギ", "いて座（〜12/21頃）・やぎ座（12/22頃〜）")]


def build_birth(ctx, site):
    rows = [[esc(a), esc(b), esc(c), esc(d)] for a, b, c, d in BIRTH]
    return list_site(ctx, site, "星座・誕生石・誕生花の早見表",
        "月ごとの誕生石・誕生花と星座の日付の目安の一覧",
        "12か月分の誕生石・誕生花と、その月にかかる星座の日付の目安を整理しました。"
        "誕生石・誕生花は国や団体・資料で対応が割れるため、代表的なものを併記しています。",
        ["月", "誕生石", "誕生花", "星座（日付の目安）"], rows,
        notes=["誕生石は日本の宝石業界の一般的な対応表と、海外の対応表で異なる月（3月・6月・8月・10月・11月・12月等）は併記しています。",
               "誕生花は資料により対応が大きく異なります。贈り物に使う場合は相手の好みを優先してください。",
               "星座の境目の日付は年により前後します（2026年12月時点の整理）。"])


# ---------------- 47 station-search ----------------
STATIONS = [("札幌", "さっぽろ", "北海道", "JR北海道・札幌市営地下鉄"), ("旭川", "あさひかわ", "北海道", "JR北海道"),
            ("函館", "はこだて", "北海道", "JR北海道"), ("青森", "あおもり", "青森県", "JR東日本・青い森鉄道"),
            ("盛岡", "もりおか", "岩手県", "JR東日本・IGRいわて銀河鉄道"), ("仙台", "せんだい", "宮城県", "JR東日本・仙台市地下鉄"),
            ("秋田", "あきた", "秋田県", "JR東日本"), ("山形", "やまがた", "山形県", "JR東日本"),
            ("福島", "ふくしま", "福島県", "JR東日本・福島交通"), ("水戸", "みと", "茨城県", "JR東日本"),
            ("宇都宮", "うつのみや", "栃木県", "JR東日本"), ("高崎", "たかさき", "群馬県", "JR東日本"),
            ("大宮", "おおみや", "埼玉県", "JR東日本・東武鉄道"), ("千葉", "ちば", "千葉県", "JR東日本・千葉都市モノレール"),
            ("東京", "とうきょう", "東京都", "JR東日本・東京メトロ"), ("新宿", "しんじゅく", "東京都", "JR東日本・小田急・京王ほか"),
            ("池袋", "いけぶくろ", "東京都", "JR東日本・東武・西武・東京メトロ"),
            ("品川", "しながわ", "東京都", "JR東日本・京急"), ("上野", "うえの", "東京都", "JR東日本・東京メトロ"),
            ("横浜", "よこはま", "神奈川県", "JR東日本・東急・京急ほか"), ("川崎", "かわさき", "神奈川県", "JR東日本・京急"),
            ("新潟", "にいがた", "新潟県", "JR東日本"), ("富山", "とやま", "富山県", "JR西日本・あいの風とやま鉄道"),
            ("金沢", "かなざわ", "石川県", "JR西日本・IRいしかわ鉄道"), ("福井", "ふくい", "福井県", "JR西日本・ハピラインふくい"),
            ("甲府", "こうふ", "山梨県", "JR東日本"), ("長野", "ながの", "長野県", "JR東日本・しなの鉄道・長野電鉄"),
            ("松本", "まつもと", "長野県", "JR東日本"), ("岐阜", "ぎふ", "岐阜県", "JR東海"),
            ("静岡", "しずおか", "静岡県", "JR東海・静岡鉄道"), ("浜松", "はままつ", "静岡県", "JR東海・遠州鉄道"),
            ("名古屋", "なごや", "愛知県", "JR東海・名鉄・近鉄・名古屋市営地下鉄"),
            ("津", "つ", "三重県", "JR東海・近鉄"), ("大津", "おおつ", "滋賀県", "JR西日本"),
            ("京都", "きょうと", "京都府", "JR西日本・近鉄・京都市営地下鉄"),
            ("大阪", "おおさか", "大阪府", "JR西日本・大阪メトロ"), ("難波", "なんば", "大阪府", "南海・近鉄・大阪メトロ"),
            ("天王寺", "てんのうじ", "大阪府", "JR西日本・近鉄・大阪メトロ"),
            ("三ノ宮", "さんのみや", "兵庫県", "JR西日本・阪急・阪神・神戸市営地下鉄"),
            ("姫路", "ひめじ", "兵庫県", "JR西日本・山陽電鉄"), ("奈良", "なら", "奈良県", "JR西日本"),
            ("和歌山", "わかやま", "和歌山県", "JR西日本・南海"), ("鳥取", "とっとり", "鳥取県", "JR西日本"),
            ("松江", "まつえ", "島根県", "JR西日本"), ("岡山", "おかやま", "岡山県", "JR西日本"),
            ("広島", "ひろしま", "広島県", "JR西日本・広島電鉄"), ("山口", "やまぐち", "山口県", "JR西日本"),
            ("徳島", "とくしま", "徳島県", "JR四国"), ("高松", "たかまつ", "香川県", "JR四国・ことでん"),
            ("松山", "まつやま", "愛媛県", "JR四国・伊予鉄道"), ("高知", "こうち", "高知県", "JR四国・とさでん交通"),
            ("博多", "はかた", "福岡県", "JR九州・福岡市地下鉄"), ("小倉", "こくら", "福岡県", "JR九州・北九州モノレール"),
            ("佐賀", "さが", "佐賀県", "JR九州"), ("長崎", "ながさき", "長崎県", "JR九州・長崎電気軌道"),
            ("熊本", "くまもと", "熊本県", "JR九州・熊本市電"), ("大分", "おおいた", "大分県", "JR九州"),
            ("宮崎", "みやざき", "宮崎県", "JR九州"), ("鹿児島中央", "かごしまちゅうおう", "鹿児島県", "JR九州・鹿児島市電"),
            ("那覇空港", "なはくうこう", "沖縄県", "沖縄都市モノレール")]


def build_station(ctx, site):
    rows = [[esc(a), esc(b), esc(c), esc(d)] for a, b, c, d in STATIONS]
    quiz = ('<h2>駅名クイズ</h2><p id="sq-q"></p><p id="sq-opts"></p>'
            '<p><button onclick="nextStationQuiz()">次の問題</button></p>'
            '<span class="result" id="sq-r"></span>')
    js = ("<script>const STATIONS=" + json.dumps([list(s) for s in STATIONS], ensure_ascii=False) + ";"
          "let sqAns='';"
          "function nextStationQuiz(){const i=Math.floor(Math.random()*STATIONS.length);"
          "sqAns=STATIONS[i][2];"
          "document.getElementById('sq-q').textContent='「'+STATIONS[i][0]+'」駅（'+STATIONS[i][1]+'）はどの都道府県でしょう？';"
          "const opts=new Set([sqAns]);"
          "while(opts.size<4)opts.add(STATIONS[Math.floor(Math.random()*STATIONS.length)][2]);"
          "const arr=[...opts].sort(()=>Math.random()-0.5);"
          "document.getElementById('sq-opts').innerHTML=arr.map(o=>"
          "'<button onclick=\"answerStation(this)\">'+o+'</button> ').join('');"
          "document.getElementById('sq-r').textContent='';}"
          "function answerStation(btn){document.getElementById('sq-r').textContent="
          "btn.textContent===sqAns?'正解です。':'不正解です。正解は'+sqAns+'です。';}"
          "nextStationQuiz();</script>")
    body = (f"<h1>{esc(site['name'])}</h1><p>県庁所在地や主要ターミナルを中心に{STATIONS.__len__()}駅を自前の表で整理しました。"
            "全国の駅を網羅したものではありません。検索欄で駅名・読み・都道府県・路線を絞り込めます。"
            "下のクイズでは駅の所在都道府県を4択で出題します。</p>"
            + search_box() + table_with_id("data-table", ["駅名", "読み", "都道府県", "主な路線"], rows)
            + quiz
            + "<p>路線名は代表的なものを挙げています。乗り換え・時刻は各鉄道事業者の公式案内を確認してください"
              "（2026年12月時点の整理）。</p>" + js)
    return {"index.html": ctx["page"](site, "主要駅の検索と駅名クイズ",
            "主要駅の読み・都道府県・路線の一覧と、所在県の4択クイズ", body, "")}


# ---------------- 48 shrine-temple ----------------
SHRINES = [("伊勢神宮", "神社", "三重県伊勢市", "内宮・外宮を中心とする神社"),
           ("出雲大社", "神社", "島根県出雲市", "大国主大神をまつる"),
           ("明治神宮", "神社", "東京都渋谷区", "明治天皇・昭憲皇太后をまつる"),
           ("伏見稲荷大社", "神社", "京都府京都市", "千本鳥居で知られる稲荷神社"),
           ("厳島神社", "神社", "広島県廿日市市", "海上に立つ大鳥居で知られる"),
           ("日光東照宮", "神社", "栃木県日光市", "徳川家康をまつる"),
           ("鶴岡八幡宮", "神社", "神奈川県鎌倉市", "鎌倉の中心的な八幡宮"),
           ("住吉大社", "神社", "大阪府大阪市", "住吉三神をまつる"),
           ("春日大社", "神社", "奈良県奈良市", "藤原氏の氏神をまつる"),
           ("北野天満宮", "神社", "京都府京都市", "菅原道真をまつる"),
           ("太宰府天満宮", "神社", "福岡県太宰府市", "菅原道真をまつる"),
           ("宗像大社", "神社", "福岡県宗像市", "宗像三女神をまつる"),
           ("鹿島神宮", "神社", "茨城県鹿嶋市", "武甕槌大神をまつる"),
           ("香取神宮", "神社", "千葉県香取市", "経津主大神をまつる"),
           ("熱田神宮", "神社", "愛知県名古屋市", "三種の神器の草薙神剣をまつるとされる"),
           ("北海道神宮", "神社", "北海道札幌市", "開拓三神などをまつる"),
           ("鹽竈神社", "神社", "宮城県塩竈市", "塩土老翁神などをまつる"),
           ("浅草寺", "寺院", "東京都台東区", "聖観世音菩薩を本尊とする"),
           ("東大寺", "寺院", "奈良県奈良市", "盧舎那仏（大仏）で知られる"),
           ("清水寺", "寺院", "京都府京都市", "清水の舞台で知られる"),
           ("金閣寺（鹿苑寺）", "寺院", "京都府京都市", "金箔の舎利殿で知られる"),
           ("銀閣寺（慈照寺）", "寺院", "京都府京都市", "東山文化の代表的な寺院"),
           ("龍安寺", "寺院", "京都府京都市", "石庭で知られる"),
           ("平等院", "寺院", "京都府宇治市", "鳳凰堂で知られる"),
           ("法隆寺", "寺院", "奈良県斑鳩町", "世界最古級の木造建築群とされる"),
           ("薬師寺", "寺院", "奈良県奈良市", "薬師如来を本尊とする"),
           ("延暦寺", "寺院", "滋賀県大津市", "比叡山に広がる天台宗の総本山"),
           ("金剛峯寺", "寺院", "和歌山県高野町", "高野山真言宗の総本山"),
           ("永平寺", "寺院", "福井県永平寺町", "曹洞宗の大本山"),
           ("建長寺", "寺院", "神奈川県鎌倉市", "臨済宗建長寺派の大本山"),
           ("円覚寺", "寺院", "神奈川県鎌倉市", "臨済宗円覚寺派の大本山"),
           ("善光寺", "寺院", "長野県長野市", "一光三尊阿弥陀如来を本尊とする"),
           ("中尊寺", "寺院", "岩手県平泉町", "金色堂で知られる"),
           ("唐招提寺", "寺院", "奈良県奈良市", "鑑真和上ゆかりの寺院")]


def build_shrine(ctx, site):
    rows = [[esc(a), esc(b), esc(c), esc(d)] for a, b, c, d in SHRINES]
    return list_site(ctx, site, "代表的な神社・寺院の検索",
        "代表的な神社・寺院の所在地と特徴の一覧",
        f"代表的な神社・寺院{SHRINES.__len__()}件を、所在地と特徴で整理した自前の表です。"
        "検索欄で名前・都道府県・特徴を絞り込めます。全国の神社・寺院を網羅したものではありません。",
        ["名前", "区分", "所在地", "特徴"], rows,
        notes=["参拝時間・行事・拝観料は各神社・寺院の公式案内を確認してください（2026年12月時点の整理）。",
               "ご利益や効能をうたうものではありません。"])


# ---------------- 49 michi-no-eki ----------------
MICHI = [("厚岸グルメパーク", "北海道", "厚岸町", "牡蠣など海産物の食事・販売"),
         ("浅虫温泉", "青森県", "青森市", "温泉地に近い休憩拠点"),
         ("遠野 風の丘", "岩手県", "遠野市", "遠野の物産と展望"),
         ("あ・ら・伊達な道の駅", "宮城県", "大崎市", "地元農産物と加工品"),
         ("米沢", "山形県", "米沢市", "米沢牛など置賜地域の物産"),
         ("ふくしま", "福島県", "福島市", "県産果物・農産物"),
         ("常総", "茨城県", "常総市", "地元農産物と飲食"),
         ("もてぎ", "栃木県", "茂木町", "ゆずなど地元特産品"),
         ("川場田園プラザ", "群馬県", "川場村", "農産物・乳製品・飲食の複合施設"),
         ("はなぞの", "埼玉県", "深谷市", "深谷ねぎなど地元農産物"),
         ("保田小学校", "千葉県", "鋸南町", "廃校を活用した施設"),
         ("八王子滝山", "東京都", "八王子市", "地元野菜と休憩"),
         ("足柄・金太郎のふるさと", "神奈川県", "南足柄市", "足柄地域の物産"),
         ("ながおか花火館", "新潟県", "長岡市", "花火の展示と地元物産"),
         ("氷見", "富山県", "氷見市", "氷見の魚介と飲食"),
         ("のと千里浜", "石川県", "羽咋市", "能登地域の物産"),
         ("若狭おばま", "福井県", "小浜市", "若狭の海産物・加工品"),
         ("富士吉田", "山梨県", "富士吉田市", "富士山麓の休憩拠点"),
         ("小布施", "長野県", "小布施町", "栗など地元特産品"),
         ("志野・織部", "岐阜県", "土岐市", "美濃焼の販売"),
         ("伊豆ゲートウェイ函南", "静岡県", "函南町", "伊豆の玄関口の休憩拠点"),
         ("とよはし", "愛知県", "豊橋市", "地元農産物と飲食"),
         ("紀宝町ウミガメ公園", "三重県", "紀宝町", "ウミガメの展示"),
         ("びわ湖大橋米プラザ", "滋賀県", "大津市", "近江米など地元物産"),
         ("京丹波 味夢の里", "京都府", "京丹波町", "地元農産物と飲食"),
         ("かなん", "大阪府", "河南町", "地元農産物"),
         ("神戸フルーツ・フラワーパーク大沢", "兵庫県", "神戸市", "果物・花のテーマパーク併設"),
         ("針T・R・S", "奈良県", "奈良市", "名阪国道沿いの休憩拠点"),
         ("くちくまの", "和歌山県", "上富田町", "紀南地域の物産"),
         ("神話の里 白うさぎ", "鳥取県", "鳥取市", "因幡の白うさぎゆかりの地"),
         ("キララ多伎", "島根県", "出雲市", "日本海沿いの休憩拠点"),
         ("久米の里", "岡山県", "津山市", "地元農産物"),
         ("三矢の里あきたかた", "広島県", "安芸高田市", "地元農産物と飲食"),
         ("センザキッチン", "山口県", "長門市", "仙崎の海産物"),
         ("くるくる なると", "徳島県", "鳴門市", "さつまいもなど地元特産品"),
         ("小豆島オリーブ公園", "香川県", "小豆島町", "オリーブ関連の展示・販売"),
         ("内子フレッシュパークからり", "愛媛県", "内子町", "地元農産物と加工品"),
         ("めじかの里 土佐清水", "高知県", "土佐清水市", "宗田節など地元特産品"),
         ("むなかた", "福岡県", "宗像市", "地元農産物・海産物"),
         ("吉野ヶ里", "佐賀県", "吉野ヶ里町", "吉野ヶ里遺跡に近い休憩拠点"),
         ("彼杵の荘", "長崎県", "東彼杵町", "そのぎ茶など地元特産品"),
         ("阿蘇", "熊本県", "阿蘇市", "阿蘇地域の物産と観光案内"),
         ("ゆふいん", "大分県", "由布市", "由布院温泉に近い休憩拠点"),
         ("日向", "宮崎県", "日向市", "日向地域の物産"),
         ("霧島", "鹿児島県", "霧島市", "霧島地域の物産"),
         ("許田", "沖縄県", "名護市", "沖縄本島北部の休憩拠点")]


def build_michi(ctx, site):
    rows = [[esc(a), esc(b), esc(c), esc(d)] for a, b, c, d in MICHI]
    return list_site(ctx, site, "道の駅の一覧・検索（県別）",
        "代表的な道の駅を都道府県・所在地・特徴で検索できる一覧",
        f"代表的な道の駅{MICHI.__len__()}件を都道府県別に整理した自前の表です。"
        "検索欄に県名やキーワードを入れて絞り込めます。全国の道の駅を網羅したものではありません。",
        ["道の駅", "都道府県", "所在地", "特徴"], rows,
        notes=["営業時間・休業日・駐車場の状況は各道の駅の公式案内を確認してください（2026年12月時点の整理）。",
               "車中泊の可否は施設ごとに異なります。現地の案内に従ってください。"])


# ---------------- 50 evacuation-map ----------------
def build_evacuation(ctx, site):
    rows = [["洪水・内水氾濫", "浸水想定区域と想定浸水深", "浸水深より高い階・区域外への移動を検討"],
            ["土砂災害", "土砂災害警戒区域（イエローゾーン等）", "警戒区域の外への早めの移動を検討"],
            ["津波", "津波浸水想定と津波避難ビル・タワー", "沿岸部では高台・津波避難施設への移動を検討"],
            ["地震・火災", "指定緊急避難場所と指定避難所の違い", "一時避難先と、生活拠点になる避難所は別に確認"],
            ["高潮", "高潮浸水想定区域", "沿岸・河口部では浸水想定を確認"]]
    body = f"""<h1>{esc(site['name'])}</h1>
<p>このページは、自前の避難所一覧を作るものではありません。住んでいる地域の避難場所は、
自治体が指定・公表しているものが正しく、災害の種類ごとに使える場所も異なります。
ここでは「どこで確認するか」と、平時に確認しておく手順を整理します。</p>
<h2>公式情報への入口</h2>
<ul>
<li><a href="https://disaportal.gsi.go.jp/">重ねるハザードマップ（国土地理院・ハザードマップポータルサイト）</a> — 住所から各種ハザードマップを確認</li>
<li><a href="https://www.jma.go.jp/">気象庁</a> — 警報・注意報、キキクル（危険度分布）</li>
<li><a href="https://www.bousai.go.jp/">内閣府 防災情報のページ</a> — 避難情報の考え方</li>
<li>住んでいる市区町村の公式サイト・防災マップ — 指定緊急避難場所と指定避難所の一覧は自治体の公表が正本です</li>
</ul>
<h2>災害の種類ごとに確認すること</h2>
{table(["災害", "確認するもの", "考え方の例"], [[esc(c) for c in r] for r in rows])}
<h2>平時の確認チェックリスト</h2>
<p><label for="ev-1">自宅が浸水想定区域・土砂災害警戒区域に入っているか確認した</label>
<input id="ev-1" type="checkbox"><br>
<label for="ev-2">災害の種類ごとに、行く避難場所を決めた</label>
<input id="ev-2" type="checkbox"><br>
<label for="ev-3">避難場所までの経路を、昼と夜の両方で想定した</label>
<input id="ev-3" type="checkbox"><br>
<label for="ev-4">家族と連絡手段・集合場所を決めた</label>
<input id="ev-4" type="checkbox"><br>
<label for="ev-5">自治体の防災メール・アプリ等の受信設定をした</label>
<input id="ev-5" type="checkbox"></p>
<p>災害が発生している、または発生しそうなときは、このページではなく、
自治体・気象庁等の公式の最新情報（避難指示・警報等）に従ってください。
避難場所の開設状況は災害ごとに変わります（2026年12月時点の整理）。</p>"""
    return {"index.html": ctx["page"](site, "避難場所の確認手順と公式ハザードマップへの入口",
            "指定緊急避難場所の確認手順と、公式ハザードマップ・気象庁への入口", body, "")}


# ---------------- register ----------------
_META = [
    ("party-drinks", "飲み会・パーティーの飲食量計算", build_party,
     "自前の計算ロジック（1人あたり飲み物・料理量の目安をページ内に明示）", "前提条件をページ内に表示",
     "量は目安です。参加者と料理内容に合わせて調整してください。お酒の量の判断は行いません。",
     "人数と時間からドリンク本数・料理の重さ・氷の量の目安を計算"),
    ("world-clock", "時差・世界時計", build_world_clock,
     "ブラウザ標準の時刻情報（Intl）", "前提条件をページ内に表示",
     "夏時間の判定はブラウザの時刻情報によります。重要な予定は相手先でも確認してください。",
     "基準日時から主要15都市の現地時刻と東京との時差を一覧表示"),
    ("image-print-size", "画像の解像度・印刷サイズ換算", build_image_print,
     "自前の計算ロジック（1インチ=25.4mm）", "前提条件をページ内に表示",
     "必要ピクセル数は目安です。仕上がりは印刷機・用紙で変わります。",
     "ピクセル数とdpiから印刷サイズ、用紙別必要ピクセル数を計算"),
    ("paper-envelope", "紙・封筒サイズ早見", build_paper,
     "JIS規格の紙寸法と一般的な封筒規格寸法（自前整理）", "前提条件をページ内に表示",
     "寸法はメーカーにより数mm差があります。郵便条件は日本郵便の公式案内を確認してください。",
     "A判・B判・封筒の寸法早見と、折った紙の封入チェック"),
    ("qr-code", "QRコード生成", build_qr,
     "自前実装のQRエンコーダ（バイトモード・誤り訂正M）", "入力は送信されない旨をページ内に表示",
     "生成後は読み取りテストをしてから使ってください。QRコードはデンソーウェーブ株式会社の登録商標です。",
     "テキストやURLからQRコードをブラウザ内で生成（送信なし）"),
    ("password-gen", "パスワード・ユーザー名生成", build_password,
     "ブラウザの暗号用乱数（crypto.getRandomValues）", "生成結果は送信されない旨をページ内に表示",
     "同じパスワードを使い回さないでください。保管はパスワード管理ツールの利用を検討してください。",
     "暗号用乱数でパスワードとユーザー名候補を生成（送信なし）"),
    ("color-code", "カラーコード変換・コントラスト比", build_color,
     "自前の計算ロジック（WCAGの相対輝度式）", "前提条件をページ内に表示",
     "表示色は端末で変わります。印刷物の色は別途色校正を確認してください。",
     "HEX・RGB・HSL変換と2色のコントラスト比を計算"),
    ("json-base64", "JSON整形・Base64変換", build_json_b64,
     "自前の変換ロジック（ブラウザ標準機能）", "入力は送信されない旨をページ内に表示",
     "Base64は暗号化ではありません。機密情報の扱いに注意してください。",
     "JSON整形・圧縮・構文チェックとUTF-8対応Base64変換"),
    ("regex-tester", "正規表現テスター", build_regex,
     "ブラウザ標準のRegExp", "入力は送信されない旨をページ内に表示",
     "判定はJavaScriptの正規表現仕様です。他言語とは記法が一部異なります。",
     "正規表現のマッチ箇所・グループ・置換結果を確認"),
    ("furusato-tax", "ふるさと納税 控除上限の目安", build_furusato,
     "総務省の公表式の考え方に基づく自前の概算", "概算である旨と前提をページ内に表示",
     "概算です。正確な金額は自治体・税務署等の案内で確認してください。寄付を勧めるものではありません。",
     "給与収入と家族構成から控除上限の概算を計算"),
    ("mortgage-calc", "住宅ローン返済額シミュレーター", build_mortgage,
     "自前の計算ロジック（元利均等）", "概算である旨と前提をページ内に表示",
     "概算です。実際の返済額は金融機関の契約条件で決まります。商品の推奨はしません。",
     "借入額・金利・期間から毎月返済額と総返済額を概算"),
    ("wage-convert", "時給・月給・年収の換算", build_wage,
     "自前の計算ロジック（控除率は入力した仮定値）", "前提条件をページ内に表示",
     "手取りは仮定値です。実際の税金・社会保険料は給与明細等で確認してください。",
     "時給と勤務条件から月給・年収換算と手取りの目安を計算"),
    ("sleep-cycle", "睡眠サイクル時刻計算", build_sleep,
     "自前の計算ロジック（90分周期の目安）", "前提条件をページ内に表示",
     "時刻の目安のみで、健康に関する助言は行いません。",
     "90分周期の目安で就寝・起床時刻の候補を計算"),
    ("reading-pace", "読書・勉強ペース計算", build_reading,
     "自前の計算ロジック", "前提条件をページ内に表示",
     "難易度や復習時間は含みません。自分のペースに合わせて調整してください。",
     "残りページ数と日数から1日あたりのペースを計算"),
    ("municipality-code", "都道府県・市区町村コードと人口", build_municipality,
     "総務省 全国地方公共団体コード／2020年国勢調査の人口概数（自前整理）",
     "網羅でない旨と時点をページ内に表示",
     "主要市区町村のみの掲載です。手続きには総務省の最新一覧を確認してください。",
     "47都道府県コードと主要市区町村コード・人口概数の一覧"),
    ("garbage-dictionary", "ゴミ分別の品目辞典", build_garbage,
     "一般的な分類傾向を自前で整理", "自治体で異なる旨をページ内に表示",
     "自治体の公式分別表ではありません。捨てる前に自治体の案内を確認してください。",
     "品目ごとの一般的なゴミ分類と出し方の注意"),
    ("kanji-quiz", "難読漢字クイズ", build_kanji,
     "自作（読みは一般的な辞書表記に基づく）", "出典をページ内に表示",
     "食品名など当て字の表記にはゆれがあります。",
     "難読漢字の読みクイズ（ヒント・答え表示付き）"),
    ("world-holidays", "世界の祝日カレンダー", build_holidays,
     "主要国の祝日を自前の固定表で整理", "変動祝日は目安である旨をページ内に表示",
     "すべての祝日を網羅していません。その年の日付は各国の公式発表を確認してください。",
     "主要国の祝日の日付と変動祝日の決まり方の一覧"),
    ("country-quiz", "国名・首都・通貨クイズ", build_country,
     "一般的な公表情報に基づく自前の表", "時点をページ内に表示",
     "首都機能が分かれる国は注記しています。通貨は改称等で変わる場合があります。",
     "主要国の首都と通貨の一覧、4択の首都クイズ付き"),
    ("periodic-table", "元素周期表", build_periodic,
     "IUPACの命名に基づく一般的な元素記号・名前（自前整理）", "時点をページ内に表示",
     "原子番号順の一覧です。性質や用途は専門資料を確認してください。",
     "118元素の記号と日本語名を原子番号順に検索"),
    ("birthstone-flower", "星座・誕生石・誕生花早見", build_birth,
     "一般的な対応表を自前で整理（割れるものは併記）", "出典が割れる旨をページ内に表示",
     "対応表は国・資料で異なります。贈り物は相手の好みを優先してください。",
     "月ごとの誕生石・誕生花と星座の日付の目安"),
    ("station-search", "駅名検索・駅名クイズ", build_station,
     "主要駅を自前の表で整理", "網羅でない旨をページ内に表示",
     "主要駅のみの掲載です。時刻・乗り換えは鉄道事業者の公式案内を確認してください。",
     "主要駅の読み・都道府県・路線の一覧と所在県クイズ"),
    ("shrine-temple", "神社・寺院の検索", build_shrine,
     "代表的な神社・寺院を自前の表で整理", "網羅でない旨をページ内に表示",
     "参拝時間・行事は各神社・寺院の公式案内を確認してください。",
     "代表的な神社・寺院の所在地と特徴の一覧"),
    ("michi-no-eki", "道の駅の一覧・検索", build_michi,
     "代表的な道の駅を自前の表で整理", "網羅でない旨をページ内に表示",
     "営業時間等は各道の駅の公式案内を確認してください。",
     "代表的な道の駅を都道府県別に検索できる一覧"),
    ("evacuation-map", "避難場所の確認手順", build_evacuation,
     "国土地理院ハザードマップポータル・気象庁・内閣府防災への誘導（自前整理）",
     "最新情報は公式へ誘導する旨をページ内に表示",
     "自前の避難所一覧は作っていません。災害時は自治体・気象庁の公式情報に従ってください。",
     "避難場所の確認手順と公式ハザードマップへの入口"),
]


def register(ctx):
    sites, desc = [], {}
    for slug, name, builder, source, licence, note, blurb in _META:
        def build(site, _builder=builder):
            return _builder(ctx, site)
        sites.append({"slug": slug, "name": name, "build": build, "needs": None,
                      "source": source, "licence": licence, "note": note})
        desc[slug] = (name, blurb)
    return sites, desc
