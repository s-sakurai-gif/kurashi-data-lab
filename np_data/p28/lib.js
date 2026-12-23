"use strict";
/* No.28 アイロンビーズ図案 純粋関数。外部ライブラリなし（PDFも自前生成）。 */
(function (root) {
  function hexToRgb(hex) {
    var m = /^#?([0-9a-f]{6})$/i.exec(String(hex).trim());
    if (!m) return null;
    var n = parseInt(m[1], 16);
    return [n >> 16 & 255, n >> 8 & 255, n & 255];
  }
  function srgbToLab(r, g, b) {
    function lin(c) { c = c / 255; return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); }
    var R = lin(r), G = lin(g), B = lin(b);
    var X = 0.4124564 * R + 0.3575761 * G + 0.1804375 * B;
    var Y = 0.2126729 * R + 0.7151522 * G + 0.0721750 * B;
    var Z = 0.0193339 * R + 0.1191920 * G + 0.9503041 * B;
    function f(t) { return t > 216 / 24389 ? Math.cbrt(t) : (24389 / 27 * t + 16) / 116; }
    var fx = f(X / 0.95047), fy = f(Y / 1.0), fz = f(Z / 1.08883);
    return [116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)];
  }
  function deltaE(a, b) {
    var d0 = a[0] - b[0], d1 = a[1] - b[1], d2 = a[2] - b[2];
    return Math.sqrt(d0 * d0 + d1 * d1 + d2 * d2);
  }
  function mulberry32(seed) {
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6d2b79f5) >>> 0;
      var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  // points: Lab配列。k-means++（固定シード）+ 最大20回
  function kmeans(points, k, seed) {
    if (!points.length || k < 1) return [];
    k = Math.min(k, points.length);
    var rnd = mulberry32(seed == null ? 0x1234 : seed);
    var centers = [points[Math.floor(rnd() * points.length)].slice()];
    while (centers.length < k) {
      var dists = points.map(function (p) {
        return Math.min.apply(null, centers.map(function (c) { var d = deltaE(p, c); return d * d; }));
      });
      var total = dists.reduce(function (a, b) { return a + b; }, 0);
      if (total === 0) break;
      var pick = rnd() * total, idx = 0;
      while (idx < dists.length - 1 && (pick -= dists[idx]) > 0) idx++;
      centers.push(points[idx].slice());
    }
    var assign = points.map(function () { return -1; });
    for (var iter = 0; iter < 20; iter++) {
      var changed = false;
      points.forEach(function (p, i) {
        var best = 0, bd = Infinity;
        centers.forEach(function (c, ci) { var d = deltaE(p, c); if (d < bd) { bd = d; best = ci; } });
        if (assign[i] !== best) { assign[i] = best; changed = true; }
      });
      var sums = centers.map(function () { return [0, 0, 0, 0]; });
      points.forEach(function (p, i) {
        var s = sums[assign[i]]; s[0] += p[0]; s[1] += p[1]; s[2] += p[2]; s[3]++;
      });
      centers = centers.map(function (c, ci) {
        var s = sums[ci];
        return s[3] ? [s[0] / s[3], s[1] / s[3], s[2] / s[3]] : c;
      });
      if (!changed) break;
    }
    return centers;
  }
  var SYMBOLS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789";
  // cells: [{r,g,b,a}] 長さ cols*rows。a<128 は背景。
  // palette: [{id,name,hex}]。戻り値 {grid:[palette添字 or -1], used:[{palette, symbol, count}], background}
  function assignCells(cells, palette, maxColors) {
    var palLab = palette.map(function (p) { var rgb = hexToRgb(p.hex); return srgbToLab(rgb[0], rgb[1], rgb[2]); });
    var fg = [], fgIdx = [];
    cells.forEach(function (c, i) {
      if (c.a >= 128) { fg.push(srgbToLab(c.r, c.g, c.b)); fgIdx.push(i); }
    });
    var grid = cells.map(function () { return -1; });
    if (!fg.length) return { grid: grid, used: [], background: cells.length };
    var distinct = {};
    fg.forEach(function (p) { distinct[p.map(function (v) { return v.toFixed(3); }).join(",")] = 1; });
    var k = Math.min(maxColors, Object.keys(distinct).length, palette.length);
    var centers = kmeans(fg, k);
    var chosen = [];
    centers.forEach(function (c) {
      var best = 0, bd = Infinity;
      palLab.forEach(function (pl, pi) { var d = deltaE(c, pl); if (d < bd) { bd = d; best = pi; } });
      if (chosen.indexOf(best) < 0) chosen.push(best);
    });
    var counts = {};
    fg.forEach(function (p, j) {
      var best = chosen[0], bd = Infinity;
      chosen.forEach(function (pi) { var d = deltaE(p, palLab[pi]); if (d < bd) { bd = d; best = pi; } });
      grid[fgIdx[j]] = best;
      counts[best] = (counts[best] || 0) + 1;
    });
    var used = Object.keys(counts).map(Number)
      .sort(function (a, b) { return counts[b] - counts[a] || a - b; })
      .map(function (pi, i) {
        return { paletteIndex: pi, symbol: SYMBOLS[i % SYMBOLS.length], count: counts[pi] };
      });
    return { grid: grid, used: used, background: cells.length - fg.length };
  }
  function withSpare(count, sparePct) {
    return Math.floor((count * (100 + sparePct) + 99) / 100);
  }
  function buildCsv(used, palette, sparePct) {
    function cell(s) { s = String(s); return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; }
    var lines = ["記号,色名,HEX,個数,予備込み個数"];
    used.forEach(function (u) {
      var p = palette[u.paletteIndex];
      lines.push([u.symbol, p.name, p.hex, u.count, withSpare(u.count, sparePct)].map(cell).join(","));
    });
    return "\ufeff" + lines.join("\r\n") + "\r\n";
  }
  // --- 最小PDF生成（JPEG画像を1ページに1枚貼る） ---
  function makePdf(pages) { // pages: [{jpeg:Uint8Array, imgW, imgH, pageW, pageH}]
    var enc = new TextEncoder(), chunks = [], offsets = [], pos = 0;
    function push(x) { var b = typeof x === "string" ? enc.encode(x) : x; chunks.push(b); pos += b.length; }
    function obj(num, bodyFn) { offsets[num] = pos; push(num + " 0 obj\n"); bodyFn(); push("\nendobj\n"); }
    push("%PDF-1.4\n%\xe2\xe3\xcf\xd3\n");
    var n = pages.length, pageNums = [], contentNums = [], imageNums = [];
    for (var i = 0; i < n; i++) {
      pageNums.push(3 + i * 3); contentNums.push(4 + i * 3); imageNums.push(5 + i * 3);
    }
    obj(1, function () { push("<< /Type /Catalog /Pages 2 0 R >>"); });
    obj(2, function () {
      push("<< /Type /Pages /Kids [" + pageNums.map(function (p) { return p + " 0 R"; }).join(" ") +
        "] /Count " + n + " >>");
    });
    pages.forEach(function (pg, i) {
      obj(pageNums[i], function () {
        push("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 " + pg.pageW + " " + pg.pageH +
          "] /Resources << /XObject << /Im" + i + " " + imageNums[i] +
          " 0 R >> >> /Contents " + contentNums[i] + " 0 R >>");
      });
      var content = "q " + pg.pageW + " 0 0 " + pg.pageH + " 0 0 cm /Im" + i + " Do Q";
      obj(contentNums[i], function () {
        push("<< /Length " + content.length + " >>\nstream\n" + content + "\nendstream");
      });
      obj(imageNums[i], function () {
        push("<< /Type /XObject /Subtype /Image /Width " + pg.imgW + " /Height " + pg.imgH +
          " /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length " +
          pg.jpeg.length + " >>\nstream\n");
        push(pg.jpeg);
        push("\nendstream");
      });
    });
    var xrefPos = pos, total = 3 + n * 3;
    var xref = "xref\n0 " + total + "\n0000000000 65535 f \n";
    for (var j = 1; j < total; j++) {
      xref += String(offsets[j]).padStart(10, "0") + " 00000 n \n";
    }
    push(xref + "trailer\n<< /Size " + total + " /Root 1 0 R >>\nstartxref\n" + xrefPos + "\n%%EOF\n");
    var out = new Uint8Array(pos), p = 0;
    chunks.forEach(function (c) { out.set(c, p); p += c.length; });
    return out;
  }
  var api = { hexToRgb: hexToRgb, srgbToLab: srgbToLab, deltaE: deltaE, kmeans: kmeans,
    assignCells: assignCells, withSpare: withSpare, buildCsv: buildCsv, makePdf: makePdf,
    mulberry32: mulberry32 };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.BeadLib = api;
})(typeof window !== "undefined" ? window : globalThis);
