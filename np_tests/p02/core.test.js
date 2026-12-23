// node --test np_tests/p02/core.test.js
const test = require("node:test");
const assert = require("node:assert/strict");
const C = require("../../np_data/p02/core.js");

test("normalizeText: 全角・半角・空白・大文字小文字", () => {
  assert.equal(C.normalizeText("ＩＤ： １２３ ４５６").text, "id:123456");
  const n = C.normalizeText("A　B"); // 全角空白は除く
  assert.equal(n.text, "ab");
  assert.deepEqual(n.map, [0, 2]);
});

test("normalizeText: 正規化で文字数が変わる文字（㈱ → (株)）は元の位置に戻せる", () => {
  const n = C.normalizeText("x㈱y");
  assert.equal(n.text, "x(株)y");
  assert.deepEqual(n.map, [0, 1, 1, 1, 2]);
});

test("parseTerms: カンマ（半角・全角・読点）で分け、空は捨てる", () => {
  assert.deepEqual(C.parseTerms("氏名, 口座番号，住所、 ,"), ["氏名", "口座番号", "住所"]);
  assert.deepEqual(C.parseTerms("   "), []);
});

test("findMatchItems: 項目をまたぐ語句は両方の項目を選ぶ", () => {
  const items = [{ str: "NAME: TA" }, { str: "RO TEST" }, { str: "ID: 1234567890" }];
  const pt = C.buildPageText(items);
  const m1 = C.findMatchItems(pt, C.uniqNormalizedTerms(["taro"]));
  assert.equal(m1.count, 1);
  assert.deepEqual(m1.items, [0, 1]);
  const m2 = C.findMatchItems(pt, C.uniqNormalizedTerms(["１２３４５６７８９０"]));
  assert.equal(m2.count, 1);
  assert.deepEqual(m2.items, [2]);
  const m3 = C.findMatchItems(pt, C.uniqNormalizedTerms(["nothing"]));
  assert.equal(m3.count, 0);
});

test("findMatchItems: 空文字の項目・マーカー項目を飛ばしても対応がずれない", () => {
  const items = [{ type: "beginMarkedContent" }, { str: "" }, { str: "AB" }, { str: "CD" }];
  const pt = C.buildPageText(items);
  assert.deepEqual(C.findMatchItems(pt, ["bc"]).items, [2, 3]);
});

test("itemRect: 水平の文字は幅=width+1、高さ=1.3×height（基準線の下0.3・上1.0、左右に0.5ptずつ）", () => {
  const r = C.itemRect({ transform: [14, 0, 0, 14, 72, 700], width: 100, height: 14 });
  assert.ok(Math.abs(r.x - 71.5) < 1e-9 && Math.abs(r.w - 101) < 1e-9);
  assert.ok(Math.abs(r.y - (700 - 4.2)) < 1e-9);
  assert.ok(Math.abs(r.h - 14 * 1.3) < 1e-9);
});

test("itemRect: 90度回転した文字でも外接矩形になる", () => {
  // 文字の進行方向が +y（反時計回り90度）
  const r = C.itemRect({ transform: [0, 10, -10, 0, 200, 100], width: 50, height: 10 });
  // 進行方向 u=(0,1)、上方向 v=(-1,0)。x は 200-10 .. 200+3、y は 100 .. 150
  assert.ok(Math.abs(r.x - 189.5) < 1e-9);
  assert.ok(Math.abs(r.w - 14) < 1e-9);
  assert.ok(Math.abs(r.y - 100) < 1e-9);
  assert.ok(Math.abs(r.h - 50) < 1e-9);
});

test("rectTooSmall: 幅・高さがともに3pt未満のときだけ無視", () => {
  assert.equal(C.rectTooSmall({ w: 2.9, h: 2.9 }), true);
  assert.equal(C.rectTooSmall({ w: 2.9, h: 3 }), false);
  assert.equal(C.rectTooSmall({ w: 100, h: 1 }), false);
});

test("rectFromPoints: 4隅の最小・最大", () => {
  assert.deepEqual(C.rectFromPoints([10, 50], [4, 20]), { x: 4, y: 20, w: 6, h: 30 });
});

test("computeRaster: A4 200dpi はそのまま", () => {
  const r = C.computeRaster(200, 595.28, 841.89);
  assert.equal(r.dpi, 200);
  assert.equal(r.lowered, false);
  assert.equal(r.Wpx, Math.ceil(595.28 * 200 / 72));
});

test("computeRaster: A0 300dpi は面積上限まで下げる（仕様のテスト7）", () => {
  const w = 2384, h = 3370; // A0（pt）
  const r = C.computeRaster(300, w, h);
  assert.ok(r.Wpx * r.Hpx <= 16000000, `${r.Wpx}x${r.Hpx}`);
  assert.ok(r.Wpx <= 8000 && r.Hpx <= 8000);
  assert.equal(r.lowered, true);
});

test("computeRaster: 目標を16,000,000にすると超える例（仕様の根拠）で、15,900,000は超えない", () => {
  // A0・300dpi を面積16,000,000で切ると、ceil で 3365x4757=16,007,305 になる（仕様書の記述）
  const s = Math.sqrt(16000000 / (2384 * 3370));
  assert.ok(Math.ceil(2384 * s) * Math.ceil(3370 * s) > 16000000);
  for (const [w, h] of [[2384, 3370], [595.28, 841.89], [1684, 2384], [5000, 300], [300, 5000]]) {
    const r = C.computeRaster(300, w, h);
    assert.ok(r.Wpx * r.Hpx <= 16000000, `${w}x${h} -> ${r.Wpx}x${r.Hpx}`);
    assert.ok(r.Wpx <= 8001 && r.Hpx <= 8001);
  }
});

test("rectToPixels: 余白を足し、外側へ丸める（左上floor・右下ceil）", () => {
  // 用紙 100x200pt、scale 2、y反転（画面は上が原点）
  const H = 200, sc = 2;
  const conv = (x, y) => [x * sc, (H - y) * sc];
  const b = C.rectToPixels({ x: 10.2, y: 20.3, w: 30, h: 10 }, 2, conv, 200, 400);
  // x: 8.2*2=16.4 -> 16, 42.2*2=84.4 -> 85 ; y画面: (200-32.3)*2=335.4 -> 335 .. (200-18.3)*2=363.4 -> 364
  assert.deepEqual(b, { x0: 16, y0: 335, x1: 85, y1: 364 });
});

test("rectToPixels: 画像の外へははみ出さない", () => {
  const conv = (x, y) => [x, 100 - y];
  const b = C.rectToPixels({ x: -5, y: -5, w: 500, h: 500 }, 2, conv, 100, 100);
  assert.deepEqual(b, { x0: 0, y0: 0, x1: 100, y1: 100 });
});

test("shrinkBox: 内側へ丸め、小さすぎれば null", () => {
  assert.deepEqual(C.shrinkBox({ x0: 10.2, y0: 10.2, x1: 50.7, y1: 30.7 }, 2, 100, 100), { x0: 13, y0: 13, x1: 48, y1: 28 });
  assert.equal(C.shrinkBox({ x0: 10, y0: 10, x1: 13, y1: 30 }, 2, 100, 100), null);
});

test("ファイル名: 使えない文字は _ にし、既定は <元の名前>_黒塗り.pdf", () => {
  assert.equal(C.defaultOutName("源泉徴収票.pdf"), "源泉徴収票_黒塗り.pdf");
  assert.equal(C.defaultOutName("a/b:c.PDF"), "a_b_c_黒塗り.pdf");
  assert.equal(C.finalOutName("  ", "x.pdf"), "x_黒塗り.pdf");
  assert.equal(C.finalOutName("out", "x.pdf"), "out.pdf");
  assert.equal(C.finalOutName("a*b?.pdf", "x.pdf"), "a_b_.pdf");
});

test("findTermsInPages: 全角半角・大文字小文字を同じとみなしページ番号を返す", () => {
  const f = C.findTermsInPages(["abc", "ID: １２３４５６７８９０", "x"], C.uniqNormalizedTerms(["1234567890", "SECRET"]));
  assert.deepEqual(f, [{ page: 2, term: "1234567890" }]);
});
