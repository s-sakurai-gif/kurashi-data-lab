"""No.026-050 tool sites for the second 100-page expansion.

Each build function returns {"index.html": ctx["page"](...)}. All processing
runs in the browser with self-contained JS (no external libraries / CDN).
Specs: ~/workspace/ideas100-2/specs/026.md-050.md
"""
from sites100_common import esc, table

JS_HEAD = r"""
const $=id=>document.getElementById(id);
const eh=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const num=id=>parseFloat($(id).value)||0;
function dl(name,blob){const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),4000);}
function dlText(name,text,type){dl(name,new Blob([text],{type:type||'text/plain;charset=utf-8'}));}
async function copyText(t,btn){try{await navigator.clipboard.writeText(t);if(btn)btn.textContent='コピーしました';}catch(e){const ta=document.createElement('textarea');ta.value=t;document.body.appendChild(ta);ta.select();document.execCommand('copy');ta.remove();if(btn)btn.textContent='コピーしました';}}
const sentences=t=>String(t).replace(/\r\n?/g,'\n').split(/(?<=[。！？!?])|\n+/).map(s=>s.trim()).filter(Boolean);
"""


def ta(i, label, value="", rows=6):
    return (f'<p><label for="{i}">{esc(label)}</label><br>'
            f'<textarea id="{i}" rows="{rows}" style="width:100%;box-sizing:border-box">{esc(value)}</textarea></p>')


def inp(i, label, value="", typ="text", extra=""):
    return (f'<p><label for="{i}">{esc(label)}</label> '
            f'<input id="{i}" type="{typ}" value="{esc(value)}" {extra}></p>')


def sel(i, label, options, value=None):
    opts = "".join(
        f'<option value="{esc(v)}"{" selected" if str(v) == str(value) else ""}>{esc(t)}</option>'
        for v, t in options)
    return f'<p><label for="{i}">{esc(label)}</label> <select id="{i}">{opts}</select></p>'


def chk(i, label, checked=False):
    return (f'<p><label for="{i}"><input id="{i}" type="checkbox"'
            f'{" checked" if checked else ""}> {esc(label)}</label></p>')


def btn(fn, label="実行する"):
    return f'<p><button onclick="{fn}()">{esc(label)}</button></p>'


def tool(ctx, site, title, desc, intro, form_html, example, premises, js, extra=""):
    prem = "".join(f"<li>{p}</li>" for p in premises)
    body = (f"<h1>{esc(site['name'])}</h1><p>{intro}</p>{form_html}"
            f'<div class="result" id="r" aria-live="polite"></div>{extra}'
            f"<h2>使い方・使用例</h2><p>{example}</p>"
            f"<h2>前提・出典・できないこと</h2><ul>{prem}</ul>"
            "<p>入力内容はこの端末のブラウザ内で処理し、送信しません。"
            "個人情報・秘密情報の入力は避けてください。</p>"
            f"<script>{JS_HEAD}{js}</script>")
    return {"index.html": ctx["page"](site, title, desc, body, "")}


def register(ctx):
    sites, desc = [], {}

    def add(slug, name, blurb, source, note, build):
        sites.append({"slug": slug, "name": name, "build": build, "needs": None,
                      "source": source, "licence": "前提条件をページ内に表示", "note": note})
        desc[slug] = (name, blurb)

    # 026 photo-product-description ---------------------------------------
    def build_photo(site):
        form = (inp("file", "商品写真（JPEG/PNG/WebP/GIF、20MBまで）", "", "file", 'accept="image/*"')
                + inp("pname", "商品名（任意）", "手作りトートバッグ")
                + sel("cat", "カテゴリ（任意）", [("", "指定しない"), ("衣類・バッグ・靴", "衣類・バッグ・靴"),
                      ("雑貨・インテリア", "雑貨・インテリア"), ("食器・キッチン", "食器・キッチン"),
                      ("家電・ガジェット", "家電・ガジェット"), ("文具", "文具"), ("食品・飲料", "食品・飲料")])
                + inp("mat", "素材（任意、例: 綿100%）", "綿100%")
                + inp("size", "サイズ（任意、例: 縦20×横30cm）", "縦20×横30cm")
                + btn("runPhoto", "写真を解析して説明文を作る")
                + '<p><img id="prev" alt="選んだ写真のプレビュー" style="max-width:100%;display:none"></p>'
                + '<canvas id="cv" width="160" height="160" style="display:none"></canvas>')
        js = r"""
let photoText='';
function colorName(r,g,b){const mx=Math.max(r,g,b),mn=Math.min(r,g,b);
 if(mx<45)return'黒';if(mn>215)return'白';if(mx-mn<22)return mx>170?'薄いグレー':(mx>95?'グレー':'濃いグレー');
 let h;if(mx===r)h=((g-b)/(mx-mn)*60+360)%360;else if(mx===g)h=(b-r)/(mx-mn)*60+120;else h=(r-g)/(mx-mn)*60+240;
 const names=[[15,'赤'],[45,'オレンジ'],[70,'黄'],[160,'緑'],[200,'水色'],[255,'青'],[290,'紫'],[345,'ピンク'],[361,'赤']];
 let n=names.find(x=>h<x[0])[1];if(mx<110&&n==='オレンジ')n='茶';return n;}
async function runPhoto(){const f=$('file').files[0];if(!f){$('r').textContent='写真を選んでください。';return;}
 if(f.size>20*1024*1024){$('r').textContent='ファイルが20MBを超えています。小さい写真を選んでください。';return;}
 const url=URL.createObjectURL(f);const img=new Image();
 img.onload=()=>{ $('prev').src=url;$('prev').style.display='block';
  const W=160,H=Math.max(1,Math.round(160*img.naturalHeight/img.naturalWidth));
  const cv=$('cv');cv.width=W;cv.height=H;const c=cv.getContext('2d');c.drawImage(img,0,0,W,H);
  const d=c.getImageData(0,0,W,H).data;const buckets={};let bright=0,edges=0,total=0;
  const corners=[[2,2],[W-3,2],[2,H-3],[W-3,H-3]].map(([x,y])=>{const i=(y*W+x)*4;return[d[i],d[i+1],d[i+2]];});
  for(let y=0;y<H;y++)for(let x=0;x<W;x++){const i=(y*W+x)*4,r=d[i],g=d[i+1],b=d[i+2];total++;
   bright+=(r+g+b)/3;const key=[r>>5,g>>5,b>>5].join(',');
   if(!buckets[key])buckets[key]={n:0,r:0,g:0,b:0};const bk=buckets[key];bk.n++;bk.r+=r;bk.g+=g;bk.b+=b;
   if(x+1<W){const j=i+4;if(Math.abs(r-d[j])+Math.abs(g-d[j+1])+Math.abs(b-d[j+2])>90)edges++;}}
  const cols=Object.values(buckets).map(bk=>({share:bk.n/total,r:bk.r/bk.n,g:bk.g/bk.n,b:bk.b/bk.n}))
   .sort((a,b)=>b.share-a.share);
  const picked=[];for(const col of cols){const nm=colorName(col.r,col.g,col.b);
   if(picked.some(p=>p.name===nm)){picked.find(p=>p.name===nm).share+=col.share;continue;}
   picked.push({name:nm,share:col.share,hex:'#'+[col.r,col.g,col.b].map(v=>Math.round(v).toString(16).padStart(2,'0')).join('')});
   if(picked.length>=3)break;}
  const main=picked.filter(p=>p.share>=0.08);const show=main.length?main:picked.slice(0,1);
  const bgSpread=Math.max(...corners.flat())-Math.min(...corners.flat());
  const bgUniform=bgSpread<70;const bgName=colorName(...corners[0]);
  const ratio=img.naturalWidth/img.naturalHeight;
  const shape=ratio>1.25?'横長の構図':(ratio<0.8?'縦長の構図':'ほぼ正方形の構図');
  const pattern=edges/total>0.16?'輪郭や柄の変化が多い写真':(edges/total>0.06?'ほどよい陰影のある写真':'平坦でシンプルな写真');
  const tone=bright/total>170?'明るい印象':(bright/total>100?'自然な明るさ':'落ち着いた暗めの印象');
  const name=$('pname').value.trim(),cat=$('cat').value,mat=$('mat').value.trim(),size=$('size').value.trim();
  const colorTxt=show.map(p=>p.name+'（約'+Math.round(p.share*100)+'%）').join('、');
  const lines=[];
  lines.push((name||'商品')+(cat?'（'+cat+'）':'')+'の写真です。');
  lines.push('主な色は'+colorTxt+'で、'+tone+'です。');
  lines.push(shape+'で、'+pattern+'です。背景は'+(bgUniform?bgName+'系で均一に見えます':'場所によって色が変わります')+'。');
  if(mat)lines.push('素材: '+mat+'。');if(size)lines.push('サイズ: '+size+'。');
  lines.push('色味は撮影環境や画面により実物と異なる場合があります。');
  const alt=(name||'商品')+'の写真。主な色は'+show.map(p=>p.name).join('と')+'。';
  photoText=lines.join('\n')+'\n\nalt文の案: '+alt;
  $('r').innerHTML='<h2>説明文の下書き</h2><pre style="white-space:pre-wrap">'+eh(photoText)+'</pre>'
   +'<p>画像サイズ: '+img.naturalWidth+'×'+img.naturalHeight+'px / 主な色: '
   +show.map(p=>'<span style="display:inline-block;width:1em;height:1em;background:'+p.hex+';border:1px solid #888"></span> '+eh(p.name)+' '+p.hex).join('　')+'</p>'
   +'<p><button onclick="copyText(photoText,this)">説明文をコピー</button> '
   +'<button onclick="dlText(\'product-description.txt\',photoText)">TXTで保存</button></p>';
  URL.revokeObjectURL(url);};
 img.onerror=()=>{$('r').textContent='画像を読み込めませんでした。JPEG/PNG/WebP/GIFを選んでください。';};
 img.src=url;}
"""
        return tool(ctx, site, "写真の色・構図から商品説明の下書きを作る",
                    "商品写真の主な色・明るさ・構図を端末内で解析し、説明文とalt文の下書きを作る",
                    "商品写真を選ぶと、主な色の割合・明るさ・縦横の構図・背景の均一さをブラウザ内で測り、フリマ出品やalt文に使える説明文の下書きを作ります。",
                    form,
                    "白背景に赤いバッグの写真と商品名「手作りトートバッグ」を入れると、「主な色は白（約60%）、赤（約25%）…」のような文とalt文案が出ます。割合は写真全体の画素の割合です。",
                    ["物体認識はしません。「バッグです」のような品目の判定はできず、色・明るさ・構図など機械的に測れる特徴だけを文にします（縮小実装）。品目・素材・サイズは入力欄の内容を使います。",
                     "色名は画素の色を大まかな色の名前に寄せた目安で、実物の色味とは異なる場合があります。",
                     "解析は160px幅に縮小した画像で行います。写真は送信されません。"], js)
    add("photo-product-description", "写真から商品説明", "写真の色・構図から説明文の下書きを作成",
        "自前の画像解析ロジック（Canvas）", "物体認識はせず色・構図の特徴のみ文にします。", build_photo)

    # 027 image-diff --------------------------------------------------------
    def build_diff(site):
        form = (inp("fa", "修正前の画像", "", "file", 'accept="image/*"')
                + inp("fb", "修正後の画像", "", "file", 'accept="image/*"')
                + sel("sens", "感度", [("30", "高（小さな色差も拾う）"), ("60", "標準"), ("120", "低（大きな差だけ）")], "60")
                + chk("ignore", "細かい違いを無視する（16画素未満のまとまりを除く）")
                + sel("boxcolor", "枠の色", [("#e53935", "赤"), ("#f9a825", "黄"), ("#1565c0", "青")], "#e53935")
                + btn("runDiff", "違いを検出する")
                + '<p><canvas id="cv" style="max-width:100%"></canvas></p>')
        js = r"""
let diffRows=[];
function loadImg(f){return new Promise((res,rej)=>{const u=URL.createObjectURL(f);const im=new Image();
 im.onload=()=>res(im);im.onerror=rej;im.src=u;});}
async function runDiff(){const fa=$('fa').files[0],fb=$('fb').files[0];
 if(!fa||!fb){$('r').textContent='修正前と修正後の画像を両方選んでください。';return;}
 let ia,ib;try{ia=await loadImg(fa);ib=await loadImg(fb);}catch(e){$('r').textContent='画像を読み込めませんでした。';return;}
 const scale=Math.min(1,800/Math.max(ib.naturalWidth,ib.naturalHeight));
 const W=Math.max(1,Math.round(ib.naturalWidth*scale)),H=Math.max(1,Math.round(ib.naturalHeight*scale));
 const mk=im=>{const c=document.createElement('canvas');c.width=W;c.height=H;
  c.getContext('2d').drawImage(im,0,0,W,H);return c;};
 const ca=mk(ia),cb=mk(ib);
 const da=ca.getContext('2d').getImageData(0,0,W,H).data;
 const db=cb.getContext('2d').getImageData(0,0,W,H).data;
 const th=+$('sens').value,mask=new Uint8Array(W*H);let diffPx=0;
 for(let i=0;i<W*H;i++){const j=i*4;
  const d=Math.abs(da[j]-db[j])+Math.abs(da[j+1]-db[j+1])+Math.abs(da[j+2]-db[j+2]);
  if(d>th){mask[i]=1;diffPx++;}}
 const seen=new Uint8Array(W*H),boxes=[],minArea=$('ignore').checked?16:4;
 for(let s=0;s<W*H;s++){if(!mask[s]||seen[s])continue;
  const stack=[s];seen[s]=1;let minx=W,miny=H,maxx=0,maxy=0,area=0;
  while(stack.length){const p=stack.pop(),x=p%W,y=(p/W)|0;area++;
   if(x<minx)minx=x;if(x>maxx)maxx=x;if(y<miny)miny=y;if(y>maxy)maxy=y;
   for(const q of[p-1,p+1,p-W,p+W]){if(q<0||q>=W*H||seen[q]||!mask[q])continue;
    if(Math.abs((q%W)-x)>1)continue;seen[q]=1;stack.push(q);}}
  if(area>=minArea)boxes.push({x:minx,y:miny,w:maxx-minx+1,h:maxy-miny+1,area});}
 boxes.sort((a,b)=>a.y-b.y||a.x-b.x);
 const cv=$('cv');cv.width=W;cv.height=H;const c=cv.getContext('2d');c.drawImage(cb,0,0);
 c.strokeStyle=$('boxcolor').value;c.lineWidth=Math.max(2,W/400);c.font='bold '+Math.max(12,W/50)+'px sans-serif';
 diffRows=boxes.map((b,i)=>[i+1,b.x,b.y,b.w,b.h,b.area]);
 boxes.forEach((b,i)=>{c.strokeRect(b.x,b.y,b.w,b.h);c.fillStyle=$('boxcolor').value;
  c.fillText(String(i+1),b.x+2,Math.max(14,b.y-3));});
 const pct=(diffPx/(W*H)*100).toFixed(1);
 const sizeNote=(ia.naturalWidth!==ib.naturalWidth||ia.naturalHeight!==ib.naturalHeight)
  ?'<p>2枚の画像サイズが違うため、修正後のサイズにそろえて比べました。</p>':'';
 $('r').innerHTML='<p>違いのまとまり: <strong>'+boxes.length+'か所</strong> / 違った画素の割合: <strong>'+pct+'%</strong>'
  +'（比較サイズ '+W+'×'+H+'）</p>'+sizeNote
  +(boxes.length?'<div class="twrap"><table><tr><th>番号</th><th>x</th><th>y</th><th>幅</th><th>高さ</th><th>画素数</th></tr>'
   +diffRows.map(r=>'<tr>'+r.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</table></div>':'<p>設定した感度では違いが見つかりませんでした。</p>')
  +'<p><button onclick="dl(\'image-diff.png\',dataUrlBlob($(\'cv\')))">枠つき画像をPNGで保存</button> '
  +'<button onclick="dlText(\'image-diff.csv\',\'番号,x,y,幅,高さ,画素数\\n\'+diffRows.map(r=>r.join(\',\')).join(\'\\n\'),\'text/csv\')">一覧をCSVで保存</button></p>';}
function dataUrlBlob(cv){const s=atob(cv.toDataURL('image/png').split(',')[1]);
 const a=new Uint8Array(s.length);for(let i=0;i<s.length;i++)a[i]=s.charCodeAt(i);
 return new Blob([a],{type:'image/png'});}
"""
        return tool(ctx, site, "2枚の画像の違いを枠で表示",
                    "修正前・修正後の画像を重ねて比べ、違う場所を枠と一覧で表示する",
                    "修正前と修正後の2枚の画像を選ぶと、色が違う場所をまとまりごとに枠で囲み、数・割合・位置の一覧を表示します。バナーや画面キャプチャの変更確認に使えます。",
                    form,
                    "文字を1か所直したバナーの前後画像を選ぶと、その文字の周りに枠が付き、「違いのまとまり: 1か所」と位置が出ます。",
                    ["比較は最大800pxに縮小して行います。位置・大きさは縮小後の座標です。",
                     "違いの種類（文字の変更か色の変更か）は判定しません。圧縮ノイズで細かい違いが出る場合は感度を下げるか「細かい違いを無視」を使ってください。",
                     "画像は送信されません。"], js)
    add("image-diff", "画像の差分検出", "2枚の画像の違いを枠と一覧で表示",
        "自前の画素比較ロジック（Canvas）", "最大800pxに縮小して比較します。", build_diff)

    # 028 screenshot-annotate ----------------------------------------------
    def build_annotate(site):
        form = (inp("file", "画像ファイル（PNG/JPEG/WebP、貼り付けも可）", "", "file", 'accept="image/*"')
                + sel("mode", "操作", [("num", "番号マーカーを置く"), ("arrow", "矢印（始点→終点を2回クリック）"),
                      ("text", "文字を置く"), ("del", "近いマーカーを消す")], "num")
                + sel("color", "色", [("#d32f2f", "赤"), ("#1565c0", "青"), ("#f9a825", "黄"), ("#212121", "黒")], "#d32f2f")
                + sel("size", "サイズ", [("14", "小"), ("20", "中"), ("30", "大")], "20")
                + '<p><button onclick="undoItem()">1つ戻す</button> '
                  '<button onclick="items=[];drawAnn()">全部消す</button> '
                  '<button onclick="dl(\'annotated.png\',dataUrlBlob2($(\'cv\')))">PNGで保存</button> '
                  '<button onclick="copyPng(this)">画像をコピー</button></p>'
                + '<p><canvas id="cv" style="max-width:100%;border:1px solid #999;cursor:crosshair"></canvas></p>')
        js = r"""
let baseImg=null,items=[],arrowStart=null;
function dataUrlBlob2(cv){const s=atob(cv.toDataURL('image/png').split(',')[1]);
 const a=new Uint8Array(s.length);for(let i=0;i<s.length;i++)a[i]=s.charCodeAt(i);
 return new Blob([a],{type:'image/png'});}
async function copyPng(btn){try{await navigator.clipboard.write([new ClipboardItem({'image/png':dataUrlBlob2($('cv'))})]);
 btn.textContent='コピーしました';}catch(e){$('r').textContent='このブラウザでは画像コピーが使えませんでした。PNGで保存してください。';}}
function setImage(file){if(!file)return;if(file.size>20*1024*1024){$('r').textContent='20MBを超えています。';return;}
 const u=URL.createObjectURL(file);const im=new Image();
 im.onload=()=>{baseImg=im;const cv=$('cv');
  const scale=Math.min(1,1600/Math.max(im.naturalWidth,im.naturalHeight));
  cv.width=Math.round(im.naturalWidth*scale);cv.height=Math.round(im.naturalHeight*scale);
  items=[];drawAnn();$('r').textContent='画像を読み込みました。画像の上をクリックして注釈を置いてください。';};
 im.onerror=()=>{$('r').textContent='画像を読み込めませんでした。';};im.src=u;}
$('file').addEventListener('change',e=>setImage(e.target.files[0]));
document.addEventListener('paste',e=>{const f=[...(e.clipboardData||{}).files||[]].find(f=>f.type.startsWith('image/'));
 if(f)setImage(f);});
function drawAnn(){const cv=$('cv');if(!baseImg)return;const c=cv.getContext('2d');
 c.drawImage(baseImg,0,0,cv.width,cv.height);let n=0;
 for(const it of items){c.strokeStyle=it.color;c.fillStyle=it.color;c.lineWidth=Math.max(2,it.size/7);
  if(it.type==='num'){n++;c.beginPath();c.arc(it.x,it.y,it.size*0.85,0,7);c.fill();
   c.fillStyle='#fff';c.font='bold '+it.size+'px sans-serif';c.textAlign='center';c.textBaseline='middle';
   c.fillText(String(n),it.x,it.y+1);}
  else if(it.type==='arrow'){c.beginPath();c.moveTo(it.x,it.y);c.lineTo(it.x2,it.y2);c.stroke();
   const a=Math.atan2(it.y2-it.y,it.x2-it.x),L=it.size*0.9;c.beginPath();
   c.moveTo(it.x2,it.y2);c.lineTo(it.x2-L*Math.cos(a-0.45),it.y2-L*Math.sin(a-0.45));
   c.lineTo(it.x2-L*Math.cos(a+0.45),it.y2-L*Math.sin(a+0.45));c.closePath();c.fill();}
  else{c.font='bold '+it.size+'px sans-serif';c.textAlign='left';c.textBaseline='middle';
   const w=c.measureText(it.text).width;c.fillStyle='rgba(255,255,255,.85)';
   c.fillRect(it.x-4,it.y-it.size*0.75,w+8,it.size*1.5);c.fillStyle=it.color;c.fillText(it.text,it.x,it.y);}}
 $('r').textContent='注釈 '+items.length+'件（番号は自動で振り直されます）';}
function undoItem(){items.pop();drawAnn();}
$('cv').addEventListener('click',e=>{if(!baseImg){$('r').textContent='先に画像を選んでください。';return;}
 const cv=$('cv'),rect=cv.getBoundingClientRect();
 const x=(e.clientX-rect.left)*cv.width/rect.width,y=(e.clientY-rect.top)*cv.height/rect.height;
 const mode=$('mode').value,color=$('color').value,size=+$('size').value;
 if(mode==='num')items.push({type:'num',x,y,color,size});
 else if(mode==='text'){const t=prompt('入れる文字');if(t)items.push({type:'text',x,y,color,size,text:t.slice(0,60)});}
 else if(mode==='arrow'){if(!arrowStart){arrowStart={x,y};$('r').textContent='矢印の終点をクリックしてください。';return;}
  items.push({type:'arrow',x:arrowStart.x,y:arrowStart.y,x2:x,y2:y,color,size});arrowStart=null;}
 else{let best=-1,bd=1e9;items.forEach((it,i)=>{const d=(it.x-x)**2+(it.y-y)**2;if(d<bd){bd=d;best=i;}});
  if(best>=0&&bd<60*60)items.splice(best,1);}
 drawAnn();});
"""
        return tool(ctx, site, "スクショに番号・矢印・文字を付けてPNG保存",
                    "スクリーンショットに連番マーカー・矢印・文字をクリックで付け、PNGで保存・コピー",
                    "画像を選ぶ（または貼り付ける）と、クリックで①②③の番号マーカー、矢印、短い文字を付けられます。番号は自動で連番になり、消すと振り直されます。",
                    form,
                    "手順説明のスクショを読み込み、操作する場所を順にクリックすると1・2・3のマーカーが付きます。「PNGで保存」で資料に貼れる画像になります。",
                    ["切り抜き・モザイク・フリーハンド描画はできません。大きな画像は長辺1600pxに縮小して描きます。",
                     "画像は送信されません。"], js)
    add("screenshot-annotate", "スクショ注釈ツール", "番号・矢印・文字を付けてPNG保存",
        "自前の描画ロジック（Canvas）", "長辺1600pxに縮小して描画します。", build_annotate)

    # 029 gif-maker ---------------------------------------------------------
    def build_gif(site):
        form = (inp("file", "動画ファイル（mp4/webm/mov、ブラウザで再生できる形式）", "", "file", 'accept="video/*"')
                + '<p><button onclick="recordScreen()">画面を録画する（対応ブラウザのみ）</button> '
                  '<button onclick="stopRecord()" id="stopBtn" disabled>録画を止める</button></p>'
                + inp("start", "開始（秒）", "0", "number", 'min="0" step="0.1"')
                + inp("end", "終了（秒、空欄なら最後まで・最長30秒）", "", "number", 'min="0" step="0.1"')
                + sel("width", "幅", [("320", "320px"), ("480", "480px"), ("640", "640px")], "480")
                + sel("fps", "コマ数", [("5", "5 fps"), ("10", "10 fps"), ("15", "15 fps")], "10")
                + sel("colors", "色数", [("64", "64色"), ("128", "128色"), ("256", "256色")], "128")
                + sel("loop", "繰り返し", [("0", "ずっと"), ("1", "1回")], "0")
                + btn("runGif", "GIFを作る")
                + '<p><video id="vid" controls style="max-width:100%;display:none"></video></p>'
                + '<p><img id="out" alt="作ったGIFのプレビュー" style="max-width:100%;display:none"></p>')
        js = r"""
let recorder=null,recChunks=[];
async function recordScreen(){if(!navigator.mediaDevices||!navigator.mediaDevices.getDisplayMedia){
  $('r').textContent='このブラウザでは画面録画が使えません。動画ファイルを選んでください。';return;}
 try{const stream=await navigator.mediaDevices.getDisplayMedia({video:true,audio:false});
  recChunks=[];recorder=new MediaRecorder(stream);
  recorder.ondataavailable=e=>recChunks.push(e.data);
  recorder.onstop=()=>{stream.getTracks().forEach(t=>t.stop());
   const blob=new Blob(recChunks,{type:recorder.mimeType||'video/webm'});
   loadVideo(URL.createObjectURL(blob));$('stopBtn').disabled=true;};
  recorder.start();$('stopBtn').disabled=false;$('r').textContent='録画中です。終わったら「録画を止める」を押してください。';
 }catch(e){$('r').textContent='画面共有が始まりませんでした。動画ファイルでも作れます。';}}
function stopRecord(){if(recorder&&recorder.state!=='inactive')recorder.stop();}
function loadVideo(url){const v=$('vid');v.src=url;v.style.display='block';
 v.onloadedmetadata=()=>{$('r').textContent='動画を読み込みました（約'+v.duration.toFixed(1)+'秒）。範囲と設定を選んで「GIFを作る」を押してください。';};}
$('file').addEventListener('change',e=>{const f=e.target.files[0];if(f)loadVideo(URL.createObjectURL(f));});
function seekTo(v,t){return new Promise(res=>{const h=()=>{v.removeEventListener('seeked',h);res();};
 v.addEventListener('seeked',h);v.currentTime=t;setTimeout(res,800);});}
// GIF89a encoder with a fixed RGB palette (r/g/b bit split by color count)
function paletteFor(colors){const bits=colors===64?[2,3,1]:(colors===128?[3,3,1]:[3,3,2]);
 const pal=[];for(let i=0;i<256;i++){const r=(i>>(8-bits[0]))&((1<<bits[0])-1);
  const g=(i>>(8-bits[0]-bits[1]))&((1<<bits[1])-1);const b=i&((1<<bits[2])-1);
  pal.push([Math.round(r*255/((1<<bits[0])-1)),Math.round(g*255/((1<<bits[1])-1)),
            Math.round(b*255/((1<<bits[2])-1))]);}
 return{bits,pal};}
function indexOfPx(r,g,b,bits){const q=(v,n)=>Math.round(v/255*((1<<n)-1));
 return (q(r,bits[0])<<(8-bits[0]))|(q(g,bits[1])<<(8-bits[0]-bits[1]))|q(b,bits[2]);}
function lzwEncode(indices,minCode){const out=[];let cur=0,curBits=0;
 const emit=(code,size)=>{cur|=code<<curBits;curBits+=size;
  while(curBits>=8){out.push(cur&255);cur>>=8;curBits-=8;}};
 const clear=1<<minCode,eoi=clear+1;let dict,next,size;
 const reset=()=>{dict=new Map();next=eoi+1;size=minCode+1;};
 reset();emit(clear,size);let prefix=[indices[0]];
 for(let i=1;i<indices.length;i++){const k=indices[i];const key=prefix.join(',')+','+k;
  if(dict.has(key)){prefix.push(k);continue;}
  emit(prefix.length===1?prefix[0]:dict.get(prefix.join(',')),size);
  if(next<4096){dict.set(key,next++);if(next>(1<<size)&&size<12)size++;}
  else{emit(clear,size);reset();}
  prefix=[k];}
 emit(prefix.length===1?prefix[0]:dict.get(prefix.join(',')),size);emit(eoi,size);
 if(curBits>0)out.push(cur&255);return out;}
function encodeGif(frames,W,H,delayCs,loop,colors){const{bits,pal}=paletteFor(colors);
 const bytes=[];const pushStr=s=>{for(const ch of s)bytes.push(ch.charCodeAt(0));};
 const push16=v=>{bytes.push(v&255,(v>>8)&255);};
 pushStr('GIF89a');push16(W);push16(H);bytes.push(0xF7,0,0);
 for(const p of pal)bytes.push(p[0],p[1],p[2]);
 pushStr('!\xFF\x0BNETSCAPE2.0\x03\x01');push16(loop);bytes.push(0);
 for(const fr of frames){pushStr('!\xF9\x04\x00');push16(fr.delay);bytes.push(0,0);
  bytes.push(0x2C);push16(0);push16(0);push16(W);push16(H);bytes.push(0);
  const idx=new Uint8Array(W*H);
  for(let i=0;i<W*H;i++)idx[i]=indexOfPx(fr.data[i*4],fr.data[i*4+1],fr.data[i*4+2],bits);
  bytes.push(8);const enc=lzwEncode(idx,8);
  for(let i=0;i<enc.length;i+=255){const chunk=enc.slice(i,i+255);bytes.push(chunk.length,...chunk);}
  bytes.push(0);}
 bytes.push(0x3B);return new Blob([new Uint8Array(bytes)],{type:'image/gif'});}
async function runGif(){const v=$('vid');if(!v.src){$('r').textContent='動画ファイルを選ぶか、画面を録画してください。';return;}
 const fps=+$('fps').value,start=Math.max(0,num('start'));
 let end=$('end').value===''?v.duration:num('end');
 if(!isFinite(end))end=start+10;end=Math.min(end,start+30,v.duration||end);
 if(end<=start){$('r').textContent='終了は開始より後にしてください。';return;}
 const W=Math.min(+$('width').value,v.videoWidth||480);
 const H=Math.max(1,Math.round(W*(v.videoHeight||270)/(v.videoWidth||480)));
 const cv=document.createElement('canvas');cv.width=W;cv.height=H;const c=cv.getContext('2d');
 const frames=[];let prevHash=null,prevDelay=0;
 const step=1/fps,delayCs=Math.max(2,Math.round(100/fps));
 for(let t=start;t<end;t+=step){await seekTo(v,t);c.drawImage(v,0,0,W,H);
  const data=c.getImageData(0,0,W,H).data;
  let hash=0;for(let i=0;i<data.length;i+=97)hash=(hash*31+data[i])>>>0;
  if(hash===prevHash&&frames.length){frames[frames.length-1].delay+=delayCs;}
  else{frames.push({data:new Uint8ClampedArray(data),delay:delayCs});prevHash=hash;}
  $('r').textContent='コマを取り出しています… '+frames.length+'コマ';}
 const blob=encodeGif(frames,W,H,delayCs,+$('loop').value,+$('colors').value);
 const url=URL.createObjectURL(blob);$('out').src=url;$('out').style.display='block';
 const kb=(blob.size/1024).toFixed(0);
 $('r').innerHTML='<p>GIFができました: '+W+'×'+H+'px / '+frames.length+'コマ / 約'+kb+'KB</p>'
  +(blob.size>2*1024*1024?'<p>容量が大きめです。幅・コマ数・色数を下げると軽くなります。</p>':'')
  +'<p><button onclick="dl(\'gif-maker.gif\',gifBlob)">GIFを保存</button></p>';
 window.gifBlob=blob;}
"""
        return tool(ctx, site, "動画・画面録画からGIFアニメを作る",
                    "動画ファイルや画面録画から、幅・コマ数・色数を選んでGIFを作る（端末内処理）",
                    "動画ファイルを選ぶか画面を録画すると、指定した範囲をGIFアニメに変換します。同じ画面が続くコマはまとめて表示時間を延ばすので、操作画面の説明に向きます。",
                    form,
                    "10秒の操作動画を幅480px・10fpsで変換すると、最大100コマのGIFになります。止まっている場面が多いほどコマ数が減り、容量も小さくなります。",
                    ["色は固定パレットに寄せる簡易方式です（縮小実装）。写真のような映像では色が粗く見える場合があります。GIFは動画形式より容量が大きくなりやすい形式です。",
                     "範囲は最長30秒までです。音声は入りません。",
                     "録画・変換は端末内で行い、動画は送信されません。"], js)
    add("gif-maker", "GIF作成", "動画・画面録画からGIFアニメを作成",
        "自前のGIF符号化ロジック（Canvas）", "固定パレットの簡易符号化です。", build_gif)

    # 030 alt-text-generator ------------------------------------------------
    def build_alt(site):
        sample = ('<a href="/menu"><img src="img/menu-icon.png"></a>\n'
                  '<img src="img/shop-front.jpg" alt="">\n'
                  '<figure><img src="img/cake.jpg"><figcaption>いちごのショートケーキ</figcaption></figure>\n'
                  '<img src="img/deco-line.png" role="presentation">')
        form = (ta("html", "HTMLを貼り付け", sample, 8)
                + inp("file", "またはHTMLファイルを選ぶ", "", "file", 'accept=".html,.htm,text/html"')
                + btn("runAlt", "画像を分類してalt案を作る"))
        js = r"""
let altRows=[],altDoc=null;
$('file').addEventListener('change',async e=>{const f=e.target.files[0];if(!f)return;
 if(f.size>2*1024*1024){$('r').textContent='ファイルが2MBを超えています。';return;}
 $('html').value=await f.text();});
function fileStem(src){try{const p=src.split(/[?#]/)[0].split('/').pop()||'';
 return decodeURIComponent(p).replace(/\.[a-z0-9]+$/i,'').replace(/[-_]+/g,' ').trim();}catch(e){return '';}}
function runAlt(){const src=$('html').value;
 if(!src.trim()){$('r').textContent='HTMLを貼り付けてください。';return;}
 if(src.length>500000){$('r').textContent='HTMLが500,000字を超えています。部分に分けてください。';return;}
 altDoc=new DOMParser().parseFromString(src,'text/html');
 const imgs=[...altDoc.querySelectorAll('img')];
 if(!imgs.length){$('r').textContent='img要素が見つかりませんでした。';return;}
 altRows=imgs.map((img,i)=>{const alt=img.getAttribute('alt');
  const link=img.closest('a,button');
  const decorative=img.getAttribute('role')==='presentation'||img.getAttribute('aria-hidden')==='true'
   ||/deco|spacer|line|bg[-_]/i.test(img.getAttribute('src')||'');
  const fig=img.closest('figure');const cap=fig?fig.querySelector('figcaption'):null;
  let cat,proposal,basis,state;
  if(decorative){cat='装飾（空のalt）';proposal='';basis='装飾らしい指定・ファイル名';state=alt===''?'空alt（装飾指定済み）':'alt未設定';}
  else if(link){cat='リンク・ボタン内';const lt=(link.textContent||'').trim();
   proposal=lt?'':(img.getAttribute('title')||fileStem(img.getAttribute('src')||''));
   basis=lt?'リンク内に文字があるため空でよい':'行き先や動作を書く';state=alt===null?'alt未設定':(alt===''?(lt?'空alt（装飾指定済み）':'要確認（リンク名なし）'):'設定済み');}
  else{cat='説明が要る画像';
   proposal=img.getAttribute('title')||(cap?cap.textContent.trim():'')||fileStem(img.getAttribute('src')||'');
   basis=cap?'figcaptionから':'title・ファイル名から';
   state=alt===null?'alt未設定':(alt===''?'空alt（装飾指定済み）':'設定済み');}
  if(state==='alt未設定'&&!proposal&&cat==='説明が要る画像')state='alt未設定（要入力）';
  return{img,src:(img.getAttribute('src')||'').slice(0,60),cat,alt:alt===null?'(なし)':alt,proposal,basis,state};});
 const count=s=>altRows.filter(r=>r.state.startsWith(s)).length;
 const needInput=altRows.filter(r=>r.state.includes('要入力')).length;
 $('r').innerHTML='<p>画像 '+altRows.length+'件: alt未設定 '+count('alt未設定')+'件（うち要入力 '+needInput+'件）'
  +' / 空alt '+count('空alt')+'件 / 設定済み '+count('設定済み')+'件 / 要確認 '+count('要確認')+'件</p>'
  +'<div class="twrap"><table><tr><th>#</th><th>画像の場所</th><th>分類</th><th>現在のalt</th><th>alt案（編集可）</th><th>根拠</th><th>状態</th><th>適用</th></tr>'
  +altRows.map((r,i)=>'<tr><td>'+(i+1)+'</td><td>'+eh(r.src)+'</td><td>'+eh(r.cat)+'</td><td>'+eh(r.alt)
   +'</td><td><input id="alt-'+i+'" value="'+eh(r.proposal)+'" size="24"></td><td>'+eh(r.basis)+'</td><td>'+eh(r.state)
   +'</td><td><input type="checkbox" id="use-'+i+'" checked></td></tr>').join('')
  +'</table></div>'
  +'<p><button onclick="applyAlt(this)">alt案を入れたHTMLをコピー</button> '
  +'<button onclick="downloadAlt()">HTMLを保存</button> '
  +'<button onclick="downloadAltCsv()">表をCSVで保存</button></p>'
  +'<p>alt案はファイル名や周辺の文字からの下書きです。画像を見て、内容に合うか確かめてから使ってください。</p>';}
function appliedHtml(){altRows.forEach((r,i)=>{if($('use-'+i).checked)r.img.setAttribute('alt',$('alt-'+i).value);});
 return '<!DOCTYPE html>\n'+altDoc.documentElement.outerHTML;}
function applyAlt(btn){copyText(appliedHtml(),btn);}
function downloadAlt(){dlText('with-alt.html',appliedHtml(),'text/html;charset=utf-8');}
function downloadAltCsv(){const rows=[['番号','画像の場所','分類','現在のalt','alt案','根拠','状態']];
 altRows.forEach((r,i)=>rows.push([i+1,r.src,r.cat,r.alt,$('alt-'+i).value,r.basis,r.state]));
 dlText('alt-list.csv','\ufeff'+rows.map(r=>r.map(v=>'"'+String(v).replace(/"/g,'""')+'"').join(',')).join('\n'),'text/csv;charset=utf-8');}
"""
        return tool(ctx, site, "HTMLの画像を分類してalt案を作る",
                    "貼り付けたHTMLのimgを装飾・リンク内・説明が要る画像に分け、alt案入りのHTMLを出す",
                    "HTMLを貼ると、画像ごとに「装飾（空のalt）／リンク・ボタン内／説明が要る画像」に分類し、ファイル名やfigcaptionなど周辺の文字からalt案を作ります。画像そのものは取得しません。",
                    form,
                    "初期表示のHTMLで実行すると、4件の画像が分類され、ケーキの画像にはfigcaptionから「いちごのショートケーキ」という案が出ます。",
                    ["分類はW3C WAIの画像の判断手順（装飾か、リンク内か、説明が要るか）の考え方に沿った簡易判定です。出典: https://www.w3.org/WAI/tutorials/images/decision-tree/",
                     "画像の中身は読めません。説明文は画像を見られる人が確認・追記してください。",
                     "HTMLは送信されません。"], js)
    add("alt-text-generator", "画像の代替テキスト作成", "HTMLの画像分類とalt案の作成",
        "W3C WAIの判断手順を参考にした自前ロジック", "画像の中身は読みません。", build_alt)

    # 031 yasashii-nihongo --------------------------------------------------
    def build_yasashii(site):
        form = (ta("text", "日本語の文章（5,000字まで）",
                   "来年度のスケジュールに関して、メリットとデメリットを速やかに把握してください。手続きは窓口において行われます。", 6)
                + chk("desu", "「である」「だ」を「です」に直す", True)
                + btn("runYasashii", "やさしい日本語に直す"))
        js = r"""
const Y_DICT=[['スキーム','計画'],['コンセンサス','合意'],['デリバリー','配達'],['健診','健康診断'],
 ['メリット','良いところ'],['デメリット','悪いところ'],['トラブル','問題'],['キャンセル','取り消し'],
 ['スケジュール','予定'],['ルール','決まり'],['ミス','間違い'],['ガイドライン','手引き'],
 ['メンテナンス','点検'],['概ね','だいたい'],['既に','すでに'],['但し','ただし'],['又は','または'],
 ['速やかに','早く'],['即座に','すぐに'],['に関して','について'],['において','で'],
 ['となっております','です'],['となります','です'],['随時','いつでも']];
const Y_CAND=[['以降','あと','その日を含むかが変わることがあります。日付をはっきり書きましょう。'],
 ['以前','前','その日を含むかが変わることがあります。日付をはっきり書きましょう。'],
 ['婚姻','結婚','「婚姻届」など役所の用語は、そのまま使ってください。'],
 ['ポイント','大切なところ',''],['アクセス','行き方',''],['ケア','世話',''],
 ['サポート','手助け',''],['コスト','かかるお金',''],['リスク','危険','']];
const KATA_OK=new Set(['テレビ','メール','ホテル','ニュース','インターネット','パソコン','スマホ',
 'スマートフォン','アプリ','ボタン','ページ','ホームページ','トイレ','コンビニ','スーパー',
 'レストラン','タクシー','コピー','アパート','マンション']);
let yOut='';
function yStats(t){const chars=[...t.replace(/[\s　]/g,'')].length;
 const sents=sentences(t);const kanji=(t.match(/[一-鿿々〆]/g)||[]).length;
 return{chars,sents:sents.length,avg:sents.length?(chars/sents.length).toFixed(1):'0',
  kanji:chars?(kanji/chars*100).toFixed(1):'0',kata:(t.match(/[ァ-ヴー]{3,}/g)||[]).length};}
function runYasashii(){let t=$('text').value.replace(/\r\n?/g,'\n');
 if(!t.trim()){$('r').textContent='文章を入力してください。';return;}
 if([...t].length>5000){$('r').textContent='5,000字を超えています（現在 '+[...t].length+'字）。分けてください。';return;}
 const before=yStats(t);const changes=[];let out=t;
 const eraMap={令和:2018,平成:1988,昭和:1925,大正:1911,明治:1867};
 out=out.replace(/(令和|平成|昭和|大正|明治)(元|\d+)年/g,(m,e,n)=>{
  const y=eraMap[e]+(n==='元'?1:+n);changes.push([m,y+'年','元号を西暦に']);return y+'年';});
 for(const[a,b]of Y_DICT){if(out.includes(a)){const n=out.split(a).length-1;
  out=out.split(a).join(b);changes.push([a+' ×'+n,b,'言い換え辞書']);}}
 if($('desu').checked){out=out.replace(/である(?=[。\n]|$)/g,()=>{changes.push(['である','です','です・ます体に']);return'です';});
  out=out.replace(/だ(?=[。\n]|$)/g,()=>{changes.push(['だ','です','です・ます体に']);return'です';});}
 const findings=[];
 for(const s of sentences(out)){const core=s.replace(/[。！？!?]$/,'');
  if([...core].length>=41)findings.push([s,'長い文です。言いたいことが1つになるように2文に分けましょう。']);
  if((s.match(/、/g)||[]).length>=3)findings.push([s,'「、」が多い文です。3つ以上のことを並べているなら、箇条書きにしましょう。']);
  if(/(られる|られた|られます|られました|される|された|されます|されました|されて|されている)/.test(s))
   findings.push([s,'受身かもしれません。「だれが」する文に直せないか見てください。（できる・敬語の意味なら、そのままで構いません）']);
  if(/ない(こと|わけ)(は|では)(ない|ありません)|なくはない/.test(s))
   findings.push([s,'二重否定です。「〜してください」のように言い切りましょう。']);
  if(/おそらく|ようです|ではないでしょうか|可能性があります|おそれがあります/.test(s))
   findings.push([s,'推測の言い方です。言い切れるなら言い切り、言い切れないときは「たぶん〜です」「〜かもしれません」にしましょう。']);
  if(/いただ|いらっしゃ|おっしゃ|ご覧|申し上げ|拝見|お越し/.test(s))
   findings.push([s,'敬語です。「です・ます」だけの言い方にしましょう。']);
  if(/ごろ|くらい|ぐらい|など|なるべく/.test(s))
   findings.push([s,'あいまいな言い方です。時間や数を、はっきり書けますか。']);
  if(/年度/.test(s))findings.push([s,'「年度」は、いつからいつまでかを書くか、初めに説明しましょう。']);
  const kata=[...s.matchAll(/[ァ-ヴー]{3,}/g)].map(m=>m[0])
   .filter(w=>!KATA_OK.has(w)&&!Y_CAND.some(c=>c[0]===w));
  if(kata.length)findings.push([s,'カタカナ語です（'+[...new Set(kata)].join('、')+'）。読み手に通じるか確かめてください。ほかの言い方があれば直しましょう。']);}
 for(const[a,b,note]of Y_CAND)if(out.includes(a))
  findings.push(['「'+a+'」','「'+a+'」は「'+b+'」に言い換えられます。'+note]);
 const after=yStats(out);yOut=out;
 const statRow=(label,a,b)=>'<tr><td>'+label+'</td><td>'+a+'</td><td>'+b+'</td></tr>';
 $('r').innerHTML='<h2>直した文章</h2><pre style="white-space:pre-wrap">'+eh(out)+'</pre>'
  +'<p><button onclick="copyText(yOut,this)">直した文章をコピー</button> '
  +'<button onclick="dlText(\'yasashii.txt\',yOut)">TXTで保存</button></p>'
  +'<h2>自動で直した所（'+changes.length+'件）</h2>'
  +(changes.length?'<ul>'+changes.map(c=>'<li>'+eh(c[0])+' → '+eh(c[1])+'（'+eh(c[2])+'）</li>').join('')+'</ul>':'<p>ありませんでした。</p>')
  +'<h2>自分で直す所（'+findings.length+'件）</h2>'
  +(findings.length?'<ul>'+findings.map(f=>'<li>'+eh(f[0])+'<br>→ '+eh(f[1])+'</li>').join('')+'</ul>':'<p>見つかりませんでした。</p>')
  +'<h2>数字の比較</h2><div class="twrap"><table><tr><th>項目</th><th>前</th><th>後</th></tr>'
  +statRow('文字数（空白・改行を除く）',before.chars,after.chars)
  +statRow('文の数',before.sents,after.sents)
  +statRow('1文の平均字数',before.avg,after.avg)
  +statRow('漢字の割合（%）',before.kanji,after.kanji)
  +statRow('カタカナ語の数',before.kata,after.kata)+'</table></div>';}
"""
        return tool(ctx, site, "文章をやさしい日本語に直す下書き",
                    "辞書の言い換え・西暦変換と、長い文や受身などの指摘でやさしい日本語の下書きを作る",
                    "文章を貼ると、言い換え辞書で自動で直し、自動では直せない所（長い文・受身・二重否定など）に直し方を示します。直す前後の数字も比べられます。",
                    form,
                    "初期表示の文では「スケジュール→予定」「メリット→良いところ」「に関して→について」などに置き換わり、「行われます」は受身の指摘として出ます。",
                    ["考え方は文化庁・出入国在留管理庁「在留支援のためのやさしい日本語ガイドライン」（2020年8月）によります。辞書の一部は運営者の案で、公開前に見直しが必要です。",
                     "文の意味を理解して書き換えるものではありません。受身の見落とし・誤検出がありえます。直した文章は人が読んで確かめてください。",
                     "文章は送信されません。"], js)
    add("yasashii-nihongo", "やさしい日本語に直す", "辞書置換と指摘でやさしい日本語の下書き",
        "やさしい日本語ガイドライン（文化庁等）を参考にした辞書", "意味を理解した書き換えはしません。", build_yasashii)

    # 032 yakkiho-keihyoho-check -------------------------------------------
    def build_yakkiho(site):
        form = (ta("text", "広告文・LP・SNS投稿の文章（5,000字まで）",
                   "このクリームでシミが消える！どこよりも安い価格で今だけ半額。医師も推奨する驚きの効果をぜひお試しください。", 6)
                + sel("target", "対象", [("A", "A 化粧品・健康食品・サプリ"), ("B", "B 美容クリニック・医療機関"),
                      ("C", "C 一般の商品・サービス")], "C")
                + btn("runYakki", "チェックする"))
        js = r"""
// [pattern, severity, targets, reason, suggestions]
const YK_RULES=[
 [/治る|治ります|完治|根治/,'高','AB','病気や症状が治るような表現は、医薬品でない商品では問題になりやすい言い回しです。',['うるおいを与える','すこやかに保つ']],
 [/シミが消える|しわが消える|若返る|アンチエイジング/,'高','AB','効果を断定する表現は、根拠や商品区分によって問題になりやすい言い回しです。',['気になる部分のケアに','年齢に応じたお手入れに']],
 [/痩せる|やせる|脂肪が燃える|飲むだけで/,'高','A','体重や体型への効果をうたう表現は問題になりやすい言い回しです。',['食生活の見直しと合わせて','毎日の習慣に']],
 [/医師も推奨|医師が推奨|専門家も認めた|大学で実証/,'高','ABC','権威づけは、事実や根拠の示し方によって問題になりやすい言い回しです。',['（根拠資料を用意して範囲を明記）']],
 [/No\u002e?1|ナンバーワン|日本一|業界一/,'高','ABC','順位の表示は、調査の出典・時期・範囲の明記がないと問題になりやすい言い回しです。',['（調査出典と範囲を明記）','多くの方に選ばれています（根拠がある場合）']],
 [/最\u5b89(?:値)?|どこよりも安い/,'高','ABC','価格の最上級表現は、比較の範囲と根拠がないと問題になりやすい言い回しです。',['お得な価格','（比較条件を明記）']],
 [/今だけ|期間限定|残りわずか|あと\d+名/,'中','ABC','限定の表示は、実際に期限や数量が決まっていないと問題になりやすい言い回しです。',['（実際の期限・数量を明記）']],
 [/半額|○%OFF|\d+%OFF|\d+％オフ|割引/,'中','ABC','割引表示は、比較する通常価格の実態がないと問題になりやすい言い回しです。',['（通常価格と期間を明記）']],
 [/必\u305a|絶対|確実に|100%|１００％/,'高','ABC','結果を保証するような断定は問題になりやすい言い回しです。',['目指します','サポートします']],
 [/個人の感想|※効果には個人差/,'中','AB','注記があっても、本文の効果表現そのものが問題になる場合があります。',['本文の表現自体を見直す']],
 [/体験談|お客様の声|口コミで話題/,'中','ABC','体験談の使い方（選別・改変）によって問題になりやすい言い回しです。',['（選別方法と条件を明記）']],
 [/天然成分だから安心|無添加で安全|副作用なし/,'高','AB','安全性を断定する表現は問題になりやすい言い回しです。',['成分を明記する','使用上の注意を併記']],
 [/デトックス|毒素を排出|血液がサラサラ/,'高','A','身体の働きへの効果をうたう表現は問題になりやすい言い回しです。',['毎日の健康習慣に']],
 [/美白|ホワイトニング/,'中','A','商品区分（医薬部外品かどうか）で使える範囲が変わる表現です。',['明るい印象へ','（承認された効能の範囲で）']],
 [/毛穴がなくなる|肌が生まれ変わる|細胞が活性化/,'高','AB','身体の変化を断定する表現は問題になりやすい言い回しです。',['キメを整える','なめらかな肌へ']],
 [/無料|タダ|0円/,'中','ABC','条件つきの無料は、条件の明記がないと問題になりやすい言い回しです。',['（条件を近くに明記）']],
 [/返金保証|全額返金/,'中','ABC','保証の条件（期間・手続き）の明記がないと問題になりやすい言い回しです。',['（条件を明記）']],
 [/驚きの|衝撃の|革命的|画期的/,'低','ABC','大げさな表現は、内容との釣り合いで問題になりやすい言い回しです。',['具体的な特長を書く']],
 [/みんな使ってる|大人気|売れています/,'低','ABC','人気の表示は根拠の示し方によって問題になりやすい言い回しです。',['（販売実績の出典を明記）']],
 [/痛くない|ダウンタイムなし|傷跡が残らない/,'高','B','医療行為の結果を保証するような表現は問題になりやすい言い回しです。',['（個人差とリスクを併記）']],
 [/症例写真|ビフォーアフター|before|after/i,'中','B','症例の見せ方には条件（費用・リスク・期間の併記など）があります。',['（条件を併記）']],
 [/サプリで栄養|不足分を補う/,'低','A','栄養の補給をうたう表現は、成分量の根拠確認が要ります。',['（含有量を明記）']],
 [/限定モデル|在庫処分|閉店セール/,'中','C','実態と違う限定・処分の表示は問題になりやすい言い回しです。',['（実態に合わせて明記）']]];
let ykList='';
function runYakki(){const t=$('text').value;
 if(!t.trim()){$('r').textContent='文章を入力してください。';return;}
 if([...t].length>5000){$('r').textContent='5,000字を超えています。分けてください。';return;}
 const target=$('target').value;const hits=[];
 for(const[re,sev,targets,reason,sugg]of YK_RULES){
  if(!targets.includes(target))continue;
  const g=new RegExp(re.source,'g'+(re.flags.includes('i')?'i':''));
  for(const m of t.matchAll(g))hits.push({word:m[0],index:m.index,sev,reason,sugg});}
 hits.sort((a,b)=>a.index-b.index);
 const cnt=s=>hits.filter(h=>h.sev===s).length;
 let hl='',pos=0;
 for(const h of hits){if(h.index<pos)continue;
  hl+=eh(t.slice(pos,h.index))+'<mark>'+eh(h.word)+'</mark>';pos=h.index+h.word.length;}
 hl+=eh(t.slice(pos));
 ykList=hits.map((h,i)=>(i+1)+'. ['+h.sev+'] '+h.word+' — '+h.reason+' 言い換え案: '+h.sugg.join(' / ')).join('\n');
 $('r').innerHTML='<p><strong>参考情報です。適法・違法の判定ではありません。</strong>'
  +'重大度（高・中・低）は確認の優先度の目安であり、法的な重さではありません。</p>'
  +'<p>要確認の候補: '+hits.length+'件（高 '+cnt('高')+' / 中 '+cnt('中')+' / 低 '+cnt('低')+'）</p>'
  +(hits.length?'':'<p>辞書に当たる表現は見つかりませんでした。これで問題がないとは言えません。文脈や根拠によって判断が変わります。</p>')
  +'<pre style="white-space:pre-wrap">'+hl+'</pre>'
  +hits.map((h,i)=>'<div><strong>'+(i+1)+'. 「'+eh(h.word)+'」</strong>（重大度: '+h.sev+'）<br>'
   +eh(h.reason)+'<br>言い換えの方向: '+h.sugg.map(eh).join(' / ')+'</div>').join('')
  +'<p><button onclick="copyText(ykList,this)">指摘一覧をコピー</button> '
  +'<button onclick="dlText(\'yakkiho-check.txt\',ykList)">TXTで保存</button></p>';}
"""
        return tool(ctx, site, "薬機法・景表法で問題になりやすい表現の候補検出",
                    "広告文から薬機法・景表法で問題になりやすい言い回しの候補を位置つきで示す参考チェック",
                    "広告文・LP・SNS投稿を貼ると、薬機法（医薬品医療機器等法）・景品表示法で問題になりやすい表現の候補を、重大度の目安・理由・言い換えの方向とともに示します。結果は要確認の候補一覧であり、適法・違法の判定ではありません。",
                    form,
                    "初期表示の文では「シミが消える」「医師も推奨」などが候補として挙がります。対象（化粧品・医療機関・一般）を変えると、適用するルールが変わります。",
                    ["参考情報であり、専門家の判断に代わりません。商品の区分（化粧品か医薬部外品か）や根拠資料の有無を踏まえた判断はできません。画像内の文字は検査できません。",
                     "辞書は23ルールの初期版です。辞書にない表現は検出できず、最新の通知・ガイドラインへの追随は保証しません。最終確認は専門家・媒体の審査基準で行ってください。",
                     "文章は送信されません。"], js)
    add("yakkiho-keihyoho-check", "薬機法・景表法チェック", "問題になりやすい表現の候補を検出（参考情報）",
        "自前の辞書ルール（23件）", "適法・違法の判定ではありません。", build_yakkiho)

    # 033 headline-ideas ----------------------------------------------------
    def build_headline(site):
        form = (inp("prod", "商品名・サービス名（必須、名詞）", "手作りミルクティー")
                + sel("goal", "狙い", [("know", "知ってもらう"), ("buy", "買ってもらう"), ("doc", "資料請求してもらう"),
                      ("reserve", "予約してもらう"), ("trial", "無料体験・登録してもらう"), ("visit", "来店・相談してもらう")], "buy")
                + inp("target", "対象（任意、例: 20代の方）", "紅茶が好きな方")
                + inp("benefit", "便益（任意、名詞句、例: 毎日のリラックス）", "ほっとする時間")
                + inp("numv", "事実の数字（任意、1〜999）", "3", "number", 'min="1" max="999"')
                + btn("runHead", "見出し案を作る"))
        js = r"""
const GOALS={know:['知る','情報チェック','知りました'],buy:['買う','購入','買いました'],doc:['調べる','資料請求','調べました'],
 reserve:['予約する','予約','予約しました'],trial:['試す','無料体験','試しました'],visit:['見に行く','来店予約','見に行きました']};
let headList=[];
function runHead(){const p=$('prod').value.trim();
 if(!p){$('r').textContent='商品名・サービス名を入力してください。';return;}
 const[verb,noun,verbPast]=GOALS[$('goal').value];
 const t=$('target').value.trim(),b=$('benefit').value.trim(),n=$('numv').value.trim();
 const T=t||'あなた',B=b||'新しい体験',N=n||'3';
 const groups={
 '疑問型':[T+'は、'+p+'をもう'+verbPast+'か？',p+'選びで迷っていませんか？',
  'なぜ'+T+'は'+p+'を選ぶのか？',p+'の'+noun+'前に、知っておきたいことは？',
  B+'は、'+p+'で手に入る？',p+'と他の選択肢、何が違う？'],
 '数字型':[p+'の特長'+N+'つ',noun+'前に確認したい'+N+'つのポイント',
  p+'を'+verb+'前に読む'+N+'分ガイド',T+'に選ばれる理由'+N+'選',
  'はじめての'+p+'、'+N+'ステップで分かる',p+'活用アイデア'+N+'例'],
 '対象指定型':[T+'へ。'+p+'のご案内',T+'のための'+p,T+'が'+p+'を選ぶ理由',
  T+'の'+B+'を支える'+p,T+'向け'+noun+'ガイド：'+p,T+'に知ってほしい'+p+'のこと'],
 '便益型':[p+'で、'+B+'を',B+'は'+p+'から',p+'が届ける'+B,
  B+'を、もっと身近に。'+p,p+'で始める'+B+'のある暮らし',B+'のために選ぶ'+p],
 'はじめ方型':['はじめての'+p+'入門',p+'の'+noun+'はここから',p+'、まずは'+verb+'ことから',
  p+'の始め方を分かりやすく','迷ったら'+p+'。'+noun+'の手順',p+'デビューのための手引き'],
 '比較・選び方型':[p+'の選び方、比べるポイントは？','失敗しない'+p+'の選び方',
  p+'を選ぶときのチェックリスト','自分に合う'+p+'の見つけ方',p+'比較の前に知りたい基礎知識',
  '選ぶ基準が分かる'+p+'ガイド'],
 '場面型':['毎日の暮らしに'+p+'を','忙しい日にこそ'+p,p+'のある週末',
  '朝の時間に'+p,'おうち時間をもっと楽しくする'+p,p+'で整える毎日の習慣'],
 '物語・背景型':[p+'が生まれた理由',p+'づくりのこだわり','作り手が語る'+p,
  p+'に込めた想い',p+'の裏側を見てみよう','長く愛される'+p+'の秘密'],
 '行動の促し型':['まずは'+p+'を'+verb+'てみませんか',p+'の'+noun+'はこちら',
  p+'について詳しく見る',T+'の'+noun+'を受け付けています',p+'の詳細を確認する',
  '気になったら'+p+'をチェック'],
 '季節・時期型':['今の季節にぴったりの'+p,'季節の変わり目に'+p+'を','週末の楽しみに'+p,
  '贈り物に選ぶ'+p,'新しい季節のはじまりに'+p,p+'で季節を楽しむ'],
 '悩み型':[p+'選びの悩み、解決のヒント',T+'の悩みに寄り添う'+p,p+'で困っていませんか？',
  'その悩み、'+p+'で軽くできるかも',p+'に関するよくある質問',T+'が抱える課題と'+p,
  p+'を始める前の不安を解消','悩む前に知りたい'+p+'のこと',p+'で変わる毎日',T+'のための相談窓口：'+p],
 '安心型':[p+'の'+noun+'前に知りたい安心ポイント','はじめてでも安心の'+p,p+'のサポート体制',
  T+'に寄り添う'+p+'の体制',p+'を選ぶ前に確認したい保証',p+'の使い方を丁寧に解説',
  '分からないことは'+p+'の窓口へ',p+'のアフターケアについて',T+'の声から生まれた'+p,p+'を長く使うためのコツ'],
 '数字・期間型':[N+'分で分かる'+p+'ガイド',p+'の'+noun+'手順'+N+'ステップ',T+'が'+N+'日で実感したこと',
  p+'活用術'+N+'選',N+'つの場面で使える'+p,p+'を'+verb+'メリット'+N+'つ',
  '今月のおすすめ：'+p,p+'の季節限定メニュー','週末に楽しむ'+p,'朝・昼・夜の'+p+'の楽しみ方'],
 '呼びかけ型':[T+'、'+p+'を'+verb+'準備はできましたか',p+'の'+noun+'はお早めに',
  'まずは'+p+'の資料を見てみる',T+'限定の'+p+'案内',p+'について相談してみませんか',
  '気になる'+p+'、詳しくはこちら',T+'の'+B+'を応援する'+p,p+'で新しい一歩を',
  '今日から始める'+p,T+'と一緒に育てる'+p]};

 headList=[];let html='';
 for(const[g,items]of Object.entries(groups)){html+='<h3>'+eh(g)+'</h3><ol>';
  for(const s of items){headList.push(s);html+='<li>'+eh(s)+'</li>';}html+='</ol>';}
 $('r').innerHTML='<p>見出し案 '+headList.length+'本（型別）</p>'+html
  +'<p><button onclick="copyText(headList.join(\'\\n\'),this)">全部コピー</button> '
  +'<button onclick="dlText(\'headlines.csv\',\'見出し\\n\'+headList.map(s=>\'"\'+s.replace(/"/g,\'""\')+\'"\').join(\'\\n\'),\'text/csv\')">CSVで保存</button></p>'
  +'<p>数字は事実の数字だけを入れてください。根拠のない数字や順位の表現は使わないでください。</p>';}
"""
        return tool(ctx, site, "型別の見出し・キャッチコピー案をまとめて出す",
                    "商品名と狙いから、疑問型・数字型など型別の見出し案をまとめて作る",
                    "商品名と狙い（購入・予約など）を入れると、見出し・キャッチコピーの案を型別にまとめて出します。テンプレートへの差し込みで作るため、入力は送信されません。",
                    form,
                    "商品名「手作りミルクティー」、狙い「買ってもらう」で実行すると、「紅茶が好きな方は、手作りミルクティーをもう買いましたか？」など型別の案が出ます。",
                    ["テンプレート差し込み方式です（LLMは使いません）。差し込む語は名詞句を前提にしており、文章を入れると不自然になる場合があります。",
                     "数字は事実のものだけ入れてください。表示に関する法令の確認は別途行ってください。"], js)
    add("headline-ideas", "見出し案100本", "型別の見出し・キャッチコピー案を作成",
        "自前の見出しテンプレート集", "テンプレート差し込み方式です。", build_headline)

    # 034 yomiage-jikan -----------------------------------------------------
    def build_yomiage(site):
        form = (ta("text", "原稿", "本日はお集まりいただき、ありがとうございます。まず、今年度の取り組みについてご説明します。", 6)
                + sel("speed", "読む速さ", [("250", "ゆっくり（250字/分）"), ("300", "ふつう（300字/分）"),
                      ("350", "はやめ（350字/分）"), ("custom", "自分の速さ")], "300")
                + inp("custom", "自分の速さ（文字/分、100〜600）", "320", "number", 'min="100" max="600"')
                + chk("pause", "間（ま）を加える（句読点・改行の分）")
                + inp("tmin", "目標時間・分（任意）", "1", "number", 'min="0" max="999"')
                + inp("tsec", "目標時間・秒（任意）", "0", "number", 'min="0" max="59"')
                + btn("runYomi", "読み上げ時間を計算する"))
        js = r"""
function fmtTime(sec){sec=Math.round(sec);const m=Math.floor(sec/60),s=sec%60;
 return m>0?m+'分'+s+'秒':s+'秒';}
function runYomi(){let t=$('text').value;
 if(t.length>50000){t=t.slice(0,50000);$('text').value=t;}
 const chars=[...t.replace(/[\s　]/g,'')].length;
 if(!chars){$('r').textContent='原稿を入力してください。';return;}
 const pauses=$('pause').checked
  ?(t.match(/[、]/g)||[]).length*0.3+(t.match(/[。！？]/g)||[]).length*0.6
   +(t.match(/\n/g)||[]).length*0.8:0;
 const custom=Math.min(600,Math.max(100,num('custom')||300));
 const speeds=[['ゆっくり',250],['ふつう',300],['はやめ',350],['自分の速さ',custom]];
 const chosen=$('speed').value==='custom'?custom:+$('speed').value;
 const rows=speeds.map(([label,sp])=>'<tr'+(sp===chosen?' style="font-weight:bold"':'')
  +'><td>'+label+'（'+sp+'字/分）</td><td>'+fmtTime(chars/sp*60+pauses)+'</td></tr>').join('');
 const targetSec=num('tmin')*60+num('tsec');let targetHtml='';
 if(targetSec>0){const fit=Math.floor(chosen*targetSec/60);const diff=fit-chars;
  targetHtml='<p>目標 '+fmtTime(targetSec)+' に対して（選んだ速さ・間なしで計算）: '
   +(diff>=0?'あと約'+diff+'字入ります':'約'+(-diff)+'字多いです')
   +'（目安の文字数 約'+fit+'字）</p>';}
 $('r').innerHTML='<p>読み上げ文字数（空白・改行を除く）: <strong>'+chars+'字</strong>'
  +(pauses?' / 間の加算: 約'+pauses.toFixed(1)+'秒':'')+'</p>'
  +'<div class="twrap"><table><tr><th>速さ</th><th>読み上げ時間</th></tr>'+rows+'</table></div>'
  +targetHtml
  +'<p><button onclick="copyText(this.dataset.t,this)" data-t="'+eh('文字数 '+chars+'字 / ふつう(300字/分)で '+fmtTime(chars/300*60+pauses))+'">結果をコピー</button></p>';}
"""
        return tool(ctx, site, "原稿の読み上げ時間を速さ別に計算",
                    "原稿の文字数から、ゆっくり・ふつう・はやめの読み上げ時間と目標時間への逆算を出す",
                    "スピーチ原稿やナレーション原稿を入れると、声に出して読んだときのおおよその時間を3段階の速さで並べて表示します。目標時間から「約何文字入るか」の逆算もできます。",
                    form,
                    "300字の原稿は、ふつう（300字/分）で約1分、ゆっくり（250字/分）で約1分12秒、はやめ（350字/分）で約51秒です。",
                    ["速さ（250/300/350字/分）は運営者の目安です。実際の時間は読み手や内容で変わるため、本番前に声に出して測ることをおすすめします。",
                     "間の加算は読点0.3秒・句点0.6秒・改行0.8秒の目安です。",
                     "原稿は送信されません。"], js)
    add("yomiage-jikan", "読み上げ時間計測", "原稿の読み上げ時間を速さ別に計算",
        "自前の計算ロジック（速さの目安をページ内に表示）", "速さは目安です。", build_yomiage)

    # 035 keigo-checker -----------------------------------------------------
    def build_keigo(site):
        form = (ta("text", "メールの文面（5,000字まで）",
                   "田中様\nお世話になっております。資料をご覧になられましたでしょうか。拝見させていただきますので、ご確認のほどよろしくお願いいたします。", 6)
                + btn("runKeigo", "敬語をチェックする"))
        js = r"""
const KG_RULES=[
 [/ご覧になられ/g,'must','二重敬語','「ご覧になる」は尊敬語で、「〜られる」を重ねると二重敬語になります。','ご覧になりました'],
 [/おっしゃられ/g,'must','二重敬語','「おっしゃる」に「〜られる」を重ねると二重敬語になります。','おっしゃいました'],
 [/いらっしゃられ/g,'must','二重敬語','「いらっしゃる」に「〜られる」を重ねると二重敬語になります。','いらっしゃいました'],
 [/拝見させていただ/g,'should','謙譲の重なり','「拝見する」は謙譲語で、「させていただく」と重ねるとくどくなります。','拝見いたします'],
 [/お伺いさせていただ/g,'should','謙譲の重なり','「伺う」は謙譲語です。「お伺いします」で十分です。','お伺いします'],
 [/ご確認のほど/g,'info','慣用表現','「〜のほど」はあいまいな言い回しとされることがあります。','ご確認を'],
 [/なるほどですね/g,'should','話し言葉','相づちの言い回しで、ビジネスメールでは避けられがちです。','おっしゃるとおりです'],
 [/了解しました/g,'should','言い回し','目上の相手には「承知しました」「かしこまりました」が無難です。','承知しました'],
 [/すみません/g,'info','言い回し','謝罪では「申し訳ありません」、依頼では「恐れ入ります」が伝わりやすくなります。','申し訳ありません'],
 [/ご苦労様/g,'should','取り違え','「ご苦労様」は目下へのねぎらいとされることがあります。','お疲れ様です'],
 [/お世話様/g,'info','言い回し','「お世話になっております」が定型です。','お世話になっております'],
 [/各位様/g,'must','二重敬称','「各位」に「様」を付けると二重敬称になります。','各位'],
 [/社長様|部長様|課長様/g,'info','二重敬称','役職名に「様」を付けるかどうかは社内の慣習によります。','社長'],
 [/お名前を頂戴/g,'should','取り違え','名前は「頂戴する」ものではありません。「お名前をお聞かせください」が自然です。','お名前をお聞かせください'],
 [/させていただきます/g,'info','多用','許可や恩恵の場面でないと、不自然に聞こえる場合があります。','いたします'],
 [/〜になります|になります。/g,'info','言い回し','変化でない場面では「です」が自然です。','です。'],
 [/大変恐縮ですが/g,'info','定型','問題ではありませんが、多用すると文が長くなります。','恐れ入りますが'],
 [/ご査収ください/g,'info','定型','「ご確認ください」の方が伝わりやすい場合があります。','ご確認ください'],
 [/拝啓|敬具/g,'info','形式','ビジネスメールでは省略されることが多い形式です。','']];
let kgFixed='';
function runKeigo(){const t=$('text').value;
 if(!t.trim()){$('r').textContent='文面を入力してください。';return;}
 if([...t].length>5000){$('r').textContent='5,000字を超えています。分けてください。';return;}
 const hits=[];
 for(const[re,sev,cat,msg,fix]of KG_RULES)
  for(const m of t.matchAll(new RegExp(re.source,'g')))
   hits.push({word:m[0],index:m.index,sev,cat,msg,fix});
 hits.sort((a,b)=>a.index-b.index);
 const sevName={must:'要修正',should:'おすすめ',info:'参考'};
 let hl='',pos=0;
 hits.forEach((h,i)=>{if(h.index<pos)return;
  hl+=eh(t.slice(pos,h.index))+'<mark><u>'+eh(h.word)+'</u><sup>'+(i+1)+'</sup></mark>';
  pos=h.index+h.word.length;});
 hl+=eh(t.slice(pos));
 kgFixed=t;
 const sorted=[...hits].filter(h=>h.sev!=='info'&&h.fix).sort((a,b)=>b.index-a.index);
 for(const h of sorted)kgFixed=kgFixed.slice(0,h.index)+h.fix+kgFixed.slice(h.index+h.word.length);
 $('r').innerHTML='<p>指摘 '+hits.length+'件（要修正 '+hits.filter(h=>h.sev==='must').length
  +' / おすすめ '+hits.filter(h=>h.sev==='should').length
  +' / 参考 '+hits.filter(h=>h.sev==='info').length+'）</p>'
  +'<pre style="white-space:pre-wrap">'+hl+'</pre>'
  +(hits.length?'<ol>'+hits.map(h=>'<li>['+sevName[h.sev]+'・'+eh(h.cat)+'] 「'+eh(h.word)+'」 '
    +eh(h.msg)+(h.fix?' 直し案: 「'+eh(h.fix)+'」':'')+'</li>').join('')+'</ol>'
   :'<p>ルールに当たる言い回しは見つかりませんでした。</p>')
  +'<h3>すべて直した文面（要修正・おすすめのみ適用）</h3>'
  +'<pre style="white-space:pre-wrap">'+eh(kgFixed)+'</pre>'
  +'<p><button onclick="copyText(kgFixed,this)">直した文面をコピー</button> '
  +'<button onclick="dlText(\'keigo-fixed.txt\',kgFixed)">TXTで保存</button></p>';}
"""
        return tool(ctx, site, "二重敬語・取り違えなどの敬語チェック",
                    "メール文面から二重敬語・尊敬語と謙譲語の取り違えなどを見つけ、直し案を示す",
                    "メールの文面を貼ると、二重敬語・尊敬語と謙譲語の取り違え・二重敬称・避けられがちな言い回しを見つけ、理由と直し案を示します。直した文面はコピーできます。",
                    form,
                    "初期表示の文では「ご覧になられました」（二重敬語）と「拝見させていただきます」（謙譲の重なり）などが指摘されます。",
                    ["ルール表19件による簡易チェックです。敬語の正しさは相手や社内の慣習で変わるため、指摘は見直しの手がかりとして使ってください。",
                     "文面は送信されません。"], js)
    add("keigo-checker", "敬語チェッカー", "二重敬語などの指摘と直し案",
        "自前のルール表（19件）", "慣習で変わるため手がかりとして表示します。", build_keigo)

    # 036 summary-maker -----------------------------------------------------
    def build_summary(site):
        form = (ta("text", "文章（30,000字まで）", "", 8)
                + inp("file", "または .txt / .md ファイル", "", "file", 'accept=".txt,.md,text/plain"')
                + sel("mins", "読む時間", [("0.5", "30秒"), ("1", "1分"), ("2", "2分"), ("3", "3分")], "1")
                + sel("speed", "読む速さ", [("400", "ゆっくり（400字/分）"), ("500", "ふつう（500字/分）"),
                      ("650", "はやい（650字/分）")], "500")
                + sel("style", "表示形式", [("bullet", "箇条書き"), ("para", "文章")], "bullet")
                + btn("runSummary", "要約を作る"))
        js = r"""
let sumOut='';
$('file').addEventListener('change',async e=>{const f=e.target.files[0];if(!f)return;
 if(f.size>2*1024*1024){$('r').textContent='ファイルが2MBを超えています。';return;}
 $('text').value=await f.text();});
function runSummary(){const t=$('text').value;
 const totalChars=[...t.replace(/[\s　]/g,'')].length;
 if(!totalChars){$('r').textContent='文章を入力してください。';return;}
 if(totalChars>30000){$('r').textContent='30,000字を超えています。分けてください。';return;}
 const sents=sentences(t).filter(s=>[...s].length>=8);
 if(sents.length<2){$('r').textContent='文が少なすぎて要約できません。もう少し長い文章を入れてください。';return;}
 const target=Math.round(+$('mins').value*+$('speed').value);
 const freq={};
 for(const w of t.matchAll(/[一-鿿]{2,}|[ァ-ヴー]{3,}|[A-Za-z]{3,}/g))
  freq[w[0]]=(freq[w[0]]||0)+1;
 const scored=sents.map((s,i)=>{let score=0;
  for(const w of s.matchAll(/[一-鿿]{2,}|[ァ-ヴー]{3,}|[A-Za-z]{3,}/g))score+=Math.log(1+(freq[w[0]]||0));
  score/=Math.sqrt([...s].length);
  if(i===0)score*=1.4;if(i===sents.length-1)score*=1.2;
  if(/結論|まとめ|重要|課題|決定|結果/.test(s))score*=1.3;
  return{s,i,score};});
 const picked=[];let used=0;
 for(const c of[...scored].sort((a,b)=>b.score-a.score)){
  if(used+[...c.s].length>target&&picked.length)continue;
  picked.push(c);used+=[...c.s].length;if(used>=target)break;}
 picked.sort((a,b)=>a.i-b.i);
 sumOut=$('style').value==='bullet'?picked.map(c=>'・'+c.s).join('\n'):picked.map(c=>c.s).join('');
 $('r').innerHTML='<p>原文 '+totalChars+'字 / '+sents.length+'文 → 要約 '+used+'字 / '
  +picked.length+'文（目標 約'+target+'字）</p>'
  +'<pre style="white-space:pre-wrap">'+eh(sumOut)+'</pre>'
  +'<p><button onclick="copyText(sumOut,this)">要約をコピー</button> '
  +'<button onclick="dlText(\'summary.txt\',sumOut)">TXTで保存</button></p>'
  +'<p>原文の文をそのまま選んで並べた抜粋型の要約です。文は書き換えていないため、入力にない事実は混ざりません。</p>';}
"""
        return tool(ctx, site, "読む時間に合わせた抜粋型の要約",
                    "長い文章から重要度の高い文を原文のまま選び、指定した読む時間に収まる要約を作る",
                    "会議メモや報告書を貼ると、「何分で読めるか」を指定した長さに収まる要約を端末内だけで作ります。原文の文を選んで並べる抜粋型なので、入力にない事実は混ざりません。",
                    form,
                    "5,000字の報告書を「1分・ふつう（500字/分）」で実行すると、約500字分の文が原文の順に選ばれて出ます。",
                    ["読む速さの目安は、大学生の通常読みの平均が653字/分とする報告（小林潤平・川嶋稔夫、映像情報メディア学会誌72巻10号、2018年）などを参考にしています。",
                     "文の重要度は語の出現頻度などによる機械的な判定です。大事な文が漏れる場合があるため、原文と合わせて確認してください。",
                     "文章は送信されません。"], js)
    add("summary-maker", "要約メーカー", "読む時間に合わせた抜粋型要約",
        "自前の文選択ロジック", "抜粋型で文は書き換えません。", build_summary)

    # 037 title-description-checker ----------------------------------------
    def build_title_desc(site):
        form = (inp("title", "ページの題（タイトル、200字まで）", "くらしデータラボ｜無料で使える計算・変換ツール集")
                + ta("desc", "説明文（ディスクリプション、500字まで）",
                     "和暦換算や割り勘、画像の差分検出など、日常と仕事で使えるツールをブラウザ内で使えます。入力内容は送信されません。", 3)
                + inp("url", "ページのURL（任意、表示用）", "https://kurashidatalab.com/")
                + inp("site", "サイト名（任意）", "くらしデータラボ")
                + btn("runTitle", "長さと表示を確認する"))
        js = r"""
function textWidth(s,font){const c=textWidth.cv||(textWidth.cv=document.createElement('canvas'));
 const ctx=c.getContext('2d');ctx.font=font;return ctx.measureText(s).width;}
function truncatePx(s,maxPx,font){if(textWidth(s,font)<=maxPx)return{text:s,cut:''};
 let lo=0,hi=s.length;while(lo<hi){const mid=(lo+hi+1)>>1;
  if(textWidth(s.slice(0,mid)+'…',font)<=maxPx)lo=mid;else hi=mid-1;}
 return{text:s.slice(0,lo)+'…',cut:s.slice(lo)};}
function wrapLines(s,maxPx,font,maxLines){const lines=[];let rest=s;
 while(rest&&lines.length<maxLines){if(textWidth(rest,font)<=maxPx){lines.push(rest);rest='';break;}
  let lo=1,hi=rest.length;while(lo<hi){const mid=(lo+hi+1)>>1;
   if(textWidth(rest.slice(0,mid),font)<=maxPx)lo=mid;else hi=mid-1;}
  lines.push(rest.slice(0,lo));rest=rest.slice(lo);}
 return{lines,cut:rest};}
function zenkakuCount(s){let n=0;for(const ch of s)n+=ch.codePointAt(0)<128?0.5:1;return n;}
function runTitle(){const title=$('title').value.slice(0,200);
 const desc=$('desc').value.replace(/\n/g,' ').slice(0,500);
 if(!title&&!desc){$('r').textContent='タイトルか説明文を入力してください。';return;}
 const url=$('url').value.trim(),site=$('site').value.trim();
 const pcT=truncatePx(title,600,'20px sans-serif');
 const spT=truncatePx(title,340,'18px sans-serif');
 const pcD=wrapLines(desc,600,'14px sans-serif',2);
 const spD=wrapLines(desc,340,'14px sans-serif',2);
 const judge=(cut,rest)=>!cut&&!rest?'収まる':((cut&&cut.length<=3)||(rest&&rest.length<=3)?'ぎりぎり':'切れる');
 const preview=(label,t,d,w)=>'<h3>'+label+'</h3><div style="border:1px solid #ccc;padding:10px;max-width:'+w+'px">'
  +'<div style="color:#202124;font-size:13px">'+eh(site||'サイト名')+'<br><span style="color:#4d5156">'+eh(url||'https://example.com/')+'</span></div>'
  +'<div style="color:#1a0dab;font-size:19px">'+eh(t)+'</div>'
  +'<div style="color:#4d5156;font-size:14px">'+d.map(eh).join('<br>')+'</div></div>';
 const stat=(label,s,px,verdict)=>'<tr><td>'+label+'</td><td>'+[...s].length+'字</td><td>'
  +zenkakuCount(s)+'（全角換算）</td><td>約'+Math.round(px)+'px</td><td>'+verdict+'</td></tr>';
 $('r').innerHTML=preview('パソコン表示の目安',pcT.text,pcD.lines,640)
  +preview('スマホ表示の目安',spT.text,spD.lines,380)
  +'<div class="twrap"><table><tr><th>項目</th><th>文字数</th><th>全角換算</th><th>幅の目安</th><th>判定（パソコン）</th></tr>'
  +stat('タイトル',title,textWidth(title,'20px sans-serif'),judge(pcT.cut,''))
  +stat('説明文',desc,textWidth(desc,'14px sans-serif'),judge('',pcD.cut))+'</table></div>'
  +((pcT.cut||pcD.cut)?'<h3>切れる部分（パソコン表示の目安）</h3><div style="border:1px solid #999;padding:8px;color:#444">'
    +eh([pcT.cut,pcD.cut].filter(Boolean).join(' / '))+'</div>':'')
  +'<p><button onclick="copyText(this.dataset.t,this)" data-t="'
  +eh('タイトル '+[...title].length+'字 / 説明文 '+[...desc].length+'字')+'">結果をコピー</button></p>';}
"""
        return tool(ctx, site, "タイトル・説明文の長さと検索結果表示の確認",
                    "タイトルと説明文の文字数・幅と、パソコン・スマホ表示で切れる位置の目安を表示",
                    "ページの題と説明文を入れると、検索結果風のプレビューで「どこで…と切れそうか」をパソコン・スマホの2つで見せ、文字数と幅の目安も出します。",
                    form,
                    "タイトルが長い場合は、プレビューの末尾が「…」になり、「切れる部分」の枠に表示されなくなる文字列が出ます。",
                    ["Googleがその通りに表示する保証はありません。Google公式は、titleの長さに上限はなく表示は端末の幅に合わせて切られること、説明文は検索語に合わせて本文から別の文が選ばれる場合があることを説明しています。出典: https://developers.google.com/search/docs/appearance/title-link",
                     "幅はこの端末のフォントで測った目安です（パソコン600px・スマホ340pxを1行の目安としています）。",
                     "入力は送信されません。URLは表示用で、取得はしません。"], js)
    add("title-description-checker", "タイトル・説明文の長さ確認", "検索結果風プレビューと文字数・幅の確認",
        "Google公式ドキュメントを参考にした自前ロジック", "表示の保証はありません。", build_title_desc)

    # 038 desumasu-dearu ----------------------------------------------------
    def build_desumasu(site):
        form = (ta("text", "文章（30,000字まで）",
                   "本日は晴天です。明日は雨が降るだろう。会議は10時からである。資料を確認してください。", 6)
                + sel("target", "統一先", [("auto", "自動（多いほうに合わせる）"), ("polite", "です・ます"),
                      ("plain", "だ・である")], "auto")
                + sel("plainStyle", "「だ・である」のときの名詞文末", [("da", "だ"), ("dearu", "である")], "da")
                + btn("runStyle", "文体をそろえる"))
        js = r"""
let styleOut='';
const TO_PLAIN=[[/です$/,'だ'],[/でした$/,'だった'],[/ます$/,'る'],[/ました$/,'た'],
 [/ません$/,'ない'],[/でしょう$/,'だろう'],[/ましょう$/,'よう']];
const TO_POLITE=[[/である$/,'です'],[/であった$/,'でした'],[/だった$/,'でした'],
 [/だろう$/,'でしょう'],[/だ$/,'です']];
function runStyle(){const t=$('text').value;
 if(!t.trim()){$('r').textContent='文章を入力してください。';return;}
 if(t.length>30000){$('r').textContent='30,000字を超えています。分けてください。';return;}
 const parts=t.split(/(?<=[。！？!?])|\n/).filter(s=>s.trim());
 const classify=s=>{const core=s.replace(/[。！？!?\s]+$/,'');
  if(/(です|ます|でした|ました|ません|でしょう|ましょう|ください)$/.test(core))return'polite';
  if(/(だ|である|だった|だろう|であるか)$/.test(core))return'plain';
  if(/[るうくぐすつぬぶむ]$/.test(core))return'plain-verb';
  return'neutral';};
 const kinds=parts.map(classify);
 const polite=kinds.filter(k=>k==='polite').length;
 const plain=kinds.filter(k=>k.startsWith('plain')).length;
 const neutral=kinds.filter(k=>k==='neutral').length;
 let target=$('target').value;
 if(target==='auto')target=polite>=plain?'polite':'plain';
 const changes=[],review=[];
 const out=parts.map((s,i)=>{const m=s.match(/^(.*?)([。！？!?]?)$/s);
  let core=m[1],tail=m[2]||'。';const kind=kinds[i];
  if(target==='polite'&&kind==='plain'){
   for(const[re,rep]of TO_POLITE)if(re.test(core)){const nc=core.replace(re,rep);
    changes.push([core+tail,nc+tail]);return nc+tail;}
   review.push([s,'対応表にない文末です']);return s;}
  if(target==='plain'&&kind==='polite'){
   if(/ください$/.test(core)){review.push([s,'依頼の文は常体に直しにくいため、そのままにしました']);return s;}
   for(const[re,rep]of TO_PLAIN)if(re.test(core)){let nc=core.replace(re,rep);
    if(rep==='だ'&&$('plainStyle').value==='dearu')nc=core.replace(/です$/,'である');
    changes.push([core+tail,nc+tail]);return nc+tail;}
   review.push([s,'動詞の活用が曖昧です']);return s;}
  if(kind==='neutral')review.push([s,'文体を判定できませんでした']);
  return s;}).join('');
 styleOut=out;
 $('r').innerHTML='<p>敬体 '+polite+'文 / 常体 '+plain+'文 / 判定対象外 '+neutral+'文'
  +' → 「'+(target==='polite'?'です・ます':'だ・である')+'」にそろえました'
  +(polite&&plain?'（混在していました）':'')+'</p>'
  +'<pre style="white-space:pre-wrap">'+eh(out)+'</pre>'
  +'<p><button onclick="copyText(styleOut,this)">そろえた全文をコピー</button> '
  +'<button onclick="dlText(\'desumasu.txt\',styleOut)">TXTで保存</button></p>'
  +'<h3>変更一覧（'+changes.length+'件）</h3>'
  +(changes.length?'<ul>'+changes.map(c=>'<li>'+eh(c[0])+' → '+eh(c[1])+'</li>').join('')+'</ul>':'<p>ありませんでした。</p>')
  +'<h3>要確認（'+review.length+'件）</h3>'
  +(review.length?'<ul>'+review.map(r=>'<li>'+eh(r[0])+'（'+eh(r[1])+'）</li>').join('')+'</ul>':'<p>ありませんでした。</p>');}
"""
        return tool(ctx, site, "です・ますとだ・であるの混在をそろえる",
                    "文ごとの文体を判定し、敬体と常体の混在をどちらかにそろえた全文を出す",
                    "文章を貼ると、文ごとに「です・ます」（敬体）と「だ・である」（常体）を判定し、どちらかにそろえた全文・変更一覧・要確認の文を出します。",
                    form,
                    "初期表示の文は敬体と常体が混ざっています。「自動」で実行すると多いほうに合わせて文末が書き換わります。",
                    ["形態素解析は使わず、文末の形だけで判定する簡易方式です。動詞の常体（「行く。」など）は判定のみで、敬体への変換は要確認として残します。",
                     "変換後の文は人が読んで確かめてください。文章は送信されません。"], js)
    add("desumasu-dearu", "文体そろえ", "敬体と常体の混在判定と統一",
        "自前の文末規則表", "動詞の活用変換は要確認として残します。", build_desumasu)

    # 039 hyoki-yure-check --------------------------------------------------
    def build_hyoki(site):
        form = (ta("text", "文章（50,000字まで）",
                   "サーバーとサーバの設定を確認する。行う作業と行なう作業がある。ウィンドウとウインドウ、IDとＩＤが混ざっている。", 6)
                + inp("file", "または .txt / .md / .csv ファイル", "", "file", 'accept=".txt,.md,.csv"')
                + chk("syn", "同義語・略称もチェックする（スマホ／スマートフォンなど）")
                + chk("caseCheck", "英字の大文字小文字もチェックする", True)
                + btn("runHyoki", "表記ゆれを検出する"))
        js = r"""
const HY_GROUPS=[
 ['サーバー','サーバ'],['ユーザー','ユーザ'],['コンピューター','コンピュータ'],
 ['プリンター','プリンタ'],['ブラウザー','ブラウザ'],['フォルダー','フォルダ'],
 ['行う','行なう'],['表す','表わす'],['現れる','現われる'],['断る','断わる'],
 ['ウィンドウ','ウインドウ'],['ウェブサイト','Webサイト','webサイト'],
 ['メールアドレス','Eメール'],['問い合わせ','お問い合わせ','問合せ'],
 ['申し込み','申込み','申込'],['取り消し','取消し','取消'],
 ['受け付け','受付け','受付'],['引き継ぎ','引継ぎ'],['打ち合わせ','打合せ'],
 ['ください','下さい'],['いただく','頂く'],['できる','出来る'],
 ['子ども','子供'],['一人ひとり','一人一人'],['様々','さまざま'],
 ['全て','すべて'],['既に','すでに'],['更に','さらに'],['特に','とくに']];
const HY_SYN=[['スマホ','スマートフォン'],['パソコン','PC'],['アプリ','アプリケーション'],
 ['ネット','インターネット'],['コンビニ','コンビニエンスストア']];
let hyGroups=[],hyText='';
$('file').addEventListener('change',async e=>{const f=e.target.files[0];if(!f)return;
 if(f.size>1024*1024){$('r').textContent='ファイルが1MBを超えています。';return;}
 $('text').value=await f.text();});
function positions(t,word){const out=[];let i=t.indexOf(word);
 while(i>=0&&out.length<5){const before=t.slice(0,i);
  out.push((before.split('\n').length)+'行目'+(i-before.lastIndexOf('\n'))+'文字目');
  i=t.indexOf(word,i+word.length);}return out;}
function runHyoki(){const t=$('text').value;hyText=t;
 if(!t.trim()){$('r').textContent='文章を入力してください。';return;}
 if(t.length>50000){$('r').textContent='50,000字を超えています。分けてください。';return;}
 const defs=[...HY_GROUPS,...($('syn').checked?HY_SYN:[])];
 hyGroups=[];
 for(const variants of defs){const found=variants.map(v=>({v,n:t.split(v).length-1}))
   .filter(x=>x.n>0);
  if(found.length>=2)hyGroups.push({variants:found,kind:'表記のゆれ'});}
 // full/half width latin
 const fullWords=[...new Set(t.match(/[Ａ-Ｚａ-ｚ]{2,}/g)||[])];
 for(const fw of fullWords){const half=fw.replace(/[Ａ-Ｚａ-ｚ]/g,
   c=>String.fromCharCode(c.charCodeAt(0)-0xFEE0));
  if(t.includes(half))hyGroups.push({variants:[{v:fw,n:t.split(fw).length-1},
   {v:half,n:t.split(half).length-1}],kind:'全角／半角'});}
 if($('caseCheck').checked){const words=t.match(/[A-Za-z]{3,}/g)||[];
  const byLower={};for(const w of words)(byLower[w.toLowerCase()]=byLower[w.toLowerCase()]||new Set()).add(w);
  for(const set of Object.values(byLower))if(set.size>=2)
   hyGroups.push({variants:[...set].map(v=>({v,n:t.split(v).length-1})),kind:'大文字小文字'});}
 if(!hyGroups.length){$('r').innerHTML='<p>辞書にある表記ゆれは見つかりませんでした。</p>';return;}
 $('r').innerHTML='<p><strong>'+hyGroups.length+'組</strong>の表記ゆれが見つかりました。'
  +'どれが正しいかは文書ごとの表記ルールで決まります。統一先を選んでください。</p>'
  +hyGroups.map((g,gi)=>{const rec=[...g.variants].sort((a,b)=>b.n-a.n)[0].v;
   return '<div><strong>'+g.variants.map(x=>eh(x.v)).join(' / ')+'</strong>（'+eh(g.kind)+'）<br>'
   +g.variants.map(x=>eh(x.v)+': '+x.n+'回（'+positions(t,x.v).join('、')+'）').join('<br>')
   +'<br><label>統一先 <select id="hy-'+gi+'">'
   +g.variants.map(x=>'<option value="'+eh(x.v)+'"'+(x.v===rec?' selected':'')+'>'+eh(x.v)
     +(x.v===rec?'（出現が多い）':'')+'</option>').join('')
   +'</select></label> <label><input type="checkbox" id="hy-skip-'+gi+'"> この組は直さない</label></div>';}).join('')
  +'<p><button onclick="applyHyoki()">選んだ統一先で直す</button></p><div id="hy-out"></div>';}
function applyHyoki(){let out=hyText;
 hyGroups.forEach((g,gi)=>{if($('hy-skip-'+gi).checked)return;
  const target=$('hy-'+gi).value;
  const others=g.variants.map(x=>x.v).filter(v=>v!==target).sort((a,b)=>b.length-a.length);
  for(const v of others)out=out.split(v).join('\u0001'+target+'\u0002');});
 out=out.replace(/[\u0001\u0002]/g,'');
 $('hy-out').innerHTML='<h3>統一後の文章</h3><pre style="white-space:pre-wrap">'+eh(out)+'</pre>'
  +'<p><button onclick="copyText(this.dataset.t,this)" data-t="'+eh(out)+'">コピー</button> '
  +'<button onclick="dlText(\'hyoki-fixed.txt\',this.dataset.t)" data-t="'+eh(out)+'">TXTで保存</button></p>';}
"""
        return tool(ctx, site, "同じ言葉の書き方の混在を検出して統一",
                    "サーバー／サーバなど同じ言葉の違う書き方を一覧にし、統一先を選んで直した文章を出す",
                    "文章を貼ると、同じ言葉が違う書き方で混ざっている箇所を一覧にします。統一先を選ぶと、直した文章を出せます。「正しい表記」の判定ではなく、同じ文章の中の不統一を見つけるツールです。",
                    form,
                    "初期表示の文では「サーバー／サーバ」「行う／行なう」「ウィンドウ／ウインドウ」「ID／ＩＤ」の組が見つかります。",
                    ["辞書にある組だけを検出します。辞書にないゆれは見つかりません。",
                     "置換は単純な文字列置換のため、別の言葉の一部を置き換える場合があります。直した文章は確認してください。",
                     "文章は送信されません。"], js)
    add("hyoki-yure-check", "表記ゆれ検出", "表記の混在検出と統一",
        "自前の表記ゆれ辞書", "辞書にある組のみ検出します。", build_hyoki)

    # 040 line-emoji-adjust -------------------------------------------------
    def build_line_emoji(site):
        form = (ta("text", "LINE配信文（5,000字まで）",
                   "週末クーポンのお知らせです。\n新メニューが登場しました。ご予約はこちらからどうぞ。", 5)
                + sel("mode", "操作", [("auto", "おまかせ"), ("add", "足す"), ("reduce", "減らす")], "auto")
                + sel("amount", "量", [("low", "控えめ"), ("mid", "ふつう"), ("high", "にぎやか")], "mid")
                + btn("runLine", "絵文字を調整する"))
        js = r"""
const LINE_EMOJI=[[/クーポン|割引|セール|お得/,'🎫'],[/予約|申込|申し込み/,'📅'],
 [/新メニュー|新商品|新発売|登場/,'✨'],[/ありがとう|感謝/,'🙏'],[/お知らせ|ご案内/,'📢'],
 [/期間限定|今だけ|締切|まで/,'⏰'],[/プレゼント|特典|無料/,'🎁'],[/おすすめ|人気/,'⭐'],
 [/春|桜/,'🌸'],[/夏|海/,'🌻'],[/秋|紅葉/,'🍁'],[/冬|雪|クリスマス/,'❄️'],
 [/誕生日|お祝い/,'🎂'],[/写真|動画/,'📷'],[/電話|お問い合わせ/,'📞'],
 [/住所|アクセス|店舗|来店/,'📍'],[/おいしい|美味しい|グルメ|ランチ|ディナー/,'🍽️'],
 [/美容|エステ|サロン/,'💆'],[/健康|体|運動/,'💪'],[/子ども|キッズ|家族/,'👨‍👩‍👧']];
const EMOJI_RE=/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}\u{FE0F}\u{200D}]/gu;
let lineOut='';
function countEmoji(s){return (s.match(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/gu)||[]).length;}
function runLine(){const t=$('text').value;
 if(!t.trim()){$('r').textContent='配信文を入力してください。';return;}
 if([...t].length>5000){$('r').textContent='5,000字を超えています。';return;}
 const mode=$('mode').value,amount=$('amount').value;
 const perLine={low:1,mid:2,high:3}[amount];
 const before=countEmoji(t);const changes=[];const notes=[];
 const apology=/申し訳|お詫び|謝罪|不具合|障害/.test(t);
 const lines=t.split('\n').map((line,li)=>{
  if(!line.trim())return line;
  const existing=countEmoji(line);
  let modeLine=mode;
  if(mode==='auto')modeLine=existing>perLine?'reduce':'add';
  if(modeLine==='reduce'){
   let kept=0;const removed=[];
   const out=line.replace(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]\uFE0F?/gu,m=>{
    kept++;if(kept<=perLine)return m;removed.push(m);return '';});
   removed.forEach(e=>changes.push('減らした: '+e+'（行'+(li+1)+'）'));
   return out.replace(/ {2,}/g,' ').trimEnd();}
  if(apology){notes.push('お詫びや障害のお知らせらしい文のため、絵文字は足しませんでした。');return line;}
  let out=line,added=existing;
  for(const[re,emoji]of LINE_EMOJI){if(added>=perLine)break;
   const m=line.match(re);
   if(m&&!out.includes(emoji)){out=out.replace(m[0],m[0]+emoji);added++;
    changes.push('足した: '+emoji+'（行'+(li+1)+'「'+m[0]+'」に反応）');}}
  return out;});
 lineOut=lines.join('\n');const after=countEmoji(lineOut);
 const lineCount=lines.filter(l=>l.trim()).length;
 $('r').innerHTML='<h3>調整後の文章</h3><pre style="white-space:pre-wrap">'+eh(lineOut)+'</pre>'
  +'<p>絵文字の数: '+before+' → '+after+'（目安の上限: 1行あたり'+perLine+'個 × '+lineCount+'行）</p>'
  +(changes.length?'<h3>変更一覧</h3><ul>'+changes.map(c=>'<li>'+eh(c)+'</li>').join('')+'</ul>'
   :'<p>変更はありませんでした。</p>')
  +(notes.length?'<p>'+notes.map(eh).join('<br>')+'</p>':'')
  +'<p><button onclick="copyText(lineOut,this)">調整後の文章をコピー</button></p>';}
"""
        return tool(ctx, site, "LINE配信文の絵文字を足す・減らす",
                    "配信文の内容に合う絵文字を足したり、多すぎる絵文字を減らしたりする",
                    "LINE公式アカウントの配信文を貼ると、キーワードに合う絵文字を足す、または多すぎる絵文字を減らします。変更一覧つきで、そのまま貼れる文章を返します。",
                    form,
                    "初期表示の文では「クーポン」に🎫、「新メニュー」に✨、「予約」に📅が付きます。量を「控えめ」にすると1行1個までになります。",
                    ["LINE独自のスタンプ絵文字は扱いません（Unicode絵文字のみ）。出典: https://developers.line.biz/en/docs/messaging-api/emoji-list/",
                     "お詫びや障害のお知らせらしい文には絵文字を足しません。文の雰囲気に合うか、送信前に確認してください。",
                     "配信文は送信されません。"], js)
    add("line-emoji-adjust", "LINE配信文の絵文字調整", "配信文への絵文字の追加・削減",
        "自前のキーワード辞書", "Unicode絵文字のみ扱います。", build_line_emoji)

    # 041 competitor-copy-analysis -----------------------------------------
    def build_competitor(site):
        blocks = ""
        samples = ["業界で選ばれています。導入実績は500社を超えました。月額9,800円から始められます。まずは無料相談へ。",
                   "お客様の声で高評価。返金保証つきで安心です。期間限定キャンペーン実施中。今すぐ申し込む。"]
        for i in range(5):
            blocks += (inp(f"name{i}", f"{i+1}社目の名前（任意）", f"競合{chr(65+i)}" if i < 2 else "")
                       + ta(f"body{i}", f"{i+1}社目の文章（LPやコピー）",
                            samples[i] if i < 2 else "", 4))
        form = blocks + btn("runComp", "訴求の種類ごとに分類する")
        js = r"""
const COMP_CATS=[
 ['価格',/円|価格|料金|安い|割引|無料|月額|費用/],
 ['実績の数字',/\d+\s*(社|件|人|%|％|万|年)|実績|導入/],
 ['口コミ・声',/お客様の声|口コミ|評価|レビュー|満足度/],
 ['権威・専門性',/専門家|医師|資格|受賞|認定|監修|特許/],
 ['保証・安心',/保証|返金|安心|サポート|アフター/],
 ['限定・期限',/限定|期間|今だけ|締切|残り|キャンペーン/],
 ['手軽さ',/簡単|手軽|すぐに|ワンクリック|手間なし|最短/],
 ['効果・ベネフィット',/効果|改善|アップ|増える|減る|解決|実現/],
 ['行動の促し',/申し込む|予約|相談|資料請求|今すぐ|はこちら|クリック|登録/],
 ['比較・優位',/他社|比べて|違い|選ばれ|人気|ランキング/],
 ['品質・こだわり',/品質|こだわり|厳選|素材|職人|手作り/],
 ['対象の指定',/向け|の方へ|初心者|法人|個人|女性|男性/]];
function runComp(){const companies=[];
 for(let i=0;i<5;i++){const body=$('body'+i).value.trim();if(!body)continue;
  if(body.length>20000){companies.push({name:$('name'+i).value.trim()||('競合'+'ABCDE'[i]),
   error:'20,000字を超えているため分析しませんでした。'});continue;}
  const sents=sentences(body);
  const rows=COMP_CATS.map(([cat,re])=>({cat,all:[],main:[]}));
  const other={cat:'その他',all:[],main:[]};
  for(const s of sents){let mainIdx=-1;
   COMP_CATS.forEach(([,re],ci)=>{if(re.test(s)){rows[ci].all.push(s);
    if(mainIdx<0)mainIdx=ci;}});
   if(mainIdx>=0)rows[mainIdx].main.push(s);else{other.all.push(s);other.main.push(s);}}
  companies.push({name:$('name'+i).value.trim()||('競合'+'ABCDE'[i]),
   total:sents.length,rows:[...rows,other]});}
 if(!companies.length){$('r').textContent='少なくとも1社の文章を入力してください。';return;}
 const seen={};companies.forEach(c=>{seen[c.name]=(seen[c.name]||0)+1;
  if(seen[c.name]>1)c.name=c.name+'（'+seen[c.name]+'）';});
 let html='';
 for(const c of companies){html+='<h3>'+eh(c.name)+'</h3>';
  if(c.error){html+='<p>'+eh(c.error)+'</p>';continue;}
  const top=[...c.rows].sort((a,b)=>b.main.length-a.main.length)[0];
  html+='<p>全'+c.total+'文。主分類で最も多いのは「'+eh(top.cat)+'」（'+top.main.length+'文、'
   +(c.total?Math.round(top.main.length/c.total*100):0)+'%）です。</p>';
  html+='<div class="twrap"><table><tr><th>種類</th><th>含む文</th><th>主分類の文</th><th>主分類の割合</th><th>該当文の例</th></tr>'
   +c.rows.map(r=>'<tr><td>'+eh(r.cat)+'</td><td>'+r.all.length+'</td><td>'+r.main.length+'</td><td>'
    +(c.total?Math.round(r.main.length/c.total*100):0)+'%</td><td>'
    +r.main.slice(0,3).map(s=>eh(s.length>80?s.slice(0,80)+'…':s)).join('<br>')+'</td></tr>').join('')
   +'</table></div>';}
 const valid=companies.filter(c=>!c.error);
 if(valid.length>=2){html+='<h3>比較表（主分類の割合%）</h3><div class="twrap"><table><tr><th>種類</th>'
  +valid.map(c=>'<th>'+eh(c.name)+'</th>').join('')+'</tr>'
  +valid[0].rows.map((r,ri)=>'<tr><td>'+eh(r.cat)+'</td>'
   +valid.map(c=>'<td>'+(c.total?Math.round(c.rows[ri].main.length/c.total*100):0)+'%</td>').join('')
   +'</tr>').join('')+'</table></div>';}
 $('r').innerHTML=html+'<p>分類はキーワードによる機械的な判定です。訴求の良し悪しや効果の予測はしません。結果は自分用の分析として使い、再配布しないでください。</p>';}
"""
        return tool(ctx, site, "競合コピーを訴求の種類ごとに分類して比較",
                    "LPやコピーの文章を訴求の種類12種に分け、最大5社を並べて比べる",
                    "競合のLPやコピーの文章を貼ると、1文ずつ訴求の種類（価格・実績の数字・口コミ・権威・保証・限定など12種）に分け、件数・割合・該当文を一覧にします。最大5社まで比べられます。自社の文章も1社として貼れます。",
                    form,
                    "初期表示の2社で実行すると、A社は実績の数字と価格、B社は口コミ・保証・限定が多い、といった違いが割合で見えます。",
                    ["LPの自動取得や画像内の文字の読み取りはしません。文章は貼り付けてください。",
                     "分類はキーワード判定で、文脈は理解しません。結果は自分用の分析で、再配布しないでください。",
                     "文章は送信されません。"], js)
    add("competitor-copy-analysis", "競合コピー分析", "訴求の種類ごとの分類と比較",
        "自前の訴求分類ルール（12種）", "キーワード判定です。", build_competitor)

    # 042 survey-free-text-sorter ------------------------------------------
    def build_survey(site):
        form = (ta("text", "自由記述（1行1回答）",
                   "価格が高いと感じた\nスタッフの対応が丁寧で良かった\n配送が遅くて困った\n味はおいしいが値段に見合わない\nまた利用したい", 6)
                + inp("file", "またはCSVファイル", "", "file", 'accept=".csv,text/csv"')
                + inp("col", "CSVの回答列（列名または番号、空欄なら1列目）", "")
                + ta("custom", "自分のテーマ（任意、1行に「テーマ名:キーワード,キーワード」）", "", 2)
                + chk("mask", "個人情報らしき表記を伏せて書き出す", True)
                + btn("runSurvey", "テーマ別に整理する"))
        js = r"""
const SURVEY_THEMES=[
 ['価格',/価格|値段|高い|安い|料金|費用|コスパ/],
 ['接客・対応',/スタッフ|対応|接客|店員|電話|問い合わせ/],
 ['配送・納期',/配送|届|納期|遅い|早い|送料/],
 ['品質',/品質|味|おいしい|美味しい|壊れ|不良|仕上がり/],
 ['使いやすさ',/使いやすい|使いにくい|分かりやすい|分かりにくい|操作|画面/],
 ['品揃え・内容',/品揃え|種類|メニュー|内容|量|サイズ/],
 ['清潔・環境',/清潔|汚い|きれい|店内|雰囲気|混雑/],
 ['再利用意向',/また|リピート|次回|おすすめ|紹介/]];
const POS=/良い|よかった|良かった|満足|おいしい|丁寧|早い|便利|うれしい|嬉しい|最高|好き/;
const NEG=/悪い|不満|高い|遅い|困った|残念|ひどい|使いにくい|分かりにくい|汚い|最悪/;
let surveyRows=[];
$('file').addEventListener('change',async e=>{const f=e.target.files[0];if(!f)return;
 const buf=await f.arrayBuffer();let text;
 try{text=new TextDecoder('utf-8',{fatal:true}).decode(buf);}
 catch(err){text=new TextDecoder('shift_jis').decode(buf);}
 const lines=text.split(/\r\n?|\n/).filter(l=>l.trim());
 if(!lines.length)return;
 const head=lines[0].split(',').map(s=>s.replace(/^"|"$/g,''));
 let colIdx=0;const col=$('col').value.trim();
 if(col){const byName=head.indexOf(col);colIdx=byName>=0?byName:Math.max(0,(+col||1)-1);}
 const answers=lines.slice(1).map(l=>{const cells=l.split(',');
  return (cells[colIdx]||'').replace(/^"|"$/g,'').trim();}).filter(Boolean);
 $('text').value=answers.join('\n');
 $('r').textContent='CSVから'+answers.length+'件の回答を読み込みました（列: '+(head[colIdx]||colIdx+1)+'）。';});
function maskPii(s){return s.replace(/[\w.+-]+@[\w-]+\.[\w.]+/g,'[メール]')
 .replace(/0\d{1,4}-\d{1,4}-\d{3,4}/g,'[電話]').replace(/\d{3}-\d{4}/g,'[郵便番号]');}
function runSurvey(){let lines=$('text').value.split('\n').map(s=>s.trim()).filter(Boolean);
 if(!lines.length){$('r').textContent='回答を入力してください。';return;}
 let note='';
 if(lines.length>5000){note='5,000行を超えた分は切り捨てました。';lines=lines.slice(0,5000);}
 lines=lines.map(l=>l.slice(0,1000));
 const themes=[...SURVEY_THEMES];
 for(const line of $('custom').value.split('\n')){const m=line.split(/[:：]/);
  if(m.length<2||themes.length>=18)continue;
  const kws=m[1].split(/[,、，]/).map(s=>s.trim()).filter(Boolean).slice(0,20);
  if(kws.length)themes.push([m[0].trim(),new RegExp(kws.map(k=>
   k.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).join('|'))]);}
 surveyRows=lines.map((text,i)=>{const hit=themes.filter(([,re])=>re.test(text)).map(([n])=>n);
  const p=POS.test(text),n=NEG.test(text);
  const senti=p&&n?'混在':(p?'ポジティブ':(n?'ネガティブ':'中立'));
  return{no:i+1,text,themes:hit.length?hit:['その他'],senti};});
 const total=surveyRows.length;
 const tableRows=themes.map(([name])=>name).concat(['その他']).map(name=>{
  const rows=surveyRows.filter(r=>r.themes.includes(name));
  const c=s=>rows.filter(r=>r.senti===s).length;
  return{name,n:rows.length,pct:Math.round(rows.length/total*100),
   pos:c('ポジティブ'),neg:c('ネガティブ'),mix:c('混在'),neu:c('中立'),rows};});
 const otherText=surveyRows.filter(r=>r.themes.includes('その他')).map(r=>r.text).join('\n');
 const freq={};
 for(const w of otherText.matchAll(/[一-鿿]{2,}|[ァ-ヴー]{3,}/g))freq[w[0]]=(freq[w[0]]||0)+1;
 const candidates=Object.entries(freq).sort((a,b)=>b[1]-a[1]).slice(0,10);
 $('r').innerHTML=(note?'<p>'+note+'</p>':'')
  +'<p>回答 '+total+'件（複数テーマに当たる回答は重複して数えます）</p>'
  +'<div class="twrap"><table><tr><th>テーマ</th><th>件数</th><th>割合</th><th>ポジティブ</th><th>ネガティブ</th><th>混在</th><th>中立</th></tr>'
  +tableRows.map(r=>'<tr><td>'+eh(r.name)+'</td><td>'+r.n+'</td><td>'+r.pct+'%</td><td>'+r.pos
   +'</td><td>'+r.neg+'</td><td>'+r.mix+'</td><td>'+r.neu+'</td></tr>').join('')+'</table></div>'
  +tableRows.filter(r=>r.n).map(r=>'<details><summary>'+eh(r.name)+'（'+r.n+'件）</summary><ul>'
   +r.rows.slice(0,50).map(x=>'<li>['+x.senti+'] '+eh(x.text)+'</li>').join('')+'</ul>'
   +(r.n>50?'<p>残りはCSVで確認してください。</p>':'')+'</details>').join('')
  +(candidates.length?'<p>「その他」からの頻出語候補: '
   +candidates.map(([w,n])=>eh(w)+'（'+n+'）').join('、')
   +'　→ 自分のテーマ欄に足すと振り分けられます。</p>':'')
  +'<p><button onclick="downloadSurvey()">テーマつきCSVを保存</button></p>';}
function downloadSurvey(){const mask=$('mask').checked;
 const rows=[['番号','回答','テーマ','感情']];
 for(const r of surveyRows)rows.push([r.no,mask?maskPii(r.text):r.text,r.themes.join('/'),r.senti]);
 dlText('survey-sorted.csv','\ufeff'+rows.map(r=>r.map(v=>'"'+String(v).replace(/"/g,'""')+'"').join(',')).join('\n'),
  'text/csv;charset=utf-8');}
"""
        return tool(ctx, site, "アンケート自由記述をテーマ別に整理",
                    "自由記述をテーマ別に振り分け、件数・割合・感情の内訳とCSV書き出しを行う",
                    "アンケートの自由記述（1行1回答）を貼るかCSVで読み込むと、テーマ別（価格・接客・配送など8テーマ＋自分のテーマ）に振り分け、件数・割合・ポジティブ／ネガティブの内訳・代表的な声を一覧にします。",
                    form,
                    "初期表示の5件では「価格」2件、「接客・対応」1件、「配送・納期」1件などに分かれ、感情の内訳も出ます。",
                    ["辞書とルールによる分類です。文脈の理解や皮肉の判定、辞書にない言い回しの分類はできません。",
                     "個人情報らしき表記（メール・電話・郵便番号）は、書き出し時に伏せる設定が初期値です。",
                     "回答は送信されません。"], js)
    add("survey-free-text-sorter", "お客様の声の整理", "自由記述のテーマ別振り分けと集計",
        "自前のテーマ・感情辞書", "辞書による分類です。", build_survey)

    # 043 email-subject-ab (T4 reduced to rule-based) -----------------------
    def build_subject(site):
        form = (ta("body", "メールの本文（20〜4,000字）",
                   "春の新メニューが始まります。3月31日まで、ランチセットが20%オフです。ご予約はお早めにどうぞ。", 6)
                + sel("goal", "目的", [("open", "開封を増やす"), ("click", "クリックを増やす"),
                      ("reply", "返信をもらう")], "open")
                + sel("tone", "口調", [("polite", "です・ます"), ("casual", "やわらかい"), ("plain", "簡潔")], "polite")
                + inp("reader", "読者（任意、例: 30代の子育て中の女性）", "")
                + inp("maxlen", "件名の文字数上限（15〜40）", "30", "number", 'min="15" max="40"')
                + btn("runSubject", "件名案を作る"))
        js = r"""
let subjectList=[];
function runSubject(){const body=$('body').value.trim();
 if(body.length<20){$('r').textContent='本文が短すぎます（20字以上入れてください）。';return;}
 if(body.length>4000){$('r').textContent='本文が4,000字を超えています。';return;}
 const maxLen=Math.min(40,Math.max(15,num('maxlen')||30));
 const nums=[...new Set(body.match(/\d+(?:[.,]\d+)?(?:%|％|円|日|月|名|件|倍|割)?/g)||[])];
 const dates=body.match(/\d{1,2}月\d{1,2}日(?:まで|から)?/)||[];
 const keywords=[...new Set((body.match(/[一-鿿]{2,6}|[ァ-ヴー]{3,}/g)||[])
  .filter(w=>!/です|ます|ください|お知らせ|ご案内/.test(w)))].slice(0,6);
 const kw=keywords[0]||'お知らせ',kw2=keywords[1]||'';
 const reader=$('reader').value.trim();
 const goal=$('goal').value;
 const cta=goal==='click'?'詳細はこちら':(goal==='reply'?'ご返信をお待ちしています':'ご確認ください');
 const angles=[
  ['数字',nums.length?nums[0]+'のご案内：'+kw:kw+'の数字で見るポイント'],
  ['質問',kw+'はもうご存じですか？'],
  ['利益の明示',(reader?reader+'へ：':'')+kw+(kw2?'と'+kw2:'')+'のお知らせ'],
  ['期限・時期',dates.length?dates[0]+'：'+kw:kw+'の時期が近づいています'],
  ['好奇心の間',kw+'の、知っておきたいこと']];
 const NG=/必\u305a|絶対|No\u002e?1|最\u5b89/;
 subjectList=angles.map(([angle,text])=>{
  let t=text;if(t.length>maxLen)t=t.slice(0,maxLen);
  const usedNums=t.match(/\d+(?:[.,]\d+)?(?:%|％|円|日|月|名|件|倍|割)?/g)||[];
  const numOk=usedNums.every(n=>body.includes(n.replace(/[%％]$/,''))||nums.includes(n));
  return{angle,text:t,len:[...t].length,ng:NG.test(t),numOk,
   score:(t.length>=15&&t.length<=maxLen?2:0)+(nums.length&&/\d/.test(t)?1:0)
    +(goal==='open'&&/？/.test(t)?1:0)+(dates.length&&/\d+月/.test(t)?1:0)};});
 const ranked=[...subjectList].sort((a,b)=>b.score-a.score);
 const pick=[ranked[0],ranked.find(s=>s.angle!==ranked[0].angle&&s.text!==ranked[0].text)||ranked[1]];
 $('r').innerHTML='<p>切り口の違う5案です（本文にある数字だけを使っています）。</p>'
  +'<div class="twrap"><table><tr><th>切り口</th><th>件名案</th><th>文字数</th><th>検査</th></tr>'
  +subjectList.map(s=>'<tr><td>'+eh(s.angle)+'</td><td>'+eh(s.text)+'</td><td>'+s.len+'字</td><td>'
   +(s.len<=maxLen?'長さOK':'長さ超過')+' / '+(s.ng?'NG語あり':'NG語なし')
   +' / '+(s.numOk?'数字は本文と一致':'数字を確認')+'</td></tr>').join('')+'</table></div>'
  +'<p><strong>ABテストに回す候補:</strong> 「'+eh(pick[0].text)+'」（'+eh(pick[0].angle)+'）と「'
  +eh(pick[1].text)+'」（'+eh(pick[1].angle)+'）。切り口が違い、長さが上限に収まっている組み合わせです。</p>'
  +'<p><button onclick="copyText(subjectList.map(s=>s.angle+\': \'+s.text).join(\'\\n\'),this)">5案をコピー</button></p>'
  +'<p>開封率が上がる保証はありません。結果は実際の配信で確かめてください。本文にない数字・割引・期限は足していません。</p>';}
"""
        return tool(ctx, site, "本文から切り口の違うメール件名5案とAB候補",
                    "メール本文から数字・質問・利益・期限・好奇心の5つの切り口で件名案を作る",
                    "配信予定の本文を貼ると、切り口の異なる件名を5案出し、ABテストに回すとよい2案と理由を示します。件名は本文にある内容だけを根拠にし、本文にない数字・割引・期限は足しません。",
                    form,
                    "初期表示の本文では「20%のご案内：新メニュー」「3月31日まで：新メニュー」など、本文の数字と期限を使った案が出ます。",
                    ["本来はLLMで言い換える設計（T4）ですが、このページは外部送信をしないルールベース生成に縮小しています。本文のキーワードと数字を型に差し込む方式のため、表現の幅は限られます。",
                     "件名の文字数上限30字は、スマホで切れにくい長さの運営者の目安です。",
                     "本文は送信されません。"], js)
    add("email-subject-ab", "メール件名ABテスト案", "切り口別の件名5案とAB候補",
        "自前のテンプレート生成（T4の縮小版）", "ルールベース生成に縮小しています。", build_subject)

    # 044 ja-translate-localize (T4 reduced) --------------------------------
    def build_translate(site):
        form = (ta("text", "日本語の文章（800字まで）",
                   "お世話になっております。来月1日に、3万円の請求書をお送りいたします。ご確認のほどよろしくお願いいたします。", 5)
                + sel("lang", "訳す言語", [("en-US", "英語（米国）"), ("en-GB", "英語（英国）"),
                      ("zh-CN", "中国語（簡体字）"), ("zh-TW", "中国語（繁体字）")], "en-US")
                + sel("scene", "使う場面", [("email", "ビジネスメール"), ("product", "商品説明"),
                      ("sns", "SNS投稿"), ("travel", "観光案内"), ("general", "一般")], "email")
                + sel("tone", "丁寧さ", [("formal", "ていねい"), ("neutral", "ふつう"), ("casual", "くだけた")], "formal")
                + btn("runTrans", "下訳と要確認箇所を出す"))
        js = r"""
const PHRASES=[
 ['お世話になっております','Thank you for your continued support.','承蒙关照。','承蒙關照。'],
 ['よろしくお願いいたします','Thank you for your cooperation.','请多关照。','請多關照。'],
 ['よろしくお願いします','Thank you in advance.','请多关照。','請多關照。'],
 ['ありがとうございます','Thank you very much.','非常感谢。','非常感謝。'],
 ['申し訳ありません','We sincerely apologize.','非常抱歉。','非常抱歉。'],
 ['ご確認ください','Please check the following.','请确认。','請確認。'],
 ['お送りいたします','We will send it to you.','我们将发送给您。','我們將寄送給您。'],
 ['請求書','invoice','发票','發票'],['予約','reservation','预约','預約'],
 ['料金','price','价格','價格'],['割引','discount','折扣','折扣'],
 ['送料無料','free shipping','免运费','免運費'],['在庫','stock','库存','庫存'],
 ['営業時間','business hours','营业时间','營業時間'],['定休日','closed day','休息日','休息日'],
 ['お知らせ','notice','通知','通知'],['新商品','new product','新产品','新產品'],
 ['期間限定','limited time only','限时','限時'],['税込','tax included','含税','含稅'],
 ['税別','tax excluded','不含税','不含稅'],['住所','address','地址','地址'],
 ['電話番号','phone number','电话号码','電話號碼'],['名前','name','姓名','姓名']];
const KANJI_CN={'円':'日元','万':'万','億':'亿','国':'国','語':'语','時':'时','間':'间','売':'卖','買':'买','駅':'站','広':'广','発':'发','着':'着','様':'样','御':'御','礼':'礼','謝':'谢','確':'确','認':'认','請':'请','書':'书','類':'类','数':'数','量':'量','額':'额'};
const KANJI_TW={'円':'日圓','万':'萬','億':'億','国':'國','語':'語','時':'時','間':'間','売':'賣','買':'買','駅':'站','広':'廣','発':'發','様':'樣','謝':'謝','確':'確','認':'認','請':'請','書':'書','類':'類','数':'數','量':'量','額':'額'};
function runTrans(){const t=$('text').value.trim();
 if(!t){$('r').textContent='日本語の文章を入力してください。';return;}
 if([...t].length>800){$('r').textContent='800字を超えています。分けてください。';return;}
 const lang=$('lang').value;const col=lang.startsWith('en')?1:(lang==='zh-CN'?2:3);
 const checks=[];
 for(const m of t.matchAll(/(\d+(?:\.\d+)?)\s*(万|億)\s*円/g))
  checks.push(['金額',m[0],'英語では '+(m[2]==='万'?Number(m[1])*10000:Number(m[1])*100000000).toLocaleString()
   +' yen のように桁を展開します。現地通貨への換算は為替レートの確認が必要です。']);
 for(const m of t.matchAll(/(\d{1,2})月(\d{1,2})日/g))
  checks.push(['日付',m[0],'英語（米国）では '+m[1]+'/'+m[2]+'、英語（英国）では '+m[2]+'/'+m[1]
   +' の順です。月名で書くと取り違えを防げます。']);
 for(const m of t.matchAll(/(令和|平成|昭和)(\d+)年/g))
  checks.push(['元号',m[0],'西暦に直して書くのが無難です。']);
 if(/お世話になって|よろしくお願い|いただけます|くださいませ/.test(t))
  checks.push(['敬語','定型の挨拶・依頼','直訳せず、現地の定型表現に置き換える箇所です（下訳の定型句を参照）。']);
 if(/[ァ-ヴー]{3,}/.test(t))
  checks.push(['カタカナ語',(t.match(/[ァ-ヴー]{3,}/g)||[]).join('、'),'和製英語の可能性があるため、意味を確認してください。']);
 let draft=t;const used=[];
 for(const p of[...PHRASES].sort((a,b)=>b[0].length-a[0].length)){
  if(draft.includes(p[0])){draft=draft.split(p[0]).join(' '+p[col]+' ');used.push([p[0],p[col]]);}}
 if(lang==='zh-CN'||lang==='zh-TW'){const map=lang==='zh-CN'?KANJI_CN:KANJI_TW;
  draft=[...draft].map(ch=>map[ch]||ch).join('');}
 draft=draft.replace(/ {2,}/g,' ').trim();
 const remain=(draft.match(/[ぁ-んァ-ヴ一-鿿]+/g)||[]).join('、');
 $('r').innerHTML='<h3>下訳（定型句と用語だけを置き換えたもの）</h3>'
  +'<pre style="white-space:pre-wrap">'+eh(draft)+'</pre>'
  +(used.length?'<p>置き換えた定型句・用語: '+used.map(u=>eh(u[0])+' → '+eh(u[1])).join(' / ')+'</p>':'')
  +(remain?'<p>未訳の部分: '+eh(remain.slice(0,200))+'</p>':'')
  +'<h3>ローカライズ要確認の箇所（'+checks.length+'件）</h3>'
  +(checks.length?'<ul>'+checks.map(c=>'<li>['+eh(c[0])+'] '+eh(c[1])+' — '+eh(c[2])+'</li>').join('')+'</ul>'
   :'<p>金額・日付・元号などの要確認箇所は見つかりませんでした。</p>')
  +'<p><button onclick="copyText(this.dataset.t,this)" data-t="'+eh(draft)+'">下訳をコピー</button></p>'
  +'<p>このページは外部送信をしないため、全文の自然な翻訳はできません（縮小実装）。定型句・用語の下訳と、単位・日付・敬語など現地向けに直すべき箇所の検出までを行います。公式文書・契約書・医療・法律文書には使わないでください。翻訳の正確さは保証しません。</p>';}
"""
        return tool(ctx, site, "翻訳の下訳とローカライズ要確認箇所の検出",
                    "日本語の定型句・用語の下訳と、金額・日付・敬語など現地向けに直す箇所の検出",
                    "日本語の短い文章を入れると、定型句と用語を英語・中国語に置き換えた下訳と、万・億の単位、年月日、円、敬語など「現地の言い回しに直すべき箇所」の一覧を出します。",
                    form,
                    "初期表示の文では「お世話になっております」「請求書」「よろしくお願いいたします」が定型句として置き換わり、「3万円」は桁の展開が必要な金額として挙がります。",
                    ["本来はLLMで現地の言い回しに書き換える設計（T4）ですが、このページは外部送信をしない縮小版です。全文の自然な翻訳や逆翻訳はできません。",
                     "公式文書・契約書・医療・法律文書の翻訳には使わないでください。ネイティブ校閲の代わりにはなりません。",
                     "文章は送信されません。"], js)
    add("ja-translate-localize", "翻訳＋ローカライズ", "定型句の下訳と要確認箇所の検出",
        "自前の定型句・用語辞書（T4の縮小版）", "全文翻訳はできません。", build_translate)

    # 045 ad-text-fit -------------------------------------------------------
    def build_adfit(site):
        form = (sel("preset", "媒体・枠（上限の目安）",
                    [("30,half2", "Google 検索広告 見出し（半角換算30）"),
                     ("90,half2", "Google 検索広告 説明文（半角換算90）"),
                     ("15,full1", "Yahoo!広告 見出し（全角15字）"),
                     ("19,full1", "Yahoo!広告 説明文（全角19字）"),
                     ("20,full1", "LINE広告 タイトル（全角20字）"),
                     ("custom", "自分で入れる")], "30,half2")
                + inp("limit", "上限（字数）", "30", "number", 'min="1" max="10000"')
                + sel("counting", "数え方", [("half2", "全角2・半角1"), ("full1", "全角半角ともに1")], "half2")
                + ta("text", "広告文（1行に1本、最大30行）",
                     "春の新メニュー登場！期間限定ランチセットがお得です\n手作りミルクティーの専門店｜駅から徒歩3分", 5)
                + btn("runAdFit", "文字数を数えて短縮案を出す"))
        js = r"""
$('preset').addEventListener('change',()=>{const v=$('preset').value;
 if(v==='custom')return;const[limit,counting]=v.split(',');
 $('limit').value=limit;$('counting').value=counting;});
function adCount(s,mode){if(mode==='full1')return [...s].length;
 let n=0;for(const ch of s)n+=ch.codePointAt(0)<128?1:2;return n;}
function shortenStages(s,limit,mode){
 const stages=[];
 let cur=s.replace(/[\s　]+/g,'');
 stages.push(['空白を除く',cur]);
 cur=cur.replace(/[！!？?。、・…]/g,'');
 stages.push(['句読点・記号を除く',cur]);
 cur=cur.replace(/とても|すごく|大変|ぜひ|今すぐ|おすすめの|人気の/g,'');
 stages.push(['飾りの言葉を除く',cur]);
 cur=cur.replace(/です$|ます$|しています$|できます$/,'');
 stages.push(['文末を簡潔に',cur]);
 if(adCount(cur,mode)>limit){let cut='';
  for(const ch of cur){if(adCount(cut+ch,mode)>limit)break;cut+=ch;}
  stages.push(['上限で切る（要確認）',cut]);}
 return stages.filter((st,i)=>i===0||st[1]!==stages[i-1][1]);}
function runAdFit(){const limit=Math.max(1,num('limit')||30),mode=$('counting').value;
 const lines=$('text').value.split('\n').slice(0,30);
 const cards=[];
 lines.forEach((line,i)=>{const s=line.trim();if(!s)return;
  if(s.length>1000){cards.push('<div>'+(i+1)+'行目: 1,000字を超えているため処理しませんでした。</div>');return;}
  const n=adCount(s,mode);const over=n-limit;
  const protect=/\d|まで|から|限定|条件|※/.test(s);
  let html='<div><strong>'+(i+1)+'行目</strong> '+eh(s)+'<br>数え方「'
   +(mode==='half2'?'全角2・半角1':'全角半角ともに1')+'」で '+n+' / 上限 '+limit
   +(over>0?'（<strong>'+over+'字超過</strong>）':'（収まっています）');
  if(over>0){html+='<ul>'+shortenStages(s,limit,mode).map(([label,text])=>
    '<li>'+label+': '+eh(text)+'（'+adCount(text,mode)+'字'
    +(adCount(text,mode)<=limit?'・収まる':'・まだ超過')+'）</li>').join('')+'</ul>';
   if(protect)html+='<p>数字・期限・条件らしい表現を含みます。短縮で条件や注記を削らないよう確認してください。</p>';}
  cards.push(html+'</div>');});
 $('r').innerHTML=cards.length?cards.join(''):'<p>広告文を入力してください。</p>';}
"""
        return tool(ctx, site, "広告文の文字数カウントと段階別の短縮案",
                    "媒体の数え方で広告文の文字数を数え、超過時は意味が変わりにくい順の短縮案を出す",
                    "広告文を貼ると、上限に対して何字かを媒体の数え方（全角2・半角1など）で出し、超えていれば意味が変わりにくい順に短くした候補を段階ごとに見せます。",
                    form,
                    "上限30（半角換算）で初期表示の1行目を数えると超過が表示され、空白除去→記号除去→飾りの言葉除去の順に短縮案が出ます。",
                    ["媒体の上限値は運営者の目安です。入稿前に各媒体の最新の仕様を確認してください（「自分で入れる」で上限と数え方を変更できます）。",
                     "広告表現の適否の判定や効果の予測はしません。数字・期限・条件・注記は短縮で削らないよう、案を人が確認してください。",
                     "広告文は送信されません。"], js)
    add("ad-text-fit", "広告文の文字数合わせ", "媒体別の文字数カウントと短縮案",
        "自前の数え方・短縮ルール", "上限値は目安です。", build_adfit)

    # 046 table-to-image ----------------------------------------------------
    def build_table_image(site):
        form = (ta("text", "表を貼り付け（タブ区切り／カンマ区切り）",
                   "商品\t価格\t在庫\nミルクティー\t480\t12\nカフェラテ\t520\t8\n抹茶ラテ\t560\t0", 6)
                + inp("file", "または .csv / .tsv / .txt ファイル", "", "file", 'accept=".csv,.tsv,.txt"')
                + chk("header", "1行目を見出しにする", True)
                + sel("theme", "配色", [("simple", "シンプル"), ("stripe", "しま模様"), ("mono", "モノクロ")], "simple")
                + inp("fontsize", "文字サイズ（12〜24px）", "16", "number", 'min="12" max="24"')
                + sel("bg", "背景", [("white", "白"), ("transparent", "透明")], "white")
                + sel("scale", "書き出し倍率", [("1", "1倍"), ("2", "2倍"), ("3", "3倍")], "2")
                + inp("title", "タイトル（任意）", "")
                + btn("runTableImg", "表の画像を作る")
                + '<p><canvas id="cv" style="max-width:100%"></canvas></p>')
        js = r"""
function parseTable(t){const lines=t.replace(/\r\n?/g,'\n').split('\n').filter(l=>l.length);
 const delim=lines[0]&&lines[0].includes('\t')?'\t':',';
 return lines.map(l=>l.split(delim).map(c=>c.trim()));}
$('file').addEventListener('change',async e=>{const f=e.target.files[0];if(!f)return;
 if(f.size>100*1024){$('r').textContent='ファイルが100KBを超えています。';return;}
 $('text').value=await f.text();});
function runTableImg(){const t=$('text').value;
 if(!t.trim()){$('r').textContent='表を貼り付けてください。';return;}
 if(t.length>20000){$('r').textContent='20,000字を超えています。';return;}
 const rows=parseTable(t);
 if(rows.length>200||Math.max(...rows.map(r=>r.length))>30){
  $('r').textContent='200行・30列までです。範囲を小さくしてください。';return;}
 const cols=Math.max(...rows.map(r=>r.length));
 const fs=Math.min(24,Math.max(12,num('fontsize')||16));
 const pad=fs*0.6,rowH=fs*1.9,title=$('title').value.trim().slice(0,40);
 const meas=document.createElement('canvas').getContext('2d');
 meas.font=fs+'px sans-serif';
 const widths=Array.from({length:cols},(_,ci)=>
  Math.min(360,Math.max(...rows.map(r=>meas.measureText(r[ci]||'').width))+pad*2));
 const W=Math.ceil(widths.reduce((a,b)=>a+b,0))+2;
 const titleH=title?fs*2.2:0;
 const H=Math.ceil(titleH+rows.length*rowH)+2;
 let scale=+$('scale').value;
 while(scale>1&&(W*scale>8000||H*scale>8000||W*H*scale*scale>16000000))scale--;
 const cv=$('cv');cv.width=W*scale;cv.height=H*scale;
 cv.style.width=W+'px';
 const c=cv.getContext('2d');c.scale(scale,scale);
 const theme=$('theme').value;
 if($('bg').value==='white'){c.fillStyle='#ffffff';c.fillRect(0,0,W,H);}
 c.textBaseline='middle';
 if(title){c.fillStyle='#212121';c.font='bold '+fs*1.25+'px sans-serif';
  c.textAlign='left';c.fillText(title,pad,titleH/2);}
 const headBg=theme==='mono'?'#424242':'#1565c0';
 rows.forEach((row,ri)=>{const y=titleH+ri*rowH;const isHead=$('header').checked&&ri===0;
  if(isHead){c.fillStyle=headBg;c.fillRect(0,y,W,rowH);}
  else if(theme==='stripe'&&ri%2===0){c.fillStyle='#e3f2fd';c.fillRect(0,y,W,rowH);}
  c.strokeStyle='#bdbdbd';c.lineWidth=1;c.strokeRect(0.5,y+0.5,W-1,rowH);
  let x=0;c.font=(isHead?'bold ':'')+fs+'px sans-serif';
  row.forEach((cell,ci)=>{const numeric=/^-?[\d,]+(\.\d+)?%?$/.test(cell);
   c.fillStyle=isHead?'#ffffff':'#212121';
   c.textAlign=numeric&&!isHead?'right':'left';
   let text=cell;
   while(text&&c.measureText(text).width>widths[ci]-pad*2)text=text.slice(0,-1);
   if(text!==cell)text=text.slice(0,-1)+'…';
   c.fillText(text,numeric&&!isHead?x+widths[ci]-pad:x+pad,y+rowH/2);
   c.strokeRect(x+0.5,y+0.5,widths[ci],rowH);x+=widths[ci];});});
 $('r').innerHTML='<p>'+rows.length+'行×'+cols+'列 / 画像 '+cv.width+'×'+cv.height+'px（'+scale+'倍）</p>'
  +'<p><button onclick="dl(\'table.png\',blobOf($(\'cv\')))">PNGで保存</button> '
  +'<button onclick="copyTablePng(this)">画像をコピー</button></p>';
 if(scale<+$('scale').value)$('r').innerHTML+='<p>端末の描画上限のため倍率を下げました。</p>';}
function blobOf(cv){const s=atob(cv.toDataURL('image/png').split(',')[1]);
 const a=new Uint8Array(s.length);for(let i=0;i<s.length;i++)a[i]=s.charCodeAt(i);
 return new Blob([a],{type:'image/png'});}
async function copyTablePng(btn){try{await navigator.clipboard.write(
 [new ClipboardItem({'image/png':blobOf($('cv'))})]);btn.textContent='コピーしました';}
 catch(e){$('r').textContent='このブラウザでは画像コピーが使えませんでした。PNGで保存してください。';}}
"""
        return tool(ctx, site, "貼り付けた表を整ったPNG画像にする",
                    "スプレッドシートからコピーした表を、数字は右寄せで整えたPNG画像にする",
                    "GoogleスプレッドシートやExcelで範囲をコピーして貼ると、チャットや資料に貼れる整った表のPNG画像ができます。数字は右寄せ・文字は左寄せに自動でそろえます。",
                    form,
                    "初期表示の表で実行すると、見出し行が色つき、価格と在庫が右寄せの画像が出ます。配色・文字サイズ・倍率を変えて作り直せます。",
                    ["表の編集・グラフ化・数式の計算・シートURLからの取得はしません。長い文字は列幅に合わせて省略表示します。",
                     "表の中身は送信されません。"], js)
    add("table-to-image", "表の画像化", "貼り付けた表をPNG画像に変換",
        "自前の描画ロジック（Canvas）", "長い文字は省略表示します。", build_table_image)

    # 047 csv-mojibake-fix --------------------------------------------------
    def build_mojibake(site):
        form = (sel("mode", "モード", [("file", "A ファイルを直す"), ("text", "B 化けた文字を戻す")], "file")
                + inp("file", "CSV/TSV/TXTファイル（10MBまで）", "", "file", 'accept=".csv,.tsv,.txt"')
                + ta("text", "化けた文字列を貼り付け（モードB）", "縺薙ｓ縺ｫ縺｡縺ｯ", 4)
                + btn("runMoji", "直す"))
        js = r"""
let mojiText='',mojiName='fixed';
let sjisMap=null;
function buildSjisMap(){if(sjisMap)return sjisMap;sjisMap=new Map();
 const dec=new TextDecoder('shift_jis');
 for(let hi=0x81;hi<=0xFC;hi++){if(hi>0x9F&&hi<0xE0)continue;
  for(let lo=0x40;lo<=0xFC;lo++){if(lo===0x7F)continue;
   const s=dec.decode(new Uint8Array([hi,lo]));
   if(s.length===1&&s!=='\ufffd'&&!sjisMap.has(s))sjisMap.set(s,[hi,lo]);}}
 for(let i=0xA1;i<=0xDF;i++){const s=dec.decode(new Uint8Array([i]));
  if(s.length===1&&!sjisMap.has(s))sjisMap.set(s,[i]);}
 return sjisMap;}
function encodeSjis(text){const map=buildSjisMap();const bytes=[];let lost=0;
 for(const ch of text){const code=ch.codePointAt(0);
  if(code<128)bytes.push(code);
  else if(map.has(ch))bytes.push(...map.get(ch));
  else{bytes.push(0x3F);lost++;}}
 return{bytes:new Uint8Array(bytes),lost};}
function scoreText(s){const jp=(s.match(/[ぁ-んァ-ヴ一-鿿]/g)||[]).length;
 const bad=(s.match(/\ufffd/g)||[]).length;return jp-bad*5;}
function previewTable(text){const lines=text.split(/\r\n?|\n/).slice(0,20);
 const delim=lines[0]&&lines[0].includes('\t')?'\t':',';
 return '<div class="twrap"><table>'+lines.map((l,i)=>'<tr>'
  +l.split(delim).slice(0,10).map(c=>i===0?'<th>'+eh(c)+'</th>':'<td>'+eh(c)+'</td>').join('')
  +'</tr>').join('')+'</table></div>';}
async function runMoji(){const mode=$('mode').value;
 if(mode==='text'){const t=$('text').value;
  if(!t.trim()){$('r').textContent='化けた文字列を貼り付けてください。';return;}
  const candidates=[];
  try{const{bytes}=encodeSjis(t);
   const fixed=new TextDecoder('utf-8',{fatal:true}).decode(bytes);
   candidates.push(['Shift_JISとして読んだUTF-8を戻した',fixed]);}catch(e){}
  try{const bytes=new Uint8Array([...t].map(ch=>ch.codePointAt(0)&255));
   const fixed=new TextDecoder('utf-8',{fatal:true}).decode(bytes);
   if(scoreText(fixed)>scoreText(t))candidates.push(['Latin-1として読んだUTF-8を戻した',fixed]);}catch(e){}
  try{const{bytes}=encodeSjis(t);
   const fixed=new TextDecoder('utf-8').decode(bytes);
   if(scoreText(fixed)>0&&!candidates.length)
    candidates.push(['一部だけ戻せた可能性（置換文字を含む）',fixed]);}catch(e){}
  if(!candidates.length){$('r').innerHTML='<p>戻せる形が見つかりませんでした。元のバイトが失われている場合（置換文字になっている等）は、全文を戻せないことがあります。</p>';return;}
  mojiText=candidates[0][1];
  $('r').innerHTML='<p>'+eh(candidates[0][0])+'結果です。</p>'
   +'<pre style="white-space:pre-wrap">'+eh(mojiText.slice(0,3000))+'</pre>'
   +'<p><button onclick="copyText(mojiText,this)">戻した文章をコピー</button> '
   +'<button onclick="dlText(\'fixed.csv\',mojiText,\'text/csv;charset=utf-8\')">CSVで保存</button></p>';
  return;}
 const f=$('file').files[0];
 if(!f){$('r').textContent='ファイルを選んでください。';return;}
 if(f.size>10*1024*1024){$('r').textContent='10MBを超えています。';return;}
 const buf=new Uint8Array(await f.arrayBuffer());
 mojiName=f.name.replace(/\.[^.]*$/,'')||'fixed';
 let detected='',text='';
 const hasBom=buf[0]===0xEF&&buf[1]===0xBB&&buf[2]===0xBF;
 try{text=new TextDecoder('utf-8',{fatal:true}).decode(buf);
  detected='UTF-8'+(hasBom?'（BOMつき）':'（BOMなし。Excelで開くと化ける場合があります）');}
 catch(e){text=new TextDecoder('shift_jis').decode(buf);detected='Shift_JIS';}
 mojiText=text.replace(/^\ufeff/,'');
 $('r').innerHTML='<p>判定した文字コード: <strong>'+eh(detected)+'</strong></p>'
  +'<h3>先頭20行のプレビュー</h3>'+previewTable(mojiText)
  +'<p><button onclick="dl(\''+eh(mojiName)+'_utf8.csv\',new Blob([\'\\ufeff\'+mojiText],{type:\'text/csv;charset=utf-8\'}))">UTF-8（BOMつき）で保存</button> '
  +'<button onclick="downloadSjis()">Shift_JISで保存</button> '
  +'<button onclick="copyText(mojiText,this)">全文をコピー</button></p>'
  +'<p>内容は文字コード以外変えません（改行コード・引用符・列数はそのまま）。</p>';}
function downloadSjis(){const{bytes,lost}=encodeSjis(mojiText);
 dl(mojiName+'_sjis.csv',new Blob([bytes],{type:'text/csv'}));
 if(lost)$('r').innerHTML+='<p>Shift_JISにない文字が'+lost+'字あり、「?」に置き換えました。UTF-8版の利用をおすすめします。</p>';}
"""
        return tool(ctx, site, "CSVの文字化けを直して保存し直す",
                    "CSVの文字コードを判定してExcelで開ける形に変換、化けた文字列も戻す",
                    "Excelで開くと化けるCSVを、文字コードを自動判定してExcelで開ける形（UTF-8 BOMつき、またはShift_JIS）に変換して保存します。すでに化けた文字列を貼って元に戻すモードもあります。",
                    form,
                    "BOMなしUTF-8のCSVを選ぶと「UTF-8（BOMなし）」と判定され、BOMつきで保存し直せます。モードBでは「縺薙ｓ…」のような化けた文字列から元の日本語への復元を試みます。",
                    ["化けた文字列は、元のバイトが失われている場合（置換文字になっている等）に全文を戻せないことがあります。",
                     "Shift_JISにない文字は保存時に「?」へ置き換わり、その旨を表示します。",
                     "ファイルは送信されません。"], js)
    add("csv-mojibake-fix", "CSV文字化け直し", "文字コード判定と変換・化けた文字の復元",
        "ブラウザ標準のTextDecoderと自前変換", "失われたバイトは戻せません。", build_mojibake)

    # 048 remove-duplicate-rows --------------------------------------------
    def build_dedupe(site):
        form = (ta("text", "表を貼り付け（CSV／タブ区切り、1行目が見出し）",
                   "名前,部署,メール\n田中,営業,tanaka@example.com\n佐藤,開発,sato@example.com\n田中,営業,tanaka@example.com", 6)
                + inp("file", "またはCSV/TSVファイル", "", "file", 'accept=".csv,.tsv,.txt"')
                + chk("header", "1行目を見出しにする", True)
                + inp("keycols", "判定に使う列（列名をカンマ区切り、空欄なら全列）", "")
                + chk("trimSpace", "前後の空白の違いを無視する", True)
                + chk("ignoreCase", "英字の大文字小文字の違いを無視する")
                + chk("ignoreWidth", "全角半角の違いを無視する")
                + btn("runDedupe", "重複行を削除する"))
        js = r"""
let dedupeOut='',dedupeRemoved='';
function parseDelimited(t){const lines=t.replace(/\r\n?/g,'\n').split('\n');
 const delim=lines[0]&&lines[0].includes('\t')?'\t':',';
 const rows=[];let cur=[''],inQ=false,field=0;
 const pushRow=()=>{rows.push(cur);cur=[''];field=0;};
 const src=lines.join('\n');
 for(let i=0;i<src.length;i++){const ch=src[i];
  if(inQ){if(ch==='"'){if(src[i+1]==='"'){cur[field]+='"';i++;}else inQ=false;}
   else cur[field]+=ch;}
  else if(ch==='"'&&cur[field]==='')inQ=true;
  else if(ch===delim){cur.push('');field++;}
  else if(ch==='\n')pushRow();
  else cur[field]+=ch;}
 if(cur.length>1||cur[0]!=='')pushRow();
 return{rows,delim};}
$('file').addEventListener('change',async e=>{const f=e.target.files[0];if(!f)return;
 if(f.size>5*1024*1024){$('r').textContent='5MBを超えています。';return;}
 const buf=await f.arrayBuffer();
 try{$('text').value=new TextDecoder('utf-8',{fatal:true}).decode(buf);}
 catch(err){$('text').value=new TextDecoder('shift_jis').decode(buf);}});
function normalizeCell(s){let v=s;
 if($('trimSpace').checked)v=v.trim();
 if($('ignoreCase').checked)v=v.toLowerCase();
 if($('ignoreWidth').checked)v=v.replace(/[Ａ-Ｚａ-ｚ０-９]/g,
  c=>String.fromCharCode(c.charCodeAt(0)-0xFEE0)).replace(/　/g,' ');
 return v;}
function runDedupe(){const t=$('text').value;
 if(!t.trim()){$('r').textContent='表を貼り付けてください。';return;}
 const{rows,delim}=parseDelimited(t);
 const hasHeader=$('header').checked;
 const header=hasHeader?rows[0]:rows[0].map((_,i)=>'列'+(i+1));
 const data=hasHeader?rows.slice(1):rows;
 if(data.length>100000){$('r').textContent='100,000行を超えています。';return;}
 const keyNames=$('keycols').value.split(/[,、]/).map(s=>s.trim()).filter(Boolean);
 let keyIdx=header.map((_,i)=>i);
 if(keyNames.length){keyIdx=keyNames.map(n=>header.indexOf(n)).filter(i=>i>=0);
  if(!keyIdx.length){$('r').textContent='指定した列名が見つかりませんでした。見出しを確認してください。';return;}}
 const seen=new Map();const kept=[],removed=[];
 data.forEach((row,i)=>{if(row.every(c=>c.trim()===''))return;
  const key=keyIdx.map(ci=>normalizeCell(row[ci]||'')).join('\u0001');
  const lineNo=i+(hasHeader?2:1);
  if(seen.has(key))removed.push({lineNo,row,keptLine:seen.get(key)});
  else{seen.set(key,lineNo);kept.push({lineNo,row});}});
 const toCsv=rs=>'\ufeff'+rs.map(r=>r.map(v=>'"'+String(v).replace(/"/g,'""')+'"').join(',')).join('\n');
 dedupeOut=toCsv([header,...kept.map(k=>k.row)]);
 dedupeRemoved=toCsv([['元の行番号','残した行番号',...header],
  ...removed.map(r=>[r.lineNo,r.keptLine,...r.row])]);
 const groups={};removed.forEach(r=>{groups[r.keptLine]=(groups[r.keptLine]||0)+1;});
 $('r').innerHTML='<p>データ行 '+data.filter(r=>r.some(c=>c.trim())).length+'行 → 残す行 '
  +kept.length+'行 / 消す行 '+removed.length+'行'
  +'（判定列: '+keyIdx.map(i=>eh(header[i])).join('、')+'）</p>'
  +(removed.length?'<h3>消した行（先頭200件）</h3><div class="twrap"><table><tr><th>元の行</th><th>残した行</th><th>内容</th></tr>'
   +removed.slice(0,200).map(r=>'<tr><td>'+r.lineNo+'</td><td>'+r.keptLine+'</td><td>'
    +eh(r.row.join(' / '))+'</td></tr>').join('')+'</table></div>'
   +'<p>重複グループ: '+Object.entries(groups).map(([line,n])=>'行'+line+'に'+n+'件').join('、')+'</p>'
   :'<p>重複行はありませんでした。</p>')
  +'<p><button onclick="dlText(\'deduped.csv\',dedupeOut,\'text/csv;charset=utf-8\')">残した表をCSVで保存</button> '
  +'<button onclick="dlText(\'removed-rows.csv\',dedupeRemoved,\'text/csv;charset=utf-8\')">消した行をCSVで保存</button> '
  +'<button onclick="copyText(keptTsv,this)">残した表をコピー（タブ区切り）</button></p>';
 window.keptTsv=[header,...kept.map(k=>k.row)].map(r=>r.join('\t')).join('\n');}
"""
        return tool(ctx, site, "表の重複行を見つけて1行にまとめる",
                    "CSVや貼り付けた表の同じ行を見つけ、残す行と消す行を行番号つきで出す",
                    "表の中で「同じ行」を見つけ、1行にまとめた表と消した行の一覧を出します。判定の基準（全列／指定した列）と、空白・大文字小文字・全角半角のゆれの許容を選べます。",
                    form,
                    "初期表示の表では3行目と5行目が重複として見つかり、消す行として行番号つきで表示されます。",
                    ["行番号は見出しを1行目として数えます。引用符で囲んだ改行がある場合、ファイル上の物理的な行数とは一致しません。",
                     "表は送信されません。名簿などの機密データも端末内で処理します。"], js)
    add("remove-duplicate-rows", "重複行の削除", "重複行の検出と削除・行番号つき一覧",
        "自前の表解析ロジック", "行番号は見出しを1行目として数えます。", build_dedupe)

    # 049 zenkaku-hankaku ---------------------------------------------------
    def build_zenhan(site):
        opts = [("half", "半角へ"), ("full", "全角へ"), ("keep", "変えない")]
        form = (ta("text", "表・文章を貼り付け",
                   "商品コード\t価格\t備考\nＡＢＣ－１２３\t１，２００円\tｶﾀｶﾅとカタカナ　混在", 5)
                + inp("file", "またはCSV/TSV/TXTファイル", "", "file", 'accept=".csv,.tsv,.txt"')
                + sel("digits", "数字", opts, "half")
                + sel("alpha", "英字", opts, "half")
                + sel("kana", "カタカナ", opts, "full")
                + sel("space", "スペース", [("half", "半角へ"), ("full", "全角へ"), ("keep", "変えない")], "half")
                + sel("hyphen", "ハイフン類（－−‐）", [("half", "半角ハイフンへ"), ("keep", "変えない")], "half")
                + btn("runZenhan", "そろえる"))
        js = r"""
let zenOut='';
const KANA_HALF='ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜｦﾝｧｨｩｪｫｬｭｮｯｰ';
const KANA_FULL='アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲンァィゥェォャュョッー';
const DAKU={'カ':'ガ','キ':'ギ','ク':'グ','ケ':'ゲ','コ':'ゴ','サ':'ザ','シ':'ジ','ス':'ズ','セ':'ゼ','ソ':'ゾ',
 'タ':'ダ','チ':'ヂ','ツ':'ヅ','テ':'デ','ト':'ド','ハ':'バ','ヒ':'ビ','フ':'ブ','ヘ':'ベ','ホ':'ボ','ウ':'ヴ'};
const HANDAKU={'ハ':'パ','ヒ':'ピ','フ':'プ','ヘ':'ペ','ホ':'ポ'};
$('file').addEventListener('change',async e=>{const f=e.target.files[0];if(!f)return;
 if(f.size>10*1024*1024){$('r').textContent='10MBを超えています。';return;}
 const buf=await f.arrayBuffer();
 try{$('text').value=new TextDecoder('utf-8',{fatal:true}).decode(buf);}
 catch(err){$('text').value=new TextDecoder('shift_jis').decode(buf);}});
function kanaToFull(s){let out='';
 for(let i=0;i<s.length;i++){const ch=s[i];const idx=KANA_HALF.indexOf(ch);
  if(idx>=0){let full=KANA_FULL[idx];
   if(s[i+1]==='ﾞ'&&DAKU[full]){full=DAKU[full];i++;}
   else if(s[i+1]==='ﾟ'&&HANDAKU[full]){full=HANDAKU[full];i++;}
   out+=full;}
  else out+=ch;}
 return out;}
function kanaToHalf(s){const rev={};
 [...KANA_FULL].forEach((ch,i)=>rev[ch]=KANA_HALF[i]);
 for(const[k,v]of Object.entries(DAKU))rev[v]=rev[k]+'ﾞ';
 for(const[k,v]of Object.entries(HANDAKU))rev[v]=rev[k]+'ﾟ';
 return [...s].map(ch=>rev[ch]||ch).join('');}
function convertZenhan(t){const counts={digits:0,alpha:0,kana:0,space:0,hyphen:0};
 let out=t;
 const conv=(re,fn,key)=>{out=out.replace(re,m=>{const r=fn(m);if(r!==m)counts[key]++;return r;});};
 if($('digits').value==='half')conv(/[０-９]/g,c=>String.fromCharCode(c.charCodeAt(0)-0xFEE0),'digits');
 if($('digits').value==='full')conv(/[0-9]/g,c=>String.fromCharCode(c.charCodeAt(0)+0xFEE0),'digits');
 if($('alpha').value==='half')conv(/[Ａ-Ｚａ-ｚ]/g,c=>String.fromCharCode(c.charCodeAt(0)-0xFEE0),'alpha');
 if($('alpha').value==='full')conv(/[A-Za-z]/g,c=>String.fromCharCode(c.charCodeAt(0)+0xFEE0),'alpha');
 if($('kana').value==='full'){const before=out;out=kanaToFull(out);
  counts.kana=(before.match(/[ｱ-ﾝﾞﾟ]/g)||[]).length;}
 if($('kana').value==='half'){const before=out;out=kanaToHalf(out);
  counts.kana=(before.match(/[ァ-ヴー]/g)||[]).length;}
 if($('space').value==='half')conv(/　/g,()=>' ','space');
 if($('space').value==='full')conv(/ /g,()=>'　','space');
 if($('hyphen').value==='half')conv(/[－−‐―]/g,()=>' -'.trim(),'hyphen');
 return{out,counts};}
function runZenhan(){const t=$('text').value;
 if(!t){$('r').textContent='表や文章を貼り付けてください。';return;}
 const{out,counts}=convertZenhan(t);zenOut=out;
 const total=Object.values(counts).reduce((a,b)=>a+b,0);
 let hl='';const a=[...t],b=[...out];
 if(a.length===b.length){hl=a.map((ch,i)=>ch!==b[i]?'<mark>'+eh(b[i])+'</mark>':eh(b[i])).join('');}
 else hl=eh(out);
 $('r').innerHTML='<p>変えた箇所: '+total+'件（数字 '+counts.digits+' / 英字 '+counts.alpha
  +' / カタカナ '+counts.kana+' / スペース '+counts.space+' / ハイフン '+counts.hyphen+'）</p>'
  +'<pre style="white-space:pre-wrap">'+hl+'</pre>'
  +'<p><button onclick="copyText(zenOut,this)">そろえた内容をコピー</button> '
  +'<button onclick="dlText(\'zenkaku-hankaku.txt\',zenOut)">TXTで保存</button></p>'
  +'<p>ゼロ始まりの番号や数式は文字のまま扱います。ただしExcelで開いたときの「0落ち」は防げないため、番号の列は文字列として読み込んでください。</p>';}
"""
        return tool(ctx, site, "数字・英字・カタカナの全角半角をそろえる",
                    "表の中の全角／半角のばらつきを項目ごとに選んだ形にそろえ、変更件数を示す",
                    "表の中の数字・英字・カタカナ・スペース・ハイフンの「全角／半角」のばらつきを、選んだ形にそろえます。名簿・住所・商品コードの突き合わせが合わない問題を減らせます。",
                    form,
                    "初期表示では「ＡＢＣ－１２３」が「ABC-123」に、「ｶﾀｶﾅ」が「カタカナ」になり、変えた箇所が色つきで出ます。",
                    ["項目ごとに方向を選べます。カタカナの半角化は濁点・半濁点つきの文字を2文字に分ける場合があります。",
                     "表は送信されません。"], js)
    add("zenkaku-hankaku", "全角半角そろえ", "全角半角の統一と変更件数の表示",
        "自前の文字変換ロジック", "Excelでの0落ちは防げません。", build_zenhan)

    # 050 address-split -----------------------------------------------------
    def build_address(site):
        form = (ta("text", "住所（1行に1件、最大1,000行）",
                   "〒100-0005 東京都千代田区丸の内1-1-1 サンプルビル3階\n大阪府大阪市北区梅田2丁目4-9\n北海道札幌市中央区大通西5丁目", 5)
                + btn("runAddr", "住所を分割する"))
        js = r"""
const PREFS=['北海道','青森県','岩手県','宮城県','秋田県','山形県','福島県','茨城県','栃木県','群馬県',
 '埼玉県','千葉県','東京都','神奈川県','新潟県','富山県','石川県','福井県','山梨県','長野県',
 '岐阜県','静岡県','愛知県','三重県','滋賀県','京都府','大阪府','兵庫県','奈良県','和歌山県',
 '鳥取県','島根県','岡山県','広島県','山口県','徳島県','香川県','愛媛県','高知県','福岡県',
 '佐賀県','長崎県','熊本県','大分県','宮崎県','鹿児島県','沖縄県'];
let addrRows=[];
function splitAddress(line){
 const input=line.trim();
 let rest=input.replace(/[\s　]+/g,'');
 let zip='';const zm=rest.match(/〒?(\d{3})-?(\d{4})/);
 if(zm&&rest.indexOf(zm[0])<3){zip=zm[1]+'-'+zm[2];rest=rest.replace(zm[0],'');}
 if(!/[ぁ-んァ-ヴ一-鿿]/.test(rest))
  return{input,zip,pref:'',city:'',town:'',banchi:'',building:'',status:'エラー'};
 let pref='';for(const p of PREFS)if(rest.startsWith(p)){pref=p;rest=rest.slice(p.length);break;}
 let city='';
 const cityMatch=rest.match(/^(.{1,12}?(?:市|区|町|村))(?=.{0,30}?(?:\d|丁目|番地|号|$))/);
 const gunMatch=rest.match(/^([^郡\d]{1,6}郡)(.{1,10}?(?:町|村))/);
 if(gunMatch&&(!cityMatch||gunMatch[0].length>cityMatch[0].length)){
  city=gunMatch[1]+gunMatch[2];rest=rest.slice(gunMatch[0].length);}
 else if(cityMatch){city=cityMatch[1];rest=rest.slice(city.length);
  // designated-city ward: 市のあとの区
  if(city.endsWith('市')){const ward=rest.match(/^(.{1,8}?区)/);
   if(ward){city+=ward[1];rest=rest.slice(ward[1].length);}}}
 let town='',banchi='',building='';
 const bm=rest.match(/^(.*?)(\d+丁目(?:\d+(?:[-−]\d+){0,2})?|\d+(?:番地|番|号)?(?:[-−]\d+(?:番地|番|号)?){0,3})(.*)$/);
 if(bm&&bm[2]){town=bm[1];banchi=bm[2].replace(/−/g,'-');building=bm[3]||'';}
 else{town=rest;}
 const status=(pref&&city&&banchi)?'OK':'要確認';
 return{input,zip,pref,city,town,banchi,building,status};}
function runAddr(){const lines=$('text').value.split('\n').filter(l=>l.trim());
 if(!lines.length){$('r').textContent='住所を入力してください。';return;}
 if(lines.length>1000){$('r').textContent='1,000行を超えています。分けてください。';return;}
 addrRows=lines.map(l=>splitAddress(l.slice(0,200)));
 const cnt=s=>addrRows.filter(r=>r.status===s).length;
 $('r').innerHTML='<p>'+addrRows.length+'件（OK '+cnt('OK')+' / 要確認 '+cnt('要確認')
  +' / エラー '+cnt('エラー')+'）</p>'
  +'<div class="twrap"><table><tr><th>郵便番号</th><th>都道府県</th><th>市区町村</th><th>町域</th><th>番地</th><th>建物名</th><th>状態</th></tr>'
  +addrRows.map(r=>'<tr><td>'+eh(r.zip)+'</td><td>'+eh(r.pref)+'</td><td>'+eh(r.city)+'</td><td>'
   +eh(r.town)+'</td><td>'+eh(r.banchi)+'</td><td>'+eh(r.building)+'</td><td>'+eh(r.status)
   +'</td></tr>').join('')+'</table></div>'
  +'<p><button onclick="copyAddr(this)">TSVでコピー（スプレッドシート用）</button> '
  +'<button onclick="downloadAddr()">CSVで保存</button></p>';}
function addrTable(){return [['郵便番号','都道府県','市区町村','町域','番地','建物名','状態'],
 ...addrRows.map(r=>[r.zip,r.pref,r.city,r.town,r.banchi,r.building,r.status])];}
function copyAddr(btn){copyText(addrTable().map(r=>r.join('\t')).join('\n'),btn);}
function downloadAddr(){dlText('address-split.csv','\ufeff'+addrTable()
 .map(r=>r.map(v=>'"'+String(v).replace(/"/g,'""')+'"').join(',')).join('\n'),
 'text/csv;charset=utf-8');}
"""
        return tool(ctx, site, "住所を都道府県・市区町村・番地などに分割",
                    "1つの住所欄を郵便番号・都道府県・市区町村・町域・番地・建物名の列に分ける",
                    "名簿や注文データの「1つの住所欄」を、都道府県・市区町村・町域・番地・建物名の列に分け、CSVやスプレッドシートに貼れる形にします。1行1住所で最大1,000行まで一括処理できます。",
                    form,
                    "初期表示の1行目は、郵便番号100-0005／東京都／千代田区／丸の内／1-1-1／サンプルビル3階に分かれます。",
                    ["住所の存在確認や表記の統一（名寄せ）は行いません。市区町村の判定は「市・区・町・村」の字による簡易判定で、全市区町村名の一覧との照合はしていません（縮小実装）。「要確認」の行は人が見て直してください。",
                     "住所は送信されません。"], js)
    add("address-split", "住所の分割", "住所を都道府県・市区町村・番地などに分割",
        "自前の住所解析ロジック（47都道府県名を内蔵）", "市区町村は簡易判定です。", build_address)

    return sites, desc
