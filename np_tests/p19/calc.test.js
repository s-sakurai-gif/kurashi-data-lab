const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const G = require(path.join(__dirname, '../../np_data/p19/calc.js'));
const D = s => G.parseDate(s);
const list = a => a.map(t => G.fmt(t));
const rule = o => Object.assign({ label: '燃えるごみ', mode: 'weekly', weekdays: [3],
  nth: [], weekday: 3, base: null, dom: 1, timeMode: 'allday', time: '08:00', dur: 30, memo: '' }, o);

test('1: 毎週水曜 2026-12-24〜2027-01-31', () => {
  assert.deepEqual(list(G.ruleDates(rule({}), D('2026-12-24'), D('2027-01-31'))),
    ['2026-12-30', '2027-01-06', '2027-01-13', '2027-01-20', '2027-01-27']);
});
test('2: 第2・第4水曜 2027-01', () => {
  assert.deepEqual(list(G.ruleDates(rule({ mode: 'nth', nth: [2, 4], weekday: 3 }),
    D('2027-01-01'), D('2027-01-31'))), ['2027-01-13', '2027-01-27']);
});
test('3: 最終金曜・第5水曜', () => {
  assert.deepEqual(list(G.ruleDates(rule({ mode: 'nth', nth: ['last'], weekday: 5 }),
    D('2027-02-01'), D('2027-02-28'))), ['2027-02-26']);
  assert.deepEqual(list(G.ruleDates(rule({ mode: 'nth', nth: [5], weekday: 3 }),
    D('2026-12-01'), D('2026-12-31'))), ['2026-12-30']);
  assert.deepEqual(list(G.ruleDates(rule({ mode: 'nth', nth: [5], weekday: 3 }),
    D('2027-01-01'), D('2027-01-31'))), []);
});
test('4: 毎週月・木、休止と祝日の扱い', () => {
  const r = rule({ weekdays: [1, 4] });
  const base = { start: D('2026-12-24'), months: 1, hol: 'keep', nenmatsu: null };
  // 期間 2026-12-24〜2027-01-23 の月・木
  const all = G.buildEvents([r], { ...base, months: 2 });
  assert.ok(all.events.length >= 11);
  const range = { start: D('2026-12-24'), months: 1 };
  // 仕様の期間（〜2027-01-31）を直接作るため ruleDates で数える
  const dates = G.ruleDates(r, D('2026-12-24'), D('2027-01-31'));
  assert.equal(dates.length, 11);
  const ny = { fromM: 12, fromD: 29, toM: 1, toD: 3 };
  assert.equal(dates.filter(t => !G.inNenmatsu(t, ny)).length, 10);
  assert.equal(dates.filter(t => !G.inNenmatsu(t, ny) && !G.holidayName(t)).length, 9);
  const moved = G.buildEvents([r], { start: D('2026-12-24'), months: 2, hol: 'next', nenmatsu: ny });
  const jan = moved.events.filter(e => G.fmt(e.date).startsWith('2027-01'));
  assert.ok(jan.some(e => G.fmt(e.date) === '2027-01-12' && e.moved));
});
test('5: 隔週', () => {
  assert.deepEqual(list(G.ruleDates(rule({ mode: 'biweekly', weekday: 3, base: D('2026-12-30') }),
    D('2026-12-24'), D('2027-02-28'))),
    ['2026-12-30', '2027-01-13', '2027-01-27', '2027-02-10', '2027-02-24']);
});
test('6: 祝日関数と内閣府CSVの照合（2026〜2027年）', () => {
  assert.equal(G.holidayName(D('2026-05-06')), '振替休日');
  assert.equal(G.holidayName(D('2026-09-22')), '国民の休日');
  assert.equal(G.holidayName(D('2027-01-11')), '成人の日');
  assert.equal(G.holidayName(D('2027-03-22')), '振替休日');
  assert.equal(G.holidayName(D('2026-03-20')), '春分の日');
  assert.equal(G.holidayName(D('2026-09-23')), '秋分の日');
  const csvPath = path.join(__dirname, '../../np_data/p25/syukujitsu.csv');
  const text = new TextDecoder('shift_jis').decode(fs.readFileSync(csvPath));
  const official = new Set();
  text.split(/\r?\n/).forEach(line => {
    const m = /^(\d{4})\/(\d{1,2})\/(\d{1,2}),/.exec(line);
    if (m && (+m[1] === 2026 || +m[1] === 2027)) {
      official.add(`${m[1]}-${m[2].padStart(2, '0')}-${m[3].padStart(2, '0')}`);
    }
  });
  const mine = new Set();
  [2026, 2027].forEach(y => Object.keys(G.holidays(y)).forEach(t => mine.add(G.fmt(+t))));
  assert.deepEqual([...mine].sort(), [...official].sort());
});
test('7: 折り返し（75オクテット）', () => {
  const line = 'SUMMARY:' + 'あ'.repeat(30);
  const folded = G.foldLine(line);
  folded.forEach(l => assert.ok(Buffer.byteLength(l, 'utf8') <= 75, l));
  assert.equal(folded.join('\r\n').replace(/\r\n /g, ''), line);
});
test('8: エスケープ', () => {
  assert.equal(G.escapeText('朝8時まで, 指定袋; 洗って出す'), '朝8時まで\\, 指定袋\\; 洗って出す');
  assert.equal(G.escapeText('a\\b\nc'), 'a\\\\b\\nc');
});
test('9: 日付形式（終日・時刻指定）', () => {
  const ev = [{ date: D('2026-12-30'), rule: rule({}), moved: false }];
  const ics = G.buildIcs(ev, { calName: 'ごみ出し', alarm: 'prev20', now: Date.UTC(2026, 11, 24) });
  assert.match(ics, /DTSTART;VALUE=DATE:20261230\r\n/);
  assert.match(ics, /DTEND;VALUE=DATE:20261231\r\n/);
  assert.match(ics, /TRIGGER:-PT4H\r\n/);
  const ev2 = [{ date: D('2026-12-30'), rule: rule({ timeMode: 'time', time: '08:00', dur: 30 }), moved: false }];
  const ics2 = G.buildIcs(ev2, { calName: 'ごみ出し', alarm: 'prev20', now: Date.UTC(2026, 11, 24) });
  assert.match(ics2, /DTSTART;TZID=Asia\/Tokyo:20261230T080000\r\n/);
  assert.match(ics2, /DTEND;TZID=Asia\/Tokyo:20261230T083000\r\n/);
  assert.match(ics2, /BEGIN:VTIMEZONE/);
  // 前日20:00 JST = 前日11:00Z
  assert.match(ics2, /TRIGGER;VALUE=DATE-TIME:20261229T110000Z\r\n/);
});
test('10: UIDの安定', () => {
  const ev = [{ date: D('2026-12-30'), rule: rule({}), moved: false }];
  const a = G.buildIcs(ev, { calName: 'ごみ出し', alarm: 'none', now: 0 });
  const b = G.buildIcs(ev, { calName: 'ごみ出し', alarm: 'none', now: 86400000 });
  const strip = s => s.replace(/DTSTAMP:[^\r]+/g, 'DTSTAMP:X');
  assert.equal(strip(a), strip(b));
});
test('11: 期間の月末処理と毎月31日', () => {
  assert.equal(G.fmt(G.periodEnd(D('2026-08-31'), 6)), '2027-02-27');
  assert.deepEqual(list(G.ruleDates(rule({ mode: 'monthly', dom: 31 }),
    D('2027-01-01'), D('2027-03-31'))), ['2027-01-31', '2027-03-31']);
});
