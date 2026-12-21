"""No.001-025 tools for the second 100-page expansion (ideas100-2).

Implements register(ctx) -> (sites, desc) like sites100_a.py. Every tool
runs in the browser with hand-written JS only (no CDN). Where a spec needs
OCR / AI segmentation / server-side fetching (T3), the page ships a reduced
browser-only version and says so on the page.
"""
from sites100_common import esc, table

JS_COMMON = r"""
const $=id=>document.getElementById(id);
const escH=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function dlBlob(b,n){const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=n;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),4000);}
function dlText(t,n,type){dlBlob(new Blob([t],{type:type||'text/plain;charset=utf-8'}),n);}
function copyText(t,msg){const done=()=>{if(msg)$(msg).textContent='コピーしました。';};
 if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(done,()=>fallbackCopy(t,done));}
 else fallbackCopy(t,done);}
function fallbackCopy(t,done){const ta=document.createElement('textarea');ta.value=t;document.body.appendChild(ta);ta.select();try{document.execCommand('copy');}catch(e){}ta.remove();done();}
function loadImgFile(f){return new Promise((res,rej)=>{const u=URL.createObjectURL(f);const im=new Image();im.onload=()=>res(im);im.onerror=()=>rej(new Error('画像を読み込めませんでした。別の画像を選んでください。'));im.src=u;});}
function cv(w,h){const c=document.createElement('canvas');c.width=Math.max(1,Math.round(w));c.height=Math.max(1,Math.round(h));return c;}
function canvasBlob(c,type,q){return new Promise(res=>c.toBlob(res,type||'image/png',q));}
const CRC_T=(()=>{const t=[];for(let n=0;n<256;n++){let c=n;for(let k=0;k<8;k++)c=c&1?0xEDB88320^(c>>>1):c>>>1;t[n]=c>>>0;}return t;})();
function crc32(buf){let c=0xFFFFFFFF;for(let i=0;i<buf.length;i++)c=CRC_T[(c^buf[i])&255]^(c>>>8);return (c^0xFFFFFFFF)>>>0;}
async function zipDl(files,name){
 const enc=new TextEncoder();const parts=[];const central=[];let offset=0;
 for(const f of files){const data=new Uint8Array(await f.blob.arrayBuffer());const fn=enc.encode(f.name);const crc=crc32(data);
  const lh=new DataView(new ArrayBuffer(30));lh.setUint32(0,0x04034b50,true);lh.setUint16(4,20,true);lh.setUint16(6,0x800,true);
  lh.setUint16(8,0,true);lh.setUint16(10,0,true);lh.setUint16(12,0x21,true);lh.setUint32(14,crc,true);
  lh.setUint32(18,data.length,true);lh.setUint32(22,data.length,true);lh.setUint16(26,fn.length,true);lh.setUint16(28,0,true);
  parts.push(new Uint8Array(lh.buffer),fn,data);
  const ch=new DataView(new ArrayBuffer(46));ch.setUint32(0,0x02014b50,true);ch.setUint16(4,20,true);ch.setUint16(6,20,true);
  ch.setUint16(8,0x800,true);ch.setUint16(10,0,true);ch.setUint16(12,0,true);ch.setUint16(14,0x21,true);ch.setUint32(16,crc,true);
  ch.setUint32(20,data.length,true);ch.setUint32(24,data.length,true);ch.setUint16(28,fn.length,true);ch.setUint32(42,offset,true);
  central.push(new Uint8Array(ch.buffer),fn);offset+=30+fn.length+data.length;}
 let csize=0;for(const p of central)csize+=p.length;
 const eo=new DataView(new ArrayBuffer(22));eo.setUint32(0,0x06054b50,true);eo.setUint16(8,files.length,true);
 eo.setUint16(10,files.length,true);eo.setUint32(12,csize,true);eo.setUint32(16,offset,true);
 dlBlob(new Blob([...parts,...central,new Uint8Array(eo.buffer)],{type:'application/zip'}),name);}
function hex2(n){return n.toString(16).padStart(2,'0');}
function rgbHex(r,g,b){return '#'+hex2(Math.round(r))+hex2(Math.round(g))+hex2(Math.round(b));}
function lum(r,g,b){const f=v=>{v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4);};return 0.2126*f(r)+0.7152*f(g)+0.0722*f(b);}
function contrast(c1,c2){const p=h=>[parseInt(h.slice(1,3),16),parseInt(h.slice(3,5),16),parseInt(h.slice(5,7),16)];
 const l1=lum(...p(c1)),l2=lum(...p(c2));return (Math.max(l1,l2)+0.05)/(Math.min(l1,l2)+0.05);}
"""


def inp(i, label, value="", unit="", typ="text", extra=""):
    return (f'<p><label for="{i}">{esc(label)}</label> '
            f'<input id="{i}" type="{typ}" value="{esc(value)}" {extra}> {esc(unit)}</p>')


def area(i, label, value="", rows=8):
    return (f'<p><label for="{i}">{esc(label)}</label><br>'
            f'<textarea id="{i}" rows="{rows}" style="width:100%;box-sizing:border-box;font-size:1rem">'
            f'{esc(value)}</textarea></p>')


def sel(i, label, options, value=None):
    opts = "".join(
        f'<option value="{esc(v)}"{" selected" if str(v) == str(value) else ""}>{esc(t)}</option>'
        for v, t in options)
    return f'<p><label for="{i}">{esc(label)}</label> <select id="{i}">{opts}</select></p>'


def chk(i, label, checked=False):
    return (f'<p><label for="{i}"><input id="{i}" type="checkbox"'
            f'{" checked" if checked else ""}> {esc(label)}</label></p>')


def fileinp(i, label, accept="image/png,image/jpeg,image/webp", multiple=False):
    return (f'<p><label for="{i}">{esc(label)}</label> '
            f'<input id="{i}" type="file" accept="{accept}"{" multiple" if multiple else ""}></p>'
            '<p>選ぶだけではアップロードされません。処理はこの端末の中で行います。</p>')


def btn(fn, label):
    return f'<p><button type="button" onclick="{fn}()">{esc(label)}</button></p>'


def tool_site(ctx, site, title, desc, intro, form_html, example, premises, js):
    prem = "".join(f"<li>{p}</li>" for p in premises)
    body = (f"<h1>{esc(site['name'])}</h1><p>{intro}</p>{form_html}"
            '<div id="r" aria-live="polite"></div>'
            f"<h2>使い方と使用例</h2><p>{example}</p>"
            f"<h2>前提・出典・できないこと</h2><ul>{prem}</ul>"
            "<p>入力内容はこの端末の中で処理し、送信しません（URLを開くリンクを押した場合を除きます）。"
            "更新日: 2026-12-22。</p>"
            f"<script>{JS_COMMON}{js}</script>")
    return {"index.html": ctx["page"](site, title, desc, body, "")}


def register(ctx):
    sites, desc = [], {}

    def add(slug, name, blurb, source, note, build):
        sites.append({"slug": slug, "name": name, "build": build, "needs": None,
                      "source": source, "licence": "前提条件をページ内に表示", "note": note})
        desc[slug] = (name, blurb)

    # 001 screenshot-to-html -------------------------------------------------
    def build_001(site):
        form = (fileinp("f", "スクリーンショット画像（PNG・JPEG・WebP、20MBまで）")
                + sel("width", "出力ページの幅", [("fluid", "画面幅に合わせて伸縮"), ("fixed", "画像の幅で固定")], "fluid")
                + btn("run001", "HTMLの下書きを作る"))
        js = r"""
async function run001(){const f=$('f').files[0];if(!f){$('r').innerHTML='<p>画像を選んでください。</p>';return;}
 if(f.size>20*1024*1024){$('r').innerHTML='<p>20MBを超えています。小さい画像を選んでください。</p>';return;}
 try{const im=await loadImgFile(f);const scale=Math.min(1,800/im.naturalWidth);
 const w=Math.round(im.naturalWidth*scale),h=Math.round(im.naturalHeight*scale);
 const c=cv(w,h),x=c.getContext('2d');x.drawImage(im,0,0,w,h);
 const d=x.getImageData(0,0,w,h).data;
 const cnt={};for(let i=0;i<d.length;i+=16){const k=[d[i]>>4,d[i+1]>>4,d[i+2]>>4].join(',');cnt[k]=(cnt[k]||0)+1;}
 const top=Object.entries(cnt).sort((a,b)=>b[1]-a[1])[0][0].split(',').map(v=>v*16+8);
 const bg=rgbHex(top[0],top[1],top[2]);
 const rowInk=new Array(h).fill(0),rowL=new Array(h).fill(w),rowR=new Array(h).fill(-1);
 let inkR=0,inkG=0,inkB=0,inkN=0;
 for(let yy=0;yy<h;yy++)for(let xx=0;xx<w;xx++){const i=(yy*w+xx)*4;
  const diff=Math.abs(d[i]-top[0])+Math.abs(d[i+1]-top[1])+Math.abs(d[i+2]-top[2]);
  if(diff>90){rowInk[yy]++;if(xx<rowL[yy])rowL[yy]=xx;if(xx>rowR[yy])rowR[yy]=xx;
   if(inkN<200000){inkR+=d[i];inkG+=d[i+1];inkB+=d[i+2];inkN++;}}}
 const fg=inkN?rgbHex(inkR/inkN,inkG/inkN,inkB/inkN):'#222222';
 const blocks=[];let start=-1,gap=0;
 for(let yy=0;yy<h;yy++){const on=rowInk[yy]>w*0.004;
  if(on){if(start<0)start=yy;gap=0;}else if(start>=0){gap++;if(gap>10){blocks.push([start,yy-gap]);start=-1;gap=0;}}}
 if(start>=0)blocks.push([start,h-1]);
 const merged=blocks.filter(b=>b[1]-b[0]>=4).slice(0,60);
 let bodyHtml='',list='';
 merged.forEach((b,idx)=>{const bh=b[1]-b[0]+1;let l=w,r2=0,ink=0;
  for(let yy=b[0];yy<=b[1];yy++){if(rowL[yy]<l)l=rowL[yy];if(rowR[yy]>r2)r2=rowR[yy];ink+=rowInk[yy];}
  const bw=Math.max(1,r2-l+1),density=ink/(bw*bh);let kind,html;
  if(bh>=90&&density>0.35){kind='画像らしき領域';html='<div class="ph" style="height:'+Math.round(bh/scale)+'px">画像（差し替え）</div>';}
  else if(bh>=22&&bh<=80&&bw<w*0.7&&density>0.18){kind='ボタン候補';html='<p><a class="btn" href="#">ボタンの文言（要入力）</a></p>';}
  else if(bh>=26&&density<=0.35){kind='見出し候補';html='<h2>見出しテキスト（要入力）</h2>';}
  else{kind='段落候補';html='<p>本文テキスト（要入力）。元の画像を見ながら書き換えてください。</p>';}
  bodyHtml+='  <section>\n    '+html+'\n  </section>\n';
  list+='<li>'+(idx+1)+'. '+kind+'（上から'+Math.round(b[0]/scale)+'px、高さ約'+Math.round(bh/scale)+'px）</li>';});
 const maxw=$('width').value==='fixed'?('max-width:'+im.naturalWidth+'px;'):'max-width:960px;';
 const html='<!DOCTYPE html>\n<html lang="ja"><head><meta charset="utf-8">\n'
  +'<meta name="viewport" content="width=device-width,initial-scale=1">\n<title>ページタイトル（要入力）</title>\n'
  +'<style>body{margin:0;font-family:system-ui,sans-serif;background:'+bg+';color:'+fg+';line-height:1.7}'
  +'main{'+maxw+'margin:0 auto;padding:24px 16px}section{margin:0 0 32px}'
  +'.btn{display:inline-block;background:'+fg+';color:'+bg+';padding:12px 28px;border-radius:8px;text-decoration:none}'
  +'.ph{background:#cccccc;color:#555555;display:flex;align-items:center;justify-content:center}</style></head>\n'
  +'<body><main>\n'+bodyHtml+'</main></body></html>';
 window._out001=html;
 $('r').innerHTML='<p>背景色の近似 '+escH(bg)+'、文字・要素色の近似 '+escH(fg)+'、区切り '+merged.length+'件を検出しました。</p>'
  +'<ul>'+list+'</ul><p><label for="out">生成したHTML（文字は要入力です）</label><br>'
  +'<textarea id="out" rows="12" style="width:100%;box-sizing:border-box">'+escH(html)+'</textarea></p>'
  +'<p><button type="button" onclick="copyText(window._out001,\'msg\')">HTMLをコピー</button> '
  +'<button type="button" onclick="dlText(window._out001,\'draft.html\',\'text/html;charset=utf-8\')">HTMLを保存</button> '
  +'<span id="msg"></span></p>'
  +'<p>プレビュー</p><iframe title="生成HTMLのプレビュー" style="width:100%;height:420px;border:1px solid #999" srcdoc="'+escH(html)+'"></iframe>';
 }catch(e){$('r').innerHTML='<p>'+escH(e.message)+'</p>';}}
"""
        return tool_site(ctx, site, "スクリーンショットからHTMLの下書きを作る",
                         "画像の色と区切りを読み取り、HTMLの下書きを生成するツール",
                         "スクリーンショット1枚から、背景色・要素色の近似と縦の区切り（見出し・段落・ボタン・画像らしき領域の候補）を読み取り、1ファイルで動くHTMLの下書きを作ります。文字そのものは読み取らないため、文言は元の画像を見ながら入力してください。",
                         form,
                         "LPの画面画像を選んで「HTMLの下書きを作る」を押すと、区切りの一覧とHTMLが表示されます。コピーするか保存して、見出し・本文・ボタンの文言を書き換える出発点にしてください。",
                         ["文字認識（OCR）は行いません。装飾文字や小さな文字の読み取り、画像・ロゴ・アイコンの復元、フォントの特定、影や角丸の厳密な再現、動きの再現はできません。",
                          "色は画像全体で多い色と、それ以外の画素の平均から近似します。写真が多い画像では色がずれる場合があります。",
                          "他サイトの画面をそのまま複製して公開する用途は想定していません。自分のページや、構成の参考確認にお使いください。",
                          "判定は行ごとの画素の変化量による自前の規則です。出典は自前の実装で、外部ライブラリは使っていません。"],
                         js)
    add("screenshot-to-html", "スクショ→サイト化", "画像の色と区切りからHTMLの下書きを生成",
        "自前の画像解析ロジック（ページ内に前提を表示）",
        "文字認識は行わず、文言は利用者が入力する下書きです。", build_001)

    # 002 lp-section-breakdown ----------------------------------------------
    sample002 = ("<header><p>店舗名</p></header>\n<section><h1>春の新メニュー</h1><p>紹介文</p>"
                 "<a href=\"#form\">予約する</a></section>\n<section><h2>こんなお悩みはありませんか</h2></section>\n"
                 "<section><h2>お客様の声</h2><p>口コミ本文</p></section>\n"
                 "<section><h2>料金プラン</h2><p>月額の案内</p></section>\n"
                 "<section><h2>よくある質問</h2></section>\n<footer><p>会社情報</p></footer>")
    def build_002(site):
        form = (inp("url", "LPのURL（参考リンク用。取得はしません）", "", typ="url")
                + btn("open002", "URLを別タブで開く")
                + area("html", "LPのHTMLを貼り付け（ブラウザの「ページのソースを表示」からコピー）", sample002, 10)
                + btn("run002", "構成を分解する"))
        js = r"""
function open002(){let u=$('url').value.trim();if(!u){$('r').innerHTML='<p>URLを入力してください。</p>';return;}
 if(!/^https?:\/\//.test(u))u='https://'+u;window.open(u,'_blank','noopener');
 $('r').innerHTML='<p>別タブで開きました。このページでは他サイトのHTMLを自動取得できないため、'
  +'ソースをコピーして下の欄に貼り付けてください。</p>';}
const ROLES002=[['ファーストビュー',/^(h1)$/],['お悩み提起',/お悩み|こんな.*(悩|困)|課題/],
 ['解決策・特徴',/特徴|選ばれる理由|できること|メリット/],['お客様の声',/お客様の声|口コミ|レビュー|事例|体験談/],
 ['料金',/料金|価格|プラン|費用/],['よくある質問',/よくある質問|FAQ|Q&A/i],
 ['流れ',/流れ|ステップ|ご利用方法|手順/],['保証・特典',/保証|特典|キャンペーン/],
 ['会社・店舗情報',/会社概要|店舗情報|アクセス|プロフィール/],['申込み・問い合わせ',/お問い合わせ|お申し込み|予約フォーム|資料請求/]];
function classify002(el,idx,total){const tag=el.tagName.toLowerCase();
 const head=(el.querySelector('h1,h2,h3')||{}).textContent||'';
 const text=(el.textContent||'').replace(/\s+/g,' ').trim();
 if(tag==='header')return['ヘッダー','header要素'];
 if(tag==='footer')return['フッター','footer要素'];
 if(el.querySelector('h1'))return['ファーストビュー','h1を含む'];
 for(const r of ROLES002){if(r[1].test(head))return[r[0],'見出し「'+head.trim().slice(0,20)+'」'];}
 for(const r of ROLES002){if(r[1].test(text.slice(0,300)))return[r[0],'冒頭文の語句'];}
 if(idx===0)return['導入','先頭のブロック'];
 return['その他','判定語句なし'];}
function run002(){const src=$('html').value;if(!src.trim()){$('r').innerHTML='<p>HTMLを貼り付けてください。</p>';return;}
 const doc=new DOMParser().parseFromString(src,'text/html');
 let els=[...doc.querySelectorAll('header,section,article,footer')];
 if(els.length<3)els=[...doc.body.children].filter(e=>['DIV','MAIN','SECTION','ARTICLE','HEADER','FOOTER'].includes(e.tagName));
 if(!els.length){$('r').innerHTML='<p>ブロックが見つかりませんでした。HTML全体を貼り付けてください。</p>';return;}
 const rows=[];let ctaBlocks=0,firstCta=0;
 els.slice(0,80).forEach((el,i)=>{const head=((el.querySelector('h1,h2,h3')||{}).textContent||'').replace(/\s+/g,' ').trim();
  const text=(el.textContent||'').replace(/\s+/g,' ').trim();
  const ctas=[...el.querySelectorAll('a,button')].filter(a=>/申し込|申込|予約|購入|問い合わせ|資料請求|無料|登録|始める|相談/.test(a.textContent));
  if(ctas.length){ctaBlocks++;if(!firstCta)firstCta=i+1;}
  const c=classify002(el,i,els.length);
  rows.push({no:i+1,role:c[0],head:head.slice(0,40)||text.slice(0,40),reason:c[1],len:text.length,
   img:el.querySelectorAll('img').length,cta:ctas.length});});
 const flow=rows.map(r=>r.role).join(' → ');
 let t='<p>ブロック '+rows.length+'件、申込み導線のあるブロック '+ctaBlocks+'件'
  +(firstCta?'、最初の導線は'+firstCta+'番目':'')+'です。</p><p>流れ: '+escH(flow)+'</p>'
  +'<div class="twrap"><table><tr><th>No</th><th>役割（推定）</th><th>見出し・冒頭</th><th>判定の根拠</th><th>文字数</th><th>画像数</th><th>導線</th></tr>';
 for(const r of rows)t+='<tr><td>'+r.no+'</td><td>'+escH(r.role)+'</td><td>'+escH(r.head)+'</td><td>'+escH(r.reason)
  +'</td><td>'+r.len+'</td><td>'+r.img+'</td><td>'+(r.cta?'あり（'+r.cta+'）':'なし')+'</td></tr>';
 t+='</table></div>';
 window._csv002='No,役割,見出し・冒頭,判定の根拠,文字数,画像数,導線数\n'
  +rows.map(r=>[r.no,r.role,'"'+r.head.replace(/"/g,'""')+'"','"'+r.reason.replace(/"/g,'""')+'"',r.len,r.img,r.cta].join(',')).join('\n');
 t+='<p><button type="button" onclick="copyText(window._csv002,\'msg\')">CSV形式でコピー</button> '
  +'<button type="button" onclick="dlText(window._csv002,\'lp-blocks.csv\',\'text/csv;charset=utf-8\')">CSVを保存</button> '
  +'<span id="msg"></span></p>';
 $('r').innerHTML=t;}
"""
        return tool_site(ctx, site, "LPの構成をブロックに分解する",
                         "貼り付けたHTMLを役割ごとに分解して一覧にするツール",
                         "LPのHTMLを貼り付けると、上から順にブロックへ分け、各ブロックの役割（ファーストビュー、お悩み提起、お客様の声、料金、よくある質問など）を推定して一覧にします。URLからの自動取得はこのページでは行いません。",
                         form,
                         "初期表示の見本HTMLで「構成を分解する」を押すと、ヘッダーからフッターまでの7ブロックと役割の推定が表になります。自社LPや参考LPのソースを貼ると、足りない要素の確認に使えます。",
                         ["役割は見出しや冒頭文の語句による推定であり、正解ではありません。JavaScriptで後から描画される部分は、貼り付けたHTMLに含まれていなければ読み取れません。",
                          "他サイトの内容は、構成の把握という自分用の分析にだけお使いください。本文の転載は行いません。",
                          "判定語句の表はページ内の自前の規則です。同じ入力では同じ結果になります。"],
                         js)
    add("lp-section-breakdown", "LP構成バラし", "貼り付けHTMLを役割ブロックに分解",
        "自前の判定規則（ページ内に表示）", "URL自動取得は行わず、HTML貼り付けで解析します。", build_002)

    # 003 sketch-to-wireframe ------------------------------------------------
    def build_003(site):
        form = (fileinp("f", "手描きスケッチの写真（20MBまで）")
                + sel("sens", "線の濃さ", [("140", "うすい"), ("180", "ふつう"), ("215", "こい")], "180")
                + sel("outw", "出力の幅", [("375", "スマホ 375px"), ("1280", "PC 1280px")], "375")
                + btn("run003", "ワイヤーフレームに変換する"))
        js = r"""
async function run003(){const f=$('f').files[0];if(!f){$('r').innerHTML='<p>画像を選んでください。</p>';return;}
 if(f.size>20*1024*1024){$('r').innerHTML='<p>20MBを超えています。</p>';return;}
 try{const im=await loadImgFile(f);const W=400,scale=W/im.naturalWidth,H=Math.max(1,Math.round(im.naturalHeight*scale));
 const c=cv(W,H),x=c.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,W,H);x.drawImage(im,0,0,W,H);
 const d=x.getImageData(0,0,W,H).data;const th=parseInt($('sens').value);
 const dark=new Uint8Array(W*H);
 for(let i=0;i<W*H;i++){const g=0.299*d[i*4]+0.587*d[i*4+1]+0.114*d[i*4+2];dark[i]=g<th?1:0;}
 const seen=new Uint8Array(W*H);const boxes=[];
 for(let s=0;s<W*H;s++){if(!dark[s]||seen[s])continue;
  let minx=W,maxx=0,miny=H,maxy=0,count=0;const stack=[s];seen[s]=1;
  while(stack.length){const p=stack.pop();const px=p%W,py=(p/W)|0;count++;
   if(px<minx)minx=px;if(px>maxx)maxx=px;if(py<miny)miny=py;if(py>maxy)maxy=py;
   const nb=[p-1,p+1,p-W,p+W];
   for(const q of nb){if(q<0||q>=W*H||seen[q]||!dark[q])continue;
    if(Math.abs((q%W)-px)>1)continue;seen[q]=1;stack.push(q);}}
  const bw=maxx-minx+1,bh=maxy-miny+1;
  if(count>=30&&bw>=12&&bh>=4&&!(bw>W*0.96&&bh>H*0.96))boxes.push({x:minx,y:miny,w:bw,h:bh,count});}
 boxes.sort((a,b)=>a.y-b.y||a.x-b.x);
 const parts=boxes.slice(0,80).map(b=>{let kind;
  if(b.h<=10&&b.w>=40)kind='文字の行';
  else if(b.w>=120&&b.h>=70)kind='画像枠・大きな区画';
  else if(b.w>=70&&b.h>=18&&b.h<=55)kind='ボタン・入力欄候補';
  else if(b.w<=45&&b.h<=45)kind='アイコン・丸候補';
  else kind='区画';
  return {...b,kind};});
 const outW=parseInt($('outw').value),k=outW/W,outH=Math.round(H*k);
 let svg='<svg xmlns="http://www.w3.org/2000/svg" width="'+outW+'" height="'+outH+'" viewBox="0 0 '+outW+' '+outH+'">'
  +'<rect width="100%" height="100%" fill="#ffffff"/>';
 for(const p of parts){const px=Math.round(p.x*k),py=Math.round(p.y*k),pw=Math.round(p.w*k),ph=Math.max(3,Math.round(p.h*k));
  if(p.kind==='文字の行')svg+='<rect x="'+px+'" y="'+py+'" width="'+pw+'" height="'+ph+'" fill="#bbbbbb"/>';
  else{svg+='<rect x="'+px+'" y="'+py+'" width="'+pw+'" height="'+ph+'" fill="none" stroke="#333333" stroke-width="2"/>';
   if(p.kind==='画像枠・大きな区画')svg+='<line x1="'+px+'" y1="'+py+'" x2="'+(px+pw)+'" y2="'+(py+ph)+'" stroke="#999999"/>'
    +'<line x1="'+(px+pw)+'" y1="'+py+'" x2="'+px+'" y2="'+(py+ph)+'" stroke="#999999"/>';}}
 svg+='</svg>';window._svg003=svg;window._parts003={parts,k,outW,outH};
 let t='<p>部品候補 '+parts.length+'件を検出しました。手書き文字は読み取らず、文字の行は灰色の棒で表します。</p>'
  +'<div style="overflow-x:auto;border:1px solid #999">'+svg+'</div>'
  +'<div class="twrap"><table><tr><th>番号</th><th>種類（推定）</th><th>位置 x,y</th><th>大きさ</th></tr>';
 parts.forEach((p,i)=>{t+='<tr><td>'+(i+1)+'</td><td>'+escH(p.kind)+'</td><td>'+Math.round(p.x*k)+','+Math.round(p.y*k)
  +'</td><td>'+Math.round(p.w*k)+'×'+Math.round(p.h*k)+'</td></tr>';});
 t+='</table></div><p><button type="button" onclick="copyText(window._svg003,\'msg\')">SVGをコピー</button> '
  +'<button type="button" onclick="dlText(window._svg003,\'wireframe.svg\',\'image/svg+xml\')">SVGを保存</button> '
  +'<button type="button" onclick="png003()">PNGを保存</button> <span id="msg"></span></p>';
 $('r').innerHTML=t;
 }catch(e){$('r').innerHTML='<p>'+escH(e.message)+'</p>';}}
async function png003(){const s=window._parts003;if(!s)return;const c=cv(s.outW,s.outH),x=c.getContext('2d');
 const im=new Image();im.onload=async()=>{x.drawImage(im,0,0);dlBlob(await canvasBlob(c),'wireframe.png');};
 im.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(window._svg003);}
"""
        return tool_site(ctx, site, "手描きスケッチをワイヤーフレームに変換",
                         "スケッチ写真の線から白黒の画面設計図を作るツール",
                         "紙に描いたページの下書きを撮影した写真から、線の集まりを四角・棒などの部品候補として検出し、白黒の画面設計図（SVG・PNG）を作ります。",
                         form,
                         "太めの黒いペンで四角を閉じて描き、紙全体が写るよう真上から明るい場所で撮ると検出しやすくなります。ボタンは横長の四角、画像は大きな四角、文章は細い横線で描いてください。",
                         ["手書き文字は読み取りません。部品の名前は、結果の表を見ながら別途付けてください。",
                          "精度は線の濃さ、影、撮影の傾きに左右されます。うまくいかないときは線の濃さの設定を変えてください。",
                          "検出は明るさのしきい値と連結成分による自前の簡易処理です。図形の意味を理解するAI処理ではありません。"],
                         js)
    add("sketch-to-wireframe", "ワイヤーフレーム変換", "手描きスケッチから白黒の設計図を生成",
        "自前の画像処理ロジック", "手書き文字は読み取りません。", build_003)

    # 004 color-font-extractor ----------------------------------------------
    sample004 = ("body{background:#f7f5f0;color:#222222;font-family:'Hiragino Sans',sans-serif}\n"
                 "h1{color:#1a4d8f;font-family:'Yu Mincho',serif;font-size:32px}\n"
                 "a{color:#c0392b}\n.btn{background:#1a4d8f;color:#ffffff}\n"
                 ".note{color:#666666;background:#ffffff}")
    def build_004(site):
        form = (inp("url", "サイトのURL（参考リンク用。取得はしません）", "", typ="url")
                + btn("open004", "URLを別タブで開く")
                + area("src", "HTMLまたはCSSを貼り付け", sample004, 9)
                + btn("run004", "色とフォントを抜き出す"))
        js = r"""
function open004(){let u=$('url').value.trim();if(!u){$('r').innerHTML='<p>URLを入力してください。</p>';return;}
 if(!/^https?:\/\//.test(u))u='https://'+u;window.open(u,'_blank','noopener');
 $('r').innerHTML='<p>別タブで開きました。このページでは他サイトのCSSを自動取得できないため、'
  +'HTMLやCSSの中身をコピーして下の欄に貼り付けてください。</p>';}
function normColor004(s){s=s.trim().toLowerCase();
 let m=s.match(/^#([0-9a-f]{3})$/);if(m)return '#'+m[1].split('').map(c=>c+c).join('');
 m=s.match(/^#([0-9a-f]{6})/);if(m)return '#'+m[1];
 m=s.match(/^rgba?\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)/);if(m)return rgbHex(+m[1],+m[2],+m[3]);
 const names={white:'#ffffff',black:'#000000',red:'#ff0000',blue:'#0000ff',green:'#008000',gray:'#808080',grey:'#808080'};
 return names[s]||null;}
function run004(){const src=$('src').value;if(!src.trim()){$('r').innerHTML='<p>HTMLまたはCSSを貼り付けてください。</p>';return;}
 const counts={},roles={背景:{},本文:{},リンク:{},ボタン:{},見出し:{}};
 const fonts={},sizes=[];
 const rules=src.match(/([^{}]+)\{([^{}]*)\}/g)||[];
 const scan=(selector,body)=>{const role=/btn|button/i.test(selector)?'ボタン'
   :/(^|[\s,>+~])a([\s,:.#\[]|$)/.test(selector)?'リンク'
   :/(^|[\s,>+~])h[1-6]([\s,:.#\[]|$)/.test(selector)?'見出し'
   :/body|html/i.test(selector)?'本文':null;
  for(const decl of body.split(';')){const idx=decl.indexOf(':');if(idx<0)continue;
   const prop=decl.slice(0,idx).trim().toLowerCase(),val=decl.slice(idx+1).trim();
   if(prop==='font-family'){const first=val.split(',')[0].replace(/['"]/g,'').trim();
    if(first)fonts[first]=(fonts[first]||0)+1;}
   if(prop==='font-size')sizes.push(selector.trim()+' : '+val);
   if(/color|background/.test(prop)){const found=val.match(/#[0-9a-fA-F]{3,8}|rgba?\([^)]*\)|\b(white|black|red|blue|green|gray|grey)\b/g)||[];
    for(const f of found){const c=normColor004(f);if(!c)continue;counts[c]=(counts[c]||0)+1;
     const r=prop.includes('background')?'背景':role;if(r)roles[r][c]=(roles[r][c]||0)+1;}}}};
 for(const rule of rules){const i=rule.indexOf('{');scan(rule.slice(0,i),rule.slice(i+1,-1));}
 const styleAttrs=src.match(/style\s*=\s*"([^"]*)"/g)||[];
 for(const s of styleAttrs)scan('',s.replace(/style\s*=\s*"/,'').replace(/"$/,''));
 const topOf=o=>Object.entries(o).sort((a,b)=>b[1]-a[1]);
 const all=topOf(counts);if(!all.length){$('r').innerHTML='<p>色の指定が見つかりませんでした。CSSを含む内容を貼り付けてください。</p>';return;}
 const swatch=c=>'<span style="display:inline-block;width:1.2em;height:1.2em;border:1px solid #999;background:'+c+';vertical-align:middle"></span> '+c;
 let t='<h2>役割別の色（推定）</h2><div class="twrap"><table><tr><th>役割</th><th>多い色</th><th>宣言数</th></tr>';
 for(const r of Object.keys(roles)){const top=topOf(roles[r])[0];
  t+='<tr><td>'+r+'</td><td>'+(top?swatch(top[0]):'見つかりません')+'</td><td>'+(top?top[1]:0)+'</td></tr>';}
 t+='</table></div><h2>よく使われる色</h2><ul>';
 for(const e of all.slice(0,10))t+='<li>'+swatch(e[0])+'（'+e[1]+'回）</li>';
 t+='</ul>';
 const bg=(topOf(roles['背景'])[0]||['#ffffff'])[0],fg=(topOf(roles['本文'])[0]||all[0])[0];
 const link=(topOf(roles['リンク'])[0]||[fg])[0];
 t+='<p>コントラスト比: 本文色 '+fg+' × 背景色 '+bg+' = '+contrast(fg,bg).toFixed(2)+':1'
  +'（通常の文字の目安 4.5:1）／ リンク色 '+link+' × 背景色 = '+contrast(link,bg).toFixed(2)+':1</p>';
 const fontList=topOf(fonts);
 t+='<h2>フォント</h2>'+(fontList.length?'<ul>'+fontList.map(e=>'<li>'+escH(e[0])+'（'+e[1]+'回）</li>').join('')+'</ul>'
   :'<p>font-family の指定が見つかりませんでした。</p>');
 if(sizes.length)t+='<p>文字サイズの指定: '+escH(sizes.slice(0,8).join(' / '))+'</p>';
 const vars=':root{\n  --color-bg: '+bg+';\n  --color-text: '+fg+';\n  --color-link: '+link+';\n'
  +all.slice(0,5).map((e,i)=>'  --color-'+(i+1)+': '+e[0]+';').join('\n')+'\n}';
 window._vars004=vars;
 t+='<p><label for="vars">CSS変数の下書き</label><br><textarea id="vars" rows="8" style="width:100%;box-sizing:border-box">'
  +escH(vars)+'</textarea></p><p><button type="button" onclick="copyText(window._vars004,\'msg\')">CSS変数をコピー</button> '
  +'<span id="msg"></span></p>';
 $('r').innerHTML=t;}
"""
        return tool_site(ctx, site, "HTML・CSSから配色とフォントを抜き出す",
                         "貼り付けたCSSから色・フォント・コントラストを集計",
                         "HTMLやCSSを貼り付けると、役割別の色、よく使われる色、フォント、コントラスト比を集計し、CSS変数の下書きまで作ります。URLからの自動取得はこのページでは行いません。",
                         form,
                         "初期表示の見本CSSで実行すると、背景 #f7f5f0、見出し・ボタンの #1a4d8f、リンクの #c0392b などが役割別に表示されます。",
                         ["CSSに書かれた宣言値の集計です。JavaScriptが実行時に当てる色や、実際の描画結果とは異なる場合があります。",
                          "コントラスト比はWCAGの相対輝度の式で計算します。通常の文字では4.5:1以上が目安とされます。",
                          "他サイトの配色は、自分用の参考確認にお使いください。"],
                         js)
    add("color-font-extractor", "色・フォント抜き出し", "CSSから配色・フォント・コントラストを集計",
        "自前のCSS解析ロジック、WCAGのコントラスト計算式",
        "URL自動取得は行わず、貼り付けで解析します。", build_004)

    # 005 site-structure-compare ---------------------------------------------
    sample005a = ("<section><h1>店舗の紹介</h1><p>概要</p><a href=\"#\">予約する</a></section>"
                  "<section><h2>料金</h2><p>案内</p></section><section><h2>よくある質問</h2></section>")
    sample005b = ("<section><h1>サービスの紹介</h1><p>概要</p></section>"
                  "<section><h2>お客様の声</h2><p>口コミ</p></section><section><h2>料金プラン</h2></section>"
                  "<section><h2>ご利用の流れ</h2></section><section><h2>お問い合わせ</h2><form></form></section>")
    def build_005(site):
        form = ""
        for i, (nm, smp) in enumerate([("A社", sample005a), ("B社", sample005b), ("C社", "")], 1):
            form += inp(f"name{i}", f"{i}つ目の呼び名", nm)
            form += area(f"html{i}", f"{i}つ目のHTMLを貼り付け", smp, 5)
        form += btn("run005", "構成を比較する")
        js = r"""
const CATS005=[['ファーストビュー',null],['お悩み',/お悩み|課題/],['特徴・メリット',/特徴|メリット|選ばれる理由/],
 ['お客様の声・事例',/お客様の声|口コミ|事例|レビュー/],['料金',/料金|価格|プラン/],
 ['流れ・手順',/流れ|手順|ステップ/],['よくある質問',/よくある質問|FAQ/i],
 ['保証・特典',/保証|特典/],['問い合わせ・申込み',/お問い合わせ|お申し込み|予約|資料請求/],
 ['会社・店舗情報',/会社概要|店舗情報|アクセス/]];
function analyze005(src){const doc=new DOMParser().parseFromString(src,'text/html');
 const heads=[...doc.querySelectorAll('h1,h2,h3')].map(h=>h.textContent.replace(/\s+/g,' ').trim()).filter(Boolean);
 const text=(doc.body?doc.body.textContent:'').replace(/\s+/g,' ');
 const cats=CATS005.map(c=>{if(!c[1])return doc.querySelector('h1')?1:0;
  const idx=heads.findIndex(h=>c[1].test(h));return idx>=0?idx+1:0;});
 return{heads,chars:text.trim().length,imgs:doc.querySelectorAll('img').length,
  links:doc.querySelectorAll('a').length,buttons:doc.querySelectorAll('button').length,
  forms:doc.querySelectorAll('form').length,
  sections:doc.querySelectorAll('section,article').length,cats};}
function run005(){const pages=[];
 for(let i=1;i<=3;i++){const src=$('html'+i).value;if(src.trim())
  pages.push({name:$('name'+i).value.trim()||('ページ'+i),a:analyze005(src)});}
 if(pages.length<2){$('r').innerHTML='<p>HTMLを2つ以上貼り付けてください。</p>';return;}
 let t='<h2>数の比較</h2><div class="twrap"><table><tr><th>指標</th>'
  +pages.map(p=>'<th>'+escH(p.name)+'</th>').join('')+'</tr>';
 const metrics=[['文字数','chars'],['見出し数',null],['区切り（section等）','sections'],
  ['画像数','imgs'],['リンク数','links'],['ボタン数','buttons'],['フォーム数','forms']];
 for(const m of metrics){t+='<tr><td>'+m[0]+'</td>'+pages.map(p=>'<td>'
  +(m[1]?p.a[m[1]]:p.a.heads.length)+'</td>').join('')+'</tr>';}
 t+='</table></div><h2>要素の有無（数字は見出しの登場順）</h2><div class="twrap"><table><tr><th>要素</th>'
  +pages.map(p=>'<th>'+escH(p.name)+'</th>').join('')+'</tr>';
 CATS005.forEach((c,ci)=>{t+='<tr><td>'+c[0]+'</td>'+pages.map(p=>'<td>'
  +(p.a.cats[ci]?'○（'+p.a.cats[ci]+'番目）':'×')+'</td>').join('')+'</tr>';});
 t+='</table></div><h2>見出しの並び</h2>';
 for(const p of pages)t+='<p><strong>'+escH(p.name)+'</strong>: '
  +escH(p.a.heads.join(' → ')||'見出しが見つかりません')+'</p>';
 $('r').innerHTML=t;}
"""
        return tool_site(ctx, site, "2〜3ページの構成を見比べる",
                         "貼り付けたHTML同士で構成要素の有無と順番を比較",
                         "比較したい2〜3ページのHTMLを貼り付けると、文字数や画像数などの数の比較、料金・口コミ・FAQといった要素の有無と登場順、見出しの並びを1つの表で見比べられます。URLからの自動取得は行いません。",
                         form,
                         "初期表示の見本では、A社にない「お客様の声」「流れ」がB社にあることなどが表で確認できます。自社ページと参考ページを並べると、構成の抜けの確認に使えます。",
                         ["要素の有無は見出しの語句による判定です。見出しに語句が無い要素は「×」になる場合があります。",
                          "ページの良し悪しの採点や、デザイン・色・表示速度の比較は行いません。",
                          "他サイトの内容は自分用の分析にだけお使いください。本文の転載は行いません。"],
                         js)
    add("site-structure-compare", "サイト比較ビュー", "2〜3ページの構成要素を比較表にする",
        "自前の判定規則（ページ内に表示）", "URL自動取得は行わず、HTML貼り付けで比較します。", build_005)

    # 006 first-view-compare -------------------------------------------------
    def build_006(site):
        form = (fileinp("f", "ファーストビューの画像（2〜6枚）", multiple=True)
                + inp("labels", "ラベル（カンマ区切り、任意）", "サイトA,サイトB,サイトC")
                + sel("size", "切り取る画面サイズ", [("375x667", "スマホ 375×667"), ("1280x720", "PC 1280×720")], "375x667")
                + btn("run006", "並べて1枚にする"))
        js = r"""
async function run006(){const files=[...$('f').files].slice(0,6);
 if(files.length<2){$('r').innerHTML='<p>画像を2枚以上選んでください。</p>';return;}
 const labels=$('labels').value.split(',').map(s=>s.trim());
 const wh=$('size').value.split('x').map(Number),tw=wh[0],th=wh[1];
 try{const imgs=[];for(const f of files){if(f.size>20*1024*1024)throw new Error('20MBを超える画像があります。');
  imgs.push(await loadImgFile(f));}
 const labelH=44,gap=12;
 const c=cv(tw*imgs.length+gap*(imgs.length-1),th+labelH),x=c.getContext('2d');
 x.fillStyle='#ffffff';x.fillRect(0,0,c.width,c.height);
 imgs.forEach((im,i)=>{const ox=i*(tw+gap);
  const scale=tw/im.naturalWidth,srcH=Math.min(im.naturalHeight,th/scale);
  x.fillStyle='#dddddd';x.fillRect(ox,0,tw,th);
  x.drawImage(im,0,0,im.naturalWidth,srcH,ox,0,tw,srcH*scale);
  x.fillStyle='#222222';x.font='bold 24px sans-serif';x.textAlign='center';
  x.fillText(labels[i]||('サイト'+(i+1)),ox+tw/2,th+32);});
 const blob=await canvasBlob(c);window._blob006=blob;
 const url=URL.createObjectURL(blob);
 $('r').innerHTML='<p>'+imgs.length+'枚を上端から'+tw+'×'+th+'相当で切り取り、横に並べました。'
  +'高さが足りない画像は灰色で示しています。</p>'
  +'<p><img alt="並べたファーストビュー" style="max-width:100%" src="'+url+'"></p>'
  +'<p><button type="button" onclick="dlBlob(window._blob006,\'first-view-compare.png\')">PNGを保存</button></p>';
 }catch(e){$('r').innerHTML='<p>'+escH(e.message)+'</p>';}}
"""
        return tool_site(ctx, site, "ファーストビューを並べて比較する",
                         "複数画像の上端を同じ範囲で切り取り横に並べるツール",
                         "複数サイトの最初の画面の画像を、同じ大きさ・同じ切り取り位置（上端から）で横に並べ、ラベル付きの1枚のPNGにします。URLを入れて画面を自動で撮る機能はありません。スクリーンショットはご自身で用意してください。",
                         form,
                         "スマホ表示のスクリーンショットを3枚選び、ラベルにサイト名を入れると、375×667相当でそろえた比較画像ができます。見出しの大きさやボタンの位置の見比べに使えます。",
                         ["他サイトの画面には著作権があります。資料への利用や公開・再配布の可否は、各サイトの利用規約などをご自身で確認してください。",
                          "切り取りは画像の幅を基準に上端から行います。撮影時の倍率が違う画像同士では、文字の大きさの比較がずれる場合があります。"],
                         js)
    add("first-view-compare", "ファーストビュー比較", "複数画像の上端をそろえて横並びPNGにする",
        "自前のCanvas処理", "URLからの自動撮影は行いません。", build_006)

    # 007 mobile-preview -----------------------------------------------------
    def build_007(site):
        devices = [("360x740", "Android小型 360×740", True), ("390x844", "iPhone標準 390×844", True),
                   ("412x915", "Android大型 412×915", True), ("430x932", "iPhone大型 430×932", True),
                   ("375x667", "iPhone SE相当 375×667", False), ("768x1024", "タブレット 768×1024", False)]
        form = inp("url", "表示するURL", "https://example.com", typ="url")
        for i, (v, t, checked) in enumerate(devices):
            form += chk(f"dev{i}", t, checked)
        form += (inp("custom", "カスタム幅（px、280〜600。空欄なら使わない）", "", typ="number")
                 + sel("scale", "表示倍率", [("0.5", "50%"), ("0.75", "75%"), ("1", "100%")], "0.75")
                 + btn("run007", "プレビューを表示する"))
        js = r"""
const DEVS007=[['360x740','Android小型'],['390x844','iPhone標準'],['412x915','Android大型'],
 ['430x932','iPhone大型'],['375x667','iPhone SE相当'],['768x1024','タブレット']];
function run007(){let u=$('url').value.trim();if(!u){$('r').innerHTML='<p>URLを入力してください。</p>';return;}
 if(!/^https?:\/\//.test(u))u='https://'+u;
 const scale=parseFloat($('scale').value);const list=[];
 DEVS007.forEach((d,i)=>{if($('dev'+i).checked)list.push(d);});
 const cw=parseInt($('custom').value);
 if(cw>=280&&cw<=600)list.push([cw+'x800','カスタム']);
 if(!list.length){$('r').innerHTML='<p>端末を1つ以上選んでください。</p>';return;}
 let t='<p>'+escH(u)+' を '+list.length+'種類の幅で表示します。'
  +'埋め込みを禁止しているサイトは空白になる場合があります。その場合はリンクから直接開いて確認してください。</p>'
  +'<p><a href="'+escH(u)+'" target="_blank" rel="noopener">URLを別タブで開く</a></p>'
  +'<div style="display:flex;flex-wrap:wrap;gap:16px">';
 for(const d of list){const wh=d[0].split('x').map(Number);
  t+='<figure style="margin:0"><figcaption>'+escH(d[1])+' '+wh[0]+'×'+wh[1]+'</figcaption>'
   +'<div style="width:'+Math.round(wh[0]*scale)+'px;height:'+Math.round(wh[1]*scale)+'px;overflow:hidden;border:1px solid #999">'
   +'<iframe title="'+escH(d[1])+'のプレビュー" src="'+escH(u)+'" width="'+wh[0]+'" height="'+wh[1]+'" '
   +'style="border:0;transform:scale('+scale+');transform-origin:0 0" loading="lazy"></iframe></div></figure>';}
 t+='</div>';$('r').innerHTML=t;}
"""
        return tool_site(ctx, site, "スマホ表示を端末幅ごとにプレビュー",
                         "URLを複数のスマホ画面幅で並べて表示するツール",
                         "URLを入れると、代表的なスマホ・タブレットの画面幅で同時に並べて表示し、レイアウト崩れや文字の折り返し、ボタンの大きさを見比べられます。",
                         form,
                         "公開前のLPのURLを入れ、端末を4種類選んで表示すると、幅ごとの見え方の違いを一度に確認できます。カスタム幅では任意の幅（280〜600px）も試せます。",
                         ["実機の再現ではありません。iPhoneのSafariやAndroidのChromeそのものの描画、ブラウザのバー、タッチ操作、端末判定で表示を変えるサイトの出し分けは再現しません。",
                          "埋め込みを禁止しているサイト（X-Frame-Optionsなどを設定しているサイト）は空白になります。その場合は別タブで開いて確認してください。",
                          "入力したURLは、表示のためにブラウザからそのサイトへ直接アクセスします。このページのサーバーには送りません。"],
                         js)
    add("mobile-preview", "スマホ表示プレビュー", "URLを複数の端末幅で並べて表示",
        "端末幅のプリセット（ページ内に表示）", "埋め込み禁止サイトは表示できません。", build_007)

    # 008 button-copy-ab-maker ----------------------------------------------
    def build_008(site):
        purposes = [("document", "資料請求"), ("reserve", "予約"), ("buy", "購入"),
                    ("consult", "相談"), ("download", "ダウンロード"), ("inquiry", "問い合わせ"),
                    ("register", "会員登録"), ("trial", "無料体験・申込み")]
        form = (sel("purpose", "ボタンの目的", purposes, "document")
                + inp("gain", "得られるもの（任意。例: 料金の目安）", "料金の目安")
                + inp("effort", "かかる手間（任意。例: 1分）", "1分")
                + inp("maxlen", "文字数の上限（6〜20）", "14", typ="number")
                + chk("free", "本当に無料である（無料の文言案を出す）")
                + inp("aText", "A案（空欄なら候補の1番目）", "")
                + inp("bText", "B案（空欄なら候補の2番目）", "")
                + sel("color", "ボタンの色", [("#1a7f37", "緑"), ("#1a4d8f", "青"),
                                              ("#c0392b", "赤"), ("#e67e22", "橙"), ("#222222", "黒")], "#1a7f37")
                + btn("run008", "文言案を作る"))
        js = r"""
const TPL008={document:['資料を請求する','資料をもらう','{gain}を見る','{gain}を請求する','無料で資料請求','資料請求はこちら'],
 reserve:['予約する','空き状況を見る','{effort}で予約する','今すぐ予約','予約はこちら','来店予約をする'],
 buy:['購入する','カートに入れる','注文する','今すぐ購入','購入手続きへ','お買い物かごへ'],
 consult:['相談する','無料で相談する','{effort}で相談','相談はこちら','専門家に聞く','まずは相談'],
 download:['ダウンロードする','資料をダウンロード','{gain}をもらう','無料ダウンロード','今すぐ受け取る'],
 inquiry:['問い合わせる','お問い合わせはこちら','質問する','{effort}で問い合わせ','連絡する'],
 register:['会員登録する','登録する','無料で登録','アカウントを作る','今すぐ登録'],
 trial:['無料で試す','体験を申し込む','{effort}で開始','まずは試してみる','申込みはこちら']};
const WARN008=[['\u5fc5\u305a','成果を断定する表現は避けてください'],['絶対','断定表現は避けてください'],
 ['No'+'.1','順位をうたう表現は根拠の表示が必要です'],['\u6700\u5b89','価格の優位をうたう表現は根拠の表示が必要です'],['今だけ','期間の根拠を確認してください'],
 ['無料','条件（期間・回数など）の表示を確認してください'],['簡単','手間の実態と合うか確認してください']];
function run008(){const purpose=$('purpose').value,gain=$('gain').value.trim()||'資料';
 const effort=$('effort').value.trim(),maxlen=Math.min(20,Math.max(6,parseInt($('maxlen').value)||14));
 let cands=TPL008[purpose].map(t=>t.replace('{gain}',gain).replace('{effort}',effort||'1分'));
 if(!$('free').checked)cands=cands.filter(t=>!t.includes('無料'));
 cands=[...new Set(cands)].filter(t=>[...t].length<=maxlen);
 if(!cands.length){$('r').innerHTML='<p>条件に合う案がありません。文字数の上限を増やしてください。</p>';return;}
 const a=$('aText').value.trim()||cands[0],b=$('bText').value.trim()||cands[1]||cands[0];
 const color=$('color').value;
 const warn=t=>WARN008.filter(w=>t.includes(w[0])).map(w=>w[1]).join(' / ');
 let t='<h2>文言案（'+cands.length+'件）</h2><ul>';
 for(const c of cands){const w=warn(c);t+='<li>'+escH(c)+'（'+[...c].length+'字）'
  +(w?' <span style="color:#b00020">注意: '+escH(w)+'</span>':'')+'</li>';}
 t+='</ul><h2>A/B見比べ</h2><div style="display:flex;gap:16px;flex-wrap:wrap">';
 for(const pair of [['A案',a],['B案',b]]){
  t+='<div style="border:1px solid #999;padding:16px;width:300px;max-width:100%">'
   +'<p style="margin:0 0 12px">'+pair[0]+'</p>'
   +'<p style="margin:0"><span style="display:block;text-align:center;background:'+color
   +';color:#ffffff;padding:14px 8px;border-radius:8px;font-weight:700">'+escH(pair[1])+'</span></p>'
   +(warn(pair[1])?'<p style="color:#b00020">注意: '+escH(warn(pair[1]))+'</p>':'')+'</div>';}
 t+='</div>';
 window._copy008='A案: '+a+'\nB案: '+b+'\n候補:\n'+cands.join('\n');
 t+='<p><button type="button" onclick="copyText(window._copy008,\'msg\')">案をコピー</button> <span id="msg"></span></p>'
  +'<p>どちらの案の成果がよいかは、このページでは判定しません。実際の比較は広告・LPツール側で行ってください。</p>';
 $('r').innerHTML=t;}
"""
        return tool_site(ctx, site, "ボタン文言のAB案を作る",
                         "目的別のテンプレートからボタン文言案を出し見比べる",
                         "ボタンの目的、得られるもの、かかる手間を入れると、文言案の一覧と注意語の警告、A案・B案の見比べ表示を作ります。",
                         form,
                         "目的「資料請求」、得られるもの「料金の目安」で実行すると、「資料を請求する」「料金の目安を見る」などの案が出ます。A案・B案の欄に気になる案を入れて見比べ、コピーして社内確認に使えます。",
                         ["文言はテンプレートの組み立てです。クリック率などの成果の予測や判定は行いません。",
                          "注意語の警告は一般的な確認の目安です。表示の法令適合を保証するものではありません。",
                          "「無料」の案は、本当に無料である場合にだけ表示します。条件がある場合は条件の表示も合わせて確認してください。"],
                         js)
    add("button-copy-ab-maker", "ボタン文言ABメーカー", "目的別テンプレートでボタン文言案を生成",
        "自前のテンプレート表（ページ内に前提を表示）", "成果の予測・判定は行いません。", build_008)

    # 009 form-order-planner -------------------------------------------------
    catalog009 = [
        ("name", "氏名", 1, "text", "name"), ("kana", "ふりがな", 1, "text", "name"),
        ("email", "メールアドレス", 1, "email", "email"), ("tel", "電話番号", 2, "tel", "tel"),
        ("company", "会社名", 1, "text", "organization"), ("dept", "部署・役職", 1, "text", "organization-title"),
        ("zip", "郵便番号", 1, "text", "postal-code"), ("address", "住所", 2, "text", "street-address"),
        ("date", "希望日", 2, "date", ""), ("time", "希望時間帯", 1, "select", ""),
        ("menu", "希望メニュー・プラン", 1, "select", ""), ("people", "人数", 1, "number", ""),
        ("budget", "予算", 2, "select", ""), ("source", "知ったきっかけ", 1, "select", ""),
        ("category", "問い合わせ種別", 1, "select", ""), ("body", "本文・ご要望", 3, "textarea", ""),
        ("birth", "生年月日", 2, "date", "bday"), ("gender", "性別", 1, "select", "sex"),
        ("url", "WebサイトURL", 2, "url", "url"), ("file", "添付ファイル", 3, "file", ""),
    ]
    def build_009(site):
        form = sel("purpose", "フォームの目的",
                   [("inquiry", "問い合わせ"), ("document", "資料請求"), ("booking", "予約・申込")], "inquiry")
        form += "<p>聞きたい項目を選んでください（必須にする項目は右のチェック）。</p>"
        defaults = {"name", "email", "category", "body", "tel"}
        required = {"name", "email", "body"}
        for key, label, burden, typ, ac in catalog009:
            form += (f'<p><label for="item-{key}"><input id="item-{key}" type="checkbox"'
                     f'{" checked" if key in defaults else ""}> {esc(label)}（負担{burden}）</label> '
                     f'<label for="req-{key}"><input id="req-{key}" type="checkbox"'
                     f'{" checked" if key in required else ""}> 必須</label></p>')
        form += (inp("custom", "追加項目（任意。カンマ区切りで最大3つ）", "")
                 + btn("run009", "フォーム案を作る"))
        catalog_js = ",".join(
            "{key:'%s',label:'%s',burden:%d,type:'%s',ac:'%s'}" % (k, l, b, t, a)
            for k, l, b, t, a in catalog009)
        js = r"""
const CAT009=[__CATALOG__];
const GROUP009={category:0,menu:0,date:1,time:1,people:1,name:2,kana:2,company:2,dept:2,
 email:3,tel:3,zip:4,address:4,birth:4,gender:4,url:4,budget:5,source:6,file:7,body:8};
const REASON009=['最初に用件を選ぶと、後の入力の見通しが立ちます','希望条件は、連絡先より先に聞くと答えやすくなります',
 '名前などの基本情報は早めに置きます','連絡先は、入力の山場として中盤に置きます',
 '住所などの詳しい情報は後半に置きます','金額の質問は、負担が大きいため後半に置きます',
 'きっかけの質問は任意にして最後の方に置きます','添付は手間が大きいため最後の方に置きます',
 '自由記述は最後に置くと、途中で止まりにくくなります'];
function run009(){const purpose=$('purpose').value;const items=[];
 for(const c of CAT009){if($('item-'+c.key).checked)
  items.push({...c,req:$('req-'+c.key).checked,group:GROUP009[c.key]});}
 const customs=$('custom').value.split(',').map(s=>s.trim()).filter(Boolean).slice(0,3);
 customs.forEach((label,i)=>items.push({key:'custom'+i,label,burden:2,type:'text',ac:'',req:false,group:7}));
 if(!items.length){$('r').innerHTML='<p>項目を1つ以上選んでください。</p>';return;}
 items.sort((a,b)=>a.group-b.group||a.burden-b.burden);
 items.push({key:'agree',label:'個人情報の取り扱いへの同意',burden:1,type:'checkbox',ac:'',req:true,group:9});
 const totalBurden=items.reduce((s,i)=>s+i.burden,0);
 const reqCount=items.filter(i=>i.req).length;
 let t='<p>項目数 '+items.length+'件（同意欄を含む）、必須 '+reqCount+'件、負担点数の合計 '+totalBurden+'点です。</p>'
  +'<div class="twrap"><table><tr><th>順番</th><th>項目</th><th>入力部品</th><th>必須・任意</th><th>負担</th><th>並べた理由</th></tr>';
 items.forEach((it,i)=>{t+='<tr><td>'+(i+1)+'</td><td>'+escH(it.label)+'</td><td>'+escH(it.type)
  +(it.ac?'（autocomplete='+escH(it.ac)+'）':'')+'</td><td>'+(it.req?'必須':'任意')+'</td><td>'+it.burden+'</td><td>'
  +escH(it.group===9?'送信直前に確認してもらいます':REASON009[it.group])+'</td></tr>';});
 t+='</table></div><h2>見直しメモ</h2><ul>';
 const notes=[];
 if(items.length>10)notes.push('項目が10件を超えています。本当に必要な項目か、後から聞ける項目がないか確認してください。');
 if(reqCount>6)notes.push('必須項目が多めです。任意にできる項目がないか確認してください。');
 if(items.some(i=>i.key==='tel')&&purpose==='document')
  notes.push('資料請求で電話番号を聞くと離脱の要因になりやすいため、必要性を確認してください。');
 if(items.some(i=>i.key==='address')&&!items.some(i=>i.key==='zip'))
  notes.push('住所を聞く場合は、郵便番号からの自動入力があると負担が下がります。');
 if(!items.some(i=>i.key==='email')&&!items.some(i=>i.key==='tel'))
  notes.push('連絡手段（メールまたは電話）が選ばれていません。返信方法を確認してください。');
 if(!notes.length)notes.push('大きな見直し点は見つかりませんでした。');
 t+=notes.map(n=>'<li>'+escH(n)+'</li>').join('')+'</ul>';
 let html='<form method="post" action="">\n';
 for(const it of items){const id='f-'+it.key;
  html+='  <p><label for="'+id+'">'+it.label+(it.req?'（必須）':'')+'</label><br>\n';
  if(it.type==='textarea')html+='  <textarea id="'+id+'" name="'+it.key+'" rows="5"'+(it.req?' required':'')+'></textarea></p>\n';
  else if(it.type==='select')html+='  <select id="'+id+'" name="'+it.key+'"'+(it.req?' required':'')+'><option value="">選択してください</option></select></p>\n';
  else if(it.type==='checkbox')html+='  <input id="'+id+'" name="'+it.key+'" type="checkbox" required></p>\n';
  else html+='  <input id="'+id+'" name="'+it.key+'" type="'+it.type+'"'
   +(it.ac?' autocomplete="'+it.ac+'"':'')+(it.req?' required':'')+'></p>\n';}
 html+='  <p><button type="submit">送信する</button></p>\n</form>';
 window._html009=html;
 t+='<p><label for="snippet">HTMLの雛形（label付き）</label><br>'
  +'<textarea id="snippet" rows="12" style="width:100%;box-sizing:border-box">'+escH(html)+'</textarea></p>'
  +'<p><button type="button" onclick="copyText(window._html009,\'msg\')">HTMLをコピー</button> '
  +'<button type="button" onclick="dlText(window._html009,\'form.html\',\'text/html;charset=utf-8\')">HTMLを保存</button> '
  +'<span id="msg"></span></p>';
 $('r').innerHTML=t;}
""".replace("__CATALOG__", catalog_js)
        return tool_site(ctx, site, "フォームの項目順と雛形を作る",
                         "聞きたい項目から負担の軽い順のフォーム案とHTML雛形を生成",
                         "問い合わせ・資料請求・予約などのフォームで聞きたい項目を選ぶと、入力の負担が軽い順に並んだフォーム案、各項目の入力部品、見直しメモ、そのまま貼れるHTMLの雛形を出します。",
                         form,
                         "初期表示（氏名・メール・電話・種別・本文）で実行すると、種別→氏名→連絡先→本文→同意の順に並び、負担点数とHTML雛形が表示されます。",
                         ["並び順と負担点数は、一般的な設計の考え方にもとづく自前の目安です。離脱率の改善を保証・予測するものではありません。",
                          "個人情報の取り扱いへの同意欄は自動で追加します。プライバシーポリシーへのリンクなど、表示内容はご自身で確認してください。",
                          "送信先の設定やスパム対策は含まれません。雛形は出発点としてお使いください。"],
                         js)
    add("form-order-planner", "フォーム設計ツール", "項目の並び順・負担点数・HTML雛形を生成",
        "自前の項目カタログ（ページ内に表示）", "離脱率の改善は保証しません。", build_009)

    # 010 sitemap-diagram ----------------------------------------------------
    sample010 = ("https://example.com/\nhttps://example.com/about/\nhttps://example.com/service/\n"
                 "https://example.com/service/price/\nhttps://example.com/service/faq/\n"
                 "https://example.com/blog/\nhttps://example.com/blog/post-1/\nhttps://example.com/contact/")
    def build_010(site):
        form = (inp("url", "サイトのURL（参考リンク用。取得はしません）", "https://example.com", typ="url")
                + btn("open010", "sitemap.xmlを別タブで開く")
                + area("src", "sitemap.xmlの中身、またはURLの一覧（1行に1つ）", sample010, 9)
                + sel("depth", "表示する深さ", [(str(i), str(i)) for i in range(1, 7)], "3")
                + btn("run010", "構成図を作る"))
        js = r"""
function open010(){let u=$('url').value.trim();if(!u){$('r').innerHTML='<p>URLを入力してください。</p>';return;}
 if(!/^https?:\/\//.test(u))u='https://'+u;
 const target=u.endsWith('.xml')?u:u.replace(/\/?$/,'/')+'sitemap.xml';
 window.open(target,'_blank','noopener');
 $('r').innerHTML='<p>sitemap.xmlを別タブで開きました。このページでは他サイトを自動取得できないため、'
  +'中身をコピーして下の欄に貼り付けてください。</p>';}
function run010(){const src=$('src').value;
 if(/<sitemapindex/i.test(src)){$('r').innerHTML='<p>これはsitemapの目次です。目次に載っている各sitemapの中身を貼ってください。</p>';return;}
 let urls=[];
 const locs=src.match(/<loc>\s*([^<]+?)\s*<\/loc>/g);
 if(locs)urls=locs.map(s=>s.replace(/<\/?loc>/g,'').trim());
 else urls=src.split(/\r?\n/).map(s=>s.trim()).filter(s=>/^https?:\/\//.test(s));
 urls=[...new Set(urls)].slice(0,2000);
 if(!urls.length){$('r').innerHTML='<p>URLが見つかりませんでした。sitemap.xmlの中身か、1行1URLの一覧を貼ってください。</p>';return;}
 const maxDepth=parseInt($('depth').value);
 const root={name:'',children:{},url:''};
 let host='';
 for(const u of urls){let parsed;try{parsed=new URL(u);}catch(e){continue;}
  host=host||parsed.host;const parts=parsed.pathname.split('/').filter(Boolean);
  let node=root;node.name=parsed.host;
  parts.forEach((p,i)=>{if(!node.children[p])node.children[p]={name:p,children:{},url:''};
   node=node.children[p];if(i===parts.length-1)node.url=u;});}
 const lines=[],mermaid=['graph TD'];let nodeId=0;const ids=new Map();
 const walk=(node,depth,prefix)=>{const keys=Object.keys(node.children).sort();
  for(const k of keys){const child=node.children[k];
   lines.push(prefix+k+(child.url?'':'（ページなし）'));
   const id='n'+(++nodeId);ids.set(child,id);
   if(depth<maxDepth)walk(child,depth+1,prefix+'  ');}};
 walk(root,1,'');
 const walkM=(node,parentId,depth)=>{for(const k of Object.keys(node.children).sort()){
   const child=node.children[k];const id=ids.get(child);if(!id)continue;
   mermaid.push('  '+parentId+' --> '+id+'["'+k.replace(/"/g,'')+'"]');
   if(depth<maxDepth)walkM(child,id,depth+1);}};
 walkM(root,'root',1);mermaid.splice(1,0,'  root["'+host+'"]');
 const text=host+'\n'+lines.map(l=>'  '+l).join('\n');
 window._text010=text;window._mermaid010=mermaid.join('\n');
 window._csv010='url,depth\n'+urls.map(u=>{try{return u+','+new URL(u).pathname.split('/').filter(Boolean).length;}
  catch(e){return u+',0';}}).join('\n');
 $('r').innerHTML='<p>'+escH(host)+' のページ '+urls.length+'件を、深さ'+maxDepth+'まで表示します。</p>'
  +'<pre style="overflow-x:auto;border:1px solid #999;padding:12px">'+escH(text)+'</pre>'
  +'<p><button type="button" onclick="copyText(window._text010,\'msg\')">テキストをコピー</button> '
  +'<button type="button" onclick="copyText(window._mermaid010,\'msg\')">Mermaid記法をコピー</button> '
  +'<button type="button" onclick="dlText(window._csv010,\'urls.csv\',\'text/csv;charset=utf-8\')">URL一覧CSVを保存</button> '
  +'<span id="msg"></span></p>'
  +'<p>結果はURLの区切りから機械的に作った参考図です。実際のメニューやリンクの関係とは異なることがあります。</p>';}
"""
        return tool_site(ctx, site, "sitemapからページ構成の図を作る",
                         "sitemap.xmlやURL一覧から階層のツリー図を生成",
                         "sitemap.xmlの中身やURLの一覧を貼り付けると、URLの階層からページ構成のツリー図（テキスト・Mermaid記法・CSV）を作ります。URLからの自動取得はこのページでは行いません。sitemap.xml自体を作るツールではありません。",
                         form,
                         "初期表示のURL一覧で実行すると、example.com配下の階層がインデント付きで表示されます。sitemap.xmlを開くボタンから中身をコピーして貼る使い方もできます。",
                         ["ページのタイトルは取得しません。名前はURLの最後の区切りで表示します。",
                          "取得した内容は、ご自身の分析にだけお使いください。",
                          "深さを超える階層は表示を省略します。CSVには全URLが入ります。"],
                         js)
    add("sitemap-diagram", "サイトマップ作成", "sitemap・URL一覧から構成ツリーを生成",
        "自前のURL階層解析ロジック", "URL自動取得は行わず、貼り付けで作図します。", build_010)

    # 011 thanks-page-maker --------------------------------------------------
    def build_011(site):
        form = (sel("purpose", "目的", [("reserve", "予約"), ("document", "資料請求")], "reserve")
                + inp("biz", "事業者名（必須）", "くらし美容室")
                + inp("target", "対象名（メニュー名・資料名、任意）", "カット＋カラー")
                + sel("status", "受付の状態（予約の場合）",
                      [("confirmed", "予約確定"), ("pending", "確認後に確定連絡")], "confirmed")
                + sel("place", "来店かオンラインか（予約確定の場合）",
                      [("visit", "来店"), ("online", "オンライン"), ("none", "指定しない")], "visit")
                + sel("mail", "確認メールの自動返信（予約確定の場合）",
                      [("yes", "あり"), ("no", "なし")], "yes")
                + sel("contact", "連絡手段（確認後に確定連絡の場合）",
                      [("メール", "メール"), ("電話", "電話"), ("LINE", "LINE")], "メール")
                + sel("when", "連絡の目安", [("すぐに", "すぐ"), ("1営業日以内に", "1営業日以内"),
                                              ("2営業日以内に", "2営業日以内"), ("3営業日以内に", "3営業日以内")],
                      "1営業日以内に")
                + inp("dlurl", "資料のダウンロード先URL（資料請求・任意）", "", typ="url")
                + inp("tel", "問い合わせ先（電話番号など、任意）", "")
                + inp("back", "戻り先URL（トップページなど、任意）", "", typ="url")
                + inp("ga", "GA4測定ID（任意。例: G-XXXXXXXXXX）", "")
                + btn("run011", "サンクスページを作る"))
        js = r"""
function run011(){const biz=$('biz').value.trim();
 if(!biz){$('r').innerHTML='<p>事業者名を入力してください。</p>';return;}
 const purpose=$('purpose').value,target=$('target').value.trim();
 const status=$('status').value,place=$('place').value,mail=$('mail').value;
 const contact=$('contact').value,when=$('when').value;
 const dlurl=$('dlurl').value.trim(),tel=$('tel').value.trim(),back=$('back').value.trim();
 const ga=$('ga').value.trim();
 let title,lead,steps=[];
 if(purpose==='reserve'&&status==='confirmed'){title='ご予約ありがとうございます';
  lead=(target?('「'+target+'」の'):'')+'ご予約を受け付けました。';
  steps.push(mail==='yes'?'確認メールをお送りしました。内容をご確認ください。'
   :'確認メールはお送りしていません。この画面の内容をお控えください。');
  steps.push(place==='visit'?'当日は予約時間の5分前までにお越しください。'
   :place==='online'?'当日は案内するURLからご参加ください。':'当日の案内をご確認ください。');
  steps.push('変更・キャンセルはお早めにご連絡ください。');}
 else if(purpose==='reserve'){title='ご予約を受け付けました';
  lead=(target?('「'+target+'」の'):'')+'ご予約内容を確認しています。';
  steps.push(when+contact+'で確定のご連絡をします。');
  steps.push('連絡が届くまでは予約は確定していません。');
  steps.push('お急ぎの場合はお問い合わせください。');}
 else{title='資料請求ありがとうございます';
  lead=(target?('「'+target+'」の'):'')+'資料請求を受け付けました。';
  if(dlurl)steps.push('下のボタンから資料をダウンロードできます。');
  else steps.push(when+'メールで資料をお送りします。');
  steps.push('メールが届かない場合は、迷惑メールフォルダもご確認ください。');
  steps.push('ご不明点はお気軽にお問い合わせください。');}
 let body='<h1>'+escH(title)+'</h1>\n<p>'+escH(lead)+'</p>\n<ol>\n'
  +steps.map(s=>'  <li>'+escH(s)+'</li>').join('\n')+'\n</ol>\n';
 if(purpose==='document'&&dlurl)body+='<p><a class="btn" href="'+escH(dlurl)+'">資料をダウンロードする</a></p>\n';
 if(tel)body+='<p>お問い合わせ: '+escH(tel)+'</p>\n';
 if(back)body+='<p><a href="'+escH(back)+'">トップページへ戻る</a></p>\n';
 body+='<p class="biz">'+escH(biz)+'</p>\n';
 let gaCode='';
 if(ga){if(!/^G-[A-Z0-9]+$/i.test(ga)){$('r').innerHTML='<p>GA4測定IDの形式を確認してください（例: G-XXXXXXXXXX）。</p>';return;}
  gaCode='<script async src="https://www.googletagmanager.com/gtag/js?id='+ga+'"><\/script>\n'
   +'<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}'
   +'gtag(\'js\',new Date());gtag(\'config\',\''+ga+'\');'
   +'if(!sessionStorage.getItem(\'thanks_counted\')){sessionStorage.setItem(\'thanks_counted\',\'1\');'
   +'gtag(\'event\',\'generate_lead\');}<\/script>\n';}
 const html='<!DOCTYPE html>\n<html lang="ja"><head><meta charset="utf-8">\n'
  +'<meta name="viewport" content="width=device-width,initial-scale=1">\n'
  +'<meta name="robots" content="noindex">\n<title>'+escH(title)+' | '+escH(biz)+'</title>\n'
  +'<style>body{font-family:system-ui,sans-serif;line-height:1.8;margin:0;color:#222222}'
  +'main{max-width:640px;margin:0 auto;padding:32px 16px}'
  +'.btn{display:inline-block;background:#1a7f37;color:#ffffff;padding:12px 28px;border-radius:8px;text-decoration:none}'
  +'.biz{color:#666666;margin-top:40px}</style>\n'+gaCode+'</head>\n<body><main>\n'+body+'</main></body></html>';
 window._html011=html;
 $('r').innerHTML='<p>プレビュー</p><iframe title="サンクスページのプレビュー" style="width:100%;height:380px;border:1px solid #999" srcdoc="'+escH(html)+'"></iframe>'
  +'<p><label for="out">生成したHTML</label><br><textarea id="out" rows="12" style="width:100%;box-sizing:border-box">'
  +escH(html)+'</textarea></p>'
  +'<p><button type="button" onclick="copyText(window._html011,\'msg\')">HTMLをコピー</button> '
  +'<button type="button" onclick="dlText(window._html011,\'thanks.html\',\'text/html;charset=utf-8\')">HTMLを保存</button> '
  +'<span id="msg"></span></p>'
  +'<h2>公開前チェック</h2><ul><li>申込フォームの完了後にこのページへ移動する設定をしたか</li>'
  +'<li>連絡の目安や問い合わせ先が実際の運用と合っているか</li>'
  +'<li>計測タグを入れた場合、テスト送信で1回だけ計上されるか</li></ul>';}
"""
        return tool_site(ctx, site, "サンクスページのHTMLを作る",
                         "予約・資料請求の完了ページを雛形から生成するツール",
                         "予約・資料請求の申込直後に表示するサンクスページ（完了ページ）を、目的別の雛形に入力を差し込んで作ります。出力はnoindex付き・スマホ対応の1ファイルHTMLです。",
                         form,
                         "事業者名と対象名を入れて実行すると、受付完了・次に起きること・問い合わせ先・次の一歩を含むページがプレビュー表示されます。保存して自サイトに置き、フォームの完了後リダイレクト先に設定してください。",
                         ["申込フォームとの連携設定、申込内容の表示、メール自動返信文の作成、WordPressなどのビルダーへの直接反映は行いません。",
                          "GA4測定IDを入れると、同じタブでの再読み込みで二重に計上しない簡易対策付きのイベントコードを同梱します。計測の仕様はご自身の環境で確認してください。",
                          "連絡の目安など、実際の運用と異なる文面になっていないか公開前に確認してください。"],
                         js)
    add("thanks-page-maker", "サンクスページ作成", "完了ページのHTML雛形を生成",
        "自前の雛形（ページ内に前提を表示）", "フォーム連携設定は利用者側で行います。", build_011)

    # 012 faq-maker ----------------------------------------------------------
    sample012 = ("駐車場はありますか？\n返信: 店舗前に3台分の駐車場があります。\n---\n"
                 "駐車場はありますか。車で行けますか？\n---\n"
                 "料金の支払い方法を教えてください。\n返信: 現金とクレジットカードが使えます。\n---\n"
                 "料金の支払い方法を教えてください。カードは使えますか？\n---\n"
                 "予約は必要ですか？\n---\n予約は必要ですか。なしでも行けますか？")
    def build_012(site):
        form = (area("src", "問い合わせ履歴（1件ごとを「---」の行で区切る。返信は「返信:」の行から）", sample012, 12)
                + sel("theta", "まとめ方", [("0.5", "細かく分ける"), ("0.35", "標準"), ("0.2", "ざっくりまとめる")], "0.35")
                + sel("mincount", "最低件数", [("1", "1件以上"), ("2", "2件以上"), ("3", "3件以上"), ("5", "5件以上")], "2")
                + btn("run012", "FAQの下書きを作る"))
        js = r"""
function mask012(s){return s.replace(/[\w.+-]+@[\w-]+\.[\w.]+/g,'【メールアドレス】')
 .replace(/0\d{1,4}-\d{1,4}-\d{3,4}/g,'【電話番号】')
 .replace(/〒?\d{3}-\d{4}/g,'【郵便番号】');}
function grams012(s){const t=s.replace(/[\s。、？?！!・「」『』（）()]/g,'');const set=new Set();
 for(let i=0;i<t.length-1;i++)set.add(t.slice(i,i+2));return set;}
function sim012(a,b){if(!a.size||!b.size)return 0;let inter=0;
 for(const g of a)if(b.has(g))inter++;return inter/(a.size+b.size-inter);}
const CATS012=[['料金・支払い',/料金|価格|支払|カード|現金/],['予約',/予約|空き/],
 ['アクセス・駐車場',/駐車|アクセス|場所|駅|車/],['営業時間・休み',/営業|時間|休み|定休/],
 ['キャンセル・変更',/キャンセル|変更|取消/],['その他',null]];
function run012(){const src=$('src').value;if(!src.trim()){$('r').innerHTML='<p>問い合わせ履歴を貼り付けてください。</p>';return;}
 const theta=parseFloat($('theta').value),minc=parseInt($('mincount').value);
 const chunks=src.split(/^[ \t]*---[ \t]*$/m).flatMap(c=>c.split(/\n(?:[ \t]*\n){2,}/))
  .map(c=>c.trim()).filter(Boolean).slice(0,1000);
 const items=chunks.map(c=>{const m=c.match(/^([\s\S]*?)\n\s*(?:返信|回答|A)[:：]\s*([\s\S]*)$/);
  const q=(m?m[1]:c).replace(/^\s*(問い合わせ|お問い合わせ|質問|Q)[:：]\s*/,'').trim();
  return{q:mask012(q),a:m?mask012(m[2].trim()):'',grams:grams012(q)};}).filter(i=>i.q);
 const groups=[];
 for(const it of items){let best=null,bestSim=0;
  for(const g of groups){const s=sim012(it.grams,g.grams);if(s>bestSim){bestSim=s;best=g;}}
  if(best&&bestSim>=theta){best.items.push(it);if(!best.a&&it.a)best.a=it.a;}
  else groups.push({q:it.q,a:it.a,grams:it.grams,items:[it]});}
 const shown=groups.filter(g=>g.items.length>=minc).sort((a,b)=>b.items.length-a.items.length);
 if(!shown.length){$('r').innerHTML='<p>条件に合うまとまりがありません。最低件数を下げるか、まとめ方を「ざっくり」にしてください。</p>';return;}
 let html='<section class="faq">\n<h2>よくある質問</h2>\n';
 let t='<p>'+items.length+'件を'+groups.length+'グループにまとめ、'+shown.length+'件を表示します。'
  +'メールアドレス・電話番号・郵便番号らしい文字列は伏せていますが、公開前に目視確認してください。</p>';
 for(const g of shown){const cat=(CATS012.find(c=>c[1]&&c[1].test(g.q))||CATS012[5])[0];
  const answer=g.a||'【回答を記入】';
  html+='<details>\n<summary>'+escH(g.q)+'</summary>\n<p>'+escH(answer)+'</p>\n</details>\n';
  t+='<div style="border:1px solid #999;padding:12px;margin:0 0 12px">'
   +'<p><strong>Q. '+escH(g.q)+'</strong>（'+g.items.length+'件・'+cat+'）</p>'
   +'<p>A. '+escH(answer)+'</p>'
   +(g.items.length>1?'<details><summary>他の言い回し</summary><ul>'
     +g.items.slice(1).map(i=>'<li>'+escH(i.q)+'</li>').join('')+'</ul></details>':'')
   +'</div>';}
 html+='</section>';
 window._html012=html;
 t+='<p><label for="out">FAQのHTML下書き</label><br><textarea id="out" rows="10" style="width:100%;box-sizing:border-box">'
  +escH(html)+'</textarea></p>'
  +'<p><button type="button" onclick="copyText(window._html012,\'msg\')">HTMLをコピー</button> '
  +'<button type="button" onclick="dlText(window._html012,\'faq.html\',\'text/html;charset=utf-8\')">HTMLを保存</button> '
  +'<span id="msg"></span></p>';
 $('r').innerHTML=t;}
"""
        return tool_site(ctx, site, "問い合わせ履歴からFAQの下書きを作る",
                         "似た問い合わせをまとめて件数順のFAQ下書きを生成",
                         "メールや問い合わせフォームの履歴を貼ると、似た問い合わせをまとめ、件数の多い順に並べた「よくある質問」ページの下書きを作ります。回答欄には過去の返信があれば入れ、なければ「回答を記入」とします。",
                         form,
                         "初期表示の見本では、駐車場・支払い・予約の質問がそれぞれ2件ずつにまとまります。自店の問い合わせ履歴を貼ると、FAQに載せるべき質問の優先順位が見えます。",
                         ["回答文を新しく書くこと、事実の正誤の確認、個人情報の完全な除去はできません。公開前に内容を目視確認してください。",
                          "まとめ方は、文字の2文字ずつの重なりによる自前の計算です。意味は同じでも言葉が大きく違う質問は、まとまらない場合があります。",
                          "問い合わせ履歴には個人情報が混じる場合があります。このページは端末内だけで処理し、送信しません。"],
                         js)
    add("faq-maker", "FAQページ作成", "問い合わせ履歴をまとめてFAQ下書きを生成",
        "自前の類似判定・マスク規則", "回答の新規作成と個人情報の完全除去は行いません。", build_012)

    # 013 pricing-table-builder ----------------------------------------------
    def build_013(site):
        form = sel("tax", "入力する料金の税区分", [("excl", "税抜で入力"), ("incl", "税込で入力")], "excl")
        form += sel("rate", "消費税率", [("10", "10%"), ("8", "8%（軽減税率）")], "10")
        plans = [("ライト", "980", "基本機能\nメールサポート", False),
                 ("スタンダード", "1980", "基本機能\n優先サポート\nレポート機能", True),
                 ("プレミアム", "3980", "全機能\n専任サポート\nレポート機能", False)]
        for i, (nm, price, feats, rec) in enumerate(plans, 1):
            form += inp(f"name{i}", f"プラン{i}の名前（空欄なら使わない）", nm)
            form += inp(f"price{i}", f"プラン{i}の月額料金（円）", price, typ="number")
            form += inp(f"year{i}", f"プラン{i}の年額料金（円・任意）", "", typ="number")
            form += area(f"feat{i}", f"プラン{i}の機能（1行に1つ。使えない機能は先頭に×）", feats, 4)
            form += chk(f"rec{i}", f"プラン{i}をおすすめとして強調する", rec)
        form += btn("run013", "料金表を作る")
        js = r"""
function run013(){const rate=parseInt($('rate').value),mode=$('tax').value;
 const plans=[];
 for(let i=1;i<=3;i++){const name=$('name'+i).value.trim();if(!name)continue;
  const price=parseFloat($('price'+i).value)||0,year=parseFloat($('year'+i).value)||0;
  const incl=mode==='excl'?Math.floor(price*(1+rate/100)):price;
  const excl=mode==='excl'?price:Math.floor(price/(1+rate/100));
  const feats=$('feat'+i).value.split(/\r?\n/).map(s=>s.trim()).filter(Boolean)
   .map(s=>({text:s.replace(/^[○×x]\s*/,''),ok:!s.startsWith('×')&&!s.startsWith('x')}));
  plans.push({name,price,incl,excl,year,feats,rec:$('rec'+i).checked});}
 if(plans.length<2){$('r').innerHTML='<p>プランを2つ以上入力してください。</p>';return;}
 const allFeats=[...new Set(plans.flatMap(p=>p.feats.map(f=>f.text)))];
 const yen=n=>n.toLocaleString()+'円';
 let t='<div class="twrap"><table><tr><th>項目</th>'
  +plans.map(p=>'<th'+(p.rec?' style="background:#e6f4ea"':'')+'>'+escH(p.name)
   +(p.rec?'（おすすめ）':'')+'</th>').join('')+'</tr>'
  +'<tr><td>月額（税込）</td>'+plans.map(p=>'<td>'+yen(p.incl)+'</td>').join('')+'</tr>'
  +'<tr><td>月額（税抜）</td>'+plans.map(p=>'<td>'+yen(p.excl)+'</td>').join('')+'</tr>';
 if(plans.some(p=>p.year)){t+='<tr><td>年額（入力値）</td>'
   +plans.map(p=>'<td>'+(p.year?yen(p.year)+'（月あたり約'+yen(Math.round(p.year/12))+'）':'—')+'</td>').join('')+'</tr>'
   +'<tr><td>年払いの割引率</td>'+plans.map(p=>{if(!p.year||!p.price)return '<td>—</td>';
     const base=p.price*12;return '<td>'+((1-p.year/base)*100).toFixed(1)+'%</td>';}).join('')+'</tr>';}
 for(const f of allFeats){t+='<tr><td>'+escH(f)+'</td>'+plans.map(p=>{
   const found=p.feats.find(x=>x.text===f);return '<td>'+(found?(found.ok?'○':'×'):'—')+'</td>';}).join('')+'</tr>';}
 t+='</table></div>';
 let html='<table style="border-collapse:collapse;width:100%">\n<tr><th style="border:1px solid #bbb;padding:8px">項目</th>'
  +plans.map(p=>'<th style="border:1px solid #bbb;padding:8px'+(p.rec?';background:#e6f4ea':'')+'">'
   +escH(p.name)+(p.rec?'（おすすめ）':'')+'</th>').join('')+'</tr>\n'
  +'<tr><td style="border:1px solid #bbb;padding:8px">月額（税込）</td>'
  +plans.map(p=>'<td style="border:1px solid #bbb;padding:8px">'+yen(p.incl)+'</td>').join('')+'</tr>\n';
 for(const f of allFeats){html+='<tr><td style="border:1px solid #bbb;padding:8px">'+escH(f)+'</td>'
   +plans.map(p=>{const found=p.feats.find(x=>x.text===f);
     return '<td style="border:1px solid #bbb;padding:8px">'+(found?(found.ok?'○':'×'):'—')+'</td>';}).join('')+'</tr>\n';}
 html+='</table>';
 const md='| 項目 | '+plans.map(p=>p.name).join(' | ')+' |\n|---|'+plans.map(()=>'---').join('|')+'|\n'
  +'| 月額（税込） | '+plans.map(p=>yen(p.incl)).join(' | ')+' |\n'
  +allFeats.map(f=>'| '+f+' | '+plans.map(p=>{const found=p.feats.find(x=>x.text===f);
    return found?(found.ok?'○':'×'):'—';}).join(' | ')+' |').join('\n');
 const csv='項目,'+plans.map(p=>p.name).join(',')+'\n月額（税込）,'+plans.map(p=>p.incl).join(',')
  +'\n月額（税抜）,'+plans.map(p=>p.excl).join(',');
 window._html013=html;window._md013=md;window._csv013=csv;
 t+='<p><label for="out">HTML（インラインCSS付き）</label><br>'
  +'<textarea id="out" rows="10" style="width:100%;box-sizing:border-box">'+escH(html)+'</textarea></p>'
  +'<p><button type="button" onclick="copyText(window._html013,\'msg\')">HTMLをコピー</button> '
  +'<button type="button" onclick="copyText(window._md013,\'msg\')">Markdownをコピー</button> '
  +'<button type="button" onclick="dlText(window._csv013,\'pricing.csv\',\'text/csv;charset=utf-8\')">CSVを保存</button> '
  +'<span id="msg"></span></p>';
 $('r').innerHTML=t;}
"""
        return tool_site(ctx, site, "料金表を作ってHTMLで取り出す",
                         "プラン料金の税込計算と比較表のHTML・Markdown・CSV生成",
                         "プランの名前・料金・機能の有無を入力すると、税込・税抜の換算と年払いの月あたり換算・割引率を計算し、比較用の料金表をHTML・Markdown・CSVで取り出せます。",
                         form,
                         "初期表示（税抜980円・1980円・3980円、税率10%）では税込1,078円・2,178円・4,378円の表ができます。年額を入れると月あたり換算と割引率も表示されます。",
                         ["円未満は切り捨てて計算します。料金・条件の正しさの確認や、表示の法令適合の保証は行いません。",
                          "生成HTMLは素のHTML＋インラインCSSです。各サイトのCMS固有の見た目への自動適合や決済連携はありません。",
                          "誇大になりうる表現を使う場合は、根拠や条件の表示をご自身で確認してください。"],
                         js)
    add("pricing-table-builder", "料金表ビルダー", "税込計算付き料金表をHTML等で生成",
        "自前の税計算ロジック", "料金の正しさや法令適合は保証しません。", build_013)

    # 014 page-speed-check ---------------------------------------------------
    def build_014(site):
        form = (inp("url", "診断したいページのURL", "https://example.com", typ="url")
                + sel("strategy", "端末", [("mobile", "スマホ"), ("desktop", "パソコン")], "mobile")
                + btn("open014", "PageSpeed Insightsで計測する（別タブ）")
                + area("json", "PageSpeed Insightsの結果JSONを貼り付け（任意）", "", 6)
                + inp("weight", "ページの総容量（KB、分かる場合）", "2500", typ="number")
                + inp("requests", "リクエスト数（分かる場合）", "60", typ="number")
                + inp("jskb", "JavaScriptの容量（KB、分かる場合）", "800", typ="number")
                + inp("imgkb", "画像の容量（KB、分かる場合）", "1200", typ="number")
                + btn("run014", "原因の見立てを表示する"))
        js = r"""
function open014(){let u=$('url').value.trim();if(!u){$('r').innerHTML='<p>URLを入力してください。</p>';return;}
 if(!/^https?:\/\//.test(u))u='https://'+u;
 const psi='https://pagespeed.web.dev/analysis?url='+encodeURIComponent(u)
  +'&form_factor='+$('strategy').value;
 window.open(psi,'_blank','noopener');
 $('r').innerHTML='<p>GoogleのPageSpeed Insightsを別タブで開きました。計測はGoogle側で行われます。'
  +'結果の数値を下の欄に入力するか、結果JSONを貼ると、原因の見立てを日常語で表示します。</p>';}
const AUDITS014={'unused-javascript':'使っていないJavaScriptが多い',
 'unused-css-rules':'使っていないCSSが多い','render-blocking-resources':'表示を止める読み込みがある',
 'uses-optimized-images':'画像の圧縮で軽くできる','uses-responsive-images':'画像サイズが表示より大きい',
 'offscreen-images':'画面外の画像を先に読み込んでいる','unminified-javascript':'JavaScriptが圧縮されていない',
 'unminified-css':'CSSが圧縮されていない','server-response-time':'サーバーの応答が遅い',
 'total-byte-weight':'ページ全体が重い','dom-size':'ページの要素数が多い',
 'uses-text-compression':'テキスト圧縮が効いていない','efficient-animated-content':'動画・GIFが重い',
 'largest-contentful-paint-element':'一番大きな表示要素が遅い','font-display':'フォント表示で文字が遅れる'};
function run014(){const causes=[];
 const src=$('json').value.trim();
 if(src){try{const data=JSON.parse(src);
   const audits=(data.lighthouseResult&&data.lighthouseResult.audits)||data.audits||{};
   const score=data.lighthouseResult&&data.lighthouseResult.categories
    &&data.lighthouseResult.categories.performance
    &&data.lighthouseResult.categories.performance.score;
   for(const key of Object.keys(AUDITS014)){const a=audits[key];
    if(a&&typeof a.score==='number'&&a.score<0.9)
     causes.push({label:AUDITS014[key],detail:(a.displayValue||a.title||''),score:a.score});}
   causes.sort((a,b)=>a.score-b.score);
   let t='';
   if(typeof score==='number')t+='<p>パフォーマンススコア: '+Math.round(score*100)+'点（'
    +(score>=0.9?'速い':score>=0.5?'ふつう':'遅い')+'の目安）</p>';
   if(causes.length){t+='<h2>原因の上位</h2><ol>'
     +causes.slice(0,3).map(c=>'<li>'+escH(c.label)+(c.detail?'（'+escH(c.detail)+'）':'')+'</li>').join('')
     +'</ol>';}
   else t+='<p>貼り付けたJSONからは、目立つ原因が読み取れませんでした。</p>';
   $('r').innerHTML=t+'<p>計測はGoogleのサーバーから1回測った結果で、時刻や回線で揺れます。</p>';
   return;
  }catch(e){$('r').innerHTML='<p>JSONを読み取れませんでした。PageSpeed Insightsの結果全体を貼り付けてください。</p>';return;}}
 const weight=parseFloat($('weight').value)||0,req=parseFloat($('requests').value)||0;
 const jskb=parseFloat($('jskb').value)||0,imgkb=parseFloat($('imgkb').value)||0;
 if(weight>1500)causes.push('ページ全体が重い（'+weight+'KB）。画像やスクリプトの削減を検討してください。');
 if(imgkb>600)causes.push('画像が重い（'+imgkb+'KB）。表示サイズに合わせた縮小と圧縮、遅延読み込みが効きます。');
 if(jskb>300)causes.push('JavaScriptが多い（'+jskb+'KB）。使っていないスクリプトの削減や遅延読み込みを検討してください。');
 if(req>50)causes.push('リクエスト数が多い（'+req+'件）。ファイルの統合や不要な外部読み込みの削減を検討してください。');
 if(!causes.length)causes.push('入力値の範囲では、大きな原因は見当たりません。実際の計測はPageSpeed Insightsで確認してください。');
 $('r').innerHTML='<h2>原因の見立て（入力値からの目安）</h2><ol>'
  +causes.slice(0,3).map(c=>'<li>'+escH(c)+'</li>').join('')+'</ol>'
  +'<p>これは入力した容量などからの見立てで、実測ではありません。'
  +'正確な計測は上のボタンからPageSpeed Insightsで行ってください。</p>';}
"""
        return tool_site(ctx, site, "ページ表示速度の原因を見立てる",
                         "PageSpeed Insightsへの案内と結果の日常語への言い換え",
                         "URLを入れるとGoogleのPageSpeed Insights（別タブ）で計測でき、その結果JSONを貼ると、遅い原因の上位を専門語を使わずに表示します。容量などの数値だけでも、原因の見立てを表示できます。このページ自体は計測を行いません。",
                         form,
                         "初期表示の数値（総容量2500KB・画像1200KB・JavaScript800KB）では、ページ全体の重さ、画像、JavaScriptが原因の上位として表示されます。",
                         ["ログイン後のページや公開されていないページは計測できません。サイト全体の診断や、実際の利用者の体感の保証も行いません。",
                          "計測はGoogleのサーバーから1回測った結果で、時刻・回線で揺れます。",
                          "原因の言い換えは固定の対応表によるものです。同じ入力では同じ説明が出ます。"],
                         js)
    add("page-speed-check", "ページ表示速度の診断", "PSIへの案内と原因の言い換え・見立て",
        "Google PageSpeed Insightsへのリンク、自前の対応表",
        "このページ自体は計測を行いません。", build_014)

    # 015 kigen-kire-check ---------------------------------------------------
    sample015 = ("春のキャンペーン実施中！2025年3月31日まで\n"
                 "期間限定セール（今だけ）\n"
                 "2024年版カタログはこちら\n"
                 "申込期限: 11月30日\n"
                 "© 2023 Example Inc.\n"
                 "通常価格で販売中です")
    def build_015(site):
        form = (inp("base", "基準日", "2026-12-22", typ="date")
                + area("src", "調べたいテキスト・HTMLを貼り付け", sample015, 10)
                + fileinp("f", "またはファイルを選ぶ（HTML・テキスト、複数可）",
                          accept=".html,.htm,.xhtml,.php,.txt,.md,.xml", multiple=True)
                + btn("run015", "古い表現を探す"))
        js = r"""
function scan015(name,text,base,out){
 const lines=text.split(/\r?\n/);
 const toHalf=s=>s.replace(/[０-９]/g,c=>String.fromCharCode(c.charCodeAt(0)-0xFEE0));
 lines.forEach((line,idx)=>{
  const ln=toHalf(line);const push=(sev,kind,reason)=>out.push({sev,file:name,line:idx+1,
   excerpt:line.trim().slice(0,60),kind,reason});
  let m;
  const dateRe=/(20\d{2})[年\/-](\d{1,2})[月\/-](\d{1,2})日?/g;
  while((m=dateRe.exec(ln))){const d=new Date(+m[1],+m[2]-1,+m[3]);
   if(d<base&&/まで|期限|終了|締切|申込|キャンペーン|セール|限定/.test(ln))
    push('高','期限切れの日付',m[0]+' は基準日より前です');}
  const yearRe=/(20\d{2})年版/g;
  while((m=yearRe.exec(ln))){if(+m[1]<base.getFullYear())
   push('中','古い年版表記',m[0]+' は基準日の年より前です');}
  if(/期間限定|今だけ|本日限り|数量限定/.test(ln))
   push('中','期限をうたう表現','期間の根拠と終了後の表示を確認してください');
  if(!/20\d{2}年/.test(ln)){const mdRe=/(\d{1,2})月(\d{1,2})日(まで|締切|期限)|(?:期限|締切)[^0-9]{0,4}(\d{1,2})月(\d{1,2})日/g;
  while((m=mdRe.exec(ln))){const mo=+(m[1]||m[4]),da=+(m[2]||m[5]);
   const d=new Date(base.getFullYear(),mo-1,da);
   if(d<base)push('中','年なしの期限',m[0]+' は今年の同じ日付が基準日より前です');}}
  if(/近日公開|Coming Soon|準備中/i.test(ln))
   push('低','相対的な表現','公開済みでないか確認してください');
  const copyRe=/(?:©|Copyright|\(c\))\s*(20\d{2})/i.exec(ln);
  if(copyRe&&+copyRe[1]<base.getFullYear())
   push('低','コピーライトの年',copyRe[1]+'年の表記です。更新要否を確認してください');
 });}
async function run015(){const baseVal=$('base').value;
 const base=baseVal?new Date(baseVal+'T00:00:00'):new Date();
 const out=[];
 if($('src').value.trim())scan015('貼り付けテキスト',$('src').value,base,out);
 const files=[...$('f').files].slice(0,100);
 for(const f of files){if(f.size>5*1024*1024)continue;
  scan015(f.name,await f.text(),base,out);}
 if(!out.length){$('r').innerHTML='<p>指摘は見つかりませんでした。テキストやファイルを確認してください。</p>';return;}
 const order={'高':0,'中':1,'低':2};
 out.sort((a,b)=>order[a.sev]-order[b.sev]||a.file.localeCompare(b.file)||a.line-b.line);
 const counts={};for(const o of out)counts[o.sev]=(counts[o.sev]||0)+1;
 let t='<p>指摘 '+out.length+'件（高 '+(counts['高']||0)+'件・中 '+(counts['中']||0)
  +'件・低 '+(counts['低']||0)+'件）です。</p>'
  +'<div class="twrap"><table><tr><th>重大度</th><th>ファイル</th><th>行</th><th>抜粋</th><th>種別</th><th>理由</th></tr>';
 for(const o of out)t+='<tr><td>'+o.sev+'</td><td>'+escH(o.file)+'</td><td>'+o.line+'</td><td>'
  +escH(o.excerpt)+'</td><td>'+escH(o.kind)+'</td><td>'+escH(o.reason)+'</td></tr>';
 t+='</table></div>';
 window._csv015='重大度,ファイル,行,抜粋,種別,理由\n'+out.map(o=>[o.sev,o.file,o.line,
  '"'+o.excerpt.replace(/"/g,'""')+'"',o.kind,'"'+o.reason.replace(/"/g,'""')+'"'].join(',')).join('\n');
 t+='<p><button type="button" onclick="dlText(window._csv015,\'kigen-check.csv\',\'text/csv;charset=utf-8\')">CSVを保存</button> '
  +'<button type="button" onclick="copyText(window._csv015,\'msg\')">一覧をコピー</button> <span id="msg"></span></p>';
 $('r').innerHTML=t;}
"""
        return tool_site(ctx, site, "期限切れ・古い表現を洗い出す",
                         "テキストやHTMLから期限切れ表現を行番号付きで一覧化",
                         "サイト内に残った「期間限定」「今だけ」「○月○日まで」「2024年版」など、期限が切れた・古くなった可能性のある表現を、ファイル名と行番号つきで一覧にします。URLを入れて自動巡回はしません。自分のサイトのHTMLやテキストを貼るか、ファイルを選んでください。",
                         form,
                         "基準日2026-12-22で初期表示の見本を実行すると、2025年3月31日までのキャンペーン（高）、期間限定・2024年版・11月30日締切（中）、2023年のコピーライト（低）が見つかります。",
                         ["重大度は、高=日付つきで期限が過ぎている、中=古い年・期限語・年なしの期限、低=相対表現・コピーライト、という自前の分け方です。",
                          "表現が実際に誤りかどうかは判定しません。終了した企画の記録として残す場合などは、文脈をご自身で確認してください。",
                          "ファイルは端末内で読み取り、送信しません。1ファイル5MBまで、100ファイルまで読みます。"],
                         js)
    add("kigen-kire-check", "古い表現チェッカー", "期限切れ・古い表現を行番号付きで一覧化",
        "自前の判定規則（ページ内に表示）", "URL自動巡回は行いません。", build_015)

    # 016 banner-resize ------------------------------------------------------
    sizes016 = [("300x250", "300×250 レクタングル"), ("336x280", "336×280"),
                ("728x90", "728×90 横長"), ("320x50", "320×50 スマホ横長"),
                ("160x600", "160×600 縦長"), ("1200x628", "1200×628 SNS広告"),
                ("1080x1080", "1080×1080 正方形"), ("1080x1350", "1080×1350 縦型"),
                ("1920x1080", "1920×1080 横型動画"), ("1200x630", "1200×630 OGP")]
    def build_016(site):
        form = fileinp("f", "バナー画像1枚（20MBまで）")
        for i, (v, t) in enumerate(sizes016):
            form += chk(f"size{i}", t, i < 4)
        form += (inp("custom", "自由サイズ（例: 468x60、カンマ区切りで追加）", "")
                 + sel("mode", "変換方法", [("cover", "切り抜き（注目点を中心に）"),
                                            ("contain", "全体を収める（余白を背景色で埋める）")], "cover")
                 + inp("focusX", "注目点の横位置（%）", "50", typ="number")
                 + inp("focusY", "注目点の縦位置（%）", "50", typ="number")
                 + '<p><label for="bg">余白の背景色</label> <input id="bg" type="color" value="#ffffff"></p>'
                 + sel("format", "出力形式", [("image/jpeg", "JPEG"), ("image/png", "PNG"),
                                              ("image/webp", "WebP")], "image/jpeg")
                 + inp("quality", "画質（0.5〜1）", "0.9", typ="number", extra='step="0.05" min="0.5" max="1"')
                 + btn("run016", "一括変換する"))
        sizes_js = ",".join("'%s'" % v for v, _ in sizes016)
        js = r"""
const SIZES016=[__SIZES__];
async function run016(){const f=$('f').files[0];if(!f){$('r').innerHTML='<p>画像を選んでください。</p>';return;}
 if(f.size>20*1024*1024){$('r').innerHTML='<p>20MBを超えています。</p>';return;}
 const wanted=[];
 SIZES016.forEach((s,i)=>{if($('size'+i).checked)wanted.push(s);});
 for(const s of $('custom').value.split(',')){const m=s.trim().match(/^(\d+)x(\d+)$/);
  if(m)wanted.push(m[1]+'x'+m[2]);}
 if(!wanted.length){$('r').innerHTML='<p>出力サイズを1つ以上選んでください。</p>';return;}
 try{const im=await loadImgFile(f);const mode=$('mode').value;
 const fx=Math.min(100,Math.max(0,parseFloat($('focusX').value)||50))/100;
 const fy=Math.min(100,Math.max(0,parseFloat($('focusY').value)||50))/100;
 const format=$('format').value,quality=Math.min(1,Math.max(0.5,parseFloat($('quality').value)||0.9));
 const ext=format==='image/png'?'png':format==='image/webp'?'webp':'jpg';
 const files=[];let t='<p>'+wanted.length+'サイズを作成しました。</p><div style="display:flex;flex-wrap:wrap;gap:16px">';
 for(const s of wanted.slice(0,30)){const wh=s.split('x').map(Number),tw=wh[0],th=wh[1];
  const c=cv(tw,th),x=c.getContext('2d');
  x.fillStyle=$('bg').value;x.fillRect(0,0,tw,th);
  if(mode==='cover'){const scale=Math.max(tw/im.naturalWidth,th/im.naturalHeight);
   const sw=tw/scale,sh=th/scale;
   let sx=im.naturalWidth*fx-sw/2,sy=im.naturalHeight*fy-sh/2;
   sx=Math.min(Math.max(0,sx),im.naturalWidth-sw);sy=Math.min(Math.max(0,sy),im.naturalHeight-sh);
   x.drawImage(im,sx,sy,sw,sh,0,0,tw,th);}
  else{const scale=Math.min(tw/im.naturalWidth,th/im.naturalHeight);
   const dw=im.naturalWidth*scale,dh=im.naturalHeight*scale;
   x.drawImage(im,(tw-dw)/2,(th-dh)/2,dw,dh);}
  const blob=await canvasBlob(c,format,quality);
  const name='banner-'+s+'.'+ext;files.push({name,blob});
  t+='<figure style="margin:0"><img alt="'+s+'のプレビュー" style="max-width:220px;max-height:220px;border:1px solid #999" src="'
   +URL.createObjectURL(blob)+'"><figcaption>'+s+'（'+Math.round(blob.size/1024)+'KB）<br>'
   +'<a href="'+URL.createObjectURL(blob)+'" download="'+name+'">保存</a></figcaption></figure>';}
 t+='</div><p><button type="button" onclick="zipDl(window._files016,\'banners.zip\')">ZIPで一括保存</button></p>';
 window._files016=files;$('r').innerHTML=t;
 }catch(e){$('r').innerHTML='<p>'+escH(e.message)+'</p>';}}
""".replace("__SIZES__", sizes_js)
        return tool_site(ctx, site, "バナーを複数サイズに一括変換",
                         "1枚の画像から媒体ごとのサイズをまとめて作成",
                         "手元の1枚のバナーから、媒体ごとの指定サイズ（300×250、728×90など）をまとめて作り、個別保存やZIP一括保存ができます。切り抜き位置は注目点（%）で調整できます。",
                         form,
                         "横長のキービジュアルを選び、300×250と728×90などにチェックして変換すると、注目点を中心に切り抜いた各サイズがプレビュー表示されます。被写体が右寄りなら注目点の横位置を70%などにしてください。",
                         ["文字や被写体の自動認識、画像の描き足し、アニメーションGIFの変換はできません。切り抜きで文字が切れる場合は注目点を調整するか「全体を収める」を選んでください。",
                          "媒体ごとの推奨サイズや容量上限は変わる場合があります。入稿先の最新の仕様を確認してください。",
                          "画像は端末内で処理し、送信しません。"],
                         js)
    add("banner-resize", "バナーサイズ一括変換", "1枚から複数サイズのバナーを一括作成",
        "自前のCanvas処理、サイズ表はページ内に表示", "被写体の自動認識は行いません。", build_016)

    # 017 remove-background --------------------------------------------------
    def build_017(site):
        form = (fileinp("f", "商品写真など1枚（20MBまで）")
                + sel("pick", "消す色の決め方", [("corner", "四隅の平均色を背景とみなす"),
                                                 ("manual", "色を指定する")], "corner")
                + '<p><label for="keycolor">指定する背景色</label> <input id="keycolor" type="color" value="#ffffff"></p>'
                + inp("tol", "許容範囲（0〜200、大きいほど広く消える）", "60", typ="number")
                + inp("feather", "境界のやわらかさ（0〜100）", "30", typ="number")
                + sel("bgmode", "出力の背景", [("transparent", "透明"), ("white", "白"), ("color", "色を選ぶ")], "transparent")
                + '<p><label for="bgcolor">出力の背景色</label> <input id="bgcolor" type="color" value="#ffffff"></p>'
                + btn("run017", "背景を消す"))
        js = r"""
async function run017(){const f=$('f').files[0];if(!f){$('r').innerHTML='<p>画像を選んでください。</p>';return;}
 if(f.size>20*1024*1024){$('r').innerHTML='<p>20MBを超えています。</p>';return;}
 try{const im=await loadImgFile(f);
 const scale=Math.min(1,2048/Math.max(im.naturalWidth,im.naturalHeight));
 const w=Math.round(im.naturalWidth*scale),h=Math.round(im.naturalHeight*scale);
 const c=cv(w,h),x=c.getContext('2d');x.drawImage(im,0,0,w,h);
 const img=x.getImageData(0,0,w,h),d=img.data;
 let kr,kg,kb;
 if($('pick').value==='manual'){const hex=$('keycolor').value;
  kr=parseInt(hex.slice(1,3),16);kg=parseInt(hex.slice(3,5),16);kb=parseInt(hex.slice(5,7),16);}
 else{const pts=[[2,2],[w-3,2],[2,h-3],[w-3,h-3]];let sr=0,sg=0,sb=0;
  for(const p of pts){const i=(p[1]*w+p[0])*4;sr+=d[i];sg+=d[i+1];sb+=d[i+2];}
  kr=sr/4;kg=sg/4;kb=sb/4;}
 const tol=parseFloat($('tol').value)||60,feather=Math.max(1,parseFloat($('feather').value)||30);
 for(let i=0;i<d.length;i+=4){const dist=Math.sqrt((d[i]-kr)**2+(d[i+1]-kg)**2+(d[i+2]-kb)**2);
  if(dist<=tol)d[i+3]=0;
  else if(dist<tol+feather)d[i+3]=Math.round(255*(dist-tol)/feather);}
 const out=cv(w,h),ox=out.getContext('2d');
 const bgmode=$('bgmode').value;
 if(bgmode!=='transparent'){ox.fillStyle=bgmode==='white'?'#ffffff':$('bgcolor').value;
  ox.fillRect(0,0,w,h);}
 const tmp=cv(w,h);tmp.getContext('2d').putImageData(img,0,0);
 ox.drawImage(tmp,0,0);
 const png=await canvasBlob(out,'image/png');
 const jpg=await canvasBlob(out,'image/jpeg',0.92);
 window._png017=png;window._jpg017=jpg;
 $('r').innerHTML='<p>背景色 '+rgbHex(kr,kg,kb)+' に近い部分を消しました（'+w+'×'+h+'px）。'
  +'商品自体に背景と近い色があると、その部分も消える場合があります。許容範囲を下げて調整してください。</p>'
  +'<p style="background:repeating-conic-gradient(#dddddd 0% 25%,#ffffff 0% 50%) 0 0/24px 24px;display:inline-block">'
  +'<img alt="背景を消した結果" style="max-width:100%" src="'+URL.createObjectURL(png)+'"></p>'
  +'<p><button type="button" onclick="dlBlob(window._png017,\'removed-background.png\')">PNGで保存</button> '
  +'<button type="button" onclick="dlBlob(window._jpg017,\'removed-background.jpg\')">JPEGで保存</button></p>';
 }catch(e){$('r').innerHTML='<p>'+escH(e.message)+'</p>';}}
"""
        return tool_site(ctx, site, "色指定で背景を消して透明PNGにする",
                         "背景色に近い部分を透過する簡易背景削除ツール",
                         "商品写真の背景色（四隅の平均、または指定色）に近い部分を消して、透明PNGまたは白・指定色背景の画像にします。AIによる被写体認識ではなく、色の近さで消す簡易方式です。",
                         form,
                         "白い壁の前で撮った商品写真では、四隅の平均色を背景とみなす設定のまま実行すると、背景が透過されます。白い商品まで消える場合は許容範囲を下げてください。",
                         ["髪の毛、半透明の物、背景と同系色の被写体、複雑な背景ではきれいに消えません。その場合は撮影背景を単色にするか、専用ソフトをご検討ください。",
                          "処理後サイズは長辺最大2048pxです。写真は端末内で処理し、送信しません。"],
                         js)
    add("remove-background", "背景削除", "背景色に近い部分を透過する簡易方式",
        "自前のCanvas処理", "AI認識ではなく色指定方式です。", build_017)

    # 018 image-compress -----------------------------------------------------
    def build_018(site):
        form = (fileinp("f", "画像（JPEG・PNG・WebP、最大20枚）", multiple=True)
                + sel("preset", "用途プリセット", [("blog", "ブログ（長辺1600px・画質0.82）"),
                                                  ("sns", "SNS（長辺2048px・画質0.85）"),
                                                  ("mail", "メール添付（長辺1200px・画質0.75）"),
                                                  ("custom", "自分で設定")], "blog")
                + inp("maxside", "長辺の上限px（自分で設定の場合）", "1600", typ="number")
                + inp("quality", "画質（0.5〜0.95、自分で設定の場合）", "0.82", typ="number",
                      extra='step="0.01" min="0.5" max="0.95"')
                + sel("format", "出力形式", [("image/jpeg", "JPEG"), ("image/webp", "WebP"),
                                              ("image/png", "PNG")], "image/jpeg")
                + btn("run018", "圧縮する"))
        js = r"""
async function run018(){const files=[...$('f').files].slice(0,20);
 if(!files.length){$('r').innerHTML='<p>画像を選んでください。</p>';return;}
 const presets={blog:[1600,0.82],sns:[2048,0.85],mail:[1200,0.75]};
 let maxSide,quality;
 if($('preset').value==='custom'){maxSide=parseInt($('maxside').value)||1600;
  quality=Math.min(0.95,Math.max(0.5,parseFloat($('quality').value)||0.82));}
 else{[maxSide,quality]=presets[$('preset').value];}
 const format=$('format').value;
 const ext=format==='image/png'?'png':format==='image/webp'?'webp':'jpg';
 const out=[];let t='<div class="twrap"><table><tr><th>ファイル</th><th>元</th><th>圧縮後</th><th>削減率</th><th>大きさ</th><th>保存</th></tr>';
 try{for(const f of files){if(f.size>20*1024*1024){t+='<tr><td>'+escH(f.name)+'</td><td colspan="5">20MBを超えるため対象外</td></tr>';continue;}
  const im=await loadImgFile(f);
  const scale=Math.min(1,maxSide/Math.max(im.naturalWidth,im.naturalHeight));
  const w=Math.round(im.naturalWidth*scale),h=Math.round(im.naturalHeight*scale);
  const c=cv(w,h),x=c.getContext('2d');
  if(format==='image/jpeg'){x.fillStyle='#ffffff';x.fillRect(0,0,w,h);}
  x.drawImage(im,0,0,w,h);
  let blob=await canvasBlob(c,format,quality);
  let note='';
  if(blob.size>=f.size&&scale===1){blob=f;note='（元より重くなるため元を返します）';}
  const name=f.name.replace(/\.[^.]+$/,'')+'_compressed.'+ext;
  out.push({name,blob});
  const rate=f.size?Math.max(0,(1-blob.size/f.size)*100):0;
  t+='<tr><td>'+escH(f.name)+'</td><td>'+Math.round(f.size/1024)+'KB</td><td>'
   +Math.round(blob.size/1024)+'KB'+note+'</td><td>'+rate.toFixed(1)+'%</td><td>'+w+'×'+h+'</td>'
   +'<td><a href="'+URL.createObjectURL(blob)+'" download="'+escH(name)+'">保存</a></td></tr>';}
 t+='</table></div>';
 if(out.length>1)t+='<p><button type="button" onclick="zipDl(window._files018,\'compressed.zip\')">ZIPで一括保存</button></p>';
 window._files018=out;$('r').innerHTML=t;
 }catch(e){$('r').innerHTML='<p>'+escH(e.message)+'</p>';}}
"""
        return tool_site(ctx, site, "画像を圧縮して軽くする",
                         "用途プリセットで画像を縮小・再圧縮するツール",
                         "画像を選ぶと、用途プリセット（ブログ・SNS・メール添付）に合わせて長辺を縮小し、再圧縮して返します。元より重くなる場合は元を返します。",
                         form,
                         "ブログ用に長辺4000px・3MBの写真を圧縮すると、長辺1600px・画質0.82で再圧縮され、削減率と保存リンクが表示されます。",
                         ["HEICとGIFは対象外です。動きのあるPNG・WebPは最初の1コマだけ処理します。",
                          "JPEG出力では透明部分が白になります。位置情報などのEXIFは出力に引き継がれません。",
                          "画像は端末内で処理し、送信しません。1枚20MBまで、最大20枚です。"],
                         js)
    add("image-compress", "画像圧縮", "プリセットで縮小・再圧縮し削減率を表示",
        "自前のCanvas処理", "HEIC・GIFは対象外です。", build_018)

    # 019 image-to-text ------------------------------------------------------
    def build_019(site):
        form = (fileinp("f", "文字が写った画像1枚（20MBまで）")
                + sel("mode", "前処理の方法", [("gray", "グレースケール＋拡大"),
                                              ("binary", "白黒化（しきい値）"),
                                              ("invert", "白抜き文字を反転して白黒化")], "binary")
                + inp("th", "白黒化のしきい値（0〜255）", "180", typ="number")
                + btn("run019", "読み取りやすい画像に整える")
                + area("text", "文字起こし結果を貼る・入力する欄（整形できます）", "", 8)
                + chk("joinlines", "行の途中の改行をつなげる")
                + btn("clean019", "テキストを整形する"))
        js = r"""
async function run019(){const f=$('f').files[0];if(!f){$('r').innerHTML='<p>画像を選んでください。</p>';return;}
 if(f.size>20*1024*1024){$('r').innerHTML='<p>20MBを超えています。</p>';return;}
 try{const im=await loadImgFile(f);
 const scale=Math.min(2,2400/im.naturalWidth);
 const w=Math.round(im.naturalWidth*scale),h=Math.round(im.naturalHeight*scale);
 const c=cv(w,h),x=c.getContext('2d');x.fillStyle='#ffffff';x.fillRect(0,0,w,h);
 x.drawImage(im,0,0,w,h);
 const img=x.getImageData(0,0,w,h),d=img.data;
 const mode=$('mode').value,th=parseInt($('th').value)||180;
 for(let i=0;i<d.length;i+=4){let g=0.299*d[i]+0.587*d[i+1]+0.114*d[i+2];
  if(mode==='invert')g=255-g;
  if(mode!=='gray')g=g<th?0:255;
  d[i]=d[i+1]=d[i+2]=g;d[i+3]=255;}
 x.putImageData(img,0,0);
 const blob=await canvasBlob(c,'image/png');window._blob019=blob;
 $('r').innerHTML='<p>前処理した画像（'+w+'×'+h+'px）です。保存して、お使いの文字認識アプリやサービスで読み取ってください。'
  +'結果を下の欄に貼ると、余計な空白の除去などの整形ができます。</p>'
  +'<p><img alt="前処理した画像" style="max-width:100%;border:1px solid #999" src="'+URL.createObjectURL(blob)+'"></p>'
  +'<p><button type="button" onclick="dlBlob(window._blob019,\'ocr-ready.png\')">前処理画像を保存</button></p>';
 }catch(e){$('r').innerHTML='<p>'+escH(e.message)+'</p>';}}
function clean019(){let t=$('text').value;
 if(!t.trim()){$('r').innerHTML='<p>整形するテキストを入力してください。</p>';return;}
 t=t.replace(/[ \t]+/g,' ')
    .replace(/([ぁ-んァ-ヶ一-龠々ー]) ([ぁ-んァ-ヶ一-龠々ー])/g,'$1$2')
    .replace(/ +([。、！？])/g,'$1').replace(/\n{3,}/g,'\n\n').trim();
 if($('joinlines').checked)t=t.split(/\n\s*\n/).map(p=>p.replace(/\n/g,'')).join('\n\n');
 $('text').value=t;window._text019=t;
 $('r').innerHTML='<p>整形しました（'+[...t].length+'字）。</p>'
  +'<p><button type="button" onclick="copyText(window._text019,\'msg\')">コピー</button> '
  +'<button type="button" onclick="dlText(window._text019,\'ocr-result.txt\')">TXTで保存</button> '
  +'<span id="msg"></span></p>';}
"""
        return tool_site(ctx, site, "画像を文字起こししやすく整える",
                         "OCR向け前処理と、結果テキストの整形ツール",
                         "このページでは文字認識（OCR）そのものは行いません。代わりに、バナーやLP画像を拡大・白黒化・反転して、文字認識アプリで読み取りやすい画像に整えます。読み取った結果を貼れば、日本語OCRで入りやすい余計な空白の除去などの整形ができます。",
                         form,
                         "白抜き文字のバナーでは「白抜き文字を反転して白黒化」を選ぶと、黒文字・白背景の画像になります。保存して文字認識にかけ、結果を下の欄で整形してください。",
                         ["手書き文字の認識、レイアウトの再現、文字の意味の説明、PDF・動画の処理はできません。",
                          "しきい値が合わないと文字が潰れたり薄くなったりします。結果を見ながら調整してください。",
                          "画像は端末内で処理し、送信しません。"],
                         js)
    add("image-to-text", "画像から文字起こし", "OCR向け前処理と結果テキスト整形",
        "自前のCanvas処理", "文字認識そのものは行いません。", build_019)

    # 020 line-richmenu-maker ------------------------------------------------
    def build_020(site):
        form = (sel("size", "サイズ", [("2500x1686", "大 2500×1686"), ("2500x843", "小 2500×843"),
                                       ("1200x810", "軽量大 1200×810"), ("1200x405", "軽量小 1200×405")],
                    "2500x1686")
                + sel("count", "ボタンの数", [(str(i), str(i)) for i in range(1, 7)], "4")
                + sel("palette", "配色", [("green", "緑系"), ("blue", "青系"), ("pink", "ピンク系"),
                                          ("mono", "モノトーン"), ("orange", "橙系"), ("purple", "紫系")], "green")
                + inp("menuName", "メニュー名（JSON用）", "メニュー")
                + inp("chatBar", "メニューバーの文言（14字まで）", "メニュー"))
        defaults020 = ["予約する", "料金を見る", "アクセス", "お問い合わせ", "クーポン", "公式サイト"]
        for i, d in enumerate(defaults020, 1):
            form += inp(f"label{i}", f"ボタン{i}の文言", d)
        form += btn("run020", "リッチメニュー画像を作る")
        js = r"""
const PALETTES020={green:['#06c755','#04a648','#e8f8ee','#222222'],
 blue:['#1a6fd4','#155aab','#e8f1fc','#222222'],pink:['#e85d8a','#d14a76','#fdeef3','#222222'],
 mono:['#333333','#111111','#f2f2f2','#222222'],orange:['#f08c00','#d97a00','#fff4e0','#222222'],
 purple:['#7b5ea7','#684e8f','#f0ebf7','#222222']};
function layout020(count,w,h){const cols=count<=2?count:count<=4?2:3;
 const rows=Math.ceil(count/cols);const cells=[];
 for(let i=0;i<count;i++){const col=i%cols,row=Math.floor(i/cols);
  const inRow=Math.min(cols,count-row*cols);
  cells.push({x:Math.round(w*col/inRow),y:Math.round(h*row/rows),
   w:Math.round(w/inRow),h:Math.round(h/rows)});}
 return cells;}
async function run020(){const wh=$('size').value.split('x').map(Number),W=wh[0],H=wh[1];
 let count=parseInt($('count').value);
 if(H<W/2&&count>4){count=4;}
 const pal=PALETTES020[$('palette').value];
 const labels=[];for(let i=1;i<=6;i++)labels.push($('label'+i).value.trim()||('ボタン'+i));
 const cells=layout020(count,W,H);
 const c=cv(W,H),x=c.getContext('2d');
 cells.forEach((cell,i)=>{x.fillStyle=i%2?pal[1]:pal[0];
  x.fillRect(cell.x,cell.y,cell.w,cell.h);
  x.strokeStyle='#ffffff';x.lineWidth=Math.max(4,W/400);
  x.strokeRect(cell.x,cell.y,cell.w,cell.h);
  let fs=Math.min(cell.h*0.28,cell.w/([...labels[i]].length*0.9));
  x.font='bold '+Math.round(fs)+'px sans-serif';x.textAlign='center';x.textBaseline='middle';
  x.fillStyle='#ffffff';x.fillText(labels[i],cell.x+cell.w/2,cell.y+cell.h/2,cell.w*0.92);});
 let blob=await canvasBlob(c,'image/png');let ext='png';
 if(blob.size>1024*1024){blob=await canvasBlob(c,'image/jpeg',0.85);ext='jpg';}
 const areas=cells.map((cell,i)=>({bounds:{x:cell.x,y:cell.y,width:cell.w,height:cell.h},
  action:{type:'message',label:labels[i],text:labels[i]}}));
 const json=JSON.stringify({size:{width:W,height:H},
  selected:true,name:$('menuName').value.trim()||'メニュー',
  chatBarText:($('chatBar').value.trim()||'メニュー').slice(0,14),areas},null,2);
 window._blob020=blob;window._json020=json;window._ext020=ext;
 $('r').innerHTML='<p>'+W+'×'+H+'px、ボタン'+count+'個、'+Math.round(blob.size/1024)+'KB（'+ext.toUpperCase()+'）で作成しました。'
  +(H<W/2?'小さいサイズではボタンは最大4個です。':'')+'</p>'
  +'<p><img alt="リッチメニューのプレビュー" style="max-width:100%;border:1px solid #999" src="'+URL.createObjectURL(blob)+'"></p>'
  +'<p><button type="button" onclick="dlBlob(window._blob020,\'richmenu.\'+window._ext020)">画像を保存</button> '
  +'<button type="button" onclick="copyText(window._json020,\'msg\')">座標JSONをコピー</button> '
  +'<button type="button" onclick="dlText(window._json020,\'richmenu.json\',\'application/json\')">JSONを保存</button> '
  +'<span id="msg"></span></p>'
  +'<p>JSONのactionはメッセージ送信の雛形です。リンク先などは登録時に合わせて書き換えてください。</p>';}
"""
        return tool_site(ctx, site, "LINEリッチメニュー画像を作る",
                         "ボタン数と文言からリッチメニュー画像と座標JSONを生成",
                         "大きさ・ボタンの数・各ボタンの文言・配色を選ぶだけで、LINE公式アカウントのリッチメニュー画像（PNGまたはJPEG、1MB以下を目安）と、ボタンの押せる範囲の座標JSONを作ります。",
                         form,
                         "大サイズ・ボタン4個・緑系で実行すると、2500×1686pxの画像と、4分割の座標JSONができます。LINE公式アカウントマネージャーへの登録前の下準備に使えます。",
                         ["写真・アイコン・ロゴの取り込み、LINEへの登録そのものは行いません。",
                          "LINE側の画像条件は変わる場合があります。登録時に最新の仕様を確認してください。",
                          "文言が長い場合は自動で文字を小さくします。読みやすさはプレビューで確認してください。"],
                         js)
    add("line-richmenu-maker", "LINEリッチメニュー作成", "リッチメニュー画像と座標JSONを生成",
        "自前のCanvas処理、サイズ表はページ内に表示", "LINEへの登録は行いません。", build_020)

    # 021 favicon-maker ------------------------------------------------------
    def build_021(site):
        form = (fileinp("f", "ロゴ画像（PNG・JPEG・WebP・SVG。空欄なら文字で作る）",
                        accept="image/png,image/jpeg,image/webp,image/svg+xml")
                + inp("letter", "文字（画像が無い場合。1〜2字）", "く")
                + '<p><label for="fg">文字の色</label> <input id="fg" type="color" value="#ffffff"></p>'
                + sel("bgmode", "背景", [("color", "単色"), ("transparent", "透明（文字の場合は単色になります）")], "color")
                + '<p><label for="bg">背景色</label> <input id="bg" type="color" value="#1a7f37"></p>'
                + sel("shape", "形（背景が単色の場合）", [("rounded", "角丸"), ("square", "四角"), ("circle", "円")], "rounded")
                + inp("pad", "余白（%）", "8", typ="number")
                + inp("sitename", "サイト名（manifest用）", "くらしデータラボ")
                + btn("run021", "ファビコン一式を作る"))
        js = r"""
async function drawIcon021(size,im){const c=cv(size,size),x=c.getContext('2d');
 const bgmode=$('bgmode').value,shape=$('shape').value,pad=Math.min(30,Math.max(0,parseFloat($('pad').value)||0))/100;
 if(bgmode==='color'||!im){x.fillStyle=$('bg').value;
  if(shape==='circle'){x.beginPath();x.arc(size/2,size/2,size/2,0,Math.PI*2);x.fill();}
  else if(shape==='rounded'&&x.roundRect){x.beginPath();x.roundRect(0,0,size,size,size*0.22);x.fill();}
  else x.fillRect(0,0,size,size);}
 const inner=size*(1-pad*2);
 if(im){const scale=Math.min(inner/im.naturalWidth,inner/im.naturalHeight);
  const w=im.naturalWidth*scale,h=im.naturalHeight*scale;
  x.drawImage(im,(size-w)/2,(size-h)/2,w,h);}
 else{const letter=($('letter').value.trim()||'あ').slice(0,2);
  x.fillStyle=$('fg').value;x.textAlign='center';x.textBaseline='middle';
  x.font='bold '+Math.round(size*(letter.length>1?0.42:0.58))+'px sans-serif';
  x.fillText(letter,size/2,size/2+size*0.02);}
 return c;}
async function run021(){const f=$('f').files[0];let im=null;
 try{if(f){if(f.size>10*1024*1024){$('r').innerHTML='<p>10MBを超えています。</p>';return;}
  im=await loadImgFile(f);}
 const defs=[['favicon-16x16.png',16],['favicon-32x32.png',32],['favicon-48x48.png',48],
  ['apple-touch-icon.png',180],['icon-192.png',192],['icon-512.png',512]];
 const files=[];let t='<p>作成しました。小さいサイズで潰れていないか確認してください。</p>'
  +'<div style="display:flex;gap:16px;flex-wrap:wrap;align-items:flex-end">';
 const pngBySize={};
 for(const def of defs){const c=await drawIcon021(def[1],im);
  const blob=await canvasBlob(c,'image/png');pngBySize[def[1]]=blob;
  files.push({name:def[0],blob});
  t+='<figure style="margin:0;text-align:center"><img alt="'+def[0]+'" width="'+Math.min(def[1],96)
   +'" src="'+URL.createObjectURL(blob)+'"><figcaption>'+def[0]+'<br>'
   +'<a href="'+URL.createObjectURL(blob)+'" download="'+def[0]+'">保存</a></figcaption></figure>';}
 const icoSizes=[16,32,48];const icoParts=[];
 const header=new DataView(new ArrayBuffer(6+16*icoSizes.length));
 header.setUint16(0,0,true);header.setUint16(2,1,true);header.setUint16(4,icoSizes.length,true);
 let offset=6+16*icoSizes.length;const icoData=[];
 for(let i=0;i<icoSizes.length;i++){const s=icoSizes[i];
  const data=new Uint8Array(await pngBySize[s].arrayBuffer());icoData.push(data);
  const o=6+16*i;header.setUint8(o,s===256?0:s);header.setUint8(o+1,s===256?0:s);
  header.setUint16(o+4,1,true);header.setUint16(o+6,32,true);
  header.setUint32(o+8,data.length,true);header.setUint32(o+12,offset,true);
  offset+=data.length;}
 const icoBlob=new Blob([new Uint8Array(header.buffer),...icoData],{type:'image/x-icon'});
 files.unshift({name:'favicon.ico',blob:icoBlob});
 const manifest=JSON.stringify({name:$('sitename').value.trim()||'My Site',
  short_name:($('sitename').value.trim()||'My Site').slice(0,12),
  icons:[{src:'icon-192.png',sizes:'192x192',type:'image/png'},
         {src:'icon-512.png',sizes:'512x512',type:'image/png'}],
  theme_color:$('bg').value,background_color:'#ffffff',display:'standalone'},null,2);
 files.push({name:'site.webmanifest',blob:new Blob([manifest],{type:'application/manifest+json'})});
 const tags='<link rel="icon" href="/favicon.ico" sizes="any">\n'
  +'<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">\n'
  +'<link rel="icon" type="image/png" sizes="16x16" href="/favicon-16x16.png">\n'
  +'<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">\n'
  +'<link rel="manifest" href="/site.webmanifest">';
 window._files021=files;window._tags021=tags;
 t+='</div><p><button type="button" onclick="zipDl(window._files021,\'favicons.zip\')">ZIPで一括保存</button> '
  +'<button type="button" onclick="copyText(window._tags021,\'msg\')">headタグをコピー</button> '
  +'<span id="msg"></span></p>'
  +'<p><label for="tags">headに貼るタグ</label><br><textarea id="tags" rows="6" style="width:100%;box-sizing:border-box">'
  +escH(tags)+'</textarea></p>';
 $('r').innerHTML=t;
 }catch(e){$('r').innerHTML='<p>'+escH(e.message)+'</p>';}}
"""
        return tool_site(ctx, site, "ロゴや文字からファビコン一式を作る",
                         "favicon.ico・各サイズPNG・manifest・headタグを生成",
                         "ロゴ画像1枚、または文字から、Webサイトに必要なアイコン一式（favicon.ico、16・32・48pxのPNG、Apple用180px、192・512px、manifest、headに貼るタグ）を作り、ZIPで一括ダウンロードできます。",
                         form,
                         "ロゴ画像を選ぶか、文字「く」と背景色を指定して実行すると、各サイズのプレビューが並びます。16pxで潰れて見える場合は、余白を減らすか、図柄を単純にしてください。",
                         ["Apple用と512pxは、透明背景を選んでも見え方を保つため背景色で描く場合があります。実際はプレビューで確認してください。",
                          "推奨サイズはブラウザや端末で変わる場合があります。設置後に表示を確認してください。",
                          "ロゴ画像は端末内で処理し、送信しません。"],
                         js)
    add("favicon-maker", "ファビコン作成", "アイコン一式とheadタグを生成",
        "自前のCanvas処理", "設置後の表示確認が必要です。", build_021)

    # 022 ogp-image-maker ----------------------------------------------------
    def build_022(site):
        form = (area("title", "タイトル（60字まで）", "はじめての確定申告 準備するものまとめ", 3)
                + inp("subtitle", "サブタイトル（任意）", "必要書類と期限を一覧で確認")
                + inp("sitename", "サイト名（任意）", "くらしデータラボ")
                + sel("palette", "配色", [("ink", "墨色×白"), ("green", "緑×白"), ("blue", "青×白"),
                                          ("cream", "生成り×茶"), ("pink", "薄桃×濃桃"),
                                          ("dark", "黒×黄"), ("gray", "灰×黒"), ("red", "赤×白")], "ink")
                + sel("layout", "レイアウト", [("left", "左寄せ"), ("center", "中央"), ("band", "帯つき")], "left")
                + sel("format", "出力形式", [("image/png", "PNG"), ("image/jpeg", "JPEG")], "image/png")
                + inp("imgurl", "og:imageのURL（metaタグ例用・任意）", "", typ="url")
                + btn("run022", "OGP画像を作る"))
        js = r"""
const PALETTES022={ink:['#222222','#ffffff','#1a7f37'],green:['#14532d','#ffffff','#f2c94c'],
 blue:['#123a6d','#ffffff','#7fb3e8'],cream:['#f7f0e1','#4a3520','#c0392b'],
 pink:['#fdeef3','#7a1f3d','#e85d8a'],dark:['#111111','#ffd93d','#ffffff'],
 gray:['#eeeeee','#222222','#1a7f37'],red:['#a93226','#ffffff','#ffd93d']};
function wrap022(x,text,maxW){const lines=[];let line='';
 for(const ch of text){if(x.measureText(line+ch).width>maxW&&line){lines.push(line);line=ch;}
  else line+=ch;}
 if(line)lines.push(line);return lines;}
async function run022(){const title=$('title').value.replace(/\s+/g,' ').trim().slice(0,60);
 if(!title){$('r').innerHTML='<p>タイトルを入力してください。</p>';return;}
 const sub=$('subtitle').value.trim().slice(0,30),site=$('sitename').value.trim().slice(0,20);
 const pal=PALETTES022[$('palette').value],layout=$('layout').value;
 const W=1200,H=630,c=cv(W,H),x=c.getContext('2d');
 x.fillStyle=pal[0];x.fillRect(0,0,W,H);
 if(layout==='band'){x.fillStyle=pal[2];x.fillRect(0,0,W,90);x.fillRect(0,H-90,W,90);}
 else{x.fillStyle=pal[2];x.fillRect(layout==='center'?W/2-60:80,layout==='center'?70:80,120,12);}
 let fs=76,lines=[];
 while(fs>30){x.font='bold '+fs+'px sans-serif';lines=wrap022(x,title,1040);
  if(lines.length<=3&&lines.length*fs*1.35<360)break;fs-=4;}
 x.fillStyle=pal[1];x.font='bold '+fs+'px sans-serif';
 x.textAlign=layout==='center'?'center':'left';x.textBaseline='top';
 const tx=layout==='center'?W/2:80;let ty=layout==='band'?150:170;
 for(const line of lines){x.fillText(line,tx,ty);ty+=fs*1.35;}
 if(sub){x.font=Math.round(fs*0.42)+'px sans-serif';x.fillText(sub,tx,ty+18);}
 if(site){x.font='28px sans-serif';x.textAlign=layout==='center'?'center':'left';
  x.fillText(site,tx,H-(layout==='band'?140:80));}
 const format=$('format').value;
 const blob=await canvasBlob(c,format,0.9);
 const ext=format==='image/png'?'png':'jpg';window._blob022=blob;window._ext022=ext;
 const imgurl=$('imgurl').value.trim()||'https://example.com/ogp.'+ext;
 const meta='<meta property="og:title" content="'+escH(title)+'">\n'
  +'<meta property="og:description" content="'+escH(sub)+'">\n'
  +'<meta property="og:image" content="'+escH(imgurl)+'">\n'
  +'<meta name="twitter:card" content="summary_large_image">';
 window._meta022=meta;
 $('r').innerHTML='<p>1200×630pxで作成しました。文字と背景のコントラスト比は '
  +contrast(pal[1].length===7?pal[1]:'#ffffff',pal[0]).toFixed(2)+':1 です。'
  +'SNSによっては上下や左右が切り取られる場合があるため、端に大事な文字を置かないでください。</p>'
  +'<p><img alt="OGP画像のプレビュー" style="max-width:100%;border:1px solid #999" src="'+URL.createObjectURL(blob)+'"></p>'
  +'<p><button type="button" onclick="dlBlob(window._blob022,\'ogp.\'+window._ext022)">画像を保存</button> '
  +'<button type="button" onclick="copyText(window._meta022,\'msg\')">metaタグ例をコピー</button> '
  +'<span id="msg"></span></p>'
  +'<p><label for="meta">metaタグの例</label><br><textarea id="meta" rows="5" style="width:100%;box-sizing:border-box">'
  +escH(meta)+'</textarea></p>';}
"""
        return tool_site(ctx, site, "タイトルからOGP画像を作る",
                         "1200×630pxの共有画像とmetaタグ例を生成",
                         "ブログや店舗ページのタイトルを入れると、SNSでURLを共有したときに表示される画像（OGP画像）を1200×630pxで作ります。文字サイズは枠に収まるよう自動調整します。",
                         form,
                         "初期表示のタイトルで実行すると、左寄せレイアウトの画像ができます。保存して自分のサイトに置き、metaタグ例のog:imageに画像のURLを指定してください。",
                         ["写真・ロゴの取り込み、記事URLからのタイトル取得、サイトへの自動設置は行いません。",
                          "各SNSでの表示結果は保証しません。キャッシュや切り取りはSNS側の仕様によります。",
                          "入力内容は端末内で処理し、送信しません。"],
                         js)
    add("ogp-image-maker", "OGP画像作成", "タイトルから1200×630の共有画像を生成",
        "自前のCanvas処理", "SNSでの表示結果は保証しません。", build_022)

    # 023 color-match --------------------------------------------------------
    def build_023(site):
        form = (fileinp("ref", "基準画像1枚")
                + fileinp("targets", "そろえたい画像（1〜20枚）", multiple=True)
                + sel("mode", "合わせ方", [("both", "明るさと色味"), ("bright", "明るさだけ"),
                                           ("color", "色味だけ")], "both")
                + inp("strength", "効き具合（0〜100%）", "80", typ="number")
                + sel("format", "出力形式", [("image/jpeg", "JPEG"), ("image/png", "PNG")], "image/jpeg")
                + btn("run023", "色味をそろえる"))
        js = r"""
function stats023(im){const w=200,h=Math.max(1,Math.round(200*im.naturalHeight/im.naturalWidth));
 const c=cv(w,h),x=c.getContext('2d');x.drawImage(im,0,0,w,h);
 const d=x.getImageData(0,0,w,h).data;const mean=[0,0,0],sq=[0,0,0];let n=0;
 for(let i=0;i<d.length;i+=4){for(let ch=0;ch<3;ch++){mean[ch]+=d[i+ch];sq[ch]+=d[i+ch]*d[i+ch];}n++;}
 for(let ch=0;ch<3;ch++){mean[ch]/=n;sq[ch]=Math.sqrt(Math.max(1,sq[ch]/n-mean[ch]*mean[ch]));}
 return{mean,std:sq};}
async function run023(){const refFile=$('ref').files[0],files=[...$('targets').files].slice(0,20);
 if(!refFile||!files.length){$('r').innerHTML='<p>基準画像と、そろえたい画像を選んでください。</p>';return;}
 try{const ref=await loadImgFile(refFile);const rs=stats023(ref);
 const mode=$('mode').value,k=Math.min(100,Math.max(0,parseFloat($('strength').value)||80))/100;
 const format=$('format').value,ext=format==='image/png'?'png':'jpg';
 const out=[];let t='<p>基準画像の平均色 '+rgbHex(rs.mean[0],rs.mean[1],rs.mean[2])
  +' に近づけました。</p><div style="display:flex;flex-wrap:wrap;gap:16px">';
 for(const f of files){if(f.size>20*1024*1024)continue;
  const im=await loadImgFile(f);const ts=stats023(im);
  const scale=Math.min(1,4096/Math.max(im.naturalWidth,im.naturalHeight));
  const w=Math.round(im.naturalWidth*scale),h=Math.round(im.naturalHeight*scale);
  const c=cv(w,h),x=c.getContext('2d');x.drawImage(im,0,0,w,h);
  const img=x.getImageData(0,0,w,h),d=img.data;
  const grayMean=(rs.mean[0]+rs.mean[1]+rs.mean[2])/3;
  for(let i=0;i<d.length;i+=4){for(let ch=0;ch<3;ch++){
   let v=d[i+ch];
   if(mode==='both')v=(v-ts.mean[ch])*(rs.std[ch]/ts.std[ch])+rs.mean[ch];
   else if(mode==='bright'){const tm=(ts.mean[0]+ts.mean[1]+ts.mean[2])/3;
    v=v+(grayMean-tm);}
   else v=v+(rs.mean[ch]-ts.mean[ch])-((rs.mean[0]-ts.mean[0])+(rs.mean[1]-ts.mean[1])+(rs.mean[2]-ts.mean[2]))/3;
   d[i+ch]=Math.min(255,Math.max(0,d[i+ch]+(v-d[i+ch])*k));}}
  x.putImageData(img,0,0);
  const blob=await canvasBlob(c,format,0.92);
  const name=f.name.replace(/\.[^.]+$/,'')+'_matched.'+ext;
  out.push({name,blob});
  t+='<figure style="margin:0"><img alt="'+escH(f.name)+'の結果" style="max-width:220px;max-height:220px;border:1px solid #999" src="'
   +URL.createObjectURL(blob)+'"><figcaption>'+escH(name)+'<br>'
   +'<a href="'+URL.createObjectURL(blob)+'" download="'+escH(name)+'">保存</a></figcaption></figure>';}
 t+='</div>';
 if(out.length>1)t+='<p><button type="button" onclick="zipDl(window._files023,\'color-matched.zip\')">ZIPで一括保存</button></p>';
 window._files023=out;$('r').innerHTML=t;
 }catch(e){$('r').innerHTML='<p>'+escH(e.message)+'</p>';}}
"""
        return tool_site(ctx, site, "写真の色味を1枚に合わせてそろえる",
                         "基準画像の平均・ばらつきに合わせて複数写真を補正",
                         "複数の写真の明るさ・色味を、選んだ1枚（基準画像）に近づけてそろえます。撮影条件がばらついた商品写真やブログ写真を並べたい場合に使えます。",
                         form,
                         "明るく撮れた1枚を基準にし、暗めの写真を複数選んで効き具合80%で実行すると、平均の明るさと色のばらつきを基準に近づけた画像ができます。",
                         ["平均と標準偏差を合わせる自前の簡易方式です。被写体の色そのものを正確に再現するものではありません。効き具合を下げると自然になりやすいです。",
                          "位置情報などのEXIFは出力に引き継がれません。長辺4096pxを超える画像は縮小します。",
                          "写真は端末内で処理し、送信しません。"],
                         js)
    add("color-match", "画像の色味そろえ", "基準画像に合わせて明るさ・色味を補正",
        "自前のCanvas処理", "色の正確な再現は保証しません。", build_023)

    # 024 logo-clearspace-check ----------------------------------------------
    def build_024(site):
        form = (fileinp("f", "ロゴ画像1枚（PNG・JPEG・WebP・SVG）",
                        accept="image/png,image/jpeg,image/webp,image/svg+xml")
                + inp("k", "余白の基準（倍率。例: ロゴ高さの半分なら0.5）", "0.5", typ="number",
                      extra='step="0.05" min="0.05" max="5"')
                + sel("unit", "基準の単位", [("short", "短い辺"), ("height", "ロゴの高さ"),
                                             ("width", "ロゴの幅")], "short")
                + inp("th", "感度（0〜128、大きいほど背景との差を広く拾う）", "24", typ="number")
                + inp("useWidth", "実際に使うロゴの幅（px・任意）", "", typ="number")
                + inp("minWidth", "最小サイズの幅（px・任意）", "", typ="number")
                + btn("run024", "余白を測る"))
        js = r"""
async function run024(){const f=$('f').files[0];if(!f){$('r').innerHTML='<p>画像を選んでください。</p>';return;}
 if(f.size>20*1024*1024){$('r').innerHTML='<p>20MBを超えています。</p>';return;}
 try{const im=await loadImgFile(f);
 const scale=Math.min(1,1024/Math.max(im.naturalWidth,im.naturalHeight));
 const w=Math.round(im.naturalWidth*scale),h=Math.round(im.naturalHeight*scale);
 const c=cv(w,h),x=c.getContext('2d');x.drawImage(im,0,0,w,h);
 const d=x.getImageData(0,0,w,h).data;const th=parseInt($('th').value)||24;
 const corner=[d[0],d[1],d[2],d[3]];
 let minx=w,miny=h,maxx=-1,maxy=-1;
 for(let yy=0;yy<h;yy++)for(let xx=0;xx<w;xx++){const i=(yy*w+xx)*4;
  const isBg=d[i+3]<10||(corner[3]>=10
   &&Math.abs(d[i]-corner[0])+Math.abs(d[i+1]-corner[1])+Math.abs(d[i+2]-corner[2])<=th);
  if(!isBg){if(xx<minx)minx=xx;if(xx>maxx)maxx=xx;if(yy<miny)miny=yy;if(yy>maxy)maxy=yy;}}
 if(maxx<0){$('r').innerHTML='<p>ロゴの図柄が見つかりませんでした。感度を変えてください。</p>';return;}
 const inv=1/scale;
 const logoW=(maxx-minx+1)*inv,logoH=(maxy-miny+1)*inv;
 const margins={左:minx*inv,右:(w-1-maxx)*inv,上:miny*inv,下:(h-1-maxy)*inv};
 const unitVal=$('unit').value==='height'?logoH:$('unit').value==='width'?logoW:Math.min(logoW,logoH);
 const k=parseFloat($('k').value)||0.5;const required=k*unitVal;
 let t='<p>ロゴの図柄は約'+Math.round(logoW)+'×'+Math.round(logoH)+'px、必要な余白は約'
  +Math.round(required)+'px（基準 '+k+' × '+Math.round(unitVal)+'px）です。</p>'
  +'<div class="twrap"><table><tr><th>辺</th><th>現在の余白</th><th>必要な余白</th><th>過不足</th><th>判定</th></tr>';
 for(const side of ['左','右','上','下']){const diff=margins[side]-required;
  t+='<tr><td>'+side+'</td><td>'+Math.round(margins[side])+'px</td><td>'+Math.round(required)
   +'px</td><td>'+(diff>=0?'+':'')+Math.round(diff)+'px</td><td>'+(diff>=0?'満たしています':'不足しています')+'</td></tr>';}
 t+='</table></div>';
 const useW=parseFloat($('useWidth').value),minW=parseFloat($('minWidth').value);
 if(useW&&minW)t+='<p>最小サイズ判定: 使う幅 '+useW+'px は最小 '+minW+'px を'
  +(useW>=minW?'満たしています。':'下回っています。')+'</p>';
 else if(minW)t+='<p>実際に使う幅も入れると、最小サイズの判定ができます。</p>';
 const padL=Math.max(0,Math.ceil(required-margins['左'])),padR=Math.max(0,Math.ceil(required-margins['右']));
 const padT=Math.max(0,Math.ceil(required-margins['上'])),padB=Math.max(0,Math.ceil(required-margins['下']));
 const out=cv(im.naturalWidth+padL+padR,im.naturalHeight+padT+padB);
 const ox=out.getContext('2d');
 if(corner[3]>=10){ox.fillStyle=rgbHex(corner[0],corner[1],corner[2]);
  ox.fillRect(0,0,out.width,out.height);}
 ox.drawImage(im,padL,padT);
 const blob=await canvasBlob(out,'image/png');window._blob024=blob;
 const summary='ロゴ '+Math.round(logoW)+'×'+Math.round(logoH)+'px / 必要な余白 約'+Math.round(required)
  +'px / 現在の余白 左'+Math.round(margins['左'])+' 右'+Math.round(margins['右'])
  +' 上'+Math.round(margins['上'])+' 下'+Math.round(margins['下'])+'px';
 window._summary024=summary;
 t+='<p><img alt="余白を足したロゴ" style="max-width:100%;border:1px solid #999" src="'+URL.createObjectURL(blob)+'"></p>'
  +'<p><button type="button" onclick="dlBlob(window._blob024,\'logo-with-clearspace.png\')">余白を足したPNGを保存</button> '
  +'<button type="button" onclick="copyText(window._summary024,\'msg\')">結果をコピー</button> '
  +'<span id="msg"></span></p>';
 $('r').innerHTML=t;
 }catch(e){$('r').innerHTML='<p>'+escH(e.message)+'</p>';}}
"""
        return tool_site(ctx, site, "ロゴの余白と最小サイズを測る",
                         "ロゴの外枠を検出して4辺の余白と過不足を表示",
                         "ロゴ画像を1枚選ぶと、図柄の外枠を自動検出し、周りの余白が「ロゴの高さの半分以上」などの基準を満たすか、4辺ごとに数値で確認できます。不足分を足したPNGも書き出せます。",
                         form,
                         "余白の基準0.5・単位「短い辺」で実行すると、必要な余白と各辺の過不足が表になります。不足している辺がある場合は、余白を足したPNGを保存して使えます。",
                         ["判定は背景が単色か透明の画像を前提にします。写真背景では外枠の検出がずれる場合があります。",
                          "各社の公式ルールの内容は知りません。基準値はブランドガイドラインなどからご自身で入力してください。商標・著作権の判断も行いません。",
                          "ロゴ画像は端末内で処理し、送信しません。"],
                         js)
    add("logo-clearspace-check", "ロゴ余白チェック", "ロゴの余白測定と不足分の追加",
        "自前のCanvas処理", "公式ルールの内容は判定しません。", build_024)

    # 025 qr-code-maker ------------------------------------------------------
    def build_025(site):
        form = (inp("url", "URL（http:// または https:// で始まる）", "https://example.com", typ="url")
                + '<p><label for="fg">QRの色</label> <input id="fg" type="color" value="#000000"></p>'
                + '<p><label for="bg">背景色</label> <input id="bg" type="color" value="#ffffff"></p>'
                + chk("transparent", "背景を透明にする")
                + sel("shape", "ドットの形", [("square", "四角"), ("dots", "丸"), ("rounded", "角丸")], "square")
                + fileinp("logo", "中央のロゴ画像（任意、2MBまで）")
                + sel("logoSize", "ロゴの大きさ", [("0.16", "小（QR幅の約16%）"),
                                                   ("0.22", "中（約22%）"), ("0.27", "大（約27%）")], "0.22")
                + sel("size", "保存サイズ", [("256", "256px"), ("512", "512px"), ("1024", "1024px")], "512")
                + btn("run025", "QRコードを作る"))
        js = r"""
const QR_TABLE={M:{1:[10,[[1,16]]],2:[16,[[1,28]]],3:[26,[[1,44]]],4:[18,[[2,32]]],
 5:[24,[[2,43]]],6:[16,[[4,27]]],7:[18,[[4,31]]],8:[22,[[2,38],[2,39]]],
 9:[22,[[3,36],[2,37]]],10:[26,[[4,43],[1,44]]]},
 Q:{1:[13,[[1,13]]],2:[22,[[1,22]]],3:[18,[[2,17]]],4:[26,[[2,24]]],
 5:[18,[[2,15],[2,16]]],6:[24,[[4,19]]],7:[18,[[2,14],[4,15]]],
 8:[22,[[4,18],[2,19]]],9:[20,[[4,16],[4,17]]],10:[24,[[6,19],[2,20]]]}};
const QR_ALIGN={1:[],2:[6,18],3:[6,22],4:[6,26],5:[6,30],6:[6,34],
 7:[6,22,38],8:[6,24,42],9:[6,26,46],10:[6,28,50]};
const QR_REM={1:0,2:7,3:7,4:7,5:7,6:7,7:0,8:0,9:0,10:0};
const QR_VINFO={7:0x07C94,8:0x085BC,9:0x09A99,10:0x0A4D3};
const GF_EXP=new Array(512),GF_LOG=new Array(256);
(()=>{let x=1;for(let i=0;i<255;i++){GF_EXP[i]=x;GF_LOG[x]=i;x<<=1;if(x&0x100)x^=0x11D;}
 for(let i=255;i<512;i++)GF_EXP[i]=GF_EXP[i-255];})();
function gfMul(a,b){return a&&b?GF_EXP[GF_LOG[a]+GF_LOG[b]]:0;}
function rsRemainder(data,degree){const gen=[0];let poly=[1];
 for(let i=0;i<degree;i++){const next=new Array(poly.length+1).fill(0);
  for(let j=0;j<poly.length;j++){next[j]^=gfMul(poly[j],GF_EXP[i]);next[j+1]^=poly[j];}
  poly=next;}
 const result=new Array(degree).fill(0);
 for(const b of data){const factor=b^result.shift();result.push(0);
  for(let i=0;i<degree;i++)result[i]^=gfMul(poly[degree-1-i],factor);}
 return result;}
function qrEncode(text,ecLevel){const bytes=[...new TextEncoder().encode(text)];
 for(let version=1;version<=10;version++){
  const spec=QR_TABLE[ecLevel][version];const ecLen=spec[0],groups=spec[1];
  const dataCw=groups.reduce((s,g)=>s+g[0]*g[1],0);
  const lenBits=version<=9?8:16;
  if(4+lenBits+bytes.length*8>dataCw*8)continue;
  const bits=[];const push=(val,len)=>{for(let i=len-1;i>=0;i--)bits.push((val>>>i)&1);};
  push(0b0100,4);push(bytes.length,lenBits);
  for(const b of bytes)push(b,8);
  const capacity=dataCw*8;
  push(0,Math.min(4,capacity-bits.length));
  while(bits.length%8)bits.push(0);
  const pads=[0xEC,0x11];let pi=0;
  while(bits.length<capacity){push(pads[pi%2],8);pi++;}
  const codewords=[];for(let i=0;i<bits.length;i+=8){
   let v=0;for(let j=0;j<8;j++)v=(v<<1)|bits[i+j];codewords.push(v);}
  const blocks=[];let pos=0;
  for(const g of groups)for(let i=0;i<g[0];i++){
   const data=codewords.slice(pos,pos+g[1]);pos+=g[1];
   blocks.push({data,ec:rsRemainder(data,ecLen)});}
  const stream=[];const maxData=Math.max(...blocks.map(b=>b.data.length));
  for(let i=0;i<maxData;i++)for(const b of blocks)if(i<b.data.length)stream.push(b.data[i]);
  for(let i=0;i<ecLen;i++)for(const b of blocks)stream.push(b.ec[i]);
  const streamBits=[];for(const cw of stream)for(let i=7;i>=0;i--)streamBits.push((cw>>>i)&1);
  for(let i=0;i<QR_REM[version];i++)streamBits.push(0);
  return{version,streamBits};}
 throw new Error('URLが長すぎます。短いURLにしてください（対応はバージョン10まで）。');}
function qrMatrix(text,ecLevel){const enc=qrEncode(text,ecLevel);
 const version=enc.version,size=17+4*version;
 const build=mask=>{const mod=Array.from({length:size},()=>new Array(size).fill(false));
  const func=Array.from({length:size},()=>new Array(size).fill(false));
  const set=(x,y,v)=>{if(x>=0&&x<size&&y>=0&&y<size){mod[y][x]=!!v;func[y][x]=true;}};
  for(let i=0;i<size;i++){set(6,i,i%2===0);set(i,6,i%2===0);}
  const finder=(cx,cy)=>{for(let dy=-4;dy<=4;dy++)for(let dx=-4;dx<=4;dx++){
   const dist=Math.max(Math.abs(dx),Math.abs(dy));
   set(cx+dx,cy+dy,dist!==2&&dist!==4);}};
  finder(3,3);finder(size-4,3);finder(3,size-4);
  const centers=QR_ALIGN[version];
  for(const cy of centers)for(const cx of centers){
   if((cx===centers[0]&&cy===centers[0])
     ||(cx===centers[0]&&cy===centers[centers.length-1])
     ||(cx===centers[centers.length-1]&&cy===centers[0]))continue;
   for(let dy=-2;dy<=2;dy++)for(let dx=-2;dx<=2;dx++)
    set(cx+dx,cy+dy,Math.max(Math.abs(dx),Math.abs(dy))!==1);}
  const formatBits=m=>{const ecBits=ecLevel==='Q'?0b11:0b00;
   const data=(ecBits<<3)|m;let rem=data;
   for(let i=0;i<10;i++)rem=(rem<<1)^(((rem>>>9)&1)?0x537:0);
   return ((data<<10)|(rem&0x3FF))^0x5412;};
  const drawFormat=m=>{const bits=formatBits(m);const bit=i=>((bits>>>i)&1)!==0;
   for(let i=0;i<=5;i++)set(8,i,bit(i));
   set(8,7,bit(6));set(8,8,bit(7));set(7,8,bit(8));
   for(let i=9;i<15;i++)set(14-i,8,bit(i));
   for(let i=0;i<8;i++)set(size-1-i,8,bit(i));
   for(let i=8;i<15;i++)set(8,size-15+i,bit(i));
   set(8,size-8,true);};
  drawFormat(0);
  if(version>=7){const bits=QR_VINFO[version];
   for(let i=0;i<18;i++){const v=((bits>>>i)&1)!==0;
    set(size-11+i%3,Math.floor(i/3),v);set(Math.floor(i/3),size-11+i%3,v);}}
  const maskFn=[(x,y)=>(x+y)%2===0,(x,y)=>y%2===0,(x,y)=>x%3===0,
   (x,y)=>(x+y)%3===0,(x,y)=>(Math.floor(x/3)+Math.floor(y/2))%2===0,
   (x,y)=>{const p=x*y;return p%2+p%3===0;},
   (x,y)=>{const p=x*y;return (p%2+p%3)%2===0;},
   (x,y)=>(x+y)%2+(x*y)%3===0][mask];
  let idx=0,upward=true;
  for(let right=size-1;right>=1;right-=2){if(right===6)right=5;
   for(let vert=0;vert<size;vert++){for(let j=0;j<2;j++){
    const x=right-j,y=upward?size-1-vert:vert;
    if(!func[y][x]){let v=idx<enc.streamBits.length?enc.streamBits[idx]===1:false;
     if(maskFn(x,y))v=!v;mod[y][x]=v;idx++;}}}
   upward=!upward;}
  drawFormat(mask);return mod;};
 const penalty=mod=>{let score=0,dark=0;
  for(let y=0;y<size;y++){let run=1;
   for(let x=0;x<size;x++){if(mod[y][x])dark++;
    if(x>0){if(mod[y][x]===mod[y][x-1]){run++;if(run===5)score+=3;else if(run>5)score++;}
     else run=1;}
    if(x>0&&y>0&&mod[y][x]===mod[y][x-1]&&mod[y][x]===mod[y-1][x]
      &&mod[y][x]===mod[y-1][x-1])score+=3;}}
  const ratio=dark/(size*size);
  score+=Math.abs(ratio-0.5)*100;return score;};
 let best=null,bestScore=Infinity;
 for(let mask=0;mask<8;mask++){const mod=build(mask);const s=penalty(mod);
  if(s<bestScore){bestScore=s;best=mod;}}
 return{modules:best,size,version};}
async function run025(){const url=$('url').value.trim();
 if(!/^https?:\/\//.test(url)){$('r').innerHTML='<p>http:// または https:// で始まるURLを入力してください。</p>';return;}
 if(url.length>2000){$('r').innerHTML='<p>URLは2000文字までです。</p>';return;}
 const logoFile=$('logo').files[0];
 if(logoFile&&logoFile.size>2*1024*1024){$('r').innerHTML='<p>ロゴは2MBまでです。</p>';return;}
 try{const ec=logoFile?'Q':'M';
 const qr=qrMatrix(url,ec);const outSize=parseInt($('size').value);
 const quiet=4,total=qr.size+quiet*2,cell=outSize/total;
 const fg=$('fg').value,bg=$('bg').value,transparent=$('transparent').checked;
 const shape=$('shape').value;
 const c=cv(outSize,outSize),x=c.getContext('2d');
 if(!transparent){x.fillStyle=bg;x.fillRect(0,0,outSize,outSize);}
 x.fillStyle=fg;
 let svg='<svg xmlns="http://www.w3.org/2000/svg" width="'+outSize+'" height="'+outSize
  +'" viewBox="0 0 '+total+' '+total+'">';
 if(!transparent)svg+='<rect width="'+total+'" height="'+total+'" fill="'+bg+'"/>';
 for(let yy=0;yy<qr.size;yy++)for(let xx=0;xx<qr.size;xx++){if(!qr.modules[yy][xx])continue;
  const px=(xx+quiet)*cell,py=(yy+quiet)*cell;
  if(shape==='dots'){x.beginPath();x.arc(px+cell/2,py+cell/2,cell*0.48,0,Math.PI*2);x.fill();
   svg+='<circle cx="'+(xx+quiet+0.5)+'" cy="'+(yy+quiet+0.5)+'" r="0.48" fill="'+fg+'"/>';}
  else if(shape==='rounded'&&x.roundRect){x.beginPath();
   x.roundRect(px,py,cell,cell,cell*0.3);x.fill();
   svg+='<rect x="'+(xx+quiet)+'" y="'+(yy+quiet)+'" width="1" height="1" rx="0.3" fill="'+fg+'"/>';}
  else{x.fillRect(px,py,Math.ceil(cell),Math.ceil(cell));
   svg+='<rect x="'+(xx+quiet)+'" y="'+(yy+quiet)+'" width="1" height="1" fill="'+fg+'"/>';}}
 if(logoFile){const im=await loadImgFile(logoFile);
  const frac=parseFloat($('logoSize').value);
  const lw=outSize*(qr.size/total)*frac;
  const scale=Math.min(lw/im.naturalWidth,lw/im.naturalHeight);
  const w=im.naturalWidth*scale,h=im.naturalHeight*scale;
  x.fillStyle=transparent?'#ffffff':bg;
  x.fillRect((outSize-w)/2-6,(outSize-h)/2-6,w+12,h+12);
  x.drawImage(im,(outSize-w)/2,(outSize-h)/2,w,h);}
 svg+='</svg>';
 const blob=await canvasBlob(c,'image/png');
 window._blob025=blob;window._svg025=svg;
 const ratio=transparent?null:contrast(fg,bg);
 const minPrintMm=Math.ceil(qr.size*0.4);
 $('r').innerHTML='<p>バージョン'+qr.version+'（'+qr.size+'×'+qr.size+'マス）、誤り訂正'+ec+'で作成しました。'
  +'印刷する場合は一辺'+minPrintMm+'mm以上を目安にしてください。</p>'
  +(ratio!==null&&ratio<3?'<p style="color:#b00020">色の明暗の差が小さい（コントラスト比 '
    +ratio.toFixed(2)+':1）ため、読み取りにくい場合があります。濃い色と薄い背景の組み合わせをおすすめします。</p>':'')
  +(logoFile?'<p>ロゴ入りのため誤り訂正をQに上げました。保存前にスマホで読み取れるか確認してください。SVGにはロゴは含まれません。</p>':'')
  +'<p><img alt="作成したQRコード" style="max-width:100%;border:1px solid #999" src="'+URL.createObjectURL(blob)+'"></p>'
  +'<p><button type="button" onclick="dlBlob(window._blob025,\'qr-code.png\')">PNGを保存</button> '
  +'<button type="button" onclick="dlText(window._svg025,\'qr-code.svg\',\'image/svg+xml\')">SVGを保存</button></p>'
  +'<p>このQRコードはURLを直接埋め込んでいるため、有効期限はありません。</p>';
 }catch(e){$('r').innerHTML='<p>'+escH(e.message)+'</p>';}}
"""
        return tool_site(ctx, site, "色とロゴを指定してQRコードを作る",
                         "URLからQRコードを生成しPNG・SVGで保存するツール",
                         "URLを入力すると、色（QR本体・背景）と中央のロゴを指定したQRコードを作り、PNGまたはSVGで保存できます。チラシ・名刺・店頭POP・SNSプロフィールに載せる用途を想定しています。",
                         form,
                         "URLを入れて実行すると、プレビューと保存ボタンが表示されます。ロゴを入れると誤り訂正が自動でQに上がります。印刷前にスマホで読み取れるか確認してください。",
                         ["対応するのはURLのQRコードです。Wi-Fi・連絡先のQRや、アクセス解析つきの動的QRは作りません。",
                          "URLが長いほどマスが細かくなります。対応はバージョン10までで、長すぎるURLは短縮などをご検討ください。",
                          "色の明暗の差が小さいと読み取りにくくなります。コントラスト比が低い場合は警告を表示します。",
                          "QRコードは端末内で生成し、URLやロゴを送信しません。"],
                         js)
    add("qr-code-maker", "QRコード作成", "色・ロゴ指定でQRコードをPNG・SVG生成",
        "自前のQR生成ロジック（バイトモード、誤り訂正M・Q）",
        "URL専用です。ロゴ入りは読み取り確認が必要です。", build_025)

    return sites, desc
