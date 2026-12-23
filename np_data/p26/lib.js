"use strict";
/* No.26 写真仕分け 純粋関数（ブラウザ / Node 共用）。外部ライブラリなし。 */
(function (root) {
  // gray: 長さ w*h の数値配列（0-255）。内側画素のラプラシアンの母分散。
  function laplacianVariance(gray, w, h) {
    if (w < 3 || h < 3) return 0;
    var vals = [], sum = 0, x, y, lap;
    for (y = 1; y < h - 1; y++) for (x = 1; x < w - 1; x++) {
      var i = y * w + x;
      lap = gray[i - w] + gray[i + w] + gray[i - 1] + gray[i + 1] - 4 * gray[i];
      vals.push(lap); sum += lap;
    }
    var mean = sum / vals.length, acc = 0;
    for (var k = 0; k < vals.length; k++) acc += (vals[k] - mean) * (vals[k] - mean);
    return acc / vals.length;
  }
  // gray9x8: 9列×8行。各行で左<右なら1。戻り値 [上位32bit, 下位32bit]（符号なし）
  function dhash(gray) {
    var hi = 0, lo = 0, bit = 0;
    for (var y = 0; y < 8; y++) for (var x = 0; x < 8; x++) {
      var b = gray[y * 9 + x] < gray[y * 9 + x + 1] ? 1 : 0;
      if (bit < 32) hi = (hi << 1) | b; else lo = (lo << 1) | b;
      bit++;
    }
    return [hi >>> 0, lo >>> 0];
  }
  function popcount(n) { n = n >>> 0; var c = 0; while (n) { n &= n - 1; c++; } return c; }
  function hamming(a, b) { return popcount(a[0] ^ b[0]) + popcount(a[1] ^ b[1]); }
  // items: [{name, blur, hash}]。ブレ値降順（同値は名前順）に並べ、代表との距離でグループ化。
  // 戻り値: {order:[index...], groups:[[index...]...]} groups は代表が先頭。
  function groupPhotos(items, simThreshold) {
    var order = items.map(function (_, i) { return i; }).sort(function (a, b) {
      if (items[b].blur !== items[a].blur) return items[b].blur - items[a].blur;
      return items[a].name < items[b].name ? -1 : items[a].name > items[b].name ? 1 : 0;
    });
    var groups = [];
    order.forEach(function (idx) {
      var placed = false;
      for (var g = 0; g < groups.length; g++) {
        if (hamming(items[idx].hash, items[groups[g][0]].hash) <= simThreshold) {
          groups[g].push(idx); placed = true; break;
        }
      }
      if (!placed) groups.push([idx]);
    });
    return { order: order, groups: groups };
  }
  // 初期「残す」: グループ代表（最もシャープ）かつブレ疑いでないもの、単独でブレ疑いでないもの
  function initialKeep(items, groups, blurThreshold) {
    var keep = items.map(function () { return false; });
    groups.forEach(function (g) {
      var rep = g[0];
      if (items[rep].blur >= blurThreshold) keep[rep] = true;
    });
    return keep;
  }
  // --- ZIP（無圧縮 store）自前実装 ---
  var CRC_TABLE = null;
  function crc32(bytes) {
    if (!CRC_TABLE) {
      CRC_TABLE = new Int32Array(256);
      for (var n = 0; n < 256; n++) {
        var c = n;
        for (var k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
        CRC_TABLE[n] = c;
      }
    }
    var crc = -1;
    for (var i = 0; i < bytes.length; i++) crc = (crc >>> 8) ^ CRC_TABLE[(crc ^ bytes[i]) & 0xff];
    return (crc ^ -1) >>> 0;
  }
  function makeZip(files) { // files: [{name, data:Uint8Array}]
    var enc = new TextEncoder(), chunks = [], central = [], offset = 0;
    function u16(v) { return [v & 255, (v >>> 8) & 255]; }
    function u32(v) { return [v & 255, (v >>> 8) & 255, (v >>> 16) & 255, (v >>> 24) & 255]; }
    files.forEach(function (f) {
      var name = enc.encode(f.name), crc = crc32(f.data), size = f.data.length;
      var local = new Uint8Array([].concat(u32(0x04034b50), u16(20), u16(0x0800), u16(0),
        u16(0), u16(0x21), u32(crc), u32(size), u32(size), u16(name.length), u16(0)));
      chunks.push(local, name, f.data);
      var cen = new Uint8Array([].concat(u32(0x02014b50), u16(20), u16(20), u16(0x0800), u16(0),
        u16(0), u16(0x21), u32(crc), u32(size), u32(size), u16(name.length),
        u16(0), u16(0), u16(0), u16(0), u32(0), u32(offset)));
      central.push(cen, name);
      offset += local.length + name.length + size;
    });
    var cenSize = central.reduce(function (a, c) { return a + c.length; }, 0);
    var end = new Uint8Array([].concat(u32(0x06054b50), u16(0), u16(0),
      u16(files.length), u16(files.length), u32(cenSize), u32(offset), u16(0)));
    var all = chunks.concat(central, [end]);
    var total = all.reduce(function (a, c) { return a + c.length; }, 0);
    var out = new Uint8Array(total), pos = 0;
    all.forEach(function (c) { out.set(c, pos); pos += c.length; });
    return out;
  }
  function uniqueNames(names) {
    var seen = {}, out = [];
    names.forEach(function (name) {
      if (!seen[name]) { seen[name] = 1; out.push(name); return; }
      var dot = name.lastIndexOf("."), base = dot > 0 ? name.slice(0, dot) : name,
        ext = dot > 0 ? name.slice(dot) : "", n = ++seen[name], cand = base + "_" + n + ext;
      while (seen[cand]) { n = ++seen[name]; cand = base + "_" + n + ext; }
      seen[cand] = 1; out.push(cand);
    });
    return out;
  }
  var api = { laplacianVariance: laplacianVariance, dhash: dhash, hamming: hamming,
    groupPhotos: groupPhotos, initialKeep: initialKeep, crc32: crc32,
    makeZip: makeZip, uniqueNames: uniqueNames };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.PhotoCullLib = api;
})(typeof window !== "undefined" ? window : globalThis);
