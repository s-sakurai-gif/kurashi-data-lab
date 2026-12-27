"""マッチングアプリ危険サイン診断（2026-12-27追加、無料）。

プロフィール文・やり取りの貼り付けと、写真・行動のチェック項目から、
サクラ・業者・なりすましの可能性を示す危険サインを点数化する。
断定はせず、該当シグナルと確認すべきことを示す。処理はブラウザ内で完結し、
入力内容は送信・保存しない。画像解析は行わない（写真は自己申告チェック）。
"""
CSS = """
.ma{max-width:780px;margin:0 auto}
.ma label{display:block;font-weight:600;font-size:.92rem;margin:.7rem 0}
.ma textarea{width:100%;min-height:110px;font:inherit;padding:.5rem .6rem;margin-top:.25rem;
border:1px solid var(--line,#ccc);border-radius:8px;background:#fff;color:inherit}
.ma button{min-height:44px;font:inherit;font-weight:700;padding:.45rem 1.2rem;border-radius:999px;
border:0;background:#f3a847;color:#222;cursor:pointer;margin:.4rem 0}
.ma .chk{display:flex;gap:.5rem;align-items:flex-start;font-weight:400;margin:.45rem 0}
.ma .chk input{margin-top:.25rem;width:20px;height:20px;flex:none}
.ma .out{border:2px solid #f3a847;border-radius:12px;padding:1rem 1.1rem;background:#fff;margin:1rem 0}
.ma .score{font-size:2rem;font-weight:800}
.ma .note{color:var(--sub,#555);font-size:.9rem;line-height:1.7}
"""
JS = r"""
function $(id){return document.getElementById(id);}
function esc(s){return String(s).replace(/[&<>"']/g,function(c){
 return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
var RULES=[
 {w:25,label:'外部アプリ・外部サイトへの誘導',advice:'アプリ外への移動は、運営の監視を逃れる典型パターンです。移動前にビデオ通話で本人確認を。',
  re:/(line|ライン|カカオ|telegram|テレグラム|whatsapp|インスタ|instagram|id交換|連絡先交換|https?:\/\/)/i},
 {w:30,label:'お金・投資・副業の話',advice:'投資・副業・送金の話が出たら、その時点でやり取りを止めるのが安全です。',
  re:/(投資|副業|暗号資産|仮想通貨|ビットコイン|fx|稼げ|儲か|送金|ギフトカード|口座|振込|入金|出金)/},
 {w:25,label:'個人情報を聞き出す文面',advice:'住所・勤務先・年収・認証コードは教えないでください。',
  re:/(住所|勤務先|年収|給料|貯金|パスワード|認証コード|本人確認書類|免許証)/},
 {w:15,label:'会う・通話を避ける文面',advice:'理由をつけて会う・通話を避け続ける場合は、写真の人物と同一か疑ってください。',
  re:/(通話は苦手|電話はできない|会うのはまだ|出張中|海外に住|単身赴任|忙しくて会えない)/},
 {w:15,label:'急かす・特別感を煽る文面',advice:'「あなただけ」「今だけ」で急かす文面は、判断を鈍らせる手口です。',
  re:/(あなただけ|今だけ|運命|絶対に幸せ|必ず|秘密の話|誰にも言わないで)/}
];
function diagnose(){
 var profile=$('ma-profile').value,chat=$('ma-chat').value;
 var text=profile+'\n'+chat,score=0,hits=[];
 RULES.forEach(function(r){
  if(r.re.test(text)){score+=r.w;hits.push(r);}
 });
 if(profile.trim()&&profile.trim().length<30){
  score+=10;hits.push({label:'プロフィール文が極端に短い',advice:'情報が少ないプロフィールは、量産アカウントの可能性があります。'});
 }
 var lines=chat.split('\n').filter(function(s){return s.trim();});
 if(lines.length>=6){
  var avg=lines.reduce(function(a,s){return a+s.length;},0)/lines.length;
  if(avg<12){score+=10;hits.push({label:'返信が短く定型文的',advice:'質問に答えず短い定型文が続く場合、コピペ運用の可能性があります。'});}
 }
 document.querySelectorAll('.ma-check:checked').forEach(function(c){
  score+=+c.dataset.w;hits.push({label:c.dataset.label,advice:c.dataset.advice});
 });
 if(score>100)score=100;
 var level=score>=60?'高':(score>=30?'中':'低');
 var msg=level==='高'?'危険サインが多く見られます。お金や個人情報の話が出たら即座に止め、アプリ内の通報機能の利用も検討してください。'
  :level==='中'?'気になるサインがあります。外部アプリへ移る前に、ビデオ通話やアプリ内での本人確認を済ませてください。'
  :'目立った危険サインは見つかりませんでした。ただし安全の保証ではありません。お金と個人情報の話には引き続き注意してください。';
 $('ma-result').innerHTML='<p class="score">危険度 '+level+'（'+score+'点）</p><p>'+esc(msg)+'</p>'
  +(hits.length?'<p><strong>該当したサイン</strong></p><ul>'
    +hits.map(function(h){return '<li>'+esc(h.label)+'：'+esc(h.advice)+'</li>';}).join('')+'</ul>'
    :'<p>該当したサインはありませんでした。</p>')
  +'<p class="note">この診断は文面とチェック項目からの目安です。相手がサクラ・業者かどうかを断定するものではありません。</p>';
}
document.addEventListener('DOMContentLoaded',function(){
 $('ma-run').addEventListener('click',diagnose);
});
"""
CHECKS = [
    (15, "写真がモデル・芸能人のように整いすぎている", "画像検索で同じ写真が他所にないか確認を。"),
    (10, "写真が1枚だけ、または顔がはっきり写っていない", "追加の写真やビデオ通話で確認を。"),
    (10, "写真ごとに人物の印象が違う", "別人の写真を使っている可能性があります。"),
    (20, "マッチ直後にLINEなど外部アプリへ移ろうとした", "運営の監視を逃れる典型パターンです。"),
    (15, "ビデオ通話・電話を理由をつけて避ける", "写真の人物と同一か疑ってください。"),
    (15, "居住地・職業の話が曖昧、または途中で変わる", "設定を作り込めていない可能性があります。"),
    (20, "投資・副業・お金の話が出た", "その時点でやり取りを止めるのが安全です。"),
    (10, "褒め言葉が多く、質問への答えが噛み合わない", "テンプレ運用の可能性があります。"),
]
BODY = """
<h1>マッチングアプリ危険サイン診断（無料）</h1>
<p>相手のプロフィール文とやり取りを貼り付け、写真・行動のチェックを入れると、
サクラ・業者・なりすましの可能性を示す危険サインを点数化します。
断定はせず、該当したサインと確認すべきことを表示します。</p>
<p class="ma"><span class="note">入力した内容はこの端末の中だけで処理し、送信・保存しません。
相手の個人情報（名前・連絡先）は貼り付けないでください。</span></p>
<div class="ma">
<label>プロフィール文（貼り付け）
<textarea id="ma-profile" placeholder="相手の自己紹介文を貼り付け"></textarea></label>
<label>やり取り（貼り付け、1行に1メッセージ程度）
<textarea id="ma-chat" placeholder="相手のメッセージを中心に貼り付け"></textarea></label>
<p><strong>写真・行動チェック（当てはまるもの）</strong></p>
""" + "\n".join(
    f'<label class="chk"><input type="checkbox" class="ma-check" data-w="{w}" '
    f'data-label="{label}" data-advice="{advice}">{label}</label>'
    for w, label, advice in CHECKS) + """
<p><button type="button" id="ma-run">診断する</button></p>
<div class="out" id="ma-result" aria-live="polite">
<p class="note">「診断する」を押すと、危険度（低・中・高）と該当サインを表示します。</p></div>

<h2>判定の考え方</h2>
<p>外部アプリへの誘導、お金・投資の話、個人情報の聞き出し、会う・通話を避ける文面、
急かす文面、短すぎるプロフィール、定型文的な返信、写真・行動チェックを重み付けして合計します。
60点以上を「高」、30点以上を「中」とします。点数は目安であり、相手の正体を断定するものではありません。</p>
<h2>安全のために</h2>
<p>お金の話（投資・副業・送金）が出たらやり取りを止める、認証コードや本人確認書類を送らない、
外部アプリへ移る前にビデオ通話で確認する、の3つが基本です。
不審な相手はアプリ内の通報・ブロック機能を使ってください。更新日: 2026年12月27日。</p>
</div>
<noscript><p>このツールにはJavaScriptが必要です。</p></noscript>
"""


def register(ctx):
    def build(site):
        body = BODY + f"<style>{CSS}</style><script>{JS}</script>"
        return {"index.html": ctx["page"](
            site, "マッチングアプリ危険サイン診断（無料）",
            "プロフィール文とやり取りから、サクラ・業者・なりすましの可能性を示す危険サインを診断。入力は送信・保存しません。",
            body, "", hub="fortune",
            full_title="マッチングアプリ危険サイン診断（サクラ・業者チェック） | くらしデータラボ")}
    sites = [{"slug": "matching-app-check",
              "name": "マッチングアプリ危険サイン診断",
              "build": build, "needs": None,
              "source": "自前作成の危険サイン判定ルール",
              "licence": "前提をページ内に表示",
              "note": "目安であり、相手の正体を断定するものではありません。"}]
    desc = {"matching-app-check": (
        "マッチングアプリ危険サイン診断",
        "プロフィール文とやり取りからサクラ・業者の危険サインを点数化")}
    return sites, desc
