/* No.22 画面処理。位置情報は使わない（都道府県選択か緯度経度の手入力のみ）。
   入力はこの端末内だけで扱い、外へ送らない。 */
(function () {
  'use strict';
  var TOOL = 'sun-shadow-plan';
  var S = window.SunShadow;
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
  var placeEl = $('ss-place'), errEl = $('err'), rEl = $('r');
  S.PREFECTURES.forEach(function (p, i) {
    var o = document.createElement('option');
    o.value = i; o.textContent = p[0] + '（庁所在地の概略座標）';
    if (p[0] === '東京都') o.selected = true;
    placeEl.appendChild(o);
  });
  var manual = document.createElement('option');
  manual.value = 'manual'; manual.textContent = '緯度経度を入力';
  placeEl.appendChild(manual);
  placeEl.addEventListener('change', function () {
    $('ss-latlon').hidden = placeEl.value !== 'manual';
  });

  var DATES = { shunbun: [3, 20], geshi: [6, 21], shuubun: [9, 23], toji: [12, 22] };
  function num(id) { return parseFloat($(id).value); }
  function readInput(errors) {
    var lat, lon, placeName;
    if (placeEl.value === 'manual') {
      lat = num('ss-lat'); lon = num('ss-lon'); placeName = '入力した緯度経度';
      if (!(lat >= 24 && lat <= 46)) errors.push('緯度は24〜46で入れてください');
      if (!(lon >= 122 && lon <= 154)) errors.push('経度は122〜154で入れてください');
    } else {
      var p = S.PREFECTURES[+placeEl.value];
      placeName = p[0]; lat = p[1]; lon = p[2];
    }
    var inp = { lat: lat, lon: lon, placeName: placeName,
      height: num('ss-height'), width: num('ss-width'), depth: num('ss-depth'),
      rot: num('ss-rot'), px: num('ss-px'), py: num('ss-py'), minAlt: num('ss-minalt'),
      minutes: +$('ss-time').value };
    if (!(inp.height >= 0.5 && inp.height <= 200)) errors.push('建物の高さは0.5〜200mで入れてください');
    if (!(inp.width >= 1 && inp.width <= 200)) errors.push('建物の幅は1〜200mで入れてください');
    if (!(inp.depth >= 1 && inp.depth <= 200)) errors.push('建物の奥行は1〜200mで入れてください');
    if (!(inp.rot >= 0 && inp.rot <= 359)) errors.push('建物の向きは0〜359度で入れてください');
    if (!(inp.px >= -300 && inp.px <= 300)) errors.push('調べる地点の東西位置は−300〜300mで入れてください');
    if (!(inp.py >= -300 && inp.py <= 300)) errors.push('調べる地点の南北位置は−300〜300mで入れてください');
    if (!(inp.minAlt >= 0 && inp.minAlt <= 20)) errors.push('最低高度は0〜20度で入れてください');
    var dateSel = $('ss-date').value;
    if (dateSel === 'custom') {
      var v = $('ss-custom-date').value.split('-').map(Number);
      if (v.length !== 3 || !v[0]) errors.push('日付を選んでください');
      else { inp.y = v[0]; inp.m = v[1]; inp.day = v[2]; inp.dateLabel = v[0] + '年' + v[1] + '月' + v[2] + '日'; }
    } else {
      inp.y = 2026; inp.m = DATES[dateSel][0]; inp.day = DATES[dateSel][1];
      inp.dateLabel = { shunbun: '春分（3月20日）', geshi: '夏至（6月21日）',
                        shuubun: '秋分（9月23日）', toji: '冬至（12月22日）' }[dateSel];
    }
    return inp;
  }
  $('ss-date').addEventListener('change', function () {
    $('ss-custom-wrap').hidden = $('ss-date').value !== 'custom';
  });
  function hm(minutes) {
    if (minutes == null) return '—';
    var t = Math.round(minutes);
    return Math.floor(t / 60) + ':' + String(t % 60).padStart(2, '0');
  }
  function dur(min) { return Math.floor(min / 60) + '時間' + (min % 60) + '分'; }
  function dirName(az) {
    var names = ['北', '北北東', '北東', '東北東', '東', '東南東', '南東', '南南東',
                 '南', '南南西', '南西', '西南西', '西', '西北西', '北西', '北北西'];
    return names[Math.round(((az % 360) + 360) % 360 / 22.5) % 16];
  }

  function draw(inp) {
    var canvas = $('ss-canvas'), ctx = canvas.getContext('2d');
    var size = 640, dpr = window.devicePixelRatio || 1;
    canvas.width = size * dpr; canvas.height = size * dpr;
    ctx.scale(dpr, dpr);
    var corners = S.buildingCorners(inp.width, inp.depth, inp.rot);
    var pos = S.sunPosition(inp.lat, inp.lon, inp.y, inp.m, inp.day, inp.minutes);
    var capLen = inp.height * 11.4;
    function cappedVec(p) {
      var v = S.shadowVector(inp.height, p.altitude, p.azimuth);
      var len = Math.hypot(v[0], v[1]);
      if (len > capLen) { v = [v[0] * capLen / len, v[1] * capLen / len]; }
      return v;
    }
    var hourly = [], pts = corners.concat([[inp.px, inp.py]]);
    for (var h = 8; h <= 16; h++) {
      var hp = S.sunPosition(inp.lat, inp.lon, inp.y, inp.m, inp.day, h * 60);
      if (hp.altitude >= inp.minAlt) {
        var hull = S.shadowHull(corners, cappedVec(hp));
        hourly.push({ h: h, hull: hull });
        pts = pts.concat(hull);
      }
    }
    var curHull = null, clipped = false;
    if (pos.altitude >= inp.minAlt) {
      var rawLen = S.shadowLength(inp.height, pos.altitude);
      clipped = rawLen > capLen;
      curHull = S.shadowHull(corners, cappedVec(pos));
      pts = pts.concat(curHull);
    }
    var xs = pts.map(function (p) { return p[0]; }), ys = pts.map(function (p) { return p[1]; });
    var minX = Math.min.apply(null, xs), maxX = Math.max.apply(null, xs);
    var minY = Math.min.apply(null, ys), maxY = Math.max.apply(null, ys);
    var span = Math.max(maxX - minX, maxY - minY, 10) * 1.2;
    var cx = (minX + maxX) / 2, cy = (minY + maxY) / 2;
    var scale = size / span;
    function X(x) { return size / 2 + (x - cx) * scale; }
    function Y(y) { return size / 2 - (y - cy) * scale; }
    ctx.fillStyle = '#fdfcf7'; ctx.fillRect(0, 0, size, size);
    function poly(points, fill, stroke) {
      ctx.beginPath();
      points.forEach(function (p, i) { i ? ctx.lineTo(X(p[0]), Y(p[1])) : ctx.moveTo(X(p[0]), Y(p[1])); });
      ctx.closePath();
      if (fill) { ctx.fillStyle = fill; ctx.fill(); }
      if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = 1.5; ctx.stroke(); }
    }
    hourly.forEach(function (o) { poly(o.hull, 'rgba(70,90,140,0.10)', 'rgba(70,90,140,0.35)'); });
    if (curHull) poly(curHull, 'rgba(40,60,110,0.35)', 'rgba(40,60,110,0.8)');
    poly(corners, '#8a6d4b', '#5c4630');
    ctx.fillStyle = '#c22'; ctx.beginPath();
    ctx.arc(X(inp.px), Y(inp.py), 5, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#333'; ctx.font = 'bold 20px sans-serif';
    ctx.fillText('N', size - 34, 30);
    ctx.beginPath(); ctx.moveTo(size - 26, 58); ctx.lineTo(size - 26, 36);
    ctx.strokeStyle = '#333'; ctx.stroke();
    var bar = [50, 20, 10].filter(function (b) { return b * scale <= size * 0.4; })[0] || 10;
    ctx.strokeStyle = '#333'; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.moveTo(16, size - 18); ctx.lineTo(16 + bar * scale, size - 18); ctx.stroke();
    ctx.fillStyle = '#333'; ctx.font = '14px sans-serif';
    ctx.fillText(bar + 'm', 16, size - 26);
    ctx.fillText(hm(inp.minutes) + 'の影', 16, 26);
    return { pos: pos, clipped: clipped };
  }

  function run(trackIt) {
    errEl.textContent = '';
    var errors = [], inp = readInput(errors);
    if (errors.length) {
      errEl.textContent = errors.join('。');
      if (trackIt) track('tool_error', { code: 'input' });
      return;
    }
    $('ss-time-label').textContent = hm(inp.minutes);
    var drawn = draw(inp), pos = drawn.pos;
    var times = S.sunTimes(inp.lat, inp.lon, inp.y, inp.m, inp.day);
    var light = S.sunlight({ lat: inp.lat, lon: inp.lon, y: inp.y, m: inp.m, day: inp.day,
      height: inp.height, width: inp.width, depth: inp.depth, rot: inp.rot,
      point: [inp.px, inp.py], minAlt: inp.minAlt });
    var shadowText = pos.altitude >= inp.minAlt
      ? '影の長さ約' + S.shadowLength(inp.height, pos.altitude).toFixed(1) + 'm、向きは' +
        dirName(pos.azimuth + 180) + '（' + Math.round((pos.azimuth + 180) % 360) + '度）'
      : '太陽高度が最低高度（' + inp.minAlt + '度）未満のため、影は表示していません';
    var rows = [['春分', 3, 20], ['夏至', 6, 21], ['秋分', 9, 23], ['冬至', 12, 22]].map(function (r) {
      var t = S.sunTimes(inp.lat, inp.lon, 2026, r[1], r[2]);
      var l = S.sunlight({ lat: inp.lat, lon: inp.lon, y: 2026, m: r[1], day: r[2],
        height: inp.height, width: inp.width, depth: inp.depth, rot: inp.rot,
        point: [inp.px, inp.py], minAlt: inp.minAlt });
      return '<tr><td>' + r[0] + '</td><td>' + hm(t.sunrise) + '</td><td>' + hm(t.sunset) +
        '</td><td>' + t.noonAltitude.toFixed(1) + '度</td><td>' +
        S.shadowLength(inp.height, t.noonAltitude).toFixed(1) + 'm</td><td>' +
        (l.inside ? '建物の中' : dur(l.sunny)) + '</td></tr>';
    }).join('');
    rEl.innerHTML =
      '<p class="result">' + esc(inp.placeName) + '・' + esc(inp.dateLabel) + ' ' + hm(inp.minutes) +
      '：太陽高度' + pos.altitude.toFixed(1) + '度、方位' + dirName(pos.azimuth) +
      '（' + Math.round(pos.azimuth) + '度）。' + shadowText + '</p>' +
      '<p>日の出 ' + hm(times.sunrise) + '／南中 ' + hm(times.noon) + '（高度' +
      times.noonAltitude.toFixed(1) + '度）／日の入り ' + hm(times.sunset) + '</p>' +
      (light.inside
        ? '<p>調べる地点は建物の中です。地点を建物の外に置いてください。</p>'
        : '<p>調べる地点（赤い点）は、この日、日向が約' + dur(light.sunny) + '、日陰が約' +
          dur(light.shade) + 'です（太陽高度' + inp.minAlt + '度以上を数え、5分刻みの集計のため±5分程度の誤差があります）。</p>') +
      (drawn.clipped ? '<p class="ss-note">影が長いため、図では途中で切って表示しています。数値の影の長さは切っていません。</p>' : '') +
      '<p class="ss-note">周囲の建物・樹木・地形・庇は含みません。日影規制の判定や不動産の判断には使えません。</p>' +
      '<h3>季節の比較（同じ建物・同じ地点）</h3>' +
      '<div class="twrap"><table><thead><tr><th>季節</th><th>日の出</th><th>日の入り</th>' +
      '<th>南中高度</th><th>南中の影</th><th>地点の日向</th></tr></thead><tbody>' + rows +
      '</tbody></table></div>';
    if (trackIt) {
      track('tool_run', { ok: 1, place: placeEl.value === 'manual' ? 'manual' : 'prefecture',
        date_kind: $('ss-date').value });
    }
  }
  $('ss-run').addEventListener('click', function () { run(true); });
  $('ss-time').addEventListener('input', function () { run(false); });
  $('ss-save-png').addEventListener('click', function () {
    var canvas = $('ss-canvas');
    function done(url) {
      var a = document.createElement('a');
      a.href = url; a.download = 'sun-shadow.png'; a.click();
      track('tool_export', { kind: 'png' });
    }
    if (canvas.toBlob) {
      canvas.toBlob(function (blob) {
        if (blob) done(URL.createObjectURL(blob));
        else errEl.textContent = '画像を作れませんでした';
      });
    } else done(canvas.toDataURL('image/png'));
  });
  run(false);
})();
