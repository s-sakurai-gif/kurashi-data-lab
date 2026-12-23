const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const C = require(path.join(__dirname, '../../np_data/p37/calc.js'));
const data = JSON.parse(fs.readFileSync(
  path.join(__dirname, '../../np_data/p37/lumber.json'), 'utf8'));

test('データ件数: 製材11・合板サイズ5・厚み8・密度7', () => {
  assert.equal(data.lumber.length, 11);
  assert.equal(data.plywood_sizes.length, 5);
  assert.equal(data.plywood_thickness.length, 8);
  assert.equal(data.species.length, 7);
  for (const r of data.plywood_sizes)
    assert.ok(Math.abs(r.w * r.l / 1e6 - (r.w / 1000) * (r.l / 1000)) < 1e-9);
});
test('1: 204 長さ2438 SPF', () => {
  const r = C.calc(38, 89, 2438, 0.42, 1, 350);
  assert.equal(r.areaText, '33.82'); assert.equal(r.volumeText, '0.00825');
  assert.equal(r.weightText, '3.5');
});
test('2: 204 長さ1829 10本 スギ', () => {
  const r = C.calc(38, 89, 1829, 0.38, 10, 350);
  assert.equal(r.volumeText, '0.00619'); assert.equal(r.totalVolumeText, '0.06186');
  assert.equal(r.totalWeightText, '23.5');
});
test('3: 合板12mmサブロク', () => {
  const r = C.calc(12, 910, 1820, 0.55, 1, 350);
  assert.equal(r.volumeText, '0.01987'); assert.equal(r.weightText, '10.9');
  assert.ok(Math.abs(910 * 1820 / 1e6 - 1.6562) < 1e-9);
});
test('4: 合板24mmシハチ5枚 積載350', () => {
  const r = C.calc(24, 1220, 2440, 0.55, 5, 350);
  assert.equal(r.totalVolumeText, '0.35722'); assert.equal(r.totalWeightText, '196.5');
  assert.equal(r.loadRateText, '56.1');
});
test('5: 積載150で131.0%', () => {
  assert.equal(C.calc(24, 1220, 2440, 0.55, 5, 150).loadRateText, '131.0');
});
test('6: 任意寸法100x100x1000 密度0.50', () => {
  const r = C.calc(100, 100, 1000, 0.50, 1, 350);
  assert.equal(r.volumeText, '0.01000'); assert.equal(r.weightText, '5.0');
});
test('7: 全角数字', () => {
  assert.equal(C.parseNum('２４３８'), 2438);
});
test('8: 本数0はエラー文', () => {
  const r = C.validateField('0', {label: '本数', min: 1, max: 999, integer: true});
  assert.equal(r.ok, false);
  assert.equal(r.message, '本数は1〜999の整数で入れてください');
});
test('9: 密度0.1はエラー文', () => {
  const r = C.validateField('0.1', {label: '密度', min: 0.2, max: 1.2});
  assert.equal(r.message, '密度は0.2〜1.2の数字で入れてください');
});
test('10: 合板9mmサブロク20枚', () => {
  const r = C.calc(9, 910, 1820, 0.55, 20, 350);
  assert.equal(r.totalVolumeText, '0.29812'); assert.equal(r.totalWeightText, '164.0');
  assert.equal(r.loadRateText, '46.8');
});
