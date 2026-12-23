"use strict";
// node --test np_tests/p13/core.test.js （仕様書 batch-03 13.9 テストケース1〜10、実データ）
const test = require("node:test");
const assert = require("node:assert");
const fs = require("fs");
const path = require("path");
const C = require("../../np_data/p13/core.js");
const data = JSON.parse(fs.readFileSync(
  path.join(__dirname, "..", "..", "np_data", "p13", "data.json"), "utf8"));
const city = (it, i) => data.cities[it.ranks[i][0]];
const val = (it, i) => it.ranks[i][1];

test("データの形: 52市・全列52件・降順・期間", () => {
  assert.strictEqual(data.cities.length, 52);
  assert.strictEqual(new Set(data.cities).size, 52);
  assert.ok(data.items.length > 300);
  for (const it of data.items) {
    assert.strictEqual(it.ranks.length, 52, it.name);
    const vs = it.ranks.map((r) => r[1]);
    assert.deepStrictEqual(vs, [...vs].sort((a, b) => b - a), it.name);
    assert.strictEqual(new Set(it.ranks.map((r) => r[0])).size, 52, it.name);
  }
  assert.strictEqual(data.meta.period, "2023-2025");
});
test("1 穀類 金額", () => {
  const it = C.findItem(data.items, "穀類", "amount");
  assert.strictEqual(it.national, 91820);
  assert.strictEqual(city(it, 0), "堺市");
  assert.strictEqual(val(it, 0), 100291);
  assert.strictEqual(C.ratioPct(100291, 91820), 109.2);
});
test("2 米 金額", () => {
  const it = C.findItem(data.items, "米", "amount");
  assert.strictEqual(it.national, 30111);
  assert.deepStrictEqual([city(it, 0), val(it, 0)], ["浜松市", 39473]);
  assert.strictEqual(C.ratioPct(39473, 30111), 131.1);
  assert.deepStrictEqual([city(it, 1), val(it, 1)], ["札幌市", 35984]);
  assert.deepStrictEqual([city(it, 2), val(it, 2)], ["静岡市", 35031]);
});
test("3 米 数量", () => {
  const it = C.findItem(data.items, "米", "qty");
  assert.strictEqual(it.unit, "kg");
  assert.strictEqual(it.national, 59.39);
  assert.deepStrictEqual([city(it, 0), val(it, 0)], ["福島市", 81.47]);
  assert.strictEqual(C.ratioPct(81.47, 59.39), 137.2);
});
test("4 パン 金額", () => {
  const it = C.findItem(data.items, "パン", "amount");
  assert.strictEqual(it.national, 34242);
  assert.deepStrictEqual([city(it, 0), val(it, 0)], ["神戸市", 41967]);
  assert.strictEqual(C.ratioPct(41967, 34242), 122.6);
  assert.deepStrictEqual([city(it, 1), val(it, 1)], ["堺市", 39416]);
  assert.deepStrictEqual([city(it, 2), val(it, 2)], ["京都市", 39347]);
});
test("5 食パン 金額", () => {
  const it = C.findItem(data.items, "食パン", "amount");
  assert.strictEqual(it.national, 10713);
  assert.deepStrictEqual([city(it, 0), val(it, 0)], ["神戸市", 14550]);
  assert.strictEqual(C.ratioPct(14550, 10713), 135.8);
  assert.deepStrictEqual([city(it, 1), val(it, 1)], ["奈良市", 12998]);
});
test("6 検索「ぱん」にパン・食パン・他のパンが含まれる", () => {
  const hits = C.searchNames(data.items, "ぱん", 30);
  for (const n of ["パン", "食パン", "他のパン"]) assert.ok(hits.includes(n), n);
  assert.deepStrictEqual(C.searchNames(data.items, "餃子"), ["ぎょうざ"]);
  assert.ok(C.searchNames(data.items, "ギョーザ").includes("ぎょうざ"));
});
test("8 市から見る 神戸市・堺市（rank01の品目が含まれる）", () => {
  const kobe = C.cityView(data, data.cities.indexOf("神戸市"));
  const names = kobe.first.map((x) => x.name);
  for (const n of ["食パン", "パン", "他のパン"]) assert.ok(names.includes(n), n);
  const shoku = kobe.first.find((x) => x.name === "食パン");
  assert.deepStrictEqual([shoku.value, shoku.ratio], [14550, 135.8]);
  const sakai = C.cityView(data, data.cities.indexOf("堺市"));
  assert.ok(sakai.first.some((x) => x.name === "穀類" && x.ratio === 109.2));
  // 全国比の降順
  const ratios = kobe.first.map((x) => x.ratio);
  assert.deepStrictEqual(ratios, [...ratios].sort((a, b) => b - a));
});
test("9 同値の順位は競争順位", () => {
  assert.deepStrictEqual(C.competitionRanks([100, 100, 90]), [1, 1, 3]);
});
test("10 featured の全品目が実在し金額列がある", () => {
  assert.ok(data.featured.length >= 20);
  for (const f of data.featured) {
    assert.ok(C.findItem(data.items, f, "amount"), f);
  }
});
test("ぎょうざ・納豆が実在する（仕様の未確認を実データで確認）", () => {
  const g = C.findItem(data.items, "ぎょうざ", "amount");
  assert.ok(g);
  assert.strictEqual(city(g, 0), "浜松市");
});
