// node --test np_tests/p08/core.test.js
const test = require('node:test');
const assert = require('node:assert');
const zlib = require('node:zlib');
const L = require('../../np_data/p08/core.js');
const opt = { allowUpscale: false, tabMargin: 4 };

test('1 本体 800x600', () => {
  const r = L.layout('body', 800, 600, opt);
  assert.deepStrictEqual([r.aw, r.ah, r.dw, r.dh, r.W, r.H, r.x, r.y], [350, 300, 350, 263, 370, 320, 10, 28]);
  assert.strictEqual(r.s, 0.4375);
});
test('2 メイン 500x1000', () => {
  const r = L.layout('main', 500, 1000, opt);
  assert.deepStrictEqual([r.aw, r.ah, r.dw, r.dh, r.W, r.H, r.x, r.y], [220, 220, 110, 220, 240, 240, 65, 10]);
});
test('3 タブ 300x100 margin4', () => {
  const r = L.layout('tab', 300, 100, opt);
  assert.deepStrictEqual([r.aw, r.ah, r.dw, r.dh, r.W, r.H, r.x, r.y], [88, 66, 88, 29, 96, 74, 4, 22]);
});
test('4 本体 100x100 拡大OFF', () => {
  const r = L.layout('body', 100, 100, opt);
  assert.deepStrictEqual([r.s, r.dw, r.dh, r.x, r.y, r.needUpscale], [1, 100, 100, 135, 110, true]);
  const u = L.layout('body', 100, 100, { allowUpscale: true, tabMargin: 4 });
  assert.deepStrictEqual([u.dw, u.dh], [300, 300]);
});
test('5 トリミング 400x400 中央200', () => {
  const w = 400, h = 400, d = new Uint8ClampedArray(w * h * 4);
  for (let y = 100; y < 300; y++) for (let x = 100; x < 300; x++) { const i = (y * w + x) * 4; d[i] = 200; d[i + 3] = 255; }
  const b = L.trimBox(d, w, h, 8);
  assert.deepStrictEqual(b, { x: 100, y: 100, w: 200, h: 200 });
  const r = L.layout('body', b.w, b.h, opt);
  assert.deepStrictEqual([r.s, r.x, r.y], [1, 85, 60]);
  assert.strictEqual(L.trimBox(new Uint8ClampedArray(16), 2, 2, 8), null);
});
test('6 枚数の提案', () => {
  assert.strictEqual(L.suggestCount(10), 16);
  assert.strictEqual(L.suggestCount(0), 8);
  assert.strictEqual(L.suggestCount(8), 8);
  assert.strictEqual(L.suggestCount(41), null);
  assert.ok(!L.isAllowedCount(10) && L.isAllowedCount(24));
  assert.deepStrictEqual([L.countBand(8), L.countBand(9), L.countBand(24), L.countBand(25), L.countBand(42)], ['1-8', '9-24', '9-24', '25-42', '25-42']);
});
test('7 容量NGの分岐', () => {
  assert.strictEqual(L.sizeNg(1048576), false);
  assert.strictEqual(L.sizeNg(1048577), true);
});

function makePng(w, h, extra) {
  const crc = (b) => L.crc32(b, 0, b.length);
  const chunk = (type, data) => {
    const t = Buffer.from(type, 'latin1'), len = Buffer.alloc(4); len.writeUInt32BE(data.length);
    const td = Buffer.concat([t, data]), c = Buffer.alloc(4); c.writeUInt32BE(crc(td));
    return Buffer.concat([len, td, c]);
  };
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 6;
  const raw = Buffer.alloc((w * 4 + 1) * h);
  const parts = [Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ihdr)];
  (extra || []).forEach((e) => parts.push(chunk(e[0], e[1])));
  parts.push(chunk('IDAT', zlib.deflateSync(raw)), chunk('IEND', Buffer.alloc(0)));
  return new Uint8Array(Buffer.concat(parts));
}
test('8 pHYs 挿入（IDATの前に1つ、値・CRC・単位）', () => {
  const out = L.insertPhys(makePng(4, 4, [['sRGB', Buffer.from([0])]]));
  const ch = L.parsePngChunks(out);
  assert.ok(ch.every((c) => c.crcOk));
  const types = ch.map((c) => c.type);
  assert.deepStrictEqual(types, ['IHDR', 'sRGB', 'pHYs', 'IDAT', 'IEND']);
  const p = ch.find((c) => c.type === 'pHYs');
  assert.strictEqual(p.length, 9);
  assert.deepStrictEqual(Array.from(out.subarray(p.offset + 8, p.offset + 17)), [0, 0, 0x0B, 0x13, 0, 0, 0x0B, 0x13, 1]);
  // 既に pHYs がある場合も1つだけ
  const twice = L.insertPhys(L.insertPhys(makePng(2, 2, [['pHYs', Buffer.from([0, 0, 0, 1, 0, 0, 0, 1, 0])]])));
  assert.strictEqual(L.parsePngChunks(twice).filter((c) => c.type === 'pHYs').length, 1);
  // 元のデータは壊れていない（zlib で展開できる）
  const idat = ch.find((c) => c.type === 'IDAT');
  assert.doesNotThrow(() => zlib.inflateSync(Buffer.from(out.subarray(idat.offset + 8, idat.offset + 8 + idat.length))));
});
test('9 背景透過: 外周の白だけ透明、閉じた白は残る', () => {
  const w = 20, h = 20, d = new Uint8ClampedArray(w * h * 4).fill(255);
  const set = (x, y, r, g, b) => { const i = (y * w + x) * 4; d[i] = r; d[i + 1] = g; d[i + 2] = b; d[i + 3] = 255; };
  // 黒い輪（5..14）の内側 (7..12) は白のまま＝閉じた白
  for (let y = 5; y <= 14; y++) for (let x = 5; x <= 14; x++) set(x, y, 0, 0, 0);
  for (let y = 7; y <= 12; y++) for (let x = 7; x <= 12; x++) set(x, y, 255, 255, 255);
  const removed = L.removeBackground(d, w, h, 20);
  const a = (x, y) => d[(y * w + x) * 4 + 3];
  assert.strictEqual(a(0, 0), 0); assert.strictEqual(a(19, 19), 0); assert.strictEqual(a(2, 10), 0);
  assert.strictEqual(a(5, 5), 255); assert.strictEqual(a(9, 9), 255);
  assert.strictEqual(removed, 400 - 100);
  // 四隅が透明なら背景色を決められず何もしない
  assert.strictEqual(L.removeBackground(new Uint8ClampedArray(16), 2, 2, 20), 0);
});
test('ZIP: 構造と並び', () => {
  const z = L.zipStore([{ name: '01.png', data: new Uint8Array([1, 2, 3]) }, { name: 'main.png', data: new Uint8Array([4]) }]);
  assert.strictEqual(Buffer.from(z).readUInt32LE(0), 0x04034b50);
  assert.strictEqual(Buffer.from(z).readUInt32LE(z.length - 22), 0x06054b50);
  assert.strictEqual(L.crc32(new Uint8Array([49, 50, 51, 52, 53, 54, 55, 56, 57])), 0xCBF43926);
});
test('役割・並び', () => {
  assert.deepStrictEqual(['stamp_01.png', 'Main.png', 'tab.png', 'x.png'].map(L.guessRole), ['body', 'main', 'tab', 'body']);
  assert.deepStrictEqual(['10.png', '2.png', '1.png'].sort(L.naturalCompare), ['1.png', '2.png', '10.png']);
  assert.ok(/^\d{4}-\d{2}-\d{2}$/.test(L.SPEC_CHECKED));
});

test('役割の推測は区切られた語だけ（指摘1）', () => {
  const g = L.guessRole;
  assert.deepStrictEqual(['domain.png', 'stable.png', 'table_01.png', 'maintenance.png', 'tabs.png'].map(g), ['body', 'body', 'body', 'body', 'body']);
  assert.deepStrictEqual(['main.png', 'MAIN.PNG', 'stamp_main.png', 'tab.png', 'tab-1.png', 'my tab.png', 'tab01.png', 'main2.png'].map(g), ['main', 'main', 'main', 'tab', 'tab', 'tab', 'tab', 'main']);
});
test('文言: 目安の明記・社名・余白（指摘2〜4）', () => {
  const fs = require('node:fs');
  const py = fs.readFileSync(require('node:path').join(__dirname, '../../np_pages/p08_line_stamp_resizer.py'), 'utf8');
  const js = fs.readFileSync(require('node:path').join(__dirname, '../../np_data/p08/app.js'), 'utf8');
  assert.ok(!py.includes('740×縦640'));
  assert.ok(py.includes('目安で、規格の数値ではありません'));
  assert.ok(!py.includes('LINEヤフー'));
  assert.ok(py.includes('LY Corporation'));
  assert.ok(!js.includes('px以上の透明な余白'));
});
