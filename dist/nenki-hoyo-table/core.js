/* No.9 年忌法要の早見表: 純粋な日付計算（画面に依存しない）。
   ブラウザでは window.NenkiCore、Node では module.exports。 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.NenkiCore = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";
  var WD = ["日", "月", "火", "水", "木", "金", "土"];
  // 忌日法要: 命日を1日目として数える（offset = 日数-1）
  var KIJITSU = [
    ["初七日", 6], ["二七日", 13], ["三七日", 20], ["四七日", 27],
    ["五七日", 34], ["六七日", 41], ["七七日（四十九日）", 48], ["百か日", 99]
  ];
  // 年忌法要: [名前, 満年数, 任意表示か, 備考]
  var NENKI = [
    ["一周忌", 1, false, ""], ["三回忌", 2, false, ""], ["七回忌", 6, false, ""],
    ["十三回忌", 12, false, ""], ["十七回忌", 16, false, ""], ["二十三回忌", 22, false, ""],
    ["二十五回忌", 24, true, "地域・宗派で行う場合があります"],
    ["二十七回忌", 26, false, ""], ["三十三回忌", 32, false, "弔い上げとする例が多いとされます"],
    ["三十七回忌", 36, false, ""], ["四十三回忌", 42, false, ""], ["四十七回忌", 46, false, ""],
    ["五十回忌", 49, false, "弔い上げとする例もあるとされます"]
  ];
  var ERAS = [ // [元号, 開始年, 開始月, 開始日]
    ["令和", 2019, 5, 1], ["平成", 1989, 1, 8], ["昭和", 1926, 12, 25],
    ["大正", 1912, 7, 30], ["明治", 1868, 1, 25]
  ];

  function isLeap(y) { return (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0; }
  function daysInMonth(y, m) {
    return [31, isLeap(y) ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1];
  }
  function parseISO(s) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(s || "").trim());
    if (!m) return null;
    var y = +m[1], mo = +m[2], d = +m[3];
    if (mo < 1 || mo > 12 || d < 1 || d > daysInMonth(y, mo)) return null;
    return { y: y, m: mo, d: d };
  }
  function toISO(p) {
    function z(n) { return (n < 10 ? "0" : "") + n; }
    return p.y + "-" + z(p.m) + "-" + z(p.d);
  }
  function utcMs(p) { return Date.UTC(p.y, p.m - 1, p.d); }
  function fromMs(ms) {
    var t = new Date(ms);
    return { y: t.getUTCFullYear(), m: t.getUTCMonth() + 1, d: t.getUTCDate() };
  }
  function addDays(p, n) { return fromMs(utcMs(p) + n * 86400000); }
  function weekday(p) { return new Date(utcMs(p)).getUTCDay(); }
  function addYears(p, n) {
    var y = p.y + n, d = p.d, adjusted = false;
    if (p.m === 2 && p.d === 29 && !isLeap(y)) { d = 28; adjusted = true; }
    return { date: { y: y, m: p.m, d: d }, adjusted: adjusted };
  }
  function wareki(p) {
    for (var i = 0; i < ERAS.length; i++) {
      var e = ERAS[i];
      if (utcMs(p) >= Date.UTC(e[1], e[2] - 1, e[3])) {
        var n = p.y - e[1] + 1;
        return e[0] + (n === 1 ? "元" : n) + "年" + p.m + "月" + p.d + "日";
      }
    }
    return "";
  }
  function fmt(p) { return p.y + "年" + p.m + "月" + p.d + "日（" + WD[weekday(p)] + "）"; }
  // 日付D以前で最も近い土曜・日曜。命日以前になる候補は出さない。
  function weekendCandidates(death, target) {
    var out = [];
    [6, 0].forEach(function (wd) {
      var back = (weekday(target) - wd + 7) % 7;
      var cand = addDays(target, -back);
      if (utcMs(cand) > utcMs(death)) out.push(cand);
    });
    out.sort(function (a, b) { return utcMs(a) - utcMs(b); });
    return out;
  }
  function validate(s) {
    if (!String(s || "").trim()) return "亡くなった日を入れてください";
    var p = parseISO(s);
    if (!p) return "日付の形式が正しくありません（例: 2023-04-10）";
    if (p.y < 1900 || p.y > 2100) return "1900〜2100年の範囲で入れてください";
    return "";
  }
  function buildTable(deathISO, opts) {
    opts = opts || {};
    var death = parseISO(deathISO);
    if (!death) return null;
    function row(name, span, date, note) {
      return {
        name: name, span: span, iso: toISO(date), date: fmt(date),
        wareki: wareki(date), note: note || "",
        weekend: opts.weekend === false ? [] :
          weekendCandidates(death, date).map(function (c) { return fmt(c); })
      };
    }
    var kijitsu = KIJITSU.map(function (k) {
      return row(k[0], "命日を1日目として" + (k[1] + 1) + "日目", addDays(death, k[1]), "");
    });
    var nenki = NENKI.filter(function (n) { return opts.showOptional || !n[2]; })
      .map(function (n) {
        var r = addYears(death, n[1]);
        var note = n[3];
        if (r.adjusted) note = (note ? note + "。" : "") + "2月29日のため28日で表示";
        return row(n[0], "満" + n[1] + "年後", r.date, note);
      });
    return {
      deathISO: toISO(death), death: fmt(death), deathWareki: wareki(death),
      kijitsu: kijitsu, nenki: nenki
    };
  }
  function toText(t) {
    var lines = ["命日: " + t.death + "（" + t.deathWareki + "）", "", "忌日法要"];
    t.kijitsu.forEach(function (r) { lines.push(r.name + "\t" + r.span + "\t" + r.date + "\t" + r.wareki); });
    lines.push("", "年忌法要");
    t.nenki.forEach(function (r) {
      lines.push(r.name + "\t" + r.span + "\t" + r.date + "\t" + r.wareki + (r.note ? "\t" + r.note : ""));
    });
    return lines.join("\n");
  }
  function toCsv(t) {
    function q(s) { return '"' + String(s).replace(/"/g, '""') + '"'; }
    var rows = [["区分", "法要名", "数え方", "日付", "和暦", "週末候補", "備考"]];
    t.kijitsu.forEach(function (r) {
      rows.push(["忌日法要", r.name, r.span, r.date, r.wareki, r.weekend.join(" / "), r.note]);
    });
    t.nenki.forEach(function (r) {
      rows.push(["年忌法要", r.name, r.span, r.date, r.wareki, r.weekend.join(" / "), r.note]);
    });
    return "﻿" + rows.map(function (r) { return r.map(q).join(","); }).join("\r\n") + "\r\n";
  }
  return {
    KIJITSU: KIJITSU, NENKI: NENKI, parseISO: parseISO, addDays: addDays,
    addYears: addYears, wareki: wareki, fmt: fmt, weekendCandidates: weekendCandidates,
    validate: validate, buildTable: buildTable, toText: toText, toCsv: toCsv
  };
});
