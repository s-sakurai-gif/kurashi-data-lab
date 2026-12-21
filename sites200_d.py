"""No.076-100 tools for the 100-page expansion (sites200_d).

All processing runs in the browser (no external libraries / CDN).
T3/T4/T5 specs are reduced to browser-only equivalents and say so on-page:
reply-draft / survey-question-rewriter / mane-build-draft use templates and
rules instead of an LLM, line-friend-link-check takes pasted HTML instead of
fetching a URL, schedule-poll shares state via URL parameters instead of a
server. pdf-merge-split is a range planner (no PDF rewriting without a lib).
"""
from sites100_common import calc_site, esc

JS_HEAD = (
    "const $=id=>document.getElementById(id);"
    "const num=id=>parseFloat($(id).value)||0;"
    "const val=id=>$(id).value;"
    "const escH=s=>String(s).replace(/[&<>\"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;',\"'\":'&#39;'}[c]));"
    "const lines=id=>val(id).split(/\\r?\\n/).map(s=>s.trim()).filter(Boolean);"
    "const yen=n=>Math.round(n).toLocaleString()+'円';"
    "function dl(name,text,type){const a=document.createElement('a');"
    "a.href=URL.createObjectURL(new Blob([text],{type:type||'text/plain;charset=utf-8'}));"
    "a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000);}"
    "function cp(t){if(navigator.clipboard)navigator.clipboard.writeText(t);}"
    "const csvCell=s=>{s=String(s);if(/^[=+\\-@\\t\\r]/.test(s))s=\"'\"+s;"
    "return '\"'+s.replace(/\"/g,'\"\"')+'\"';};"
)


def inp(i, label, value, unit="", typ="number", step="any"):
    return (f'<p><label for="{i}">{esc(label)}</label> '
            f'<input id="{i}" type="{typ}" value="{esc(value)}" step="{step}"> {esc(unit)}</p>')


def ta(i, label, value, rows=6):
    return (f'<p><label for="{i}">{esc(label)}</label><br>'
            f'<textarea id="{i}" rows="{rows}" style="width:100%;max-width:640px">{esc(value)}</textarea></p>')


def sel(i, label, options, value=None):
    opts = "".join(
        f'<option value="{esc(v)}"{" selected" if str(v) == str(value) else ""}>{esc(t)}</option>'
        for v, t in options)
    return f'<p><label for="{i}">{esc(label)}</label> <select id="{i}">{opts}</select></p>'


def btn(fn, label="実行する"):
    return f'<p><button onclick="{fn}()">{esc(label)}</button></p>'


def register(ctx):
    sites, desc = [], {}

    def add(slug, name, blurb, source, note, build):
        sites.append({"slug": slug, "name": name, "build": build, "needs": None,
                      "source": source, "licence": "前提条件をページ内に表示", "note": note})
        desc[slug] = (name, blurb)

    # 76 step-delivery-timeline -------------------------------------------
    def build_step(site):
        form = (inp("start", "友だち追加の時刻", "10:00", typ="time")
                + ta("plan", "配信の予定（1行に1通。例: 直後 名前 / 1日後 12:00 名前 / 3日目 20:00 名前）",
                     "直後 ウェルカムメッセージ\n1日後 12:00 お礼とクーポン\n3日目 20:00 事例のご紹介\n7日後 9:00 限定案内", 6)
                + inp("nightS", "深夜とみなす開始", "22:00", typ="time")
                + inp("nightE", "深夜とみなす終了", "08:00", typ="time")
                + btn("calcStep", "時間軸で見る"))
        js = JS_HEAD + r"""
function calcStep(){const st=val('start');if(!st){$('r').textContent='友だち追加の時刻を入れてください';return;}
 const [sh,sm]=st.split(':').map(Number),base=sh*60+sm;
 const ns=val('nightS'),ne=val('nightE');
 const toMin=t=>{const[a,b]=t.split(':').map(Number);return a*60+b;};
 const items=[],errs=[];
 lines('plan').slice(0,50).forEach((ln,i)=>{
  const s=ln.replace(/[０-９：　]/g,c=>c==='　'?' ':String.fromCharCode(c.charCodeAt(0)-0xFEE0));
  const m=s.match(/^(直後|(\d+)分後|(\d+)時間後|(\d+)日後|(\d+)日目)(?:\s+(\d{1,2}:\d{2}))?\s+(.+)$/);
  if(!m){errs.push((i+1)+'行目を読み取れません: '+ln);return;}
  let off;const timed=m[6]!==undefined;
  if(m[1]==='直後'||m[2]||m[3]){if(timed){errs.push((i+1)+'行目: 直後・分後・時間後に時刻は付けられません');return;}
   off=m[2]?+m[2]:m[3]?+m[3]*60:0;}
  else{const days=m[4]?+m[4]:+m[5]-1;off=days*1440+((timed?toMin(m[6]):base)-base);}
  items.push({off,name:m[7].slice(0,40)});});
 if(!items.length){$('r').textContent=errs.join(' / ')||'配信予定を入れてください';return;}
 items.sort((a,b)=>a.off-b.off);
 const fmt=o=>{const d=Math.floor(o/1440),h=Math.floor(o%1440/60),mi=o%60;
  return (d?d+'日':'')+(h?h+'時間':'')+(mi||(!d&&!h)?mi+'分':'')+'後';};
 const clock=o=>{const t=((base+o)%1440+1440)%1440;
  return String(Math.floor(t/60)).padStart(2,'0')+':'+String(t%60).padStart(2,'0');};
 const isNight=o=>{if(!ns||!ne)return false;const t=((base+o)%1440+1440)%1440,a=toMin(ns),b=toMin(ne);
  return a<=b?(t>=a&&t<b):(t>=a||t<b);};
 const max=Math.max(...items.map(x=>x.off),60);
 let svg='<svg viewBox="0 0 640 '+(items.length*34+20)+'" style="width:100%;max-width:640px;background:#f7f7f7">';
 items.forEach((x,i)=>{const y=24+i*34,cx=10+600*x.off/max;
  svg+='<line x1="10" y1="'+y+'" x2="630" y2="'+y+'" stroke="#ccc"/>'
   +'<circle cx="'+cx+'" cy="'+y+'" r="6" fill="'+(isNight(x.off)?'#c0392b':'#2471a3')+'"/>'
   +'<text x="'+Math.min(cx+10,470)+'" y="'+(y+4)+'" font-size="12">'+escH(fmt(x.off)+' '+clock(x.off)+' '+x.name)+'</text>';});
 svg+='</svg>';
 const notes=[];let gaps=[];
 items.forEach((x,i)=>{if(i){const g=x.off-items[i-1].off;gaps.push(g);
   if(g===0)notes.push('同時刻の配信があります: '+x.name);
   else if(g<=60)notes.push('間隔が60分以内です: '+items[i-1].name+' → '+x.name+'（'+fmt(g).replace('後','')+'）');
   if(g>=7*1440)notes.push('間隔が7日以上空いています: '+items[i-1].name+' → '+x.name);}
  if(isNight(x.off))notes.push('深夜の時間帯に入っています: '+x.name+'（'+clock(x.off)+'）');});
 $('r').innerHTML='<p>配信'+items.length+'通 / 全体の期間 '+fmt(items[items.length-1].off)
  +(gaps.length?' / 最短の間隔 '+fmt(Math.min(...gaps)).replace('後','')+' / 最長の間隔 '+fmt(Math.max(...gaps)).replace('後',''):' / 間隔なし')
  +'</p>'+svg
  +(!ns||!ne?'<p>深夜の判定は行っていません。</p>':'')
  +(notes.length?'<p><strong>確認の目安</strong></p><ul><li>'+notes.map(escH).join('</li><li>')+'</li></ul>':'<p>気づきはありません。</p>')
  +(errs.length?'<p>'+errs.map(escH).join('<br>')+'</p>':'')
  +'<p><button onclick="cp(document.getElementById(\'r\').innerText)">要約をコピー</button></p>';}
"""
        return calc_site(ctx, site, "ステップ配信の流れを時間軸の図にする",
                         "ステップ配信の予定を貼ると時間軸の図と間隔・深夜の確認目安を表示",
                         "ステップ配信の予定を1行に1通ずつ貼り付けると、友だち追加からの時間軸の図になります。配信の間隔や深夜の配信の確認にどうぞ。LINE公式アカウントとは連携しません。",
                         form, "r",
                         "友だち追加10:00、予定が「直後 ウェルカム」「1日後 12:00 お礼」「3日目 20:00 事例」の場合、経過は0分・1日2時間後・2日10時間後となり、間隔は1日2時間と1日8時間です。",
                         ["「N日目」は友だち追加の当日を1日目とします（2日目＝翌日）。時刻を省くと友だち追加の時刻を使います。",
                          "間隔60分以内・7日以上・深夜・同時刻は確認の目安であり、良し悪しの評価ではありません。",
                          "最大50行まで処理します。文面の良し悪しや開封率の判定はしません。"], js)
    add("step-delivery-timeline", "ステップ配信の見える化", "配信予定を時間軸の図にして間隔・深夜を確認",
        "自前の解析・描画ロジック（書式をページ内に表示）", "LINEとは連携しません。", build_step)

    # 77 inquiry-classifier ------------------------------------------------
    def build_inquiry(site):
        form = (ta("txt", "問い合わせ（1行を1件として貼り付け）",
                   "解約したいのですが手続きを教えてください\n注文した商品がまだ届きません\nアプリがエラーで開けません\n料金はいくらですか\nありがとうございました、助かりました", 7)
                + sel("sep", "区切り", [("line", "1行を1件とする"), ("blank", "空行で区切る")], "line")
                + btn("calcInq", "分類する"))
        js = JS_HEAD + r"""
const RULES=[['解約・退会',['解約','退会','やめたい','停止したい']],
 ['配送・到着',['届かない','届きません','配送','発送','到着','遅延']],
 ['不具合・エラー',['エラー','開けない','開けません','動かない','不具合','ログインできない']],
 ['料金・支払い',['料金','いくら','支払','請求','返金','領収書']],
 ['予約・変更',['予約','変更したい','キャンセル','日程']],
 ['商品・在庫',['在庫','入荷','サイズ','色違い','交換']],
 ['使い方',['使い方','方法','教えて','やり方','設定']],
 ['クレーム',['不満','ひどい','怒','苦情','最悪']],
 ['お礼・感想',['ありがとう','助かり','良かった','満足']],
 ['資料・申込',['資料','申込','申し込み','見積']],
 ['その他',[]]];
function calcInq(){let items=val('sep')==='blank'
  ?val('txt').split(/\n\s*\n/).map(s=>s.trim()).filter(Boolean):lines('txt');
 if(!items.length){$('r').textContent='問い合わせを貼り付けてください';return;}
 items=items.slice(0,1000);
 const res=items.map((t,i)=>{let best='その他',bestScore=0,hits=[];
  RULES.forEach(([label,kws])=>{const h=kws.filter(k=>t.includes(k));
   if(h.length>bestScore){bestScore=h.length;best=label;hits=h;}});
  return {i:i+1,t,cat:best,hits};});
 const counts=RULES.map(([label])=>[label,res.filter(x=>x.cat===label).length])
  .sort((a,b)=>b[1]-a[1]);
 let html='<p>全'+res.length+'件（割合は小数1位で四捨五入のため合計が100.0%にならないことがあります）</p>'
  +'<div class="twrap"><table><tr><th>区分</th><th>件数</th><th>割合</th></tr>'
  +counts.map(([l,c])=>'<tr><td>'+escH(l)+'</td><td>'+c+'</td><td>'+(c/res.length*100).toFixed(1)+'%</td></tr>').join('')
  +'</table></div>';
 RULES.forEach(([label])=>{const xs=res.filter(x=>x.cat===label);if(!xs.length)return;
  html+='<details><summary>'+escH(label)+'（'+xs.length+'件）</summary><ul>'
   +xs.map(x=>'<li>'+escH(x.t)+(x.hits.length?'（反応した言葉: '+escH(x.hits.join('、'))+'）':'')+'</li>').join('')
   +'</ul></details>';});
 window._inq=res;
 html+='<p><button onclick="dl(\'inquiry.csv\',\'\ufeff番号,区分,反応した言葉,本文\r\n\'+window._inq.map(x=>[x.i,x.cat,x.hits.join(\'／\'),x.t].map(csvCell).join(\',\')).join(\'\r\n\'),\'text/csv\')">CSVをダウンロード</button></p>';
 $('r').innerHTML=html;}
"""
        return calc_site(ctx, site, "問い合わせを種類別に仕分けて集計",
                         "問い合わせを貼るとキーワード辞書で11区分に仕分け件数と割合を表示",
                         "LINEやメールに届いた問い合わせを貼ると、解約・配送・不具合など11区分に仕分けて件数と割合の表を出します。どの言葉に反応して分類したかも表示します。",
                         form, "r",
                         "使用例の5件では、解約・退会／配送・到着／不具合・エラー／料金・支払い／お礼・感想が各1件（各20.0%）になります。",
                         ["キーワード一致の簡易分類で、意味の理解はしません。結果は目安として人が確認してください。",
                          "最大1,000件まで処理します。「その他」の中身は辞書の手直し材料として一覧表示します。"], js)
    add("inquiry-classifier", "お問い合わせの分類", "問い合わせを11区分に仕分けて件数・割合を集計",
        "自前のキーワード辞書（区分をページ内に表示）", "簡易分類のため目安としてご利用ください。", build_inquiry)

    # 78 reply-draft (T4 reduced to templates) -----------------------------
    def build_reply(site):
        form = (ta("q", "問い合わせ文", "注文した商品がまだ届きません。いつ届きますか。", 4)
                + ta("points", "返信に入れたい要点（任意。例: 発送済み・明日到着予定）", "発送済み、明日到着予定", 2)
                + sel("tone", "トーン", [("teinei", "丁寧"), ("yawara", "やわらかい"),
                                         ("kanketsu", "簡潔"), ("formal", "フォーマル")], "teinei")
                + sel("chan", "送り先の種類", [("line", "LINE"), ("mail", "メール"), ("chat", "チャット")], "line")
                + inp("sign", "署名・名乗り（任意）", "", typ="text")
                + btn("calcReply", "返信の下書きを作る"))
        js = JS_HEAD + r"""
function calcReply(){let q=val('q').trim();if(!q){$('r').textContent='問い合わせ文を入れてください';return;}
 const mask=s=>s.replace(/[\w.+-]+@[\w-]+\.[\w.]+/g,'【メールアドレス】')
  .replace(/0\d{1,4}[- ]?\d{1,4}[- ]?\d{3,4}/g,'【電話番号】');
 q=mask(q);const pts=mask(val('points').trim());
 const cat=/解約|退会/.test(q)?'解約のご相談':/届|配送|発送/.test(q)?'配送について'
  :/エラー|不具合|開け/.test(q)?'不具合について':/料金|いくら|支払/.test(q)?'料金について'
  :/ありがとう/.test(q)?'お礼への返信':'お問い合わせ';
 const tone=val('tone'),chan=val('chan');
 const open={teinei:'お問い合わせありがとうございます。',yawara:'ご連絡ありがとうございます。',
  kanketsu:'ご連絡ありがとうございます。',formal:'平素よりお世話になっております。お問い合わせをいただき、誠にありがとうございます。'}[tone];
 const sorry=/届|エラー|不具合|遅/.test(q)
  ?{teinei:'ご不便をおかけし、申し訳ございません。',yawara:'ご心配をおかけしてすみません。',
    kanketsu:'ご不便をおかけし申し訳ございません。',formal:'ご不便をおかけいたしましたこと、深くお詫び申し上げます。'}[tone]:'';
 const body=pts?('確認したところ、'+pts.replace(/[。．]$/,'')+'です。')
  :'【要確認：事実関係（価格・日時・可否など）をここに入れてください】';
 const close={teinei:'ほかにご不明な点がございましたら、お気軽にご連絡ください。',
  yawara:'また何かあれば、いつでもご連絡くださいね。',
  kanketsu:'引き続きよろしくお願いいたします。',
  formal:'今後とも何卒よろしくお願い申し上げます。'}[tone];
 const sign=val('sign').trim();
 const join=chan==='mail'?'\n\n':'\n';
 const a=[open,sorry,cat+'の件、承知いたしました。',body,close,sign].filter(Boolean).join(join);
 const b=[open,sorry,body,close,sign].filter(Boolean).join(join);
 const ng=['させていただく形','になります','の方','全然大丈夫','了解しました']
  .filter(w=>(a+b).includes(w));
 $('r').innerHTML='<p>分類の目安: '+escH(cat)+'（個人情報らしき文字列は伏せて表示しています）</p>'
  +'<h3>返信案A</h3><pre>'+escH(a)+'</pre><p><button onclick="cp(this.parentNode.previousSibling.textContent)">案Aをコピー</button></p>'
  +'<h3>返信案B（短め）</h3><pre>'+escH(b)+'</pre><p><button onclick="cp(this.parentNode.previousSibling.textContent)">案Bをコピー</button></p>'
  +(pts?'':'<p>【要確認】の穴があります。要点を入れるか、事実を確認して埋めてください。</p>')
  +(ng.length?'<p>気になる表現: '+escH(ng.join('、'))+'</p>':'');}
"""
        return calc_site(ctx, site, "問い合わせ返信の下書きをトーン別に作成",
                         "問い合わせ文と要点からトーン別の返信下書き2案を作成",
                         "問い合わせ文と「返信に入れたい要点」を入れると、選んだトーンで統一した返信の下書きを2案作ります。事実は要点に書いたものだけを使い、未確定の箇所は【要確認】の穴として残します。",
                         form, "r",
                         "使用例では「配送について」と分類され、要点「発送済み、明日到着予定」を本文に入れた丁寧トーンの案A・案Bが出ます。要点を空にすると【要確認】の穴が残ります。",
                         ["このページはサーバーやAIを使わず、定型文の組み合わせで下書きを作る縮小版です。文章の言い換え生成はしません。",
                          "メールアドレス・電話番号らしき文字列は伏せて表示します。送信前に内容を人が確認してください。"], js)
    add("reply-draft", "返信文の下書き", "問い合わせと要点からトーン別の返信下書き2案を作成",
        "自前の定型文・分類ルール", "AI生成ではなく定型文の組み合わせです。", build_reply)

    # 79 chatbot-script-maker ----------------------------------------------
    def build_bot(site):
        form = (inp("botname", "ボット名（任意）", "サポートボット", typ="text")
                + ta("faq", "FAQ（Q: 質問 / A: 答え の形式、またはタブ区切り2列）",
                     "Q: 営業時間を教えてください\nA: 平日9時から18時までです。\nQ: 料金はいくらですか\nA: 月額1,980円です。\nQ: 解約方法を教えてください\nA: マイページから手続きできます。\nQ: 配送はどのくらいかかりますか\nA: 注文から2〜3日でお届けします。", 8)
                + btn("calcBot", "台本を作る"))
        js = JS_HEAD + r"""
function calcBot(){const raw=val('faq');let pairs=[];
 const blocks=raw.split(/\n(?=[QＱ][:：])/);
 blocks.forEach(b=>{const m=b.match(/^[QＱ][:：]\s*(.+)\n[AＡ][:：]\s*([\s\S]+)$/);
  if(m)pairs.push([m[1].trim(),m[2].trim()]);});
 if(!pairs.length)raw.split(/\n/).forEach(l=>{const c=l.split('\t');
  if(c.length>=2&&c[0].trim())pairs.push([c[0].trim(),c[1].trim()]);});
 if(!pairs.length){$('r').textContent='Q:/A: 形式かタブ区切り2列でFAQを入れてください';return;}
 pairs=pairs.slice(0,100);
 const CATS=[['料金・支払い',/料金|価格|いくら|支払|費用/],['営業・予約',/営業|時間|予約|休み|定休/],
  ['配送・注文',/配送|届|注文|発送/],['解約・変更',/解約|退会|変更|キャンセル/],
  ['使い方・不具合',/使い方|エラー|ログイン|設定/],['その他',/./]];
 const groups={};pairs.forEach(([q,a])=>{const c=CATS.find(([,re])=>re.test(q+a))[0];
  (groups[c]=groups[c]||[]).push([q,a]);});
 const warn=[];pairs.forEach(([q,a])=>{if(a.length>300)warn.push('答えが長い（'+a.length+'字）: '+q);
  if(!a)warn.push('答えが空です: '+q);});
 const seen={};pairs.forEach(([q])=>{if(seen[q])warn.push('質問が重複しています: '+q);seen[q]=1;});
 let tree=(val('botname')||'ボット')+'\n└ ご質問の種類を選んでください。\n';
 let mer='flowchart TD\n  root["ご質問の種類を選んでください"]\n';let n=0;
 Object.entries(groups).forEach(([c,qs])=>{tree+='  ├ '+c+'\n';const cid='c'+(++n);
  mer+='  root --> '+cid+'["'+c+'"]\n';
  qs.forEach(([q,a])=>{tree+='  │  ├ '+q+'\n  │  │   → '+a+'\n';const qid='q'+(++n);
   mer+='  '+cid+' --> '+qid+'["'+q.replace(/"/g,'')+'"]\n';});});
 tree+='  └ 担当者に相談する\n     → 担当者におつなぎします。お名前とご用件をお送りください。';
 const json=JSON.stringify({botName:val('botname'),groups:Object.fromEntries(
  Object.entries(groups).map(([c,qs])=>[c,qs.map(([q,a])=>({question:q,answer:a}))]))},null,2);
 $('r').innerHTML='<p>FAQ'+pairs.length+'件を'+Object.keys(groups).length+'カテゴリに分けました。</p>'
  +(warn.length?'<p>点検: '+warn.map(escH).join(' / ')+'</p>':'<p>点検: 気になる点はありません。</p>')
  +'<h3>台本（ツリー）</h3><pre>'+escH(tree)+'</pre>'
  +'<h3>Mermaid記法</h3><pre>'+escH(mer)+'</pre>'
  +'<p><button onclick="dl(\'chatbot.json\',window._botJson,\'application/json\')">JSONをダウンロード</button> '
  +'<button onclick="cp(window._botTree)">台本をコピー</button></p>';
 window._botJson=json;window._botTree=tree;}
"""
        return calc_site(ctx, site, "FAQからチャットボットの台本を作成",
                         "FAQを貼るとカテゴリ別の分岐台本・Mermaid・JSONに変換",
                         "よくある質問と答えを貼り付けると、カテゴリ別のメニューに分けた分岐つきの会話台本（ツリー表示・Mermaid記法・JSON）に変換します。実在のチャットボット製品への取り込みは行いません。",
                         form, "r",
                         "使用例の4件では、営業・予約／料金・支払い／解約・変更／配送・注文の4カテゴリに分かれ、「担当者に相談する」の分岐が末尾に付きます。",
                         ["カテゴリ分けはキーワード表による判定です。合わないものは「その他」に入るので、台本を見て直してください。",
                          "答えが300字を超えるもの・質問の重複は点検として表示します。最大100件まで処理します。"], js)
    add("chatbot-script-maker", "チャットボット台本作成", "FAQをカテゴリ別の分岐台本・JSONに変換",
        "自前のカテゴリ分け表・短縮ルール", "製品への直接取り込みは行いません。", build_bot)

    # 80 line-shindan-scenario ---------------------------------------------
    def build_shindan(site):
        form = (inp("dname", "診断名", "あなたに合うコース診断", typ="text")
                + ta("qs", "質問（1行1問。形式: 質問文|選択肢A>結果番号;選択肢B>結果番号）",
                     "休日はどう過ごす？|外で活動>1;家でゆっくり>2\n学びたいのは？|資格>1;趣味>2\nペースは？|短期集中>1;じっくり>2", 5)
                + ta("rs", "結果（1行1件。形式: 結果名|結果文）",
                     "アクティブタイプ|短期集中で進めるコースが合っています。\nマイペースタイプ|じっくり学べるコースが合っています。", 4)
                + btn("calcShindan", "シナリオを作る"))
        js = JS_HEAD + r"""
function calcShindan(){const results=lines('rs').map(l=>{const[a,b]=l.split('|');
  return {name:(a||'').trim(),text:(b||'').trim(),score:0};});
 const qs=lines('qs').map(l=>{const[q,rest]=l.split('|');
  const choices=(rest||'').split(';').map(c=>{const[label,to]=c.split('>');
   return {label:(label||'').trim(),to:parseInt(to)};}).filter(c=>c.label);
  return {q:q.trim(),choices};});
 if(results.length<2||!qs.length){$('r').textContent='質問と結果（2件以上）を入れてください';return;}
 const warn=[];qs.forEach((x,i)=>{if(x.choices.length<2)warn.push('質問'+(i+1)+'の選択肢が2つ未満です');
  x.choices.forEach(c=>{if(!(c.to>=1&&c.to<=results.length))warn.push('質問'+(i+1)+'「'+c.label+'」の加点先が範囲外です');
   else results[c.to-1].score++;});});
 results.forEach((r,i)=>{if(!r.score)warn.push('結果'+(i+1)+'「'+r.name+'」に加点する選択肢がありません（到達できません）');});
 let mer='flowchart TD\n';qs.forEach((x,i)=>{mer+='  q'+(i+1)+'["'+x.q.replace(/"/g,'')+'"]\n';
  if(i<qs.length-1)mer+='  q'+(i+1)+' --> q'+(i+2)+'\n';
  x.choices.forEach(c=>{if(c.to>=1&&c.to<=results.length)
   mer+='  q'+(i+1)+' -.->|'+c.label.replace(/\|/g,'')+'| r'+c.to+'["'+results[c.to-1].name.replace(/"/g,'')+'"]\n';});});
 const csv='ステップ,種別,表示文,選択肢,加点先\n'+qs.map((x,i)=>x.choices.map(c=>
  ['Q'+(i+1),'質問',x.q,c.label,'結果'+c.to].map(csvCell).join(',')).join('\n')).join('\n')
  +'\n'+results.map((r,i)=>['R'+(i+1),'結果',r.name+' '+r.text,'',''].map(csvCell).join(',')).join('\n');
 window._shCsv='\ufeff'+csv;
 $('r').innerHTML='<p>'+escH(val('dname'))+'：質問'+qs.length+'問・結果'+results.length+'件（加点方式）</p>'
  +(warn.length?'<p>点検: '+warn.map(escH).join(' / ')+'</p>':'<p>点検: 全ての結果に到達できます。</p>')
  +'<div class="twrap"><table><tr><th>質問</th><th>選択肢と加点先</th></tr>'
  +qs.map(x=>'<tr><td>'+escH(x.q)+'</td><td>'+x.choices.map(c=>escH(c.label)+' → 結果'+c.to).join(' / ')+'</td></tr>').join('')
  +'</table></div>'
  +'<h3>結果文面一覧</h3><ul>'+results.map((r,i)=>'<li>結果'+(i+1)+' '+escH(r.name)+'：'+escH(r.text)+'</li>').join('')+'</ul>'
  +'<h3>流れ図（Mermaid記法）</h3><pre>'+escH(mer)+'</pre>'
  +'<p><button onclick="dl(\'shindan.csv\',window._shCsv,\'text/csv\')">シナリオ表CSVをダウンロード</button></p>';}
"""
        return calc_site(ctx, site, "LINE診断のシナリオ表と流れ図を作成",
                         "質問・選択肢・結果から加点方式の診断シナリオと点検結果を作成",
                         "質問・選択肢・結果の文面を入れると、LINEで使える診断のシナリオ表・流れ図・結果文面の一覧を作り、「結果に行き着かない分岐」を点検します。LINEへの登録・送信は行いません。",
                         form, "r",
                         "使用例では質問3問・結果2件のシナリオ表が出て、両方の結果に加点する選択肢があるため点検は問題なしとなります。",
                         ["加点方式（選択肢ごとに結果へ1点、合計が最も多い結果を表示）に対応します。分岐方式は扱いません。",
                          "質問は3〜15問、選択肢は2〜6個、結果は2〜8件を目安にしてください。"], js)
    add("line-shindan-scenario", "診断コンテンツ作成", "診断のシナリオ表・流れ図・到達点検を作成",
        "自前のシナリオ生成・点検ルール", "LINEへの登録・送信は行いません。", build_shindan)

    # 81 line-friend-link-check (T3 reduced to pasted HTML) ----------------
    def build_friend(site):
        form = (ta("html", "ページのHTMLソース（貼り付け）",
                   '<header><a href="https://lin.ee/xxxx">LINEで友だち追加</a></header>\n<p>本文です</p>\n<footer><a href="https://line.me/R/ti/p/@example">公式LINE</a> <a href="https://line.me/R/msg/text/?hello">LINEで送る</a></footer>', 7)
                + btn("calcFriend", "友だち追加リンクを点検する"))
        js = JS_HEAD + r"""
function calcFriend(){const html=val('html');if(!html.trim()){$('r').textContent='HTMLソースを貼り付けてください';return;}
 const links=[];const re=/<a[^>]+href=["']([^"']+)["'][^>]*>([\s\S]*?)<\/a>/gi;let m;
 while((m=re.exec(html))){const href=m[1];
  if(!/lin\.ee|line\.me|page\.line\.me/i.test(href))continue;
  const kind=/msg\/|share|recommendOA/i.test(href)?'シェア・送信'
   :/ti\/p|lin\.ee|page\.line\.me/i.test(href)?'友だち追加':'その他LINE系';
  const pos=Math.round(m.index/html.length*100);
  const before=html.slice(Math.max(0,m.index-2000),m.index);
  const zone=/<footer[^>]*>(?:(?!<\/footer>)[\s\S])*$/.test(before)?'フッター'
   :/<header[^>]*>(?:(?!<\/header>)[\s\S])*$/.test(before)?'ヘッダー'
   :pos<25?'冒頭':pos<70?'中盤':'末尾';
  links.push({href,kind,pos,zone,text:m[2].replace(/<[^>]+>/g,'').trim().slice(0,40)});}
 const friend=links.filter(x=>x.kind==='友だち追加');
 const dests=[...new Set(friend.map(x=>x.href))];
 const notes=[];
 if(!friend.length)notes.push('友だち追加リンクが見つかりません。JavaScriptで後から表示されるリンクは数えられません。');
 if(dests.length>1)notes.push('友だち追加の宛先が'+dests.length+'種類あります。別のアカウントに向いていないか確認してください。');
 if(friend.length&&!friend.some(x=>x.pos<25||x.zone==='ヘッダー'))notes.push('冒頭・ヘッダーに友だち追加リンクがありません。');
 $('r').innerHTML='<p>友だち追加リンク '+friend.length+'件（宛先 '+dests.length+'種類）/ シェア・送信 '
  +links.filter(x=>x.kind==='シェア・送信').length+'件 / その他LINE系 '
  +links.filter(x=>x.kind==='その他LINE系').length+'件</p>'
  +'<div class="twrap"><table><tr><th>種類</th><th>置き場所</th><th>位置</th><th>宛先</th><th>リンクの文字</th></tr>'
  +links.map(x=>'<tr><td>'+x.kind+'</td><td>'+x.zone+'</td><td>'+x.pos+'%</td><td>'+escH(x.href)+'</td><td>'+escH(x.text)+'</td></tr>').join('')
  +'</table></div>'
  +(notes.length?'<p>点検メモ: '+notes.map(escH).join(' / ')+'</p>':'<p>点検メモ: 気になる点はありません。</p>');}
"""
        return calc_site(ctx, site, "LINE友だち追加リンクの数と置き場所を点検",
                         "HTMLを貼るとLINE友だち追加リンクの数・宛先・置き場所を一覧表示",
                         "ページのHTMLソースを貼り付けると、「LINEの友だち追加へ進むリンク」の数・宛先の種類・ページ内の置き場所を数えて一覧にします。URLを入れて取得する機能はありません（ブラウザの制限のため、HTMLの貼り付けで代用します）。",
                         form, "r",
                         "使用例では友だち追加リンク2件（宛先2種類）、シェア・送信1件となり、「宛先が2種類あります」という点検メモが出ます。",
                         ["JavaScriptの実行後に初めて出る表示（ポップアップ等）はHTMLに無いので数えられません。画像だけのQRコードの中身も読みません。",
                          "結果はHTMLに書かれているリンクの点検であり、友だち追加数の増減を示すものではありません。"], js)
    add("line-friend-link-check", "友だち追加導線の点検", "HTML内のLINE友だち追加リンクを数えて点検",
        "自前のHTML解析ルール", "URL取得はせずHTML貼り付け方式です。", build_friend)

    # 82 line-send-time -----------------------------------------------------
    def build_sendtime(site):
        form = (ta("data", "時間帯データ（1行: 時,開封数[,配信数]。曜日付きは 火,21,60 の形）",
                   "8,120,2000\n12,180,2000\n18,260,2000\n20,420,2000\n21,390,2000\n22,210,2000", 7)
                + sel("ahead", "おすすめを何分前にするか（配信数なしのとき）",
                      [("0", "0分"), ("30", "30分"), ("60", "60分")], "30")
                + btn("calcSend", "おすすめ時刻を出す"))
        js = JS_HEAD + r"""
function calcSend(){const rows={};let hasSent=false;
 lines('data').forEach(l=>{const c=l.split(/[,\t ]+/).filter(Boolean);
  let day='',rest=c;
  if(/^[月火水木金土日]/.test(c[0])){day=c[0][0]+'曜';rest=c.slice(1);}
  const h=parseInt(rest[0]);if(!(h>=0&&h<=23))return;
  const opens=parseFloat(rest[1])||0,sent=rest[2]!==undefined?parseFloat(rest[2])||0:null;
  if(sent!==null)hasSent=true;
  const k=day+h;rows[k]=rows[k]||{day,h,opens:0,sent:0,n:0};
  rows[k].opens+=opens;rows[k].sent+=sent||0;rows[k].n++;});
 const arr=Object.values(rows);
 if(arr.length<2){$('r').textContent='時間帯データを2行以上入れてください';return;}
 arr.forEach(x=>{x.score=hasSent&&x.sent>0?(x.opens+1)/(x.sent+50):x.opens;});
 const sorted=[...arr].sort((a,b)=>b.score-a.score);
 const top=sorted.slice(0,3),bottom=arr.length>=6?sorted.slice(-3).reverse():[];
 const best=top[0];let recH=best.h,recM=0;
 if(!hasSent){const ahead=+val('ahead');let t=best.h*60-ahead;if(t<0)t+=1440;
  recH=Math.floor(t/60);recM=t%60;}
 const label=x=>(x.day?x.day+' ':'')+x.h+'時台';
 const tbl=(xs,title)=>'<h3>'+title+'</h3><div class="twrap"><table><tr><th>時間帯</th><th>開封数</th>'
  +(hasSent?'<th>配信数</th><th>補正開封率</th>':'')+'</tr>'
  +xs.map(x=>'<tr><td>'+label(x)+'</td><td>'+x.opens+'</td>'
   +(hasSent?'<td>'+x.sent+'</td><td>'+(x.score*100).toFixed(1)+'%</td>':'')+'</tr>').join('')+'</table></div>';
 const totalOpens=arr.reduce((s,x)=>s+x.opens,0);
 $('r').innerHTML='<p>'+(hasSent?'配信した時間帯のデータとして計算しました。':'開封された時間帯のデータとして計算しました。')+'</p>'
  +'<p><strong>おすすめ配信時刻: '+(best.day?best.day+' ':'')+recH+':'+String(recM).padStart(2,'0')+'</strong>'
  +'（'+label(best)+'の数字が最も高かったため'+(hasSent?'':'、その'+val('ahead')+'分前')+'）</p>'
  +tbl(top,'上位3枠')+(bottom.length?tbl(bottom,'下位3枠'):'<p>比較できる枠が少ないため、下位の表は出しません。</p>')
  +(totalOpens<100?'<p>注意: 開封数の合計が'+totalOpens+'件と少なく、順位がぶれやすい状態です。</p>':'')
  +'<p>時刻は日本時間として扱います。将来の開封率を予測するものではありません。</p>';}
"""
        return calc_site(ctx, site, "開封データからおすすめ配信時刻を計算",
                         "時間帯別の開封数・配信数から上位枠とおすすめ配信時刻を表示",
                         "時間帯別の開封数（任意で配信数）を貼り付けると、開封されやすい時間帯の順位とおすすめの配信時刻を表示します。LINE管理画面からの自動取得はしません。",
                         form, "r",
                         "使用例（配信数あり）では20時台の補正開封率が最も高く、おすすめ配信時刻は20:00となります。配信数を省くと開封ピークの30分前（19:30）がおすすめになります。",
                         ["配信数がある場合は「配信した時間帯」、ない場合は「開封された時間帯」のデータとして計算し、後者はピークの少し前にずらします。",
                          "補正開封率は (開封数+1)/(配信数+50) で、配信数が少ない枠のぶれを抑える自前の補正です。"], js)
    add("line-send-time", "配信時間の最適化案", "開封データからおすすめ配信時刻を計算",
        "自前の集計・補正ロジック", "将来の開封率の予測ではありません。", build_sendtime)

    # 83 segment-ideas ------------------------------------------------------
    def build_segment(site):
        form = (ta("fields", "顧客情報の項目名（1行1項目。顧客データ本体は入れないでください）",
                   "最終購入日\n購入回数\n都道府県\n生年月日\n会員ランク\n来店回数\nLINE友だち追加日", 7)
                + sel("purpose", "目的", [("none", "特に決めていない"), ("new", "新規定着"),
                    ("buy", "購入・来店促進"), ("sleep", "休眠掘り起こし"),
                    ("repeat", "予約・リピート"), ("cancel", "解約防止")], "none")
                + inp("total", "顧客（友だち）の総数（任意）", 3000, "人")
                + btn("calcSeg", "切り口を出す"))
        js = JS_HEAD + r"""
const SEGRULES=[
 [/最終購入|最終来店|最終利用/,'休眠度','30日以内/31〜90日/91〜180日/181日以上','再購入率・開封率',['sleep','cancel']],
 [/購入回数|来店回数|利用回数|注文件数/,'利用頻度','1回/2〜3回/4回以上','客単価・継続率',['new','repeat','buy']],
 [/購入額|売上|客単価|累計金額/,'購入額','上位20%/中位/下位','売上・反応率',['buy','repeat']],
 [/都道府県|市区町村|地域|エリア/,'地域','都道府県別（人数の少ない県は地方でまとめる）','来店率・反応率',['buy']],
 [/生年月日|年齢|年代/,'年代','20代/30代/40代/50代以上','反応率・購入率',['buy','new']],
 [/性別/,'性別','区分ごと','反応率',['buy']],
 [/ランク|会員区分|プラン/,'会員ランク','ランクごと','継続率・解約率',['cancel','repeat']],
 [/追加日|登録日|入会日|初回/,'登録からの期間','7日以内/8〜30日/31日以上','定着率・2回目利用率',['new']],
 [/予約/,'予約状況','予約あり/なし/直近で来店','来店率・キャンセル率',['repeat']],
 [/商品|カテゴリ|コース|メニュー/,'購入カテゴリ','カテゴリごと','再購入率・関連商品の購入率',['buy','repeat']],
 [/クーポン|特典/,'クーポン利用','利用あり/なし','来店率・客単価',['buy']],
 [/開封|クリック|配信/,'反応履歴','直近で反応あり/なし','開封率・ブロック率',['sleep','cancel']]];
function calcSeg(){const fields=lines('fields').flatMap(l=>l.split(/[,\t]/)).map(s=>s.trim()).filter(Boolean).slice(0,100);
 if(!fields.length){$('r').textContent='項目名を入れてください';return;}
 const purpose=val('purpose'),cards=[],unused=[];
 fields.forEach(f=>{const r=SEGRULES.find(([re])=>re.test(f));
  if(r)cards.push({field:f,axis:r[1],split:r[2],metric:r[3],
   pri:(purpose!=='none'&&r[4].includes(purpose)?2:1)});else unused.push(f);});
 cards.sort((a,b)=>b.pri-a.pri);
 const total=num('total');
 $('r').innerHTML=(cards.length?'<div class="twrap"><table><tr><th>切り口</th><th>使う項目</th><th>区切り方</th><th>見比べる数字</th></tr>'
  +cards.slice(0,8).map(c=>'<tr><td>'+escH(c.axis)+(c.pri===2?'（目的に合致）':'')+'</td><td>'+escH(c.field)
   +'</td><td>'+escH(c.split)+'</td><td>'+escH(c.metric)+'</td></tr>').join('')+'</table></div>'
  :'<p>照合できる項目がありませんでした。</p>')
  +(cards.length>=2?'<p>組み合わせ案: '+escH(cards[0].axis)+' × '+escH(cards[1].axis)
   +(cards.length>=3?' / '+escH(cards[0].axis)+' × '+escH(cards[2].axis):'')+'</p>':'')
  +(total>0&&cards.length?'<p>人数の目安: 総数'+total.toLocaleString()+'人を3区分に分けると1区分あたり平均約'
   +Math.round(total/3).toLocaleString()+'人です。1区分が100人を下回る場合は区切りを粗くしてください。</p>':'')
  +(unused.length?'<p>使えなかった項目: '+unused.map(escH).join('、')+'</p>':'')
  +'<p>項目名だけを使い、顧客データ本体は扱いません。要配慮個人情報に当たる項目は切り口に使わないでください。</p>';}
"""
        return calc_site(ctx, site, "顧客情報の項目名からセグメントの切り口を提案",
                         "項目名を貼ると優先度つきのセグメント軸と区切り方・比較指標を提案",
                         "顧客台帳やLINE公式アカウントなどで持っている「項目名」を貼ると、配信や施策を分けて試す価値のある切り口を優先度つきで出します。顧客の中身（氏名・購入履歴など）は入力しないでください。",
                         form, "r",
                         "使用例では休眠度（最終購入日）・利用頻度（購入回数）・地域（都道府県）・年代（生年月日）などの切り口が出て、総数3,000人では1区分あたり平均約1,000人と表示されます。",
                         ["項目名とルール表の照合による提案です。実際の人数分布は手元のデータで確認してください。"], js)
    add("segment-ideas", "セグメント案出し", "項目名からセグメントの切り口を優先度つきで提案",
        "自前の項目名→切り口ルール表", "顧客データ本体は入力しないでください。", build_segment)

    # 84 coupon-max-discount -------------------------------------------------
    def build_coupon(site):
        form = (inp("price", "販売価格（税込）", 5500, "円")
                + inp("cost", "原価（税抜）", 2000, "円")
                + inp("varcost", "1件あたりの変動費（送料・梱包など、税抜）", 500, "円")
                + inp("fee", "売上に比例する費用率（決済手数料など）", 5, "％")
                + sel("tax", "消費税率", [("10", "10%"), ("8", "8%"), ("0", "0%（税なし）")], "10")
                + sel("goalType", "目標", [("zero", "赤字にならない最低ライン"),
                    ("amount", "利益額で指定（円）"), ("rate", "利益率で指定（税抜売上比％）")], "zero")
                + inp("goal", "目標の値（利益額は円、利益率は％）", 0)
                + btn("calcCoupon", "割引の上限を計算する"))
        js = JS_HEAD + r"""
function calcCoupon(){const P=num('price'),C=num('cost')+num('varcost'),fee=num('fee')/100,
 tax=num('tax')/100,gt=val('goalType'),gv=num('goal');
 if(P<=0){$('r').textContent='販売価格を入れてください';return;}
 // 割引額d（税込）後の税抜売上 S=(P-d)/(1+tax)、利益=S*(1-fee)-C
 // 目標利益 G: zero=0 / amount=gv / rate=S*gv/100
 let Smin;
 if(gt==='rate'){const k=1-fee-gv/100;if(k<=0){$('r').textContent='費用率と目標利益率の合計が高すぎます';return;}Smin=C/k;}
 else Smin=(C+(gt==='amount'?gv:0))/(1-fee);
 const payMin=Smin*(1+tax),dmax=Math.floor(P-payMin);
 if(dmax<0){$('r').textContent='割引なしでも目標利益に届きません（税抜売上は最低 '
  +yen(Smin)+' 必要で、現在の税抜売上は '+yen(P/(1+tax))+' です）。価格か原価を見直してください。';return;}
 const pay=P-dmax,S=pay/(1+tax),profit=S*(1-fee)-C;
 $('r').innerHTML='<p><strong>定額クーポンなら '+yen(dmax)+'引きまで</strong> / '
  +'<strong>定率クーポンなら '+Math.floor(dmax/P*100)+'%引きまで</strong></p>'
  +'<p>その割引後の支払額（税込）'+yen(pay)+' / 税抜売上 '+yen(S)
  +' / 利益 '+yen(profit)+'（利益率 '+(S>0?profit/S*100:0).toFixed(1)+'%）</p>'
  +'<p>内訳: 税抜売上=(販売価格−割引額)÷(1+税率)、利益=税抜売上×(1−費用率)−原価−変動費 として、'
  +'利益が目標を下回らない割引額の上限を解いています。</p>';}
"""
        return calc_site(ctx, site, "赤字にならないクーポン割引額の上限を計算",
                         "価格・原価・費用率から割引額と割引率の上限を計算",
                         "販売価格・原価・費用率から、1件売れたときの利益が目標を下回らない割引額の上限（円）と定率換算（%）を出します。販売数の予測や固定費の回収は計算しません。",
                         form, "r",
                         "価格5,500円（税込・税率10%）、原価2,000円、変動費500円、費用率5%で赤字にならない上限は、税抜売上が最低約2,632円必要なため割引は2,605円まで（定率なら47%まで）、割引後の支払額は2,895円です。",
                         ["費用率は税抜売上に比例するものとして計算します。ポイント還元なども含めて入れてください。",
                          "計算するのは1件あたりの利益だけです。クーポン利用で増える売上の見込みは含みません。"], js)
    add("coupon-max-discount", "クーポン設計メモ", "価格と原価から割引額・割引率の上限を計算",
        "自前の計算式（ページ内に表示）", "販売数の予測は含みません。", build_coupon)

    # 85 cancel-reason-ranking ----------------------------------------------
    def build_cancel(site):
        form = (ta("txt", "解約・退会・ブロックの理由（1行1件）",
                   "料金が高い\n使わなくなった\n引っ越しのため不要になった\n配信が多すぎる\n不具合が直らない\n料金が高い\n他社のほうが安い\nなんとなく", 8)
                + btn("calcCancel", "分類して順位付けする"))
        js = JS_HEAD + r"""
const CATS=[['価格・料金',/高い|料金|価格|安い|費用/,3],['使わなくなった',/使わな|不要|必要なくな|利用しな/,1],
 ['配信・連絡が多い',/配信|通知|メールが多|しつこい/,3],['品質・不具合',/不具合|エラー|品質|壊れ|遅い/,2],
 ['生活環境の変化',/引っ越し|転勤|結婚|卒業|退職/,1],['他社へ乗り換え',/他社|乗り換え|別のサービス/,2],
 ['使いにくさ',/使いにくい|分かりにくい|操作|複雑/,2],['サポート不満',/対応が悪|サポート|返信がない/,2],
 ['一時的な事情',/一時|今は|しばらく|お試し/,1],['その他',/./,1]];
function calcCancel(){const items=lines('txt').slice(0,5000);
 if(!items.length){$('r').textContent='理由を貼り付けてください';return;}
 const res=CATS.map(([label,re,ease])=>({label,ease,
  xs:items.filter(t=>re.test(t)&&CATS.findIndex(([,r])=>r.test(t))===CATS.findIndex(c=>c[0]===label))}));
 res.forEach(x=>x.score=x.xs.length*x.ease);
 const sorted=[...res].filter(x=>x.xs.length).sort((a,b)=>b.score-a.score);
 $('r').innerHTML='<p>全'+items.length+'件（優先スコア＝件数×改善のしやすさ。高=3・中=2・低=1）</p>'
  +'<div class="twrap"><table><tr><th>順位</th><th>分類</th><th>件数</th><th>割合</th><th>改善のしやすさ</th><th>優先スコア</th><th>例文</th></tr>'
  +sorted.map((x,i)=>'<tr><td>'+(i+1)+'</td><td>'+x.label+'</td><td>'+x.xs.length+'</td><td>'
   +(x.xs.length/items.length*100).toFixed(1)+'%</td><td>'+['','低','中','高'][x.ease]+'</td><td>'+x.score
   +'</td><td>'+x.xs.slice(0,3).map(escH).join(' / ')+'</td></tr>').join('')+'</table></div>'
  +'<p>分類はキーワード判定です。原因の断定や解約の予測はしません。「その他」の例文を見て、分類の手直し材料にしてください。</p>';}
"""
        return calc_site(ctx, site, "解約理由を分類し改善の優先順位を付ける",
                         "解約理由を10分類に振り分け件数×改善のしやすさで順位付け",
                         "解約・退会・ブロックの理由（自由記述）を貼り付けると、理由を10分類に振り分け、「件数の多さ×改善のしやすさ」で改善に着手しやすい順に並べます。",
                         form, "r",
                         "使用例の8件では価格・料金が3件（優先スコア9）で1位、配信・連絡が多いが1件（スコア3）で2位となります。",
                         ["1行1件、最大5,000件まで処理します。改善のしやすさは分類ごとの初期値です。",
                          "理由の要約・原因の断定・解約の予測はしません。"], js)
    add("cancel-reason-ranking", "解約理由の整理", "解約理由を10分類し改善の優先順位を付ける",
        "自前の分類辞書・優先スコア", "原因の断定はしません。", build_cancel)

    # 86 handover-sheet ------------------------------------------------------
    def build_handover(site):
        form = (inp("case", "案件名", "○○様 LINE運用", typ="text")
                + inp("from", "前任者", "", typ="text") + inp("to", "後任者", "", typ="text")
                + ta("hist", "案件の履歴（1行1件。日付を先頭に付けるとそのまま残ります）",
                     "2026-12-01 配信設計を決定した\n2026-12-10 見積書を送付済み、返答待ち\n注意: 先方は金曜が定休日\n2026-12-20 レポート提出が未完了、期限は12月25日\n連絡先は tanaka@example.co.jp", 7)
                + btn("calcHand", "引き継ぎ資料を作る"))
        js = JS_HEAD + r"""
function calcHand(){const items=lines('hist');if(!items.length){$('r').textContent='履歴を貼り付けてください';return;}
 const mask=s=>s.replace(/[\w.+-]+@[\w-]+\.[\w.]+/g,'【メール伏せ字】')
  .replace(/0\d{1,4}[- ]?\d{1,4}[- ]?\d{3,4}/g,'【電話伏せ字】');
 const g={'注意点':[],'未完了・期限':[],'決定事項':[],'その他の経緯':[]};
 items.map(mask).forEach(t=>{
  if(/注意|気をつけ|禁止|NG|定休/.test(t))g['注意点'].push(t);
  else if(/未完了|未対応|期限|待ち|予定|TODO|宿題/.test(t))g['未完了・期限'].push(t);
  else if(/決定|合意|承認|決まった/.test(t))g['決定事項'].push(t);
  else g['その他の経緯'].push(t);});
 const today=new Date().toISOString().slice(0,10);
 let sheet='引き継ぎ資料：'+val('case')+'\n引き継ぎ日: '+today
  +(val('from')?'\n前任者: '+val('from'):'')+(val('to')?'\n後任者: '+val('to'):'')+'\n';
 Object.entries(g).forEach(([k,xs])=>{sheet+='\n■ '+k+'\n'
  +(xs.length?xs.map(x=>'・'+x).join('\n'):'なし')+'\n';});
 window._hand=sheet;
 $('r').innerHTML='<pre style="white-space:pre-wrap">'+escH(sheet)+'</pre>'
  +'<p><button onclick="cp(window._hand)">テキストをコピー</button> '
  +'<button onclick="dl(\'handover.txt\',window._hand)">.txt保存</button> '
  +'<button onclick="window.print()">印刷／PDFで保存</button></p>'
  +'<p>履歴中のメールアドレス・電話番号らしき文字列は伏せています。意味を理解した要約や重要度の判断はしないので、内容は人が確認してください。</p>';}
"""
        return calc_site(ctx, site, "案件履歴から引き継ぎ資料を作成",
                         "履歴を貼ると注意点・未完了・決定事項に振り分けた引き継ぎ資料を作成",
                         "案件の履歴（チャットやメモをコピーしたテキスト）を貼ると、「注意点／未完了・期限／決定事項／その他の経緯」に振り分けた引き継ぎ資料ができます。印刷・コピー・テキスト保存が可能です。",
                         form, "r",
                         "使用例では「注意: 先方は金曜が定休日」が注意点、「レポート提出が未完了」が未完了・期限、「配信設計を決定した」が決定事項に入り、メールアドレスは伏せ字になります。",
                         ["振り分けはキーワード規則によるものです。完了報告と未完了の突き合わせはしません。"], js)
    add("handover-sheet", "引き継ぎ資料作成", "履歴を振り分けた引き継ぎ資料を作成し印刷・保存",
        "自前の振り分けルール", "要約ではなく振り分けです。", build_handover)

    # 87 gijiroku-seikei ------------------------------------------------------
    def build_gijiroku(site):
        form = (inp("mname", "会議名", "定例会議", typ="text")
                + inp("mdate", "開催日", "2026-12-22", typ="date")
                + inp("members", "参加者（読点区切り）", "田中、佐藤", typ="text")
                + ta("memo", "会議メモ（1行1件）",
                     "新商品の発売日は2月10日とすることを決定\n田中が見積書を12/25までに送る\n価格設定は未決、次回検討\n競合の動向を共有した", 6)
                + btn("calcGiji", "議事録に整形する"))
        js = JS_HEAD + r"""
function calcGiji(){const items=lines('memo');if(!items.length){$('r').textContent='会議メモを貼り付けてください';return;}
 const members=val('members').split(/[、,]/).map(s=>s.trim()).filter(Boolean);
 const g={'決定事項':[],'宿題（担当・期限）':[],'未決・論点':[],'共有・メモ':[]};
 items.forEach(t=>{
  if(/決定|とする|合意|承認/.test(t))g['決定事項'].push(t);
  else if(/未決|検討|論点|保留|どうするか/.test(t))g['未決・論点'].push(t);
  else if(/まで|期限|送る|作成|確認する|対応する|宿題/.test(t)){
   const who=members.find(m=>t.includes(m))||'未定';
   const due=(t.match(/(\d{1,2}\/\d{1,2}|\d{1,2}月\d{1,2}日|明日|来週[月火水木金土日]?曜?|次回まで|今日中)/)||[])[1]||'未定';
   g['宿題（担当・期限）'].push(t+'（担当: '+who+' / 期限: '+due+'）');}
  else g['共有・メモ'].push(t);});
 let out='【議事録】'+val('mname')+'\n日時: '+val('mdate')
  +(members.length?'\n参加者: '+members.join('、'):'')+'\n';
 Object.entries(g).forEach(([k,xs])=>{out+='\n■ '+k+'\n'
  +(xs.length?xs.map((x,i)=>(i+1)+'. '+x).join('\n'):'なし')+'\n';});
 window._giji=out;
 $('r').innerHTML='<pre style="white-space:pre-wrap">'+escH(out)+'</pre>'
  +'<p><button onclick="cp(window._giji)">議事録をコピー</button> '
  +'<button onclick="dl(\'gijiroku.txt\',window._giji)">TXT保存</button></p>'
  +'<p>仕分けはキーワード規則による目安です。契約・法的な記録としての議事録には使わないでください。</p>';}
"""
        return calc_site(ctx, site, "会議メモを議事録の形に整形",
                         "メモを決定事項・宿題・未決・共有に仕分けて議事録テキストを作成",
                         "話した内容のメモを貼ると、「決定事項」「宿題（担当・期限つき）」「未決・論点」「共有・メモ」の4つに仕分けし、そのまま貼れる議事録テキストにします。",
                         form, "r",
                         "使用例では発売日の行が決定事項、見積書の行が宿題（担当: 田中 / 期限: 12/25）、価格設定の行が未決・論点に入ります。",
                         ["担当者は参加者名が文中に含まれる場合に拾います。期限は日付らしい表現をそのまま残します。",
                          "録音・音声の文字起こしは行いません。"], js)
    add("gijiroku-seikei", "議事録整形", "会議メモを4区分に仕分けて議事録テキストを作成",
        "自前の仕分けルール", "法的な記録には使わないでください。", build_gijiroku)

    # 88 slide-summary ---------------------------------------------------------
    def build_slide(site):
        form = (inp("title", "資料名（任意）", "月次報告", typ="text")
                + ta("body", "本文（議事録・報告書など）",
                     "今月の売上は前月比で増加しました。新規顧客の獲得が進み、特にオンライン経由の申込が伸びています。一方で解約率は横ばいで、改善が課題です。来月は解約防止の施策として、利用状況に応じた案内を強化します。また、新商品の発売準備も進めており、発売日は2月10日の予定です。", 6)
                + sel("count", "箇条書きの数", [("3", "3"), ("4", "4"), ("5", "5")], "4")
                + btn("calcSlide", "スライド1枚にまとめる"))
        js = JS_HEAD + r"""
function calcSlide(){const text=val('body').trim();
 const sents=text.split(/(?<=[。！？])/).map(s=>s.trim()).filter(s=>s.length>=8);
 if(sents.length<2){$('r').textContent='本文をもう少し長く入れてください';return;}
 const freq={};sents.forEach(s=>{[...new Set(s.match(/[一-龠]{2,}|[ァ-ヶー]{3,}/g)||[])]
  .forEach(w=>freq[w]=(freq[w]||0)+1);});
 const scored=sents.map((s,i)=>{let score=0;
  (s.match(/[一-龠]{2,}|[ァ-ヶー]{3,}/g)||[]).forEach(w=>score+=freq[w]||0);
  if(/決定|課題|予定|増加|減少|重要|目標|結論/.test(s))score+=5;
  if(i===0)score+=3;if(s.length>90)score-=3;
  return {s,i,score};});
 const picked=[...scored].sort((a,b)=>b.score-a.score).slice(0,+val('count'))
  .sort((a,b)=>a.i-b.i);
 const title=val('title')||'要約';
 const bullets=picked.map(x=>x.s.length>60?x.s.slice(0,59)+'…':x.s);
 window._slide=title+'\n'+bullets.map(b=>'・'+b).join('\n');
 $('r').innerHTML='<div style="aspect-ratio:16/9;max-width:640px;border:1px solid #999;padding:16px;background:#fff;color:#111">'
  +'<h3 style="margin:0 0 12px">'+escH(title)+'</h3><ul>'
  +bullets.map(b=>'<li>'+escH(b)+'</li>').join('')+'</ul></div>'
  +'<p>選んだ文: '+picked.map(x=>(x.i+1)+'文目（'+x.score+'点）').join('、')+'</p>'
  +'<p><button onclick="cp(window._slide)">テキストをコピー</button> '
  +'<button onclick="window.print()">印刷／PDFで保存</button></p>'
  +'<p>文の言い換えはせず、重要そうな文を選んで並べる抜粋型です。PowerPoint形式・画像での書き出しは行いません。</p>';}
"""
        return calc_site(ctx, site, "長い文章からスライド1枚分の要約を作成",
                         "本文から重要そうな文を選び16:9スライド1枚のプレビューを作成",
                         "貼り付けた長い文章から重要そうな3〜5文を選び、16:9のスライド1枚（題＋箇条書き）にして表示します。テキストのコピーと印刷（PDF保存）ができます。",
                         form, "r",
                         "使用例の本文では、売上増加・解約率の課題・来月の施策・新商品の発売予定の文が選ばれて箇条書きになります（点数は本文により変わります）。",
                         ["語の出現回数と「決定・課題・予定」などの語で点数を付ける抜粋型です。まとめ直しはしません。",
                          "PDF・Word・画像からの読み取りは行いません。"], js)
    add("slide-summary", "スライド1枚要約", "本文から重要文を選びスライド1枚に表示",
        "自前の文スコアリング", "抜粋型で言い換えはしません。", build_slide)

    # 89 slide-layout-fixer ----------------------------------------------------
    def build_pptx(site):
        form = ('<p><label for="file">.pptxファイル（選んだだけではアップロードされません）</label> '
                '<input id="file" type="file" accept=".pptx"></p>'
                + sel("mode", "直し方", [("median", "文字サイズを最頻値にそろえる"),
                    ("report", "点検だけ（変更しない）")], "median")
                + btn("calcPptx", "点検・整形する"))
        js = JS_HEAD + r"""
async function unzip(buf){const dv=new DataView(buf),u8=new Uint8Array(buf);
 let eocd=-1;for(let i=buf.byteLength-22;i>=0;i--){if(dv.getUint32(i,true)===0x06054b50){eocd=i;break;}}
 if(eocd<0)throw new Error('zipとして読めません');
 const count=dv.getUint16(eocd+10,true);let off=dv.getUint32(eocd+16,true);const files=[];
 for(let n=0;n<count;n++){if(dv.getUint32(off,true)!==0x02014b50)break;
  const method=dv.getUint16(off+10,true),csize=dv.getUint32(off+20,true),
   nlen=dv.getUint16(off+28,true),elen=dv.getUint16(off+30,true),clen=dv.getUint16(off+32,true),
   lho=dv.getUint32(off+42,true);
  const name=new TextDecoder().decode(u8.slice(off+46,off+46+nlen));
  const lnlen=dv.getUint16(lho+26,true),lelen=dv.getUint16(lho+28,true);
  const data=u8.slice(lho+30+lnlen+lelen,lho+30+lnlen+lelen+csize);
  let raw;
  if(method===0)raw=data;
  else{const ds=new DecompressionStream('deflate-raw');
   raw=new Uint8Array(await new Response(new Blob([data]).stream().pipeThrough(ds)).arrayBuffer());}
  files.push({name,data:raw});off+=46+nlen+elen+clen;}
 return files;}
const CRC_TABLE=(()=>{const t=[];for(let n=0;n<256;n++){let c=n;
 for(let k=0;k<8;k++)c=c&1?0xEDB88320^(c>>>1):c>>>1;t[n]=c>>>0;}return t;})();
function crc32(u8){let c=0xFFFFFFFF;for(const b of u8)c=CRC_TABLE[(c^b)&0xFF]^(c>>>8);
 return (c^0xFFFFFFFF)>>>0;}
function zipStore(files){const enc=new TextEncoder();let offset=0;const parts=[],central=[];
 files.forEach(f=>{const name=enc.encode(f.name),crc=crc32(f.data);
  const lh=new DataView(new ArrayBuffer(30));
  lh.setUint32(0,0x04034b50,true);lh.setUint16(4,20,true);lh.setUint16(8,0x0800,true);
  lh.setUint32(14,crc,true);lh.setUint32(18,f.data.length,true);lh.setUint32(22,f.data.length,true);
  lh.setUint16(26,name.length,true);
  parts.push(new Uint8Array(lh.buffer),name,f.data);
  const ch=new DataView(new ArrayBuffer(46));
  ch.setUint32(0,0x02014b50,true);ch.setUint16(4,20,true);ch.setUint16(6,20,true);
  ch.setUint16(12,0x0800,true);ch.setUint32(16,crc,true);
  ch.setUint32(20,f.data.length,true);ch.setUint32(24,f.data.length,true);
  ch.setUint16(28,name.length,true);ch.setUint32(42,offset,true);
  central.push(new Uint8Array(ch.buffer),name);
  offset+=30+name.length+f.data.length;});
 const cdSize=central.reduce((s,p)=>s+p.length,0);
 const eo=new DataView(new ArrayBuffer(22));
 eo.setUint32(0,0x06054b50,true);eo.setUint16(8,files.length,true);
 eo.setUint16(10,files.length,true);eo.setUint32(12,cdSize,true);eo.setUint32(16,offset,true);
 return new Blob([...parts,...central,new Uint8Array(eo.buffer)],
  {type:'application/vnd.openxmlformats-officedocument.presentationml.presentation'});}
async function calcPptx(){const f=$('file').files[0];
 if(!f){$('r').textContent='.pptxファイルを選んでください';return;}
 if(f.size>30*1024*1024){$('r').textContent='30MBを超えるファイルは扱えません';return;}
 try{const files=await unzip(await f.arrayBuffer());
  const slides=files.filter(x=>/^ppt\/slides\/slide\d+\.xml$/.test(x.name));
  if(!slides.length)throw new Error('スライドが見つかりません');
  const sizes={};let total=0;
  slides.forEach(s=>{const xml=new TextDecoder().decode(s.data);
   (xml.match(/sz="(\d+)"/g)||[]).forEach(m=>{const v=m.match(/\d+/)[0];
    sizes[v]=(sizes[v]||0)+1;total++;});});
  const sorted=Object.entries(sizes).sort((a,b)=>b[1]-a[1]);
  const modeSize=sorted.length?sorted[0][0]:null;
  let html='<p>スライド'+slides.length+'枚 / 文字サイズの指定 '+total+'か所 / 種類 '
   +sorted.length+'種（'+sorted.map(([s,c])=>(s/100)+'pt×'+c).join('、')+'）</p>';
  if(val('mode')==='median'&&modeSize){
   let changed=0;
   files.forEach(x=>{if(/^ppt\/slides\/slide\d+\.xml$/.test(x.name)){
    const xml=new TextDecoder().decode(x.data).replace(/sz="(\d+)"/g,(m,v)=>{
     if(v!==modeSize)changed++;return 'sz="'+modeSize+'"';});
    x.data=new TextEncoder().encode(xml);}});
   const blob=zipStore(files);const url=URL.createObjectURL(blob);
   html+='<p>文字サイズを最頻値 '+(modeSize/100)+'pt にそろえ、'+changed+'か所を変更しました。'
    +'表紙など意図して大きくした文字もそろうため、保存前に確認してください。</p>'
    +'<p><a href="'+url+'" download="'+escH(f.name.replace(/\.pptx$/i,''))+'_fixed.pptx">整形後の.pptxをダウンロード</a></p>';
  }else html+='<p>点検のみ行いました。ファイルは変更していません。</p>';
  $('r').innerHTML=html;
 }catch(e){$('r').textContent='読み取れませんでした（'+e.message+'）。別の.pptxファイルでお試しください。';}}
"""
        return calc_site(ctx, site, "pptxの文字サイズのばらつきを点検・整形",
                         ".pptxを端末内で開き文字サイズのばらつきを点検し最頻値に整形",
                         "崩れたスライドの「文字サイズのばらつき」を、.pptxの中の数値を直接そろえて直します。ファイルは端末の中だけで処理し、送信しません。レイアウト全体の作り直しはしません。",
                         form, "r",
                         "使用例: 文字サイズ指定が「18pt×12、14pt×3、20pt×1」のファイルでは最頻値18ptにそろえ、4か所の変更として整形後のファイルをダウンロードできます。",
                         ["スライドXMLの文字サイズ（sz属性）だけを書き換えます。左端のずれ・余白の自動調整は行いません。",
                          "整形後は無圧縮ZIPとして書き出すため、ファイルサイズが大きくなる場合があります。元のファイルは上書きされません。"], js)
    add("slide-layout-fixer", "スライドのデザイン直し", "pptxの文字サイズのばらつきを点検・整形",
        "自前のZIP/XML処理（端末内）", "文字サイズのみ整形します。", build_pptx)

    # 90 pdf-merge-split (reduced: range planner) ------------------------------
    def build_pdf(site):
        form = ('<p><label for="file">PDFファイル（複数可。選んだだけではアップロードされません）</label> '
                '<input id="file" type="file" accept=".pdf" multiple></p>'
                + inp("range", "ページ指定（例: 1-3,5,8-）", "1-3,5", typ="text")
                + sel("mode", "モード", [("merge", "結合"), ("extract", "抽出"), ("split", "分割")], "merge")
                + btn("calcPdf", "ページ構成を確認する"))
        js = JS_HEAD + r"""
function parseRange(s,total){const out=[],errs=[];
 s.replace(/[０-９，－〜]/g,c=>c==='，'?',':(c==='－'||c==='〜')?'-'
  :String.fromCharCode(c.charCodeAt(0)-0xFEE0)).split(',').forEach(part=>{
  part=part.trim();if(!part)return;
  const m=part.match(/^(\d+)(?:-(\d*))?$/);
  if(!m){errs.push('読み取れません: '+part);return;}
  const a=+m[1],b=m[2]===undefined?a:(m[2]===''?total:+m[2]);
  if(a<1||b<a||b>total){errs.push('範囲外です: '+part+'（全'+total+'ページ）');return;}
  for(let i=a;i<=b;i++)out.push(i);});
 return {pages:out,errs};}
async function calcPdf(){const fs=[...$('file').files];
 if(!fs.length){$('r').textContent='PDFファイルを選んでください';return;}
 let html='',grand=0;
 for(const f of fs){if(f.size>30*1024*1024){html+='<p>'+escH(f.name)+': 30MBを超えるため扱えません</p>';continue;}
  const buf=new Uint8Array(await f.arrayBuffer());
  const text=new TextDecoder('latin1').decode(buf);
  const count=(text.match(/\/Type\s*\/Page[^s]/g)||[]).length
   ||parseInt((text.match(/\/Count\s+(\d+)/)||[])[1])||0;
  if(!count){html+='<p>'+escH(f.name)+': ページ数を読み取れませんでした（圧縮されたPDFの可能性があります）</p>';continue;}
  const {pages,errs}=parseRange(val('range'),count);grand+=pages.length;
  html+='<p>'+escH(f.name)+'（全'+count+'ページ）→ 使うページ: '
   +(pages.join(', ')||'なし')+'（'+pages.length+'ページ）</p>'
   +(errs.length?'<p>'+errs.map(escH).join(' / ')+'</p>':'');}
 const mode={merge:'結合',extract:'抽出',split:'分割'}[val('mode')];
 $('r').innerHTML=html+'<p>'+mode+'後の合計は'+grand+'ページになる計画です。</p>'
  +'<p>このページはページ範囲の計画・確認用です。PDFファイル自体の結合・分割・書き出しは行いません'
  +'（外部ライブラリを使わないため）。計画を確認したうえで、PDFソフト等で実行してください。</p>';}
"""
        return calc_site(ctx, site, "PDFのページ範囲を指定して構成を確認",
                         "PDFのページ数を読み取り範囲指定の解釈結果を事前に表示",
                         "PDFファイルを選ぶとページ数を読み取り、範囲指定（1-3,5,8- の形）が「元の何ページ目を使うか」を一覧で表示します。ファイルは送信されません。",
                         form, "r",
                         "使用例: 10ページのPDFに「1-3,5」と指定すると、使うページは1, 2, 3, 5の4ページと表示されます。「8-」は8ページ目から最後までです。",
                         ["PDF自体の結合・分割ファイルの書き出しは行いません（外部ライブラリを使わない縮小版です）。範囲の計画・確認に使ってください。",
                          "ページ数はPDF内部の記述から読み取るため、圧縮の強いPDFでは読み取れない場合があります。"], js)
    add("pdf-merge-split", "PDF結合・分割", "PDFのページ範囲指定を計画・確認",
        "自前の範囲指定パーサ", "PDFの書き出しは行わない縮小版です。", build_pdf)

    # 91 mitsumori-pdf ----------------------------------------------------------
    def build_mitsumori(site):
        form = (inp("to", "宛先（取引先名）", "株式会社サンプル", typ="text")
                + inp("from", "発行者 名称", "くらし工房", typ="text")
                + inp("date", "見積日", "2026-12-22", typ="date")
                + inp("valid", "有効期限", "2027-01-21", typ="date")
                + ta("items", "明細（1行: 品名,数量,単価,税率。税率は10/8/0）",
                     "Webサイト制作,1,300000,10\n保守サポート（月額）,1,20000,10\n書籍,2,1800,8", 5)
                + sel("rounding", "消費税の端数処理", [("floor", "切り捨て"),
                    ("round", "四捨五入"), ("ceil", "切り上げ")], "floor")
                + btn("calcMit", "見積書を作る"))
        js = JS_HEAD + r"""
function calcMit(){const rows=lines('items').map(l=>{const c=l.split(',');
  return {name:(c[0]||'').trim(),qty:parseFloat(c[1])||0,price:parseFloat(c[2])||0,
   rate:parseFloat(c[3])||0};}).filter(x=>x.name);
 if(!rows.length||!val('to').trim()){$('r').textContent='宛先と明細を入れてください';return;}
 const rnd={floor:Math.floor,round:Math.round,ceil:Math.ceil}[val('rounding')];
 const byRate={};let subtotal=0;
 rows.forEach(x=>{x.amount=Math.floor(x.qty*x.price);subtotal+=x.amount;
  byRate[x.rate]=(byRate[x.rate]||0)+x.amount;});
 let tax=0;const taxLines=Object.entries(byRate).filter(([r])=>+r>0).map(([r,amt])=>{
  const t=rnd(amt*+r/100);tax+=t;return r+'%対象 '+yen(amt)+' 消費税 '+yen(t);});
 const total=subtotal+tax;
 const sheet='<div style="border:1px solid #999;padding:20px;max-width:640px;background:#fff;color:#111">'
  +'<h3 style="text-align:center">御見積書</h3>'
  +'<p>'+escH(val('to'))+' 御中</p><p>見積日: '+escH(val('date'))+' / 有効期限: '+escH(val('valid'))
  +'<br>発行者: '+escH(val('from'))+'</p>'
  +'<p><strong>御見積金額（税込）'+yen(total)+'</strong></p>'
  +'<div class="twrap"><table><tr><th>品名</th><th>数量</th><th>単価</th><th>税率</th><th>金額（税抜）</th></tr>'
  +rows.map(x=>'<tr><td>'+escH(x.name)+'</td><td>'+x.qty+'</td><td>'+yen(x.price)+'</td><td>'
   +x.rate+'%</td><td>'+yen(x.amount)+'</td></tr>').join('')+'</table></div>'
  +'<p>小計（税抜）'+yen(subtotal)+'<br>'+taxLines.join('<br>')
  +'<br>消費税合計 '+yen(tax)+'<br><strong>合計（税込）'+yen(total)+'</strong></p></div>';
 $('r').innerHTML=sheet+'<p><button onclick="window.print()">印刷／PDFで保存</button></p>'
  +'<p>単価は税抜（外税）として計算し、消費税は税率ごとに端数処理します。書式の要件は取引先や税務の案内で確認してください。</p>';}
"""
        return calc_site(ctx, site, "税率別に消費税を計算した見積書を作成",
                         "明細から税率別の消費税を計算し印刷用見積書を作成",
                         "項目名・数量・単価・税率を入れると、消費税を税率ごとに計算した見積書を作ります。印刷ダイアログからPDFとして保存できます。入力内容は端末の外へ出ません。",
                         form, "r",
                         "使用例では税抜小計323,600円、消費税は10%対象320,000円分32,000円と8%対象3,600円分288円の合計32,288円、税込合計は355,888円です。",
                         ["単価は税抜として扱います。値引き行は単価をマイナスで入れてください。",
                          "見積書の書式についての要件は、取引先の指定や公的な案内で確認してください。"], js)
    add("mitsumori-pdf", "見積書作成", "明細から税率別消費税つき見積書を作成し印刷・PDF保存",
        "自前の税計算（端数処理を選択可）", "PDFは印刷ダイアログから保存します。", build_mitsumori)

    # 92 contract-key-points -----------------------------------------------------
    def build_contract(site):
        form = (ta("txt", "契約書の文章（貼り付け）",
                   "第3条（契約期間）本契約の期間は2026年4月1日から2027年3月31日までとする。期間満了の1か月前までに解約の申し出がない場合、本契約は自動的に更新される。\n第5条（利用料）利用料は月額50,000円とし、毎月末日までに支払うものとする。\n第8条（中途解約）契約者は30日前までに通知することで本契約を解約できる。ただし違約金として残期間の利用料の50%を支払う。", 7)
                + btn("calcContract", "要点を抜き出す"))
        js = JS_HEAD + r"""
function calcContract(){const text=val('txt').trim();
 if(!text){$('r').textContent='契約書の文章を貼り付けてください';return;}
 const sents=text.split(/(?<=[。\n])/).map(s=>s.trim()).filter(s=>s.length>=6);
 let article='条番号不明';const groups={'期限':[],'金額':[],'解約条件':[]};
 sents.forEach(s=>{const am=s.match(/第\d+条(?:（[^）]*）)?/);if(am)article=am[0];
  const dates=[...(s.match(/\d{4}年\d{1,2}月\d{1,2}日/g)||[]),
   ...(s.match(/\d+\s*(?:か月|ヶ月|日|年)前/g)||[])];
  const money=[...(s.match(/[\d,]+\s*円/g)||[]),...(s.match(/\d+(?:\.\d+)?\s*%/g)||[])];
  if(/期間|期限|満了|更新|までとする|開始日|終了日/.test(s))
   groups['期限'].push({article,s,vals:dates});
  if(/利用料|料金|金額|支払|円|%/.test(s)&&money.length)
   groups['金額'].push({article,s,vals:money});
  if(/解約|解除|違約金|自動.*更新|申し出|通知/.test(s))
   groups['解約条件'].push({article,s,vals:[...dates,...money]});});
 let html='<p>参考情報として原文から該当箇所を抜き出したものです。契約内容の評価や法的助言ではありません。判断が必要な場合は専門家にご相談ください。</p>';
 Object.entries(groups).forEach(([k,xs])=>{html+='<h3>'+k+'（'+xs.length+'件）</h3>'
  +(xs.length?'<ul>'+xs.map(x=>'<li>【'+escH(x.article)+'】'+escH(x.s)
   +(x.vals.length?'（読み取った値: '+escH([...new Set(x.vals)].join('、'))+'）':'')+'</li>').join('')+'</ul>'
   :'<p>該当箇所が見つかりませんでした。</p>');});
 $('r').innerHTML=html;}
"""
        return calc_site(ctx, site, "契約書から期限・金額・解約条件を抜き出す",
                         "契約書の文章から期限・金額・解約条件の文を条番号つきで一覧表示",
                         "契約書の文章を貼ると、「期限」「金額」「解約条件」に当たる文を条番号つきで原文のまま一覧にします。判断（有利か・問題ないか）は出しません。",
                         form, "r",
                         "使用例では第3条が期限（2026年4月1日・2027年3月31日・1か月前）、第5条が金額（50,000円）、第8条が解約条件（30日前・50%）として抜き出されます。",
                         ["参考情報であり、専門家の判断に代わるものではありません。法的助言は行いません。",
                          "画像だけのPDF・写真の読み取りは行いません。語彙表と正規表現による抽出のため、拾えない表現があります。"], js)
    add("contract-key-points", "契約書の要点抜き出し", "期限・金額・解約条件の文を条番号つきで抽出",
        "自前の語彙表・正規表現", "参考情報です。法的助言ではありません。", build_contract)

    # 93 task-priority -------------------------------------------------------------
    def build_task(site):
        form = (ta("tasks", "やること（1行1件）",
                   "クライアントへ見積書を送る（明日まで）\n資料の整理\n来月の企画を考える\n障害対応：顧客から問い合わせ\n部屋の掃除", 6)
                + btn("calcTask", "優先順位を付ける"))
        js = JS_HEAD + r"""
function calcTask(){const items=lines('tasks').map(t=>t.replace(/^[・\-*□☐\d.、\s]+/,'')).slice(0,100);
 if(!items.length){$('r').textContent='やることを入れてください';return;}
 const scored=items.map(t=>{let impact=3,urgent=3,effort=3;const why=[];
  if(/顧客|クライアント|売上|契約|障害|クレーム/.test(t)){impact=5;why.push('影響:顧客・売上');}
  else if(/企画|改善|提案/.test(t)){impact=4;why.push('影響:企画・改善');}
  else if(/整理|掃除|片付け/.test(t)){impact=2;why.push('影響:整理系');}
  if(/今日|至急|障害/.test(t)){urgent=5;why.push('緊急:今日・至急');}
  else if(/明日/.test(t)){urgent=4;why.push('緊急:明日');}
  else if(/来週|来月/.test(t)){urgent=2;why.push('緊急:来週以降');}
  if(/整理|掃除|送る|返信/.test(t)){effort=1;why.push('手間:軽い');}
  else if(/考える|企画|作成|開発/.test(t)){effort=4;why.push('手間:重い');}
  const score=impact*3+urgent*2+(6-effort);
  const cat=urgent>=4&&impact>=4?'今すぐやる':impact>=4?'計画してやる'
   :effort<=2?'手早く片付ける':'後回し';
  return {t,impact,urgent,effort,score,cat,why};}).sort((a,b)=>b.score-a.score);
 window._tasks=scored;
 $('r').innerHTML='<div class="twrap"><table><tr><th>順位</th><th>やること</th><th>影響</th><th>緊急</th><th>手間</th><th>点数</th><th>区分</th><th>根拠</th></tr>'
  +scored.map((x,i)=>'<tr><td>'+(i+1)+'</td><td>'+escH(x.t)+'</td><td>'+x.impact+'</td><td>'+x.urgent
   +'</td><td>'+x.effort+'</td><td>'+x.score+'</td><td>'+x.cat+'</td><td>'+escH(x.why.join('、'))+'</td></tr>').join('')
  +'</table></div>'
  +'<p><button onclick="cp(window._tasks.map((x,i)=>(i+1)+\'. 〔\'+x.cat+\'〕\'+x.t+\'（影響\'+x.impact+\'/緊急\'+x.urgent+\'/手間\'+x.effort+\'/\'+x.score+\'点）\').join(\'\\n\'))">順位つきテキストをコピー</button></p>'
  +'<p>点数＝影響×3＋緊急×2＋（6−手間）です。内容の意味を理解する判定ではないため、たたき台として最終判断はご自身で行ってください。</p>';}
"""
        return calc_site(ctx, site, "やることを影響・緊急・手間で優先順位付け",
                         "やることを貼ると影響・緊急・手間を推定し点数順に並べ替え",
                         "やることを1行1件で貼ると、「影響」「緊急」「手間」を各1〜5点で見積もり、点数の高い順に並べ替えます。上位の項目には区分（今すぐやる／計画してやる／手早く片付ける／後回し）を付けます。",
                         form, "r",
                         "使用例では見積書送付（影響5・緊急4・手間1で28点）と障害対応（影響5・緊急5・手間3で28点）が同点で上位となり、同点は入力順に並びます。",
                         ["期限表現（今日中・明日・来週など）と影響・手間を示す語のルール表で推定します。最大100件まで処理します。"], js)
    add("task-priority", "やることの優先順位付け", "影響・緊急・手間の点数でやることを並べ替え",
        "自前のルール表・点数式", "たたき台としてご利用ください。", build_task)

    # 94 schedule-poll (T5 reduced to URL parameters) -------------------------------
    def build_poll(site):
        form = (inp("title", "題名", "新年会の日程", typ="text")
                + ta("cands", "候補（1行1件。例: 2027-01-15 19:00-21:00）",
                     "2027-01-15 19:00-21:00\n2027-01-16 19:00-21:00\n2027-01-22 19:00-21:00", 4)
                + btn("makePoll", "共有リンクを作る")
                + ta("answers", "集計用：回答コード（1行1人分を貼り付け）", "", 3)
                + btn("tallyPoll", "回答を集計する"))
        js = JS_HEAD + r"""
const enc=o=>btoa(unescape(encodeURIComponent(JSON.stringify(o))));
const dec=s=>JSON.parse(decodeURIComponent(escape(atob(s))));
function makePoll(){const cands=lines('cands').slice(0,20);
 if(cands.length<2){$('r').textContent='候補を2件以上入れてください';return;}
 const url=location.href.split('#')[0]+'#poll='+enc({title:val('title'),cands});
 $('r').innerHTML='<p>このリンクを参加者に送ってください（候補はリンクの中に含まれ、サーバーには保存されません）。</p>'
  +'<p><input style="width:100%" readonly value="'+escH(url)+'"></p>'
  +'<p><button onclick="cp(\''+url.replace(/'/g,"\\'")+'\')">リンクをコピー</button></p>';}
function tallyPoll(){const codes=lines('answers');if(!codes.length){
  $('r').textContent='回答コードを貼り付けてください';return;}
 let people=[];try{people=codes.map(c=>dec(c.trim()));}
 catch(e){$('r').textContent='回答コードを読み取れませんでした';return;}
 const cands=people[0].cands;
 const rows=cands.map((c,i)=>{let o=0,t=0,x=0,score=0;
  people.forEach(p=>{const v=p.votes[i];if(v===2)o++;else if(v===1)t++;else x++;score+=v||0;});
  return {c,o,t,x,score,all:x===0&&t===0};}).sort((a,b)=>b.score-a.score);
 $('r').innerHTML='<p>回答'+people.length+'人（'+people.map(p=>escH(p.name)).join('、')+'）</p>'
  +'<div class="twrap"><table><tr><th>候補</th><th>○</th><th>△</th><th>×</th><th>点数</th><th></th></tr>'
  +rows.map(r=>'<tr><td>'+escH(r.c)+'</td><td>'+r.o+'</td><td>'+r.t+'</td><td>'+r.x+'</td><td>'+r.score
   +'</td><td>'+(r.all?'全員参加可':'')+'</td></tr>').join('')+'</table></div>';}
(function(){const m=location.hash.match(/#poll=([A-Za-z0-9+/=]+)/);if(!m)return;
 try{const data=dec(m[1]);
  document.addEventListener('DOMContentLoaded',()=>{
   const r=$('r');if(!r)return;
   r.innerHTML='<h3>'+escH(data.title)+' への回答</h3>'
    +'<p><label for="vname">名前（ニックネーム可）</label> <input id="vname" type="text"></p>'
    +data.cands.map((c,i)=>'<p>'+escH(c)+' <label><input type="radio" name="v'+i+'" value="2">○</label> '
     +'<label><input type="radio" name="v'+i+'" value="1">△</label> '
     +'<label><input type="radio" name="v'+i+'" value="0">×</label></p>').join('')
    +'<p><button id="vbtn">回答コードを作る</button></p><p id="vout"></p>';
   $('vbtn').onclick=()=>{const votes=data.cands.map((c,i)=>{
     const sel=document.querySelector('input[name=v'+i+']:checked');
     return sel?+sel.value:null;});
    if(votes.includes(null)||!$('vname').value.trim()){
     $('vout').textContent='名前と全候補への回答を入れてください';return;}
    const code=enc({name:$('vname').value.trim(),cands:data.cands,votes});
    $('vout').innerHTML='この回答コードを主催者に送ってください:<br>'
     +'<textarea rows="3" style="width:100%" readonly>'+escH(code)+'</textarea>';};
  });}catch(e){}})();
"""
        return calc_site(ctx, site, "候補日を共有リンクで投票・集計",
                         "候補日入りの共有リンクを作り回答コードを集計して全員参加可を表示",
                         "候補日を入れると共有リンクができ、参加者はリンク先で名前と○△×を入れて回答コードを作ります。主催者は回答コードを貼り付けて集計できます。サーバーには保存されず、情報はリンクとコードの中だけに含まれます。",
                         form, "r",
                         "使用例の3候補でリンクを作り、2人が「1/15に○○、1/16に○△、1/22に××」と答えたコードを集計すると、1/15が4点で全員参加可、1/16が3点、1/22が0点となります。",
                         ["登録・メール送信は行いません。リンクを知る人は誰でも回答できるため、知り合い同士での利用を想定しています。",
                          "候補は2〜20件までです。回答コードは主催者が集めて貼り付けてください。"], js)
    add("schedule-poll", "日程調整ページ", "共有リンクと回答コードで日程投票・集計",
        "自前のURLパラメータ方式", "サーバー保存は行いません。", build_poll)

    # 95 survey-question-rewriter (T4 reduced to templates) -------------------------
    def build_survey(site):
        form = (ta("want", "知りたいこと", "新商品の味と価格への満足度と、また買いたいと思うかどうかを知りたい", 3)
                + inp("who", "回答する人（任意）", "購入者", typ="text")
                + sel("count", "質問の数", [("3", "3問"), ("5", "5問"), ("8", "8問")], "5")
                + btn("calcSurvey", "質問の下書きを作る"))
        js = JS_HEAD + r"""
function calcSurvey(){const want=val('want').trim();
 if(want.length<10){$('r').textContent='知りたいことを10字以上で書いてください';return;}
 const who=val('who').trim()||'回答者';
 const topics=want.replace(/知りたい.*$/,'').split(/[と、・]/).map(s=>s.trim())
  .filter(s=>s.length>=2).slice(0,4);
 const qs=[];
 topics.forEach(t=>{qs.push({text:t+'について、どのくらい満足していますか。',
   type:'5段階',opts:['とても満足','やや満足','どちらともいえない','やや不満','とても不満'],
   purpose:t+'への評価が分かります'});});
 qs.push({text:'今後も利用したいと思いますか。',type:'1つ選ぶ',
  opts:['ぜひ利用したい','機会があれば利用したい','どちらともいえない','あまり利用したくない'],
  purpose:'継続意向が分かります'});
 qs.push({text:'改善してほしい点があれば、自由にお書きください。',type:'自由記述',
  opts:[],purpose:'具体的な改善点が分かります'});
 const picked=qs.slice(0,+val('count'));
 const warn=[];
 if(/素晴らしい|人気の|話題の/.test(want))warn.push('誘導になりやすい表現が含まれています。質問文では中立な言い方に直してください。');
 if(topics.length===0)warn.push('知りたいことを「味と価格」のように要素に分けて書くと、質問に分けやすくなります。');
 window._survey=picked.map((q,i)=>'Q'+(i+1)+'. '+q.text+'（'+q.type+'）'
  +(q.opts.length?'\n  '+q.opts.join(' / '):'')).join('\n');
 $('r').innerHTML='<p>'+escH(who)+'向けの質問下書き（'+picked.length+'問）</p><ol>'
  +picked.map(q=>'<li>'+escH(q.text)+'（'+q.type+'）'
   +(q.opts.length?'<br>選択肢: '+q.opts.map(escH).join(' / '):'')
   +'<br>分かること: '+escH(q.purpose)+'</li>').join('')+'</ol>'
  +(warn.length?'<p>点検: '+warn.map(escH).join(' / ')+'</p>':'')
  +'<p><button onclick="cp(window._survey)">質問をコピー</button></p>'
  +'<p>このページは定型文の組み合わせによる下書き作成です。アンケートの配信・回収・集計は行いません。'
  +'医療・採用・信用に関わる調査の設計には使わないでください。</p>';}
"""
        return calc_site(ctx, site, "知りたいことからアンケート質問の下書きを作成",
                         "知りたいことを要素に分け満足度・意向・自由記述の質問下書きを作成",
                         "「知りたいこと」を書くと、回答者が迷わず答えられる質問の下書き（質問文・回答形式・選択肢・その質問で何が分かるか）を作ります。配信・回収・集計は行いません。",
                         form, "r",
                         "使用例では「味」「価格」への満足度（5段階）、継続意向（1つ選ぶ）、改善点（自由記述）の質問下書きが出ます。",
                         ["サーバーやAIを使わず定型文で作る縮小版です。1つの質問で1つのことだけを聞く形に分けています。",
                          "結果の統計的な正しさは保証しません。"], js)
    add("survey-question-rewriter", "アンケート作成", "知りたいことから質問・選択肢の下書きを作成",
        "自前の質問テンプレート・点検ルール", "配信・集計は行いません。", build_survey)

    # 96 internal-glossary-maker ------------------------------------------------------
    def build_glossary(site):
        form = (ta("txt", "社内資料の文章（貼り付け）",
                   "BOTCHAN Engagement（以下、ENG）は離脱防止ポップアップの機能である。CSとはカスタマーサクセスの略で、顧客の成功支援を担当する。ENGの配信設定は管理画面から行う。KPIは重要業績評価指標のことである。", 6)
                + btn("calcGloss", "用語集の下書きを作る"))
        js = JS_HEAD + r"""
function calcGloss(){const text=val('txt');if(text.trim().length<20){
  $('r').textContent='資料の文章を貼り付けてください';return;}
 const found={};
 const add=(term,desc,kind)=>{term=term.trim();if(term.length<2||term.length>30)return;
  if(!found[term]||(!found[term].desc&&desc))found[term]={term,desc:desc||'',kind};};
 let m;const re1=/([A-Za-z][A-Za-z0-9 ]{1,30}|[一-龠ァ-ヶー]{2,15})とは([^。]{2,60})/g;
 while((m=re1.exec(text)))add(m[1],m[2].trim(),'定義文');
 const re2=/([^\s、。]{2,20})（以下、?([^）]{1,15})）/g;
 while((m=re2.exec(text)))add(m[2],m[1]+'の略称','括弧');
 const re3=/([A-Z]{2,8})は([^。]{2,50})/g;
 while((m=re3.exec(text)))add(m[1],m[2].trim(),'定義文');
 const counts={};(text.match(/[A-Z]{2,8}/g)||[]).forEach(w=>counts[w]=(counts[w]||0)+1);
 Object.entries(counts).filter(([,c])=>c>=2).forEach(([w])=>add(w,'','説明なし'));
 const rows=Object.values(found).map(x=>({...x,
  count:(text.split(x.term).length-1)}));
 if(!rows.length){$('r').textContent='用語の候補が見つかりませんでした。定義文（○○とは…）を含む文章でお試しください。';return;}
 window._gloss='\ufeff用語,説明,種別,回数\r\n'+rows.map(x=>
  [x.term,x.desc,x.kind,x.count].map(csvCell).join(',')).join('\r\n');
 $('r').innerHTML='<div class="twrap"><table><tr><th>用語</th><th>説明（資料中の記載）</th><th>種別</th><th>回数</th></tr>'
  +rows.map(x=>'<tr><td>'+escH(x.term)+'</td><td>'+(escH(x.desc)||'（説明が見つかりません。入力してください）')
   +'</td><td>'+x.kind+'</td><td>'+x.count+'</td></tr>').join('')+'</table></div>'
  +'<p><button onclick="dl(\'glossary.csv\',window._gloss,\'text/csv\')">CSVをダウンロード</button></p>'
  +'<p>資料に説明が無い語の意味は推測しません。意味の正誤は人が確認してください。</p>';}
"""
        return calc_site(ctx, site, "社内資料から用語集の下書きを作成",
                         "資料中の定義文・略称を拾い説明つき用語表の下書きを作成",
                         "社内の資料（議事録・マニュアルなど）から、社内独自の言葉・略語を拾い、資料に書かれている説明を添えた用語集の下書きを作ります。",
                         form, "r",
                         "使用例ではENG（BOTCHAN Engagementの略称）、CS（カスタマーサクセスの略…）、KPI（重要業績評価指標のことである）が用語表に出ます。",
                         ["「○○とは…」「（以下、○○）」などの定義の書き方を規則で拾います。説明が無い語は空欄にします。",
                          "スキャン画像の読み取り（OCR）は行いません。"], js)
    add("internal-glossary-maker", "社内用語集の自動作成", "資料中の定義・略称から用語集の下書きを作成",
        "自前の定義抽出ルール", "意味の推測はしません。", build_glossary)

    # 97 folder-seiri ------------------------------------------------------------------
    def build_folder(site):
        form = (ta("files", "ファイル名の一覧（1行1ファイル。パス付き可）",
                   "見積書_20261201.pdf\n請求書_20261205.xlsx\n会議メモ_定例.docx\n写真_会場.jpg\n見積書_20261201のコピー.pdf\n資料_最終版.pptx\n2026-11-20_議事録.docx\nlogo.png", 8)
                + btn("calcFolder", "整理案を作る"))
        js = JS_HEAD + r"""
function calcFolder(){const files=lines('files').slice(0,5000);
 if(!files.length){$('r').textContent='ファイル名の一覧を入れてください';return;}
 const byType=f=>{const ext=(f.split('.').pop()||'').toLowerCase();
  return {pdf:'PDF',doc:'文書',docx:'文書',txt:'文書',md:'文書',xls:'表計算',xlsx:'表計算',
   csv:'表計算',ppt:'スライド',pptx:'スライド',jpg:'画像',jpeg:'画像',png:'画像',gif:'画像',
   zip:'圧縮'}[ext]||'その他';};
 const byDate=f=>{const m=f.match(/(20\d{2})[-_]?(\d{2})/);
  return m?m[1]+'-'+m[2]:'日付なし';};
 const byTheme=f=>/見積|請求|契約/.test(f)?'取引・契約':/会議|議事録|メモ/.test(f)?'会議'
  :/写真|画像|logo/i.test(f)?'素材':/資料|スライド/.test(f)?'資料':'その他';
 const plan=(name,fn)=>{const g={};files.forEach(f=>{const k=fn(f);
   (g[k]=g[k]||[]).push(f);});
  return '<h3>'+name+'</h3><pre>'+escH(Object.entries(g).sort().map(([k,xs])=>
   k+'/（'+xs.length+'件）\n'+xs.map(x=>'  '+x).join('\n')).join('\n'))+'</pre>';};
 const notes=files.filter(f=>/コピー|最終|\(\d+\)|final/i.test(f));
 const dup=files.filter((f,i)=>files.indexOf(f)!==i);
 window._folder='\ufeff旧パス,新パス（種類別）,理由\r\n'+files.map(f=>
  [f,byType(f)+'/'+f.split(/[\\/]/).pop(),'拡張子による分類'].map(csvCell).join(',')).join('\r\n');
 $('r').innerHTML=plan('案1：種類別',byType)+plan('案2：年月別',byDate)+plan('案3：テーマ別',byTheme)
  +(notes.length?'<p>版違い候補: '+notes.map(escH).join('、')+'</p>':'')
  +(dup.length?'<p>同名ファイル: '+[...new Set(dup)].map(escH).join('、')+'</p>':'')
  +'<p><button onclick="dl(\'folder-plan.csv\',window._folder,\'text/csv\')">移動対応表CSV（種類別）をダウンロード</button></p>'
  +'<p>ファイルは動かさず、中身も読みません。名前の付け方の提案: YYYYMMDD_テーマ_内容_v01 の形が探しやすくなります。</p>';}
"""
        return calc_site(ctx, site, "ファイル名一覧からフォルダ整理案を3案作成",
                         "ファイル名から種類別・年月別・テーマ別の整理案と移動対応表を作成",
                         "ファイル名の一覧から、整理後のフォルダ構成を3案（種類別／年月別／テーマ別）で提案し、移動対応表のCSVを出します。ファイルは動かさず、中身も読みません。",
                         form, "r",
                         "使用例では種類別でPDF・表計算・文書・画像・スライドに分かれ、年月別では2026-12と2026-11と日付なしに分かれ、「コピー」「最終版」が版違い候補として表示されます。",
                         ["中身を読んだ分類や実際の移動・名前変更は行いません。同名・版違いは名前からの候補表示です。"], js)
    add("folder-seiri", "フォルダ整理案", "ファイル名から整理案3案と移動対応表を作成",
        "自前の分類ルール", "ファイルの移動は行いません。", build_folder)

    # 98 batch-rename ---------------------------------------------------------------------
    def build_rename(site):
        form = (ta("names", "ファイル名（1行1件）", "IMG_0001.jpg\nIMG_0002.jpg\n会議メモ.docx", 4)
                + inp("prefix", "先頭に付ける文字", "20261222_", typ="text")
                + inp("find", "置換する文字（任意）", "IMG_", typ="text")
                + inp("repl", "置換後の文字", "写真_", typ="text")
                + sel("seq", "連番", [("none", "付けない"), ("seq", "末尾に連番（01,02…）")], "seq")
                + btn("calcRename", "新しい名前をプレビューする"))
        js = JS_HEAD + r"""
function calcRename(){const names=lines('names').slice(0,1000);
 if(!names.length){$('r').textContent='ファイル名を入れてください';return;}
 const rows=names.map((old,i)=>{const dot=old.lastIndexOf('.');
  let base=dot>0?old.slice(0,dot):old,ext=dot>0?old.slice(dot):'';
  if(val('find'))base=base.split(val('find')).join(val('repl'));
  base=val('prefix')+base;
  if(val('seq')==='seq')base+='_'+String(i+1).padStart(2,'0');
  const next=base+ext;
  const bad=/[\\/:*?"<>|]/.test(next);
  return {old,next,status:bad?'禁止文字あり':next===old?'変更なし':'変更'};});
 const seen={};rows.forEach(r=>{if(seen[r.next])r.status='重複';seen[r.next]=1;});
 const changed=rows.filter(r=>r.status==='変更');
 window._renCsv='\ufeffold,new\r\n'+changed.map(r=>[r.old,r.next].map(csvCell).join(',')).join('\r\n');
 const q=s=>"'"+s.replace(/'/g,"'\\''")+"'";
 window._renSh='#!/bin/sh\n'+changed.map(r=>'mv -- '+q(r.old)+' '+q(r.next)).join('\n')+'\n';
 $('r').innerHTML='<div class="twrap"><table><tr><th>元の名前</th><th>新しい名前</th><th>状態</th></tr>'
  +rows.map(r=>'<tr><td>'+escH(r.old)+'</td><td>'+escH(r.next)+'</td><td>'+r.status+'</td></tr>').join('')
  +'</table></div>'
  +'<p><button onclick="dl(\'rename.csv\',window._renCsv,\'text/csv\')">変更一覧CSV</button> '
  +'<button onclick="dl(\'rename.sh\',window._renSh)">Mac/Linux用 rename.sh</button></p>'
  +'<p>端末上の元ファイルは直接書き換えません。スクリプトは内容を確認してから、対象フォルダで実行してください。'
  +'CSVの先頭の「\'」は表計算ソフトで式として開かれるのを防ぐ印です。</p>';}
"""
        return calc_site(ctx, site, "ファイル名を一括変更するルールをプレビュー",
                         "接頭辞・置換・連番のルールで新しい名前を一覧表示しCSVとスクリプトを出力",
                         "ルール（接頭辞・置換・連番）を組み合わせると、複数ファイルの新しい名前を一覧でプレビューし、変更一覧CSVと名前変更スクリプトを受け取れます。元ファイルは直接書き換えません。",
                         form, "r",
                         "使用例ではIMG_0001.jpgが「20261222_写真_0001_01.jpg」、会議メモ.docxが「20261222_会議メモ_03.docx」となります。",
                         ["重複する新しい名前と禁止文字（\\ / : * ? \" < > |）は状態欄に表示します。最大1,000件まで処理します。"], js)
    add("batch-rename", "ファイル名一括変更", "接頭辞・置換・連番で新しい名前を生成しCSV・スクリプト出力",
        "自前の命名ルール", "元ファイルは直接書き換えません。", build_rename)

    # 99 screen-recording-manual ------------------------------------------------------------
    def build_manual(site):
        form = ('<p><label for="file">録画ファイル（mp4/webm等。選んだだけではアップロードされません）</label> '
                '<input id="file" type="file" accept="video/*"></p>'
                + sel("sens", "場面の検出感度", [("high", "高（細かく拾う）"),
                    ("mid", "ふつう"), ("low", "低（大きな変化だけ）")], "mid")
                + btn("calcManual", "場面を切り出して手順書の下書きを作る"))
        js = JS_HEAD + r"""
async function calcManual(){const f=$('file').files[0];
 if(!f){$('r').textContent='録画ファイルを選んでください';return;}
 const url=URL.createObjectURL(f);const video=document.createElement('video');
 video.muted=true;video.src=url;
 try{await new Promise((res,rej)=>{video.onloadedmetadata=res;video.onerror=rej;});}
 catch(e){$('r').textContent='この動画をブラウザで再生できませんでした。mp4形式でお試しください。';return;}
 const dur=Math.min(video.duration||0,1200);
 if(!dur){$('r').textContent='動画の長さを読み取れませんでした';return;}
 const step=dur>600?5:2,threshold={high:4,mid:8,low:16}[val('sens')];
 const canvas=document.createElement('canvas');const W=320;
 canvas.width=W;canvas.height=Math.max(1,Math.round(W*video.videoHeight/video.videoWidth));
 const cx=canvas.getContext('2d',{willReadFrequently:true});
 let prev=null;const frames=[];
 for(let t=0;t<dur&&frames.length<60;t+=step){
  video.currentTime=t;
  await new Promise(res=>{video.onseeked=res;setTimeout(res,800);});
  cx.drawImage(video,0,0,canvas.width,canvas.height);
  const img=cx.getImageData(0,0,canvas.width,canvas.height).data;
  let diff=255;
  if(prev){let s=0,n=0;for(let i=0;i<img.length;i+=16){s+=Math.abs(img[i]-prev[i]);n++;}
   diff=s/n;}
  if(diff>threshold){frames.push({t,src:canvas.toDataURL('image/jpeg',0.8)});prev=img;}
 }
 URL.revokeObjectURL(url);
 if(!frames.length){$('r').textContent='場面の変化を検出できませんでした。感度を「高」にしてお試しください。';return;}
 window._frames=frames;
 $('r').innerHTML='<p>'+frames.length+'場面を切り出しました。各手順の見出し・説明を入れてください。</p>'
  +frames.map((fr,i)=>'<div style="margin:12px 0"><p><strong>手順'+(i+1)+'</strong>（'
   +Math.floor(fr.t/60)+':'+String(Math.floor(fr.t%60)).padStart(2,'0')+'）</p>'
   +'<img src="'+fr.src+'" style="max-width:100%;border:1px solid #999" alt="手順'+(i+1)+'の画面">'
   +'<p><label>見出し <input id="mh'+i+'" type="text" style="width:60%"></label></p>'
   +'<p><label>説明 <input id="md'+i+'" type="text" style="width:80%" '
   +'placeholder="例: ○○ボタンをクリックする"></label></p></div>').join('')
  +'<p><button onclick="dlManual()">HTML手順書をダウンロード</button> '
  +'<button onclick="window.print()">印刷／PDFで保存</button></p>'
  +'<p>画面の内容を理解した手順文の自動作成や、クリック位置の記録は行いません。'
  +'見せたくない情報が写っていないか、書き出し前に確認してください。</p>';}
function dlManual(){const html='<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">'
 +'<title>手順書</title></head><body><h1>手順書</h1>'
 +window._frames.map((fr,i)=>'<h2>手順'+(i+1)+' '+escH(document.getElementById('mh'+i).value)+'</h2>'
  +'<p><img src="'+fr.src+'" style="max-width:100%"></p>'
  +'<p>'+escH(document.getElementById('md'+i).value)+'</p>').join('')
 +'</body></html>';
 dl('manual.html',html,'text/html;charset=utf-8');}
"""
        return calc_site(ctx, site, "録画から場面を切り出して手順書の下書きを作成",
                         "録画ファイルから画面が変わった場面を拾い番号つき手順書の下書きを作成",
                         "録画ファイルを選ぶと、「場面が変わった瞬間の画面」を自動で拾い、番号つきの手順書（画像＋文章）の下書きにします。画像は端末から出ません。画面共有からの録画は行いません。",
                         form, "r",
                         "使用例: 画面遷移が3回ある録画では、開始画面と遷移後の画面を合わせて最大4場面ほどが切り出され、手順1〜4として見出し・説明の入力欄つきで並びます。",
                         ["2秒ごと（10分超の動画は5秒ごと）に画面の変化量を測り、感度のしきい値を超えた場面を拾います。手順は最大60件です。",
                          "音声の文字起こしは行いません。"], js)
    add("screen-recording-manual", "新人向けマニュアル作成", "録画から場面を切り出し手順書の下書きを作成",
        "自前の場面検出（端末内）", "手順文の自動作成は行いません。", build_manual)

    # 100 mane-build-draft (T4 reduced to rules) ----------------------------------------------
    def build_mane(site):
        form = (ta("txt", "参考物の文章（貼り付け。見出しは行頭に # を付けると拾います）",
                   "# 月額980円から始める英会話\n# こんな悩みはありませんか\n# 選ばれる3つの理由\n料金プラン\nよくある質問\n無料体験に申し込む", 7)
                + inp("want", "作りたいもの（一言・任意）", "自社サービスのLP", typ="text")
                + inp("biz", "自分の業種・商品（任意）", "オンライン英会話", typ="text")
                + btn("calcMane", "構成の下書きを作る"))
        js = JS_HEAD + r"""
function calcMane(){const text=val('txt').trim();
 if(text.length<20){$('r').textContent='参考物の文章を貼り付けてください';return;}
 const types=[['LP・ランディングページ',/申し込む|無料体験|今すぐ|料金プラン|キャンペーン/],
  ['ツールページ',/計算|変換|入力|結果|ツール/],
  ['資料・提案書',/提案|課題|解決策|導入事例|見積/],
  ['チラシ・バナー',/セール|割引|期間限定|来店/],
  ['メール・LINE文面',/いつもありがとう|配信停止|クーポン|友だち追加/]];
 const scored=types.map(([label,re])=>[label,(text.match(new RegExp(re.source,'g'))||[]).length])
  .sort((a,b)=>b[1]-a[1]);
 const kind=scored[0][1]>0?scored[0][0]:'判定できませんでした';
 const heads=lines('txt').filter(l=>l.startsWith('#')||l.length<=25)
  .map(l=>l.replace(/^#\s*/,'')).slice(0,10);
 const outline=heads.map((h,i)=>(i+1)+'. 〔構成要素〕'+h.replace(/[0-9０-９,，円%％]+/g,'○○')
  +'\n   自分の言葉で書く欄: 【'+(val('biz')||'自社の商品')+'に合わせて書き換える】').join('\n');
 const draft='種別の見立て: '+kind+'\n作りたいもの: '+(val('want')||'（未入力）')
  +'\n\n構成案（参考物の見出しの並びから）\n'+outline
  +'\n\n要確認\n・参考物の文章・画像・ロゴをそのまま使っていないか\n'
  +'・数字（価格・実績）は自社の事実に置き換えたか\n・申込先・問い合わせ先は自社のものか\n'
  +'\n最初の一歩: 構成要素1の見出しを、自分の言葉で1案書いてみる';
 window._mane=draft;
 $('r').innerHTML='<pre style="white-space:pre-wrap">'+escH(draft)+'</pre>'
  +'<p><button onclick="cp(window._mane)">全文をコピー</button> '
  +'<button onclick="dl(\'mane-draft.txt\',window._mane)">テキスト保存</button></p>'
  +'<p>このページはURLの取得やスクリーンショットの読み取り、AIによる生成は行わず、'
  +'貼り付けた文章の見出し構成から下書きを作る縮小版です。参考物の文章・画像をそのまま再利用しないでください'
  +'（構成の参考にとどめてください）。</p>';}
"""
        return calc_site(ctx, site, "参考物の構成から自作の下書きを作成",
                         "参考物の文章から種別の見立てと構成案・自分の言葉で埋める欄を作成",
                         "気に入った参考物の文章を貼ると、「同じ種類のものを自分で作るなら何を決め、どう組み立てるか」の下書き（種別の見立て、構成案、自分の言葉で埋める欄、要確認事項、最初の一歩）を1枚で出します。参考物の文章・画像をそのまま再利用させません。",
                         form, "r",
                         "使用例では「LP・ランディングページ」と見立てられ、見出し6件が構成案として並び、価格の数字は○○に置き換えられて自分の言葉で書く欄が付きます。",
                         ["URLの取得・スクリーンショットのOCR・AI生成は行わない縮小版です。文章の貼り付けのみに対応します。",
                          "文章・画像・ロゴの流用は著作権・商標の問題になりえます。構成の参考にとどめてください。"], js)
    add("mane-build-draft", "「まねして作る」総合窓口", "参考物の構成から自作の下書きと要確認事項を作成",
        "自前の種別判定・構成抽出ルール", "文章の貼り付けのみ対応の縮小版です。", build_mane)

    return sites, desc
