const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const data = JSON.parse(fs.readFileSync(
  path.join(__dirname, '../../np_data/p36/events.json'), 'utf8'));
const Y = y => data.years[String(y)];
const wday = s => '日月火水木金土'[new Date(Date.UTC(...s.split('-')
  .map((v, i) => i === 1 ? +v - 1 : +v))).getUTCDay()];

test('21年分そろっている', () => {
  assert.equal(Object.keys(data.years).length, 21);
  for (let y = 2020; y <= 2040; y++) {
    const e = Y(y);
    assert.ok(e.setsubun && e.jugoya && e.toji);
    assert.ok(e.doyo.ushi.length >= 1 && e.doyo.ushi.length <= 2);
  }
});
test('1: 2025年', () => {
  const e = Y(2025);
  assert.equal(e.setsubun, '2025-02-02'); assert.equal(wday(e.setsubun), '日');
  assert.deepEqual(e.doyo.ushi, ['2025-07-19', '2025-07-31']);
  assert.equal(e.jugoya, '2025-10-06'); assert.equal(e.toji, '2025-12-22');
  assert.equal(e.eho.dir, '西南西');
});
test('2: 2026年', () => {
  const e = Y(2026);
  assert.equal(e.setsubun, '2026-02-03');
  assert.deepEqual([e.haru.in, e.haru.mid, e.haru.out],
                   ['2026-03-17', '2026-03-20', '2026-03-23']);
  assert.deepEqual([e.doyo.in, e.doyo.out], ['2026-07-20', '2026-08-06']);
  assert.deepEqual(e.doyo.ushi, ['2026-07-26']);
  assert.equal(e.jugoya, '2026-09-25'); assert.equal(e.toji, '2026-12-22');
  assert.equal(e.eho.dir, '南南東');
});
test('3: 2027年（暦要項と一致）', () => {
  const e = Y(2027);
  assert.equal(e.setsubun, '2027-02-03');
  assert.deepEqual([e.haru.in, e.haru.mid, e.haru.out],
                   ['2027-03-18', '2027-03-21', '2027-03-24']);
  assert.deepEqual([e.doyo.in, e.doyo.out], ['2027-07-20', '2027-08-07']);
  assert.deepEqual(e.doyo.ushi, ['2027-07-21', '2027-08-02']);
  assert.equal(e.jugoya, '2027-09-15');
  assert.deepEqual([e.aki.in, e.aki.mid, e.aki.out],
                   ['2027-09-20', '2027-09-23', '2027-09-26']);
  assert.equal(e.toji, '2027-12-22'); assert.equal(e.eho.dir, '北北西');
  assert.equal(wday('2027-07-21'), '水');
});
test('4: 2028年（閏年）', () => {
  const e = Y(2028);
  assert.equal(e.setsubun, '2028-02-03'); assert.equal(e.haru.mid, '2028-03-20');
  assert.equal(e.aki.mid, '2028-09-22');
  assert.deepEqual(e.doyo.ushi, ['2028-07-27']);
  assert.equal(e.jugoya, '2028-10-03'); assert.equal(e.toji, '2028-12-21');
  assert.equal(e.eho.dir, '南南東');
});
test('5: 2024年', () => {
  assert.deepEqual(Y(2024).doyo.ushi, ['2024-07-24', '2024-08-05']);
  assert.equal(Y(2024).jugoya, '2024-09-17');
});
test('6: 2026-12-24の次の行事は2027-02-03節分・あと41日', () => {
  const days = (Date.UTC(2027, 1, 3) - Date.UTC(2026, 11, 24)) / 86400000;
  assert.equal(days, 41);
});
test('10: 2021年節分2/2、11: 2033年', () => {
  assert.equal(Y(2021).setsubun, '2021-02-02');
  const e = Y(2033);
  assert.deepEqual([e.doyo.in, e.doyo.out], ['2033-07-19', '2033-08-06']);
  assert.deepEqual(e.doyo.ushi, ['2033-07-25', '2033-08-06']);
  assert.equal(e.jugoya, '2033-10-07');
});
test('checked は2027のみ、十五夜・丑は含まない', () => {
  assert.deepEqual(Object.keys(data.checked), ['2027']);
  assert.ok(!data.checked['2027'].includes('jugoya'));
});
