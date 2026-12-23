"use strict";
// node --test np_tests/p28/ （仕様書 batch-06 No.28 テストケース1〜8）
const test = require("node:test");
const assert = require("node:assert");
const fs = require("fs");
const path = require("path");
const D = path.join(__dirname, "..", "..", "np_data", "p28");
const L = require(path.join(D, "lib.js"));
const palette = JSON.parse(fs.readFileSync(path.join(D, "palette.json"), "utf8"));
const near = (a, b) => Math.abs(a - b) < 0.01;

test("1 Lab変換", () => {
  const w = L.srgbToLab(255, 255, 255), r = L.srgbToLab(255, 0, 0),
    b = L.srgbToLab(0, 0, 255), k = L.srgbToLab(0, 0, 0);
  assert.ok(near(w[0], 100) && near(w[1], 0) && near(w[2], 0), w);
  assert.ok(near(r[0], 53.24) && near(r[1], 80.09) && near(r[2], 67.20), r);
  assert.ok(near(b[0], 32.30) && near(b[1], 79.19) && near(b[2], -107.86), b);
  assert.deepStrictEqual(k, [0, 0, 0]);
});
test("2 ΔE", () => {
  const r = L.srgbToLab(255, 0, 0), b = L.srgbToLab(0, 0, 255), k = L.srgbToLab(0, 0, 0);
  assert.ok(near(L.deltaE(r, k), 117.33), L.deltaE(r, k));
  assert.ok(near(L.deltaE(r, b), 176.31), L.deltaE(r, b));
});
const pal3 = [{ id: "r", name: "赤", hex: "#ff0000" }, { id: "b", name: "青", hex: "#0000ff" },
  { id: "w", name: "白", hex: "#ffffff" }];
const cells2x2 = [{ r: 255, g: 0, b: 0, a: 255 }, { r: 255, g: 0, b: 0, a: 255 },
  { r: 0, g: 0, b: 255, a: 255 }, { r: 255, g: 255, b: 255, a: 255 }];
test("3 2x2 個数", () => {
  const res = L.assignCells(cells2x2, pal3, 3);
  const byName = {};
  res.used.forEach((u) => { byName[pal3[u.paletteIndex].name] = u.count; });
  assert.deepStrictEqual(byName, { "赤": 2, "青": 1, "白": 1 });
  assert.strictEqual(res.background, 0);
});
test("4 透明マスは背景", () => {
  const cells = cells2x2.map((c, i) => i === 2 ? { ...c, a: 0 } : c);
  const res = L.assignCells(cells, pal3, 3);
  assert.strictEqual(res.background, 1);
  assert.strictEqual(res.used.reduce((a, u) => a + u.count, 0), 3);
});
test("5 29x29同色と予備5%", () => {
  assert.strictEqual(L.withSpare(841, 5), 884);
});
test("6 maxColorsが色数より多い", () => {
  assert.strictEqual(L.assignCells(cells2x2, pal3, 10).used.length, 3);
});
test("8 CSV: BOM・見出し・CRLF", () => {
  const res = L.assignCells(cells2x2, pal3, 3);
  const csv = L.buildCsv(res.used, pal3, 5);
  assert.strictEqual(csv.charCodeAt(0), 0xfeff);
  const lines = csv.slice(1).split("\r\n");
  assert.strictEqual(lines[0], "記号,色名,HEX,個数,予備込み個数");
  assert.strictEqual(lines.filter(Boolean).length, 4);
});
test("palette.json の形", () => {
  assert.ok(palette.length >= 25 && palette.length <= 40);
  palette.forEach((p) => assert.match(p.hex, /^#[0-9a-f]{6}$/));
});
test("PDF生成: %PDFで始まりxrefがある", () => {
  const jpeg = new Uint8Array([0xff, 0xd8, 0xff, 0xd9]);
  const pdf = L.makePdf([{ jpeg, imgW: 10, imgH: 10, pageW: 595.28, pageH: 841.89 }]);
  const s = Buffer.from(pdf).toString("latin1");
  assert.ok(s.startsWith("%PDF-1.4"));
  assert.ok(s.includes("%%EOF") && s.includes("/DCTDecode"));
});
