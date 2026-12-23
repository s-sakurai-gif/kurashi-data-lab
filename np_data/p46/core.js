/* No.46 サブスク棚卸し 純粋関数（自前実装・外部ライブラリなし）。
   金額換算・並べ替え・年額比較・.ics(RFC 5545)・CSV・JSON の生成と検査。 */
(function (root, factory) {
  var api = factory();
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.KDLSub = api;
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  var CYCLES = [1, 3, 6, 12];
  function roundHalfUp(x) { return Math.floor(x + 0.5); }
  function annualOf(row) { return row.price * 12 / row.cycle; }
  function monthlyOf(row) { return roundHalfUp(annualOf(row) / 12); }
  function cpuOf(row) { /* 1回あたり（円・四捨五入）。未入力 null、0回は 'unused' */
    if (row.uses === null || row.uses === undefined || row.uses === '') return null;
    if (row.uses === 0) return 'unused';
    return roundHalfUp(annualOf(row) / (12 * row.uses));
  }
  function validateRow(row) {
    var errs = {};
    var name = String(row.name == null ? '' : row.name).trim();
    if (!name) errs.name = '名前を入れてください';
    if ([...name].length > 40) errs.name = '名前は40文字までです';
    if (!Number.isInteger(row.price) || row.price < 0 || row.price > 9999999)
      errs.price = '金額は0〜9,999,999円の整数で入れてください';
    if (CYCLES.indexOf(row.cycle) < 0) errs.cycle = '支払い周期を選んでください';
    if (!(row.uses === null || row.uses === undefined || row.uses === '') &&
        (!Number.isInteger(row.uses) || row.uses < 0 || row.uses > 999))
      errs.uses = '0〜999の整数で入れてください';
    if (row.nextDate && !isRealDate(row.nextDate)) errs.nextDate = '実在する日付を入れてください';
    if (row.trial && !isRealDate(row.trialEnd || '')) errs.trialEnd = '無料体験が終わる日を入れてください';
    if (!(row.altYear === null || row.altYear === undefined || row.altYear === '') &&
        (!Number.isInteger(row.altYear) || row.altYear < 0 || row.altYear > 9999999))
      errs.altYear = '年額プランの価格は0〜9,999,999円の整数で入れてください';
    return errs;
  }
  function isRealDate(s) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(s || ''));
    if (!m) return false;
    var y = +m[1], mo = +m[2], d = +m[3];
    if (mo < 1 || mo > 12 || d < 1 || d > 31) return false;
    var dt = new Date(Date.UTC(y, mo - 1, d));
    return dt.getUTCFullYear() === y && dt.getUTCMonth() === mo - 1 && dt.getUTCDate() === d;
  }
  function labelOf(row, threshold) {
    if (row.uses === null || row.uses === undefined || row.uses === '') return '未入力';
    if (row.uses === 0) return '候補';
    /* cpu >= threshold を整数比較で: annual >= threshold*12*uses */
    return annualOf(row) >= threshold * 12 * row.uses ? '候補' : '様子見';
  }
  function sortRows(rows) {
    function group(r) {
      if (r.uses === 0) return 0;
      if (r.uses === null || r.uses === undefined || r.uses === '') return 2;
      return 1;
    }
    return rows.slice().sort(function (a, b) {
      var ga = group(a), gb = group(b);
      if (ga !== gb) return ga - gb;
      if (ga === 1) {
        /* cpu の大小を整数で: annualA*usesB と annualB*usesA */
        var lhs = annualOf(a) * b.uses, rhs = annualOf(b) * a.uses;
        if (lhs !== rhs) return rhs - lhs;
      }
      if (annualOf(a) !== annualOf(b)) return annualOf(b) - annualOf(a);
      return String(a.name).localeCompare(String(b.name), 'ja');
    });
  }
  function summarize(rows, threshold) {
    var valid = rows.filter(function (r) { return Object.keys(validateRow(r)).length === 0; });
    var annualTotal = valid.reduce(function (s, r) { return s + annualOf(r); }, 0);
    var trials = valid.filter(function (r) { return r.trial; });
    return {
      count: valid.length, annualTotal: annualTotal,
      monthlyTotal: roundHalfUp(annualTotal / 12),
      trialCount: trials.length,
      trialAnnual: trials.reduce(function (s, r) { return s + annualOf(r); }, 0),
      sorted: sortRows(valid).map(function (r) {
        return { row: r, annual: annualOf(r), monthly: monthlyOf(r),
                 cpu: cpuOf(r), label: labelOf(r, threshold) };
      })
    };
  }
  function altCompare(row) {
    if (row.altYear === null || row.altYear === undefined || row.altYear === '') return null;
    var A = annualOf(row), Y = row.altYear, out = { annual: A, altYear: Y, diff: A - Y, breakEven: null, note: '' };
    if (row.cycle === 1 && row.price > 0) {
      if (Y > 12 * row.price) out.note = '年額プランは12か月続けても安くなりません';
      else if (Y === 12 * row.price) out.note = '12か月続けると月払いと同額です（安くはなりません）';
      else {
        out.breakEven = Math.floor((Y + row.price - 1) / row.price);
        out.note = out.breakEven + 'か月以上続けるなら年額が同じか安い';
      }
    }
    return out;
  }
  /* ---- 日付 ---- */
  function parseDate(s) { var p = s.split('-'); return { y: +p[0], m: +p[1], d: +p[2] }; }
  function fmtDate(y, m, d) {
    return y + '-' + String(m).padStart(2, '0') + '-' + String(d).padStart(2, '0');
  }
  function addMonthsClamped(dateStr, months) {
    var p = parseDate(dateStr), total = (p.y * 12 + (p.m - 1)) + months;
    var y = Math.floor(total / 12), m = total % 12 + 1;
    var last = new Date(Date.UTC(y, m, 0)).getUTCDate();
    return fmtDate(y, m, Math.min(p.d, last));
  }
  function nextDay(dateStr) {
    var p = parseDate(dateStr), dt = new Date(Date.UTC(p.y, p.m - 1, p.d + 1));
    return fmtDate(dt.getUTCFullYear(), dt.getUTCMonth() + 1, dt.getUTCDate());
  }
  function daysBetween(fromStr, toStr) {
    var a = parseDate(fromStr), b = parseDate(toStr);
    return Math.round((Date.UTC(b.y, b.m - 1, b.d) - Date.UTC(a.y, a.m - 1, a.d)) / 86400000);
  }
  function renewalDates(row, todayStr) {
    var K = { 1: 12, 3: 4, 6: 2, 12: 2 }[row.cycle] || 12;
    var start = 0;
    while (addMonthsClamped(row.nextDate, start * row.cycle) < todayStr) start++;
    var out = [];
    for (var i = 0; i < K; i++) out.push(addMonthsClamped(row.nextDate, (start + i) * row.cycle));
    return out;
  }
  /* ---- .ics ---- */
  function escapeText(s) {
    return String(s)
      .replace(/\r\n|\r|\n/g, '\n')
      .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, '')
      .replace(/\\/g, '\\\\').replace(/;/g, '\\;').replace(/,/g, '\\,')
      .replace(/\n/g, '\\n');
  }
  function utf8Len(cp) { return cp < 0x80 ? 1 : cp < 0x800 ? 2 : cp < 0x10000 ? 3 : 4; }
  function foldLine(line) {
    var out = [], cur = '', curLen = 0, limit = 75;
    for (var ch of line) {
      var n = utf8Len(ch.codePointAt(0));
      if (curLen + n > limit) { out.push(cur); cur = ch; curLen = n; limit = 74; }
      else { cur += ch; curLen += n; }
    }
    out.push(cur);
    return out.join('\r\n ');
  }
  var TRIGGERS = { day0: 'PT9H', day1: '-PT15H', day3: '-P2DT15H', day7: '-P6DT15H' };
  function buildEvents(rows, todayStr, alarms) {
    var events = [], capped = false;
    rows.forEach(function (row) {
      if (Object.keys(validateRow(row)).length) return;
      if (row.trial && row.trialEnd >= todayStr) {
        events.push({ kind: 'trial', date: row.trialEnd, row: row,
          summary: '【体験終了日】' + row.name + '（続けないなら、この日より前に解約を）',
          description: row.name + 'の無料体験が' + row.trialEnd +
            'に終わり、その後は有料になる場合があります。続けない場合は、この日より前に（前日までが必要なサービスもあります）解約の手続きをしてください。体験後の請求予定額: ' +
            row.price + '円（' + row.cycle + 'か月ごと）。手続きの方法と締め切りの時刻は、各サービスの案内で確認してください。' });
      }
      if (row.remind && row.nextDate) {
        renewalDates(row, todayStr).forEach(function (d) {
          events.push({ kind: 'renewal', date: d, row: row,
            summary: '【更新】' + row.name + ' ' + row.price + '円',
            description: row.name + 'の更新日です。請求予定額: ' + row.price + '円（' +
              row.cycle + 'か月ごと）。解約やプラン変更の締め切りは、各サービスの案内で確認してください。' });
        });
      }
    });
    if (events.length > 400) {
      var trials = events.filter(function (e) { return e.kind === 'trial'; });
      var renewals = events.filter(function (e) { return e.kind !== 'trial'; });
      events = trials.concat(renewals.slice(0, Math.max(0, 400 - trials.length)));
      capped = true;
    }
    return { events: events, capped: capped, alarms: alarms || [] };
  }
  function buildIcs(rows, opts) {
    var built = buildEvents(rows, opts.today, opts.alarms);
    var lines = ['BEGIN:VCALENDAR', 'VERSION:2.0',
      'PRODID:-//kurashidatalab.com//subscription-audit-ics//JA',
      'CALSCALE:GREGORIAN', 'X-WR-CALNAME:サブスクの解約・更新'];
    built.events.forEach(function (ev, i) {
      var uid = opts.uid ? opts.uid(i, ev) : 'event-' + i + '@kurashidatalab.com';
      lines.push('BEGIN:VEVENT', 'UID:' + uid, 'DTSTAMP:' + opts.dtstamp,
        'DTSTART;VALUE=DATE:' + ev.date.replace(/-/g, ''),
        'DTEND;VALUE=DATE:' + nextDay(ev.date).replace(/-/g, ''),
        'SUMMARY:' + escapeText(ev.summary),
        'DESCRIPTION:' + escapeText(ev.description),
        'TRANSP:TRANSPARENT');
      (opts.alarms || []).forEach(function (key) {
        lines.push('BEGIN:VALARM', 'ACTION:DISPLAY',
          'DESCRIPTION:' + escapeText(ev.summary),
          'TRIGGER:' + TRIGGERS[key], 'END:VALARM');
      });
      lines.push('END:VEVENT');
    });
    lines.push('END:VCALENDAR');
    return { text: lines.map(foldLine).join('\r\n') + '\r\n',
             count: built.events.length, capped: built.capped };
  }
  /* ---- CSV / JSON ---- */
  function csvCell(v) {
    var s = String(v == null ? '' : v);
    if (/^[=+\-@\t\r]/.test(s)) s = "'" + s;
    return '"' + s.replace(/"/g, '""') + '"';
  }
  function buildCsv(rows) {
    var head = ['名前', '金額(円)', '支払い周期(か月)', '月あたり(円)', '年間(円)',
                '月の利用回数', '1回あたり(円)', '次の更新日', '無料体験終了日'];
    var lines = [head.map(csvCell).join(',')];
    rows.forEach(function (r) {
      var cpu = cpuOf(r);
      lines.push([r.name, r.price, r.cycle, monthlyOf(r), annualOf(r),
        (r.uses === null || r.uses === undefined ? '' : r.uses),
        (typeof cpu === 'number' ? cpu : ''), r.nextDate || '',
        r.trial ? (r.trialEnd || '') : ''].map(csvCell).join(','));
    });
    return '\uFEFF' + lines.join('\r\n') + '\r\n';
  }
  function toJson(rows) {
    return JSON.stringify({ v: 1, rows: rows.map(normalizeRow) }, null, 2);
  }
  function normalizeRow(r) {
    return { name: String(r.name || ''), price: r.price, cycle: r.cycle,
      uses: (r.uses === '' || r.uses === undefined ? null : r.uses),
      nextDate: r.nextDate || '', trial: !!r.trial, trialEnd: r.trialEnd || '',
      altYear: (r.altYear === '' || r.altYear === undefined ? null : r.altYear),
      remind: !!r.remind };
  }
  function parseJson(text) {
    if (new Blob([text]).size > 256 * 1024 && text.length > 256 * 1024)
      throw new Error('ファイルが大きすぎます（256KBまで）');
    var data = JSON.parse(text);
    if (!data || data.v !== 1 || !Array.isArray(data.rows)) throw new Error('形式が違います');
    if (data.rows.length > 100) throw new Error('100行までです');
    return data.rows.map(function (r) {
      var row = normalizeRow(r || {});
      var errs = validateRow(row);
      /* 名前・金額が不正な行は読み込み自体を止める */
      if (errs.price || errs.cycle || errs.uses || errs.altYear ||
          errs.nextDate || (row.trialEnd && !isRealDate(row.trialEnd)))
        throw new Error('行の値が範囲外です: ' + JSON.stringify(Object.values(errs)));
      return row;
    });
  }
  return { CYCLES: CYCLES, roundHalfUp: roundHalfUp, annualOf: annualOf,
    monthlyOf: monthlyOf, cpuOf: cpuOf, validateRow: validateRow, isRealDate: isRealDate,
    labelOf: labelOf, sortRows: sortRows, summarize: summarize, altCompare: altCompare,
    addMonthsClamped: addMonthsClamped, nextDay: nextDay, daysBetween: daysBetween,
    renewalDates: renewalDates, escapeText: escapeText, foldLine: foldLine,
    TRIGGERS: TRIGGERS, buildEvents: buildEvents, buildIcs: buildIcs,
    buildCsv: buildCsv, toJson: toJson, parseJson: parseJson, normalizeRow: normalizeRow };
});
