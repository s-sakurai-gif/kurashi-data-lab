/* No.47 画面側（縮小実装）: 地図タイル・現在地は使わず、手入力の座標と模式図だけで測る。
   座標・面積は端末の外へ送らない。 */
(function () {
  'use strict';
  var $ = function (id) { return document.getElementById(id); };
  var geo = window.KDLGeo;
  var points = [], view = null, dragIdx = -1;
  function track(event, params) {
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push(Object.assign({ event: event, tool_slug: 'map-area-measure' }, params || {}));
  }
  function mode() { return document.querySelector('input[name="ma-mode"]:checked').value; }
  function fmt(n, d) { return n.toLocaleString('ja-JP', { minimumFractionDigits: d, maximumFractionDigits: d }); }
  function syncTextarea() {
    $('ma-coords').value = points.map(function (p) {
      return p[0].toFixed(6) + ',' + p[1].toFixed(6);
    }).join('\n');
  }
  function computeView() {
    var pts = points.length ? points : [[35, 139], [35.001, 139.001]];
    var lats = pts.map(function (p) { return p[0]; }), lons = pts.map(function (p) { return p[1]; });
    var latMin = Math.min.apply(null, lats), latMax = Math.max.apply(null, lats);
    var lonMin = Math.min.apply(null, lons), lonMax = Math.max.apply(null, lons);
    var latPad = Math.max((latMax - latMin) * 0.25, 0.0004);
    var lonPad = Math.max((lonMax - lonMin) * 0.25, 0.0004);
    view = { latMin: latMin - latPad, latMax: latMax + latPad,
             lonMin: lonMin - lonPad, lonMax: lonMax + lonPad };
  }
  function toXY(p, w, h) {
    return [(p[1] - view.lonMin) / (view.lonMax - view.lonMin) * w,
            h - (p[0] - view.latMin) / (view.latMax - view.latMin) * h];
  }
  function toLatLon(x, y, w, h) {
    return [view.latMin + (h - y) / h * (view.latMax - view.latMin),
            view.lonMin + x / w * (view.lonMax - view.lonMin)];
  }
  function draw() {
    var canvas = $('ma-canvas'), ctx = canvas.getContext('2d');
    var w = canvas.width, h = canvas.height;
    ctx.clearRect(0, 0, w, h);
    ctx.strokeStyle = '#d9d6cc'; ctx.lineWidth = 1;
    for (var gx = 0; gx <= w; gx += 40) { ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, h); ctx.stroke(); }
    for (var gy = 0; gy <= h; gy += 40) { ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(w, gy); ctx.stroke(); }
    ctx.fillStyle = '#52606d'; ctx.font = '13px sans-serif';
    ctx.fillText('模式図（地図ではありません）  上が北', 10, 20);
    if (points.length) {
      ctx.beginPath();
      points.forEach(function (p, i) {
        var xy = toXY(p, w, h);
        if (i === 0) ctx.moveTo(xy[0], xy[1]); else ctx.lineTo(xy[0], xy[1]);
      });
      if (mode() === 'area' && points.length >= 3) {
        ctx.closePath();
        ctx.fillStyle = 'rgba(29,78,137,0.18)'; ctx.fill();
      }
      ctx.strokeStyle = '#1d4e89'; ctx.lineWidth = 2; ctx.stroke();
      points.forEach(function (p, i) {
        var xy = toXY(p, w, h);
        ctx.beginPath(); ctx.arc(xy[0], xy[1], 7, 0, Math.PI * 2);
        ctx.fillStyle = i === 0 ? '#b12704' : '#1d4e89'; ctx.fill();
        ctx.fillStyle = '#fff'; ctx.font = '10px sans-serif';
        ctx.fillText(String(i + 1), xy[0] - 3, xy[1] + 3);
      });
    }
  }
  function render() {
    computeView(); draw();
    var m = mode();
    var html = '';
    if (m === 'area') {
      if (points.length < 3) html = '<p>3点以上打つと面積が出ます（現在' + points.length + '点）。</p>';
      else {
        var r = geo.measure(points, 'area');
        r.warnings.forEach(function (w) { html += '<p class="ma-warn">' + w + '</p>'; });
        if (r.areaM2 !== null) {
          var c = r.converted;
          html += '<div class="twrap"><table><thead><tr><th>単位</th><th>面積</th></tr></thead><tbody>' +
            '<tr><td>㎡</td><td>' + fmt(c.m2, 1) + '</td></tr>' +
            '<tr><td>a（アール）</td><td>' + fmt(c.a, 2) + '</td></tr>' +
            '<tr><td>ha（ヘクタール）</td><td>' + fmt(c.ha, 4) + '</td></tr>' +
            '<tr><td>坪</td><td>' + fmt(c.tsubo, 2) + '</td></tr>' +
            '<tr><td>畝（せ）</td><td>' + fmt(c.se, 2) + '</td></tr>' +
            '<tr><td>反</td><td>' + fmt(c.tan, 3) + '</td></tr></tbody></table></div>' +
            '<p>周囲の長さ ' + fmt(r.perimeterM, 1) + 'm ／ 頂点 ' + points.length + '点</p>';
        }
      }
    } else {
      if (points.length < 2) html = '<p>2点以上打つと距離が出ます（現在' + points.length + '点）。</p>';
      else {
        var d = geo.measure(points, 'distance');
        html = '<p>総距離 ' + fmt(d.distanceM, 1) + 'm（' + fmt(d.distanceM / 1000, 3) + 'km）／ 区間 ' +
          d.segments + ' ／ 徒歩の目安 約' + d.walkMin + '分（1分80mの目安。なぞった線の長さで、実際の道のりではありません）</p>';
      }
    }
    html += '<p class="ma-note">参考値です。登記簿の面積や測量の成果とは一致しません。売買・申請・境界の判断には使えません。</p>';
    $('r').innerHTML = html;
  }
  function applyCoords() {
    var parsed = geo.parseCoords($('ma-coords').value, 500);
    $('ma-error').textContent = parsed.errors.join(' / ');
    if (parsed.errors.length && !parsed.points.length) return;
    points = parsed.points;
    render();
    track('tool_run', { mode: 'coords' });
  }
  $('ma-apply').addEventListener('click', applyCoords);
  document.querySelectorAll('input[name="ma-mode"]').forEach(function (el) {
    el.addEventListener('change', render);
  });
  $('ma-undo').addEventListener('click', function () {
    points.pop(); syncTextarea(); render();
  });
  $('ma-clear').addEventListener('click', function () {
    points = []; syncTextarea(); $('ma-error').textContent = ''; render();
  });
  var canvas = $('ma-canvas');
  function canvasPos(ev) {
    var rect = canvas.getBoundingClientRect();
    return [(ev.clientX - rect.left) / rect.width * canvas.width,
            (ev.clientY - rect.top) / rect.height * canvas.height];
  }
  canvas.addEventListener('pointerdown', function (ev) {
    var pos = canvasPos(ev);
    dragIdx = -1;
    points.forEach(function (p, i) {
      var xy = toXY(p, canvas.width, canvas.height);
      if (Math.hypot(xy[0] - pos[0], xy[1] - pos[1]) < 18) dragIdx = i;
    });
    if (dragIdx < 0) {
      if (points.length >= 500) { $('ma-error').textContent = '500点までです'; return; }
      points.push(toLatLon(pos[0], pos[1], canvas.width, canvas.height));
      dragIdx = points.length - 1;
      syncTextarea();
    }
    canvas.setPointerCapture(ev.pointerId);
    render();
  });
  canvas.addEventListener('pointermove', function (ev) {
    if (dragIdx < 0) return;
    var pos = canvasPos(ev);
    points[dragIdx] = toLatLon(pos[0], pos[1], canvas.width, canvas.height);
    syncTextarea(); render();
  });
  canvas.addEventListener('pointerup', function () { dragIdx = -1; });
  $('ma-png').addEventListener('click', function () {
    var src = $('ma-canvas');
    var out = document.createElement('canvas');
    out.width = src.width; out.height = src.height + 70;
    var ctx = out.getContext('2d');
    ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, out.width, out.height);
    ctx.drawImage(src, 0, 70);
    ctx.fillStyle = '#1f2933'; ctx.font = '16px sans-serif';
    var text = $('r').textContent.replace(/\s+/g, ' ').slice(0, 90);
    ctx.fillText(text, 10, 28, out.width - 20);
    ctx.fillText('くらしデータラボ 面積・距離の参考値（模式図・座標は含みません）', 10, 54, out.width - 20);
    out.toBlob(function (blob) {
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url; a.download = 'area-measure.png'; a.click();
      setTimeout(function () { URL.revokeObjectURL(url); }, 10000);
      track('tool_output', { format: 'png' });
    });
  });
  $('ma-geojson').addEventListener('click', function () {
    var text = JSON.stringify(geo.toGeoJSON(points, mode()));
    $('ma-geojson-text').value = text;
    $('ma-geojson-wrap').hidden = false;
    if (navigator.clipboard) navigator.clipboard.writeText(text).catch(function () {});
    track('tool_output', { format: 'geojson' });
  });
  applyCoords();
})();
