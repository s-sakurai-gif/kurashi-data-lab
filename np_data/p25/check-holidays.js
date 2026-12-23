#!/usr/bin/env node
/*
 * check-holidays.js  規則（holiday-rules.js）と内閣府CSVの突き合わせ。
 * 使い方: node check-holidays.js [CSVのパス] [開始年] [終了年]
 * 既定: ./syukujitsu.csv（Shift_JIS）、2022〜2027年。全年一致なら終了コード0。
 * 不一致なら規則の側を直す（法改正の可能性）。
 */
"use strict";
const fs = require("fs");
const path = require("path");
const R = require("./holiday-rules.js");

function loadCsv(file) {
  const text = new TextDecoder("shift_jis").decode(fs.readFileSync(file));
  const byYear = {};
  text.split(/\r?\n/).slice(1).forEach((line) => {
    const m = /^(\d{4})\/(\d{1,2})\/(\d{1,2}),(.+)$/.exec(line.trim());
    if (!m) return;
    const d = m[1] + "-" + m[2].padStart(2, "0") + "-" + m[3].padStart(2, "0");
    (byYear[+m[1]] = byYear[+m[1]] || {})[d] = m[4];
  });
  return byYear;
}

function compare(csv, from, to) {
  const result = [];
  for (let y = from; y <= to; y++) {
    const rules = R.holidays(y);
    const c = csv[y] || {};
    const ra = Object.keys(rules).sort(), ca = Object.keys(c).sort();
    const missing = ca.filter((d) => !(d in rules)), extra = ra.filter((d) => !(d in c));
    result.push({ year: y, csvCount: ca.length, ruleCount: ra.length, ok: !missing.length && !extra.length && ca.length > 0, missing, extra });
  }
  return result;
}

module.exports = { loadCsv, compare };

if (require.main === module) {
  const file = process.argv[2] || path.join(__dirname, "syukujitsu.csv");
  const from = +(process.argv[3] || 2022), to = +(process.argv[4] || 2027);
  const res = compare(loadCsv(file), from, to);
  res.forEach((r) => console.log(r.year + "年: CSV " + r.csvCount + "件 / 規則 " + r.ruleCount + "件 → " + (r.ok ? "一致" : "不一致 CSVにあって規則に無い=" + r.missing + " 規則にあってCSVに無い=" + r.extra)));
  process.exit(res.every((r) => r.ok) ? 0 : 1);
}
