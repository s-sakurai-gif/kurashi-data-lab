const test = require('node:test');
const assert = require('node:assert');
const path = require('node:path');
const fs = require('node:fs');
const C = require(path.join(__dirname, '../../np_data/p42/src/calc.js'));

// 仕様書のテスト用フィクスチャ（実データではない）
const A = { name: '品目A', avgYears: 10.0, designYears: 7, designTarget: true };
const B = { name: '品目B', avgYears: 13.0, designYears: null, designTarget: false };
const Cc = { name: '品目C', avgYears: null, designYears: null, designTarget: false };

test('1: Aに12年', () => {
  const r = C.compare(A, 12);
  assert.equal(r.diffAvg, 2.0); assert.equal(r.diffDesign, 5.0);
});
test('2: Aに7.0年', () => {
  const r = C.compare(A, 7.0);
  assert.equal(r.diffAvg, -3.0); assert.equal(r.diffDesign, 0);
  assert.match(r.lines.join(''), /ちょうど設計上の標準使用期間/);
});
test('3: Aに0年', () => {
  const r = C.compare(A, 0);
  assert.equal(r.diffAvg, -10.0); assert.equal(r.diffDesign, -7.0);
});
test('4: Bに14.5年（対象外）', () => {
  const r = C.compare(B, 14.5);
  assert.equal(r.diffAvg, 1.5); assert.equal(r.diffDesign, null);
  assert.match(r.lines.join(''), /対象外/);
});
test('5: Cに5年（平均なし）', () => {
  const r = C.compare(Cc, 5);
  assert.equal(r.diffAvg, null);
  assert.match(r.lines.join(''), /平均使用年数がありません/);
});
test('6: 購入年月からの換算', () => {
  assert.equal(C.yearsFromBought('2018-04', { y: 2026, m: 12 }), 8.7);
  assert.equal(C.yearsFromBought('2026-12', { y: 2026, m: 12 }), 0);
  assert.equal(C.yearsFromBought('2027-01', { y: 2026, m: 12 }), null);
});
test('7: 軸と位置', () => {
  const r = C.compare(A, 12);
  assert.equal(r.axisMax, 15);
  assert.equal(r.positions.you.toFixed(2), '80.00');
  assert.equal(r.positions.avg.toFixed(2), '66.67');
  assert.equal(r.positions.design.toFixed(2), '46.67');
});
test('8: 範囲外の入力', () => {
  assert.equal(C.validYears(60), false);
  assert.equal(C.validYears(-1), false);
  assert.equal(C.validYears(0), true);
});
test('実データ: data.jsonの整合', () => {
  const data = JSON.parse(fs.readFileSync(
    path.join(__dirname, '../../np_data/p42/data.json'), 'utf8'));
  assert.equal(data.items.length, 11);
  assert.match(data.meta.surveyMonth, /^\d{4}-\d{2}$/);
  const ids = new Set();
  for (const it of data.items) {
    assert.ok(!ids.has(it.id), it.id); ids.add(it.id);
    assert.ok(it.avgYears == null || (it.avgYears > 0 && it.avgYears <= 50));
    assert.ok(it.designYears == null || Number.isInteger(it.designYears));
    if (!it.designTarget) assert.equal(it.designYears, null);
  }
  const fridge = data.items.find(i => i.id === 'refrigerator');
  assert.equal(fridge.avgYears, 13.1);
  const aircon = data.items.find(i => i.id === 'room-aircon');
  assert.equal(aircon.avgYears, 13.4); assert.equal(aircon.designTarget, true);
});
