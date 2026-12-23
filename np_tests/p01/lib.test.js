// node --test np_tests/p01/lib.test.js
const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const ROOT = path.resolve(__dirname, '..', '..');
const L = require(path.join(ROOT, 'np_data/p01/web/lib.js'));
const DATA = JSON.parse(fs.readFileSync(path.join(ROOT, 'np_data/p01/min-wage.json'), 'utf8'));
const MINUS = '−';

test('1 時給1,100・週30h', () => {
  assert.equal(L.monthlyIncome(1100, 30), 143000);
  assert.equal(L.annualIncome(1100, 30), 1716000);
});
test('2 時給1,000・週40h（月収は切り捨て）', () => {
  assert.equal(L.monthlyIncome(1000, 40), 173333);
  assert.equal(L.annualIncome(1000, 40), 2080000);
});
test('3 月給190,000・年245日・8h → 1,163.27円、ダミー県1,150と比べて +13.27', () => {
  const h = L.hourlyFromMonthly(190000, 245, 8);
  assert.ok(Math.abs(h - 2280000 / 1960) < 1e-9);
  assert.equal(L.round2(h).toFixed(2), '1163.27');
  const j = L.judge(h, 1150);
  assert.equal(j.kind, 'above');
  assert.equal(L.judgeText(j, 2), '最低賃金の額以上です（差 +13.27円）');
});
test('4 前年差・前年比（ダミー値）', () => {
  assert.equal(L.yoyDiff(1056, 1000), 56);
  assert.equal(L.yoyPct(1056, 1000), 5.6);
  assert.equal(L.yoyDiff(1080, 1023), 57);
  assert.equal(L.yoyPct(1080, 1023), 5.6);
  assert.equal(L.yoyDiff(1177, 1121), 56);
  assert.equal(L.yoyPct(1177, 1121), 5.0);
  assert.equal(L.yoyPct(1000, null), null);
});
test('5 判定の境界 999 / 1000 / 1001', () => {
  assert.equal(L.judgeText(L.judge(999, 1000), 0), `最低賃金の額を下回る額です（差 ${MINUS}1円）`);
  assert.equal(L.judgeText(L.judge(1000, 1000), 0), '同額です');
  assert.equal(L.judgeText(L.judge(1001, 1000), 0), '最低賃金の額以上です（差 +1円）');
});
test('6 状態判定（当日を含む）', () => {
  assert.equal(L.stateOf('2026-10-01', '2026-10-03'), '発効予定');
  assert.equal(L.stateOf('2026-10-03', '2026-10-03'), '発効済');
  assert.equal(L.stateOf('2026-10-04', '2026-10-03'), '発効済');
  assert.equal(L.stateOf('2026-10-03', ''), '発効日未定');
  assert.equal(L.stateOf('2026-10-03', null), '発効日未定');
});
test('8 入力の検査: 空欄・負数・範囲外（週81h）', () => {
  assert.deepEqual(L.validateNumber('', { label: '時給', min: 0, max: 100000, bare: true }), { ok: false, msg: '時給を入力してください' });
  assert.equal(L.validateNumber('-1', { label: '時給', min: 0, max: 100000, bare: true }).msg, '0以上の数を入れてください');
  assert.equal(L.validateNumber('100001', { label: '時給', min: 0, max: 100000, bare: true }).msg, '0〜100,000の範囲で入れてください');
  const h = L.validateNumber('81', { label: '週の所定労働時間', min: 0, max: 80 });
  assert.equal(h.ok, false);
  assert.match(h.msg, /0〜80の範囲で入れてください/);
  assert.equal(L.validateNumber('80', { label: 'x', min: 0, max: 80 }).ok, true);
  assert.equal(L.validateNumber('0', { label: 'x', min: 0, max: 80 }).value, 0);
  assert.equal(L.validateNumber('0', { label: '年間の所定労働日数', min: 1, max: 366 }).ok, false);
  assert.equal(L.validateNumber('abc', { label: 'x', min: 0, max: 5 }).ok, false);
});
test('9 絞り込み: 4通りの入力で東京都の1行だけ', () => {
  for (const q of ['とうきょう', '東京', 'ﾄｳｷｮｳ', 'トウキョウ']) {
    const hit = DATA.prefs.filter((p) => L.matchPref(q, p));
    assert.deepEqual(hit.map((p) => p.name), ['東京都'], q);
  }
  assert.equal(DATA.prefs.filter((p) => L.matchPref('', p)).length, 47);
});
test('地図の色段階: 5分割・max==min は中間', () => {
  assert.equal(L.mapBin(1085, 1085, 1280), 0);
  assert.equal(L.mapBin(1280, 1085, 1280), 4);
  assert.equal(L.mapBin(1124, 1085, 1280), 1);
  assert.equal(L.mapBin(1123, 1085, 1280), 0);
  assert.equal(L.mapBin(1000, 1000, 1000), 2);
});
test('グラフの初期選択: 東京・大阪・北海道・最低額・最高額（重複除く・先頭から5つ）', () => {
  const sel = L.defaultSelection(DATA.prefs, 2026);
  const names = sel.map((c) => DATA.prefs.find((p) => p.code === c).name);
  assert.deepEqual(names, ['東京都', '大阪府', '北海道', '宮崎県']);
  // 最低額が同額で複数なら県コードの小さい順に1つ
  const fake = [
    { code: '01', hist: { 2026: { w: 1000 } } }, { code: '13', hist: { 2026: { w: 1200 } } },
    { code: '27', hist: { 2026: { w: 1100 } } }, { code: '30', hist: { 2026: { w: 900 } } },
    { code: '05', hist: { 2026: { w: 900 } } }, { code: '40', hist: { 2026: { w: 1300 } } },
  ];
  assert.deepEqual(L.defaultSelection(fake, 2026), ['13', '27', '01', '05', '40']);
});
test('現在有効な額と発効予定の額', () => {
  const p = { hist: { 2025: { w: 1000, d: '2025-10-01' }, 2026: { w: 1056, d: '2026-10-03' } } };
  let r = L.currentAndUpcoming(p, '2026-10-02');
  assert.equal(r.current.w, 1000); assert.equal(r.upcoming.w, 1056);
  r = L.currentAndUpcoming(p, '2026-10-03');
  assert.equal(r.current.w, 1056); assert.equal(r.upcoming, null);
  r = L.currentAndUpcoming({ hist: { 2025: { w: 1000, d: '2025-10-01' }, 2026: { w: 1056 } } }, '2027-01-01');
  assert.equal(r.current.w, 1000); assert.equal(r.upcoming.d, null);
});
test('日本時間の今日・年号', () => {
  assert.equal(L.jpToday(new Date('2026-12-24T16:00:00Z')), '2026-12-25');
  assert.equal(L.jpToday(new Date('2026-12-24T14:59:00Z')), '2026-12-24');
  assert.equal(L.yearLabel(2025), '2025（令和7）');
  assert.equal(L.yearLabel(2019), '2019（令和元）');
  assert.equal(L.yearLabel(2016), '2016（平成28）');
});
test('実データ: 全県・全年度で前年比の計算が整数計算の結果と一致（JSとPythonの式の一致）', () => {
  const half = (n, d) => Math.floor((2 * n + d) / (2 * d)) / 10;
  let n = 0;
  for (const p of DATA.prefs) for (let y = 2017; y <= 2026; y++) {
    const c = p.hist[y].w, q = p.hist[y - 1].w;
    assert.equal(L.yoyPct(c, q), half((c - q) * 1000, q)); n++;
  }
  assert.equal(n, 470);
});
test('実データ: 令和8年度の最高額・最低額・上げ幅', () => {
  const e = L.extremes(DATA.prefs, 2026);
  assert.equal(e.max, 1280); assert.equal(e.min, 1085);
  const incs = DATA.prefs.map((p) => p.hist[2026].w - p.hist[2025].w);
  assert.equal(Math.min(...incs), 54); assert.equal(Math.max(...incs), 65);
});

test('月給換算で同額のとき（geEqual）は「以上」・差0.00', () => {
  assert.equal(L.judgeText(L.judge(1000, 1000), 2, true), '最低賃金の額以上です（差 0.00円）');
  assert.equal(L.judgeText(L.judge(1000, 1000), 0), '同額です');
});

test('差が小数2位で0になるときは「円未満」', () => {
  assert.equal(L.judgeText(L.judge(1085.001, 1085), 2, true), '最低賃金の額以上です（差 +0.01円未満）');
  assert.equal(L.judgeText(L.judge(1084.999, 1085), 2, true), `最低賃金の額を下回る額です（差 ${'−'}0.01円未満）`);
});
