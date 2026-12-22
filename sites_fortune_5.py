"""Fortune pages F09 yakudoshi / F10 birth-moon.

Chapter-12 copy lives in fortune_content.CONTENT and is rendered by
fortune_common.fortune_page; this module only supplies the tool form + JS.
Birth dates are computed in the browser only (never sent or stored).
"""
from fortune_common import fortune_page

# ---------------------------------------------------------------- F09 厄年
JS_YAKUDOSHI = r"""
const STARS=['','一白水星','二黒土星','三碧木星','四緑木星','五黄土星','六白金星','七赤金星','八白土星','九紫火星'];
const YAKU_TEXT={
 '前厄':'本厄の前の年で、厄年の入口にあたるとされます。生活や体調の小さな変化に気づき始める時期と受け止め、本厄に向けて心の準備をする年と考えられてきました。伝統的には、新しいことを控えめにして足元を固める過ごし方がよいとされます。一方で、前厄そのものを気にしすぎる必要はないという考え方もあり、普段どおりに過ごす人も多くいます。',
 '本厄':'厄年の中心となる年です。昔から、社会での役割や家庭の状況が大きく変わりやすい年齢と重なることから、慎重に過ごす年とされてきました。とくに男性の42歳と女性の33歳は「大厄（たいやく）」と呼ばれ、とりわけ注意を払う年と言い伝えられています。何かを始めてはいけない年という意味ではなく、身の回りを点検する節目と捉える考え方が一般的です。',
 '後厄':'本厄の次の年で、厄年の締めくくりにあたるとされます。本厄の間に気を配ってきたことを少しずつ緩め、普段の暮らしに戻していく年と考えられてきました。伝統的には、気持ちを切り替えつつも、油断せずに過ごすのがよいとされます。後厄が明けると、次の厄年までは長い間があくため、新しい計画を考え始める人もいます。',
 'なし':'調べた年は、このページの数え方では厄年に当たりません。結果には、次に厄年が来る年と区分を表示しています。数え方の違いによっては前後の年が厄年とされることもあるため、気になる方は上の「このページの数え方」と、下の「数え方の違い」をあわせてご覧ください。厄年でない年も、季節の行事や記念日を節目に暮らしを見直すことはよい習慣とされます。',
 '八方塞がり':'九星気学で、自分の本命星がその年の九星盤の中央（中宮）に入る年です。中央に入った星は八方を他の星に囲まれることから、どの方角にも動きにくい年回りとされ、この名で呼ばれます。大きな方位の移動や新規の事を急がず、身の回りを整えることに向く年とされます。厄年と同じ年に重なることもありますが、両者は別の考え方にもとづくものです。',
 '八方塞がりなし':'調べた年は、本命星が中宮に入る年ではありません。八方塞がりは9年に1度の周期でめぐるため、結果には次に当たる年を表示しています。なお九星気学では、八方塞がり以外にも、本命星が盤上のどこに位置するかでその年の運気の流れをみる考え方があり、その読み方は流派により異なります。このページでは八方塞がりかどうかの判定だけを扱います。'
};
const kazoe=(birthYear,y)=>y-birthYear+1;
function yakudoshi(birthYear,y,sex){
  const k=kazoe(birthYear,y);
  const hon=sex==='男'?[25,42,61]:[19,33,37,61];
  for(const h of hon){
    if(k===h)return '本厄';
    if(k===h-1)return '前厄';
    if(k===h+1)return '後厄';
  }
  return '';
}
const honmeiNum=y=>((11-y%9)%9)||9;
const honmeiName=y=>STARS[honmeiNum(y)];
function risshunEntry(sekki,y){
  const e=sekki.find(x=>x[1]===315&&x[0].startsWith(String(y)));
  return e?e[0]:null;
}
function kyuseiYear(ymd,sekki){
  const y=+ymd.slice(0,4),r=risshunEntry(sekki,y);
  return (r&&ymd>=r.slice(0,10))?y:y-1;
}
const happo=(birthYearKyusei,y)=>honmeiNum(y)===honmeiNum(birthYearKyusei);
function nextYakudoshi(birthYear,y,sex){
  for(let yy=y+1;yy<=y+70;yy++){
    const r=yakudoshi(birthYear,yy,sex);
    if(r)return {year:yy,kubun:r,kazoe:kazoe(birthYear,yy)};
  }
  return null;
}
function nextHappo(birthYearKyusei,y){
  for(let yy=y+1;yy<=y+9;yy++)if(happo(birthYearKyusei,yy))return yy;
  return null;
}
function computeYakudoshi(birth,sex,y,sekki,today){
  const birthYear=+birth.slice(0,4),k=kazoe(birthYear,y);
  const yaku=yakudoshi(birthYear,y,sex);
  const res={kazoe:k,yaku:yaku,nextYaku:yaku?null:nextYakudoshi(birthYear,y,sex),
             star:null,happo:null,nextHappo:null,notes:[],sekkiError:!sekki};
  if(sex==='女'&&k>=60&&k<=62)res.notes.push('61歳を厄年に含めない神社・寺院もあります。');
  if(sekki){
    const r=risshunEntry(sekki,birthYear),rDate=r?r.slice(0,10):null;
    const ky=kyuseiYear(birth,sekki);
    res.star=honmeiName(ky);res.happo=happo(ky,y);
    res.nextHappo=res.happo?null:nextHappo(ky,y);
    if(rDate&&birth<rDate){
      const alt=yakudoshi(birthYear-1,y,sex)||'厄年に当たらない';
      res.notes.unshift('立春を年の区切りとする神社・寺院では、前の年の生まれとして数えるため、厄年が1年早く来ます。その数え方では'+y+'年は'+alt+'です。'
        +'本命星は、立春前の生まれのため、'+(birthYear-1)+'年の星で計算しています。');
    }else if(rDate&&birth===rDate){
      const prevStar=honmeiName(birthYear-1),prevHappo=happo(birthYear-1,y);
      res.notes.unshift('立春の節入り（'+r.slice(11,16)+'・日本時間）より前に生まれた場合は、本命星が'+prevStar+'になり、八方塞がりの年も変わります。このページは当日生まれを立春後として計算しています。'
        +'前年の星（'+prevStar+'）では、'+y+'年は八方塞がりに'+(prevHappo?'当たります':'当たりません')+'。');
    }
    if(today&&+today.slice(0,4)===y){
      const ry=risshunEntry(sekki,y);
      if(ry&&today<ry.slice(0,10))
        res.notes.push('八方塞がりの年回りは立春で切り替わるため、今日の時点ではまだ前の年（'+(y-1)+'年）の年回りです。');
    }
  }
  const sexLabel=sex==='女'?'女性':'男性';
  res.copy=y+'年 数え年'+k+'歳 '+(yaku||'厄年に当たらない')+'／八方塞がり '
    +(res.happo===null?'判定できませんでした':res.happo?'該当':'該当なし')
    +'（'+sexLabel+'・元日区切りの数え年）';
  return res;
}
let _sekki=null;
async function runYakudoshi(){
  const v=$('bd').value;
  const sexEl=document.querySelector('input[name="sex"]:checked');
  if(!v||!sexEl){fErr('生年月日と性別を選んでください');return;}
  const p=parseDate(v);
  if(p==='invalid'){fErr('存在しない日付です。もう一度ご確認ください');return;}
  if(!p){fErr('生年月日と性別を選んでください');return;}
  if(v<'1920-01-01'||v>'2031-12-31'){fErr('1920年1月1日から2031年12月31日までの生年月日に対応しています');return;}
  const y=+$('yr').value;
  if(y<p.y){fErr('調べる年は生まれた年以降を選んでください');return;}
  if(!_sekki){try{_sekki=await loadData('sekki.json');}catch(e){_sekki=null;}}
  const now=new Date();
  const today=now.getFullYear()+'-'+String(now.getMonth()+1).padStart(2,'0')+'-'+String(now.getDate()).padStart(2,'0');
  const r=computeYakudoshi(v,sexEl.value,y,_sekki,today);
  const sexLabel=sexEl.value==='女'?'女性':'男性';
  let detail='<h3>厄年</h3><p>'+y+'年の数え年は'+r.kazoe+'歳で、'
    +(r.yaku?r.yaku+'です。':'厄年に当たりません。'
      +(r.nextYaku?'次は'+r.nextYaku.year+'年に'+r.nextYaku.kubun+'（数え年'+r.nextYaku.kazoe+'歳）です。'
                  :'この先の厄年は表示範囲を超えます。'))
    +'</p><p>'+escH(YAKU_TEXT[r.yaku||'なし'])+'</p>';
  detail+='<h3>八方塞がり</h3>';
  if(r.sekkiError){
    detail+='<p>暦のデータを読み込めませんでした。ページを再読み込みしてください。</p>';
  }else{
    detail+='<p>本命星は'+escH(r.star)+'です。'+y+'年（'+y+'年の立春から翌年の節分まで）は八方塞がりに'
      +(r.happo?'当たります。':'当たりません。次に当たるのは'+r.nextHappo+'年です。')
      +'</p><p>'+escH(YAKU_TEXT[r.happo?'八方塞がり':'八方塞がりなし'])+'</p>';
  }
  if(r.notes.length)
    detail+='<div style="border:1px solid #e8c87a;border-radius:10px;padding:.6rem .8rem;margin-top:.8rem;background:#fff8e6">'
      +r.notes.map(n=>'<p style="margin:.25rem 0">'+escH(n)+'</p>').join('')+'</div>';
  detail+='<p style="margin-top:.8rem">暦の上の習わしを計算したもので、楽しみや参考としてご覧ください。科学的な予測ではありません。</p>';
  const sub=y+'年・数え年'+r.kazoe+'歳（'+sexLabel+'）<br>八方塞がり '
    +(r.happo===null?'判定できませんでした':r.happo?'該当（本命星 '+escH(r.star)+'）':'該当なし（本命星 '+escH(r.star)+'）');
  fCard('厄年・八方塞がり',escH(r.yaku||'厄年に当たらない'),sub,detail,r.copy);
}
if(typeof document!=='undefined'&&document.getElementById('go')){
  $('yr').value=String(Math.min(2031,Math.max(2020,new Date().getFullYear())));
  $('go').addEventListener('click',runYakudoshi);
}
if(typeof module!=='undefined')module.exports={kazoe,yakudoshi,honmeiNum,honmeiName,risshunEntry,kyuseiYear,happo,nextYakudoshi,nextHappo,computeYakudoshi};
"""

FORM_YAKUDOSHI = (
    '<p><label for="bd">生年月日</label><br>'
    '<input type="date" id="bd" min="1920-01-01" max="2031-12-31"></p>'
    '<p>性別（厄年の年齢は伝統的に男女別に伝えられているため選んでください）<br>'
    '<label><input type="radio" name="sex" value="女"> 女性</label> '
    '<label><input type="radio" name="sex" value="男"> 男性</label></p>'
    '<p><label for="yr">調べる年</label><br><select id="yr">'
    + "".join(f'<option value="{y}">{y}年</option>' for y in range(2020, 2032))
    + '</select></p>'
    '<p><button type="button" id="go" style="min-height:44px;padding:.6rem 1.4rem">厄年を調べる</button></p>'
    '<p class="hint">入力した生年月日と性別は端末の中で計算し、送信・保存しません。</p>'
)

# ------------------------------------------------------------- F10 生まれた日の月
JS_BIRTH_MOON = r"""
const MIN_DATE='1920-01-01',MAX_DATE='2031-12-31';
const ms=s=>Date.UTC(+s.slice(0,4),+s.slice(5,7)-1,+s.slice(8,10),+(s.slice(11,13)||0),+(s.slice(14,16)||0));
function lastLE(arr,key,get){
  let lo=0,hi=arr.length;
  while(lo<hi){const m=(lo+hi)>>1;if(get(arr[m])<=key)lo=m+1;else hi=m;}
  return lo-1;
}
const inRange=ds=>/^\d{4}-\d{2}-\d{2}$/.test(ds)&&ds>=MIN_DATE&&ds<=MAX_DATE
  &&new Date(ms(ds)).toISOString().slice(0,10)===ds;
function round1(x){
  const q=x*4;
  if(Number.isInteger(q)&&q%2===1){const t=Math.floor(x*10);return (t%2===0?t:t+1)/10;}
  return Number(x.toFixed(1));
}
function moonAge(ds,newmoon,hm){
  hm=hm||'12:00';
  const t=ds+'T'+hm,i=lastLE(newmoon,t,x=>x);
  return round1(((ms(t)-ms(newmoon[i]))/60000)/1440);
}
const SHAPES=[[1,'新月'],[3.5,'繊月（二日月・三日月）'],[6,'三日月〜上弦前の月'],[8.5,'上弦の月'],[13.5,'十日夜〜十三夜の月'],
              [16,'満月（十五夜）'],[21,'十六夜〜更待月'],[23.5,'下弦の月'],[28.5,'有明月（二十六夜など）'],[31,'晦日の月（新月前）']];
const moonShape=age=>SHAPES.find(s=>age<s[0])[1];
const shapeIndex=age=>SHAPES.findIndex(s=>age<s[0]);
const MOON_TEXT=[
 ['月が太陽とほぼ同じ方向にあり、地球からは光っている面がほとんど見えません。昼に空にあるため、夜空に月は見当たりません。',
  '満ち欠けの始まりにあたることから、種をまく時期にたとえられ、ここに生まれた人は物事を一から始める力を持つとされます。まだ形の決まっていないものに向き合い、自分で道筋を描いていく人と読む見方があります。'],
 ['日の入りのあと、西の低い空に糸のように細い月が見えます。すぐに沈むため、見られるのは夕方の短い時間だけです。三日月は月齢2〜3ごろの月を指すのが一般的です。',
  '細い光が少しずつ太っていく姿から、伸びしろと初々しさの象徴とされます。慎重に様子を見ながらも、新しいことへの期待を胸に歩み出す人と読まれます。'],
 ['三日月より少し太くなった月が、夕方の西から南西の空に見えます。宵のうちに沈み、明るい部分の右側がふくらんで見えます。',
  '光が日ごとに増していく勢いのある時期とされ、ここに生まれた人は目標に向けてぐんぐん進む前向きさを持つと読まれます。困難があっても、成長の途中だと受け止められる人とする見方があります。'],
 ['右半分が光る半月で、夕方に南の空高くに見え、真夜中ごろに西へ沈みます。弓に弦を張ったような形から、弓張月とも呼ばれます。',
  '光と影が半分ずつになる時期であることから、決断と行動の月とされます。迷いを振り切って一歩を踏み出す強さを持ち、壁に向かっていくほど力が出る人と読まれます。'],
 ['半月よりふくらんだ月が、宵の空の高いところに明るく見えます。旧暦9月13日の十三夜は、十五夜と並ぶ月見の夜として知られています。',
  '満月を前にした、完成に近づく途中の月とされます。仕上げに向けて工夫を重ね、物事を丁寧に磨いていく人と読まれます。足りない部分にこそ美しさを見いだす感性を持つ、とする見方もあります。'],
 ['地球をはさんで太陽と反対側に月があり、丸い面全体が光って見えます。日の入りのころに東から昇り、一晩じゅう空にあって、明け方に西へ沈みます。',
  '満ち欠けの頂点にあたることから、実りと表現の時期とされます。ここに生まれた人は、気持ちを外に表し、周りを照らすような存在感を持つと読まれます。感情が豊かで、人との関わりの中で力を発揮するとも言われます。'],
 ['満月を過ぎ、右側から少しずつ欠けていく月です。月の出は毎晩およそ50分ずつ遅くなります。ためらうように遅れて昇る十六夜（いざよい）のあと、立待月・居待月・寝待月・更待月と、月の出を待つ姿勢の変化が名前になっています。',
  '満ちたものを周りに分け与える時期とされ、ここに生まれた人は、得た知恵や経験を人に伝えることに喜びを感じると読まれます。ゆとりと思いやりを持って人を支える役回りが似合う、とする見方があります。'],
 ['左半分が光る半月です。真夜中ごろに東から昇り、明け方の南の空に見えます。上弦の月とは光る側が逆になります。',
  '光と影が再び半分ずつになる時期で、見直しと切り替えの月とされます。不要なものを手放し、本当に大切なことを選び直せる人と読まれます。古い考えにとらわれず、静かに方向を変える柔軟さがあるとも言われます。'],
 ['細くなっていく月が、夜明け前の東の空に昇ります。夜が明けても空に残ることから、有明の月と呼ばれます。旧暦の26日の月は二十六夜と呼ばれ、江戸時代には月の出を待つ行事が開かれました。',
  '一巡りの終わりに近い月として、内面を見つめる時期とされます。にぎやかさより静けさを好み、物事の奥にある意味を考える思慮深い人と読まれます。'],
 ['次の新月の直前で、月は明け方の地平線近くにわずかに見えるか、ほとんど見えません。月末を表す晦日は「つごもり」とも読み、月が隠れる「月隠り（つきごもり）」がその語源とされます。',
  '終わりと始まりのあいだにある月とされます。ここに生まれた人は、目に見えないものへの感受性が強く、区切りをつけて次へ進む節目に立ち会う役回りを持つと読まれます。']
];
const jpDate=s=>+s.slice(0,4)+'年'+(+s.slice(5,7))+'月'+(+s.slice(8,10))+'日';
function computeMoon(ds,newmoon){
  const age=moonAge(ds,newmoon),shape=moonShape(age),idx=shapeIndex(age);
  const i=lastLE(newmoon,ds+'T12:00',x=>x);
  const prev=newmoon[i],next=newmoon[i+1]||null;
  const sameDay=newmoon.find(x=>x.slice(0,10)===ds)||null;
  let note='';
  if(sameDay){
    const hm=(+sameDay.slice(11,13))+':'+sameDay.slice(14,16);
    note='この日の '+hm+' が新月（朔）でした。';
    if(sameDay.slice(11,16)>'12:00')
      note+='新月の時刻が正午より後のため、この日の正午はまだ新月前の月です。';
  }
  return {age:age,ageStr:age.toFixed(1),shape:shape,index:idx,note:note,
          prev:prev,next:next,
          copy:'生まれた日の月: 月齢 '+age.toFixed(1)+'・'+shape};
}
function moonHtml(age,shape){
  const k=(1-Math.cos(2*Math.PI*age/29.53))/2;
  const waxing=age<29.53/2;
  const w=Math.max(0,Math.min(100,k*100)).toFixed(1);
  const side=waxing?'right:0;':'left:0;';
  const radius=k<0.5?'border-radius:50%;':'';
  return '<span class="f-moon" role="img" aria-label="月齢'+age.toFixed(1)+'の月。'+escH(shape)+'"'
    +' style="display:block;width:160px;height:160px">'
    +'<span class="lit" style="'+side+'width:'+w+'%;'+radius+'"></span></span>';
}
let _newmoon=null;
async function runMoon(){
  const v=$('bd').value;
  if(!v){fErr('生年月日を入れてください');return;}
  const p=parseDate(v);
  if(p==='invalid'||!p){fErr('日付を正しく入れてください');return;}
  if(!inRange(v)){fErr('1920年から2031年までの生年月日に対応しています（月のデータがある範囲です）');return;}
  if(!_newmoon){
    try{_newmoon=await loadData('newmoon.json');}
    catch(e){fErr('月のデータを読み込めませんでした。もう一度ボタンを押してください。下の表で2026・2027年の新月・満月は確かめられます');return;}
  }
  const r=computeMoon(v,_newmoon);
  let detail='';
  if(r.note)detail+='<p>'+escH(r.note)+'</p>';
  detail+='<p>前の新月 '+jpDate(r.prev)+(r.next?'／次の新月 '+jpDate(r.next):'')+'</p>';
  detail+='<p>月齢は生まれた日の正午（日本時間）の値です。生まれた時刻によって ±0.5 ほど変わります。</p>';
  detail+='<h3>空ではこう見えました</h3><p>'+escH(MOON_TEXT[r.index][0])+'</p>';
  detail+='<h3>占いではこう読まれます</h3><p>'+escH(MOON_TEXT[r.index][1])+'</p>';
  fCard('生まれた日の月',moonHtml(r.age,r.shape)+escH(r.shape),
        '月齢 '+r.ageStr+'（生まれた日の正午・日本時間）',detail,r.copy);
}
if(typeof document!=='undefined'&&document.getElementById('go'))
  $('go').addEventListener('click',runMoon);
if(typeof module!=='undefined')module.exports={ms,lastLE,inRange,round1,moonAge,moonShape,shapeIndex,computeMoon,moonHtml,SHAPES};
"""

FORM_BIRTH_MOON = (
    '<p><label for="bd">生年月日</label><br>'
    '<input type="date" id="bd" min="1920-01-01" max="2031-12-31"></p>'
    '<p><button type="button" id="go" style="min-height:44px;padding:.6rem 1.4rem">生まれた日の月を見る</button></p>'
    '<p class="hint">入力した生年月日は端末の中で計算し、送信・保存しません。</p>'
)


def _webapp(name, desc):
    return {"@type": "WebApplication", "name": name, "description": desc,
            "applicationCategory": "LifestyleApplication",
            "operatingSystem": "Web",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}


def register(ctx):
    sites, desc = [], {}

    def add(slug, name, blurb, source, note, build):
        sites.append({"slug": slug, "name": name, "build": build, "needs": None,
                      "source": source, "licence": "前提条件をページ内に表示", "note": note})
        desc[slug] = (name, blurb)

    # F09 厄年・八方塞がり早見表
    def b_yakudoshi(site):
        title = "厄年・八方塞がり早見表 2026年・2027年（数え年の計算つき） | くらしデータラボ"
        d = "生年月日から厄年（前厄・本厄・後厄）と八方塞がりを判定します。2026年・2027年の男女別早見表と、神社による数え方の違いを掲載。"
        return fortune_page(ctx, site, title, d, FORM_YAKUDOSHI, JS_YAKUDOSHI,
                            jsonld=_webapp("厄年・八方塞がり早見表", d))

    add("yakudoshi", "厄年・八方塞がり早見表",
        "生年月日から厄年（前厄・本厄・後厄）と八方塞がりを判定。2026・2027年の早見表つき",
        "天体暦（JPL DE421）から当サイトが計算した立春の時刻（sekki.json）と、数え年の厄年判定",
        "厄年は元日区切りの数え年（女性19・33・37・61歳、男性25・42・61歳が本厄）。八方塞がりは立春区切りの本命星で判定",
        b_yakudoshi)

    # F10 生まれた日の月
    def b_birth_moon(site):
        title = "生まれた日の月 月齢と月の形を調べる（2026・2027年の満月・新月一覧つき） | くらしデータラボ"
        d = "生年月日から、その日の月齢と月の形（新月・三日月・上弦・満月など）を表示。月齢と呼び名の対応表と、2026・2027年の新月・満月の日も載せています。"
        return fortune_page(ctx, site, title, d, FORM_BIRTH_MOON, JS_BIRTH_MOON,
                            jsonld=_webapp("生まれた日の月（月齢・月の形）", d))

    add("birth-moon", "生まれた日の月（月齢・月の形）",
        "生年月日からその日の月齢と月の形を表示。2026・2027年の新月・満月一覧つき",
        "天体暦（JPL DE421）から当サイトが計算した新月の時刻（newmoon.json）",
        "月齢は生まれた日の正午（日本時間）の値。月の形の区分は当サイトが月齢の範囲で決めたもの",
        b_birth_moon)

    return sites, desc
