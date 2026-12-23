const test = require('node:test');
const assert = require('node:assert');
const core = require('../../np_data/p45/core.js');
const data = require('../../np_data/p45/kanji.json');
const list = core.entries(data);

test('字数の整合: 80/160/200/202/193/191 合計1026・重複なし', () => {
  assert.deepStrictEqual(core.validateData(data), []);
  assert.strictEqual(list.length, 1026);
});
test('書き取りシート行数12・ページ数', () => {
  assert.strictEqual(core.sheetLayout(80, 8).rowsPerPage, 12);
  assert.strictEqual(core.sheetLayout(80, 8).pages, 7);
  assert.strictEqual(core.sheetLayout(160, 8).pages, 14);
  assert.strictEqual(core.sheetLayout(200, 8).pages, 17);
  assert.strictEqual(core.sheetLayout(202, 8).pages, 17);
  assert.strictEqual(core.sheetLayout(193, 8).pages, 17);
  assert.strictEqual(core.sheetLayout(191, 8).pages, 16);
});
test('枠の辺', () => {
  assert.strictEqual(core.sheetLayout(80, 8).sideMm, 15);
  assert.strictEqual(core.sheetLayout(80, 12).sideMm, 12.5);
});
test('都道府県名20字は4年', () => {
  const pref = core.filterKanji(list, { prefOnly: true });
  assert.strictEqual(pref.length, 20);
  assert.ok(pref.every(e => e.grade === 4));
  assert.strictEqual([...data.meta.prefecture20].sort().join(''),
                     pref.map(e => e.c).sort().join(''));
});
test('字検索と学年', () => {
  assert.strictEqual(core.findGrade(list, '一'), 1);
  assert.strictEqual(core.filterKanji(list, { grade: 1 }).length, 80);
  assert.strictEqual(core.filterKanji(list, {}).length, 1026);
  assert.strictEqual(core.filterKanji(list, { query: '漢' })[0].grade, 3);
});
test('印刷用一覧: 1ページ100字', () => {
  assert.strictEqual(core.listLayout(80).perPage, 100);
  assert.strictEqual(core.listLayout(80).pages, 1);
  assert.strictEqual(core.listLayout(1026).pages, 11);
});
