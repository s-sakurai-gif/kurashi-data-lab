"use strict";
// node --test np_tests/p31/ （仕様書 batch-07 No.31 テストケース1〜7）
const test = require("node:test");
const assert = require("node:assert");
const path = require("path");
const L = require(path.join(__dirname, "..", "..", "np_data", "p31", "lib.js"));
const near = (a, b) => Math.abs(a - b) < 0.01;

test("1 丸印 n=2", () => {
  const l = L.layout("round", 200, 4, 2);
  assert.ok(near(l.cell, 67.98), l.cell);
  assert.ok(near(l.fontSize, 62.54), l.fontSize);
});
test("2 丸印 n=3/4/1", () => {
  assert.ok(near(L.layout("round", 200, 4, 3).cell, 48.07));
  assert.ok(near(L.layout("round", 200, 4, 4).cell, 53.74));
  assert.ok(near(L.layout("round", 200, 4, 1).cell, 107.48));
});
test("3 角印 n=4/5/9/10", () => {
  assert.strictEqual(L.layout("square", 200, 5, 4).cell, 78);
  assert.strictEqual(L.layout("square", 200, 5, 5).cell, 52);
  assert.strictEqual(L.layout("square", 200, 5, 9).cell, 52);
  assert.strictEqual(L.layout("square", 200, 5, 10).cell, 39);
});
test("4 日付整形", () => {
  assert.strictEqual(L.fmtDate("2026-12-24", "3"), "R8.12.24");
  assert.strictEqual(L.fmtDate("2019-04-30", "3"), "H31.4.30");
  assert.strictEqual(L.fmtDate("2019-05-01", "3"), "R1.5.1");
  assert.strictEqual(L.fmtDate("2026-01-05", "2"), "26.1.5");
  assert.strictEqual(L.fmtDate("2026-12-24", "1"), "2026.12.24");
});
test("5/6 PDF座標変換", () => {
  // A4 scale=1.5 画面(300,600) 90x90 → 中心pt=(230,411.89) 幅60
  const c = { x: (300 + 45) / 1.5, y: 841.89 - (600 + 45) / 1.5 };
  const r = L.toPdfRect(c, 60, 60, 0);
  assert.ok(near(r.x, 200.00) && near(r.y, 381.89), r);
  assert.deepStrictEqual(L.toPdfRect({ x: 300, y: 400 }, 60, 40, 90), { x: 320, y: 370 });
});
test("7 使えない文字", () => {
  assert.strictEqual(L.validateText("round", "山田").ok, true);
  assert.strictEqual(L.validateText("round", "山田★").ok, false);
  assert.strictEqual(L.validateText("round", "").ok, false);
  assert.strictEqual(L.validateText("round", "あいうえおかき").ok, false);
});
test("配置: 右列から縦書き", () => {
  const p = L.placements("round", ["山", "田", "太", "郎"]);
  assert.deepStrictEqual(p.items.map((i) => [i.col, i.row]), [[1, 0], [1, 1], [0, 0], [0, 1]]);
});
