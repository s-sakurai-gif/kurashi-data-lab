/* No.45 画面側。字のデータは同一オリジンの kanji.json のみ取得し、検索語は送らない。 */
(function () {
  'use strict';
  var $ = function (id) { return document.getElementById(id); };
  var data = null, list = [];
  function track(mode) {
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push({ event: 'tool_run', tool_slug: 'kanji-by-school-grade', mode: mode });
  }
  function currentFilter() {
    return { grade: Number($('kg-grade').value) || 0,
             query: $('kg-q').value, prefOnly: $('kg-pref').checked };
  }
  function render() {
    if (!list.length) return;
    var hits = window.KDLKanji.filterKanji(list, currentFilter());
    $('kg-count').textContent = hits.length + '字が見つかりました';
    var byGrade = {};
    hits.forEach(function (e) { (byGrade[e.grade] = byGrade[e.grade] || []).push(e); });
    var html = '';
    [1, 2, 3, 4, 5, 6].forEach(function (g) {
      if (!byGrade[g]) return;
      html += '<h3>' + g + '年（' + byGrade[g].length + '字）</h3><p class="kg-chars">' +
        byGrade[g].map(function (e) {
          return '<span' + (e.pref ? ' class="kg-pref" title="都道府県名に用いる字"' : '') + '>' + e.c + '</span>';
        }).join('') + '</p>';
    });
    $('kg-list').innerHTML = html ||
      '<p>見つかりませんでした。字は1字で入れてください（小学校の配当表にない字は出ません）。</p>';
  }
  function sheet() {
    var grade = Number($('kg-sheet-grade').value);
    var boxes = Math.min(12, Math.max(5, Number($('kg-boxes').value) || 8));
    var ghost = $('kg-ghost').checked;
    var chars = list.filter(function (e) { return e.grade === grade; });
    if (!chars.length) { $('kg-count').textContent = 'シートを作る字がありません'; return; }
    var layout = window.KDLKanji.sheetLayout(chars.length, boxes);
    var html = '<h2 class="kg-print-title">' + grade + '年の漢字 書き取りシート（' + chars.length + '字・' + layout.pages + 'ページ）</h2>';
    chars.forEach(function (e) {
      html += '<div class="kg-row"><span class="kg-row-label">' + grade + '年</span>';
      for (var i = 0; i < boxes; i++) {
        html += '<span class="kg-box" style="width:' + layout.sideMm + 'mm;height:' + layout.sideMm + 'mm">' +
          (i === 0 && ghost ? '<span class="kg-ghost">' + e.c + '</span>' : '') + '</span>';
      }
      html += '</div>';
    });
    $('kg-print').innerHTML = html;
    $('kg-print-wrap').hidden = false;
    track('sheet');
    $('kg-print-wrap').scrollIntoView();
  }
  function printList() {
    var grade = Number($('kg-sheet-grade').value);
    var chars = list.filter(function (e) { return e.grade === grade; });
    $('kg-print').innerHTML = '<h2 class="kg-print-title">' + grade + '年の漢字一覧（' + chars.length + '字）</h2>' +
      '<p class="kg-print-list">' + chars.map(function (e) { return '<span>' + e.c + '</span>'; }).join('') + '</p>';
    $('kg-print-wrap').hidden = false;
    track('print_list');
    $('kg-print-wrap').scrollIntoView();
  }
  ['kg-grade', 'kg-q', 'kg-pref'].forEach(function (id) {
    $(id).addEventListener('input', render);
    $(id).addEventListener('change', render);
  });
  $('kg-reset').addEventListener('click', function () {
    $('kg-grade').value = '0'; $('kg-q').value = ''; $('kg-pref').checked = false; render();
  });
  $('kg-sheet').addEventListener('click', sheet);
  $('kg-list-print').addEventListener('click', printList);
  $('kg-print-btn').addEventListener('click', function () {
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push({ event: 'tool_output', tool_slug: 'kanji-by-school-grade', format: 'print' });
    window.print();
  });
  fetch('kanji.json').then(function (r) { return r.json(); }).then(function (json) {
    data = json; list = window.KDLKanji.entries(data); render();
  }).catch(function () {
    $('kg-count').textContent = '全学年のデータを読み込めませんでした。下の一覧をご覧ください。';
  });
})();
