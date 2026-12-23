#!/usr/bin/env node
/*
 * build-renkyu.js  年別の連休カレンダーの「表」と、本文に埋める数字を作る生成スクリプト。
 *
 * 使い方（開発者が手で実行）: node build-renkyu.js <開始年> [確定年をカンマ区切り]
 *   例: node build-renkyu.js 2027            → CONFIRMED_YEARS（holiday-rules.js）を使う
 *       node build-renkyu.js 2027 2026,2027  → 確定年を指定
 * 出力: generated.json（fragment=10年分のHTML断片、vars=本文・FAQ・構造化データの数字）。
 * Python 側（np_pages/p25_renkyu_calendar_by_year.py）が generated.json を読んで
 * <!-- RENKYU:START -->〜<!-- RENKYU:END --> の間に断片を入れる。
 *
 * ■ 年1回の更新手順（毎年12月中に済ませる）
 *   1. 毎年2月、内閣府「国民の祝日について」で翌年分の掲載を確認 → syukujitsu.csv を取り直し、
 *      node check-holidays.js ./syukujitsu.csv <前年> <翌年> を実行（日付が全て一致するか）。
 *   2. 一致したら holiday-rules.js の CONFIRMED_YEARS に1年足す。不一致なら規則の側を直す（法改正の可能性）。
 *   3. 毎年1月に開始年を進めて、このスクリプトを実行する。
 *   4. sitemap.xml の lastmod を更新する。
 */
"use strict";
const fs = require("fs");
const path = require("path");
const R = require("./holiday-rules.js");

const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const jn = (a) => a.join("・");

function row3(r) {
  return '<tr data-days="' + r.days + '"><td>' + esc(R.mdw(r.start) + "〜" + R.mdw(r.end)) + "</td><td>" + r.days +
    "日</td><td>" + esc(jn(r.names)) + "</td></tr>";
}
function rowL(r) {
  let per = esc(R.mdw(r.start) + "〜" + R.mdw(r.end));
  if (r.alts && r.alts.length) {
    per += '<br><small>別の取り方: ' + r.alts.map((a) =>
      esc(R.mdw(a.start) + "〜" + R.mdw(a.end) + "（有給 " + jn(a.leave.map(R.mdw)) + "）")).join("、") + "</small>";
  }
  return '<tr data-days="' + r.days + '"><td>' + per + "</td><td>" + r.days + "日</td><td>" +
    esc(jn(r.leave.map(R.mdw))) + "</td><td>" + esc(jn(r.names)) + "</td></tr>";
}
function block(title, head, rows) {
  if (!rows.length) return "";
  return '<div class="cr-block"><h3>' + esc(title) + '</h3><div class="twrap"><table><thead><tr>' +
    head.map((h) => "<th>" + h + "</th>").join("") + "</tr></thead><tbody>" + rows.join("") + "</tbody></table></div></div>";
}

function build(startYear, confirmed) {
  confirmed = confirmed || R.CONFIRMED_YEARS;
  const years = [];
  for (let i = 0; i < 10; i++) years.push(startYear + i);
  const endYear = years[years.length - 1];
  const stats = [];
  const parts = [];
  years.forEach((y) => {
    const conf = R.isConfirmed(y, confirmed);
    const tag = conf ? "" : "（暫定：法律の規則による計算）";
    const r3 = R.runs(y, 3);
    const l1 = R.leaveWindows(y, 1, 4);
    const l2 = R.leaveWindows(y, 2, 6);
    const n4 = r3.filter((r) => r.days >= 4).length;
    const maxd = r3.reduce((m, r) => Math.max(m, r.days), 0);
    const longest = r3.filter((r) => r.days === maxd);
    const longestStr = longest.length > 3 ? maxd + "連休が" + longest.length + "回" : longest.map((r) => R.md(r.start) + "〜" + R.md(r.end)).join("・");
    stats.push({ year: y, confirmed: conf, n3: r3.length, n4: n4, maxDays: maxd, longestStr: longestStr,
      rows3: r3.length, rowsL1: l1.length, rowsL2: l2.length });
    const head3 = ["期間", "日数", "含まれる祝日"];
    const headL = ["期間", "日数", "有給にする日", "含まれる祝日"];
    parts.push(
      '<section id="y' + y + '" class="cr-year"><h2>' + y + '年の連休 <span class="cr-badge ' + (conf ? "cr-ok" : "cr-prov") + '">' +
      (conf ? "確定" : "暫定") + "</span></h2>" +
      '<p class="cr-sum">三連休以上 ' + r3.length + "回、最長" + maxd + "連休（" + esc(longestStr) + "）、4連休以上 " + n4 + "回</p>" +
      block("三連休以上" + tag, head3, r3.map(row3)) +
      block("有給を1日足すと" + tag, headL, l1.map(rowL)) +
      block("有給を2日足すと" + tag, headL, l2.map(rowL)) +
      "</section>");
  });

  // 本文に埋める例
  const inRun = (list, d) => list.find((x) => x.start <= d && d <= x.end) || null;
  const gwDate = startYear + "-05-03";
  const gw = inRun(R.runs(startYear, 3), gwDate);
  const gw1 = inRun(R.leaveWindows(startYear, 1, 4), gwDate);
  const gw2 = inRun(R.leaveWindows(startYear, 2, 6), gwDate);
  const kokumin = [];
  for (let y = startYear - 1; y <= startYear + 14; y++) {
    const h = R.holidays(y);
    Object.keys(h).sort().forEach((d) => { if (h[d] === "休日（国民の休日）") kokumin.push(d); });
  }
  const kInRange = kokumin.filter((d) => +d.slice(0, 4) >= startYear && +d.slice(0, 4) <= endYear);
  const kDate = kInRange[0] || null;
  const kRun = kDate ? inRun(R.runs(+kDate.slice(0, 4), 3), kDate) : null;
  const firstProv = years.find((y) => !R.isConfirmed(y, confirmed)) || null;

  const mdwRange = (x) => R.mdw(x.start) + "〜" + R.mdw(x.end);
  const vars = {
    startYear, endYear, firstProv,
    confirmedYears: confirmed.slice(),
    gwYear: startYear,
    gw: gw && { range: mdwRange(gw), days: gw.days, mdRange: R.md(gw.start) + "〜" + R.md(gw.end) },
    gw1: gw1 && { range: mdwRange(gw1), days: gw1.days, leave: jn(gw1.leave.map(R.mdw)), mdRange: R.md(gw1.start) + "〜" + R.md(gw1.end) },
    gw2: gw2 && { range: mdwRange(gw2), days: gw2.days, leave: jn(gw2.leave.map(R.mdw)), mdRange: R.md(gw2.start) + "〜" + R.md(gw2.end) },
    kokumin: kDate && {
      year: +kDate.slice(0, 4), date: R.mdw(kDate), range: mdwRange(kRun), mdRange: R.md(kRun.start) + "〜" + R.md(kRun.end), days: kRun.days
    },
    kokuminYears: Array.from(new Set(kokumin.map((d) => +d.slice(0, 4)))),
    stats
  };
  return { fragment: parts.join("\n"), vars };
}

module.exports = { build };

if (require.main === module) {
  const start = +process.argv[2];
  if (!(start >= 1981 && start <= 2088)) { console.error("開始年を指定してください（例: node build-renkyu.js 2027）"); process.exit(2); }
  const conf = process.argv[3] !== undefined ? process.argv[3].split(",").filter(Boolean).map(Number) : undefined;
  const out = build(start, conf);
  fs.writeFileSync(path.join(__dirname, "generated.json"), JSON.stringify(out, null, 1) + "\n");
  console.log("generated.json: " + out.fragment.length + " chars, " + out.vars.stats.length + " years");
}
