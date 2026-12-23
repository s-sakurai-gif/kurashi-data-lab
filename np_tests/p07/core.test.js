// node --test np_tests/p07/core.test.js
const test = require("node:test");
const assert = require("node:assert/strict");
const C = require("../../np_data/p07/core.js");

// 合成Exif JPEGを作る（リトルエンディアンTIFF。座標はダミー）
function buildExifJpeg({ latRef, latDms, lonRef, lonDms, orientation }) {
  const chunks = [];
  let offset = 0;
  function push(bytes) { chunks.push(bytes); offset += bytes.length; return offset - bytes.length; }
  const u16 = (v) => [v & 255, (v >> 8) & 255];
  const u32 = (v) => [v & 255, (v >> 8) & 255, (v >> 16) & 255, (v >>> 24) & 255];
  const ascii = (s) => [...s].map((c) => c.charCodeAt(0)).concat([0]);
  const rational = (n, d) => u32(n).concat(u32(d));

  // レイアウトを先に決める: header(8) IFD0(2+5*12+4=66) ExifIFD(2+2*12+4=30) GPSIFD(2+5*12+4=66) IFD1(2+2*12+4=30) データ
  const IFD0 = 8, EXIF = IFD0 + 66, GPS = EXIF + 30, IFD1 = GPS + 66, DATA = IFD1 + 30;
  const make = ascii("TestMake"), model = ascii("TestModel X");
  const dto = ascii("2026:12:24 10:00:00"), serial = ascii("SN12345");
  let dOff = DATA;
  const offMake = dOff; dOff += make.length;
  const offModel = dOff; dOff += model.length;
  const offDto = dOff; dOff += dto.length;
  const offSerial = dOff; dOff += serial.length;
  const offLat = dOff; dOff += 24;
  const offLon = dOff; dOff += 24;
  const offAlt = dOff; dOff += 8;

  function entry(tag, type, count, value4) {
    return u16(tag).concat(u16(type), u32(count), value4);
  }
  function ifd(entries, next) {
    return u16(entries.length).concat(...entries, u32(next || 0));
  }
  const tiff = [].concat(
    [0x49, 0x49], u16(42), u32(IFD0),
    ifd([
      entry(0x010F, 2, make.length, u32(offMake)),
      entry(0x0110, 2, model.length, u32(offModel)),
      entry(0x0112, 3, 1, u16(orientation || 1).concat([0, 0])),
      entry(0x8769, 4, 1, u32(EXIF)),
      entry(0x8825, 4, 1, u32(GPS)),
    ], IFD1),
    ifd([
      entry(0x9003, 2, dto.length, u32(offDto)),
      entry(0xA431, 2, serial.length, u32(offSerial)),
    ]),
    ifd([
      entry(1, 2, 2, ascii(latRef).concat([0, 0]).slice(0, 4)),
      entry(2, 5, 3, u32(offLat)),
      entry(3, 2, 2, ascii(lonRef).concat([0, 0]).slice(0, 4)),
      entry(4, 5, 3, u32(offLon)),
      entry(6, 5, 1, u32(offAlt)),
    ]),
    ifd([
      entry(0x0201, 4, 1, u32(9999)),
      entry(0x0202, 4, 1, u32(1234)),
    ]),
    make, model, dto, serial,
    latDms.flatMap(([n, d]) => rational(n, d)),
    lonDms.flatMap(([n, d]) => rational(n, d)),
    rational(50, 1)
  );
  const app1Len = 2 + 6 + tiff.length;
  const jpeg = [0xFF, 0xD8, 0xFF, 0xE1, (app1Len >> 8) & 255, app1Len & 255,
    0x45, 0x78, 0x69, 0x66, 0, 0, ...tiff, 0xFF, 0xD9];
  return new Uint8Array(jpeg);
}

test("ケース1: GPS付きJPEGの座標変換（35°40′52.4496″N, 139°46′1.65″E）", () => {
  const jpg = buildExifJpeg({
    latRef: "N", latDms: [[35, 1], [40, 1], [524496, 10000]],
    lonRef: "E", lonDms: [[139, 1], [46, 1], [165, 100]],
  });
  const ex = C.parseJpegExif(jpg);
  assert.equal(ex.found, true);
  assert.equal(ex.gps.lat, 35.681236);
  assert.equal(ex.gps.lon, 139.767125);
  assert.equal(ex.make, "TestMake");
  assert.equal(ex.model, "TestModel X");
  assert.equal(ex.dateTimeOriginal, "2026:12:24 10:00:00");
  assert.equal(ex.bodySerialNumber, "SN12345");
  assert.equal(ex.altitude, 50);
  assert.equal(ex.thumbnail, true);
  assert.equal(C.jpegHasExif(jpg), true);
});

test("ケース2: 南緯・西経は負", () => {
  const jpg = buildExifJpeg({
    latRef: "S", latDms: [[33, 1], [51, 1], [54, 1]],
    lonRef: "W", lonDms: [[151, 1], [12, 1], [34, 1]],
  });
  const ex = C.parseJpegExif(jpg);
  assert.equal(ex.gps.lat, -33.865);
  assert.equal(ex.gps.lon, -151.209444);
});

test("ケース2b: 南緯・東経", () => {
  assert.equal(C.dmsToDecimal([33, 51, 54], "S"), -33.865);
  assert.equal(C.dmsToDecimal([151, 12, 34], "E"), 151.209444);
});

test("ケース3: Orientation=6 は幅と高さが入れ替わる", () => {
  assert.deepEqual(C.orientedSize(4000, 3000, 6), { w: 3000, h: 4000 });
  assert.deepEqual(C.orientedSize(4000, 3000, 1), { w: 4000, h: 3000 });
  const jpg = buildExifJpeg({
    latRef: "N", latDms: [[1, 1], [0, 1], [0, 1]],
    lonRef: "E", lonDms: [[1, 1], [0, 1], [0, 1]], orientation: 6,
  });
  assert.equal(C.parseJpegExif(jpg).orientation, 6);
});

test("ケース4: 顔枠の拡張とモザイク計画", () => {
  assert.deepEqual(C.expandRect({ x: 100, y: 100, w: 200, h: 240 }, 4000, 3000),
    { x: 60, y: 52, w: 280, h: 336 });
  assert.deepEqual(C.mosaicPlan(280, 336, 2), { D: 10, block: 34, cols: 9, rows: 10 });
});

test("ケース5: 手動矩形100×80・中", () => {
  assert.deepEqual(C.mosaicPlan(100, 80, 2), { D: 10, block: 10, cols: 10, rows: 8 });
  assert.equal(C.mosaicPlan(100, 80, 1).block, 9); // ceil(100/12)=9
  assert.equal(C.mosaicPlan(30, 20, 3).block, 8);  // 最小8
});

test("ケース6・9・10: Exifなし・出力検査", () => {
  const plainJpeg = new Uint8Array([0xFF, 0xD8, 0xFF, 0xE0, 0, 16,
    ...new Array(14).fill(0), 0xFF, 0xD9]);
  assert.equal(C.parseJpegExif(plainJpeg).found, false);
  assert.equal(C.jpegHasExif(plainJpeg), false);
  // PNG: IHDR + tEXt + IEND
  function chunk(type, data) {
    const len = data.length;
    return [(len >> 24) & 255, (len >> 16) & 255, (len >> 8) & 255, len & 255,
      ...[...type].map((c) => c.charCodeAt(0)), ...data, 0, 0, 0, 0];
  }
  const sig = [0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A];
  const pngMeta = new Uint8Array([...sig, ...chunk("IHDR", new Array(13).fill(0)),
    ...chunk("tEXt", [65, 0, 66]), ...chunk("IEND", [])]);
  const pngClean = new Uint8Array([...sig, ...chunk("IHDR", new Array(13).fill(0)),
    ...chunk("IDAT", [1, 2, 3]), ...chunk("IEND", [])]);
  assert.equal(C.pngHasMetadata(pngMeta), true);
  assert.equal(C.pngHasMetadata(pngClean), false);
  assert.deepEqual(C.pngChunks(pngClean), ["IHDR", "IDAT", "IEND"]);
});

test("ケース7: HEIC判定", () => {
  assert.equal(C.isHeic("IMG_0001.HEIC", ""), true);
  assert.equal(C.isHeic("photo.jpg", "image/jpeg"), false);
});

test("矩形の切り詰め・最小サイズ・出力サイズ", () => {
  assert.deepEqual(C.clampRect({ x: -10, y: 0, w: 100, h: 50 }, 80, 40),
    { x: 0, y: 0, w: 80, h: 40 });
  assert.equal(C.rectValid({ w: 7, h: 20 }), false);
  assert.equal(C.rectValid({ w: 8, h: 8 }), true);
  const s = C.outputSize(8000, 6000, 0);
  assert.ok(s.w * s.h <= 16777216 + 8000);
  assert.equal(s.scaled, true);
  assert.deepEqual(C.outputSize(1000, 500, 0), { w: 1000, h: 500, scaled: false });
  assert.equal(C.outputSize(4000, 3000, 2048).w, 2048);
});
