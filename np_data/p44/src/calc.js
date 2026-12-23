/* 祝日入り印刷カレンダー: 計算部品（純粋関数）。外部ライブラリなし。
   祝日は国民の祝日に関する法律の規則から計算する（2020〜2060年）。
   六曜は旧暦の朔日の表（rokuyo-table.json、2020〜2031年分）から引く目安。 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.PrintCalCalc = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  var WD = '日月火水木金土';
  var ROKUYO = ['大安', '赤口', '先勝', '友引', '先負', '仏滅'];
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function ymd(y, m, d) { return y + '-' + pad(m) + '-' + pad(d); }
  function parts(s) { return [+s.slice(0, 4), +s.slice(5, 7), +s.slice(8, 10)]; }
  function toUTC(s) { var p = parts(s); return Date.UTC(p[0], p[1] - 1, p[2]); }
  function fromUTC(t) { var x = new Date(t); return ymd(x.getUTCFullYear(), x.getUTCMonth() + 1, x.getUTCDate()); }
  function addDays(s, n) { return fromUTC(toUTC(s) + n * 86400000); }
  function diffDays(a, b) { return Math.round((toUTC(b) - toUTC(a)) / 86400000); }
  function dow(s) { return new Date(toUTC(s)).getUTCDay(); }
  function lastDay(y, m) { return new Date(Date.UTC(y, m, 0)).getUTCDate(); }

  function springEquinox(y) {
    return Math.floor(20.8431 + 0.242194 * (y - 1980) - Math.floor((y - 1980) / 4));
  }
  function autumnEquinox(y) {
    return Math.floor(23.2488 + 0.242194 * (y - 1980) - Math.floor((y - 1980) / 4));
  }
  function nthMonday(y, m, n) {
    var firstDow = dow(ymd(y, m, 1));
    var firstMon = 1 + ((1 - firstDow + 7) % 7);
    return ymd(y, m, firstMon + 7 * (n - 1));
  }
  var cache = {};
  function holidays(y) {
    if (cache[y]) return cache[y];
    var base = {};
    function put(s, name) { base[s] = name; }
    put(ymd(y, 1, 1), '元日');
    put(nthMonday(y, 1, 2), '成人の日');
    put(ymd(y, 2, 11), '建国記念の日');
    put(ymd(y, 2, 23), '天皇誕生日');
    put(ymd(y, 3, springEquinox(y)), '春分の日');
    put(ymd(y, 4, 29), '昭和の日');
    put(ymd(y, 5, 3), '憲法記念日');
    put(ymd(y, 5, 4), 'みどりの日');
    put(ymd(y, 5, 5), 'こどもの日');
    if (y === 2020) { put(ymd(y, 7, 23), '海の日'); put(ymd(y, 7, 24), 'スポーツの日'); put(ymd(y, 8, 10), '山の日'); }
    else if (y === 2021) { put(ymd(y, 7, 22), '海の日'); put(ymd(y, 7, 23), 'スポーツの日'); put(ymd(y, 8, 8), '山の日'); }
    else {
      put(nthMonday(y, 7, 3), '海の日');
      put(ymd(y, 8, 11), '山の日');
      put(nthMonday(y, 10, 2), 'スポーツの日');
    }
    put(nthMonday(y, 9, 3), '敬老の日');
    put(ymd(y, 9, autumnEquinox(y)), '秋分の日');
    put(ymd(y, 11, 3), '文化の日');
    put(ymd(y, 11, 23), '勤労感謝の日');
    var h = {}, k;
    for (k in base) h[k] = base[k];
    // 国民の休日: 前日と翌日がともに祝日（振替休日を除く）で、自身が祝日でも日曜でもない日
    var t = toUTC(ymd(y, 1, 1)), end = toUTC(ymd(y, 12, 31));
    for (; t <= end; t += 86400000) {
      var s = fromUTC(t);
      if (h[s] || dow(s) === 0) continue;
      if (base[addDays(s, -1)] && base[addDays(s, 1)]) h[s] = '国民の休日';
    }
    // 振替休日: 日曜の祝日の後で最初の「祝日でない日」
    Object.keys(base).filter(function (s) { return dow(s) === 0; }).sort().forEach(function (s) {
      var d = addDays(s, 1);
      while (h[d]) d = addDays(d, 1);
      h[d] = '振替休日';
    });
    cache[y] = h;
    return h;
  }
  function holidayName(s) { return holidays(+s.slice(0, 4))[s] || null; }
  function holidayList(y) {
    var h = holidays(y);
    return Object.keys(h).sort().map(function (s) {
      return { date: s, dow: WD.charAt(dow(s)), name: h[s] };
    });
  }
  // 春分・秋分は前年2月ごろの告示で決まるため、それより前は暫定
  function isProvisional(y, today) { return today < ymd(y - 1, 2, 10); }
  function wareki(y) {
    if (y < 2019) return '';
    return y === 2019 ? '令和元年' : '令和' + (y - 2018) + '年';
  }
  function monthRows(y, m, weekStart) { // weekStart: 0=日曜, 1=月曜
    var offset = (dow(ymd(y, m, 1)) - weekStart + 7) % 7;
    return Math.ceil((offset + lastDay(y, m)) / 7);
  }
  /* 六曜。months は [[朔日, 旧暦の月, 閏月なら1], ...]。範囲外は null。 */
  function rokuyo(date, months) {
    if (!months || !months.length) return null;
    var lo = 0, hi = months.length;
    while (lo < hi) {
      var mid = (lo + hi) >> 1;
      if (months[mid][0] <= date) lo = mid + 1; else hi = mid;
    }
    var i = lo - 1;
    if (i < 0) return null;
    var lunarDay = diffDays(months[i][0], date) + 1;
    if (lunarDay > 30) return null; // 表の範囲を超えている
    return ROKUYO[(months[i][1] + lunarDay) % 6];
  }
  /* 予定の展開: 表示中の年月 (y, m) に当たる日付の一覧。
     event: {date:'YYYY-MM-DD', text, color, repeat:'none'|'weekly'|'monthly'|'yearly'} */
  function expandEvent(ev, y, m) {
    var out = [], p = parts(ev.date), d;
    if (ev.repeat === 'weekly') {
      for (d = 1; d <= lastDay(y, m); d++) {
        var s = ymd(y, m, d);
        if (s >= ev.date && dow(s) === dow(ev.date)) out.push(s);
      }
    } else if (ev.repeat === 'monthly') {
      if (p[2] <= lastDay(y, m)) {
        var s2 = ymd(y, m, p[2]);
        if (s2 >= ev.date) out.push(s2);
      }
    } else if (ev.repeat === 'yearly') {
      if (p[1] === m && p[2] <= lastDay(y, m)) {
        var s3 = ymd(y, m, p[2]);
        if (s3 >= ev.date) out.push(s3);
      }
    } else if (p[0] === y && p[1] === m) {
      out.push(ev.date);
    }
    return out;
  }
  function eventsByDate(events, y, m) {
    var map = {};
    events.forEach(function (ev) {
      expandEvent(ev, y, m).forEach(function (s) {
        (map[s] = map[s] || []).push(ev);
      });
    });
    return map;
  }
  // PDF書き出し（1ページ、JPEG埋め込み）。No.43と同じ自前方式。
  function buildPdf(jpeg, width, height, pageW, pageH) {
    var enc = new TextEncoder(), chunks = [], offsets = {}, pos = 0;
    function push(bytes) { chunks.push(bytes); pos += bytes.length; }
    function pushStr(s) { push(enc.encode(s)); }
    function obj(id, body) {
      offsets[id] = pos; pushStr(id + ' 0 obj\n');
      if (typeof body === 'string') pushStr(body); else body();
      pushStr('\nendobj\n');
    }
    pushStr('%PDF-1.4\n%'); push(new Uint8Array([0xe2, 0xe3, 0xcf, 0xd3])); pushStr('\n');
    obj(1, '<< /Type /Catalog /Pages 2 0 R >>');
    obj(2, '<< /Type /Pages /Kids [3 0 R] /Count 1 >>');
    var W = pageW.toFixed(2), H = pageH.toFixed(2);
    obj(3, '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ' + W + ' ' + H +
      '] /Resources << /XObject << /Im0 5 0 R >> >> /Contents 4 0 R >>');
    var content = 'q ' + W + ' 0 0 ' + H + ' 0 0 cm /Im0 Do Q';
    obj(4, function () { pushStr('<< /Length ' + content.length + ' >>\nstream\n' + content + '\nendstream'); });
    obj(5, function () {
      pushStr('<< /Type /XObject /Subtype /Image /Width ' + width + ' /Height ' + height +
        ' /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ' +
        jpeg.length + ' >>\nstream\n');
      push(jpeg); pushStr('\nendstream');
    });
    var xrefPos = pos;
    pushStr('xref\n0 6\n0000000000 65535 f \n');
    for (var id = 1; id < 6; id++) pushStr(String(offsets[id]).padStart(10, '0') + ' 00000 n \n');
    pushStr('trailer << /Size 6 /Root 1 0 R >>\nstartxref\n' + xrefPos + '\n%%EOF\n');
    var total = chunks.reduce(function (a, c) { return a + c.length; }, 0);
    var out = new Uint8Array(total), at = 0;
    chunks.forEach(function (c) { out.set(c, at); at += c.length; });
    return out;
  }
  return { ymd: ymd, addDays: addDays, diffDays: diffDays, dow: dow, lastDay: lastDay,
           springEquinox: springEquinox, autumnEquinox: autumnEquinox,
           holidays: holidays, holidayName: holidayName, holidayList: holidayList,
           isProvisional: isProvisional, wareki: wareki, monthRows: monthRows,
           rokuyo: rokuyo, ROKUYO: ROKUYO, expandEvent: expandEvent,
           eventsByDate: eventsByDate, buildPdf: buildPdf };
});
