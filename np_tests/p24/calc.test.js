const test = require('node:test');
const assert = require('node:assert');
const path = require('node:path');
const F = require(path.join(__dirname, '../../np_data/p24/calc.js'));
const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg}: ${a} vs ${b}`);

test('1: 開口部（ドア80×200）', () => {
  let r = F.opening([60, 70, 180], 80, 200); // 冷蔵庫
  assert.equal(r.ok, true); near(r.margin, 20.0, 0.05, 'fridge margin');
  assert.equal(F.grade(r.ok, r.margin), '○');
  r = F.opening([200, 90, 85], 80, 200); // ソファ
  assert.equal(r.ok, false); near(r.need, 5.0, 0.05, 'sofa need');
  r = F.opening([204, 94, 89], 80, 200); // ソファ＋余裕2cm
  assert.equal(r.ok, false); near(r.need, 9.0, 0.05, 'sofa+margin need');
  r = F.opening([210, 230, 5], 80, 200); // 板を斜めに
  assert.equal(r.ok, true); near(r.margin, 1.6, 0.05, 'board margin');
  assert.equal(F.grade(r.ok, r.margin), '△');
  r = F.opening([205, 100, 30], 80, 200);
  assert.equal(r.ok, true); near(r.margin, 50.0, 0.05, 'margin 50');
});
test('2: fits と delta', () => {
  assert.equal(F.fits(210, 5, 200, 80), true);
  near(F.delta(210, 5, 200, 80), -1.607, 0.01, 'delta board');
  assert.equal(F.fits(205, 30, 200, 80), false);
  near(F.delta(205, 30, 200, 80), 5.0, 0.01, 'delta 205');
  assert.equal(F.fits(215, 30, 200, 80), false);
  near(F.delta(215, 30, 200, 80), 13.94, 0.05, 'delta 215');
});
test('3: 曲がり角のLmax', () => {
  near(F.cornerLmax(90, 90, 0).lmax, 254.56, 0.05, 't=0');
  near(F.cornerLmax(90, 90, 40).lmax, 174.56, 0.05, 't=40');
  near(F.cornerLmax(80, 100, 60).lmax, 133.12, 0.05, '80/100 t=60');
  near(F.cornerLmax(100, 80, 30).lmax, 193.79, 0.05, '100/80 t=30');
});
test('4: 曲がり角の判定', () => {
  let r = F.corner([200, 90, 85], 90, 90, 240); // ソファ
  assert.equal(r.ok, true); assert.equal(r.mode, 'straight');
  near(r.margin, 0, 0.05, 'sofa corner margin');
  assert.equal(F.grade(r.ok, r.margin), '△');
  r = F.corner([204, 94, 89], 90, 90, 240); // 余裕2cm
  assert.equal(r.ok, false); near(r.need, 4.0, 0.1, 'sofa+margin corner need');
  r = F.corner([150, 70, 72], 80, 75, 230); // 机
  assert.equal(r.ok, true); near(r.lmax, 78.94, 0.05, 'desk lmax');
  near(r.margin, 6.9, 0.1, 'desk margin');
  r = F.corner([150, 70, 72], 80, 75, 140); // 机・高さ上限140
  assert.equal(r.ok, false); near(r.need, 25.1, 0.15, 'desk low need');
  r = F.corner([210, 100, 40], 90, 90, 230); // ベッド
  assert.equal(r.ok, true); near(r.lmax, 174.56, 0.05, 'bed lmax');
  near(r.margin, 74.6, 0.1, 'bed margin');
});
test('5: 階段（幅80・蹴上げ18・踏面24・頭上200）', () => {
  const s = F.stairs([60, 70, 180], 80, 18, 24, 200, false);
  near(s.phiDeg, 36.87, 0.01, 'phi');
  near(s.hp, 160, 0.05, 'hp');
  assert.equal(s.ok, true); near(s.margin, 20.0, 0.05, 'fridge stairs');
  const s2 = F.stairs([200, 90, 85], 80, 18, 24, 200, false);
  assert.equal(s2.ok, false); near(s2.need, 5.0, 0.05, 'sofa stairs need');
});
test('6: エレベーター（かご110×140×220・出入口80×210）', () => {
  let r = F.elevator([60, 50, 180], [110, 140, 220], 80, 210);
  assert.equal(r.ok, true); near(r.cage.margin, 40, 0.05, 'cage margin');
  r = F.elevator([80, 60, 225], [110, 140, 220], 80, 210);
  assert.equal(r.ok, false); near(r.need, 5.0, 0.05, 'need 5');
  r = F.elevator([80, 60, 235], [110, 140, 220], 80, 210);
  assert.equal(r.ok, false); near(r.need, 15.0, 0.05, 'need 15');
});
test('7: Carver判定と角度総当たりの一致（乱数3000組）', () => {
  // 角度θで傾けたときの外接寸法が穴に収まるか、を0.05度刻みで総当たり
  function brute(p, q, a, b) {
    if (p < q) [p, q] = [q, p];
    if (a < b) [a, b] = [b, a];
    for (let d = 0; d <= 90; d += 0.05) {
      const th = d * Math.PI / 180, c = Math.cos(th), s = Math.sin(th);
      const w = p * c + q * s, h = p * s + q * c;
      if ((w <= a + 1e-9 && h <= b + 1e-9) || (w <= b + 1e-9 && h <= a + 1e-9)) return true;
    }
    return false;
  }
  let seed = 123456789;
  const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
  let checked = 0, skipped = 0;
  for (let i = 0; i < 3000; i++) {
    const p = 20 + rnd() * 280, q = 5 + rnd() * (p - 5);
    const a = 40 + rnd() * 260, b = 20 + rnd() * (a - 20);
    // 境界すれすれ（|delta|<0.5）は総当たりの刻み誤差があるため除く
    if (Math.abs(F.delta(p, q, a, b)) < 0.5) { skipped++; continue; }
    assert.equal(F.fits(p, q, a, b), brute(p, q, a, b),
      `p=${p.toFixed(1)} q=${q.toFixed(1)} a=${a.toFixed(1)} b=${b.toFixed(1)}`);
    checked++;
  }
  assert.ok(checked > 2500, `checked=${checked} skipped=${skipped}`);
});
