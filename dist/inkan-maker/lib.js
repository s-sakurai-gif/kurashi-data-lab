"use strict";
/* No.31 電子印鑑 純粋関数。外部ライブラリ・外部フォントなし。 */
(function (root) {
  var MAXLEN = { round: 6, square: 12, date: 4 };
  // 使える文字: ひらがな・カタカナ・漢字（CJK統合漢字と拡張A）・英数字・々・ー・
  var ALLOWED = /^[ぁ-んァ-ヶ一-鿿㐀-䶿A-Za-z0-9々ー・]+$/u;
  function validateText(kind, text) {
    if (!text) return { ok: false, error: "文字を入れてください" };
    var chars = Array.from(text);
    if (chars.length > MAXLEN[kind]) {
      return { ok: false, error: "文字は" + MAXLEN[kind] + "字までです" };
    }
    for (var i = 0; i < chars.length; i++) {
      if (!ALLOWED.test(chars[i])) {
        return { ok: false, error: "「" + chars[i] + "」は選べません。ひらがな・カタカナ・漢字・英数字で入れてください" };
      }
    }
    return { ok: true, chars: chars };
  }
  function gridFor(kind, n) {
    if (kind === "round") {
      if (n === 1) return { cols: 1, rows: 1 };
      if (n === 2) return { cols: 1, rows: 2 };
      if (n === 3) return { cols: 1, rows: 3 };
      if (n === 4) return { cols: 2, rows: 2 };
      return { cols: 2, rows: 3 };
    }
    var cols = n <= 3 ? 1 : n <= 6 ? 2 : 3;
    return { cols: cols, rows: Math.ceil(n / cols) };
  }
  // 1マスの一辺とフォントサイズ。size=一辺px, strokePct=線の太さ%
  function layout(kind, size, strokePct, n) {
    var t = size * strokePct / 100;
    if (kind === "round") {
      var m = 0.08 * size, dIn = size - 2 * t - 2 * m;
      var g = gridFor(kind, n);
      var s = dIn / Math.sqrt(g.cols * g.cols + g.rows * g.rows);
      return { t: t, margin: m, inner: dIn, cols: g.cols, rows: g.rows, cell: s, fontSize: 0.92 * s };
    }
    var m2 = 0.06 * size, inner = size - 2 * t - 2 * m2;
    var g2 = gridFor(kind, n);
    var s2 = inner / Math.max(g2.cols, g2.rows);
    return { t: t, margin: m2, inner: inner, cols: g2.cols, rows: g2.rows, cell: s2, fontSize: 0.9 * s2 };
  }
  // 文字の配置: 右の列から左へ、各列は上から下。戻り値 [{ch, col, row}]（colは左から0）
  function placements(kind, chars) {
    var n = chars.length, g = gridFor(kind, n), out = [];
    for (var i = 0; i < n; i++) {
      var colFromRight = Math.floor(i / g.rows), row = i % g.rows;
      out.push({ ch: chars[i], col: g.cols - 1 - colFromRight, row: row });
    }
    return { cols: g.cols, rows: g.rows, items: out };
  }
  function fmtDate(iso, fmt) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || "");
    if (!m) return null;
    var y = Number(m[1]), mo = Number(m[2]), d = Number(m[3]);
    if (y < 1900 || y > 2099 || mo < 1 || mo > 12 || d < 1 || d > 31) return null;
    if (fmt === "2") return String(y % 100).padStart(2, "0") + "." + mo + "." + d;
    if (fmt === "3") {
      var key = y * 10000 + mo * 100 + d;
      if (key >= 20190501) return "R" + (y - 2018) + "." + mo + "." + d;
      if (key >= 19890108) return "H" + (y - 1988) + "." + mo + "." + d;
      return y + "." + mo + "." + d;
    }
    return y + "." + mo + "." + d;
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
  function seedOf(str) {
    var h = 2166136261;
    for (var i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); }
    return h >>> 0;
  }
  // PDF座標変換（将来のPDF押印用に検算対象として保持）
  // center: {x,y} pt, w/h: pt, thetaDeg: 反時計回り。戻り値: drawImage の左下原点
  function toPdfRect(center, w, h, thetaDeg) {
    var th = thetaDeg * Math.PI / 180, a = w / 2, b = h / 2;
    var rx = a * Math.cos(th) - b * Math.sin(th);
    var ry = a * Math.sin(th) + b * Math.cos(th);
    return { x: center.x - rx, y: center.y - ry };
  }
  var api = { MAXLEN: MAXLEN, validateText: validateText, gridFor: gridFor, layout: layout,
    placements: placements, fmtDate: fmtDate, mulberry32: mulberry32, seedOf: seedOf,
    toPdfRect: toPdfRect };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.InkanLib = api;
})(typeof window !== "undefined" ? window : globalThis);
