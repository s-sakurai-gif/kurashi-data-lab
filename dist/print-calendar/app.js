/* 祝日入り印刷カレンダー: 画面とCanvas描画。写真・予定は端末の外へ送信しない。
   予定だけ端末内（localStorage）に保存する。 */
(function () {
  'use strict';
  var C = window.PrintCalCalc;
  var FONT = "'Hiragino Sans','Noto Sans JP','Yu Gothic','Meiryo',sans-serif";
  var COLORS = ['#c0392b', '#1f5fbf', '#1e7d32', '#7b1fa2'];
  var events = [], photo = null, rokuyoMonths = null, timer = null;
  function $(id) { return document.getElementById(id); }
  function todayStr() {
    var d = new Date();
    return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2);
  }
  function settings() {
    var kind = document.querySelector('input[name="kind"]:checked').value;
    var year = Math.floor(Number($('year').value));
    return { kind: kind, year: year, month: Number($('month').value),
             orient: kind === 'year' ? 'landscape'
               : document.querySelector('input[name="orient"]:checked').value,
             weekStart: Number(document.querySelector('input[name="ws"]:checked').value),
             hname: $('hname').checked && kind === 'month',
             rokuyo: $('rokuyo').checked && kind === 'month',
             adj: $('adj').checked, line: $('line').value, mono: $('mono').checked,
             title: $('title').value.trim().slice(0, 30) };
  }
  function validYear(y) { return isFinite(y) && y >= 2020 && y <= 2060; }

  function drawMonth(ctx, s, dpiScale) {
    var W = s.orient === 'landscape' ? 3508 : 2480;
    var H = s.orient === 'landscape' ? 2480 : 3508;
    var M = 118, lineW = { thin: 2, mid: 4, thick: 7 }[s.line] * dpiScale;
    ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = '#111'; ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
    var heading = s.title || (s.year + '年 ' + s.month + '月');
    ctx.font = 'bold ' + Math.round(120 * dpiScale) + 'px ' + FONT;
    ctx.fillText(heading, M, M + 120 * dpiScale);
    ctx.font = Math.round(44 * dpiScale) + 'px ' + FONT;
    ctx.textAlign = 'right';
    ctx.fillText(s.year + '年' + s.month + '月（' + C.wareki(s.year) + '）', W - M, M + 110 * dpiScale);
    ctx.textAlign = 'left';
    var top = M + 200 * dpiScale;
    var gridX = M, gridW = W - 2 * M;
    if (photo) {
      if (s.orient === 'landscape') {
        var pw = gridW * 0.3;
        drawCover(ctx, photo, M, top, pw, H - top - M);
        gridX = M + pw + 40 * dpiScale; gridW = W - M - gridX;
      } else {
        var ph = 0.36 * (H - 2 * M) * 0.72;
        drawCover(ctx, photo, M, top, gridW, ph);
        top += ph + 30 * dpiScale;
      }
    }
    var wdNames = ['日', '月', '火', '水', '木', '金', '土'];
    var colW = gridW / 7, wdH = 90 * dpiScale;
    ctx.font = 'bold ' + Math.round(48 * dpiScale) + 'px ' + FONT;
    ctx.textAlign = 'center';
    for (var i = 0; i < 7; i++) {
      var wd = (s.weekStart + i) % 7;
      ctx.fillStyle = s.mono ? '#111' : wd === 0 ? '#c0392b' : wd === 6 ? '#1f5fbf' : '#111';
      ctx.fillText(wdNames[wd], gridX + colW * i + colW / 2, top + 62 * dpiScale);
    }
    ctx.textAlign = 'left';
    var gridTop = top + wdH;
    var rows = C.monthRows(s.year, s.month, s.weekStart);
    var footerH = s.rokuyo ? 70 * dpiScale : 30 * dpiScale;
    var rowH = (H - M - footerH - gridTop) / rows;
    var first = C.ymd(s.year, s.month, 1);
    var offset = (C.dow(first) - s.weekStart + 7) % 7;
    var startDate = C.addDays(first, -offset);
    var evMap = C.eventsByDate(events, s.year, s.month);
    ctx.strokeStyle = '#555'; ctx.lineWidth = lineW;
    for (var r = 0; r < rows; r++) {
      for (var c = 0; c < 7; c++) {
        var date = C.addDays(startDate, r * 7 + c);
        var x = gridX + c * colW, y = gridTop + r * rowH;
        ctx.strokeRect(x, y, colW, rowH);
        var inMonth = +date.slice(5, 7) === s.month && +date.slice(0, 4) === s.year;
        if (!inMonth && !s.adj) continue;
        var day = +date.slice(8, 10), wd2 = C.dow(date);
        var hol = C.holidayName(date);
        var isRed = wd2 === 0 || !!hol;
        ctx.fillStyle = !inMonth ? '#9a9a9a'
          : s.mono ? '#111' : isRed ? '#c0392b' : wd2 === 6 ? '#1f5fbf' : '#111';
        ctx.font = (isRed && inMonth ? 'bold ' : '') + Math.round(64 * dpiScale) + 'px ' + FONT;
        ctx.fillText(String(day), x + 16 * dpiScale, y + 74 * dpiScale);
        if (s.mono && isRed && inMonth) {
          var tw = ctx.measureText(String(day)).width;
          ctx.fillRect(x + 16 * dpiScale, y + 84 * dpiScale, tw, 5 * dpiScale);
        }
        if (s.rokuyo && inMonth && rokuyoMonths) {
          var rk = C.rokuyo(date, rokuyoMonths);
          if (rk) {
            ctx.fillStyle = '#666';
            ctx.font = Math.round(36 * dpiScale) + 'px ' + FONT;
            ctx.textAlign = 'right';
            ctx.fillText(rk, x + colW - 14 * dpiScale, y + 52 * dpiScale);
            ctx.textAlign = 'left';
          }
        }
        var textY = y + 128 * dpiScale;
        if (s.hname && hol && inMonth) {
          ctx.fillStyle = s.mono ? '#111' : '#c0392b';
          ctx.font = Math.round(34 * dpiScale) + 'px ' + FONT;
          ctx.fillText(fitText(ctx, hol, colW - 28 * dpiScale), x + 16 * dpiScale, textY);
          textY += 48 * dpiScale;
        }
        var evs = evMap[date] || [];
        ctx.font = Math.round(34 * dpiScale) + 'px ' + FONT;
        evs.slice(0, 3).forEach(function (ev) {
          ctx.fillStyle = s.mono ? '#111' : COLORS[ev.color] || '#111';
          ctx.fillRect(x + 10 * dpiScale, textY - 30 * dpiScale, 10 * dpiScale, 38 * dpiScale);
          ctx.fillStyle = '#111';
          ctx.fillText(fitText(ctx, ev.text, colW - 44 * dpiScale), x + 30 * dpiScale, textY);
          textY += 48 * dpiScale;
        });
        if (evs.length > 3) {
          ctx.fillStyle = '#555';
          ctx.fillText('他' + (evs.length - 3) + '件', x + 30 * dpiScale, textY);
        }
      }
    }
    if (s.rokuyo) {
      ctx.fillStyle = '#555';
      ctx.font = Math.round(30 * dpiScale) + 'px ' + FONT;
      var note = s.year <= 2031 ? '六曜は旧暦から計算した目安です'
        : '六曜は2031年まで表示します（2032年以降は表が未確認のため表示しません）';
      ctx.fillText(note, M, H - M + 40 * dpiScale);
    }
    return { w: W, h: H };
  }
  function fitText(ctx, text, maxW) {
    if (ctx.measureText(text).width <= maxW) return text;
    var t = text;
    while (t.length > 1 && ctx.measureText(t + '…').width > maxW) t = t.slice(0, -1);
    return t + '…';
  }
  function drawCover(ctx, img, x, y, w, h) {
    var scale = Math.max(w / img.naturalWidth, h / img.naturalHeight);
    var sw = w / scale, sh = h / scale;
    var sx = (img.naturalWidth - sw) / 2, sy = (img.naturalHeight - sh) / 2;
    ctx.drawImage(img, sx, sy, sw, sh, x, y, w, h);
  }
  function drawYear(ctx, s, dpiScale) {
    var W = 3508, H = 2480, M = 118;
    ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = '#111';
    ctx.font = 'bold ' + Math.round(110 * dpiScale) + 'px ' + FONT;
    ctx.fillText((s.title || s.year + '年') + '（' + C.wareki(s.year) + '）', M, M + 110 * dpiScale);
    var top = M + 170 * dpiScale;
    var cellW = (W - 2 * M) / 4, cellH = (H - M - top) / 3;
    var wdNames = ['日', '月', '火', '水', '木', '金', '土'];
    for (var m = 1; m <= 12; m++) {
      var cx = M + ((m - 1) % 4) * cellW, cy = top + Math.floor((m - 1) / 4) * cellH;
      ctx.fillStyle = '#111';
      ctx.font = 'bold ' + Math.round(52 * dpiScale) + 'px ' + FONT;
      ctx.fillText(m + '月', cx + 10 * dpiScale, cy + 56 * dpiScale);
      var colW = (cellW - 30 * dpiScale) / 7;
      ctx.font = Math.round(36 * dpiScale) + 'px ' + FONT;
      ctx.textAlign = 'center';
      for (var i = 0; i < 7; i++) {
        var wd = (s.weekStart + i) % 7;
        ctx.fillStyle = s.mono ? '#111' : wd === 0 ? '#c0392b' : wd === 6 ? '#1f5fbf' : '#111';
        ctx.fillText(wdNames[wd], cx + colW * i + colW / 2, cy + 110 * dpiScale);
      }
      var first = C.ymd(s.year, m, 1);
      var offset = (C.dow(first) - s.weekStart + 7) % 7;
      var rowH = (cellH - 140 * dpiScale) / 6;
      ctx.font = Math.round(38 * dpiScale) + 'px ' + FONT;
      for (var d = 1; d <= C.lastDay(s.year, m); d++) {
        var idx = offset + d - 1, r = Math.floor(idx / 7), c = idx % 7;
        var date = C.ymd(s.year, m, d), wd2 = C.dow(date), hol = C.holidayName(date);
        ctx.fillStyle = s.mono ? '#111' : (wd2 === 0 || hol) ? '#c0392b' : wd2 === 6 ? '#1f5fbf' : '#111';
        ctx.fillText(String(d), cx + colW * c + colW / 2, cy + 160 * dpiScale + r * rowH);
      }
      ctx.textAlign = 'left';
    }
    return { w: W, h: H };
  }
  function render() {
    var s = settings(), cv = $('preview');
    if (!validYear(s.year)) {
      $('msg').textContent = '年は2020〜2060で入れてください。';
      return null;
    }
    $('msg').textContent = '';
    $('wareki').textContent = C.wareki(s.year);
    var landscape = s.kind === 'year' || s.orient === 'landscape';
    cv.width = landscape ? 3508 : 2480;
    cv.height = landscape ? 2480 : 3508;
    var ctx = cv.getContext('2d');
    try {
      if (s.kind === 'year') drawYear(ctx, s, 1); else drawMonth(ctx, s, 1);
    } catch (e) {
      // 描画に失敗したら200dpi相当に下げて再試行
      cv.width = Math.round(cv.width * 2 / 3); cv.height = Math.round(cv.height * 2 / 3);
      ctx = cv.getContext('2d');
      if (s.kind === 'year') drawYear(ctx, s, 2 / 3); else drawMonth(ctx, s, 2 / 3);
    }
    renderHolidayList(s);
    return s;
  }
  function renderHolidayList(s) {
    var list = C.holidayList(s.year);
    var prov = C.isProvisional(s.year, todayStr());
    $('holiday-note').textContent = prov
      ? s.year + '年の春分の日・秋分の日は計算による暫定の日付です（官報告示前）。' : '';
    $('holiday-list').innerHTML = list.map(function (h) {
      return '<tr><td>' + h.date + '</td><td>' + h.dow + '</td><td>' + h.name + '</td></tr>';
    }).join('');
  }
  function schedule() {
    clearTimeout(timer);
    timer = setTimeout(render, 150);
  }
  function saveBlob(blob, name) {
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
  }
  function fileBase(s) {
    return s.kind === 'year' ? 'calendar-' + s.year
      : 'calendar-' + s.year + '-' + ('0' + s.month).slice(-2);
  }
  function savePng() {
    var s = render(); if (!s) return;
    $('preview').toBlob(function (blob) {
      if (blob) saveBlob(blob, fileBase(s) + '.png');
    }, 'image/png');
  }
  function savePdf() {
    var s = render(); if (!s) return;
    var cv = $('preview');
    cv.toBlob(function (blob) {
      if (!blob) return;
      blob.arrayBuffer().then(function (buf) {
        var landscape = cv.width > cv.height;
        var pdf = C.buildPdf(new Uint8Array(buf), cv.width, cv.height,
                             landscape ? 841.89 : 595.28, landscape ? 595.28 : 841.89);
        saveBlob(new Blob([pdf], { type: 'application/pdf' }), fileBase(s) + '.pdf');
      });
    }, 'image/jpeg', 0.92);
  }
  function printCal() {
    var s = render(); if (!s) return;
    var landscape = $('preview').width > $('preview').height;
    $('print-style').textContent = '@page { size: A4 ' + (landscape ? 'landscape' : 'portrait') +
      '; margin: 0; } @media print { body * { visibility: hidden; } #print-img { visibility: visible; ' +
      'position: absolute; inset: 0; width: 100%; height: auto; } }';
    $('print-img').src = $('preview').toDataURL('image/png');
    setTimeout(function () { window.print(); }, 50);
  }
  function loadEvents() {
    try {
      var raw = localStorage.getItem('kdl-print-calendar-events');
      if (raw) events = JSON.parse(raw) || [];
    } catch (e) {
      $('storage-note').textContent = 'この環境では予定を保存できません（表示はできます）。';
    }
    renderEventList();
  }
  function saveEvents() {
    try { localStorage.setItem('kdl-print-calendar-events', JSON.stringify(events)); }
    catch (e) { /* 保存できない環境でも動作を続ける */ }
  }
  function renderEventList() {
    var list = $('event-list');
    list.innerHTML = '';
    events.forEach(function (ev, i) {
      var li = document.createElement('li');
      var repeatName = { none: '', weekly: '（毎週）', monthly: '（毎月）', yearly: '（毎年）' }[ev.repeat];
      li.textContent = ev.date + ' ' + ev.text + repeatName + ' ';
      var b = document.createElement('button');
      b.type = 'button'; b.textContent = '削除'; b.className = 'sub';
      b.addEventListener('click', function () {
        events.splice(i, 1); saveEvents(); renderEventList(); schedule();
      });
      li.appendChild(b);
      list.appendChild(li);
    });
  }
  function addEvent() {
    var date = $('evDate').value, text = $('evText').value.trim().slice(0, 20);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || !text) {
      $('msg').textContent = '予定の日付と内容を入れてください。'; return;
    }
    var y = +date.slice(0, 4);
    if (y < 2020 || y > 2060) { $('msg').textContent = '予定の日付は2020〜2060年で入れてください。'; return; }
    if (events.length >= 100) { $('msg').textContent = '予定は100件までです。'; return; }
    events.push({ date: date, text: text, color: Number($('evColor').value),
                  repeat: $('evRepeat').value });
    saveEvents(); renderEventList(); schedule();
    $('evText').value = '';
  }
  document.addEventListener('DOMContentLoaded', function () {
    var now = new Date(), y = now.getFullYear(), m = now.getMonth() + 1;
    if (m >= 10) { $('year').value = y + 1; $('month').value = 1; }
    else { $('year').value = y; $('month').value = m; }
    loadEvents();
    document.querySelectorAll('#settings input, #settings select').forEach(function (el) {
      el.addEventListener('change', schedule);
      el.addEventListener('input', schedule);
    });
    $('photo').addEventListener('change', function () {
      var file = this.files[0];
      if (!file) { photo = null; schedule(); return; }
      if (file.size > 20 * 1024 * 1024) {
        $('msg').textContent = '写真は20MBまでです。'; return;
      }
      var url = URL.createObjectURL(file), img = new Image();
      img.onload = function () { photo = img; schedule(); };
      img.onerror = function () {
        URL.revokeObjectURL(url);
        $('msg').textContent = '写真を読めませんでした。写真なしで描画を続けます。';
        photo = null; schedule();
      };
      img.src = url;
    });
    $('ev-add').addEventListener('click', addEvent);
    $('save-pdf').addEventListener('click', savePdf);
    $('save-png').addEventListener('click', savePng);
    $('print').addEventListener('click', printCal);
    fetch('rokuyo-table.json').then(function (res) {
      if (!res.ok) throw new Error('load');
      return res.json();
    }).then(function (data) {
      rokuyoMonths = data.months; schedule();
    }).catch(function () { schedule(); });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(schedule);
    schedule();
  });
})();
