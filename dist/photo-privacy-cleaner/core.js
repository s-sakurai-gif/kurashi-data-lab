/* No.7 写真の位置情報を消す・顔や表札を隠す: 純粋な関数群。
   JPEGのExif読み取りは自前実装（外部ライブラリなし）。
   ブラウザでは window.PhotoCore、Node では module.exports。 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.PhotoCore = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  function u8(buf) {
    if (buf instanceof Uint8Array) return buf;
    return new Uint8Array(buf);
  }
  // JPEGのセグメント一覧 [{marker, start, length}]（SOS以降は止める）
  function jpegSegments(buf) {
    var b = u8(buf), segs = [];
    if (b.length < 4 || b[0] !== 0xFF || b[1] !== 0xD8) return segs;
    var i = 2;
    while (i + 3 < b.length) {
      if (b[i] !== 0xFF) break;
      var marker = b[i + 1];
      if (marker === 0xDA) { segs.push({ marker: marker, start: i, length: b.length - i }); break; }
      if (marker === 0xD9) { segs.push({ marker: marker, start: i, length: 2 }); break; }
      var len = (b[i + 2] << 8) | b[i + 3];
      if (len < 2 || i + 2 + len > b.length + 2) break;
      segs.push({ marker: marker, start: i, length: 2 + len });
      i += 2 + len;
    }
    return segs;
  }
  function isExifApp1(b, seg) {
    // APP1 (0xE1) で "Exif\0\0" 始まり
    return seg.marker === 0xE1 && seg.length > 10 &&
      b[seg.start + 4] === 0x45 && b[seg.start + 5] === 0x78 &&
      b[seg.start + 6] === 0x69 && b[seg.start + 7] === 0x66 &&
      b[seg.start + 8] === 0 && b[seg.start + 9] === 0;
  }
  function jpegHasExif(buf) {
    var b = u8(buf);
    return jpegSegments(b).some(function (s) { return isExifApp1(b, s); });
  }
  function pngChunks(buf) {
    var b = u8(buf), out = [];
    if (b.length < 8 || b[0] !== 0x89 || b[1] !== 0x50) return out;
    var i = 8;
    while (i + 12 <= b.length) {
      var len = ((b[i] << 24) | (b[i + 1] << 16) | (b[i + 2] << 8) | b[i + 3]) >>> 0;
      var type = String.fromCharCode(b[i + 4], b[i + 5], b[i + 6], b[i + 7]);
      out.push(type);
      if (type === "IEND") break;
      i += 12 + len;
    }
    return out;
  }
  function pngHasMetadata(buf) {
    return pngChunks(buf).some(function (t) {
      return t === "eXIf" || t === "tEXt" || t === "iTXt" || t === "zTXt";
    });
  }

  var TYPE_SIZE = { 1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1, 9: 4, 10: 8 };
  function parseTiff(b, base) {
    // base: TIFFヘッダの開始位置。戻り値 {ifd0:{}, exif:{}, gps:{}, thumbnail:bool, total:n}
    var le = b[base] === 0x49 && b[base + 1] === 0x49;
    var be = b[base] === 0x4D && b[base + 1] === 0x4D;
    if (!le && !be) return null;
    function u16(o) { return le ? b[o] | (b[o + 1] << 8) : (b[o] << 8) | b[o + 1]; }
    function u32(o) {
      return le ? (b[o] | (b[o + 1] << 8) | (b[o + 2] << 16) | (b[o + 3] << 24)) >>> 0
                : ((b[o] << 24) | (b[o + 1] << 16) | (b[o + 2] << 8) | b[o + 3]) >>> 0;
    }
    function i32(o) { var v = u32(o); return v > 0x7FFFFFFF ? v - 0x100000000 : v; }
    if (u16(base + 2) !== 42) return null;
    var total = 0;
    function readValue(type, count, valueOff) {
      var size = (TYPE_SIZE[type] || 1) * count;
      var off = size <= 4 ? valueOff : base + u32(valueOff);
      if (off < 0 || off + size > b.length) return undefined;
      var i, vals = [];
      if (type === 2) { // ASCII
        var s = "";
        for (i = 0; i < count; i++) { if (b[off + i] === 0) break; s += String.fromCharCode(b[off + i]); }
        return s;
      }
      for (i = 0; i < count; i++) {
        if (type === 1 || type === 7) vals.push(b[off + i]);
        else if (type === 3) vals.push(u16(off + i * 2));
        else if (type === 4) vals.push(u32(off + i * 4));
        else if (type === 9) vals.push(i32(off + i * 4));
        else if (type === 5) { var d = u32(off + i * 8 + 4); vals.push(d ? u32(off + i * 8) / d : 0); }
        else if (type === 10) { var d2 = i32(off + i * 8 + 4); vals.push(d2 ? i32(off + i * 8) / d2 : 0); }
      }
      return count === 1 ? vals[0] : vals;
    }
    function readIfd(off) {
      var tags = {};
      if (!off || base + off + 2 > b.length) return { tags: tags, next: 0 };
      var n = u16(base + off);
      for (var i = 0; i < n; i++) {
        var e = base + off + 2 + i * 12;
        if (e + 12 > b.length) break;
        var tag = u16(e), type = u16(e + 2), count = u32(e + 4);
        total++;
        tags[tag] = readValue(type, count, e + 8);
      }
      var nextOff = base + off + 2 + n * 12;
      return { tags: tags, next: nextOff + 4 <= b.length ? u32(nextOff) : 0 };
    }
    var ifd0 = readIfd(u32(base + 4));
    var exif = ifd0.tags[0x8769] ? readIfd(ifd0.tags[0x8769]).tags : {};
    var gps = ifd0.tags[0x8825] ? readIfd(ifd0.tags[0x8825]).tags : {};
    var thumbnail = false;
    if (ifd0.next) {
      var ifd1 = readIfd(ifd0.next);
      thumbnail = !!(ifd1.tags[0x0201] && ifd1.tags[0x0202]);
    }
    return { ifd0: ifd0.tags, exif: exif, gps: gps, thumbnail: thumbnail, total: total };
  }

  function dmsToDecimal(dms, ref) {
    if (!Array.isArray(dms) || dms.length < 3) return null;
    var v = dms[0] + dms[1] / 60 + dms[2] / 3600;
    if (ref === "S" || ref === "W") v = -v;
    return Math.round(v * 1e6) / 1e6;
  }

  var KNOWN = {
    make: [0x010F, "ifd0"], model: [0x0110, "ifd0"], software: [0x0131, "ifd0"],
    orientation: [0x0112, "ifd0"], dateTime: [0x0132, "ifd0"],
    dateTimeOriginal: [0x9003, "exif"], createDate: [0x9004, "exif"],
    lensModel: [0xA434, "exif"], imageUniqueID: [0xA420, "exif"],
    bodySerialNumber: [0xA431, "exif"]
  };
  function parseJpegExif(buf) {
    var b = u8(buf);
    var seg = jpegSegments(b).filter(function (s) { return isExifApp1(b, s); })[0];
    if (!seg) return { found: false };
    var t = parseTiff(b, seg.start + 10);
    if (!t) return { found: false, broken: true };
    var out = { found: true, thumbnail: t.thumbnail, total: t.total };
    Object.keys(KNOWN).forEach(function (k) {
      var v = t[KNOWN[k][1]][KNOWN[k][0]];
      if (v !== undefined && v !== "") out[k] = v;
    });
    var lat = dmsToDecimal(t.gps[2], t.gps[1]);
    var lon = dmsToDecimal(t.gps[4], t.gps[3]);
    if (lat !== null && lon !== null) out.gps = { lat: lat, lon: lon };
    if (typeof t.gps[6] === "number") out.altitude = t.gps[6];
    var knownCount = Object.keys(out).filter(function (k) {
      return ["found", "thumbnail", "total"].indexOf(k) < 0;
    }).length + (out.gps ? 2 : 0);
    out.otherCount = Math.max(0, t.total - knownCount - 2); // Exif/GPSポインタ分を除く目安
    return out;
  }

  // モザイク: level 1=弱(D12) 2=中(D10) 3=強(D8)
  function mosaicPlan(w, h, level) {
    var D = level === 1 ? 12 : level === 3 ? 8 : 10;
    var b = Math.max(8, Math.ceil(Math.max(w, h) / D));
    return { D: D, block: b, cols: Math.ceil(w / b), rows: Math.ceil(h / b) };
  }
  function expandRect(r, imgW, imgH) {
    var x = Math.round(r.x - r.w * 0.2), y = Math.round(r.y - r.h * 0.2);
    var w = Math.round(r.w * 1.4), h = Math.round(r.h * 1.4);
    return clampRect({ x: x, y: y, w: w, h: h }, imgW, imgH);
  }
  function clampRect(r, imgW, imgH) {
    var x = Math.max(0, Math.min(r.x, imgW));
    var y = Math.max(0, Math.min(r.y, imgH));
    var x2 = Math.max(x, Math.min(r.x + r.w, imgW));
    var y2 = Math.max(y, Math.min(r.y + r.h, imgH));
    return { x: Math.round(x), y: Math.round(y), w: Math.round(x2 - x), h: Math.round(y2 - y) };
  }
  function rectValid(r) { return r.w >= 8 && r.h >= 8; }
  function orientedSize(w, h, orientation) {
    return orientation >= 5 && orientation <= 8 ? { w: h, h: w } : { w: w, h: h };
  }
  // 出力サイズ: 長辺上限と面積上限（16,777,216）で縮小
  function outputSize(w, h, maxEdge, maxArea) {
    maxArea = maxArea || 16777216;
    var scale = 1;
    if (maxEdge && Math.max(w, h) > maxEdge) scale = Math.min(scale, maxEdge / Math.max(w, h));
    if (w * h * scale * scale > maxArea) scale = Math.min(scale, Math.sqrt(maxArea / (w * h)));
    return { w: Math.max(1, Math.round(w * scale)), h: Math.max(1, Math.round(h * scale)),
             scaled: scale < 1 };
  }
  function isHeic(name, type) {
    return /image\/hei[cf]/i.test(type || "") || /\.hei[cf]$/i.test(name || "");
  }
  return {
    jpegSegments: jpegSegments, jpegHasExif: jpegHasExif, pngChunks: pngChunks,
    pngHasMetadata: pngHasMetadata, parseJpegExif: parseJpegExif,
    dmsToDecimal: dmsToDecimal, mosaicPlan: mosaicPlan, expandRect: expandRect,
    clampRect: clampRect, rectValid: rectValid, orientedSize: orientedSize,
    outputSize: outputSize, isHeic: isHeic
  };
});
