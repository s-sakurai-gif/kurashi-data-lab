/* 書類スキャン: 計算部品（純粋関数）。外部ライブラリなし。
   四隅検出（大津の二値化＋最大連結成分）、射影変換、補正、PDF書き出し。
   画像データは {data:Uint8ClampedArray(RGBA), width, height} の形で扱う。 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.DocScanCore = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  function grayOf(r, g, b) { return Math.round(0.299 * r + 0.587 * g + 0.114 * b); }

  // 大津の二値化のしきい値。一様な画像では null。
  function otsuThreshold(hist, total) {
    var sum = 0, i;
    for (i = 0; i < 256; i++) sum += i * hist[i];
    var sumB = 0, wB = 0, best = -1, threshold = null;
    for (i = 0; i < 256; i++) {
      wB += hist[i];
      if (wB === 0) continue;
      var wF = total - wB;
      if (wF === 0) break;
      sumB += i * hist[i];
      var mB = sumB / wB, mF = (sum - sumB) / wF;
      var between = wB * wF * (mB - mF) * (mB - mF);
      if (between > best) { best = between; threshold = i; }
    }
    return best <= 0 ? null : threshold;
  }

  /* 四隅の自動検出。img は長辺320px程度に縮小済みの画像を想定。
     darkPaper: 紙が背景より暗い場合 true。
     戻り値: {tl,tr,br,bl}（img座標）または null（見つからない）。 */
  function detectCorners(img, darkPaper) {
    var w = img.width, h = img.height, data = img.data, n = w * h;
    var gray = new Uint8Array(n), hist = new Array(256).fill(0), i;
    for (i = 0; i < n; i++) {
      var g = grayOf(data[i * 4], data[i * 4 + 1], data[i * 4 + 2]);
      gray[i] = g; hist[g]++;
    }
    var t = otsuThreshold(hist, n);
    if (t === null) return null;
    var fg = new Uint8Array(n);
    for (i = 0; i < n; i++) fg[i] = darkPaper ? (gray[i] <= t ? 1 : 0) : (gray[i] > t ? 1 : 0);
    // 4近傍の連結成分（最大のもの）
    var label = new Int32Array(n).fill(-1), bestLabel = -1, bestSize = 0, cur = 0;
    var stack = [];
    for (i = 0; i < n; i++) {
      if (!fg[i] || label[i] >= 0) continue;
      var size = 0; stack.length = 0; stack.push(i); label[i] = cur;
      while (stack.length) {
        var p = stack.pop(); size++;
        var x = p % w, y = (p / w) | 0;
        if (x > 0 && fg[p - 1] && label[p - 1] < 0) { label[p - 1] = cur; stack.push(p - 1); }
        if (x < w - 1 && fg[p + 1] && label[p + 1] < 0) { label[p + 1] = cur; stack.push(p + 1); }
        if (y > 0 && fg[p - w] && label[p - w] < 0) { label[p - w] = cur; stack.push(p - w); }
        if (y < h - 1 && fg[p + w] && label[p + w] < 0) { label[p + w] = cur; stack.push(p + w); }
      }
      if (size > bestSize) { bestSize = size; bestLabel = cur; }
      cur++;
    }
    if (bestLabel < 0 || bestSize < n * 0.15 || bestSize > n * 0.98) return null;
    var tl = null, tr = null, br = null, bl = null;
    var minSum = 1e18, maxSum = -1e18, maxDiff = -1e18, minDiff = 1e18;
    for (i = 0; i < n; i++) {
      if (label[i] !== bestLabel) continue;
      var px = i % w, py = (i / w) | 0, s = px + py, d = px - py;
      if (s < minSum) { minSum = s; tl = { x: px, y: py }; }
      if (s > maxSum) { maxSum = s; br = { x: px, y: py }; }
      if (d > maxDiff) { maxDiff = d; tr = { x: px, y: py }; }
      if (d < minDiff) { minDiff = d; bl = { x: px, y: py }; }
    }
    return { tl: tl, tr: tr, br: br, bl: bl };
  }

  function cross(a, b, c) { // b-a と c-b の外積
    return (b.x - a.x) * (c.y - b.y) - (b.y - a.y) * (c.x - b.x);
  }
  function dist(a, b) { return Math.hypot(a.x - b.x, a.y - b.y); }
  function isConvexQuad(q) {
    var pts = [q.tl, q.tr, q.br, q.bl], sign = 0;
    for (var i = 0; i < 4; i++) {
      var c = cross(pts[i], pts[(i + 1) % 4], pts[(i + 2) % 4]);
      if (c === 0) return false;
      var s = c > 0 ? 1 : -1;
      if (sign === 0) sign = s; else if (s !== sign) return false;
    }
    return true;
  }
  function quadValid(q, longSide) {
    if (!isConvexQuad(q)) return false;
    var sides = [dist(q.tl, q.tr), dist(q.tr, q.br), dist(q.br, q.bl), dist(q.bl, q.tl)];
    return Math.min.apply(null, sides) >= longSide * 0.05;
  }
  function quadSize(q) {
    return { w: Math.max(dist(q.tl, q.tr), dist(q.bl, q.br)),
             h: Math.max(dist(q.tl, q.bl), dist(q.tr, q.br)) };
  }
  function a4Pixels(dpi, landscape) {
    var short = Math.round(210 / 25.4 * dpi), long = Math.round(297 / 25.4 * dpi);
    return landscape ? { w: long, h: short } : { w: short, h: long };
  }
  /* 出力サイズ。paper: 'a4'|'asis'|'auto', orient: 'auto'|'portrait'|'landscape' */
  function outputSize(q, paper, orient, dpi) {
    var s = quadSize(q);
    var landscape = orient === 'landscape' || (orient === 'auto' && s.w >= s.h);
    var useA4 = paper === 'a4' ||
      (paper === 'auto' && Math.abs(Math.max(s.w, s.h) / Math.min(s.w, s.h) - 1.414) <= 1.414 * 0.08);
    if (useA4) {
      var px = a4Pixels(dpi, landscape);
      return { w: px.w, h: px.h, isA4: true, landscape: landscape };
    }
    var w = Math.round(s.w), h = Math.round(s.h), long = Math.max(w, h);
    if (long > 3508) { var k = 3508 / long; w = Math.round(w * k); h = Math.round(h * k); }
    return { w: Math.max(w, 1), h: Math.max(h, 1), isA4: false, landscape: w >= h };
  }

  // 出力の四隅 (0,0)(w,0)(w,h)(0,h) を元画像の四隅へ写す射影行列（8未知数）
  function homography(w, h, q) {
    var src = [{ x: 0, y: 0 }, { x: w, y: 0 }, { x: w, y: h }, { x: 0, y: h }];
    var dst = [q.tl, q.tr, q.br, q.bl];
    var A = [], b = [], i;
    for (i = 0; i < 4; i++) {
      var u = src[i].x, v = src[i].y, x = dst[i].x, y = dst[i].y;
      A.push([u, v, 1, 0, 0, 0, -u * x, -v * x]); b.push(x);
      A.push([0, 0, 0, u, v, 1, -u * y, -v * y]); b.push(y);
    }
    // ガウスの消去法（部分ピボット選択）
    var n = 8;
    for (var col = 0; col < n; col++) {
      var piv = col;
      for (i = col + 1; i < n; i++) if (Math.abs(A[i][col]) > Math.abs(A[piv][col])) piv = i;
      if (Math.abs(A[piv][col]) < 1e-9) return null;
      var tmpA = A[col]; A[col] = A[piv]; A[piv] = tmpA;
      var tmpB = b[col]; b[col] = b[piv]; b[piv] = tmpB;
      for (i = col + 1; i < n; i++) {
        var f = A[i][col] / A[col][col];
        for (var j = col; j < n; j++) A[i][j] -= f * A[col][j];
        b[i] -= f * b[col];
      }
    }
    var x8 = new Array(n);
    for (i = n - 1; i >= 0; i--) {
      var sum = b[i];
      for (var k = i + 1; k < n; k++) sum -= A[i][k] * x8[k];
      x8[i] = sum / A[i][i];
    }
    return x8; // [h11,h12,h13,h21,h22,h23,h31,h32]
  }
  function mapPoint(H, u, v) {
    var den = H[6] * u + H[7] * v + 1;
    return { x: (H[0] * u + H[1] * v + H[2]) / den,
             y: (H[3] * u + H[4] * v + H[5]) / den };
  }
  function warp(img, q, outW, outH) {
    var H = homography(outW, outH, q);
    if (!H) return null;
    var out = new Uint8ClampedArray(outW * outH * 4);
    var sw = img.width, sh = img.height, sd = img.data;
    for (var v = 0; v < outH; v++) {
      for (var u = 0; u < outW; u++) {
        var p = mapPoint(H, u + 0.5, v + 0.5);
        var x = Math.min(Math.max(p.x, 0), sw - 1), y = Math.min(Math.max(p.y, 0), sh - 1);
        var x0 = Math.floor(x), y0 = Math.floor(y);
        var x1 = Math.min(x0 + 1, sw - 1), y1 = Math.min(y0 + 1, sh - 1);
        var fx = x - x0, fy = y - y0, o = (v * outW + u) * 4;
        for (var c = 0; c < 3; c++) {
          var top = sd[(y0 * sw + x0) * 4 + c] * (1 - fx) + sd[(y0 * sw + x1) * 4 + c] * fx;
          var bot = sd[(y1 * sw + x0) * 4 + c] * (1 - fx) + sd[(y1 * sw + x1) * 4 + c] * fx;
          out[o + c] = top * (1 - fy) + bot * fy;
        }
        out[o + 3] = 255;
      }
    }
    return { data: out, width: outW, height: outH };
  }

  // 積分画像による箱型平均（1チャンネル分）
  function boxMean(channel, w, h, r) {
    var integral = new Float64Array((w + 1) * (h + 1)), x, y;
    for (y = 0; y < h; y++) {
      var rowSum = 0;
      for (x = 0; x < w; x++) {
        rowSum += channel[y * w + x];
        integral[(y + 1) * (w + 1) + x + 1] = integral[y * (w + 1) + x + 1] + rowSum;
      }
    }
    var out = new Float64Array(w * h);
    for (y = 0; y < h; y++) {
      var y0 = Math.max(0, y - r), y1 = Math.min(h - 1, y + r);
      for (x = 0; x < w; x++) {
        var x0 = Math.max(0, x - r), x1 = Math.min(w - 1, x + r);
        var s = integral[(y1 + 1) * (w + 1) + x1 + 1] - integral[y0 * (w + 1) + x1 + 1]
              - integral[(y1 + 1) * (w + 1) + x0] + integral[y0 * (w + 1) + x0];
        out[y * w + x] = s / ((x1 - x0 + 1) * (y1 - y0 + 1));
      }
    }
    return out;
  }
  function crispValue(v, bg) {
    var v1 = Math.min(255, 255 * v / Math.max(bg, 1));
    return Math.round(Math.min(255, Math.max(0, (v1 - 40) * 255 / 195)));
  }
  /* filter: 'color'|'crisp'|'mono'|'gray'。monoStrength は白黒の強さ%（既定10）。 */
  function applyFilter(img, filter, monoStrength) {
    if (filter === 'color') return img;
    var w = img.width, h = img.height, n = w * h, data = img.data;
    var out = new Uint8ClampedArray(data.length), i, c;
    if (filter === 'gray' || filter === 'mono') {
      var gray = new Uint8Array(n);
      for (i = 0; i < n; i++) gray[i] = grayOf(data[i * 4], data[i * 4 + 1], data[i * 4 + 2]);
      if (filter === 'gray') {
        for (i = 0; i < n; i++) { out[i * 4] = out[i * 4 + 1] = out[i * 4 + 2] = gray[i]; out[i * 4 + 3] = 255; }
      } else {
        var r = Math.max(1, Math.round(Math.min(w, h) / 16));
        var mean = boxMean(gray, w, h, r), k = 1 - (monoStrength == null ? 10 : monoStrength) / 100;
        for (i = 0; i < n; i++) {
          var v = gray[i] < mean[i] * k ? 0 : 255;
          out[i * 4] = out[i * 4 + 1] = out[i * 4 + 2] = v; out[i * 4 + 3] = 255;
        }
      }
      return { data: out, width: w, height: h };
    }
    // crisp: チャンネルごとに背景平均で割り、コントラストを伸ばす
    var radius = Math.max(1, Math.round(Math.max(w, h) / 24));
    for (c = 0; c < 3; c++) {
      var channel = new Uint8Array(n);
      for (i = 0; i < n; i++) channel[i] = data[i * 4 + c];
      var bg = boxMean(channel, w, h, radius);
      for (i = 0; i < n; i++) out[i * 4 + c] = crispValue(channel[i], bg[i]);
    }
    for (i = 0; i < n; i++) out[i * 4 + 3] = 255;
    return { data: out, width: w, height: h };
  }

  /* PDF書き出し（自前）。pages: [{jpeg:Uint8Array, width, height, pageW, pageH}]
     pageW/pageH はポイント。戻り値は Uint8Array。 */
  function buildPdf(pages) {
    var enc = new TextEncoder();
    var chunks = [], offsets = {}, pos = 0;
    function push(bytes) { chunks.push(bytes); pos += bytes.length; }
    function pushStr(s) { push(enc.encode(s)); }
    function obj(id, body) {
      offsets[id] = pos;
      pushStr(id + ' 0 obj\n');
      if (typeof body === 'string') pushStr(body);
      else body();
      pushStr('\nendobj\n');
    }
    pushStr('%PDF-1.4\n%');
    push(new Uint8Array([0xe2, 0xe3, 0xcf, 0xd3]));
    pushStr('\n');
    var kids = pages.map(function (_, i) { return (3 + 3 * i) + ' 0 R'; }).join(' ');
    obj(1, '<< /Type /Catalog /Pages 2 0 R >>');
    obj(2, '<< /Type /Pages /Kids [' + kids + '] /Count ' + pages.length + ' >>');
    pages.forEach(function (pg, i) {
      var pageId = 3 + 3 * i, contentId = 4 + 3 * i, imageId = 5 + 3 * i;
      var W = pg.pageW.toFixed(2), H = pg.pageH.toFixed(2);
      obj(pageId, '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ' + W + ' ' + H + '] ' +
        '/Resources << /XObject << /Im0 ' + imageId + ' 0 R >> >> /Contents ' + contentId + ' 0 R >>');
      var content = 'q ' + W + ' 0 0 ' + H + ' 0 0 cm /Im0 Do Q';
      obj(contentId, function () {
        pushStr('<< /Length ' + content.length + ' >>\nstream\n' + content + '\nendstream');
      });
      obj(imageId, function () {
        pushStr('<< /Type /XObject /Subtype /Image /Width ' + pg.width + ' /Height ' + pg.height +
          ' /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ' +
          pg.jpeg.length + ' >>\nstream\n');
        push(pg.jpeg);
        pushStr('\nendstream');
      });
    });
    var xrefPos = pos, count = 3 * pages.length + 3;
    pushStr('xref\n0 ' + count + '\n');
    pushStr('0000000000 65535 f \n');
    for (var id = 1; id < count; id++) {
      pushStr(String(offsets[id]).padStart(10, '0') + ' 00000 n \n');
    }
    pushStr('trailer << /Size ' + count + ' /Root 1 0 R >>\nstartxref\n' + xrefPos + '\n%%EOF\n');
    var total = chunks.reduce(function (a, c) { return a + c.length; }, 0);
    var out = new Uint8Array(total), at = 0;
    chunks.forEach(function (c) { out.set(c, at); at += c.length; });
    return out;
  }
  function pagePoints(size, dpi) {
    if (size.isA4) return size.landscape ? { w: 841.89, h: 595.28 } : { w: 595.28, h: 841.89 };
    return { w: size.w / dpi * 72, h: size.h / dpi * 72 };
  }
  return { grayOf: grayOf, otsuThreshold: otsuThreshold, detectCorners: detectCorners,
           isConvexQuad: isConvexQuad, quadValid: quadValid, quadSize: quadSize,
           a4Pixels: a4Pixels, outputSize: outputSize, homography: homography,
           mapPoint: mapPoint, warp: warp, boxMean: boxMean, crispValue: crispValue,
           applyFilter: applyFilter, buildPdf: buildPdf, pagePoints: pagePoints };
});
