/* No.24 画面処理。入力はこの端末内だけで扱い、外へ送らない。 */
(function () {
  'use strict';
  var TOOL = 'furniture-delivery-fit';
  var F = window.FurnitureFit;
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
  var errEl = $('err'), rEl = $('r');
  var PRESETS = {
    sofa: [200, 90, 85], fridge: [60, 70, 180],
    mattress: [195, 97, 25], shelf: [80, 30, 180]
  };
  $('ff-preset').addEventListener('change', function () {
    var p = PRESETS[this.value];
    if (!p) return;
    $('ff-d1').value = p[0]; $('ff-d2').value = p[1]; $('ff-d3').value = p[2];
  });
  $('ff-reset').addEventListener('click', function () {
    $('ff-form').reset();
    rEl.innerHTML = ''; errEl.textContent = '';
  });

  function num(id) { return parseFloat($(id).value); }
  function fmt(v) { return (Math.round(v * 10) / 10).toFixed(1); }
  function verdict(ok, margin, need) {
    var g = F.grade(ok, margin);
    if (g === '○') return '○ 通れます（余裕 約' + fmt(margin) + 'cm）';
    if (g === '△') return '△ ぎりぎりです（余裕 約' + fmt(Math.max(0, margin)) + 'cm）';
    return '× 通れません' + (need != null ? '（あと約' + fmt(need) + 'cm）' : '');
  }

  /* 図: 開口部（穴と、傾けた断面） */
  function drawOpening(canvas, face, w, h) {
    var ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, 320, 240);
    var scale = Math.min(280 / w, 200 / h);
    var ox = 160 - w * scale / 2, oy = 120 + h * scale / 2;
    ctx.strokeStyle = '#666'; ctx.lineWidth = 2;
    ctx.strokeRect(ox, oy - h * scale, w * scale, h * scale);
    var p = Math.max(face[0], face[1]), q = Math.min(face[0], face[1]);
    // 穴に収まる傾きを探す（表示用）
    var best = 0;
    for (var d = 0; d <= 90; d += 0.5) {
      var th = d * Math.PI / 180, c = Math.cos(th), s = Math.sin(th);
      if (p * c + q * s <= w && p * s + q * c <= h) { best = d; break; }
    }
    var th2 = best * Math.PI / 180;
    ctx.save();
    ctx.translate(160, 120); ctx.rotate(-th2);
    ctx.fillStyle = 'rgba(70,110,180,0.45)';
    ctx.fillRect(-p * scale / 2, -q * scale / 2, p * scale, q * scale);
    ctx.strokeStyle = '#2c4a7c'; ctx.lineWidth = 1.5;
    ctx.strokeRect(-p * scale / 2, -q * scale / 2, p * scale, q * scale);
    ctx.restore();
    ctx.fillStyle = '#333'; ctx.font = '13px sans-serif';
    ctx.fillText(w + 'cm', 150, oy + 18);
    ctx.fillText(h + 'cm', ox - 38, 124);
  }
  /* 図: 曲がり角（L字廊下と家具） */
  function drawCorner(canvas, a, b, L, t, deg) {
    var ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, 320, 240);
    var extent = Math.max(a, b) + Math.max(L, t) * 0.4;
    var scale = 220 / extent;
    var ox = 40, oy = 210; // 内側の角の位置
    ctx.fillStyle = '#eef1f5';
    // 手前廊下（下・横方向、幅a）と先廊下（右・縦方向、幅b）
    ctx.fillRect(ox - 30, oy - a * scale, 280, a * scale);
    ctx.fillRect(ox + (extent - b) * scale - 60, 10, b * scale, oy - 10);
    ctx.strokeStyle = '#666'; ctx.lineWidth = 2;
    ctx.strokeRect(ox - 30, oy - a * scale, 280, a * scale);
    ctx.strokeRect(ox + (extent - b) * scale - 60, 10, b * scale, oy - 10);
    var th = (deg == null ? 45 : deg) * Math.PI / 180;
    ctx.save();
    ctx.translate(ox + 110, oy - a * scale / 2);
    ctx.rotate(-th);
    ctx.fillStyle = 'rgba(70,110,180,0.45)';
    ctx.fillRect(-L * scale / 2, -t * scale / 2, L * scale, t * scale);
    ctx.strokeStyle = '#2c4a7c';
    ctx.strokeRect(-L * scale / 2, -t * scale / 2, L * scale, t * scale);
    ctx.restore();
    ctx.fillStyle = '#333'; ctx.font = '13px sans-serif';
    ctx.fillText('手前 ' + a + 'cm', ox - 26, oy + 18);
    ctx.fillText('先 ' + b + 'cm', ox + (extent - b) * scale - 56, 24);
  }
  /* 図: 階段の断面 */
  function drawStairs(canvas, rise, run, headroomV) {
    var ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, 320, 240);
    var scale = Math.min(280 / (run * 6), 180 / (rise * 6 + headroomV * 0.4));
    ctx.strokeStyle = '#666'; ctx.lineWidth = 2;
    ctx.beginPath();
    var x = 20, y = 220;
    ctx.moveTo(x, y);
    for (var i = 0; i < 6; i++) {
      x += run * scale; ctx.lineTo(x, y);
      y -= rise * scale; ctx.lineTo(x, y);
    }
    ctx.stroke();
    ctx.strokeStyle = 'rgba(200,40,40,0.7)'; ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.moveTo(20, 220 - headroomV * scale);
    ctx.lineTo(20 + run * 6 * scale, 220 - rise * 6 * scale - headroomV * scale);
    ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = '#333'; ctx.font = '13px sans-serif';
    ctx.fillText('頭上 ' + headroomV + 'cm（垂直）', 24, 220 - headroomV * scale - 6);
  }

  function card(title, ok, margin, need, lines, drawFn) {
    var sec = document.createElement('section');
    sec.className = 'ff-card';
    var g = F.grade(ok, margin);
    sec.innerHTML = '<h3>' + esc(title) + '</h3><p class="ff-verdict ff-' +
      (g === '○' ? 'ok' : g === '△' ? 'warn' : 'ng') + '">' + esc(verdict(ok, margin, need)) +
      '</p>' + lines.map(function (l) { return '<p>' + esc(l) + '</p>'; }).join('');
    if (drawFn) {
      var canvas = document.createElement('canvas');
      canvas.width = 320; canvas.height = 240;
      canvas.setAttribute('role', 'img');
      canvas.setAttribute('aria-label', title + 'の図');
      sec.appendChild(canvas);
      drawFn(canvas);
    }
    return sec;
  }

  function run() {
    errEl.textContent = '';
    var errors = [];
    var dimsRaw = [num('ff-d1'), num('ff-d2'), num('ff-d3')];
    var marginCm = num('ff-margin');
    dimsRaw.forEach(function (d, i) {
      if (!(d >= 1 && d <= 500)) errors.push('家具の寸法' + (i + 1) + 'は1〜500cmで入れてください');
    });
    if (!(marginCm >= 0 && marginCm <= 10)) errors.push('余裕は0〜10cmで入れてください');
    var use = { door: $('ff-use-door').checked, corner: $('ff-use-corner').checked,
                stairs: $('ff-use-stairs').checked, elev: $('ff-use-elev').checked };
    if (!use.door && !use.corner && !use.stairs && !use.elev) {
      errors.push('経路の部品を1つ以上選んでください');
    }
    function range(id, label, lo, hi) {
      var v = num(id);
      if (!(v >= lo && v <= hi)) errors.push(label + 'は' + lo + '〜' + hi + 'cmで入れてください');
      return v;
    }
    var doorW, doorH, ca, cb, vmax, sw, rise, runStep, head, cage, edw, edh;
    if (use.door) { doorW = range('ff-door-w', 'ドアの有効幅', 30, 300); doorH = range('ff-door-h', 'ドアの有効高さ', 100, 400); }
    if (use.corner) {
      ca = range('ff-corner-a', '手前の廊下幅', 40, 400);
      cb = range('ff-corner-b', '先の廊下幅', 40, 400);
      vmax = range('ff-corner-vmax', '運べる最大の高さ', 100, 400);
    }
    if (use.stairs) {
      sw = range('ff-stairs-w', '階段の幅', 40, 300);
      rise = range('ff-stairs-rise', '蹴上げ', 5, 40);
      runStep = range('ff-stairs-run', '踏面', 10, 50);
      head = range('ff-stairs-head', '頭上の高さ', 100, 400);
    }
    if (use.elev) {
      cage = [range('ff-elev-w', 'かごの幅', 50, 400), range('ff-elev-d', 'かごの奥行', 50, 400),
              range('ff-elev-h', 'かごの高さ', 100, 400)];
      edw = range('ff-elev-door-w', '出入口の幅', 30, 300);
      edh = range('ff-elev-door-h', '出入口の高さ', 100, 400);
    }
    if (errors.length) {
      errEl.textContent = errors.join('。');
      track('tool_error', { code: 'input' });
      return;
    }
    var dims = dimsRaw.map(function (d) { return d + 2 * marginCm; });
    rEl.innerHTML = '';
    var results = [];
    if (use.door) {
      var r = F.opening(dims, doorW, doorH);
      results.push(r);
      rEl.appendChild(card('A. ドア・開口部', r.ok, r.margin, r.need, [
        '断面 ' + fmt(r.face[0]) + '×' + fmt(r.face[1]) + 'cm を、傾けて通す場合も含めて判定しました。',
        r.ok ? '傾け方は図のとおりです。' : '開口部があと約' + fmt(r.need) + 'cm広ければ通ります。'
      ], function (c) { drawOpening(c, r.face, doorW, doorH); }));
    }
    if (use.corner) {
      var rc = F.corner(dims, ca, cb, vmax);
      results.push(rc);
      var lines = rc.noVertical
        ? ['運べる最大の高さ（' + vmax + 'cm）以下にできる向きがありません。']
        : ['縦にする寸法 ' + fmt(rc.v) + 'cm、床面 ' + fmt(rc.L) + '×' + fmt(rc.t) + 'cm で判定しました。',
           rc.mode === 'straight' ? '回さずに通る向きが一番余裕があります。'
             : '回しながら通す場合、通せる最大の長さは約' + fmt(rc.lmax) + 'cmです。'];
      if (!rc.ok && rc.need != null) {
        lines.push('廊下幅が両方ともあと約' + fmt(rc.need) + 'cm広ければ通ります。');
      }
      rEl.appendChild(card('B. 直角の曲がり角', rc.ok, rc.margin, rc.need, lines,
        rc.noVertical ? null : function (c) { drawCorner(c, ca, cb, rc.L, rc.t, rc.deg); }));
    }
    if (use.stairs) {
      var rs = F.stairs(dims, sw, rise, runStep, head, $('ff-stairs-corner').checked);
      results.push(rs);
      var slines = ['勾配は約' + fmt(rs.phiDeg) + '度、斜面に垂直な高さは約' + fmt(rs.hp) +
        'cmとして判定しました。'];
      if (rs.corner) {
        slines.push('階段の曲がり角: ' + verdict(rs.corner.ok, rs.corner.margin, rs.corner.need));
      }
      rEl.appendChild(card('C. 階段', rs.ok, rs.margin, rs.need, slines,
        function (c) { drawStairs(c, rise, runStep, head); }));
    }
    if (use.elev) {
      var re = F.elevator(dims, cage, edw, edh);
      results.push(re);
      rEl.appendChild(card('D. エレベーター', re.ok, re.margin, re.need, [
        '出入口: ' + verdict(re.door.ok, re.door.margin, re.door.need),
        'かごの中: ' + verdict(re.cage.ok, re.cage.margin, re.cage.need)
      ], function (c) { drawOpening(c, re.door.face, edw, edh); }));
    }
    var allOk = results.every(function (x) { return x.ok; });
    var worst = Math.min.apply(null, results.map(function (x) { return x.margin; }));
    var summary = document.createElement('p');
    summary.className = 'result';
    summary.textContent = '総合判定: ' + verdict(allOk, worst,
      allOk ? null : Math.max.apply(null, results.map(function (x) { return x.need || 0; }))) +
      '（余裕' + marginCm + 'cmを各寸法の両側に足して判定）';
    rEl.insertBefore(summary, rEl.firstChild);
    track('tool_run', { ok: allOk ? 1 : 0,
      parts: Object.keys(use).filter(function (k) { return use[k]; }).join('+') });
  }
  $('ff-run').addEventListener('click', run);
})();
