const test = require('node:test');
const assert = require('node:assert');
const path = require('node:path');
const C = require(path.join(__dirname, '../../np_data/p33/src/calc.js'));

function plan(over) {
  return Object.assign({ P:0,d:0,fee:0,n:1,k:0,g:0,f:0,resale:0,m:0,q:0,L:0,o:0,O:0,
    s:0,x:0,cb:0,pt:0,pv:100,prog:false,rebuy:false }, over);
}
const A = plan({P:144000,n:48,prog:true,k:24,f:22000,m:3000,q:1000,L:12,s:3850,cb:10000});
const B = plan({P:144000,n:24,m:3000,s:3850});

test('1: 初期値プランA', () => {
  const r = C.calcPlan(A, 48);
  assert.equal(r.totalOk, 197850); assert.equal(r.monthlyOk, 4122);
  assert.equal(r.extra, 94000); assert.equal(r.totalNg, 291850); assert.equal(r.monthlyNg, 6080);
  const b = C.calcPlan(B, 48);
  assert.equal(b.totalOk, 291850); assert.equal(b.monthlyOk, 6080);
});
test('2: rebuy on', () => {
  const r = C.calcPlan(Object.assign({}, A, {rebuy:true}), 48);
  assert.equal(r.device, 144000); assert.equal(r.totalOk, 269850); assert.equal(r.monthlyOk, 5622);
  assert.equal(r.extra, 188000); assert.equal(r.totalNg, 457850); assert.equal(r.monthlyNg, 9539);
});
test('3: 返却なし・買い取りあり', () => {
  const r = C.calcPlan(plan({P:100000,d:10000,n:24,m:2000,resale:20000}), 36);
  assert.equal(r.totalOk, 152000); assert.equal(r.monthlyOk, 4222);
});
test('4: rebuy on・端数周期', () => {
  const r = C.calcPlan(plan({P:144000,n:48,prog:true,k:24,rebuy:true,m:3000}), 36);
  assert.equal(r.device, 216000); assert.equal(r.line, 108000);
  assert.equal(r.totalOk, 324000); assert.equal(r.monthlyOk, 9000);
});
test('5: 端数は初回に上乗せ', () => {
  const r = C.calcPlan(plan({P:100000,n:48,prog:true,k:24}), 48);
  assert.equal(r.device, 50008); assert.equal(r.extra, 49992);
});
test('6: 割引が月額を上回る', () => {
  const r = C.calcPlan(plan({m:1000,q:1500,L:12}), 12);
  assert.equal(r.line, 0);
  assert.ok(r.warnings.some(w => w.includes('割引が月額を上回っています')));
});
test('7: 検証エラー', () => {
  const raw = {}; C.FIELDS.forEach(f => raw[f[0]] = '0');
  raw.n = '24'; raw.P = '1000'; raw.d = '2000'; raw.prog = false;
  assert.match(C.validate(raw).errors.d, /頭金が本体価格を超えています/);
  raw.d = '0'; raw.n = '0';
  assert.ok(C.validate(raw).errors.n);
  raw.n = '24'; raw.m = '1.5';
  assert.match(C.validate(raw).errors.m, /0以上の整数/);
  raw.m = ''; assert.match(C.validate(raw).errors.m, /入力してください/);
});
test('8: 同額は両方に印・ほぼ同額', () => {
  const r1 = C.calcPlan(B, 48), r2 = C.calcPlan(B, 48);
  const c = C.compare([r1, r2]);
  assert.deepEqual(c.badges, [true, true]); assert.equal(c.almostSame, true);
});
test('9: 初期値は比べられない（印なし）', () => {
  const c = C.compare([C.calcPlan(A, 48), C.calcPlan(B, 48)]);
  assert.equal(c.incomparable, true); assert.deepEqual(c.badges, [false, false]);
});
test('10: H<k は返却なし扱い', () => {
  const r = C.calcPlan(A, 12);
  assert.equal(r.device, 144000); assert.equal(r.extra, 0);
});
test('プロパティ: 無作為1000件', () => {
  let seed = 42; const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
  const ri = max => Math.floor(rnd() * (max + 1));
  for (let i = 0; i < 1000; i++) {
    const n = 1 + ri(47), prog = n >= 2 && rnd() < 0.5;
    const p = plan({ P: ri(300000), d: 0, fee: ri(5000), n, prog,
      k: prog ? 1 + ri(n - 2) : 0, g: ri(5000), f: ri(50000), resale: ri(50000),
      m: ri(8000), q: ri(3000), L: ri(48), o: ri(2000), O: ri(48),
      s: ri(5000), x: ri(5000), cb: ri(50000), pt: ri(50000), pv: ri(100),
      rebuy: prog && rnd() < 0.5 });
    p.d = ri(p.P);
    const H = 12 + ri(60), r = C.calcPlan(p, H);
    assert.ok(Number.isInteger(r.totalOk));
    assert.ok(r.totalNg >= r.totalOk);
    if (!prog) assert.equal(r.device, p.P + p.fee - p.resale);
  }
});
