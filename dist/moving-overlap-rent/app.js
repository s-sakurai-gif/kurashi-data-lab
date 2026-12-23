/* 引っ越しの二重家賃: 画面。入力は端末内だけで計算し、送信しない。 */
(function () {
  'use strict';
  var C = window.MovingOverlapCalc;
  var ran = false, last = null, lastInp = null;
  function $(id) { return document.getElementById(id); }
  function todayStr() {
    var d = new Date();
    return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2);
  }
  function yen(n) { return n.toLocaleString('ja-JP') + '円'; }
  function setDefaults() {
    var t = todayStr();
    $('rentOld').value = 80000;
    $('endWant').value = C.addDays(t, 45);
    $('notice').value = t;
    $('noticeN').value = 1; $('noticeU').value = 'month';
    $('endRule').value = 'any'; $('calcMode').value = 'daily'; $('basis').value = 'actual';
    $('moveIn').value = C.addDays(t, 30);
    $('free').value = 0;
    updateRentStart();
  }
  function updateRentStart() {
    var mi = $('moveIn').value, free = parseInt($('free').value, 10);
    if (C.isValidDate(mi) && free >= 0 && free <= 6) {
      $('rent-start').textContent = '新居の賃料発生日: ' + C.fmtDate(C.addMonths(mi, free)) +
        '（入居日にフリーレント' + free + 'か月を足した日）';
    } else $('rent-start').textContent = '';
    $('basis').disabled = $('calcMode').value !== 'daily';
  }
  function readInputs() {
    var today = todayStr(), inp = {}, ok = true;
    function err(id, msg) { $('err-' + id).textContent = msg || ''; if (msg) ok = false; }
    var rent = Number(String($('rentOld').value).replace(/[,，\s]/g, ''));
    if (!isFinite(rent) || rent < 0 || rent > 2000000) err('rentOld', '旧居の月額賃料は0〜2,000,000円で入れてください');
    else { err('rentOld'); inp.rentOld = Math.floor(rent); }
    ['endWant', 'notice', 'moveIn'].forEach(function (id) {
      var v = $(id).value;
      if (!C.isValidDate(v)) err(id, '日付を yyyy-mm-dd の形で入れてください');
      else if (!C.inRange(v, today)) err(id, '今日の1年前から2年後までの日付を入れてください');
      else { err(id); inp[id] = v; }
    });
    var unit = $('noticeU').value, n = Number($('noticeN').value);
    var max = unit === 'month' ? 6 : 180;
    if (!isFinite(n) || Math.floor(n) !== n || n < 1 || n > max) {
      err('noticeN', '解約予告期間は' + (unit === 'month' ? '1〜6か月' : '1〜180日') + 'で入れてください');
    } else { err('noticeN'); inp.noticeN = n; inp.noticeU = unit; }
    var free = Number($('free').value);
    if (!isFinite(free) || Math.floor(free) !== free || free < 0 || free > 6) {
      err('free', 'フリーレントは0〜6か月で入れてください');
    } else { err('free'); inp.free = free; }
    inp.endRule = $('endRule').value; inp.calcMode = $('calcMode').value; inp.basis = $('basis').value;
    return { ok: ok, inp: inp, today: today };
  }
  function calendarHtml(inp, r) {
    // 関係する日付を含む月を最大3か月分
    var months = [];
    [r.deadline, r.rentStart, r.billingEnd].forEach(function (s) {
      var key = s.slice(0, 7); if (months.indexOf(key) < 0) months.push(key);
    });
    months.sort(); months = months.slice(0, 3);
    return months.map(function (key) {
      var y = +key.slice(0, 4), m = +key.slice(5, 7);
      var first = key + '-01', offset = C.dow(first), cells = [], i;
      for (i = 0; i < offset; i++) cells.push('<td></td>');
      for (var d = 1; d <= C.lastDay(y, m); d++) {
        var s = key + '-' + ('0' + d).slice(-2), marks = '', cls = '';
        if (s === r.deadline) marks += '■';
        if (s === r.end) marks += '◆';
        if (s === r.rentStart) marks += '▲';
        if (s >= r.rentStart && s <= r.billingEnd) cls = ' class="ov"';
        cells.push('<td' + cls + '>' + d + (marks ? '<span class="mk">' + marks + '</span>' : '') + '</td>');
      }
      while (cells.length % 7) cells.push('<td></td>');
      var rows = '';
      for (i = 0; i < cells.length; i += 7) rows += '<tr>' + cells.slice(i, i + 7).join('') + '</tr>';
      return '<div class="twrap"><table class="cal"><caption>' + y + '年' + m + '月</caption>' +
        '<thead><tr><th>日</th><th>月</th><th>火</th><th>水</th><th>木</th><th>金</th><th>土</th></tr></thead>' +
        '<tbody>' + rows + '</tbody></table></div>';
    }).join('') + '<p class="legend">■解約通知の期限（目安）　◆旧居の賃料が止まる日　' +
      '▲新居の賃料発生日　背景色は二重家賃の期間です。</p>';
  }
  function run() {
    updateRentStart();
    var rd = readInputs();
    if (!rd.ok) { $('r').innerHTML = '<p class="err">入力を確認してください。</p>'; return; }
    var inp = rd.inp, r = C.compute(inp);
    last = r; lastInp = inp; ran = true;
    var remain = C.diffDays(rd.today, r.deadline);
    var deadlineLine = '解約通知の最終期限（目安）: ' + C.fmtDate(r.deadline) +
      (remain >= 0 ? '（あと' + remain + '日）' : '（すでに過ぎています）');
    var segRows = r.segments.map(function (s) {
      return '<tr><td>' + C.fmtDate(s.from) + '〜' + C.fmtDate(s.to) + '</td><td>' + s.days +
        '日</td><td>' + yen(inp.rentOld) + '×' + s.days + '÷' + s.denom + '（切り捨て）</td><td>' +
        yen(s.yen) + '</td></tr>';
    }).join('');
    var baseA = C.compute(inp).overlapYen;
    var tableA = C.shiftTableA(inp, rd.today).map(function (x) {
      if (x.outOfRange) return '<tr><td>' + x.shift + '日</td><td colspan="4">範囲外</td></tr>';
      var diff = x.yen - baseA;
      return '<tr><td>' + (x.shift > 0 ? '+' : '') + x.shift + '日</td><td>' + C.fmtDate(x.moveIn) +
        '</td><td>' + C.fmtDate(x.rentStart) + '</td><td>' + x.days + '日</td><td>' + yen(x.yen) +
        '</td><td>' + (diff === 0 ? '基準' : (diff > 0 ? '+' : '−') + yen(Math.abs(diff))) + '</td></tr>';
    }).join('');
    var tableB = C.shiftTableB(inp, rd.today).map(function (x) {
      if (x.outOfRange) return '<tr><td>+' + x.shift + '日</td><td colspan="3">範囲外</td></tr>';
      return '<tr><td>+' + x.shift + '日</td><td>' + C.fmtDate(x.notice) + '</td><td>' +
        C.fmtDate(x.end) + '</td><td>' + x.days + '日</td><td>' + yen(x.yen) + '</td></tr>';
    }).join('');
    $('r').innerHTML =
      '<p class="mo-head">二重家賃: <strong>' + r.overlapDays + '日分・約' + yen(r.overlapYen) + '</strong></p>' +
      '<p>旧居の賃料が止まる日: ' + C.fmtDate(r.end) +
      (inp.calcMode === 'monthly' ? '（月割りのため、旧居の最終月に実際に払う額は満額です。課金の終わりは' +
        C.fmtDate(r.billingEnd) + '）' : '') + '</p>' +
      '<p>' + deadlineLine + '</p>' +
      (r.late ? '<p class="warn">希望の退去日には間に合いません。最短で賃料が止まる日は' +
        C.fmtDate(r.end) + 'です（目安）。</p>' : '') +
      (r.shortfall && !r.late ? '<p class="warn">予告期間が終わる前に賃料を止めることはできません（目安）。最短は' +
        C.fmtDate(r.end) + 'です。</p>' : '') +
      (r.overlapDays === 0 ? '<p>旧居の賃料が止まってから新居の賃料が発生するまで' + r.gapDays +
        '日空きます。二重家賃はありません。</p>' : '') +
      (segRows ? '<h3>内訳</h3><div class="twrap"><table><thead><tr><th>区間</th><th>日数</th><th>式</th><th>金額</th></tr></thead>' +
        '<tbody>' + segRows + '<tr class="sum"><th scope="row" colspan="3">合計</th><td>' +
        yen(r.overlapYen) + '</td></tr></tbody></table></div>' : '') +
      '<h3>日付の並び</h3>' + calendarHtml(inp, r) +
      '<h3>新居の入居日をずらした場合</h3><div class="twrap"><table><thead><tr><th>ずらす日数</th>' +
      '<th>入居日</th><th>賃料発生日</th><th>二重家賃</th><th>金額</th><th>基準との差</th></tr></thead>' +
      '<tbody>' + tableA + '</tbody></table></div>' +
      '<h3>解約通知を遅らせた場合</h3><div class="twrap"><table><thead><tr><th>遅らせる日数</th>' +
      '<th>通知日</th><th>賃料が止まる日</th><th>二重家賃</th><th>金額</th></tr></thead>' +
      '<tbody>' + tableB + '</tbody></table></div>' +
      '<p class="warn">期限と金額は目安です。契約書の特約・管理会社の運用・通知が届いた日の扱いが' +
      '優先されます。通知は発送日ではなく、相手に届く日を入れてください。</p>';
  }
  function resultText() {
    return ['引っ越しの二重家賃（くらしデータラボ）',
      '二重家賃: ' + last.overlapDays + '日分・約' + yen(last.overlapYen),
      '旧居の賃料が止まる日: ' + C.fmtDate(last.end),
      '解約通知の最終期限（目安）: ' + C.fmtDate(last.deadline),
      '新居の賃料発生日: ' + C.fmtDate(last.rentStart),
      '契約書の定めが優先されます。'].join('\n');
  }
  function saveIcs() {
    if (!last) run();
    if (!last) return;
    var text = C.ics(last.deadline);
    var blob = new Blob([text], { type: 'text/calendar;charset=utf-8' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = 'moving-notice-deadline.ics';
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
    $('save-msg').textContent = '期限のカレンダーファイル（.ics）を保存しました。';
  }
  document.addEventListener('DOMContentLoaded', function () {
    setDefaults();
    $('go').addEventListener('click', run);
    $('reset').addEventListener('click', function () { setDefaults(); $('r').innerHTML = ''; ran = false; last = null; });
    $('btn-copy').addEventListener('click', function () {
      if (!last) run();
      if (!last) return;
      var txt = resultText();
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(txt).then(function () {
          $('save-msg').textContent = '結果をコピーしました。';
        }, function () { $('save-msg').textContent = 'コピーできませんでした。'; });
      } else $('save-msg').textContent = 'この環境ではコピーできません。';
    });
    $('btn-ics').addEventListener('click', saveIcs);
    $('noticeU').addEventListener('change', function () {
      $('noticeN').value = this.value === 'day' ? 30 : 1;
      if (ran) run();
    });
    document.querySelectorAll('#f input, #f select').forEach(function (el) {
      el.addEventListener('change', function () { updateRentStart(); if (ran) run(); });
      el.addEventListener('input', updateRentStart);
    });
  });
})();
