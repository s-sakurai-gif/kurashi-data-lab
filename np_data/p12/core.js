"use strict";
/* No.12 原稿用紙に文章を流し込んで印刷: 配置・寸法・PNG/PDF の純粋関数。
外部ライブラリ・Webフォントは使わない（端末の明朝体で描く自前実装に縮小）。
PDF は各ページを JPEG 画像として埋め込む最小の PDF を自前で組み立てる。 */
(function (root, factory) {
var api = factory();
if (typeof module!== "undefined" && module.exports) module.exports = api;
root.GenkouCore = api;
})(typeof self!== "undefined"? self: this, function () {
var K = "、。，．）」』】〕〉》！？ー・：；々ゝゞぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮ…‥";
var H = "、。，．";
var E = "「『（【〔〈《";
var NI = "「『（";
var ROT = "「」『』（）〔〕〈〉《》［］｛｝ー―—…‥〜～−";
var SMALL = "ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮ";
var KANJI_DIGIT = "〇一二三四五六七八九";
var MAX_CHARS = 5000;

function isDigit(ch) { return /[0-9０-９]/.test(ch);}
function digitVal(ch) { return "０１２３４５６７８９".indexOf(ch) >= 0
? "０１２３４５６７８９".indexOf(ch): ch.charCodeAt(0) - 48;}
function isLetter(ch) { return /[A-Za-zＡ-Ｚａ-ｚ]/.test(ch);}

/* 半角カナは NFKC で全角へ、半角の!? () は全角へ。それ以外はそのまま。 */
function normalizeChar(ch, flags) {
if (/[｡-ﾟ]/.test(ch)) { flags.halfKana = true; return ch.normalize("NFKC");}
var map = { "!": "！", "?": "？", "(": "（", ")": "）"};
return map[ch] || ch;
}

/* 段落の文字列をマスの配列へ。マス = {ch, hung}。ch は2字のことがある（縦中横・小文字2字）。 */
function tokenize(para, opts, flags) {
var chars = Array.from(para).map(function (c) { return normalizeChar(c, flags);});
var cells = [], i = 0;
function push(ch) { cells.push({ ch: ch, hung: ""});}
while (i < chars.length) {
var ch = chars[i];
if (/\p{Extended_Pictographic}/u.test(ch)) {
if (flags.bad.indexOf(ch) < 0 && flags.bad.length < 10) flags.bad.push(ch);
push(""); i++; continue;
}
if (ch === "\t") { push(""); push(""); i++; continue;}
if (ch === " " || ch === "　") { cells.push({ ch: "", hung: "", space: true}); i++; continue;}
if (isDigit(ch)) {
var j = i, run = "";
while (j < chars.length && (isDigit(chars[j]) ||
((chars[j] === "." || chars[j] === ",") && j + 1 < chars.length && isDigit(chars[j + 1])))) {
run += chars[j]; j++;
}
var adjLetter = (i > 0 && isLetter(chars[i - 1])) ||
(j < chars.length && isLetter(chars[j]));
var digitsOnly = run.replace(/[.,]/g, "");
if (opts.digits === "kanji" &&!adjLetter) {
Array.from(run).forEach(function (c) {
if (isDigit(c)) push(KANJI_DIGIT[digitVal(c)]);
else if (c === ".") push("・");
/* カンマは削除 */
});
} else if (opts.digits === "pair" &&!adjLetter && digitsOnly.length <= 2 &&
run === digitsOnly) {
push(run.split("").map(function (c) { return String(digitVal(c));}).join(""));
} else {
Array.from(run).forEach(push);
}
i = j; continue;
}
if (opts.lower && /[a-z]/.test(ch)) {
var k = i;
while (k < chars.length && /[a-z]/.test(chars[k])) k++;
for (var m = i; m < k; m += 2) push(chars.slice(m, Math.min(m + 2, k)).join(""));
i = k; continue;
}
push(ch); i++;
}
return cells;
}

function layoutParagraph(cells, per, indent) {
var lines = [], cur = [];
if (indent && cells.length &&!(cells[0].ch && NI.indexOf(cells[0].ch) >= 0)) {
cur.push({ ch: "", hung: "", indent: true});
}
var i = 0, guard = 0;
while (i < cells.length) {
if (++guard > cells.length * 4 + 100) break; // 無限ループ防止
var c = cells[i];
if (cur.length === per) {
var j = i;
while (j < cells.length && cells[j].ch.length === 1 && K.indexOf(cells[j].ch) >= 0) j++;
var cluster = cells.slice(i, j);
if (cluster.length && cluster.length <= 2 &&
cluster.every(function (x) { return H.indexOf(x.ch) >= 0;})) {
cur[cur.length - 1].hung += cluster.map(function (x) { return x.ch;}).join("");
i = j; continue;
}
if (cluster.length) {
var prev = cur.pop();
lines.push(cur);
cur = [prev].concat(cluster);
i = j; continue;
}
lines.push(cur); cur = []; continue;
}
if (cur.length === per - 1 && c.ch.length === 1 && E.indexOf(c.ch) >= 0) {
cur.push({ ch: "", hung: ""}); continue;
}
if (c.space && cur.length === 0) { i++; continue;} // 行頭の空白は捨てる
cur.push(c); i++;
}
// 行末の空白は捨てる
while (cur.length && cur[cur.length - 1].space) cur.pop();
lines.push(cur);
return lines;
}

/* opts: per(20|10), indent, digits(kanji|plain|pair), lower, head(bool), title, name */
function layout(text, opts) {
opts = Object.assign({ per: 20, indent: true, digits: "kanji",
lower: true, head: true, title: "", name: ""}, opts || {});
var flags = { halfKana: false, bad: []};
var src = String(text == null? "": text).replace(/\r\n?/g, "\n");
var allChars = Array.from(src);
var truncated = allChars.length > MAX_CHARS;
if (truncated) src = allChars.slice(0, MAX_CHARS).join("");
var bodyLines = [], charCount = 0;
if (src.trim() === "" && src.indexOf("\n") < 0) {
bodyLines = [];
} else {
src.split("\n").forEach(function (para) {
if (para === "") { bodyLines.push([]); return;}
var cells = tokenize(para, opts, flags);
cells.forEach(function (c) {
if (!c.space) charCount += Array.from(c.ch).length;
});
layoutParagraph(cells, opts.per, opts.indent).forEach(function (l) {
l.forEach(function (c) { charCount += Array.from(c.hung).length;});
bodyLines.push(l);
});
});
}
var warnings = [];
if (truncated) warnings.push("文章が長いため、先頭" + MAX_CHARS + "字までを配置しています。");
if (flags.halfKana) warnings.push("半角カタカナを全角に直しました。");
if (flags.bad.length) warnings.push("表示できない文字: " + flags.bad.join(" "));
var headLines = [];
var titleStart = opts.per === 20? 2: 1;
if (opts.head) {
var title = Array.from(String(opts.title || ""));
var name = Array.from(String(opts.name || ""));
var tMax = opts.per - titleStart - 1, nMax = opts.per - 3;
if (title.length > tMax) { warnings.push("題名が長すぎます（最大" + tMax + "字）"); title = title.slice(0, tMax);}
if (name.length > nMax) { warnings.push("氏名が長すぎます（最大" + nMax + "字）"); name = name.slice(0, nMax);}
var tLine = [], nLine = [], r;
for (r = 0; r < opts.per; r++) { tLine.push({ ch: "", hung: ""}); nLine.push({ ch: "", hung: ""});}
title.forEach(function (c, idx) { tLine[titleStart + idx] = { ch: c, hung: ""};});
name.forEach(function (c, idx) {
nLine[opts.per - 2 - (name.length - 1) + idx] = { ch: c, hung: ""};
});
headLines = [[], tLine, nLine, []];
}
var lines = headLines.concat(bodyLines);
var pages = [];
for (var p = 0; p < Math.max(1, Math.ceil(lines.length / 20)); p++) {
pages.push(lines.slice(p * 20, p * 20 + 20));
}
return { lines: lines, bodyLines: bodyLines, pages: pages,
pageCount: pages.length, charCount: charCount,
warnings: warnings, titleStart: titleStart};
}

function geometry(paper, per) {
var sizes = { A4: [297, 210], B4: [364, 257]};
var s = sizes[paper] || sizes.A4;
var cellMm = Math.floor(((s[1] - 30) / 20) * 10) / 10;
return {
paperWmm: s[0], paperHmm: s[1], cellMm: cellMm,
pxW: Math.round(s[0] / 25.4 * 300), pxH: Math.round(s[1] / 25.4 * 300),
ptW: Math.round(s[0] / 25.4 * 72 * 100) / 100,
ptH: Math.round(s[1] / 25.4 * 72 * 100) / 100,
gridWmm: 20 * cellMm, gridHmm: per * cellMm,
gridRightMm: (s[0] + 20 * cellMm) / 2, gridTopMm: 15
};
}

/* --- PNG pHYs / CRC32 --- */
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
for (var i = 0; i < bytes.length; i++) {
crc = CRC_TABLE[(crc ^ bytes[i]) & 0xFF] ^ (crc >>> 8);
}
return (crc ^ 0xFFFFFFFF) >>> 0;
}
function addPhys(png, dpi) {
var ppm = Math.round(dpi / 0.0254);
var chunk = new Uint8Array(4 + 4 + 9 + 4);
var dv = new DataView(chunk.buffer);
dv.setUint32(0, 9);
chunk.set([0x70, 0x48, 0x59, 0x73], 4); // pHYs
dv.setUint32(8, ppm); dv.setUint32(12, ppm); chunk[16] = 1;
dv.setUint32(17, crc32(chunk.subarray(4, 17)));
// IHDR は 8(署名)+4+4+13+4 = 33 バイト目まで
var out = new Uint8Array(png.length + chunk.length);
out.set(png.subarray(0, 33), 0);
out.set(chunk, 33);
out.set(png.subarray(33), 33 + chunk.length);
return out;
}

/* --- 最小の画像PDF（JPEG埋め込み） ---
pages: [{jpeg:Uint8Array, pxW, pxH, ptW, ptH}] */
function makePdf(pages) {
var enc = new TextEncoder();
var chunks = [], offsets = [], pos = 0;
function push(data) {
var b = typeof data === "string"? enc.encode(data): data;
chunks.push(b); pos += b.length;
}
function obj(n, body) {
offsets[n] = pos;
push(n + " 0 obj\n"); push(body); push("\nendobj\n");
}
var nObj = 2 + pages.length * 3;
push("%PDF-1.4\n%\xE2\xE3\xCF\xD3\n");
var kids = pages.map(function (_, i) { return (3 + i * 3) + " 0 R";}).join(" ");
obj(1, "<< /Type /Catalog /Pages 2 0 R >>");
obj(2, "<< /Type /Pages /Kids [" + kids + "] /Count " + pages.length + " >>");
pages.forEach(function (pg, i) {
var pageObj = 3 + i * 3, contObj = pageObj + 1, imgObj = pageObj + 2;
obj(pageObj, "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 " + pg.ptW + " " + pg.ptH +
"] /Resources << /XObject << /Im0 " + imgObj + " 0 R >> >> /Contents " + contObj + " 0 R >>");
var content = "q " + pg.ptW + " 0 0 " + pg.ptH + " 0 0 cm /Im0 Do Q";
obj(contObj, "<< /Length " + content.length + " >>\nstream\n" + content + "\nendstream");
offsets[imgObj] = pos;
push(imgObj + " 0 obj\n<< /Type /XObject /Subtype /Image /Width " + pg.pxW +
" /Height " + pg.pxH + " /ColorSpace /DeviceRGB /BitsPerComponent 8 " +
"/Filter /DCTDecode /Length " + pg.jpeg.length + " >>\nstream\n");
push(pg.jpeg);
push("\nendstream\nendobj\n");
});
var xrefPos = pos;
var xref = "xref\n0 " + (nObj + 1) + "\n0000000000 65535 f \n";
for (var n = 1; n <= nObj; n++) {
xref += String(offsets[n]).padStart(10, "0") + " 00000 n \n";
}
push(xref + "trailer\n<< /Size " + (nObj + 1) + " /Root 1 0 R >>\nstartxref\n" +
xrefPos + "\n%%EOF\n");
var out = new Uint8Array(pos), o = 0;
chunks.forEach(function (b) { out.set(b, o); o += b.length;});
return out;
}

return { K: K, H: H, E: E, NI: NI, ROT: ROT, SMALL: SMALL, MAX_CHARS: MAX_CHARS,
tokenize: tokenize, layout: layout, geometry: geometry,
crc32: crc32, addPhys: addPhys, makePdf: makePdf};
});
