const test = require('node:test');
const assert = require('node:assert');
const path = require('node:path');
const S = require(path.join(__dirname, '../../np_data/p22/calc.js'));
const TOKYO = { lat: 35.6895, lon: 139.6917 };
const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg}: ${a} vs ${b}`);

/* 仕様書の検算値は SunCalc 1.9.0 の値。本実装はNOAA式の自前実装のため、
   高度±0.3度・方位±0.5度・時刻±3分の許容差で照合する（差の記録は SOURCES.md）。 */
test('1: 東京の太陽高度・方位・影（SunCalc値と許容差内）', () => {
  const cases = [
    [12, 22, 720, 30.68, 185.4, 16.86], [6, 21, 720, 77.22, 197.7, 2.27],
    [12, 22, 540, 19.84, 141.2, 27.71], [12, 22, 900, 14.27, 226.5, 39.32],
    [3, 20, 720, 53.86, 184.5, 7.30]
  ];
  cases.forEach(([m, d, min, alt, az, shadow]) => {
    const p = S.sunPosition(TOKYO.lat, TOKYO.lon, 2026, m, d, min);
    near(p.altitude, alt, 0.3, `alt ${m}/${d} ${min}`);
    near(p.azimuth, az, 0.5, `az ${m}/${d} ${min}`);
    near(S.shadowLength(10, p.altitude), shadow, 0.35, `shadow ${m}/${d} ${min}`);
  });
});
test('2: 東京の日の出・日の入り・南中（±3分）', () => {
  const hm = s => { const [h, m] = s.split(':').map(Number); return h * 60 + m; };
  const cases = [
    [3, 20, '5:47', '17:53', '11:50', 53.9], [6, 21, '4:26', '19:01', '11:44', 77.7],
    [9, 23, '5:30', '17:39', '11:35', 54.5], [12, 22, '6:48', '16:32', '11:40', 30.9]
  ];
  cases.forEach(([m, d, rise, set, noon, noonAlt]) => {
    const t = S.sunTimes(TOKYO.lat, TOKYO.lon, 2026, m, d);
    near(t.sunrise, hm(rise), 3, `sunrise ${m}/${d}`);
    near(t.sunset, hm(set), 3, `sunset ${m}/${d}`);
    near(t.noon, hm(noon), 3, `noon ${m}/${d}`);
    near(t.noonAltitude, noonAlt, 0.3, `noonAlt ${m}/${d}`);
  });
});
test('3: 札幌2026-12-22は国立天文台の公表値と一致（±1分・±0.1度）', () => {
  const t = S.sunTimes(43.0667, 141.3500, 2026, 12, 22);
  near(t.sunrise, 7 * 60 + 3, 1, 'sunrise');
  near(t.noon, 11 * 60 + 33, 1, 'noon');
  near(t.noonAltitude, 23.5, 0.1, 'noonAlt');
  near(t.sunset, 16 * 60 + 3, 1, 'sunset');
});
test('4: 地点の日向・日陰時間（仕様書の値と一致）', () => {
  const base = { ...TOKYO, y: 2026, height: 10, width: 10, depth: 10, rot: 0, minAlt: 5 };
  assert.deepEqual(S.sunlight({ ...base, m: 12, day: 22, point: [0, 8] }),
    { sunny: 0, shade: 515, inside: false });
  assert.deepEqual(S.sunlight({ ...base, m: 12, day: 22, point: [0, -8] }),
    { sunny: 515, shade: 0, inside: false });
  assert.deepEqual(S.sunlight({ ...base, m: 12, day: 22, point: [8, 0] }),
    { sunny: 380, shade: 135, inside: false });
  assert.deepEqual(S.sunlight({ ...base, m: 6, day: 21, point: [8, 0] }),
    { sunny: 475, shade: 335, inside: false });
  assert.deepEqual(S.sunlight({ ...base, m: 12, day: 22, rot: 45, point: [8, 0] }),
    { sunny: 470, shade: 45, inside: false });
  assert.deepEqual(S.sunlight({ ...base, m: 6, day: 21, point: [0, 8] }),
    { sunny: 810, shade: 0, inside: false });
  assert.equal(S.sunlight({ ...base, m: 12, day: 22, point: [0, 0] }).inside, true);
});
test('5: 都道府県座標表は47件で日本の範囲内', () => {
  assert.equal(S.PREFECTURES.length, 47);
  S.PREFECTURES.forEach(([name, lat, lon]) => {
    assert.ok(lat >= 24 && lat <= 46 && lon >= 122 && lon <= 154, name);
  });
});
