// node --test np_tests/p09/core.test.js
const test = require("node:test");
const assert = require("node:assert/strict");
const C = require("../../np_data/p09/core.js");

function find(rows, name) { return rows.find((r) => r.name.startsWith(name)); }

test("ケース1: 命日2023-04-10（月）", () => {
  const t = C.buildTable("2023-04-10", {});
  assert.equal(t.death, "2023年4月10日（月）");
  assert.equal(find(t.kijitsu, "初七日").date, "2023年4月16日（日）");
  assert.equal(find(t.kijitsu, "七七日").date, "2023年5月28日（日）");
  assert.equal(find(t.kijitsu, "百か日").date, "2023年7月18日（火）");
  assert.equal(find(t.nenki, "一周忌").date, "2024年4月10日（水）");
  assert.equal(find(t.nenki, "三回忌").date, "2025年4月10日（木）");
  assert.equal(find(t.nenki, "七回忌").date, "2029年4月10日（火）");
  assert.equal(find(t.nenki, "十三回忌").date, "2035年4月10日（火）");
  assert.equal(find(t.nenki, "三十三回忌").date, "2055年4月10日（土）");
  assert.equal(find(t.nenki, "五十回忌").date, "2072年4月10日（日）");
  assert.equal(t.nenki.length, 12);
});

test("ケース2: 命日2024-02-29（木）は平年で2月28日に置き換え", () => {
  const t = C.buildTable("2024-02-29", {});
  assert.equal(find(t.nenki, "一周忌").date, "2025年2月28日（金）");
  assert.match(find(t.nenki, "一周忌").note, /2月29日のため28日で表示/);
  assert.equal(find(t.nenki, "三回忌").date, "2026年2月28日（土）");
  assert.equal(find(t.nenki, "七回忌").date, "2030年2月28日（木）");
  assert.equal(find(t.nenki, "十三回忌").date, "2036年2月29日（金）");
  assert.doesNotMatch(find(t.nenki, "十三回忌").note, /28日で表示/);
});

test("ケース3: 年またぎ 2020-12-31", () => {
  const t = C.buildTable("2020-12-31", {});
  assert.equal(find(t.kijitsu, "初七日").date, "2021年1月6日（水）");
  assert.equal(find(t.kijitsu, "七七日").date, "2021年2月17日（水）");
  assert.equal(find(t.kijitsu, "百か日").date, "2021年4月9日（金）");
});

test("ケース4-7: 週末候補", () => {
  const death = C.parseISO("2024-02-29");
  assert.deepEqual(C.weekendCandidates(death, C.parseISO("2024-04-17")).map(C.fmt),
    ["2024年4月13日（土）", "2024年4月14日（日）"]);
  assert.deepEqual(C.weekendCandidates(death, C.parseISO("2025-02-28")).map(C.fmt),
    ["2025年2月22日（土）", "2025年2月23日（日）"]);
  assert.deepEqual(C.weekendCandidates(death, C.parseISO("2026-02-28")).map(C.fmt),
    ["2026年2月22日（日）", "2026年2月28日（土）"]);
  const d2 = C.parseISO("2023-04-10");
  assert.deepEqual(C.weekendCandidates(d2, C.parseISO("2023-05-28")).map(C.fmt),
    ["2023年5月27日（土）", "2023年5月28日（日）"]);
  // 命日が土曜・初七日が金曜: 前の土曜は命日当日なので出さない
  const d3 = C.parseISO("2023-04-15"); // 土曜
  assert.deepEqual(C.weekendCandidates(d3, C.parseISO("2023-04-21")).map(C.fmt),
    ["2023年4月16日（日）"]);
});

test("ケース8: 入力検証", () => {
  assert.match(C.validate(""), /入れてください/);
  assert.match(C.validate("1899-12-31"), /1900〜2100/);
  assert.match(C.validate("2101-01-01"), /1900〜2100/);
  assert.match(C.validate("2023-02-30"), /形式/);
  assert.equal(C.validate("2023-04-10"), "");
});

test("ケース9: 二十五回忌は任意表示", () => {
  const t = C.buildTable("2023-04-10", { showOptional: true });
  assert.equal(t.nenki.length, 13);
  assert.equal(find(t.nenki, "二十五回忌").iso, "2047-04-10");
});

test("ケース10-11: 和暦と元号の境目", () => {
  assert.equal(C.wareki(C.parseISO("2019-05-01")), "令和元年5月1日");
  assert.equal(C.wareki(C.parseISO("2020-05-01")), "令和2年5月1日");
  assert.equal(C.wareki(C.parseISO("1989-01-07")), "昭和64年1月7日");
  assert.equal(C.wareki(C.parseISO("1989-01-08")), "平成元年1月8日");
  assert.equal(C.wareki(C.parseISO("2019-04-30")), "平成31年4月30日");
  assert.equal(C.wareki(C.parseISO("1912-07-29")), "明治45年7月29日");
  assert.equal(C.wareki(C.parseISO("1912-07-30")), "大正元年7月30日");
  assert.equal(C.wareki(C.parseISO("1926-12-25")), "昭和元年12月25日");
});

test("CSV・テキスト出力", () => {
  const t = C.buildTable("2023-04-10", {});
  assert.match(C.toText(t), /三回忌\t満2年後\t2025年4月10日（木）/);
  const csv = C.toCsv(t);
  assert.ok(csv.startsWith("﻿"));
  assert.match(csv, /"年忌法要","三回忌","満2年後"/);
});
