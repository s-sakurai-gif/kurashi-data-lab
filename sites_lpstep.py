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
<option value="none">まとまっていない（質問に答えて作る）</option>
<option value="omakase">おまかせ（AIが最もらしく補って作る）</option></select></label>
<div id="q1-choices">
<button type="button" class="q1-btn" data-v="ready" style="display:block;width:100%;text-align:left;padding:1rem;margin:.5rem 0;font-size:1.05rem">まとまっている（入力欄に直接書く）</button>
<button type="button" class="q1-btn" data-v="partial" style="display:block;width:100%;text-align:left;padding:1rem;margin:.5rem 0;font-size:1.05rem">一部だけまとまっている（質問で補う）</button>
<button type="button" class="q1-btn" data-v="none" style="display:block;width:100%;text-align:left;padding:1rem;margin:.5rem 0;font-size:1.05rem">まとまっていない（質問に答えて作る）</button>
<button type="button" class="q1-btn" data-v="omakase" style="display:block;width:100%;text-align:left;padding:1rem;margin:.5rem 0;font-size:1.05rem">おまかせ（分かる範囲だけ書く。不足分はAIが最もらしく補います）</button>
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
<p><button class="main" id="ai-run" type="button">AI（Muse）に生成を依頼</button></p><p class="note"><strong>生成は、メールアドレスを入力して依頼したときに開始します。完成したら入力したメールアドレスへ通知します。</strong></p><label>完成通知メールアドレス<input id="f-notify" type="email" placeholder="you@example.com"></label><p class="note" id="ai-status"></p><div id="ai-result" style="display:none;border:2px solid #f3a847;border-radius:12px;padding:16px;margin-top:12px"><strong>生成結果（Webで受け取れます）</strong><div id="ai-result-links" style="margin-top:8px;line-height:2"></div></div><p class="note">生成IDで結果を確認: <input id="f-jobid" type="text" placeholder="生成ID" style="width:220px"> <button type="button" id="job-check">確認する</button></p>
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
  fetch('/lp-job.php?action=status&id='+id,{credentials:'same-origin',headers:{'X-Job-Token':'f3c908e196d6893cf442a25f19159ca90654f8a5dcccdc4f'}})
  .then(function(r){return r.json();})
  .then(function(st){
   if(st.status==='done'){
    clearInterval(timer);
    $('ai-status').textContent='完成しました（ID: '+id+'）';
    $('ai-result').style.display='block';
    var lpUrl=window.LP_MEMBER?('/lp-job.php?action=result&id='+id):st.mock_url;
    var mailUrl=window.LP_MEMBER?('/lp-job.php?action=result_mails&id='+id):(st.mock_url+'stepmail.html');
    var mdUrl=window.LP_MEMBER?('/lp-job.php?action=result_mails_md&id='+id):(st.mock_url+'stepmail.md');
    $('ai-result-links').innerHTML=
     '<a href="'+lpUrl+'" target="_blank" rel="noopener">LPモックアップを開く</a><br>'
     +'<a href="'+mailUrl+'" target="_blank" rel="noopener">ステップメール原稿をWebで開く（コピーボタン付き）</a><br>'
     +'<a href="'+mdUrl+'" target="_blank" rel="noopener">ステップメール原稿（Markdown）</a>'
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
   'f-contact','f-from','f-color','f-tone','f-notify','q-ready'].forEach(function(id){inputs[id]=val(id);});
  $('ai-status').textContent='AIに依頼中…';
  fetch('/lp-job.php?action=create',{method:'POST',credentials:'same-origin',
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
   if(b.getAttribute('data-v')==='ready'||b.getAttribute('data-v')==='omakase'){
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

JOB_PHP = '<?php\n// LP+stepmail AI job queue. Muse polls pending jobs, generates LP/mockup, uploads result.\n// Auth: shared token (sha256 hash below). Jobs stored outside public_html.\nheader(\'Content-Type: application/json; charset=utf-8\');\nheader(\'X-Robots-Tag: noindex, nofollow\');\n$TOKEN_HASH = \'f1f32e22fd44b1a703be2eddf2de7b1c1a8d5f5ce804a506e15932e556e3427d\';\n$base = dirname(__DIR__) . \'/lp-jobs\';\nif (!is_dir($base)) { @mkdir($base, 0700, true); }\nfunction fail($code, $msg) { http_response_code($code); echo json_encode([\'error\' => $msg]); exit; }\nfunction send_notify($j) {\n    $notify = $j[\'inputs\'][\'f-notify\'] ?? \'\';\n    if (!$notify || !filter_var($notify, FILTER_VALIDATE_EMAIL)) { return null; }\n    $subject = \'LPモックアップが完成しました\';\n    if (!empty($j[\'owner\'])) {\n        $text = "LP＋ステップメールの生成が完了しました。\\n\\n"\n            . "結果の確認（ログインが必要です）: https://kurashidatalab.com/lp-stepmail/\\n"\n            . "LPモックアップ: https://kurashidatalab.com/lp-job.php?action=result&id=" . $j[\'id\'] . "\\n"\n            . "ステップメール原稿: https://kurashidatalab.com/lp-job.php?action=result_mails&id=" . $j[\'id\'] . "\\n\\n"\n            . "くらしデータラボ";\n    } else {\n        $text = "LP＋ステップメールの生成が完了しました。\\n\\n"\n            . "LPモックアップ: " . $j[\'mock_url\'] . "\\n"\n            . "ステップメール原稿（Web）: " . $j[\'mock_url\'] . "stepmail.html\\n"\n            . "ステップメール原稿（Markdown）: " . $j[\'mock_url\'] . "stepmail.md\\n\\n"\n            . "※モックアップはBasic認証で保護されています。\\nくらしデータラボ管理ツール";\n    }\n    $headers = "From: noreply@kurashidatalab.com\\r\\n"\n        . "Reply-To: noreply@kurashidatalab.com\\r\\n"\n        . "MIME-Version: 1.0\\r\\nContent-Type: text/plain; charset=UTF-8";\n    return @mail($notify, \'=?UTF-8?B?\' . base64_encode($subject) . \'?=\', $text, $headers,\n        \'-fnoreply@kurashidatalab.com\');\n}\nfunction mails_html($md) {\n    // Display spec (2026-12-30): schedule table (timing/subject list) always visible;\n    // each mail body hidden behind a toggle (details/summary), opened on click.\n    $esc = htmlspecialchars($md, ENT_QUOTES, \'UTF-8\');\n    $parts = preg_split(\'/^##\\s+/m\', $esc);\n    $body = \'\';\n    foreach ($parts as $i => $part) {\n        $part = trim($part);\n        if ($part === \'\') { continue; }\n        if ($i === 0) {\n            $lines = explode("\\n", $part, 2);\n            $body .= \'<h1>\' . trim(str_replace(\'# \', \'\', $lines[0])) . \'</h1>\';\n            $memo = trim($lines[1] ?? \'\');\n            if ($memo !== \'\') {\n                $body .= \'<details class="memo"><summary>設計メモ（配信者向け）</summary>\'\n                    . \'<pre>\' . $memo . \'</pre></details>\';\n            }\n            $body .= \'<p class="tools"><button type="button" onclick="toggleAll(true)">すべて開く</button> \'\n                . \'<button type="button" onclick="toggleAll(false)">すべて閉じる</button></p>\';\n            continue;\n        }\n        $lines = explode("\\n", $part, 2);\n        $title = trim($lines[0]);\n        $text = trim($lines[1] ?? \'\');\n        if (strpos($title, \'配信スケジュール\') !== false) {\n            $rows = \'\';\n            foreach (explode("\\n", $text) as $row) {\n                $row = trim($row);\n                if ($row === \'\' || preg_match(\'/^\\|[\\s:\\-\\|]+\\|$/\', $row)) { continue; }\n                $cells = array_map(\'trim\', explode(\'|\', trim($row, \'|\')));\n                $tag = ($rows === \'\') ? \'th\' : \'td\';\n                $rows .= \'<tr><\' . $tag . \'>\' . implode(\'</\' . $tag . \'><\' . $tag . \'>\', $cells)\n                    . \'</\' . $tag . \'></tr>\';\n            }\n            $body .= \'<section class="schedule"><h2>\' . $title . \'</h2>\'\n                . \'<div class="tblwrap"><table>\' . $rows . \'</table></div></section>\';\n            continue;\n        }\n        $body .= \'<details class="mail"><summary>\' . $title . \'</summary>\'\n            . \'<button type="button" onclick="copyMail(this)">この通をコピー</button>\'\n            . \'<pre>\' . $text . \'</pre></details>\';\n    }\n    return \'<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">\'\n        . \'<meta name="viewport" content="width=device-width,initial-scale=1">\'\n        . \'<meta name="robots" content="noindex,nofollow"><title>ステップメール原稿</title>\'\n        . \'<style>body{font-family:sans-serif;max-width:860px;margin:0 auto;padding:20px;line-height:1.8;color:#222}\'\n        . \'h1{font-size:22px;line-height:1.5}h2{font-size:18px}\'\n        . \'details.mail,details.memo{border:1px solid #ddd;border-radius:12px;padding:4px 16px;margin:12px 0;background:#fff}\'\n        . \'details.mail summary,details.memo summary{cursor:pointer;font-weight:700;padding:12px 0;list-style-position:outside}\'\n        . \'details.mail summary:hover,details.memo summary:hover{color:#b3540a}\'\n        . \'details[open]{border-color:#c9a86a}\'\n        . \'pre{white-space:pre-wrap;font-family:inherit;margin:8px 0 16px}\'\n        . \'button{padding:8px 16px;border-radius:8px;cursor:pointer;border:1px solid #bbb;background:#f7f3ea}\'\n        . \'.tools{margin:16px 0}\'\n        . \'.schedule{margin:20px 0}.tblwrap{overflow-x:auto}\'\n        . \'table{border-collapse:collapse;width:100%;font-size:14px;line-height:1.6}\'\n        . \'th,td{border:1px solid #ddd;padding:8px 10px;text-align:left;vertical-align:top}\'\n        . \'th{background:#f7f3ea;white-space:nowrap}td:first-child,td:nth-child(2){white-space:nowrap}</style>\'\n        . \'</head><body>\' . $body\n        . \'<script>function copyMail(b){var d=b.closest("details");\'\n        . \'var t=d.querySelector("summary").textContent+"\\n\\n"+d.querySelector("pre").textContent;\'\n        . \'if(navigator.clipboard){navigator.clipboard.writeText(t).then(function(){b.textContent="コピーしました";});}\'\n        . \'else{var ta=document.createElement("textarea");ta.value=t;document.body.appendChild(ta);\'\n        . \'ta.select();document.execCommand("copy");ta.remove();b.textContent="コピーしました";}}\'\n        . \'function toggleAll(open){document.querySelectorAll("details.mail").forEach(function(d){d.open=open;});}</script>\'\n        . \'</body></html>\';\n}\n$token = $_SERVER[\'HTTP_X_JOB_TOKEN\'] ?? \'\';\n$token_ok = hash_equals($TOKEN_HASH, hash(\'sha256\', $token));\nfunction session_email() {\n    $ubase = dirname(__DIR__) . \'/lp-users\';\n    $tok = $_COOKIE[\'lp_session\'] ?? \'\';\n    if (!$tok || !preg_match(\'/^[a-f0-9]{64}$/\', $tok)) { return null; }\n    $f = $ubase . \'/s_\' . hash(\'sha256\', $tok) . \'.json\';\n    if (!is_file($f)) { return null; }\n    $s = json_decode(file_get_contents($f), true);\n    if (!$s || ($s[\'exp\'] ?? 0) < time()) { return null; }\n    return $s[\'email\'] ?? null;\n}\n$member = session_email();\n$action = $_GET[\'action\'] ?? \'\';\n// pending/complete/resend_mail: token only. create/status/result*: token or member session.\nif (in_array($action, [\'pending\', \'complete\', \'resend_mail\', \'knowledge\', \'optins\'], true) && !$token_ok) {\n    fail(403, \'forbidden\');\n}\nif (in_array($action, [\'create\', \'status\', \'result\', \'result_mails\', \'result_mails_md\', \'result_file\'], true)\n    && !$token_ok && !$member) {\n    fail(401, \'login required\');\n}\n$raw = file_get_contents(\'php://input\');\nif (strlen($raw) > 9000000) { fail(413, \'too large\'); }\n$body = json_decode($raw, true);\nif ($action === \'pending_count\') {\n    // Public, count only (event-driven wake check). No personal data / inputs.\n    $n = 0;\n    foreach (glob($base . \'/*.json\') ?: [] as $f) {\n        if (strpos(basename($f), \'rl_\') === 0) { continue; }\n        $j = json_decode(file_get_contents($f), true);\n        if ($j && ($j[\'status\'] ?? \'\') === \'pending\') { $n++; }\n    }\n    echo json_encode([\'count\' => $n]);\n} elseif ($action === \'create\') {\n    if (!is_array($body) || empty($body[\'inputs\'])) { fail(400, \'inputs required\'); }\n    $ip = $_SERVER[\'REMOTE_ADDR\'] ?? \'unknown\';\n    $rl = $base . \'/rl_\' . md5($ip) . \'.json\';\n    $now = time(); $hits = [];\n    if (is_file($rl)) { $hits = json_decode(file_get_contents($rl), true) ?: []; }\n    $hits = array_values(array_filter($hits, function($t) use ($now) { return $t > $now - 3600; }));\n    if (count($hits) >= 20) { fail(429, \'rate limit\'); }\n    $hits[] = $now; file_put_contents($rl, json_encode($hits), LOCK_EX);\n    $id = bin2hex(random_bytes(8));\n    $inputs = $body[\'inputs\'];\n    if ($member && empty($inputs[\'f-notify\'])) { $inputs[\'f-notify\'] = $member; }\n    $job = [\'id\' => $id, \'status\' => \'pending\', \'created\' => $now, \'inputs\' => $inputs,\n        \'owner\' => $member];\n    file_put_contents($base . \'/\' . $id . \'.json\', json_encode($job, JSON_UNESCAPED_UNICODE), LOCK_EX);\n    echo json_encode([\'id\' => $id, \'status\' => \'pending\']);\n} elseif ($action === \'pending\') {\n    $out = [];\n    foreach (glob($base . \'/*.json\') ?: [] as $f) {\n        if (strpos(basename($f), \'rl_\') === 0) { continue; }\n        $j = json_decode(file_get_contents($f), true);\n        if ($j && ($j[\'status\'] ?? \'\') === \'pending\') { $out[] = $j; }\n    }\n    echo json_encode([\'jobs\' => $out], JSON_UNESCAPED_UNICODE);\n} elseif ($action === \'status\') {\n    $id = preg_replace(\'/[^a-f0-9]/\', \'\', $_GET[\'id\'] ?? \'\');\n    $f = $base . \'/\' . $id . \'.json\';\n    if (!$id || !is_file($f)) { fail(404, \'not found\'); }\n    $j = json_decode(file_get_contents($f), true);\n    if (!$token_ok && (($j[\'owner\'] ?? null) !== $member)) { fail(403, \'forbidden\'); }\n    echo json_encode([\'id\' => $id, \'status\' => $j[\'status\'] ?? \'unknown\',\n        \'mock_url\' => $j[\'mock_url\'] ?? null,\n        \'mail_sent\' => $j[\'mail_sent\'] ?? null,\n        \'has_notify\' => !empty($j[\'inputs\'][\'f-notify\'])]);\n} elseif ($action === \'resend_mail\') {\n    $id = preg_replace(\'/[^a-f0-9]/\', \'\', $_GET[\'id\'] ?? ($body[\'id\'] ?? \'\'));\n    $f = $base . \'/\' . $id . \'.json\';\n    if (!$id || !is_file($f)) { fail(404, \'not found\'); }\n    $j = json_decode(file_get_contents($f), true);\n    if (($j[\'status\'] ?? \'\') !== \'done\') { fail(400, \'not done\'); }\n    $sent = send_notify($j);\n    $j[\'mail_sent\'] = $sent; $j[\'mail_resent\'] = time();\n    file_put_contents($f, json_encode($j, JSON_UNESCAPED_UNICODE), LOCK_EX);\n    echo json_encode([\'id\' => $id, \'mail_sent\' => $sent,\n        \'has_notify\' => !empty($j[\'inputs\'][\'f-notify\'])]);\n} elseif ($action === \'complete\') {\n    $id = preg_replace(\'/[^a-f0-9]/\', \'\', $body[\'id\'] ?? \'\');\n    $f = $base . \'/\' . $id . \'.json\';\n    if (!$id || !is_file($f)) { fail(404, \'not found\'); }\n    $html = $body[\'html\'] ?? \'\';\n    if (!$html || strlen($html) > 2500000) { fail(400, \'html required\'); }\n    $dir = __DIR__ . \'/admin/lp-stepmail/mock/\' . $id;\n    if (!is_dir($dir)) { mkdir($dir, 0755, true); }\n    file_put_contents($dir . \'/index.html\', $html, LOCK_EX);\n    $saved_images = [];\n    if (!empty($body[\'images\']) && is_array($body[\'images\'])) {\n        $total = 0;\n        foreach (array_slice($body[\'images\'], 0, 10) as $img) {\n            $name = basename((string)($img[\'name\'] ?? \'\'));\n            $name = preg_replace(\'/[^A-Za-z0-9._-]/\', \'_\', $name);\n            if (!preg_match(\'/\\.(png|jpg|jpeg|webp)$/i\', $name)) { continue; }\n            $data = base64_decode((string)($img[\'data_base64\'] ?? \'\'), true);\n            if ($data === false || strlen($data) > 2000000) { continue; }\n            $total += strlen($data);\n            if ($total > 5000000) { break; }\n            file_put_contents($dir . \'/\' . $name, $data, LOCK_EX);\n            $saved_images[] = $name;\n        }\n    }\n    file_put_contents($dir . \'/.htaccess\',\n        "AddCharset UTF-8 .md .html\\n", LOCK_EX);\n    if (!empty($body[\'mails_md\'])) {\n        file_put_contents($dir . \'/stepmail.md\', "\\xEF\\xBB\\xBF" . $body[\'mails_md\'], LOCK_EX);\n        file_put_contents($dir . \'/stepmail.html\', mails_html($body[\'mails_md\']), LOCK_EX);\n    }\n    $j = json_decode(file_get_contents($f), true);\n    $j[\'status\'] = \'done\'; $j[\'completed\'] = time();\n    $j[\'mock_url\'] = \'https://kurashidatalab.com/admin/lp-stepmail/mock/\' . $id . \'/\';\n    $j[\'mail_sent\'] = send_notify($j);\n    file_put_contents($f, json_encode($j, JSON_UNESCAPED_UNICODE), LOCK_EX);\n    echo json_encode([\'id\' => $id, \'status\' => \'done\', \'mock_url\' => $j[\'mock_url\'],\n        \'mail_sent\' => $j[\'mail_sent\'], \'images\' => $saved_images]);\n} elseif (in_array($action, [\'result\', \'result_mails\', \'result_mails_md\', \'result_file\'], true)) {\n    $id = preg_replace(\'/[^a-f0-9]/\', \'\', $_GET[\'id\'] ?? \'\');\n    $f = $base . \'/\' . $id . \'.json\';\n    if (!$id || !is_file($f)) { fail(404, \'not found\'); }\n    $j = json_decode(file_get_contents($f), true);\n    if (!$token_ok && (($j[\'owner\'] ?? null) !== $member)) { fail(403, \'forbidden\'); }\n    $dir = __DIR__ . \'/admin/lp-stepmail/mock/\' . $id;\n    header_remove(\'Content-Type\');\n    if ($action === \'result_file\') {\n        $name = basename((string)($_GET[\'name\'] ?? \'\'));\n        if (!preg_match(\'/^[A-Za-z0-9._-]+\\.(png|jpg|jpeg|webp)$/i\', $name)\n            || !is_file($dir . \'/\' . $name)) { fail(404, \'not found\'); }\n        $ext = strtolower(pathinfo($name, PATHINFO_EXTENSION));\n        $mime = [\'png\' => \'image/png\', \'jpg\' => \'image/jpeg\', \'jpeg\' => \'image/jpeg\',\n            \'webp\' => \'image/webp\'][$ext];\n        header(\'Content-Type: \' . $mime);\n        header(\'Cache-Control: private, max-age=3600\');\n        readfile($dir . \'/\' . $name);\n    } elseif ($action === \'result_mails_md\') {\n        if (!is_file($dir . \'/stepmail.md\')) { fail(404, \'not found\'); }\n        header(\'Content-Type: text/plain; charset=utf-8\');\n        readfile($dir . \'/stepmail.md\');\n    } else {\n        $file = $action === \'result\' ? \'index.html\' : \'stepmail.html\';\n        if (!is_file($dir . \'/\' . $file)) { fail(404, \'not ready\'); }\n        $html = file_get_contents($dir . \'/\' . $file);\n        // Rewrite relative image references to the authenticated file endpoint.\n        $html = preg_replace_callback(\n            \'/(src|href)="(?!https?:|data:|#|\\/)([A-Za-z0-9._-]+\\.(?:png|jpg|jpeg|webp))"/i\',\n            function($m) use ($id) {\n                return $m[1] . \'="/lp-job.php?action=result_file&id=\' . $id\n                    . \'&name=\' . $m[2] . \'"\';\n            }, $html);\n        header(\'Content-Type: text/html; charset=utf-8\');\n        header(\'Cache-Control: private, no-store\');\n        echo $html;\n    }\n} elseif ($action === \'knowledge\') {\n    $ind = $_GET[\'industry\'] ?? \'\';\n    $kn = json_decode(@file_get_contents(__DIR__ . \'/admin/lp-review/knowledge.json\'), true);\n    $initial = $kn[\'industries\'] ?? [];\n    $data = json_decode(@file_get_contents(dirname(__DIR__) . \'/lp-review-data.json\'), true);\n    $reviews = $data[\'reviews\'] ?? [];\n    $by = [];\n    foreach ($reviews as $r) {\n        $k = $r[\'industry\'] ?? \'その他\';\n        if (!isset($by[$k])) $by[$k] = [\'n\' => 0, \'sum\' => 0, \'good\' => [], \'fix\' => [], \'next\' => []];\n        $by[$k][\'n\']++; $by[$k][\'sum\'] += ($r[\'avg\'] ?? 0);\n        if (($r[\'avg\'] ?? 0) >= 4 && trim($r[\'good\'] ?? \'\') !== \'\') $by[$k][\'good\'][] = $r[\'good\'];\n        if (($r[\'avg\'] ?? 0) <= 3 && trim($r[\'fix\'] ?? \'\') !== \'\') $by[$k][\'fix\'][] = $r[\'fix\'];\n        if (trim($r[\'next\'] ?? \'\') !== \'\') $by[$k][\'next\'][] = $r[\'next\'];\n    }\n    foreach ($by as $k => $v) {\n        $by[$k][\'avg\'] = $v[\'n\'] ? round($v[\'sum\'] / $v[\'n\'], 2) : null;\n        $by[$k][\'weight\'] = round($v[\'n\'] / ($v[\'n\'] + 5), 2);\n        unset($by[$k][\'sum\']);\n        foreach ([\'good\',\'fix\',\'next\'] as $kk) $by[$k][$kk] = array_slice(array_reverse($by[$k][$kk]), 0, 10);\n    }\n    if ($ind !== \'\') {\n        echo json_encode([\'industry\' => $ind, \'initial\' => $initial[$ind] ?? null,\n            \'learned\' => $by[$ind] ?? [\'n\' => 0, \'weight\' => 0]], JSON_UNESCAPED_UNICODE);\n    } else {\n        echo json_encode([\'initial\' => $initial, \'learned\' => $by], JSON_UNESCAPED_UNICODE);\n    }\n} elseif ($action === \'optins\') {\n    // Opt-in list export for PDCA sheet sync (token only). Never returns pass_hash.\n    $ubase = dirname(__DIR__) . \'/lp-users\';\n    $jobs_by = [];\n    foreach (glob($base . \'/*.json\') ?: [] as $f) {\n        if (strpos(basename($f), \'rl_\') === 0) { continue; }\n        $j = json_decode(file_get_contents($f), true);\n        $owner = $j[\'owner\'] ?? null;\n        if (!$owner) { continue; }\n        if (!isset($jobs_by[$owner])) { $jobs_by[$owner] = [\'count\' => 0, \'last\' => 0]; }\n        $jobs_by[$owner][\'count\']++;\n        $jobs_by[$owner][\'last\'] = max($jobs_by[$owner][\'last\'], $j[\'created\'] ?? 0);\n    }\n    $out = [];\n    foreach (glob($ubase . \'/u_*.json\') ?: [] as $f) {\n        $u = json_decode(file_get_contents($f), true);\n        if (!$u || empty($u[\'email\'])) { continue; }\n        $jb = $jobs_by[$u[\'email\']] ?? [\'count\' => 0, \'last\' => 0];\n        $out[] = [\'email\' => $u[\'email\'], \'created\' => $u[\'created\'] ?? null,\n            \'jobs\' => $jb[\'count\'], \'last_job\' => $jb[\'last\'] ?: null];\n    }\n    usort($out, function($a, $b) { return ($a[\'created\'] ?? 0) <=> ($b[\'created\'] ?? 0); });\n    echo json_encode([\'count\' => count($out), \'optins\' => $out], JSON_UNESCAPED_UNICODE);\n} else { fail(400, \'unknown action\'); }\n'
JOB_TOKEN = 'f3c908e196d6893cf442a25f19159ca90654f8a5dcccdc4f'

BANNER_PHP = '<?php\n// LP banner generator: crafted SVG banner (gradient + decoration + typography).\n// Query: title, sub, badge, color (hex, e.g. f3a847), w, h. Public but noindex.\nheader(\'Content-Type: image/svg+xml; charset=utf-8\');\nheader(\'X-Robots-Tag: noindex, nofollow\');\nheader(\'Cache-Control: public, max-age=86400\');\n\nfunction esc($s) { return htmlspecialchars((string)$s, ENT_QUOTES, \'UTF-8\'); }\nfunction clampi($v, $min, $max, $def) {\n    $v = intval($v ?? $def);\n    return max($min, min($max, $v));\n}\nfunction shade($hex, $f) {\n    $r = hexdec(substr($hex, 0, 2)); $g = hexdec(substr($hex, 2, 2)); $b = hexdec(substr($hex, 4, 2));\n    if ($f >= 0) { $r += (255 - $r) * $f; $g += (255 - $g) * $f; $b += (255 - $b) * $f; }\n    else { $r *= (1 + $f); $g *= (1 + $f); $b *= (1 + $f); }\n    return sprintf(\'#%02x%02x%02x\', (int)$r, (int)$g, (int)$b);\n}\nfunction wrap_jp($text, $per) {\n    $lines = []; $len = mb_strlen($text);\n    for ($i = 0; $i < $len; $i += $per) { $lines[] = mb_substr($text, $i, $per); }\n    return array_slice($lines, 0, 3);\n}\n\n$title = mb_substr(trim($_GET[\'title\'] ?? \'タイトル\'), 0, 60);\n$sub   = mb_substr(trim($_GET[\'sub\'] ?? \'\'), 0, 80);\n$badge = mb_substr(trim($_GET[\'badge\'] ?? \'\'), 0, 24);\n$color = preg_replace(\'/[^0-9a-fA-F]/\', \'\', $_GET[\'color\'] ?? \'f3a847\');\nif (strlen($color) !== 6) { $color = \'f3a847\'; }\n$w = clampi($_GET[\'w\'] ?? null, 300, 1600, 1200);\n$h = clampi($_GET[\'h\'] ?? null, 160, 900, 480);\n\n$c0 = shade($color, 0.55); $c1 = \'#\' . strtolower($color); $c2 = shade($color, -0.28);\n$ink = \'#26221c\';\n$pad = (int)($w * 0.055);\n$titleSize = (int)max(28, min(64, $w / 15));\n$per = max(6, (int)(($w - $pad * 2 - $w * 0.16) / ($titleSize * 0.98)));\n$lines = wrap_jp($title, $per);\n$lineH = (int)($titleSize * 1.32);\n$blockH = count($lines) * $lineH + ($sub !== \'\' ? 44 : 0) + ($badge !== \'\' ? 52 : 0);\n$y = (int)(($h - $blockH) / 2);\n\n$dots = \'\';\nfor ($r = 0; $r < 5; $r++) {\n    for ($c = 0; $c < 8; $c++) {\n        $dots .= \'<circle cx="\' . ($w - $pad - $c * 26) . \'" cy="\' . ($pad + $r * 26)\n            . \'" r="4" fill="#ffffff" opacity="0.35"/>\';\n    }\n}\n$badgeW = $badge !== \'\' ? (int)(mb_strlen($badge) * 17 + 40) : 0;\n\necho \'<?xml version="1.0" encoding="UTF-8"?>\' . "\\n";\n?>\n<svg xmlns="http://www.w3.org/2000/svg" width="<?= $w ?>" height="<?= $h ?>" viewBox="0 0 <?= $w ?> <?= $h ?>" role="img" aria-label="<?= esc($title) ?>">\n<defs>\n<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">\n<stop offset="0" stop-color="<?= $c0 ?>"/><stop offset="0.55" stop-color="<?= $c1 ?>"/><stop offset="1" stop-color="<?= $c2 ?>"/>\n</linearGradient>\n<linearGradient id="sheen" x1="0" y1="0" x2="0" y2="1">\n<stop offset="0" stop-color="#ffffff" stop-opacity="0.35"/><stop offset="0.5" stop-color="#ffffff" stop-opacity="0"/>\n</linearGradient>\n</defs>\n<rect width="<?= $w ?>" height="<?= $h ?>" fill="url(#bg)"/>\n<circle cx="<?= (int)($w * 0.92) ?>" cy="<?= (int)(-$h * 0.25) ?>" r="<?= (int)($h * 0.75) ?>" fill="#ffffff" opacity="0.14"/>\n<circle cx="<?= (int)($w * 0.86) ?>" cy="<?= (int)($h * 1.12) ?>" r="<?= (int)($h * 0.62) ?>" fill="<?= $ink ?>" opacity="0.10"/>\n<polygon points="<?= (int)($w * 0.62) ?>,<?= $h ?> <?= $w ?>,<?= (int)($h * 0.42) ?> <?= $w ?>,<?= $h ?>" fill="#ffffff" opacity="0.10"/>\n<?= $dots ?>\n<rect width="<?= $w ?>" height="<?= $h ?>" fill="url(#sheen)"/>\n<rect x="0" y="<?= $h - 10 ?>" width="<?= $w ?>" height="10" fill="<?= $ink ?>" opacity="0.85"/>\n<g font-family="\'Hiragino Sans\',\'Hiragino Kaku Gothic ProN\',\'Noto Sans JP\',sans-serif">\n<?php if ($badge !== \'\'): ?>\n<rect x="<?= $pad ?>" y="<?= $y ?>" width="<?= $badgeW ?>" height="38" rx="19" fill="<?= $ink ?>"/>\n<text x="<?= $pad + 20 ?>" y="<?= $y + 26 ?>" font-size="17" font-weight="700" fill="#ffffff" letter-spacing="1"><?= esc($badge) ?></text>\n<?php $y += 56; endif; ?>\n<rect x="<?= $pad ?>" y="<?= $y + 6 ?>" width="54" height="7" rx="3.5" fill="<?= $ink ?>"/>\n<?php $y += 30; foreach ($lines as $i => $line): ?>\n<text x="<?= $pad ?>" y="<?= $y + $titleSize + $i * $lineH ?>" font-size="<?= $titleSize ?>" font-weight="900" fill="<?= $ink ?>" letter-spacing="0.5"><?= esc($line) ?></text>\n<?php endforeach; $y += count($lines) * $lineH + 14; ?>\n<?php if ($sub !== \'\'): ?>\n<text x="<?= $pad ?>" y="<?= $y + 24 ?>" font-size="<?= (int)max(16, $titleSize * 0.42) ?>" font-weight="600" fill="<?= $ink ?>" opacity="0.82"><?= esc($sub) ?></text>\n<?php endif; ?>\n</g>\n<g transform="translate(<?= $w - $pad - 56 ?>,<?= $h - $pad - 56 ?>)">\n<circle r="28" fill="<?= $ink ?>"/>\n<path d="M-10 0 H12 M4 -9 L13 0 L4 9" stroke="#ffffff" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>\n</g>\n</svg>\n'

LP_ASSETS_CSS = '/* LP reusable assets: badges, bands, CTA, checklist, comparison, FAQ, sticky CTA, wave divider.\n   Usage: <link rel="stylesheet" href="/admin/lp-stepmail/lp-assets.css"> or copy needed parts inline.\n   Brand color via --lp-brand (default #f3a847), ink --lp-ink, accent --lp-accent. */\n:root{--lp-brand:#f3a847;--lp-brand-soft:#fff3dc;--lp-ink:#26221c;--lp-accent:#d94f04;--lp-accent-dark:#8f3200;--lp-line:#ecd9b8}\n.lp-badge{display:inline-block;background:var(--lp-ink);color:#fff;padding:6px 18px;border-radius:999px;font-size:14px;font-weight:700;letter-spacing:.06em}\n.lp-badge--brand{background:var(--lp-brand);color:var(--lp-ink)}\n.lp-badge--outline{background:transparent;color:var(--lp-ink);border:2px solid var(--lp-ink)}\n.lp-band{background:linear-gradient(90deg,var(--lp-accent),var(--lp-brand));color:#fff;text-align:center;font-weight:800;padding:12px 16px;letter-spacing:.04em}\n.lp-band--ink{background:var(--lp-ink);color:#fff7e8}\n.lp-hero{background:linear-gradient(150deg,var(--lp-brand-soft),#ffe1ae 55%,var(--lp-brand));overflow:hidden;position:relative}\n.lp-hero__kv{width:100%;height:auto;display:block;border-radius:20px;box-shadow:0 24px 48px rgba(120,64,0,.25)}\n.lp-kv-frame{position:relative;border-radius:20px;overflow:hidden}\n.lp-kv-frame::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,transparent 55%,rgba(38,34,28,.45));pointer-events:none}\n.lp-cta{display:inline-block;background:var(--lp-accent);color:#fff;text-decoration:none;font-weight:800;font-size:20px;padding:18px 38px;border-radius:999px;box-shadow:0 6px 0 var(--lp-accent-dark);text-align:center;transition:transform .08s}\n.lp-cta:active{transform:translateY(3px);box-shadow:0 3px 0 var(--lp-accent-dark)}\n.lp-cta--brand{background:var(--lp-brand);color:var(--lp-ink);box-shadow:0 6px 0 #b97a1e}\n.lp-cta-sub{display:block;font-size:13px;font-weight:600;opacity:.9;margin-top:2px}\n.lp-offer{background:#fff;border:3px solid var(--lp-ink);border-radius:20px;padding:24px;box-shadow:8px 8px 0 var(--lp-ink)}\n.lp-checks{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px}\n.lp-card{background:#fff;border:1px solid var(--lp-line);border-radius:18px;padding:24px}\n.lp-check{position:relative;padding-left:34px}\n.lp-check::before{content:"✓";position:absolute;left:0;top:0;width:24px;height:24px;border-radius:50%;background:var(--lp-brand);color:var(--lp-ink);font-weight:900;display:grid;place-items:center;font-size:14px}\n.lp-num{width:44px;height:44px;border-radius:50%;background:var(--lp-brand);display:grid;place-items:center;font-weight:900;font-size:20px;margin-bottom:12px}\n.lp-eyebrow{color:var(--lp-accent);font-weight:800;letter-spacing:.12em;font-size:14px}\n.lp-marker{background:linear-gradient(transparent 62%,#ffe1ae 62%)}\n.lp-table{width:100%;border-collapse:collapse;background:#fff;border-radius:16px;overflow:hidden}\n.lp-table th,.lp-table td{padding:16px;border-bottom:1px solid #f0e2c8;text-align:left;vertical-align:top}\n.lp-table th{background:#fff0d6}\n.lp-table td.lp-hl,.lp-table th.lp-hl{background:#ffe7bd;font-weight:700}\n.lp-price{background:#fff;border:3px solid var(--lp-brand);border-radius:24px;padding:34px;text-align:center;box-shadow:0 18px 40px rgba(160,90,0,.14)}\n.lp-faq details{background:#fff;border:1px solid var(--lp-line);border-radius:14px;padding:18px 22px;margin:12px 0}\n.lp-faq summary{font-weight:800;cursor:pointer;font-size:17px}\n.lp-sticky-cta{position:fixed;left:0;right:0;bottom:0;background:rgba(38,34,28,.94);padding:12px 16px;text-align:center;z-index:50}\n.lp-sticky-cta .lp-cta{width:min(560px,100%)}\n.lp-wave{display:block;width:100%;height:56px;margin-bottom:-1px}\n.lp-dots{background-image:radial-gradient(rgba(255,255,255,.4) 3px,transparent 3.5px);background-size:26px 26px}\n.lp-trust{display:flex;flex-wrap:wrap;gap:10px 22px;font-weight:700;font-size:15px}\n.lp-trust span::before{content:"✓ ";color:var(--lp-accent);font-weight:900}\n@media(max-width:640px){.lp-cta{font-size:18px;padding:16px 26px;width:100%}.lp-offer{box-shadow:5px 5px 0 var(--lp-ink)}}\n'
import re as _re_mod
re = _re_mod
AUTH_PHP = '<?php\n// LP+stepmail member auth. Email -> generated password mailed to user. Free membership.\n// Users/sessions stored as JSON outside public_html (lp-users/, 0700). Passwords: password_hash only.\n// Session cookie: random token, only sha256 hash stored server-side. HttpOnly/Secure/SameSite=Lax.\nheader(\'Content-Type: application/json; charset=utf-8\');\nheader(\'X-Robots-Tag: noindex, nofollow\');\nheader(\'Cache-Control: no-store\');\n$ubase = dirname(__DIR__) . \'/lp-users\';\nif (!is_dir($ubase)) { @mkdir($ubase, 0700, true); }\n$LOGIN_URL = \'https://kurashidatalab.com/lp-stepmail/\';\nfunction fail($code, $msg) { http_response_code($code); echo json_encode([\'error\' => $msg], JSON_UNESCAPED_UNICODE); exit; }\nfunction ok($data) { echo json_encode($data, JSON_UNESCAPED_UNICODE); exit; }\nfunction user_file($email) { global $ubase; return $ubase . \'/u_\' . hash(\'sha256\', $email) . \'.json\'; }\nfunction load_user($email) {\n    $f = user_file($email);\n    if (!is_file($f)) { return null; }\n    return json_decode(file_get_contents($f), true);\n}\nfunction save_user($u) {\n    file_put_contents(user_file($u[\'email\']), json_encode($u, JSON_UNESCAPED_UNICODE), LOCK_EX);\n    @chmod(user_file($u[\'email\']), 0600);\n}\nfunction rate_limit($kind, $max) {\n    global $ubase;\n    $ip = $_SERVER[\'REMOTE_ADDR\'] ?? \'unknown\';\n    $f = $ubase . \'/rl_\' . $kind . \'_\' . md5($ip) . \'.json\';\n    $now = time(); $hits = [];\n    if (is_file($f)) { $hits = json_decode(file_get_contents($f), true) ?: []; }\n    $hits = array_values(array_filter($hits, function($t) use ($now) { return $t > $now - 3600; }));\n    if (count($hits) >= $max) { fail(429, \'試行回数が多すぎます。しばらく待ってからお試しください。\'); }\n    $hits[] = $now; file_put_contents($f, json_encode($hits), LOCK_EX);\n}\nfunction gen_password() {\n    $chars = \'abcdefghjkmnpqrstuvwxyzABCDEFGHJKMNPQRSTUVWXYZ23456789\';\n    $pw = \'\';\n    for ($i = 0; $i < 12; $i++) { $pw .= $chars[random_int(0, strlen($chars) - 1)]; }\n    return $pw;\n}\nfunction send_mail($to, $subject, $text) {\n    $headers = "From: noreply@kurashidatalab.com\\r\\n"\n        . "Reply-To: noreply@kurashidatalab.com\\r\\n"\n        . "MIME-Version: 1.0\\r\\nContent-Type: text/plain; charset=UTF-8";\n    return @mail($to, \'=?UTF-8?B?\' . base64_encode($subject) . \'?=\', $text, $headers,\n        \'-fnoreply@kurashidatalab.com\');\n}\nfunction session_email() {\n    global $ubase;\n    $tok = $_COOKIE[\'lp_session\'] ?? \'\';\n    if (!$tok || !preg_match(\'/^[a-f0-9]{64}$/\', $tok)) { return null; }\n    $f = $ubase . \'/s_\' . hash(\'sha256\', $tok) . \'.json\';\n    if (!is_file($f)) { return null; }\n    $s = json_decode(file_get_contents($f), true);\n    if (!$s || ($s[\'exp\'] ?? 0) < time()) { @unlink($f); return null; }\n    return $s[\'email\'] ?? null;\n}\nfunction issue_session($email) {\n    global $ubase;\n    $tok = bin2hex(random_bytes(32));\n    $exp = time() + 30 * 24 * 3600;\n    $f = $ubase . \'/s_\' . hash(\'sha256\', $tok) . \'.json\';\n    file_put_contents($f, json_encode([\'email\' => $email, \'exp\' => $exp]), LOCK_EX);\n    @chmod($f, 0600);\n    setcookie(\'lp_session\', $tok, [\'expires\' => $exp, \'path\' => \'/\',\n        \'secure\' => true, \'httponly\' => true, \'samesite\' => \'Lax\']);\n}\nfunction drop_sessions($email, $keep_hash = null) {\n    global $ubase;\n    foreach (glob($ubase . \'/s_*.json\') ?: [] as $f) {\n        if ($keep_hash && basename($f) === \'s_\' . $keep_hash . \'.json\') { continue; }\n        $s = json_decode(file_get_contents($f), true);\n        if ($s && ($s[\'email\'] ?? \'\') === $email) { @unlink($f); }\n    }\n}\n\n$action = $_GET[\'action\'] ?? \'\';\n$raw = file_get_contents(\'php://input\');\nif (strlen($raw) > 20000) { fail(413, \'too large\'); }\n$body = json_decode($raw, true) ?: [];\n$email = strtolower(trim((string)($body[\'email\'] ?? \'\')));\n\nif ($action === \'me\') {\n    $me = session_email();\n    ok([\'logged_in\' => $me !== null, \'email\' => $me]);\n}\n// All state-changing actions: POST only (with SameSite=Lax cookie = CSRF mitigation).\nif (($_SERVER[\'REQUEST_METHOD\'] ?? \'\') !== \'POST\') { fail(405, \'POST only\'); }\n\n$GENERIC = \'メールアドレスが正しければ、パスワードを記載したメールを送信します。受信トレイ（迷惑メールフォルダ含む）をご確認ください。\';\n\nif ($action === \'register\') {\n    rate_limit(\'register\', 5);\n    if (filter_var($email, FILTER_VALIDATE_EMAIL)) {\n        $u = load_user($email);\n        if ($u) {\n            // Already registered: do NOT overwrite password (account-takeover guard).\n            // Send guidance mail only; password reissue is via action=reset.\n            send_mail($email, \'LP＋ステップメール生成ツール 登録について\',\n                "このメールアドレスは既に登録されています。\\n\\nログイン: " . $LOGIN_URL . "\\n"\n                . "パスワードをお忘れの場合は、ログイン画面の「パスワード再発行」から新しいパスワードを発行してください。\\n\\n"\n                . "※心当たりがない場合はこのメールを破棄してください。\\nくらしデータラボ");\n        } else {\n            $pw = gen_password();\n            save_user([\'email\' => $email, \'pass_hash\' => password_hash($pw, PASSWORD_DEFAULT),\n                \'created\' => time()]);\n            send_mail($email, \'LP＋ステップメール生成ツール パスワード発行\',\n                "会員登録ありがとうございます。ログイン用パスワードを発行しました。\\n\\n"\n                . "ログインURL: " . $LOGIN_URL . "\\nメールアドレス: " . $email . "\\nパスワード: " . $pw . "\\n\\n"\n                . "ログイン後、パスワードは変更できます。このメールは大切に保管してください。\\n"\n                . "※心当たりがない場合はこのメールを破棄してください。\\nくらしデータラボ");\n        }\n    }\n    ok([\'message\' => $GENERIC]);\n} elseif ($action === \'reset\') {\n    rate_limit(\'reset\', 5);\n    if (filter_var($email, FILTER_VALIDATE_EMAIL)) {\n        $u = load_user($email);\n        if ($u) {\n            $pw = gen_password();\n            $u[\'pass_hash\'] = password_hash($pw, PASSWORD_DEFAULT);\n            save_user($u);\n            drop_sessions($email);\n            send_mail($email, \'LP＋ステップメール生成ツール パスワード再発行\',\n                "新しいパスワードを発行しました。以前のパスワードは無効です。\\n\\n"\n                . "ログインURL: " . $LOGIN_URL . "\\nメールアドレス: " . $email . "\\nパスワード: " . $pw . "\\n\\n"\n                . "※心当たりがない場合は、ログイン後にパスワードを変更してください。\\nくらしデータラボ");\n        }\n    }\n    ok([\'message\' => $GENERIC]);\n} elseif ($action === \'login\') {\n    rate_limit(\'login\', 20);\n    $pw = (string)($body[\'password\'] ?? \'\');\n    $u = filter_var($email, FILTER_VALIDATE_EMAIL) ? load_user($email) : null;\n    // Dummy verify keeps timing similar for unknown emails.\n    $hash = $u[\'pass_hash\'] ?? \'$2y$10$usesomesillystringfore7hnbRJHxXVLeakoG8K30oukPsA.ztMG\';\n    if (!$u || !password_verify($pw, $hash)) {\n        fail(401, \'メールアドレスまたはパスワードが正しくありません。\');\n    }\n    issue_session($email);\n    ok([\'logged_in\' => true, \'email\' => $email]);\n} elseif ($action === \'logout\') {\n    global $ubase;\n    $tok = $_COOKIE[\'lp_session\'] ?? \'\';\n    if ($tok && preg_match(\'/^[a-f0-9]{64}$/\', $tok)) {\n        @unlink($ubase . \'/s_\' . hash(\'sha256\', $tok) . \'.json\');\n    }\n    setcookie(\'lp_session\', \'\', [\'expires\' => time() - 3600, \'path\' => \'/\',\n        \'secure\' => true, \'httponly\' => true, \'samesite\' => \'Lax\']);\n    ok([\'logged_in\' => false]);\n} elseif ($action === \'change_password\') {\n    rate_limit(\'change\', 10);\n    $me = session_email();\n    if (!$me) { fail(401, \'ログインが必要です。\'); }\n    $u = load_user($me);\n    $cur = (string)($body[\'current\'] ?? \'\');\n    $new = (string)($body[\'new\'] ?? \'\');\n    if (!$u || !password_verify($cur, $u[\'pass_hash\'])) {\n        fail(401, \'現在のパスワードが正しくありません。\');\n    }\n    if (strlen($new) < 8 || strlen($new) > 200) {\n        fail(400, \'新しいパスワードは8文字以上にしてください。\');\n    }\n    $u[\'pass_hash\'] = password_hash($new, PASSWORD_DEFAULT);\n    save_user($u);\n    $tok = $_COOKIE[\'lp_session\'] ?? \'\';\n    drop_sessions($me, $tok ? hash(\'sha256\', $tok) : null);\n    ok([\'message\' => \'パスワードを変更しました。\']);\n} else {\n    fail(400, \'unknown action\');\n}\n'

_AUTH_UI = """
<style>
.lp-landing{--ink:#17233b;--accent:#f3722c;--paper:#fff8f0;color:var(--ink)}
.lp-fv{background:var(--ink);color:#fff;border-radius:16px;padding:2rem 1.4rem;margin:1rem 0}
.lp-fv .badge{display:inline-block;background:var(--accent);color:#fff;font-weight:700;border-radius:999px;padding:.15rem .8rem;font-size:.85rem}
.lp-fv h2{font-size:1.9rem;line-height:1.35;margin:.7rem 0 .4rem}
.lp-fv p{margin:.4rem 0}
.lp-fv .get{background:#fff;color:var(--ink);border-radius:12px;padding:1rem;margin-top:1.1rem}
.lp-fv .get label{margin-top:0}
.lp-fv button.main{background:var(--accent);color:#fff;width:100%;font-size:1.1rem;padding:.9rem;border-radius:12px}
.lp-micro{font-size:.85rem;color:#555;text-align:center;margin:.5rem 0 0}
.lp-sec{margin:2.2rem 0}
.lp-sec h2{font-size:1.45rem;border-bottom:3px solid var(--accent);padding-bottom:.3rem}
.lp-check{list-style:none;padding:0}
.lp-check li{padding:.45rem 0 .45rem 1.7rem;position:relative;border-bottom:1px solid #eee}
.lp-check li:before{content:"✓";position:absolute;left:.2rem;color:var(--accent);font-weight:700}
.lp-steps{display:grid;gap:.8rem}
.lp-step{border:1px solid #e5ddcf;background:var(--paper);border-radius:12px;padding:1rem}
.lp-step b.num{display:inline-block;background:var(--ink);color:#fff;border-radius:50%;width:1.7rem;height:1.7rem;text-align:center;line-height:1.7rem;margin-right:.5rem}
.lp-faq details{border-bottom:1px solid #ddd;padding:.7rem 0}
.lp-faq summary{font-weight:700;cursor:pointer}
.lp-final{background:var(--paper);border:2px solid var(--accent);border-radius:16px;padding:1.6rem 1.2rem;text-align:center;margin:2.2rem 0}
.lp-final button.main{background:var(--accent);color:#fff;font-size:1.1rem;padding:.9rem 1.6rem;border-radius:12px;width:100%}
@media(min-width:700px){.lp-steps{grid-template-columns:1fr 1fr 1fr}.lp-fv h2{font-size:2.3rem}}
</style>
<div id="auth-gate" class="lp-landing">
<section class="lp-fv">
<span class="badge">無料で使えます</span>
<h2>商品の情報を入れるだけで、<br>LPとステップメール一式ができあがる。</h2>
<p>「売れるLPの構成」と「教育して売るステップメール」を、実案件で使われてきた設計ロジックでAIが自動生成します。コピーライターに頼む前に、まず叩き台を手に入れてください。</p>
<div class="get">
<label>メールアドレス<input id="auth-email" type="email" placeholder="you@example.com" autocomplete="email"></label>
<p><button class="main" id="auth-register" type="button">無料でLP＋ステップメールを作る</button></p>
<p class="lp-micro">メールアドレスだけで登録完了（パスワードをメールで発行）／クレジットカード不要／勧誘メールなし</p>
<p class="note" id="auth-msg"></p>
</div>
</section>

<section class="lp-sec">
<h2>こんな悩み、ありませんか？</h2>
<ul class="lp-check">
<li>商品はあるのに、LPを書く手が止まっている</li>
<li>ステップメールを何通・どんな順番で送ればいいか分からない</li>
<li>外注すると数十万円かかる。でも自分で書くと売れる気がしない</li>
<li>特典やFAQまで含めた「一式」を考えるのが重い</li>
</ul>
<p>このツールは、その「一式」をまとめて生成します。情報がまとまっていなくても大丈夫。「おまかせ」を選べば、分かる範囲だけ書いて、不足分はAIが最もらしく補います。</p>
</section>

<section class="lp-sec">
<h2>登録すると、何が手に入る？</h2>
<ul class="lp-check">
<li><b>LPモックアップ</b>：キーヴィジュアル画像・バナー付き、競合に見劣りしない構成（オファー先出し→問題提起→原因→解決策→比較表→価格→FAQ→最終CTA）</li>
<li><b>ステップメール原稿一式</b>：商品の難易度に応じて6〜14通。配信スケジュール表付き、各通にコピーボタン</li>
<li><b>買わない理由を消す設計</b>：「高い」「合うか不安」「今じゃない」などをFAQと各通に割り当てて潰す構成</li>
<li><b>完成通知メール</b>：生成が終わったらメールでお知らせ。結果はログインして何度でも見られます</li>
</ul>
<p class="note">生成物は下書きです。実績数字・お客様の声・期限は捏造しません。公開・配信前に事実と法令適合をご確認ください。ステップメールの配信自体は、お使いの配信ツールで行ってください。</p>
</section>

<section class="lp-sec">
<h2>使い方は3ステップ</h2>
<div class="lp-steps">
<div class="lp-step"><b class="num">1</b><b>メールアドレスで登録</b><p>パスワードがメールで届きます。名前・電話番号・カード登録は不要です。</p></div>
<div class="lp-step"><b class="num">2</b><b>商品の情報を入れる</b><p>質問に答えるだけ。まとまっていなければ「おまかせ」でOKです。</p></div>
<div class="lp-step"><b class="num">3</b><b>完成を受け取る</b><p>数分で生成完了。LPとステップメール原稿をそのままコピーして使えます。</p></div>
</div>
</section>

<section class="lp-sec lp-faq">
<h2>よくある質問</h2>
<details><summary>本当に無料ですか？あとから請求されませんか？</summary><p>現在は無料で提供しています。クレジットカードの登録自体が不要なので、勝手に請求されることはありません。</p></details>
<details><summary>登録すると勧誘メールが来ますか？</summary><p>パスワード発行と生成完了の通知以外、営業メールは送りません。</p></details>
<details><summary>商品情報がまだ固まっていなくても使えますか？</summary><p>使えます。最初の質問で「おまかせ」を選ぶと、分かる範囲の入力だけでAIが不足分を補って生成します。叩き台を見ながら固めていく使い方を想定しています。</p></details>
<details><summary>生成されたLPはそのまま公開できますか？</summary><p>構成とコピーの叩き台として使えます。価格・特典・実績など事実に関わる部分と、特定商取引法・景品表示法・薬機法などへの適合は、公開前にご自身でご確認ください。</p></details>
<details><summary>ステップメールは自動で配信されますか？</summary><p>配信はしません。原稿一式（配信スケジュール表付き）を出力するので、お使いの配信ツールに取り込んでください。</p></details>
<details><summary>パスワードを忘れたら？</summary><p>下のログイン欄から再発行できます。新しいパスワードがメールで届きます。</p></details>
</section>

<section class="lp-final">
<h2 style="margin-top:0">まずは1本、作ってみてください。</h2>
<p>メールアドレスを入れるだけ。LPとステップメール一式の叩き台が、数分で手に入ります。</p>
<p><button class="main" type="button" onclick="window.scrollTo({top:0,behavior:'smooth'});setTimeout(function(){document.getElementById('auth-email').focus();},600);">無料でLP＋ステップメールを作る</button></p>
<p class="lp-micro">クレジットカード不要／勧誘メールなし／登録はメールアドレスのみ</p>
</section>

<div class="card">
<h2 style="margin-top:0">登録済みの方はこちら</h2>
<label>パスワード<input id="auth-pass" type="password" autocomplete="current-password"></label>
<p><button class="main" id="auth-login" type="button">ログイン</button>
<button id="auth-reset" type="button">パスワード再発行</button></p>
<p class="note">ログイン・再発行には、上のメールアドレス欄も入力してください。</p>
</div>
</div>
<div id="member-bar" class="card" style="display:none">
<span id="member-email"></span> でログイン中
<button id="auth-logout" type="button">ログアウト</button>
<details><summary>パスワード変更</summary>
<label>現在のパスワード<input id="auth-cur" type="password" autocomplete="current-password"></label>
<label>新しいパスワード（8文字以上）<input id="auth-new" type="password" autocomplete="new-password"></label>
<p><button id="auth-change" type="button">変更する</button></p></details>
<p class="note" id="member-msg"></p>
</div>
<div class="card"><h2 style="margin-top:0">ご利用にあたって</h2>
<p class="note">本ツールは無料で提供しています。生成されるLP・ステップメール原稿は下書きです。
公開・配信の前に、内容の正確性や法令（特定商取引法、景品表示法、薬機法、特定電子メール法等）への適合を
ご自身でご確認ください。実績・お客様の声・期限などは、事実に基づくものに差し替えてご利用ください。
生成物の利用により生じた結果について、運営者は責任を負いかねます。</p></div>
<script>
window.LP_MEMBER=true;
function authPost(action,data,msgId){
 return fetch('/lp-auth.php?action='+action,{method:'POST',credentials:'same-origin',
  headers:{'Content-Type':'application/json'},body:JSON.stringify(data||{})})
 .then(function(r){return r.json().then(function(j){return {ok:r.ok,j:j};});})
 .then(function(res){
  if(msgId){document.getElementById(msgId).textContent=res.j.message||res.j.error||'';}
  return res;
 }).catch(function(){if(msgId){document.getElementById(msgId).textContent='通信エラーが発生しました。';}});
}
function authRefresh(){
 fetch('/lp-auth.php?action=me',{credentials:'same-origin'})
 .then(function(r){return r.json();})
 .then(function(j){
  var logged=!!j.logged_in;
  document.getElementById('auth-gate').style.display=logged?'none':'block';
  document.getElementById('member-bar').style.display=logged?'block':'none';
  document.getElementById('member-tool').style.display=logged?'block':'none';
  if(logged){
   document.getElementById('member-email').textContent=j.email;
   var n=document.getElementById('f-notify');
   if(n&&!n.value){n.value=j.email;}
  }
 }).catch(function(){});
}
document.addEventListener('DOMContentLoaded',function(){
 var em=function(){return document.getElementById('auth-email').value.trim();};
 document.getElementById('auth-register').onclick=function(){authPost('register',{email:em()},'auth-msg');};
 document.getElementById('auth-reset').onclick=function(){authPost('reset',{email:em()},'auth-msg');};
 document.getElementById('auth-login').onclick=function(){
  authPost('login',{email:em(),password:document.getElementById('auth-pass').value},'auth-msg')
  .then(function(res){if(res&&res.ok){authRefresh();}});
 };
 document.getElementById('auth-logout').onclick=function(){
  authPost('logout',{},null).then(function(){authRefresh();});
 };
 document.getElementById('auth-change').onclick=function(){
  authPost('change_password',{current:document.getElementById('auth-cur').value,
   new:document.getElementById('auth-new').value},'member-msg');
 };
 authRefresh();
});
</script>
"""

def _member_html():
    h = HTML
    # Strip the admin job token from the public member page.
    h = re.sub(r"'X-Job-Token':'[0-9a-f]+'", "'X-Job-Token':''", h)
    h = h.replace("<title>LP＋ステップメール生成 | くらしデータラボ管理</title>",
                  "<title>LP＋ステップメール生成（無料） | くらしデータラボ</title>")
    h = h.replace("<h1>LP＋ステップメール生成（専用）</h1>",
                  "<h1>LP＋ステップメール生成（無料）</h1>")
    marker = "配信は配信ツールで行ってください。入力に無い数字・お客様の声・期限は生成しません。</p>"
    assert marker in h
    h = h.replace(marker, marker + _AUTH_UI + '<div id="member-tool" style="display:none">', 1)
    h = h.replace("</body></html>", "</div></body></html>", 1)
    return h

MEMBER_HTML = _member_html()
