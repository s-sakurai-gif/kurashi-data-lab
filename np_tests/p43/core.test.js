const test = require('node:test');
const assert = require('node:assert');
const path = require('node:path');
const C = require(path.join(__dirname, '../../np_data/p43/src/core.js'));

function img(w, h, fn) {
  const d = new Uint8ClampedArray(w * h * 4);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const v = fn(x, y), o = (y * w + x) * 4;
    if (Array.isArray(v)) { d[o] = v[0]; d[o + 1] = v[1]; d[o + 2] = v[2]; }
    else { d[o] = d[o + 1] = d[o + 2] = v; }
    d[o + 3] = 255;
  }
  return { data: d, width: w, height: h };
}
const QUAD = { tl: { x: 100, y: 100 }, tr: { x: 500, y: 120 },
               br: { x: 480, y: 600 }, bl: { x: 80, y: 580 } };

test('1: 射影変換の出力サイズ（そのまま）', () => {
  const s = C.outputSize(QUAD, 'asis', 'auto', 200);
  assert.equal(s.w, 400); assert.equal(s.h, 480);
});
test('2: 射影変換の中心と四隅', () => {
  const H = C.homography(400, 480, QUAD);
  const c = C.mapPoint(H, 200, 240);
  assert.ok(Math.abs(c.x - 290) < 0.01 && Math.abs(c.y - 350) < 0.01);
  const corners = [[0, 0, QUAD.tl], [400, 0, QUAD.tr], [400, 480, QUAD.br], [0, 480, QUAD.bl]];
  for (const [u, v, exp] of corners) {
    const p = C.mapPoint(H, u, v);
    assert.ok(Math.abs(p.x - exp.x) < 0.01 && Math.abs(p.y - exp.y) < 0.01);
  }
});
test('3: A4の画素数とMediaBox', () => {
  assert.deepEqual(C.a4Pixels(150, false), { w: 1240, h: 1754 });
  assert.deepEqual(C.a4Pixels(200, false), { w: 1654, h: 2339 });
  assert.deepEqual(C.a4Pixels(300, false), { w: 2480, h: 3508 });
  assert.deepEqual(C.pagePoints({ isA4: true, landscape: false }, 200), { w: 595.28, h: 841.89 });
});
test('4: グレー化', () => {
  assert.equal(C.grayOf(200, 100, 50), 124);
});
test('5: くっきり補正の1画素', () => {
  assert.equal(C.crispValue(120, 150), 214);
});
test('6: 白黒のしきい値', () => {
  // 一様な明るさ200の画像に、170と185の画素を置く（窓の平均はほぼ200）
  const im = img(64, 64, () => 200);
  const set = (x, y, v) => { const o = (y * 64 + x) * 4; im.data[o] = im.data[o + 1] = im.data[o + 2] = v; };
  set(10, 10, 170); set(50, 50, 185);
  const out = C.applyFilter(im, 'mono', 10);
  assert.equal(out.data[(10 * 64 + 10) * 4], 0);
  assert.equal(out.data[(50 * 64 + 50) * 4], 255);
});
test('7: 四隅の検出', () => {
  const quad = [{ x: 40, y: 30 }, { x: 280, y: 40 }, { x: 270, y: 210 }, { x: 30, y: 200 }];
  const inside = (x, y) => {
    let s = 0;
    for (let i = 0; i < 4; i++) {
      const a = quad[i], b = quad[(i + 1) % 4];
      const c = (b.x - a.x) * (y - a.y) - (b.y - a.y) * (x - a.x);
      const sg = Math.sign(c);
      if (s === 0) s = sg; else if (sg !== 0 && sg !== s) return false;
    }
    return true;
  };
  const found = C.detectCorners(img(320, 240, (x, y) => inside(x, y) ? 255 : 0), false);
  assert.ok(found);
  const exp = { tl: quad[0], tr: quad[1], br: quad[2], bl: quad[3] };
  for (const k of ['tl', 'tr', 'br', 'bl']) {
    assert.ok(Math.abs(found[k].x - exp[k].x) <= 2 && Math.abs(found[k].y - exp[k].y) <= 2, k);
  }
  assert.equal(C.detectCorners(img(320, 240, () => 255), false), null);
});
test('8: PDFの構造（3ページ）', () => {
  const jpg = new Uint8Array([0xff, 0xd8, 0xff, 0xe0, 0x00, 0x10, 0xff, 0xd9]);
  const pdf = C.buildPdf([0, 1, 2].map(() => (
    { jpeg: jpg, width: 100, height: 140, pageW: 595.28, pageH: 841.89 })));
  const s = Buffer.from(pdf).toString('latin1');
  assert.ok(s.startsWith('%PDF-1.4'));
  assert.ok(s.trimEnd().endsWith('%%EOF'));
  assert.ok(s.includes('/Count 3'));
  assert.ok(s.includes('/Size 12'));
  assert.equal((s.match(/\/DCTDecode/g) || []).length, 3);
  const sx = +s.match(/startxref\n(\d+)/)[1];
  assert.equal(s.slice(sx, sx + 4), 'xref');
  const lines = s.slice(sx).split('\n');
  assert.equal(lines[1], '0 12');
  for (let i = 2; i < 14; i++) assert.equal(lines[i].length, 19, lines[i]); // 20バイト行（改行除く）
  // 各オブジェクトの宣言位置が表の値と一致
  for (let id = 1; id <= 11; id++) {
    const off = +lines[2 + id].slice(0, 10);
    assert.ok(s.startsWith(id + ' 0 obj', off), `obj ${id}`);
  }
});
test('10: 凸でない4点は拒否', () => {
  const bad = { tl: { x: 0, y: 0 }, tr: { x: 100, y: 0 }, br: { x: 30, y: 30 }, bl: { x: 0, y: 100 } };
  assert.equal(C.isConvexQuad(bad), false);
  assert.equal(C.quadValid(bad, 100), false);
});
test('warp: 白い紙は白いまま出力される', () => {
  const src = img(200, 200, (x, y) => (x > 40 && x < 160 && y > 40 && y < 160) ? 255 : 0);
  const q = { tl: { x: 40, y: 40 }, tr: { x: 160, y: 40 }, br: { x: 160, y: 160 }, bl: { x: 40, y: 160 } };
  const out = C.warp(src, q, 60, 60);
  assert.equal(out.data[(30 * 60 + 30) * 4], 255);
});
