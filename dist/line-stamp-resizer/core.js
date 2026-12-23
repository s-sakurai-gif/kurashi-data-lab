/* LINEスタンプ画像 規格チェック＆一括変換: 画面に依存しない部品。
   規格の数値は SPEC の1か所だけ（改定時はここと SPEC_CHECKED だけ直す）。 */
(function (root) {
  'use strict';

  // 規格の確認日（画面にも出す）。出典: LINE Creators Market 制作ガイドライン（スタンプ）
  var SPEC_CHECKED = '2026-12-24';
  var SPEC = {
    body: { w: 370, h: 320 },      // 最大サイズ。このツールは常にこの大きさの透明キャンバスの中央に置く
    main: { w: 240, h: 240 },
    tab: { w: 96, h: 74 },
    counts: [8, 16, 24, 32, 40],   // 本体の許容枚数
    margin: 10,                    // 原文は「10pxぐらい」。本体・メインは外枠との間に10pxを確保
    maxBytes: 1048576,             // 1枚あたり 1MB
    zipMaxBytes: 60 * 1024 * 1024, // ZIP 60MB
    dpiPxPerM: 2835,               // 72dpi ÷ 0.0254 ≒ 2834.6 → 2835
    maxInputBytes: 10 * 1024 * 1024,
    maxFiles: 42,                  // 本体40 + メイン1 + タブ1
    maxSide: 8000                  // これより大きい辺は縮小して読み込む
  };

  // ---- CRC32 ----
  var CRC_TABLE = (function () {
    var t = new Uint32Array(256);
    for (var n = 0; n < 256; n++) {
      var c = n;
      for (var k = 0; k < 8; k++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
      t[n] = c >>> 0;
    }
    return t;
  })();
  function crc32(bytes, start, end) {
    var c = 0xFFFFFFFF;
    for (var i = start || 0, e = end === undefined ? bytes.length : end; i < e; i++) {
      c = CRC_TABLE[(c ^ bytes[i]) & 0xFF] ^ (c >>> 8);
    }
    return (c ^ 0xFFFFFFFF) >>> 0;
  }

  // ---- 寸法の決定 ----
  // kind: 'body' | 'main' | 'tab'。iw, ih: 内容（トリミング後）の幅・高さ。
  function layout(kind, iw, ih, o) {
    o = o || {};
    var W, H, aw, ah, m;
    if (kind === 'body') { W = SPEC.body.w; H = SPEC.body.h; m = SPEC.margin; }
    else if (kind === 'main') { W = SPEC.main.w; H = SPEC.main.h; m = SPEC.margin; }
    else { W = SPEC.tab.w; H = SPEC.tab.h; m = clampInt(o.tabMargin, 0, 10, 4); }
    aw = W - 2 * m; ah = H - 2 * m;
    var raw = Math.min(aw / iw, ah / ih);
    var s = o.allowUpscale ? raw : Math.min(raw, 1);
    var dw = Math.max(1, Math.round(iw * s));
    var dh = Math.max(1, Math.round(ih * s));
    return {
      W: W, H: H, aw: aw, ah: ah, s: s, dw: dw, dh: dh,
      x: Math.floor((W - dw) / 2), y: Math.floor((H - dh) / 2),
      needUpscale: raw > 1
    };
  }
  function clampInt(v, lo, hi, dflt) {
    v = parseInt(v, 10);
    if (isNaN(v)) return dflt;
    return Math.min(hi, Math.max(lo, v));
  }

  // ---- 画素の処理（data は RGBA の Uint8ClampedArray / Uint8Array） ----
  function trimBox(data, w, h, thr) {
    var minX = w, minY = h, maxX = -1, maxY = -1;
    for (var y = 0; y < h; y++) {
      var row = y * w * 4;
      for (var x = 0; x < w; x++) {
        if (data[row + x * 4 + 3] > thr) {
          if (x < minX) minX = x;
          if (x > maxX) maxX = x;
          if (y < minY) minY = y;
          if (y > maxY) maxY = y;
        }
      }
    }
    if (maxX < 0) return null;
    return { x: minX, y: minY, w: maxX - minX + 1, h: maxY - minY + 1 };
  }
  function hasTransparency(data) {
    for (var i = 3; i < data.length; i += 4) if (data[i] < 255) return true;
    return false;
  }
  // 四隅4画素の平均色を背景色とし、外周から4近傍で塗りつぶして透明にする。内側の閉じた同色は残す。
  // 戻り値: 新たに透明にした画素数（背景色を決められないときは 0）
  function removeBackground(data, w, h, tol) {
    var corners = [0, w - 1, (h - 1) * w, (h - 1) * w + w - 1];
    var r = 0, g = 0, b = 0, n = 0;
    corners.forEach(function (p) {
      if (data[p * 4 + 3] > 0) { r += data[p * 4]; g += data[p * 4 + 1]; b += data[p * 4 + 2]; n++; }
    });
    if (!n) return 0;
    r /= n; g /= n; b /= n;
    var t2 = tol * tol;
    function match(p) {
      var i = p * 4;
      if (data[i + 3] === 0) return true;
      var dr = data[i] - r, dg = data[i + 1] - g, db = data[i + 2] - b;
      return dr * dr + dg * dg + db * db <= t2;
    }
    var total = w * h;
    var seen = new Uint8Array(total);
    var stack = new Int32Array(total);
    var sp = 0;
    function push(p) { if (!seen[p] && match(p)) { seen[p] = 1; stack[sp++] = p; } }
    var x, y;
    for (x = 0; x < w; x++) { push(x); push((h - 1) * w + x); }
    for (y = 0; y < h; y++) { push(y * w); push(y * w + w - 1); }
    var removed = 0;
    while (sp > 0) {
      var p = stack[--sp];
      var i = p * 4;
      if (data[i + 3] !== 0) { data[i + 3] = 0; removed++; }
      x = p % w; y = (p - x) / w;
      if (x > 0) push(p - 1);
      if (x < w - 1) push(p + 1);
      if (y > 0) push(p - w);
      if (y < h - 1) push(p + w);
    }
    return removed;
  }

  // ---- 役割・並び・枚数 ----
  function guessRole(name) {
    var n = String(name).toLowerCase();
    // 区切り文字で挟まれた語（末尾の数字は可）だけを見る。domain / stable / table は対象外
    var base = n.replace(/\.[^.]*$/, '');
    if (/(^|[^a-z0-9])main\d*($|[^a-z0-9])/.test(base)) return 'main';
    if (/(^|[^a-z0-9])tab\d*($|[^a-z0-9])/.test(base)) return 'tab';
    return 'body';
  }
  function naturalCompare(a, b) { return String(a).localeCompare(String(b), undefined, { numeric: true }); }
  // n 以上で最小の許容枚数。40を超えるときは null
  function suggestCount(n) {
    for (var i = 0; i < SPEC.counts.length; i++) if (SPEC.counts[i] >= n) return SPEC.counts[i];
    return null;
  }
  function isAllowedCount(n) { return SPEC.counts.indexOf(n) >= 0; }
  function countBand(n) { return n <= 8 ? '1-8' : (n <= 24 ? '9-24' : '25-42'); }
  function sizeNg(bytes) { return bytes > SPEC.maxBytes; }

  // ---- PNG: pHYs の挿入と、チャンクの読み出し ----
  function u32(b, o) { return ((b[o] << 24) | (b[o + 1] << 16) | (b[o + 2] << 8) | b[o + 3]) >>> 0; }
  function parsePngChunks(b) {
    var out = [], o = 8;
    while (o + 12 <= b.length) {
      var len = u32(b, o);
      var type = String.fromCharCode(b[o + 4], b[o + 5], b[o + 6], b[o + 7]);
      var crc = u32(b, o + 8 + len);
      out.push({ type: type, length: len, offset: o, crcOk: crc32(b, o + 4, o + 8 + len) === crc });
      o += 12 + len;
    }
    return out;
  }
  // 最初の IDAT の直前に pHYs（X=Y=2835 px/m, 単位=1）をちょうど1つ入れる。既存の pHYs は取り除く。
  function insertPhys(png) {
    var chunks = parsePngChunks(png);
    var idat = -1;
    for (var i = 0; i < chunks.length; i++) if (chunks[i].type === 'IDAT') { idat = i; break; }
    if (idat < 0) return png;
    var parts = [png.subarray(0, 8)];
    for (var j = 0; j < chunks.length; j++) {
      var c = chunks[j];
      if (j === idat) parts.push(physChunk());
      if (c.type === 'pHYs') continue;
      parts.push(png.subarray(c.offset, c.offset + 12 + c.length));
    }
    return concat(parts);
  }
  function physChunk() {
    var c = new Uint8Array(21);
    var dv = new DataView(c.buffer);
    dv.setUint32(0, 9);
    c[4] = 0x70; c[5] = 0x48; c[6] = 0x59; c[7] = 0x73; // pHYs
    dv.setUint32(8, SPEC.dpiPxPerM);
    dv.setUint32(12, SPEC.dpiPxPerM);
    c[16] = 1;
    dv.setUint32(17, crc32(c, 4, 17));
    return c;
  }
  function concat(parts) {
    var n = 0, i;
    for (i = 0; i < parts.length; i++) n += parts[i].length;
    var out = new Uint8Array(n), o = 0;
    for (i = 0; i < parts.length; i++) { out.set(parts[i], o); o += parts[i].length; }
    return out;
  }

  // ---- ZIP（無圧縮・store）。PNGは圧縮済みなので圧縮しない ----
  function zipStore(files) {
    var parts = [], central = [], offset = 0;
    var enc = function (s) { var a = new Uint8Array(s.length); for (var i = 0; i < s.length; i++) a[i] = s.charCodeAt(i) & 0x7F; return a; };
    files.forEach(function (f) {
      var name = enc(f.name), crc = crc32(f.data), size = f.data.length;
      var lh = new Uint8Array(30), dv = new DataView(lh.buffer);
      dv.setUint32(0, 0x04034b50, true); dv.setUint16(4, 20, true); dv.setUint16(6, 0, true);
      dv.setUint16(8, 0, true); dv.setUint16(10, 0, true); dv.setUint16(12, 33, true); // 1980-01-01 00:00
      dv.setUint32(14, crc, true); dv.setUint32(18, size, true); dv.setUint32(22, size, true);
      dv.setUint16(26, name.length, true); dv.setUint16(28, 0, true);
      parts.push(lh, name, f.data);
      var ch = new Uint8Array(46), cv = new DataView(ch.buffer);
      cv.setUint32(0, 0x02014b50, true); cv.setUint16(4, 20, true); cv.setUint16(6, 20, true);
      cv.setUint16(8, 0, true); cv.setUint16(10, 0, true); cv.setUint16(12, 0, true); cv.setUint16(14, 33, true);
      cv.setUint32(16, crc, true); cv.setUint32(20, size, true); cv.setUint32(24, size, true);
      cv.setUint16(28, name.length, true); cv.setUint32(42, offset, true);
      central.push(ch, name);
      offset += 30 + name.length + size;
    });
    var csize = 0;
    central.forEach(function (c) { csize += c.length; });
    var end = new Uint8Array(22), ev = new DataView(end.buffer);
    ev.setUint32(0, 0x06054b50, true);
    ev.setUint16(8, files.length, true); ev.setUint16(10, files.length, true);
    ev.setUint32(12, csize, true); ev.setUint32(16, offset, true);
    return concat(parts.concat(central, [end]));
  }

  var API = {
    SPEC: SPEC, SPEC_CHECKED: SPEC_CHECKED, crc32: crc32, layout: layout, trimBox: trimBox,
    hasTransparency: hasTransparency, removeBackground: removeBackground, guessRole: guessRole,
    naturalCompare: naturalCompare, suggestCount: suggestCount, isAllowedCount: isAllowedCount,
    countBand: countBand, sizeNg: sizeNg, parsePngChunks: parsePngChunks, insertPhys: insertPhys,
    zipStore: zipStore, clampInt: clampInt
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  else root.LSR = API;
})(typeof window !== 'undefined' ? window : this);
