"""メール到達率診断ページ（2026-12-27追加）。

ドメインのSPF・DKIM・DMARC・MXレコードを、ブラウザからDNS over HTTPS
（Cloudflare / Google）で照会して診断する管理系ツール。
テスト送信は /mail-test-send.php（build.py生成）が担い、宛先は診断対象
ドメインのアドレスのみ・固定文面・レート制限付きで悪用を防ぐ。
"""
from sites100_common import esc

CSS = """
.md{max-width:760px;margin:0 auto}
.md label{display:block;font-weight:600;font-size:.92rem;margin:.7rem 0}
.md input{width:100%;min-height:46px;font:inherit;padding:.45rem .6rem;margin-top:.25rem;
border:1px solid var(--line,#ccc);border-radius:8px;background:#fff;color:inherit}
.md button{min-height:46px;font:inherit;font-weight:700;padding:.5rem 1.2rem;border-radius:999px;
border:0;background:#f3a847;color:#222;cursor:pointer}
.md .md-out{border:2px solid #f3a847;border-radius:12px;padding:1rem 1.1rem;background:#fff;margin:1rem 0}
.md .md-score{font-size:1.6rem;font-weight:800}
.md table{width:100%;border-collapse:collapse;margin:.8rem 0}
.md th,.md td{border:1px solid var(--line,#ccc);padding:.45rem .6rem;text-align:left;vertical-align:top}
.md code{word-break:break-all;font-size:.85rem}
.md .ok{color:#137333;font-weight:700}.md .warn{color:#b06000;font-weight:700}
.md .ng{color:#b3261e;font-weight:700}
.md .md-note{color:var(--sub,#555);font-size:.9rem;line-height:1.7}
.md textarea{width:100%;min-height:120px;font:inherit;padding:.5rem;border:1px solid var(--line,#ccc);border-radius:8px}
"""

JS = r"""
function $(id){return document.getElementById(id);}
function cleanDomain(s){
  s=(s||'').trim().toLowerCase();
  s=s.replace(/^https?:\/\//,'').replace(/\/.*$/,'').replace(/^www\./,'');
  if(s.indexOf('@')>=0)s=s.split('@').pop();
  return s.replace(/\.$/,'');
}
function doh(name,type){
  var q='name='+encodeURIComponent(name)+'&type='+type;
  return fetch('https://cloudflare-dns.com/dns-query?'+q,{headers:{'accept':'application/dns-json'}})
    .then(function(r){if(!r.ok)throw new Error('doh');return r.json();})
    .catch(function(){
      return fetch('https://dns.google/resolve?'+q).then(function(r){return r.json();});
    });
}
function txts(json){
  var out=[];
  (json.Answer||[]).forEach(function(a){
    if(a.type===16)out.push(a.data.replace(/^"|"$/g,'').replace(/" "/g,''));
  });
  return out;
}
function esc(s){return String(s).replace(/[&<>"']/g,function(c){
  return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
function row(name,mark,detail){
  return '<tr><th>'+name+'</th><td class="'+mark[0]+'">'+mark[1]+'</td><td>'+detail+'</td></tr>';
}
var lastReport='';
function diagnose(){
  var domain=cleanDomain($('md-domain').value);
  var selector=($('md-selector').value||'google').trim().toLowerCase();
  var out=$('md-out');
  if(!/^[a-z0-9.-]+\.[a-z]{2,}$/.test(domain)){
    out.innerHTML='<p class="ng">ドメインの形式を確認してください（例: example.co.jp）。</p>';return;
  }
  $('md-domain').value=domain;
  out.innerHTML='<p>DNSを照会しています…</p>';
  Promise.all([
    doh(domain,'TXT'), doh('_dmarc.'+domain,'TXT'),
    doh(selector+'._domainkey.'+domain,'TXT'), doh(domain,'MX')
  ]).then(function(res){
    var score=0, rows=[], fixes=[], lines=[];
    // SPF
    var spfs=txts(res[0]).filter(function(t){return /^v=spf1(\s|$)/i.test(t);});
    if(spfs.length===0){
      rows.push(row('SPF',['ng','未設定'],'SPFレコードが見つかりません。送信元を宣言できないため、迷惑メール判定されやすくなります。'));
      fixes.push('SPFレコードを追加する（例: v=spf1 include:（利用中の送信サービスの指定） ~all）');
      lines.push('SPF: 未設定');
    }else if(spfs.length>1){
      score+=10;
      rows.push(row('SPF',['ng','複数あり'],'SPFレコードが'+spfs.length+'件あります。複数あると認証エラー（permerror）になります。1件に統合してください。'));
      fixes.push('SPFレコードを1件に統合する');
      lines.push('SPF: 複数レコードあり（要統合）');
    }else{
      var spf=spfs[0], pts=30, notes=[];
      if(/(^|\s)\+all(\s|$)/.test(spf)){pts-=20;notes.push('+all は誰でも送信を許可する設定で危険です。-all か ~all に変えてください。');}
      else if(/(^|\s)\?all(\s|$)/.test(spf)){pts-=10;notes.push('?all（中立）は効果が弱い設定です。~all か -all を検討してください。');}
      else if(/(^|\s)~all(\s|$)/.test(spf)){notes.push('~all（ソフトフェイル）です。運用が安定したら -all への強化を検討できます。');}
      else if(/(^|\s)-all(\s|$)/.test(spf)){notes.push('-all（ハードフェイル）の強い設定です。送信元の漏れがないか確認してください。');}
      else{pts-=5;notes.push('all の指定がありません。末尾に ~all か -all を付けるのが一般的です。');}
      var lookups=(spf.match(/(^|\s)[+\-~?]?(include:|a[:\s]|mx[:\s]|ptr[:\s]|exists:|redirect=)/g)||[]).length;
      if(lookups>10){pts-=10;notes.push('DNS参照を伴う指定が約'+lookups+'件あり、上限10件を超えると認証エラーになります。');}
      if(/(^|\s)ptr[:\s]/.test(spf)){pts-=5;notes.push('ptr の使用は非推奨です。');}
      score+=Math.max(pts,0);
      rows.push(row('SPF',[pts>=25?'ok':'warn',pts>=25?'設定あり':'要確認'],
        '<code>'+esc(spf)+'</code><br>'+notes.map(esc).join('<br>')));
      lines.push('SPF: '+spf);
    }
    // DKIM
    var dkims=txts(res[2]).filter(function(t){return /v=DKIM1|k=rsa|p=/.test(t);});
    if(dkims.length===0){
      rows.push(row('DKIM',['ng','未確認'],'セレクタ「'+esc(selector)+'」のDKIMレコードが見つかりません。セレクタ名が違う可能性もあります（送信サービスの管理画面で確認してください）。'));
      fixes.push('DKIMを有効化し、セレクタ名を確認する（Google Workspaceは google、Microsoft 365は selector1/selector2 が多い）');
      lines.push('DKIM('+selector+'): 未確認');
    }else{
      var dkim=dkims[0], dpts=30, dnotes=[];
      var pm=dkim.match(/p=([A-Za-z0-9+/=]*)/);
      if(!pm||pm[1]===''){dpts=0;dnotes.push('公開鍵（p=）が空です。鍵が失効している状態です。');}
      else{
        var bits=Math.round(pm[1].length*6/8)*8;
        if(pm[1].length<200){dpts-=10;dnotes.push('鍵長が短い可能性があります（1024bit未満の目安）。2048bitへの更新を検討してください。');}
        else dnotes.push('公開鍵が公開されています（長さの目安: 約'+bits+'bit相当）。');
      }
      if(/t=y/.test(dkim)){dpts-=5;dnotes.push('テストモード（t=y）が付いています。本番運用では外してください。');}
      score+=Math.max(dpts,0);
      rows.push(row('DKIM',[dpts>=25?'ok':'warn',dpts>=25?'設定あり':'要確認'],
        'セレクタ: <code>'+esc(selector)+'._domainkey.'+esc(domain)+'</code><br>'+dnotes.map(esc).join('<br>')));
      lines.push('DKIM('+selector+'): 設定あり');
    }
    // DMARC
    var dmarcs=txts(res[1]).filter(function(t){return /^v=DMARC1/i.test(t);});
    if(dmarcs.length===0){
      rows.push(row('DMARC',['ng','未設定'],'DMARCレコードが見つかりません。なりすまし対策と、認証失敗時の扱いの指示ができません。'));
      fixes.push('DMARCレコードを追加する（まず v=DMARC1; p=none; rua=mailto:（レポート受信アドレス） から）');
      lines.push('DMARC: 未設定');
    }else{
      var dm=dmarcs[0], mpts=30, mnotes=[];
      var pol=(dm.match(/p=(none|quarantine|reject)/i)||[])[1];
      if(pol==='none'){mpts-=10;mnotes.push('p=none（監視のみ）です。レポートで問題がないことを確認したら quarantine → reject へ段階的に強化してください。');}
      else if(pol==='quarantine'){mpts-=3;mnotes.push('p=quarantine です。安定したら reject を検討できます。');}
      else if(pol==='reject'){mnotes.push('p=reject の最も強い設定です。送信元の漏れがあると正規メールも拒否されます。');}
      if(!/rua=/.test(dm)){mpts-=5;mnotes.push('集計レポートの受信先（rua）がありません。設定すると認証状況を把握できます。');}
      var pct=(dm.match(/pct=(\d+)/)||[])[1];
      if(pct&&Number(pct)<100){mpts-=3;mnotes.push('適用割合 pct='+pct+' です。100未満では一部にしか適用されません。');}
      score+=Math.max(mpts,0);
      rows.push(row('DMARC',[mpts>=25?'ok':'warn',mpts>=25?'設定あり':'要確認'],
        '<code>'+esc(dm)+'</code><br>'+mnotes.map(esc).join('<br>')));
      lines.push('DMARC: '+dm);
    }
    // MX
    var mxs=(res[3].Answer||[]).filter(function(a){return a.type===15;})
      .map(function(a){return a.data.replace(/\.$/,'');});
    if(mxs.length===0){
      rows.push(row('MX',['warn','未設定'],'MXレコードがありません。受信専用でないドメインなら問題ありませんが、返信を受け取る場合は必要です。'));
      lines.push('MX: 未設定');
    }else{
      score+=10;
      rows.push(row('MX',['ok','設定あり'],'<code>'+mxs.map(esc).join('<br>')+'</code>'));
      lines.push('MX: '+mxs.join(', '));
    }
    var grade=score>=90?'良好':score>=70?'概ね良好':score>=40?'改善の余地あり':'要対策';
    lastReport='メール到達率診断: '+domain+'（セレクタ: '+selector+'）\nスコア: '+score+'/100（'+grade+'）\n'
      +lines.join('\n')+(fixes.length?'\n改善候補:\n- '+fixes.join('\n- '):'');
    out.innerHTML='<p>診断スコア: <span class="md-score">'+score+' / 100</span>（'+grade+'）</p>'
      +'<div class="twrap"><table><tr><th>項目</th><th>状態</th><th>内容</th></tr>'+rows.join('')+'</table></div>'
      +(fixes.length?'<h3>改善候補</h3><ul><li>'+fixes.map(esc).join('</li><li>')+'</li></ul>':'')
      +'<p class="md-note">スコアはこのページ独自の目安です。実際の到達率は送信内容・リストの質・送信実績でも変わります。'
      +'DNSの変更は反映まで時間がかかる場合があります。</p>'
      +'<h3>診断結果のコピー</h3><textarea id="md-report" readonly>'+esc(lastReport)+'</textarea>';
    var rc=$('md-recipient');
    if(rc&&!rc.value)rc.placeholder='例: postmaster@'+domain;
    var hd=$('md-test-domain'); if(hd)hd.value=domain;
  }).catch(function(){
    out.innerHTML='<p class="ng">DNS照会に失敗しました。時間をおいて再度お試しください。</p>';
  });
}
document.addEventListener('DOMContentLoaded',function(){
  $('md-run').addEventListener('click',diagnose);
  var ts=$('md-ts'); if(ts)ts.value=Date.now();
});
"""

BODY = """
<h1>メール到達率診断（SPF・DKIM・DMARCチェック）</h1>
<p>ドメインを入れると、送信ドメイン認証（SPF・DKIM・DMARC）とMXレコードを
DNSから照会して、設定の有無と改善候補を表示します。メルマガや営業メールが
迷惑メールに入る、届かない、といったときの最初の確認に使えます。</p>
<div class="md">
<label>診断するドメイン
<input id="md-domain" type="text" placeholder="例: example.co.jp" autocomplete="off"></label>
<label>DKIMセレクタ（分からない場合は送信サービスの管理画面で確認）
<input id="md-selector" type="text" value="google" autocomplete="off"></label>
<button id="md-run" type="button">診断する</button>
<div class="md-out" id="md-out" aria-live="polite">
<p class="md-note">結果はここに表示されます。よくあるセレクタ: Google Workspace「google」、
Microsoft 365「selector1」「selector2」、レンタルサーバーは各社の管理画面で確認してください。</p>
</div>

<h2>テスト送信（受信確認）</h2>
<p>当サイトから、診断対象ドメインのアドレスへ固定文面のテストメールを1通送ります。
受信できるか、迷惑メールに入らないか、ヘッダーの Authentication-Results を確認する材料にしてください。
悪用防止のため、宛先は診断対象ドメインのアドレスのみ、送信は同一IPから1時間に3通までです。</p>
<form method="post" action="/mail-test-send.php">
<label>宛先メールアドレス（診断対象ドメインのもの）
<input id="md-recipient" name="recipient" type="email" required placeholder="例: postmaster@example.co.jp"></label>
<input type="hidden" name="domain" id="md-test-domain" value="">
<input type="hidden" name="ts" id="md-ts" value="">
<label style="display:none">ウェブサイト<input name="website" type="text" tabindex="-1" autocomplete="off"></label>
<button type="submit">テストメールを送る</button>
</form>
<p class="md-note">自分の送信システムの認証を確認する場合は、普段の送信元からGmailアドレス宛てに送り、
受信メールの「メッセージのソースを表示」で spf=pass / dkim=pass / dmarc=pass を確認するのが確実です。</p>

<h2>使い方</h2>
<p>ドメインとDKIMセレクタを入れて「診断する」を押してください。SPFは送信元サーバーの宣言、
DKIMは電子署名の公開鍵、DMARCは認証に失敗したメールの扱い指示とレポート受信先です。
3つがそろって初めて、受信側が「本物の送信者か」を判断できます。</p>

<h2>出典と前提</h2>
<p>DNS照会はブラウザからCloudflare / GoogleのDNS over HTTPSへ行います。入力したドメイン名は
照会のために両社のDNSへ送信されます。テスト送信の宛先アドレスは送信処理のためだけに使い、
保存しません（送信回数の制限用にIPアドレスのハッシュを一時的に保持します）。
スコアと改善候補は一般的な設定基準に基づく目安で、到達を保証するものではありません。
DNSレコードの変更は、利用中のDNS・送信サービスの管理画面で行ってください。更新日: 2026年12月27日。</p>
</div>
<noscript><p>診断にはJavaScriptが必要です。</p></noscript>
"""


def register(ctx):
    def build(site):
        body = BODY + f"<style>{CSS}</style><script>{JS}</script>"
        return {"index.html": ctx["page"](
            site, "メール到達率診断（SPF・DKIM・DMARCチェック）",
            "ドメインのSPF・DKIM・DMARC・MXレコードを照会し、メール到達率の診断スコアと改善候補を表示します。テスト送信で受信確認もできます。",
            body, "", hub="work-analytics",
            full_title="メール到達率診断（SPF・DKIM・DMARCチェック） | くらしデータラボ")}
    sites = [{"slug": "mail-deliverability-check",
              "name": "メール到達率診断（SPF・DKIM・DMARC）",
              "build": build, "needs": None,
              "source": "Cloudflare / Google DNS over HTTPSによるDNS照会",
              "licence": "照会先と前提をページ内に表示",
              "note": "スコアは目安です。DNS変更は利用中のDNS・送信サービスの管理画面で行ってください。"}]
    desc = {"mail-deliverability-check": (
        "メール到達率診断（SPF・DKIM・DMARC）",
        "ドメインのSPF・DKIM・DMARC・MXを照会して到達率の診断スコアと改善候補を表示します")}
    return sites, desc
