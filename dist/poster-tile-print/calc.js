/* No.23 画像を大きく拡大してA4で分割印刷: 計算部品（純粋関数）。単位はmm。
   用紙寸法はJISの定義値として使う（原文は未確認。SOURCES.md参照）。 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.PosterTile = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  var PRINT_PAPERS = { // 印刷用紙（縦向き 幅×高さ mm）
    A4: [210, 297], A3: [297, 420], B5: [182, 257], B4: [257, 364]
  };
  var FINISH_PAPERS = { // 仕上がり用紙（縦向き 幅×高さ mm）
    A3: [297, 420], A2: [420, 594], A1: [594, 841], A0: [841, 1189],
    B3: [364, 515], B2: [515, 728], B1: [728, 1030], B0: [1030, 1456]
  };
  var MAX_TILES = 100;

  // 仕上がり寸法。mode 'width': 幅cm指定 / 'paper': 用紙に収める
  function finishSize(imgW, imgH, mode, widthCm, paperName) {
    if (mode === 'width') {
      var W = widthCm * 10;
      return { W: W, H: W * imgH / imgW };
    }
    var p = FINISH_PAPERS[paperName];
    var pw = p[0], ph = p[1];
    if (imgW > imgH) { pw = p[1]; ph = p[0]; } // 画像の向きに用紙を合わせる
    var scale = Math.min(pw / imgW, ph / imgH);
    return { W: imgW * scale, H: imgH * scale };
  }

  function tileCount(size, printable, overlap) {
    if (size <= printable + 1e-9) return 1;
    return 1 + Math.ceil((size - printable) / (printable - overlap) - 1e-9);
  }
  // 向きを固定した分割。orientation 'portrait'|'landscape'
  function planOrientation(W, H, paperName, orientation, margin, overlap) {
    var p = PRINT_PAPERS[paperName];
    var paperW = orientation === 'portrait' ? p[0] : p[1];
    var paperH = orientation === 'portrait' ? p[1] : p[0];
    var pw = paperW - 2 * margin, ph = paperH - 2 * margin;
    var cols = tileCount(W, pw, overlap), rows = tileCount(H, ph, overlap);
    var tiles = [];
    for (var r = 0; r < rows; r++) {
      for (var c = 0; c < cols; c++) {
        var x0 = c * (pw - overlap), y0 = r * (ph - overlap);
        tiles.push({ r: r, c: c, n: r * cols + c + 1, x0: x0, y0: y0,
                     w: Math.min(pw, W - x0), h: Math.min(ph, H - y0) });
      }
    }
    // 貼り合わせ後の寸法と余り（最後の列・段のはみ出し）
    var joinedW = (cols - 1) * (pw - overlap) + Math.min(pw, W - (cols - 1) * (pw - overlap));
    var joinedH = (rows - 1) * (ph - overlap) + Math.min(ph, H - (rows - 1) * (ph - overlap));
    return { orientation: orientation, paperW: paperW, paperH: paperH, pw: pw, ph: ph,
             cols: cols, rows: rows, count: cols * rows, tiles: tiles,
             waste: cols * rows * pw * ph - W * H,
             joinedW: joinedW, joinedH: joinedH };
  }
  // 自動向き: 枚数が少ない方、同数なら無駄面積が小さい方、それも同じなら縦
  function plan(W, H, paperName, orientation, margin, overlap) {
    if (orientation !== 'auto') return planOrientation(W, H, paperName, orientation, margin, overlap);
    var port = planOrientation(W, H, paperName, 'portrait', margin, overlap);
    var land = planOrientation(W, H, paperName, 'landscape', margin, overlap);
    if (land.count < port.count) return land;
    if (land.count === port.count && land.waste < port.waste - 1e-9) return land;
    return port;
  }

  function imageDpi(imgW, finishWmm) { return imgW / (finishWmm / 25.4); }
  function dpiClass(dpi) {
    if (dpi >= 150) return '良好';
    if (dpi >= 100) return '実用的';
    if (dpi >= 72) return '近くで見ると粗い';
    return 'かなり粗い';
  }
  // 1枚分の切り出し範囲（画像ピクセル）と出力ピクセル
  function tilePixels(tile, imgW, imgH, W, H, dpiOut) {
    return {
      sx: tile.x0 * imgW / W, sy: tile.y0 * imgH / H,
      sw: tile.w * imgW / W, sh: tile.h * imgH / H,
      tw: Math.max(1, Math.round(tile.w / 25.4 * dpiOut)),
      th: Math.max(1, Math.round(tile.h / 25.4 * dpiOut))
    };
  }
  // PDF大きさの目安（バイト）。係数0.3は未計測の経験値
  function pdfSizeEstimate(tiles, imgW, imgH, W, H, dpiOut) {
    var px = 0;
    tiles.forEach(function (t) {
      var p = tilePixels(t, imgW, imgH, W, H, dpiOut);
      px += p.tw * p.th;
    });
    return px * 0.3;
  }
  function mmToPt(mm) { return mm * 72 / 25.4; }

  return { PRINT_PAPERS: PRINT_PAPERS, FINISH_PAPERS: FINISH_PAPERS, MAX_TILES: MAX_TILES,
           finishSize: finishSize, tileCount: tileCount, planOrientation: planOrientation,
           plan: plan, imageDpi: imageDpi, dpiClass: dpiClass,
           tilePixels: tilePixels, pdfSizeEstimate: pdfSizeEstimate, mmToPt: mmToPt };
});
