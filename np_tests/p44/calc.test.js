const test = require('node:test');
const assert = require('node:assert');
const path = require('node:path');
const fs = require('node:fs');
const C = require(path.join(__dirname, '../../np_data/p44/src/calc.js'));
const months = JSON.parse(fs.readFileSync(
  path.join(__dirname, '../../np_data/p44/rokuyo-table.json'), 'utf8')).months;

test('1: 2027年の祝日17件', () => {
  const list = C.holidayList(2027);
  assert.equal(list.length, 17);
  assert.deepEqual(list.map(h => h.date.slice(5)),
    ['01-01', '01-11', '02-11', '02-23', '03-21', '03-22', '04-29', '05-03', '05-04',
     '05-05', '07-19', '08-11', '09-20', '09-23', '10-11', '11-03', '11-23']);
});
test('2: 2026年の祝日18件（国民の休日・振替休日を含む）', () => {
  const list = C.holidayList(2026);
  assert.equal(list.length, 18);
  assert.equal(C.holidayName('2026-05-06'), '振替休日');
  assert.equal(C.holidayName('2026-09-22'), '国民の休日');
});
test('3: 春分・秋分', () => {
  assert.equal(C.springEquinox(2026), 20); assert.equal(C.autumnEquinox(2026), 23);
  assert.equal(C.springEquinox(2027), 21); assert.equal(C.autumnEquinox(2027), 23);
  assert.equal(C.springEquinox(2028), 20); assert.equal(C.autumnEquinox(2028), 22);
});
test('4: 特例の年2020・2021', () => {
  assert.equal(C.holidayName('2020-07-23'), '海の日');
  assert.equal(C.holidayName('2020-07-24'), 'スポーツの日');
  assert.equal(C.holidayName('2020-08-10'), '山の日');
  assert.equal(C.holidayName('2021-07-22'), '海の日');
  assert.equal(C.holidayName('2021-07-23'), 'スポーツの日');
  assert.equal(C.holidayName('2021-08-08'), '山の日');
  assert.equal(C.holidayName('2021-08-09'), '振替休日');
});
test('5: 将来の年2028・2029', () => {
  assert.equal(C.holidayName('2028-01-10'), '成人の日');
  assert.equal(C.holidayName('2028-07-17'), '海の日');
  assert.equal(C.holidayName('2028-09-18'), '敬老の日');
  assert.equal(C.holidayName('2028-09-22'), '秋分の日');
  assert.equal(C.holidayName('2028-10-09'), 'スポーツの日');
  assert.equal(C.holidayName('2029-02-12'), '振替休日');
  assert.equal(C.holidayName('2029-04-30'), '振替休日');
  assert.equal(C.holidayName('2029-09-24'), '振替休日');
});
test('6: 行の数', () => {
  assert.equal(C.monthRows(2027, 3, 0), 5);
  assert.equal(C.monthRows(2027, 3, 1), 5);
  assert.equal(C.monthRows(2027, 2, 1), 4);
  assert.equal(C.monthRows(2026, 8, 1), 6);
  assert.equal(C.monthRows(2026, 8, 0), 6);
});
test('7-8: 六曜（旧正月・閏月）', () => {
  assert.equal(C.rokuyo('2026-02-17', months), '先勝');
  assert.equal(C.rokuyo('2025-07-25', months), '赤口');
  assert.equal(C.rokuyo('2025-08-23', months), '先勝');
  assert.equal(C.rokuyo('2032-06-01', months), null);
});
test('9: 和暦', () => {
  assert.equal(C.wareki(2027), '令和9年');
  assert.equal(C.wareki(2019), '令和元年');
});
test('10: 暫定表示', () => {
  assert.equal(C.isProvisional(2027, '2026-12-24'), false);
  assert.equal(C.isProvisional(2028, '2026-12-24'), true);
  assert.equal(C.isProvisional(2028, '2027-02-09'), true);
  assert.equal(C.isProvisional(2028, '2027-02-10'), false);
});
test('11: 予定の展開', () => {
  assert.deepEqual(C.expandEvent({ date: '2027-03-03', repeat: 'weekly' }, 2027, 3),
    ['2027-03-03', '2027-03-10', '2027-03-17', '2027-03-24', '2027-03-31']);
  assert.deepEqual(C.expandEvent({ date: '2027-01-31', repeat: 'monthly' }, 2027, 2), []);
  assert.deepEqual(C.expandEvent({ date: '2027-01-31', repeat: 'monthly' }, 2027, 3), ['2027-03-31']);
  assert.deepEqual(C.expandEvent({ date: '2028-02-29', repeat: 'yearly' }, 2029, 2), []);
});
test('12: 色分けの判定材料（2027年3月）', () => {
  assert.equal(C.dow('2027-03-21'), 0);
  assert.equal(C.holidayName('2027-03-21'), '春分の日');
  assert.equal(C.holidayName('2027-03-22'), '振替休日');
});
test('内閣府CSVと2020〜2027年の全日一致（既存p25の取得ファイルで検証）', () => {
  const csvPath = path.join(__dirname, '../../np_data/p25/syukujitsu.csv');
  if (!fs.existsSync(csvPath)) return; // 取得ファイルが無い環境では省略
  const text = new TextDecoder('shift_jis').decode(fs.readFileSync(csvPath));
  const rows = text.trim().split(/\r?\n/).slice(1).map(l => l.split(','));
  const csvDates = new Set();
  for (const [d] of rows) {
    const [y, m, dd] = d.split('/');
    if (+y < 2020 || +y > 2027) continue;
    csvDates.add(y + '-' + m.padStart(2, '0') + '-' + dd.padStart(2, '0'));
  }
  const calcDates = new Set();
  for (let y = 2020; y <= 2027; y++) C.holidayList(y).forEach(h => calcDates.add(h.date));
  assert.deepEqual([...calcDates].sort(), [...csvDates].sort());
});
test('PDFの構造（1ページ・A4縦）', () => {
  const jpg = new Uint8Array([0xff, 0xd8, 0xff, 0xd9]);
  const pdf = C.buildPdf(jpg, 2480, 3508, 595.28, 841.89);
  const s = Buffer.from(pdf).toString('latin1');
  assert.ok(s.startsWith('%PDF-1.4'));
  assert.ok(s.includes('/Count 1'));
  assert.ok(s.includes('/MediaBox [0 0 595.28 841.89]'));
  const sx = +s.match(/startxref\n(\d+)/)[1];
  assert.equal(s.slice(sx, sx + 4), 'xref');
});
