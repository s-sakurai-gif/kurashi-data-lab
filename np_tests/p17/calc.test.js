const test = require('node:test');
const assert = require('node:assert');
const path = require('node:path');
const C = require(path.join(__dirname, '../../np_data/p17/calc.js'));
const near = (a, b, eps = 0.01) => assert.ok(Math.abs(a - b) <= eps, `${a} != ${b}`);

const STD = { price: 2000000, fees: 100000, down: 300000, rate: 3.0, loanY: 5, holdY: 7,
  resale: 600000, kind: 'normal', cc: 1500, wt: 1200, oldReg: false, keiOld: false,
  taxOverride: null, wtOverride: null, ins: 60000, park: 15000, inspCost: 50000,
  jibaiseki: 18560, maint: 30000, eff: 15, gas: 170, k: 4, d: 30, h: 3,
  csFee: 0, cs15: 220, csKm: 0, subFee: null, rentFee: null };

test('1: ローン月返済と利息', () => {
  const r = C.loan(1700000, 3, 60, 84);
  near(r.M, 30546.77); near(r.interest, 132806.45);
});
test('2: 無利子', () => { near(C.loan(1700000, 0, 60, 60).M, 28333.33); });
test('3: 標準例', () => {
  const r = C.compute(STD);
  near(r.total, 1632806.45); near(r.parts.depreciation, 19438.17);
  near(r.fixed, 48361.51); near(r.parts.tax, 2541.67); near(r.parts.weightTax, 1025);
  near(r.parts.insurance, 5000); near(r.parts.inspection, 2856.67);
  near(r.fuelOnce, 340); near(r.csOnce, 2640);
  near(r.breakeven.kStar, 21.03, 0.01); assert.equal(r.breakeven.threshold, 22);
  near(r.own(21), 55501.51); near(r.cs(21), 55440);
  near(r.own(22), 55841.51); near(r.cs(22), 58080);
  assert.match(C.headline(r, 4), /月22回以上/);
});
test('4: 売却時清算（holdY=3）', () => {
  const r = C.loan(1700000, 3, 60, 36);
  near(r.balance, 710700.62); near(r.M * 36, 1099683.87);
});
test('5: 軽の例', () => {
  const r = C.compute({ ...STD, price: 1200000, down: 0, fees: 60000, rate: 2.5,
    holdY: 5, resale: 400000, kind: 'kei', ins: 45000, park: 8000, inspCost: 40000,
    jibaiseki: 18660, maint: 24000, eff: 20, d: 20, h: 2, csFee: 1000 });
  near(r.loanM, 21296.83); near(r.fixed, 32999.33);
  near(r.parts.depreciation, 15630.17); near(r.parts.tax, 900); near(r.parts.weightTax, 275);
  near(r.fuelOnce, 170); near(r.csOnce, 1760);
  near(r.breakeven.kStar, 20.13, 0.01); assert.equal(r.breakeven.threshold, 21);
  near(r.own(20), 36399.33); near(r.cs(20), 36200);
  near(r.own(21), 36569.33); near(r.cs(21), 37960);
});
test('6: 税額表と重量税', () => {
  assert.equal(C.autoTaxYear('normal', 1000, false), 25000);
  assert.equal(C.autoTaxYear('normal', 1001, false), 30500);
  assert.equal(C.autoTaxYear('normal', 1500, false), 30500);
  assert.equal(C.autoTaxYear('normal', 1501, false), 36000);
  assert.equal(C.autoTaxYear('normal', 4000, false), 65500);
  assert.equal(C.autoTaxYear('normal', 4500, false), 75500);
  assert.equal(C.autoTaxYear('normal', 6000, false), 87000);
  assert.equal(C.autoTaxYear('normal', 6001, false), 110000);
  assert.equal(C.autoTaxYear('normal', 1500, true), 34500);
  assert.equal(C.autoTaxYear('normal', 2000, true), 39500);
  assert.equal(C.autoTaxYear('kei', 660, false, false), 10800);
  assert.equal(C.autoTaxYear('kei', 660, false, true), 7200);
  assert.equal(C.weightTaxYear('normal', 500), 4100);
  assert.equal(C.weightTaxYear('normal', 1200), 12300);
  assert.equal(C.weightTaxYear('normal', 1500), 12300);
  assert.equal(C.weightTaxYear('normal', 1501), 16400);
  assert.equal(C.weightTaxYear('kei', 900), 3300);
});
test('7: 分岐なし（a>0,b<0）', () => {
  assert.equal(C.breakeven(48361.51, 2640 - 3400).kind, 'csAlways');
});
test('8: 不正入力', () => {
  assert.equal(C.parseField('-1', 0, 50000000).ok, false);
  assert.equal(C.parseField('', 0, 10).code, 'empty');
  assert.equal(C.parseField('', 0, 10, { optional: 1 }).value, null);
  assert.equal(C.parseField('２，０００', 0, 50000000).value, 2000);
});
test('9: a<0 かつ b<0', () => {
  const be = C.breakeven(10000 - 15000, 300 - 400);
  assert.equal(be.kind, 'ownBelow'); near(be.kStar, 50); assert.equal(be.threshold, 49);
});
test('10: b=0 の場合分け', () => {
  assert.equal(C.breakeven(20000, 0).kind, 'csAlways');
  assert.equal(C.breakeven(0, 0).kind, 'equal');
  assert.equal(C.breakeven(-100, 0).kind, 'ownAlways');
  assert.equal(C.breakeven(0, -100).kind, 'csAboveZero');
  assert.equal(C.breakeven(-100, 100).kind, 'ownAlways');
});
test('11: 整数の分岐点', () => {
  const be = C.breakeven(2000, 100);
  near(be.kStar, 20); assert.equal(be.threshold, 21);
});
test('12: 現金一括とサブスク・レンタカー', () => {
  const r = C.compute({ ...STD, loanY: 0, subFee: 40000, rentFee: 8000 });
  near(r.total, 2000000 + 100000 - 600000);
  near(r.subAtK, 40000 + 4 * 340);
  near(r.rentAtK, 4 * (8000 + 340));
  near(r.rentBreakeven, r.fixed / 8000, 1e-9);
});
