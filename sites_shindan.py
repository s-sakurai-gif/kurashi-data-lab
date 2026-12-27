"""診断コンテンツ作成ツール（2026-12-27追加、無料）。

Claude Code設計書 ideas100-2/specs/080.md の診断生成ロジック
（加点方式・分岐方式、点検ルール、同点時の優先順位）を、
LINE用ではなくWeb/LP用に転用したもの。質問・選択肢・結果を入れると
試し遊び、単体HTMLファイル（自分のサイトに置ける診断ページ）、
シナリオ表CSV、保存用JSONを生成する。結果画面のボタン（CTA）で
メール登録・LINE登録ページへ誘導できる。処理はブラウザ内で完結。
"""
from sites100_common import esc

CSS = """
.sd{max-width:780px;margin:0 auto}
.sd label{display:block;font-weight:600;font-size:.92rem;margin:.6rem 0}
.sd input[type=text],.sd input[type=url],.sd textarea,.sd select{width:100%;min-height:44px;font:inherit;
padding:.45rem .6rem;margin-top:.25rem;border:1px solid var(--line,#ccc);border-radius:8px;background:#fff;color:inherit}
.sd textarea{min-height:70px}
.sd button{min-height:44px;font:inherit;font-weight:700;padding:.45rem 1rem;border-radius:999px;
border:1px solid var(--line,#ccc);background:#fff;color:inherit;cursor:pointer;margin:.2rem .2rem .2rem 0}
.sd button.main{background:#f3a847;border:0;color:#222}
.sd .card{border:1px solid var(--line,#ccc);border-radius:12px;padding:.8rem 1rem;margin:.8rem 0;background:#fff}
.sd .row{display:flex;gap:.5rem;flex-wrap:wrap;align-items:end}
.sd .row>label{flex:1;min-width:180px}
.sd .chk{display:inline-flex;align-items:center;gap:.25rem;font-weight:400;margin:.15rem .4rem .15rem 0}
.sd .out{border:2px solid #f3a847;border-radius:12px;padding:1rem 1.1rem;background:#fff;margin:1rem 0}
.sd .err{color:#b3261e}.sd .warn{color:#b06000}
.sd .note{color:var(--sub,#555);font-size:.9rem;line-height:1.7}
.sd .play-q{font-size:1.1rem;font-weight:700;margin:.6rem 0}
.sd .play-opt{display:block;width:100%;text-align:left;margin:.4rem 0}
"""

JS = r"""
var model=null,seq={q:0,r:0};
function $(id){return document.getElementById(id);}
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){
 return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
function newResult(name,text){seq.r++;return{key:'R'+seq.r,name:name||'',text:text||''};}
function newQuestion(text,opts){seq.q++;return{key:'Q'+seq.q,text:text||'',
 options:(opts||['','']).map(function(o){return{label:o,to:[],next:''};})};}
function sample(){
 seq={q:0,r:0};
 model={v:1,mode:'score',title:'休日の過ごし方タイプ診断',
  intro:'休日の過ごし方から、あなたのタイプを診断します。',
  ctaText:'診断結果をもっと詳しく受け取る',ctaUrl:'',
  results:[newResult('のんびり充電タイプ','家でゆっくり過ごして力をためるタイプです。'),
           newResult('おでかけ冒険タイプ','外に出て新しい発見を楽しむタイプです。'),
           newResult('コツコツ趣味タイプ','好きなことに時間を使って満たされるタイプです。')],
  questions:[]};
 var qs=[['休みの日の朝、最初にすることは？',['二度寝する','予定を確認して出かける','好きな作業を始める']],
  ['友だちから急に誘われたら？',['今日は家にいたい','すぐ行く','また今度にする']],
  ['休日の買い物は？',['ネットで済ませる','街を歩いて探す','専門店で選ぶ']],
  ['理想の夜の過ごし方は？',['早めに寝る','夜景を見にいく','趣味の時間にする']]];
 qs.forEach(function(q){var qq=newQuestion(q[0],q[1]);
  qq.options.forEach(function(o,i){o.to=['R'+(i+1)];});model.questions.push(qq);});
}
function render(){
 $('sd-mode').value=model.mode;$('sd-title').value=model.title;$('sd-intro').value=model.intro;
 $('sd-cta-text').value=model.ctaText;$('sd-cta-url').value=model.ctaUrl;
 var rh='';
 model.results.forEach(function(r,i){
  rh+='<div class="card"><strong>結果'+(i+1)+'（'+r.key+'）</strong>'
   +'<label>結果名<input type="text" data-r="'+i+'" data-f="name" value="'+esc(r.name)+'"></label>'
   +'<label>結果文<textarea data-r="'+i+'" data-f="text">'+esc(r.text)+'</textarea></label>'
   +'<button type="button" data-del-r="'+i+'">この結果を削除</button></div>';
 });
 $('sd-results').innerHTML=rh;
 var qh='';
 model.questions.forEach(function(q,qi){
  qh+='<div class="card"><strong>質問'+(qi+1)+'（'+q.key+'）</strong>'
   +'<label>質問文<input type="text" data-q="'+qi+'" data-f="text" value="'+esc(q.text)+'"></label>';
  q.options.forEach(function(o,oi){
   qh+='<div class="row"><label>選択肢'+(oi+1)+'<input type="text" data-q="'+qi+'" data-o="'+oi+'" data-f="label" value="'+esc(o.label)+'"></label>';
   if(model.mode==='score'){
    qh+='<div>加点先（最大2つ）<br>'+model.results.map(function(r){
      return '<label class="chk"><input type="checkbox" data-q="'+qi+'" data-o="'+oi+'" data-to="'+r.key+'"'
       +(o.to.indexOf(r.key)>=0?' checked':'')+'>'+esc(r.name||r.key)+'</label>';}).join('')+'</div>';
   }else{
    var targets=model.questions.map(function(x){return x.key;}).concat(model.results.map(function(x){return x.key;}));
    qh+='<label>次の行き先<select data-q="'+qi+'" data-o="'+oi+'" data-f="next"><option value="">選んでください</option>'
     +targets.map(function(t){return '<option value="'+t+'"'+(o.next===t?' selected':'')+'>'+t+'</option>';}).join('')
     +'</select></label>';
   }
   qh+='<button type="button" data-del-o="'+qi+':'+oi+'">選択肢を削除</button></div>';
  });
  qh+='<button type="button" data-add-o="'+qi+'">選択肢を追加</button>'
   +'<button type="button" data-del-q="'+qi+'">この質問を削除</button></div>';
 });
 $('sd-questions').innerHTML=qh;
 bind();
}
function bind(){
 document.querySelectorAll('[data-r]').forEach(function(e){
  e.addEventListener('input',function(){model.results[+e.dataset.r][e.dataset.f]=e.value;});});
 document.querySelectorAll('[data-q]').forEach(function(e){
  var ev=e.tagName==='SELECT'||e.type==='checkbox'?'change':'input';
  e.addEventListener(ev,function(){
   var q=model.questions[+e.dataset.q];
   if(e.dataset.to){
    var o=q.options[+e.dataset.o];
    if(e.checked){if(o.to.length>=2){e.checked=false;alert('加点先は最大2つまでです');return;}o.to.push(e.dataset.to);}
    else o.to=o.to.filter(function(x){return x!==e.dataset.to;});
   }else if(e.dataset.o!==undefined&&e.dataset.o!==''){q.options[+e.dataset.o][e.dataset.f]=e.value;}
   else q[e.dataset.f]=e.value;
  });});
 document.querySelectorAll('[data-del-r]').forEach(function(b){b.onclick=function(){
  var key=model.results[+b.dataset.delR].key;
  model.results.splice(+b.dataset.delR,1);
  model.questions.forEach(function(q){q.options.forEach(function(o){
   o.to=o.to.filter(function(x){return x!==key;});if(o.next===key)o.next='';});});
  render();};});
 document.querySelectorAll('[data-del-q]').forEach(function(b){b.onclick=function(){
  var key=model.questions[+b.dataset.delQ].key;
  model.questions.splice(+b.dataset.delQ,1);
  model.questions.forEach(function(q){q.options.forEach(function(o){if(o.next===key)o.next='';});});
  render();};});
 document.querySelectorAll('[data-add-o]').forEach(function(b){b.onclick=function(){
  model.questions[+b.dataset.addO].options.push({label:'',to:[],next:''});render();};});
 document.querySelectorAll('[data-del-o]').forEach(function(b){b.onclick=function(){
  var p=b.dataset.delO.split(':');model.questions[+p[0]].options.splice(+p[1],1);render();};});
}
function validate(){
 var errs=[],warns=[];
 if(model.results.length<2||model.results.length>8)errs.push('結果は2〜8個にしてください（今は'+model.results.length+'個）。');
 if(model.questions.length<3||model.questions.length>15)errs.push('質問は3〜15個にしてください（今は'+model.questions.length+'個）。');
 model.results.forEach(function(r,i){
  if(!r.name.trim())errs.push('結果'+(i+1)+'の名前が空です。');
  if(!r.text.trim())errs.push('結果'+(i+1)+'の結果文が空です。');
  if(/https?:\/\//.test(r.text))warns.push('結果'+(i+1)+'の文にリンクがあります。公開前にリンク先を確認してください。');
 });
 var scored={};
 model.questions.forEach(function(q,qi){
  if(!q.text.trim())errs.push('質問'+(qi+1)+'の質問文が空です。');
  if(q.options.length<2||q.options.length>6)errs.push('質問'+(qi+1)+'の選択肢は2〜6個にしてください。');
  var seen={};
  q.options.forEach(function(o,oi){
   if(!o.label.trim())errs.push('質問'+(qi+1)+'の選択肢'+(oi+1)+'の名前が空です。');
   if(seen[o.label])errs.push('質問'+(qi+1)+'で選択肢名「'+o.label+'」が重複しています。');
   seen[o.label]=1;
   o.to.forEach(function(t){scored[t]=1;});
   if(model.mode==='branch'&&!o.next)errs.push('質問'+(qi+1)+'の選択肢'+(oi+1)+'の行き先が未選択です。');
  });
  if(model.mode==='score'&&q.options.every(function(o){return o.to.length===0;}))
   errs.push('質問'+(qi+1)+'は、どの選択肢にも加点先がありません。');
 });
 if(model.mode==='score')model.results.forEach(function(r,i){
  if(!scored[r.key])warns.push('結果'+(i+1)+'（'+r.name+'）には加点される選択肢がありません。この結果は出ません。');});
 if(model.mode==='branch'){
  var qkeys={};model.questions.forEach(function(q){qkeys[q.key]=q;});
  var state={},cycle=null;
  function dfs(q){
   state[q.key]=1;
   for(var i=0;i<q.options.length;i++){var n=q.options[i].next;
    if(qkeys[n]){if(state[n]===1){cycle=[q.key,n];return true;}
     if(!state[n]&&dfs(qkeys[n]))return true;}}
   state[q.key]=2;return false;
  }
  model.questions.forEach(function(q){if(!state[q.key])dfs(q);});
  if(cycle)errs.push(cycle[0]+'から'+cycle[1]+'へ戻る分岐があり、診断が終わりません。行き先を見直してください。');
  var reach={},stack=[model.questions[0].key];
  while(stack.length){var k=stack.pop();if(reach[k])continue;reach[k]=1;
   if(qkeys[k])qkeys[k].options.forEach(function(o){stack.push(o.next);});}
  model.questions.forEach(function(q,i){if(!reach[q.key])warns.push('質問'+(i+1)+'（'+q.key+'）には到達できません。');});
  model.results.forEach(function(r,i){if(!reach[r.key])warns.push('結果'+(i+1)+'（'+r.name+'）には行き着く選択肢がありません。');});
  if(!model.results.some(function(r){return reach[r.key];}))errs.push('結果へ行く選択肢がありません。');
 }
 if(model.ctaUrl&&!/^https?:\/\//.test(model.ctaUrl))errs.push('CTAのURLは http:// または https:// で始まる形にしてください。');
 return{errs:errs,warns:warns};
}
var play=null;
function startPlay(){
 play={qi:0,scores:{},done:false};
 model.results.forEach(function(r){play.scores[r.key]=0;});
 drawPlay();
}
function drawPlay(){
 var box=$('sd-play');
 if(play.done)return;
 var q=model.questions[play.qi];
 box.innerHTML='<p class="note">'+esc(model.intro)+'</p><p class="play-q">Q'+(play.qi+1)+'. '+esc(q.text)+'</p>'
  +q.options.map(function(o,i){return '<button type="button" class="play-opt" data-play="'+i+'">'+esc(o.label)+'</button>';}).join('');
 box.querySelectorAll('[data-play]').forEach(function(b){b.onclick=function(){
  var o=q.options[+b.dataset.play];
  if(model.mode==='score'){
   o.to.forEach(function(t){play.scores[t]++;});
   play.qi++;
   if(play.qi>=model.questions.length){
    var best=model.results[0];
    model.results.forEach(function(r){if(play.scores[r.key]>play.scores[best.key])best=r;});
    finishPlay(best,'各結果の合計点: '+model.results.map(function(r){
     return esc(r.name)+' '+play.scores[r.key]+'点';}).join(' / '));
   }else drawPlay();
  }else{
   if(o.next.charAt(0)==='R'){
    finishPlay(model.results.filter(function(r){return r.key===o.next;})[0],'');
   }else{
    play.qi=model.questions.findIndex(function(x){return x.key===o.next;});
    drawPlay();
   }
  }
 };});
}
function finishPlay(r,note){
 play.done=true;
 $('sd-play').innerHTML='<p class="play-q">【結果】'+esc(r.name)+'</p><p>'+esc(r.text)+'</p>'
  +(note?'<p class="note">'+note+'</p>':'')
  +(model.ctaUrl?'<p><a href="'+esc(model.ctaUrl)+'" target="_blank" rel="noopener"><button type="button" class="main">'
    +esc(model.ctaText||'詳しく見る')+'</button></a></p>':'')
  +'<button type="button" id="sd-retry">最初からやり直す</button>';
 $('sd-retry').onclick=startPlay;
}
function download(name,text,type){
 var a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([text],{type:type||'text/plain;charset=utf-8'}));
 a.download=name;a.click();setTimeout(function(){URL.revokeObjectURL(a.href);},2000);
}
function csvText(){
 function cell(s){s=String(s==null?'':s);
  if(/^[=+\-@\t\r]/.test(s))s="'"+s;
  return '"'+s.replace(/"/g,'""')+'"';}
 var rows=[['ステップID','種別','表示文','選択肢番号','選択肢名','次のステップ','加点先']];
 rows.push(['INTRO','導入',model.intro,'','','','']);
 model.questions.forEach(function(q,qi){
  q.options.forEach(function(o,oi){
   var next=model.mode==='branch'?o.next:(qi+1<model.questions.length?model.questions[qi+1].key:'結果判定');
   var to=o.to.map(function(k){var r=model.results.filter(function(x){return x.key===k;})[0];
    return r?r.name:k;}).join('/');
   rows.push([q.key,'質問',q.text,oi+1,o.label,next,to]);
  });
 });
 model.results.forEach(function(r){rows.push([r.key,'結果',r.name+'：'+r.text,'','','','']);});
 return '\ufeff'+rows.map(function(r){return r.map(cell).join(',');}).join('\r\n');
}
function standaloneHtml(){
 var data=JSON.stringify(model).replace(/</g,'\\u003c');
 var player=[
  'var M=__DATA__,qi=0,scores={};M.results.forEach(function(r){scores[r.key]=0;});',
  'function e(s){return String(s).replace(/[&<>"\']/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",\'"\':"&quot;","\'":"&#39;"}[c];});}',
  'function draw(){var q=M.questions[qi];document.getElementById("app").innerHTML=',
  '"<p>"+e(M.intro)+"</p><h2>Q"+(qi+1)+". "+e(q.text)+"</h2>"+q.options.map(function(o,i){',
  'return \'<button class="opt" onclick="pick(\'+i+\')">\'+e(o.label)+"</button>";}).join("");}',
  'function finish(r){document.getElementById("app").innerHTML="<h2>【結果】"+e(r.name)+"</h2><p>"+e(r.text)+"</p>"',
  '+(M.ctaUrl?\'<p><a class="cta" href="\'+e(M.ctaUrl)+\'">\'+e(M.ctaText||"詳しく見る")+"</a></p>":"")',
  '+\'<button class="opt" onclick="location.reload()">最初からやり直す</button>\';}',
  'function pick(i){var o=M.questions[qi].options[i];',
  'if(M.mode==="score"){o.to.forEach(function(t){scores[t]++;});qi++;',
  'if(qi>=M.questions.length){var best=M.results[0];',
  'M.results.forEach(function(r){if(scores[r.key]>scores[best.key])best=r;});finish(best);}else draw();}',
  'else if(o.next.charAt(0)==="R"){finish(M.results.filter(function(r){return r.key===o.next;})[0]);}',
  'else{qi=M.questions.findIndex(function(x){return x.key===o.next;});draw();}}',
  'draw();'
 ].join('\n').replace('__DATA__',data);
 return '<!DOCTYPE html>\n<html lang="ja"><head><meta charset="utf-8">'
  +'<meta name="viewport" content="width=device-width,initial-scale=1">'
  +'<title>'+esc(model.title)+'</title><style>'
  +'body{font-family:sans-serif;max-width:640px;margin:2rem auto;padding:0 1rem;line-height:1.7}'
  +'.opt{display:block;width:100%;text-align:left;min-height:48px;margin:.5rem 0;padding:.6rem 1rem;'
  +'font:inherit;border:1px solid #ccc;border-radius:10px;background:#fff;cursor:pointer}'
  +'.cta{display:inline-block;background:#f3a847;color:#222;font-weight:700;padding:.7rem 1.4rem;'
  +'border-radius:999px;text-decoration:none}</style></head><body>'
  +'<h1>'+esc(model.title)+'</h1><div id="app"></div>'
  +'<script>'+player+'<\/script></body></html>';
}
function generate(){
 var v=validate(),box=$('sd-check');
 box.innerHTML='<p><strong>点検: エラー'+v.errs.length+'件・注意'+v.warns.length+'件</strong></p>'
  +v.errs.map(function(e){return '<p class="err">【エラー】'+esc(e)+'</p>';}).join('')
  +v.warns.map(function(e){return '<p class="warn">【注意】'+esc(e)+'</p>';}).join('');
 if(v.errs.length){$('sd-output').style.display='none';return;}
 $('sd-output').style.display='block';
 startPlay();
}
function productName(title){
 var t=(title||'').split(/[|｜\-–—:：]/)[0].trim();
 return t.length>=2&&t.length<=40?t:'この商品';
}
function generateFromLp(data){
 var name=productName(data.title);
 var heads=(data.headings||[]).filter(function(h){return h.length>=4&&h.length<=60;});
 var pains=heads.filter(function(h){return /悩|困|不安|失敗|できない|つらい|面倒|損|後悔/.test(h);});
 var benefits=heads.filter(function(h){return /できる|解決|改善|簡単|無料|安心|サポート|実績|選ばれ/.test(h);});
 seq={q:0,r:0};
 var r1=newResult('今すぐ始めるのが合うタイプ',
  name+'の内容は、今のあなたの状況に合っています。まずは公式ページで詳細を確認してください。'
  +(benefits[0]?'（'+benefits[0]+'）':''));
 var r2=newResult('比較してから決めるタイプ',
  '条件を比べながら決めたいタイプです。'+name+'の料金・条件を他と比べて、納得してから始めてください。');
 var r3=newResult('情報収集から始めるタイプ',
  'まずは情報収集が合うタイプです。'+name+'の公式ページで、内容と注意点を落ち着いて確認してください。');
 function q(text,opts){var qq=newQuestion(text,opts.map(function(o){return o[0];}));
  qq.options.forEach(function(o,i){o.to=[opts[i][1]];});return qq;}
 var painQ=pains[0]?('「'+pains[0]+'」という悩みに当てはまりますか？')
  :(name+'を使いたい理由に一番近いのは？');
 model={v:1,mode:'score',title:name+' あなたに合うか診断',
  intro:'5つの質問で、'+name+'があなたに合うかを診断します。',
  ctaText:(data.ctas&&data.ctas[0])||'公式ページで詳しく見る',ctaUrl:data.url,
  results:[r1,r2,r3],
  questions:[
   q(painQ,[['強く当てはまる','R1'],['少し当てはまる','R2'],['あまり当てはまらない','R3']]),
   q('始める時期の希望は？',[['できるだけ早く始めたい','R1'],['条件が合えば始めたい','R2'],['まだ決めていない','R3']]),
   q('決めるときに一番大事なのは？',[['手軽さ・始めやすさ','R1'],['料金と条件の納得感','R2'],['評判や事例の確認','R3']]),
   q('これまでの経験は？',[['似たものを使って不満があった','R1'],['使ったことはある','R2'],['初めてでよく分からない','R3']]),
   q('今の気持ちに一番近いのは？',[['早く解決したい','R1'],['失敗したくない','R2'],['もう少し調べたい','R3']])
  ]};
 render();generate();
}
function loadOcr(){
 return new Promise(function(resolve,reject){
  if(window.Tesseract){resolve();return;}
  var s=document.createElement('script');
  s.src='https://cdn.jsdelivr.net/npm/tesseract.js@5/dist/tesseract.min.js';
  s.onload=resolve;s.onerror=reject;document.head.appendChild(s);
 });
}
function generateFromText(text){
 var lines=text.split('\n').map(function(s){return s.trim();})
  .filter(function(s){return s.length>=2;});
 generateFromLp({title:lines[0]||'',headings:lines,ctas:[],url:''});
}
document.addEventListener('DOMContentLoaded',function(){
 sample();render();
 $('sd-ocr-run').onclick=function(){
  var files=$('sd-ocr-files').files,st=$('sd-ocr-status');
  if(!files.length){st.textContent='画像ファイルを選んでください。';return;}
  st.textContent='読み取り準備中…（初回は辞書の読み込みに時間がかかります）';
  loadOcr().then(function(){
   var texts=[],i=0;
   function next(){
    if(i>=files.length){
     $('sd-ocr-text').value=texts.join('\n');
     st.textContent='読み取り完了。文章を確認・修正してから診断を作ってください。';
     return;
    }
    st.textContent='読み取り中… '+(i+1)+' / '+files.length+'枚目';
    Tesseract.recognize(files[i],'jpn+eng').then(function(r){
     texts.push(r.data.text.replace(/([぀-ヿ一-鿿])[ \t　]+(?=[぀-ヿ一-鿿])/g,'$1'));
     i++;next();
    }).catch(function(){st.textContent='読み取れませんでした。文字が大きく写る画像でお試しください。';});
   }
   next();
  }).catch(function(){st.textContent='読み取り機能を読み込めませんでした。通信環境を確認してください。';});
 };
 $('sd-ocr-generate').onclick=function(){
  var t=$('sd-ocr-text').value.trim();
  if(!t){$('sd-ocr-status').textContent='先に画像を読み取るか、文章を入れてください。';return;}
  generateFromText(t);
  $('sd-ocr-status').textContent='生成しました。下の編集欄で文面を直してから使ってください。';
 };
 $('sd-ocr-copy').onclick=function(){
  var t=$('sd-ocr-text');
  t.select();document.execCommand('copy');
  $('sd-ocr-status').textContent='コピーしました。';
 };
 $('sd-lp-generate').onclick=function(){
  var url=$('sd-lp-url').value.trim(),st=$('sd-lp-status');
  if(!/^https?:\/\//.test(url)){st.textContent='http:// または https:// で始まるURLを入力してください。';return;}
  st.textContent='ページを読み取っています…';
  fetch('/lp-fetch.php',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},
   body:'url='+encodeURIComponent(url)})
  .then(function(r){return r.json();})
  .then(function(d){
   if(!d.ok){st.textContent=d.error||'読み取れませんでした。';return;}
   generateFromLp(d);
   st.textContent='生成しました。下の編集欄で文面を直してから使ってください。';
  })
  .catch(function(){st.textContent='読み取れませんでした。時間をおいてお試しください。';});
 };
 $('sd-mode').addEventListener('change',function(){model.mode=this.value;render();});
 [['sd-title','title'],['sd-intro','intro'],['sd-cta-text','ctaText'],['sd-cta-url','ctaUrl']]
 .forEach(function(p){$(p[0]).addEventListener('input',function(){model[p[1]]=this.value;});});
 $('sd-add-r').onclick=function(){model.results.push(newResult('',''));render();};
 $('sd-add-q').onclick=function(){model.questions.push(newQuestion(''));render();};
 $('sd-sample').onclick=function(){sample();render();};
 $('sd-generate').onclick=generate;
 $('sd-dl-html').onclick=function(){download('shindan.html',standaloneHtml(),'text/html;charset=utf-8');};
 $('sd-dl-csv').onclick=function(){download('shindan-scenario.csv',csvText(),'text/csv;charset=utf-8');};
 $('sd-dl-json').onclick=function(){download('shindan.json',JSON.stringify(model,null,2),'application/json');};
 $('sd-load-json').addEventListener('change',function(){
  var f=this.files[0];if(!f)return;
  if(f.size>1024*1024){alert('このファイルは読み込めません（1MBを超えています）。');return;}
  f.text().then(function(t){
   try{var m=JSON.parse(t);
    if(m.v!==1||!Array.isArray(m.results)||!Array.isArray(m.questions))throw new Error('bad');
    model=m;seq={q:0,r:0};
    model.questions.forEach(function(q){seq.q=Math.max(seq.q,+q.key.slice(1)||0);});
    model.results.forEach(function(r){seq.r=Math.max(seq.r,+r.key.slice(1)||0);});
    render();
   }catch(e){alert('このファイルは読み込めません。このツールで保存したJSONを選んでください。');}
  });
 });
});
"""

BODY = """
<h1>診断コンテンツ作成ツール（無料）</h1>
<p>LPのURLを入れるだけで、診断コンテンツの下書きを自動生成できます。
質問・選択肢・結果は自由に編集でき、試し遊びで動きを確認したら
単体HTMLファイルをダウンロードして、自分のサイトやLPに置くだけで公開できます。
結果画面のボタンからメール登録・LINE登録ページへ誘導する形にもできます。</p>
<p class="sd"><span class="note">URL自動生成では、入力したURLのページをサーバーで読み取ります（内容は保存しません）。
編集欄に入力した内容と画像はこの端末の中だけで処理し、送信しません（OCRの辞書読み込みと利用状況の集計は別です）。
個人情報・秘密情報は書かないでください。</span></p>
<div class="sd">
<h2>LPのURLから自動生成</h2>
<p class="note">商品・サービスのLP URLを入れると、ページの見出しを読み取って診断の下書きを自動で作ります。
生成後は下の編集欄で自由に直せます。読み取った内容は保存しません。
自分のLP、または利用を許可されたページのURLを使ってください。</p>
<label>LPのURL<input type="url" id="sd-lp-url" placeholder="https://example.com/lp"></label>
<p><button type="button" class="main" id="sd-lp-generate">URLから診断を作る</button>
<span class="note" id="sd-lp-status" aria-live="polite"></span></p>
<h2>画像から読み取る（OCR）</h2>
<p class="note">LPのスクリーンショットなどの画像を選ぶと、この端末の中で文字を読み取って文書化します。
画像は送信しません。読み取った文章は直してから診断生成に使えます。</p>
<label>画像ファイル（PNG・JPEG・WebP、複数可）
<input type="file" id="sd-ocr-files" accept="image/png,image/jpeg,image/webp" multiple></label>
<p><button type="button" class="main" id="sd-ocr-run">画像を読み取る</button>
<span class="note" id="sd-ocr-status" aria-live="polite"></span></p>
<label>読み取った文章（編集できます）
<textarea id="sd-ocr-text" placeholder="OCR結果がここに入ります"></textarea></label>
<p><button type="button" id="sd-ocr-generate">この文章から診断を作る</button>
<button type="button" id="sd-ocr-copy">文章をコピー</button></p>
<h2>診断の編集</h2>
<label>診断の方式
<select id="sd-mode">
<option value="score">加点方式（タイプ診断）: 選択肢ごとに結果へ加点し、合計が最も多い結果を出す</option>
<option value="branch">分岐方式: 選択肢ごとに次の質問か結果を決める</option>
</select></label>
<label>診断名<input type="text" id="sd-title"></label>
<label>導入文<textarea id="sd-intro"></textarea></label>
<div class="row">
<label>結果画面のボタン文言（CTA）<input type="text" id="sd-cta-text"></label>
<label>ボタンのリンク先URL（メール登録・LINE登録ページなど。空欄ならボタンなし）
<input type="url" id="sd-cta-url" placeholder="https://example.com/register"></label>
</div>
<h2>結果（2〜8個）</h2>
<div id="sd-results"></div>
<button type="button" id="sd-add-r">結果を追加</button>
<h2>質問（3〜15個、選択肢は各2〜6個）</h2>
<div id="sd-questions"></div>
<button type="button" id="sd-add-q">質問を追加</button>
<p>
<button type="button" class="main" id="sd-generate">点検して生成する</button>
<button type="button" id="sd-sample">サンプルに戻す</button>
<button type="button" id="sd-dl-json">入力をJSONで保存</button>
<label style="display:inline-block">JSONを読み込む<input type="file" id="sd-load-json" accept=".json,application/json"></label>
</p>
<div class="out" id="sd-check" aria-live="polite"><p class="note">「点検して生成する」を押すと、抜け漏れ（行き着かない結果、分岐の循環など）を点検します。</p></div>
<div id="sd-output" style="display:none">
<h2>試してみる</h2>
<div class="out" id="sd-play"></div>
<h2>ダウンロード</h2>
<p>
<button type="button" class="main" id="sd-dl-html">診断ページ（単体HTML）を保存</button>
<button type="button" id="sd-dl-csv">シナリオ表（CSV）を保存</button>
</p>
<p class="note">単体HTMLは、そのまま自分のサーバーやLPに置いて使えます。回答の保存・集計は含まれません。
回答を保存・分析する場合は、利用目的の通知などを自社で確認してください。</p>
</div>

<h2>使い方</h2>
<p>①方式を選ぶ ②結果を先に書く ③質問と選択肢を書き、加点先（または行き先）を選ぶ
④「点検して生成する」でエラーがないか確認する ⑤試し遊びで動きを見て、単体HTMLを保存して公開する。
同点の場合は、結果の並びが先のものを出します。</p>

<h2>出典と前提</h2>
<p>診断ロジックは、加点方式（選択肢ごとに結果へ1点、最大2結果まで）と分岐方式（選択肢ごとに
次の質問・結果を指定）の2方式で、循環分岐と到達できない結果を自動検出します。
結果文は公開する広告・案内文になります。医療・健康・美容・投資に関する表現は、
薬機法・景表法などに触れないか公開前にご自身で確認してください。本ツールは結果文の適法性を判定しません。
病名・症状の診断を示す用途や「100%当たる」などの的中保証には使わないでください。更新日: 2026年12月27日。</p>
</div>
<noscript><p>このツールにはJavaScriptが必要です。</p></noscript>
"""


def register(ctx):
    def build(site):
        body = BODY + f"<style>{CSS}</style><script>{JS}</script>"
        return {"index.html": ctx["page"](
            site, "診断コンテンツ作成ツール（無料）",
            "質問・選択肢・結果を入れるだけでタイプ診断を作れます。試し遊び、単体HTMLダウンロード、結果画面から登録ページへの誘導ボタン付き。登録不要・無料。",
            body, "", hub="work-analytics",
            full_title="診断コンテンツ作成ツール（無料・登録不要） | くらしデータラボ")}
    sites = [{"slug": "shindan-maker",
              "name": "診断コンテンツ作成ツール",
              "build": build, "needs": None,
              "source": "自前作成の診断生成ロジック（加点方式・分岐方式）",
              "licence": "前提をページ内に表示",
              "note": "結果文の適法性は判定しません。公開前にご自身で確認してください。"}]
    desc = {"shindan-maker": (
        "診断コンテンツ作成ツール",
        "質問と結果を入れるだけでタイプ診断を作成。単体HTMLでダウンロードして自分のサイトに置けます")}
    return sites, desc
