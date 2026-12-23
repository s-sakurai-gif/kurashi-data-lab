"use strict";
// node --test np_tests/p16/core.test.js （仕様書 batch-04 No.16 テストケース1〜10）
const test = require("node:test");
const assert = require("node:assert");
const C = require("../../np_data/p16/core.js");
const near = (a, b, e) => Math.abs(a - b) < (e || 0.01);

test("1 和暦", () => {
  assert.strictEqual(C.wareki("2026-12-24"), "令和八年十二月二十四日");
});
test("2 和暦境界", () => {
  assert.strictEqual(C.wareki("2019-05-01"), "令和元年五月一日");
  assert.strictEqual(C.wareki("2019-04-30"), "平成三十一年四月三十日");
  assert.strictEqual(C.wareki("2020-10-10"), "令和二年十月十日");
  assert.strictEqual(C.wareki("1926-12-25"), "昭和元年十二月二十五日");
  assert.strictEqual(C.wareki("1926-12-24"), null);
  assert.strictEqual(C.dateLabel("1926-12-24", "wareki"), "一九二六年十二月二十四日");
  assert.strictEqual(C.dateLabel("2026-12-24", "blank"), "");
});
test("3 名前フィットと題字", () => {
  assert.deepStrictEqual(C.nameFit(4), { size: 22, ls: 0.2 });
  assert.ok(near(C.nameFit(8).size, 15.96));
  assert.ok(near(C.nameFit(12).size, 10.563, 0.001));
  assert.strictEqual(C.nameFit(13).size, 10);
  assert.ok(near(C.nameFit(13).ls, 0.1667, 0.001));
  assert.deepStrictEqual(C.nameFit(15), { size: 10, ls: 0 });
  assert.strictEqual(C.nameFit(16), null);
  assert.strictEqual(C.titleSize(2), 26);
  assert.ok(near(C.titleSize(4), 12.73));
  assert.ok(near(C.titleSize(3), 17.5));
  // 16字で空白1つ（各側8字）→2列
  const spec = { kind: "賞状", award: "一等賞", body: "本文です", date: "2026-12-24",
                 giver: "○○小学校", honor: "殿" };
  const r = C.layout(spec, "あいうえおかき くけこさしすせ"); // 7+1+7+敬称1=16字
  assert.strictEqual(r.twoColumn, true);
  assert.deepStrictEqual(r.errors, []);
  const nameItems = r.items.filter((i) => i.x > 140);
  assert.ok(nameItems.length >= 15);
  // 名前の列が賞の名前（x=140）の列と重ならない
  assert.ok(Math.min(...nameItems.map((i) => i.x)) > 140);
  // 空白なし16字はエラー
  const r2 = C.layout(spec, "あいうえおかきくけこさしすせそ"); // 15+敬称=16
  assert.ok(r2.errors.some((e) => e.includes("名前が長すぎます")));
});
test("4 用紙寸法", () => {
  const a4 = C.paperDims("A4"), b4 = C.paperDims("B4");
  assert.ok(near(a4.ptW, 595.276) && near(a4.ptH, 841.890));
  assert.ok(near(b4.ptW, 728.504) && near(b4.ptH, 1031.811));
  assert.deepStrictEqual([a4.pxW, a4.pxH], [2480, 3508]);
  assert.deepStrictEqual([b4.pxW, b4.pxH], [3035, 4299]);
  assert.ok(near(b4.k, 1.22381, 0.0001));
});
test("5 一括3ページPDF", () => {
  const jpg = new Uint8Array([0xff, 0xd8, 0xff, 0xd9]);
  const dims = C.paperDims("A4");
  const pdf = C.makePdf([0, 1, 2].map(() => ({
    jpeg: jpg, pxW: dims.pxW, pxH: dims.pxH, ptW: dims.ptW, ptH: dims.ptH })));
  const s = Buffer.from(pdf).toString("latin1");
  assert.strictEqual((s.match(/\/Type \/Page[^s]/g) || []).length, 3);
  assert.ok(s.includes("/Count 3"));
  const parsed = C.parseNames("山田 太郎\n\n鈴木 花子\n\n佐藤 次郎\n");
  assert.strictEqual(parsed.names.length, 3);
});
test("6 CSVヘッダ除去", () => {
  const r = C.parseNames("氏名,学年\n山田 太郎,3\n鈴木 花子,4\n");
  assert.deepStrictEqual(r.names, ["山田 太郎", "鈴木 花子"]);
  const dup = C.parseNames("山田 太郎\n山田 太郎\n");
  assert.strictEqual(dup.duplicates, 1);
});
test("7 禁則", () => {
  const cols1 = C.wrapBody("あ".repeat(12) + "。", 22);
  assert.strictEqual(cols1.length, 1);
  const cols2 = C.wrapBody("あ".repeat(21) + "い」", 22);
  assert.strictEqual(cols2.length, 2);
  assert.deepStrictEqual(cols2[1].map((c) => c.ch), ["い", "」"]);
  const cols3 = C.wrapBody("あ".repeat(22) + "。", 22);
  assert.strictEqual(cols3.length, 1);
  assert.strictEqual(cols3[0][21].hung, "。");
});
test("9 数字の漢数字化", () => {
  assert.strictEqual(C.convertDigits("第1回 かけっこ 10位"), "第一回 かけっこ 十位");
  assert.strictEqual(C.convertDigits("2026年"), "二〇二六年");
  assert.strictEqual(C.convertDigits("007"), "〇〇七");
  assert.strictEqual(C.convertDigits("24"), "二十四");
  assert.strictEqual(C.convertDigits("100"), "百");
  assert.strictEqual(C.convertDigits("1,200"), "千二百");
  assert.strictEqual(C.convertDigits("200"), "二百");
  assert.strictEqual(C.convertDigits("11"), "十一");
});
test("10 件数上限の判定材料（201行）", () => {
  const text = Array.from({ length: 201 }, (_, i) => "名前" + i).join("\n");
  assert.strictEqual(C.parseNames(text).names.length, 201);
});
test("配置: 題字中央・名前列・日付列の位置", () => {
  const spec = { kind: "賞状", award: "かけっこ 一等賞",
                 body: "あなたは 運動会のかけっこで すばらしい成績を収められました",
                 date: "2026-12-24", giver: "○○小学校 運動会実行委員会", honor: "殿" };
  const r = C.layout(spec, "山田 太郎");
  assert.deepStrictEqual(r.errors, []);
  const title = r.items.filter((i) => i.x === 105);
  assert.deepStrictEqual(title.map((i) => i.ch), ["賞", "状"]);
  const date = r.items.filter((i) => i.x === 55);
  assert.strictEqual(date.map((i) => i.ch).join(""), "令和八年十二月二十四日");
  for (const i of r.items) {
    assert.ok(i.x > 13 && i.x < 197 && i.y > 10 && i.y < 287, JSON.stringify(i));
  }
});
