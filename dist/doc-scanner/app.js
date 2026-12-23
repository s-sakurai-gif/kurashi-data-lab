/* 書類スキャン: 画面。写真・PDFは端末の外へ送信しない。カメラは使わず、ファイル選択のみ。 */
(function () {
  'use strict';
  var C = window.DocScanCore;
  var queue = [], current = null, pages = [], totalBytes = 0;
  var MAX_PAGES = 30, MAX_TOTAL = 150 * 1024 * 1024, MAX_FILE = 30 * 1024 * 1024;
  function $(id) { return document.getElementById(id); }
  function msg(t) { $('msg').textContent = t; }

  function loadImage(file) {
    return new Promise(function (resolve, reject) {
      var url = URL.createObjectURL(file), img = new Image();
      img.onload = function () { resolve({ img: img, url: url }); };
      img.onerror = function () { URL.revokeObjectURL(url); reject(new Error('read')); };
      img.src = url;
    });
  }
  function toCanvas(img, maxSide) {
    var scale = Math.min(1, maxSide / Math.max(img.naturalWidth, img.naturalHeight));
    var cv = document.createElement('canvas');
    cv.width = Math.max(1, Math.round(img.naturalWidth * scale));
    cv.height = Math.max(1, Math.round(img.naturalHeight * scale));
    cv.getContext('2d').drawImage(img, 0, 0, cv.width, cv.height);
    return cv;
  }
  function insetQuad(w, h) {
    return { tl: { x: w * 0.05, y: h * 0.05 }, tr: { x: w * 0.95, y: h * 0.05 },
             br: { x: w * 0.95, y: h * 0.95 }, bl: { x: w * 0.05, y: h * 0.95 } };
  }
  function detect() {
    if (!current) return;
    var src = current.canvas;
    var small = toCanvasFromCanvas(src, 320);
    var ctx = small.getContext('2d');
    var data = ctx.getImageData(0, 0, small.width, small.height);
    var found = C.detectCorners({ data: data.data, width: small.width, height: small.height },
                                $('dark-paper').checked);
    if (found) {
      var kx = src.width / small.width, ky = src.height / small.height;
      ['tl', 'tr', 'br', 'bl'].forEach(function (k) {
        found[k] = { x: found[k].x * kx, y: found[k].y * ky };
      });
      if (C.quadValid(found, Math.max(src.width, src.height))) {
        current.quad = found;
        msg('四隅を自動で見つけました。ずれていれば丸いハンドルを動かしてください。');
      } else {
        current.quad = insetQuad(src.width, src.height);
        msg('自動では見つかりませんでした。四隅を手で合わせてください。');
      }
    } else {
      current.quad = insetQuad(src.width, src.height);
      msg('自動では見つかりませんでした。四隅を手で合わせてください。');
    }
    drawEditor(); updateAddState();
  }
  function toCanvasFromCanvas(src, maxSide) {
    var scale = Math.min(1, maxSide / Math.max(src.width, src.height));
    var cv = document.createElement('canvas');
    cv.width = Math.max(1, Math.round(src.width * scale));
    cv.height = Math.max(1, Math.round(src.height * scale));
    cv.getContext('2d').drawImage(src, 0, 0, cv.width, cv.height);
    return cv;
  }
  function drawEditor() {
    var cv = $('editor');
    if (!current) { cv.width = 0; cv.height = 0; return; }
    var src = current.canvas, dispW = Math.min(src.width, 720);
    var scale = dispW / src.width;
    cv.width = dispW; cv.height = Math.round(src.height * scale);
    current.scale = scale;
    var ctx = cv.getContext('2d');
    ctx.drawImage(src, 0, 0, cv.width, cv.height);
    var q = current.quad, pts = [q.tl, q.tr, q.br, q.bl];
    ctx.strokeStyle = '#c7511f'; ctx.lineWidth = 2; ctx.beginPath();
    pts.forEach(function (p, i) {
      var x = p.x * scale, y = p.y * scale;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.closePath(); ctx.stroke();
    pts.forEach(function (p) {
      ctx.beginPath();
      ctx.arc(p.x * scale, p.y * scale, 12, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(255,255,255,.85)'; ctx.fill();
      ctx.strokeStyle = '#c7511f'; ctx.stroke();
    });
  }
  function updateAddState() {
    var ok = current && C.quadValid(current.quad, Math.max(current.canvas.width, current.canvas.height));
    $('add-page').disabled = !ok;
    $('quad-msg').textContent = current && !ok
      ? '四隅の並びが不正です（凸でない、または辺が短すぎます）。ハンドルを動かしてください。' : '';
  }
  var dragging = null;
  function editorPos(ev) {
    var rect = $('editor').getBoundingClientRect();
    return { x: (ev.clientX - rect.left) / rect.width * $('editor').width / current.scale,
             y: (ev.clientY - rect.top) / rect.height * $('editor').height / current.scale };
  }
  function bindEditor() {
    var cv = $('editor');
    cv.addEventListener('pointerdown', function (ev) {
      if (!current) return;
      var p = editorPos(ev), best = null, bestD = 1e18;
      ['tl', 'tr', 'br', 'bl'].forEach(function (k) {
        var d = Math.hypot(current.quad[k].x - p.x, current.quad[k].y - p.y);
        if (d < bestD) { bestD = d; best = k; }
      });
      if (bestD <= 48 / current.scale) { dragging = best; cv.setPointerCapture(ev.pointerId); }
    });
    cv.addEventListener('pointermove', function (ev) {
      if (!dragging || !current) return;
      var p = editorPos(ev);
      current.quad[dragging] = {
        x: Math.min(Math.max(p.x, 0), current.canvas.width),
        y: Math.min(Math.max(p.y, 0), current.canvas.height) };
      drawEditor(); updateAddState();
    });
    cv.addEventListener('pointerup', function () { dragging = null; });
  }
  function rotateCurrent() {
    if (!current) return;
    var src = current.canvas, cv = document.createElement('canvas');
    cv.width = src.height; cv.height = src.width;
    var ctx = cv.getContext('2d');
    ctx.translate(cv.width / 2, cv.height / 2); ctx.rotate(Math.PI / 2);
    ctx.drawImage(src, -src.width / 2, -src.height / 2);
    current.canvas = cv;
    detect();
  }
  function renderWarped() {
    var src = current.canvas;
    var size = C.outputSize(current.quad, $('paper').value, $('orient').value, Number($('dpi').value));
    var sctx = src.getContext('2d');
    var imgData = sctx.getImageData(0, 0, src.width, src.height);
    var warped = C.warp({ data: imgData.data, width: src.width, height: src.height },
                        current.quad, size.w, size.h);
    if (!warped) return null;
    var filter = document.querySelector('input[name="filter"]:checked').value;
    var filtered = C.applyFilter(warped, filter, Number($('mono-strength').value));
    return { warped: warped, filtered: filtered, size: size };
  }
  function preview() {
    if (!current) return;
    msg('補正しています…');
    setTimeout(function () {
      var r = renderWarped();
      if (!r) { msg('補正できませんでした。四隅を確認してください。'); return; }
      [['preview-before', r.warped], ['preview-after', r.filtered]].forEach(function (pair) {
        var cv = $(pair[0]); cv.width = pair[1].width; cv.height = pair[1].height;
        cv.getContext('2d').putImageData(
          new ImageData(pair[1].data, pair[1].width, pair[1].height), 0, 0);
      });
      applyCompare();
      msg('プレビューを表示しました。スライダーで補正前後を比べられます。');
    }, 10);
  }
  function applyCompare() {
    var v = Number($('compare').value);
    $('preview-before').style.clipPath = 'inset(0 ' + (100 - v) + '% 0 0)';
  }
  function canvasToBlob(cv, type, quality) {
    return new Promise(function (resolve) { cv.toBlob(resolve, type, quality); });
  }
  function addPage() {
    if (!current || pages.length >= MAX_PAGES) {
      msg('ページ数が上限（' + MAX_PAGES + 'ページ）に達しています。'); return;
    }
    msg('ページを追加しています…');
    setTimeout(function () {
      var r = renderWarped();
      if (!r) { msg('補正できませんでした。四隅を確認してください。'); return; }
      var cv = document.createElement('canvas');
      cv.width = r.filtered.width; cv.height = r.filtered.height;
      cv.getContext('2d').putImageData(
        new ImageData(r.filtered.data, r.filtered.width, r.filtered.height), 0, 0);
      canvasToBlob(cv, 'image/jpeg', 0.85).then(function (blob) {
        if (!blob) { msg('画像を作れませんでした。画質を下げてお試しください。'); return; }
        if (totalBytes + blob.size > MAX_TOTAL) {
          msg('合計容量の上限（150MB）に達するため追加できません。'); return;
        }
        totalBytes += blob.size;
        var pts = C.pagePoints(r.size, Number($('dpi').value));
        pages.push({ blob: blob, width: r.filtered.width, height: r.filtered.height,
                     pageW: pts.w, pageH: pts.h, url: URL.createObjectURL(blob) });
        renderPages();
        msg(pages.length + 'ページ目を追加しました。');
        nextInQueue();
      });
    }, 10);
  }
  function renderPages() {
    var list = $('pages');
    list.innerHTML = '';
    pages.forEach(function (pg, i) {
      var li = document.createElement('li');
      var img = document.createElement('img');
      img.src = pg.url; img.alt = (i + 1) + 'ページ目'; img.width = 90;
      li.appendChild(img);
      [['上へ', function () { swap(i, i - 1); }],
       ['下へ', function () { swap(i, i + 1); }],
       ['回転', function () { rotatePage(i); }],
       ['削除', function () {
          totalBytes -= pg.blob.size; URL.revokeObjectURL(pg.url);
          pages.splice(i, 1); renderPages();
        }]].forEach(function (pair) {
        var b = document.createElement('button');
        b.type = 'button'; b.textContent = pair[0]; b.className = 'sub';
        b.addEventListener('click', pair[1]);
        li.appendChild(b);
      });
      list.appendChild(li);
    });
    $('save-pdf').disabled = pages.length === 0;
    $('save-png').disabled = pages.length === 0;
    $('page-count').textContent = pages.length ? '現在' + pages.length + 'ページです。' : '';
  }
  function swap(i, j) {
    if (j < 0 || j >= pages.length) return;
    var t = pages[i]; pages[i] = pages[j]; pages[j] = t; renderPages();
  }
  function rotatePage(i) {
    var pg = pages[i];
    loadImage(pg.blob).then(function (loaded) {
      var cv = document.createElement('canvas');
      cv.width = loaded.img.naturalHeight; cv.height = loaded.img.naturalWidth;
      var ctx = cv.getContext('2d');
      ctx.translate(cv.width / 2, cv.height / 2); ctx.rotate(Math.PI / 2);
      ctx.drawImage(loaded.img, -loaded.img.naturalWidth / 2, -loaded.img.naturalHeight / 2);
      URL.revokeObjectURL(loaded.url);
      return canvasToBlob(cv, 'image/jpeg', 0.85).then(function (blob) {
        totalBytes += blob.size - pg.blob.size;
        URL.revokeObjectURL(pg.url);
        pages[i] = { blob: blob, width: cv.width, height: cv.height,
                     pageW: pg.pageH, pageH: pg.pageW, url: URL.createObjectURL(blob) };
        renderPages();
      });
    });
  }
  function nextInQueue() {
    current = null; drawEditor(); updateAddState();
    if (!queue.length) { $('editor-wrap').hidden = true; return; }
    var file = queue.shift();
    loadImage(file).then(function (loaded) {
      var cv = toCanvas(loaded.img, 4096);
      URL.revokeObjectURL(loaded.url);
      current = { canvas: cv, quad: insetQuad(cv.width, cv.height), scale: 1 };
      $('editor-wrap').hidden = false;
      detect();
    }).catch(function () {
      msg('画像として読めませんでした（JPEGかPNGでお試しください）。次のファイルへ進みます。');
      nextInQueue();
    });
  }
  function saveBlob(blob, name) {
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
  }
  function savePdf() {
    Promise.all(pages.map(function (pg) {
      return pg.blob.arrayBuffer().then(function (buf) {
        return { jpeg: new Uint8Array(buf), width: pg.width, height: pg.height,
                 pageW: pg.pageW, pageH: pg.pageH };
      });
    })).then(function (list) {
      var pdf = C.buildPdf(list);
      var d = new Date(), pad = function (n) { return ('0' + n).slice(-2); };
      var name = 'scan-' + d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()) +
        '-' + pad(d.getHours()) + pad(d.getMinutes()) + '.pdf';
      saveBlob(new Blob([pdf], { type: 'application/pdf' }), name);
      msg('PDFを保存しました（' + pages.length + 'ページ）。');
    });
  }
  function savePng() {
    loadImage(pages[0].blob).then(function (loaded) {
      var cv = toCanvas(loaded.img, 100000);
      URL.revokeObjectURL(loaded.url);
      canvasToBlob(cv, 'image/png').then(function (blob) {
        saveBlob(blob, 'scan-page1.png');
        msg('1ページ目をPNGで保存しました（JPEGの画質のままのため、ファイルは大きくなります）。');
      });
    });
  }
  document.addEventListener('DOMContentLoaded', function () {
    if (window.matchMedia && window.matchMedia('(pointer:coarse)').matches) {
      var opt = document.querySelector('#dpi option[value="300"]');
      if (opt) opt.remove();
    }
    bindEditor(); renderPages();
    $('files').addEventListener('change', function () {
      var files = Array.prototype.slice.call(this.files);
      this.value = '';
      files.forEach(function (f) {
        if (f.size > MAX_FILE) msg('30MBを超えるファイルは扱えません: ' + f.name);
        else queue.push(f);
      });
      if (!current && queue.length) nextInQueue();
      else if (queue.length) msg(queue.length + '件を待ち行列に入れました。');
    });
    $('detect').addEventListener('click', detect);
    $('rotate').addEventListener('click', rotateCurrent);
    $('preview').addEventListener('click', preview);
    $('compare').addEventListener('input', applyCompare);
    $('add-page').addEventListener('click', addPage);
    $('save-pdf').addEventListener('click', savePdf);
    $('save-png').addEventListener('click', savePng);
    document.querySelectorAll('input[name="filter"]').forEach(function (el) {
      el.addEventListener('change', function () {
        $('row-mono').hidden = document.querySelector('input[name="filter"]:checked').value !== 'mono';
      });
    });
    window.addEventListener('beforeunload', function (ev) {
      if (pages.length) { ev.preventDefault(); ev.returnValue = ''; }
    });
  });
})();
