"use strict";
// node --test np_tests/p26/ （仕様書 batch-06 No.26 テストケース1〜5、7のZIP）
const test = require("node:test");
const assert = require("node:assert");
const path = require("path");
const L = require(path.join(__dirname, "..", "..", "np_data", "p26", "lib.js"));

test("1 ブレ値: 4x4 中央1画素255", () => {
  const g = new Array(16).fill(0); g[1 * 4 + 1] = 255;
  assert.strictEqual(L.laplacianVariance(g, 4, 4), 276356.25);
});
test("2 ブレ値: 一様な傾きは0", () => {
  const g = Array.from({ length: 16 }, (_, i) => i);
  assert.strictEqual(L.laplacianVariance(g, 4, 4), 0);
});
test("3 dHash: 増加=全1、反転=全0、距離64/0", () => {
  const inc = [], dec = [];
  for (let y = 0; y < 8; y++) for (let x = 0; x < 9; x++) { inc.push(x * 10); dec.push(80 - x * 10); }
  assert.deepStrictEqual(L.dhash(inc), [0xffffffff, 0xffffffff]);
  assert.deepStrictEqual(L.dhash(dec), [0, 0]);
  assert.strictEqual(L.hamming(L.dhash(inc), L.dhash(dec)), 64);
  assert.strictEqual(L.hamming(L.dhash(inc), L.dhash(inc)), 0);
});
test("4 グループ化: 距離6/40、しきい値10と5", () => {
  const items = [
    { name: "a", blur: 300, hash: [0, 0] },
    { name: "b", blur: 250, hash: [0, 0b111111] },
    { name: "c", blur: 200, hash: [0xffffffff, 0xff] }, // aとの距離40
  ];
  assert.deepStrictEqual(L.groupPhotos(items, 10).groups, [[0, 1], [2]]);
  assert.deepStrictEqual(L.groupPhotos(items, 5).groups, [[0], [1], [2]]);
});
test("5 初期の残す: ブレ疑いは外れる", () => {
  const items = [{ name: "a", blur: 300, hash: [0, 0] }, { name: "b", blur: 40, hash: [0xffffffff, 0xffffffff] }];
  const { groups } = L.groupPhotos(items, 10);
  assert.deepStrictEqual(L.initialKeep(items, groups, 100), [true, false]);
});
test("7 ZIP: 構造とCRC、ファイル名の重複回避", () => {
  const data = new TextEncoder().encode("hello");
  const zip = L.makeZip([{ name: "a.txt", data }, { name: "a.txt", data }]);
  assert.strictEqual(zip[0], 0x50); assert.strictEqual(zip[1], 0x4b); // PK
  assert.strictEqual(L.crc32(data), 0x3610a686);
  assert.deepStrictEqual(L.uniqueNames(["a.jpg", "a.jpg", "b", "b"]),
    ["a.jpg", "a_2.jpg", "b", "b_2"]);
});
