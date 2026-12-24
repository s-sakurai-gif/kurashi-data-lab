"""F07 宿曜 (sukuyo) + F08 タロット (tarot).

Chapter-12 text is published by fortune_common.fortune_page from
fortune_content.CONTENT.  Result explanations / card data are extracted
from that same CONTENT at build time (design F08 5-1: one source for the
table and the in-page JSON), so they cannot drift from the printed text.
"""
import json
import re

from fortune_common import fortune_page
from fortune_content import CONTENT

# ---------------------------------------------------------------- F07 sukuyo
_SHUKU = "昴畢觜参井鬼柳星張翼軫角亢氐房心尾箕斗女虚危室壁奎婁胃"


def _sukuyo_explanations():
    """27 explanations from chapter 12, keyed by the single kanji."""
    found = {}
    for m in re.finditer(r"^#### (.)宿（[^）]+）\n+(.+)$", CONTENT["sukuyo"], re.M):
        found[m.group(1)] = m.group(2).strip()
    assert set(found) == set(_SHUKU), f"sukuyo explanations: {sorted(found)}"
    return {ch: found[ch] for ch in _SHUKU}


def _faq(slug):
    """FAQPage JSON-LD from chapter 12 (F07: #### Q / F08: **Q**)."""
    text = CONTENT[slug]
    pairs = []
    if slug == "sukuyo":
        sec = text.split("### よくある質問", 1)[1].split("\n### ", 1)[0]
        for m in re.finditer(r"^#### (.+)\n+(.+)$", sec, re.M):
            pairs.append((m.group(1).strip(), m.group(2).strip()))
    else:
        sec = text.split("## よくある質問", 1)[1].split("\n## ", 1)[0]
        for m in re.finditer(r"^\*\*(.+)\*\*\n(.+)$", sec, re.M):
            pairs.append((m.group(1).strip(), m.group(2).strip()))
    assert pairs, slug
    return {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q,
         "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in pairs]}


_SUKUYO_FORM = """
<style>
.s-wide{min-width:42rem}
.s-wide th:first-child,.s-wide td:first-child{position:sticky;left:0;background:#fff;z-index:1}
.s-wide th:first-child{background:#f0f2f2}
</style>
<p><label for="bd">生年月日（新暦）</label><br>
<input type="date" id="bd" min="1920-01-01" max="2031-12-31">
<button type="button" id="go">本命宿を調べる</button></p>
<p class="hint">生年月日はこの端末の中だけで計算し、送信しません。</p>
<noscript><p class="hint">本命宿の計算にはJavaScriptが必要です。旧暦の月日がわかれば、下の早見表でも調べられます。</p></noscript>
"""


def _sukuyo_js():
    expl = json.dumps(_sukuyo_explanations(), ensure_ascii=False, separators=(",", ":"))
    return r"""
let LUNAR=null;
const SHUKU="昴畢觜参井鬼柳星張翼軫角亢氐房心尾箕斗女虚危室壁奎婁胃";
const M1={1:"室",2:"奎",3:"胃",4:"畢",5:"参",6:"鬼",7:"張",8:"角",9:"氐",10:"心",11:"斗",12:"虚"};
const YOMI={"昴":"ぼう","畢":"ひつ","觜":"し","参":"しん","井":"せい","鬼":"き","柳":"りゅう","星":"せい","張":"ちょう","翼":"よく","軫":"しん","角":"かく","亢":"こう","氐":"てい","房":"ぼう","心":"しん","尾":"び","箕":"き","斗":"と","女":"じょ","虚":"きょ","危":"き","室":"しつ","壁":"へき","奎":"けい","婁":"ろう","胃":"い"};
const EXPL=__EXPL__;
function daysBetween(a,b){const f=s=>{const p=s.split("-").map(Number);return Date.UTC(p[0],p[1]-1,p[2]);};
  return Math.round((f(b)-f(a))/86400000);}
function kyureki(ymd){
  let i=-1;for(let j=0;j<LUNAR.length;j++){if(LUNAR[j][0]<=ymd)i=j;else break;}
  const start=LUNAR[i][0],month=LUNAR[i][1],leap=LUNAR[i][2]===1;
  const next=i+1<LUNAR.length?LUNAR[i+1][0]:null;
  return {month:month,leap:leap,day:daysBetween(start,ymd)+1,
          monthDays:next?daysBetween(start,next):null};
}
function kyurekiStr(ymd){const k=kyureki(ymd);return (k.leap?"閏":"")+k.month+"月"+k.day+"日";}
function shukuIndex(k){return (SHUKU.indexOf(M1[k.month])+k.day-1)%27;}
function shuku(ymd){return SHUKU[shukuIndex(kyureki(ymd))]+"宿";}
function shukuInfo(ymd){
  const k=kyureki(ymd),idx=shukuIndex(k),ch=SHUKU[idx];
  return {kyureki:k,kyurekiStr:(k.leap?"閏":"")+k.month+"月"+k.day+"日",
    index:idx,number:idx+1,name:ch+"宿",yomi:YOMI[ch]+"しゅく",expl:EXPL[ch],
    leapNote:k.leap?("旧暦では閏"+k.month+"月のお生まれです。このページでは閏月を元の"
      +k.month+"月と同じ並びで数えています。閏月の扱いは流派により異なります。"):"",
    boundaryNote:(k.day===1||(k.monthDays&&k.day===k.monthDays))
      ?"旧暦の月の境目のお生まれです。暦の計算方法によって旧暦の日付が1日ずれ、宿が隣の宿になる場合があります。":""};
}
if(typeof document!=="undefined"){
  document.querySelectorAll(".twrap table").forEach(t=>{
    if(t.rows.length&&t.rows[0].cells.length>=13)t.classList.add("s-wide");});
  let lunarPromise=null;
  const loadLunar=()=>{if(!lunarPromise)lunarPromise=loadData("lunar_months.json")
    .then(d=>{LUNAR=d;}).catch(e=>{lunarPromise=null;throw e;});return lunarPromise;};
  $("go").addEventListener("click",async()=>{
    const v=$("bd").value;
    if(!v){fErr("生年月日を入れてください");return;}
    const p=parseDate(v);
    if(!p||p==="invalid"){fErr("日付を確かめてください");return;}
    if(v<"1920-01-01"||v>"2031-12-31"){
      fErr("1920年1月1日〜2031年12月31日の日付で調べられます");return;}
    $("go").disabled=true;
    try{await loadLunar();}
    catch(e){$("go").disabled=false;
      fErr("計算用のデータを読み込めませんでした。時間をおいて再度お試しください");return;}
    $("go").disabled=false;
    const r=shukuInfo(v);
    const notes=[r.leapNote,r.boundaryNote].filter(Boolean)
      .map(n=>'<p style="margin-top:.7rem">'+escH(n)+'</p>').join("");
    const copy="本命宿は"+r.name+"（"+r.yomi+"）です（旧暦"+r.kyurekiStr
      +"、27宿の"+r.number+"番目）。\n"+r.expl
      +([r.leapNote,r.boundaryNote].filter(Boolean).length
        ?"\n"+[r.leapNote,r.boundaryNote].filter(Boolean).join("\n"):"");
    fCard("旧暦 "+r.kyurekiStr,escH(r.name)+"（"+escH(r.yomi)+"）",
      "27宿のうち"+r.number+"番目","<p>"+escH(r.expl)+"</p>"+notes,copy);
  });
}
""".replace("__EXPL__", expl)


def _build_sukuyo(ctx):
    def build(site):
        jsonld = {"@graph": [
            {"@type": "WebApplication", "name": "宿曜 本命宿",
             "applicationCategory": "LifestyleApplication",
             "operatingSystem": "Web browser",
             "url": "https://kurashidatalab.com/sukuyo/"},
            _faq("sukuyo")]}
        return fortune_page(
            ctx, site,
            "宿曜の本命宿の調べ方 ― 旧暦から27宿を計算・早見表つき | くらしデータラボ",
            "生年月日を旧暦に直して、宿曜の本命宿（27宿）を計算します。旧暦の月×日の早見表と、27宿それぞれの解説つき。",
            _SUKUYO_FORM, _sukuyo_js(), jsonld=jsonld)
    return build


# ----------------------------------------------------------------- F08 tarot
_SUITS = {"ワンド": "wands", "カップ": "cups", "ソード": "swords", "ペンタクル": "pentacles"}
_RANK_ID = {"A": (1, "1"), "P": (11, "page"), "Kn": (12, "knight"),
            "Q": (13, "queen"), "K": (14, "king")}
_RANK_EN = {1: "Ace", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six",
            7: "Seven", 8: "Eight", 9: "Nine", 10: "Ten", 11: "Page",
            12: "Knight", 13: "Queen", 14: "King"}


def _tarot_data():
    """78 cards + suit/rank texts, all parsed from chapter 12."""
    text = CONTENT["tarot"]
    major_text, major_en = {}, {}
    for m in re.finditer(r"^### (\d+) ([^（]+)（([^）]+)）\n+(.+)$", text, re.M):
        major_text[int(m.group(1))] = m.group(4).strip()
        major_en[int(m.group(1))] = m.group(3).strip()
    assert len(major_text) == 22, len(major_text)

    cards = []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 4:
            continue
        num, ja, up, rev = cells
        if re.fullmatch(r"\d+", num):
            rank = int(num)
            cards.append({"id": f"major-{rank}", "arcana": "major", "suit": None,
                          "rank": rank, "ja": ja, "en": major_en[rank],
                          "up": up.split("・"), "rev": rev.split("・"),
                          "text": major_text[rank]})
        else:
            m = re.fullmatch(r"(ワンド|カップ|ソード|ペンタクル) (A|\d+|P|Kn|Q|K)", num)
            if not m:
                continue
            suit_ja, key = m.group(1), m.group(2)
            rank, suffix = _RANK_ID[key] if key in _RANK_ID else (int(key), key)
            suit = _SUITS[suit_ja]
            cards.append({"id": f"{suit}-{suffix}", "arcana": "minor", "suit": suit,
                          "rank": rank, "ja": ja,
                          "en": f"{_RANK_EN[rank]} of {suit.capitalize()}",
                          "up": up.split("・"), "rev": rev.split("・")})
    assert len(cards) == 78, len(cards)
    assert len({c["id"] for c in cards}) == 78

    suit_text = {}
    for ja, suit in _SUITS.items():
        m = re.search(r"^\*\*" + ja + r"\*\*(.+)$", text, re.M)
        assert m, ja
        suit_text[suit] = ja + m.group(1).strip()

    rank_text = {}
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 3 and re.fullmatch(r"エース（1）|\d+", cells[0]):
            rank = 1 if cells[0].startswith("エース") else int(cells[0])
            rank_text[rank] = f"{cells[0]}は「{cells[1]}」を表すとされます。"
        elif len(cells) == 3 and cells[0] in ("ペイジ", "ナイト", "クイーン", "キング"):
            rank = {"ペイジ": 11, "ナイト": 12, "クイーン": 13, "キング": 14}[cells[0]]
            rank_text[rank] = f"{cells[0]}は「{cells[1]}」で、{cells[2]}を表すとされます。"
    assert len(rank_text) == 14, sorted(rank_text)
    return cards, suit_text, rank_text


_TAROT_CSS = """
<style>
.t-frame{aspect-ratio:7/12;width:156px;margin:.4rem auto;border:2px solid var(--c,#232a5e);
 border-radius:12px;background:#fffdf5;color:var(--c,#232a5e);display:flex;flex-direction:column;
 justify-content:space-between;padding:.65rem .4rem;text-align:center;box-sizing:border-box}
.t-rev{transform:rotate(180deg)}
.t-wrap{position:relative;width:156px;margin:0 auto}
.t-revlabel{position:absolute;top:-.55rem;right:-.9rem;background:#8a2b2b;color:#fff;font-size:.8rem;
 font-weight:700;border-radius:999px;padding:.12rem .6rem;z-index:2}
.t-num{font-weight:700;letter-spacing:.12em}
.t-name{font-weight:700}
.t-art{width:92px;height:92px;margin:0 auto;background:var(--c,#232a5e)}
.t-ring{width:78px;height:78px;border-radius:50%;background:transparent;
 border:13px solid var(--c,#232a5e);box-sizing:border-box}
.t-crescent{width:86px;height:86px;border-radius:50%;background:transparent;margin:0 auto;
 box-shadow:inset -20px 10px 0 0 var(--c,#232a5e)}
.t-pips{display:flex;flex-wrap:wrap;justify-content:center;align-content:center;gap:7px;
 width:104px;min-height:92px;margin:0 auto}
.t-pip{display:block;background:var(--c)}
.t-pip-wands{width:7px;height:30px;border-radius:4px}
.t-pip-cups{width:24px;height:26px;clip-path:polygon(0 0,100% 0,78% 78%,62% 78%,62% 100%,38% 100%,38% 78%,22% 78%)}
.t-pip-swords{width:11px;height:32px;clip-path:polygon(50% 0,100% 30%,62% 100%,38% 100%,0 30%)}
.t-pip-pentacles{width:24px;height:24px;border-radius:50%;background:transparent;
 border:4px solid var(--c);box-sizing:border-box}
.t-court{font-size:1.7rem;font-weight:800;line-height:1.1}
.t-back{aspect-ratio:7/12;width:156px;margin:.4rem auto;border:2px solid #e8c87a;border-radius:12px;
 background:repeating-linear-gradient(45deg,#232a5e 0 10px,#3d2c5e 10px 20px,#8a6d1f 20px 22px);
 animation:tflip .4s ease}
@keyframes tflip{from{transform:rotateY(90deg)}to{transform:rotateY(0)}}
@media (prefers-reduced-motion:reduce){.t-back{animation:none}}
.t-kw{font-size:1.08rem;font-weight:700;text-align:center}
.t-opp{color:#6b6390;font-size:.88rem;text-align:center}
.t-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.t-filter{display:flex;flex-wrap:wrap;gap:.4rem;margin:.6rem 0}
.t-filter button{min-height:40px;padding:.35rem .9rem}
.t-filter button[aria-pressed="true"]{background:#232a5e;color:#fff;border-color:#232a5e}
.t-list table{font-size:.88rem}
.t-list td,.t-list th{padding:.4rem .45rem}
#draw{min-height:48px}
</style>
"""


def _tarot_form(cards):
    data = json.dumps(cards, ensure_ascii=False, separators=(",", ":"))
    assert "</script" not in data
    return _TAROT_CSS + """
<p class="hint">気になることを思い浮かべてから、ボタンを押してください。この端末の中で1枚を選びます。</p>
<p><button type="button" id="draw">1枚引く</button></p>
<noscript><p class="hint">1枚引きにはJavaScriptが必要です。カードの意味は下の一覧で読めます。</p></noscript>
<script type="application/json" id="tarot-data">__DATA__</script>
""".replace("__DATA__", data)


def _tarot_js(suit_text, rank_text):
    suit = json.dumps(suit_text, ensure_ascii=False, separators=(",", ":"))
    rank = json.dumps(rank_text, ensure_ascii=False, separators=(",", ":"))
    js = r"""
let CARDS=[];
const SUIT_TEXT=__SUIT__;
const RANK_TEXT=__RANK__;
const SUIT_JA={wands:"ワンド",cups:"カップ",swords:"ソード",pentacles:"ペンタクル"};
const SUIT_COLOR={wands:"#b03a1e",cups:"#1d4e89",swords:"#45586b",pentacles:"#7a5c00"};
const ROMAN=["0","I","II","III","IV","V","VI","VII","VIII","IX","X","XI","XII","XIII","XIV","XV","XVI","XVII","XVIII","XIX","XX","XXI"];
const SHAPES=["circle(48%)",
 "polygon(50% 0,62% 38%,100% 50%,62% 62%,50% 100%,38% 62%,0 50%,38% 38%)",
 "ellipse(34% 50% at 50% 50%)",
 "polygon(50% 0,72% 12%,92% 32%,100% 55%,88% 82%,64% 97%,36% 97%,12% 82%,0 55%,8% 32%,28% 12%)",
 "inset(6% 20% 6% 20% round 6px)",
 "polygon(50% 0,100% 38%,82% 100%,18% 100%,0 38%)",
 "polygon(50% 0,100% 50%,50% 100%,0 50%)",
 "polygon(0 30%,58% 30%,58% 2%,100% 50%,58% 98%,58% 70%,0 70%)",
 "ring",
 "polygon(50% 0,92% 100%,8% 100%)",
 "ring",
 "polygon(42% 0,58% 0,58% 16%,100% 16%,100% 32%,58% 32%,58% 80%,80% 80%,80% 100%,20% 100%,20% 80%,42% 80%,42% 32%,0 32%,0 16%,42% 16%)",
 "polygon(8% 0,92% 0,50% 100%)",
 "inset(0 32% 0 32% round 4px)",
 "polygon(14% 0,86% 0,56% 50%,86% 100%,14% 100%,44% 50%)",
 "polygon(50% 100%,63% 60%,100% 62%,70% 38%,82% 0,50% 22%,18% 0,30% 38%,0 62%,37% 60%)",
 "polygon(32% 14%,46% 0,58% 11%,68% 4%,68% 100%,32% 100%)",
 "polygon(50% 0,61% 35%,98% 35%,68% 57%,79% 91%,50% 70%,21% 91%,32% 57%,2% 35%,39% 35%)",
 "crescent",
 "polygon(50% 0,58% 22%,78% 8%,72% 32%,96% 28%,82% 46%,100% 58%,78% 64%,88% 86%,64% 76%,58% 100%,47% 79%,30% 95%,30% 70%,6% 78%,18% 56%,0 42%,22% 36%,14% 12%,36% 24%)",
 "polygon(50% 0,100% 55%,76% 55%,76% 100%,24% 100%,24% 55%,0 55%)",
 "ring"];
function drawIndex(n){
  const limit=Math.floor(0x100000000/n)*n;
  const buf=new Uint32Array(1);
  do{crypto.getRandomValues(buf);}while(buf[0]>=limit);
  return buf[0]%n;
}
function draw(){
  const i=drawIndex(78);
  const b=new Uint8Array(1);crypto.getRandomValues(b);
  return {card:CARDS[i],reversed:(b[0]&1)===1};
}
function cardText(c){return c.text||(SUIT_TEXT[c.suit]+RANK_TEXT[c.rank]);}
function rankLabel(c){
  if(c.arcana==="major")return ROMAN[c.rank];
  return {1:"A",11:"P",12:"Kn",13:"Q",14:"K"}[c.rank]||String(c.rank);
}
function cardArt(c,reversed){
  const color=c.arcana==="major"?"#232a5e":SUIT_COLOR[c.suit];
  let art;
  if(c.arcana==="major"){
    const s=SHAPES[c.rank];
    art=s==="ring"?'<div class="t-art t-ring"></div>'
      :s==="crescent"?'<div class="t-crescent"></div>'
      :'<div class="t-art" style="clip-path:'+s+'"></div>';
  }else if(c.rank<=10){
    art='<div class="t-pips">'+('<span class="t-pip t-pip-'+c.suit+'"></span>').repeat(c.rank)+'</div>';
  }else{
    art='<div class="t-pips"><span class="t-pip t-pip-'+c.suit+'"></span>'
      +'<div class="t-court">'+rankLabel(c)+'</div></div>';
  }
  return '<div class="t-wrap" style="--c:'+color+'">'
    +(reversed?'<span class="t-revlabel">逆位置</span>':'')
    +'<div class="t-frame'+(reversed?' t-rev':'')+'" aria-hidden="true">'
    +'<div class="t-num">'+escH(rankLabel(c))+'</div>'+art
    +'<div class="t-name">'+escH(c.ja)+'</div></div></div>';
}
if(typeof document!=="undefined"){
  const btn=$("draw");
  try{CARDS=JSON.parse($("tarot-data").textContent);}catch(e){CARDS=[];}
  const counts={major:0,wands:0,cups:0,swords:0,pentacles:0};
  CARDS.forEach(c=>{counts[c.arcana==="major"?"major":c.suit]++;});
  const dataOk=CARDS.length===78&&counts.major===22&&counts.wands===14
    &&counts.cups===14&&counts.swords===14&&counts.pentacles===14
    &&new Set(CARDS.map(c=>c.id)).size===78;
  const cryptoOk=typeof crypto!=="undefined"&&typeof crypto.getRandomValues==="function";
  // 一覧表: 行アンカー・caption・絞り込みを付ける(表そのものは12章の静的HTML)
  document.querySelectorAll(".twrap table").forEach(t=>{
    if(t.rows.length!==79)return;
    t.closest(".twrap").classList.add("t-list");
    const cap=document.createElement("caption");
    cap.textContent="タロット78枚の正位置・逆位置のキーワード一覧";
    t.insertBefore(cap,t.firstChild);
    for(let i=1;i<t.rows.length;i++)t.rows[i].id="card-"+CARDS[i-1].id;
    const bar=document.createElement("div");bar.className="t-filter";
    bar.setAttribute("role","group");bar.setAttribute("aria-label","一覧表の絞り込み");
    const empty=document.createElement("p");empty.textContent="該当するカードはありません";
    empty.hidden=true;
    [["all","すべて"],["major","大アルカナ"],["wands","ワンド"],["cups","カップ"],
     ["swords","ソード"],["pentacles","ペンタクル"]].forEach(([key,label])=>{
      const b=document.createElement("button");b.type="button";b.textContent=label;
      b.setAttribute("aria-pressed",key==="all"?"true":"false");
      b.addEventListener("click",()=>{
        bar.querySelectorAll("button").forEach(x=>x.setAttribute("aria-pressed","false"));
        b.setAttribute("aria-pressed","true");
        let shown=0;
        for(let i=1;i<t.rows.length;i++){
          const c=CARDS[i-1];
          const hit=key==="all"||(key==="major"?c.arcana==="major":c.suit===key);
          t.rows[i].hidden=!hit;if(hit)shown++;
        }
        empty.hidden=shown>0;
      });
      bar.appendChild(b);
    });
    t.closest(".twrap").before(bar);t.closest(".twrap").after(empty);
  });
  if(!dataOk){
    btn.disabled=true;
    fErr("カードの情報を読み込めませんでした。ページを再読み込みしてください。");
  }else if(!cryptoOk){
    btn.disabled=true;
    fErr("お使いのブラウザでは1枚引きを使えません。下の一覧表から気になるカードをお読みください。");
  }else{
    let drawn=0;
    btn.addEventListener("click",()=>{
      const r=draw(),c=r.card,rev=r.reversed;
      const show=()=>{
        btn.disabled=false;btn.textContent="もう一度引く";
        const kw=(rev?c.rev:c.up).join("・"),opp=(rev?c.up:c.rev).join("・");
        const label=c.arcana==="major"?("大アルカナ "+c.rank)
          :(SUIT_JA[c.suit]+" "+rankLabel(c));
        fCard(label,escH(c.ja),
          escH(c.en)+" ・ "+(rev?"逆位置":"正位置"),
          '<p class="t-sr">引いたカードは『'+escH(c.ja)+'』、'+(rev?"逆位置":"正位置")+'です。</p>'
          +cardArt(c,rev)
          +'<p class="t-kw">'+(rev?"逆位置":"正位置")+"："+escH(kw)+'</p>'
          +'<p class="t-opp">（参考）'+(rev?"正位置":"逆位置")+"："+escH(opp)+'</p>'
          +"<p>"+escH(cardText(c))+"</p>"
          +'<p style="text-align:center"><a href="#card-'+c.id+'">一覧表の該当行へ移動</a></p>',
          "");
      };
      drawn++;
      if(window.matchMedia("(prefers-reduced-motion: reduce)").matches){show();return;}
      btn.disabled=true;
      $("r").innerHTML='<div class="f-result"><div class="t-back" aria-hidden="true"></div></div>';
      setTimeout(show,400);
    });
  }
}
""".replace("__SUIT__", suit).replace("__RANK__", rank)
    # ページ容量上限対策: 行頭インデントだけ落とす（文字列内の空白は行頭に無い）
    return "\n".join(line.lstrip() for line in js.split("\n"))


def _build_tarot(ctx):
    cards, suit_text, rank_text = _tarot_data()

    def build(site):
        return fortune_page(
            ctx, site,
            "タロット78枚の意味一覧と1枚引き | くらしデータラボ",
            "タロットカード78枚の正位置・逆位置の意味を一覧表にまとめ、大アルカナ22枚の解説と小アルカナの読み方を載せています。1枚引きもできます。",
            _tarot_form(cards), _tarot_js(suit_text, rank_text),
            jsonld=_faq("tarot"))
    return build


def register(ctx):
    sites = [
        {"slug": "sukuyo", "name": "宿曜 本命宿", "build": _build_sukuyo(ctx),
         "needs": None,
         "source": "自前の計算（旧暦データはJPL DE421にもとづく生成データ）",
         "licence": "解説は自前作成。楽しみとして読む旨をページ内に表示",
         "note": "生年月日は送信・保存しません。閏月は元の月と同じ並びで数えます。"},
        {"slug": "tarot", "name": "タロット78枚の意味と1枚引き",
         "build": _build_tarot(ctx), "needs": None,
         "source": "自前作成のカード意味一覧（伝統的な意味の要約）",
         "licence": "カード画像は使わず図形と文字のみ。楽しみとして読む旨をページ内に表示",
         "note": "引いた結果は送信・保存しません。抽選は端末の乱数のみで行います。"},
    ]
    desc = {
        "sukuyo": ("宿曜 本命宿", "生年月日を旧暦に直して27宿の本命宿を計算・早見表つき"),
        "tarot": ("タロット78枚の意味と1枚引き",
                  "78枚の正位置・逆位置の意味一覧と、端末の中で引く1枚引き"),
    }
    return sites, desc
