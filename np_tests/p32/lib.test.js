"use strict";
// node --test np_tests/p32/ （仕様書 batch-07 No.32 テストケース1〜9＋実データ検査）
const test = require("node:test");
const assert = require("node:assert");
const fs = require("fs");
const path = require("path");
const D = path.join(__dirname, "..", "..", "np_data", "p32");
const L = require(path.join(D, "lib.js"));
const data = JSON.parse(fs.readFileSync(path.join(D, "data.json"), "utf8"));

test("1 空き家率 13.8", () => {
  assert.strictEqual(L.vacantRateTenths(138000, 1000000), 138);
});
test("2 半分は切り上げ", () => {
  assert.strictEqual(L.vacantRateTenths(1375, 10000), 138);
  assert.strictEqual(L.vacantRateTenths(1365, 10000), 137);
});
test("3 同率は同順位、次は飛ばす", () => {
  const items = [{ code: "01", vacant_rate: 21.2 }, { code: "02", vacant_rate: 21.2 },
    { code: "03", vacant_rate: 20.3 }];
  const sorted = L.sortItems(items, "vacant_rate", "desc");
  assert.deepStrictEqual(L.ranks(sorted, "vacant_rate"), [1, 1, 3]);
});
test("4 前回との差", () => {
  assert.strictEqual(L.diffTenths(13.8, 13.6), 2);
  assert.strictEqual(L.diffTenths(13.6, 13.8), -2);
});
test("5 検索「島」は5件", () => {
  const r = L.searchItems(data.items, "島", "すべて").map((i) => i.name);
  assert.deepStrictEqual(r, ["福島県", "島根県", "広島県", "徳島県", "鹿児島県"]);
});
test("6 読み検索（ひらがな・カタカナ）", () => {
  assert.deepStrictEqual(L.searchItems(data.items, "とくしま", "すべて").map((i) => i.name), ["徳島県"]);
  assert.deepStrictEqual(L.searchItems(data.items, "トクシマ", "すべて").map((i) => i.name), ["徳島県"]);
});
test("7 null は最後・順位なし", () => {
  const items = [{ code: "01", prev: { rent: null } }, { code: "02", prev: { rent: 100 } },
    { code: "03", prev: { rent: 50 } }];
  assert.deepStrictEqual(L.sortItems(items, "rent", "asc").map((i) => i.code), ["03", "02", "01"]);
  assert.deepStrictEqual(L.sortItems(items, "rent", "desc").map((i) => i.code), ["02", "03", "01"]);
  assert.strictEqual(L.ranks(L.sortItems(items, "rent", "asc"), "rent")[2], null);
});
test("8 CSV: BOM・49行・CRLF", () => {
  const csv = L.buildCsv(data.national, data.items);
  const bytes = Buffer.from(csv, "utf8");
  assert.deepStrictEqual([...bytes.slice(0, 3)], [0xef, 0xbb, 0xbf]);
  assert.strictEqual(csv.slice(1).split("\r\n").filter(Boolean).length, 49);
});
test("9 地域区分 四国は4件", () => {
  assert.strictEqual(L.searchItems(data.items, "", "四国").length, 4);
});
test("10 実データ: 全国13.8、前回13.6、徳島21.3・和歌山21.2（確報）", () => {
  assert.strictEqual(data.items.length, 47);
  assert.strictEqual(data.national.vacant_rate, 13.8);
  assert.strictEqual(data.national.prev.vacant_rate, 13.6);
  const byName = Object.fromEntries(data.items.map((i) => [i.name, i]));
  assert.strictEqual(byName["徳島県"].vacant_rate, 21.3);
  assert.strictEqual(byName["和歌山県"].vacant_rate, 21.2);
  const codes = new Set(data.items.map((i) => i.code));
  assert.strictEqual(codes.size, 47);
  data.items.forEach((i) => assert.ok(i.vacant_k <= i.total_h_k, i.name));
});
