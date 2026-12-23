const test = require('node:test');
const assert = require('node:assert');
const path = require('node:path');
const C = require(path.join(__dirname, '../../np_data/p06/src/calc.js'));

const SPECS = [
  ['curFee', 0, 100000], ['ctorTotal', 0, 200000], ['ctorN', 0, 60], ['ctorPaid', 0, 60],
  ['penalty', 0, 100000], ['freeFrom', 0, 120], ['newFee', 0, 100000], ['initCost', 0, 200000],
  ['newCtor', 0, 200000], ['cashback', 0, 300000], ['cbMonth', 1, 60], ['horizon', 12, 60],
].map(([id, min, max]) => ({ id, min, max }));
function mk(A, Cc, N, k, P, f, B, S, W, CB, m, H) {
  return { curFee: A, ctorTotal: Cc, ctorN: N, ctorPaid: k, penalty: P, freeFrom: f, newFee: B, initCost: S, newCtor: W, cashback: CB, cbMonth: m, horizon: H };
}

test('1: 基本ケース', () => {
  const r = C.compute(mk(5500, 26400, 24, 12, 4000, 6, 4400, 3300, 0, 30000, 1, 36));
  assert.equal(r.sw[0], 148900); assert.equal(r.sw[5], 148900); assert.equal(r.sw[6], 144900);
  assert.equal(r.sw[12], 144900); assert.equal(r.sw[13], 146000);
  assert.equal(r.min, 144900); assert.equal(r.minT, 6); assert.equal(r.rangeEnd, 12);
  assert.equal(r.st, 198000); assert.equal(r.diff, 53100); assert.equal(r.kind, 'better');
  assert.match(C.headline(r).main, /6か月後に乗り換え/);
  assert.equal(C.headline(r).sub, '6〜12か月後は同額');
});
test('2: 工事費なし・違約金なし', () => {
  const r = C.compute(mk(6000, 0, 0, 0, 0, 0, 4000, 3000, 0, 0, 1, 24));
  r.sw.forEach((x, t) => assert.equal(x, 99000 + 2000 * t));
  assert.equal(r.minT, 0); assert.equal(r.min, 99000); assert.equal(r.st, 144000); assert.equal(r.diff, 45000);
});
test('3: 乗り換えない方が安い', () => {
  const r = C.compute(mk(4000, 0, 0, 0, 0, 0, 5000, 0, 0, 0, 1, 12));
  r.sw.forEach((x, t) => assert.equal(x, 60000 - 1000 * t));
  assert.equal(r.sw[11], 49000); assert.equal(r.st, 48000); assert.equal(r.diff, -1000);
  assert.equal(r.kind, 'worse');
  assert.equal(C.headline(r).main, 'この条件では乗り換えない方が 1,000円 安くなります');
});
test('4: 全tで同額', () => {
  const r = C.compute(mk(5000, 0, 0, 0, 0, 0, 5000, 3000, 0, 40000, 1, 24));
  r.sw.forEach(x => assert.equal(x, 83000));
  assert.equal(r.st, 120000); assert.equal(r.diff, 37000); assert.equal(r.minT, 0); assert.equal(r.rangeEnd, 23);
  assert.equal(C.headline(r).sub, '0〜23か月後は同額');
});
test('5: 違約金が大きくても待たない方が得', () => {
  const r = C.compute(mk(6000, 0, 0, 0, 10000, 12, 4000, 0, 0, 0, 1, 24));
  assert.equal(r.sw[0], 106000); assert.equal(r.sw[11], 128000); assert.equal(r.sw[12], 120000);
  assert.equal(r.st, 144000); assert.equal(r.minT, 0); assert.equal(r.min, 106000);
});
test('6: 工事費の残りの丸め', () => {
  assert.deepEqual([0, 1, 2, 3].map(t => C.remain(10000, 3, 0, t)), [10000, 6667, 3333, 0]);
  assert.equal(C.remain(100, 0, 0, 0), 0);
  // 0.5 は切り上げ（1x1/2）
  assert.equal(C.remain(1, 2, 0, 1), 1);
});
test('7: 還元が期間外', () => {
  const r = C.compute(mk(5000, 0, 0, 0, 0, 0, 5000, 0, 0, 40000, 30, 24));
  r.sw.forEach(x => assert.equal(x, 120000));
  assert.equal(r.st, 120000); assert.equal(r.diff, 0); assert.equal(r.kind, 'same');
  assert.equal(C.headline(r).main, 'この条件では乗り換えても総支出は変わりません');
});
test('還元の受取がちょうど期間末 (t+m==H) は引く', () => {
  const v = mk(0, 0, 0, 0, 0, 0, 0, 0, 0, 1000, 5, 12);
  assert.equal(C.parts(v, 7).cashback, 1000);
  assert.equal(C.parts(v, 8).cashback, 0);
});
test('8: k>N はエラー', () => {
  const raw = { curFee: '5500', ctorTotal: '26400', ctorN: '24', ctorPaid: '25', penalty: '4000', freeFrom: '6', newFee: '4400', initCost: '3300', newCtor: '0', cashback: '30000', cbMonth: '1', horizon: '36' };
  const v = C.validate(raw, SPECS);
  assert.equal(v.ok, false); assert.equal(v.errors.ctorPaid, '支払い済みの回数は分割回数以下にしてください'); assert.equal(v.first, 'ctorPaid');
});
test('9: カンマ・全角を受理', () => {
  assert.equal(C.parseField('5,500', 0, 100000).value, 5500);
  assert.equal(C.parseField('５，５００', 0, 100000).value, 5500);
  assert.equal(C.parseField('　５５００ ', 0, 100000).value, 5500);
});
test('例外: 空欄・負・小数・指数・範囲外', () => {
  assert.equal(C.parseField('', 0, 10).code, 'empty');
  assert.equal(C.parseField('  ', 0, 10).code, 'empty');
  for (const s of ['-1', '1.5', '1e3', 'abc', '１．５']) assert.equal(C.parseField(s, 0, 100).code, 'int', s);
  assert.equal(C.parseField('101', 0, 100).code, 'range');
  assert.equal(C.parseField('0', 1, 60).code, 'range');
  assert.equal(C.parseField('99999999999999999999', 0, 100).code, 'range');
});
test('f > H は許可（違約金は期間中ずっと）', () => {
  const r = C.compute(mk(5000, 0, 0, 0, 3000, 100, 4000, 0, 0, 0, 1, 12));
  r.sw.forEach((x, t) => assert.equal(x, 5000 * t + 3000 + 4000 * (12 - t)));
});
test('縦軸の刻み', () => {
  const a = C.niceAxis(99000, 144000);
  assert.equal(a.u, 10000); assert.equal(a.lo, 90000); assert.equal(a.hi, 160000);
  const same = C.niceAxis(83000, 83000);
  assert.equal(same.lo <= 74700 && same.hi >= 91300, true);
  const zero = C.niceAxis(0, 0);
  assert.equal(zero.lo, 0); assert.ok(zero.hi >= 1);
  const lo = C.niceAxis(148900, 198000);
  assert.ok((lo.hi - lo.lo) / lo.u <= 10);
});
test('CSV: BOM・CRLF・列', () => {
  const r = C.compute(mk(6000, 0, 0, 0, 0, 0, 4000, 3000, 0, 0, 1, 12));
  const s = C.csvText(r);
  assert.equal(s.charCodeAt(0), 0xFEFF);
  const lines = s.slice(1).split('\r\n');
  assert.equal(lines[0], '解約月(t),総支出,乗り換えない場合との差');
  assert.equal(lines[1], '0,' + r.sw[0] + ',' + (r.st - r.sw[0]));
  assert.equal(lines.length, 12 + 2);
  assert.ok(!/\n/.test(s.replace(/\r\n/g, '')));
});
test('最大値でも安全な整数', () => {
  const r = C.compute(mk(100000, 200000, 60, 0, 100000, 120, 100000, 200000, 200000, 0, 60, 60));
  assert.ok(Number.isSafeInteger(Math.max(...r.sw)));
});
