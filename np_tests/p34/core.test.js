const test = require('node:test');
const assert = require('node:assert');
const path = require('node:path');
const B = require(path.join(__dirname, '../../np_data/p34/src/core.js'));
const near = (a, b, eps = 1e-9) => assert.ok(Math.abs(a - b) <= eps, `${a} != ${b}`);

test('1: tuck 100x60x40 t=0.5', () => {
  const [part] = B.buildNet('tuck', {L:100,W:60,H:40,t:0.5,g:12,tuckLen:15,face:'outer'});
  near(part.width, 334.0); near(part.height, 191.5);
  near(part.panels.Lt, 100.5); near(part.panels.Wt, 60.5); near(part.panels.Ht, 40.5);
});
test('2: tuck t=0', () => {
  const [part] = B.buildNet('tuck', {L:100,W:60,H:40,t:0,g:12,tuckLen:15,face:'outer'});
  near(part.width, 332.0); near(part.height, 190.0);
});
test('3: tray+lid', () => {
  const [tray, lid] = B.buildNet('tray', {L:100,W:60,H:30,t:0.5,g:10,clr:0.5,Hl:20,face:'outer'});
  near(tray.width, 161.0); near(tray.height, 121.0);
  near(lid.width, 143.0); near(lid.height, 103.0);
  const [big] = B.buildNet('tray', {L:100,W:60,H:30,t:0.5,g:35,clr:0.5,Hl:20,face:'outer'});
  assert.ok(big.width > 161.0 || big.height > 121.0);
});
test('4: tab()', () => {
  assert.deepEqual(B.tab([0,0],[0,50],[-1,0],10), [[0,0],[-10,10],[-10,40],[0,50]]);
});
test('5: paginate A4/A3', () => {
  const a4 = B.paginate(334.0, 191.5, 'A4', 5, 10);
  assert.equal(a4.pages, 2); assert.equal(a4.orientation, 'landscape');
  assert.equal(B.paginate(334.0, 191.5, 'A3', 5, 10).pages, 1);
});
test('7: PDF mm->pt と 50mm目盛り', () => {
  near(100 * B.MM, 283.46, 0.01); near(50 * B.MM, 141.73, 0.01);
  const parts = B.buildNet('tuck', {L:100,W:60,H:40,t:0.5,g:12,tuckLen:15,face:'outer'});
  const pages = B.pdfPages(parts, 'A4', 5, 10, {cut:true,fold:true,glue:true,text:true});
  assert.equal(pages.length, 2);
  const bytes = B.toPdfBytes(pages);
  const s = Buffer.from(bytes).toString('latin1');
  assert.ok(s.startsWith('%PDF-1.4'));
  assert.ok(s.includes('/MediaBox [0 0 841.89 595.28]')); // A4横
  assert.ok(s.includes('(50mm)')); assert.ok(s.includes('(1/2)')); assert.ok(s.includes('(2/2)'));
  assert.ok(s.trimEnd().endsWith('%%EOF'));
});
test('8: SVG groups / face', () => {
  const lines = {cut:true,fold:true,glue:true,text:true};
  const [outer] = B.buildNet('tuck', {L:100,W:60,H:40,t:0.5,g:12,tuckLen:15,face:'outer'});
  const svg = B.buildSvg(outer, lines);
  assert.ok(svg.includes('<g id="cut"')); assert.ok(svg.includes('<g id="fold-mountain"'));
  assert.ok(svg.includes('width="334mm"'));
  const [inner] = B.buildNet('tuck', {L:100,W:60,H:40,t:0.5,g:12,tuckLen:15,face:'inner'});
  const svg2 = B.buildSvg(inner, lines);
  assert.ok(svg2.includes('<g id="fold-valley" stroke="#06c" fill="none" stroke-width="0.25" stroke-dasharray="3 2"><line'));
});
test('幾何: 座標が有限・外接矩形の左上が原点', () => {
  for (const [type, p] of [['tuck',{L:80,W:50,H:30,t:0.3,g:10,tuckLen:12,face:'outer'}],
                           ['tray',{L:80,W:50,H:30,t:0.3,g:10,clr:0.5,Hl:15,face:'outer'}]]) {
    for (const part of B.buildNet(type, p)) {
      const b = B.bbox(part.prims.filter(x => x.kind !== 'text'));
      near(b.minX, 0, 1e-9); near(b.minY, 0, 1e-9);
      for (const prim of part.prims) {
        const pts = prim.pts || (prim.from ? [prim.from, prim.to] : [prim.at]);
        pts.forEach(q => { assert.ok(isFinite(q[0]) && isFinite(q[1])); });
      }
    }
  }
});
