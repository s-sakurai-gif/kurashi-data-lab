const test = require('node:test');
const assert = require('node:assert');
const core = require('../../np_data/p49/core.js');
const near = (a, b, tol) => assert.ok(Math.abs(a - b) <= tol, `${a} !~= ${b} (tol ${tol})`);

function straightGpx(mod) {
  const pts = [];
  for (let i = 0; i <= 10; i++) {
    const p = { lat: 35 + 0.001 * i, lon: 139, ele: 100 + 10 * i,
                time: new Date(Date.UTC(2026, 0, 1, 0, i, 0)).toISOString().replace('.000Z', 'Z') };
    pts.push(mod ? mod(p, i) : p);
  }
  const body = pts.filter(Boolean).map(p =>
    `<trkpt lat="${p.lat}" lon="${p.lon}"><ele>${p.ele}</ele><time>${p.time}</time></trkpt>`).join('');
  return `<?xml version="1.0"?><gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1"><trk><trkseg>${body}</trkseg></trk></gpx>`;
}
const analyze = (xml, opts) => core.analyze(core.parseGpx(xml),
  Object.assign({ activity: 'walk', threshold: 3, segLen: 500, restSpeed: 0.5, gapSec: 600 }, opts));

test('1: 直線GPX 距離・登り・最高最低', () => {
  const r = analyze(straightGpx());
  near(r.distanceM, 1109.4, 0.5);
  near(r.gain, 100, 0.5); near(r.loss, 0, 0.5);
  near(r.maxEle, 200, 0.5); near(r.minEle, 100, 0.5);
});
test('2: 時間・ペース・速度', () => {
  const r = analyze(straightGpx());
  assert.strictEqual(r.elapsedSec, 600);
  assert.strictEqual(r.movingSec, 600);
  assert.strictEqual(r.paceSecPerKm, 541);
  assert.strictEqual(core.fmtPace(r.paceSecPerKm), '9分01秒/km');
  near(r.speedKmh, 6.656, 0.01);
});
test('3: 500m区間は3区間・勾配約9%', () => {
  const r = analyze(straightGpx());
  assert.strictEqual(r.sections.length, 3);
  near(r.sections[0].eleDiff, 45.07, 0.1);
  near(r.sections[1].eleDiff, 45.07, 0.1);
  near(r.sections[2].eleDiff, 9.86, 0.1);
  for (const s of r.sections) {
    near(s.grade, 9.01, 0.05);
    assert.strictEqual(s.gradeClass, '登り');
  }
});
test('4: スパイクは中央値で消え、生の合計は60/60', () => {
  const e = [100, 100, 100, 160, 100, 100, 100];
  assert.deepStrictEqual(core.medianSmooth(e), [100, 100, 100, 100, 100, 100, 100]);
  assert.deepStrictEqual(core.zigzag(e, 0), { gain: 60, loss: 60 });
});
test('5-7: zigzag しきい値', () => {
  assert.deepStrictEqual(core.zigzag([0, 2, 4, 6, 4, 2, 0], 3), { gain: 6, loss: 6 });
  assert.deepStrictEqual(core.zigzag([0, 1, 0, 1, 0], 3), { gain: 0, loss: 0 });
  assert.deepStrictEqual(core.zigzag([0, 3, 0, 3, 0], 3), { gain: 6, loss: 6 });
});
test('8: 300秒停止は休憩', () => {
  const xml = straightGpx((p, i) => i >= 5
    ? { ...p, time: new Date(Date.parse(p.time) + 300000).toISOString().replace('.000Z', 'Z') } : p);
  /* 5点目(添字4)の後、同じ場所で300秒止まった点を足す代わりに以降を300秒ずらすと
     1区間だけ300+60秒になるため、停止点を追加した形で作り直す */
  const pts = [];
  for (let i = 0; i <= 10; i++) {
    pts.push({ lat: 35 + 0.001 * i, lon: 139, ele: 100 + 10 * i, sec: i * 60 + (i >= 5 ? 300 : 0) });
    if (i === 4) pts.push({ lat: 35.004, lon: 139, ele: 140, sec: 4 * 60 + 300 });
  }
  const body = pts.map(p => `<trkpt lat="${p.lat}" lon="${p.lon}"><ele>${p.ele}</ele>` +
    `<time>${new Date(Date.UTC(2026, 0, 1) + p.sec * 1000).toISOString().replace('.000Z', 'Z')}</time></trkpt>`).join('');
  const r = analyze(`<gpx version="1.1"><trk><trkseg>${body}</trkseg></trk></gpx>`);
  assert.strictEqual(r.elapsedSec, 900);
  assert.strictEqual(r.movingSec, 600);
  assert.strictEqual(r.restSec, 300);
});
test('9: 700秒の途切れは距離・移動に入れない', () => {
  const xml = straightGpx((p, i) => i >= 6
    ? { ...p, time: new Date(Date.parse(p.time) + 640000).toISOString().replace('.000Z', 'Z') } : p);
  const r = analyze(xml);
  near(r.distanceM, 998.5, 0.5);
  assert.strictEqual(r.movingSec, 540);
  assert.strictEqual(r.elapsedSec, 1240);
  assert.strictEqual(r.restSec, 700);
});
test('10: 計画との比較', () => {
  const fake = { distanceM: 10000, gain: 800, loss: 600,
                 movingSec: null, elapsedSec: 5.5 * 3600, paceSecPerKm: null };
  const c = core.planCompare(fake, 20, null, null);
  near(c.walkMin, 260, 0.01);
  near(c.withRestMin, 312, 0.01);
  near(c.elapsedDiffMin, 18, 0.01);
  near(c.elapsedDiffPct, 5.8, 0.05);
});
test('11: 緯度91の点は捨てる', () => {
  const xml = straightGpx((p, i) => i === 3 ? { ...p, lat: 91 } : p);
  const parsed = core.parseGpx(xml);
  assert.strictEqual(parsed.stats.dropped, 1);
  const r = core.analyze(parsed, { threshold: 3, segLen: 500 });
  near(r.distanceM, 1109.4, 1);
});
test('12: 空・トラックなし', () => {
  assert.strictEqual(core.parseGpx('').error, 'GPXとして読めませんでした');
  assert.strictEqual(core.parseGpx('<gpx></gpx>').error, 'トラックまたはルートがありません');
  assert.strictEqual(core.parseGpx('<!DOCTYPE gpx><gpx></gpx>').error, 'GPXとして読めませんでした');
});
