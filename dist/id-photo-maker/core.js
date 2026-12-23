"use strict";
/* No.14 証明写真を自宅で作る: 切り出し・面付け・背景置換の純粋関数。
   縮小した実装: 人物の自動切り抜きAI（MediaPipe）は使わず、写真の四隅の色に
   近い部分を背景とみなして色を置き換える簡易方式。無地の背景の写真向け。
   頭頂・あご・中心は利用者がガイド線で合わせる（顔の自動検出はしない）。
   カメラ・マイク・位置情報は使わない（ファイル選択のみ）。 */
(function (root, factory) {
  var api = factory();
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.IdPhotoCore = api;
})(typeof self !== "undefined" ? self : this, function () {
  function clamp(v, lo, hi) { return Math.min(hi, Math.max(lo, v)); }
  function smoothstep(t) { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); }
  /* マスクの滑らか化（仕様14.5.2）: m=0.3→0, 0.5→0.5, 0.7→1 */
  function maskAlpha(m) { return smoothstep((m - 0.3) / 0.4); }
  function composeChannel(fg, bg, a) { return Math.round(a * fg + (1 - a) * bg); }
  function compose(fg, bg, a) {
    return [composeChannel(fg[0], bg[0], a),
            composeChannel(fg[1], bg[1], a),
            composeChannel(fg[2], bg[2], a)];
  }
  /* 背景色との距離から前景らしさ α を出す。dist は 0〜1 に正規化した色距離。
     tol 以下は背景（α=0）、tol+feather 以上は前景（α=1）、間は smoothstep。 */
  function keyAlpha(dist, tol, feather) {
    if (feather <= 0) return dist <= tol ? 0 : 1;
    return smoothstep((dist - tol) / feather);
  }
  function colorDist(p, q) {
    var dr = p[0] - q[0], dg = p[1] - q[1], db = p[2] - q[2];
    return Math.sqrt(dr * dr + dg * dg + db * db) / (255 * Math.sqrt(3));
  }
  function pxFromMm(mm, dpi) { return Math.round(mm / 25.4 * dpi); }

  /* 切り出し範囲（仕様14.5.4）。imgW/imgH を渡すと、はみ出し面積の割合も返す。 */
  function computeCrop(o) {
    var headRatio = clamp(o.headRatio, 0.60, 0.85);
    var topMarginRatio = o.topMarginRatio == null ? 0.09 : o.topMarginRatio;
    var h = o.yChin - o.yTop;
    var Hc = h / headRatio;
    var Wc = Hc * (o.W / o.H);
    var top = o.yTop - topMarginRatio * Hc;
    var left = o.cx - Wc / 2;
    var out = { h: h, Hc: Hc, Wc: Wc, top: top, left: left,
                right: left + Wc, bottom: top + Hc, headRatio: headRatio };
    if (o.imgW && o.imgH) {
      var ix = Math.max(0, Math.min(out.right, o.imgW) - Math.max(left, 0));
      var iy = Math.max(0, Math.min(out.bottom, o.imgH) - Math.max(top, 0));
      out.overflowRatio = 1 - (ix * iy) / (Wc * Hc);
    }
    return out;
  }

  /* 面付け（仕様14.5.5）: 余白3mm・すき間2mm、縦横で多い向き（同数なら縦置き）。 */
  function computeSheet(sheetW, sheetH, w, h, margin, gap) {
    var m = margin == null ? 3 : margin, g = gap == null ? 2 : gap;
    function fit(Ws, Hs) {
      return { cols: Math.max(0, Math.floor((Ws - 2 * m + g) / (w + g))),
               rows: Math.max(0, Math.floor((Hs - 2 * m + g) / (h + g))) };
    }
    var port = fit(sheetW, sheetH), land = fit(sheetH, sheetW);
    var useLand = land.cols * land.rows > port.cols * port.rows;
    var f = useLand ? land : port;
    var paperW = useLand ? sheetH : sheetW, paperH = useLand ? sheetW : sheetH;
    var totalW = f.cols ? f.cols * w + (f.cols - 1) * g : 0;
    var totalH = f.rows ? f.rows * h + (f.rows - 1) * g : 0;
    var x0 = (paperW - totalW) / 2, y0 = (paperH - totalH) / 2;
    var positions = [];
    for (var r = 0; r < f.rows; r++) {
      for (var c = 0; c < f.cols; c++) {
        positions.push({ x: x0 + c * (w + g), y: y0 + r * (h + g) });
      }
    }
    return { cols: f.cols, rows: f.rows, count: f.cols * f.rows,
             orientation: useLand ? "landscape" : "portrait",
             paperW: paperW, paperH: paperH, positions: positions };
  }

  var CRC_TABLE = null;
  function crc32(bytes) {
    if (!CRC_TABLE) {
      CRC_TABLE = [];
      for (var n = 0; n < 256; n++) {
        var c = n;
        for (var k = 0; k < 8; k++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
        CRC_TABLE[n] = c >>> 0;
      }
    }
    var crc = 0xFFFFFFFF;
    for (var i = 0; i < bytes.length; i++) crc = CRC_TABLE[(crc ^ bytes[i]) & 0xFF] ^ (crc >>> 8);
    return (crc ^ 0xFFFFFFFF) >>> 0;
  }
  function addPhys(png, dpi) {
    var ppm = Math.round(dpi / 0.0254);
    var chunk = new Uint8Array(21);
    var dv = new DataView(chunk.buffer);
    dv.setUint32(0, 9);
    chunk.set([0x70, 0x48, 0x59, 0x73], 4);
    dv.setUint32(8, ppm); dv.setUint32(12, ppm); chunk[16] = 1;
    dv.setUint32(17, crc32(chunk.subarray(4, 17)));
    var out = new Uint8Array(png.length + chunk.length);
    out.set(png.subarray(0, 33), 0);
    out.set(chunk, 33);
    out.set(png.subarray(33), 33 + chunk.length);
    return out;
  }

  return { clamp: clamp, smoothstep: smoothstep, maskAlpha: maskAlpha,
           compose: compose, keyAlpha: keyAlpha, colorDist: colorDist,
           pxFromMm: pxFromMm, computeCrop: computeCrop,
           computeSheet: computeSheet, crc32: crc32, addPhys: addPhys };
});
