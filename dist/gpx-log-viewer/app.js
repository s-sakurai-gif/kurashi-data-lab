/* No.49 画面側。GPXファイルは端末内だけで読み、送信しない。地図は表示しない。 */
(function () {
  'use strict';
  var $ = function (id) { return document.getElementById(id); };
  var core = window.KDLGpx;
  var parsed = null, result = null, cursor = 0;
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function track(event, params) {
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push(Object.assign({ event: event, tool_slug: 'gpx-log-viewer' }, params || {}));
  }
  function fmt(n, d) {
    return n === null || n === undefined ? 'データなし'
      : n.toLocaleString('ja-JP', { minimumFractionDigits: d, maximumFractionDigits: d });
  }
  function options() {
    return { activity: $('gx-activity').value,
      threshold: Number($('gx-smooth').value), segLen: Number($('gx-seglen').value),
      restSpeed: Number($('gx-rest').value) || 0.5, gapSec: Number($('gx-gap').value) || 600 };
  }
  function analyze() {
    if (!parsed) return;
    result = core.analyze(parsed, options());
    var r = result, st = parsed.stats;
    var notes = [];
    if (st.tracks > 1) notes.push('トラック' + st.tracks + '本を結合しました（つなぎ目の距離は足していません）');
    if (st.dropped) notes.push(st.dropped + '点を除きました（緯度・経度が範囲外）');
    if (st.backInTime) notes.push(st.backInTime + '点を除きました（時刻が戻っています）');
    if (st.badTimes) notes.push(st.badTimes + '点の時刻を読み取れませんでした');
    if (st.eleOutliers) notes.push(st.eleOutliers + '点の標高が範囲外のため補間で置き換えました');
    if (r.outliers) notes.push(r.outliers + '区間を外れ値として除きました（速さの上限超え）');
    if (r.gaps) notes.push(r.gaps + '区間を記録の途切れとして除きました');
    var cards = [
      ['距離', fmt(r.distanceM / 1000, 3) + ' km'],
      ['累積の登り', r.gain === null ? 'データなし' : fmt(r.gain, 0) + ' m'],
      ['累積の下り', r.loss === null ? 'データなし' : fmt(r.loss, 0) + ' m'],
      ['最高点 / 最低点', r.maxEle === null ? 'データなし' : fmt(r.maxEle, 0) + ' m / ' + fmt(r.minEle, 0) + ' m'],
      ['経過時間', core.fmtDuration(r.elapsedSec)],
      ['移動時間', core.fmtDuration(r.movingSec)],
      ['休憩時間', core.fmtDuration(r.restSec)],
      ['平均ペース', core.fmtPace(r.paceSecPerKm)],
      ['平均速度', r.speedKmh === null ? 'データなし' : fmt(r.speedKmh, 1) + ' km/h'],
      ['開始日時', r.startTime ? new Date(r.startTime).toLocaleString('ja-JP') : 'データなし']
    ];
    var html = '<div class="gx-cards">' + cards.map(function (c) {
      return '<div class="gx-card"><span>' + c[0] + '</span><strong>' + esc(c[1]) + '</strong></div>';
    }).join('') + '</div>';
    if (r.rawGain !== null)
      html += '<p>標高ノイズの影響: 平滑化なしの合計は 登り' + fmt(r.rawGain, 0) +
        'm・下り' + fmt(r.rawLoss, 0) + 'm</p>';
    if (notes.length) html += '<ul>' + notes.map(function (n) { return '<li>' + esc(n) + '</li>'; }).join('') + '</ul>';
    html += '<div id="gx-cursor" aria-live="polite"></div>' +
      '<canvas id="gx-chart" width="880" height="300" tabindex="0" ' +
      'aria-label="標高グラフ。左右の矢印キーで位置を動かせます"></canvas>' +
      '<p class="gx-note">線の色は勾配の区分です（急な登り・登り・平ら・下り・急な下り）。グラフをタップするか、左右の矢印キーで位置を選べます。</p>';
    if (r.sections.length) {
      html += '<h3>区間表</h3><div class="twrap"><table><thead><tr><th>区間</th><th>距離</th>' +
        '<th>標高差</th><th>勾配</th><th>区分</th><th>所要時間</th><th>ペース</th></tr></thead><tbody>' +
        r.sections.map(function (s) {
          return '<tr><td>' + fmt(s.from / 1000, 2) + '〜' + fmt(s.to / 1000, 2) + 'km</td><td>' +
            fmt(s.length, 0) + 'm</td><td>' + (s.eleDiff === null ? 'データなし' : fmt(s.eleDiff, 1) + 'm') +
            '</td><td>' + (s.grade === null ? 'データなし' : fmt(s.grade, 1) + '%') + '</td><td>' +
            (s.gradeClass || 'データなし') + '</td><td>' + core.fmtDuration(s.sec) + '</td><td>' +
            core.fmtPace(s.paceSecPerKm) + '</td></tr>';
        }).join('') + '</tbody></table></div>';
    }
    html += '<h3>コースタイムの計画との比較</h3><div id="gx-plan"></div>' +
      '<p class="gx-note">この式は自前の目安です。実際のコースタイム（公式の値）とは別物です。</p>';
    $('r').innerHTML = html;
    cursor = 0;
    drawChart(); updateCursor(); updatePlan();
    var canvas = $('gx-chart');
    canvas.addEventListener('pointerdown', function (ev) {
      var rect = canvas.getBoundingClientRect();
      var ratio = (ev.clientX - rect.left) / rect.width;
      cursor = Math.max(0, Math.min(result.points.length - 1,
        Math.round(ratio * (result.points.length - 1))));
      drawChart(); updateCursor();
    });
    canvas.addEventListener('keydown', function (ev) {
      if (ev.key === 'ArrowLeft' || ev.key === 'ArrowRight') {
        ev.preventDefault();
        cursor = Math.max(0, Math.min(result.points.length - 1,
          cursor + (ev.key === 'ArrowRight' ? 1 : -1) * Math.max(1, Math.floor(result.points.length / 100))));
        drawChart(); updateCursor();
      }
    });
  }
  function updateCursor() {
    var el = $('gx-cursor');
    if (!el || !result) return;
    var p = result.points[cursor];
    el.textContent = '位置: 距離 ' + fmt(p.dist / 1000, 3) + 'km ／ 標高 ' +
      (p.eleSmooth === undefined ? 'データなし' : fmt(p.eleSmooth, 0) + 'm');
  }
  var GRADE_COLORS = { '急な登り': '#b12704', '登り': '#e07b24', '平ら': '#1d7a3a',
                       '下り': '#1d4e89', '急な下り': '#5b2d8e' };
  function drawChart() {
    var canvas = $('gx-chart');
    if (!canvas || !result) return;
    var ctx = canvas.getContext('2d'), w = canvas.width, h = canvas.height;
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, w, h);
    var pts = result.points;
    if (!result.hasEle) {
      ctx.fillStyle = '#52606d'; ctx.font = '16px sans-serif';
      ctx.fillText('標高データがないため、グラフは表示しません', 20, 40);
      return;
    }
    var eles = pts.map(function (p) { return p.eleSmooth; });
    var min = Math.min.apply(null, eles), max = Math.max.apply(null, eles);
    if (max === min) { max += 1; min -= 1; }
    var maxDist = Math.max(result.distanceM, 1);
    function X(d) { return 50 + d / maxDist * (w - 70); }
    function Y(e) { return h - 40 - (e - min) / (max - min) * (h - 80); }
    ctx.strokeStyle = '#d9d6cc'; ctx.strokeRect(50, 40, w - 70, h - 80);
    ctx.fillStyle = '#52606d'; ctx.font = '12px sans-serif';
    ctx.fillText(fmt(max, 0) + 'm', 4, Y(max) + 4);
    ctx.fillText(fmt(min, 0) + 'm', 4, Y(min) + 4);
    ctx.fillText(fmt(maxDist / 1000, 1) + 'km', w - 60, h - 16);
    var step = Math.max(1, Math.floor(pts.length / 2000));
    for (var i = step; i < pts.length; i += step) {
      var a = pts[i - step], b = pts[i];
      var grade = b.dist > a.dist ? (b.eleSmooth - a.eleSmooth) / (b.dist - a.dist) * 100 : 0;
      ctx.strokeStyle = GRADE_COLORS[core.gradeClass(grade)];
      ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(X(a.dist), Y(a.eleSmooth));
      ctx.lineTo(X(b.dist), Y(b.eleSmooth)); ctx.stroke();
    }
    var p = pts[cursor];
    ctx.strokeStyle = '#111'; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(X(p.dist), 40); ctx.lineTo(X(p.dist), h - 40); ctx.stroke();
  }
  function updatePlan() {
    var el = $('gx-plan');
    if (!el || !result) return;
    var restPct = Number($('gx-restpct').value) || 0;
    var planTotal = Number($('gx-plantotal').value) || null;
    var target = Number($('gx-targetpace').value) || null;
    var c = core.planCompare(result, restPct, planTotal, target);
    if (!c) { el.innerHTML = '<p>標高データがないため、計画との比較は出せません。</p>'; return; }
    function diff(min, pct) {
      if (min === undefined) return 'データなし';
      return (min >= 0 ? '+' : '') + fmt(min, 0) + '分' +
        (pct === null || pct === undefined ? '' : '（' + (pct >= 0 ? '+' : '') + fmt(pct, 1) + '%）');
    }
    el.innerHTML = '<ul>' +
      '<li>計画（歩行のみ）: ' + core.fmtDuration(c.walkMin * 60) + '</li>' +
      '<li>計画（休憩' + restPct + '%込み）: ' + core.fmtDuration(c.withRestMin * 60) + '</li>' +
      '<li>実績の移動時間との差: ' + diff(c.movingDiffMin, c.movingDiffPct) + '</li>' +
      '<li>実績の経過時間との差: ' + diff(c.elapsedDiffMin, c.elapsedDiffPct) + '</li>' +
      (c.planDiffMin !== undefined ? '<li>自分の計画との差: ' + diff(c.planDiffMin, null) + '</li>' : '') +
      (c.paceDiffSec !== undefined ? '<li>目標ペースとの差: ' +
        (c.paceDiffSec >= 0 ? '+' : '') + c.paceDiffSec + '秒/km</li>' : '') + '</ul>';
  }
  function loadFile(file) {
    $('gx-error').textContent = '';
    if (!file) return;
    if (file.size > 20 * 1024 * 1024) {
      $('gx-error').textContent = 'ファイルが大きすぎます（20MBまで）';
      return;
    }
    file.arrayBuffer().then(function (buf) {
      var head = new TextDecoder('ascii').decode(buf.slice(0, 200));
      var m = /encoding="([^"]+)"/i.exec(head);
      var text;
      try { text = new TextDecoder(m ? m[1] : 'utf-8').decode(buf); }
      catch (e) { text = new TextDecoder('utf-8').decode(buf); }
      text = text.replace(/^\uFEFF/, '');
      parsed = core.parseGpx(text);
      if (parsed.error) {
        $('gx-error').textContent = parsed.error;
        $('r').innerHTML = '';
        parsed = null;
        return;
      }
      analyze();
      track('tool_run', { mode: 'analyze', activity: $('gx-activity').value });
    }).catch(function () {
      $('gx-error').textContent = 'ファイルを読み込めませんでした。ファイルが大きすぎるかもしれません。';
    });
  }
  $('gx-file').addEventListener('change', function () { loadFile(this.files[0]); });
  var drop = $('gx-drop');
  ['dragover', 'dragleave', 'drop'].forEach(function (type) {
    drop.addEventListener(type, function (ev) {
      ev.preventDefault();
      drop.classList.toggle('gx-over', type === 'dragover');
      if (type === 'drop' && ev.dataTransfer.files.length) loadFile(ev.dataTransfer.files[0]);
    });
  });
  ['gx-activity', 'gx-smooth', 'gx-seglen', 'gx-rest', 'gx-gap'].forEach(function (id) {
    $(id).addEventListener('change', analyze);
  });
  ['gx-restpct', 'gx-plantotal', 'gx-targetpace'].forEach(function (id) {
    $(id).addEventListener('input', updatePlan);
  });
  $('gx-png').addEventListener('click', function () {
    var canvas = $('gx-chart');
    if (!canvas) { $('gx-error').textContent = '先にGPXファイルを読み込んでください'; return; }
    canvas.toBlob(function (blob) {
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url; a.download = 'gpx-elevation.png'; a.click();
      setTimeout(function () { URL.revokeObjectURL(url); }, 10000);
      track('tool_output', { format: 'png' });
    });
  });
  $('gx-csv').addEventListener('click', function () {
    if (!result) { $('gx-error').textContent = '先にGPXファイルを読み込んでください'; return; }
    var lines = ['区間開始(km),区間終了(km),距離(m),標高差(m),勾配(%),区分,所要時間(秒),ペース(秒/km)'];
    result.sections.forEach(function (s) {
      lines.push([s.from / 1000, s.to / 1000, Math.round(s.length),
        s.eleDiff === null ? '' : s.eleDiff.toFixed(1),
        s.grade === null ? '' : s.grade.toFixed(1), s.gradeClass || '',
        s.sec === null ? '' : Math.round(s.sec),
        s.paceSecPerKm === null ? '' : s.paceSecPerKm].join(','));
    });
    var blob = new Blob(['\uFEFF' + lines.join('\r\n') + '\r\n'], { type: 'text/csv;charset=utf-8' });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url; a.download = 'gpx-sections.csv'; a.click();
    setTimeout(function () { URL.revokeObjectURL(url); }, 10000);
    track('tool_output', { format: 'csv' });
  });
})();
