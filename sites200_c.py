"""No.051-075 sites for the second 100-page expansion (sites200_c).

Each build function returns {"index.html": ctx["page"](...)} via
sites100_common.calc_site. All processing runs in the browser with
hand-written JS (no external libraries / CDN). Specs that originally
needed a server, LLM, mail, or a heavy library (PDF/xlsx parsing) are
reduced to the in-browser range and say so on the page.
"""
import math

from sites100_common import calc_site, esc, table

JS_HEAD = r"""
const $=id=>document.getElementById(id);
const num=id=>{const v=parseFloat(($(id).value||'').replace(/[,，\s円]/g,''));return isNaN(v)?0:v;};
const escH=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt=(v,d=2)=>{if(!isFinite(v))return '—';return Number(v.toFixed(d)).toLocaleString('ja-JP',{maximumFractionDigits:d});};
function parseTable(text){
  const lines=String(text||'').replace(/\r\n?/g,'\n').split('\n').filter(l=>l.trim()!=='');
  if(!lines.length)return[];
  const delim=lines[0].includes('\t')?'\t':(lines[0].includes(';')&&!lines[0].includes(',')?';':',');
  return lines.map(line=>{
    if(delim!=='"'&&delim!==',')return line.split(delim).map(c=>c.trim());
    const cells=[];let cur='',q=false;
    for(let i=0;i<line.length;i++){const c=line[i];
      if(q){if(c==='"'){if(line[i+1]==='"'){cur+='"';i++;}else q=false;}else cur+=c;}
      else if(c==='"')q=true;
      else if(c===delim){cells.push(cur.trim());cur='';}
      else cur+=c;}
    cells.push(cur.trim());return cells;});
}
function tbl(head,rows){
  return '<div class="twrap"><table><tr>'+head.map(h=>'<th>'+escH(h)+'</th>').join('')+'</tr>'
    +rows.map(r=>'<tr>'+r.map(c=>'<td>'+c+'</td>').join('')+'</tr>').join('')+'</table></div>';
}
function outBox(id,label,text,rows){
  return '<p><label for="'+id+'">'+escH(label)+'</label><br><textarea id="'+id+'" rows="'+(rows||6)
    +'" style="width:100%;box-sizing:border-box">'+escH(text)+'</textarea></p>'
    +'<p><button type="button" onclick="copyBox(\''+id+'\')">コピーする</button> '
    +'<button type="button" onclick="dlBox(\''+id+'\')">テキストで保存する</button></p>';
}
function copyBox(id){const e=$(id);e.select();if(navigator.clipboard)navigator.clipboard.writeText(e.value);else document.execCommand('copy');}
function dlBox(id){const b=new Blob(['\ufeff'+$(id).value],{type:'text/plain;charset=utf-8'});
  const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=id+'.txt';a.click();URL.revokeObjectURL(a.href);}
const median=a=>{if(!a.length)return NaN;const s=[...a].sort((x,y)=>x-y),m=s.length>>1;
  return s.length%2?s[m]:(s[m-1]+s[m])/2;};
function quantile(a,p){if(!a.length)return NaN;const s=[...a].sort((x,y)=>x-y);
  const i=(s.length-1)*p,lo=Math.floor(i),hi=Math.min(lo+1,s.length-1);return s[lo]+(s[hi]-s[lo])*(i-lo);}
const normNFKC=s=>String(s||'').normalize('NFKC');
"""


def inp(i, label, value, unit="", typ="number", step="any"):
    return (f'<p><label for="{i}">{esc(label)}</label> '
            f'<input id="{i}" type="{typ}" value="{esc(value)}" step="{step}"> {esc(unit)}</p>')


def txt(i, label, value="", size=40):
    return (f'<p><label for="{i}">{esc(label)}</label> '
            f'<input id="{i}" type="text" value="{esc(value)}" size="{size}"></p>')


def sel(i, label, options, value=None):
    opts = "".join(
        f'<option value="{esc(v)}"{" selected" if str(v) == str(value) else ""}>{esc(t)}</option>'
        for v, t in options)
    return f'<p><label for="{i}">{esc(label)}</label> <select id="{i}">{opts}</select></p>'


def ta(i, label, value="", rows=8):
    return (f'<p><label for="{i}">{esc(label)}</label><br>'
            f'<textarea id="{i}" rows="{rows}" style="width:100%;box-sizing:border-box">'
            f'{esc(value)}</textarea></p>')


def chk(i, label, checked=True):
    return (f'<p><label for="{i}"><input id="{i}" type="checkbox"'
            f'{" checked" if checked else ""}> {esc(label)}</label></p>')


def btn(fn, label="実行する"):
    return f'<p><button type="button" onclick="{fn}()">{esc(label)}</button></p>'


def register(ctx):
    sites, desc = [], {}

    def add(slug, name, blurb, source, note, build):
        sites.append({"slug": slug, "name": name, "build": build, "needs": None,
                      "source": source, "licence": "前提条件をページ内に表示", "note": note})
        desc[slug] = (name, blurb)

    # 51 date-format-unify --------------------------------------------------
    def build_date_unify(site):
        sample = "2026/1/2\n令和8年1月2日\nR8.1.2\n２０２６年１月２日\n平成31年5月1日\n1/2/2026\nメモ"
        form = (ta("src", "日付を貼り付け（1行に1つ。タブ区切りの表も可）", sample)
                + sel("fmt", "そろえる形式", [("iso", "2026-01-02"), ("slash", "2026/01/02"),
                      ("jp", "2026年1月2日"), ("wareki", "令和8年1月2日"), ("compact", "20260102")], "iso")
                + sel("amb", "順番があいまいな日付（1/2/2026 など）",
                      [("review", "変換せず要確認にする"), ("mdy", "月/日/年として読む"),
                       ("dmy", "日/月/年として読む")], "review")
                + chk("serial", "5桁の数字をExcelの日付の通し番号として読む", False)
                + btn("run51", "そろえる"))
        js = JS_HEAD + r"""
const ERAS51=[['令和','R','2019-05-01',2018],['平成','H','1989-01-08',2018-30],
 ['昭和','S','1926-12-25',1925],['大正','T','1912-07-30',1911],['明治','M','1868-09-08',1867]];
function validDate(y,m,d){const t=new Date(Date.UTC(y,m-1,d));
  return t.getUTCFullYear()===y&&t.getUTCMonth()===m-1&&t.getUTCDate()===d;}
function eraOf(y,m,d){const key=y*10000+m*100+d;
  for(const e of ERAS51){const s=e[2].split('-').map(Number);
    if(key>=s[0]*10000+s[1]*100+s[2])return{name:e[0],year:y-e[3]};}return null;}
function format51(y,m,d,f){const p=n=>String(n).padStart(2,'0');
  if(f==='slash')return y+'/'+p(m)+'/'+p(d);
  if(f==='jp')return y+'年'+m+'月'+d+'日';
  if(f==='compact')return ''+y+p(m)+p(d);
  if(f==='wareki'){const e=eraOf(y,m,d);if(!e)return null;
    return e.name+(e.year===1?'元':e.year)+'年'+m+'月'+d+'日';}
  return y+'-'+p(m)+'-'+p(d);}
function parse51(raw){
  let s=normNFKC(raw).trim().replace(/\s*[（(][日月火水木金土]曜?日?[）)]\s*$/,'')
    .replace(/\s+\d{1,2}:\d{2}(:\d{2})?$/,'');
  if(!s)return{status:'skip',note:'空欄'};
  let m=s.match(/^(明治|大正|昭和|平成|令和)(元|\d{1,2})[年.\/-](\d{1,2})[月.\/-](\d{1,2})日?$/)
       ||s.match(/^([MTSHR])(\d{1,2})[.\/-](\d{1,2})[.\/-](\d{1,2})$/i);
  if(m){const era=ERAS51.find(e=>e[0]===m[1]||e[1]===m[1].toUpperCase());
    const ey=m[2]==='元'?1:+m[2],y=era[3]+ey,mo=+m[3],d=+m[4];
    if(!validDate(y,mo,d))return{status:'error',note:'存在しない日付です'};
    if(y<1873)return{status:'review',note:'旧暦の期間のため換算しません'};
    const got=eraOf(y,mo,d);
    if(!got||got.name!==era[0]||got.year!==ey)
      return{status:'error',note:'元号の期間と合いません（その日は'+(got?got.name+got.year+'年':'元号の範囲外')+'）'};
    return{status:'ok',y:y,m:mo,d:d,note:'和暦として読み取り'};}
  m=s.match(/^(\d{4})[年\/.\-](\d{1,2})[月\/.\-](\d{1,2})日?$/);
  if(m){const y=+m[1],mo=+m[2],d=+m[3];
    if(!validDate(y,mo,d))return{status:'error',note:'存在しない日付です'};
    return{status:'ok',y:y,m:mo,d:d,note:y<=1872?'西暦として読み取り（旧暦の可能性に注意）':'西暦として読み取り'};}
  m=s.match(/^(\d{4})(\d{2})(\d{2})$/);
  if(m){const y=+m[1],mo=+m[2],d=+m[3];
    if(!validDate(y,mo,d))return{status:'error',note:'存在しない日付です'};
    return{status:'ok',y:y,m:mo,d:d,note:'8桁の数字として読み取り'};}
  m=s.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/);
  if(m){const mode=$('amb').value;
    if(mode==='review')return{status:'review',note:'月と日の順番があいまいなため変換しません'};
    const mo=mode==='mdy'?+m[1]:+m[2],d=mode==='mdy'?+m[2]:+m[1],y=+m[3];
    if(!validDate(y,mo,d))return{status:'error',note:'存在しない日付です'};
    return{status:'ok',y:y,m:mo,d:d,note:(mode==='mdy'?'月/日/年':'日/月/年')+'として読み取り'};}
  if(/^\d{5}$/.test(s)&&$('serial').checked){
    const t=new Date(Date.UTC(1899,11,30)+(+s)*86400000);
    return{status:'ok',y:t.getUTCFullYear(),m:t.getUTCMonth()+1,d:t.getUTCDate(),
      note:'Excelの通し番号として読み取り（1900年のうるう日ずれは未補正）'};}
  return{status:'skip',note:'日付の形ではありません'};
}
function run51(){
  const lines=$('src').value.replace(/\r\n?/g,'\n').split('\n');
  if(lines.length>5000){$('r').textContent='5,000行を超えています。分けて貼り付けてください。';return;}
  const f=$('fmt').value,rows=[],outLines=[];const cnt={ok:0,review:0,skip:0,error:0};
  const label={ok:'変換済み',review:'要確認',skip:'日付ではない',error:'エラー'};
  for(const line of lines){const cells=line.split('\t'),outCells=[];
    for(const cell of cells){if(cell.trim()===''){outCells.push(cell);continue;}
      const p=parse51(cell);let out=cell,status=p.status,note=p.note;
      if(p.status==='ok'){const v=format51(p.y,p.m,p.d,f);
        if(v===null){status='error';note='この日付は和暦に直せません';}
        else out=v;}
      cnt[status]++;outCells.push(out);
      rows.push([escH(cell),escH(out),label[status],escH(note)]);}
    outLines.push(outCells.join('\t'));}
  $('r').innerHTML='<p>結果：変換 '+cnt.ok+'件／要確認 '+cnt.review+'件／日付ではない '
    +cnt.skip+'件／エラー '+cnt.error+'件。変換結果は目で確認してください。</p>'
    +tbl(['元の文字','変換後','判定','理由'],rows)
    +outBox('out51','変換後（元の並びのまま。貼り戻し用）',outLines.join('\n'),8);
}
"""
        return calc_site(ctx, site, "ばらばらの日付表記を1つの形式にそろえる",
                         "西暦・和暦・全角数字などの日付を貼ると、選んだ形式にそろえて判定つきで表示",
                         "「2026/1/2」「令和8年1月2日」「R8.1.2」など、ばらばらの日付を1つの書き方にそろえます。"
                         "文章の途中にある日付は変換せず、セル全体が日付のときだけ変換します。旧暦の期間の和暦は換算せず要確認にします。",
                         form, "r",
                         "初期表示の7行を「2026-01-02」形式でそろえると、先頭4行はすべて2026-01-02、"
                         "「平成31年5月1日」は元号の期間と合わないためエラー、「1/2/2026」は要確認、「メモ」は日付ではない、となります。",
                         ["元号の境目は明治1868-09-08、大正1912-07-30、昭和1926-12-25、平成1989-01-08、令和2019-05-01として検査します。",
                          "時刻つき・曜日つきは時刻と曜日を取り除き、日付だけにします。",
                          "Excelの通し番号は1899-12-30を0日目として換算します。1900年2月末付近のずれは補正しません。",
                          "出典：元号の改元日は一般に知られた日付表によります。手続きに使う場合は提出先の案内を確認してください。"], js)
    add("date-format-unify", "日付形式そろえ", "西暦・和暦などばらばらの日付を1形式にそろえる",
        "自前の判定ロジック（元号の境目表をページ内に表示）",
        "あいまいな日付は変換せず要確認にします。", build_date_unify)

    # 52 table-join ---------------------------------------------------------
    def build_table_join(site):
        left = "ID\t名前\n001\t佐藤\n002\t鈴木\n003\t高橋"
        right = "ID\t金額\n001\t1200\n003\t800\n004\t500"
        form = (ta("left", "左の表（見出し行つき。CSV・タブ区切り）", left, 6)
                + ta("right", "右の表（見出し行つき。CSV・タブ区切り）", right, 6)
                + txt("lkey", "左の表の共通列の見出し", "ID", 16)
                + txt("rkey", "右の表の共通列の見出し", "ID", 16)
                + sel("how", "結合のしかた", [("left", "左を全部残す"), ("inner", "合った行だけ"),
                      ("right", "右を全部残す"), ("full", "両方全部残す")], "left")
                + chk("loose", "照合をゆるくする（前後の空白・全角半角・英字の大小をそろえる）")
                + btn("run52", "突き合わせる"))
        js = JS_HEAD + r"""
function run52(){
  const L=parseTable($('left').value),R=parseTable($('right').value);
  if(L.length<2||R.length<2){$('r').textContent='左右とも見出し行とデータ行を貼ってください。';return;}
  const lh=L[0],rh=R[0],li=lh.indexOf($('lkey').value.trim()),ri=rh.indexOf($('rkey').value.trim());
  if(li<0||ri<0){$('r').textContent='共通列の見出しが見つかりません。見出しの文字を確認してください。';return;}
  const loose=$('loose').checked;
  const key=v=>{let s=String(v==null?'':v);if(loose)s=normNFKC(s).trim().toLowerCase();return s;};
  const rMap=new Map();
  R.slice(1).forEach((row,i)=>{const k=key(row[ri]);if(!rMap.has(k))rMap.set(k,[]);rMap.get(k).push(i);});
  const rExtra=rh.map((h,i)=>i).filter(i=>i!==ri);
  const head=lh.concat(rExtra.map(i=>rh[i]));
  const out=[head],usedR=new Set();let matched=0,leftOnly=[];
  for(const row of L.slice(1)){
    const hits=rMap.get(key(row[li]))||[];
    if(hits.length){matched++;for(const hi of hits){usedR.add(hi);
      out.push(lh.map((_,i)=>row[i]||'').concat(rExtra.map(i=>R[1+hi][i]||'')));}}
    else{leftOnly.push(row[li]);
      if($('how').value==='left'||$('how').value==='full')
        out.push(lh.map((_,i)=>row[i]||'').concat(rExtra.map(()=>'')));}}
  const rightOnly=[];
  R.slice(1).forEach((row,i)=>{if(!usedR.has(i)){rightOnly.push(row[ri]);
    if($('how').value==='right'||$('how').value==='full')
      out.push(lh.map((_,j)=>j===li?row[ri]:'').concat(rExtra.map(j=>row[j]||'')));}});
  const tsv=out.map(r=>r.join('\t')).join('\n');
  $('r').innerHTML='<p>合った左の行 '+matched+'件／左だけにあるキー：'+escH(leftOnly.join('、')||'なし')
    +'／右だけにあるキー：'+escH(rightOnly.join('、')||'なし')+'</p>'
    +tbl(head.map(escH),out.slice(1,201).map(r=>r.map(escH)))
    +(out.length>201?'<p>画面表示は先頭200行までです。全件は下のテキストに入っています。</p>':'')
    +outBox('out52','結果（タブ区切り。シートに貼り戻せます）',tsv,8);
}
"""
        return calc_site(ctx, site, "2つの表を共通列で突き合わせる",
                         "名簿と売上など2つの表を共通の列で照合し、合わない行も含めて表示",
                         "2つの表を共通の列（ID・メールアドレス・商品コードなど）で照合し、1つの表にします。"
                         "合った行だけでなく、左だけ・右だけにあるキーも表示します。Excelファイルそのものは読めないため、"
                         "表の範囲をコピーして貼るか、CSVの内容を貼ってください。セルは文字列として扱い、「001」は「1」になりません。",
                         form, "r",
                         "初期表示ではIDで照合し、合った左の行は2件（001・003）、左だけは002、右だけは004です。"
                         "「左を全部残す」では002の行も残り、金額は空欄になります。",
                         ["共通列は1組だけ指定できます。複数列の組み合わせで照合したい場合は、先に列を連結した列を作ってください。",
                          "右の表に同じキーが複数ある場合、その行数だけ結果の行が増えます。",
                          "右の表の共通列は結果に含めません（左の共通列と重なるため）。"], js)
    add("table-join", "表の突き合わせ", "2つの表を共通列で照合し合わない行も表示",
        "自前の照合ロジック", "Excelファイルは直接読めません。貼り付けで使います。", build_table_join)

    # 53 pdf-table-to-sheet -------------------------------------------------
    def build_pdf_table(site):
        sample = "商品名    数量    金額\nりんご    3    450\nみかん    5    600\n合計          1050"
        form = (ta("src", "PDFからコピーした表の文字を貼り付け", sample)
                + sel("mode", "列の分け方", [("spaces", "2つ以上の空白で分ける"),
                      ("tab", "タブで分ける"), ("comma", "カンマで分ける"),
                      ("single", "1つ以上の空白で分ける")], "spaces")
                + chk("dropempty", "空の列を取り除く")
                + btn("run53", "表に組み立てる"))
        js = JS_HEAD + r"""
function run53(){
  const lines=$('src').value.replace(/\r\n?/g,'\n').split('\n').filter(l=>l.trim()!=='');
  if(!lines.length){$('r').textContent='PDFからコピーした文字を貼ってください。';return;}
  const mode=$('mode').value;
  let rows=lines.map(l=>{
    if(mode==='tab')return l.split('\t').map(c=>c.trim());
    if(mode==='comma')return l.split(',').map(c=>c.trim());
    if(mode==='single')return l.trim().split(/\s+/);
    return l.trim().split(/\s{2,}|\t/).map(c=>c.trim());});
  const width=Math.max(...rows.map(r=>r.length));
  rows=rows.map(r=>{while(r.length<width)r.push('');return r;});
  if($('dropempty').checked){
    const keep=[];for(let c=0;c<width;c++)if(rows.some(r=>r[c]!==''))keep.push(c);
    rows=rows.map(r=>keep.map(c=>r[c]));}
  const tsv=rows.map(r=>r.join('\t')).join('\n');
  $('r').innerHTML='<p>'+rows.length+'行×'+(rows[0]?rows[0].length:0)+'列に組み立てました。'
    +'列のずれがないか、元のPDFと見比べてください。</p>'
    +tbl(rows[0].map(escH),rows.slice(1).map(r=>r.map(escH)))
    +outBox('out53','タブ区切り（シートのセルを選んで貼ると列に分かれます）',tsv,8);
}
"""
        return calc_site(ctx, site, "PDFの表をシートに貼れる形にする",
                         "PDFからコピーした表の文字を、列に分けてシート貼り付け用の形に整える",
                         "PDFで配られた表を、スプレッドシートやExcelに貼れる形（タブ区切り）にします。"
                         "このページはPDFファイルそのものは読み取りません。PDFを開いて表の範囲をコピーし、"
                         "文字を貼り付けてください。スキャンした画像だけのPDFは文字をコピーできないため対象外です。",
                         form, "r",
                         "初期表示の文字を「2つ以上の空白で分ける」で組み立てると、3列（商品名・数量・金額）の表になります。"
                         "合計の行は数量が空欄のため2列になり、金額は数量の列に入ります。こうしたずれは貼った後に直してください。",
                         ["列の区切りは空白の数で推定します。罫線だけの表や、セル内で改行する表では列がずれることがあります。",
                          "金額のカンマ（1,200）は「カンマで分ける」を選ぶと分かれてしまうため、その場合は空白で分ける方法を使ってください。",
                          "できないこと：PDFファイルの直接読み取り、画像PDFの文字読み取り（OCR）、表の意味の判定。"], js)
    add("pdf-table-to-sheet", "PDFの表をシートへ", "PDFからコピーした表の文字を列に分けて整える",
        "自前の列推定ロジック（空白区切り）",
        "PDFファイルは直接読みません。文字の貼り付けで使います。", build_pdf_table)

    # 54 sheet-diff ---------------------------------------------------------
    def build_sheet_diff(site):
        before = "ID\t名前\t在庫\n001\tりんご\t10\n002\tみかん\t5\n003\tぶどう\t7"
        after = "ID\t名前\t在庫\t備考\n001\tりんご\t8\t\n002\tみかん\t5\t\n004\tもも\t3\t新入荷"
        form = (ta("before", "前の表（見出し行つき）", before, 6)
                + ta("after", "後の表（見出し行つき）", after, 6)
                + txt("key", "行を合わせるキー列の見出し（空欄なら行番号で合わせる）", "ID", 16)
                + chk("loose", "前後の空白と全角半角の違いを無視する")
                + btn("run54", "差分を見る"))
        js = JS_HEAD + r"""
function run54(){
  const B=parseTable($('before').value),A=parseTable($('after').value);
  if(B.length<1||A.length<1){$('r').textContent='前と後の表を貼ってください。';return;}
  const bh=B[0],ah=A[0],loose=$('loose').checked;
  const norm=v=>{let s=String(v==null?'':v);return loose?normNFKC(s).trim():s;};
  const addedCols=ah.filter(h=>!bh.includes(h)),removedCols=bh.filter(h=>!ah.includes(h));
  const keyName=$('key').value.trim();
  const bk=bh.indexOf(keyName),ak=ah.indexOf(keyName);
  const useKey=keyName!==''&&bk>=0&&ak>=0;
  const bMap=new Map(),aMap=new Map();
  B.slice(1).forEach((r,i)=>bMap.set(useKey?norm(r[bk]):String(i),r));
  A.slice(1).forEach((r,i)=>aMap.set(useKey?norm(r[ak]):String(i),r));
  const rows=[];let add=0,del=0,chgCells=0,chgRows=0;
  for(const [k,ar] of aMap){
    if(!bMap.has(k)){add++;rows.push(['＋ 追加',escH(k),escH(ar.join(' / '))]);continue;}
    const br=bMap.get(k),diffs=[];
    for(const h of ah){if(!bh.includes(h))continue;
      const bv=br[bh.indexOf(h)]||'',av=ar[ah.indexOf(h)]||'';
      if(norm(bv)!==norm(av)){diffs.push(h+'：'+bv+' → '+av);chgCells++;}}
    if(diffs.length){chgRows++;rows.push(['～ 変更',escH(k),escH(diffs.join('；'))]);}}
  for(const [k,br] of bMap)if(!aMap.has(k)){del++;
    rows.push(['− 削除',escH(k),escH(br.join(' / '))]);}
  $('r').innerHTML='<p>追加行 '+add+'件／削除行 '+del+'件／変更セル '+chgCells+'件（変更行 '
    +chgRows+'件）／追加列：'+escH(addedCols.join('、')||'なし')+'／削除列：'
    +escH(removedCols.join('、')||'なし')+(useKey?'':'（キー列が使えないため行番号で合わせました）')+'</p>'
    +(rows.length?tbl(['種別','キー','内容'],rows):'<p>差分はありませんでした。</p>')
    +outBox('out54','差分一覧（タブ区切り）',
      '種別\tキー\t内容\n'+rows.map(r=>r.map(c=>c.replace(/<[^>]+>/g,'')).join('\t')).join('\n'),6);
}
"""
        return calc_site(ctx, site, "2つのシートの差分を表示する",
                         "前と後の表を比べて、追加・削除・変更された行とセルを一覧にする",
                         "前日と今日のシートなど、2つの表を貼ると「追加された行」「削除された行」「値が変わったセル」"
                         "「追加・削除された列」を一覧にします。Excelファイルそのものは読めないため、表の範囲をコピーして貼るか、CSVの内容を貼ってください。",
                         form, "r",
                         "初期表示では、追加行1件（004 もも）、削除行1件（003 ぶどう）、変更セル1件"
                         "（001の在庫 10 → 8）、追加列「備考」となります。",
                         ["キー列を指定すると、行の順番が変わっても同じキー同士で比べます。キーが重複する表では後の行で上書きされるため、重複のない列を選んでください。",
                          "数値は文字として比べます。「1,000」と「1000」は違う値として出ます。",
                          "できないこと：Excelファイルの直接読み取り、色つきファイルの書き出し、数式そのものの比較。"], js)
    add("sheet-diff", "シートの差分表示", "2つの表の追加・削除・変更を一覧にする",
        "自前の比較ロジック", "Excelファイルは直接読めません。貼り付けで使います。", build_sheet_diff)

    # 55 formula-to-japanese ------------------------------------------------
    def build_formula_jp(site):
        form = (ta("src", "数式（先頭の = はあってもなくても可）",
                   '=IFERROR(VLOOKUP(A2,Data!A:C,3,FALSE),"")', 3)
                + btn("run55", "読み解く"))
        js = JS_HEAD + r"""
const DICT55={
 IF:['条件で結果を分ける','条件','条件が成り立つときの値','成り立たないときの値'],
 IFERROR:['エラーになったら代わりの値を出す','試す式','エラーのときの代わりの値'],
 VLOOKUP:['表の左端の列で探し、同じ行の別の列の値を返す','探す値','探す表','返す列の番号（左から数える）','FALSEは完全一致'],
 HLOOKUP:['表の上端の行で探し、同じ列の別の行の値を返す','探す値','探す表','返す行の番号','FALSEは完全一致'],
 INDEX:['範囲の中で指定した位置の値を返す','範囲','行の番号','列の番号'],
 MATCH:['探す値が範囲の何番目にあるかを返す','探す値','探す範囲','0は完全一致'],
 XLOOKUP:['探す値に合う行の、別の範囲の値を返す','探す値','探す範囲','返す範囲','見つからないときの値'],
 SUM:['合計する','足す範囲・値'],SUMIF:['条件に合うものだけ合計する','条件を見る範囲','条件','合計する範囲'],
 SUMIFS:['複数の条件に合うものだけ合計する','合計する範囲','条件を見る範囲1','条件1','条件を見る範囲2','条件2'],
 COUNT:['数値の個数を数える','数える範囲'],COUNTA:['空でないセルの個数を数える','数える範囲'],
 COUNTIF:['条件に合う個数を数える','条件を見る範囲','条件'],
 COUNTIFS:['複数の条件に合う個数を数える','条件を見る範囲1','条件1','条件を見る範囲2','条件2'],
 AVERAGE:['平均する','平均する範囲'],AVERAGEIF:['条件に合うものだけ平均する','条件を見る範囲','条件','平均する範囲'],
 MAX:['一番大きい値を返す','範囲'],MIN:['一番小さい値を返す','範囲'],
 ROUND:['四捨五入する','数値','小数点以下の桁数'],ROUNDDOWN:['切り捨てる','数値','桁数'],
 ROUNDUP:['切り上げる','数値','桁数'],INT:['小数点以下を切り捨てて整数にする','数値'],
 ABS:['絶対値を返す','数値'],LEN:['文字数を数える','文字列'],
 LEFT:['左から指定した文字数を取り出す','文字列','文字数'],
 RIGHT:['右から指定した文字数を取り出す','文字列','文字数'],
 MID:['途中から指定した文字数を取り出す','文字列','開始位置','文字数'],
 TEXT:['数値を指定した書式の文字列にする','数値','書式'],
 VALUE:['文字列を数値に直す','文字列'],TRIM:['余分な空白を取り除く','文字列'],
 CONCAT:['文字列をつなげる','つなげる文字列'],CONCATENATE:['文字列をつなげる','つなげる文字列'],
 TEXTJOIN:['区切り文字をはさんで文字列をつなげる','区切り文字','空を無視するか','つなげる範囲'],
 TODAY:['今日の日付を返す'],NOW:['現在の日時を返す'],
 DATE:['年・月・日から日付を作る','年','月','日'],
 YEAR:['日付から年を取り出す','日付'],MONTH:['日付から月を取り出す','日付'],DAY:['日付から日を取り出す','日付'],
 EDATE:['指定した月数だけ前後の日付を返す','日付','月数'],
 DATEDIF:['2つの日付の差を返す','開始日','終了日','単位（Y・M・Dなど）'],
 AND:['すべての条件が成り立つかを返す','条件'],OR:['どれかの条件が成り立つかを返す','条件'],
 NOT:['真偽を反転する','条件'],ISERROR:['エラーかどうかを返す','調べる式'],
 ISBLANK:['空かどうかを返す','調べるセル'],UNIQUE:['重複を取り除いた一覧を返す','範囲'],
 SORT:['並べ替えた一覧を返す','範囲','並べ替えの列','昇順か降順か'],
 FILTER:['条件に合う行だけの一覧を返す','範囲','条件'],ROW:['行番号を返す','セル'],
 COLUMN:['列番号を返す','セル'],SUBSTITUTE:['文字列の一部を置き換える','文字列','探す文字','置き換える文字'],
 FIND:['文字列の中で探す文字の位置を返す','探す文字','文字列'],SEARCH:['文字列の中で探す文字の位置を返す（大小を区別しない）','探す文字','文字列'],
};
function parse55(s){
  let i=0;
  function parseExpr(){
    let left=parseTerm();
    while(i<s.length&&'+-*/^&=<>'.includes(s[i])){
      let op=s[i++];if((op==='<'||op==='>')&&s[i]==='=')op+=s[i++];
      if(op==='<'&&s[i]==='>')op+=s[i++];
      left={type:'op',op:op,args:[left,parseTerm()]};}
    return left;}
  function parseTerm(){
    while(s[i]===' ')i++;
    if(s[i]==='('){i++;const e=parseExpr();if(s[i]===')')i++;return e;}
    if(s[i]==='"'){let j=i+1,out='';while(j<s.length){if(s[j]==='"'){if(s[j+1]==='"'){out+='"';j+=2;}else break;}else out+=s[j++];}
      i=j+1;return{type:'str',value:out};}
    const rest=s.slice(i);
    let m=rest.match(/^([A-Za-z_][A-Za-z0-9_.]*)\s*\(/);
    if(m){const name=m[1].toUpperCase();i+=m[0].length;const args=[];
      if(s[i]!==')'){args.push(parseExpr());
        while(s[i]===','||s[i]===';'){i++;args.push(s[i]===','||s[i]===';'||s[i]===')'?{type:'empty'}:parseExpr());}}
      if(s[i]===')')i++;return{type:'func',name:name,args:args};}
    m=rest.match(/^(?:'[^']+'|[A-Za-z0-9_]+)!(?:\$?[A-Za-z]{1,3}\$?\d*(?::\$?[A-Za-z]{1,3}\$?\d*)?|\$?\d+:\$?\d+)|^\$?[A-Za-z]{1,3}\$?\d+(?::\$?[A-Za-z]{1,3}\$?\d*)?|^\$?[A-Za-z]{1,3}:\$?[A-Za-z]{1,3}|^-?\d+(?:\.\d+)?%?|^(?:TRUE|FALSE)\b/i);
    if(m){i+=m[0].length;return{type:'atom',value:m[0]};}
    i++;return{type:'atom',value:rest[0]||''};}
  const tree=parseExpr();return tree;
}
function show55(n){
  if(n.type==='func')return n.name+'('+n.args.map(show55).join(', ')+')';
  if(n.type==='op')return show55(n.args[0])+' '+n.op+' '+show55(n.args[1]);
  if(n.type==='str')return '"'+n.value+'"';
  if(n.type==='empty')return '（空）';
  return n.value;}
function run55(){
  let s=normNFKC($('src').value).trim().replace(/^=/,'').replace(/[“”]/g,'"');
  if(!s){$('r').textContent='数式を貼ってください。';return;}
  if(s.length>2000){$('r').textContent='数式が長すぎます。2,000字以内にしてください。';return;}
  const tree=parse55(s),funcs=[],unknown=[];
  (function walk(n){if(n.type==='func'){funcs.push(n);
      if(!DICT55[n.name])unknown.push(n.name);n.args.forEach(walk);}
    else if(n.type==='op')n.args.forEach(walk);})(tree);
  let summary;
  if(tree.type==='func'&&DICT55[tree.name])
    summary='この数式は「'+tree.name+'」で、'+DICT55[tree.name][0]+'式です。';
  else if(tree.type==='op')summary='この数式は「'+tree.op+'」の演算で組み立てられています。';
  else summary='関数を含まない数式です。';
  const treeLines=[];
  (function draw(n,depth){const pad='　'.repeat(depth);
    if(n.type==='func'){treeLines.push(pad+n.name+'（'+(DICT55[n.name]?DICT55[n.name][0]:'未対応の関数')+'）');
      n.args.forEach(a=>draw(a,depth+1));}
    else if(n.type==='op'){treeLines.push(pad+'演算 '+n.op);n.args.forEach(a=>draw(a,depth+1));}
    else treeLines.push(pad+show55(n));})(tree,0);
  const argRows=[];
  for(const f of funcs){const d=DICT55[f.name];
    f.args.forEach((a,idx)=>argRows.push([escH(f.name),String(idx+1),
      escH(d&&d[idx+1]?d[idx+1]:'（辞書に説明がありません）'),escH(show55(a))]));}
  $('r').innerHTML='<p>'+escH(summary)+'</p><h3>構造</h3><pre>'+escH(treeLines.join('\n'))+'</pre>'
    +(argRows.length?'<h3>引数の意味</h3>'+tbl(['関数','何番目','役割','入力値'],argRows):'')
    +(unknown.length?'<p>未対応の関数：'+escH([...new Set(unknown)].join('、'))
      +'（意味は推測せず表示しません）</p>':'');
}
"""
        return calc_site(ctx, site, "Excel・スプレッドシートの数式を日本語で読み解く",
                         "数式を貼ると、全体の意味・入れ子の構造・各引数の役割を日本語で表示",
                         "他人のシートの数式や、拾ってきた数式の意味を確認するためのページです。"
                         "数式の計算や修正は行わず、意味の説明だけをします。辞書にない関数は「未対応」と表示し、推測で説明しません。",
                         form, "r",
                         "初期表示の =IFERROR(VLOOKUP(A2,Data!A:C,3,FALSE),\"\") は、"
                         "「DataシートのA:CでA2を探し、3列目の値を返し、見つからなければ空文字にする」式として読み解かれます。",
                         ["対応関数は辞書に登録した約50件です。配列定数 {1,2} や構造化参照を含む数式は正しく読めない場合があります。",
                          "引数の区切りはカンマとセミコロンの両方を受け付けます。",
                          "出典：各関数の意味は一般的な表計算ソフトの関数仕様によります。版による違いは公式ヘルプを確認してください。"], js)
    add("formula-to-japanese", "関数の翻訳", "数式の意味・構造・引数の役割を日本語で表示",
        "自前の関数辞書と構文解析", "辞書にない関数は未対応と表示します。", build_formula_jp)

    # 56 formula-maker ------------------------------------------------------
    def build_formula_maker(site):
        recipes = [("sumif", "条件に合う金額だけ合計する（SUMIF）"),
                   ("countif", "条件に合う件数を数える（COUNTIF）"),
                   ("averageif", "条件に合うものだけ平均する（AVERAGEIF）"),
                   ("sumifs", "2つの条件に合う金額だけ合計する（SUMIFS）"),
                   ("countifs", "2つの条件に合う件数を数える（COUNTIFS）"),
                   ("vlookup", "コードから名前などを引く（VLOOKUP）"),
                   ("xlookup", "コードから名前などを引く（XLOOKUP）"),
                   ("indexmatch", "コードから名前などを引く（INDEX＋MATCH）"),
                   ("if", "条件で表示を分ける（IF）"),
                   ("iferror", "エラーなら空欄にする（IFERROR）"),
                   ("textdate", "日付を指定の書式の文字にする（TEXT）"),
                   ("unique", "重複を取り除いた一覧を作る（UNIQUE）")]
        form = (sel("recipe", "やりたいこと（定型レシピ）", recipes, "sumif")
                + txt("rng1", "範囲1（条件を見る範囲／探す表／対象セル）", "A:A", 24)
                + txt("cond", "条件・探す値（文字はそのまま、セル参照も可）", "東京", 24)
                + txt("rng2", "範囲2（合計・平均する範囲／返す列の範囲）", "B:B", 24)
                + txt("cond2", "2つ目の条件（SUMIFS・COUNTIFS用）", "完了", 24)
                + txt("rng3", "範囲3（2つ目の条件を見る範囲）", "C:C", 24)
                + sel("app", "使うアプリ", [("excel", "Excel"), ("sheets", "Googleスプレッドシート")], "excel")
                + btn("run56", "関数を作る"))
        js = JS_HEAD + r"""
function condArg(v){
  v=v.trim();
  if(/^(\$?[A-Za-z]{1,3}\$?\d+|\d+(\.\d+)?|TRUE|FALSE)$/i.test(v))return v;
  if(/^[<>=]/.test(v))return '"'+v.replace(/"/g,'""')+'"';
  return '"'+v.replace(/"/g,'""')+'"';}
function run56(){
  const r1=$('rng1').value.trim()||'A:A',r2=$('rng2').value.trim()||'B:B',
        r3=$('rng3').value.trim()||'C:C',c=condArg($('cond').value||'条件'),
        c2=condArg($('cond2').value||'条件2'),kind=$('recipe').value;
  let f='',read='',caution='貼った後は、自分の表の数件で結果が合うか確かめてください。';
  if(kind==='sumif'){f='=SUMIF('+r1+','+c+','+r2+')';
    read=r1+' が '+c+' に合う行について、'+r2+' を合計します。';}
  else if(kind==='countif'){f='=COUNTIF('+r1+','+c+')';
    read=r1+' の中で '+c+' に合うセルの個数を数えます。';}
  else if(kind==='averageif'){f='=AVERAGEIF('+r1+','+c+','+r2+')';
    read=r1+' が '+c+' に合う行について、'+r2+' を平均します。合う行がないとエラーになります。';}
  else if(kind==='sumifs'){f='=SUMIFS('+r2+','+r1+','+c+','+r3+','+c2+')';
    read=r1+' が '+c+'、かつ '+r3+' が '+c2+' の行について、'+r2+' を合計します。';}
  else if(kind==='countifs'){f='=COUNTIFS('+r1+','+c+','+r3+','+c2+')';
    read=r1+' が '+c+'、かつ '+r3+' が '+c2+' の行の件数を数えます。';}
  else if(kind==='vlookup'){f='=VLOOKUP('+c+','+r1+':'+r2+',2,FALSE)';
    read='表 '+r1+':'+r2+' の左端の列で '+c+' を探し、同じ行の2列目の値を返します。';
    caution='範囲1には表の左端の列、範囲2には返したい列を指定してください。探す列は表の左端にある必要があります。';}
  else if(kind==='xlookup'){f='=XLOOKUP('+c+','+r1+','+r2+',"見つかりません")';
    read=r1+' で '+c+' を探し、同じ位置の '+r2+' の値を返します。見つからない場合は「見つかりません」と表示します。';
    caution='XLOOKUPは新しい版のExcelとGoogleスプレッドシートで使えます。古いExcelではエラーになるため、その場合はVLOOKUPかINDEX＋MATCHを使ってください。';}
  else if(kind==='indexmatch'){f='=INDEX('+r2+',MATCH('+c+','+r1+',0))';
    read=r1+' で '+c+' が何番目にあるかを求め、'+r2+' の同じ位置の値を返します。';}
  else if(kind==='if'){f='=IF('+r1+'='+c+',"一致","不一致")';
    read=r1+' が '+c+' と同じなら「一致」、違うなら「不一致」と表示します。表示する文字は書き換えてください。';}
  else if(kind==='iferror'){f='=IFERROR('+r1+',"")';
    read='範囲1に元の数式（先頭の = を除く）を入れると、エラーになったとき空欄を表示します。';}
  else if(kind==='textdate'){f='=TEXT('+r1+',"yyyy/mm/dd")';
    read=r1+' の日付を 2026/01/02 のような文字列にします。結果は文字になるため、日付としての計算には使えません。';}
  else if(kind==='unique'){f='=UNIQUE('+r1+')';
    read=r1+' から重複を取り除いた一覧を、下のセルへ広げて表示します。';
    caution='UNIQUEは新しい版のExcelとGoogleスプレッドシートで使えます。広がる先のセルが空いている必要があります。';}
  $('r').innerHTML=outBox('out56','作った関数（シートに貼れます）',f,2)
    +'<p>読み方：'+escH(read)+'</p><p>注意：'+escH(caution)+'</p>';
}
"""
        return calc_site(ctx, site, "やりたいことから表計算の関数を作る",
                         "定型レシピと範囲・条件を選ぶと、シートに貼れる関数と読み方を表示",
                         "「条件に合う金額だけ合計したい」のような定型のやりたいことを選び、範囲と条件を入れると、"
                         "Excel・Googleスプレッドシートに貼れる関数1本と、その読み方を返します。"
                         "自由な文章から関数を作る機能はこのページにはありません。定型レシピ12件からの選択式です。",
                         form, "r",
                         "初期表示（SUMIF、範囲1=A:A、条件=東京、範囲2=B:B）では =SUMIF(A:A,\"東京\",B:B) が作られ、"
                         "A列が「東京」の行のB列の合計を意味します。",
                         ["条件が文字の場合は自動で引用符を付けます。セル参照（A2など）や数値はそのまま使います。",
                          "「>=1000」のような比較の条件も入れられます。",
                          "生成した関数が目的に合うかは、自分の表の数件で確かめてください。このページは正しさを保証しません。"], js)
    add("formula-maker", "関数メーカー", "定型レシピからシートに貼れる関数を作る",
        "自前の定型レシピ12件", "自由文からの生成はありません。選択式です。", build_formula_maker)

    # 57 meibo-nayose -------------------------------------------------------
    def build_nayose(site):
        sample = "名前\t電話\n株式会社ABC商事\t03-1111-2222\n(株)ａｂｃ商事\t0311112222\n髙橋 健\t090-0000-0001\n高橋健\t09000000001\n鈴木 花\t090-0000-0002"
        form = (ta("src", "名簿を貼り付け（見出し行つき。CSV・タブ区切り）", sample)
                + txt("namecol", "名前の列の見出し", "名前", 16)
                + sel("kind", "種別", [("company", "会社名"), ("person", "人名")], "company")
                + sel("thr", "敏感さ", [("0.80", "ゆるめ（0.80）"), ("0.85", "ふつう（0.85）"),
                      ("0.92", "きびしめ（0.92）")], "0.85")
                + btn("run57", "似た名前を探す"))
        js = JS_HEAD + r"""
const OLD57={'髙':'高','﨑':'崎','嵜':'崎','濱':'浜','邊':'辺','邉':'辺','齊':'斉','齋':'斎',
 '龍':'竜','櫻':'桜','澤':'沢','廣':'広','國':'国','會':'会','榮':'栄','條':'条','乘':'乗'};
function norm57(s,kind){
  let t=normNFKC(s).toLowerCase().replace(/[\s　・,，.。\-ー―]/g,'');
  t=[...t].map(c=>OLD57[c]||c).join('');
  if(kind==='company')t=t.replace(/\(株\)|（株）|株式会社/g,'')
    .replace(/\(有\)|（有）|有限会社/g,'').replace(/\(合\)|合同会社/g,'');
  return t;}
function sim57(a,b){
  if(!a||!b)return 0;if(a===b)return 1;
  const grams=s=>{const g=new Set();for(let i=0;i<s.length-1;i++)g.add(s.slice(i,i+2));
    if(s.length===1)g.add(s);return g;};
  const ga=grams(a),gb=grams(b);let hit=0;
  for(const g of ga)if(gb.has(g))hit++;
  return 2*hit/(ga.size+gb.size);}
function run57(){
  const rows=parseTable($('src').value);
  if(rows.length<2){$('r').textContent='見出し行とデータ行を貼ってください。';return;}
  const head=rows[0],ni=head.indexOf($('namecol').value.trim());
  if(ni<0){$('r').textContent='名前の列の見出しが見つかりません。';return;}
  const kind=$('kind').value,thr=parseFloat($('thr').value),data=rows.slice(1);
  const norms=data.map(r=>norm57(r[ni]||'',kind));
  const parent=data.map((_,i)=>i);
  const find=x=>parent[x]===x?x:(parent[x]=find(parent[x]));
  const pairs=[];
  for(let i=0;i<data.length;i++)for(let j=i+1;j<data.length;j++){
    const s=sim57(norms[i],norms[j]);
    if(s>=thr&&norms[i]){pairs.push([i,j,s]);
      parent[find(i)]=find(j);}}
  const groups=new Map();
  data.forEach((_,i)=>{const root=find(i);
    if(!groups.has(root))groups.set(root,[]);groups.get(root).push(i);});
  const multi=[...groups.values()].filter(g=>g.length>1);
  const gid=new Map();multi.forEach((g,idx)=>g.forEach(i=>gid.set(i,'G'+String(idx+1).padStart(3,'0'))));
  const groupRows=multi.map((g,idx)=>['G'+String(idx+1).padStart(3,'0'),
    escH(g.map(i=>(i+1)+'行目「'+(data[i][ni]||'')+'」').join(' ／ ')),
    escH(g.map(i=>norms[i]).join(' ／ '))]);
  const out=[head.concat(['グループID','判定']).join('\t')].concat(
    data.map((r,i)=>r.concat([gid.get(i)||'',gid.has(i)?'似ている候補':'']).join('\t'))).join('\n');
  $('r').innerHTML='<p>似ている候補のグループ '+multi.length+'件（類似度 '+thr+' 以上）。'
    +'自動では削除・統合しません。同じ人・会社かどうかは内容を見て判断してください。</p>'
    +(groupRows.length?tbl(['グループID','行と元の表記','そろえた後の表記'],groupRows)
      :'<p>候補は見つかりませんでした。</p>')
    +outBox('out57','元の全行＋グループID（タブ区切り）',out,8);
}
"""
        return calc_site(ctx, site, "名簿の中で表記が違う同じ人・会社を探す",
                         "名簿を貼ると、表記ゆれで重なっている候補をグループにして表示",
                         "「株式会社ABC商事」と「(株)ａｂｃ商事」、「髙橋 健」と「高橋健」のように、"
                         "表記が違う同じ人・会社を見つけ、グループにまとめて確認できます。"
                         "自動で削除・上書きはせず、元の行は全部残してグループIDを付けます。",
                         form, "r",
                         "初期表示では「株式会社ABC商事」と「(株)ａｂｃ商事」、「髙橋 健」と「高橋健」が"
                         "それぞれ同じグループの候補になります。電話番号は判定に使いません。",
                         ["そろえ方：全角半角・英字の大小・空白・長音符をそろえ、旧字体の一部（髙→高など）を置き換え、会社名では法人格を取り除きます。",
                          "類似度は2文字の組み合わせの重なり具合（Dice係数）で、式は 2×共通の組み合わせ数÷（両方の組み合わせ数の合計）です。",
                          "漢字とフリガナの読み違いは判定できません。別人・別会社を同じ候補に入れることがあるため、統合前に内容を確認してください。"], js)
    add("meibo-nayose", "名簿の名寄せ", "表記ゆれで重なる名簿の候補をグループ化",
        "自前の正規化ルールと類似度計算（ページ内に表示）",
        "候補の提示までで、自動統合はしません。", build_nayose)

    # 58 outlier-missing-check ----------------------------------------------
    def build_outlier(site):
        sample = ("商品\t売上\t担当\nりんご\t10\t佐藤\nみかん\t11\t鈴木\nぶどう\t12\t佐藤\n"
                  "もも\t13\t\n梨\t12\t高橋\nかき\t11\t鈴木\nすいか\t100\t佐藤\nメロン\tなし\t高橋")
        form = (ta("src", "表を貼り付け（見出し行つき。CSV・タブ区切り）", sample)
                + sel("strict", "外れ値のきびしさ", [("1.5", "ふつう（四分位範囲の1.5倍）"),
                      ("3", "ゆるい（四分位範囲の3倍）")], "1.5")
                + btn("run58", "クセを探す"))
        js = JS_HEAD + r"""
function run58(){
  const rows=parseTable($('src').value);
  if(rows.length<2){$('r').textContent='見出し行とデータ行を貼ってください。';return;}
  const head=rows[0],data=rows.slice(1),k=parseFloat($('strict').value);
  const MISSING=new Set(['','-','―','N/A','n/a','なし','不明','null','NULL']);
  const colRows=[],issues=[];
  head.forEach((h,c)=>{
    const vals=data.map(r=>r[c]||'');
    const missing=vals.filter(v=>MISSING.has(v.trim())).length;
    const nums=[],nonNum=[];
    vals.forEach((v,i)=>{if(MISSING.has(v.trim()))return;
      const n=parseFloat(normNFKC(v).replace(/[,，円%]/g,''));
      if(isFinite(n)&&/^[-+0-9.,，円%\s]+$/.test(normNFKC(v)))nums.push([i,n]);
      else nonNum.push([i,v]);});
    const isNumCol=nums.length>0&&nums.length>=nonNum.length;
    let stats='—';
    if(isNumCol){const a=nums.map(x=>x[1]);
      stats='最小 '+fmt(Math.min(...a))+'／中央値 '+fmt(median(a))+'／最大 '+fmt(Math.max(...a));
      const q1=quantile(a,0.25),q3=quantile(a,0.75),iqr=q3-q1;
      if(iqr>0)for(const [i,n] of nums)
        if(n<q1-k*iqr||n>q3+k*iqr)
          issues.push(['外れ値の候補',escH(h),String(i+2)+'行目',escH(String(n)),
            '目安の範囲 '+fmt(q1-k*iqr)+'〜'+fmt(q3+k*iqr)+' の外です']);
      for(const [i,v] of nonNum)
        issues.push(['数値の列に文字',escH(h),String(i+2)+'行目',escH(v),'数値として読めません']);}
    if(missing)issues.push(['欠け',escH(h),'—',missing+'件',
      '空欄・「なし」など（'+fmt(missing/data.length*100,1)+'%）']);
    const variant=new Map();
    vals.forEach(v=>{const key=normNFKC(v).trim().toLowerCase();
      if(!variant.has(key))variant.set(key,new Set());variant.get(key).add(v);});
    for(const [key,set] of variant)if(set.size>1&&key!=='')
      issues.push(['表記ゆれ',escH(h),'—',escH([...set].join(' / ')),'全角半角・空白・大小の違い']);
    colRows.push([escH(h),isNumCol?'数値':'文字',String(missing),
      String(new Set(vals).size),stats]);});
  const seen=new Map();let dup=0;
  data.forEach((r,i)=>{const key=r.join('\t');
    if(seen.has(key)){dup++;issues.push(['重複行','—',String(i+2)+'行目',
      escH(r.join(' / ')),(seen.get(key)+2)+'行目と同じ内容です']);}
    else seen.set(key,i);});
  $('r').innerHTML='<p>'+data.length+'行×'+head.length+'列を調べ、気になる点 '+issues.length
    +'件が見つかりました。直すツールではなく、見つけて知らせるツールです。元データは書き換えません。</p>'
    +'<h3>列ごとの様子</h3>'+tbl(['列名','種類','欠け件数','異なる値の数','最小／中央値／最大'],colRows)
    +'<h3>気になる点</h3>'+(issues.length?tbl(['種類','列名','場所','値','理由'],issues)
      :'<p>気になる点は見つかりませんでした。</p>');
}
"""
        return calc_site(ctx, site, "表の欠け・外れ値・表記ゆれを探す",
                         "表を貼ると、欠け・外れ値・表記ゆれ・重複を場所つきで一覧にする",
                         "コピーした表やCSVを貼ると、欠け（空欄・「なし」など）、数値の外れ値、数値の列に混ざった文字、"
                         "表記ゆれ、重複行を探して場所つきで一覧にします。判定は「疑わしい」までで、間違いとは断定しません。",
                         form, "r",
                         "初期表示の売上列（10,11,12,13,12,11,100）は第1四分位11・第3四分位12.5で、"
                         "目安の上限は12.5＋1.5×1.5＝14.75のため、100が外れ値の候補になります。欠けは担当列1件と売上列1件です。",
                         ["外れ値の式：目安の範囲は「第1四分位−k×四分位範囲」から「第3四分位＋k×四分位範囲」まで（kは選んだきびしさ）。範囲の外を候補として出します。",
                          "欠けとみなす値：空欄、-、N/A、なし、不明、null。",
                          "日付の不正や、列数がずれた行の検査はこのページでは行いません。"], js)
    add("outlier-missing-check", "データのクセ発見", "表の欠け・外れ値・表記ゆれ・重複を探す",
        "自前の統計判定（四分位範囲の式をページ内に表示）",
        "疑わしい点の提示までで、間違いとは断定しません。", build_outlier)

    # 59 graph-chooser ------------------------------------------------------
    def build_graph(site):
        sample = "月\t売上\n1月\t80\n2月\t85\n3月\t110\n4月\t100\n5月\t95\n6月\t120"
        form = (ta("src", "表を貼り付け（見出し行つき。1列目=項目・日付、2列目=数値）", sample, 7)
                + sel("purpose", "何を伝えたいか", [("auto", "おまかせ"), ("trend", "推移を見せたい"),
                      ("compare", "大きさを比べたい"), ("share", "割合を見せたい"),
                      ("relation", "関係を見たい（2列とも数値）")], "auto")
                + btn("run59", "グラフを選んで描く"))
        js = JS_HEAD + r"""
function svgBars59(labels,vals,color){
  const W=640,H=320,pad=50,max=Math.max(...vals,0),min=Math.min(...vals,0);
  const bw=(W-pad*2)/vals.length,zeroY=pad+(H-pad*2)*(max/(max-min||1));
  let s='<svg viewBox="0 0 '+W+' '+H+'" style="width:100%;max-width:640px" role="img">';
  s+='<line x1="'+pad+'" y1="'+zeroY+'" x2="'+(W-pad)+'" y2="'+zeroY+'" stroke="#888"/>';
  vals.forEach((v,i)=>{const h=(H-pad*2)*Math.abs(v)/(max-min||1);
    const y=v>=0?zeroY-h:zeroY;
    s+='<rect x="'+(pad+i*bw+4)+'" y="'+y+'" width="'+(bw-8)+'" height="'+h+'" fill="'+color+'"/>'
      +'<text x="'+(pad+i*bw+bw/2)+'" y="'+(H-18)+'" text-anchor="middle" font-size="12">'+escH(labels[i])+'</text>'
      +'<text x="'+(pad+i*bw+bw/2)+'" y="'+(v>=0?y-4:y+h+14)+'" text-anchor="middle" font-size="12">'+fmt(v)+'</text>';});
  return s+'</svg>';}
function svgLine59(labels,vals){
  const W=640,H=320,pad=50,max=Math.max(...vals),min=Math.min(...vals);
  const span=(max-min)||1,x=i=>pad+i*(W-pad*2)/Math.max(vals.length-1,1),
        y=v=>pad+(H-pad*2)*(1-(v-min)/span);
  let s='<svg viewBox="0 0 '+W+' '+H+'" style="width:100%;max-width:640px" role="img">';
  s+='<polyline fill="none" stroke="#2563eb" stroke-width="2.5" points="'
    +vals.map((v,i)=>x(i)+','+y(v)).join(' ')+'"/>';
  vals.forEach((v,i)=>{s+='<circle cx="'+x(i)+'" cy="'+y(v)+'" r="4" fill="#2563eb"/>'
    +'<text x="'+x(i)+'" y="'+(H-18)+'" text-anchor="middle" font-size="12">'+escH(labels[i])+'</text>'
    +'<text x="'+x(i)+'" y="'+(y(v)-10)+'" text-anchor="middle" font-size="12">'+fmt(v)+'</text>';});
  return s+'</svg>';}
function svgPie59(labels,vals){
  const total=vals.reduce((a,b)=>a+b,0),colors=['#2563eb','#f59e0b','#10b981','#ef4444','#8b5cf6','#06b6d4','#f97316','#84cc16'];
  let ang=-Math.PI/2,s='<svg viewBox="0 0 640 320" style="width:100%;max-width:640px" role="img">';
  vals.forEach((v,i)=>{const a2=ang+v/total*Math.PI*2,cx=170,cy=160,r=130;
    const x1=cx+r*Math.cos(ang),y1=cy+r*Math.sin(ang),x2=cx+r*Math.cos(a2),y2=cy+r*Math.sin(a2);
    s+='<path d="M'+cx+','+cy+' L'+x1+','+y1+' A'+r+','+r+' 0 '+(a2-ang>Math.PI?1:0)+' 1 '+x2+','+y2+' Z" fill="'+colors[i%8]+'"/>'
      +'<text x="340" y="'+(50+i*28)+'" font-size="14" fill="'+colors[i%8]+'">■</text>'
      +'<text x="362" y="'+(50+i*28)+'" font-size="14">'+escH(labels[i])+' '+fmt(v/total*100,1)+'%</text>';
    ang=a2;});
  return s+'</svg>';}
function svgScatter59(xs,ys){
  const W=640,H=320,pad=50,xmax=Math.max(...xs),xmin=Math.min(...xs),
        ymax=Math.max(...ys),ymin=Math.min(...ys);
  const X=v=>pad+(W-pad*2)*(v-xmin)/((xmax-xmin)||1),
        Y=v=>H-pad-(H-pad*2)*(v-ymin)/((ymax-ymin)||1);
  let s='<svg viewBox="0 0 '+W+' '+H+'" style="width:100%;max-width:640px" role="img">'
    +'<line x1="'+pad+'" y1="'+(H-pad)+'" x2="'+(W-pad)+'" y2="'+(H-pad)+'" stroke="#888"/>'
    +'<line x1="'+pad+'" y1="'+pad+'" x2="'+pad+'" y2="'+(H-pad)+'" stroke="#888"/>';
  xs.forEach((v,i)=>{s+='<circle cx="'+X(v)+'" cy="'+Y(ys[i])+'" r="5" fill="#2563eb" fill-opacity="0.7"/>';});
  return s+'</svg>';}
function run59(){
  const rows=parseTable($('src').value);
  if(rows.length<3){$('r').textContent='見出し行と2行以上のデータを貼ってください。';return;}
  const data=rows.slice(1,201),purpose=$('purpose').value;
  const labels=data.map(r=>r[0]||''),vals=data.map(r=>parseFloat(normNFKC(r[1]||'').replace(/[,，]/g,'')));
  const xs=data.map(r=>parseFloat(normNFKC(r[0]||'').replace(/[,，]/g,'')));
  if(vals.some(v=>!isFinite(v))){$('r').textContent='2列目に数値でない値があります。数値の列を2列目にしてください。';return;}
  const dateLike=labels.every(l=>/^\d{4}[-/]\d{1,2}([-/]\d{1,2})?$|^\d{1,2}月$/.test(l.trim()));
  let kind,reason,warn='';
  if(purpose==='relation'&&xs.every(v=>isFinite(v))){kind='scatter';
    reason='2つの数値の関係を見るため、散布図を選びました。';}
  else if(purpose==='share'||(purpose==='auto'&&vals.every(v=>v>=0)&&labels.length<=6
      &&Math.abs(vals.reduce((a,b)=>a+b,0)-100)<1)){kind='pie';
    reason='全体に対する割合を見せるため、円グラフを選びました。';
    if(labels.length>6)warn='項目が7つ以上ある円グラフは比べにくくなります。棒グラフも検討してください。';
    if(vals.some(v=>v<0)){kind='bar';reason='負の値があるため円グラフは使えず、棒グラフを選びました。';}}
  else if(purpose==='trend'||(purpose==='auto'&&dateLike)){kind='line';
    reason='時間の流れに沿った推移を見せるため、折れ線グラフを選びました。';}
  else{kind='bar';reason='項目ごとの大きさを比べるため、棒グラフを選びました。';}
  const name={bar:'棒グラフ',line:'折れ線グラフ',pie:'円グラフ',scatter:'散布図'}[kind];
  const svg=kind==='bar'?svgBars59(labels,vals,'#2563eb')
    :kind==='line'?svgLine59(labels,vals)
    :kind==='pie'?svgPie59(labels,vals):svgScatter59(xs,vals);
  $('r').innerHTML='<p>第1候補は<strong>'+name+'</strong>です。'+escH(reason)+'</p>'
    +(warn?'<p>'+escH(warn)+'</p>':'')+svg
    +tbl([escH(rows[0][0]||'項目'),escH(rows[0][1]||'値')],
      data.map((r,i)=>[escH(labels[i]),fmt(vals[i])]));
}
"""
        return calc_site(ctx, site, "表の形に合うグラフを選んで描く",
                         "表を貼ると、棒・折れ線・円・散布図から合うグラフを理由つきで描く",
                         "表を貼ると、列の形と「何を伝えたいか」から、伝わりやすいグラフの候補を理由つきで描きます。"
                         "候補は1つだけ出すため、目的に合わない場合は「何を伝えたいか」を変えて描き直してください。",
                         form, "r",
                         "初期表示の月別売上（1月80〜6月120）は、1列目が月のため折れ線グラフが選ばれます。"
                         "「割合を見せたい」を選ぶと円グラフに切り替わります。",
                         ["判定の目安：日付・月の列は折れ線、項目の比較は棒、合計が100前後で6項目以下は円、2列とも数値で関係を見たい場合は散布図。",
                          "数値の列は2列目だけを使います。複数系列の積み上げ棒や2軸グラフはこのページでは描きません。",
                          "グラフは自前のSVG描画です。画像として保存したい場合は画面のスクリーンショットを使ってください。"], js)
    add("graph-chooser", "グラフ自動選び", "表の形に合うグラフを理由つきで描く",
        "自前の判定ルールとSVG描画（ページ内に表示）",
        "候補は1つだけ表示します。目的を変えて切り替えられます。", build_graph)

    # 60 unused-columns-sheets ----------------------------------------------
    def build_unused(site):
        sample = ("ID\t名前\t旧コード\t備考\t区分\n001\tりんご\t\t\t果物\n002\tみかん\t\t\t果物\n"
                  "003\tぶどう\tX1\t\t果物\n004\tもも\t\t\t果物")
        form = (ta("src", "シートの表を貼り付け（見出し行つき。1シート分）", sample)
                + sel("thr", "「ほぼ空」とみなす空欄率", [("95", "95%以上"), ("90", "90%以上"),
                      ("50", "50%以上")], "95")
                + ta("formulas", "数式の一覧（任意。使っている列の見出しが含まれるか調べます）", "", 3)
                + btn("run60", "整理候補を探す"))
        js = JS_HEAD + r"""
function run60(){
  const rows=parseTable($('src').value);
  if(rows.length<2){$('r').textContent='見出し行とデータ行を貼ってください。';return;}
  const head=rows[0],data=rows.slice(1),thr=parseFloat($('thr').value);
  const formulas=$('formulas').value;
  const cols=head.map((h,c)=>data.map(r=>r[c]||''));
  const out=[];
  head.forEach((h,c)=>{
    const vals=cols[c],empty=vals.filter(v=>v.trim()==='').length;
    const rate=empty/data.length*100,distinct=new Set(vals).size;
    const reasons=[];let judge='—';
    if(rate>=thr){judge='整理候補';reasons.push('空欄率 '+fmt(rate,1)+'%');}
    if(distinct===1&&data.length>1){judge='整理候補';
      reasons.push('値が1種類だけ（「'+(vals[0]||'空欄')+'」）');}
    const dupOf=cols.findIndex((other,j)=>j<c&&other.join('\t')===vals.join('\t'));
    if(dupOf>=0){judge='整理候補';reasons.push('「'+head[dupOf]+'」列と中身が同じ');}
    const ref=formulas?(formulas.includes(h)?'数式一覧に名前あり':'数式一覧に名前なし'):'未確認';
    out.push([escH(h),judge,escH(reasons.join('；')||'—'),fmt(rate,1)+'%',String(distinct),escH(ref)]);});
  const cand=out.filter(r=>r[1]==='整理候補').length;
  $('r').innerHTML='<p>'+data.length+'行×'+head.length+'列のうち、整理候補の列は '+cand
    +'件です。「使われていない」と断定はできないため、根拠を見て削除するかどうか判断してください。'
    +'ファイルや表は書き換えません。</p>'
    +tbl(['列の見出し','判定','根拠','空欄率','異なる値の数','数式からの参照'],out)
    +outBox('out60','結果（タブ区切り）',
      '列の見出し\t判定\t根拠\t空欄率\t異なる値の数\t数式からの参照\n'
      +out.map(r=>r.map(c=>c.replace(/<[^>]+>/g,'')).join('\t')).join('\n'),6);
}
"""
        return calc_site(ctx, site, "使われていなさそうな列を探す",
                         "シートの表を貼ると、ほぼ空・値が1種類・重複した列を根拠つきで表示",
                         "シートの表を貼ると、使われていなさそうな列を根拠つきの一覧にします。ファイルは書き換えず、"
                         "削除の判断は利用者が行います。Excelファイルそのものや複数タブは読めないため、シートごとに表を貼ってください。",
                         form, "r",
                         "初期表示では「旧コード」列は空欄率75%、「備考」列は空欄率100%、「区分」列は値が「果物」の1種類だけです。"
                         "空欄率の目安を50%以上にすると、旧コード・備考・区分の3列が整理候補になります。",
                         ["整理候補の根拠は、空欄率が目安以上、値が1種類だけ、別の列と中身が同じ、の3つです。",
                          "数式からの参照は、貼った数式の一覧に列の見出しの文字が含まれるかだけを調べます。列記号（A列など）の参照は判定しません。",
                          "できないこと：Excelファイルの直接読み取り、タブ同士の参照判定、Googleスプレッドシート本体の読み取り。"], js)
    add("unused-columns-sheets", "シート整理", "ほぼ空・単一値・重複した列を根拠つきで表示",
        "自前の判定ルール（ページ内に表示）",
        "整理候補の提示までで、削除はしません。", build_unused)

    # 61 weekly-numbers-reader ----------------------------------------------
    def build_weekly(site):
        sample = ("週\tセッション\tCV\t広告費\n2026-11-30\t9000\t108\t450000\n"
                  "2026-12-07\t9500\t114\t460000\n2026-12-14\t10000\t120\t500000\n"
                  "2026-12-21\t12000\t150\t650000")
        form = (ta("src", "週ごとの表を貼り付け（1行目は見出し、1列目は週のラベル）", sample, 7)
                + sel("latest", "新しい週の行", [("last", "最後の行"), ("first", "最初の行")], "last")
                + txt("memo", "施策メモ（任意。結果にそのまま添えます）", "", 40)
                + btn("run61", "読み解く"))
        js = JS_HEAD + r"""
function run61(){
  const rows=parseTable($('src').value);
  if(rows.length<4){$('r').textContent='見出し行と3週以上のデータを貼ってください。';return;}
  const head=rows[0];let data=rows.slice(1);
  if($('latest').value==='first')data=[...data].reverse();
  const metrics=head.slice(1,11),rowsOut=[],flags=[];
  metrics.forEach((name,mi)=>{
    const vals=data.map(r=>parseFloat(normNFKC(r[mi+1]||'').replace(/[,，円%]/g,'')));
    if(vals.some(v=>!isFinite(v))){rowsOut.push([escH(name),'数値でない値があります','','','','—']);return;}
    const latest=vals[vals.length-1],prev=vals[vals.length-2];
    const prior=vals.slice(0,-1),avg=prior.reduce((a,b)=>a+b,0)/prior.length;
    const wow=prev!==0?(latest/prev-1)*100:NaN;
    const vsAvg=avg!==0?(latest/avg-1)*100:NaN;
    const flag=Math.abs(wow)>=10||Math.abs(vsAvg)>=15;
    if(flag)flags.push({name:name,wow:wow,vsAvg:vsAvg});
    rowsOut.push([escH(name),fmt(latest),fmt(prev),
      (wow>=0?'+':'')+fmt(wow,1)+'%',(vsAvg>=0?'+':'')+fmt(vsAvg,1)+'%',
      flag?'注目':'—']);});
  const hyps=[];
  for(const f of flags){
    hyps.push('「'+f.name+'」は前週比 '+(f.wow>=0?'+':'')+fmt(f.wow,1)
      +'%と動きが大きめです。流入経路・施策の開始日・計測の変更など、その週に変わったことがないか確かめてください。');}
  if(!flags.length)hyps.push('目安（前週比±10%以上、または直近平均との差±15%以上）に当たる指標はありませんでした。');
  const memo=$('memo').value.trim();
  $('r').innerHTML='<p>最新週（'+escH(data[data.length-1][0])+'）の読み解きです。'
    +'仮説であり、原因の断定はしません。</p>'
    +tbl(['指標','最新週','前週','前週比','直近平均との差','判定'],rowsOut)
    +'<h3>確かめ方の候補</h3><ul>'+hyps.map(h=>'<li>'+escH(h)+'</li>').join('')+'</ul>'
    +(memo?'<p>施策メモ：'+escH(memo)+'</p>':'')
    +'<p>式：前週比＝最新週÷前週−1、直近平均との差＝最新週÷（最新週を除く過去週の平均）−1。</p>';
}
"""
        return calc_site(ctx, site, "週ごとの数字の増減と注目指標を読み解く",
                         "週ごとの表を貼ると、前週比・直近平均との差と注目指標、確かめ方の候補を表示",
                         "週ごとの数字（セッション、CV、広告費など）を表のまま貼ると、前週比・直近平均との差と"
                         "「注目」指標の判定、確かめ方の候補を出します。仮説であり、原因の断定はしません。"
                         "文章を生成するAIは使わず、決まったルールだけで判定します。",
                         form, "r",
                         "初期表示では最新週のセッション12,000は前週比+20.0%、CV150は+25.0%、広告費650,000円は+30.0%で、"
                         "3指標とも「注目」になります。CV率は前週1.20%から最新週1.25%です（率は表の列として入れると同じ方法で比べられます）。",
                         ["「注目」の目安は、前週比の絶対値が10%以上、または直近平均との差の絶対値が15%以上です。目安は固定で、業種により合わない場合があります。",
                          "指標は最大10列まで読みます。率の指標は%の数値として入れてください。",
                          "できないこと：増減の原因の特定、施策の効果の判定、将来の予測。"], js)
    add("weekly-numbers-reader", "数字の読み解き", "週次表の前週比と注目指標、確かめ方を表示",
        "自前の判定ルールと式（ページ内に表示）",
        "原因の断定はしません。AIによる文章生成はありません。", build_weekly)

    # 62 ab-test-checker ----------------------------------------------------
    def build_ab(site):
        form = (txt("nameA", "案Aの名前（任意）", "案A", 16)
                + inp("nA", "案Aを見た人の数", 1000, "人")
                + inp("xA", "案Aの成果の数", 50, "件")
                + txt("nameB", "案Bの名前（任意）", "案B", 16)
                + inp("nB", "案Bを見た人の数", 1000, "人")
                + inp("xB", "案Bの成果の数", 70, "件")
                + btn("run62", "判定する"))
        js = JS_HEAD + r"""
function erf62(x){const t=1/(1+0.3275911*Math.abs(x));
  const y=1-((((1.061405429*t-1.453152027)*t+1.421413741)*t-0.284496736)*t+0.254829592)*t*Math.exp(-x*x);
  return x<0?-y:y;}
function run62(){
  const nA=Math.round(num('nA')),xA=Math.round(num('xA')),
        nB=Math.round(num('nB')),xB=Math.round(num('xB'));
  const nameA=$('nameA').value.trim()||'案A',nameB=$('nameB').value.trim()||'案B';
  if(nA<1||nB<1||xA<0||xB<0||xA>nA||xB>nB){
    $('r').textContent='人数と成果の数を確認してください（成果の数は見た人の数以下です）。';return;}
  const pA=xA/nA,pB=xB/nB,p=(xA+xB)/(nA+nB);
  const se=Math.sqrt(p*(1-p)*(1/nA+1/nB));
  const z=se>0?(pB-pA)/se:0;
  const pval=1-Math.abs(erf62(z/Math.SQRT2));
  const se2=Math.sqrt(pA*(1-pA)/nA+pB*(1-pB)/nB);
  const lo=(pB-pA-1.96*se2)*100,hi=(pB-pA+1.96*se2)*100;
  let verdict;
  if(pval<0.01)verdict='差がありそうです（偶然だけでは説明しにくい開きです）';
  else if(pval<0.05)verdict='差があるかもしれません（偶然の可能性は小さめです）';
  else if(pval<0.20)verdict='いまの数字だけでは判断できません（もう少し人数が要ります）';
  else verdict='いまの数字では差があるとは言えません';
  const per100=pval*100;
  const pText=pval<0.01?'100回中1回未満は、差がなくてもこのくらい開きます'
    :'100回同じ比較をして約'+Math.max(1,Math.round(per100))+'回は、差がなくてもこのくらい開きます';
  let extra='';
  if(pval>=0.05&&Math.abs(pB-pA)>0){
    const pb=(pA+pB)/2;
    const need=Math.ceil(Math.pow(1.96*Math.sqrt(2*pb*(1-pb))
      +0.84*Math.sqrt(pA*(1-pA)+pB*(1-pB)),2)/Math.pow(pB-pA,2));
    const more=Math.max(0,need-Math.min(nA,nB));
    extra='<p>いまの差の大きさのままなら、判定の目安として1案あたり約'+need.toLocaleString()
      +'人（少ない方の案であと約'+more.toLocaleString()+'人）が目安です。</p>';}
  $('r').innerHTML='<p><strong>'+escH(verdict)+'。</strong></p>'
    +tbl(['案','見た人の数','成果の数','成果率'],
      [[escH(nameA),nA.toLocaleString(),xA.toLocaleString(),fmt(pA*100)+' %'],
       [escH(nameB),nB.toLocaleString(),xB.toLocaleString(),fmt(pB*100)+' %']])
    +'<p>差は '+(pB>=pA?'+':'')+fmt((pB-pA)*100)+' ポイント'
    +(pA>0?'（相対では '+(pB>=pA?'+':'')+fmt((pB/pA-1)*100,1)+' %）':'')
    +'、差の95%信頼区間は '+fmt(lo)+' 〜 '+fmt(hi)+' ポイントです。</p>'
    +'<p>偶然で起きる確率の目安：'+escH(pText)+'（p値 約'+fmt(pval,3)+'）。</p>'+extra;
}
"""
        return calc_site(ctx, site, "ABテストの差が偶然かどうかを判定する",
                         "2つの案の人数と成果数を入れると、差が偶然のぶれで説明できるかを表示",
                         "2つの案の「見た人の数」と「成果の数」を入れると、差が偶然のぶれで説明できる範囲かを、"
                         "日常の言葉で答えます。判断できないときは、あと何人くらい必要かの目安も出します。",
                         form, "r",
                         "案A 1,000人中50件（5%）、案B 1,000人中70件（7%）の場合、差は+2.00ポイント、"
                         "p値は約0.06で、「いまの数字だけでは判断できません」となります。",
                         ["式：2つの割合の差を、合算した割合から求めた標準誤差で割ってz値を出し、両側のp値を求める正規近似です。z＝(pB−pA)÷√[p(1−p)(1/nA+1/nB)]、p＝(xA+xB)÷(nA+nB)。",
                          "95%信頼区間は (pB−pA) ± 1.96×√[pA(1−pA)/nA＋pB(1−pB)/nB] です。",
                          "成果の数が少ない（目安として各案5件未満）場合は近似の精度が下がります。途中で何度も判定を繰り返すと、偶然の差を差と誤る確率が上がります。"], js)
    add("ab-test-checker", "ABテスト判定", "2案の差が偶然のぶれかどうかを日常語で判定",
        "自前の統計計算（式をページ内に表示）",
        "確率での目安で、差の有無を断定しません。", build_ab)

    # 63 sample-size-calculator ---------------------------------------------
    def build_sample_size(site):
        form = (sel("mode", "比べるもの", [("prop", "割合（CV率・開封率など）"),
                      ("mean", "平均値（客単価・滞在秒数など）")], "prop")
                + inp("p1", "今の割合 p1（割合モード）", 5, "%")
                + inp("p2", "見分けたい改善後の割合 p2（割合モード）", 6, "%")
                + inp("d", "見分けたい平均の差 d（平均モード）", 500)
                + inp("s", "ばらつき・標準偏差 s（平均モード）", 2000)
                + sel("alpha", "有意水準 α", [("0.10", "10%"), ("0.05", "5%"), ("0.01", "1%")], "0.05")
                + sel("power", "検出力（差があるときに見分けられる確率）",
                      [("0.70", "70%"), ("0.80", "80%"), ("0.90", "90%"), ("0.95", "95%")], "0.80")
                + sel("sides", "検定の向き", [("two", "両側（良くも悪くも）"),
                      ("one", "片側（良くなる方だけ）")], "two")
                + inp("daily", "1日の訪問数（任意。必要日数を出します）", 2000, "人/日")
                + btn("run63", "必要人数を計算する"))
        js = JS_HEAD + r"""
function zInv63(p){ // Acklam approximation
  const a=[-3.969683028665376e+01,2.209460984245205e+02,-2.759285104469687e+02,
           1.383577518672690e+02,-3.066479806614716e+01,2.506628277459239e+00];
  const b=[-5.447609879822406e+01,1.615858368580409e+02,-1.556989798598866e+02,
           6.680131188771972e+01,-1.328068155288572e+01];
  const c=[-7.784894002430293e-03,-3.223964580411365e-01,-2.400758277161838e+00,
           -2.549732539343734e+00,4.374664141464968e+00,2.938163982698783e+00];
  const d=[7.784695709041462e-03,3.224671290700398e-01,2.445134137142996e+00,
           3.754408661907416e+00];
  const plow=0.02425,phigh=1-plow;let q,r;
  if(p<plow){q=Math.sqrt(-2*Math.log(p));
    return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/
           ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1);}
  if(p>phigh){q=Math.sqrt(-2*Math.log(1-p));
    return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/
            ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1);}
  q=p-0.5;r=q*q;
  return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q/
         (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1);}
function run63(){
  const alpha=parseFloat($('alpha').value),power=parseFloat($('power').value);
  const za=zInv63($('sides').value==='two'?1-alpha/2:1-alpha),zb=zInv63(power);
  let n,formula;
  if($('mode').value==='prop'){
    const p1=num('p1')/100,p2=num('p2')/100;
    if(p1<=0||p1>=1||p2<=0||p2>=1||p1===p2){
      $('r').textContent='割合は0より大きく100より小さい値で、p1とp2を違う値にしてください。';return;}
    const pb=(p1+p2)/2;
    n=Math.pow(za*Math.sqrt(2*pb*(1-pb))+zb*Math.sqrt(p1*(1-p1)+p2*(1-p2)),2)
      /Math.pow(p2-p1,2);
    formula='n ＝ [ zα√(2・p̄(1−p̄)) ＋ zβ√(p1(1−p1)＋p2(1−p2)) ]² ÷ (p2−p1)²'
      +'（p̄はp1とp2の平均）';
  }else{
    const d=Math.abs(num('d')),s=num('s');
    if(d<=0||s<=0){$('r').textContent='差dと標準偏差sは0より大きい値にしてください。';return;}
    n=2*Math.pow((za+zb)*s/d,2);
    formula='n ＝ 2 × [ (zα＋zβ) × s ÷ d ]²';
  }
  const per=Math.ceil(n),total=per*2,daily=num('daily');
  $('r').innerHTML='<p>1グループあたり <strong>'+per.toLocaleString()+'人</strong>'
    +'（2グループ合計 '+total.toLocaleString()+'人）が必要です。</p>'
    +(daily>0?'<p>1日 '+daily.toLocaleString()+'人を半々に振る前提では、約'
      +Math.ceil(total/daily)+'日かかります。</p>':'')
    +'<p>使った式：'+escH(formula)+'<br>zα＝'+fmt(za,3)+'、zβ＝'+fmt(zb,3)
    +'（有意水準 '+(alpha*100)+'%・検出力 '+(power*100)+'%・'
    +($('sides').value==='two'?'両側':'片側')+'）</p>';
}
"""
        return calc_site(ctx, site, "ABテストやアンケートの必要人数を計算する",
                         "見分けたい差・有意水準・検出力から、1グループあたりの必要人数を計算",
                         "「この差を見分けたい」とき、1グループあたり何人集めれば判定できるかを出します。"
                         "割合の比較と平均値の比較の2つのモードがあり、1日の訪問数を入れると必要日数も出ます。",
                         form, "r",
                         "割合モードで p1=5%、p2=6%、有意水準5%・検出力80%・両側の場合、"
                         "1グループあたり8,158人、合計16,316人です。1日2,000人なら約9日かかります。",
                         ["正規近似の標準式で計算し、人数は切り上げます。z値は標準正規分布の逆関数で求めます。",
                          "割合が0%や100%に近い場合、平均のばらつきが大きい場合は近似の精度が下がります。",
                          "検出力80%は「本当に差があるときに、判定で差ありと出る確率が80%」という意味です。"], js)
    add("sample-size-calculator", "必要人数の計算", "見分けたい差から必要人数と日数を計算",
        "自前の統計計算（式とz値をページ内に表示）",
        "正規近似による目安です。", build_sample_size)

    # 64 sales-goal-funnel --------------------------------------------------
    def build_goal(site):
        form = (inp("goal", "売上目標", 3000000, "円")
                + inp("price", "客単価（1成約あたりの売上）", 10000, "円")
                + inp("r1", "段階1の率（訪問→申込など）", 2, "%")
                + inp("r2", "段階2の率（申込→成約など）", 50, "%")
                + inp("r3", "段階3の率（使わない場合は空欄）", "", "%")
                + inp("r4", "段階4の率（使わない場合は空欄）", "", "%")
                + inp("buffer", "余裕（目標を少し多めに見る）", 0, "%")
                + inp("days", "期間（任意）", 30, "日")
                + inp("cpc", "クリック単価（任意。広告費の目安を出します）", "", "円")
                + btn("run64", "逆算する"))
        js = JS_HEAD + r"""
function run64(){
  const goal=num('goal'),price=num('price');
  if(goal<=0||price<=0){$('r').textContent='売上目標と客単価を入力してください。';return;}
  const rates=['r1','r2','r3','r4'].map(id=>$(id).value.trim())
    .filter(v=>v!=='').map(v=>parseFloat(v)/100);
  if(!rates.length||rates.some(r=>!(r>0)||r>1)){
    $('r').textContent='段階の率は0より大きく100以下の%で、1つ以上入力してください。';return;}
  const buffer=num('buffer')/100;
  function reverse(firstRate){
    let need=Math.ceil(goal*(1+buffer)/price);const stages=[need];
    const rs=rates.map((r,i)=>i===0?firstRate:r);
    for(let i=rs.length-1;i>=0;i--){need=Math.ceil(need/rs[i]);stages.unshift(need);}
    return stages;}
  const stages=reverse(rates[0]);
  const names=['必要な入口の数（訪問など）'];
  for(let i=1;i<stages.length-1;i++)names.push('段階'+i+'を通過した数');
  names.push('必要な成約数');
  const rows=stages.map((v,i)=>[escH(names[i]),v.toLocaleString()]);
  const days=num('days'),cpc=num('cpc');
  const sens=[0.8,1,1.2].map(k=>{
    const st=reverse(Math.min(rates[0]*k,1));
    return ['段階1の率が'+fmt(rates[0]*k*100)+' %の場合',st[0].toLocaleString()];});
  $('r').innerHTML=tbl(['項目','必要な数'],rows)
    +(days>0?'<p>入口は1日あたり約'+Math.ceil(stages[0]/days).toLocaleString()+'件です。</p>':'')
    +(cpc>0?'<p>広告費の目安：入口 '+stages[0].toLocaleString()+'件 × クリック単価 '
      +cpc.toLocaleString()+'円 ＝ 約'+Math.round(stages[0]*cpc).toLocaleString()+'円です。</p>':'')
    +'<h3>段階1の率が変わった場合の入口の数</h3>'+tbl(['場合','必要な入口の数'],sens);
}
"""
        return calc_site(ctx, site, "売上目標から必要な成約数・アクセス数を逆算する",
                         "売上目標・客単価・各段階の率から、必要な成約数と入口の数を逆算",
                         "売上目標から、必要な「成約数」「申込数」「アクセス数」を逆算します。"
                         "段階の率は最大4つまで入れられ、空欄の段階は飛ばします。",
                         form, "r",
                         "売上目標3,000,000円、客単価10,000円、段階1の率2%、段階2の率50%の場合、"
                         "必要な成約数は300件、段階1を通過した数は600件、入口は30,000件です。",
                         ["各段階で「必要な数÷率」を切り上げて整数にします。余裕は売上目標に上乗せしてから計算します。",
                          "率は過去の実績などを入れてください。率が少し変わるだけで入口の数は大きく変わるため、比較表もあわせて見てください。",
                          "広告費の目安は入口の数×クリック単価で、表示回数や入札の変動は含みません。"], js)
    add("sales-goal-funnel", "目標逆算", "売上目標から成約数・申込数・アクセス数を逆算",
        "自前の計算ロジック（切り上げ規則をページ内に表示）",
        "率の前提で結果が大きく変わります。", build_goal)

    # 65 utm-link-builder ---------------------------------------------------
    def build_utm_builder(site):
        media = [("google_cpc", "Google広告（検索）"), ("yahoo_cpc", "Yahoo!広告（検索）"),
                 ("meta_cpc", "Meta広告（Facebook・Instagram）"), ("line_cpc", "LINE広告"),
                 ("x_cpc", "X広告"), ("tiktok_cpc", "TikTok広告"),
                 ("newsletter_email", "メルマガ"), ("line_official_social", "LINE公式アカウント配信"),
                 ("instagram_social", "Instagram投稿"), ("x_social", "X投稿"),
                 ("youtube_social", "YouTube"), ("qr_offline", "チラシ・QRコード"),
                 ("custom", "自分で決める")]
        form = (txt("url", "飛び先URL（http:// か https:// で始まる）",
                    "https://example.com/lp", 50)
                + sel("media", "媒体", media, "google_cpc")
                + txt("source", "utm_source（自分で決める場合）", "", 24)
                + txt("medium", "utm_medium（自分で決める場合）", "", 24)
                + txt("campaign", "施策名 utm_campaign", "spring_sale", 24)
                + txt("content", "広告の種類・クリエイティブ名 utm_content（任意）", "", 24)
                + txt("term", "キーワード utm_term（任意）", "", 24)
                + txt("uid", "キャンペーンID utm_id（任意）", "", 24)
                + btn("run65", "リンクを作る"))
        js = JS_HEAD + r"""
const MEDIA65={google_cpc:['google','cpc','有料検索'],yahoo_cpc:['yahoo','cpc','有料検索'],
 meta_cpc:['facebook','cpc','有料ソーシャル'],line_cpc:['line','cpc','有料ソーシャル'],
 x_cpc:['twitter','cpc','有料ソーシャル'],tiktok_cpc:['tiktok','cpc','有料ソーシャル'],
 newsletter_email:['newsletter','email','メール'],line_official_social:['line','social','オーガニックソーシャル'],
 instagram_social:['instagram','social','オーガニックソーシャル'],
 x_social:['twitter','social','オーガニックソーシャル'],
 youtube_social:['youtube','social','オーガニックソーシャル'],
 qr_offline:['qr','offline','その他（目安）']};
function clean65(v){return normNFKC(v).trim().toLowerCase()
  .replace(/[\s　]+/g,'_').replace(/[^a-z0-9_\-]/g,'_').replace(/_+/g,'_');}
function run65(){
  const raw=$('url').value.trim();
  let u;try{u=new URL(raw);}catch(e){
    $('r').textContent='飛び先URLの形を確認してください（http:// か https:// で始まるURL）。';return;}
  if(u.protocol!=='http:'&&u.protocol!=='https:'){
    $('r').textContent='http:// か https:// で始まるURLを入力してください。';return;}
  let source,medium,channel='目安は出せません';
  if($('media').value==='custom'){source=clean65($('source').value);
    medium=clean65($('medium').value);}
  else{const m=MEDIA65[$('media').value];source=m[0];medium=m[1];channel=m[2];}
  const campaign=clean65($('campaign').value);
  if(!source||!medium||!campaign){
    $('r').textContent='utm_source・utm_medium・施策名は必要です。';return;}
  u.searchParams.set('utm_source',source);
  u.searchParams.set('utm_medium',medium);
  u.searchParams.set('utm_campaign',campaign);
  const content=clean65($('content').value),term=$('term').value.trim().toLowerCase(),
        uid=$('uid').value.trim();
  if(content)u.searchParams.set('utm_content',content);
  if(term)u.searchParams.set('utm_term',term);
  if(uid)u.searchParams.set('utm_id',uid);
  $('r').innerHTML=outBox('out65','計測用URL',u.toString(),3)
    +'<p>GA4の既定チャネルグループでは「'+escH(channel)+'」に入る目安です'
    +'（GA4側の最終的な分類とは異なる場合があります）。</p>'
    +'<p>表記ゆれを防ぐため、source・medium・campaign・contentは小文字とアンダースコアにそろえました。</p>';
}
"""
        return calc_site(ctx, site, "GA4で集計できるUTM付きURLを作る",
                         "飛び先URLと媒体・施策名を選ぶと、UTMパラメータ付きの計測用URLを作成",
                         "媒体と施策名を選ぶだけで、GA4で集計できる計測用URL（UTMパラメータつき）を作れます。"
                         "手入力による表記ゆれ（Googleとgoogleが別扱いになるなど）と、付け忘れを防ぐためのページです。"
                         "リンク先が実在するかは確かめません。",
                         form, "r",
                         "飛び先 https://example.com/lp、媒体「Google広告（検索）」、施策名 spring_sale の場合、"
                         "https://example.com/lp?utm_source=google&utm_medium=cpc&utm_campaign=spring_sale が作られます。",
                         ["媒体→source/mediumの変換表はこのページの初期データで、GA4の既定チャネルグループの条件に合わせて選んでいます。チャネル表示は目安です。",
                          "出典：Google アナリティクス ヘルプ「カスタムURLでキャンペーンデータを収集する」などのUTMパラメータの仕様によります。",
                          "施策名に shop や shopping を含む語を使うと、GA4のチャネル判定に影響する場合があります。"], js)
    add("utm-link-builder", "UTMリンク作成", "媒体と施策名からUTM付き計測用URLを作成",
        "自前の変換表（GA4のUTM仕様に基づく）",
        "チャネル表示は目安です。リンク先の実在は確認しません。", build_utm_builder)

    # 66 utm-rule-check -----------------------------------------------------
    def build_utm_check(site):
        sample = ("https://example.com/lp?utm_source=Google&utm_medium=cpc&utm_campaign=Spring Sale\n"
                  "https://example.com/lp?utm_source=google&utm_medium=CPC&utm_campaign=spring-sale\n"
                  "https://example.com/lp?utm_source=newsletter\n"
                  "https://example.com/lp")
        form = (ta("src", "UTM付きURLを貼り付け（1行に1URL）", sample, 7)
                + btn("run66", "規則をチェックする"))
        js = JS_HEAD + r"""
function run66(){
  const lines=$('src').value.split('\n').map(l=>l.trim()).filter(l=>l!=='');
  if(!lines.length){$('r').textContent='URLを貼ってください。';return;}
  if(lines.length>5000){$('r').textContent='5,000行を超えています。分けて貼ってください。';return;}
  const PARAMS=['utm_source','utm_medium','utm_campaign','utm_content','utm_term'];
  const issues=[],fixed=[],variants={};
  PARAMS.forEach(p=>variants[p]=new Map());
  let withUtm=0,withoutUtm=0,notUrl=0;
  lines.forEach((line,idx)=>{
    let u;try{u=new URL(line);}catch(e){notUrl++;
      issues.push([String(idx+1),'重大','URLの形ではありません','http:// か https:// で始まるURLにしてください']);
      fixed.push(line);return;}
    const has=PARAMS.some(p=>u.searchParams.has(p));
    if(has)withUtm++;else withoutUtm++;
    for(const p of ['utm_source','utm_medium','utm_campaign']){
      if(has&&!u.searchParams.get(p))
        issues.push([String(idx+1),'要修正',p+' がありません','計測の集計で (not set) になる場合があります']);}
    for(const p of PARAMS){
      const v=u.searchParams.get(p);if(v===null)continue;
      const key=v.toLowerCase().replace(/[\s\-]+/g,'_');
      if(!variants[p].has(key))variants[p].set(key,new Map());
      const m=variants[p].get(key);m.set(v,(m.get(v)||0)+1);
      if(v==='')issues.push([String(idx+1),'要修正',p+' が空です','値を入れるか、パラメータ自体を外してください']);
      if(/[A-Z]/.test(v))issues.push([String(idx+1),'注意',p+' に大文字が含まれます（'+v+'）','小文字にそろえると集計が分かれません']);
      if(/\s/.test(v)||/%20/i.test(line))issues.push([String(idx+1),'注意',p+' に空白が含まれます','アンダースコアに置き換えるのが一般的です']);
      if(/[^\x00-\x7F]/.test(v))issues.push([String(idx+1),'注意',p+' に日本語などが含まれます（'+v+'）','英数字とアンダースコアにそろえると扱いやすくなります']);}
    const seen=new Set();
    for(const [k] of u.searchParams){if(seen.has(k)&&k.startsWith('utm_'))
      issues.push([String(idx+1),'要修正',k+' が重複しています','1つに絞ってください']);seen.add(k);}
    for(const p of ['utm_source','utm_medium','utm_campaign','utm_content']){
      const v=u.searchParams.get(p);
      if(v)u.searchParams.set(p,v.trim().toLowerCase().replace(/[\s\-]+/g,'_'));}
    fixed.push(u.toString());});
  const varRows=[];
  for(const p of PARAMS)for(const [key,m] of variants[p])if(m.size>1){
    const sorted=[...m.entries()].sort((a,b)=>b[1]-a[1]);
    varRows.push([p,escH(sorted.map(([v,c])=>v+'（'+c+'件）').join(' / ')),
      escH(sorted[0][0].toLowerCase().replace(/[\s\-]+/g,'_'))]);}
  $('r').innerHTML='<p>'+lines.length+'行のうち、UTMつき '+withUtm+'行／UTMなし '+withoutUtm
    +'行／URLでない行 '+notUrl+'行。指摘は '+issues.length+'件です。</p>'
    +(varRows.length?'<h3>書き方のばらつき</h3>'
      +tbl(['パラメータ','同じ意味とみなした書き方','統一案'],varRows):'')
    +(issues.length?'<h3>行ごとの指摘</h3>'
      +tbl(['行','重さ','指摘','直し方'],issues.map(r=>r.map(escH)))
      :'<p>指摘はありませんでした。</p>')
    +outBox('out66','機械で直せる分だけ直したURL（小文字化・空白とハイフンの置き換え）',
      fixed.join('\n'),7);
}
"""
        return calc_site(ctx, site, "UTM付きURLの書き方のばらつきをチェックする",
                         "URL一覧を貼ると、必須項目の欠け・大文字・区切り文字のばらつきを一覧にする",
                         "運用中のUTM付きURLを貼ると、書き方のばらつき（大文字小文字、区切り文字、必須項目の欠け、"
                         "書式の誤り）を見つけて一覧にします。直し方の候補（最も多い書き方への統一案）も出します。"
                         "URLの実在確認や、GA4での実際の分類の再現はしません。",
                         form, "r",
                         "初期表示の4行では、1行目に大文字と空白、2行目に大文字とハイフン、3行目にutm_mediumと"
                         "utm_campaignの欠けが指摘され、4行目はUTMなしとして数えられます。",
                         ["同じ意味とみなす判定：小文字にし、空白とハイフンをアンダースコアにそろえた形が同じものをまとめます。",
                          "直したURLには機械で直せる分（小文字化・区切りの置き換え）だけを反映します。意味の判断が要る統一は自動では行いません。",
                          "出典：UTMパラメータの必須・任意の扱いはGoogle アナリティクス ヘルプの仕様によります。"], js)
    add("utm-rule-check", "UTM規則チェック", "UTM付きURLのばらつきと欠けを一覧にする",
        "自前のルール表（ページ内に表示）",
        "GA4での実際の分類は再現しません。", build_utm_check)

    # 67 tracking-tag-check -------------------------------------------------
    def build_tag_check(site):
        sample = ('<script async src="https://www.googletagmanager.com/gtag/js?id=G-ABC123XYZ9"></script>\n'
                  '<script>gtag("config","G-ABC123XYZ9");</script>\n'
                  '<script src="https://www.googletagmanager.com/gtm.js?id=GTM-ABC1234"></script>')
        form = (ta("src", "HTMLソースを貼り付け（ブラウザの「ページのソースを表示」の内容）", sample, 7)
                + btn("run67", "タグを探す"))
        js = JS_HEAD + r"""
function run67(){
  const s=$('src').value;
  if(!s.trim()){$('r').textContent='HTMLソースを貼ってください。';return;}
  if(s.length>1000000){$('r').textContent='入力が長すぎます。100万字以内にしてください。';return;}
  const found=new Map();
  function addHit(kind,id,via){
    const key=kind+'|'+id;
    if(!found.has(key))found.set(key,{kind:kind,id:id,via:new Set(),count:0});
    const f=found.get(key);f.via.add(via);f.count++;}
  const rules=[
    ['GA4（gtag.js）',/gtag\/js\?id=(G-[A-Z0-9]{6,})/g,'スクリプトURL'],
    ['GA4（gtag config）',/gtag\(\s*['"]config['"]\s*,\s*['"](G-[A-Z0-9]{6,})['"]/g,'初期化コード'],
    ['Googleタグマネージャー',/gtm\.js\?id=(GTM-[A-Z0-9]{4,})/g,'スクリプトURL'],
    ['Googleタグマネージャー',/['"](GTM-[A-Z0-9]{4,})['"]/g,'初期化コード'],
    ['旧Universal Analytics',/\b(UA-\d{4,}-\d+)\b/g,'IDの記載'],
    ['Google広告',/\b(AW-\d{6,})\b/g,'IDの記載'],
    ['Metaピクセル',/fbq\(\s*['"]init['"]\s*,\s*['"](\d{10,})['"]/g,'初期化コード'],
    ['Metaピクセル',/connect\.facebook\.net/g,'スクリプトURL'],
    ['TikTokピクセル',/ttq\.load\(\s*['"]([A-Z0-9]{10,})['"]/g,'初期化コード'],
    ['TikTokピクセル',/analytics\.tiktok\.com/g,'スクリプトURL'],
    ['LINEタグ',/_lt\(\s*['"]init['"][\s\S]{0,80}?tagId\s*:\s*['"]([0-9a-f-]{20,})['"]/g,'初期化コード'],
    ['LINEタグ',/d\.line-scdn\.net/g,'スクリプトURL'],
    ['Yahoo!広告',/yjad|yads/g,'スクリプトURL'],
  ];
  for(const [kind,re,via] of rules){
    let m;re.lastIndex=0;
    while((m=re.exec(s))!==null)addHit(kind,m[1]||'（IDは読み取れませんでした）',via);}
  const rows=[...found.values()].map(f=>[escH(f.kind),escH(f.id),
    escH([...f.via].join('・')),String(f.count)]);
  const notes=[];
  const kinds=new Set([...found.values()].map(f=>f.kind));
  if(kinds.has('旧Universal Analytics'))
    notes.push('旧Universal Analytics（UA-）の記載が残っています。現在のGA4とは別物です。');
  if([...kinds].some(k=>k.includes('タグマネージャー'))
     &&[...kinds].some(k=>k.startsWith('GA4')))
    notes.push('GTMとgtagの両方が書かれています。同じGA4を二重に送っていないか確認してください。');
  for(const f of found.values())if(f.count>=3)
    notes.push(f.kind+'（'+f.id+'）が'+f.count+'か所に書かれています。重複していないか確認してください。');
  $('r').innerHTML=(rows.length
      ?'<p>HTMLの中に書かれていたタグの一覧です。「動いている」ことの確認ではありません。</p>'
        +tbl(['種類','ID','書かれていた場所','検出数'],rows)
      :'<p>対応しているタグは見つかりませんでした。GTM経由で後から読み込むタグは、この方法では見えません。</p>')
    +(notes.length?'<h3>注意</h3><ul>'+notes.map(n=>'<li>'+escH(n)+'</li>').join('')+'</ul>':'');
}
"""
        return calc_site(ctx, site, "HTMLに書かれた計測・広告タグを一覧にする",
                         "HTMLソースを貼ると、GA4・GTM・Metaなどのタグを種類とIDつきで一覧にする",
                         "ページのHTMLソースを貼ると、書かれている計測・広告タグ（GA4、GTM、Meta、TikTok、LINEなど）を"
                         "種類・ID・書かれていた場所つきで一覧にします。URLを入れて他サイトを取得する機能はこのページにはありません。"
                         "自分のサイトのソースを貼って確認する使い方を想定しています。",
                         form, "r",
                         "初期表示のHTMLでは、GA4（G-ABC123XYZ9）がスクリプトURLと初期化コードの2か所、"
                         "GTM（GTM-ABC1234）が1か所検出され、GTMとgtagの併用の注意が出ます。",
                         ["表示するのは「HTMLの中に書かれていたもの」だけです。ページを開いた後に動くタグ、実際にデータを送れているか、同意バナー後の挙動は確認できません。",
                          "対応していないタグ（Clarity・Hotjarなど）は検出されません。",
                          "他人のサイトのソースを扱う場合は、公開ページの範囲で、自分用の確認にとどめてください。"], js)
    add("tracking-tag-check", "計測タグ確認", "HTMLソース内の計測・広告タグを一覧にする",
        "自前の検出パターン（ページ内に表示）",
        "URL取得はしません。HTMLの貼り付けで使います。", build_tag_check)

    # 68 funnel-chart -------------------------------------------------------
    def build_funnel(site):
        sample = "訪問\t10000\n会員登録\t3000\nカート投入\t1200\n購入\t800"
        form = (txt("title", "図のタイトル（任意）", "", 30)
                + ta("src", "段階名と人数を貼り付け（2列。タブ・カンマ区切り）", sample, 6)
                + btn("run68", "ファネル図を作る"))
        js = JS_HEAD + r"""
function run68(){
  const rows=parseTable($('src').value)
    .filter(r=>r.length>=2&&isFinite(parseFloat(normNFKC(r[1]).replace(/[,，]/g,''))));
  if(rows.length<2||rows.length>10){
    $('r').textContent='段階は2〜10行で、2列目に人数を入れてください。';return;}
  const names=rows.map(r=>r[0]),vals=rows.map(r=>parseFloat(normNFKC(r[1]).replace(/[,，]/g,'')));
  if(vals.some(v=>v<0)||vals[0]<=0){$('r').textContent='人数は0以上、最初の段階は1以上にしてください。';return;}
  let worst=1,worstRate=Infinity;
  const tableRows=vals.map((v,i)=>{
    const pass=i===0?100:(vals[i-1]>0?v/vals[i-1]*100:NaN);
    const drop=i===0?0:vals[i-1]-v;
    if(i>0&&pass<worstRate){worstRate=pass;worst=i;}
    return [escH(names[i]),v.toLocaleString(),fmt(pass,1)+' %',
      i===0?'—':drop.toLocaleString()+'人（'+fmt(100-pass,1)+' %）',
      fmt(v/vals[0]*100,1)+' %'];});
  const W=640,rowH=54,H=rowH*vals.length+30;
  let svg='<svg viewBox="0 0 '+W+' '+H+'" style="width:100%;max-width:640px" role="img">';
  const title=$('title').value.trim();
  if(title)svg+='<text x="'+(W/2)+'" y="20" text-anchor="middle" font-size="16">'+escH(title)+'</text>';
  vals.forEach((v,i)=>{
    const w=Math.max((W-220)*(v/vals[0]),8),x=(W-w)/2,y=30+i*rowH;
    svg+='<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+(rowH-10)+'" fill="#2563eb" fill-opacity="'+(1-i*0.13)+'"/>'
      +'<text x="'+(W/2)+'" y="'+(y+rowH/2+2)+'" text-anchor="middle" font-size="14" fill="#fff">'
      +escH(names[i])+' '+v.toLocaleString()+'</text>';});
  svg+='</svg>';
  $('r').innerHTML='<p>一番離れているのは「'+escH(names[worst-1])+'」→「'+escH(names[worst])
    +'」で、通過率は '+fmt(worstRate,1)+' %です。全体の通過率は '
    +fmt(vals[vals.length-1]/vals[0]*100,1)+' %です。</p>'+svg
    +tbl(['段階','人数','前の段階からの通過率','離脱','最初の段階に対する割合'],tableRows)
    +outBox('out68','表（タブ区切り）',
      '段階\t人数\n'+rows.map((r,i)=>names[i]+'\t'+vals[i]).join('\n'),6);
}
"""
        return calc_site(ctx, site, "段階ごとの人数からファネル図を作る",
                         "訪問→登録→購入などの人数を入れると、通過率・離脱数とファネル図を表示",
                         "段階ごとの人数（例：訪問→会員登録→購入）を入れると、各段階の通過率・離脱数・離脱率を計算し、"
                         "ファネル図で表示します。「どこで一番離れているか」を結果の最初に文章で示します。",
                         form, "r",
                         "初期表示（訪問10,000→会員登録3,000→カート投入1,200→購入800）では通過率は30.0%・40.0%・66.7%、"
                         "全体の通過率は8.0%で、一番離れているのは訪問→会員登録です。",
                         ["式：通過率＝その段階の人数÷前の段階の人数、離脱数＝前の段階の人数−その段階の人数。",
                          "後の段階の人数が前より多い表も描けますが、通過率が100%を超えます。集計期間や定義がそろっているか確認してください。",
                          "図は自前のSVG描画です。画像として保存したい場合は画面のスクリーンショットを使ってください。"], js)
    add("funnel-chart", "ファネル図作成", "段階ごとの通過率・離脱とファネル図を表示",
        "自前の計算とSVG描画（式をページ内に表示）",
        "集計の定義がそろっている前提です。", build_funnel)

    # 69 seasonality-check --------------------------------------------------
    def build_seasonality(site):
        sample = "\n".join(f"2025-{m:02d},{v}" for m, v in enumerate(
            [80, 85, 110, 100, 95, 90, 120, 115, 100, 105, 130, 140], start=1))
        form = (ta("src", "月ごとの数字を貼り付け（1行に「年月,数値」。12か月以上）", sample, 8)
                + btn("run69", "季節性を調べる"))
        js = JS_HEAD + r"""
function run69(){
  const lines=$('src').value.split('\n').map(l=>l.trim()).filter(l=>l!=='');
  const points=[];
  for(const line of lines){
    const m=line.match(/^(\d{4})[-/年](\d{1,2})月?\s*[\t, ]\s*([0-9,]+(?:\.[0-9]+)?)/);
    if(m)points.push({y:+m[1],mo:+m[2],v:parseFloat(m[3].replace(/,/g,''))});}
  if(points.length<12){
    $('r').textContent='「2025-01,80」の形で12か月以上貼ってください（読めたのは'+points.length+'件です）。';return;}
  points.sort((a,b)=>a.y*100+a.mo-(b.y*100+b.mo));
  const byMonth=Array.from({length:12},()=>[]);
  let method;
  if(points.length>=24){
    method='年々の伸び・落ち込み（トレンド）を取り除く方法：各月の値を、前後6か月を含む12か月の平均で割った比率を、月ごとに平均しました。';
    for(let i=6;i<points.length-6;i++){
      let sum=0;for(let j=i-6;j<i+6;j++)sum+=points[j].v;
      const ma=sum/12;
      if(ma>0)byMonth[points[i].mo-1].push(points[i].v/ma*100);}}
  else{
    method='12〜23か月のため、単純な方法：月ごとの平均を全体の平均で割って100倍しました。トレンドの影響が残ります。';
    const avg=points.reduce((a,p)=>a+p.v,0)/points.length;
    for(const p of points)byMonth[p.mo-1].push(p.v/avg*100);}
  const idx=byMonth.map(a=>a.length?a.reduce((x,y)=>x+y,0)/a.length:NaN);
  const meanIdx=idx.filter(isFinite).reduce((a,b)=>a+b,0)/idx.filter(isFinite).length;
  const norm=idx.map(v=>v/meanIdx*100);
  const rows=norm.map((v,i)=>[(i+1)+'月',isFinite(v)?fmt(v,1):'データなし',
    isFinite(v)?(v>=110?'高め':v<=90?'低め':'ふつう'):'—',String(byMonth[i].length)+'年分']);
  const valid=norm.map((v,i)=>[v,i]).filter(x=>isFinite(x[0]));
  const hi=valid.reduce((a,b)=>b[0]>a[0]?b:a),lo=valid.reduce((a,b)=>b[0]<a[0]?b:a);
  const W=640,H=300,pad=44,max=Math.max(...valid.map(x=>x[0]),110);
  let svg='<svg viewBox="0 0 '+W+' '+H+'" style="width:100%;max-width:640px" role="img">';
  const bw=(W-pad*2)/12,y100=pad+(H-pad*2)*(1-100/max);
  svg+='<line x1="'+pad+'" y1="'+y100+'" x2="'+(W-pad)+'" y2="'+y100+'" stroke="#888" stroke-dasharray="4"/>';
  norm.forEach((v,i)=>{if(!isFinite(v))return;
    const h=(H-pad*2)*v/max,y=H-pad-h;
    svg+='<rect x="'+(pad+i*bw+3)+'" y="'+y+'" width="'+(bw-6)+'" height="'+h+'" fill="'
      +(v>=110?'#f59e0b':v<=90?'#06b6d4':'#2563eb')+'"/>'
      +'<text x="'+(pad+i*bw+bw/2)+'" y="'+(H-16)+'" text-anchor="middle" font-size="12">'+(i+1)+'月</text>'
      +'<text x="'+(pad+i*bw+bw/2)+'" y="'+(y-4)+'" text-anchor="middle" font-size="11">'+fmt(v,0)+'</text>';});
  svg+='</svg>';
  $('r').innerHTML='<p>最も高いのは'+(hi[1]+1)+'月（指数 '+fmt(hi[0],1)+'）、最も低いのは'
    +(lo[1]+1)+'月（指数 '+fmt(lo[0],1)+'）で、高低の差は約'+fmt(hi[0]/lo[0],2)+'倍です。'
    +'指数100が平均の水準です。</p>'+svg
    +tbl(['月','季節指数','判定（±10%目安）','根拠'],rows)
    +'<p>'+escH(method)+'</p>'
    +(points.length<36?'<p>毎年同じ向きに動いているかの再現性は、36か月以上のデータで判断するのが目安です（現在'+points.length+'か月）。</p>':'');
}
"""
        return calc_site(ctx, site, "月ごとの数字から季節指数を出す",
                         "売上・アクセス数などを貼ると、何月が平均より高い・低いかを指数とグラフで表示",
                         "過去の月ごとの数字を貼ると、「何月が平均より何割高い・低いか」（季節指数）を表とグラフで返します。"
                         "繁忙期・閑散期を把握し、広告・仕入れ・投稿の時期を考える材料にできます。",
                         form, "r",
                         "初期表示の12か月（平均105.8）では、12月が指数132.3で最も高く、1月が75.6で最も低くなります。"
                         "12か月だけのため、単純な月平均÷全体平均の方法で計算しています。",
                         ["24か月以上では、各月の値を前後を含む12か月の平均で割る比率を月ごとに平均し、トレンドの影響を取り除きます。指数の平均が100になるようそろえます。",
                          "判定の目安は指数110以上を「高め」、90以下を「低め」とする固定のしきい値です。",
                          "日ごとのデータや、欠けた月のあるデータは正しく計算できません。月ごとに合計してから貼ってください。"], js)
    add("seasonality-check", "季節性チェック", "月別データから季節指数と高低の月を表示",
        "自前の季節指数計算（式をページ内に表示）",
        "欠けた月があると正しく計算できません。", build_seasonality)

    # 70 payback-period -----------------------------------------------------
    def build_payback(site):
        form = (inp("initial", "初期費用", 600000, "円")
                + inp("gain", "月あたりの見込み効果（売上の増加・削減できる費用）", 80000, "円/月")
                + inp("running", "月あたりの継続費用", 20000, "円/月")
                + inp("delay", "効果が出始めるまで", 1, "か月")
                + sel("horizon", "見る期間", [("12", "12か月"), ("24", "24か月"),
                      ("36", "36か月"), ("60", "60か月")], "36")
                + inp("rate", "割引率（年。0なら割引なし）", 0, "%")
                + btn("run70", "試算する"))
        js = JS_HEAD + r"""
function run70(){
  const initial=num('initial'),gain=num('gain'),running=num('running'),
        delay=Math.max(0,Math.round(num('delay'))),
        horizon=parseInt($('horizon').value,10),rate=num('rate')/100;
  if(initial<=0){$('r').textContent='初期費用を入力してください。';return;}
  const monthlyRate=rate/12;
  let cum=-initial,npv=-initial,payback=null,discountedPayback=null,cumDisc=-initial;
  const points=[[0,cum]];
  for(let m=1;m<=horizon;m++){
    const net=(m>delay?gain:0)-running;
    cum+=net;npv+=net/Math.pow(1+monthlyRate,m);
    cumDisc+=net/Math.pow(1+monthlyRate,m);
    if(payback===null&&cum>=0)payback=m;
    if(discountedPayback===null&&cumDisc>=0)discountedPayback=m;
    points.push([m,cum]);}
  const roi=cum/initial*100;
  const W=640,H=300,pad=56;
  const maxV=Math.max(...points.map(p=>p[1]),0),minV=Math.min(...points.map(p=>p[1]),0);
  const X=m=>pad+(W-pad*2)*m/horizon,
        Y=v=>pad+(H-pad*2)*(1-(v-minV)/((maxV-minV)||1));
  let svg='<svg viewBox="0 0 '+W+' '+H+'" style="width:100%;max-width:640px" role="img">'
    +'<line x1="'+pad+'" y1="'+Y(0)+'" x2="'+(W-pad)+'" y2="'+Y(0)+'" stroke="#888"/>'
    +'<polyline fill="none" stroke="#2563eb" stroke-width="2.5" points="'
    +points.map(p=>X(p[0])+','+Y(p[1])).join(' ')+'"/>'
    +'<text x="'+pad+'" y="'+(H-14)+'" font-size="12">0か月</text>'
    +'<text x="'+(W-pad-40)+'" y="'+(H-14)+'" font-size="12">'+horizon+'か月</text></svg>';
  const tableRows=points.filter(p=>p[0]%6===0||p[0]===horizon)
    .map(p=>[p[0]+'か月後',Math.round(p[1]).toLocaleString()+'円']);
  $('r').innerHTML='<p>回収期間は '+(payback===null?horizon+'か月以内には回収できません'
      :'<strong>約'+payback+'か月</strong>')+'、'+horizon+'か月時点の累計損益は '
    +Math.round(cum).toLocaleString()+'円（初期費用に対する割合 '+fmt(roi,1)+' %）です。</p>'
    +(rate>0?'<p>割引率 年'+fmt(rate*100,1)+'%では、正味現在価値（NPV）は約'
      +Math.round(npv).toLocaleString()+'円、割引後の回収期間は '
      +(discountedPayback===null?horizon+'か月以内には回収できません':'約'+discountedPayback+'か月')
      +'です。</p>':'')
    +svg+tbl(['時点','累計損益'],tableRows);
}
"""
        return calc_site(ctx, site, "投資の回収期間とROIを試算する",
                         "初期費用と月々の効果・費用から、回収期間・ROI・累計損益を試算",
                         "費用と見込みの数字を入れると、「何か月で元が取れるか」「一定期間でいくら得か」"
                         "「累計の損益がどう動くか」を出します。設備購入、広告出稿、ツール導入などの目安づくりに使えます。"
                         "この試算は投資の助言ではありません。",
                         form, "r",
                         "初期費用600,000円、月あたりの効果80,000円、継続費用20,000円、効果の遅れ1か月の場合、"
                         "回収期間は約12か月、36か月時点の累計損益は1,480,000円です。",
                         ["式：月ごとの損益＝（遅れの期間を過ぎたら効果）−継続費用。累計損益が0以上になった月を回収期間とします。",
                          "割引率を入れた場合のNPVは、各月の損益を (1＋年率÷12)^月数 で割り引いて合計したものです。",
                          "税金・減価償却・資金調達の費用は含みません。見込みの数字が前提のため、結果は前提次第で大きく変わります。"], js)
    add("payback-period", "投資対効果の試算", "回収期間・ROI・NPVと累計損益を試算",
        "自前の計算ロジック（式をページ内に表示）",
        "試算であり、投資の助言ではありません。", build_payback)

    # 71 report-writer ------------------------------------------------------
    def build_report(site):
        sample = ("指標\t今月\t前月\t前年同月\t目標\nセッション\t12000\t10000\t9000\t11000\n"
                  "CV\t150件\t120件\t100件\t140件\nCV率\t1.25%\t1.20%\t1.11%\t1.27%")
        form = (txt("addressee", "宛名（任意）", "", 32)
                + txt("period", "期間ラベル", "12月", 16)
                + ta("src", "指標の表を貼り付け（見出し：指標・今月・前月・前年同月・目標）", sample, 7)
                + sel("style", "文体", [("std", "です・ます（標準）"),
                      ("polite", "より丁寧（〜となりました）")], "std")
                + btn("run71", "報告文の下書きを作る"))
        js = JS_HEAD + r"""
function parseNum71(v){
  const s=normNFKC(v||'').trim().replace(/▲|△/g,'-');
  const m=s.match(/^([+-]?)\s*[¥$]?\s*([0-9,]+(?:\.[0-9]+)?)\s*(万|億)?\s*([^\d\s,.+\-]{0,8})$/);
  if(!m)return null;
  let n=parseFloat(m[2].replace(/,/g,''));
  if(m[3]==='万')n*=10000;if(m[3]==='億')n*=100000000;
  if(m[1]==='-')n=-n;
  return{value:n,unit:m[4]||'',raw:s};}
function run71(){
  const rows=parseTable($('src').value);
  if(rows.length<2){$('r').textContent='見出し行とデータ行を貼ってください。';return;}
  const head=rows[0].map(h=>normNFKC(h).trim());
  const col=names=>head.findIndex(h=>names.includes(h));
  const ci={name:col(['指標','項目','メトリクス','名前']),
    now:col(['今月','当月','実績','今期','今回']),
    prev:col(['前月','先月','前回','前期']),
    year:col(['前年同月','前年','昨年同月']),
    goal:col(['目標','計画','予算'])};
  if(ci.name<0||ci.now<0){
    $('r').textContent='「指標」と「今月」に当たる列が見つかりません。見出しを確認してください。';return;}
  const polite=$('style').value==='polite';
  const end=polite?'となりました':'でした';
  const lines=[];
  const addr=$('addressee').value.trim(),period=$('period').value.trim()||'今月';
  if(addr)lines.push(addr);
  lines.push(period+'の実績をご報告いたします。');
  const unread=[];
  for(const row of rows.slice(1)){
    const name=row[ci.name]||'',now=parseNum71(row[ci.now]);
    if(!name)continue;
    if(!now){unread.push(name);continue;}
    let s=name+'は'+now.raw+end;
    const parts=[];
    function compare(idx,label){
      if(idx<0)return;
      const other=parseNum71(row[idx]);
      if(!other||other.unit!==now.unit)return;
      if(now.unit==='%'){
        const d=now.value-other.value;
        parts.push(label+'（'+other.raw+'）から'+(d>=0?'+':'')+fmt(d)+'ポイント');
      }else if(other.value!==0){
        const pct=(now.value/other.value-1)*100;
        parts.push(label+'比'+(pct>=0?'+':'')+fmt(pct,1)+'%（'+label+' '+other.raw+'）');}}
    compare(ci.prev,'前月');compare(ci.year,'前年同月');
    if(ci.goal>=0){const g=parseNum71(row[ci.goal]);
      if(g&&g.unit===now.unit&&g.value!==0)
        parts.push('目標'+g.raw+'に対して達成率'+fmt(now.value/g.value*100,1)+'%');}
    if(parts.length)s+='（'+parts.join('、')+'）';
    lines.push(s+'。');}
  lines.push('増減の要因：【要記入】');
  lines.push('今後の見通し・施策：【要記入】');
  $('r').innerHTML='<p>増減の事実だけを書いた下書きです。要因・見通し・施策の効果は書いていないため、【要記入】の部分を埋めてください。</p>'
    +outBox('out71','報告文の下書き',lines.join('\n'),10)
    +(unread.length?'<p>数値として読めなかった指標：'+escH(unread.join('、'))+'</p>':'');
}
"""
        return calc_site(ctx, site, "指標の表から報告文の下書きを作る",
                         "今月・前月などの表を貼ると、増減の事実を書いた報告文の下書きを作成",
                         "月次・週次の報告で、指標の表を貼るだけで「増減の事実」を正確に書いた報告文の下書きを出します。"
                         "要因・今後の見通し・施策の効果は書かず、【要記入】の空欄として残します。",
                         form, "r",
                         "初期表示では「セッションは12000でした（前月比+20.0%（前月 10000）、前年同月比+33.3%（前年同月 9000）、"
                         "目標11000に対して達成率109.1%）。」のような文が指標ごとに作られます。CV率は%同士のためポイント差で書きます。",
                         ["式：前月比＝今月÷前月−1。単位が%の指標は、率の差をポイントで書きます。達成率＝今月÷目標です。",
                          "数値は「1,200」「¥1,200」「1.2万」「▲500」のような書き方も読めます。単位が今月と違う比較値は使わず、文から外します。",
                          "見出しは「指標・今月・前月・前年同月・目標」とその別名（項目・当月・先月など）を認識します。"], js)
    add("report-writer", "レポート文面作成", "指標表から増減の事実だけの報告文を作成",
        "自前のルールとテンプレート（式をページ内に表示）",
        "要因や見通しは書きません。【要記入】で残します。", build_report)

    # 72 anomaly-alert ------------------------------------------------------
    def build_anomaly(site):
        sample = "\n".join(f"2026-12-{d:02d},{v}" for d, v in enumerate(
            [100, 102, 98, 101, 99, 103, 100, 97, 102, 60], start=11))
        form = (ta("src", "日ごとの数字を貼り付け（1行に「日付,値」。最後の行を判定します）", sample, 8)
                + sel("dir", "知らせたい向き", [("down", "下がったとき"), ("up", "上がったとき"),
                      ("both", "どちらも")], "down")
                + sel("sens", "敏感さ", [("5", "ゆるめ（目安5）"), ("3.5", "ふつう（目安3.5）"),
                      ("2.5", "きびしめ（目安2.5）")], "3.5")
                + chk("weekday", "同じ曜日の過去の値と比べる（同じ曜日が3件以上ある場合）")
                + btn("run72", "最新の値を判定する"))
        js = JS_HEAD + r"""
function run72(){
  const lines=$('src').value.split('\n').map(l=>l.trim()).filter(l=>l!=='');
  const points=[];
  for(const line of lines){
    const m=line.match(/^(\d{4})[-/](\d{1,2})[-/](\d{1,2})[\t, ]+(-?[0-9,]+(?:\.[0-9]+)?)/);
    if(m)points.push({date:m[1]+'-'+m[2].padStart(2,'0')+'-'+m[3].padStart(2,'0'),
      dow:new Date(Date.UTC(+m[1],+m[2]-1,+m[3])).getUTCDay(),
      v:parseFloat(m[4].replace(/,/g,''))});}
  if(points.length<6){
    $('r').textContent='判定には6日分以上のデータが必要です（読めたのは'+points.length+'件です）。';return;}
  points.sort((a,b)=>a.date<b.date?-1:1);
  const latest=points[points.length-1];
  let prior=points.slice(0,-1),basis='過去すべての値';
  if($('weekday').checked){
    const same=prior.filter(p=>p.dow===latest.dow);
    if(same.length>=3){prior=same;basis='同じ曜日の過去の値（'+same.length+'件）';}}
  const vals=prior.map(p=>p.v),med=median(vals);
  const mad=median(vals.map(v=>Math.abs(v-med)));
  const mz=mad>0?0.6745*(latest.v-med)/mad:(latest.v===med?0:Infinity);
  const chg=med!==0?(latest.v/med-1)*100:NaN;
  const thr=parseFloat($('sens').value),dir=$('dir').value;
  const hit=Math.abs(mz)>=thr&&Math.abs(chg)>=10
    &&(dir==='both'||(dir==='down'&&latest.v<med)||(dir==='up'&&latest.v>med));
  $('r').innerHTML='<p>'+escH(latest.date)+' の値 '+fmt(latest.v)+' は、'+escH(basis)
    +'の中央値 '+fmt(med)+' と比べて '+(chg>=0?'+':'')+fmt(chg,1)+'%です。</p>'
    +'<p><strong>'+(hit?'異常の候補です。数字の入力ミスや計測の停止がないか確かめてください。'
      :'異常の目安には当たっていません。')+'</strong></p>'
    +'<p>判定の内訳：修正z値 '+fmt(mz)+'（目安 '+thr+' 以上）、中央値との差 '
    +fmt(Math.abs(chg),1)+'%（目安10%以上）の両方を満たした場合に候補とします。</p>';
}
"""
        return calc_site(ctx, site, "日ごとの数字の異常を判定する（お試し）",
                         "日ごとの数字を貼ると、最新の値が過去と比べて異常かどうかを判定",
                         "毎日の数字（売上・アクセス数・問い合わせ数など）を貼ると、最新の値が過去から見て"
                         "「急に下がった（上がった）」かどうかを判定します。このページは判定のお試し用で、"
                         "毎日の保存やメールでの通知は行いません。登録も不要です。",
                         form, "r",
                         "初期表示では過去9日分の中央値は100、MAD（中央値からのずれの中央値）は2で、"
                         "最新の60は修正z値−13.5、中央値比−40.0%となり、異常の候補になります。",
                         ["式：修正z値＝0.6745×（最新の値−過去の中央値）÷MAD。MADは「過去の値と中央値の差の絶対値」の中央値です。",
                          "修正z値の絶対値が目安以上で、かつ中央値との差が10%以上の場合に候補とします。平均と標準偏差より、外れた値の影響を受けにくい方法です。",
                          "できないこと：数字の保存、毎日の自動判定、メール通知。判定は貼った時点のデータだけが対象です。"], js)
    add("anomaly-alert", "異常値の通知", "日次データの最新値が異常かどうかを判定",
        "自前の判定ルール（中央値とMADの式をページ内に表示）",
        "判定のお試しのみで、保存やメール通知はありません。", build_anomaly)

    # 73 line-test-script ---------------------------------------------------
    def build_line_script(site):
        sample = ("#start ようこそ。メニューを選んでください\n"
                  "- 予約する -> #reserve\n"
                  "- 質問する -> #faq\n"
                  "#reserve 希望日を教えてください https://example.com/reserve\n"
                  "- 午前 -> #done\n"
                  "- 午後 -> #done\n"
                  "#faq よくある質問はこちらです\n"
                  "#done ありがとうございました。{name}様の予約を受け付けました")
        form = (ta("src", "シナリオを貼り付け（書き方は下の説明のとおり）", sample, 10)
                + chk("both_os", "iPhoneとAndroidの両方の確認欄を付ける")
                + btn("run73", "台本を作る"))
        js = JS_HEAD + r"""
function run73(){
  const lines=$('src').value.split('\n');
  const nodes=new Map();let current=null;const errors=[];
  for(const raw of lines){
    const line=raw.trim();if(!line)continue;
    let m=line.match(/^#([A-Za-z0-9_-]+)\s*(.*)$/);
    if(m){current=m[1];
      if(nodes.has(current))errors.push('ID「'+current+'」が重複しています');
      nodes.set(current,{id:current,text:m[2],edges:[]});continue;}
    m=line.match(/^[-・]\s*(.+?)\s*->\s*#?([A-Za-z0-9_-]+)\s*$/);
    if(m){if(!current){errors.push('選択肢「'+m[1]+'」の前に #ID の行がありません');continue;}
      nodes.get(current).edges.push({label:m[1],to:m[2]});continue;}
    if(current)nodes.get(current).text+=' '+line;}
  if(!nodes.size){$('r').textContent='「#start メッセージ」の形でシナリオを貼ってください。';return;}
  if(nodes.size>200){$('r').textContent='箇所は200までです。分けて貼ってください。';return;}
  const ids=[...nodes.keys()],start=ids[0];
  for(const n of nodes.values())for(const e of n.edges)
    if(!nodes.has(e.to))errors.push('「'+n.id+'」の選択肢「'+e.label+'」の行き先 #'+e.to+' がありません');
  const reached=new Set([start]),queue=[start];
  while(queue.length){const n=nodes.get(queue.shift());
    for(const e of n.edges)if(nodes.has(e.to)&&!reached.has(e.to)){
      reached.add(e.to);queue.push(e.to);}}
  const unreachable=ids.filter(id=>!reached.has(id));
  // enumerate paths (DFS, cap 200), then greedy edge cover
  const paths=[];
  (function dfs(id,path,labels,edges,seen){
    if(paths.length>=200)return;
    const n=nodes.get(id);
    const next=n?n.edges.filter(e=>nodes.has(e.to)&&!seen.has(e.to)):[];
    if(!next.length){paths.push({path:[...path],labels:[...labels],edges:[...edges]});return;}
    for(const e of next){seen.add(e.to);path.push(e.to);labels.push(e.label);
      edges.push(id+'|'+e.label+'->'+e.to);dfs(e.to,path,labels,edges,seen);
      edges.pop();labels.pop();path.pop();seen.delete(e.to);}}
  )(start,[start],[],[],new Set([start]));
  const allEdges=new Set();
  for(const n of nodes.values())for(const e of n.edges)
    if(nodes.has(e.to))allEdges.add(n.id+'|'+e.label+'->'+e.to);
  const covered=new Set(),chosen=[];
  while(covered.size<allEdges.size){
    let best=null,bestGain=0;
    for(const p of paths){const gain=p.edges.filter(e=>!covered.has(e)).length;
      if(gain>bestGain){bestGain=gain;best=p;}}
    if(!best)break;
    chosen.push(best);best.edges.forEach(e=>covered.add(e));}
  if(!chosen.length&&paths.length)chosen.push(paths[0]);
  const checks=text=>{
    const c=[];
    if(/https?:\/\//.test(text))c.push('URLが開けるか');
    if(/\{[^}]+\}/.test(text))c.push('差し込み変数が置き換わっているか');
    if(/[0-9,]+円/.test(text))c.push('金額の表示');
    if(text.length>300)c.push('長文（'+text.length+'字）の表示崩れ');
    return c.join('、')||'文面の表示';};
  let html='<p>箇所 '+nodes.size+'件、分岐 '+allEdges.size+'件。'
    +'全ての分岐を少なくとも1回通る経路を '+chosen.length+'本選びました'
    +'（最小本数とは限りません）。</p>';
  if(errors.length)html+='<h3>エラー</h3><ul>'+errors.map(e=>'<li>'+escH(e)+'</li>').join('')+'</ul>';
  if(unreachable.length)html+='<p>開始箇所から到達できない箇所：'
    +escH(unreachable.map(id=>'#'+id).join('、'))+'</p>';
  const both=$('both_os').checked;
  const scriptLines=['経路\t手順\tやること\t期待する表示\t確認ポイント\t結果'];
  chosen.forEach((p,pi)=>{
    html+='<h3>経路'+(pi+1)+'：'+escH(p.path.map(id=>'#'+id).join(' → '))+'</h3>';
    const rows=p.path.map((id,i)=>{
      const n=nodes.get(id);
      const action=i===0?'シナリオを開始する'
        :'「'+p.labels[i-1]+'」を選ぶ';
      scriptLines.push((pi+1)+'\t'+(i+1)+'\t'+action+'\t'+n.text+'\t'+checks(n.text)+'\t');
      return [String(i+1),escH(action),escH(n.text),escH(checks(n.text)),
        both?'iPhone □ / Android □':'□'];});
    html+=tbl(['手順','やること','期待する表示','確認ポイント','結果'],rows);});
  html+='<p>事前準備：テスト用アカウントで友だち追加し、通知をオンにしてから始めてください。'
    +'この台本は人が実機で確かめる手順であり、確認そのものの代わりではありません。</p>'
    +outBox('out73','台本（タブ区切り。シートに貼れます）',scriptLines.join('\n'),8);
  $('r').innerHTML=html;
}
"""
        return calc_site(ctx, site, "LINEシナリオの実機テスト台本を作る",
                         "配信シナリオを貼ると、全分岐を通る確認手順表を自動で作成",
                         "LINE公式アカウントの配信シナリオを貼ると、実機で確認する手順書（台本）を作ります。"
                         "全ての分岐を少なくとも1回は通る経路を選び、手順ごとに「やること」「期待する表示」"
                         "「確認ポイント」「結果欄」を表にします。書き方は、箇所を「#ID メッセージ」、"
                         "選択肢を「- 選択肢名 -> #行き先ID」の行で書きます。",
                         form, "r",
                         "初期表示のシナリオでは、予約（午前・午後）と質問の分岐を通る経路が3本選ばれ、"
                         "URLと差し込み変数 {name} の確認ポイントが自動で付きます。",
                         ["行き先のない分岐、到達できない箇所はエラー・注意として表示します。ループする分岐は、同じ箇所を2回通らない経路で扱います。",
                          "できないこと：LINEの管理画面・API・実アカウントへの接続、実機での表示崩れや配信時刻の検証、LINEの仕様や法令への適合の判定。",
                          "表形式（スプレッドシートからの貼り付け）のシナリオはこのページでは読みません。上記の簡易記法に直して貼ってください。"], js)
    add("line-test-script", "LINE実機テスト台本", "シナリオの全分岐を通る確認手順表を作成",
        "自前の経路探索ロジック", "実機確認そのものの代わりではありません。", build_line_script)

    # 74 line-haishin-check -------------------------------------------------
    def build_line_check(site):
        sample = ("【本日まで】春のセール開催中です！\n"
                  "詳しくはこちら https://example.com/sale\n"
                  "{name}様、ぜひご来店ください。")
        form = (ta("src", "配信文を貼り付け", sample, 7)
                + inp("limit", "文字数の目安上限（自分で設定。公式の上限は各自で確認）", 500, "字")
                + inp("when", "配信予定日時（任意）", "", "", "datetime-local")
                + '<p><label for="img">画像ファイル（任意。複数可。選んでも送信されません）</label> '
                  '<input id="img" type="file" accept="image/*" multiple></p>'
                + btn("run74", "配信前にチェックする")
                + '<div id="imgout"></div>')
        js = JS_HEAD + r"""
function run74(){
  const text=$('src').value,items=[];
  const len=[...text].length,limit=num('limit');
  if(!text.trim())items.push(['高','配信文が空です','文面を貼ってください']);
  if(limit>0&&len>limit)items.push(['中','文字数が目安上限を超えています（'+len+'字／目安'+limit+'字）',
    '上限は二次情報のため、公式の案内で確認してください']);
  else items.push(['参考','文字数は'+len+'字です','目安上限 '+limit+'字以内です']);
  const urls=text.match(/https?:\/\/[^\s　]+/g)||[];
  items.push(['参考','URLは'+urls.length+'件です',
    urls.length?'リンク先が開けるか、パラメータの付け忘れがないか目視で確認してください':'リンクが不要か確認してください']);
  const placeholders=text.match(/\{[^}]+\}|{{[^}]+}}|〇〇|○○|××/g)||[];
  if(placeholders.length)items.push(['中','置換漏れの可能性があります（'+placeholders.join('、')+'）',
    '差し込み変数として正しい書き方か確認してください']);
  const dates=text.match(/\d{1,2}月\d{1,2}日|\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}:\d{2}/g)||[];
  if(dates.length)items.push(['参考','日時の記載があります（'+dates.join('、')+'）',
    '配信予定日時と食い違っていないか確認してください']);
  if(/[!！]{3,}|[?？]{3,}/.test(text))
    items.push(['低','感嘆符・疑問符が3つ以上続いています','読みやすさの面で見直すか検討してください']);
  if(/[Ａ-Ｚａ-ｚ０-９]/.test(text)&&/[A-Za-z0-9]/.test(text))
    items.push(['低','全角と半角の英数字が混ざっています','どちらかにそろえると見た目が安定します']);
  const when=$('when').value;
  if(when){const t=new Date(when);
    if(t<new Date())items.push(['中','配信予定日時が過去になっています','日時の入力を確認してください']);
    else items.push(['参考','配信予定日時は '+when.replace('T',' ')+' です','予約設定と合っているか確認してください']);}
  const manual=['画像の中の文字・誤字を目視で確認する','リンク先ページの内容と文面が合っているか確認する',
    '配信先（絞り込み条件）が意図どおりか確認する','テスト配信で実機の表示を確認する'];
  $('r').innerHTML=tbl(['重さ','指摘','どうするか'],items.map(r=>r.map(escH)))
    +'<h3>目視で確認する項目</h3><ul>'+manual.map(m=>'<li>□ '+escH(m)+'</li>').join('')+'</ul>'
    +'<p>内容の正しさや法令への適合は判定しません。形式的な見落としの点検だけを行います。</p>';
  const files=$('img').files;
  if(files&&files.length){
    let html='<h3>画像の点検</h3>';
    [...files].forEach((f,i)=>{
      const mb=f.size/1024/1024;
      html+='<p>'+escH(f.name)+'：'+escH(f.type||'形式不明')+'、'+fmt(mb,2)+'MB'
        +(mb>10?'（大きめです。公式の上限を確認してください）':'')
        +' <span id="dim'+i+'"></span></p>';
      const img=new Image();
      img.onload=()=>{const e=$('dim'+i);
        if(e)e.textContent='、'+img.naturalWidth+'×'+img.naturalHeight+'px';};
      img.src=URL.createObjectURL(f);});
    $('imgout').innerHTML=html;
  }else $('imgout').innerHTML='';
}
"""
        return calc_site(ctx, site, "LINE配信文と画像を送信前に点検する",
                         "配信文を貼ると、文字数・URL・置換漏れなどの見落としを一覧で確認",
                         "送信ボタンを押す前に、配信文と画像の形式上の見落とし（文字数・URL・日時・置換漏れ・"
                         "画像の容量や形式など）を一覧で確認できます。内容の正しさや法令への適合は判定しません。",
                         form, "r",
                         "初期表示の文面では、文字数とURL1件が参考として出て、{name} が置換漏れの可能性として指摘されます。"
                         "差し込み変数として正しい場合は、そのまま進めてください。",
                         ["文字数の上限は公式の値をこのページでは断定せず、自分で設定する目安として扱います。公式ヘルプで確認してください。",
                          "できないこと：画像の中の文字の読み取り（OCR）、リンク先ページの確認、法令への適合の判定。画像内の文字は目視確認の項目として出します。",
                          "画像はこの端末の中で寸法と容量だけを調べます。"], js)
    add("line-haishin-check", "配信前チェックリスト", "配信文と画像の形式的な見落としを点検",
        "自前の点検ルール（ページ内に表示）",
        "内容の正しさや法令適合は判定しません。", build_line_check)

    # 75 line-block-rate-finder ---------------------------------------------
    def build_block_rate(site):
        sample = ("配信日時\t配信名\tブロック数\t配信数\t本文\t種類\n"
                  "2026-12-01 12:00\tお知らせ\t8\t1200\t今月のお知らせです\tテキスト\n"
                  "2026-12-03 21:30\tセール\t25\t1200\tセール開催中！今すぐチェック https://example.com\tテキスト\n"
                  "2026-12-05 12:00\tクーポン\t10\t1000\tクーポンを配布しました\t画像\n"
                  "2026-12-08 22:00\tセール2\t30\t1000\tセール最終日！お見逃しなく https://example.com\tテキスト")
        form = (ta("src", "配信一覧を貼り付け（見出し：配信日時・配信名・ブロック数・配信数・本文・種類）",
                   sample, 8)
                + btn("run75", "特徴を探す"))
        js = JS_HEAD + r"""
function run75(){
  const rows=parseTable($('src').value);
  if(rows.length<3){$('r').textContent='見出し行と2件以上の配信を貼ってください。';return;}
  const head=rows[0];
  const col=names=>head.findIndex(h=>names.includes(h.trim()));
  const ci={date:col(['配信日時','配信日','日時','送信日時']),
    name:col(['配信名','タイトル','件名']),
    block:col(['ブロック数','ブロック','ブロックされた数']),
    sent:col(['配信数','配信人数','送信数','リーチ']),
    body:col(['本文','メッセージ']),kind:col(['種類','形式','タイプ'])};
  if(ci.date<0||ci.block<0||ci.sent<0){
    $('r').textContent='「配信日時」「ブロック数」「配信数」の列が必要です。見出しを確認してください。';return;}
  const items=[],skipped=[];
  rows.slice(1).forEach((r,i)=>{
    const dm=(r[ci.date]||'').match(/^(\d{4})[-/](\d{1,2})[-/](\d{1,2})(?:\s+(\d{1,2}):(\d{2}))?/);
    const block=parseFloat(r[ci.block]),sent=parseFloat(r[ci.sent]);
    if(!dm||!isFinite(block)||!isFinite(sent)||sent<1||block<0){
      skipped.push(i+2);return;}
    items.push({date:r[ci.date],name:ci.name>=0?r[ci.name]:'',
      dow:new Date(Date.UTC(+dm[1],+dm[2]-1,+dm[3])).getUTCDay(),
      hour:dm[4]!==undefined?+dm[4]:null,block:block,sent:sent,
      body:ci.body>=0?r[ci.body]||'':'',kind:ci.kind>=0?r[ci.kind]||'':''});});
  if(items.length<2){$('r').textContent='読める配信が2件未満です。日時の形（2026-12-01 12:00）を確認してください。';return;}
  const totalBlock=items.reduce((a,x)=>a+x.block,0),
        totalSent=items.reduce((a,x)=>a+x.sent,0),
        overall=totalBlock/totalSent*100;
  const ranking=[...items].sort((a,b)=>b.block/b.sent-a.block/a.sent)
    .map(x=>[escH(x.name||x.date),escH(x.date),String(x.block),
      x.sent.toLocaleString(),fmt(x.block/x.sent*100)+' %']);
  const groups=new Map();
  function addGroup(label,x){
    if(!groups.has(label))groups.set(label,{n:0,block:0,sent:0});
    const g=groups.get(label);g.n++;g.block+=x.block;g.sent+=x.sent;}
  const dowNames=['日曜','月曜','火曜','水曜','木曜','金曜','土曜'];
  for(const x of items){
    addGroup('曜日：'+dowNames[x.dow],x);
    if(x.hour!==null)addGroup('時間帯：'+(x.hour<6?'深夜':x.hour<11?'午前':x.hour<17?'昼〜夕方':'夜'),x);
    if(ci.body>=0){
      const len=[...x.body].length;
      addGroup('本文の長さ：'+(len<30?'短い（30字未満）':len<100?'中くらい（30〜99字）':'長い（100字以上）'),x);
      addGroup('URL：'+(/https?:\/\//.test(x.body)?'あり':'なし'),x);
      addGroup('感嘆符：'+(/[!！]/.test(x.body)?'あり':'なし'),x);}
    if(ci.kind>=0&&x.kind)addGroup('種類：'+x.kind,x);}
  const featureRows=[...groups.entries()]
    .map(([label,g])=>({label:label,n:g.n,rate:g.block/g.sent*100,
      ratio:overall>0?(g.block/g.sent*100)/overall:NaN}))
    .sort((a,b)=>b.ratio-a.ratio)
    .map(g=>[escH(g.label),String(g.n),fmt(g.rate)+' %',fmt(g.ratio,2)+'倍']);
  const top=featureRows.length?[...groups.entries()]
    .map(([label,g])=>({label:label,ratio:overall>0?(g.block/g.sent*100)/overall:0,n:g.n}))
    .sort((a,b)=>b.ratio-a.ratio)[0]:null;
  $('r').innerHTML='<p>全体のブロック率は '+fmt(overall)+' %（ブロック '
    +totalBlock.toLocaleString()+'件／配信 '+totalSent.toLocaleString()+'件）です。'
    +(top&&top.ratio>1.2?'「'+escH(top.label)+'」の配信が全体の約'+fmt(top.ratio,2)
      +'倍で、差が大きめです（'+top.n+'件の配信）。':'')
    +'人数ベースの目安で、配信ごとのばらつきは考慮していません。'
    +'多くの項目を比べているため、偶然の差も混ざります。相関であり、原因の断定はしません。</p>'
    +(skipped.length?'<p>読めなかった行：'+skipped.join('、')+'行目（除外しました）</p>':'')
    +'<h3>配信別ランキング（ブロック率の高い順）</h3>'
    +tbl(['配信名','日時','ブロック数','配信数','ブロック率'],ranking)
    +'<h3>特徴別の比較</h3>'
    +tbl(['分類','配信回数','ブロック率','全体との比'],featureRows);
}
"""
        return calc_site(ctx, site, "ブロックが多かった配信の共通点を探す",
                         "配信一覧を貼ると、ブロック率の高い配信と共通する特徴を割合の差で表示",
                         "配信ごとのブロック数を並べた表を読み込み、ブロックが多かった配信に共通する特徴"
                         "（曜日・時間帯・文字数・URLの有無・種類など）を、割合の差で順位づけして見せます。"
                         "LINEからの自動取得は行いません。管理画面の数字を表にまとめて貼ってください。",
                         form, "r",
                         "初期表示の4配信では全体のブロック率は1.66%（73件／4,400件）で、"
                         "夜の時間帯やURLあり・感嘆符ありの配信の率が高く出ます。件数が少ないため、偶然の差の可能性も大きい例です。",
                         ["式：ブロック率＝ブロック数÷配信数。特徴別の率は、その特徴の配信のブロック数合計÷配信数合計で、全体の率との比で比べます。",
                          "配信ごとのブロック数が管理画面で直接出ない場合は、日ごとのブロック増加数から自分で配信に割り当てた表を入力してください。その割り当て自体が結果に影響します。",
                          "差は偶然かもしれません。原因の断定はせず、次回の配信で確かめる候補として使ってください。"], js)
    add("line-block-rate-finder", "ブロック率の原因探し",
        "ブロック率の高い配信と共通する特徴を表示",
        "自前の集計ロジック（式をページ内に表示）",
        "相関の提示までで、原因は断定しません。", build_block_rate)

    return sites, desc
