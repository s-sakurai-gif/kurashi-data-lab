/* p17 画面処理。入力はこの端末内の変数だけで扱い、外へ送らない。 */
(function () {
  'use strict';
  var TOOL = 'car-ownership-vs-carshare';
  var C = window.CarShareCalc;
  function $(id) { return document.getElementById(id); }
  function track(name, params) {
    try {
      window.dataLayer = window.dataLayer || [];
      var d = { event: name, tool: TOOL };
      for (var k in params) d[k] = params[k];
      window.dataLayer.push(d);
    } catch (e) {}
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  var form = $('co-form'), rEl = $('r'), errEl = $('err');
  var jibaisekiTouched = false;
  $('jibaiseki').addEventListener('input', function () { jibaisekiTouched = true; });

  function kind() { return form.querySelector('input[name=kind]:checked').value; }
  function syncKind() {
    var kei = kind() === 'kei';
    $('cc').disabled = kei; $('wt').disabled = kei;
    $('oldRegWrap').hidden = kei; $('keiOldWrap').hidden = !kei;
    if (!jibaisekiTouched) $('jibaiseki').value = kei ? C.DATA.jibaiseki24.kei : C.DATA.jibaiseki24.normal;
  }
  function syncLoan() {
    var cash = C.normalize($('loanY').value) === '0';
    $('rate').disabled = cash; $('down').disabled = cash;
  }
  form.querySelectorAll('input[name=kind]').forEach(function (el) {
    el.addEventListener('change', syncKind);
  });
  $('loanY').addEventListener('input', syncLoan);

  // [id, min, max, opts]
  var FIELDS = [
    ['price', 0, 50000000, { int: 1 }], ['fees', 0, 5000000, { int: 1 }],
    ['down', 0, 50000000, { int: 1 }], ['rate', 0, 20, {}],
    ['loanY', 0, 10, { int: 1 }], ['holdY', 1, 20, { int: 1 }],
    ['resale', 0, 50000000, { int: 1 }], ['cc', 1, 12000, { int: 1 }],
    ['wt', 1, 5000, { int: 1 }],
    ['taxOverride', 0, 1000000, { int: 1, optional: 1 }],
    ['wtOverride', 0, 1000000, { int: 1, optional: 1 }],
    ['ins', 0, 5000000, { int: 1 }], ['park', 0, 500000, { int: 1 }],
    ['inspCost', 0, 5000000, { int: 1 }], ['jibaiseki', 0, 500000, { int: 1 }],
    ['maint', 0, 5000000, { int: 1 }], ['eff', 1, 50, {}], ['gas', 50, 500, {}],
    ['k', 0, 60, {}], ['d', 1, 1000, {}], ['h', 0.25, 24, {}],
    ['csFee', 0, 500000, { int: 1 }], ['cs15', 0, 100000, { int: 1 }],
    ['csKm', 0, 10000, {}],
    ['subFee', 0, 5000000, { int: 1, optional: 1 }],
    ['rentFee', 0, 5000000, { int: 1, optional: 1 }]
  ];
  var MSG = { empty: '入力してください', num: '数字で入力してください',
              int: '整数で入力してください', range: '範囲外の値です' };

  function read() {
    var v = { kind: kind(), oldReg: $('oldReg').checked, keiOld: $('keiOld').checked };
    var errors = {};
    FIELDS.forEach(function (f) {
      var el = $(f[0]);
      if (el.disabled) { v[f[0]] = f[0] === 'down' || f[0] === 'rate' ? 0 : (f[0] === 'cc' ? 660 : 0); return; }
      var p = C.parseField(el.value, f[1], f[2], f[3]);
      if (!p.ok) errors[f[0]] = MSG[p.code] + '（' + f[1] + '〜' + f[2] + '）';
      else v[f[0]] = p.value;
    });
    if (!errors.down && v.loanY > 0 && v.down > v.price) errors.down = '頭金は車両価格以下にしてください';
    if (!errors.resale && v.resale > v.price) v._warnResale = true;
    return { v: v, errors: errors };
  }

  function table(headers, rows) {
    var h = '<div class="twrap"><table><thead><tr>' +
      headers.map(function (x) { return '<th>' + esc(x) + '</th>'; }).join('') +
      '</tr></thead><tbody>';
    rows.forEach(function (row) {
      h += '<tr>' + row.map(function (x, i) {
        return (i === 0 ? '<th scope="row">' : '<td>') + esc(x) + (i === 0 ? '</th>' : '</td>');
      }).join('') + '</tr>';
    });
    return h + '</tbody></table></div>';
  }

  function drawGraph(res, v) {
    var cv = $('co-graph');
    if (!cv || !cv.getContext) return;
    var dpr = window.devicePixelRatio || 1;
    var W = cv.clientWidth || 640, H = 300;
    cv.width = W * dpr; cv.height = H * dpr; cv.style.height = H + 'px';
    var ctx = cv.getContext('2d'); ctx.scale(dpr, dpr);
    var padL = 74, padR = 12, padT = 14, padB = 34;
    var maxY = Math.max(res.own(60), res.cs(60), res.own(0), res.cs(0)) * 1.05 || 1;
    function X(k) { return padL + (W - padL - padR) * k / 60; }
    function Y(y) { return padT + (H - padT - padB) * (1 - y / maxY); }
    ctx.font = '12px sans-serif'; ctx.fillStyle = '#565959'; ctx.strokeStyle = '#d5d9d9';
    for (var i = 0; i <= 4; i++) {
      var yv = maxY * i / 4, yy = Y(yv);
      ctx.beginPath(); ctx.moveTo(padL, yy); ctx.lineTo(W - padR, yy); ctx.stroke();
      ctx.textAlign = 'right'; ctx.fillText(Math.round(yv).toLocaleString('ja-JP'), padL - 6, yy + 4);
    }
    ctx.textAlign = 'center';
    [0, 15, 30, 45, 60].forEach(function (k) { ctx.fillText(k + '回', X(k), H - 12); });
    function line(fn, color) {
      ctx.strokeStyle = color; ctx.lineWidth = 2.5; ctx.beginPath();
      ctx.moveTo(X(0), Y(fn(0))); ctx.lineTo(X(60), Y(fn(60))); ctx.stroke(); ctx.lineWidth = 1;
    }
    line(res.own, '#b12704'); line(res.cs, '#007185');
    var be = res.breakeven;
    if (be.kStar != null && be.kStar >= 0 && be.kStar <= 60) {
      ctx.strokeStyle = '#565959'; ctx.setLineDash([5, 4]);
      ctx.beginPath(); ctx.moveTo(X(be.kStar), padT); ctx.lineTo(X(be.kStar), H - padB); ctx.stroke();
      ctx.setLineDash([]);
    }
    ctx.textAlign = 'left'; ctx.fillStyle = '#b12704';
    ctx.fillText('保有', padL + 8, Y(res.own(60)) - 6 > padT ? Y(res.own(60)) - 6 : padT + 12);
    ctx.fillStyle = '#007185';
    ctx.fillText('カーシェア', padL + 8, Y(res.cs(0)) - 6 > padT ? Y(res.cs(0)) - 6 : padT + 12);
  }

  function render(v, res) {
    var rows = [
      ['保有', C.yen(res.ownAtK), C.yen(res.ownAtK * 12), C.yen(res.ownAtK * res.months)],
      ['カーシェア', C.yen(res.csAtK), C.yen(res.csAtK * 12), C.yen(res.csAtK * res.months)]
    ];
    if (res.subAtK != null) rows.push(['サブスク', C.yen(res.subAtK), C.yen(res.subAtK * 12), C.yen(res.subAtK * res.months)]);
    if (res.rentAtK != null) rows.push(['レンタカー', C.yen(res.rentAtK), C.yen(res.rentAtK * 12), C.yen(res.rentAtK * res.months)]);
    var p = res.parts;
    var diffTxt = res.diffAtK > 0.5 ? '月' + v.k + '回では、保有の方が月' + C.yen(res.diffAtK) + '高くなります。'
      : res.diffAtK < -0.5 ? '月' + v.k + '回では、カーシェアの方が月' + C.yen(-res.diffAtK) + '高くなります。'
      : '月' + v.k + '回では、ほぼ同額です。';
    var extra = '';
    if (res.subDiff != null) extra += '<p>サブスクとの差は乗る回数によらず月' + C.yen(Math.abs(res.subDiff)) +
      'で、' + (res.subDiff > 0 ? 'サブスクの方が低くなります。' : res.subDiff < 0 ? '保有の方が低くなります。' : '同額です。') + '</p>';
    if (res.rentBreakeven != null) extra += '<p>レンタカーとの分岐は月約' + res.rentBreakeven.toFixed(1) +
      '回です（これより多く乗るなら保有の方が低くなります）。</p>';
    var graphRows = [0, 10, 20, 30, 40, 50, 60].map(function (k) {
      return ['月' + k + '回', C.yen(res.own(k)), C.yen(res.cs(k))];
    });
    rEl.innerHTML =
      '<p class="result">' + esc(C.headline(res, v.k)) + '</p>' +
      '<p>' + esc(diffTxt) + '保有の固定費は月' + C.yen(res.fixed) + '、1回あたりの燃料代は' + C.yen(res.fuelOnce) +
      '、カーシェアの1回あたりは' + C.yen(res.csOnce) + 'です。</p>' +
      (v._warnResale ? '<p class="co-warn">売却額が車両価格を超えています。入力を確かめてください（計算は続けています）。</p>' : '') +
      '<h3>比べた結果（月' + v.k + '回・1回' + v.d + 'km・' + v.h + '時間の場合）</h3>' +
      table(['', '月額', '年額', v.holdY + '年間の総額'], rows) +
      '<h3>保有の月額の内訳</h3>' +
      table(['費目', '月換算'], [
        ['購入・減価（諸費用・ローン利息を含み、売却額を引いた額を月割り）', C.yen(p.depreciation)],
        ['自動車税（年額' + C.yen(res.taxYear) + '）', C.yen(p.tax)],
        ['自動車重量税（年換算' + C.yen(res.weightTaxYear) + '）', C.yen(p.weightTax)],
        ['任意保険', C.yen(p.insurance)], ['駐車場', C.yen(p.parking)],
        ['車検の整備・手数料と自賠責（2年分を月割り）', C.yen(p.inspection)],
        ['点検・消耗品', C.yen(p.maintenance)],
        ['固定費の合計', C.yen(res.fixed)],
        ['走行（燃料代、月' + v.k + '回分）', C.yen(v.k * res.fuelOnce)]
      ]) +
      '<p class="co-note">丸めのため、内訳の合計が表示の合計と1円ずれることがあります。高速代・駐車料金は含みません。' +
      'カーシェアは、パック料金・夜間料金・最大料金・免責補償・延長料金を含まず、入力された15分料金と距離料金だけで計算しています。</p>' +
      extra +
      '<h3>乗る回数と月額のグラフ</h3>' +
      '<canvas id="co-graph" role="img" aria-label="月の乗車回数に対する保有とカーシェアの月額の折れ線グラフ。同内容は下の表にあります。"></canvas>' +
      table(['月の乗車回数', '保有の月額', 'カーシェアの月額'], graphRows);
    drawGraph(res, v);
  }

  function run() {
    errEl.textContent = '';
    form.querySelectorAll('[aria-invalid]').forEach(function (el) { el.removeAttribute('aria-invalid'); el.classList.remove('co-invalid'); });
    var got = read();
    var ids = Object.keys(got.errors);
    if (ids.length) {
      ids.forEach(function (id) { $(id).setAttribute('aria-invalid', 'true'); $(id).classList.add('co-invalid'); });
      errEl.textContent = '入力を確かめてください: ' + ids.map(function (id) {
        return document.querySelector('label[for="' + id + '"]').textContent + '（' + got.errors[id] + '）';
      }).join('、');
      rEl.innerHTML = '';
      track('tool_error', { code: 'input' });
      return;
    }
    var res = C.compute(got.v);
    render(got.v, res);
    var kb = got.v.k <= 3 ? '0-3' : got.v.k <= 10 ? '4-10' : got.v.k <= 30 ? '11-30' : '31+';
    track('tool_run', { ok: 1, variant: got.v.kind, k_bucket: kb,
      result: res.diffAtK > 0.5 ? 'cs_cheaper' : res.diffAtK < -0.5 ? 'own_cheaper' : 'none' });
  }
  $('run').addEventListener('click', run);
  form.addEventListener('input', function () { /* 自動再計算はしない（ボタン必須） */ });
  syncKind(); syncLoan(); run();
})();
