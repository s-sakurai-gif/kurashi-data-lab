"""Fortune pages F03 (shichusuimei) and F04 (tenchusatsu).

Design docs: ~/workspace/fortune10/F03-shichusuimei.md / F04-tenchusatsu.md
(chapters 0-11 implemented here; chapter 12 text is rendered automatically
by fortune_common.fortune_page from fortune_content.py).
Birth dates are computed in the browser only; nothing is sent or stored.
"""
from fortune_common import fortune_page

# ---------------------------------------------------------------- F03 ----
F03_TITLE = "四柱推命の命式計算（年柱・月柱・日柱）と節入り早見表 | くらしデータラボ"
F03_DESC = "生年月日から四柱推命の年柱・月柱・日柱を計算します。立春と節入りの日時の早見表、日干10種の解説つき。"
F03_FORM = (
    '<form onsubmit="calcF03();return false;">'
    '<p><label for="bd">生年月日</label> '
    '<input type="date" id="bd" min="1920-01-01" max="2031-12-31"> '
    '<button type="submit">命式を出す</button></p>'
    '<p class="hint">生年月日はこの端末の中だけで計算し、送信しません。</p>'
    "</form>"
)
F03_JS = r"""
// === F03 JS START ===
const GAN = "甲乙丙丁戊己庚辛壬癸", ZHI = "子丑寅卯辰巳午未申酉戌亥";
const KANSHI = Array.from({length: 60}, (_, i) => GAN[i % 10] + ZHI[i % 12]);
const mod = (a, n) => ((a % n) + n) % n;
const GAN_YOMI = ["きのえ","きのと","ひのえ","ひのと","つちのえ","つちのと","かのえ","かのと","みずのえ","みずのと"];
const ZHI_YOMI = ["ね","うし","とら","う","たつ","み","うま","ひつじ","さる","とり","いぬ","い"];
const GOGYO = "木木火火土土金金水水";
const SETSU = {315:2, 345:3, 15:4, 45:5, 75:6, 105:7, 135:8, 165:9, 195:10, 225:11, 255:0, 285:1};
const SETSU_NAME = {315:"立春", 345:"啓蟄", 15:"清明", 45:"立夏", 75:"芒種", 105:"小暑", 135:"立秋", 165:"白露", 195:"寒露", 225:"立冬", 255:"大雪", 285:"小寒"};
let sekki = null, SETSU_LIST = [];
function setSekki(d) { sekki = d; SETSU_LIST = sekki.filter(([t, l]) => l in SETSU); }
function daysFrom2000(ymd) { const [y, m, d] = ymd.split("-").map(Number);
  return Math.round((Date.UTC(y, m - 1, d) - Date.UTC(2000, 0, 1)) / 86400000); }
function dayIdx(ymd) { return mod(daysFrom2000(ymd) + 54, 60); }
function dayPillar(ymd) { return KANSHI[dayIdx(ymd)]; }
function setsuMonth(ymd) {
  let i = -1; for (let j = 0; j < SETSU_LIST.length; j++) { if (SETSU_LIST[j][0].slice(0, 10) <= ymd) i = j; else break; }
  return { br: SETSU[SETSU_LIST[i][1]], at: SETSU_LIST[i][0], lon: SETSU_LIST[i][1] };
}
function risshun(y) { return sekki.find(([t, l]) => l === 315 && t.startsWith(String(y)))[0]; }
function meishikiYear(ymd) { const y = +ymd.slice(0, 4); return ymd >= risshun(y).slice(0, 10) ? y : y - 1; }
function yearPillar(ymd) { return KANSHI[mod(meishikiYear(ymd) - 4, 60)]; }
function monthPillar(ymd) {
  const { br } = setsuMonth(ymd), y = meishikiYear(ymd);
  const ganTora = (mod(y - 4, 10) % 5 * 2 + 2) % 10;
  const k = mod(br - 2, 12);
  return GAN[(ganTora + k) % 10] + ZHI[br];
}
function prevDay(ymd) { const [y, m, d] = ymd.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d) - 86400000).toISOString().slice(0, 10); }
function pillarYomi(p) { return GAN_YOMI[GAN.indexOf(p[0])] + ZHI_YOMI[ZHI.indexOf(p[1])]; }
function ganInfo(g) { const i = GAN.indexOf(g);
  return g + "（" + GAN_YOMI[i] + "・" + (i % 2 === 0 ? "陽" : "陰") + "の" + GOGYO[i] + "）"; }
const NIKKAN_TEXT = {
"甲": "まっすぐ空へ伸びる大樹にたとえられる日干です。目標を決めると上へ上へと伸びていこうとする向上心があり、筋の通らないことを嫌う実直さを持つとされます。周りから頼られ、まとめ役を任されやすい一方で、途中で向きを変えるのは得意でなく、方針転換には時間がかかることもあるといわれます。根を張るように、長く続ける物事で持ち味が出やすいと考えられています。",
"乙": "草花やつる草にたとえられる日干です。しなやかで、まわりの環境に合わせて形を変えながら伸びていく粘り強さがあるとされます。人と協力するのが上手で、誰かと組むことで力を発揮しやすいと考えられています。一見やわらかな印象でも、踏まれてもまた起き上がる芯の強さを持つといわれ、細やかな気配りや美しいものへの感覚が評価されやすいとされます。",
"丙": "空に輝く太陽にたとえられる日干です。明るく開放的で、その場を温める存在感があるとされます。分け隔てなく人と接し、隠しごとの少ないまっすぐな性質と考えられています。気持ちが表に出やすく、熱中すると勢いよく進む一方、気が乗らないと切り替えも早いといわれます。人前に立つ役回りや、周りを元気づける場面で持ち味が生きやすいとされます。",
"丁": "ろうそくの灯や焚き火にたとえられる日干です。静かに燃える炎のように、内側に強い情熱を秘めているとされます。身近な人を照らす細やかな優しさと、一つのことを深く掘り下げる集中力を持つと考えられています。感受性が豊かなぶん、気分の波が出やすい面もあるといわれます。暗い場所でこそ灯りが目立つように、困っている人を支える場面で力を発揮しやすいとされます。",
"戊": "どっしりとそびえる山にたとえられる日干です。物事に動じにくく、包容力があり、周りに安心感を与える人物像とされます。信用を大切にし、引き受けたことを最後まで抱える責任感を持つと考えられています。腰が重く、変化に慎重になりすぎる面が出ることもあるといわれます。時間をかけて信頼を積み上げる仕事や、人が集まる場の土台役で持ち味が出やすいとされます。",
"己": "作物を育てる田畑の土にたとえられる日干です。人や物事を受け入れて育てる面倒見のよさがあるとされます。現実的で、手堅く物事を進める堅実さを持つと考えられています。多くを受け止めるぶん、考えごとを一人で抱え込みやすい面もあるといわれます。教える、育てる、整えるといった役回りで力が生きやすく、身近な人からの信頼が厚くなりやすいとされます。",
"庚": "鍛えられる前の鉄や刀剣にたとえられる日干です。決断が早く、白黒をはっきりさせたい潔さがあるとされます。困難にぶつかるほど鍛えられて強くなる性質と考えられ、義理堅さや仲間への面倒見のよさも特徴に挙げられます。言葉や態度がまっすぐすぎて、角が立つ場面もあるといわれます。立て直しや改革のように、思い切りが求められる場面で頼られやすいとされます。",
"辛": "磨かれた宝石や貴金属にたとえられる日干です。繊細で美意識が高く、品のよさを大切にする人物像とされます。自分の価値観をしっかり持ち、雑な扱いを好まない面があると考えられています。傷つきやすさを内に抱えることもあるといわれますが、磨かれるほど光る石のように、経験を重ねて洗練されていくとされます。細部の仕上げや質の高さが問われる仕事に向くといわれます。",
"壬": "大河や海にたとえられる日干です。スケールの大きな発想を持ち、自由に流れる水のように一か所にとどまらない行動力があるとされます。知りたいことへの好奇心が旺盛で、新しい環境にもなじみやすいと考えられています。勢いがつくと周りを巻き込みながら進む一方、気ままに見られることもあるといわれます。広い世界を相手にする仕事や、移動の多い暮らし方と相性がよいとされます。",
"癸": "雨や霧、草木をうるおす露にたとえられる日干です。物静かで、周りをよく観察する知性があるとされます。相手の気持ちを察する力が強く、目立たないところで人を支える役回りに向くと考えられています。慎重さが行きすぎて、あれこれ考えすぎてしまう面もあるといわれます。地面にしみ込む雨のように、時間をかけて周囲に影響を与えていくタイプとされます。"
};
function meishiki(ymd) {
  const yp = yearPillar(ymd), mp = monthPillar(ymd), dp = dayPillar(ymd);
  const my = meishikiYear(ymd), s = setsuMonth(ymd);
  const rt = risshun(my);
  const basis = [
    my + "年の立春は" + (+rt.slice(5, 7)) + "月" + (+rt.slice(8, 10)) + "日" + rt.slice(11, 13) + "時" + rt.slice(14, 16) + "分です。",
    "この日は" + SETSU_NAME[s.lon] + "（" + (+s.at.slice(5, 7)) + "月" + (+s.at.slice(8, 10)) + "日 " + s.at.slice(11, 16) + "）の後の" + ZHI[s.br] + "月です。"
  ];
  let note = "";
  if (s.at.slice(0, 10) === ymd) {
    const prev = prevDay(ymd), hhmm = s.at.slice(11, 16);
    note = "この日は" + SETSU_NAME[s.lon] + "（" + hhmm + "）の節入り日です。"
      + hhmm + "より前に生まれた方の月柱は" + monthPillar(prev) + "、"
      + hhmm + "以降に生まれた方は" + mp + "です。"
      + "このページでは節入りの当日を、時刻にかかわらず節入り後として表示しています。";
    if (s.lon === 315) {
      note += "年柱も、" + hhmm + "より前なら" + yearPillar(prev) + "、以降なら" + yp + "です。";
    }
  }
  return { yp, mp, dp, nikkan: dp[0], basis, note };
}
let sekkiPromise = null;
async function calcF03() {
  const v = $("bd").value;
  if (!v) { fErr("生年月日を入れてください"); return; }
  const p = parseDate(v);
  if (!p || p === "invalid") { fErr("日付を確かめてください"); return; }
  if (v < "1920-01-01" || v > "2031-12-31") {
    fErr("1920年1月1日〜2031年12月31日の日付で計算できます"); return;
  }
  try {
    if (!sekkiPromise) sekkiPromise = loadData("sekki.json");
    setSekki(await sekkiPromise);
  } catch (e) {
    sekkiPromise = null;
    fErr("計算用のデータを読み込めませんでした。時間をおいて再度お試しください"); return;
  }
  const r = meishiki(v);
  const col = (label, p) =>
    '<span style="display:inline-block;margin:0 .55rem;vertical-align:top">'
    + '<span style="display:block;font-size:.85rem;font-weight:400;color:#8a6d1f;letter-spacing:.2em">' + label + "</span>"
    + p + '<span style="display:block;font-size:.9rem;font-weight:400;color:#5b4a8a">' + pillarYomi(p) + "</span></span>";
  const row = (label, p) => {
    const i = GAN.indexOf(p[0]);
    return "<tr><td>" + label + "</td><td><strong>" + p + "</strong></td><td>" + pillarYomi(p)
      + "</td><td>" + p[0] + "＝" + (i % 2 === 0 ? "陽" : "陰") + "の" + GOGYO[i] + "</td></tr>";
  };
  const detail =
    '<div class="twrap"><table><tr><th>柱</th><th>干支</th><th>読み</th><th>天干の五行と陰陽</th></tr>'
    + row("年柱", r.yp) + row("月柱", r.mp) + row("日柱", r.dp) + "</table></div>"
    + "<p><strong>日干 " + escH(ganInfo(r.nikkan)) + "</strong></p>"
    + "<p>" + escH(NIKKAN_TEXT[r.nikkan]) + "</p>"
    + "<p>" + escH(r.basis[0]) + "<br>" + escH(r.basis[1]) + "</p>"
    + (r.note
      ? '<p style="background:#fff6d8;border:1px solid #e8c87a;border-radius:8px;padding:.7rem .9rem">！ '
        + escH(r.note) + "</p>"
      : "");
  const copy = "四柱推命 命式\n"
    + "年柱：" + r.yp + "（" + pillarYomi(r.yp) + "）\n"
    + "月柱：" + r.mp + "（" + pillarYomi(r.mp) + "）\n"
    + "日柱：" + r.dp + "（" + pillarYomi(r.dp) + "）\n"
    + "日干：" + ganInfo(r.nikkan) + "\n"
    + NIKKAN_TEXT[r.nikkan] + "\n"
    + r.basis[0] + "\n" + r.basis[1]
    + (r.note ? "\n" + r.note : "");
  fCard("四柱推命 命式", col("年柱", r.yp) + col("月柱", r.mp) + col("日柱", r.dp),
        "日干は " + escH(ganInfo(r.nikkan)), detail, copy);
}
// === F03 JS END ===
"""

# ---------------------------------------------------------------- F04 ----
F04_TITLE = "天中殺の調べ方と早見表（算命学）― 6グループと年・月の時期 | くらしデータラボ"
F04_DESC = "生年月日から算命学の天中殺（子丑・寅卯・辰巳・午未・申酉・戌亥）を計算。60干支の早見表と、天中殺にあたる年・月の一覧つき。"
F04_FORM = (
    '<form onsubmit="calcF04();return false;">'
    '<p><label for="bd">生年月日</label> '
    '<input type="date" id="bd" min="1900-01-01" max="2100-12-31"> '
    '<button type="submit">天中殺を調べる</button></p>'
    '<p class="hint">生年月日はこの端末の中だけで計算し、送信しません。</p>'
    "</form>"
)
F04_JS = r"""
// === F04 JS START ===
const GAN = "甲乙丙丁戊己庚辛壬癸", ZHI = "子丑寅卯辰巳午未申酉戌亥";
const KANSHI = Array.from({length: 60}, (_, i) => GAN[i % 10] + ZHI[i % 12]);
const mod = (a, n) => ((a % n) + n) % n;
const GAN_YOMI = ["きのえ","きのと","ひのえ","ひのと","つちのえ","つちのと","かのえ","かのと","みずのえ","みずのと"];
const ZHI_YOMI = ["ね","うし","とら","う","たつ","み","うま","ひつじ","さる","とり","いぬ","い"];
const TENCHU = ["戌亥", "申酉", "午未", "辰巳", "寅卯", "子丑"];
function daysFrom2000(ymd) { const [y, m, d] = ymd.split("-").map(Number);
  return Math.round((Date.UTC(y, m - 1, d) - Date.UTC(2000, 0, 1)) / 86400000); }
function dayIdx(ymd) { return mod(daysFrom2000(ymd) + 54, 60); }
function dayPillar(ymd) { return KANSHI[dayIdx(ymd)]; }
function jun(ymd) { return KANSHI[Math.floor(dayIdx(ymd) / 10) * 10] + "旬"; }
function tenchusatsu(ymd) { return TENCHU[Math.floor(dayIdx(ymd) / 10)]; }
function pillarYomi(p) { return GAN_YOMI[GAN.indexOf(p[0])] + ZHI_YOMI[ZHI.indexOf(p[1])]; }
const GROUP_TEXT = {
"子丑": ["子丑天中殺（甲寅旬の生まれ）", "十二支の始まりにあたる子と丑が欠けるグループで、親や目上から受け継ぐものに頼らず、自分の代で道を切りひらく「初代」の役回りを持つとされます。若いころは手探りでも、年齢を重ねるほど地に足がつき、晩年に向けて安定していく流れが語られることが多いグループです。人の世話をよく焼き、仲間の中で信頼を集めやすいともいわれます。天中殺の年は子年・丑年で、たとえば2020年・2021年、2032年・2033年がこれにあたります。"],
"寅卯": ["寅卯天中殺（甲辰旬の生まれ）", "寅と卯は季節では春、方位では東にあたり、物事が芽を出して動き始める時期を表すとされます。このグループは、現実をしっかり見て、自分の力で生活の土台を固めていこうとする堅実さを持つとされます。決めたことは粘り強くやり抜くと考えられ、手に職をつけるなど、目に見える形で積み上げる生き方と相性がよいといわれます。天中殺の年は寅年・卯年で、たとえば2022年・2023年、2034年・2035年がこれにあたります。"],
"辰巳": ["辰巳天中殺（甲午旬の生まれ）", "辰と巳は春から夏へ移る境目にあたります。このグループは、型にはまらない発想を持ち、平穏な場面より変化の多い場面でかえって力が出るとされます。周囲から見ると思いがけない道を選ぶこともあるといわれますが、それが独自の持ち味として評価されやすいとも語られます。浮き沈みを経験に変えていく粘り強さが特徴に挙げられます。天中殺の年は辰年・巳年で、たとえば2024年・2025年、2036年・2037年がこれにあたります。"],
"午未": ["午未天中殺（甲申旬の生まれ）", "午と未は夏の盛り、方位では南にあたり、もっとも陽の気が強い位置とされます。このグループは、若いうちから自分の足で立とうとする自立心と、前向きに物事を進める明るさを持つとされます。人の期待に応えようと頑張りすぎる面があるともいわれ、ペース配分を意識すると持ち味が生きると考えられています。天中殺の年は午年・未年で、たとえば2026年・2027年、2038年・2039年がこれにあたります。"],
"申酉": ["申酉天中殺（甲戌旬の生まれ）", "申と酉は秋、方位では西にあたり、実りを収める時期を表すとされます。このグループは、行動力があってフットワークが軽く、同時にいくつもの物事を進められる器用さを持つとされます。友人や仕事仲間など横のつながりを大切にし、人との縁から活躍の場が広がりやすいといわれます。忙しくなりすぎないよう、休む時間を意識的に取るとよいと語られます。天中殺の年は申年・酉年で、たとえば2028年・2029年、2040年・2041年がこれにあたります。"],
"戌亥": ["戌亥天中殺（甲子旬の生まれ）", "戌と亥は十二支の最後にあたり、一つの巡りを締めくくる位置とされます。このグループは、目に見える損得よりも理想や心の充実を大切にし、自分の信じる道を貫こうとする精神性の高さを持つとされます。学問・芸術・思想など、形のないものを深める分野と縁があるといわれます。現実的な段取りを周りと分担すると力を発揮しやすいと考えられています。天中殺の年は戌年・亥年で、たとえば2030年・2031年、2042年・2043年がこれにあたります。"]
};
function yearZhi(y) { return ZHI[mod(y - 4, 12)]; }
function tenchuYears(todayYmd, group) {
  const Y = +todayYmd.slice(0, 4);
  const preRisshun = todayYmd.slice(5) < "02-04";
  let now = null;
  if (preRisshun && group.includes(yearZhi(Y - 1))) now = Y - 1;
  const years = [];
  for (let y = Y; years.length < 6; y++) {
    if (!group.includes(yearZhi(y))) continue;
    if (y === Y && preRisshun) years.push({ y, badge: false, label: y + "年（2月4日ごろから）" });
    else years.push({ y, badge: y === Y, label: y + "年（立春〜翌年の節分）" });
  }
  return { now, years };
}
const MONTH_START = { "子":"12月7日", "丑":"1月5日", "寅":"2月4日", "卯":"3月6日", "辰":"4月5日", "巳":"5月6日",
                      "午":"6月6日", "未":"7月7日", "申":"8月8日", "酉":"9月8日", "戌":"10月8日", "亥":"11月8日" };
function tenchuMonths(group) {
  return [...group].map(z => {
    const next = ZHI[(ZHI.indexOf(z) + 1) % 12];
    return { z, label: z + "月（" + MONTH_START[z] + "ごろ〜" + MONTH_START[next] + "ごろ）" };
  });
}
function tenchuResult(ymd, todayYmd) {
  const idx = dayIdx(ymd), group = tenchusatsu(ymd);
  let note = "";
  if (idx % 10 === 9) {
    const next = TENCHU[Math.floor(mod(idx + 1, 60) / 10)];
    note = "23時以降の生まれで、23時を翌日の始まりとする流派では、一つ先の旬（" + next + "天中殺）になります。";
  }
  return { dp: dayPillar(ymd), num: idx + 1, jun: jun(ymd), group, note,
           years: tenchuYears(todayYmd, group), months: tenchuMonths(group) };
}
function calcF04() {
  const v = $("bd").value;
  if (!v) { fErr("生年月日を入れてください"); return; }
  const p = parseDate(v);
  if (!p || p === "invalid") { fErr("日付を確かめてください"); return; }
  if (v < "1900-01-01" || v > "2100-12-31") {
    fErr("1900年1月1日〜2100年12月31日の日付で調べられます"); return;
  }
  const now = new Date();
  const today = now.getFullYear() + "-" + String(now.getMonth() + 1).padStart(2, "0")
              + "-" + String(now.getDate()).padStart(2, "0");
  const r = tenchuResult(v, today);
  const chip = (label, badge) =>
    '<span style="display:inline-block;background:#e3f0ee;color:#175e57;border:1px solid #7fb8b0;'
    + 'border-radius:999px;padding:.25rem .8rem;margin:.15rem .1rem">' + escH(label)
    + (badge ? ' <strong style="background:#175e57;color:#fff;border-radius:999px;padding:0 .5rem">今年</strong>' : "")
    + "</span>";
  const yearsHtml = (r.years.now !== null ? chip("いま（" + r.years.now + "年の立春から）", false) : "")
    + r.years.years.map(x => chip(x.label, x.badge)).join("");
  const hasBadge = r.years.years.some(x => x.badge);
  const detail =
    "<p><strong>" + escH(GROUP_TEXT[r.group][0]) + "</strong></p>"
    + "<p>" + escH(GROUP_TEXT[r.group][1]) + "</p>"
    + "<p><strong>天中殺の年</strong>（各年の立春（2月4日ごろ）から翌年の節分まで）<br>" + yearsHtml + "</p>"
    + (hasBadge ? "<p>過ごし方は下の「天中殺の時期の過ごし方」をご覧ください。</p>" : "")
    + "<p><strong>天中殺の月</strong>（節入りで区切る節月。年ごとに1日前後ずれることがあります）<br>"
    + r.months.map(m => escH(m.label)).join("<br>") + "</p>"
    + (r.note
      ? '<p style="background:#e3f0ee;border:1px solid #7fb8b0;border-radius:8px;padding:.7rem .9rem">'
        + escH(r.note) + "</p>"
      : "")
    + "<p>天中殺は、新しく大きく始めるより整えることに向く時期とされる考え方です。過度に心配する必要はありません。</p>";
  const copy = r.group + "天中殺\n"
    + "日柱：" + r.dp + "（" + pillarYomi(r.dp) + "）・60干支の" + r.num + "番・" + r.jun + "\n"
    + GROUP_TEXT[r.group][1] + "\n"
    + "天中殺の年：" + (r.years.now !== null ? "いま（" + r.years.now + "年の立春から）、" : "")
    + r.years.years.map(x => x.label + (x.badge ? "（今年）" : "")).join("、")
    + "（各年の立春（2月4日ごろ）から翌年の節分まで）\n"
    + "天中殺の月：" + r.months.map(m => m.label).join("、")
    + (r.note ? "\n" + r.note : "");
  fCard("算命学 天中殺", escH(r.group) + "天中殺",
        "日柱 " + escH(r.dp) + "（" + escH(pillarYomi(r.dp)) + "）・60干支の" + r.num + "番・" + escH(r.jun),
        detail, copy);
}
// === F04 JS END ===
"""


def register(ctx):
    def build_f03(site):
        return fortune_page(ctx, site, F03_TITLE, F03_DESC, F03_FORM, F03_JS)

    def build_f04(site):
        return fortune_page(ctx, site, F04_TITLE, F04_DESC, F04_FORM, F04_JS)

    sites = [
        {
            "slug": "shichusuimei",
            "name": "四柱推命 命式（年柱・月柱・日柱）",
            "build": build_f03,
            "needs": None,
            "source": "節入り時刻はNASA JPL DE421から算出した静的データ（/fortune-data/sekki.json）",
            "licence": "解説文は自社作成",
            "note": "生年月日はブラウザ内で計算し送信・保存しない。時柱は扱わない",
        },
        {
            "slug": "tenchusatsu",
            "name": "天中殺（算命学）",
            "build": build_f04,
            "needs": None,
            "source": "日柱の干支計算（データファイルなし）",
            "licence": "解説文は自社作成",
            "note": "生年月日はブラウザ内で計算し送信・保存しない",
        },
    ]
    desc = {
        "shichusuimei": (
            "四柱推命 命式（年柱・月柱・日柱）",
            "生年月日から年柱・月柱・日柱を計算し、日干の解説と立春・節入りの早見表を表示します。",
        ),
        "tenchusatsu": (
            "天中殺（算命学）",
            "生年月日から天中殺のグループと、該当する年・月の一覧を表示します。",
        ),
    }
    return sites, desc
