const test = require('node:test');
const assert = require('node:assert');
const path = require('node:path');
const C = require(path.join(__dirname, '../../np_data/p38/src/calc.js'));
const D = C.DEFAULTS;
const mk = over => Object.assign({}, D, over);
const yen = x => C.roundHalf(x);

test('1: 初期値', () => {
  const r = C.compute(mk({}));
  assert.equal(yen(r.monthly), 114326);
  assert.equal(r.breakeven, 15);
  assert.equal(yen(r.rows[13].diff), 303283);
  assert.equal(yen(r.rows[14].diff), -116767);
  const exp = { 1: [1800000, 5392556], 5: [7800000, 10621443], 10: [15240000, 16835164],
                15: [22800000, 22683233], 35: [52800000, 42227857], 40: [60240000, 46267217] };
  for (const t of Object.keys(exp)) {
    assert.equal(yen(r.rows[t - 1].rent), exp[t][0], `rent ${t}`);
    assert.equal(yen(r.rows[t - 1].buy), exp[t][1], `buy ${t}`);
  }
});
test('2: 金利0%', () => {
  const r = C.compute(mk({ rate: 0 }));
  assert.equal(yen(r.monthly), 96429); assert.equal(r.breakeven, 7);
  assert.equal(yen(r.rows[0].buy), 4992000);
});
test('3: 価格変動+1%', () => {
  const r = C.compute(mk({ appr: 1 }));
  assert.equal(r.breakeven, 4);
  assert.equal(yen(r.rows[2].diff), 643292); assert.equal(yen(r.rows[3].diff), -360811);
});
test('4: 家賃上昇+1%', () => {
  const r = C.compute(mk({ rentGrowth: 1 }));
  assert.equal(r.breakeven, 12);
  assert.equal(yen(r.rows[9].rent), 15930196); assert.equal(yen(r.rows[19].rent), 33261933);
});
test('5: 運用利回り2%', () => {
  const r = C.compute(mk({ opp: 2 }));
  assert.equal(r.breakeven, 24);
  assert.equal(yen(r.rows[9].rent), 15318838); assert.equal(yen(r.rows[9].buy), 18313376);
});
test('6: 家賃8万円は分岐なし', () => {
  const r = C.compute(mk({ rent: 80000 }));
  assert.equal(r.breakeven, null);
  assert.equal(yen(r.rows[39].rent), 40160000); assert.equal(yen(r.rows[39].diff), 6107217);
});
test('7: 頭金=物件価格', () => {
  const r = C.compute(mk({ down: 45000000 }));
  assert.equal(r.monthly, 0); assert.equal(r.breakeven, 7);
  assert.equal(yen(r.rows[0].buy), 4992000);
});
test('8: 税の戻り年30万円×13年', () => {
  assert.equal(C.compute(mk({ ded: 300000, dedYears: 13 })).breakeven, 8);
});
test('9: 残債超過で売却手取りが負', () => {
  const p = mk({ down: 0, appr: -5 });
  assert.equal(yen(C.buyParts(p, 1).sellNet), -2880719);
  assert.equal(yen(C.buyParts(p, 1).total), 7165062);
  assert.equal(yen(C.buyParts(p, 2).sellNet), -3842596);
  assert.equal(yen(C.buyParts(p, 2).total), 10161282);
});
test('10-11: 入力エラー', () => {
  assert.equal(C.validate(mk({ down: 50000000 })).message, '頭金は物件価格以下にしてください');
  assert.equal(C.parseField('abc', 10000, 2000000, false).ok, false);
  assert.equal(C.parseField('１２０，０００', 10000, 2000000, false).value, 120000);
});
test('12: 賃貸3年の手計算', () => {
  assert.equal(yen(C.rentParts(mk({}), 3).total), 4800000);
});
test('早見表1: 20セル', () => {
  const exp = { 80000: [null, null, 21, 7], 100000: [null, 31, 11, 5],
                120000: [33, 15, 7, 4], 150000: [14, 7, 4, 3], 180000: [7, 4, 3, 3] };
  for (const rent of Object.keys(exp)) {
    [-2, -1, 0, 1].forEach((a, i) =>
      assert.equal(C.compute(mk({ rent: +rent, appr: a })).breakeven, exp[rent][i]));
  }
});
test('早見表2: 16セル', () => {
  const exp = { '1': [15, 7, 7, 4], '1.5': [23, 9, 10, 5], '2': [32, 13, 14, 7], '2.5': [39, 20, 21, 9] };
  const combos = [[120000, -1], [120000, 0], [150000, -1], [150000, 0]];
  for (const rate of Object.keys(exp)) {
    combos.forEach(([rent, appr], i) =>
      assert.equal(C.compute(mk({ rent, appr, rate: +rate })).breakeven, exp[rate][i]));
  }
});
test('内訳の合計が総額と一致（t=1,15,40）', () => {
  const p = mk({ opp: 2, ded: 100000, dedYears: 10 });
  for (const t of [1, 15, 40]) {
    const rp = C.rentParts(p, t), bp = C.buyParts(p, t);
    assert.ok(Math.abs(rp.init + rp.rent + rp.renew + rp.opp - rp.total) < 1);
    assert.ok(Math.abs(bp.down + bp.close + bp.repay + bp.tax + bp.mnt - bp.ded + bp.opp
      - bp.sellNet - bp.total) < 1);
  }
});
test('残債: 返済終了後は0、金利極小でも連続', () => {
  assert.ok(Math.abs(C.balance(mk({}), 420)) < 0.5);
  const a = C.monthly(mk({ rate: 0 })), b = C.monthly(mk({ rate: 1e-7 }));
  assert.ok(Math.abs(a - b) < 1);
});
