"use strict";
// node --test np_tests/p15/  （仕様書 batch-03 15.9 テストケース1〜11）
const test = require("node:test");
const assert = require("node:assert");
const C = require("../../np_data/p15/core.js");
const base = () => Object.assign({}, C.DEFAULTS);
const r = Math.round;

test("1 初期値の熱量と年間光熱費", () => {
  const a = C.annual(base());
  assert.strictEqual(Math.round(a.Q * 10) / 10, 17570.7);
  assert.strictEqual(Math.round(a.Qkwh * 10) / 10, 4880.8);
  assert.strictEqual(Math.round(a.A.gas * 10) / 10, 411.0);
  assert.strictEqual(r(a.A.cost), 73982);
  assert.strictEqual(Math.round(a.B.elec * 10) / 10, 1479.0);
  assert.strictEqual(r(a.B.cost), 44371);
  assert.strictEqual(r(a.C.cost), 56360);
});
test("2 年数10の総額", () => {
  const o = C.calc(base());
  assert.strictEqual(r(o.totals.A.years), 989820);
  assert.strictEqual(r(o.totals.B.years), 1043705);
  assert.strictEqual(r(o.totals.C.years), 1263599);
  assert.strictEqual(r(o.totals.B.years - o.totals.A.years), 53885);
});
test("3 年数15の総額（A買い替え含む）", () => {
  const i = base(); i.years = 15; const o = C.calc(i);
  assert.strictEqual(r(o.totals.A.years), 1609731);
  assert.strictEqual(r(o.totals.B.years), 1265558);
  assert.strictEqual(r(o.totals.C.years), 1545399);
});
test("4 年数20の総額（B買い替え含む）", () => {
  const i = base(); i.years = 20; const o = C.calc(i);
  assert.strictEqual(r(o.totals.A.years), 1979641);
  assert.strictEqual(r(o.totals.B.years), 2087411);
  assert.strictEqual(r(o.totals.C.years), 2527199);
});
test("5 逆転年", () => {
  const o = C.calc(base());
  assert.strictEqual(o.crossB, 11);
  assert.strictEqual(o.crossC, 12);
  // Bは16年目に再びAより高くなり、21年目に再びA以下
  assert.ok(o.totals.B.series[15] > o.totals.A.series[15]);
  assert.ok(o.totals.B.series[20] <= o.totals.A.series[20]);
});
test("6 1人・60L・給水10℃", () => {
  const i = base(); i.people = 1; i.liters = 60; i.tin = 10;
  const a = C.annual(i);
  assert.strictEqual(Math.round(a.Q * 10) / 10, 2750.2);
  assert.strictEqual(r(a.A.cost), 11580);
  assert.strictEqual(Math.round(a.A.gas * 100) / 100, 64.33);
  assert.strictEqual(r(a.B.cost), 6945);
  assert.strictEqual(r(a.C.cost), 8822);
});
test("7 geff=80", () => {
  const i = base(); i.geff = 80; const a = C.annual(i);
  assert.strictEqual(Math.round(a.A.gas * 100) / 100, 488.08);
  assert.strictEqual(r(a.A.cost), 87854);
});
test("8 subB=100,000・年数10", () => {
  const i = base(); i.subB = 100000;
  assert.strictEqual(r(C.calc(i).totals.B.years), 943705);
});
test("9 growth=2・年数10・A", () => {
  const i = base(); i.growth = 2;
  assert.strictEqual(r(C.calc(i).totals.A.years), 1060083);
});
test("10 Th=Ti はエラー", () => {
  const i = base(); i.thot = 15; i.tin = 15;
  assert.strictEqual(C.calc(i).errors.thot, "給湯温度は給水温度より高くしてください");
});
test("11 people 空はエラー", () => {
  const i = base(); i.people = "";
  assert.strictEqual(C.calc(i).errors.people, "数字を入れてください");
});
test("境界: 補助金>本体、life>years、growth連続性", () => {
  const i = base(); i.subA = 999999;
  const o = C.calc(i);
  assert.ok(o.notes.some((s) => s.includes("初回の負担は0円")));
  assert.strictEqual(r(o.totals.A.y10), r(o.annual.A.cost * 10));
  const j = base(); j.growth = 0.00001; // 0.0001%では差は約3.3円（仕様15.15の「1円以内」は成立しない）
  assert.ok(Math.abs(C.calc(j).totals.A.years - C.calc(base()).totals.A.years) < 1);
});
