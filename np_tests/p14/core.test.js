"use strict";
// node --test np_tests/p14/core.test.js （仕様書 batch-03 14.9 テストケース1〜8）
const test = require("node:test");
const assert = require("node:assert");
const C = require("../../np_data/p14/core.js");
const near = (a, b) => Math.abs(a - b) < 0.01;

test("1 切り出しの式 35×45", () => {
  const c = C.computeCrop({ yTop: 600, yChin: 1500, cx: 1000, W: 35, H: 45, headRatio: 0.75 });
  assert.strictEqual(c.h, 900);
  assert.strictEqual(c.Hc, 1200);
  assert.ok(near(c.Wc, 933.33));
  assert.strictEqual(c.top, 492);
  assert.strictEqual(c.bottom, 1692);
  assert.ok(near(c.left, 533.33));
  assert.ok(near(c.right, 1466.67));
  assert.deepStrictEqual([C.pxFromMm(35, 300), C.pxFromMm(45, 300)], [413, 531]);
});
test("2 切り出しの式 30×40", () => {
  const c = C.computeCrop({ yTop: 800, yChin: 2300, cx: 1500, W: 30, H: 40, headRatio: 0.75 });
  assert.strictEqual(c.Hc, 2000);
  assert.strictEqual(c.Wc, 1500);
  assert.strictEqual(c.top, 620);
  assert.strictEqual(c.left, 750);
  assert.deepStrictEqual([C.pxFromMm(30, 300), C.pxFromMm(40, 300)], [354, 472]);
});
test("3 はみ出し（上に32px・4%）", () => {
  const c = C.computeCrop({ yTop: 40, yChin: 640, cx: 500, W: 30, H: 40,
                            headRatio: 0.75, imgW: 1000, imgH: 1000 });
  assert.strictEqual(c.Hc, 800);
  assert.strictEqual(c.top, -32);
  assert.ok(Math.abs(c.overflowRatio - 0.04) < 0.001);
});
test("4 出力画素", () => {
  assert.deepStrictEqual([C.pxFromMm(30, 350), C.pxFromMm(40, 350)], [413, 551]);
  assert.deepStrictEqual([C.pxFromMm(24, 300), C.pxFromMm(30, 300)], [283, 354]);
  assert.deepStrictEqual([C.pxFromMm(89, 300), C.pxFromMm(127, 300)], [1051, 1500]);
  assert.deepStrictEqual([C.pxFromMm(210, 300), C.pxFromMm(297, 300)], [2480, 3508]);
});
test("5 smoothstep", () => {
  assert.strictEqual(C.maskAlpha(0.3), 0);
  assert.ok(Math.abs(C.maskAlpha(0.4) - 0.15625) < 1e-12);
  assert.strictEqual(C.maskAlpha(0.5), 0.5);
  assert.ok(Math.abs(C.maskAlpha(0.6) - 0.84375) < 1e-12);
  assert.strictEqual(C.maskAlpha(0.7), 1);
});
test("6 合成", () => {
  assert.deepStrictEqual(C.compose([200, 100, 50], [255, 255, 255], 0.5), [228, 178, 153]);
  assert.deepStrictEqual(C.compose([200, 100, 50], [255, 255, 255], 0), [255, 255, 255]);
  assert.deepStrictEqual(C.compose([200, 100, 50], [255, 255, 255], 1), [200, 100, 50]);
});
test("7 面付け（4用紙×3サイズ）", () => {
  const sheets = { L: [89, 127], "2L": [127, 178], hagaki: [100, 148], A4: [210, 297] };
  const expect = {
    L: { "30x40": [6, "landscape"], "35x45": [4, "portrait"], "24x30": [9, "portrait"] },
    "2L": { "30x40": [12, "portrait"], "35x45": [9, "portrait"], "24x30": [20, "portrait"] },
    hagaki: { "30x40": [9, "portrait"], "35x45": [6, "portrait"], "24x30": [15, "landscape"] },
    A4: { "30x40": [36, "portrait"], "35x45": [30, "portrait"], "24x30": [66, "landscape"] }
  };
  for (const [name, [sw, sh]] of Object.entries(sheets)) {
    for (const [w, h] of [[30, 40], [35, 45], [24, 30]]) {
      const s = C.computeSheet(sw, sh, w, h);
      const [count, orient] = expect[name][w + "x" + h];
      assert.strictEqual(s.count, count, `${name} ${w}x${h}`);
      assert.strictEqual(s.orientation, orient, `${name} ${w}x${h} 向き`);
      assert.strictEqual(s.positions.length, count);
      for (const p of s.positions) {
        assert.ok(p.x >= 0 && p.y >= 0 && p.x + w <= s.paperW + 0.001 && p.y + h <= s.paperH + 0.001);
      }
    }
  }
});
test("8 pHYs 300/350dpi", () => {
  const png = new Uint8Array(45);
  png.set([137, 80, 78, 71, 13, 10, 26, 10], 0);
  for (const [dpi, ppm] of [[300, 11811], [350, 13780]]) {
    const out = C.addPhys(png, dpi);
    const dv = new DataView(out.buffer, out.byteOffset);
    assert.strictEqual(dv.getUint32(41), ppm);
    assert.strictEqual(dv.getUint32(50), C.crc32(out.subarray(37, 50)));
  }
});
test("背景置換の色距離とα", () => {
  assert.strictEqual(C.colorDist([255, 255, 255], [255, 255, 255]), 0);
  assert.ok(Math.abs(C.colorDist([0, 0, 0], [255, 255, 255]) - 1) < 1e-9);
  assert.strictEqual(C.keyAlpha(0.05, 0.1, 0.1), 0);
  assert.ok(Math.abs(C.keyAlpha(0.15, 0.1, 0.1) - 0.5) < 1e-12);
  assert.strictEqual(C.keyAlpha(0.3, 0.1, 0.1), 1);
});
