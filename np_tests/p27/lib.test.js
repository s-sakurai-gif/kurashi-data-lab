"use strict";
// node --test np_tests/p27/ （仕様書 batch-06 No.27 テストケース1〜8）
const test = require("node:test");
const assert = require("node:assert");
const path = require("path");
const L = require(path.join(__dirname, "..", "..", "np_data", "p27", "lib.js"));
const base = { term: 60, sb: 3000, sc: 500, taxRate: 10, taxMode: "ex",
  L: 20000, fixL: 0, pbL: 1, pcL: 10, fbL: 0, fcL: 0,
  P: 900000, fixB: 3000, pbB: 1, pcB: 10, fbB: 0, fcB: 0, R: 0 };
const t2 = { ...base, L: 12000, pbL: 3, pcL: 15, sb: 500, sc: 50,
  P: 700000, fixB: 2000, pbB: 1.5, pcB: 12 };

test("1 初期値", () => {
  const r = L.calc(base);
  assert.strictEqual(r.lease.exTax, 1680000);
  assert.strictEqual(r.buy.exTax, 1560000);
  assert.strictEqual(Math.round(r.lease.inTax), 1848000);
  assert.strictEqual(r.lease.perSheet.toFixed(2), "8.00");
  assert.strictEqual(r.buy.perSheet.toFixed(2), "7.43");
  assert.strictEqual(r.breakeven, null);
});
test("2 分岐あり x≈1.85", () => {
  const r = L.calc(t2);
  assert.strictEqual(r.lease.exTax, 855000);
  assert.strictEqual(r.buy.exTax, 901000);
  assert.ok(Math.abs(r.breakeven - 100000 / 54000) < 0.01, r.breakeven);
  assert.strictEqual(r.lease.perSheet.toFixed(2), "25.91");
  assert.strictEqual(r.buy.perSheet.toFixed(2), "27.30");
});
test("3 無料枚数", () => {
  const r = L.calc({ ...base, L: 10000, fbL: 1000, pbL: 2, sb: 1500, sc: 0,
    P: 500000, fixB: 0, pbB: 1 });
  assert.strictEqual(r.lease.exTax, 660000);
  assert.strictEqual(r.buy.exTax, 590000);
});
test("4 売却見込み", () => {
  assert.strictEqual(L.calc({ ...t2, R: 100000 }).buy.exTax, 801000);
});
test("5 期間84か月・枚数0", () => {
  const r = L.calc({ ...base, term: 84, L: 10000, sb: 0, sc: 0, P: 500000, fixB: 1000, pbL: 0, pcL: 0, pbB: 0, pcB: 0 });
  assert.strictEqual(r.lease.exTax, 840000);
  assert.strictEqual(r.buy.exTax, 584000);
  assert.strictEqual(r.lease.perSheet, null);
});
test("6 エラー", () => {
  assert.ok(L.validate({ ...base, L: -1 }).L);
  assert.ok(L.validate({ ...base, R: base.P + 1 }).R);
  assert.ok(L.validate({ ...base, term: 11 }).term);
  assert.ok(L.validate({ ...base, sb: 1.5 }).sb);
});
test("7 全角・カンマ入力", () => {
  assert.strictEqual(L.parseNum("２０，０００"), 20000);
});
test("8 税込入力", () => {
  const r = L.calc({ ...base, taxMode: "in", L: 22000, pbL: 1.1, pcL: 11,
    P: 990000, fixB: 3300, pbB: 1.1, pcB: 11 });
  assert.strictEqual(Math.round(r.lease.inTax), 1848000);
  assert.strictEqual(Math.round(r.buy.inTax), 1716000);
  assert.strictEqual(Math.round(r.lease.exTax), 1680000);
  assert.strictEqual(Math.round(r.buy.exTax), 1560000);
});
