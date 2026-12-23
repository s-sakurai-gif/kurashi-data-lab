/* 都道府県別 最低賃金の一覧と年別推移: 画面の動き。入力値は通信しない（通信は同一オリジンのJSON読み込みだけ）。 */
(function () {
  'use strict';
  var L = window.KDLMW;
  var TOOL_ID = 'pref-minimum-wage';
  var BASE = '/pref-minimum-wage/';
  var COLORS = ['#d9620f', '#007185', '#7b3fa0', '#2e7d32', '#b3261e'];
  var MAXSEL = 5;

  function $(id) { return document.getElementById(id); }
  function qsa(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }

  /* 計測: dataLayer.push だけ。入力値・ファイル名・本文は入れない */
  function push(obj) { try { window.dataLayer = window.dataLayer || []; window.dataLayer.push(obj); } catch (e) {} }
  var once = {};
  function run(mode, onlyOnce) {
    if (onlyOnce) { if (once[mode]) return; once[mode] = true; }
    push({ event: 'kdl_tool_run', tool_id: TOOL_ID, mode: mode });
  }
  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a[rel~="sponsored"]') : null;
    if (!a) return;
    var slotEl = a.closest('[data-kdl-slot]');
    push({ event: 'kdl_ad_click', tool_id: TOOL_ID, slot: slotEl ? slotEl.getAttribute('data-kdl-slot') : 'end',
           program: (a.textContent || '').trim().slice(0, 40) });
  });

  var DATA = null, TILES = null, TODAY = L.jpToday();
  var prefs = [], byCode = {};

  /* ---------- 一覧表（HTMLに静的に書かれた行を並べ替え・絞り込みする） ---------- */
  var table = $('t-table'), tbody = table ? table.tBodies[0] : null;
  var rows = tbody ? qsa('tr[data-code]', tbody) : [];
  var sortKey = 'code', sortDir = 1;
  var NUMERIC = { code: 1, w: 1, diff: 1, pct: 1, eff: 0 };

  function refreshStates() {
    rows.forEach(function (tr) {
      var c = tr.querySelector('.t-state');
      if (c) c.textContent = L.stateOf(TODAY, tr.getAttribute('data-eff') || '');
    });
  }
  function applyFilter() {
    var q = $('t-q').value, b = $('t-block').value, shown = 0;
    rows.forEach(function (tr) {
      var ok = (!b || b === '全国' || tr.getAttribute('data-block') === b) &&
        L.matchPref(q, { name: tr.getAttribute('data-name'), kana: tr.getAttribute('data-kana') });
      tr.hidden = !ok;
      if (ok) shown++;
    });
    $('t-count').textContent = shown ? shown + '都道府県を表示しています' : '該当する都道府県がありません';
    var empty = $('t-empty');
    if (empty) empty.hidden = shown !== 0;
  }
  function applySort() {
    var k = sortKey, dir = sortDir;
    var sorted = rows.slice().sort(function (a, b) {
      var va = a.getAttribute('data-' + k), vb = b.getAttribute('data-' + k), r;
      if (NUMERIC[k] === 0) r = (va || '9999').localeCompare(vb || '9999');
      else {
        var na = va === '' ? -Infinity : Number(va), nb = vb === '' ? -Infinity : Number(vb);
        r = na === nb ? 0 : (na < nb ? -1 : 1);
      }
      if (r === 0) r = a.getAttribute('data-code') < b.getAttribute('data-code') ? -1 : 1;
      return r * dir;
    });
    sorted.forEach(function (tr) { tbody.insertBefore(tr, $('t-empty') || null); });
    qsa('th[data-key]', table).forEach(function (th) {
      th.setAttribute('aria-sort', th.getAttribute('data-key') === k ? (dir === 1 ? 'ascending' : 'descending') : 'none');
    });
  }
  function initTable() {
    if (!table) return;
    qsa('th[data-key]', table).forEach(function (th) {
      var key = th.getAttribute('data-key');
      var btn = document.createElement('button');
      btn.type = 'button'; btn.className = 't-sort';
      btn.textContent = th.textContent;
      th.textContent = ''; th.appendChild(btn);
      th.setAttribute('aria-sort', key === sortKey ? 'ascending' : 'none');
      btn.addEventListener('click', function () {
        if (sortKey === key) sortDir = -sortDir; else { sortKey = key; sortDir = (key === 'code' ? 1 : -1); }
        applySort(); run('table_sort', true);
      });
    });
    $('t-q').addEventListener('input', function () { applyFilter(); run('table_filter', true); });
    $('t-block').addEventListener('change', function () { applyFilter(); run('table_filter', true); });
    refreshStates();
  }

  /* ---------- 地図（タイルグリッド） ---------- */
  function renderMap() {
    var box = $('t-map');
    if (!box || !TILES) return;
    var key = String(DATA.meta.fy_latest);
    var ex = L.extremes(prefs, DATA.meta.fy_latest), step = (ex.max - ex.min) / 5;
    var html = '';
    TILES.forEach(function (t) {
      var p = byCode[t.code]; if (!p) return;
      var w = p.hist[key].w, bin = L.mapBin(w, ex.min, ex.max);
      var nm = p.name === '北海道' ? '北海' : p.name.slice(0, -1);
      html += '<li class="t-tile t-b' + bin + (nm.length > 2 ? ' t-l3' : '') + '" style="grid-column:' + (t.col + 1) + ';grid-row:' + (t.row + 1) +
        '" title="' + esc(p.name) + ' ' + L.fmtInt(w) + '円"><span class="t-tn">' + esc(nm) + '</span><span class="t-tv">' + w + '</span><span class="t-sr"> ' + esc(p.name) + ' ' + L.fmtInt(w) + '円</span></li>';
    });
    box.innerHTML = html;
    var lg = '';
    for (var i = 0; i < 5; i++) {
      var lo = Math.round(ex.min + step * i), hi = i === 4 ? ex.max : Math.round(ex.min + step * (i + 1)) - 1;
      lg += '<li><span class="t-sw t-b' + i + '"></span>' + L.fmtInt(lo) + '〜' + L.fmtInt(hi) + '円</li>';
    }
    $('t-legend').innerHTML = lg;
  }

  /* ---------- 年別推移グラフ（uPlot は画面に入ったときに読み込む） ---------- */
  var selected = [], chart = null, uplotState = 'idle', chartVisible = false, sortedYears = [];

  function chartTable() {
    var head = '<tr><th scope="col">年度</th>' + selected.map(function (c) { return '<th scope="col">' + esc(byCode[c].name) + '</th>'; }).join('') + '</tr>';
    var body = sortedYears.map(function (y) {
      return '<tr><th scope="row">' + esc(L.yearLabel(y)) + '</th>' + selected.map(function (c) { return '<td>' + L.fmtInt(byCode[c].hist[String(y)].w) + '</td>'; }).join('') + '</tr>';
    }).join('');
    $('t-chart-table').innerHTML = '<caption>選んだ都道府県の最低賃金（円）の推移</caption><thead>' + head + '</thead><tbody>' + body + '</tbody>';
  }
  function drawChart() {
    var box = $('t-chart');
    if (!box) return;
    chartTable();
    if (uplotState !== 'ready' || !selected.length) {
      if (chart) { chart.destroy(); chart = null; }
      return;
    }
    if (chart) { chart.destroy(); chart = null; }
    box.innerHTML = '';
    var data = [sortedYears.slice()];
    var series = [{}];
    selected.forEach(function (c, i) {
      data.push(sortedYears.map(function (y) { return byCode[c].hist[String(y)].w; }));
      series.push({ label: byCode[c].name, stroke: COLORS[i % COLORS.length], width: 2, points: { show: true, size: 6 },
        value: function (u, v) { return v == null ? '—' : L.fmtInt(v) + '円'; } });
    });
    var narrow = box.clientWidth < 520;
    var short = (box.clientWidth - 70) / (sortedYears.length - 1) < 96;   /* 1年あたりの幅が狭ければ西暦だけ */
    var opts = {
      width: Math.max(260, box.clientWidth), height: narrow ? 280 : 340, series: series,
      scales: { x: { time: false, range: function () { return [sortedYears[0], sortedYears[sortedYears.length - 1]]; } },
        y: { range: function (u, min, max) { return [Math.floor((min - 20) / 50) * 50, Math.ceil((max + 20) / 50) * 50]; } } },
      axes: [
        { space: narrow ? 44 : (short ? 56 : 96), incrs: [1, 2], values: function (u, v) { return v.map(function (y) { return narrow ? "'" + String(y).slice(2) : (short ? String(y) : L.yearLabel(y)); }); } },
        { size: 62, label: '円', values: function (u, v) { return v.map(function (n) { return L.fmtInt(n); }); } }
      ],
      padding: [10, 26, null, null],
      legend: { live: false }
    };
    chart = new window.uPlot(opts, data, box);
  }
  function loadUPlot() {
    if (uplotState !== 'idle') return;
    uplotState = 'loading';
    var link = document.createElement('link');
    link.rel = 'stylesheet'; link.href = BASE + 'vendor/uplot-1.6.32/uPlot.min.css';
    document.head.appendChild(link);
    var s = document.createElement('script');
    s.src = BASE + 'vendor/uplot-1.6.32/uPlot.iife.min.js';
    s.onload = function () { uplotState = 'ready'; drawChart(); };
    s.onerror = function () {
      uplotState = 'failed';
      $('t-chart').innerHTML = '<p class="t-note">グラフを読み込めませんでした。下の表で数値をご確認ください。</p>';
    };
    document.head.appendChild(s);
  }
  function initChart() {
    var pick = $('t-pick');
    if (!pick) return;
    sortedYears = Object.keys(prefs[0].hist).map(Number).sort(function (a, b) { return a - b; });
    selected = L.defaultSelection(prefs, DATA.meta.fy_latest);
    pick.innerHTML = prefs.map(function (p) {
      return '<label class="t-chk"><input type="checkbox" name="t-pref" value="' + p.code + '"' + (selected.indexOf(p.code) !== -1 ? ' checked' : '') + '> ' + esc(p.name) + '</label>';
    }).join('');
    pick.addEventListener('change', function (e) {
      var cb = e.target;
      if (!cb || cb.name !== 't-pref') return;
      var msg = $('t-pick-msg');
      if (cb.checked) {
        if (selected.length >= MAXSEL) { cb.checked = false; msg.textContent = '5県までです'; return; }
        selected.push(cb.value);
      } else {
        selected = selected.filter(function (c) { return c !== cb.value; });
      }
      msg.textContent = selected.length ? selected.length + '県を選んでいます（最大5県）' : '県を選ぶとグラフが出ます';
      drawChart(); run('chart_select', true);
    });
    $('t-pick-msg').textContent = selected.length + '県を選んでいます（最大5県）';
    chartTable();
    var box = $('t-chart');
    box.innerHTML = '<p class="t-note">グラフを読み込み中です…</p>';
    if ('IntersectionObserver' in window) {
      var io = new IntersectionObserver(function (ents) {
        if (ents.some(function (en) { return en.isIntersecting; })) { io.disconnect(); chartVisible = true; loadUPlot(); }
      }, { rootMargin: '200px' });
      io.observe(box);
    } else { loadUPlot(); }
    var tm = null;
    window.addEventListener('resize', function () {
      clearTimeout(tm);
      tm = setTimeout(function () { if (chart) drawChart(); }, 150);
    });
  }

  /* ---------- 確かめる欄 ---------- */
  var errBox = $('t-err');
  function showErr(msg) {
    errBox.textContent = msg;
    errBox.hidden = !msg;
  }
  function prefOptions(sel) {
    sel.innerHTML = prefs.map(function (p) { return '<option value="' + p.code + '">' + esc(p.name) + '</option>'; }).join('');
    sel.value = '13';
  }
  function latestW(code) { return byCode[code].hist[String(DATA.meta.fy_latest)].w; }

  function judgeLines(code, wage, decimals, geEqual) {
    var p = byCode[code], cu = L.currentAndUpcoming(p, TODAY), out = [];
    function line(label, t) {
      var j = L.judge(wage, t.w);
      out.push('<li><span class="t-lab">' + esc(label) + '：' + esc(p.name) + ' ' + L.fmtInt(t.w) + '円（' + esc(L.fmtDate(t.d)) + '発効' + (t.d && t.d > TODAY ? '予定' : '') + '）</span><br><span class="result t-judge t-' + j.kind + '">' + esc(L.judgeText(j, decimals, geEqual)) + '</span></li>');
    }
    if (cu.current && cu.upcoming) { line('現在有効な額', cu.current); line('発効予定の額', cu.upcoming); }
    else if (cu.current) line('最新年度（' + L.yearLabel(cu.current.year) + '）', cu.current);
    else if (cu.upcoming) line('発効予定の額', cu.upcoming);
    return '<ul class="t-judges">' + out.join('') + '</ul>';
  }

  function runHourly(e) {
    if (e) e.preventDefault();
    var res = $('c-result'); res.innerHTML = ''; showErr('');
    var w = L.validateNumber($('c-wage').value, { label: '時給', min: 0, max: 100000, bare: true });
    if (!w.ok) { showErr(w.msg); return; }
    var h = L.validateNumber($('c-hours').value, { label: '週の所定労働時間', min: 0, max: 80 });
    if (!h.ok) { showErr(h.msg); return; }
    res.innerHTML = judgeLines($('c-pref').value, w.value, 0) +
      '<dl class="t-dl"><dt>月収の目安</dt><dd id="c-month">' + L.fmtInt(L.monthlyIncome(w.value, h.value)) + '円</dd>' +
      '<dt>年収の目安</dt><dd id="c-year">' + L.fmtInt(L.annualIncome(w.value, h.value)) + '円</dd></dl>' +
      '<p class="t-note">月収・年収は「年52週働く・欠勤や休業なし・残業手当や各種手当を含まない」と置いた単純な目安です。</p>' +
      '<p class="t-note">判定は額の比較だけで、法律上の違反かどうかの判断ではありません（最低賃金の対象になる賃金は手当の種類で変わります）。</p>';
    run('hourly');
  }
  function runMonthly(e) {
    if (e) e.preventDefault();
    var res = $('m-result'); res.innerHTML = ''; showErr('');
    var m = L.validateNumber($('m-salary').value, { label: '月給', min: 0, max: 10000000 });
    if (!m.ok) { showErr(m.msg); return; }
    var d = L.validateNumber($('m-days').value, { label: '年間の所定労働日数', min: 1, max: 366 });
    if (!d.ok) { showErr(d.msg); return; }
    var h = L.validateNumber($('m-hday').value, { label: '1日の所定労働時間', min: 0.5, max: 24 });
    if (!h.ok) { showErr(h.msg); return; }
    var hourly = L.hourlyFromMonthly(m.value, d.value, h.value);
    res.innerHTML = '<p class="t-conv">換算時給：<strong id="m-hourly">' + L.round2(hourly).toFixed(2).replace(/\B(?=(\d{3})+(?!\d))/g, ',') + '円</strong></p>' +
      judgeLines($('m-pref').value, hourly, 2, true) +
      '<p class="t-note">月給×12÷（年間の所定労働日数×1日の所定労働時間）で換算しています。判定は四捨五入前の値で行い、額の比較だけです（法律上の違反かどうかの判断ではありません）。</p>';
    run('monthly');
  }
  function initCalc() {
    prefOptions($('c-pref')); prefOptions($('m-pref'));
    var dirty = false;
    $('c-wage').addEventListener('input', function () { dirty = true; });
    function fillWage() { if (!dirty) $('c-wage').value = String(latestW($('c-pref').value)); }
    $('c-pref').addEventListener('change', fillWage);
    fillWage();
    $('c-form').addEventListener('submit', runHourly);
    $('m-form').addEventListener('submit', runMonthly);
    var tabs = qsa('[role="tab"]');
    function select(tab, focus) {
      tabs.forEach(function (t) {
        var on = t === tab;
        t.setAttribute('aria-selected', on ? 'true' : 'false'); t.tabIndex = on ? 0 : -1;
        $(t.getAttribute('aria-controls')).hidden = !on;
      });
      showErr('');
      if (focus) tab.focus();
    }
    tabs.forEach(function (t, i) {
      t.addEventListener('click', function () { select(t); });
      t.addEventListener('keydown', function (e) {
        var n = null;
        if (e.key === 'ArrowRight') n = tabs[(i + 1) % tabs.length];
        else if (e.key === 'ArrowLeft') n = tabs[(i + tabs.length - 1) % tabs.length];
        else if (e.key === 'Home') n = tabs[0];
        else if (e.key === 'End') n = tabs[tabs.length - 1];
        if (n) { e.preventDefault(); select(n, true); }
      });
    });
  }

  function start() {
    initTable();
    fetch(BASE + 'data/min-wage.json').then(function (r) { return r.json(); }).then(function (d) {
      DATA = d; prefs = d.prefs; prefs.forEach(function (p) { byCode[p.code] = p; });
      return fetch(BASE + 'data/tilegrid.json').then(function (r) { return r.json(); }).catch(function () { return []; });
    }).then(function (t) {
      TILES = t;
      renderMap(); initChart(); initCalc();
      document.documentElement.setAttribute('data-t-ready', '1');
    }).catch(function () {
      var m = $('t-loaderr'); if (m) m.hidden = false;
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
