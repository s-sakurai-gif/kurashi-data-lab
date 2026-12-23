/*
 * holiday-rules.js  年別の連休カレンダー（くらしデータラボ /renkyu-calendar-by-year/）
 *
 * 祝日の規則を実装する唯一の場所。ブラウザと Node の両方で読める（UMD）。
 * 生成スクリプト（tools/build-renkyu.js）・突き合わせ（check-holidays.js）・単体テストが
 * すべてこのファイルの関数を使う。祝日の規則を別の場所に書かない。
 *
 * 根拠: 国民の祝日に関する法律（昭和23年法律第178号）第2条・第3条。
 * 春分・秋分の日は 1980〜2099年に有効な近似式（国立天文台の暦要項が正式。2028年以降は暫定）。
 * 日付は "YYYY-MM-DD" の文字列。曜日は UTC の暦計算で出す（端末のタイムゾーンに依存しない）。
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.RenkyuRules = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // 内閣府CSVに掲載された年（毎年2月に1年足す）。これ以外の年は「暫定」。
  var CONFIRMED_YEARS = [2026, 2027];
  var WD = "日月火水木金土";

  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function ymd(y, m, d) { return y + "-" + pad(m) + "-" + pad(d); }
  function toUTC(s) {
    return Date.UTC(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10));
  }
  function fromUTC(t) {
    var x = new Date(t);
    return ymd(x.getUTCFullYear(), x.getUTCMonth() + 1, x.getUTCDate());
  }
  function addDays(s, n) { return fromUTC(toUTC(s) + n * 86400000); }
  function dow(s) { return new Date(toUTC(s)).getUTCDay(); } // 0=日
  function diffDays(a, b) { return Math.round((toUTC(b) - toUTC(a)) / 86400000); }
  function yearOf(s) { return +s.slice(0, 4); }
  function md(s) { return +s.slice(5, 7) + "/" + +s.slice(8, 10); }
  function mdw(s) { return md(s) + "(" + WD.charAt(dow(s)) + ")"; }

  function springEquinox(y) {
    return Math.floor(20.8431 + 0.242194 * (y - 1980) - Math.floor((y - 1980) / 4));
  }
  function autumnEquinox(y) {
    return Math.floor(23.2488 + 0.242194 * (y - 1980) - Math.floor((y - 1980) / 4));
  }
  // 第n月曜 = 1日の曜日から求めた最初の月曜 + 7×(n−1)
  function nthMonday(y, m, n) {
    var first = ymd(y, m, 1);
    var firstMon = 1 + ((1 - dow(first) + 7) % 7);
    return ymd(y, m, firstMon + 7 * (n - 1));
  }

  function checkYear(y) {
    if (!(y >= 1980 && y <= 2099)) throw new RangeError("year out of range: " + y);
  }

  var cache = {};
  function holidays(y) {
    checkYear(y);
    if (cache[y]) return cache[y];
    var h = {};
    var base = {};
    function put(s, name) { base[s] = name; }
    put(ymd(y, 1, 1), "元日");
    put(nthMonday(y, 1, 2), "成人の日");
    put(ymd(y, 2, 11), "建国記念の日");
    put(ymd(y, 2, 23), "天皇誕生日");
    put(ymd(y, 3, springEquinox(y)), "春分の日");
    put(ymd(y, 4, 29), "昭和の日");
    put(ymd(y, 5, 3), "憲法記念日");
    put(ymd(y, 5, 4), "みどりの日");
    put(ymd(y, 5, 5), "こどもの日");
    put(nthMonday(y, 7, 3), "海の日");
    put(ymd(y, 8, 11), "山の日");
    put(nthMonday(y, 9, 3), "敬老の日");
    put(ymd(y, 9, autumnEquinox(y)), "秋分の日");
    put(nthMonday(y, 10, 2), "スポーツの日");
    put(ymd(y, 11, 3), "文化の日");
    put(ymd(y, 11, 23), "勤労感謝の日");
    var k;
    for (k in base) h[k] = base[k];
    // 国民の休日: 前日と翌日がともに「国民の祝日」（振替休日は含まない）で、
    // 自身が祝日でなく日曜でもない日
    var t = toUTC(ymd(y, 1, 1)), end = toUTC(ymd(y, 12, 31));
    for (; t <= end; t += 86400000) {
      var s = fromUTC(t);
      if (h[s] || dow(s) === 0) continue;
      if (base[addDays(s, -1)] && base[addDays(s, 1)]) h[s] = "休日（国民の休日）";
    }
    // 振替休日: 日曜の祝日ごとに翌日から進み、祝日（振替を含む）でない最初の日
    var sundays = [];
    for (k in base) if (dow(k) === 0) sundays.push(k);
    sundays.sort();
    sundays.forEach(function (s) {
      var d = addDays(s, 1);
      while (h[d]) d = addDays(d, 1);
      h[d] = "休日（振替）";
    });
    cache[y] = h;
    return h;
  }

  function holidayName(s) {
    return holidays(yearOf(s))[s] || null;
  }
  function isOff(s) {
    var w = dow(s);
    return w === 0 || w === 6 || holidayName(s) !== null;
  }

  function uniqueNames(from, to) {
    var out = [], d = from;
    for (; d <= to; d = addDays(d, 1)) {
      var n = holidayName(d);
      if (n && out.indexOf(n) < 0) out.push(n);
    }
    return out;
  }

  // 範囲 [from, to] の日付を並べる
  function range(from, to) {
    var out = [];
    for (var d = from; d <= to; d = addDays(d, 1)) out.push(d);
    return out;
  }

  // 三連休以上の並び。前年12/15〜翌年1/15の範囲で連続する休みの最大の並びを求め、
  // 開始日が y 年で長さが minDays 以上のものを返す。
  function runs(y, minDays) {
    checkYear(y - 1); checkYear(y + 1);
    var days = range(ymd(y - 1, 12, 15), ymd(y + 1, 1, 15));
    var out = [], i = 0;
    while (i < days.length) {
      if (!isOff(days[i])) { i++; continue; }
      var j = i;
      while (j + 1 < days.length && isOff(days[j + 1])) j++;
      var start = days[i], endd = days[j], n = j - i + 1;
      if (yearOf(start) === y && n >= minDays) {
        out.push({ start: start, end: endd, days: n, names: uniqueNames(start, endd) });
      }
      i = j + 1;
    }
    return out;
  }

  // 有給を連続する k 個の出勤日に当てたときの並び（まとめ済み）。
  // 窓 = 前の出勤日の翌日 〜 k 個を過ぎた次の出勤日の前日。
  // 条件: 開始日が y 年、長さ >= minDays、祝日を1日以上含む。
  // 日付が重なる窓を1グループにし、最長（同じ長さなら開始が早い方）を代表にする。
  function leaveWindows(y, k, minDays) {
    checkYear(y - 1); checkYear(y + 1);
    var days = range(ymd(y - 1, 12, 1), ymd(y + 1, 1, 31));
    var w = days.filter(function (d) { return !isOff(d); });
    var wins = [];
    for (var j = 1; j + k < w.length; j++) {
      var start = addDays(w[j - 1], 1);
      var endd = addDays(w[j + k], -1);
      var n = diffDays(start, endd) + 1;
      if (yearOf(start) !== y || n < minDays) continue;
      var names = uniqueNames(start, endd);
      if (!names.length) continue;
      wins.push({
        start: start, end: endd, days: n,
        leave: w.slice(j, j + k), names: names
      });
    }
    wins.sort(function (a, b) { return a.start < b.start ? -1 : a.start > b.start ? 1 : 0; });
    var groups = [], cur = null, curEnd = "";
    wins.forEach(function (x) {
      if (cur && x.start <= curEnd) {
        cur.push(x);
        if (x.end > curEnd) curEnd = x.end;
      } else {
        cur = [x]; curEnd = x.end; groups.push(cur);
      }
    });
    return groups.map(function (g) {
      var best = g[0];
      g.forEach(function (x) { if (x.days > best.days) best = x; });
      var alts = g.filter(function (x) { return x !== best && x.days === best.days; })
        .map(function (x) { return { start: x.start, end: x.end, days: x.days, leave: x.leave }; });
      return {
        start: best.start, end: best.end, days: best.days,
        leave: best.leave, names: best.names, alts: alts
      };
    });
  }

  function isConfirmed(y, confirmed) {
    return (confirmed || CONFIRMED_YEARS).indexOf(y) >= 0;
  }

  return {
    CONFIRMED_YEARS: CONFIRMED_YEARS,
    springEquinox: springEquinox, autumnEquinox: autumnEquinox,
    holidays: holidays, holidayName: holidayName, isOff: isOff,
    runs: runs, leaveWindows: leaveWindows, isConfirmed: isConfirmed,
    dow: dow, mdw: mdw, md: md, addDays: addDays, yearOf: yearOf
  };
});
