const test = require('node:test');
const assert = require('node:assert');
const geo = require('../../np_data/p47/geo.js');
const near = (a, b, tol) => assert.ok(Math.abs(a - b) <= tol, `${a} !~= ${b} (tol ${tol})`);
const RECT = [[35, 139], [35, 139.001], [35.001, 139.001], [35.001, 139]];

test('1: 長方形の面積・換算・周囲', () => {
  const m = geo.measure(RECT, 'area');
  near(m.areaM2, 10127.5, 0.5);
  near(m.converted.tsubo, 3063.57, 0.05);
  near(m.converted.se, 102.12, 0.05);
  near(m.converted.tan, 10.212, 0.005);
  near(m.converted.a, 101.28, 0.05);
  near(m.converted.ha, 1.0128, 0.0005);
  near(m.perimeterM, 404.5, 0.5);
});
test('2: 1反 = 300坪 = 10畝', () => {
  const c = geo.convertArea(120000 / 121);
  near(c.tsubo, 300, 1e-9); near(c.se, 10, 1e-9); near(c.tan, 1, 1e-9);
});
test('3: 1000㎡の換算', () => {
  const c = geo.convertArea(1000);
  near(c.tsubo, 302.50, 1e-9); near(c.se, 10.08, 0.005); near(c.tan, 1.008, 0.0005);
  near(c.a, 10, 1e-9); near(c.ha, 0.1, 1e-9);
});
test('4: 緯度1度の距離と徒歩目安', () => {
  const m = geo.measure([[35, 139], [36, 139]], 'distance');
  near(m.distanceM, 110949.8, 1);
  assert.strictEqual(m.walkMin, 1387);
});
test('5: 東京駅-大阪駅 Vincenty', () => {
  near(geo.vincenty([35.681236, 139.767125], [34.702485, 135.495951]), 403826.7, 2);
});
test('6: 蝶ネクタイは自己交差・面積ほぼ0', () => {
  const bow = [[35, 139], [35.001, 139.001], [35.001, 139], [35, 139.001]];
  assert.strictEqual(geo.selfIntersects(bow), true);
  assert.ok(geo.polygonAreaM2(bow) < 0.01);
  assert.ok(geo.measure(bow, 'area').warnings.length >= 1);
});
test('7: 全角コンマ混じり座標入力', () => {
  const r = geo.parseCoords('35.0，139.0\n35.0,139.001\n35.001,139.001');
  assert.deepStrictEqual(r.errors, []);
  assert.strictEqual(r.points.length, 3);
  near(geo.polygonAreaM2(r.points), 5063.8, 1);
});
test('8: 緯度範囲外は行番号つきエラー', () => {
  const r = geo.parseCoords('91,139');
  assert.strictEqual(r.points.length, 0);
  assert.match(r.errors[0], /^1行目: 緯度/);
});
test('9: 501点は500点で打ち切り', () => {
  const text = Array.from({ length: 501 }, (_, i) => `35,${139 + i * 0.00001}`).join('\n');
  const r = geo.parseCoords(text);
  assert.strictEqual(r.points.length, 500);
  assert.match(r.errors.join(' '), /500点まで/);
});
test('10: GeoJSON は閉じて [経度,緯度]', () => {
  const g = geo.toGeoJSON(RECT, 'area');
  assert.strictEqual(g.type, 'Polygon');
  assert.strictEqual(g.coordinates[0].length, 5);
  assert.deepStrictEqual(g.coordinates[0][0], [139, 35]);
  assert.deepStrictEqual(g.coordinates[0][4], g.coordinates[0][0]);
});
