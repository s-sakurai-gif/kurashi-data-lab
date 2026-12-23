const test = require('node:test');
const assert = require('node:assert');
const core = require('../../np_data/p46/core.js');
const row = (o) => Object.assign({ name: 'x', price: 0, cycle: 1, uses: null,
  nextDate: '', trial: false, trialEnd: '', altYear: null, remind: false }, o);

test('1-4: 年間・月あたり・1回あたり', () => {
  const a = row({ price: 1490, cycle: 1, uses: 4 });
  assert.strictEqual(core.annualOf(a), 17880);
  assert.strictEqual(core.monthlyOf(a), 1490);
  assert.strictEqual(core.cpuOf(a), 373);
  const b = row({ price: 12980, cycle: 12, uses: 2 });
  assert.strictEqual(core.annualOf(b), 12980);
  assert.strictEqual(core.monthlyOf(b), 1082);
  assert.strictEqual(core.cpuOf(b), 541);
  assert.strictEqual(core.annualOf(row({ price: 2970, cycle: 3 })), 11880);
  assert.strictEqual(core.monthlyOf(row({ price: 2970, cycle: 3 })), 990);
  assert.strictEqual(core.annualOf(row({ price: 5400, cycle: 6 })), 10800);
  assert.strictEqual(core.monthlyOf(row({ price: 5400, cycle: 6 })), 900);
});
test('5: 合計は1回だけ丸める', () => {
  const rows = [row({ name: 'a', price: 1490 }), row({ name: 'b', price: 12980, cycle: 12 }),
                row({ name: 'c', price: 2970, cycle: 3 }), row({ name: 'd', price: 5400, cycle: 6 })];
  const s = core.summarize(rows, 1000);
  assert.strictEqual(s.annualTotal, 53540);
  assert.strictEqual(s.monthlyTotal, 4462);
});
test('6-8: 年額プランとの損益分岐', () => {
  let c = core.altCompare(row({ price: 1490, altYear: 14900 }));
  assert.strictEqual(c.diff, 2980); assert.strictEqual(c.breakEven, 10);
  c = core.altCompare(row({ price: 1200, altYear: 13000 }));
  assert.strictEqual(c.diff, 1400); assert.strictEqual(c.breakEven, 11);
  c = core.altCompare(row({ price: 1000, altYear: 12000 }));
  assert.match(c.note, /同額/);
  c = core.altCompare(row({ price: 1000, altYear: 13000 }));
  assert.match(c.note, /安くなりません/);
});
test('9: 並び順（0回が先頭、次に1回あたり大）', () => {
  const unused = row({ name: 'unused', price: 500, uses: 0 });
  const pricey = row({ name: 'pricey', price: 2000, uses: 1 });
  const s = core.summarize([pricey, unused], 1000);
  assert.strictEqual(s.sorted[0].row.name, 'unused');
  assert.strictEqual(s.sorted[1].row.name, 'pricey');
  assert.ok(s.sorted.every(x => x.label === '候補'));
});
test('10: .ics 体験終了イベント（折り返しを戻して完全一致）', () => {
  const rows = [row({ name: 'テスト,契約;A\\B', price: 1490, trial: true, trialEnd: '2027-01-15' })];
  const out = core.buildIcs(rows, { today: '2026-12-24', alarms: ['day1'],
    dtstamp: '20261224T000000Z', uid: () => 'test-0001@kurashidatalab.com' });
  assert.strictEqual(out.count, 1);
  const unfolded = out.text.replace(/\r\n /g, '');
  const expected = [
    'BEGIN:VEVENT', 'UID:test-0001@kurashidatalab.com', 'DTSTAMP:20261224T000000Z',
    'DTSTART;VALUE=DATE:20270115', 'DTEND;VALUE=DATE:20270116',
    'SUMMARY:【体験終了日】テスト\\,契約\\;A\\\\B（続けないなら、この日より前に解約を）',
    'DESCRIPTION:テスト\\,契約\\;A\\\\Bの無料体験が2027-01-15に終わり、その後は有料になる場合があります。続けない場合は、この日より前に（前日までが必要なサービスもあります）解約の手続きをしてください。体験後の請求予定額: 1490円（1か月ごと）。手続きの方法と締め切りの時刻は、各サービスの案内で確認してください。',
    'TRANSP:TRANSPARENT', 'BEGIN:VALARM', 'ACTION:DISPLAY',
    'DESCRIPTION:【体験終了日】テスト\\,契約\\;A\\\\B（続けないなら、この日より前に解約を）',
    'TRIGGER:-PT15H', 'END:VALARM', 'END:VEVENT'].join('\r\n');
  assert.ok(unfolded.includes(expected), unfolded);
  for (const line of out.text.split('\r\n'))
    assert.ok(Buffer.byteLength(line, 'utf8') <= 75, line);
  assert.ok(out.text.endsWith('\r\n'));
  assert.ok(!/(^|[^\r])\n/.test(out.text));
});
test('11: 更新日の月末丸めと過去日付の繰り上げ', () => {
  const dates = core.renewalDates(row({ nextDate: '2027-01-31', cycle: 1 }), '2026-12-24');
  assert.deepStrictEqual(dates.slice(0, 5),
    ['2027-01-31', '2027-02-28', '2027-03-31', '2027-04-30', '2027-05-31']);
  assert.strictEqual(dates.length, 12);
  const past = core.renewalDates(row({ nextDate: '2026-11-30', cycle: 1 }), '2026-12-24');
  assert.strictEqual(past[0], '2026-12-30');
  assert.strictEqual(past.length, 12);
  assert.deepStrictEqual(core.renewalDates(row({ nextDate: '2028-02-29', cycle: 12 }), '2026-12-24'),
    ['2028-02-29', '2029-02-28']);
});
test('12: 全角40文字の折り返しは75オクテット以内', () => {
  const line = 'SUMMARY:' + 'あ'.repeat(40);
  const folded = core.foldLine(line);
  const parts = folded.split('\r\n ');
  assert.strictEqual(Buffer.byteLength(parts[0], 'utf8'), 74);
  assert.strictEqual(Buffer.byteLength(' ' + parts[1], 'utf8'), 55);
  assert.strictEqual(folded.replace(/\r\n /g, ''), line);
});
test('CSV: 式として実行される名前を無害化', () => {
  const csv = core.buildCsv([row({ name: '=1+1', price: 100 })]);
  assert.ok(csv.includes('"\'=1+1"'));
  assert.ok(csv.startsWith('\uFEFF'));
});
test('JSON: 往復と不正値の拒否', () => {
  const rows = [row({ name: 'a', price: 1490, uses: 4, altYear: 14900 })];
  assert.deepStrictEqual(core.parseJson(core.toJson(rows))[0].price, 1490);
  assert.throws(() => core.parseJson('{"v":1,"rows":[{"name":"a","price":-1,"cycle":1}]}'));
  assert.throws(() => core.parseJson('{"v":1,"rows":[{"name":"a","price":1,"cycle":1,"nextDate":"2027-02-30"}]}'));
});
