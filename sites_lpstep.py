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


<div class="card"><details><summary style="font-weight:700;font-size:1.1rem;cursor:pointer">仕様説明（アウトプットの作り方）</summary>
<p><strong>作る順番</strong>: ①売る理由3つ（3WHY）を1文ずつ確定 → ②買わない理由12個を列挙 →
③難易度判定で通数決定 → ④LP生成 → ⑤ステップメール生成 → ⑥機械チェック＋法務チェック一覧。</p>
<p><strong>3WHY</strong>: 必要性（Why You＝なぜあなたに必要か）／選ぶ理由（Why Me＝競合と比べてなぜこの商品か、1文で言える差）／
今買う理由（Why Now＝実在する締切・特典・季節）。どれかが弱いと他が強くても買われにくく、弱い理由は画面に出します。</p>
<p><strong>難易度と通数</strong>: 価格・理解の難しさ・決める人・知名度・保証の合計点で判定。
低＝6通/7日（すぐ売る）、中＝12通/21日（教育→販売期間）、高＝14通/30日（売らない6通→違い3通→相談案内→ブレイクアップ）。
本文はPAS（問題提起→深掘り→解決）、1通CTA1つ、件名35文字以内、情報:売り込み＝7:3目安。</p>
<p><strong>LP構成</strong>: ファーストビュー（必要性の見出し＋CTA）→問題提起→原因→解決策（選ぶ理由）→証拠→
中身・使い方→価格・特典・保証→FAQ（残りの買わない理由を全部消す）→締切（実在する場合のみ）→CTA繰り返し→特商法/プライバシー。
入力に無い数字・お客様の声・期限は生成しません。証拠が無ければ差し替え枠になります。</p>
<p><strong>施策データの根拠（業界知見）</strong>:
追撃QAは量を惜しまない（4問→8問でCVR 142%改善した事例。FAQは最低3問、高単価・来店系は8問）／
CTA前に教育コンテンツを挟まない（挟んでCVR -9.83ptの事例。教育はステップメール側で）／
配信は週2回以下（過剰配信で翌月CVR 66%低下の事例）／
結果だけでなく原因を訴求する（原因訴求追加でCVR 291%改善の事例）／
コピーは抽象→具体（「頑張らない」→「運動なしで」でCTR×登録率156%改善の事例）／
特典はコース全体で設計（単品無料特典で顧客単価が半減した事例）／
年代・属性で出し分ける（セグメント配信でROAS 213%改善の事例。D2Cは診断回答別で代替）。</p>
<p><strong>機械チェック</strong>: 件名35文字、CTA1つ、送信者表示の有無、締切入力なしでの期限文言、
NG表現、カテゴリ別法務警告（健康・美容は薬機法等）。落ちた箇所は印を付けて渡します。</p>
<p><strong>実案件データから取り込んだ型</strong>: オファーは先に出す（診断・教育より先に結論と特典）／
配信は共感だけで終わらせず「今買う理由」を作る／配信を増やすと遷移率は上がってもCVRは下がる（週2回以下）／
結果→原因→解決策の順で書く／追撃QAは段階開示（初回は絞り、回答後に拡張）／
特典は寸止め＋ロックインで設計し、コース全体で持たせる／季節×記念日の訴求は掘り起こしに有効。</p>
<p><strong>Muse連携</strong>: 生成後に「Muse用プロンプトを保存」で依頼文を書き出し、
Museに貼って文面を生成させ、---MAIL n---形式の出力を取り込み欄に貼ると反映＋再チェックできます。
考察・文面生成のAIはMuseを使います。</p>
<p><strong>使い方</strong>: 下の質問に答える → 生成する → CSVを配信ツールへ取り込み、LP一式をXserverへアップロード。
メール送信・同意記録・配信停止は配信ツール側が持ちます。</p>
</details></div>

<div class="card"><h2>はじめに</h2>
<label>商品の詳細情報はまとまっていますか？
<select id="q-ready" style="display:none"><option value="">選択してください</option>
<option value="ready">まとまっている（下の入力欄に直接書く）</option>
<option value="partial">一部だけまとまっている</option>
<option value="none">まとまっていない（質問に答えて作る）</option></select></label>
<div id="q1-choices">
<button type="button" class="q1-btn" data-v="ready" style="display:block;width:100%;text-align:left;padding:1rem;margin:.5rem 0;font-size:1.05rem">まとまっている（入力欄に直接書く）</button>
<button type="button" class="q1-btn" data-v="partial" style="display:block;width:100%;text-align:left;padding:1rem;margin:.5rem 0;font-size:1.05rem">一部だけまとまっている（質問で補う）</button>
<button type="button" class="q1-btn" data-v="none" style="display:block;width:100%;text-align:left;padding:1rem;margin:.5rem 0;font-size:1.05rem">まとまっていない（質問に答えて作る）</button>
</div>
<div id="step-ui" style="display:none">
<p class="note" id="step-progress-label"></p>
<div style="background:#eee;border-radius:999px;height:10px;overflow:hidden;margin:.4rem 0 1rem">
<div id="step-bar" style="background:#f3a847;height:10px;width:0%"></div></div>
<h3 id="step-q" style="font-size:1.2rem"></h3>
<div id="step-choices"></div>
<p><button type="button" id="step-back">← 戻る</button></p>
</div>
<div id="guided" style="display:none">
<p class="note">すべてプルダウンで答えられます。分かる範囲で選んで「入力欄に反映する」を押してください。</p>
<div class="row">
<label>商品タイプ<select id="g-type"><option>物販（単品）</option><option>物販（定期・サブスク）</option>
<option>オンライン講座</option><option>個別相談・説明会</option><option>来店サービス</option>
<option>情報商材</option><option>BtoBサービス</option><option>その他</option></select></label>
<label>価格帯<select id="g-price"><option value="3000">3千円未満</option><option value="8000">3千〜1万円</option>
<option value="30000">1万〜5万円</option><option value="80000">5万〜10万円</option>
<option value="300000">10万円以上</option></select></label>
<label>支払い<select id="g-pay"><option>一括</option><option>分割</option><option>月額・定期</option></select></label>
</div>
<div class="row">
<label>ターゲット年代<select id="g-age"><option>20代</option><option>30代</option><option>40代</option>
<option>50代以上</option><option>幅広い</option><option>法人・事業者</option></select></label>
<label>性別<select id="g-sex"><option>女性中心</option><option>男性中心</option><option>男女とも</option></select></label>
<label>悩みの種類<select id="g-pain"><option>見た目・体型</option><option>健康・体調</option>
<option>お金・収入</option><option>仕事・スキル</option><option>時間・効率</option><option>人間関係</option>
<option>学習・教育</option><option>集客・売上</option><option>その他</option></select></label>
</div>
<div class="row">
<label>悩みの深さ<select id="g-depth"><option>今すぐ解決したい</option><option>気になっている</option>
<option>まだ自覚が薄い</option></select></label>
<label>すでに試したこと<select id="g-tried"><option>いろいろ試して失敗した</option>
<option>少し試した</option><option>まだ何もしていない</option></select></label>
<label>差別化の軸<select id="g-diff"><option>価格が安い</option><option>手軽さ・続けやすさ</option>
<option>専門性・実績</option><option>サポートの厚さ</option><option>限定性・希少性</option>
<option>まだ決まっていない</option></select></label>
</div>
<div class="row">
<label>証拠（実績・声）<select id="g-proof"><option>ある</option><option>少しある</option><option>ない</option></select></label>
<label>特典<select id="g-bonus"><option>ある</option><option>作れる</option><option>ない</option></select></label>
<label>締切・期限<select id="g-deadline"><option>実在する締切がある</option><option>ない</option></select></label>
</div>
<div class="row">
<label>決める人<select id="g-decider"><option>本人だけ</option><option>家族の同意が要る</option>
<option>決裁者・稟議が要る</option></select></label>
<label>売り手の知名度<select id="g-fame"><option>知られている</option><option>一部で知られている</option>
<option>無名</option></select></label>
<label>返金・保証<select id="g-refund"><option>あり</option><option>条件つき</option><option>なし</option></select></label>
</div>
<p><button id="g-apply" type="button">入力欄に反映する</button></p>
<p class="note" id="g-msg"></p>
</div></div>

<div class="card" id="input-card" style="display:none"><h2>入力</h2>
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
<p><button class="main" id="ai-run" type="button">AI（Muse）に生成を依頼</button></p><label>完成通知メールアドレス<input id="f-notify" type="email" placeholder="you@example.com"></label><p class="note" id="ai-status"></p><div id="ai-result" style="display:none;border:2px solid #f3a847;border-radius:12px;padding:16px;margin-top:12px"><strong>生成結果（Webで受け取れます）</strong><div id="ai-result-links" style="margin-top:8px;line-height:2"></div></div><p class="note">生成IDで結果を確認: <input id="f-jobid" type="text" placeholder="生成ID" style="width:220px"> <button type="button" id="job-check">確認する</button></p>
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
  var kind=/お礼|予告/.test(p[1])?'welcome':/共感/.test(p[1])?'empathy':/原因/.test(p[1])?'cause'
   :/解決|考え方|基準|違い/.test(p[1])?'solution':/事例|声/.test(p[1])?'proof'
   :/質問/.test(p[1])?'qa':/締切|販売開始|案内|最後/.test(p[1])?'close':'offer';
  var subjects={welcome:'登録ありがとうございます｜'+name,
   empathy:(target?target.split('。')[0]:'その悩み')+'、放置していませんか',
   cause:'うまくいかない原因は、やり方かもしれません',
   solution:name+'が選ばれる理由',
   proof:'実際に使った方の声・事例',
   qa:'よくある質問にお答えします',
   close:offer?'締切が近づいています':'最後のご案内です',
   offer:name+'のご案内'};
  var subject=subjects[kind].slice(0,35);
  var head='こんにちは、'+val('f-from')+'です。\n\n';
  var ps='\n\nP.S. 「'+obj+'」という不安は、多くの方が最初に感じるものです。'
   +'その答えはLPのよくある質問にまとめています。まずは目を通してみてください。';
  var bodies={
   welcome:head+'ご登録ありがとうございます。\n\n'
    +'まず結論からお伝えします。'+name+'は、'+(diff||'従来のやり方とは違う形')+'で進められます。'
    +(offer?'\n\n'+offer:'')
    +'\n\nこれから数回に分けて、\n・なぜ今のやり方ではうまくいかないのか（原因）\n'
    +'・どうすれば変わるのか（解決の考え方）\n・実際に使った方の変化（事例）\n'
    +'を順にお伝えします。\n\n読み飛ばすと大事な前提が抜けてしまうので、'
    +'届いた順に目を通していただけると嬉しいです。'+ps,
   empathy:head+(target||'今の悩み')+'。\n\n'
    +'「なんとかしたい」と思いながら、忙しさに流されて後回しになっていませんか。'
    +'実は、悩みそのものよりも「放置している期間」の方が、後から取り戻すコストを大きくします。\n\n'
    +'とはいえ、やみくもに新しいことを始める必要はありません。'
    +'大事なのは、まず「なぜうまくいかないのか」の原因を正しく知ることです。'
    +'原因が分かれば、打つ手は自然と絞れてきます。\n\n次回、その原因についてお話しします。'+ps,
   cause:head+'うまくいかないのは、努力不足ではありません。\n\n'
    +'多くの方が陥るのは「結果だけを見て対策を変える」ことです。'
    +'たとえば、うまくいかないたびに新しい方法へ乗り換えても、'
    +'根本の原因が同じなら、結果も同じところに戻ってきてしまいます。\n\n'
    +'本当の原因は、やり方の「順番」と「基準」にあります。'
    +'何を先にやるか、何をもって良しとするか。ここが曖昧なまま進めると、'
    +'頑張るほど迷子になってしまうのです。\n\n'
    +name+'は、この順番と基準を最初に固めることから始めます。'+ps,
   solution:head+'解決の考え方はシンプルです。\n\n'
    +name+'は'+(diff||'従来のやり方とは違う形')+'。\n\n'
    +'選ぶときの基準は3つあります。\n'
    +'1. 続けられるか（生活に無理なく組み込めるか）\n'
    +'2. 証拠があるか（実績や利用者の声が示されているか）\n'
    +'3. 保証があるか（合わなかったときの備えがあるか）\n\n'
    +'この3つを満たさないものは、どれだけ魅力的に見えても長続きしません。'
    +'逆に言えば、この基準で選べば大きな失敗は避けられます。'+ps,
   proof:head+(proof?proof+'\n\n':'')
    +'実際に始めた方からよく聞くのは、「もっと早く知りたかった」という声です。\n\n'
    +'最初は誰でも半信半疑です。それでも、原因を理解して順番どおりに進めることで、'
    +'少しずつ手応えが変わっていきます。大事なのは、完璧を目指すことではなく、'
    +'正しい方向に一歩目を踏み出すことです。\n\n'
    +'「'+obj+'」という不安への答えも、こうした事例の中にあります。'+ps,
   qa:head+'よくある質問にお答えします。\n\n'
    +'Q. '+obj+'のでは？\nA. '
    +(obj==='高い'?'価格は'+val('f-price')+'円（'+val('f-pay')+'）です。'
      +'安さだけで選ぶと、結局使わずに終わってしまうことが少なくありません。'
      +'続けられる設計かどうかで判断してみてください。'
     :obj==='解約・返品できるか不安'?'返金・保証は「'+val('f-refund')+'」です。'
      +'条件はLPと特商法表記に明記していますので、申し込む前に必ずご確認ください。'
     :'ご安心ください。その点はLPのよくある質問で詳しくお答えしています。'
      +'分からないまま進めるのが一番もったいないので、気になる点は先に潰しておきましょう。')
    +'\n\n他の質問もLPにまとめています。'+ps,
   close:head+(offer?offer+'\n\n':'')
    +'ここまでお読みいただき、ありがとうございました。\n\n'
    +'悩みの原因、解決の考え方、選ぶ基準。お伝えすべきことはお伝えしました。'
    +'あとは、始めるかどうかだけです。\n\n'
    +'「'+obj+'」という点が残っている場合は、LPのよくある質問で確認できます。'
    +(offer?'':'\n\n期限の無いご案内です。必要なタイミングでご覧ください。')
    +'\n\nあなたの変化を応援しています。'+ps,
   offer:head+name+'のご案内です。\n\n'+(diff||'')
    +(offer?'\n\n'+offer:'')
    +'\n\nまずは内容を確認するだけでも構いません。'
    +'合わないと感じたら、無理に進める必要はありません。'+ps
  };
  var body=bodies[kind]+'\n\n詳しくはこちら: '+(cta||'【申込先URL未入力】')+footer;
  return {no:i+1,day:p[0],purpose:p[1],why:p[2],obj:obj,subject:subject,
   pre:p[1]+'についてお伝えします',body:body,
   ctaText:'詳しく見る',ctaUrl:cta};
 });
 var faqAns={
  '高い':'価格は'+val('f-price')+'円（'+val('f-pay')+'）です。'+(offer?'特典・条件は上記のとおりです。':'')
   +'【要記入】1日あたり換算や他手段との総額比較を具体的に書いてください。',
  '自分に合うか分からない':'対象は'+(target||'【要記入】対象者')+'です。合わない場合の条件も明記します。',
  '怪しい・信用できない':'販売者は'+val('f-seller')+'（'+val('f-address')+'）です。'
   +(proof?'実績: '+proof:'【要記入】実績・資格・掲載などの証拠を足してください。'),
  '今じゃなくていい':offer?'条件・期限は上記のとおりです。':'放置すると悩みが積み重なります。'
   +'【要記入】今始める具体的な理由（季節・変化の分かれ目）を書いてください。',
  '使いこなせるか不安':'【要記入】使い方の手順・所要時間・サポート範囲を具体的に書いてください。',
  '家族・周囲に反対される':'【要記入】家族へ説明しやすい材料（価格・保証・実績）を書いてください。',
  '解約・返品できるか不安':'返金・保証は「'+val('f-refund')+'」です。【要記入】解約方法・返品条件を具体的に書いてください。',
  '他と比べてどうなのか':diff||'【要確認】競合との違いを1文で書いてください。'
 };
 var faqs=OBJECTIONS.slice(0,8).map(function(o){
  return '<h3>Q. '+esc(o)+'のでは？</h3><p>A. '+esc(faqAns[o]||'【要記入】回答を書いてください。')+'</p>';
 }).join('');
 var color=val('f-color')||'#f3a847';
 var priceNum=+val('f-price')||0;
 var priceFmt=priceNum?priceNum.toLocaleString('ja-JP')+'円':'【要記入】価格';
 var checksList=['今のやり方では限界を感じている','何から始めればいいか分からない',
  '失敗したくないので、証拠を見てから決めたい','続けられるか不安で一歩が踏み出せない'];
 var lpCss='*{box-sizing:border-box}body{font-family:"Hiragino Kaku Gothic ProN",sans-serif;'
  +'margin:0;color:#222;line-height:1.8;background:#fff}'
  +'.wrap{max-width:760px;margin:0 auto;padding:0 1rem}'
  +'.fv{background:linear-gradient(160deg,'+color+'22,#fff 70%);padding:2.2rem 0 1.6rem;text-align:center}'
  +'.badge{display:inline-block;background:'+color+';color:#222;font-weight:700;'
  +'padding:.25rem 1rem;border-radius:999px;font-size:.85rem}'
  +'h1{font-size:1.9rem;line-height:1.4;margin:.8rem 0 .4rem}'
  +'.sub{font-size:1.05rem;color:#444;margin:.4rem 0 1.2rem}'
  +'.cta{display:block;max-width:440px;margin:1rem auto;background:'+color+';color:#222;'
  +'font-weight:800;font-size:1.15rem;padding:1rem;border-radius:999px;text-decoration:none;'
  +'box-shadow:0 6px 18px '+color+'66}'
  +'.cta small{display:block;font-size:.8rem;font-weight:600}'
  +'.trust{display:flex;gap:.5rem;justify-content:center;flex-wrap:wrap;margin-top:1rem}'
  +'.trust span{border:1px solid #ddd;border-radius:999px;padding:.2rem .8rem;font-size:.85rem;background:#fff}'
  +'section{padding:2rem 0}h2{font-size:1.45rem;text-align:center;line-height:1.45;margin:0 0 1rem}'
  +'h2 .hl{background:linear-gradient(transparent 62%,'+color+'88 62%)}'
  +'.alt{background:#faf7f2}'
  +'.check{list-style:none;padding:0}.check li{background:#fff;border:1px solid #eee;'
  +'border-radius:12px;padding:.8rem 1rem .8rem 2.6rem;margin:.5rem 0;position:relative}'
  +'.check li:before{content:"✓";position:absolute;left:1rem;color:'+color+';font-weight:800}'
  +'.steps{display:grid;gap:.8rem}.step{background:#fff;border:1px solid #eee;border-radius:14px;padding:1rem}'
  +'.step b{color:'+color+'}'
  +'table{width:100%;border-collapse:collapse;background:#fff}th,td{border:1px solid #e5e5e5;'
  +'padding:.7rem;text-align:left}th{background:'+color+'33}'
  +'.ph{border:2px dashed #bbb;border-radius:12px;padding:2rem;text-align:center;color:#777;background:#fff}'
  +'.price{background:#fff;border:2px solid '+color+';border-radius:16px;padding:1.4rem;text-align:center}'
  +'.price .num{font-size:2rem;font-weight:800}'
  +'details{background:#fff;border:1px solid #eee;border-radius:12px;padding:.9rem 1rem;margin:.5rem 0}'
  +'summary{font-weight:700;cursor:pointer}'
  +'.sticky{position:fixed;left:0;right:0;bottom:0;background:#fffffff2;padding:.6rem;'
  +'border-top:1px solid #eee}.sticky a{margin:0 auto}'
  +'footer{padding:2rem 0 7rem;text-align:center;color:#666;font-size:.9rem}'
  +'@media(max-width:560px){h1{font-size:1.55rem}}';
 lastLp='<!DOCTYPE html>\n<html lang="ja"><head><meta charset="utf-8">'
  +'<meta name="viewport" content="width=device-width,initial-scale=1">'
  +'<title>'+esc(name)+'</title><style>'+lpCss+'</style></head><body>'
  // FV: オファー先出し（診断・教育より先に結論と特典）
  +'<header class="fv"><div class="wrap">'
  +'<span class="badge">'+esc(target?target.split('。')[0]:'対象者')+'の方へ</span>'
  +'<h1>'+esc(name)+'</h1>'
  +'<p class="sub">'+esc(diff||'従来のやり方とは違う、新しい選択肢。')+'</p>'
  +(offer?'<p><strong>'+esc(offer)+'</strong></p>':'')
  +'<a class="cta" href="'+esc(cta)+'">詳しく見る<small>まずは内容を確認するだけでもOK</small></a>'
  +'<div class="trust"><span>価格 '+esc(priceFmt)+'</span><span>'+esc(val('f-pay'))+'</span>'
  +'<span>返金・保証: '+esc(val('f-refund'))+'</span>'
  +(proof?'<span>'+esc(proof.slice(0,30))+'</span>':'')+'</div>'
  +'</div></header>'
  // 問題提起チェックリスト
  +'<section><div class="wrap"><h2>こんな<span class="hl">悩み</span>はありませんか？</h2>'
  +'<p>'+esc(target)+'</p><ul class="check">'
  +checksList.map(function(c){return '<li>'+esc(c)+'</li>';}).join('')
  +'</ul><p>ひとつでも当てはまるなら、このページはあなたのためのものです。</p></div></section>'
  // 原因
  +'<section class="alt"><div class="wrap"><h2>うまくいかない<span class="hl">本当の原因</span></h2>'
  +'<p>結果だけを見て対策を変えても、原因が同じなら結果も同じです。'
  +'多くの場合、問題は努力不足ではなく「やり方」にあります。</p>'
  +'<p>【要記入】この商品で特定できる原因を具体的に書いてください（結果→原因→解決策の順）。</p>'
  +'</div></section>'
  // 解決策・仕組み3ステップ
  +'<section><div class="wrap"><h2>解決策は<span class="hl">'+esc(name)+'</span></h2>'
  +'<p>'+esc(why.me)+'</p><div class="steps">'
  +'<div class="step"><b>STEP 1</b><h3>現状を知る</h3><p>今の状態と原因を把握します。</p></div>'
  +'<div class="step"><b>STEP 2</b><h3>仕組みに沿って進める</h3><p>'+esc(val('f-product')||'【要記入】商品の中身・使い方')+'</p></div>'
  +'<div class="step"><b>STEP 3</b><h3>結果を確認する</h3><p>変化を数字・実感で確認しながら続けられます。</p></div>'
  +'</div></div></section>'
  // 比較表（選ぶ理由）
  +'<section class="alt"><div class="wrap"><h2>他と<span class="hl">比べて</span>どう違う？</h2>'
  +'<table><tr><th></th><th>'+esc(name)+'</th><th>一般的なやり方</th></tr>'
  +'<tr><td>進め方</td><td>'+esc(diff||'【要確認】違い')+'</td><td>自己流・属人的</td></tr>'
  +'<tr><td>証拠</td><td>'+esc(proof||'【要記入】実績・声')+'</td><td>根拠が示されないことが多い</td></tr>'
  +'<tr><td>保証</td><td>'+esc(val('f-refund'))+'</td><td>なし・不明瞭なことが多い</td></tr>'
  +'<tr><td>価格</td><td>'+esc(priceFmt)+'（'+esc(val('f-pay'))+'）</td><td>【要記入】比較対象の総額</td></tr>'
  +'</table></div></section>'
  // 証拠
  +'<section><div class="wrap"><h2>利用者の<span class="hl">声・実績</span></h2>'
  +(proof?'<p>'+esc(proof)+'</p>'
   :'<div class="ph">お客様の声・実績の差し替え枠<br>（入力に無い数字・声は作りません。出典と、当てはまる人の割合を添えてください）</div>')
  +'</div></section>'
  // 価格・特典・保証
  +'<section class="alt"><div class="wrap"><h2>価格・特典・保証</h2>'
  +'<div class="price"><div class="num">'+esc(priceFmt)+'</div>'
  +'<p>'+esc(val('f-pay'))+(val('f-pay')==='月額・定期'?'（総額・契約期間・解約方法は特商法表記をご確認ください）':'')+'</p>'
  +(offer?'<p><strong>'+esc(offer)+'</strong></p>':'')
  +'<p>返金・保証: '+esc(val('f-refund'))+'</p>'
  +'<a class="cta" href="'+esc(cta)+'">申し込む</a></div></div></section>'
  // 追撃QA（FAQアコーディオン・段階開示）
  +'<section><div class="wrap"><h2>よくある<span class="hl">質問</span></h2>'
  +OBJECTIONS.slice(0,8).map(function(o){
    return '<details><summary>Q. '+esc(o)+'のでは？</summary><p>A. '
     +esc(faqAns[o]||'【要記入】回答を書いてください。')+'</p></details>';
   }).join('')
  +'</div></section>'
  // 最終CTA
  +'<section class="alt"><div class="wrap" style="text-align:center">'
  +'<h2>'+esc(why.now)+'</h2>'
  +'<a class="cta" href="'+esc(cta)+'">今すぐ詳しく見る</a></div></section>'
  +'<footer><p><a href="tokushoho.html">特定商取引法に基づく表記</a> / '
  +'<a href="privacy.html">プライバシーポリシー</a> / お問い合わせ: '+esc(val('f-contact'))+'</p>'
  +'<p>'+esc(val('f-seller'))+'</p></footer>'
  +'<div class="sticky"><a class="cta" href="'+esc(cta)+'">詳しく見る</a></div>'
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
  +'<button id="dl-thanks">thanks.htmlを保存</button>'
  +'<button id="dl-prompt">Muse用プロンプトを保存</button></p>'
  +'<div class="card"><h3>Museの出力を取り込む</h3>'
  +'<p class="note">Muse用プロンプトをこのチャット（Muse）に貼って生成させ、'
  +'返ってきた ---MAIL n--- 形式の出力を下に貼ると、各通の件名・本文に反映して機械チェックを再実行します。</p>'
  +'<textarea id="import-box" placeholder="---MAIL 1---&#10;件名: ...&#10;本文: ..."></textarea>'
  +'<p><button id="do-import">取り込んで再チェック</button></p><p class="note" id="import-msg"></p></div>'
  +lastMails.map(function(m){
    return '<div class="card"><strong>'+m.no+'通目（'+m.day+'日後）'+esc(m.purpose)+'</strong>'
     +'<button type="button" class="copy-mail" data-no="'+m.no+'" style="float:right">コピー</button>'
     +'<p class="note">担当: '+esc(m.why)+' / 消す買わない理由: '+esc(m.obj)+'</p>'
     +'<p>件名: '+esc(m.subject)+'</p><div style="white-space:pre-wrap">'+esc(m.body)+'</div></div>';
   }).join('');
 Array.prototype.forEach.call(document.querySelectorAll?document.querySelectorAll('.copy-mail'):[],function(b){
  b.onclick=function(){
   var m=lastMails[+b.getAttribute('data-no')-1];
   var text='件名: '+m.subject+'\n\n'+m.body;
   if(navigator.clipboard&&navigator.clipboard.writeText){
    navigator.clipboard.writeText(text).then(function(){b.textContent='コピーしました';});
   }else{
    var ta=document.createElement('textarea');ta.value=text;document.body.appendChild(ta);
    ta.select();document.execCommand('copy');document.body.removeChild(ta);
    b.textContent='コピーしました';
   }
  };
 });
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
 $('dl-prompt').onclick=function(){
  var prompt='# LP＋ステップメール文面生成の依頼\n\n'
   +'あなたはMuseです。以下の入力とルールで、ステップメール全通とLP各セクションの本文を生成してください。\n'   +'LPはオファー先出し（結論と特典を最初に）、問題提起チェックリスト→原因→解決策3ステップ→比較表→証拠→価格→追撃QA8問の構成です。\n\n'
   +'## 入力\n- 商品名: '+name+'\n- カテゴリ: '+cat+'\n- 価格: '+val('f-price')+'円（'+val('f-pay')+'）\n'
   +'- ターゲット: '+target+'\n- 差別化: '+diff+'\n- 証拠: '+(proof||'（なし。数字・声を作らない）')+'\n'
   +'- 特典・締切: '+(offer||'（なし。期限文言を出さない）')+'\n- 申込先URL: '+cta+'\n\n'
   +'## 売る理由（3WHY）\n- 必要性: '+why.need+'\n- 選ぶ理由: '+why.me+'\n- 今買う理由: '+why.now+'\n\n'
   +'## ルール\n- 難易度: '+d.label+'\n- 本文はPAS（問題提起→深掘り→解決）。結果→原因→解決策の順\n'
   +'- 1通CTA1つ、件名35文字以内、大事な語は冒頭20文字\n'
   +'- 入力に無い数字・％・順位・お客様の声・期限を作らない\n'
   +'- コピーは抽象→具体。共感だけで終わらせず、各通に「今買う理由」か次の行動を入れる\n'
   +'- 追撃QA（FAQ）は量を惜しまない。温度感の高い質問を先頭に\n'
   +'- 健康・美容カテゴリは薬機法の禁止表現を避ける。収益保証・治るとする表現は禁止\n\n'
   +'## 通ごとの目的\n'+lastMails.map(function(m){
     return m.no+'通目（'+m.day+'日後）: '+m.purpose+' / 担当: '+m.why+' / 消す買わない理由: '+m.obj;
    }).join('\n')
   +'\n\n## 出力形式（厳守）\n各通を次の形式で出力してください。本文末尾の送信者表示は不要です（ツールが付けます）。\n'
   +'---MAIL 1---\n件名: （35文字以内）\n本文: （本文。CTAリンクは「詳しくはこちら: '+cta+'」を1回だけ）\n'
   +'---MAIL 2---\n（以下同様）\n';
  download('claude-prompt.md',prompt,'text/markdown;charset=utf-8');
 };
 $('do-import').onclick=function(){
  var text=val('import-box');
  var parts=text.split(/---MAIL\s+(\d+)---/).slice(1);
  var applied=0;
  for(var i=0;i<parts.length;i+=2){
   var no=+parts[i],chunk=parts[i+1]||'';
   var sm=chunk.match(/件名:\s*(.+)/),bm=chunk.match(/本文:\s*([\s\S]*)/);
   var mail=lastMails[no-1];
   if(mail&&sm&&bm){
    mail.subject=sm[1].trim().slice(0,35);
    mail.body=bm[1].trim()+footer;
    applied++;
   }
  }
  var bad=lastMails.filter(function(m){return m.subject.length>35;}).length;
  $('import-msg').textContent=applied+'通を取り込みました。件名35文字超: '+bad+'通。'
   +'CSV保存ボタンで最新版を書き出せます。画面の各通表示は再生成で更新されます。';
 };

}

function guidedInit(){
 $('q-ready').onchange=function(){
  $('guided').style.display=(this.value==='none'||this.value==='partial')?'block':'none';
 };
 $('g-apply').onclick=function(){
  var type=val('g-type');
  var catMap={'物販（単品）':'物販','物販（定期・サブスク）':'物販','オンライン講座':'教育・講座',
   '個別相談・説明会':'その他','来店サービス':'医療・美容','情報商材':'情報商材',
   'BtoBサービス':'BtoBサービス','その他':'その他'};
  $('f-cat').value=catMap[type]||'その他';
  $('f-price').value=val('g-price');
  $('f-pay').value=type==='物販（定期・サブスク）'?'月額・定期':val('g-pay');
  $('f-method').value=type==='個別相談・説明会'?'個別相談・説明会→販売':
   (+val('g-price')>=30000?'無料オファー→販売':'LPで直接購入');
  $('f-target').value=val('g-age')+'・'+val('g-sex')+'。悩みは'+val('g-pain')+'（'+val('g-depth')+'）。'
   +'すでに試したこと: '+val('g-tried')+'。【要記入】具体的な悩みを1〜2文で補ってください。';
  $('f-diff').value=val('g-diff')==='まだ決まっていない'
   ?'【要確認】差別化の軸が未定です。競合と比べて1文で言える差を決めてください。'
   :'差別化の軸は「'+val('g-diff')+'」。【要記入】競合名と違いを1文で補ってください。';
  $('f-proof').value=val('g-proof')==='ない'?'':'【要記入】実績の数字・お客様の声を出典付きで貼ってください。';
  $('f-offer').value=(val('g-bonus')!=='ない'?'特典: 【要記入】':'')
   +(val('g-deadline')==='実在する締切がある'?' 締切: 【要記入】実在する日時':'');
  $('f-decider').value=val('g-decider');
  $('f-fame').value=val('g-fame');
  $('f-refund').value=val('g-refund');
  $('f-understand').value=(type==='オンライン講座'||type==='BtoBサービス'||type==='情報商材')
   ?'説明が要る':'見れば分かる';
  $('g-msg').textContent='反映しました。【要記入】の箇所を埋めてから生成してください。商品名・申込先URL・販売者情報は手入力が必要です。';
 };
}

function aiPoll(id){
 $('ai-status').textContent='生成中です（ID: '+id+'）。このページを閉じても、再訪時に結果を表示します…';
 var timer=setInterval(function(){
  fetch('/lp-job.php?action=status&id='+id,{headers:{'X-Job-Token':'f3c908e196d6893cf442a25f19159ca90654f8a5dcccdc4f'}})
  .then(function(r){return r.json();})
  .then(function(st){
   if(st.status==='done'){
    clearInterval(timer);
    $('ai-status').textContent='完成しました（ID: '+id+'）';
    $('ai-result').style.display='block';
    $('ai-result-links').innerHTML=
     '<a href="'+st.mock_url+'" target="_blank" rel="noopener">LPモックアップを開く</a><br>'
     +'<a href="'+st.mock_url+'stepmail.html" target="_blank" rel="noopener">ステップメール原稿をWebで開く（コピーボタン付き）</a><br>'
     +'<a href="'+st.mock_url+'stepmail.md" target="_blank" rel="noopener">ステップメール原稿（Markdown）</a>'
     +(st.mail_sent===true?'<br><span class="note">完成通知メールを送信しました</span>':'')
     +(st.mail_sent===false?'<br><span class="note">完成通知メールは送信できませんでした（迷惑メールフォルダもご確認ください）</span>':'');
   }
  }).catch(function(){});
 },8000);
}
function aiInit(){
 var last=null;
 try{last=localStorage.getItem('lp-job-id');}catch(e){}
 if(last){aiPoll(last);}
 $('job-check').onclick=function(){
  var id=val('f-jobid'); if(!id){return;}
  try{localStorage.setItem('lp-job-id',id);}catch(e){}
  aiPoll(id);
 };
 $('ai-run').onclick=function(){
  var inputs={};
  ['f-name','f-product','f-cat','f-price','f-pay','f-method','f-cta','f-target','f-decider',
   'f-understand','f-fame','f-refund','f-diff','f-proof','f-offer','f-ng','f-seller','f-address',
   'f-contact','f-from','f-color','f-tone','f-notify'].forEach(function(id){inputs[id]=val(id);});
  $('ai-status').textContent='AIに依頼中…';
  fetch('/lp-job.php?action=create',{method:'POST',
   headers:{'Content-Type':'application/json','X-Job-Token':'f3c908e196d6893cf442a25f19159ca90654f8a5dcccdc4f'},
   body:JSON.stringify({inputs:inputs})})
  .then(function(r){return r.json();})
  .then(function(j){
   if(!j.id){$('ai-status').textContent='依頼に失敗しました: '+(j.error||'不明');return;}
   try{localStorage.setItem('lp-job-id',j.id);}catch(e){}
   aiPoll(j.id);
  }).catch(function(e){$('ai-status').textContent='通信エラー: '+e;});
 };
}

var STEP_QS=[
 ['g-type','商品タイプはどれですか？'],['g-price','価格帯はどれくらいですか？'],
 ['g-pay','支払い方法は？'],['g-age','ターゲットの年代は？'],['g-sex','ターゲットの性別は？'],
 ['g-pain','一番の悩みは？'],['g-depth','悩みの深さは？'],['g-tried','すでに試したことは？'],
 ['g-diff','差別化の軸は？'],['g-proof','証拠（実績・お客様の声）はありますか？'],
 ['g-bonus','特典はありますか？'],['g-deadline','実在する締切はありますか？'],
 ['g-decider','購入を決める人は？'],['g-fame','売り手の知名度は？'],['g-refund','返金・保証は？']
];
var stepIdx=0;
function showStep(){
 var total=STEP_QS.length;
 $('step-progress-label').textContent='質問 '+(stepIdx+1)+' / '+total+'（残り '+(total-stepIdx-1)+' 問）';
 $('step-bar').style.width=Math.round((stepIdx+1)/total*100)+'%';
 $('step-q').textContent=STEP_QS[stepIdx][1];
 var sel=$(STEP_QS[stepIdx][0]);
 var box=$('step-choices');box.innerHTML='';
 Array.prototype.forEach.call(sel.options,function(opt){
  var b=document.createElement('button');
  b.type='button';b.textContent=opt.textContent;
  b.style.cssText='display:block;width:100%;text-align:left;padding:1rem;margin:.5rem 0;font-size:1.05rem;min-height:56px';
  if(sel.value===opt.value)b.style.background='#fdeeda';
  b.onclick=function(){
   sel.value=opt.value;
   if(stepIdx<total-1){stepIdx++;showStep();}
   else{
    $('step-ui').style.display='none';
    $('input-card').style.display='block';
    $('g-apply').click();
    $('input-card').scrollIntoView({behavior:'smooth'});
   }
  };
  box.appendChild(b);
 });
 $('step-back').style.display=stepIdx===0?'none':'inline-block';
}
function efoInit(){
 Array.prototype.forEach.call(document.querySelectorAll('.q1-btn'),function(b){
  b.onclick=function(){
   $('q-ready').value=b.getAttribute('data-v');
   $('q1-choices').style.display='none';
   if(b.getAttribute('data-v')==='ready'){
    $('input-card').style.display='block';
    $('input-card').scrollIntoView({behavior:'smooth'});
   }else{
    stepIdx=0;$('step-ui').style.display='block';showStep();
   }
  };
 });
 $('step-back').onclick=function(){if(stepIdx>0){stepIdx--;showStep();}};
}
document.addEventListener('DOMContentLoaded',function(){if($('run'))$('run').onclick=generate;guidedInit();aiInit();efoInit();});
</script></body></html>
"""

JOB_PHP = '<?php\n// LP+stepmail AI job queue. Muse polls pending jobs, generates LP/mockup, uploads result.\n// Auth: shared token (sha256 hash below). Jobs stored outside public_html.\nheader(\'Content-Type: application/json; charset=utf-8\');\nheader(\'X-Robots-Tag: noindex, nofollow\');\n$TOKEN_HASH = \'f1f32e22fd44b1a703be2eddf2de7b1c1a8d5f5ce804a506e15932e556e3427d\';\n$base = dirname(__DIR__) . \'/lp-jobs\';\nif (!is_dir($base)) { @mkdir($base, 0700, true); }\nfunction fail($code, $msg) { http_response_code($code); echo json_encode([\'error\' => $msg]); exit; }\nfunction send_notify($j) {\n    $notify = $j[\'inputs\'][\'f-notify\'] ?? \'\';\n    if (!$notify || !filter_var($notify, FILTER_VALIDATE_EMAIL)) { return null; }\n    $subject = \'LPモックアップが完成しました\';\n    $text = "LP＋ステップメールの生成が完了しました。\\n\\n"\n        . "LPモックアップ: " . $j[\'mock_url\'] . "\\n"\n        . "ステップメール原稿（Web）: " . $j[\'mock_url\'] . "stepmail.html\\n"\n        . "ステップメール原稿（Markdown）: " . $j[\'mock_url\'] . "stepmail.md\\n\\n"\n        . "※モックアップはBasic認証で保護されています。\\nくらしデータラボ管理ツール";\n    $headers = "From: noreply@kurashidatalab.com\\r\\n"\n        . "Reply-To: noreply@kurashidatalab.com\\r\\n"\n        . "MIME-Version: 1.0\\r\\nContent-Type: text/plain; charset=UTF-8";\n    return @mail($notify, \'=?UTF-8?B?\' . base64_encode($subject) . \'?=\', $text, $headers,\n        \'-fnoreply@kurashidatalab.com\');\n}\nfunction mails_html($md) {\n    $esc = htmlspecialchars($md, ENT_QUOTES, \'UTF-8\');\n    $parts = preg_split(\'/^##\\s+/m\', $esc);\n    $body = \'\';\n    foreach ($parts as $i => $part) {\n        $part = trim($part);\n        if ($part === \'\') { continue; }\n        if ($i === 0) { $body .= \'<h1>\' . nl2br($part) . \'</h1>\'; continue; }\n        $lines = explode("\\n", $part, 2);\n        $title = trim($lines[0]);\n        $text = trim($lines[1] ?? \'\');\n        $body .= \'<section><h2>\' . $title . \'</h2>\'\n            . \'<button type="button" onclick="copyMail(this)">この通をコピー</button>\'\n            . \'<pre>\' . $text . \'</pre></section>\';\n    }\n    return \'<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">\'\n        . \'<meta name="viewport" content="width=device-width,initial-scale=1">\'\n        . \'<meta name="robots" content="noindex,nofollow"><title>ステップメール原稿</title>\'\n        . \'<style>body{font-family:sans-serif;max-width:760px;margin:0 auto;padding:20px;line-height:1.8}\'\n        . \'section{border:1px solid #ddd;border-radius:12px;padding:16px;margin:16px 0}\'\n        . \'pre{white-space:pre-wrap;font-family:inherit}button{padding:8px 16px;border-radius:8px;cursor:pointer}</style>\'\n        . \'</head><body>\' . $body\n        . \'<script>function copyMail(b){var t=b.parentNode.querySelector("h2").textContent+"\\\\n\\\\n"\'\n        . \'+b.parentNode.querySelector("pre").textContent;\'\n        . \'if(navigator.clipboard){navigator.clipboard.writeText(t).then(function(){b.textContent="コピーしました";});}\'\n        . \'else{var ta=document.createElement("textarea");ta.value=t;document.body.appendChild(ta);\'\n        . \'ta.select();document.execCommand("copy");ta.remove();b.textContent="コピーしました";}}</script>\'\n        . \'</body></html>\';\n}\n$token = $_SERVER[\'HTTP_X_JOB_TOKEN\'] ?? \'\';\nif (!hash_equals($TOKEN_HASH, hash(\'sha256\', $token))) { fail(403, \'forbidden\'); }\n$action = $_GET[\'action\'] ?? \'\';\n$raw = file_get_contents(\'php://input\');\nif (strlen($raw) > 3500000) { fail(413, \'too large\'); }\n$body = json_decode($raw, true);\nif ($action === \'create\') {\n    if (!is_array($body) || empty($body[\'inputs\'])) { fail(400, \'inputs required\'); }\n    $ip = $_SERVER[\'REMOTE_ADDR\'] ?? \'unknown\';\n    $rl = $base . \'/rl_\' . md5($ip) . \'.json\';\n    $now = time(); $hits = [];\n    if (is_file($rl)) { $hits = json_decode(file_get_contents($rl), true) ?: []; }\n    $hits = array_values(array_filter($hits, function($t) use ($now) { return $t > $now - 3600; }));\n    if (count($hits) >= 20) { fail(429, \'rate limit\'); }\n    $hits[] = $now; file_put_contents($rl, json_encode($hits), LOCK_EX);\n    $id = bin2hex(random_bytes(8));\n    $job = [\'id\' => $id, \'status\' => \'pending\', \'created\' => $now, \'inputs\' => $body[\'inputs\']];\n    file_put_contents($base . \'/\' . $id . \'.json\', json_encode($job, JSON_UNESCAPED_UNICODE), LOCK_EX);\n    echo json_encode([\'id\' => $id, \'status\' => \'pending\']);\n} elseif ($action === \'pending\') {\n    $out = [];\n    foreach (glob($base . \'/*.json\') ?: [] as $f) {\n        if (strpos(basename($f), \'rl_\') === 0) { continue; }\n        $j = json_decode(file_get_contents($f), true);\n        if ($j && ($j[\'status\'] ?? \'\') === \'pending\') { $out[] = $j; }\n    }\n    echo json_encode([\'jobs\' => $out], JSON_UNESCAPED_UNICODE);\n} elseif ($action === \'status\') {\n    $id = preg_replace(\'/[^a-f0-9]/\', \'\', $_GET[\'id\'] ?? \'\');\n    $f = $base . \'/\' . $id . \'.json\';\n    if (!$id || !is_file($f)) { fail(404, \'not found\'); }\n    $j = json_decode(file_get_contents($f), true);\n    echo json_encode([\'id\' => $id, \'status\' => $j[\'status\'] ?? \'unknown\',\n        \'mock_url\' => $j[\'mock_url\'] ?? null,\n        \'mail_sent\' => $j[\'mail_sent\'] ?? null,\n        \'has_notify\' => !empty($j[\'inputs\'][\'f-notify\'])]);\n} elseif ($action === \'resend_mail\') {\n    $id = preg_replace(\'/[^a-f0-9]/\', \'\', $_GET[\'id\'] ?? ($body[\'id\'] ?? \'\'));\n    $f = $base . \'/\' . $id . \'.json\';\n    if (!$id || !is_file($f)) { fail(404, \'not found\'); }\n    $j = json_decode(file_get_contents($f), true);\n    if (($j[\'status\'] ?? \'\') !== \'done\') { fail(400, \'not done\'); }\n    $sent = send_notify($j);\n    $j[\'mail_sent\'] = $sent; $j[\'mail_resent\'] = time();\n    file_put_contents($f, json_encode($j, JSON_UNESCAPED_UNICODE), LOCK_EX);\n    echo json_encode([\'id\' => $id, \'mail_sent\' => $sent,\n        \'has_notify\' => !empty($j[\'inputs\'][\'f-notify\'])]);\n} elseif ($action === \'complete\') {\n    $id = preg_replace(\'/[^a-f0-9]/\', \'\', $body[\'id\'] ?? \'\');\n    $f = $base . \'/\' . $id . \'.json\';\n    if (!$id || !is_file($f)) { fail(404, \'not found\'); }\n    $html = $body[\'html\'] ?? \'\';\n    if (!$html || strlen($html) > 2500000) { fail(400, \'html required\'); }\n    $dir = __DIR__ . \'/admin/lp-stepmail/mock/\' . $id;\n    if (!is_dir($dir)) { mkdir($dir, 0755, true); }\n    file_put_contents($dir . \'/index.html\', $html, LOCK_EX);\n    file_put_contents($dir . \'/.htaccess\',\n        "AddCharset UTF-8 .md .html\\n", LOCK_EX);\n    if (!empty($body[\'mails_md\'])) {\n        file_put_contents($dir . \'/stepmail.md\', "\\xEF\\xBB\\xBF" . $body[\'mails_md\'], LOCK_EX);\n        file_put_contents($dir . \'/stepmail.html\', mails_html($body[\'mails_md\']), LOCK_EX);\n    }\n    $j = json_decode(file_get_contents($f), true);\n    $j[\'status\'] = \'done\'; $j[\'completed\'] = time();\n    $j[\'mock_url\'] = \'https://kurashidatalab.com/admin/lp-stepmail/mock/\' . $id . \'/\';\n    $j[\'mail_sent\'] = send_notify($j);\n    file_put_contents($f, json_encode($j, JSON_UNESCAPED_UNICODE), LOCK_EX);\n    echo json_encode([\'id\' => $id, \'status\' => \'done\', \'mock_url\' => $j[\'mock_url\'],\n        \'mail_sent\' => $j[\'mail_sent\']]);\n} else { fail(400, \'unknown action\'); }\n'
JOB_TOKEN = 'f3c908e196d6893cf442a25f19159ca90654f8a5dcccdc4f'
