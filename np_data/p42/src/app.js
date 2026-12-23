/* 家電の買い替え年数: 画面。データは同一オリジンの data.json だけを読み、入力は送信しない。 */
(function () {
  'use strict';
  var C = window.ApplianceCalc, DATA = null;
  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) {
    return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function currentItem() {
    if (!DATA) return null;
    var id = $('item').value;
    for (var i = 0; i < DATA.items.length; i++) if (DATA.items[i].id === id) return DATA.items[i];
    return null;
  }
  function syncMode() {
    var bought = document.querySelector('input[name="mode"]:checked').value === 'bought';
    $('row-years').hidden = bought;
    $('row-bought').hidden = !bought;
    var item = currentItem();
    $('row-design').hidden = !(item && item.designTarget && item.designYears == null);
  }
  function run() {
    var item = currentItem();
    if (!item) { $('r').innerHTML = '<p class="err">データを読み込めませんでした。下の表をご覧ください。</p>'; return; }
    var mode = document.querySelector('input[name="mode"]:checked').value, years;
    if (mode === 'bought') {
      var now = new Date();
      years = C.yearsFromBought($('bought').value, { y: now.getFullYear(), m: now.getMonth() + 1 });
      if (years == null) {
        $('err-bought').textContent = '購入年月を今月以前で入れてください';
        $('r').innerHTML = ''; return;
      }
      $('err-bought').textContent = '';
    } else {
      years = Number($('years').value);
      if ($('years').value.trim() === '' || !C.validYears(years)) {
        $('err-years').textContent = '使用年数は0〜50年で入れてください';
        $('r').innerHTML = ''; return;
      }
      $('err-years').textContent = '';
    }
    var designInput = $('designYears').value.trim() === '' ? null : Number($('designYears').value);
    if (designInput != null && !(designInput > 0 && designInput <= 50)) designInput = null;
    var r = C.compare(item, years, designInput);
    function mark(p, label, cls) {
      if (p == null) return '';
      return '<div class="ap-mark ' + cls + '" style="left:' + p.toFixed(2) + '%">' +
        '<span>▼' + esc(label) + '</span></div>';
    }
    $('r').innerHTML =
      '<p><strong>' + esc(item.name) + '</strong>を' + C.fmt1(years) + '年使っている場合の位置です。</p>' +
      '<div class="ap-bar" role="img" aria-label="使用年数の帯グラフ。軸は0から' + r.axisMax + '年">' +
      mark(r.positions.avg, '平均' + (item.avgYears != null ? C.fmt1(item.avgYears) + '年' : ''), 'avg') +
      mark(r.positions.design, '標準' + (r.design != null ? C.fmt1(r.design) + '年' : ''), 'design') +
      mark(r.positions.you, 'あなた' + C.fmt1(years) + '年', 'you') +
      '</div><p class="legend">軸は0〜' + r.axisMax + '年です。平均は買い替えた世帯の平均使用年数で、寿命ではありません。</p>' +
      r.lines.map(function (l) { return '<p>' + esc(l) + '</p>'; }).join('');
  }
  function sortTable(key) {
    var tbody = document.querySelector('#ap-table tbody');
    if (!tbody || !DATA) return;
    var items = DATA.items.slice();
    if (key === 'avg') items.sort(function (a, b) { return (b.avgYears || 0) - (a.avgYears || 0); });
    tbody.innerHTML = items.map(function (it) {
      return '<tr><td>' + esc(it.name) + '</td><td>' + (it.avgYears == null ? '—' : C.fmt1(it.avgYears) + '年') +
        '</td><td>' + esc(DATA.meta.surveyMonth) + '</td><td>' +
        (it.designTarget ? '対象（年数は機種ごとに表示）' : '制度の対象外（標準使用期間の表示なし）') +
        '</td><td>' + esc(it.note || '') + '</td></tr>';
    }).join('');
  }
  document.addEventListener('DOMContentLoaded', function () {
    var now = new Date();
    $('bought').max = now.getFullYear() + '-' + ('0' + (now.getMonth() + 1)).slice(-2);
    document.querySelectorAll('input[name="mode"]').forEach(function (el) {
      el.addEventListener('change', syncMode);
    });
    $('item').addEventListener('change', syncMode);
    $('go').addEventListener('click', run);
    $('sort-name').addEventListener('click', function () { sortTable('name'); });
    $('sort-avg').addEventListener('click', function () { sortTable('avg'); });
    fetch('data.json').then(function (res) {
      if (!res.ok) throw new Error('load');
      return res.json();
    }).then(function (data) {
      DATA = data; syncMode();
    }).catch(function () {
      $('r').innerHTML = '<p class="err">データを読み込めませんでした。下の表をご覧ください。</p>';
    });
  });
})();
