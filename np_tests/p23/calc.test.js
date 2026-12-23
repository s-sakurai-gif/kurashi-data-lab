const test = require('node:test');
const assert = require('node:assert');
const path = require('node:path');
const P = require(path.join(__dirname, '../../np_data/p23/calc.js'));
const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg}: ${a} vs ${b}`);

test('1: A1仕上がり594×841をA4で分割', () => {
  const port = P.planOrientation(594, 841, 'A4', 'portrait', 5, 10);
  const land = P.planOrientation(594, 841, 'A4', 'landscape', 5, 10);
  assert.equal(port.pw, 200); assert.equal(port.ph, 287);
  assert.deepEqual([port.cols, port.rows, port.count], [4, 3, 12]);
  assert.deepEqual([land.cols, land.rows, land.count], [3, 5, 15]);
  assert.equal(P.plan(594, 841, 'A4', 'auto', 5, 10).orientation, 'portrait');
});
test('2: 900×1200', () => {
  const port = P.planOrientation(900, 1200, 'A4', 'portrait', 5, 10);
  const land = P.planOrientation(900, 1200, 'A4', 'landscape', 5, 10);
  assert.deepEqual([port.cols, port.rows, port.count], [5, 5, 25]);
  assert.deepEqual([land.cols, land.rows, land.count], [4, 7, 28]);
});
test('3: 画像4000×3000、幅120cmは横向き採用、約84.7dpi', () => {
  const f = P.finishSize(4000, 3000, 'width', 120);
  near(f.W, 1200, 1e-9, 'W'); near(f.H, 900, 1e-9, 'H');
  const port = P.planOrientation(f.W, f.H, 'A4', 'portrait', 5, 10);
  const land = P.planOrientation(f.W, f.H, 'A4', 'landscape', 5, 10);
  assert.equal(port.count, 28); assert.equal(land.count, 25);
  assert.equal(P.plan(f.W, f.H, 'A4', 'auto', 5, 10).orientation, 'landscape');
  near(P.imageDpi(4000, 1200), 84.7, 0.1, 'dpi');
  assert.equal(P.dpiClass(P.imageDpi(4000, 1200)), '近くで見ると粗い');
});
test('4: 420×297、余白4mm・のりしろ5mmは横向き', () => {
  const port = P.planOrientation(420, 297, 'A4', 'portrait', 4, 5);
  const land = P.planOrientation(420, 297, 'A4', 'landscape', 4, 5);
  assert.equal(port.count, 6); assert.equal(land.count, 4);
  assert.equal(P.plan(420, 297, 'A4', 'auto', 4, 5).orientation, 'landscape');
});
test('5: 境界（580mmと580.1mm、190×270は1枚）', () => {
  assert.equal(P.planOrientation(580, 287, 'A4', 'portrait', 5, 10).cols, 3);
  assert.equal(P.planOrientation(580.1, 287, 'A4', 'portrait', 5, 10).cols, 4);
  assert.equal(P.plan(190, 270, 'A4', 'auto', 5, 10).count, 1);
});
test('6: 500×500は縦横とも6枚で縦採用', () => {
  const p = P.plan(500, 500, 'A4', 'auto', 5, 10);
  assert.equal(p.count, 6); assert.equal(p.orientation, 'portrait');
});
test('7: 3000×3000は176枚で上限超え', () => {
  const p = P.plan(3000, 3000, 'A4', 'auto', 5, 10);
  assert.equal(p.count, 176);
  assert.ok(p.count > P.MAX_TILES);
});
test('8: 1枚分の切り出し（画像3000×4000、900×1200）', () => {
  const plan = P.planOrientation(900, 1200, 'A4', 'portrait', 5, 10);
  const tile = plan.tiles.find(t => t.r === 1 && t.c === 2);
  assert.deepEqual([tile.x0, tile.y0, tile.w, tile.h], [380, 277, 200, 287]);
  const dpiOut = Math.min(150, P.imageDpi(3000, 900));
  near(dpiOut, 84.7, 0.1, 'dpiOut');
  const px = P.tilePixels(tile, 3000, 4000, 900, 1200, dpiOut);
  near(px.sx, 1266.7, 0.1, 'sx'); near(px.sy, 923.3, 0.1, 'sy');
  near(px.sw, 666.7, 0.1, 'sw'); near(px.sh, 956.7, 0.1, 'sh');
  assert.equal(px.tw, 667); assert.equal(px.th, 957);
  const last = plan.tiles.find(t => t.r === 4 && t.c === 4);
  assert.deepEqual([last.x0, last.y0, last.w, last.h], [760, 1108, 140, 92]);
});
test('9: pdf-libでPDFを作り、ページ数と寸法を読み戻す', async () => {
  const { PDFDocument } = require(path.join(__dirname, '../../np_data/p23/vendor/pdf-lib.min.js'));
  const doc = await PDFDocument.create();
  const plan = P.plan(594, 841, 'A4', 'auto', 5, 10);
  plan.tiles.forEach(() => doc.addPage([P.mmToPt(plan.paperW), P.mmToPt(plan.paperH)]));
  const bytes = await doc.save();
  const back = await PDFDocument.load(bytes);
  assert.equal(back.getPageCount(), 12);
  const { width, height } = back.getPage(0).getSize();
  near(width, 595.28, 0.01, 'A4 width pt');
  near(height, 841.89, 0.01, 'A4 height pt');
});
