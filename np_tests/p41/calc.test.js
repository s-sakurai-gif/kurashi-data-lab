const test = require('node:test');
const assert = require('node:assert');
const path = require('node:path');
const C = require(path.join(__dirname, '../../np_data/p41/src/calc.js'));
const BASE = { rentOld: 80000, endWant: '2027-03-31', notice: '2027-01-15', noticeN: 1,
  noticeU: 'month', endRule: 'any', calcMode: 'daily', basis: 'actual',
  moveIn: '2027-03-16', free: 0 };
const mk = over => Object.assign({}, BASE, over);

test('1: 基本（16日・41,290円）', () => {
  const r = C.compute(mk({}));
  assert.equal(r.overlapDays, 16); assert.equal(r.overlapYen, 41290);
});
test('2: 通知2/10・予告1か月', () => {
  const r = C.compute(mk({ endWant: '2027-03-05', notice: '2027-02-10', moveIn: '2027-03-01' }));
  assert.equal(r.expiry, '2027-03-10'); assert.equal(r.end, '2027-03-10');
  assert.equal(r.overlapDays, 10); assert.equal(r.overlapYen, 25806);
});
test('3: 満了日の算出', () => {
  assert.equal(C.expiry('2027-01-31', 1, 'month'), '2027-02-28');
  assert.equal(C.expiry('2027-02-28', 1, 'month'), '2027-03-31');
  assert.equal(C.expiry('2027-01-30', 1, 'month'), '2027-02-28');
  assert.equal(C.expiry('2026-12-31', 2, 'month'), '2027-02-28');
  assert.equal(C.expiry('2027-02-10', 30, 'day'), '2027-03-12');
});
test('4: 通知の最終期限', () => {
  assert.equal(C.deadline('2027-03-31', 1, 'month'), '2027-02-28');
  assert.equal(C.deadline('2027-03-15', 1, 'month'), '2027-02-15');
  assert.equal(C.deadline('2027-03-31', 2, 'month'), '2027-01-31');
  assert.equal(C.deadline('2027-03-31', 30, 'day'), '2027-03-01');
});
test('5: 月割り', () => {
  const r = C.compute(mk({ endWant: '2027-03-20', calcMode: 'monthly' }));
  assert.equal(r.billingEnd, '2027-03-31');
  assert.equal(r.overlapDays, 16); assert.equal(r.overlapYen, 41290);
  assert.equal(C.compute(mk({ endWant: '2027-03-20' })).overlapYen, 12903);
});
test('6: 月をまたぐ区間', () => {
  const a = C.compute(mk({ endWant: '2027-04-10', moveIn: '2027-03-25', basis: 'fixed30' }));
  assert.equal(a.overlapDays, 17); assert.equal(a.overlapYen, 45332);
  assert.equal(a.segments[0].yen, 18666); assert.equal(a.segments[1].yen, 26666);
  const b = C.compute(mk({ endWant: '2027-04-10', moveIn: '2027-03-25' }));
  assert.equal(b.overlapYen, 44730);
});
test('7: 分母30日固定の上限', () => {
  const r = C.compute(mk({ rentOld: 90000, endWant: '2027-05-31', moveIn: '2027-05-01', basis: 'fixed30' }));
  assert.equal(r.overlapYen, 90000);
});
test('8: 月末のみ', () => {
  const r = C.compute(mk({ notice: '2027-03-05', endWant: '2027-03-20',
    moveIn: '2027-04-10', endRule: 'monthEnd' }));
  assert.equal(r.expiry, '2027-04-05'); assert.equal(r.end, '2027-04-30');
  assert.equal(r.overlapDays, 21); assert.equal(r.overlapYen, 56000);
});
test('9: フリーレント', () => {
  const r = C.compute(mk({ free: 1 }));
  assert.equal(r.rentStart, '2027-04-16'); assert.equal(r.overlapYen, 0); assert.equal(r.gapDays, 15);
  assert.equal(C.addMonths('2027-01-31', 1), '2027-02-28');
});
test('10: 表A', () => {
  const t = C.shiftTableA(mk({}), '2027-01-01');
  const by = Object.fromEntries(t.map(x => [x.shift, x]));
  assert.equal(by[-7].days, 23); assert.equal(by[-7].yen, 59354);
  assert.equal(by[0].yen, 41290);
  assert.equal(by[7].days, 9); assert.equal(by[7].yen, 23225);
  assert.equal(by[14].days, 2); assert.equal(by[14].yen, 5161);
});
test('11: 表B', () => {
  const t = C.shiftTableB(mk({ endWant: '2027-03-05', notice: '2027-02-10', moveIn: '2027-03-01' }), '2027-01-01');
  const exp = [[0, '2027-03-10', 10, 25806], [3, '2027-03-13', 13, 33548],
               [7, '2027-03-17', 17, 43870], [14, '2027-03-24', 24, 61935],
               [30, '2027-04-12', 43, 112000]];
  t.forEach((x, i) => {
    assert.equal(x.shift, exp[i][0]); assert.equal(x.end, exp[i][1]);
    assert.equal(x.days, exp[i][2]); assert.equal(x.yen, exp[i][3]);
  });
});
test('12: うるう年', () => {
  assert.equal(C.expiry('2028-01-30', 1, 'month'), '2028-02-29');
  assert.equal(C.expiry('2028-01-31', 1, 'month'), '2028-02-29');
  assert.equal(C.expiry('2028-02-28', 1, 'month'), '2028-03-28');
  assert.equal(C.expiry('2028-02-29', 1, 'month'), '2028-03-31');
  const r = C.compute(mk({ endWant: '2028-02-29', moveIn: '2028-02-15' }));
  assert.equal(r.overlapDays, 15); assert.equal(r.overlapYen, 41379);
});
test('満了日は単調で通知日以降（2024〜2030全日付×1〜3か月）', () => {
  for (let s = '2024-01-01'; s <= '2030-12-31'; s = C.addDays(s, 1)) {
    for (const n of [1, 2, 3]) {
      const e = C.expiry(s, n, 'month');
      assert.ok(e >= s, `${s} ${n}`);
      assert.ok(C.expiry(C.addDays(s, 1), n, 'month') >= e, `mono ${s} ${n}`);
    }
  }
});
test('期限: その日に通知すれば間に合い、翌日は超える', () => {
  for (let s = '2026-01-01'; s <= '2028-12-31'; s = C.addDays(s, 7)) {
    for (const n of [1, 2]) {
      const dl = C.deadline(s, n, 'month');
      assert.ok(C.expiry(dl, n, 'month') <= s);
      assert.ok(C.expiry(C.addDays(dl, 1), n, 'month') > s);
    }
  }
});
test('icsの形', () => {
  const t = C.ics('2027-02-28');
  assert.ok(t.startsWith('BEGIN:VCALENDAR\r\n'));
  assert.ok(t.includes('DTSTART;VALUE=DATE:20270228'));
  assert.ok(t.includes('TRIGGER:-P1D'));
  assert.ok(t.endsWith('END:VCALENDAR\r\n'));
});
