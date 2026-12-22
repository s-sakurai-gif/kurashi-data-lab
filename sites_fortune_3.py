"""Fortune pages F05 (kichijitsu) and F06 (moon-sign).

Design docs: ~/workspace/fortune10/F05-kichijitsu.md / F06-moon-sign.md
(chapter 12 text is rendered by fortune_common.fortune_page from
fortune_content.py; only the per-result explanations are duplicated in JS).
All calculation happens in the browser; birth dates are never sent or stored.
"""
from fortune_common import fortune_page

# ---------------------------------------------------------------- F05 吉日
FORM_F05 = """
<style>
.kfilters label{display:inline-block;margin:.15rem .6rem .15rem 0}
.klegend{font-size:.85rem;margin:.6rem 0}
.klab{display:inline-block;font-size:.72rem;line-height:1.5;border-radius:4px;
 padding:0 .3rem;margin:2px 1px 0;text-align:center}
.kl-manbai{background:#f3df9e;color:#5b4300}
.kl-tensha{background:#f6c1c1;color:#7a1020;font-weight:700}
.kl-green{background:#bfe3c6;color:#14532d}
.kl-taian{background:#bfd9f6;color:#1e3a5f}
.kl-fujoju{background:transparent;color:#d8d2f0;border:1px dotted #b8b0d8}
.kcal{display:grid;grid-template-columns:repeat(7,1fr);gap:4px;margin-top:.4rem}
.kdow{text-align:center;font-weight:700;color:#cfc8ee;font-size:.85rem}
.kday{background:rgba(255,255,255,.08);color:#f5f0ff;border:1px solid rgba(255,255,255,.25);
 border-radius:8px;padding:.35rem .15rem;min-height:3.8rem;text-align:left;cursor:pointer;font:inherit}
.kday:hover{background:rgba(255,255,255,.16)}
.kday.today{outline:2px solid #e8c87a;outline-offset:1px}
.kday .dn{font-weight:700}
.kday .klab{display:block;margin:2px 0 0;padding:0 .1rem}
.kday .abbr{display:none}
.ksum{color:#e8c87a;font-weight:700;margin:.7rem 0 0}
.klist{width:100%;border-collapse:collapse;margin-top:.8rem;font-size:.92rem}
.klist td{border-bottom:1px solid rgba(255,255,255,.2);padding:.3rem .4rem;color:#f5f0ff}
@media(max-width:480px){
 .kday{min-height:3.3rem;padding:.25rem .05rem}
 .kday .full{display:none}
 .kday .abbr{display:inline}
 .kday .klab{font-size:.62rem}
}
</style>
<p>
 <button type="button" id="kprev">前の月</button>
 <label for="ky">年</label> <select id="ky"></select>
 <label for="km">月</label> <select id="km"></select>
 <button type="button" id="knext">次の月</button>
</p>
<p class="kfilters" id="kfilters">
 <label><input type="checkbox" class="kf" value="一粒万倍日" checked> 一粒万倍日</label>
 <label><input type="checkbox" class="kf" value="天赦日" checked> 天赦日</label>
 <label><input type="checkbox" class="kf" value="寅の日" checked> 寅の日</label>
 <label><input type="checkbox" class="kf" value="巳" checked> 巳の日・己巳の日</label>
 <label><input type="checkbox" class="kf" value="甲子の日" checked> 甲子の日</label>
 <label><input type="checkbox" class="kf" value="大安" checked> 大安</label>
 <label><input type="checkbox" class="kf" value="不成就日" checked> 不成就日</label>
</p>
<p>
 <label for="kdate">日付</label>
 <input type="date" id="kdate" min="1920-01-01" max="2031-12-31">
 <button type="button" id="kgo">この日を調べる</button>
</p>
<p class="hint">カレンダーの日付を押すと、その日の詳細が下に開きます。調べられるのは1920年1月1日から2031年12月31日までです。</p>
<p class="klegend">凡例:
 <span class="klab kl-manbai">万倍＝一粒万倍日</span>
 <span class="klab kl-tensha">天赦＝天赦日</span>
 <span class="klab kl-green">寅＝寅の日</span>
 <span class="klab kl-green">巳＝巳の日</span>
 <span class="klab kl-green">己巳＝己巳の日</span>
 <span class="klab kl-green">甲子＝甲子の日</span>
 <span class="klab kl-taian">大安</span>
 <span class="klab kl-fujoju">不成就＝不成就日</span>
</p>
<p id="kmsg" aria-live="polite"></p>
<p class="ksum" id="ksum"></p>
<div class="kcal" id="kcal"></div>
<div id="klist"></div>
"""

JS_F05 = r"""
const GAN = "甲乙丙丁戊己庚辛壬癸", ZHI = "子丑寅卯辰巳午未申酉戌亥";
const MIN_DATE = "1920-01-01", MAX_DATE = "2031-12-31";
const mod = (a, n) => ((a % n) + n) % n;
const ms = s => Date.UTC(+s.slice(0,4), +s.slice(5,7)-1, +s.slice(8,10), +(s.slice(11,13)||0), +(s.slice(14,16)||0));
const days = (a, b) => Math.round((ms(b) - ms(a)) / 864e5);
function lastLE(arr, key, get) {
  let lo = 0, hi = arr.length;
  while (lo < hi) { const m = (lo + hi) >> 1; if (get(arr[m]) <= key) lo = m + 1; else hi = m; }
  return lo - 1;
}
const inRange = ds => /^\d{4}-\d{2}-\d{2}$/.test(ds) && ds >= MIN_DATE && ds <= MAX_DATE
  && new Date(ms(ds)).toISOString().slice(0,10) === ds;
const ROKUYO = ["大安","赤口","先勝","友引","先負","仏滅"];
const SETSU  = {315:2,345:3,15:4,45:5,75:6,105:7,135:8,165:9,195:10,225:11,255:0,285:1};
const MANBAI = {2:"丑午",3:"酉寅",4:"子卯",5:"卯辰",6:"巳午",7:"酉午",8:"子未",9:"卯申",10:"酉午",11:"酉戌",0:"亥子",1:"卯子"};
const SEASON = {2:"春",3:"春",4:"春",5:"夏",6:"夏",7:"夏",8:"秋",9:"秋",10:"秋",11:"冬",0:"冬",1:"冬"};
const TENSHA = {春:"戊寅", 夏:"甲午", 秋:"戊申", 冬:"甲子"};
const FUJOJU = {1:[3,11,19,27],2:[2,10,18,26],3:[1,9,17,25],4:[4,12,20,28],5:[5,13,21,29],6:[6,14,22,30]};
const SETSU_NAME = {315:"立春",345:"啓蟄",15:"清明",45:"立夏",75:"芒種",105:"小暑",135:"立秋",165:"白露",195:"寒露",225:"立冬",255:"大雪",285:"小寒"};
let SETSU_LIST;
const dayIdx = ds => mod(days("2000-01-01", ds) + 54, 60);
const kanshi = i => GAN[i % 10] + ZHI[i % 12];
function setsuBranch(ds, sekki) {
  SETSU_LIST ??= sekki.filter(x => x[1] in SETSU);
  const i = lastLE(SETSU_LIST, ds, x => x[0].slice(0,10));
  return SETSU[SETSU_LIST[i][1]];
}
function kyureki(ds, lunar) {
  const i = lastLE(lunar, ds, m => m[0]), m = lunar[i];
  return {month: m[1], leap: m[2] === 1, day: days(m[0], ds) + 1};
}
function kichijitsuTags(ds, sekki, lunar) {
  const idx = dayIdx(ds), z = ZHI[idx % 12], k = kanshi(idx), br = setsuBranch(ds, sekki), tags = [];
  if (MANBAI[br].includes(z)) tags.push("一粒万倍日");
  if (k === TENSHA[SEASON[br]]) tags.push("天赦日");
  if (z === "寅") tags.push("寅の日");
  if (z === "巳") tags.push(k === "己巳" ? "己巳の日" : "巳の日");
  if (k === "甲子") tags.push("甲子の日");
  const q = kyureki(ds, lunar);
  if (ROKUYO[(q.month + q.day) % 6] === "大安") tags.push("大安");
  if (FUJOJU[mod(q.month - 1, 6) + 1].includes(q.day)) tags.push("不成就日");
  return tags;
}
const rokuyo = (ds, lunar) => { const q = kyureki(ds, lunar); return ROKUYO[(q.month + q.day) % 6]; };
const TAG_TEXT = {
"一粒万倍日":"一粒の籾（もみ）がやがて万倍もの稲穂に実る、という言葉から名付けられた日です。小さく始めたことが大きく育つとされ、仕事始め・開店・口座開設・財布の使い始めなど「何かを始める日」に選ばれてきました。その一方で、借り入れや人から物を借りることも大きく膨らむと言われるため、そうした用事は避ける習わしがあります。月に4〜8日ほどあり、ほかの暦注と重なる日がよく話題になります。",
"天赦日":"天がすべての罪を赦（ゆる）す日とされ、暦注の中でも特に格の高い吉日として扱われてきました。季節ごとに決まった干支の日だけが当たるため、年に5〜7日ほどしかありません。新しいことを始める、婚姻の届けを出す、長く迷っていたことに踏み出す、といった用事に向く日と言われます。一粒万倍日と重なる日は、縁起がよい組み合わせとして話題になることが多い日です。",
"寅の日":"十二支の寅に当たる日で、12日ごとにめぐってきます。虎は「千里を行って千里を帰る」と言われることから、出したものが戻ってくる日とされ、旅立ちや財布の使い始めに選ぶ人がいます。反対に、戻ってくるという性質から、結婚式など「一度きりにしたいこと」には避ける考え方もあります。毘沙門天にゆかりのある日として、参拝の日にあてる習わしも伝わっています。",
"巳の日":"十二支の巳に当たる日で、寅の日と同じく12日に1度です。巳（へび）は弁財天のお使いと考えられてきたことから、芸事や財にまつわる願いごとをする日とされます。弁財天をまつる寺社では、巳の日に縁日を開くところもあります。ただし、この日に結婚や入籍を避ける地域の言い伝えもあり、受け止め方は一様ではありません。",
"己巳の日":"巳の日のうち、十干が己（つちのと）である日です。60日に1度、年に6日ほどしかめぐってこないため、巳の日の中でも特別な日として扱われてきました。弁財天とのご縁がいっそう深い日と言われ、弁財天をまつる寺社への参拝や、財布・通帳を新しくする日として選ばれることがあります。このページでは己巳の日を「巳の日」とは別の名前で表示しています。",
"甲子の日":"十干の甲と十二支の子が重なる、六十干支の最初の日です。物事の始まりを表す日とされ、60日ごとに一度めぐってきます。大黒天の縁日として知られ、商売や家内のことを祈る日にあてる習わしがあります。冬の季節（立冬から立春の前日まで）に当たる甲子の日は、天赦日にもなります。",
"大安":"六曜のひとつで、「大いに安し」の意味から、何をするにも差し支えのない日とされます。結婚式場の予約が集まりやすい日としてもよく知られています。六曜は旧暦の月と日の数から機械的に決まり、旧暦の各月1日の六曜が月ごとに固定されているのが特徴です。中国から伝わった時刻や日の占いが形を変えたものと言われ、由来には諸説があります。",
"不成就日":"「何事も成就しない」とされる日で、旧暦の月ごとに決まった日付（8日ごと）に当たります。この日に始めたことはうまく運びにくいと言われるため、願いごとや物事の始めには避ける人がいます。一粒万倍日や大安と重なる日もあり、その日をどう受け止めるかは人によって分かれます。このページでは、吉日と重なる場合でも隠さずに表示しています。"
};
const TAG_ABBR = {"一粒万倍日":"万倍","天赦日":"天赦","寅の日":"寅","巳の日":"巳","己巳の日":"己巳","甲子の日":"甲子","大安":"大安","不成就日":"不成就"};
const TAG_CLS = {"一粒万倍日":"kl-manbai","天赦日":"kl-tensha","寅の日":"kl-green","巳の日":"kl-green","己巳の日":"kl-green","甲子の日":"kl-green","大安":"kl-taian","不成就日":"kl-fujoju"};
const WD = "日月火水木金土";
const pad2 = n => String(n).padStart(2, "0");
const dsOf = (y, m, d) => y + "-" + pad2(m) + "-" + pad2(d);
const wdOf = ds => WD[new Date(ms(ds)).getUTCDay()];
const LOAD_FAIL = "暦のデータを読み込めませんでした。通信の良い場所で再読み込みしてください。下の早見表は2026〜2028年分を読めます";
let SEKKI = null, LUNAR = null, loadFailed = false;

function showDetail(ds) {
  const tags = kichijitsuTags(ds, SEKKI, LUNAR);
  const q = kyureki(ds, LUNAR);
  const qStr = (q.leap ? "閏" : "") + q.month + "月" + q.day + "日";
  const y = +ds.slice(0,4), m = +ds.slice(5,7), d = +ds.slice(8,10);
  let detail = "<p>暦注: " + (tags.length ? escH(tags.join("・")) : "なし") + "</p>";
  const i = lastLE(SETSU_LIST, ds, x => x[0].slice(0,10));
  if (SETSU_LIST[i][0].slice(0,10) === ds) {
    detail += "<p>この日は" + SETSU_NAME[SETSU_LIST[i][1]] + "（節入り " + SETSU_LIST[i][0].slice(11)
      + "）。この日から" + ZHI[SETSU[SETSU_LIST[i][1]]] + "月の規則で判定しています。</p>";
  }
  if (!tags.length) detail += "<p>この日は、このページで扱う暦注に当たりません。</p>";
  detail += tags.map(t => "<p><strong>" + escH(t) + "</strong><br>" + escH(TAG_TEXT[t]) + "</p>").join("");
  detail += "<p>暦注の選び方は暦の発行元によって違います。このページの採用ルールは下の『計算方法と由来・出典』をご覧ください。</p>";
  const main = tags.length
    ? '<span style="font-size:clamp(1.3rem,6vw,2.1rem)">' + escH(tags.join("・")) + "</span>"
    : "暦注なし";
  fCard(y + "年" + m + "月" + d + "日（" + wdOf(ds) + "）", main,
    "旧暦 " + qStr + "／六曜 " + rokuyo(ds, LUNAR) + "／日の干支 " + kanshi(dayIdx(ds)),
    detail, "");
}
function renderCal() {
  if (!SEKKI || !LUNAR) return;
  const y = +$("ky").value, m = +$("km").value;
  $("kprev").disabled = (y === 1920 && m === 1);
  $("knext").disabled = (y === 2031 && m === 12);
  const on = new Set([...document.querySelectorAll(".kf:checked")].map(c => c.value));
  $("kmsg").textContent = on.size ? "" : "表示する暦注を1つ以上選んでください";
  const shown = t => on.has(t) || ((t === "巳の日" || t === "己巳の日") && on.has("巳"));
  const now = new Date();
  const today = dsOf(now.getFullYear(), now.getMonth() + 1, now.getDate());
  const firstDow = new Date(Date.UTC(y, m - 1, 1)).getUTCDay();
  const lastDay = new Date(Date.UTC(y, m, 0)).getUTCDate();
  let html = [...WD].map(w => '<div class="kdow">' + w + "</div>").join("");
  for (let b = 0; b < firstDow; b++) html += "<div></div>";
  const rows = [], tensha = [];
  for (let d = 1; d <= lastDay; d++) {
    const ds = dsOf(y, m, d), tags = kichijitsuTags(ds, SEKKI, LUNAR);
    if (tags.includes("天赦日")) tensha.push({d, wd: wdOf(ds), manbai: tags.includes("一粒万倍日")});
    const vis = tags.filter(shown);
    if (vis.length) rows.push("<tr><td>" + m + "月" + d + "日</td><td>" + wdOf(ds) + "</td><td>" + escH(vis.join("・")) + "</td></tr>");
    html += '<button type="button" class="kday' + (ds === today ? " today" : "") + '" data-date="' + ds
      + '" aria-label="' + y + "年" + m + "月" + d + "日（" + wdOf(ds) + "）" + (tags.length ? " " + escH(tags.join("・")) : "") + '">'
      + '<span class="dn">' + d + "</span>"
      + vis.map(t => '<span class="klab ' + TAG_CLS[t] + '"><span class="full">' + escH(t) + '</span><span class="abbr">' + TAG_ABBR[t] + "</span></span>").join("")
      + "</button>";
  }
  $("kcal").innerHTML = html;
  document.querySelectorAll(".kday").forEach(el =>
    el.addEventListener("click", () => { $("kdate").value = el.dataset.date; showDetail(el.dataset.date); }));
  $("klist").innerHTML = rows.length
    ? '<table class="klist"><tr><td><strong>日付</strong></td><td><strong>曜日</strong></td><td><strong>暦注</strong></td></tr>' + rows.join("") + "</table>"
    : (on.size ? '<p class="hint">この月は、表示中の暦注に当たる日がありません。</p>' : "");
  if (tensha.length) {
    const list = tensha.map(t => t.d + "日（" + t.wd + "）").join("・");
    const over = tensha.filter(t => t.manbai);
    let tail;
    if (!over.length) tail = "一粒万倍日と重なる日はありません";
    else if (tensha.length === 1) tail = "一粒万倍日とも重なります";
    else tail = "一粒万倍日と重なる日は" + over.map(t => t.d + "日（" + t.wd + "）").join("・") + "です";
    $("ksum").textContent = "この月の天赦日: " + list + "。" + tail + "。";
  } else $("ksum").textContent = "";
}
if (typeof document !== "undefined") {
  const now = new Date();
  let dy = now.getFullYear(), dm = now.getMonth() + 1;
  if (dy < 1920 || dy > 2031) { dy = 2026; dm = 1; }
  $("ky").innerHTML = Array.from({length: 2031 - 1920 + 1}, (_, i) =>
    '<option value="' + (1920 + i) + '"' + (1920 + i === dy ? " selected" : "") + ">" + (1920 + i) + "年</option>").join("");
  $("km").innerHTML = Array.from({length: 12}, (_, i) =>
    '<option value="' + (i + 1) + '"' + (i + 1 === dm ? " selected" : "") + ">" + (i + 1) + "月</option>").join("");
  const shift = n => {
    let y = +$("ky").value, m = +$("km").value + n;
    if (m < 1) { m = 12; y--; } if (m > 12) { m = 1; y++; }
    if (y < 1920 || y > 2031) return;
    $("ky").value = y; $("km").value = m; renderCal();
  };
  $("kprev").addEventListener("click", () => shift(-1));
  $("knext").addEventListener("click", () => shift(1));
  $("ky").addEventListener("change", renderCal);
  $("km").addEventListener("change", renderCal);
  document.querySelectorAll(".kf").forEach(c => c.addEventListener("change", renderCal));
  $("kgo").addEventListener("click", () => {
    const v = $("kdate").value;
    if (!v) return fErr("日付を入れてください");
    if (parseDate(v) === "invalid" || !parseDate(v)) return fErr("日付を正しく入れてください");
    if (v < MIN_DATE || v > MAX_DATE)
      return fErr("1920年1月1日から2031年12月31日までの日付を選んでください（暦のデータがある範囲です）");
    if (loadFailed) return fErr(LOAD_FAIL);
    if (!SEKKI || !LUNAR) return fErr("暦のデータを読み込んでいます。少し待ってからもう一度押してください");
    $("ky").value = +v.slice(0,4); $("km").value = +v.slice(5,7);
    renderCal(); showDetail(v);
  });
  $("kmsg").textContent = "暦のデータを読み込んでいます";
  Promise.all([loadData("sekki.json"), loadData("lunar_months.json")])
    .then(([s, l]) => { SEKKI = s; LUNAR = l; $("kmsg").textContent = ""; renderCal(); })
    .catch(() => { loadFailed = true; $("kmsg").innerHTML = '<span class="f-err" role="alert">' + escH(LOAD_FAIL) + "</span>"; });
}
"""

# ---------------------------------------------------------------- F06 星座
FORM_F06 = """
<p>
 <label for="bd">生年月日</label>
 <input type="date" id="bd" min="1920-01-01" max="2031-12-31" required>
</p>
<p>
 <label for="bt">生まれた時刻（分かる場合）</label>
 <input type="time" id="bt">
</p>
<p class="hint">母子手帳などに書かれた時刻。分からなければ空欄のままで構いません（正午に生まれたものとして判定します）。<br>
時刻は日本時間で入れてください（海外での出生は、日本時間に直して入力）。</p>
<p><button type="button" id="go">星座を調べる</button></p>
"""

JS_F06 = r"""
const SIGN = ["牡羊座","牡牛座","双子座","蟹座","獅子座","乙女座","天秤座","蠍座","射手座","山羊座","水瓶座","魚座"];
const MIN_DATE = "1920-01-01", MAX_DATE = "2031-12-31";
const ms = s => Date.UTC(+s.slice(0,4), +s.slice(5,7)-1, +s.slice(8,10), +(s.slice(11,13)||0), +(s.slice(14,16)||0));
const addDay = (ds, n) => new Date(ms(ds) + n * 864e5).toISOString().slice(0,10);
function lastLE(arr, key, get) {
  let lo = 0, hi = arr.length;
  while (lo < hi) { const m = (lo + hi) >> 1; if (get(arr[m]) <= key) lo = m + 1; else hi = m; }
  return lo - 1;
}
const inRange = ds => /^\d{4}-\d{2}-\d{2}$/.test(ds) && ds >= MIN_DATE && ds <= MAX_DATE
  && new Date(ms(ds)).toISOString().slice(0,10) === ds;
let CHUKI;
function ensureChuki(sekki) { CHUKI ??= sekki.filter(x => x[1] % 30 === 0); return CHUKI; }
function sunSign(ds, sekki, hm = "12:00") {
  ensureChuki(sekki);
  const i = lastLE(CHUKI, ds + "T" + hm, x => x[0]);
  return SIGN[CHUKI[i][1] / 30];
}
function moonSignDay(ds, ingress) {
  const a = ds + "T00:00", b = addDay(ds, 1) + "T00:00";
  const i = lastLE(ingress, a, x => x[0]);
  const out = [[SIGN[ingress[i][1]], "00:00"]];
  for (let j = i + 1; j < ingress.length && ingress[j][0] < b; j++) out.push([SIGN[ingress[j][1]], ingress[j][0].slice(11)]);
  return out;
}
const SUN_TEXT = {
"牡羊座":"火のエレメントに属し、守護星は闘いの星とされる火星です。思い立ったらすぐ動く行動力と、一番乗りを好む性分の象徴とされます。熱しやすく冷めやすいぶん、長い計画より短い勝負で力を出しやすいと言われます。",
"牡牛座":"春の盛りに太陽が通る地の星座で、美と豊かさを受け持つ金星を守護星に持ちます。おいしいもの、手ざわりのよいもの、長く使える物を大切にする落ち着いた気質が持ち味とされます。ペースを乱されるのは好まず、一度決めたことを粘り強く続けるとも語られます。",
"双子座":"風の星座の最初にあたり、言葉と情報を受け持つ水星と結びつけられてきました。会話や文章のやり取りに強く、関心ごとを同時にいくつも抱える身軽さが特徴とされます。飽きっぽさは好奇心の幅が広いことの裏返し、という見方もあります。",
"蟹座":"満ち欠けをくり返す月が守護星で、夏至のころに太陽が入る水の星座です。家族や仲間を守り、居場所をつくることに心を注ぐ性質とされます。気持ちの波が表に出やすい反面、人の感情の変化にもよく気づくと言われます。",
"獅子座":"真夏の火の星座で、守護星には太陽そのものが当てられています。人前に立ち、自分らしさを形にすることに喜びを感じやすいようです。面倒見がよく場を明るくする一方で、認めてもらえないと張り合いをなくしやすいとも言われます。",
"乙女座":"実りの季節を迎える地の星座で、双子座と同じ水星を守護星に持ちます。情報を広げる双子座に対し、こちらは細部を見分けて役に立つ形に整える方向に働くと解釈されています。基準が高くなりがちですが、その丁寧さが周りの信頼につながるとも考えられています。",
"天秤座":"秋分のころに太陽が入る風の星座です。守護星は牡牛座と同じ金星で、つり合いと調和を重んじ、人と人の間で場の空気を整えるのが得意とされます。決断に時間がかかるのは、いろいろな立場を公平に見ようとするためだという解釈があります。",
"蠍座":"秋が深まる時期の水の星座で、古くは火星、近代以降は冥王星が守護星に当てられています。一つのことを深く掘り下げ、強い思いを内に秘める性質の象徴とされます。人づきあいでは量より深さを求め、信頼した相手と長く結びつくと言われています。",
"射手座":"拡大と幸運の星とされる木星を守護星に持つ、冬の入り口の火の星座です。旅や学び、異なる文化に心ひかれ、視野を広げることに喜びを感じるタイプとされます。率直で楽天的な一方、決まりごとの多い場面は窮屈に感じやすいようです。",
"山羊座":"冬至のころに太陽が入る地の星座で、時間と試練の星とされる土星に守られています。目標を定めたら一段ずつ登っていく、着実さの象徴とされます。若いうちから大人びて見られやすく、年齢を重ねるほど持ち味が生きるとも言われます。",
"水瓶座":"守護星は伝統的には土星、近代では天王星とされる、真冬の風の星座です。型にとらわれない発想と、誰とでも分け隔てなく接する仲間意識が特徴として挙げられます。人と少し距離を置いて物事を見る冷静さが、独自の視点につながるとも考えられています。",
"魚座":"十二星座の最後に置かれた水の星座で、木星、近代では海王星が守護星とされます。想像力と思いやりが深く、境界を越えて人の気持ちに寄り添う力があると言われます。芸術や癒やしにまつわる分野と縁が深い星座、という見方もあります。"
};
const MOON_TEXT = {
"牡羊座":"火の星座にある月は、気持ちの切り替えが早く、思ったことが顔に出やすいとされます。体を動かしたり新しいことに挑んだりすると心が満たされ、腹を立ててもすぐ忘れるあっさりした面があるようです。",
"牡牛座":"伝統的な占星術では、月がもっとも安定して力を出す「高揚」の位置とされる星座です。好きな食べ物や肌ざわりのよい服、なじみの場所に囲まれていると落ち着き、急な予定変更には戸惑いやすいと言われます。一度心を許した相手には、長く誠実でいるとも語られます。",
"双子座":"風の星座にある月で、話す・調べる・知ることで気持ちが整うタイプとされます。悩みも誰かとおしゃべりするうちに軽くなりやすく、退屈がいちばんの苦手という見方があります。",
"蟹座":"月が自分の本拠地（月が支配する星座）にあるため、感情の豊かさがはっきり表れると考えられています。身内の世話をし、家で過ごす時間を大切にすることで心が満たされるとされます。傷つきやすい心を守るため、慣れない相手には少し慎重になるようです。",
"獅子座":"太陽が守護する火の星座に月があり、誰かに認められたときに心が温まるとされます。楽しい場をつくり、好きなものを人に見せることが心の栄養になると言われます。誇りを大切にするぶん、軽く扱われると落ち込みやすい面も指摘されます。",
"乙女座":"地の星座にある月で、身の回りが整い、段取りどおりに物事が進むと気持ちが安定するとされます。心配ごとを細かく考えすぎたときは、手を動かして片付けることが気分転換になると考えられています。",
"天秤座":"金星が守護する風の星座に月があり、まわりの空気がなごやかなときに心が落ち着くとされます。争いを避けて相手の気持ちを先に考える優しさがあり、きれいな景色や整った空間で気持ちが回復しやすいと言われます。",
"蠍座":"伝統的には、月が力を出しにくい「下降（失墜）」の位置とされる水の星座です。感情を深く長く抱え、表面は落ち着いていても内側に強い思いを秘めていることがあると言われます。信頼できる少数の相手と深くつながることが安心の源、という見方があります。",
"射手座":"火の星座にある月で、自由に動ける余地があると心が軽くなるとされます。知らない土地や新しい考え方に触れると気持ちが晴れ、束縛には息苦しさを感じやすいようです。",
"山羊座":"蟹座の向かい側にあたり、月が居心地の悪い「障害」の位置とされる地の星座です。感情より責任を先に立てる我慢強さがあり、目に見える成果が出たときに安心すると言われます。弱音を見せるのは苦手で、信頼できる相手の前でようやく肩の力が抜けると考えられています。",
"水瓶座":"風の星座にある月で、一人の時間と、ほどよい距離感の人間関係を好むとされます。感情に流されず少し引いた目で自分の気持ちを眺めると落ち着き、人から決めつけられることを何より窮屈に感じるようです。",
"魚座":"水の星座にある月で、まわりの人の感情を自分のことのように感じ取る感受性の強さが特徴とされます。音楽や物語、空想にふける時間に心が癒やされると言われます。頼まれると断れない優しさがあるため、ときどき一人で心を休めることが大切と考えられています。"
};
const toMin = hm => (+hm.slice(0,2)) * 60 + (+hm.slice(3,5));
const fmtMin = n => Math.floor(n / 60) + ":" + String(n % 60).padStart(2, "0");
function moonTimeline(day) {
  if (day.length === 1) return day[0][0] + "（この日は一日中）";
  return day.map((p, i) => {
    const start = fmtMin(toMin(p[1]));
    const end = i + 1 < day.length ? "〜" + fmtMin(toMin(day[i+1][1]) - 1) : "〜";
    return p[0] + "（" + start + end + "）";
  }).join("→");
}
let SEKKI = null, sekkiFailed = false, sekkiPromise = null;
let MOON = null, moonPromise = null;
const SEKKI_FAIL = "データを読み込めませんでした。再読み込みしてください。下の表で太陽星座の境目は確かめられます";

if (typeof document !== "undefined") {
  sekkiPromise = loadData("sekki.json")
    .then(s => { SEKKI = s; })
    .catch(() => { sekkiFailed = true; fErr(SEKKI_FAIL); });
  $("go").addEventListener("click", async () => {
    const ds = $("bd").value, hm = $("bt").value;
    if (!ds) return fErr("生年月日を入れてください");
    if (parseDate(ds) === "invalid" || !parseDate(ds)) return fErr("日付を正しく入れてください");
    if (ds < MIN_DATE || ds > MAX_DATE)
      return fErr("1920年1月1日から2031年12月31日までの生年月日で調べられます（天体のデータがある範囲です）");
    if (hm && !/^([01]\d|2[0-3]):[0-5]\d$/.test(hm)) return fErr("時刻を正しく入れてください");
    if (!SEKKI && !sekkiFailed) await sekkiPromise;
    if (sekkiFailed || !SEKKI) return fErr(SEKKI_FAIL);
    const sun = sunSign(ds, SEKKI, hm || "12:00");
    const chuki = ensureChuki(SEKKI).find(x => x[0].slice(0,10) === ds);
    const notes = [];
    if (chuki) {
      const to = SIGN[chuki[1] / 30], from = SIGN[(chuki[1] / 30 + 11) % 12];
      notes.push("この日は " + chuki[0].slice(11) + " に" + from + "から" + to + "へ切り替わります。"
        + (hm ? "" : "生まれた時刻が分からないため正午で判定しました。生まれた時刻を入れると確かめられます。"));
    }
    let moonError = false;
    if (!MOON) {
      const btn = $("go");
      btn.disabled = true; btn.textContent = "月の位置のデータを読み込んでいます";
      try {
        moonPromise ??= loadData("moon_ingress.json");
        MOON = await moonPromise;
      } catch (e) { moonPromise = null; moonError = true; }
      btn.disabled = false; btn.textContent = "星座を調べる";
    }
    const sunBox = '<div><p><strong>☉ 太陽星座 ' + escH(sun) + "</strong></p><p>" + escH(SUN_TEXT[sun]) + "</p></div>";
    if (moonError) {
      fCard("太陽星座・月星座",
        '<span style="font-size:clamp(1.5rem,7vw,2.3rem)">☉ ' + escH(sun) + "</span>",
        notes.map(escH).join("<br>"),
        '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(12rem,1fr));gap:1rem">'
          + sunBox
          + "<div><p><strong>☽ 月星座</strong></p><p>月の位置のデータを読み込めませんでした。もう一度『星座を調べる』を押してください。</p></div></div>"
          + "<p>星座の境目は年ごとに数時間ずれます。表は日本時間です。</p>",
        "太陽星座: " + sun);
      return;
    }
    const day = moonSignDay(ds, MOON);
    let chosen = null;
    if (hm) { for (const p of day) if (p[1] <= hm) chosen = p[0]; }
    if (day.length > 1 && !hm) notes.push("生まれた時刻によってどちらかになります。");
    if (hm) {
      const near = (chuki && Math.abs(toMin(hm) - toMin(chuki[0].slice(11))) <= 1)
        || day.slice(1).some(p => Math.abs(toMin(hm) - toMin(p[1])) <= 1);
      if (near) notes.push("境目の前後1分は、計算上の誤差でどちらとも言えません。");
    }
    const moonMain = chosen || (day.length === 1 ? day[0][0] : day.map(p => p[0]).join("→"));
    const moonSigns = chosen ? [chosen] : day.map(p => p[0]);
    const moonBox = "<div><p><strong>☽ 月星座 " + escH(moonMain) + "</strong></p>"
      + "<p>" + escH(moonTimeline(day)) + "</p>"
      + moonSigns.map(s => "<p>" + (moonSigns.length > 1 ? "<strong>" + escH(s) + "</strong><br>" : "") + escH(MOON_TEXT[s]) + "</p>").join("")
      + "</div>";
    const copyMoon = chosen || day.length === 1 ? moonMain : moonTimeline(day);
    fCard("太陽星座・月星座",
      '<span style="font-size:clamp(1.5rem,7vw,2.3rem)">☉ ' + escH(sun) + "<br>☽ " + escH(moonMain) + "</span>",
      notes.map(escH).join("<br>"),
      '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(12rem,1fr));gap:1rem">'
        + sunBox + moonBox + "</div>"
        + "<p>星座の境目は年ごとに数時間ずれます。表は日本時間です。</p>",
      "太陽星座: " + sun + "／月星座: " + copyMoon);
  });
}
"""


def register(ctx):
    def build_kichijitsu(site):
        return fortune_page(
            ctx, site,
            "吉日カレンダー 2027・2028 一粒万倍日・天赦日・寅の日 | くらしデータラボ",
            "一粒万倍日・天赦日・寅の日・己巳の日などの吉日を月ごとに表示。2027・2028年の全件早見表（2026年は参考）と、暦注を決める規則も公開しています。",
            FORM_F05, JS_F05)

    def build_moon_sign(site):
        return fortune_page(
            ctx, site,
            "月星座・太陽星座を生年月日から調べる（境目の時刻つき） | くらしデータラボ",
            "生年月日と生まれた時刻から、太陽星座と月星座を日本時間で判定します。星座の境目の時刻の表と、12星座それぞれの月星座の読み方も載せています。",
            FORM_F06, JS_F06)

    sites = [
        {"slug": "kichijitsu", "name": "吉日カレンダー（一粒万倍日・天赦日など）",
         "build": build_kichijitsu, "needs": None,
         "source": "NASA JPL DE421由来の暦データ（/fortune-data/sekki.json・lunar_months.json）",
         "licence": "自サイト生成データ",
         "note": "F05。1920〜2031年の暦注をブラウザ内で判定。入力日付は送信・保存しない。"},
        {"slug": "moon-sign", "name": "太陽星座・月星座",
         "build": build_moon_sign, "needs": None,
         "source": "NASA JPL DE421由来の天体データ（/fortune-data/sekki.json・moon_ingress.json）",
         "licence": "自サイト生成データ",
         "note": "F06。月データはボタン押下時に遅延読み込み。生年月日・時刻は送信・保存しない。"},
    ]
    desc = {
        "kichijitsu": ("吉日カレンダー（一粒万倍日・天赦日など）",
                       "一粒万倍日・天赦日・寅の日・己巳の日などを月のカレンダーと日付指定で調べられます。"),
        "moon-sign": ("太陽星座・月星座",
                      "生年月日と生まれた時刻から太陽星座と月星座を、境目の時刻つきで調べられます。"),
    }
    return sites, desc
