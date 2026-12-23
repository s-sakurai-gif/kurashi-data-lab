/* No.23 画面処理。画像はこの端末内だけで扱い、外へ送らない。
   PDF作成ライブラリ pdf-lib 1.17.1（MIT）は「PDFを作る」を押した時点で読み込む。 */
(function () {
  'use strict';
  var TOOL = 'poster-tile-print';
  var P = window.PosterTile;
  function $(id) { return document.getElementById(id); }
  function track(name, params) {
    try {
      window.dataLayer = window.dataLayer || [];
      var d = { event: name, tool: TOOL };
      for (var k in params) d[k] = params[k];
      window.dataLayer.push(d);
    } catch (e) {}
  }
  var errEl = $('err'), rEl = $('r');
  var img = null; // {bitmap, w, h, name, size}
  var cancelled = false;

  function isPhone() {
    return /iPhone|Android.*Mobile/.test(navigator.userAgent || '');
  }
  async function loadFile(file) {
    errEl.textContent = '';
    if (!file) return;
    if (file.size > 50 * 1024 * 1024) {
      errEl.textContent = 'ファイルが大きすぎます（50MBまで）。画像を小さくしてから選んでください';
      track('tool_error', { code: 'file_too_big' });
      return;
    }
    var bitmap = null;
    try {
      bitmap = await createImageBitmap(file, { imageOrientation: 'from-image' });
    } catch (e) {
      try {
        var url = URL.createObjectURL(file);
        var el = new Image();
        await new Promise(function (res, rej) {
          el.onload = res; el.onerror = rej; el.src = url;
        });
        if (el.decode) { try { await el.decode(); } catch (e2) {} }
        bitmap = el;
      } catch (e3) {
        errEl.textContent = '画像を読み込めませんでした。JPEG・PNG・WebPの画像を選んでください';
        track('tool_error', { code: 'decode' });
        return;
      }
    }
    var w = bitmap.naturalWidth || bitmap.width, h = bitmap.naturalHeight || bitmap.height;
    var limit = isPhone() ? 16000000 : 50000000;
    if (w * h > limit) {
      errEl.textContent = '画像の画素数が大きすぎます（' + w + '×' + h + '）。' +
        '長辺を小さくした画像で試してください';
      track('tool_error', { code: 'pixels' });
      return;
    }
    img = { bitmap: bitmap, w: w, h: h, name: file.name, size: file.size };
    var thumb = $('pt-thumb');
    thumb.width = 240; thumb.height = Math.max(1, Math.round(240 * h / w));
    thumb.getContext('2d').drawImage(bitmap, 0, 0, thumb.width, thumb.height);
    thumb.hidden = false;
    $('pt-fileinfo').textContent = file.name + '（' + w + '×' + h + 'px、' +
      (file.size / 1024 / 1024).toFixed(1) + 'MB）';
    update();
  }
  $('pt-file').addEventListener('change', function () { loadFile(this.files[0]); });
  var drop = $('pt-drop');
  ['dragover', 'dragleave', 'drop'].forEach(function (ev) {
    drop.addEventListener(ev, function (e) {
      e.preventDefault();
      drop.classList.toggle('pt-over', ev === 'dragover');
      if (ev === 'drop' && e.dataTransfer.files.length) loadFile(e.dataTransfer.files[0]);
    });
  });

  function settings(errors) {
    var s = {
      mode: document.querySelector('input[name=pt-mode]:checked').value,
      widthCm: parseFloat($('pt-width').value),
      finishPaper: $('pt-finish-paper').value,
      paper: $('pt-paper').value,
      orientation: $('pt-orientation').value,
      margin: parseFloat($('pt-margin').value),
      overlap: parseFloat($('pt-overlap').value),
      dpiCap: parseFloat($('pt-dpi').value),
      cutLine: $('pt-cutline').checked,
      marks: $('pt-marks').checked,
      pageNum: $('pt-pagenum').checked
    };
    if (s.mode === 'width' && !(s.widthCm >= 10 && s.widthCm <= 1000)) {
      errors.push('仕上がり幅は10〜1000cmで入れてください');
    }
    if (!(s.margin >= 4 && s.margin <= 20)) errors.push('プリンタ余白は4〜20mmで入れてください');
    if (!(s.overlap >= 5 && s.overlap <= 30)) errors.push('のりしろは5〜30mmで入れてください');
    return s;
  }
  function currentPlan(errors) {
    var s = settings(errors);
    if (!img || errors.length) return null;
    var f = P.finishSize(img.w, img.h, s.mode, s.widthCm, s.finishPaper);
    var plan = P.plan(f.W, f.H, s.paper, s.orientation, s.margin, s.overlap);
    return { s: s, f: f, plan: plan };
  }

  function drawPreview(cur) {
    var canvas = $('pt-preview'), ctx = canvas.getContext('2d');
    var scale = Math.min(800 / cur.f.W, 800 / cur.f.H);
    canvas.width = Math.max(1, Math.round(cur.f.W * scale));
    canvas.height = Math.max(1, Math.round(cur.f.H * scale));
    ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(img.bitmap, 0, 0, canvas.width, canvas.height);
    cur.plan.tiles.forEach(function (t) {
      var x = t.x0 * scale, y = t.y0 * scale, w = t.w * scale, h = t.h * scale;
      ctx.strokeStyle = 'rgba(200,40,40,0.9)'; ctx.lineWidth = 1.5;
      ctx.strokeRect(x, y, w, h);
      // のりしろ（右・下の重なり）を斜線で示す
      ctx.strokeStyle = 'rgba(200,40,40,0.35)'; ctx.lineWidth = 1;
      if (t.c < cur.plan.cols - 1) {
        for (var i = 0; i < h; i += 8) {
          ctx.beginPath();
          ctx.moveTo(x + w - cur.s.overlap * scale, y + i);
          ctx.lineTo(x + w, y + i + cur.s.overlap * scale);
          ctx.stroke();
        }
      }
      ctx.fillStyle = 'rgba(200,40,40,0.95)';
      ctx.font = 'bold ' + Math.max(12, Math.min(28, w / 4)) + 'px sans-serif';
      ctx.fillText(String(t.n), x + 6, y + Math.max(16, Math.min(32, h / 4)));
    });
    canvas.hidden = false;
  }

  function update() {
    if (!img) return;
    var errors = [], cur = currentPlan(errors);
    if (errors.length) { errEl.textContent = errors.join('。'); return; }
    errEl.textContent = '';
    var dpi = P.imageDpi(img.w, cur.f.W);
    var dpiOut = Math.min(cur.s.dpiCap, dpi);
    var est = P.pdfSizeEstimate(cur.plan.tiles, img.w, img.h, cur.f.W, cur.f.H, dpiOut);
    var orient = cur.plan.orientation === 'portrait' ? '縦向き' : '横向き';
    var html = '<p class="result">横' + cur.plan.cols + '枚 × 縦' + cur.plan.rows + '枚 ＝ ' +
      cur.plan.count + '枚（' + cur.s.paper + '・' + orient + '）</p>' +
      '<p>仕上がり 約' + (cur.f.W / 10).toFixed(1) + 'cm × 約' + (cur.f.H / 10).toFixed(1) +
      'cm。画像の解像度は約' + Math.round(dpi) + 'dpi（' + P.dpiClass(dpi) + '）。' +
      'PDFの大きさは目安で約' + (est / 1024 / 1024).toFixed(1) + 'MBです。</p>' +
      '<p>貼り合わせ後の寸法は約' + (cur.plan.joinedW / 10).toFixed(1) + 'cm × 約' +
      (cur.plan.joinedH / 10).toFixed(1) + 'cmです。のりしろを重ねて貼ると、' +
      '最後の列と段に余りが出る場合があります。余りは切り落としてください。</p>';
    if (cur.plan.count > P.MAX_TILES) {
      html += '<p class="pt-warn">枚数が多すぎます（上限' + P.MAX_TILES +
        '枚）。仕上がりを小さくするか、印刷用紙を大きくしてください。</p>';
    } else if (cur.plan.count > 40) {
      html += '<p class="pt-warn">枚数が多いため、PDF作成に時間がかかり、端末のメモリを多く使います。</p>';
    }
    rEl.innerHTML = html;
    drawPreview(cur);
    $('pt-make').disabled = cur.plan.count > P.MAX_TILES;
  }
  ['pt-width', 'pt-finish-paper', 'pt-paper', 'pt-orientation', 'pt-margin',
   'pt-overlap', 'pt-dpi', 'pt-cutline', 'pt-marks', 'pt-pagenum'].forEach(function (id) {
    $(id).addEventListener('change', update);
  });
  document.querySelectorAll('input[name=pt-mode]').forEach(function (r) {
    r.addEventListener('change', function () {
      $('pt-width-wrap').hidden = r.value !== 'width' || !r.checked;
      $('pt-paper-wrap').hidden = r.value !== 'paper' || !r.checked;
      update();
    });
  });

  function loadPdfLib() {
    if (window.PDFLib) return Promise.resolve(window.PDFLib);
    return new Promise(function (resolve, reject) {
      var sc = document.createElement('script');
      sc.src = 'vendor/pdf-lib-1.17.1/pdf-lib.min.js';
      sc.onload = function () { resolve(window.PDFLib); };
      sc.onerror = reject;
      document.head.appendChild(sc);
    });
  }
  function tileCanvas(cur, tile, dpiOut) {
    var px = P.tilePixels(tile, img.w, img.h, cur.f.W, cur.f.H, dpiOut);
    var c = document.createElement('canvas');
    c.width = px.tw; c.height = px.th;
    var ctx = c.getContext('2d');
    ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, px.tw, px.th);
    ctx.drawImage(img.bitmap, px.sx, px.sy, px.sw, px.sh, 0, 0, px.tw, px.th);
    return c;
  }
  function canvasJpeg(c) {
    return new Promise(function (resolve, reject) {
      c.toBlob(function (blob) {
        if (!blob) return reject(new Error('jpeg'));
        blob.arrayBuffer().then(resolve, reject);
      }, 'image/jpeg', 0.85);
    });
  }

  async function makePdf() {
    var errors = [], cur = currentPlan(errors);
    if (!cur) { errEl.textContent = errors.join('。') || '先に画像を選んでください'; return; }
    cancelled = false;
    $('pt-cancel').hidden = false;
    $('pt-make').disabled = true;
    var prog = $('pt-progress');
    try {
      var PDFLib = await loadPdfLib();
      var doc = await PDFLib.PDFDocument.create();
      var font = await doc.embedFont(PDFLib.StandardFonts.Helvetica);
      var dpiOut = Math.min(cur.s.dpiCap, P.imageDpi(img.w, cur.f.W));
      var marginPt = P.mmToPt(cur.s.margin);
      for (var i = 0; i < cur.plan.tiles.length; i++) {
        if (cancelled) throw new Error('cancelled');
        var tile = cur.plan.tiles[i];
        prog.textContent = (i + 1) + ' / ' + cur.plan.tiles.length + ' 枚を処理中…';
        var jpg = await doc.embedJpg(await canvasJpeg(tileCanvas(cur, tile, dpiOut)));
        var page = doc.addPage([P.mmToPt(cur.plan.paperW), P.mmToPt(cur.plan.paperH)]);
        var wPt = P.mmToPt(tile.w), hPt = P.mmToPt(tile.h);
        var pageH = P.mmToPt(cur.plan.paperH);
        page.drawImage(jpg, { x: marginPt, y: pageH - marginPt - hPt, width: wPt, height: hPt });
        var ink = PDFLib.rgb(0.75, 0.15, 0.15);
        if (cur.s.cutLine) {
          var L = P.mmToPt(5), x0 = marginPt, x1 = marginPt + wPt;
          var y1 = pageH - marginPt, y0 = y1 - hPt;
          [[x0, y1, 1, -1], [x1, y1, -1, -1], [x0, y0, 1, 1], [x1, y0, -1, 1]].forEach(function (c) {
            page.drawLine({ start: { x: c[0], y: c[1] }, end: { x: c[0] + c[2] * L, y: c[1] },
                            thickness: 0.5, color: ink });
            page.drawLine({ start: { x: c[0], y: c[1] }, end: { x: c[0], y: c[1] + c[3] * L },
                            thickness: 0.5, color: ink });
          });
        }
        if (cur.s.marks) {
          var dash = { thickness: 0.5, color: ink, dashArray: [3, 3] };
          if (tile.c < cur.plan.cols - 1) {
            var xm = marginPt + wPt - P.mmToPt(cur.s.overlap);
            page.drawLine(Object.assign({ start: { x: xm, y: pageH - marginPt },
              end: { x: xm, y: pageH - marginPt - hPt } }, dash));
          }
          if (tile.r < cur.plan.rows - 1) {
            var ym = pageH - marginPt - hPt + P.mmToPt(cur.s.overlap);
            page.drawLine(Object.assign({ start: { x: marginPt, y: ym },
              end: { x: marginPt + wPt, y: ym } }, dash));
          }
        }
        if (cur.s.pageNum) {
          page.drawText('R' + (tile.r + 1) + '-C' + (tile.c + 1) + ' ' + tile.n + '/' +
            cur.plan.count, { x: marginPt, y: P.mmToPt(2.5), size: 6, font: font, color: ink });
        }
        await new Promise(function (res) { setTimeout(res, 0); });
      }
      var bytes = await doc.save();
      var url = URL.createObjectURL(new Blob([bytes], { type: 'application/pdf' }));
      prog.innerHTML = '';
      var a = document.createElement('a');
      a.href = url; a.download = 'poster-tile.pdf';
      a.textContent = 'PDFを保存（' + cur.plan.count + 'ページ）';
      prog.appendChild(a);
      a.addEventListener('click', function () { track('tool_export', { kind: 'pdf' }); });
      track('tool_run', { ok: 1, paper: cur.s.paper,
        tiles_bucket: cur.plan.count <= 12 ? '1-12' : cur.plan.count <= 40 ? '13-40' : '41+' });
    } catch (e) {
      if (e && e.message === 'cancelled') {
        prog.textContent = '中止しました。作りかけのPDFは捨てました。';
        track('tool_error', { code: 'cancelled' });
      } else {
        prog.textContent = '';
        errEl.textContent = 'PDFを作れませんでした。印刷用の表示に切り替えます。';
        track('tool_error', { code: 'pdf' });
        showPrintFallback(cur);
      }
    } finally {
      $('pt-cancel').hidden = true;
      $('pt-make').disabled = false;
    }
  }
  $('pt-make').addEventListener('click', makePdf);
  $('pt-cancel').addEventListener('click', function () { cancelled = true; });

  // pdf-libが読めない場合の代替: 各枚を実寸(mm指定)で並べてブラウザ印刷
  function showPrintFallback(cur) {
    var dpiOut = Math.min(cur.s.dpiCap, P.imageDpi(img.w, cur.f.W));
    var box = $('pt-print');
    box.innerHTML = '<p>各枚を実寸で表示しています。ブラウザの印刷で「倍率100%（実際のサイズ）」' +
      'を選んで印刷してください。用紙は' + cur.s.paper + '、' +
      (cur.plan.orientation === 'portrait' ? '縦向き' : '横向き') + 'です。</p>';
    var style = document.createElement('style');
    style.textContent = '@media print { body * { visibility: hidden; } ' +
      '#pt-print, #pt-print * { visibility: visible; } ' +
      '#pt-print { position: absolute; left: 0; top: 0; } ' +
      '.pt-sheet { page-break-after: always; } } ' +
      '@page { size: ' + cur.s.paper + ' ' + cur.plan.orientation + '; margin: 0; }';
    document.head.appendChild(style);
    cur.plan.tiles.forEach(function (tile) {
      var sec = document.createElement('section');
      sec.className = 'pt-sheet';
      sec.style.width = cur.plan.paperW + 'mm';
      sec.style.height = cur.plan.paperH + 'mm';
      sec.style.position = 'relative';
      var c = tileCanvas(cur, tile, dpiOut);
      var im = document.createElement('img');
      im.src = c.toDataURL('image/jpeg', 0.85);
      im.style.position = 'absolute';
      im.style.left = cur.s.margin + 'mm'; im.style.top = cur.s.margin + 'mm';
      im.style.width = tile.w + 'mm'; im.style.height = tile.h + 'mm';
      sec.appendChild(im);
      box.appendChild(sec);
    });
    var btn = document.createElement('button');
    btn.type = 'button'; btn.textContent = '印刷する';
    btn.addEventListener('click', function () { window.print(); });
    box.appendChild(btn);
  }
})();
