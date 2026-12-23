/* p19 ごみ出し日を毎週のカレンダー予定にする（ICS）: 計算部品（純粋関数）。
   祝日の規則は国民の祝日に関する法律に基づく自前実装。ライブラリなし。
   日付はすべて暦日として Date.UTC で扱い、端末のタイムゾーンに依存しない。 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.GarbageIcs = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  var DAY = 86400000;
  var CONFIRMED_UNTIL = 2027; // 内閣府が公表済みの年（2026-12-24確認）

  function utc(y, m, d) { return Date.UTC(y, m - 1, d); }
  function parts(t) { var d = new Date(t); return { y: d.getUTCFullYear(), m: d.getUTCMonth() + 1, d: d.getUTCDate(), wd: d.getUTCDay() }; }
  function fmt(t) {
    var p = parts(t);
    return p.y + '-' + String(p.m).padStart(2, '0') + '-' + String(p.d).padStart(2, '0');
  }
  function parseDate(s) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(s || ''));
    if (!m) return null;
    var t = utc(+m[1], +m[2], +m[3]), p = parts(t);
    if (p.y !== +m[1] || p.m !== +m[2] || p.d !== +m[3]) return null;
    return t;
  }
  function daysInMonth(y, m) { return new Date(Date.UTC(y, m, 0)).getUTCDate(); }
  // 期間の終了日: 開始日+monthsか月-1日（同じ日が無い月は月末日に丸めてから1日引く）
  function periodEnd(start, months) {
    var p = parts(start);
    var total = (p.m - 1) + months;
    var y = p.y + Math.floor(total / 12), m = total % 12 + 1;
    var d = Math.min(p.d, daysInMonth(y, m));
    return utc(y, m, d) - DAY;
  }

  /* ---- 祝日（2022〜2050年） ---- */
  function nthMonday(y, m, n) {
    var first = new Date(utc(y, m, 1)).getUTCDay();
    return utc(y, m, 1 + ((1 - first + 7) % 7) + 7 * (n - 1));
  }
  function equinoxDay(y, autumn) {
    var base = autumn ? 23.2488 : 20.8431;
    return Math.floor(base + 0.242194 * (y - 1980) - Math.floor((y - 1980) / 4));
  }
  // その年の「国民の祝日」本体（振替・国民の休日を含まない）の集合 {時刻: 名称}
  function baseHolidays(y) {
    var h = {};
    function add(m, d, name) { h[utc(y, m, d)] = name; }
    add(1, 1, '元日'); add(2, 11, '建国記念の日'); add(2, 23, '天皇誕生日');
    add(4, 29, '昭和の日'); add(5, 3, '憲法記念日'); add(5, 4, 'みどりの日');
    add(5, 5, 'こどもの日'); add(8, 11, '山の日'); add(11, 3, '文化の日');
    add(11, 23, '勤労感謝の日');
    h[nthMonday(y, 1, 2)] = '成人の日';
    h[nthMonday(y, 7, 3)] = '海の日';
    h[nthMonday(y, 9, 3)] = '敬老の日';
    h[nthMonday(y, 10, 2)] = 'スポーツの日';
    add(3, equinoxDay(y, false), '春分の日');
    add(9, equinoxDay(y, true), '秋分の日');
    return h;
  }
  var holidayCache = {};
  // 振替休日・国民の休日を含む休日集合 {時刻: 名称}
  function holidays(y) {
    if (holidayCache[y]) return holidayCache[y];
    var base = baseHolidays(y), out = {}, t;
    for (t in base) out[t] = base[t];
    // 国民の休日: 前日・翌日が祝日で、自分は祝日でも日曜でもない平日
    for (var d = utc(y, 1, 1); d <= utc(y, 12, 31); d += DAY) {
      if (!base[d] && new Date(d).getUTCDay() !== 0 && base[d - DAY] && base[d + DAY]) {
        out[d] = '国民の休日';
      }
    }
    // 振替休日: 祝日が日曜なら、その後で最初に祝日でない日
    for (t in base) {
      var tt = +t;
      if (new Date(tt).getUTCDay() === 0) {
        var s = tt + DAY;
        while (base[s] || out[s]) s += DAY;
        out[s] = '振替休日';
      }
    }
    holidayCache[y] = out;
    return out;
  }
  function holidayName(t) {
    var y = parts(t).y;
    return holidays(y)[t] || null;
  }

  /* ---- ルールから発生日を作る ----
     rule: {label, mode:'weekly'|'nth'|'biweekly'|'monthly', weekdays:[0-6], nth:[1-5,'last'],
            weekday, base(時刻), dom, timeMode:'allday'|'time', time:'HH:MM', dur, memo} */
  function ruleDates(rule, start, end) {
    var out = [], t, p;
    if (rule.mode === 'weekly') {
      for (t = start; t <= end; t += DAY) {
        if (rule.weekdays.indexOf(new Date(t).getUTCDay()) >= 0) out.push(t);
      }
    } else if (rule.mode === 'nth') {
      p = parts(start);
      var y = p.y, m = p.m;
      while (utc(y, m, 1) <= end) {
        rule.nth.forEach(function (n) {
          var day;
          if (n === 'last') {
            var last = daysInMonth(y, m);
            day = last - ((new Date(utc(y, m, last)).getUTCDay() - rule.weekday + 7) % 7);
          } else {
            var first = new Date(utc(y, m, 1)).getUTCDay();
            day = 1 + ((rule.weekday - first + 7) % 7) + 7 * (n - 1);
            if (day > daysInMonth(y, m)) return; // 存在しない月は生成しない
          }
          var tt = utc(y, m, day);
          if (tt >= start && tt <= end) out.push(tt);
        });
        m++; if (m > 12) { m = 1; y++; }
      }
    } else if (rule.mode === 'biweekly') {
      for (t = start; t <= end; t += DAY) {
        var diff = Math.round((t - rule.base) / DAY);
        if (((diff % 14) + 14) % 14 === 0) out.push(t);
      }
    } else if (rule.mode === 'monthly') {
      p = parts(start);
      var yy = p.y, mm = p.m;
      while (utc(yy, mm, 1) <= end) {
        if (rule.dom <= daysInMonth(yy, mm)) {
          var t2 = utc(yy, mm, rule.dom);
          if (t2 >= start && t2 <= end) out.push(t2);
        }
        mm++; if (mm > 12) { mm = 1; yy++; }
      }
    }
    out.sort(function (a, b) { return a - b; });
    return out.filter(function (x, i) { return i === 0 || x !== out[i - 1]; });
  }

  function inNenmatsu(t, ny) { // ny: {fromM,fromD,toM,toD} 年またぎ可
    if (!ny) return false;
    var p = parts(t), cur = p.m * 100 + p.d;
    var from = ny.fromM * 100 + ny.fromD, to = ny.toM * 100 + ny.toD;
    return from <= to ? (cur >= from && cur <= to) : (cur >= from || cur <= to);
  }

  /* 全ルールの予定を作る。
     opts: {start, months, hol:'keep'|'skip'|'next', nenmatsu:null|{...}}
     戻り値 {events:[{date,rule,moved,holName}], skipped:[{date,rule,reason}], end, truncated} */
  function buildEvents(rules, opts) {
    var end = periodEnd(opts.start, opts.months), truncated = false;
    var cap = utc(2050, 12, 31);
    if (end > cap) { end = cap; truncated = true; }
    var events = [], skipped = [];
    rules.forEach(function (rule) {
      ruleDates(rule, opts.start, end).forEach(function (t) {
        if (inNenmatsu(t, opts.nenmatsu)) {
          skipped.push({ date: t, rule: rule, reason: '年末年始の休止' });
          return;
        }
        var hn = holidayName(t);
        if (hn && opts.hol === 'skip') {
          skipped.push({ date: t, rule: rule, reason: '祝日（' + hn + '）のためなし' });
          return;
        }
        if (hn && opts.hol === 'next') {
          var nt = t + DAY;
          if (holidayName(nt) || inNenmatsu(nt, opts.nenmatsu)) {
            skipped.push({ date: t, rule: rule, reason: '祝日（' + hn + '）で、翌日も祝日・休止のためなし' });
            return;
          }
          events.push({ date: nt, rule: rule, moved: true, holName: hn });
          return;
        }
        events.push({ date: t, rule: rule, moved: false, holName: hn });
      });
    });
    events.sort(function (a, b) { return a.date - b.date; });
    skipped.sort(function (a, b) { return a.date - b.date; });
    return { events: events, skipped: skipped, end: end, truncated: truncated };
  }

  /* ---- ICS（RFC 5545） ---- */
  function escapeText(s) {
    return String(s == null ? '' : s)
      .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, '')
      .replace(/\\/g, '\\\\').replace(/;/g, '\\;').replace(/,/g, '\\,')
      .replace(/\r\n|\r|\n/g, '\\n');
  }
  function utf8Len(ch) {
    var c = ch.codePointAt(0);
    return c < 0x80 ? 1 : c < 0x800 ? 2 : c < 0x10000 ? 3 : 4;
  }
  // 1物理行75オクテット以内に折る（続きは空白1個+74バイトまで、多バイト文字の途中で切らない）
  function foldLine(line) {
    var out = [], cur = '', curBytes = 0, limit = 75;
    for (var ch of line) {
      var b = utf8Len(ch);
      if (curBytes + b > limit) {
        out.push(cur); cur = ' ' + ch; curBytes = 1 + b; limit = 75;
      } else { cur += ch; curBytes += b; }
    }
    out.push(cur);
    return out;
  }
  function fnv1a(str) {
    var h = 0x811c9dc5;
    for (var i = 0; i < str.length; i++) {
      h ^= str.charCodeAt(i);
      h = Math.imul(h, 0x01000193) >>> 0;
    }
    return ('0000000' + h.toString(16)).slice(-8);
  }
  function ruleKey(rule) {
    return [rule.label, rule.mode, (rule.weekdays || []).join(','), (rule.nth || []).join(','),
            rule.weekday, rule.base ? fmt(rule.base) : '', rule.dom,
            rule.timeMode, rule.time, rule.dur].join('|');
  }
  function ymd(t) { var p = parts(t); return '' + p.y + String(p.m).padStart(2, '0') + String(p.d).padStart(2, '0'); }
  function stampUTC(now) {
    var d = new Date(now);
    return '' + d.getUTCFullYear() + String(d.getUTCMonth() + 1).padStart(2, '0') +
      String(d.getUTCDate()).padStart(2, '0') + 'T' + String(d.getUTCHours()).padStart(2, '0') +
      String(d.getUTCMinutes()).padStart(2, '0') + String(d.getUTCSeconds()).padStart(2, '0') + 'Z';
  }
  // 通知の時刻（JSTの壁時計）: 前日20:00 / 当日6:30 / 当日7:00
  var ALARMS = {
    prev20: { dayOffset: -1, hh: 20, mm: 0, relAllDay: '-PT4H' },
    day630: { dayOffset: 0, hh: 6, mm: 30, relAllDay: 'PT6H30M' },
    day700: { dayOffset: 0, hh: 7, mm: 0, relAllDay: 'PT7H' }
  };
  /* events: buildEvents の events。opts: {calName, alarm:'none'|'prev20'|'day630'|'day700'|'both', now} */
  function buildIcs(events, opts) {
    var lines = ['BEGIN:VCALENDAR', 'VERSION:2.0',
      'PRODID:-//kurashidatalab.com//garbage-day-ics//JA', 'CALSCALE:GREGORIAN',
      'X-WR-CALNAME:' + escapeText(opts.calName || 'ごみ出し'),
      'X-WR-TIMEZONE:Asia/Tokyo'];
    var hasTime = events.some(function (e) { return e.rule.timeMode === 'time'; });
    if (hasTime) {
      lines.push('BEGIN:VTIMEZONE', 'TZID:Asia/Tokyo', 'BEGIN:STANDARD',
        'DTSTART:19700101T000000', 'TZOFFSETFROM:+0900', 'TZOFFSETTO:+0900',
        'TZNAME:JST', 'END:STANDARD', 'END:VTIMEZONE');
    }
    var alarmKeys = opts.alarm === 'both' ? ['prev20', 'day700']
      : (opts.alarm && opts.alarm !== 'none' ? [opts.alarm] : []);
    events.forEach(function (e) {
      var rule = e.rule;
      var title = rule.label + (e.moved ? '（祝日のため翌日）' : '');
      lines.push('BEGIN:VEVENT');
      lines.push('UID:kdl-garbage-' + fnv1a(ruleKey(rule)) + '-' + ymd(e.date) + '@kurashidatalab.com');
      lines.push('DTSTAMP:' + stampUTC(opts.now));
      lines.push('SEQUENCE:0');
      if (rule.timeMode === 'time') {
        var hm = /^(\d{2}):(\d{2})$/.exec(rule.time || '08:00');
        var startMin = (+hm[1]) * 60 + (+hm[2]);
        var endMin = startMin + (rule.dur || 30);
        var endDate = e.date + Math.floor(endMin / 1440) * DAY;
        function hmStr(mins) {
          return String(Math.floor(mins % 1440 / 60)).padStart(2, '0') +
                 String(mins % 60).padStart(2, '0') + '00';
        }
        lines.push('DTSTART;TZID=Asia/Tokyo:' + ymd(e.date) + 'T' + hmStr(startMin));
        lines.push('DTEND;TZID=Asia/Tokyo:' + ymd(endDate) + 'T' + hmStr(endMin));
      } else {
        lines.push('DTSTART;VALUE=DATE:' + ymd(e.date));
        lines.push('DTEND;VALUE=DATE:' + ymd(e.date + DAY));
      }
      lines.push('SUMMARY:' + escapeText(title));
      if (rule.memo) lines.push('DESCRIPTION:' + escapeText(rule.memo));
      lines.push('TRANSP:TRANSPARENT');
      alarmKeys.forEach(function (key) {
        var a = ALARMS[key];
        lines.push('BEGIN:VALARM', 'ACTION:DISPLAY',
          'DESCRIPTION:' + escapeText(rule.label));
        if (rule.timeMode === 'time') {
          // JSTの壁時計をUTCへ（-9時間）
          var at = e.date + a.dayOffset * DAY + (a.hh * 60 + a.mm) * 60000 - 9 * 3600000;
          lines.push('TRIGGER;VALUE=DATE-TIME:' + stampUTC(at));
        } else {
          lines.push('TRIGGER:' + a.relAllDay);
        }
        lines.push('END:VALARM');
      });
      lines.push('END:VEVENT');
    });
    lines.push('END:VCALENDAR');
    var physical = [];
    lines.forEach(function (l) { foldLine(l).forEach(function (x) { physical.push(x); }); });
    return physical.join('\r\n') + '\r\n';
  }

  return { DAY: DAY, CONFIRMED_UNTIL: CONFIRMED_UNTIL, utc: utc, parts: parts, fmt: fmt,
           parseDate: parseDate, daysInMonth: daysInMonth, periodEnd: periodEnd,
           baseHolidays: baseHolidays, holidays: holidays, holidayName: holidayName,
           ruleDates: ruleDates, inNenmatsu: inNenmatsu, buildEvents: buildEvents,
           escapeText: escapeText, foldLine: foldLine, fnv1a: fnv1a, buildIcs: buildIcs };
});
