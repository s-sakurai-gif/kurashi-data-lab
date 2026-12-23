/* 引っ越しの二重家賃: 計算部品（画面に依存しない純粋関数）。外部ライブラリなし。
   日付は "YYYY-MM-DD" 文字列、UTCの暦計算で扱う（端末の時差に依存しない）。
   予告期間の満了日は民法の期間計算（初日不算入・暦に従う）に沿う方式。契約書の定めが優先。 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.MovingOverlapCalc = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  var WD = '日月火水木金土';
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function ymd(y, m, d) { return y + '-' + pad(m) + '-' + pad(d); }
  function parts(s) { return [+s.slice(0, 4), +s.slice(5, 7), +s.slice(8, 10)]; }
  function toUTC(s) { var p = parts(s); return Date.UTC(p[0], p[1] - 1, p[2]); }
  function fromUTC(t) { var x = new Date(t); return ymd(x.getUTCFullYear(), x.getUTCMonth() + 1, x.getUTCDate()); }
  function addDays(s, n) { return fromUTC(toUTC(s) + n * 86400000); }
  function diffDays(a, b) { return Math.round((toUTC(b) - toUTC(a)) / 86400000); }
  function dow(s) { return new Date(toUTC(s)).getUTCDay(); }
  function lastDay(y, m) { return new Date(Date.UTC(y, m, 0)).getUTCDate(); }
  function monthEnd(s) { var p = parts(s); return ymd(p[0], p[1], lastDay(p[0], p[1])); }
  function isValidDate(s) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(String(s || ''))) return false;
    return fromUTC(toUTC(s)) === s;
  }
  function fmtDate(s) {
    var p = parts(s);
    return p[0] + '年' + p[1] + '月' + p[2] + '日（' + WD.charAt(dow(s)) + '）';
  }
  // 月を足す（足した先に同じ日が無ければ末日）
  function addMonths(s, n) {
    var p = parts(s), total = p[0] * 12 + (p[1] - 1) + n;
    var y = Math.floor(total / 12), m = total % 12 + 1;
    return ymd(y, m, Math.min(p[2], lastDay(y, m)));
  }
  // 予告の満了日: 通知日 notice、期間 n（unit: 'month'|'day'）
  function expiry(notice, n, unit) {
    if (unit === 'day') return addDays(notice, n);
    var s = addDays(notice, 1); // 起算日（初日不算入）
    var p = parts(s), total = p[0] * 12 + (p[1] - 1) + n;
    var y = Math.floor(total / 12), m = total % 12 + 1, ld = lastDay(y, m);
    if (p[2] > ld) return ymd(y, m, ld);
    return addDays(ymd(y, m, p[2]), -1);
  }
  // 通知の最終期限: expiry(N) <= target を満たす最大の N
  function deadline(target, n, unit) {
    for (var i = 0; i <= 400; i++) {
      var cand = addDays(target, -i);
      if (expiry(cand, n, unit) <= target) return cand;
    }
    return null;
  }
  /* 入力: {rentOld, endWant, notice, noticeN, noticeU, endRule('any'|'monthEnd'),
           calcMode('daily'|'monthly'), basis('actual'|'fixed30'), moveIn, free}
     戻り値: {expiry, end(E), billingEnd(Eb), rentStart(S), overlapDays, overlapYen,
              segments:[{from,to,days,denom,yen}], gapDays, deadline, late} */
  function compute(inp) {
    var exp = expiry(inp.notice, inp.noticeN, inp.noticeU);
    var target = inp.endWant > exp ? inp.endWant : exp;
    var end = inp.endRule === 'monthEnd' ? monthEnd(target) : target;
    var billingEnd = inp.calcMode === 'monthly' ? monthEnd(end) : end;
    var rentStart = addMonths(inp.moveIn, inp.free);
    var eTarget = inp.endRule === 'monthEnd' ? monthEnd(inp.endWant) : inp.endWant;
    var dl = deadline(eTarget, inp.noticeN, inp.noticeU);
    var segments = [], days = 0, yen = 0, gap = 0;
    if (rentStart > billingEnd) {
      gap = diffDays(billingEnd, rentStart) - 1;
    } else {
      var cur = rentStart;
      while (cur <= billingEnd) {
        var p = parts(cur), segEnd = monthEnd(cur);
        if (segEnd > billingEnd) segEnd = billingEnd;
        var n = diffDays(cur, segEnd) + 1;
        var denom = (inp.calcMode === 'daily' && inp.basis === 'fixed30') ? 30 : lastDay(p[0], p[1]);
        var segYen = Math.min(inp.rentOld, Math.floor(inp.rentOld * n / denom));
        segments.push({ from: cur, to: segEnd, days: n, denom: denom, yen: segYen });
        days += n; yen += segYen;
        cur = addDays(segEnd, 1);
      }
    }
    return { expiry: exp, end: end, billingEnd: billingEnd, rentStart: rentStart,
             overlapDays: days, overlapYen: yen, segments: segments, gapDays: gap,
             deadline: dl, late: inp.notice > dl, shortfall: exp > inp.endWant };
  }
  function shiftTableA(inp, today) {
    return [-14, -7, -3, 0, 3, 7, 14].map(function (d) {
      var moveIn = addDays(inp.moveIn, d);
      if (!inRange(moveIn, today)) return { shift: d, outOfRange: true };
      var r = compute(Object.assign({}, inp, { moveIn: moveIn }));
      return { shift: d, moveIn: moveIn, rentStart: r.rentStart,
               days: r.overlapDays, yen: r.overlapYen };
    });
  }
  function shiftTableB(inp, today) {
    return [0, 3, 7, 14, 30].map(function (d) {
      var notice = addDays(inp.notice, d);
      if (!inRange(notice, today)) return { shift: d, outOfRange: true };
      var r = compute(Object.assign({}, inp, { notice: notice }));
      return { shift: d, notice: notice, end: r.end, days: r.overlapDays, yen: r.overlapYen };
    });
  }
  function inRange(s, today) {
    return isValidDate(s) && s >= addDays(today, -365) && s <= addDays(today, 730);
  }
  function ics(deadlineDate) {
    var d = deadlineDate.replace(/-/g, '');
    return ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//kurashidatalab//moving-overlap-rent//JA',
      'BEGIN:VEVENT', 'UID:moving-overlap-' + d + '@kurashidatalab.com',
      'DTSTART;VALUE=DATE:' + d, 'SUMMARY:旧居の解約通知の期限',
      'DESCRIPTION:引っ越しの二重家賃の計算（くらしデータラボ）で出した目安の期限です。契約書の定めを確認してください。',
      'BEGIN:VALARM', 'TRIGGER:-P1D', 'ACTION:DISPLAY', 'DESCRIPTION:明日が旧居の解約通知の期限（目安）です',
      'END:VALARM', 'END:VEVENT', 'END:VCALENDAR'].join('\r\n') + '\r\n';
  }
  return { addDays: addDays, addMonths: addMonths, diffDays: diffDays, dow: dow,
           lastDay: lastDay, monthEnd: monthEnd, isValidDate: isValidDate, fmtDate: fmtDate,
           expiry: expiry, deadline: deadline, compute: compute,
           shiftTableA: shiftTableA, shiftTableB: shiftTableB, inRange: inRange, ics: ics };
});
