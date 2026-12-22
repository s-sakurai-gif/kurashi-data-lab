"""夢こころ占い (yume-uranai) — design doc 03 implemented verbatim.

Data constants below (DREAMS 45 keywords, impressions, scenes, weathers,
colors, generic results, fixed texts, crisis/concern words) are extracted
mechanically from the design document; wording/data/logic must not be
rewritten here. Logic follows design ch.6 (normalize, matching, weather,
FNV-1a color/action). Input is processed in the browser only: nothing is
sent or stored by this page's own script.

Site integration notes (deviations from the standalone design, decided by
the kurashidatalab.com integration): the shared page() shell adds GTM,
the PR disclosure, og:image (fortune hub) and related links; SITE_URL is
set to this page's public URL. CONSULT_CONTACT_PLACEHOLDER is still the
design placeholder: a human must replace it with verified consultation
contacts before publishing (design ch.10/11 test 26/12 #1).
"""

_CSS = """
<style>
.yume{--bg-top:#1c2150;--bg-bottom:#3b3274;--text:#f6f3ff;--text-sub:#cfc9ee;
 --card:rgba(255,255,255,.10);--card-border:rgba(255,255,255,.22);
 --accent-pink:#ffd6e8;--accent-blue:#cfe3ff;--accent-lavender:#e5d9ff;
 --accent-star:#fff3b0;--on-accent:#2a2150;--chip-bg:rgba(255,255,255,.12);
 --chip-on:#e5d9ff;--notice-bg:rgba(207,227,255,.14);
 position:relative;overflow:hidden;max-width:560px;margin:0 auto;padding:20px 16px 24px;
 border-radius:20px;color:var(--text);line-height:1.8;font-size:16px;
 background:linear-gradient(180deg,var(--bg-top),var(--bg-bottom));
 font-family:"Hiragino Maru Gothic ProN","Hiragino Sans","Yu Gothic UI","Yu Gothic",Meiryo,sans-serif}
.yume:before{content:"";position:absolute;inset:0;pointer-events:none;opacity:.7;
 background-image:radial-gradient(2px 2px at 12% 8%,#fff3b0 50%,transparent 51%),
 radial-gradient(1.5px 1.5px at 82% 5%,#fff 50%,transparent 51%),
 radial-gradient(1.5px 1.5px at 64% 16%,#ffd6e8 50%,transparent 51%),
 radial-gradient(2px 2px at 28% 22%,#cfe3ff 50%,transparent 51%),
 radial-gradient(1.5px 1.5px at 92% 30%,#fff 50%,transparent 51%),
 radial-gradient(1.5px 1.5px at 6% 38%,#fff 50%,transparent 51%),
 radial-gradient(2px 2px at 45% 6%,#fff 50%,transparent 51%),
 radial-gradient(1.5px 1.5px at 74% 44%,#fff3b0 50%,transparent 51%),
 radial-gradient(1.5px 1.5px at 18% 58%,#fff 50%,transparent 51%),
 radial-gradient(1.5px 1.5px at 88% 66%,#cfe3ff 50%,transparent 51%),
 radial-gradient(2px 2px at 36% 78%,#fff 50%,transparent 51%),
 radial-gradient(1.5px 1.5px at 58% 90%,#ffd6e8 50%,transparent 51%);
 animation:y-twinkle 6s ease-in-out infinite alternate}
@keyframes y-twinkle{from{opacity:.6}to{opacity:1}}
.yume>*{position:relative;z-index:1}
.yume [hidden]{display:none!important}
.yume section{animation:y-fade .3s ease}
@keyframes y-fade{from{opacity:0}to{opacity:1}}
.yume h1{font-size:32px;line-height:1.4;margin:.4rem 0;text-align:center}
.yume h2{font-size:22px;line-height:1.5;margin:.6rem 0;border-bottom:none;padding-bottom:0}
.yume h3{font-size:16px;margin:1.1rem 0 .4rem}
.yume p{margin:.55rem 0}
.yume .brand{font-size:13px;color:var(--text-sub);margin:0 0 .5rem}
.yume .subcopy{text-align:center;font-size:17px}
.yume .lead{text-align:center;color:var(--text-sub)}
.yume .note{font-size:13px;color:var(--text-sub);text-align:center}
.yume .moon{width:64px;height:64px;margin:1rem auto .2rem;border-radius:50%;
 box-shadow:16px 6px 0 0 var(--accent-star);transform:rotate(-24deg)}
.yume button{font:inherit;min-height:44px;border-radius:999px;cursor:pointer;
 padding:.55rem 1.2rem;box-shadow:none}
.yume button:focus-visible,.yume textarea:focus-visible{outline:3px solid var(--accent-star);outline-offset:2px}
.yume .primary{display:block;width:100%;background:var(--accent-pink);color:var(--on-accent);
 border:1px solid var(--accent-pink);font-weight:700;margin:1.1rem 0 .4rem}
.yume .primary:hover{background:var(--accent-pink)}
.yume .primary:disabled{opacity:.45;cursor:not-allowed}
.yume .secondary{display:block;width:100%;background:transparent;color:var(--text);
 border:1px solid var(--card-border);margin:.5rem 0}
.yume .secondary:hover{background:var(--card)}
.yume fieldset{border:none;margin:1rem 0;padding:0;position:relative}
.yume legend{font-weight:700;padding:0;margin-bottom:.3rem}
.yume .selcount{position:absolute;top:0;right:0;font-size:13px;color:var(--text-sub)}
.yume .chips{display:flex;flex-wrap:wrap;gap:.45rem}
.yume .chip{background:var(--chip-bg);border:1px solid var(--card-border);color:var(--text);
 padding:.4rem .9rem;font-size:15px}
.yume .chip:hover{background:var(--chip-bg)}
.yume .chip[aria-pressed="true"]{background:var(--chip-on);color:var(--on-accent);font-weight:700}
.yume .chip[aria-pressed="true"]:before{content:"\2713 "}
.yume label{color:var(--text)}
.yume textarea{width:100%;border-radius:14px;border:1px solid var(--card-border);
 background:rgba(255,255,255,.94);color:var(--on-accent);font:inherit;padding:.6rem .8rem}
.yume .charcount{text-align:right;font-size:13px;color:var(--text-sub);margin:.15rem 0 0}
.yume .hint{font-size:13px;color:var(--text-sub);text-align:center;margin:.2rem 0}
.yume .card{background:var(--card);border:1px solid var(--card-border);border-radius:20px;
 padding:20px;margin:1rem 0}
.yume .weather{text-align:center;background:linear-gradient(160deg,rgba(255,255,255,.20),rgba(255,255,255,.08))}
.yume .weather .icon{font-size:56px;line-height:1.2}
.yume .weather .wname{font-size:28px;font-weight:700;margin:.2rem 0}
.yume .tags{display:flex;flex-wrap:wrap;gap:.45rem;list-style:none;padding:0;margin:.4rem 0}
.yume .tags li{background:var(--chip-bg);border:1px solid var(--card-border);
 border-radius:999px;padding:.25rem .9rem}
.yume .colorrow{display:flex;align-items:center;gap:.8rem}
.yume .colordot{width:40px;height:40px;border-radius:50%;flex:none;
 border:1px solid var(--card-border)}
.yume .notice{background:var(--notice-bg);border-left:3px solid var(--accent-blue);
 border-radius:12px;padding:14px 16px;margin:1rem 0;white-space:pre-line}
.yume .closing{margin:1.2rem 0}
.yume .stars{text-align:center;font-size:34px;color:var(--accent-star);margin:2.2rem 0 .6rem}
.yume .stars span{display:inline-block;opacity:.25;animation:y-star 1.2s ease-in-out infinite}
.yume .stars span:nth-child(2){animation-delay:.4s}
.yume .stars span:nth-child(3){animation-delay:.8s}
@keyframes y-star{0%,100%{opacity:.25}50%{opacity:1}}
.yume .loading{text-align:center}
.yume footer{margin-top:1.6rem;border-top:1px solid var(--card-border);padding-top:.8rem}
.yume footer p{font-size:13px;color:var(--text-sub)}
.yume .aboutlink{background:none;border:none;color:var(--accent-blue);padding:.4rem 0;
 min-height:44px;text-decoration:underline}
.yume .aboutlink:hover{background:none}
.yume .toast{position:fixed;left:50%;bottom:24px;transform:translateX(-50%);z-index:10;
 background:#fff;color:var(--on-accent);border-radius:999px;padding:.6rem 1.2rem;
 font-size:15px;box-shadow:0 6px 24px rgba(0,0,0,.35);max-width:92vw;text-align:center}
@media (prefers-reduced-motion:reduce){
 .yume:before,.yume section,.yume .stars span{animation:none}
}
</style>
"""

_HTML = """
<div class="yume" id="yumeApp">
<p class="brand">夢こころ占い</p>
<noscript><p>このサイトを使うには、JavaScriptを有効にしてください。</p></noscript>

<section id="S01">
<div class="moon" aria-hidden="true"></div>
<h1 tabindex="-1">夢こころ占い</h1>
<p class="subcopy">見た夢から、いまのこころの天気をそっとのぞいてみましょう。</p>
<p class="lead">夢に出てきたものを選ぶか、ひとことで書くだけ。1分ほどで、あなたへのやさしいメッセージが届きます。</p>
<button type="button" class="primary" id="yStart">夢をうらなう</button>
<p class="note">娯楽としてお楽しみください。入力した内容は、この端末の外へは送られません。</p>
</section>

<section id="S02" hidden>
<h2 tabindex="-1">どんな夢を見ましたか？</h2>
<p>当てはまるものを3つまで選べます。書いて伝えるだけでもOKです。</p>
<fieldset>
<legend>夢に出てきたもの（3つまで）</legend>
<span class="selcount" id="ySelCount" aria-live="polite">選択中 0/3</span>
<div id="yChips"></div>
</fieldset>
<p><label for="freeText">ことばで書く（任意）</label></p>
<textarea id="freeText" rows="3" maxlength="100" placeholder="例：ねこと一緒に海を歩いていた"></textarea>
<p class="charcount" id="yCharCount" aria-live="polite">0/100</p>
<fieldset>
<legend>夢の印象（任意）</legend>
<div class="chips" id="yImpressions"></div>
</fieldset>
<fieldset>
<legend>夢の場面（任意）</legend>
<div class="chips" id="yScenes"></div>
</fieldset>
<button type="button" class="primary" id="ySubmit" disabled aria-describedby="ySubmitHint">占う</button>
<p class="hint" id="ySubmitHint">ひとつでも選ぶか、書いてみてください</p>
<button type="button" class="secondary" id="yClear">すべてクリア</button>
<button type="button" class="secondary" id="yToTop">トップへもどる</button>
</section>

<section id="S03" hidden>
<div class="stars" aria-hidden="true"><span>&#9733;</span><span>&#9733;</span><span>&#9733;</span></div>
<p class="loading" role="status">星をあつめています…</p>
</section>

<section id="S04" hidden>
<h2 tabindex="-1">あなたのこころの天気</h2>
<div class="card weather">
<div class="icon" id="yWeatherIcon" aria-hidden="true"></div>
<p class="wname" id="yWeatherName"></p>
<p id="yWeatherText"></p>
</div>
<p id="yImpressionText" hidden></p>
<h3 id="yMainHeading"></h3>
<p id="yMainMessage"></p>
<div id="ySubs"></div>
<p id="ySceneText" hidden></p>
<div id="yFeelingsBox" hidden>
<h3>いまの気持ちのキーワード</h3>
<ul class="tags" id="yFeelings"></ul>
</div>
<h3>今日のラッキーアクション</h3>
<p id="yAction"></p>
<h3>今日のラッキーカラー</h3>
<div class="colorrow">
<span class="colordot" id="yColorDot" aria-hidden="true"></span>
<p><strong id="yColorName"></strong><br><span id="yColorText"></span></p>
</div>
<div class="notice" id="yConsult" hidden></div>
<p class="closing">夢は、あなたの心がそっと見せてくれる小さな手紙のようなものです。今夜もゆっくり休んでくださいね。</p>
<button type="button" class="primary" id="yShareOpen">結果をシェアする</button>
<div id="yShareMenu" hidden>
<button type="button" class="secondary" id="yShareNative" hidden>この端末の共有を開く</button>
<button type="button" class="secondary" id="yShareCopy">テキストをコピー</button>
<button type="button" class="secondary" id="yShareX">Xで投稿する</button>
</div>
<div id="yCopyFallback" hidden>
<p>うまくコピーできなかったので、下の文を長押し／選択してコピーしてください</p>
<textarea id="yCopyText" rows="3" readonly></textarea>
</div>
<button type="button" class="secondary" id="yAgain">もう一度占う</button>
<button type="button" class="secondary" id="yBackInput">入力に戻る</button>
</section>

<section id="S04C" hidden>
<h2 tabindex="-1">あなたの気持ちを、大切にしたいです</h2>
<p>いま、とてもつらい気持ちがあるのかもしれません。ここは占いのサイトですが、あなたのことを大切に思っています。ひとりで抱えこまず、身近な人や、専門の相談窓口に話してみてください。</p>
<p>いのちに関わるような差し迫った危険があるときは、すぐに 119番（救急）または 110番（警察）に連絡してください。</p>
<div class="notice" id="yCrisisConsult"></div>
<button type="button" class="primary" id="yCrisisTop">トップへもどる</button>
</section>

<section id="S05" hidden>
<h2 tabindex="-1">このサイトについて</h2>
<h3>娯楽です</h3>
<p>夢こころ占いは、娯楽（エンターテインメント）として作られたサイトです。結果は、医学的・心理学的な診断や、将来の出来事の予言ではありません。夢の解釈には、さまざまな考え方があります。</p>
<h3>入力した内容について</h3>
<p>入力した文章や選んだ項目は、お使いの端末のブラウザの中だけで使われます。サーバーへの送信や保存はしません。</p>
<h3>こんなときは</h3>
<p>悪夢が続いて眠れない日が続くときや、気持ちのつらさが長引くときは、ひとりで抱えこまず、かかりつけの医師や、お住まいの地域の相談窓口に相談してみてください。</p>
<button type="button" class="secondary" id="yAboutBack">もどる</button>
</section>

<footer id="yFooter">
<p>このサイトは娯楽（エンターテインメント）として作られています。占いの結果は、医学的・心理学的な診断や、将来の予言ではありません。</p>
<button type="button" class="aboutlink" id="yAboutOpen">このサイトについて</button>
</footer>
<div class="toast" id="yToast" role="status" aria-live="polite" hidden></div>
</div>
"""

_JS = r"""
function normalize(s){
  let t = String(s).normalize("NFKC").toLowerCase();
  t = t.replace(/[0-9一二三四五六七八九十]+(?:ヶ月|か月|ヵ月|カ月|月)/g, "");
  for (const w of ["今月","来月","先月","毎月","翌月","正月","月曜","火曜","水曜","木曜","金曜","土曜","日曜"])
    t = t.split(w).join("");
  t = t.replace(/[ァ-ヶ]/g, c => String.fromCharCode(c.charCodeAt(0) - 0x60));
  t = t.replace(/[\sー\-・、。,.!！?？〜~「」『』（）()…]/g, "");
  return t;
}
function fnv1a32(str){
  const bytes = new TextEncoder().encode(str);
  let h = 0x811c9dc5;
  for (const b of bytes){ h ^= b; h = Math.imul(h, 0x01000193) >>> 0; }
  return h >>> 0;
}
function weatherKeyOf(score){
  if (score >= 4) return "sunny";
  if (score >= 2) return "thin";
  if (score >= 0) return "cloudy";
  if (score >= -2) return "drizzle";
  return "rain";
}
function diagnose(input){
  const text = normalize(input.rawText || "");
  for (const w of CRISIS_WORDS)
    if (text.includes(normalize(w))) return {crisis: true, text};
  const byId = {};
  for (const d of DREAMS) byId[d.id] = d;
  const chipHits = (input.chips || []).map(id => byId[id]).filter(Boolean);
  const chipIds = new Set(chipHits.map(d => d.id));
  const freeHits = [];
  for (const d of DREAMS){
    if (chipIds.has(d.id)) continue;
    let t = text;
    for (const ex of d.exclude) t = t.split(normalize(ex)).join("");
    let matchLen = 0;
    for (const w of d.words){
      const nw = normalize(w);
      if (nw && t.includes(nw) && nw.length > matchLen) matchLen = nw.length;
    }
    if (matchLen > 0) freeHits.push({dream: d, matchLen});
  }
  freeHits.sort((a, b) => b.matchLen - a.matchLen || (a.dream.id < b.dream.id ? -1 : 1));
  const hits = chipHits.concat(freeHits.map(f => f.dream)).slice(0, 3);
  const impression = input.impression || null;
  const scene = input.scene || null;
  const score = hits.reduce((s, d) => s + d.tone, 0)
    + (impression ? IMPRESSIONS[impression].score : 0);
  const weatherKey = weatherKeyOf(score);
  const seed = [input.date,
    hits.length ? hits.map(d => d.id).sort().join(",") : "-",
    impression || "-", scene || "-", text].join("|");
  const h = fnv1a32(seed);
  const color = COLORS[h % 8];
  const action = hits.length ? hits[0].action : GENERIC_ACTIONS[h % 6];
  let feelings = [];
  if (hits.length){
    const tally = {};
    hits.forEach((d, i) => {
      for (const f of d.feelings) tally[f] = (tally[f] || 0) + (i === 0 ? 2 : 1);
    });
    feelings = Object.keys(tally)
      .sort((a, b) => tally[b] - tally[a] || FEELINGS.indexOf(a) - FEELINGS.indexOf(b))
      .slice(0, 3);
  }
  const consult = hits.some(d => d.sensitive)
    || CONCERN_WORDS.some(w => text.includes(normalize(w)))
    || (impression === "怖い" && hits.length >= 1 && weatherKey === "rain");
  return {crisis: false, text, hits, score, weatherKey,
    weather: WEATHERS[weatherKey], color, action, feelings, consult,
    impression, scene, seed, hash: h};
}
function shareTextOf(result){
  let t = "「夢こころ占い」で、こころの天気は「" + result.weather.name
    + "」でした。ラッキーカラーは" + result.color.name + "。 #夢こころ占い";
  if (SITE_URL) t += "\n" + SITE_URL;
  return t;
}
function validDateStr(s){
  if (!/^\d{4}-\d{2}-\d{2}$/.test(s || "")) return null;
  const y = +s.slice(0, 4), m = +s.slice(5, 7), d = +s.slice(8, 10);
  const dt = new Date(Date.UTC(y, m - 1, d));
  if (dt.getUTCFullYear() !== y || dt.getUTCMonth() + 1 !== m || dt.getUTCDate() !== d)
    return null;
  return s;
}
function todayStr(){
  const q = new URLSearchParams(location.search).get("date");
  const v = validDateStr(q);
  if (v) return v;
  const now = new Date();
  const p = n => String(n).padStart(2, "0");
  return now.getFullYear() + "-" + p(now.getMonth() + 1) + "-" + p(now.getDate());
}

if (typeof document !== "undefined"){
  const $ = id => document.getElementById(id);
  const state = {chips: [], impression: null, scene: null};
  let current = "S01", beforeAbout = "S01", submitting = false, lastResult = null;
  let toastTimer = null;

  function toast(msg){
    const el = $("yToast");
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.hidden = true; }, 2500);
  }
  function show(id){
    for (const s of ["S01","S02","S03","S04","S04C","S05"])
      $(s).hidden = s !== id;
    $("yFooter").hidden = id === "S03";
    current = id;
    const heading = $(id).querySelector("h1,h2");
    $("yumeApp").scrollIntoView();
    if (heading) heading.focus({preventScroll: true});
  }
  function canSubmit(){
    return state.chips.length >= 1
      || $("freeText").value.trim() !== ""
      || state.impression !== null;
  }
  function refresh(){
    $("ySelCount").textContent = "選択中 " + state.chips.length + "/3";
    $("yCharCount").textContent = $("freeText").value.length + "/100";
    const ok = canSubmit();
    $("ySubmit").disabled = !ok || submitting;
    $("ySubmitHint").hidden = ok;
    if (ok) $("ySubmit").removeAttribute("aria-describedby");
    else $("ySubmit").setAttribute("aria-describedby", "ySubmitHint");
  }
  function clearInput(){
    state.chips = [];
    state.impression = null;
    state.scene = null;
    $("freeText").value = "";
    document.querySelectorAll("#yChips .chip, #yImpressions .chip, #yScenes .chip")
      .forEach(b => b.setAttribute("aria-pressed", "false"));
    refresh();
  }
  function makeChip(label, onToggle){
    const b = document.createElement("button");
    b.type = "button";
    b.className = "chip";
    b.textContent = label;
    b.setAttribute("aria-pressed", "false");
    b.addEventListener("click", () => onToggle(b));
    return b;
  }
  function buildInputs(){
    const wrap = $("yChips");
    const cats = [];
    for (const d of DREAMS) if (!cats.includes(d.cat)) cats.push(d.cat);
    for (const cat of cats){
      const h = document.createElement("h3");
      h.textContent = cat;
      wrap.appendChild(h);
      const row = document.createElement("div");
      row.className = "chips";
      for (const d of DREAMS.filter(x => x.cat === cat)){
        row.appendChild(makeChip(d.chip, b => {
          const i = state.chips.indexOf(d.id);
          if (i >= 0){
            state.chips.splice(i, 1);
            b.setAttribute("aria-pressed", "false");
          } else if (state.chips.length >= 3){
            toast("えらべるのは3つまでです");
            return;
          } else {
            state.chips.push(d.id);
            b.setAttribute("aria-pressed", "true");
          }
          refresh();
        }));
      }
      wrap.appendChild(row);
    }
    for (const name of ["楽しい","怖い","悲しい","不思議"]){
      $("yImpressions").appendChild(makeChip(name, b => {
        const on = state.impression === name;
        state.impression = on ? null : name;
        document.querySelectorAll("#yImpressions .chip")
          .forEach(x => x.setAttribute("aria-pressed", "false"));
        if (!on) b.setAttribute("aria-pressed", "true");
        refresh();
      }));
    }
    for (const id of Object.keys(SCENES)){
      $("yScenes").appendChild(makeChip(SCENES[id].label, b => {
        const on = state.scene === id;
        state.scene = on ? null : id;
        document.querySelectorAll("#yScenes .chip")
          .forEach(x => x.setAttribute("aria-pressed", "false"));
        if (!on) b.setAttribute("aria-pressed", "true");
        refresh();
      }));
    }
  }
  function render(result){
    lastResult = result;
    if (result.crisis){
      $("yCrisisConsult").textContent =
        CRISIS_CONSULT_TEXT + "\n" + CONSULT_CONTACT_PLACEHOLDER;
      show("S04C");
      return;
    }
    $("yWeatherIcon").textContent = result.weather.icon;
    $("yWeatherName").textContent = result.weather.name;
    $("yWeatherText").textContent = result.weather.text;
    const imp = $("yImpressionText");
    imp.hidden = !result.impression;
    imp.textContent = result.impression ? IMPRESSIONS[result.impression].text : "";
    if (result.hits.length){
      const main = result.hits[0];
      $("yMainHeading").textContent = "「" + main.name + "」の夢から";
      $("yMainMessage").textContent = main.message;
    } else {
      $("yMainHeading").textContent = "夢のメッセージ";
      $("yMainMessage").textContent = result.impression
        ? GENERIC_RESULTS[result.impression] : GENERIC_RESULTS["none"];
    }
    const subs = $("ySubs");
    subs.textContent = "";
    for (const d of result.hits.slice(1)){
      const p = document.createElement("p");
      const first = d.message.slice(0, d.message.indexOf("。") + 1);
      p.textContent = "「" + d.name + "」も出てきましたね。" + first;
      subs.appendChild(p);
    }
    const sc = $("ySceneText");
    sc.hidden = !result.scene;
    sc.textContent = result.scene ? SCENES[result.scene].text : "";
    $("yFeelingsBox").hidden = result.feelings.length === 0;
    const tags = $("yFeelings");
    tags.textContent = "";
    for (const f of result.feelings){
      const li = document.createElement("li");
      li.textContent = f;
      tags.appendChild(li);
    }
    $("yAction").textContent = result.action;
    $("yColorDot").style.background = result.color.hex;
    $("yColorName").textContent = result.color.name;
    $("yColorText").textContent = result.color.text;
    const consult = $("yConsult");
    consult.hidden = !result.consult;
    consult.textContent = result.consult
      ? CONSULT_TEXT + "\n" + CONSULT_CONTACT_PLACEHOLDER : "";
    $("yShareMenu").hidden = true;
    $("yCopyFallback").hidden = true;
    show("S04");
  }
  function onSubmit(){
    if (submitting || !canSubmit()) return;
    submitting = true;
    refresh();
    show("S03");
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    setTimeout(() => {
      const result = diagnose({
        chips: state.chips.slice(),
        rawText: $("freeText").value.trim(),
        impression: state.impression,
        scene: state.scene,
        date: todayStr(),
      });
      submitting = false;
      refresh();
      render(result);
    }, reduced ? 300 : 1200);
  }
  function copyFallback(text){
    $("yCopyFallback").hidden = false;
    const ta = $("yCopyText");
    ta.value = text;
    ta.focus();
    ta.select();
  }

  buildInputs();
  refresh();
  $("yStart").addEventListener("click", () => show("S02"));
  $("yToTop").addEventListener("click", () => show("S01"));
  $("yClear").addEventListener("click", clearInput);
  $("ySubmit").addEventListener("click", onSubmit);
  $("freeText").addEventListener("input", refresh);
  $("freeText").addEventListener("paste", e => {
    const ta = $("freeText");
    const pasted = (e.clipboardData || window.clipboardData).getData("text");
    const selected = ta.selectionEnd - ta.selectionStart;
    if (ta.value.length - selected + pasted.length > 100)
      toast("100文字までです。超えた分は切り取りました");
  });
  $("yAgain").addEventListener("click", () => { clearInput(); show("S02"); });
  $("yBackInput").addEventListener("click", () => show("S02"));
  $("yCrisisTop").addEventListener("click", () => { clearInput(); show("S01"); });
  $("yAboutOpen").addEventListener("click", () => { beforeAbout = current; show("S05"); });
  $("yAboutBack").addEventListener("click", () => show(beforeAbout));
  $("yShareOpen").addEventListener("click", () => {
    $("yShareMenu").hidden = false;
    $("yShareNative").hidden = !navigator.share;
  });
  $("yShareNative").addEventListener("click", async () => {
    if (!lastResult || !navigator.share) return;
    try {
      await navigator.share({text: shareTextOf(lastResult)});
    } catch (err) {
      if (err && err.name === "AbortError") return;
      toast("共有できませんでした。コピーをお試しください");
    }
  });
  $("yShareCopy").addEventListener("click", async () => {
    if (!lastResult) return;
    const text = shareTextOf(lastResult);
    try {
      await navigator.clipboard.writeText(text);
      toast("コピーしました");
    } catch (err) {
      copyFallback(text);
    }
  });
  $("yShareX").addEventListener("click", () => {
    if (!lastResult) return;
    const url = "https://twitter.com/intent/tweet?text="
      + encodeURIComponent(shareTextOf(lastResult));
    window.open(url, "_blank", "noopener,noreferrer");
  });
}
if (typeof module !== "undefined" && module.exports){
  module.exports = {DREAMS, FEELINGS, IMPRESSIONS, SCENES, WEATHERS, COLORS,
    GENERIC_ACTIONS, GENERIC_RESULTS, normalize, fnv1a32, diagnose,
    shareTextOf, validDateStr};
}
"""

_DATA_JS = r"""
const DREAMS = [
{"id": "kw01", "name": "空を飛ぶ", "chip": "空を飛ぶ", "cat": "からだ・動き", "tone": 1, "sensitive": false, "feelings": ["解放感", "自信"], "words": ["空を飛", "そらをとぶ", "飛んで", "飛べ", "宙に浮", "浮いて", "ふわふわ浮"], "exclude": [], "message": "空を飛ぶ夢は、気持ちが軽くなりたい、あるいは軽くなりはじめているときによく語られます。いまの自分の可能性を、すこし高いところから眺めているのかもしれません。無理に結論を急がず、見えた景色を楽しんでみてください。", "action": "いつもより少し高いところ（窓辺・屋上・階段の上）から景色を眺める"},
{"id": "kw02", "name": "落ちる", "chip": "落ちる", "cat": "からだ・動き", "tone": -1, "sensitive": false, "feelings": ["不安", "緊張"], "words": ["落ちる", "落ちた", "落ちて", "おちる", "落下", "転落", "墜落", "足を踏み外"], "exclude": [], "message": "高いところから落ちる夢は、気を張りつめていたり、足元が落ち着かなく感じたりするときに語られることが多いようです。がんばりすぎのサインとして、休んでもいいよという合図かもしれません。今日は予定を一つだけ軽くしてみるのも手です。", "action": "寝る前に深呼吸を3回して、肩の力を抜く"},
{"id": "kw03", "name": "追われる", "chip": "追われる・逃げる", "cat": "からだ・動き", "tone": -1, "sensitive": false, "feelings": ["焦り", "プレッシャー"], "words": ["追われ", "追いかけられ", "追いかけて", "逃げ", "にげる", "にげた"], "exclude": [], "message": "何かに追われる夢は、気になっていることから目をそらしたい気持ちや、せかされる感じを映すことがあると言われます。逃げているのではなく、準備の時間がほしいだけかもしれません。小さな一歩から始めれば、追いかけてくるものの大きさも変わって見えてきます。", "action": "気になっていることを紙に1行だけ書き出す"},
{"id": "kw04", "name": "歯が抜ける", "chip": "歯が抜ける", "cat": "からだ・動き", "tone": -1, "sensitive": false, "feelings": ["不安", "変化への戸惑い"], "words": ["歯が抜", "歯が取れ", "歯が欠", "歯が折れ", "歯が崩", "はがぬ", "はがかけ"], "exclude": [], "message": "歯が抜ける夢は、自信が揺らぐときや、何かが変わっていく途中で語られることが多いようです。手放すことで、あたらしいものが入る余白ができる、という見方もあります。体の不調が気になる場合は、夢とは別に歯科などで相談してみてください。", "action": "水をゆっくり一杯飲んで、口もとをほっとゆるめる"},
{"id": "kw05", "name": "走れない", "chip": "走れない・足が動かない", "cat": "からだ・動き", "tone": -1, "sensitive": false, "feelings": ["焦り", "疲れ"], "words": ["走れな", "足が動かな", "あしがうごかな", "体が動かな", "からだがうごかな", "進めな", "すすめな"], "exclude": [], "message": "走りたいのに足が動かない夢は、気持ちは前へ向いているのに、からだや環境がついてこないもどかしさを映すと言われます。それだけ前に進みたい気持ちがある、ということでもあります。今日は「ゆっくりでいい」と自分に言ってあげましょう。", "action": "いつもより5分早く家を出て、のんびり歩いてみる"},
{"id": "kw06", "name": "道に迷う", "chip": "道に迷う", "cat": "からだ・動き", "tone": -1, "sensitive": false, "feelings": ["迷い", "不安"], "words": ["迷子", "道に迷", "みちにまよ", "まよった", "出口が見つか", "でぐちがみつか", "帰れな", "かえれな"], "exclude": [], "message": "道に迷う夢は、進む方向を決めかねているときや、選択肢が多くて立ち止まっているときに語られます。迷えるのは、大切にしたいものがちゃんとあるからです。地図を広げるように、やりたいことを一度並べてみるとヒントが見えてきます。", "action": "やりたいことを3つ、思いつくまま書き出す"},
{"id": "kw07", "name": "泳ぐ", "chip": "泳ぐ", "cat": "からだ・動き", "tone": 1, "sensitive": false, "feelings": ["解放感", "安心"], "words": ["泳い", "泳ぐ", "およぐ", "およいで", "プール", "潜っ", "もぐっ"], "exclude": [], "message": "泳ぐ夢は、気持ちの流れに身をまかせられているときに語られることがあります。水の中で自由に動けたなら、いまの自分に合ったペースをつかみつつあるのかもしれません。苦しく感じたなら、少し休んで息つぎの時間をとってください。", "action": "ぬるめのお風呂やシャワーで、ゆっくりあたたまる"},
{"id": "kw08", "name": "裸・服がない", "chip": "裸・服がない", "cat": "からだ・動き", "tone": -1, "sensitive": false, "feelings": ["緊張", "不安"], "words": ["裸", "はだか", "服を着て", "服がな", "ふくがな", "パジャマで外", "ぱじゃまでそと", "下着で", "したぎで"], "exclude": [], "message": "裸や服がない夢は、人からどう見られているかが気になるときや、素の自分を見せることへの緊張を映すと言われます。飾らない自分を受け止めてほしい気持ちの表れ、という見方もあります。完ぺきでなくても大丈夫、と肩の力を抜いてみましょう。", "action": "お気に入りの服や小物を一つ身につけて出かける"},
{"id": "kw09", "name": "声が出ない", "chip": "声が出ない", "cat": "からだ・動き", "tone": -1, "sensitive": false, "feelings": ["孤独感", "緊張"], "words": ["声が出な", "こえがでな", "叫べな", "さけべな", "しゃべれな", "話せな", "はなせな"], "exclude": [], "message": "声が出ない夢は、言いたいことがあるのに伝えきれていない気持ちが重なることがあると語られます。言葉にする前の、整理の途中なのかもしれません。信頼できる人に、ひと言だけ気持ちを話してみると軽くなることもあります。", "action": "今日の気持ちを一言だけメモに書いてみる（送らなくても大丈夫）"},
{"id": "kw10", "name": "けんか", "chip": "けんか・言い争い", "cat": "からだ・動き", "tone": -1, "sensitive": false, "feelings": ["怒り", "緊張"], "words": ["けんか", "喧嘩", "言い争", "いいあら", "怒られ", "おこられ", "怒鳴", "どなっ", "戦っ", "たたかっ"], "exclude": [], "message": "けんかや争いの夢は、心の中で意見が分かれていたり、言えずにいる本音があったりするときに語られます。相手が誰かというより、自分の中の二つの気持ちが話し合っている場面かもしれません。気持ちを一度外に出すと、整理しやすくなります。", "action": "好きな音楽を一曲聴いて、気持ちをクールダウンする"},
{"id": "kw11", "name": "蛇", "chip": "蛇", "cat": "生き物", "tone": 0, "sensitive": false, "feelings": ["変化への戸惑い", "ひらめき"], "words": ["蛇", "へび"], "exclude": [], "message": "蛇の夢は、脱皮のイメージから、変化や生まれ変わりの前触れとして語られることがあります。同時に、気になる人や出来事への警戒心を映すという見方もあります。どちらの意味でも、いまの自分の感覚に正直に耳をすませてみてください。", "action": "身の回りのものを一つだけ整理して、すっきりさせる"},
{"id": "kw12", "name": "猫", "chip": "猫", "cat": "生き物", "tone": 1, "sensitive": false, "feelings": ["安心", "ひらめき"], "words": ["猫", "ねこ", "子猫", "こねこ", "にゃんこ"], "exclude": [], "message": "猫の夢は、自由さや気ままさ、自分だけの時間がほしい気持ちとして語られることがあります。なついてきたなら安心感、そっぽを向かれたなら少し距離をとりたい気分かもしれません。猫のようにマイペースに過ごす日があってもいいですね。", "action": "好きな場所で10分、何もしない時間をつくる"},
{"id": "kw13", "name": "犬", "chip": "犬", "cat": "生き物", "tone": 1, "sensitive": false, "feelings": ["愛情", "安心"], "words": ["犬", "いぬ", "子犬", "こいぬ", "わんこ"], "exclude": [], "message": "犬の夢は、誠実さや信頼、身近な人とのつながりを映すと語られることがあります。かわいがる場面は、愛情を注ぎたい、受け取りたい気持ちのあらわれかもしれません。大切な人に、ささやかな感謝を伝えるのによい日です。", "action": "身近な人に「ありがとう」を一言伝える"},
{"id": "kw14", "name": "鳥", "chip": "鳥", "cat": "生き物", "tone": 1, "sensitive": false, "feelings": ["解放感", "期待"], "words": ["鳥", "小鳥", "ことり", "鳩", "烏", "からす", "つばめ", "すずめ", "雀"], "exclude": [], "message": "鳥の夢は、自由やあたらしい知らせ、視野が広がる予感として語られることがあります。羽ばたく姿に、いまの自分が望んでいる軽やかさを重ねているのかもしれません。気になるお誘いや情報があれば、肩の力を抜いてのぞいてみましょう。", "action": "窓を開けて外の空気を吸い、空を見上げる"},
{"id": "kw15", "name": "虫", "chip": "虫", "cat": "生き物", "tone": -1, "sensitive": false, "feelings": ["不安", "疲れ"], "words": ["虫", "むしが", "ごきぶり", "蜂", "蟻", "毛虫"], "exclude": [], "message": "虫の夢は、小さな心配ごとやちょっとしたストレスが気になっているときに語られることがあります。ひとつひとつは小さくても、積み重なると気になるものです。身の回りをととのえたり、早めに休んだりすると気持ちが落ち着きやすくなります。", "action": "机の上やカバンの中を5分だけ片づける"},
{"id": "kw16", "name": "家", "chip": "家・自分の部屋", "cat": "場所・乗りもの", "tone": 0, "sensitive": false, "feelings": ["安心", "なつかしさ"], "words": ["家", "実家", "自宅", "おうち", "じっか", "マイホーム", "部屋", "へや"], "exclude": ["家族", "かぞく"], "message": "家の夢は、心の拠りどころや、いまの自分の内側の状態を映すものとして語られます。明るく落ち着く家ならほっとできている証、散らかっていたり知らない部屋があったりするなら、まだ整理したい気持ちがあるのかもしれません。自分の居場所を、やさしく見つめ直してみましょう。", "action": "部屋の窓を開けて換気し、好きな香りやあかりをととのえる"},
{"id": "kw17", "name": "学校", "chip": "学校", "cat": "場所・乗りもの", "tone": 0, "sensitive": false, "feelings": ["なつかしさ", "プレッシャー"], "words": ["学校", "教室", "がっこう", "校舎", "授業", "じゅぎょう", "制服", "せいふく", "同級生", "どうきゅうせい", "部活", "ぶかつ"], "exclude": [], "message": "学校の夢は、学ぶことや人との関わり、むかしの自分の気持ちを思い出すときに語られます。なつかしさを感じたなら心が休みたがっているのかもしれませんし、緊張したなら、いま何かを身につけようとしている最中なのかもしれません。新しく学べることを楽しむ気持ちを大切にしてみてください。", "action": "むかし好きだった曲や本を、ひとつ思い出してみる"},
{"id": "kw18", "name": "会社・仕事", "chip": "会社・仕事", "cat": "場所・乗りもの", "tone": -1, "sensitive": false, "feelings": ["プレッシャー", "疲れ"], "words": ["会社", "職場", "しょくば", "かいしゃ", "仕事", "しごと", "上司", "じょうし", "同僚", "どうりょう", "残業", "ざんぎょう", "会議", "かいぎ"], "exclude": [], "message": "職場や仕事の夢は、役割への責任感や、頭の中でまだ片づいていない仕事の気持ちを映すことがあります。休んでいるあいだも心が働いているのは、がんばっている証拠です。今日は仕事の区切りをはっきりつけて、おやすみモードに切り替えてみましょう。", "action": "仕事の終わりに「今日やったこと」を1つ思い浮かべてほめる"},
{"id": "kw19", "name": "トイレ", "chip": "トイレ", "cat": "場所・乗りもの", "tone": 0, "sensitive": false, "feelings": ["緊張", "焦り"], "words": ["トイレ", "お手洗", "おてあらい", "便所", "べんじょ"], "exclude": [], "message": "トイレの夢は、たまった気持ちを手放したい、すっきりしたいという思いと結びつけて語られることがあります。人目が気になって落ち着かない場面なら、ひとりの時間やプライバシーがほしいのかもしれません。こころの中のもやもやを、少し外に出す工夫をしてみましょう。", "action": "気になることを紙に書いてから、くしゃっと丸めて捨てる"},
{"id": "kw20", "name": "電車", "chip": "電車・駅", "cat": "場所・乗りもの", "tone": 0, "sensitive": false, "feelings": ["焦り", "期待"], "words": ["電車", "でんしゃ", "駅", "新幹線", "しんかんせん", "乗り換え", "のりかえ", "乗り過ご", "のりすごし"], "exclude": [], "message": "電車の夢は、人生の進む方向やタイミングを映すものとして語られます。乗り遅れたり乗り過ごしたりしても、それは次の一本に気づくきっかけかもしれません。いまの行き先を、ゆっくり確かめてみてください。", "action": "次の予定の前に、行き先とやることを30秒だけ確認する"},
{"id": "kw21", "name": "車", "chip": "車・運転", "cat": "場所・乗りもの", "tone": 0, "sensitive": false, "feelings": ["自信", "迷い"], "words": ["車", "くるま", "運転", "うんてん", "ハンドル", "ブレーキ"], "exclude": ["電車"], "message": "車の夢は、自分で人生のハンドルを握っている感覚や、進むスピードへの思いを映すと言われます。運転がスムーズなら、自分のペースをつかめているのかもしれません。うまくいかない場面は、ひと呼吸おいて速度を見直そうという合図とも読めます。", "action": "いつもの道を一本だけ変えて、寄り道してみる"},
{"id": "kw22", "name": "階段・エレベーター", "chip": "階段・エレベーター", "cat": "場所・乗りもの", "tone": 0, "sensitive": false, "feelings": ["期待", "緊張"], "words": ["階段", "かいだん", "エレベーター", "エスカレーター", "昇って", "のぼって"], "exclude": [], "message": "階段やエレベーターの夢は、気持ちの高まりや、ステップアップへの思いを映すものとして語られます。上へ向かう場面は期待、下へ向かう場面は、自分の内側をじっくり見つめたい気分のあらわれかもしれません。どちらも、いまの自分に必要な動きと考えてみてください。", "action": "今日の目標を、階段一段ぶんの小さなサイズに区切る"},
{"id": "kw23", "name": "水", "chip": "水・川・湖", "cat": "自然・天気", "tone": 0, "sensitive": false, "feelings": ["安心", "迷い"], "words": ["水", "みず", "湖", "川", "池", "洪水", "こうずい", "溺れ", "おぼれ", "濁った", "にごった"], "exclude": ["天の川", "あまのがわ"], "message": "水の夢は、感情の状態を映すものとして語られることが多く、澄んだ水ならおだやかな心、にごった水なら気持ちの整理が途中であることを示す、と言われます。波立っていても、静まる時間もやってきます。いまの感情に名前をつけるつもりで、すこし眺めてみましょう。", "action": "常温の水を、ゆっくり味わって飲む"},
{"id": "kw24", "name": "海", "chip": "海", "cat": "自然・天気", "tone": 1, "sensitive": false, "feelings": ["解放感", "安心"], "words": ["海", "うみ", "海辺", "うみべ", "砂浜", "すなはま", "さざなみ", "大波", "おおなみ"], "exclude": [], "message": "海の夢は、心の広さや深さ、まだ気づいていない自分の可能性を映すものとして語られます。おだやかな海は安心感、荒れた海は気持ちが揺れ動いているときの表れ、と読まれることがあります。広い景色を思い浮かべて、深呼吸してみましょう。", "action": "海や空の写真を眺めて、ゆっくり息をはく"},
{"id": "kw25", "name": "火", "chip": "火・炎", "cat": "自然・天気", "tone": 0, "sensitive": false, "feelings": ["怒り", "ひらめき"], "words": ["火", "炎", "ほのお", "燃え", "もえて", "たき火", "花火", "はなび"], "exclude": [], "message": "火の夢は、情熱ややる気、あるいはおさえている感情のエネルギーを映すと語られます。あたたかい火なら意欲、激しい火なら、気持ちが高ぶっているサインかもしれません。そのエネルギーを、ちょうどよい使い道に向けてみましょう。", "action": "手を動かす小さな作業（掃除・料理など）に5分だけ集中する"},
{"id": "kw26", "name": "雨", "chip": "雨", "cat": "自然・天気", "tone": -1, "sensitive": false, "feelings": ["さみしさ", "疲れ"], "words": ["雨", "大雨", "おおあめ", "梅雨", "雨宿り", "あまやどり", "どしゃぶり", "土砂降り"], "exclude": [], "message": "雨の夢は、気持ちをしめらせるものというより、こころを洗い流す時間として語られることがあります。少しさみしかったり疲れていたりするなら、休む理由ができたと思ってもよさそうです。雨のあとには、空気がすんで景色が見やすくなります。", "action": "あたたかい飲み物を用意して、ゆっくり飲む"},
{"id": "kw27", "name": "雪", "chip": "雪", "cat": "自然・天気", "tone": 0, "sensitive": false, "feelings": ["安心", "さみしさ"], "words": ["雪", "ゆき", "大雪", "おおゆき", "雪だるま", "吹雪", "ふぶき"], "exclude": [], "message": "雪の夢は、気持ちが静まっていることや、ひと息つきたい思いとして語られることがあります。真っ白な景色は、あたらしく始めるための白紙にも見立てられます。急がずに、足あとを一つずつ残すように進んでみましょう。", "action": "いつもより早めに灯りを落として、静かな時間を過ごす"},
{"id": "kw28", "name": "月", "chip": "月", "cat": "自然・天気", "tone": 1, "sensitive": false, "feelings": ["安心", "ひらめき"], "words": ["満月", "まんげつ", "三日月", "みかづき", "月明かり", "つきあかり", "月が", "月を", "月の", "お月見", "おつきみ"], "exclude": ["月末", "月初", "月給", "月収", "月額"], "message": "月の夢は、こころの満ち欠けや、静かに見守られている感覚として語られることがあります。満月なら気持ちが満ちているとき、欠けた月なら、少し休んで整えたいときのように読まれます。夜空を見上げる余裕が、あなたをやさしく整えてくれそうです。", "action": "夜に空を見上げて、月（見えなければ星）を探してみる"},
{"id": "kw29", "name": "星", "chip": "星・流れ星", "cat": "自然・天気", "tone": 1, "sensitive": false, "feelings": ["期待", "ひらめき"], "words": ["星", "流れ星", "ながれぼし", "流星", "りゅうせい", "星空", "ほしぞら", "天の川", "あまのがわ", "星座", "せいざ"], "exclude": ["星野", "ほしの"], "message": "星の夢は、願いや希望、これから向かいたい方向のヒントとして語られることがあります。流れ星なら、ひらめきや思いがけない出会いの予感と読まれることもあります。心にうかんだ願いを、そっと言葉にしてみましょう。", "action": "いまの願いごとを、ひとつだけ心の中でつぶやく"},
{"id": "kw30", "name": "結婚", "chip": "結婚・ウエディング", "cat": "人・関係", "tone": 1, "sensitive": false, "feelings": ["ときめき", "期待"], "words": ["結婚", "けっこん", "花嫁", "はなよめ", "花婿", "はなむこ", "ウエディング", "ドレス", "プロポーズ", "指輪", "ゆびわ"], "exclude": [], "message": "結婚の夢は、だれかとの結びつきだけでなく、あたらしい約束や、自分の中の二つの面が一つになることとして語られます。とくに恋愛の話でなくても、なにかを本気で選ぶ時期のあらわれとして読まれることがあります。自分が心から大切にしたい約束はなにか、考えてみましょう。", "action": "自分との約束を一つ決めて、手帳やメモに書く"},
{"id": "kw31", "name": "赤ちゃん", "chip": "赤ちゃん", "cat": "人・関係", "tone": 1, "sensitive": false, "feelings": ["期待", "愛情"], "words": ["赤ちゃん", "あかちゃん", "赤ん坊", "あかんぼう", "出産", "しゅっさん", "妊娠", "にんしん", "ベビー"], "exclude": [], "message": "赤ちゃんの夢は、あたらしく始まるものや、育てたい気持ちの芽ばえとして語られます。企画や趣味、人間関係など、あなたが大切にしはじめた何かを表すとも読まれます。やさしく世話をするように、小さな芽をゆっくり育ててみてください。", "action": "始めたいことの最初の一歩を、5分だけやってみる"},
{"id": "kw32", "name": "昔の恋人", "chip": "元恋人・昔の恋", "cat": "人・関係", "tone": 0, "sensitive": false, "feelings": ["なつかしさ", "さみしさ"], "words": ["元カレ", "元彼", "元カノ", "元彼女", "元恋人", "元夫", "元妻", "別れた", "初恋"], "exclude": [], "message": "元恋人や昔の恋の夢は、その人そのものというより、当時の気持ちや、いまの自分に足りないものを映すことがあると言われます。なつかしさやさみしさが出てきても、それは心が成長してきた証でもあります。いまの自分が大切にしたいことを、そっと思い出してみてください。", "action": "思い出の曲ではなく、いまの気分に合う曲を一曲選んで聴く"},
{"id": "kw33", "name": "友だち", "chip": "友だち", "cat": "人・関係", "tone": 1, "sensitive": false, "feelings": ["安心", "愛情"], "words": ["友だち", "友達", "ともだち", "親友", "しんゆう", "仲間", "なかま", "幼なじみ", "おさななじみ"], "exclude": [], "message": "友だちの夢は、人とのつながりや、気持ちを分かち合いたい思いとして語られます。楽しく過ごした夢なら、人との時間があなたの支えになっているのかもしれません。しばらく会っていない人に、気軽に連絡してみるのもよさそうです。", "action": "久しぶりの友だちに、スタンプ一つでもいいので送ってみる"},
{"id": "kw34", "name": "家族", "chip": "家族", "cat": "人・関係", "tone": 0, "sensitive": false, "feelings": ["愛情", "安心"], "words": ["家族", "かぞく", "母親", "ははおや", "お母さん", "おかあさん", "父親", "ちちおや", "お父さん", "おとうさん", "両親", "りょうしん", "兄弟", "きょうだい", "姉妹", "しまい", "お兄ちゃん", "お姉ちゃん", "おばあちゃん", "おじいちゃん", "祖母", "祖父"], "exclude": [], "message": "家族の夢は、安心できる場所への思いや、身近な人との距離感を映すものとして語られます。あたたかい場面なら心が満たされているとき、ぎくしゃくした場面なら、言葉にしきれない気持ちがあるのかもしれません。近しい人ほど、ささやかな一言を大切にしてみましょう。", "action": "家族や身近な人に、今日あったよいことを一つ話す"},
{"id": "kw35", "name": "試験", "chip": "試験・テスト", "cat": "できごと・状況", "tone": -1, "sensitive": false, "feelings": ["プレッシャー", "焦り"], "words": ["試験", "しけん", "テスト", "受験", "じゅけん", "宿題", "しゅくだい", "期末", "答案", "白紙", "はくし"], "exclude": [], "message": "試験の夢は、実際の試験というより、評価されることへの緊張や、準備が足りないのではという心配を映すと言われます。これは、ちゃんと向き合いたい気持ちが強い人ほど見やすい夢、という見方もあります。いま持っている力に、あらためて目を向けてみましょう。", "action": "できていることを3つ書き出して、自分をねぎらう"},
{"id": "kw36", "name": "遅刻", "chip": "遅刻・間に合わない", "cat": "できごと・状況", "tone": -1, "sensitive": false, "feelings": ["焦り", "プレッシャー"], "words": ["遅刻", "ちこく", "遅れ", "おくれ", "間に合わ", "まにあわ", "寝坊", "ねぼう", "乗り遅れ", "出遅れ", "時間がな", "じかんがな"], "exclude": [], "message": "遅刻の夢は、時間やスケジュールに追われている気持ちや、チャンスを逃したくない思いを映すことがあります。実際には、あなたは思っているより多くのことに間に合っているものです。今日は余裕を持つために、予定の前に10分の空白をつくってみてください。", "action": "予定の前後に10分のすきま時間を入れる"},
{"id": "kw37", "name": "死・お葬式", "chip": "死・お葬式", "cat": "できごと・状況", "tone": 0, "sensitive": true, "feelings": ["変化への戸惑い", "さみしさ"], "words": ["死ぬ", "死ん", "しんだ", "しぬ", "亡くな", "お葬式", "葬式", "そうしき", "お墓", "おはか", "幽霊", "ゆうれい"], "exclude": ["楽しんだ", "たのしんだ", "苦しんだ", "くるしんだ", "悲しんだ", "かなしんだ", "親しんだ", "したしんだ", "しんだい"], "message": "死の夢は、じつは「終わり」よりも「区切り」や「生まれ変わり」を表すものとして語られることが多いようです。いまの習慣や関係、役割がひと段落して、あたらしい始まりが近づいているのかもしれません。この夢で何かが起きると決まるものではないので、安心して大丈夫です。", "action": "いらなくなったものを一つ手放して、気持ちを軽くする"},
{"id": "kw38", "name": "病気・けが", "chip": "病気・けが", "cat": "できごと・状況", "tone": -1, "sensitive": true, "feelings": ["不安", "疲れ"], "words": ["病気", "びょうき", "けが", "怪我", "入院", "にゅういん", "熱が", "ねつが", "事故", "骨折", "こっせつ"], "exclude": [], "message": "病気やけがの夢は、からだの予告というより、疲れやストレスをためこんでいるときの心の声として語られます。休みたい、いたわってほしいという気持ちが形になったのかもしれません。からだの不調が気になるときは、夢とは別に、医療機関に相談してください。", "action": "今夜は、いつもより30分早く布団に入る"},
{"id": "kw39", "name": "お金", "chip": "お金", "cat": "できごと・状況", "tone": 0, "sensitive": false, "feelings": ["不安", "期待"], "words": ["お金", "おかね", "金貨", "きんか", "札束", "さつたば", "財布", "さいふ", "宝くじ", "たからくじ", "大金", "たいきん", "借金", "しゃっきん"], "exclude": [], "message": "お金の夢は、金額そのものより、安心感や自分の価値をどう感じているかを映すものとして語られます。ふえた夢は自信や期待、なくした夢は、足りないと感じている何かへの心配かもしれません。お金に限らず、いま「満たされたい」ものを、そっと見つめてみましょう。", "action": "いま持っているもので「ありがたい」と思うものを一つ数える"},
{"id": "kw40", "name": "忘れ物・なくし物", "chip": "忘れ物・なくし物", "cat": "できごと・状況", "tone": -1, "sensitive": false, "feelings": ["不安", "焦り"], "words": ["忘れ物", "わすれもの", "なくした", "失くした", "無くした", "なくしもの", "落とした", "おとした", "見つからな", "みつからな", "忘れて", "わすれて"], "exclude": [], "message": "忘れ物やなくし物の夢は、大切なことを見落としていないかという心配や、準備が整っていない感覚を映すことがあります。ほとんどの場合、実際に何かを失っているわけではありません。持ちものを確かめるように、いまの自分の気持ちをチェックしてみましょう。", "action": "明日の持ちものや予定を、寝る前に3つだけ確認する"},
{"id": "kw41", "name": "人前で発表", "chip": "人前で発表・面接", "cat": "できごと・状況", "tone": -1, "sensitive": false, "feelings": ["緊張", "プレッシャー"], "words": ["発表", "はっぴょう", "ステージ", "舞台", "ぶたい", "プレゼン", "面接", "めんせつ", "スピーチ", "人前", "ひとまえ", "本番", "ほんばん"], "exclude": [], "message": "人前で話したり、ステージに立ったりする夢は、見られることへの緊張や、自分を表現したい気持ちを映すと言われます。うまくいかなくても、それは本番へ向けて心が準備している姿ともいえます。準備した自分を信じて、ひと息つきましょう。", "action": "鏡の前で、深呼吸のあとに笑顔をつくってみる"},
{"id": "kw42", "name": "鏡", "chip": "鏡", "cat": "もの", "tone": 0, "sensitive": false, "feelings": ["迷い", "ひらめき"], "words": ["鏡", "かがみ", "ミラー"], "exclude": ["みらい", "ミライ"], "message": "鏡の夢は、自分自身をどう見ているか、あるいは気づいていない一面と向き合うときに語られます。映った顔がやさしければ自己肯定感、ゆがんで見えたなら、少し疲れて自分を厳しく見ている時期かもしれません。今日は自分に、やさしい言葉を一つかけてみましょう。", "action": "洗面所の鏡の前で、今日の自分にひと言声をかける"},
{"id": "kw43", "name": "ドア・扉", "chip": "ドア・扉", "cat": "もの", "tone": 0, "sensitive": false, "feelings": ["期待", "迷い"], "words": ["ドア", "扉", "とびら", "玄関", "げんかん", "ゲート"], "exclude": [], "message": "扉やドアの夢は、あたらしい機会や、気持ちの出入り口を映すものとして語られます。開いた扉なら期待、閉じたままの扉なら、もう少し時間が必要なサインかもしれません。開けるタイミングは、あなたが決めて大丈夫です。", "action": "気になっていた小さなことに、ひとつだけ手をつけてみる"},
{"id": "kw44", "name": "鍵", "chip": "鍵", "cat": "もの", "tone": 0, "sensitive": false, "feelings": ["迷い", "ひらめき"], "words": ["鍵", "カギ", "合鍵", "あいかぎ", "鍵穴", "かぎあな"], "exclude": ["かぎり", "かぎって", "かぎら"], "message": "鍵の夢は、問題を解くヒントや、まだ開けていない可能性を表すものとして語られます。鍵を見つけた夢は、答えが近いサイン、なくした夢は、焦らず探す時間が必要という合図とも読まれます。心の引き出しを、やさしく開けてみましょう。", "action": "大切な書類や持ちものの置き場所を決めておく"},
{"id": "kw45", "name": "花", "chip": "花", "cat": "もの", "tone": 1, "sensitive": false, "feelings": ["ときめき", "安心"], "words": ["花", "桜", "さくら", "ひまわり", "向日葵", "チューリップ", "花束", "コスモス", "あじさい", "紫陽花"], "exclude": ["花粉", "かふん", "花火", "はなび", "花嫁", "はなよめ", "花婿", "はなむこ"], "message": "花の夢は、心がほころぶ気持ちや、育ててきたものが実を結ぶ予感として語られます。つぼみなら、これから開く可能性、満開なら、いまの自分を認めてよい時期、と読まれることがあります。身近な花に目を向けると、気持ちがやわらぐかもしれません。", "action": "近くの花や緑を見つけて、ひと呼吸ぶん眺める"}
];
const FEELINGS = ["不安", "緊張", "焦り", "プレッシャー", "疲れ", "迷い", "怒り", "孤独感", "さみしさ", "変化への戸惑い", "安心", "解放感", "自信", "期待", "ときめき", "愛情", "なつかしさ", "ひらめき"];
const IMPRESSIONS = {"楽しい": {"score": 2, "text": "夢の印象が楽しかったことは、いまのあなたの心に余裕やエネルギーがあるサインとして読まれます。"}, "不思議": {"score": 1, "text": "不思議な印象の夢は、ふだん意識しないアイデアや感覚が顔を出しているときに語られます。"}, "怖い": {"score": -1, "text": "怖い夢だったとしても、不安な気持ちを夢の中で先に体験して整理している、という見方もあります。"}, "悲しい": {"score": -1, "text": "悲しい気持ちで目覚めたなら、心が気持ちを受け止めて、ゆっくり流そうとしているのかもしれません。"}};
const SCENES = {"home": {"label": "家の中", "text": "舞台が家のなかだったことから、いまは「安心できる場所」や自分のペースが気になっているのかもしれません。"}, "work": {"label": "学校や職場", "text": "舞台が学校や職場だったことから、人との関わりや役割への思いが関係していそうです。"}, "unknown": {"label": "知らない場所", "text": "知らない場所が舞台だったことから、まだ見ぬ変化への期待や戸惑いが重なっているのかもしれません。"}, "nature": {"label": "自然の中", "text": "自然の中が舞台だったことから、心が広い景色や息抜きを求めているのかもしれません。"}, "vehicle": {"label": "乗りものの中", "text": "乗りものの中が舞台だったことから、進む方向やタイミングへの思いが関係していそうです。"}};
const WEATHERS = {"sunny": {"name": "晴れ", "icon": "☀️", "text": "心に光がさしこんでいる、おだやかで前向きな状態のようです。いまのよい流れを、ゆっくり味わってください。"}, "thin": {"name": "晴れ時々くもり", "icon": "🌤️", "text": "ところどころに光がさす、バランスのよい状態のようです。雲が出ても、すぐに晴れ間が見えてきます。"}, "cloudy": {"name": "くもり", "icon": "☁️", "text": "考えごとが多く、気持ちが少しもやっとしているようです。くもりの日は、無理に晴れようとしなくて大丈夫です。"}, "drizzle": {"name": "小雨", "icon": "🌦️", "text": "少し疲れや緊張がたまっているようです。傘をさして休憩するように、自分をいたわる時間をとりましょう。"}, "rain": {"name": "雨", "icon": "🌧️", "text": "気持ちがしっとりと揺れている状態のようです。雨は、やがて上がります。今日はいつもよりやさしく自分を扱ってあげてください。"}};
const COLORS = [{"name": "ミルキーブルー", "hex": "#A9C7F0", "text": "気持ちをおだやかにほぐしてくれる色です。"}, {"name": "ラベンダー", "hex": "#C9B6F0", "text": "心をやさしく落ち着かせてくれる色です。"}, {"name": "さくらいろ", "hex": "#F5C6D6", "text": "自分をいたわる気持ちを思い出させてくれる色です。"}, {"name": "ミントグリーン", "hex": "#B8E6D0", "text": "気分をすっきり切り替えてくれる色です。"}, {"name": "レモンクリーム", "hex": "#F6EBA8", "text": "ひらめきをそっと後押ししてくれる色です。"}, {"name": "ピーチ", "hex": "#F9CDB5", "text": "人とのやりとりをあたたかくしてくれる色です。"}, {"name": "うすみずいろ", "hex": "#A8DDE9", "text": "深呼吸したくなるような、澄んだ色です。"}, {"name": "ほしのぎんいろ", "hex": "#D5D9E3", "text": "気持ちを静かに整えてくれる色です。"}];
const GENERIC_ACTIONS = ["いつもより少しゆっくり、好きな飲み物を味わう", "窓の外を1分だけ眺める", "今日あった小さなよいことを1つ思い出す", "肩を回して、深呼吸を3回する", "好きな音楽を1曲だけ聴く", "明日の楽しみを1つ決めておく"];
const GENERIC_RESULTS = {"楽しい": "言葉にならない夢でも、楽しい気持ちが残っているなら、それはこころからの小さな贈りものです。いまの明るい気分を、今日の予定のなかにも少しだけ分けてあげてください。", "怖い": "怖かった夢は、起きたあとも心に残りやすいものです。夢で見たことが、そのまま現実になるとは限りません。まずは温かい飲み物でひと息ついて、いまの安心な場所を感じてみましょう。", "悲しい": "悲しい気持ちが残る夢のあとは、心がやわらかくなっています。その気持ちを無理に消そうとせず、そのままそこにあっていいと認めてあげてください。", "不思議": "不思議な夢は、ふだん使わない心の引き出しが開いたようなものです。うまく説明できなくても大丈夫。印象に残った色や音を、なんとなく覚えておいてください。", "none": "夢に出てきたものが、辞書にはまだ見つかりませんでした。それでも、夢を思い出そうとしたこと自体が、自分の心に目を向けるすてきな時間です。印象や場面を選ぶと、もう少し詳しくお伝えできます。"};
const CLOSING_TEXT = "夢は、あなたの心がそっと見せてくれる小さな手紙のようなものです。今夜もゆっくり休んでくださいね。";
const FOOTER_TEXT = "このサイトは娯楽（エンターテインメント）として作られています。占いの結果は、医学的・心理学的な診断や、将来の予言ではありません。";
const CONSULT_TEXT = "悪夢が続いて眠れない日が続くときや、気持ちのつらさが長引くときは、ひとりで抱えこまず、かかりつけの医師や、お住まいの地域の相談窓口に相談してみてください。";
const CRISIS_CONSULT_TEXT = "いま、つらい気持ちが強いときは、ひとりで抱えこまず、身近で信頼できる人や、お住まいの地域の相談窓口、医療機関に、いまの気持ちを話してみてください。";
const CONSULT_CONTACT_PLACEHOLDER = "【相談窓口の名称・電話番号：公開前に人が確認して差し替え（章12）】";
const CRISIS_WORDS = ["死にたい", "しにたい", "消えたい", "きえたい", "生きていたくない", "いきていたくない", "自殺", "じさつ", "いなくなりたい"];
const CONCERN_WORDS = ["毎晩", "まいばん", "何日も", "なんにちも", "ずっと続", "ずっとつづ", "眠れな", "ねむれな", "うなされ"];
const SITE_URL = "https://kurashidatalab.com/yume-uranai/";
"""

DESC = ("見た夢から、いまのこころの天気をそっとのぞいてみましょう。"
        "夢に出てきたものを選ぶか、ひとことで書くだけで、天気・メッセージ・"
        "ラッキーアクション・ラッキーカラーが届く、娯楽の夢占いです。")


def register(ctx):
    def build_yume_uranai(site):
        body = (_CSS + _HTML + "<script>" + _DATA_JS + _JS + "</script>")
        return {"index.html": ctx["page"](
            site, "夢こころ占い", DESC, body, "",
            hub="fortune", full_title="夢こころ占い | くらしデータラボ")}

    sites = [{
        "slug": "yume-uranai", "name": "夢こころ占い",
        "build": build_yume_uranai, "needs": None,
        "source": "自前作成の夢キーワード辞書（45語）と判定ロジック",
        "licence": "前提条件をページ内に表示",
        "note": "入力内容は送信・保存されません。占いは娯楽です。",
    }]
    desc = {"yume-uranai": ("夢こころ占い",
                            "見た夢を選ぶ・書くだけで、こころの天気とメッセージが届く娯楽の夢占い")}
    return sites, desc
