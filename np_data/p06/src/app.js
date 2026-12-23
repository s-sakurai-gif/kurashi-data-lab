/* 光回線 乗り換え・解約月の実質負担: 画面の処理。入力はこの端末内の変数だけで扱い、外へ送らない。 */
(function () {
  'use strict';
  var TOOL = 'fiber-internet-cancel-cost';
  var FC = window.FiberCalc;
  var form = document.getElementById('fc-form');
  var rEl = document.getElementById('r');
  var state = null; // {values, res}

  function $(id) { return document.getElementById(id); }
  function track(name, params) {
    try {
      window.dataLayer = window.dataLayer || [];
      var d = { event: name, tool: TOOL };
      for (var k in params) d[k] = params[k];
      window.dataLayer.push(d);
    } catch (e) {}
  }
  function yen(n) { return FC.yen(n); }

  var specs = [].map.call(form.querySelectorAll('[data-fc]'), function (el) {
    return { id: el.id, min: Number(el.getAttribute('data-min')), max: Number(el.getAttribute('data-max')), def: el.getAttribute('data-def') };
  });

  function readRaw() {
    var raw = {};
    specs.forEach(function (s) { raw[s.id] = $(s.id).value; });
    return raw;
  }
  function clearErrors() {
    [].forEach.call(form.querySelectorAll('.err'), function (p) { p.textContent = ''; });
    [].forEach.call(form.querySelectorAll('[aria-invalid]'), function (el) { el.removeAttribute('aria-invalid'); });
  }
  function showErrors(v) {
    clearErrors();
    Object.keys(v.errors).forEach(function (id) {
      var p = $('err-' + id);
      if (p) p.textContent = v.errors[id];
      $(id).setAttribute('aria-invalid', 'true');
    });
    if (v.first) $(v.first).focus();
  }

  function row(label, val, cls) {
    return '<tr' + (cls ? ' class="' + cls + '"' : '') + '><th scope="row">' + label + '</th><td>' + val + '</td></tr>';
  }

  function renderBreakdown() {
    var t = Number($('tSel').value), v = state.values, H = v.horizon, p = FC.parts(v, t);
    $('tLabel').textContent = t + 'か月後に解約';
    $('tSel').setAttribute('aria-valuetext', t + 'か月後に解約');
    var h = '';
    h += row('今の月額 × ' + t + 'か月', yen(p.cur));
    h += row('工事費の残り', yen(p.remain));
    h += row('違約金', yen(p.penalty));
    h += row('乗り換え先の初期費用', yen(p.init));
    h += row('乗り換え先の工事費の自己負担', yen(p.newCtor));
    h += row('新しい月額 × ' + (H - t) + 'か月', yen(p.next));
    h += row('還元（−）', '−' + yen(p.cashback));
    h += row('合計（乗り換える場合）', yen(p.total), 'sum');
    h += row('乗り換えない場合（今の月額 × ' + H + 'か月）', yen(state.res.st));
    h += row('差（プラスなら乗り換えが得）', (state.res.st - p.total >= 0 ? '' : '−') + yen(Math.abs(state.res.st - p.total)));
    $('bd').innerHTML = h;
    drawChart();
  }

  // ---- グラフ ----
  var canvasOk = true;
  function drawChart() {
    var cv = $('chart');
    if (!cv || !canvasOk || !state) return;
    try {
      var ctx = cv.getContext && cv.getContext('2d');
      if (!ctx) throw new Error('nocanvas');
      var res = state.res, H = res.H;
      var wrap = cv.parentNode;
      var cssW = Math.max(240, Math.floor(wrap.clientWidth || 640));
      var cssH = Math.round(cssW / 2);
      var dpr = window.devicePixelRatio || 1;
      cv.style.width = '100%';
      cv.style.height = cssH + 'px';
      cv.width = Math.round(cssW * dpr);
      cv.height = Math.round(cssH * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, cssW, cssH);
      var all = res.sw.concat([res.st]);
      var ax = FC.niceAxis(Math.min.apply(null, all), Math.max.apply(null, all));
      var L = cssW < 420 ? 58 : 72, R = 14, T = 14, B = 34;
      var pw = cssW - L - R, ph = cssH - T - B;
      function X(t) { return L + (H === 1 ? 0 : pw * t / (H - 1)); }
      function Y(v) { return T + ph * (1 - (v - ax.lo) / (ax.hi - ax.lo)); }
      ctx.font = '11px sans-serif';
      ctx.fillStyle = '#565959'; ctx.strokeStyle = '#d5d9d9'; ctx.lineWidth = 1;
      ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
      var v;
      for (v = ax.lo; v <= ax.hi + 1e-9; v += ax.u) {
        ctx.beginPath(); ctx.moveTo(L, Y(v)); ctx.lineTo(L + pw, Y(v)); ctx.stroke();
        ctx.fillText(v.toLocaleString('ja-JP'), L - 6, Y(v));
      }
      ctx.textAlign = 'center'; ctx.textBaseline = 'top';
      var step = [1, 2, 5, 10].filter(function (s) { return (H - 1) / s <= 8; })[0] || 10;
      for (var t = 0; t < H; t += step) ctx.fillText(String(t), X(t), T + ph + 6);
      ctx.fillText('解約月 t（今からtか月後）', L + pw / 2, T + ph + 20);
      // 乗り換えない場合（赤の破線）
      ctx.strokeStyle = '#b12704'; ctx.lineWidth = 2; ctx.setLineDash([6, 4]);
      ctx.beginPath(); ctx.moveTo(L, Y(res.st)); ctx.lineTo(L + pw, Y(res.st)); ctx.stroke();
      ctx.setLineDash([]);
      // 乗り換える場合
      ctx.strokeStyle = '#007185'; ctx.lineWidth = 2;
      ctx.beginPath();
      res.sw.forEach(function (x, i) { if (i === 0) ctx.moveTo(X(i), Y(x)); else ctx.lineTo(X(i), Y(x)); });
      ctx.stroke();
      // 選んだ月
      var ts = Number($('tSel').value);
      ctx.strokeStyle = '#888c8c'; ctx.lineWidth = 1; ctx.setLineDash([2, 3]);
      ctx.beginPath(); ctx.moveTo(X(ts), T); ctx.lineTo(X(ts), T + ph); ctx.stroke(); ctx.setLineDash([]);
      ctx.fillStyle = '#007185';
      ctx.beginPath(); ctx.arc(X(ts), Y(res.sw[ts]), 3.5, 0, 6.2832); ctx.fill();
      // 最小の月
      ctx.fillStyle = '#ffd814'; ctx.strokeStyle = '#131921'; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(X(res.minT), Y(res.min), 6, 0, 6.2832); ctx.fill(); ctx.stroke();
    } catch (e) {
      canvasOk = false;
      cv.style.display = 'none';
      var note = $('chartNote');
      if (note) note.textContent = 'グラフを表示できないため、下の表をご覧ください。';
      track('tool_error', { code: 'canvas' });
    }
  }

  function chartLabel(res) {
    return '解約月ごとの総支出の折れ線グラフ。横軸は解約月0〜' + (res.H - 1) + 'か月後、縦軸は' + res.H +
      'か月間の総支出。乗り換えない場合は' + yen(res.st) + 'で一定。乗り換える場合の最小は' + res.minT + 'か月後の' + yen(res.min) + '。';
  }

  function render(v) {
    var res = FC.compute(v);
    state = { values: v, res: res };
    var hl = FC.headline(res);
    var h = '<p class="muted">入力した条件での計算結果です（特典・割引の効果を保証するものではありません）。</p>' +
      '<span class="result">' + hl.main + '</span>' + (hl.sub ? '<p><strong>' + hl.sub + '</strong></p>' : '');
    if (v.newFee === 0) h += '<p class="warn" role="note">新しい月額が0円です。入力を確認してください</p>';
    h += '<div class="chartwrap"><canvas id="chart" width="640" height="320" role="img" aria-label="' + chartLabel(res).replace(/"/g, '') + '"></canvas>' +
      '<p class="muted" id="chartNote"></p>' +
      '<p class="legend"><span class="k1"></span>乗り換える場合　<span class="k2"></span>乗り換えない場合（赤の破線）　●最小の月</p></div>';
    h += '<h3>解約月を選んで内訳を見る</h3>' +
      '<p><label for="tSel">解約月：<span id="tLabel"></span></label>' +
      '<input type="range" id="tSel" min="0" max="' + (res.H - 1) + '" step="1" value="' + res.minT + '"></p>' +
      '<div class="twrap"><table><tbody id="bd"></tbody></table></div>';
    h += '<details id="allrows"><summary>月別の全表を開く</summary><div class="twrap"><table><tr><th>解約月(t)</th><th>総支出</th><th>乗り換えない場合との差</th></tr>';
    res.rows.forEach(function (r) {
      h += '<tr' + (r.t === res.minT ? ' class="min"' : '') + '><td>' + r.t + 'か月後</td><td>' + yen(r.total) + '</td><td>' +
        (r.diff < 0 ? '−' : '') + yen(Math.abs(r.diff)) + '</td></tr>';
    });
    h += '</table></div><p><button type="button" id="csvBtn">CSVで保存</button></p></details>';
    rEl.innerHTML = h;
    var cv = $('chart');
    if (!(cv.getContext && cv.getContext('2d'))) {
      canvasOk = false; cv.style.display = 'none';
      $('chartNote').textContent = 'このブラウザではグラフを表示できないため、下の表をご覧ください。';
    } else canvasOk = true;
    $('tSel').addEventListener('input', renderBreakdown);
    $('csvBtn').addEventListener('click', exportCsv);
    renderBreakdown();
  }

  function exportCsv() {
    if (!state) return;
    var blob = new Blob([FC.csvText(state.res)], { type: 'text/csv;charset=utf-8' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'fiber-cancel-cost.csv';
    document.body.appendChild(a); a.click(); document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
    track('tool_export', { kind: 'csv' });
  }

  function run() {
    var v = FC.validate(readRaw(), specs);
    if (!v.ok) {
      showErrors(v);
      rEl.innerHTML = '';
      state = null;
      track('tool_error', { code: 'input' });
      return;
    }
    clearErrors();
    render(v.values);
    track('tool_run', { ok: 1 });
  }

  function reset() {
    specs.forEach(function (s) { $(s.id).value = s.def; });
    clearErrors();
    rEl.innerHTML = '';
    state = null;
  }

  $('run').addEventListener('click', run);
  $('reset').addEventListener('click', reset);
  form.addEventListener('submit', function (e) { e.preventDefault(); });

  var rt = null;
  function onResize() { if (rt) clearTimeout(rt); rt = setTimeout(drawChart, 60); }
  if (typeof ResizeObserver === 'function') new ResizeObserver(onResize).observe(rEl);
  else window.addEventListener('resize', onResize);

  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a[rel~="sponsored"]') : null;
    if (!a) return;
    var all = document.querySelectorAll('a[rel~="sponsored"]');
    track('affiliate_click', { slot: Array.prototype.indexOf.call(all, a) + 1 });
  });
})();
