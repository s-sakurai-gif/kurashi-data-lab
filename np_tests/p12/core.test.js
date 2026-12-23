"use strict";
// node --test np_tests/p12/core.test.js （仕様書 batch-03 12.9 テストケース1〜12）
const test = require("node:test");
const assert = require("node:assert");
const C = require("../../np_data/p12/core.js");
const lineStr = (l) => l.map((c) => (c.ch || "□") + (c.hung ? "[" + c.hung + "]" : "")).join("");
const lay = (t, o) => C.layout(t, Object.assign({ per: 20, indent: false, head: false }, o));

test("1 ぶら下げ/同居", () => {
  const r = lay("あ".repeat(20) + "。い");
  assert.strictEqual(lineStr(r.bodyLines[0]), "あ".repeat(19) + "あ[。]");
  assert.strictEqual(lineStr(r.bodyLines[1]), "い");
});
test("2 追い出し（」）", () => {
  const r = lay("あ".repeat(20) + "」い");
  assert.strictEqual(lineStr(r.bodyLines[0]), "あ".repeat(19));
  assert.strictEqual(lineStr(r.bodyLines[1]), "あ」い");
});
test("3 行末禁止（「）", () => {
  const r = lay("あ".repeat(19) + "「い」");
  assert.strictEqual(lineStr(r.bodyLines[0]), "あ".repeat(19) + "□");
  assert.strictEqual(r.bodyLines[0].length, 20);
  assert.strictEqual(lineStr(r.bodyLines[1]), "「い」");
});
test("4 句読点3連続は追い出し", () => {
  const r = lay("あ".repeat(20) + "。。。い");
  assert.strictEqual(lineStr(r.bodyLines[0]), "あ".repeat(19));
  assert.strictEqual(lineStr(r.bodyLines[1]), "あ。。。い");
});
test("5 。」は追い出し", () => {
  const r = lay("あ".repeat(20) + "。」い");
  assert.strictEqual(lineStr(r.bodyLines[0]), "あ".repeat(19));
  assert.strictEqual(lineStr(r.bodyLines[1]), "あ。」い");
});
test("6 あ400字下げなし=20行1枚", () => {
  const r = lay("あ".repeat(400));
  assert.strictEqual(r.bodyLines.length, 20);
  assert.strictEqual(r.pageCount, 1);
  assert.strictEqual(r.charCount, 400);
});
test("7 あ400字下げあり=21行2枚", () => {
  const r = lay("あ".repeat(400), { indent: true });
  assert.strictEqual(r.bodyLines.length, 21);
  assert.strictEqual(r.pageCount, 2);
});
test("8 段落と会話文の字下げ", () => {
  const r = lay("私は朝、公園へ行った。\n「おはよう」と声をかけた。", { indent: true });
  assert.strictEqual(lineStr(r.bodyLines[0]), "□私は朝、公園へ行った。");
  assert.strictEqual(r.bodyLines[0].length, 12);
  assert.strictEqual(lineStr(r.bodyLines[1]), "「おはよう」と声をかけた。");
  assert.strictEqual(r.bodyLines[1].length, 13);
});
test("9 数字を漢数字に", () => {
  const r = lay("2024年");
  assert.strictEqual(lineStr(r.bodyLines[0]), "二〇二四年");
  assert.strictEqual(r.bodyLines[0].length, 5);
  assert.strictEqual(lineStr(lay("3.5").bodyLines[0]), "三・五");
  assert.strictEqual(lineStr(lay("A4").bodyLines[0]), "A4");
});
test("10 用紙とマスと画素", () => {
  const a4 = C.geometry("A4", 20), b4 = C.geometry("B4", 20);
  assert.strictEqual(a4.cellMm, 9.0);
  assert.deepStrictEqual([a4.pxW, a4.pxH], [3508, 2480]);
  assert.strictEqual(b4.cellMm, 11.3);
  assert.deepStrictEqual([b4.pxW, b4.pxH], [4299, 3035]);
  assert.deepStrictEqual([a4.ptW, a4.ptH], [841.89, 595.28]);
});
test("11 PNG pHYs 11811ppm", () => {
  // 最小のPNGヘッダ（署名+IHDR 25バイト）+ 末尾ダミー
  const png = new Uint8Array(33 + 12);
  png.set([137, 80, 78, 71, 13, 10, 26, 10], 0);
  const out = C.addPhys(png, 300);
  const dv = new DataView(out.buffer, out.byteOffset);
  assert.strictEqual(String.fromCharCode(...out.subarray(37, 41)), "pHYs");
  assert.strictEqual(dv.getUint32(41), 11811);
  assert.strictEqual(dv.getUint32(45), 11811);
  assert.strictEqual(out[49], 1);
  assert.strictEqual(dv.getUint32(50), C.crc32(out.subarray(37, 50)));
  assert.strictEqual(out.length, png.length + 21);
});
test("12 200字詰めの題名・氏名位置", () => {
  const r = C.layout("本文", { per: 10, indent: true, head: true, title: "春", name: "山田" });
  assert.strictEqual(r.lines[1][1].ch, "春"); // 上から2マス目（0始まり1）
  assert.strictEqual(r.lines[2][8].ch, "田"); // 下から2マス目 per-2=8
  assert.strictEqual(r.lines[2][7].ch, "山");
});
test("PDF組み立て: ページ数と寸法が読める", () => {
  const jpg = new Uint8Array([0xff, 0xd8, 0xff, 0xd9]);
  const pdf = C.makePdf([
    { jpeg: jpg, pxW: 3508, pxH: 2480, ptW: 841.89, ptH: 595.28 },
    { jpeg: jpg, pxW: 3508, pxH: 2480, ptW: 841.89, ptH: 595.28 }]);
  const s = Buffer.from(pdf).toString("latin1");
  assert.ok(s.startsWith("%PDF-1.4"));
  assert.strictEqual((s.match(/\/Type \/Page[^s]/g) || []).length, 2);
  assert.ok(s.includes("/MediaBox [0 0 841.89 595.28]"));
  assert.ok(s.trimEnd().endsWith("%%EOF"));
  // xref のオフセットが実位置と合う
  const m = s.match(/startxref\n(\d+)/);
  assert.strictEqual(s.slice(Number(m[1]), Number(m[1]) + 4), "xref");
});
test("境界: 空・5000字超・絵文字・半角カナ・小文字2字・2桁縦中横", () => {
  assert.strictEqual(C.layout("", {}).bodyLines.length, 0);
  const long = C.layout("あ".repeat(5001), { head: false });
  assert.strictEqual(long.charCount, 5000);
  assert.ok(long.warnings.some((w) => w.includes("5000")));
  const emo = lay("あ😀い");
  assert.ok(emo.warnings.some((w) => w.includes("表示できない文字")));
  assert.strictEqual(lineStr(lay("ｱｲ").bodyLines[0]), "アイ");
  assert.deepStrictEqual(lay("abc").bodyLines[0].map((c) => c.ch), ["ab", "c"]);
  assert.deepStrictEqual(lay("12月", { digits: "pair" }).bodyLines[0].map((c) => c.ch), ["12", "月"]);
  assert.deepStrictEqual(lay("123月", { digits: "pair" }).bodyLines[0].map((c) => c.ch), ["1", "2", "3", "月"]);
});
