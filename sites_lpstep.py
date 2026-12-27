"""LP＋ステップメール生成ツール（櫻井専用・管理画面配下）。

設計メモ workspace/user/files/LP.md と marketing-framework-docs の原則
（3WHY=必要性/選ぶ理由/今買う理由、買わない理由の消去、追撃QAは量を惜しまない、
CTA前にフリクションを追加しない、PUSHは週2回以下、コピーの具体化）を実装。
メールは送らない。原稿CSVとLP一式の生成まで。生成はルールベース（外部AI未使用）。
"""
HTML = r"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>LP＋ステップメール生成 | くらしデータラボ管理</title>
<style>
body{font-family:sans-serif;max-width:920px;margin:1.5rem auto;padding:0 1rem;line-height:1.7;color:#222}
label{display:block;font-weight:600;font-size:.92rem;margin:.6rem 0}
input,textarea,select{width:100%;min-height:44px;font:inherit;padding:.45rem .6rem;margin-top:.25rem;
border:1px solid #ccc;border-radius:8px;box-sizing:border-box}
textarea{min-height:70px}
button{min-height:44px;font:inherit;font-weight:700;padding:.45rem 1.1rem;border-radius:999px;
border:1px solid #ccc;background:#fff;cursor:pointer;margin:.25rem .25rem .25rem 0}
button.main{background:#f3a847;border:0}
.card{border:1px solid #ddd;border-radius:12px;padding:1rem;margin:1rem 0}
.out{border:2px solid #f3a847;border-radius:12px;padding:1rem;margin:1rem 0;white-space:pre-wrap}
.note{color:#555;font-size:.9rem}
.err{color:#b3261e}.warn{color:#b06000}
.row{display:flex;gap:.6rem;flex-wrap:wrap}.row>label{flex:1;min-width:200px}
</style></head><body>
<h1>LP＋ステップメール生成（専用）</h1>
<p class="note">メールは送りません。LP一式とステップメール原稿（CSV）を作るだけです。
配信は配信ツールで行ってください。入力に無い数字・お客様の声・期限は生成しません。</p>

<div class="card"><h2>入力</h2>
<label>商品名<input id="f-name" type="text"></label>
<label>商品情報（説明テキスト。LP URLの場合は先に診断作成ツールの取得結果等を貼る）
<textarea id="f-product"></textarea></label>
<div class="row">
<label>カテゴリ<select id="f-cat">
<option>物販</option><option>教育・講座</option><option>情報商材</option><option>BtoBサービス</option>
<option>健康食品</option><option>化粧品</option><option>医療・美容</option><option>その他</option></select></label>
<label>販売価格（円）<input id="f-price" type="number" min="0"></label>
<label>支払い<select id="f-pay"><option>一括</option><option>分割</option><option>月額・定期</option></select></label>
</div>
<div class="row">
<label>販売方法<select id="f-method"><option>LPで直接購入</option><option>無料オファー→販売</option>
<option>個別相談・説明会→販売</option></select></label>
<label>決済・申込先URL<input id="f-cta" type="url" placeholder="https://"></label>
</div>
<label>ターゲット（年齢・立場・今の悩み・すでに試したこと）<textarea id="f-target"></textarea></label>
<div class="row">
<label>決める人<select id="f-decider"><option>本人だけ</option><option>家族の同意が要る</option>
<option>決裁者・稟議が要る</option></select></label>
<label>理解の難しさ<select id="f-understand"><option>見れば分かる</option><option>説明が要る</option>
<option>新しい考え方の理解が要る</option></select></label>
<label>売り手の知名度<select id="f-fame"><option>知られている</option><option>一部で知られている</option>
<option>無名</option></select></label>
<label>返金・保証<select id="f-refund"><option>あり</option><option>条件つき</option><option>なし</option></select></label>
</div>
<label>競合・代わりの手段と、違い（1文）<textarea id="f-diff"></textarea></label>
<label>証拠（実績の数字・お客様の声・資格。出典付き。無ければ空欄）
<textarea id="f-proof"></textarea></label>
<label>特典・保証・返金条件・締切（実在するものだけ。締切が空なら期限文言は出しません）
<textarea id="f-offer"></textarea></label>
<label>NG表現（カンマ区切り）<input id="f-ng" type="text"></label>
<div class="row">
<label>販売者名<input id="f-seller" type="text"></label>
<label>住所<input id="f-address" type="text"></label>
<label>連絡先<input id="f-contact" type="text"></label>
</div>
<div class="row">
<label>送信者名<input id="f-from" type="text"></label>
<label>ブランド色<input id="f-color" type="color" value="#f3a847"></label>
<label>トーン<select id="f-tone"><option>丁寧</option><option>親しみ</option><option>専門的</option></select></label>
</div>
<p><button class="main" id="run">生成する</button></p>
</div>

<div id="result"></div>

<script>
function $(id){return document.getElementById(id);}
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){
 return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
function val(id){return $(id).value.trim();}
var OBJECTIONS=['高い','自分に合うか分からない','怪しい・信用できない','今じゃなくていい',
 '使いこなせるか不安','家族・周囲に反対される','解約・返品できるか不安','他と比べてどうなのか',
 '効果が出るまでどれくらいかかるか','面倒そう','個人情報の扱いが不安','サポートはあるか'];
var PLANS={
 low:[[0,'登録のお礼・特典・オファー紹介','今買う理由'],[1,'悩みへの共感と放置の損','必要性'],
  [2,'解決策と証拠','選ぶ理由'],[4,'不安への回答・保証','選ぶ理由'],
  [6,'締切前日（無ければお客様の声）','今買う理由'],[7,'締切当日（無ければ最後のおすすめ）','今買う理由']],
 mid:[[0,'登録のお礼・特典・予告','必要性'],[1,'悩みへの共感','必要性'],[3,'悩みの原因','必要性'],
  [5,'解決の考え方','必要性'],[7,'事例','選ぶ理由'],[9,'よくある失敗と選ぶ基準','選ぶ理由'],
  [11,'販売開始の予告','今買う理由'],[13,'販売開始','今買う理由'],[15,'よくある質問','選ぶ理由'],
  [17,'お客様の声','選ぶ理由'],[20,'締切前日','今買う理由'],[21,'締切当日','今買う理由']],
 high:[[0,'登録のお礼と予告','必要性'],[2,'悩みへの共感','必要性'],[4,'悩みの原因','必要性'],
  [6,'解決の考え方','必要性'],[8,'事例','選ぶ理由'],[10,'選ぶときの基準','選ぶ理由'],
  [12,'他との違い1','選ぶ理由'],[15,'他との違い2','選ぶ理由'],[18,'他との違い3','選ぶ理由'],
  [20,'相談・説明会の案内','今買う理由'],[23,'相談で分かること・FAQ','選ぶ理由'],
  [26,'相談した人の事例','選ぶ理由'],[28,'相談枠の締切（実在する場合のみ）','今買う理由'],
  [30,'最後のご連絡（ブレイクアップ）','今買う理由']]
};
function difficulty(){
 var price=+val('f-price')||0;
 if(val('f-pay')==='月額・定期')price*=12;
 var score=(price>=100000?2:price>=10000?1:0)
  +$('f-understand').selectedIndex+$('f-decider').selectedIndex
  +$('f-fame').selectedIndex+$('f-refund').selectedIndex;
 return {score:score,level:score>=7?'high':score>=4?'mid':'low',
  label:score>=7?'高（14通/30日）':score>=4?'中（12通/21日）':'低（6通/7日）'};
}
function download(name,text,type){
 var a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([text],{type:type||'text/plain;charset=utf-8'}));
 a.download=name;a.click();setTimeout(function(){URL.revokeObjectURL(a.href);},2000);
}
var lastMails=[],lastLp='';
function generate(){
 var name=val('f-name')||'商品',target=val('f-target'),diff=val('f-diff'),
  proof=val('f-proof'),offer=val('f-offer'),cta=val('f-cta'),cat=val('f-cat');
 var d=difficulty();
 var why={
  need:target?target+'という悩みを放置すると、損が積み重なります。':'【要確認】ターゲットの悩みを入力してください。',
  me:diff||'【要確認】競合との違いを1文で入力してください。',
  now:offer||'締切・特典の入力が無いため、期限の文言は出しません。'
 };
 var footer='\n\n---\n'+val('f-from')+'\n'+val('f-seller')+'\n'+val('f-address')+'\n'+val('f-contact')
  +'\n配信停止は配信ツールの停止リンクから行えます。';
 lastMails=PLANS[d.level].map(function(p,i){
  var obj=OBJECTIONS[i%OBJECTIONS.length];
  var subject=(name+'｜'+p[1]).slice(0,35);
  var body='こんにちは、'+val('f-from')+'です。\n\n'
   +'【問題提起】'+(target||'今の悩み')+'、そのままにしていませんか。\n\n'
   +'【深掘り】「'+obj+'」と感じるのは自然です。多くの方がここで止まります。\n\n'
   +'【解決】'+name+'は、'+(diff||'従来のやり方とは違う形')+'で進められます。'
   +(proof&&/事例|声|証拠/.test(p[1])?'\n\n'+proof:'')
   +(offer&&/締切|販売|案内/.test(p[1])?'\n\n'+offer:'')
   +'\n\n詳しくはこちら: '+(cta||'【申込先URL未入力】')+footer;
  return {no:i+1,day:p[0],purpose:p[1],why:p[2],obj:obj,subject:subject,
   pre:p[1]+'についてお伝えします',body:body,
   ctaText:'詳しく見る',ctaUrl:cta};
 });
 var faqs=OBJECTIONS.slice(0,8).map(function(o){
  return '<h3>Q. '+esc(o)+'のでは？</h3><p>A. 【要記入】この不安を消す具体的な回答を書いてください。</p>';
 }).join('');
 lastLp='<!DOCTYPE html>\n<html lang="ja"><head><meta charset="utf-8">'
  +'<meta name="viewport" content="width=device-width,initial-scale=1">'
  +'<title>'+esc(name)+'</title><style>body{font-family:sans-serif;max-width:760px;margin:0 auto;'
  +'padding:1rem;line-height:1.8}h1{font-size:1.7rem}.cta{display:inline-block;background:'
  +esc(val('f-color'))+';color:#222;font-weight:700;padding:.8rem 1.6rem;border-radius:999px;'
  +'text-decoration:none}.ph{border:2px dashed #bbb;padding:2rem;text-align:center;color:#777}</style></head><body>'
  +'<h1>'+esc(target||name)+'</h1><p>'+esc(why.need)+'</p>'
  +'<p><a class="cta" href="'+esc(cta)+'">詳しく見る</a></p>'
  +'<h2>こんな悩みはありませんか</h2><p>'+esc(target)+'</p>'
  +'<h2>原因</h2><p>【要記入】悩みの原因を具体的に書いてください（抽象→具体）。</p>'
  +'<h2>解決策: '+esc(name)+'</h2><p>'+esc(why.me)+'</p>'
  +'<h2>証拠</h2>'+(proof?'<p>'+esc(proof)+'</p>':'<div class="ph">証拠・お客様の声の差し替え枠（入力に無い数字・声は作りません）</div>')
  +'<h2>中身・使い方</h2><p>'+esc(val('f-product'))+'</p>'
  +'<h2>価格・特典・保証</h2><p>'+esc(val('f-price'))+'円（'+esc(val('f-pay'))+'）'
  +(offer?'<br>'+esc(offer):'')+'</p>'
  +'<h2>よくある質問</h2>'+faqs
  +'<p><a class="cta" href="'+esc(cta)+'">申し込む</a></p>'
  +'<footer><p><a href="tokushoho.html">特定商取引法に基づく表記</a> / '
  +'<a href="privacy.html">プライバシーポリシー</a> / お問い合わせ: '+esc(val('f-contact'))+'</p></footer>'
  +'</body></html>';
 var checks=[];
 lastMails.forEach(function(m){
  if(m.subject.length>35)checks.push('【エラー】'+m.no+'通目の件名が35文字超');
  if(!val('f-seller')||!val('f-address'))checks.push('【エラー】送信者表示（販売者名・住所）が未入力');
 });
 if(!offer&&/本日限り|残りわずか|締切/.test(lastMails.map(function(m){return m.body;}).join('')))
  checks.push('【注意】締切入力が無いのに期限に触れる通があります。本文を確認してください。');
 var ng=val('f-ng').split(',').map(function(s){return s.trim();}).filter(Boolean);
 var danger=[];
 if(/誰でも稼げる|確実に儲かる|絶対に稼げる/.test(val('f-product')+offer))danger.push('収益保証の表現');
 if(/治る|完治/.test(val('f-product')+offer))danger.push('病気が治るとする表現');
 if(['健康食品','化粧品','医療・美容'].indexOf(cat)>=0)
  danger.push(cat+'カテゴリ: 薬機法・医療広告の禁止表現チェックが必要');
 ng.forEach(function(w){
  if((lastLp+lastMails.map(function(m){return m.body;}).join('')).indexOf(w)>=0)
   checks.push('【エラー】NG表現「'+w+'」が含まれています');
 });
 var perWeek={};
 lastMails.forEach(function(m){var w=Math.floor(m.day/7);perWeek[w]=(perWeek[w]||0)+1;});
 var freqWarn=Object.keys(perWeek).some(function(w){return perWeek[w]>2;});
 $('result').innerHTML='<div class="out">難易度: '+d.label+'（'+d.score+'点）\n\n'
  +'売る理由（3WHY）\n必要性: '+esc(why.need)+'\n選ぶ理由: '+esc(why.me)+'\n今買う理由: '+esc(why.now)
  +'\n\n買わない理由（各通・LPのFAQに紐づけ済み）\n'+OBJECTIONS.map(function(o){return '・'+o;}).join('\n')
  +(freqWarn?'\n\n【注意】週3通以上の週があります。PUSH疲弊防止の目安は週2回以下（販売期間は除く）。':'')
  +(danger.length?'\n\n【法務チェック】\n'+danger.map(function(x){return '・'+x;}).join('\n'):'')
  +(checks.length?'\n\n【機械チェック】\n'+checks.join('\n'):'\n\n【機械チェック】合格')
  +'</div>'
  +'<p><button id="dl-csv">ステップメールCSVを保存</button>'
  +'<button id="dl-lp">LP index.htmlを保存</button>'
  +'<button id="dl-toku">tokushoho.htmlを保存</button>'
  +'<button id="dl-priv">privacy.htmlを保存</button>'
  +'<button id="dl-thanks">thanks.htmlを保存</button></p>'
  +lastMails.map(function(m){
    return '<div class="card"><strong>'+m.no+'通目（'+m.day+'日後）'+esc(m.purpose)+'</strong>'
     +'<p class="note">担当: '+esc(m.why)+' / 消す買わない理由: '+esc(m.obj)+'</p>'
     +'<p>件名: '+esc(m.subject)+'</p><div style="white-space:pre-wrap">'+esc(m.body)+'</div></div>';
   }).join('');
 $('dl-csv').onclick=function(){
  function cell(s){s=String(s==null?'':s);if(/^[=+\-@\t\r]/.test(s))s="'"+s;
   return '"'+s.replace(/"/g,'""')+'"';}
  var rows=[['通番','送信タイミング（登録からの経過日）','目的','担当する理由','消す買わない理由',
   '件名','プレヘッダー','本文','CTAの文言','CTAのURL','分岐条件']];
  lastMails.forEach(function(m){rows.push([m.no,m.day,m.purpose,m.why,m.obj,m.subject,m.pre,m.body,m.ctaText,m.ctaUrl,'']);});
  download('stepmail.csv','\ufeff'+rows.map(function(r){return r.map(cell).join(',');}).join('\r\n'),'text/csv;charset=utf-8');
 };
 $('dl-lp').onclick=function(){download('index.html',lastLp,'text/html;charset=utf-8');};
 $('dl-toku').onclick=function(){download('tokushoho.html',
  '<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><title>特定商取引法に基づく表記</title></head><body>'
  +'<h1>特定商取引法に基づく表記</h1><p>販売者: '+esc(val('f-seller'))+'</p><p>住所: '+esc(val('f-address'))
  +'</p><p>連絡先: '+esc(val('f-contact'))+'</p><p>価格: '+esc(val('f-price'))+'円（'+esc(val('f-pay'))
  +'）</p><p>【要記入】支払方法・引渡時期・返品条件・解約方法</p></body></html>','text/html;charset=utf-8');};
 $('dl-priv').onclick=function(){download('privacy.html',
  '<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><title>プライバシーポリシー</title></head><body>'
  +'<h1>プライバシーポリシー</h1><p>【要記入】利用目的・安全管理・保存期間・問い合わせ先（'
  +esc(val('f-contact'))+'）</p></body></html>','text/html;charset=utf-8');};
 $('dl-thanks').onclick=function(){download('thanks.html',
  '<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><title>登録ありがとうございました</title></head><body>'
  +'<h1>登録ありがとうございました</h1><p>確認メールをお送りしました。</p>'
  +'<!-- GA4・広告コンバージョンタグ設置枠 --></body></html>','text/html;charset=utf-8');};
}
document.addEventListener('DOMContentLoaded',function(){$('run').onclick=generate;});
</script></body></html>
"""
