"""統計・データ分析ページ30本（2026-12-27追加）。

統計の公式は一般知識として使い、文章・構成は自作。
USP「比べて、決められる」に寄せ、結果＋解釈（有意か、必要数はいくつか）
まで表示する。計算はブラウザ内JSのみ。
"""
from sites100_common import esc

CSS = """
.st{max-width:760px;margin:0 auto}
.st .st-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:.7rem;margin:1rem 0}
.st label{display:block;font-weight:600;font-size:.92rem}
.st input,.st select,.st textarea{width:100%;min-height:46px;font:inherit;padding:.45rem .6rem;margin-top:.25rem;
border:1px solid var(--line,#ccc);border-radius:8px;background:#fff;color:inherit}
.st textarea{min-height:84px}
.st .st-out{border:2px solid #f3a847;border-radius:12px;padding:1rem 1.1rem;background:#fff;margin:1rem 0}
.st .st-out p{margin:.35rem 0;line-height:1.7}
.st .st-big{font-size:1.35rem;font-weight:800}
.st table{width:100%;border-collapse:collapse;margin:.8rem 0}
.st th,.st td{border:1px solid var(--line,#ccc);padding:.45rem .6rem;text-align:right}
.st th:first-child,.st td:first-child{text-align:left}
.st .st-note{color:var(--sub,#555);font-size:.9rem;line-height:1.7}
"""

# 共通JS: 取得・整形・分布関数（正規/t/カイ2乗/F/ベータ/ガンマ）
JS_HEAD = r"""
function v(id){var e=document.getElementById(id);var n=parseFloat(e.value);return isNaN(n)?0:n;}
function set(id,html){document.getElementById(id).innerHTML=html;}
function f(n,d){if(!isFinite(n))return '—';d=(d===undefined?3:d);
 return n.toLocaleString('ja-JP',{minimumFractionDigits:d,maximumFractionDigits:d});}
function pct(n,d){return f(n*100,d===undefined?2:d)+'%';}
function nums(id){var s=document.getElementById(id).value;
 return s.split(/[\s,、]+/).map(parseFloat).filter(function(x){return isFinite(x);});}
function pairs(id){var s=document.getElementById(id).value.trim().split(/\n+/),out=[];
 s.forEach(function(line){var p=line.split(/[\s,、\t]+/).map(parseFloat).filter(isFinite);
  if(p.length>=2)out.push([p[0],p[1]]);});return out;}
function mean(a){return a.reduce(function(s,x){return s+x;},0)/a.length;}
function median(a){var b=a.slice().sort(function(x,y){return x-y;}),n=b.length;
 return n%2?b[(n-1)/2]:(b[n/2-1]+b[n/2])/2;}
function sd(a,sample){var m=mean(a),ss=a.reduce(function(s,x){return s+(x-m)*(x-m);},0);
 return Math.sqrt(ss/(sample?a.length-1:a.length));}
function erf(x){var t=1/(1+0.3275911*Math.abs(x));
 var y=1-((((1.061405429*t-1.453152027)*t+1.421413741)*t-0.284496736)*t+0.254829592)*t*Math.exp(-x*x);
 return x<0?-y:y;}
function normCdf(z){return 0.5*(1+erf(z/Math.SQRT2));}
function normInv(p){if(p<=0)return -Infinity;if(p>=1)return Infinity;
 var a=[-3.969683028665376e+01,2.209460984245205e+02,-2.759285984469534e+02,1.383577518672690e+02,-3.066479806614716e+01,2.506628277459239e+00],
 b=[-5.447609879822406e+01,1.615858368580409e+02,-1.556989798598866e+02,6.680131188771972e+01,-1.328068155288572e+01],
 c=[-7.784894002430293e-03,-3.223964580411365e-01,-2.400758277161838e+00,-2.549732539343734e+00,4.374664141464968e+00,2.938163982698783e+00],
 d=[7.784695709041462e-03,3.224671290700398e-01,2.445134137142996e+00,3.754408661907416e+00],
 pl=0.02425,q,r;
 if(p<pl){q=Math.sqrt(-2*Math.log(p));
  return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1);}
 if(p<=1-pl){q=p-0.5;r=q*q;
  return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q/(((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1);}
 q=Math.sqrt(-2*Math.log(1-p));
 return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1);}
function lgamma(x){var c=[0.99999999999980993,676.5203681218851,-1259.1392167224028,771.32342877765313,-176.61502916214059,12.507343278686905,-0.13857109526572012,9.9843695780195716e-6,1.5056327351493116e-7];
 if(x<0.5)return Math.log(Math.PI/Math.sin(Math.PI*x))-lgamma(1-x);
 x-=1;var a=c[0],t=x+7.5;
 for(var i=1;i<9;i++)a+=c[i]/(x+i);
 return 0.5*Math.log(2*Math.PI)+(x+0.5)*Math.log(t)-t+Math.log(a);}
function betacf(a,b,x){var MAX=200,EPS=3e-12,FPMIN=1e-300,qab=a+b,qap=a+1,qam=a-1,c=1,d=1-qab*x/qap;
 if(Math.abs(d)<FPMIN)d=FPMIN;d=1/d;var h=d;
 for(var m=1;m<=MAX;m++){var m2=2*m,aa=m*(b-m)*x/((qam+m2)*(a+m2));
  d=1+aa*d;if(Math.abs(d)<FPMIN)d=FPMIN;c=1+aa/c;if(Math.abs(c)<FPMIN)c=FPMIN;d=1/d;h*=d*c;
  aa=-(a+m)*(qab+m)*x/((a+m2)*(qap+m2));
  d=1+aa*d;if(Math.abs(d)<FPMIN)d=FPMIN;c=1+aa/c;if(Math.abs(c)<FPMIN)c=FPMIN;d=1/d;
  var del=d*c;h*=del;if(Math.abs(del-1)<EPS)break;}
 return h;}
function betainc(a,b,x){if(x<=0)return 0;if(x>=1)return 1;
 var bt=Math.exp(lgamma(a+b)-lgamma(a)-lgamma(b)+a*Math.log(x)+b*Math.log(1-x));
 if(x<(a+1)/(a+b+2))return bt*betacf(a,b,x)/a;
 return 1-bt*betacf(b,a,1-x)/b;}
function tPtwo(t,df){var x=df/(df+t*t);return betainc(df/2,0.5,x);}
function gammaincP(a,x){if(x<=0)return 0;
 if(x<a+1){var ap=a,sum=1/a,del=sum;
  for(var n=1;n<=200;n++){ap+=1;del*=x/ap;sum+=del;if(Math.abs(del)<Math.abs(sum)*1e-12)break;}
  return sum*Math.exp(-x+a*Math.log(x)-lgamma(a));}
 var b=x+1-a,c=1e300,d=1/b,h=d;
 for(var i=1;i<=200;i++){var an=-i*(i-a);b+=2;d=an*d+b;if(Math.abs(d)<1e-300)d=1e-300;
  c=b+an/c;if(Math.abs(c)<1e-300)c=1e-300;d=1/d;var del2=d*c;h*=del2;
  if(Math.abs(del2-1)<1e-12)break;}
 return 1-Math.exp(-x+a*Math.log(x)-lgamma(a))*h;}
function chi2Pupper(x,df){return 1-gammaincP(df/2,x/2);}
function fPupper(F,d1,d2){var x=d2/(d2+d1*F);return betainc(d2/2,d1/2,x);}
function tCrit(df,alpha){var lo=0,hi=100;
 for(var i=0;i<80;i++){var mid=(lo+hi)/2;
  if(tPtwo(mid,df)>alpha)lo=mid;else hi=mid;}
 return (lo+hi)/2;}
function verdict(p){if(p<0.01)return '差がありそうです（p < 0.01）';
 if(p<0.05)return '差があるかもしれません（p < 0.05）';
 if(p<0.10)return '判断は微妙です（0.05 ≦ p < 0.10）。人数を増やすと判定が安定します';
 return 'いまの数字では差があるとは言えません（p ≧ 0.10）';}
function pText(p){return 'p値 約'+(p<0.001?p.toExponential(2):f(p,4));}
"""
JS_TAIL = r"""
document.querySelectorAll('.st input,.st select,.st textarea').forEach(function(e){
 e.addEventListener('input',calc);e.addEventListener('change',calc);});
calc();
"""


def fields(spec):
    """(id,label,value,step): valueがlistでselect、'area:'接頭でtextarea"""
    out = []
    for fid, label, val, step in spec:
        if isinstance(val, list):
            opts = "".join(f'<option value="{esc(x)}">{esc(t)}</option>' for x, t in val)
            out.append(f'<label>{esc(label)}<select id="{fid}">{opts}</select></label>')
        elif isinstance(val, str) and val.startswith("area:"):
            out.append(f'<label>{esc(label)}<textarea id="{fid}">{esc(val[5:])}</textarea></label>')
        else:
            out.append(f'<label>{esc(label)}<input id="{fid}" type="number" '
                       f'value="{val}" step="{step or "any"}" inputmode="decimal"></label>')
    return '<div class="st-grid">' + "".join(out) + "</div>"


PAGES = []


def page(slug, name, blurb, intro, field_spec, calc_js, howto, premise):
    PAGES.append(dict(slug=slug, name=name, blurb=blurb, intro=intro,
                      fields=field_spec, calc=calc_js, howto=howto, premise=premise))


CONF = [("0.90", "90%"), ("0.95", "95%"), ("0.99", "99%")]
# select初期値を95%にするため並び替え
CONF = [("0.95", "95%"), ("0.90", "90%"), ("0.99", "99%")]

# 1 偏差値
page("deviation-score", "偏差値計算",
 "点数・平均点・標準偏差を入れると偏差値と上位何%かが分かります",
 "偏差値は「平均からどれだけ離れているか」を50中心の物差しに直した値です。"
 "自分の点数と集団の平均・標準偏差を入れると、偏差値と、集団の中で上位およそ何%にいるかを表示します。",
 [("score", "自分の点数", 72, 1), ("avg", "平均点", 60, 1), ("sdv", "標準偏差", 12, 0.5)],
 r"""
function calc(){var s=v('sdv');if(s<=0){set('st-out','<p>標準偏差は0より大きい値を入れてください。</p>');return;}
 var z=(v('score')-v('avg'))/s, dev=50+10*z, top=(1-normCdf(z))*100;
 set('st-out','<p>偏差値: <span class="st-big">'+f(dev,1)+'</span></p>'+
 '<p>平均との差は標準偏差の '+f(z,2)+' 倍で、集団の上位およそ <strong>'+f(top,1)+'%</strong> の位置です（正規分布を仮定）。</p>'+
 '<p class="st-note">偏差値60は上位約15.9%、70は上位約2.3%が目安です。集団が違えば同じ点数でも偏差値は変わります。</p>');}
""",
 "模試の成績表にある平均点と標準偏差をそのまま入れてください。標準偏差が分からない場合は、"
 "点数の散らばり具合の目安として10〜15程度を仮置きして感触を確かめられます。",
 "偏差値＝50＋10×（点数−平均）÷標準偏差。上位%は得点分布が正規分布に近い前提の目安で、"
 "実際の順位割合とはずれる場合があります。")

# 2 標準偏差・分散
page("std-dev-variance", "標準偏差・分散計算",
 "数値のリストを貼ると平均・分散・標準偏差（標本／母集団）を計算します",
 "売上の日次データやテストの点数など、数値の散らばりを測るページです。"
 "数値を貼り付けると、平均・分散・標準偏差を表示します。標本（n−1で割る）と母集団（nで割る）の両方を出します。",
 [("data", "数値（改行・カンマ・空白区切り）", "area:62\n68\n71\n65\n74\n70\n66\n69", None)],
 r"""
function calc(){var a=nums('data');
 if(a.length<2){set('st-out','<p>数値を2件以上入れてください。</p>');return;}
 var m=mean(a),ss=a.reduce(function(s,x){return s+(x-m)*(x-m);},0);
 set('st-out','<p>件数 '+a.length+' ／ 平均 <span class="st-big">'+f(m,2)+'</span></p>'+
 '<table><tr><th>指標</th><th>標本（n−1）</th><th>母集団（n）</th></tr>'+
 '<tr><td>分散</td><td>'+f(ss/(a.length-1),3)+'</td><td>'+f(ss/a.length,3)+'</td></tr>'+
 '<tr><td>標準偏差</td><td>'+f(Math.sqrt(ss/(a.length-1)),3)+'</td><td>'+f(Math.sqrt(ss/a.length),3)+'</td></tr></table>'+
 '<p class="st-note">手元のデータが全体の一部（サンプル）なら標本、全件なら母集団の値を使います。'+
 '標準偏差が平均に対して大きいほど、値の散らばりが大きい状態です。</p>');}
""",
 "スプレッドシートの列をコピーしてそのまま貼り付けられます。平均±標準偏差の範囲に全体の約68%が入るのが正規分布の目安です。",
 "分散は平均からの差の2乗の平均です。単位は元の値の2乗になるため、散らばりの解釈には標準偏差を使うのが一般的です。")

# 3 平均・中央値・最頻値
page("mean-median-mode", "平均・中央値・最頻値計算",
 "数値リストから平均・中央値・最頻値・範囲をまとめて計算します",
 "「平均」だけでは分布の偏りが見えません。数値を貼ると平均・中央値・最頻値・最大・最小を並べて表示し、"
 "平均と中央値のずれから偏りの向きも読み取れます。",
 [("data", "数値（改行・カンマ・空白区切り）", "area:120\n135\n128\n140\n132\n980\n125\n138", None)],
 r"""
function calc(){var a=nums('data');
 if(a.length<1){set('st-out','<p>数値を入れてください。</p>');return;}
 var m=mean(a),med=median(a),freq={},mode=null,mc=0;
 a.forEach(function(x){freq[x]=(freq[x]||0)+1;if(freq[x]>mc){mc=freq[x];mode=x;}});
 var mx=Math.max.apply(null,a),mn=Math.min.apply(null,a);
 var skew=m>med?'平均が中央値より大きいため、大きい側に引っ張る値（外れ値の候補）があります。':
  (m<med?'平均が中央値より小さいため、小さい側に引っ張る値があります。':'平均と中央値が近く、偏りは小さい状態です。');
 set('st-out','<table><tr><th>指標</th><th>値</th></tr>'+
 '<tr><td>件数</td><td>'+a.length+'</td></tr>'+
 '<tr><td>平均</td><td>'+f(m,2)+'</td></tr>'+
 '<tr><td>中央値</td><td>'+f(med,2)+'</td></tr>'+
 '<tr><td>最頻値</td><td>'+(mc>1?f(mode,2)+'（'+mc+'回）':'なし（全て異なる値）')+'</td></tr>'+
 '<tr><td>最大／最小／範囲</td><td>'+f(mx,2)+' ／ '+f(mn,2)+' ／ '+f(mx-mn,2)+'</td></tr></table>'+
 '<p>'+skew+'</p>');}
""",
 "年収や購入単価のように偏りやすいデータでは、平均と中央値を並べると実態に近い「真ん中」が分かります。",
 "最頻値は最も多く現れた値です。全て異なる値の場合は「なし」と表示します。")

# 4 信頼区間（平均）
page("confidence-interval-mean", "信頼区間計算（平均）",
 "標本平均・標準偏差・人数から、母平均の信頼区間を計算します",
 "アンケートや計測の平均値には誤差があります。標本平均・標準偏差・人数を入れると、"
 "母平均が入っていそうな範囲（信頼区間）をt分布で計算します。",
 [("avg", "標本平均", 52.4, 0.1), ("sdv", "標準偏差（標本）", 8.2, 0.1),
  ("n", "人数（件数）", 120, 1), ("conf", "信頼水準", CONF, None)],
 r"""
function calc(){var n=Math.round(v('n'));
 if(n<2||v('sdv')<=0){set('st-out','<p>人数は2以上、標準偏差は0より大きい値を入れてください。</p>');return;}
 var conf=v('conf'),t=tCrit(n-1,1-conf),se=v('sdv')/Math.sqrt(n),marg=t*se;
 set('st-out','<p>'+Math.round(conf*100)+'%信頼区間: <span class="st-big">'+f(v('avg')-marg,2)+' 〜 '+f(v('avg')+marg,2)+'</span></p>'+
 '<p>誤差の幅（±）は '+f(marg,2)+' です。人数を4倍にすると誤差はおよそ半分になります。</p>'+
 '<p class="st-note">区間を狭くしたい場合は、人数を増やすか、ばらつきの小さい測り方に変えるのが効きます。</p>');}
""",
 "平均と標準偏差は集計結果の値を入れてください。信頼水準は95%が一般的です。",
 "t分布による区間推定です。データが大きく偏っている場合や人数が極端に少ない場合は、区間の精度が下がります。")

# 5 信頼区間（比率）
page("confidence-interval-proportion", "信頼区間計算（比率・CV率）",
 "成功数と母数から、比率の信頼区間をWilson法で計算します",
 "CV率や回答率のような比率にも誤差があります。成功数と母数を入れると、"
 "真の比率が入っていそうな範囲を、人数が少なくても安定するWilson法で計算します。",
 [("x", "成功数（CV数など）", 46, 1), ("n", "母数（訪問数など）", 1000, 1),
  ("conf", "信頼水準", CONF, None)],
 r"""
function calc(){var x=v('x'),n=v('n');
 if(n<1||x<0||x>n){set('st-out','<p>母数と成功数を確認してください（成功数は母数以下です）。</p>');return;}
 var conf=v('conf'),z=normInv((1+conf)/2),p=x/n;
 var den=1+z*z/n,center=(p+z*z/(2*n))/den;
 var half=z*Math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den;
 set('st-out','<p>観測された比率: <span class="st-big">'+pct(p)+'</span>（'+x+'/'+n+'）</p>'+
 '<p>'+Math.round(conf*100)+'%信頼区間: <strong>'+pct(Math.max(0,center-half))+' 〜 '+pct(Math.min(1,center+half))+'</strong></p>'+
 '<p class="st-note">区間の下限が目標値を超えていれば、目標達成と判断しやすい状態です。'+
 '母数が小さいうちは区間が広く、比率の上下に一喜一憂しないのが安全です。</p>');}
""",
 "広告のCV率ならCV数とクリック数、アンケートなら該当回答数と回答者数を入れてください。",
 "Wilsonスコア区間です。成功数が0件でも区間を計算できます。")

# 6 サンプルサイズ（平均）
page("sample-size-mean", "必要サンプル数計算（平均の差）",
 "見分けたい平均の差と標準偏差から、必要な人数を計算します",
 "「平均でこれだけ差があれば意味がある」という差と、データのばらつき（標準偏差）から、"
 "検定で見分けるために必要な1群あたりの人数を計算します。",
 [("diff", "見分けたい平均の差", 3, 0.1), ("sdv", "標準偏差の見込み", 10, 0.5),
  ("alpha", "有意水準", [("0.05", "5%"), ("0.01", "1%"), ("0.10", "10%")], None),
  ("power", "検出力", [("0.80", "80%"), ("0.90", "90%"), ("0.70", "70%")], None)],
 r"""
function calc(){var d=Math.abs(v('diff')),s=v('sdv');
 if(d<=0||s<=0){set('st-out','<p>差と標準偏差は0より大きい値を入れてください。</p>');return;}
 var za=normInv(1-v('alpha')/2),zb=normInv(v('power'));
 var n=Math.ceil(2*Math.pow((za+zb)*s/d,2));
 set('st-out','<p>必要な人数: <span class="st-big">1群あたり約'+n.toLocaleString()+'人</span>（2群合計 約'+(2*n).toLocaleString()+'人）</p>'+
 '<p>効果量（差÷標準偏差）は '+f(d/s,2)+' です。見分けたい差を半分にすると、必要人数はおよそ4倍になります。</p>'+
 '<p class="st-note">標準偏差の見込みが外れると必要人数もずれます。過去データや予備調査の値を使うのが確実です。</p>');}
""",
 "差は「これ以下なら施策を変えない」という実務の分岐で決めるのがおすすめです。",
 "2群の平均差をt検定で比べる前提の正規近似です。比率（CV率）の必要人数は既存の「必要人数の計算」を使ってください。")

# 7 t検定
page("t-test-two-sample", "t検定（2群の平均差）",
 "2群の平均・標準偏差・人数から、平均の差が有意かを判定します",
 "施策前後や2つのグループで平均に差があるかを判定します。平均・標準偏差・人数を群ごとに入れると、"
 "Welchのt検定でt値・p値・差の信頼区間を表示します。",
 [("m1", "群1の平均", 52.4, 0.1), ("s1", "群1の標準偏差", 8.2, 0.1), ("n1", "群1の人数", 120, 1),
  ("m2", "群2の平均", 55.1, 0.1), ("s2", "群2の標準偏差", 9.0, 0.1), ("n2", "群2の人数", 115, 1)],
 r"""
function calc(){var n1=v('n1'),n2=v('n2');
 if(n1<2||n2<2||v('s1')<=0||v('s2')<=0){set('st-out','<p>人数は各群2以上、標準偏差は0より大きい値を入れてください。</p>');return;}
 var a=v('s1')*v('s1')/n1,b=v('s2')*v('s2')/n2,se=Math.sqrt(a+b);
 var t=(v('m2')-v('m1'))/se;
 var df=(a+b)*(a+b)/(a*a/(n1-1)+b*b/(n2-1));
 var p=tPtwo(t,df),tc=tCrit(df,0.05),diff=v('m2')-v('m1');
 set('st-out','<p><strong>'+verdict(p)+'。</strong></p>'+
 '<p>平均の差（群2−群1）: <span class="st-big">'+f(diff,2)+'</span> ／ 95%信頼区間 '+f(diff-tc*se,2)+' 〜 '+f(diff+tc*se,2)+'</p>'+
 '<p>t値 '+f(t,3)+'、自由度 約'+f(df,1)+'、'+pText(p)+'（両側）</p>'+
 '<p class="st-note">信頼区間が0をまたいでいなければ、差の向きまで含めて判断しやすい状態です。</p>');}
""",
 "集計表の平均・標準偏差・人数をそのまま入れられます。生データしかない場合は先に「標準偏差・分散計算」で集計してください。",
 "分散が等しいと仮定しないWelchのt検定です。対応のあるデータ（同一人物の前後）には使えません。")

# 8 カイ2乗検定
page("chi-square-test", "カイ2乗検定（独立性）",
 "クロス集計表を貼ると、2つの項目に関連があるかを判定します",
 "「年代によって好みが違うか」のような、カテゴリ同士の関連を判定します。"
 "クロス集計表を貼り付けると、カイ2乗値・p値・クラメールのV（関連の強さ）を表示します。",
 [("table", "クロス集計（1行=1カテゴリ、数値は空白・カンマ区切り）",
   "area:42 58 30\n35 45 50\n28 40 62", None)],
 r"""
function calc(){var rows=document.getElementById('table').value.trim().split(/\n+/)
  .map(function(l){return l.split(/[\s,、\t]+/).map(parseFloat).filter(isFinite);})
  .filter(function(r){return r.length>0;});
 if(rows.length<2||rows[0].length<2){set('st-out','<p>2行×2列以上の表を入れてください。</p>');return;}
 var cols=rows[0].length;
 if(rows.some(function(r){return r.length!==cols;})){
  set('st-out','<p>各行の列数をそろえてください。</p>');return;}
 var rt=rows.map(function(r){return r.reduce(function(s,x){return s+x;},0);});
 var ct=[];for(var j=0;j<cols;j++){var s=0;rows.forEach(function(r){s+=r[j];});ct.push(s);}
 var N=rt.reduce(function(s,x){return s+x;},0),chi=0,minE=Infinity;
 rows.forEach(function(r,i){r.forEach(function(o,j){var e=rt[i]*ct[j]/N;
  if(e<minE)minE=e;chi+=(o-e)*(o-e)/e;});});
 var df=(rows.length-1)*(cols-1),p=chi2Pupper(chi,df);
 var V=Math.sqrt(chi/(N*Math.min(rows.length-1,cols-1)));
 set('st-out','<p><strong>'+verdict(p)+'。</strong></p>'+
 '<p>カイ2乗値 '+f(chi,3)+'、自由度 '+df+'、'+pText(p)+'</p>'+
 '<p>関連の強さ（クラメールのV）: <span class="st-big">'+f(V,3)+'</span>'+
 '（目安: 0.1弱い／0.3中くらい／0.5強い）</p>'+
 (minE<5?'<p class="st-note">期待度数が5未満のセルがあります（最小 '+f(minE,1)+'）。カテゴリをまとめるか、2×2表ならフィッシャー正確検定を使ってください。</p>':'')+
 '<p class="st-note">有意でも関連が弱い（Vが小さい）場合は、実務の判断材料としては小さい差です。</p>');}
""",
 "アンケートのクロス集計をそのまま貼り付けられます。行と列はどちらが項目でも結果は同じです。",
 "カイ2乗検定（独立性の検定）です。期待度数が小さいセルが多いと近似の精度が下がります。")

# 9 相関係数
page("correlation-coefficient", "相関係数計算（ピアソン）",
 "2列のデータを貼ると相関係数と有意性を計算します",
 "「広告費と売上」「気温と販売数」のような2つの量の関係の強さを測ります。"
 "1行に2つの数値を並べて貼ると、相関係数rと、その有意性を表示します。",
 [("data", "データ（1行に「x y」）",
   "area:10 42\n12 48\n15 55\n11 44\n18 63\n20 70\n14 52\n16 58", None)],
 r"""
function calc(){var d=pairs('data');
 if(d.length<3){set('st-out','<p>3行以上入れてください。</p>');return;}
 var xs=d.map(function(p){return p[0];}),ys=d.map(function(p){return p[1];});
 var mx=mean(xs),my=mean(ys),sxy=0,sxx=0,syy=0;
 d.forEach(function(p){sxy+=(p[0]-mx)*(p[1]-my);sxx+=(p[0]-mx)*(p[0]-mx);syy+=(p[1]-my)*(p[1]-my);});
 if(sxx<=0||syy<=0){set('st-out','<p>どちらかの列が全て同じ値のため計算できません。</p>');return;}
 var r=sxy/Math.sqrt(sxx*syy),n=d.length;
 var t=Math.abs(r)>=1?Infinity:r*Math.sqrt((n-2)/(1-r*r));
 var p=Math.abs(r)>=1?0:tPtwo(t,n-2);
 var strength=Math.abs(r)>=0.7?'強い':(Math.abs(r)>=0.4?'中くらい':(Math.abs(r)>=0.2?'弱い':'ほとんどなし'));
 set('st-out','<p>相関係数 r: <span class="st-big">'+f(r,3)+'</span>（'+strength+'相関、件数 '+n+'）</p>'+
 '<p>'+pText(p)+'。'+(p<0.05?'偶然だけでは説明しにくい関係です。':'いまの件数では関係があるとは言えません。')+'</p>'+
 '<p class="st-note">rの2乗（'+f(r*r,3)+'）は、yのばらつきのうちxで説明できる割合の目安です。'+
 '相関があっても因果関係とは限りません。</p>');}
""",
 "スプレッドシートの2列をコピーして貼り付けられます。外れ値が1件あるだけでrは大きく動くため、散布図の確認とセットが安全です。",
 "ピアソンの積率相関係数です。直線的な関係を測る指標で、曲線的な関係は捉えられません。")

# 10 単回帰
page("linear-regression", "単回帰分析（予測式）",
 "2列のデータから回帰直線の式と予測値を計算します",
 "過去データから「xがこれだけならyはいくつか」を予測する式を作ります。"
 "1行に2つの数値を並べて貼ると、回帰直線の傾き・切片・決定係数と、指定したxでの予測値を表示します。",
 [("data", "データ（1行に「x y」）",
   "area:10 42\n12 48\n15 55\n11 44\n18 63\n20 70\n14 52\n16 58", None),
  ("x0", "予測したいxの値", 25, 1)],
 r"""
function calc(){var d=pairs('data');
 if(d.length<3){set('st-out','<p>3行以上入れてください。</p>');return;}
 var xs=d.map(function(p){return p[0];}),ys=d.map(function(p){return p[1];});
 var mx=mean(xs),my=mean(ys),sxy=0,sxx=0,syy=0;
 d.forEach(function(p){sxy+=(p[0]-mx)*(p[1]-my);sxx+=(p[0]-mx)*(p[0]-mx);syy+=(p[1]-my)*(p[1]-my);});
 if(sxx<=0){set('st-out','<p>xが全て同じ値のため計算できません。</p>');return;}
 var slope=sxy/sxx,inter=my-slope*mx,r2=syy>0?(sxy*sxy)/(sxx*syy):0;
 var resid=Math.sqrt(Math.max(0,(syy-slope*sxy))/(d.length-2));
 set('st-out','<p>予測式: <span class="st-big">y = '+f(slope,3)+' × x '+(inter>=0?'+ ':'− ')+f(Math.abs(inter),3)+'</span></p>'+
 '<p>x = '+f(v('x0'),2)+' のときの予測値: <strong>'+f(slope*v('x0')+inter,2)+'</strong></p>'+
 '<p>決定係数 R² = '+f(r2,3)+'（1に近いほど直線でよく説明できる）／ 残差の標準偏差 約'+f(resid,2)+'</p>'+
 '<p class="st-note">データの範囲の外（外挿）の予測は精度が落ちます。予測値±残差の標準偏差×2が大まかな幅の目安です。</p>');}
""",
 "xに広告費、yに売上などを入れる使い方が典型的です。傾きは「xが1増えるとyがどれだけ増えるか」を表します。",
 "最小二乗法による単回帰です。関係が直線でない場合や外れ値がある場合は予測がずれます。")

# 11 移動平均
page("moving-average", "移動平均計算",
 "時系列データを貼ると移動平均でならした推移を表示します",
 "日次売上のような上下の激しいデータを、直近数日分の平均でならして傾向を見ます。"
 "数値を時系列順に貼ると、各時点の移動平均と直近の水準を表示します。",
 [("data", "数値（古い順、改行・カンマ・空白区切り）",
   "area:98\n105\n112\n101\n118\n124\n115\n130\n122\n138\n145\n140", None),
  ("window", "平均する期間（件数）", 3, 1)],
 r"""
function calc(){var a=nums('data'),w=Math.max(1,Math.round(v('window')));
 if(a.length<w){set('st-out','<p>期間以上の件数を入れてください。</p>');return;}
 var rows='';
 for(var i=w-1;i<a.length;i++){var s=0;for(var j=i-w+1;j<=i;j++)s+=a[j];
  rows+='<tr><td>'+(i+1)+'件目まで</td><td>'+f(a[i],2)+'</td><td>'+f(s/w,2)+'</td></tr>';}
 var last=0;for(var k=a.length-w;k<a.length;k++)last+=a[k];
 set('st-out','<p>直近'+w+'件の移動平均: <span class="st-big">'+f(last/w,2)+'</span></p>'+
 '<table><tr><th>時点</th><th>実績</th><th>移動平均</th></tr>'+rows+'</table>'+
 '<p class="st-note">期間を長くするほど滑らかになりますが、変化への反応は遅れます。'+
 '曜日変動がある日次データは7件平均が使いやすい目安です。</p>');}
""",
 "古い順に貼り付けてください。移動平均が右肩上がりなら、上下があっても水準は上がっている状態です。",
 "単純移動平均です。直近の値に重みを付けたい場合は指数平滑法のページを使ってください。")

# 12 指数平滑法
page("exponential-smoothing", "指数平滑法による需要予測",
 "時系列データと平滑化係数から、次期の予測値を計算します",
 "在庫や人員の計画で使う、直近の実績を重く見る予測方法です。"
 "数値を時系列順に貼り、平滑化係数αを決めると、次期の予測値と過去の予測誤差を表示します。",
 [("data", "数値（古い順、改行・カンマ・空白区切り）",
   "area:98\n105\n112\n101\n118\n124\n115\n130\n122\n138\n145\n140", None),
  ("alpha", "平滑化係数α（0〜1）", 0.3, 0.05)],
 r"""
function calc(){var a=nums('data'),al=v('alpha');
 if(a.length<2){set('st-out','<p>数値を2件以上入れてください。</p>');return;}
 if(al<=0||al>1){set('st-out','<p>αは0より大きく1以下の値を入れてください。</p>');return;}
 var s=a[0],err=0,cnt=0,rows='';
 for(var i=1;i<a.length;i++){var pred=s;err+=Math.abs(a[i]-pred);cnt++;
  rows+='<tr><td>'+(i+1)+'件目</td><td>'+f(a[i],2)+'</td><td>'+f(pred,2)+'</td></tr>';
  s=al*a[i]+(1-al)*s;}
 set('st-out','<p>次期の予測値: <span class="st-big">'+f(s,2)+'</span></p>'+
 '<p>過去の平均絶対誤差: '+f(err/cnt,2)+'（α = '+f(al,2)+'）</p>'+
 '<table><tr><th>時点</th><th>実績</th><th>その時点の予測</th></tr>'+rows+'</table>'+
 '<p class="st-note">αを変えて平均絶対誤差が小さくなる値を探すと、そのデータに合った重み付けになります。'+
 '傾向（トレンド）が強いデータでは予測が遅れがちです。</p>');}
""",
 "αが大きいほど直近の変化に敏感に、小さいほど安定した予測になります。まず0.2〜0.3から試すのが目安です。",
 "単純指数平滑法です。季節変動やトレンドの成分は含みません。")

# 13 ポアソン分布
page("poisson-distribution", "ポアソン分布計算",
 "平均発生回数から、回数ごとの確率と累積確率を計算します",
 "「1日に平均3件の問い合わせ」のように、まれな出来事の回数のばらつきを扱います。"
 "平均回数λと知りたい回数kを入れると、ちょうどk回・k回以下・k回以上の確率を表示します。",
 [("lam", "平均発生回数 λ（1期間あたり）", 3, 0.1), ("k", "知りたい回数 k", 5, 1)],
 r"""
function calc(){var lam=v('lam'),k=Math.max(0,Math.round(v('k')));
 if(lam<=0){set('st-out','<p>λは0より大きい値を入れてください。</p>');return;}
 function pmf(i){return Math.exp(-lam+i*Math.log(lam)-lgamma(i+1));}
 var cum=0;for(var i=0;i<=k;i++)cum+=pmf(i);
 var rows='';var up=Math.max(k+2,Math.ceil(lam+3*Math.sqrt(lam)));
 for(var j=0;j<=up;j++)rows+='<tr><td>'+j+'回</td><td>'+pct(pmf(j))+'</td></tr>';
 set('st-out','<p>ちょうど'+k+'回の確率: <span class="st-big">'+pct(pmf(k))+'</span></p>'+
 '<p>'+k+'回以下: '+pct(cum)+' ／ '+(k+1)+'回以上: '+pct(1-cum)+'</p>'+
 '<table><tr><th>回数</th><th>確率</th></tr>'+rows+'</table>'+
 '<p class="st-note">人員配置や在庫では「k回以上になる確率」が小さい水準に備えると、不足の頻度を抑えられます。</p>');}
""",
 "λには「1日あたり」「1時間あたり」など期間をそろえた平均回数を入れてください。",
 "ポアソン分布です。出来事が独立に、一定の平均ペースで起きる前提です。")

# 14 二項分布
page("binomial-distribution", "二項分布計算",
 "試行回数と成功確率から、成功回数の確率を計算します",
 "「100人に送って開封率20%なら、何人開くか」のような、成功／失敗の繰り返しを扱います。"
 "試行回数n・成功確率p・知りたい成功回数kを入れると、確率と期待値を表示します。",
 [("n", "試行回数 n", 100, 1), ("p", "成功確率 p（%）", 20, 1), ("k", "知りたい成功回数 k", 25, 1)],
 r"""
function calc(){var n=Math.round(v('n')),p=v('p')/100,k=Math.round(v('k'));
 if(n<1||p<0||p>1||k<0||k>n){set('st-out','<p>n・p・kの値を確認してください。</p>');return;}
 function pmf(i){return Math.exp(lgamma(n+1)-lgamma(i+1)-lgamma(n-i+1)+i*Math.log(p||1e-300)+(n-i)*Math.log(1-p||1e-300));}
 if(p===0||p===1){set('st-out','<p>pが0%または100%のため、結果は確定します。</p>');return;}
 var cum=0;for(var i=0;i<=k;i++)cum+=pmf(i);
 set('st-out','<p>ちょうど'+k+'回の確率: <span class="st-big">'+pct(pmf(k))+'</span></p>'+
 '<p>'+k+'回以下: '+pct(cum)+' ／ '+(k+1)+'回以上: '+pct(1-cum)+'</p>'+
 '<p>期待値（平均の成功回数）: '+f(n*p,1)+'回 ／ 標準偏差: '+f(Math.sqrt(n*p*(1-p)),1)+'回</p>'+
 '<p class="st-note">期待値±標準偏差×2の範囲に、結果のおよそ95%が入ります。目標回数がこの範囲の外なら、pかnを上げる必要があります。</p>');}
""",
 "pには過去実績の率（開封率・成約率など）を入れてください。",
 "二項分布です。各試行が独立で、成功確率が一定の前提です。")

# 15 正規分布の区間確率
page("normal-distribution-probability", "正規分布の確率計算",
 "平均と標準偏差から、区間に入る確率と上位%を計算します",
 "身長やテストの点数のように山型に分布する量で、「この範囲に入る人は何%か」を計算します。"
 "平均・標準偏差と区間の下限・上限を入れると、区間確率と上限より上の割合を表示します。",
 [("avg", "平均", 60, 1), ("sdv", "標準偏差", 12, 0.5),
  ("lo", "区間の下限", 48, 1), ("hi", "区間の上限", 84, 1)],
 r"""
function calc(){var s=v('sdv');
 if(s<=0){set('st-out','<p>標準偏差は0より大きい値を入れてください。</p>');return;}
 var zlo=(v('lo')-v('avg'))/s,zhi=(v('hi')-v('avg'))/s;
 var inside=normCdf(zhi)-normCdf(zlo);
 set('st-out','<p>'+f(v('lo'),1)+' 〜 '+f(v('hi'),1)+' に入る確率: <span class="st-big">'+pct(inside,1)+'</span></p>'+
 '<p>'+f(v('hi'),1)+'より上: '+pct(1-normCdf(zhi),1)+' ／ '+f(v('lo'),1)+'より下: '+pct(normCdf(zlo),1)+'</p>'+
 '<p class="st-note">平均±標準偏差1つ分で約68%、2つ分で約95%が入ります。'+
 '在庫や定員の上限決めでは「上限を超える確率」を小さくする値選びに使えます。</p>');}
""",
 "平均と標準偏差は対象データの集計値を入れてください。下限を平均−標準偏差×2、上限を平均＋標準偏差×2にすると約95%になります。",
 "正規分布を仮定した計算です。分布が大きく偏る量（所得など）には当てはまりにくくなります。")

# 16 標準正規分布表
page("standard-normal-table", "標準正規分布表（z値→確率）",
 "z値を入れると累積確率と上側確率を表示し、早見表も載せています",
 "統計の計算で頻出する「z値から確率を引く」作業をその場で行えます。"
 "z値を入れると、z以下になる確率と、zより上になる確率（片側・両側）を表示します。",
 [("z", "z値", 1.96, 0.01)],
 r"""
function calc(){var z=v('z'),c=normCdf(z);
 var rows='';[0,0.5,1.0,1.28,1.64,1.96,2.0,2.33,2.58,3.0].forEach(function(t){
  rows+='<tr><td>'+f(t,2)+'</td><td>'+pct(normCdf(t),2)+'</td><td>'+pct(1-normCdf(t),2)+'</td></tr>';});
 set('st-out','<p>z = '+f(z,2)+' 以下になる確率: <span class="st-big">'+pct(c,2)+'</span></p>'+
 '<p>zより上（片側）: '+pct(1-c,2)+' ／ 両側で|z|以上: '+pct(2*(1-normCdf(Math.abs(z))),2)+'</p>'+
 '<table><tr><th>z値</th><th>z以下の確率</th><th>zより上の確率</th></tr>'+rows+'</table>'+
 '<p class="st-note">1.96は95%信頼区間、2.58は99%信頼区間で使う代表的な値です。</p>');}
""",
 "検定で得たz値を入れると、片側・両側のp値に換算できます。",
 "標準正規分布（平均0・標準偏差1）の累積分布関数です。")

# 17 パーセント点
page("normal-percentile", "パーセント点計算（正規分布）",
 "平均・標準偏差と上位%から、その境目の値を計算します",
 "「上位10%に入るには何点必要か」のように、割合から値の境目を逆算します。"
 "平均・標準偏差と上位の割合を入れると、境目の値を表示します。",
 [("avg", "平均", 60, 1), ("sdv", "標準偏差", 12, 0.5), ("top", "上位の割合（%）", 10, 1)],
 r"""
function calc(){var s=v('sdv'),top=v('top')/100;
 if(s<=0||top<=0||top>=1){set('st-out','<p>標準偏差と割合（0〜100%未満）を確認してください。</p>');return;}
 var z=normInv(1-top),x=v('avg')+z*s;
 var rows='';[50,25,10,5,2.5,1].forEach(function(t){
  rows+='<tr><td>上位'+t+'%</td><td>'+f(v('avg')+normInv(1-t/100)*s,2)+'</td></tr>';});
 set('st-out','<p>上位'+f(v('top'),1)+'%の境目: <span class="st-big">'+f(x,2)+'</span>（z = '+f(z,3)+'）</p>'+
 '<table><tr><th>割合</th><th>境目の値</th></tr>'+rows+'</table>'+
 '<p class="st-note">合格ラインや上位表彰の基準決めに使えます。分布が正規分布から外れる場合は実データのパーセンタイルが確実です。</p>');}
""",
 "平均と標準偏差は対象集団の集計値を入れてください。",
 "正規分布を仮定した逆算です。実データから直接求める場合は「百分位数・四分位数計算」を使ってください。")

# 18 zスコア
page("z-score-standardize", "zスコア・標準化計算",
 "値を平均と標準偏差で標準化し、異なる単位同士を比べられます",
 "「数学70点と英語65点、どちらが良いか」のように、平均も散らばりも違う数値を同じ物差しで比べます。"
 "2つの値をそれぞれの平均・標準偏差で標準化して表示します。",
 [("x1", "値1", 70, 1), ("m1", "集団1の平均", 60, 1), ("s1", "集団1の標準偏差", 12, 0.5),
  ("x2", "値2", 65, 1), ("m2", "集団2の平均", 55, 1), ("s2", "集団2の標準偏差", 8, 0.5)],
 r"""
function calc(){if(v('s1')<=0||v('s2')<=0){set('st-out','<p>標準偏差は0より大きい値を入れてください。</p>');return;}
 var z1=(v('x1')-v('m1'))/v('s1'),z2=(v('x2')-v('m2'))/v('s2');
 var better=z1===z2?'2つの値は集団内での位置が同じです。':
  (z1>z2?'値1のほうが、集団内では相対的に高い位置です。':'値2のほうが、集団内では相対的に高い位置です。');
 set('st-out','<table><tr><th></th><th>zスコア</th><th>偏差値換算</th><th>上位%（目安）</th></tr>'+
 '<tr><td>値1</td><td>'+f(z1,2)+'</td><td>'+f(50+10*z1,1)+'</td><td>'+f((1-normCdf(z1))*100,1)+'%</td></tr>'+
 '<tr><td>値2</td><td>'+f(z2,2)+'</td><td>'+f(50+10*z2,1)+'</td><td>'+f((1-normCdf(z2))*100,1)+'%</td></tr></table>'+
 '<p><strong>'+better+'</strong></p>'+
 '<p class="st-note">zスコアは「平均から標準偏差いくつ分離れているか」です。単位の違う指標の比較や、異常値の目安（|z|が3以上）に使えます。</p>');}
""",
 "科目ごとの点数、店舗ごとの売上など、集団の水準が違う数値の比較に使ってください。",
 "z＝（値−平均）÷標準偏差。上位%は正規分布を仮定した目安です。")

# 19 変動係数
page("coefficient-of-variation", "変動係数計算",
 "平均と標準偏差から、規模の違うデータの散らばりを比べます",
 "「月商100万円の店と1,000万円の店、売上のブレが大きいのはどちらか」を比べる指標です。"
 "2つのデータの平均と標準偏差を入れると、変動係数（標準偏差÷平均）を表示します。",
 [("m1", "データ1の平均", 100, 1), ("s1", "データ1の標準偏差", 15, 1),
  ("m2", "データ2の平均", 1000, 10), ("s2", "データ2の標準偏差", 90, 5)],
 r"""
function calc(){if(v('m1')===0||v('m2')===0){set('st-out','<p>平均に0は入れられません。</p>');return;}
 var c1=Math.abs(v('s1')/v('m1')),c2=Math.abs(v('s2')/v('m2'));
 var msg=c1===c2?'散らばりの相対的な大きさは同じです。':
  (c1>c2?'データ1のほうが、規模に対してブレが大きい状態です。':'データ2のほうが、規模に対してブレが大きい状態です。');
 set('st-out','<table><tr><th></th><th>変動係数</th><th>%表示</th></tr>'+
 '<tr><td>データ1</td><td>'+f(c1,3)+'</td><td>'+f(c1*100,1)+'%</td></tr>'+
 '<tr><td>データ2</td><td>'+f(c2,3)+'</td><td>'+f(c2*100,1)+'%</td></tr></table>'+
 '<p><strong>'+msg+'</strong></p>'+
 '<p class="st-note">在庫の需要変動や売上の安定度比較に使えます。平均が0に近いデータでは値が不安定になります。</p>');}
""",
 "平均と標準偏差は「標準偏差・分散計算」で集計した値を入れてください。",
 "変動係数＝標準偏差÷平均。単位を持たないため、規模や単位の違うデータ同士を比べられます。")

# 20 加重平均
page("weighted-average", "加重平均計算",
 "値と重み（人数・数量）を入れると加重平均を計算します",
 "「クラスごとに人数が違う平均点」や「数量の違う仕入れ単価」のように、重みのある平均を計算します。"
 "1行に「値 重み」を並べて貼ると、加重平均と単純平均の差を表示します。",
 [("data", "データ（1行に「値 重み」）",
   "area:72 30\n65 25\n80 10\n58 35", None)],
 r"""
function calc(){var d=pairs('data');
 if(d.length<1){set('st-out','<p>データを入れてください。</p>');return;}
 var sw=0,swx=0,sx=0;
 d.forEach(function(p){sw+=p[1];swx+=p[0]*p[1];sx+=p[0];});
 if(sw===0){set('st-out','<p>重みの合計が0のため計算できません。</p>');return;}
 var rows=d.map(function(p){return '<tr><td>'+f(p[0],2)+'</td><td>'+f(p[1],2)+'</td><td>'+f(p[1]/sw*100,1)+'%</td></tr>';}).join('');
 set('st-out','<p>加重平均: <span class="st-big">'+f(swx/sw,3)+'</span> ／ 単純平均: '+f(sx/d.length,3)+'</p>'+
 '<table><tr><th>値</th><th>重み</th><th>重みの割合</th></tr>'+rows+'</table>'+
 '<p class="st-note">重みの大きい行が結果を引っ張ります。全体の平均を出すときは、グループ平均の単純平均ではなく加重平均が正しい計算です。</p>');}
""",
 "重みには人数・数量・金額など、その値が代表する量を入れてください。",
 "加重平均＝Σ（値×重み）÷Σ重み です。")

# 21 幾何平均・調和平均
page("geometric-harmonic-mean", "幾何平均・調和平均計算",
 "成長率の平均や速度の平均に使う、幾何平均と調和平均を計算します",
 "「年+10%と年−10%の平均は0%ではない」ように、率の平均には幾何平均を使います。"
 "数値を貼ると算術平均・幾何平均・調和平均を並べて表示します。",
 [("data", "数値（正の値、改行・カンマ・空白区切り）", "area:110\n90\n105\n95\n120", None)],
 r"""
function calc(){var a=nums('data');
 if(a.length<1||a.some(function(x){return x<=0;})){
  set('st-out','<p>正の数値を入れてください（幾何・調和平均は0以下では計算できません）。</p>');return;}
 var am=mean(a);
 var gm=Math.exp(mean(a.map(function(x){return Math.log(x);})));
 var hm=a.length/a.reduce(function(s,x){return s+1/x;},0);
 set('st-out','<table><tr><th>平均の種類</th><th>値</th><th>向いている場面</th></tr>'+
 '<tr><td>算術平均</td><td>'+f(am,3)+'</td><td>合計を等分する量</td></tr>'+
 '<tr><td>幾何平均</td><td>'+f(gm,3)+'</td><td>成長率・倍率の平均</td></tr>'+
 '<tr><td>調和平均</td><td>'+f(hm,3)+'</td><td>速度・単価など率の平均</td></tr></table>'+
 '<p class="st-note">常に 算術平均 ≧ 幾何平均 ≧ 調和平均 になります。'+
 '往復の平均速度や、PERのような倍率の平均では調和平均が実態に近づきます。</p>');}
""",
 "成長率の場合は「110」「90」のように前年比の指数（100基準）で入れると、幾何平均が平均成長の指数になります。",
 "幾何平均は積のn乗根、調和平均は逆数の平均の逆数です。")

# 22 百分位数・四分位数
page("percentile-quartile", "百分位数・四分位数計算",
 "実データから四分位数・中央値・任意のパーセンタイルを計算します",
 "給与や処理時間のように偏ったデータの「真ん中」と「ばらつき」を、実データから直接求めます。"
 "数値を貼ると第1四分位数・中央値・第3四分位数と、指定したパーセンタイルを表示します。",
 [("data", "数値（改行・カンマ・空白区切り）",
   "area:180\n210\n195\n240\n205\n320\n190\n225\n260\n200\n215\n480", None),
  ("pctl", "知りたいパーセンタイル（%）", 90, 1)],
 r"""
function calc(){var a=nums('data').sort(function(x,y){return x-y;});
 if(a.length<2){set('st-out','<p>数値を2件以上入れてください。</p>');return;}
 function q(p){var pos=(a.length-1)*p,lo=Math.floor(pos),hi=Math.ceil(pos);
  return a[lo]+(a[hi]-a[lo])*(pos-lo);}
 var p=Math.min(100,Math.max(0,v('pctl')));
 set('st-out','<table><tr><th>指標</th><th>値</th></tr>'+
 '<tr><td>最小</td><td>'+f(a[0],2)+'</td></tr>'+
 '<tr><td>第1四分位数（25%点）</td><td>'+f(q(0.25),2)+'</td></tr>'+
 '<tr><td>中央値（50%点）</td><td>'+f(q(0.5),2)+'</td></tr>'+
 '<tr><td>第3四分位数（75%点）</td><td>'+f(q(0.75),2)+'</td></tr>'+
 '<tr><td>最大</td><td>'+f(a[a.length-1],2)+'</td></tr>'+
 '<tr><td>'+f(p,0)+'%点</td><td><strong>'+f(q(p/100),2)+'</strong></td></tr></table>'+
 '<p class="st-note">四分位範囲（第3−第1）は '+f(q(0.75)-q(0.25),2)+' です。'+
 '第3四分位数＋四分位範囲×1.5 を超える値は外れ値の候補として点検するのが定石です。</p>');}
""",
 "処理時間のSLA（90%点）や給与水準の確認に使えます。平均と違い、外れ値に引っ張られにくい指標です。",
 "線形補間による分位点です。計算方法の違いで他ツールとわずかに値がずれる場合があります。")

# 23 ベイズ更新
page("bayes-update", "ベイズ更新計算（事後確率）",
 "事前確率と検査の精度から、結果を受けた後の確率を計算します",
 "「陽性と出たとき、本当にそうである確率はどれくらいか」を計算します。"
 "事前確率（もともとの割合）と、感度・特異度を入れると、陽性・陰性それぞれの事後確率を表示します。",
 [("prior", "事前確率（%）", 1, 0.1), ("sens", "感度：真陽性率（%）", 95, 1),
  ("spec", "特異度：真陰性率（%）", 98, 1)],
 r"""
function calc(){var pr=v('prior')/100,se=v('sens')/100,sp=v('spec')/100;
 if(pr<0||pr>1||se<0||se>1||sp<0||sp>1){set('st-out','<p>各値は0〜100%で入れてください。</p>');return;}
 var pos=se*pr+(1-sp)*(1-pr),neg=(1-se)*pr+sp*(1-pr);
 var postPos=pos>0?se*pr/pos:0,postNeg=neg>0?(1-se)*pr/neg:0;
 set('st-out','<p>陽性だった場合に実際に該当する確率: <span class="st-big">'+pct(postPos,1)+'</span></p>'+
 '<p>陰性だった場合に実際に該当する確率: '+pct(postNeg,2)+'</p>'+
 '<p>1万人あたりの内訳（目安）: 本当に該当して陽性 '+f(10000*se*pr,0)+'人 ／ '+
 '該当しないのに陽性 '+f(10000*(1-sp)*(1-pr),0)+'人</p>'+
 '<p class="st-note">もともとの割合（事前確率）が低いと、精度の高い検査でも陽性の多くは誤判定になります。'+
 'アラートや判定ツールの誤報率を考えるときの基本計算です。</p>');}
""",
 "事前確率には対象集団での実際の割合を入れてください。感度・特異度は検査・判定ツールの公表値を使います。",
 "ベイズの定理による計算です。医療の診断判断そのものには使わず、確率の仕組みの理解に使ってください。")

# 24 期待値
page("expected-value", "期待値計算",
 "結果と確率の一覧から期待値と標準偏差を計算します",
 "キャンペーンの特典やくじ引きのように、確率で結果が分かれるものの「平均して得られる値」を計算します。"
 "1行に「結果の値 確率%」を並べて貼ると、期待値と散らばりを表示します。",
 [("data", "データ（1行に「値 確率%」）",
   "area:10000 1\n3000 9\n500 30\n0 60", None)],
 r"""
function calc(){var d=pairs('data');
 if(d.length<1){set('st-out','<p>データを入れてください。</p>');return;}
 var ps=d.reduce(function(s,p){return s+p[1];},0);
 if(ps<=0){set('st-out','<p>確率の合計が0のため計算できません。</p>');return;}
 var ev=d.reduce(function(s,p){return s+p[0]*p[1]/ps;},0);
 var va=d.reduce(function(s,p){return s+p[1]/ps*(p[0]-ev)*(p[0]-ev);},0);
 var rows=d.map(function(p){return '<tr><td>'+f(p[0],1)+'</td><td>'+f(p[1]/ps*100,1)+'%</td><td>'+f(p[0]*p[1]/ps,1)+'</td></tr>';}).join('');
 set('st-out','<p>期待値: <span class="st-big">'+f(ev,1)+'</span> ／ 標準偏差: '+f(Math.sqrt(va),1)+'</p>'+
 (Math.abs(ps-100)>0.01?'<p class="st-note">確率の合計が'+f(ps,1)+'%のため、合計100%に換算して計算しています。</p>':'')+
 '<table><tr><th>結果の値</th><th>確率</th><th>期待値への寄与</th></tr>'+rows+'</table>'+
 '<p class="st-note">参加費やコストが期待値を上回る場合は、平均では損をする設計です。'+
 'ただし1回の結果は標準偏差の分だけぶれます。</p>');}
""",
 "値には金額・ポイントなどを入れてください。確率の合計が100%でなくても換算して計算します。",
 "期待値＝Σ（値×確率）です。繰り返した場合の平均であり、1回の結果を保証するものではありません。")

# 25 アンケート誤差
page("survey-margin-of-error", "アンケート標本誤差計算",
 "回答者数から、調査結果の誤差範囲と必要回答者数を計算します",
 "「支持率50%（誤差±3%）」の±がどう決まるかを計算します。"
 "回答者数を入れると標本誤差を表示し、目標の誤差に必要な回答者数も逆算します。",
 [("n", "回答者数", 1000, 10), ("p", "結果の割合（%）", 50, 1),
  ("target", "目標の誤差（±%）", 3, 0.5), ("conf", "信頼水準", CONF, None)],
 r"""
function calc(){var n=v('n'),p=v('p')/100;
 if(n<1||p<0||p>1){set('st-out','<p>回答者数と割合を確認してください。</p>');return;}
 var z=normInv((1+v('conf'))/2);
 var moe=z*Math.sqrt(p*(1-p)/n);
 var need=v('target')>0?Math.ceil(Math.pow(z,2)*0.25/Math.pow(v('target')/100,2)):0;
 set('st-out','<p>標本誤差: <span class="st-big">±'+f(moe*100,2)+'%</span>（回答者 '+n.toLocaleString()+'人、割合 '+f(v('p'),1)+'%）</p>'+
 '<p>結果の範囲はおよそ '+f(Math.max(0,(p-moe)*100),1)+'% 〜 '+f(Math.min(1,p+moe)*100,1)+'% です。</p>'+
 '<p>誤差を±'+f(v('target'),1)+'%以内にするには、回答者が約 <strong>'+need.toLocaleString()+'人</strong> 必要です（割合50%の最悪ケース）。</p>'+
 '<p class="st-note">誤差は回答者数の平方根に反比例します。誤差を半分にするには回答者を4倍にする必要があります。</p>');}
""",
 "割合が分からない場合は50%（誤差が最大になる条件）で計算するのが安全側です。",
 "単純無作為抽出を前提とした標本誤差です。回答者の偏り（非標本誤差）は含みません。")

# 26 フィッシャー正確検定（ABテスト有意差の代替: 小標本向け）
page("fisher-exact-test", "フィッシャー正確検定（2×2表）",
 "人数の少ない2×2表でも、割合の差を正確に判定します",
 "「A案10人中1人、B案10人中5人」のように人数が少ない比較では、通常の近似検定が不安定になります。"
 "2×2表の4つの数を入れると、正確なp値を計算します。",
 [("a", "群1：成功", 1, 1), ("b", "群1：失敗", 9, 1),
  ("c", "群2：成功", 5, 1), ("d", "群2：失敗", 5, 1)],
 r"""
function calc(){var a=Math.round(v('a')),b=Math.round(v('b')),c=Math.round(v('c')),d=Math.round(v('d'));
 if(a<0||b<0||c<0||d<0||a+b<1||c+d<1){set('st-out','<p>各マスに0以上の整数を入れてください。</p>');return;}
 var r1=a+b,r2=c+d,c1=a+c,N=r1+r2;
 function logC(n,k){return lgamma(n+1)-lgamma(k+1)-lgamma(n-k+1);}
 function prob(x){return Math.exp(logC(r1,x)+logC(r2,c1-x)-logC(N,c1));}
 var pObs=prob(a),p=0;
 var lo=Math.max(0,c1-r2),hi=Math.min(r1,c1);
 for(var x=lo;x<=hi;x++){var px=prob(x);if(px<=pObs*(1+1e-9))p+=px;}
 var orr=(b===0||c===0)?Infinity:(a*d)/(b*c);
 set('st-out','<p><strong>'+verdict(p)+'。</strong></p>'+
 '<table><tr><th></th><th>成功</th><th>失敗</th><th>成功率</th></tr>'+
 '<tr><td>群1</td><td>'+a+'</td><td>'+b+'</td><td>'+pct(r1?a/r1:0,1)+'</td></tr>'+
 '<tr><td>群2</td><td>'+c+'</td><td>'+d+'</td><td>'+pct(r2?c/r2:0,1)+'</td></tr></table>'+
 '<p>'+pText(p)+'（両側）／ オッズ比 '+(isFinite(orr)?f(orr,2):'—')+'</p>'+
 '<p class="st-note">人数が十分多い比較は既存の「ABテスト判定」のほうが、必要人数の目安まで出て便利です。</p>');}
""",
 "小規模なテストや、成功数が片手で数えられる比較に使ってください。",
 "フィッシャーの正確確率検定（両側）です。周辺度数を固定した条件付きの計算です。")

# 27 効果量
page("effect-size-cohens-d", "効果量計算（Cohenのd）",
 "平均の差を標準偏差で割り、差の実質的な大きさを測ります",
 "「有意差あり」でも差が小さいことはよくあります。2群の平均と標準偏差から効果量dを計算し、"
 "差が実務的にどれくらい大きいかを判断できるようにします。",
 [("m1", "群1の平均", 52.4, 0.1), ("s1", "群1の標準偏差", 8.2, 0.1), ("n1", "群1の人数", 120, 1),
  ("m2", "群2の平均", 55.1, 0.1), ("s2", "群2の標準偏差", 9.0, 0.1), ("n2", "群2の人数", 115, 1)],
 r"""
function calc(){var n1=v('n1'),n2=v('n2');
 if(n1<2||n2<2||v('s1')<=0||v('s2')<=0){set('st-out','<p>人数は各群2以上、標準偏差は0より大きい値を入れてください。</p>');return;}
 var sp=Math.sqrt(((n1-1)*v('s1')*v('s1')+(n2-1)*v('s2')*v('s2'))/(n1+n2-2));
 var d=(v('m2')-v('m1'))/sp,ad=Math.abs(d);
 var size=ad<0.2?'小さい':(ad<0.5?'小〜中くらい':(ad<0.8?'中〜大きい':'大きい'));
 var overlap=2*normCdf(-ad/2)*100;
 set('st-out','<p>効果量 d: <span class="st-big">'+f(d,3)+'</span>（差の大きさ: '+size+'）</p>'+
 '<p>2つの分布の重なりはおよそ '+f(overlap,1)+'% です。重なりが小さいほど、群の違いがはっきりしています。</p>'+
 '<p class="st-note">目安は d=0.2で小、0.5で中、0.8で大です。人数が多いと小さいdでも有意になるため、'+
 'p値とセットで見るのが安全です。有意性の判定は「t検定」ページでできます。</p>');}
""",
 "t検定と同じ集計値を入れてください。施策の差が「統計的に有意」かだけでなく「意味のある大きさ」かを確認できます。",
 "Cohenのd（プールした標準偏差で割る方式）です。重なりは正規分布・等分散を仮定した目安です。")

# 28 検出力
page("statistical-power", "検出力計算",
 "人数と効果量から、差を見分けられる確率（検出力）を計算します",
 "テストを始める前に「この人数で差を見分けられるか」を確認します。"
 "1群あたりの人数と効果量dを入れると、検出力（差があるときに有意と判定できる確率）を表示します。",
 [("n", "1群あたりの人数", 100, 1), ("d", "効果量 d（差÷標準偏差）", 0.4, 0.05),
  ("alpha", "有意水準", [("0.05", "5%"), ("0.01", "1%"), ("0.10", "10%")], None)],
 r"""
function calc(){var n=v('n'),d=Math.abs(v('d'));
 if(n<2||d<=0){set('st-out','<p>人数は2以上、効果量は0より大きい値を入れてください。</p>');return;}
 var za=normInv(1-v('alpha')/2);
 var delta=d*Math.sqrt(n/2);
 var power=normCdf(delta-za)+normCdf(-delta-za);
 var need=Math.ceil(2*Math.pow((za+normInv(0.8))/d,2));
 set('st-out','<p>検出力: <span class="st-big">'+pct(power,1)+'</span></p>'+
 '<p>'+(power>=0.8?'一般的な目安（80%）を満たしています。':
   '目安の80%に届いていません。差があっても見逃す可能性が高い設計です。')+'</p>'+
 '<p>検出力80%に必要な人数は1群あたり約 <strong>'+need.toLocaleString()+'人</strong> です。</p>'+
 '<p class="st-note">効果量dは「見分けたい差÷標準偏差」です。差の実数から人数を出す場合は「必要サンプル数計算（平均の差）」も使えます。</p>');}
""",
 "効果量が分からない場合は、過去の施策の差と標準偏差から d＝差÷標準偏差 で見積もってください。",
 "2群の平均差（両側検定）の正規近似です。")

# 29 スピアマン順位相関
page("spearman-rank-correlation", "スピアマン順位相関計算",
 "順位の関係の強さを測り、外れ値に強い相関を計算します",
 "「満足度スコアと継続率」のように、直線でなくても増減の向きがそろう関係を測ります。"
 "1行に2つの数値を並べて貼ると、スピアマンの順位相関係数と有意性を表示します。",
 [("data", "データ（1行に「x y」）",
   "area:3 62\n4 71\n2 55\n5 80\n4 74\n1 48\n3 66\n5 85", None)],
 r"""
function ranks(a){var idx=a.map(function(x,i){return [x,i];})
  .sort(function(p,q){return p[0]-q[0];});
 var r=new Array(a.length),i=0;
 while(i<idx.length){var j=i;
  while(j+1<idx.length&&idx[j+1][0]===idx[i][0])j++;
  var avg=(i+j)/2+1;
  for(var k=i;k<=j;k++)r[idx[k][1]]=avg;
  i=j+1;}
 return r;}
function calc(){var d=pairs('data');
 if(d.length<3){set('st-out','<p>3行以上入れてください。</p>');return;}
 var rx=ranks(d.map(function(p){return p[0];})),
     ry=ranks(d.map(function(p){return p[1];}));
 var mx=mean(rx),my=mean(ry),sxy=0,sxx=0,syy=0;
 for(var i=0;i<d.length;i++){sxy+=(rx[i]-mx)*(ry[i]-my);
  sxx+=(rx[i]-mx)*(rx[i]-mx);syy+=(ry[i]-my)*(ry[i]-my);}
 if(sxx<=0||syy<=0){set('st-out','<p>どちらかの列が全て同じ値のため計算できません。</p>');return;}
 var rho=sxy/Math.sqrt(sxx*syy),n=d.length;
 var t=Math.abs(rho)>=1?Infinity:rho*Math.sqrt((n-2)/(1-rho*rho));
 var p=Math.abs(rho)>=1?0:tPtwo(t,n-2);
 set('st-out','<p>順位相関係数 ρ: <span class="st-big">'+f(rho,3)+'</span>（件数 '+n+'）</p>'+
 '<p>'+pText(p)+'。'+(p<0.05?'偶然だけでは説明しにくい関係です。':'いまの件数では関係があるとは言えません。')+'</p>'+
 '<p class="st-note">値そのものではなく順位で計算するため、外れ値や5段階評価のような順序データでも使えます。'+
 '直線的な関係の強さは「相関係数計算（ピアソン）」で測れます。</p>');}
""",
 "アンケートの段階評価と行動データの関係を見るのに向いています。",
 "スピアマンの順位相関係数（同順位は平均順位）です。有意性はt近似です。")

# 30 一元配置分散分析
page("one-way-anova", "一元配置分散分析（ANOVA）",
 "3群以上の平均の差をまとめて判定します",
 "「A・B・Cの3案で平均に差があるか」を、t検定を繰り返さずに一度で判定します。"
 "群ごとに1行、数値を空白・カンマ区切りで貼ると、F値・p値・効果量η²を表示します。",
 [("groups", "データ（1行=1群）",
   "area:52 55 49 58 54 51\n61 59 64 57 62 60\n48 50 46 52 49 47", None)],
 r"""
function calc(){var gs=document.getElementById('groups').value.trim().split(/\n+/)
  .map(function(l){return l.split(/[\s,、\t]+/).map(parseFloat).filter(isFinite);})
  .filter(function(g){return g.length>0;});
 if(gs.length<2||gs.some(function(g){return g.length<2;})){
  set('st-out','<p>2群以上、各群2件以上を入れてください。</p>');return;}
 var all=[].concat.apply([],gs),N=all.length,gm=mean(all);
 var ssb=0,ssw=0;
 gs.forEach(function(g){var m=mean(g);ssb+=g.length*(m-gm)*(m-gm);
  g.forEach(function(x){ssw+=(x-m)*(x-m);});});
 var dfb=gs.length-1,dfw=N-gs.length;
 if(ssw<=0){set('st-out','<p>群内のばらつきが0のため計算できません。</p>');return;}
 var F=(ssb/dfb)/(ssw/dfw),p=fPupper(F,dfb,dfw);
 var rows=gs.map(function(g,i){return '<tr><td>群'+(i+1)+'</td><td>'+g.length+'</td><td>'+f(mean(g),2)+'</td><td>'+f(sd(g,true),2)+'</td></tr>';}).join('');
 set('st-out','<p><strong>'+verdict(p)+'。</strong></p>'+
 '<table><tr><th>群</th><th>件数</th><th>平均</th><th>標準偏差</th></tr>'+rows+'</table>'+
 '<p>F値 '+f(F,3)+'（自由度 '+dfb+', '+dfw+'）、'+pText(p)+' ／ 効果量 η² = '+f(ssb/(ssb+ssw),3)+'</p>'+
 '<p class="st-note">有意でも「どの群同士に差があるか」までは分かりません。'+
 '群の組み合わせごとに比べる場合は、多重比較の補正（有意水準を組み合わせ数で割る等）をしてください。</p>');}
""",
 "3案以上のABテストや、店舗・曜日ごとの平均比較に使えます。1行に1群のデータを貼ってください。",
 "一元配置分散分析です。各群の分散が大きく違う場合は結果の精度が下がります。")


def register(ctx):
    sites, desc = [], {}
    for p in PAGES:
        def build(site, p=p):
            body = (
                f"<h1>{esc(p['name'])}</h1>"
                f"<p>{esc(p['intro'])}</p>"
                f"<style>{CSS}</style>"
                '<div class="st">'
                + fields(p["fields"])
                + '<div class="st-out" id="st-out" aria-live="polite"></div>'
                f"<h2>使い方</h2><p>{esc(p['howto'])}</p>"
                "<h2>出典と前提</h2>"
                f"<p>{esc(p['premise'])}</p>"
                "<p>計算はこの端末のブラウザの中だけで行い、入力値は送信しません。"
                "統計量は近似計算を含むため、研究・業務の正式な解析では専用ソフトでも確認してください。"
                "更新日: 2026年12月27日。</p>"
                "</div>"
                "<noscript><p>計算にはJavaScriptが必要です。</p></noscript>"
                "<script>" + JS_HEAD + p["calc"] + JS_TAIL + "</script>"
            )
            return {"index.html": ctx["page"](
                site, p["name"], p["blurb"], body, "", hub="work-analytics",
                full_title=f"{p['name']}｜比べて決める統計ツール | くらしデータラボ")}
        sites.append({"slug": p["slug"], "name": p["name"], "build": build, "needs": None,
                      "source": "自前の統計計算（公式と前提をページ内に表示）",
                      "licence": "前提をページ内に表示",
                      "note": "近似計算を含みます。正式な解析では専用ソフトでも確認してください。"})
        desc[p["slug"]] = (p["name"], p["blurb"])
    return sites, desc
