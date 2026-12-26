/* No.46 画面側。入力は端末内だけで計算し、保存はチェックしたときだけ localStorage へ。 */
(function () {
  'use strict';
  var $ = function (id) { return document.getElementById(id); };
  var core = window.KDLSub;
  var rows = [], saveTimer = null, lastTrack = 0;
  var KEY = 'kdl-subscription-audit-v1';
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function yen(n) { return n.toLocaleString('ja-JP') + '円'; }
  function todayStr() {
    var d = new Date();
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' +
      String(d.getDate()).padStart(2, '0');
  }
  function track(event, params) {
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push(Object.assign({ event: event, tool_slug: 'subscription-audit-ics' }, params || {}));
  }
  function blankRow() {
    return { name: '', price: '', cycle: 1, uses: '', nextDate: '',
             trial: false, trialEnd: '', altYear: '', remind: false };
  }
  function field(i, key, label, attrs, value) {
    var id = 'sub-' + i + '-' + key;
    return '<div class="sa-field"><label for="' + id + '">' + label + '</label>' +
      '<input id="' + id + '" data-i="' + i + '" data-k="' + key + '" ' + attrs +
      ' value="' + esc(value) + '"><p class="sa-err" id="' + id + '-err"></p></div>';
  }
  function renderRows() {
    $('subs').innerHTML = rows.map(function (r, i) {
      var cycleOpts = [[1, '1か月ごと'], [3, '3か月ごと'], [6, '6か月ごと'], [12, '12か月ごと（年払い）']]
        .map(function (o) {
          return '<option value="' + o[0] + '"' + (r.cycle === o[0] ? ' selected' : '') + '>' + o[1] + '</option>';
        }).join('');
      return '<fieldset class="sa-row"><legend>' + (i + 1) + '件目</legend>' +
        field(i, 'name', '名前', 'type="text" maxlength="40" placeholder="例: 動画配信A"', r.name) +
        field(i, 'price', '金額（1回の請求額・税込・円）', 'type="number" min="0" max="9999999" step="1" inputmode="numeric"', r.price) +
        '<div class="sa-field"><label for="sub-' + i + '-cycle">支払い周期</label>' +
        '<select id="sub-' + i + '-cycle" data-i="' + i + '" data-k="cycle">' + cycleOpts + '</select></div>' +
        field(i, 'uses', '使った回数の目安（回／月・空欄は未入力）', 'type="number" min="0" max="999" step="1" inputmode="numeric"', r.uses) +
        field(i, 'nextDate', '次の更新日（任意）', 'type="date"', r.nextDate) +
        '<div class="sa-field"><label><input type="checkbox" data-i="' + i + '" data-k="trial"' +
          (r.trial ? ' checked' : '') + '> 無料体験中</label></div>' +
        (r.trial ? field(i, 'trialEnd', '無料体験が終わる日（この日から課金が始まる日）', 'type="date"', r.trialEnd) : '') +
        (r.cycle !== 12 ? field(i, 'altYear', '年額プランの価格（あれば・円）', 'type="number" min="0" max="9999999" step="1" inputmode="numeric"', r.altYear) : '') +
        '<div class="sa-field"><label><input type="checkbox" data-i="' + i + '" data-k="remind"' +
          (r.remind ? ' checked' : '') + (r.nextDate ? '' : ' disabled') +
          '> 更新日の通知もカレンダーに入れる</label></div>' +
        '<button type="button" class="sa-del" data-del="' + i + '">この行を消す</button></fieldset>';
    }).join('');
    $('sa-add').disabled = rows.length >= 100;
    $('sa-limit').textContent = rows.length >= 100 ? '100行までです' : '';
    bindRows(); update();
  }
  function readRow(r) {
    function intOrEmpty(v) { return v === '' || v === null || v === undefined ? '' : Number(v); }
    return { name: r.name, price: intOrEmpty(r.price), cycle: Number(r.cycle),
      uses: intOrEmpty(r.uses), nextDate: r.nextDate, trial: !!r.trial,
      trialEnd: r.trialEnd, altYear: intOrEmpty(r.altYear), remind: !!r.remind };
  }
  function bindRows() {
    document.querySelectorAll('#subs [data-k]').forEach(function (el) {
      el.addEventListener('input', function () {
        var i = Number(el.dataset.i), k = el.dataset.k;
        rows[i][k] = el.type === 'checkbox' ? el.checked : el.value;
        if (k === 'trial' || k === 'cycle' || k === 'nextDate') renderRows();
        else { update(); scheduleSave(); }
      });
    });
    document.querySelectorAll('#subs [data-del]').forEach(function (el) {
      el.addEventListener('click', function () {
        rows.splice(Number(el.dataset.del), 1); renderRows(); scheduleSave();
      });
    });
  }
  function alarms() {
    return ['day0', 'day1', 'day3', 'day7'].filter(function (k) { return $('sa-alarm-' + k).checked; });
  }
  function update() {
    var parsed = rows.map(readRow);
    var errCount = 0;
    parsed.forEach(function (r, i) {
      var errs = core.validateRow(r);
      Object.keys(errs).forEach(function (k) {
        errCount++;
        var el = $('sub-' + i + '-' + k + '-err');
        if (el) el.textContent = errs[k];
      });
      ['name', 'price', 'uses', 'nextDate', 'trialEnd', 'altYear'].forEach(function (k) {
        var el = $('sub-' + i + '-' + k + '-err');
        if (el && !errs[k]) el.textContent = '';
      });
    });
    $('sa-alert').textContent = errCount ? '入力に' + errCount + 'か所の誤りがあります' : '';
    var threshold = Number($('sa-threshold').value) || 0;
    var s = core.summarize(parsed, threshold);
    if (!rows.length) {
      $('r').innerHTML = '<p>行を追加するか、サンプルを入れてください。</p>';
    } else {
      var html = '<p class="sa-summary">' + s.count + '件 ／ 年間 ' + yen(s.annualTotal) +
        '（月あたり ' + yen(s.monthlyTotal) + ' ／ 10年続けると ' + yen(s.annualTotal * 10) + '）';
      if (s.trialCount) html += ' ／ うち無料体験中 ' + s.trialCount + '件（体験後の年間 ' + yen(s.trialAnnual) + '）';
      html += '</p>';
      if (s.sorted.length) {
        html += '<h3>見直し候補の順番</h3><div class="twrap"><table><thead><tr>' +
          '<th>順位</th><th>名前</th><th>月あたり</th><th>年間</th><th>1回あたり</th><th>表示</th></tr></thead><tbody>' +
          s.sorted.map(function (x, i) {
            var cpu = x.cpu === null ? '—（未入力）' : x.cpu === 'unused' ? '使っていない' : yen(x.cpu);
            return '<tr><td>' + (i + 1) + '</td><td>' + esc(x.row.name) + '</td><td>' + yen(x.monthly) +
              '</td><td>' + yen(x.annual) + '</td><td>' + cpu + '</td><td>' + x.label + '</td></tr>';
          }).join('') + '</tbody></table></div>';
      }
      var alts = parsed.map(function (r) { return { r: r, c: core.altCompare(r) }; })
                       .filter(function (x) { return x.c && !Object.keys(core.validateRow(x.r)).length; });
      if (alts.length) {
        html += '<h3>年額プランとの比較</h3><div class="twrap"><table><thead><tr>' +
          '<th>名前</th><th>今の年間</th><th>年額プラン</th><th>差額</th><th>損益分岐</th></tr></thead><tbody>' +
          alts.map(function (x) {
            return '<tr><td>' + esc(x.r.name) + '</td><td>' + yen(x.c.annual) + '</td><td>' +
              yen(x.c.altYear) + '</td><td>' + yen(x.c.diff) + '</td><td>' + esc(x.c.note || '—') + '</td></tr>';
          }).join('') + '</tbody></table></div>' +
          '<p class="sa-note">途中解約の返金・日割り・年額の縛りは各サービスの規約によります。</p>';
      }
      var trials = parsed.filter(function (r) { return r.trial && core.isRealDate(r.trialEnd); });
      if (trials.length) {
        html += '<h3>無料体験の期限</h3><ul>' + trials.map(function (r) {
          var d = core.daysBetween(todayStr(), r.trialEnd);
          return '<li>' + esc(r.name) + ': ' + r.trialEnd +
            (d < 0 ? '（過ぎています）' : '（あと' + d + '日）') + '</li>';
        }).join('') + '</ul>';
      }
      html += '<p class="sa-note">並べ替えは入力値からの機械的な計算です。解約をすすめるものではありません。</p>';
      $('r').innerHTML = html;
    }
    var built = core.buildEvents(parsed, todayStr(), alarms());
    $('sa-ics').disabled = built.events.length === 0;
    $('sa-ics-note').textContent = built.events.length === 0
      ? 'カレンダーに入れる日付がありません（無料体験の終了日か、更新日の通知を入れてください）'
      : 'カレンダー用ファイルには' + built.events.length + '件の予定が入ります' +
        (built.capped ? '（上限400件のため更新日の件数を減らしました）' : '');
    var now = Date.now();
    if (s.count && now - lastTrack > 60000) { lastTrack = now; track('tool_run', { mode: 'calc' }); }
  }
  function makeIcs() {
    var now = new Date();
    var dtstamp = now.toISOString().replace(/[-:]/g, '').replace(/\.\d+Z$/, 'Z');
    return core.buildIcs(rows.map(readRow), { today: todayStr(), alarms: alarms(), dtstamp: dtstamp,
      uid: function () {
        var buf = new Uint8Array(16);
        (window.crypto || {}).getRandomValues ? crypto.getRandomValues(buf)
          : buf.forEach(function (_, i) { buf[i] = Math.floor(Math.random() * 256); });
        return [...buf].map(function (b) { return b.toString(16).padStart(2, '0'); }).join('') +
          '@kurashidatalab.com';
      } });
  }
  function download(name, text, type) {
    var blob = new Blob([text], { type: type });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 10000);
  }
  function scheduleSave() {
    if (!$('sa-save').checked) return;
    clearTimeout(saveTimer);
    saveTimer = setTimeout(function () {
      try { localStorage.setItem(KEY, core.toJson(rows.map(readRow))); }
      catch (e) { $('sa-save-note').textContent = 'この端末には保存できません'; }
    }, 500);
  }
  $('sa-add').addEventListener('click', function () {
    if (rows.length < 100) { rows.push(blankRow()); renderRows(); scheduleSave(); }
  });
  $('sa-sample').addEventListener('click', function () {
    rows = [
      { name: 'サンプルA', price: 1490, cycle: 1, uses: 4, nextDate: '', trial: false, trialEnd: '', altYear: 14900, remind: false },
      { name: 'サンプルB', price: 12980, cycle: 12, uses: 2, nextDate: '', trial: false, trialEnd: '', altYear: '', remind: false },
      { name: 'サンプルC', price: 2970, cycle: 3, uses: 0, nextDate: '', trial: false, trialEnd: '', altYear: '', remind: false }
    ];
    renderRows(); scheduleSave();
  });
  var clearArmed = false;
  $('sa-clear').addEventListener('click', function () {
    if (!clearArmed) {
      clearArmed = true; this.textContent = '本当に消しますか（もう一度押すと消えます）';
      setTimeout(function () { clearArmed = false; $('sa-clear').textContent = '全部消す'; }, 4000);
      return;
    }
    rows = []; clearArmed = false; this.textContent = '全部消す'; renderRows(); scheduleSave();
  });
  ['sa-threshold', 'sa-alarm-day0', 'sa-alarm-day1', 'sa-alarm-day3', 'sa-alarm-day7']
    .forEach(function (id) { $(id).addEventListener('input', update); });
  $('sa-ics').addEventListener('click', function () {
    var out = makeIcs();
    download('subscription-reminders-' + todayStr().replace(/-/g, '') + '.ics', out.text,
      'text/calendar;charset=utf-8');
    track('tool_output', { format: 'ics' });
  });
  $('sa-ics-show').addEventListener('click', function () {
    $('sa-ics-text').value = makeIcs().text;
    $('sa-ics-wrap').hidden = false;
  });
  $('sa-ics-copy').addEventListener('click', function () {
    $('sa-ics-text').select();
    if (navigator.clipboard) navigator.clipboard.writeText($('sa-ics-text').value);
    else document.execCommand('copy');
    track('tool_output', { format: 'ics_copy' });
  });
  if (navigator.canShare) {
    $('sa-share').hidden = false;
    $('sa-share').addEventListener('click', function () {
      var file = new File([makeIcs().text], 'subscription-reminders.ics', { type: 'text/calendar' });
      if (navigator.canShare({ files: [file] })) {
        navigator.share({ files: [file] }).catch(function () {});
        track('tool_output', { format: 'share' });
      }
    });
  }
  $('sa-csv').addEventListener('click', function () {
    download('subscriptions.csv', core.buildCsv(rows.map(readRow)), 'text/csv;charset=utf-8');
    track('tool_output', { format: 'csv' });
  });
  $('sa-json').addEventListener('click', function () {
    download('subscriptions.json', core.toJson(rows.map(readRow)), 'application/json');
    track('tool_output', { format: 'json' });
  });
  $('sa-json-file').addEventListener('change', function () {
    var f = this.files[0];
    if (!f) return;
    if (f.size > 256 * 1024) { $('sa-alert').textContent = 'ファイルが大きすぎます（256KBまで）'; return; }
    f.text().then(function (text) {
      try {
        rows = core.parseJson(text).map(function (r) {
          return { name: r.name, price: r.price, cycle: r.cycle,
            uses: r.uses === null ? '' : r.uses, nextDate: r.nextDate, trial: r.trial,
            trialEnd: r.trialEnd, altYear: r.altYear === null ? '' : r.altYear, remind: r.remind };
        });
        renderRows(); scheduleSave();
      } catch (e) { $('sa-alert').textContent = 'JSONを読み込めませんでした: ' + e.message; }
    });
  });
  $('sa-save').addEventListener('change', function () {
    if (this.checked) scheduleSave();
    else {
      try { localStorage.removeItem(KEY); } catch (e) {}
      $('sa-save-note').textContent = '保存をやめ、保存済みデータを消しました';
    }
  });
  $('sa-save-delete').addEventListener('click', function () {
    try { localStorage.removeItem(KEY); } catch (e) {}
    $('sa-save').checked = false;
    $('sa-save-note').textContent = '保存したデータを削除しました';
  });
  try {
    var saved = localStorage.getItem(KEY);
    if (saved) {
      rows = core.parseJson(saved).map(function (r) {
        return { name: r.name, price: r.price, cycle: r.cycle,
          uses: r.uses === null ? '' : r.uses, nextDate: r.nextDate, trial: r.trial,
          trialEnd: r.trialEnd, altYear: r.altYear === null ? '' : r.altYear, remind: r.remind };
      });
      $('sa-save').checked = true;
      $('sa-save-note').textContent = '保存済みのデータを読み込みました';
    }
  } catch (e) { /* 保存が使えない環境ではそのまま使う */ }
  if (!rows.length) rows = [blankRow()];
  renderRows();
})();
