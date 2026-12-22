"""F01 数秘術 (numerology) + F02 九星気学 (kyusei).

Design docs: ~/workspace/fortune10/F01-numerology.md / F02-kyusei.md (ch.0-11).
Chapter-12 article text is rendered by fortune_common.fortune_page from
fortune_content.CONTENT; only the per-number / per-star explanation
paragraphs are additionally embedded in JS (extracted verbatim from the
same CONTENT at build time) so the result card can show them.
Birth dates/times are computed in the browser only; nothing is sent/stored.
"""
import json
import re

from fortune_common import fortune_page
from fortune_content import CONTENT

_STARS = ["一白水星", "二黒土星", "三碧木星", "四緑木星", "五黄土星",
          "六白金星", "七赤金星", "八白土星", "九紫火星"]


def _explanations(slug, key_of):
    """{key: paragraph} from the #### sections of chapter 12, verbatim."""
    out = {}
    for m in re.finditer(r"^####\s+([^\n]+)\n(.+?)(?=^#{2,4}\s|\Z)",
                         CONTENT[slug], re.M | re.S):
        key = key_of(m.group(1).strip())
        if key is not None:
            out[key] = m.group(2).strip().split("\n\n")[0].replace("\n", "")
    return out


def _faq(slug):
    out = []
    for line in CONTENT[slug].splitlines():
        if line.startswith("- Q. ") and " — A. " in line:
            q, a = line[5:].split(" — A. ", 1)
            out.append((q.strip(), a.strip()))
    return out


def _jsonld(name, desc, slug):
    return {"@graph": [
        {"@type": "WebApplication", "name": name, "description": desc,
         "operatingSystem": "Web", "applicationCategory": "LifestyleApplication",
         "url": f"https://kurashidatalab.com/{slug}/",
         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}},
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in _faq(slug)]},
    ]}


# ---------------------------------------------------------------- F01 数秘術
_NUM_FORM = """
<form id="fform" novalidate>
<label for="bd">生年月日</label><br>
<input type="date" id="bd" min="1900-01-01" max="2099-12-31">
<p class="hint">生まれた日付は戸籍上の日付（日本時間）で入れてください。入力内容は送信・保存されません。</p>
<button type="submit" style="min-height:44px">ナンバーを出す</button>
</form>
"""

_NUM_JS = r"""
const NUM_EXPL = __EXPL__;
function lifePath(ymd) {
  const digits = ymd.replace(/-/g, "").split("").map(Number);
  let n = digits.reduce((a, b) => a + b, 0);
  const steps = [digits.join("+") + " = " + n];
  while (n > 9 && n !== 11 && n !== 22 && n !== 33) {
    const ds = String(n).split("").map(Number);
    n = ds.reduce((a, b) => a + b, 0);
    steps.push(ds.join("+") + " = " + n);
  }
  return { number: n, steps: steps };
}
function numResult(ymd) {
  const r = lifePath(ymd);
  return { number: r.number, steps: r.steps.join(" → "),
           master: r.number === 11 || r.number === 22 || r.number === 33,
           copy: "ライフパスナンバー " + r.number + "（全桁を足す方式）" };
}
function runNum() {
  const v = $("bd").value;
  if (!v) { fErr("生年月日を入れてください"); return; }
  const p = parseDate(v);
  if (p === null || p === "invalid") {
    fErr("存在しない日付です。もう一度ご確認ください"); return;
  }
  if (v < "1900-01-01" || v > "2099-12-31") {
    fErr("1900年1月1日から2099年12月31日までの日付を入れてください"); return;
  }
  const r = numResult(v);
  const now = new Date();
  const today = now.getFullYear() + "-"
    + String(now.getMonth() + 1).padStart(2, "0") + "-"
    + String(now.getDate()).padStart(2, "0");
  const sub = (v > today ? "未来の日付で計算しています<br>" : "")
    + '<span style="font-family:ui-monospace,Menlo,Consolas,monospace">'
    + escH(r.steps) + "</span>";
  const detail =
    (r.master ? "<p><strong>マスターナンバーのため、ここで足すのを止めています</strong></p>" : "")
    + "<p>" + escH(NUM_EXPL[String(r.number)] || "") + "</p>"
    + '<p>計算方式によって結果が変わることがあります。<a href="#houshiki">計算方式の違い</a>をご覧ください。</p>'
    + '<p><button type="button" style="min-height:44px" onclick="var e=document.getElementById(\'bd\');e.scrollIntoView({behavior:\'smooth\',block:\'center\'});e.focus({preventScroll:true});">もう一度調べる</button></p>';
  fCard("ライフパスナンバー", String(r.number), sub, detail, r.copy);
}
if (typeof document !== "undefined") {
  document.querySelectorAll("h3").forEach(h => {
    if (h.textContent.indexOf("計算方式の違い") === 0) h.id = "houshiki";
  });
  $("fform").addEventListener("submit", e => { e.preventDefault(); runNum(); });
}
"""


def _num_js():
    expl = _explanations(
        "numerology",
        lambda h: (re.search(r"ライフパスナンバー\s*(\d+)", h) or [None, None])[1])
    if len(expl) != 12:
        raise ValueError(f"numerology explanations: {sorted(expl)}")
    return _NUM_JS.replace("__EXPL__", json.dumps(expl, ensure_ascii=False))


# ---------------------------------------------------------------- F02 九星気学
_KYU_FORM = """
<form id="fform" novalidate>
<label for="bd">生年月日</label><br>
<input type="date" id="bd" min="1920-01-01" max="2031-12-31">
<details>
<summary>生まれた時刻（わかる場合）</summary>
<label for="bt">生まれた時刻</label><br>
<input type="time" id="bt">
<p class="hint">立春・節入りの当日に生まれた場合だけ使います。空欄でも調べられます。</p>
</details>
<p class="hint">1920年1月1日から2031年12月31日までの生年月日に対応しています。入力内容は送信・保存されません。</p>
<button type="submit" style="min-height:44px">本命星を調べる</button>
</form>
"""

_KYU_JS = r"""
const STAR = ["", "一白水星", "二黒土星", "三碧木星", "四緑木星", "五黄土星",
              "六白金星", "七赤金星", "八白土星", "九紫火星"];
const KYU_EXPL = __EXPL__;
const SETSU = {315: 2, 345: 3, 15: 4, 45: 5, 75: 6, 105: 7,
               135: 8, 165: 9, 195: 10, 225: 11, 255: 0, 285: 1};
const SETSU_NAME = {315: "立春", 345: "啓蟄", 15: "清明", 45: "立夏",
                    75: "芒種", 105: "小暑", 135: "立秋", 165: "白露",
                    195: "寒露", 225: "立冬", 255: "大雪", 285: "小寒"};
const BRANCH = "子丑寅卯辰巳午未申酉戌亥".split("");
const BRANCH_PERIOD = {2: ["立春", "啓蟄"], 3: ["啓蟄", "清明"],
  4: ["清明", "立夏"], 5: ["立夏", "芒種"], 6: ["芒種", "小暑"],
  7: ["小暑", "立秋"], 8: ["立秋", "白露"], 9: ["白露", "寒露"],
  10: ["寒露", "立冬"], 11: ["立冬", "大雪"], 0: ["大雪", "小寒"],
  1: ["小寒", "立春"]};
let SEKKI = null, SETSU_LIST = null;
function setSekki(data) {
  SEKKI = data;
  SETSU_LIST = SEKKI.filter(x => x[1] in SETSU);
}
function risshun(y) {
  const hit = SEKKI.find(x => x[1] === 315 && x[0].startsWith(String(y)));
  return hit ? hit[0] : null;
}
function kyuseiYear(ymd) {
  const y = +ymd.slice(0, 4);
  const r = risshun(y);
  return (r && ymd >= r.slice(0, 10)) ? y : y - 1;
}
const honmei = y => ((11 - y % 9) % 9) || 9;
const honmeisei = ymd => honmei(kyuseiYear(ymd));
function setsuMonth(ymd) {
  let i = -1;
  for (let j = 0; j < SETSU_LIST.length && SETSU_LIST[j][0].slice(0, 10) <= ymd; j++) i = j;
  return { branch: SETSU[SETSU_LIST[i][1]], at: SETSU_LIST[i][0], lon: SETSU_LIST[i][1] };
}
function getsumei(ymd) {
  const h = honmeisei(ymd);
  const k = ((setsuMonth(ymd).branch - 2) % 12 + 12) % 12;
  const start = {1: 8, 4: 8, 7: 8, 2: 2, 5: 2, 8: 2, 3: 5, 6: 5, 9: 5}[h];
  return ((start - 1 - k) % 9 + 9) % 9 + 1;
}
function prevYmd(ymd) {
  const p = ymd.split("-").map(Number);
  const d = new Date(Date.UTC(p[0], p[1] - 1, p[2]) - 86400000);
  return d.getUTCFullYear() + "-"
    + String(d.getUTCMonth() + 1).padStart(2, "0") + "-"
    + String(d.getUTCDate()).padStart(2, "0");
}
function fmtDate(ymd) {
  const p = ymd.split("-").map(Number);
  return p[0] + "年" + p[1] + "月" + p[2] + "日";
}
function starSet(ymd) {
  const sm = setsuMonth(ymd), ky = kyuseiYear(ymd);
  const r0 = risshun(ky), r1 = risshun(ky + 1);
  return {
    honmei: STAR[honmeisei(ymd)], getsumei: STAR[getsumei(ymd)],
    kyuseiYear: ky,
    period: (r0 && r1)
      ? fmtDate(r0.slice(0, 10)) + "〜" + fmtDate(prevYmd(r1.slice(0, 10))) + "の生まれ"
      : ky + "年の立春で区切った年",
    branchName: BRANCH[sm.branch] + "月",
    branchPeriod: BRANCH_PERIOD[sm.branch][0] + "から"
      + BRANCH_PERIOD[sm.branch][1] + "の前日まで"
  };
}
function kyuseiResult(ymd, time) {
  const sm = setsuMonth(ymd), after = starSet(ymd);
  const base = { main: after, other: null, setsuName: null, setsuTime: null,
                 boundary: "none", beforeRisshun: false };
  if (sm.at.slice(0, 10) !== ymd) {
    base.mode = "normal";
    base.beforeRisshun = after.kyuseiYear < +ymd.slice(0, 4);
    return base;
  }
  const prev = starSet(prevYmd(ymd));
  base.setsuName = SETSU_NAME[sm.lon];
  base.setsuTime = sm.at.slice(11, 16);
  base.boundary = sm.lon === 315 ? "risshun" : "setsu";
  const t = (time || "").slice(0, 5);
  if (!t) { base.mode = "boundary-no-time"; base.other = prev; }
  else if (t < base.setsuTime) { base.mode = "before"; base.main = prev; base.other = after; }
  else if (t === base.setsuTime) { base.mode = "same-minute"; base.other = prev; }
  else { base.mode = "after"; }
  return base;
}
const KYU_LOAD_ERR =
  "暦のデータを読み込めませんでした。通信状況を確かめて、ページを再読み込みしてください";
async function runKyu() {
  const v = $("bd").value;
  if (!v) { fErr("生年月日を入れてください"); return; }
  const p = parseDate(v);
  if (p === null || p === "invalid") {
    fErr("存在しない日付です。もう一度ご確認ください"); return;
  }
  if (v < "1920-01-01" || v > "2031-12-31") {
    fErr("1920年1月1日から2031年12月31日までの生年月日に対応しています"); return;
  }
  if (!SEKKI) {
    try { setSekki(await loadData("sekki.json")); }
    catch (e) { fErr(KYU_LOAD_ERR); return; }
  }
  const r = kyuseiResult(v, $("bt").value);
  const m = r.main, o = r.other;
  const warn = s => '<p style="background:#fff3cd;border:1px solid #e8c87a;'
    + 'border-radius:8px;padding:.6rem .8rem">' + s + "</p>";
  let note = "";
  if (r.mode === "boundary-no-time") {
    const prevText = r.boundary === "risshun"
      ? "本命星 " + o.honmei + "・月命星 " + o.getsumei
      : "月命星 " + o.getsumei;
    note = warn("この日は" + r.setsuName + "の節入り（" + r.setsuTime
      + "・日本時間）です。このページは当日生まれを節入り後として計算しています。"
      + r.setsuTime + "より前に生まれた場合は、" + prevText + "になります。");
  } else if (r.mode === "before") {
    note = warn("生まれた時刻が節入り前のため、前の区分で表示しています（この日は"
      + r.setsuName + "の節入り " + r.setsuTime + "・日本時間です）。");
  } else if (r.mode === "same-minute") {
    note = warn("この日は" + r.setsuName + "の節入り（" + r.setsuTime
      + "・日本時間）で、生まれた時刻が節入りと同じ分のため判定できません。"
      + "前後どちらの可能性もあります。節入り後なら本命星 " + m.honmei
      + "・月命星 " + m.getsumei + "、節入り前なら本命星 " + o.honmei
      + "・月命星 " + o.getsumei + "です。");
  } else if (r.mode === "after") {
    note = "<p>生まれた時刻が節入り後のため、節入り後の区分で表示しています（この日は"
      + r.setsuName + "の節入り " + r.setsuTime + "・日本時間です）。</p>";
  } else if (r.beforeRisshun) {
    note = "<p>立春より前の生まれのため、前の年の星になります。</p>";
  }
  const detail = "<table>"
    + "<tr><th>本命星</th><td>" + escH(m.honmei) + "（" + escH(m.period) + "）</td></tr>"
    + "<tr><th>月命星</th><td>" + escH(m.getsumei) + "（" + escH(m.branchName)
    + "＝" + escH(m.branchPeriod) + "）</td></tr></table>"
    + "<p>" + escH(KYU_EXPL[m.honmei] || "") + "</p>" + note;
  fCard("本命星", escH(m.honmei),
        "月命星 " + escH(m.getsumei) + "（" + escH(m.branchName) + "）",
        detail,
        "本命星 " + m.honmei + "／月命星 " + m.getsumei + "（立春と節入りで区切る方式）");
}
if (typeof document !== "undefined") {
  loadData("sekki.json").then(setSekki).catch(() => fErr(KYU_LOAD_ERR));
  $("fform").addEventListener("submit", e => { e.preventDefault(); runKyu(); });
}
"""


def _kyu_js():
    expl = _explanations(
        "kyusei",
        lambda h: h.split("（")[0] if h.split("（")[0] in _STARS else None)
    if len(expl) != 9:
        raise ValueError(f"kyusei explanations: {sorted(expl)}")
    return _KYU_JS.replace("__EXPL__", json.dumps(expl, ensure_ascii=False))


def register(ctx):
    # title: design ch.9 minus the "| くらしデータラボ" suffix, because
    # ctx["page"] appends "| {site name}" itself.
    num_title = "数秘術ライフパスナンバー計算と早見表"
    num_desc = ("生年月日の全桁を足す方式でライフパスナンバーを計算し、途中式を表示します。"
                "年の合計早見表とナンバー別の割合つき。")
    kyu_title = "九星気学 本命星・月命星の調べ方と早見表（1930〜2026年）"
    kyu_desc = ("生年月日から九星気学の本命星と月命星を計算します。"
                "立春・節入りの時刻つき早見表と、立春生まれの注意点を掲載。")

    def build_numerology(site):
        return fortune_page(ctx, site, num_title, num_desc, _NUM_FORM, _num_js(),
                            jsonld=_jsonld(site["name"], num_desc, "numerology"))

    def build_kyusei(site):
        return fortune_page(ctx, site, kyu_title, kyu_desc, _KYU_FORM, _kyu_js(),
                            jsonld=_jsonld(site["name"], kyu_desc, "kyusei"))

    sites = [
        {"slug": "numerology", "name": "数秘術 ライフパスナンバー",
         "build": build_numerology, "needs": None,
         "source": "自前の計算ロジック（生年月日の全桁を足す方式、11・22・33は残す）",
         "licence": "前提条件をページ内に表示",
         "note": "生年月日は送信・保存されません。占いは娯楽・目安です。"},
        {"slug": "kyusei", "name": "九星気学 本命星・月命星",
         "build": build_kyusei, "needs": None,
         "source": "天文計算による節気時刻データ（/fortune-data/sekki.json）",
         "licence": "前提条件をページ内に表示",
         "note": "生年月日・時刻は送信・保存されません。占いは娯楽・目安です。"},
    ]
    desc = {
        "numerology": ("数秘術 ライフパスナンバー",
                       "生年月日の全桁を足してライフパスナンバーと途中式を計算。早見表・割合表つき"),
        "kyusei": ("九星気学 本命星・月命星",
                   "生年月日から本命星と月命星を立春・節入りで区切って計算。1930〜2026年の早見表つき"),
    }
    return sites, desc
