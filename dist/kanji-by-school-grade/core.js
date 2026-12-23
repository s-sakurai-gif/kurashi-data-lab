/* No.45 学年別漢字配当表 純粋関数（自前実装）。
   学年と字だけを扱う。 */
(function (root, factory) {
  var api = factory();
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.KDLKanji = api;
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  function entries(data) {
    var pref = {};
    [...data.meta.prefecture20].forEach(function (c) { pref[c] = true; });
    var out = [];
    Object.keys(data.grades).sort().forEach(function (g) {
      [...data.grades[g]].forEach(function (c) {
        out.push({ c: c, grade: Number(g), pref: !!pref[c] });
      });
    });
    return out;
  }
  function filterKanji(list, opts) {
    opts = opts || {};
    var q = String(opts.query || '').trim();
    return list.filter(function (e) {
      if (opts.grade && e.grade !== opts.grade) return false;
      if (opts.prefOnly && !e.pref) return false;
      if (q && q.indexOf(e.c) < 0) return false;
      return true;
    });
  }
  function findGrade(list, ch) {
    var hit = list.filter(function (e) { return e.c === ch; })[0];
    return hit ? hit.grade : null;
  }
  /* 書き取りシート: A4縦・余白15mm・見出し15mm・1行20mm */
  function sheetLayout(count, boxes) {
    var rowsPerPage = Math.floor((297 - 2 * 15 - 15) / 20);
    var side = Math.min(15, (180 - 30) / boxes);
    return { rowsPerPage: rowsPerPage, sideMm: side,
             pages: count === 0 ? 0 : Math.ceil(count / rowsPerPage) };
  }
  /* 印刷用一覧: 10列・行の高さ24mm */
  function listLayout(count) {
    var rowsPerPage = Math.floor((297 - 30 - 15) / 24);
    var perPage = rowsPerPage * 10;
    return { rowsPerPage: rowsPerPage, perPage: perPage,
             pages: count === 0 ? 0 : Math.ceil(count / perPage) };
  }
  function validateData(data) {
    var errors = [], seen = {}, total = 0;
    Object.keys(data.grades).forEach(function (g) {
      var chars = [...data.grades[g]];
      total += chars.length;
      if (chars.length !== data.meta.gradeCounts[g])
        errors.push(g + '年: ' + chars.length + '字（期待 ' + data.meta.gradeCounts[g] + '字）');
      chars.forEach(function (c) {
        if (seen[c]) errors.push('重複: ' + c);
        seen[c] = g;
      });
    });
    if (total !== data.meta.total) errors.push('合計 ' + total + '字（期待 ' + data.meta.total + '字）');
    var pref = [...data.meta.prefecture20];
    if (pref.length !== 20) errors.push('都道府県名の字が20字ではありません');
    pref.forEach(function (c) {
      if (seen[c] !== '4') errors.push('都道府県名の字 ' + c + ' が4年にありません');
    });
    return errors;
  }
  return { entries: entries, filterKanji: filterKanji, findGrade: findGrade,
           sheetLayout: sheetLayout, listLayout: listLayout, validateData: validateData };
});
