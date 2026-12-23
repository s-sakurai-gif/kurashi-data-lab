"use strict";
/* No.16 賞状を縦書きで作る: 和暦・漢数字・名前フィット・縦書き配置の純粋関数。
縮小した実装: Webフォント・pdf-lib・fontkit は使わず、端末の明朝体で
Canvas に描き、PDF は JPEG 画像を埋め込む自前組み立て（文字は選べない）。
配置は A4 基準の mm 座標。B4 は一様拡大 k=257/210。 */
(function (root, factory) {
var api = factory();
if (typeof module!== "undefined" && module.exports) module.exports = api;
root.ShojoCore = api;
})(typeof self!== "undefined"? self: this, function () {
var KAN = "〇一二三四五六七八九";
var ROT = "「」『』（）〔〕ー―－～…‥-";
var PUNCT = "、。．，";
var K_HEAD = "、。，．」』）〕】ゝゞー々ぁぃぅぇぉっゃゅょァィゥェォッャュョ";
var E_TAIL = "「『（〔【";

/* 0〜99 の漢数字（位取り）。10=十、20=二十、31=三十一。 */
function kan(n) {
if (n === 0) return "〇";
if (n < 10) return KAN[n];
var t = Math.floor(n / 10), o = n % 10;
return (t > 1? KAN[t]: "") + "十" + (o? KAN[o]: "");
}
/* 1〜9999 の位取り漢数字。十・百・千の前に「一」は付けない。 */
function kanjiPlace(n) {
if (n === 0) return "〇";
var units = ["", "十", "百", "千"], out = "", s = String(n);
for (var i = 0; i < s.length; i++) {
var d = Number(s[i]), pos = s.length - 1 - i;
if (d === 0) continue;
if (!(d === 1 && pos > 0)) out += KAN[d];
out += units[pos];
}
return out;
}
/* 数字の連続を漢数字へ。直後が「年」・先頭が0・5桁以上は桁ごと、それ以外は位取り。 */
function convertDigits(text) {
return String(text).replace(/[0-9０-９][0-9０-９,]*/g, function (run, offset, whole) {
var digits = run.replace(/,/g, "").split("").map(function (c) {
var i = "０１２３４５６７８９".indexOf(c);
return i >= 0? String(i): c;
}).join("");
var next = whole[offset + run.length] || "";
if (next === "年" || digits[0] === "0" || digits.length >= 5) {
return digits.split("").map(function (d) { return KAN[Number(d)];}).join("");
}
return kanjiPlace(Number(digits));
});
}
function toFullWidthAlpha(text) {
return String(text).replace(/[A-Za-z]/g, function (c) {
return String.fromCharCode(c.charCodeAt(0) + 0xFEE0);
});
}
function prepareText(text, convert) {
var t = toFullWidthAlpha(String(text == null? "": text));
return convert? convertDigits(t): t;
}

var ERAS = [
{ name: "令和", start: "2019-05-01", base: 2018},
{ name: "平成", start: "1989-01-08", base: 1988},
{ name: "昭和", start: "1926-12-25", base: 1925}
];
function wareki(dateStr) {
var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(dateStr || ""));
if (!m) return null;
var y = Number(m[1]), mo = Number(m[2]), d = Number(m[3]);
for (var i = 0; i < ERAS.length; i++) {
if (dateStr >= ERAS[i].start) {
var ey = y - ERAS[i].base;
return ERAS[i].name + (ey === 1? "元": kan(ey)) + "年" +
kan(mo) + "月" + kan(d) + "日";
}
}
return null; // 1926-12-24 以前
}
function seirekiKanji(dateStr) {
var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(dateStr || ""));
if (!m) return null;
var y = m[1].split("").map(function (c) { return KAN[Number(c)];}).join("");
return y + "年" + kan(Number(m[2])) + "月" + kan(Number(m[3])) + "日";
}
function dateLabel(dateStr, style) {
if (style === "blank") return "";
if (style === "seireki") return seirekiKanji(dateStr) || "";
return wareki(dateStr) || seirekiKanji(dateStr) || "";
}

function titleSize(n) {
if (n <= 0) return 26;
return Math.min(26, 70 / (n + (n - 1) * 0.5));
}
/* 名前フィット（仕様: H=150mm）。戻り値 {size, ls} / 不可なら null。 */
function nameFit(n, H, maxSize) {
H = H || 150; maxSize = maxSize || 22;
if (n <= 0) return { size: maxSize, ls: 0.2};
if (n === 1) return { size: maxSize, ls: 0.2};
var size = Math.min(maxSize, H / (n + (n - 1) * 0.2));
if (size >= 10) return { size: size, ls: 0.2};
var ls = (H / 10 - n) / (n - 1);
if (ls < 0) return null;
return { size: 10, ls: ls};
}

/* 名前リストの取り込み: 1行1人、カンマ/タブがあれば1列目、見出し行を除く。 */
function parseNames(text) {
var lines = String(text == null? "": text).replace(/\r\n?/g, "\n").split("\n");
var names = [];
lines.forEach(function (line, idx) {
var t = line.trim();
if (!t) return;
var first = t.split(/[,\t]/)[0].trim().replace(/^"|"$/g, "");
if (idx === 0 && ["氏名", "名前", "お名前"].indexOf(first) >= 0) return;
if (first) names.push(first);
});
var seen = {}, dup = 0;
names.forEach(function (n) { if (seen[n]) dup++; seen[n] = true;});
return { names: names, duplicates: dup};
}

/* 本文の列折り返し（禁則つき）。1列 N 字、句読点だけ列末にぶら下げ可。 */
function wrapBody(text, N) {
N = N || 22;
var columns = [];
String(text).split("\n").forEach(function (para) {
var chars = Array.from(para);
if (!chars.length) { columns.push([]); return;}
var cur = [], i = 0, guard = 0;
while (i < chars.length) {
if (++guard > chars.length * 4 + 100) break;
var c = chars[i];
if (cur.length === N) {
if (PUNCT.indexOf(c) >= 0 && cur[cur.length - 1].hung === undefined) {
cur[cur.length - 1] = { ch: cur[cur.length - 1].ch, hung: c};
i++; columns.push(cur); cur = []; continue;
}
if (K_HEAD.indexOf(c) >= 0) {
var prev = cur.pop();
columns.push(cur);
cur = [prev, { ch: c}];
i++; continue;
}
columns.push(cur); cur = []; continue;
}
if (cur.length === N - 1 && E_TAIL.indexOf(c) >= 0) {
cur.push({ ch: ""}); continue;
}
cur.push({ ch: c}); i++;
}
if (cur.length) columns.push(cur);
});
return columns;
}

function charItem(ch, x, y, size) {
return { ch: ch, x: x, y: y, size: size,
rot: ROT.indexOf(ch) >= 0, punct: PUNCT.indexOf(ch) >= 0};
}
/* 縦1列を置く。topY は列の上端、pitch は字送り。 */
function placeColumn(items, text, x, topY, size, pitch) {
Array.from(text).forEach(function (ch, i) {
if (ch === " " || ch === "　") return;
items.push(charItem(ch, x, topY + size / 2 + i * pitch, size));
});
}

/* spec: {kind, award, body, date, dateStyle, giver, honor, convert}
name: 受賞者名（敬称なし）。戻り値 {items, errors, twoColumn} */
function layout(spec, name) {
var errors = [], items = [];
var convert = spec.convert!== false;
// 題字（中央 x=105、y=32〜102）
var kind = prepareText(spec.kind || "賞状", convert);
var kn = Array.from(kind).length;
if (kn > 8) errors.push("題字は8字までです");
var ks = titleSize(kn), kPitch = ks * 1.5;
var kTop = 67 - ((kn - 1) * kPitch + ks) / 2;
placeColumn(items, kind, 105, kTop, ks, kPitch);
// 受賞者名（x=165、y=95〜245、H=150）
var honor = spec.honor == null? "殿": spec.honor;
var full = String(name || "") + honor;
var nChars = Array.from(full).length;
var fit = nameFit(nChars, 150, 22), twoColumn = false, shift = 0;
if (!fit) {
var parts = String(name || "").split(/[ 　]/).filter(Boolean);
if (parts.length === 2) {
var left = parts[0], right = parts[1] + honor;
var f1 = nameFit(Array.from(left).length, 150, 14);
var f2 = nameFit(Array.from(right).length, 150, 14);
if (f1 && f2) {
twoColumn = true; shift = 10;
var size2 = Math.min(f1.size, f2.size);
var pitch2 = size2 * 1.2;
[ [left, 172, f1], [right, 172 - pitch2, f2]].forEach(function (col) {
var ls = col[2].ls, p = size2 * (1 + ls);
var n = Array.from(col[0]).length;
var top = 170 - ((n - 1) * p + size2) / 2;
placeColumn(items, col[0], col[1], top, size2, p);
});
}
}
if (!twoColumn) errors.push("名前が長すぎます（" + nChars + "字。敬称を含めて最大15字）");
} else {
var pitch = fit.size * (1 + fit.ls);
var topY = 170 - ((nChars - 1) * pitch + fit.size) / 2;
placeColumn(items, full, 165, topY, fit.size, pitch);
}
// 賞の名前（x=150-shift、y=95〜、高さ最大60、8mmから縮小・下限5mm）
var award = prepareText(spec.award || "", convert);
if (award) {
var an = Array.from(award).length;
var as = Math.min(8, 60 / (an + (an - 1) * 0.1));
if (as < 5) { as = 5; errors.push("賞の名前が長すぎます（20字以内にしてください）");}
placeColumn(items, award, 150 - shift, 95, as, as * 1.1);
}
// 本文（x=135-shift から12mmピッチで最大5列、y=100〜、7mm・字間0.1em・1列22字）
var body = prepareText(spec.body || "", convert);
if (body.trim()) {
var cols = wrapBody(body, 22);
if (cols.length > 5) errors.push("本文が長すぎます（5列・約110字以内にしてください）");
cols.slice(0, 5).forEach(function (col, ci) {
var x = 135 - shift - ci * 12;
col.forEach(function (cell, ri) {
if (!cell.ch) return;
items.push(charItem(cell.ch, x, 100 + 3.5 + ri * 7.7, 7));
if (cell.hung) items.push(charItem(cell.hung, x, 100 + 3.5 + (ri + 1) * 7.7, 7));
});
});
}
// 日付（x=55、y=150〜、6mm）
var dl = dateLabel(spec.date, spec.dateStyle || "wareki");
if (dl) placeColumn(items, dl, 55, 150, 6, 6.6);
// 贈呈者（x=40、下端 y=265、8mm。改行は列を分ける）
var giverLines = String(spec.giver || "").split("\n").filter(function (s) { return s.trim();});
giverLines.forEach(function (line, li) {
var t = prepareText(line.trim(), convert);
var n = Array.from(t).length, p = 8.8;
var top = 265 - ((n - 1) * p + 8);
placeColumn(items, t, 40 - li * 12, top, 8, p);
});
return { items: items, errors: errors, twoColumn: twoColumn};
}

function paperDims(paper) {
var dims = { A4: [210, 297], B4: [257, 364]};
var d = dims[paper] || dims.A4;
return { wMm: d[0], hMm: d[1],
ptW: Math.round(d[0] / 25.4 * 72 * 1000) / 1000,
ptH: Math.round(d[1] / 25.4 * 72 * 1000) / 1000,
pxW: Math.round(d[0] / 25.4 * 300), pxH: Math.round(d[1] / 25.4 * 300),
k: Math.min(d[0] / 210, d[1] / 297)};
}

var CRC_TABLE = null;
function crc32(bytes) {
if (!CRC_TABLE) {
CRC_TABLE = [];
for (var n = 0; n < 256; n++) {
var c = n;
for (var k = 0; k < 8; k++) c = (c & 1)? (0xEDB88320 ^ (c >>> 1)): (c >>> 1);
CRC_TABLE[n] = c >>> 0;
}
}
var crc = 0xFFFFFFFF;
for (var i = 0; i < bytes.length; i++) crc = CRC_TABLE[(crc ^ bytes[i]) & 0xFF] ^ (crc >>> 8);
return (crc ^ 0xFFFFFFFF) >>> 0;
}
function addPhys(png, dpi) {
var ppm = Math.round(dpi / 0.0254);
var chunk = new Uint8Array(21), dv = new DataView(chunk.buffer);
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
function makePdf(pages) {
var enc = new TextEncoder(), chunks = [], offsets = [], pos = 0;
function push(data) {
var b = typeof data === "string"? enc.encode(data): data;
chunks.push(b); pos += b.length;
}
function obj(n, body) { offsets[n] = pos; push(n + " 0 obj\n"); push(body); push("\nendobj\n");}
var nObj = 2 + pages.length * 3;
push("%PDF-1.4\n%\xE2\xE3\xCF\xD3\n");
obj(1, "<< /Type /Catalog /Pages 2 0 R >>");
obj(2, "<< /Type /Pages /Kids [" +
pages.map(function (_, i) { return (3 + i * 3) + " 0 R";}).join(" ") +
"] /Count " + pages.length + " >>");
pages.forEach(function (pg, i) {
var pO = 3 + i * 3, cO = pO + 1, iO = pO + 2;
obj(pO, "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 " + pg.ptW + " " + pg.ptH +
"] /Resources << /XObject << /Im0 " + iO + " 0 R >> >> /Contents " + cO + " 0 R >>");
var content = "q " + pg.ptW + " 0 0 " + pg.ptH + " 0 0 cm /Im0 Do Q";
obj(cO, "<< /Length " + content.length + " >>\nstream\n" + content + "\nendstream");
offsets[iO] = pos;
push(iO + " 0 obj\n<< /Type /XObject /Subtype /Image /Width " + pg.pxW +
" /Height " + pg.pxH + " /ColorSpace /DeviceRGB /BitsPerComponent 8 " +
"/Filter /DCTDecode /Length " + pg.jpeg.length + " >>\nstream\n");
push(pg.jpeg);
push("\nendstream\nendobj\n");
});
var xrefPos = pos, xref = "xref\n0 " + (nObj + 1) + "\n0000000000 65535 f \n";
for (var n = 1; n <= nObj; n++) xref += String(offsets[n]).padStart(10, "0") + " 00000 n \n";
push(xref + "trailer\n<< /Size " + (nObj + 1) + " /Root 1 0 R >>\nstartxref\n" + xrefPos + "\n%%EOF\n");
var out = new Uint8Array(pos), o = 0;
chunks.forEach(function (b) { out.set(b, o); o += b.length;});
return out;
}

return { kan: kan, kanjiPlace: kanjiPlace, convertDigits: convertDigits,
wareki: wareki, seirekiKanji: seirekiKanji, dateLabel: dateLabel,
titleSize: titleSize, nameFit: nameFit, parseNames: parseNames,
wrapBody: wrapBody, layout: layout, paperDims: paperDims,
crc32: crc32, addPhys: addPhys, makePdf: makePdf};
});
