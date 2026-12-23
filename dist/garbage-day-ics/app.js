/* p19 画面処理。入力はこの端末内だけで扱い、外へ送らない。
   保存は任意機能（localStorage）。「保存した入力を消す」で消せる。 */
(function () {
  'use strict';
  var TOOL = 'garbage-day-ics';
  var G = window.GarbageIcs;
  var LS_KEY = 'kdl-garbage-rules-v1';
  var MAX_RULES = 10, MAX_EVENTS = 1500;
  var WD = ['日', '月', '火', '水', '木', '金', '土'];
  function $(id) { return document.getElementById(id); }
  function track(name, params) {
    try {
      window.dataLayer = window.dataLayer || [];
      var d = { event: name, tool: TOOL };
      for (var k in params) d[k] = params[k];
      window.dataLayer.push(d);
    } catch (e) {}
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  var rulesEl = $('gd-rules'), rEl = $('r'), errEl = $('err');
  var lastResult = null, lastIcs = null, blobUrl = null;

  function todayStr() {
    var d = new Date();
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' +
      String(d.getDate()).padStart(2, '0');
  }
  $('gd-start').value = todayStr();

  function ruleBlock(idx, preset) {
    preset = preset || {};
    var fs = el('fieldset', 'gd-rule');
    fs.dataset.idx = idx;
    var legend = el('legend', null, 'ルール' + (idx + 1));
    fs.appendChild(legend);
    function field(labelText, input) {
      var wrap = el('div', 'gd-field');
      var lab = el('label', null, labelText);
      lab.htmlFor = input.id;
      wrap.appendChild(lab); wrap.appendChild(input);
      fs.appendChild(wrap);
      return wrap;
    }
    var p = 'gd-r' + idx + '-';
    var label = el('input'); label.id = p + 'label'; label.type = 'text';
    label.maxLength = 20; label.value = preset.label || '燃えるごみ';
    field('名前（20字まで）', label);

    var modeWrap = el('div', 'gd-field');
    modeWrap.appendChild(el('span', 'gd-legend', '種類'));
    [['weekly', '毎週'], ['nth', '第n曜日'], ['biweekly', '隔週'], ['monthly', '毎月X日']]
      .forEach(function (m) {
        var lab = el('label', 'gd-inline');
        var radio = el('input'); radio.type = 'radio'; radio.name = p + 'mode'; radio.value = m[0];
        if ((preset.mode || 'weekly') === m[0]) radio.checked = true;
        lab.appendChild(radio); lab.appendChild(document.createTextNode(' ' + m[1]));
        modeWrap.appendChild(lab);
      });
    fs.appendChild(modeWrap);

    // 毎週: 曜日チェック
    var weekly = el('div', 'gd-field gd-mode-weekly');
    weekly.appendChild(el('span', 'gd-legend', '曜日（複数選べます）'));
    WD.forEach(function (w, i) {
      var lab = el('label', 'gd-inline');
      var cb = el('input'); cb.type = 'checkbox'; cb.value = i; cb.className = 'gd-wd';
      if ((preset.weekdays || [2, 5]).indexOf(i) >= 0) cb.checked = true;
      lab.appendChild(cb); lab.appendChild(document.createTextNode(' ' + w));
      weekly.appendChild(lab);
    });
    fs.appendChild(weekly);

    // 第n曜日
    var nth = el('div', 'gd-field gd-mode-nth');
    nth.appendChild(el('span', 'gd-legend', '第何週（複数選べます）'));
    [[1, '第1'], [2, '第2'], [3, '第3'], [4, '第4'], [5, '第5'], ['last', '最終']]
      .forEach(function (n) {
        var lab = el('label', 'gd-inline');
        var cb = el('input'); cb.type = 'checkbox'; cb.value = n[0]; cb.className = 'gd-nth';
        if ((preset.nth || []).map(String).indexOf(String(n[0])) >= 0) cb.checked = true;
        lab.appendChild(cb); lab.appendChild(document.createTextNode(' ' + n[1]));
        nth.appendChild(lab);
      });
    var nthWd = el('select'); nthWd.id = p + 'nthwd';
    WD.forEach(function (w, i) {
      var o = el('option', null, w + '曜日'); o.value = i;
      if ((preset.weekday == null ? 3 : preset.weekday) === i) o.selected = true;
      nthWd.appendChild(o);
    });
    var nthLab = el('label', null, '曜日'); nthLab.htmlFor = nthWd.id;
    nth.appendChild(nthLab); nth.appendChild(nthWd);
    fs.appendChild(nth);

    // 隔週
    var bi = el('div', 'gd-field gd-mode-biweekly');
    var biWd = el('select'); biWd.id = p + 'biwd';
    WD.forEach(function (w, i) {
      var o = el('option', null, w + '曜日'); o.value = i;
      if ((preset.weekday == null ? 4 : preset.weekday) === i) o.selected = true;
      biWd.appendChild(o);
    });
    var biLab = el('label', null, '曜日'); biLab.htmlFor = biWd.id;
    bi.appendChild(biLab); bi.appendChild(biWd);
    var base = el('input'); base.id = p + 'base'; base.type = 'date';
    base.value = preset.base || todayStr();
    var baseLab = el('label', null, '基準日（その曜日で「出す週」の日付）'); baseLab.htmlFor = base.id;
    bi.appendChild(baseLab); bi.appendChild(base);
    fs.appendChild(bi);

    // 毎月X日
    var mo = el('div', 'gd-field gd-mode-monthly');
    var dom = el('input'); dom.id = p + 'dom'; dom.type = 'number';
    dom.min = 1; dom.max = 31; dom.value = preset.dom || 1;
    var domLab = el('label', null, '毎月何日'); domLab.htmlFor = dom.id;
    mo.appendChild(domLab); mo.appendChild(dom);
    mo.appendChild(el('span', null, ' 日（その月に無い日は作りません）'));
    fs.appendChild(mo);

    // 時刻
    var timeWrap = el('div', 'gd-field');
    timeWrap.appendChild(el('span', 'gd-legend', '時刻'));
    [['allday', '終日'], ['time', '時刻指定']].forEach(function (m) {
      var lab = el('label', 'gd-inline');
      var radio = el('input'); radio.type = 'radio'; radio.name = p + 'timemode'; radio.value = m[0];
      if ((preset.timeMode || 'allday') === m[0]) radio.checked = true;
      lab.appendChild(radio); lab.appendChild(document.createTextNode(' ' + m[1]));
      timeWrap.appendChild(lab);
    });
    var time = el('input'); time.id = p + 'time'; time.type = 'time'; time.value = preset.time || '08:00';
    var timeLab = el('label', null, '開始時刻'); timeLab.htmlFor = time.id;
    timeWrap.appendChild(timeLab); timeWrap.appendChild(time);
    var dur = el('input'); dur.id = p + 'dur'; dur.type = 'number';
    dur.min = 15; dur.max = 1440; dur.value = preset.dur || 30;
    var durLab = el('label', null, '所要（分）'); durLab.htmlFor = dur.id;
    timeWrap.appendChild(durLab); timeWrap.appendChild(dur);
    fs.appendChild(timeWrap);

    var memo = el('input'); memo.id = p + 'memo'; memo.type = 'text';
    memo.maxLength = 60; memo.value = preset.memo || '';
    memo.placeholder = '例: 朝8時までに。指定袋';
    field('メモ（60字まで・予定の説明に入ります）', memo);

    var del = el('button', 'gd-del', 'このルールを消す'); del.type = 'button';
    del.addEventListener('click', function () { fs.remove(); renumber(); });
    fs.appendChild(del);

    function syncMode() {
      var mode = fs.querySelector('input[name="' + p + 'mode"]:checked').value;
      ['weekly', 'nth', 'biweekly', 'monthly'].forEach(function (m) {
        fs.querySelector('.gd-mode-' + m).hidden = mode !== m;
      });
    }
    fs.querySelectorAll('input[name="' + p + 'mode"]').forEach(function (r) {
      r.addEventListener('change', syncMode);
    });
    syncMode();
    return fs;
  }
  function renumber() {
    rulesEl.querySelectorAll('.gd-rule').forEach(function (fs, i) {
      fs.querySelector('legend').textContent = 'ルール' + (i + 1);
    });
    $('gd-add').disabled = rulesEl.querySelectorAll('.gd-rule').length >= MAX_RULES;
  }
  var counter = 0;
  function addRule(preset) {
    if (rulesEl.querySelectorAll('.gd-rule').length >= MAX_RULES) return;
    rulesEl.appendChild(ruleBlock(counter++, preset));
    renumber();
  }
  $('gd-add').addEventListener('click', function () { addRule(); });

  function readRules(errors) {
    var rules = [];
    rulesEl.querySelectorAll('.gd-rule').forEach(function (fs, i) {
      var p = 'gd-r' + fs.dataset.idx + '-';
      var mode = fs.querySelector('input[name="' + p + 'mode"]:checked').value;
      var rule = {
        label: $(p + 'label').value.trim() || ('ルール' + (i + 1)),
        mode: mode,
        weekdays: [].map.call(fs.querySelectorAll('.gd-wd:checked'), function (c) { return +c.value; }),
        nth: [].map.call(fs.querySelectorAll('.gd-nth:checked'), function (c) {
          return c.value === 'last' ? 'last' : +c.value;
        }),
        weekday: mode === 'nth' ? +$(p + 'nthwd').value : +$(p + 'biwd').value,
        base: G.parseDate($(p + 'base').value),
        dom: +$(p + 'dom').value,
        timeMode: fs.querySelector('input[name="' + p + 'timemode"]:checked').value,
        time: $(p + 'time').value || '08:00',
        dur: +$(p + 'dur').value,
        memo: $(p + 'memo').value.trim()
      };
      if (mode === 'weekly' && !rule.weekdays.length) errors.push('ルール' + (i + 1) + ': 曜日を選んでください');
      if (mode === 'nth' && !rule.nth.length) errors.push('ルール' + (i + 1) + ': 第何週かを選んでください');
      if (mode === 'biweekly') {
        if (rule.base == null) errors.push('ルール' + (i + 1) + ': 基準日を入れてください');
        else if (new Date(rule.base).getUTCDay() !== rule.weekday) {
          errors.push('ルール' + (i + 1) + ': 基準日は選んだ曜日の日付にしてください');
        }
      }
      if (mode === 'monthly' && !(rule.dom >= 1 && rule.dom <= 31)) {
        errors.push('ルール' + (i + 1) + ': 毎月の日は1〜31で入れてください');
      }
      if (rule.timeMode === 'time' && !(rule.dur >= 15 && rule.dur <= 1440)) {
        errors.push('ルール' + (i + 1) + ': 所要は15〜1440分で入れてください');
      }
      rules.push(rule);
    });
    return rules;
  }

  function dateLabel(t) {
    var p = G.parts(t);
    return p.y + '年' + p.m + '月' + p.d + '日（' + WD[p.wd] + '）';
  }
  function table(headers, rows) {
    return '<div class="twrap"><table><thead><tr>' +
      headers.map(function (h) { return '<th>' + esc(h) + '</th>'; }).join('') +
      '</tr></thead><tbody>' + rows.map(function (row) {
        return '<tr>' + row.map(function (c) { return '<td>' + esc(c) + '</td>'; }).join('') + '</tr>';
      }).join('') + '</tbody></table></div>';
  }

  function run() {
    errEl.textContent = '';
    var errors = [];
    var start = G.parseDate($('gd-start').value);
    if (start == null) errors.push('開始日を入れてください');
    else if (G.parts(start).y < 2022) errors.push('2022年以降の日付を選んでください');
    var rules = readRules(errors);
    if (!rules.length) errors.push('ルールがありません。「ルールを足す」で追加してください');
    var nenmatsu = null;
    if ($('gd-nenmatsu').checked) {
      nenmatsu = { fromM: +$('gd-ny1m').value, fromD: +$('gd-ny1d').value,
                   toM: +$('gd-ny2m').value, toD: +$('gd-ny2d').value };
      if (nenmatsu.fromM === nenmatsu.toM && nenmatsu.fromD === nenmatsu.toD) {
        errors.push('年末年始の休止の開始と終了が同じ月日です');
      }
    }
    if (errors.length) {
      errEl.textContent = errors.join('。');
      track('tool_error', { code: 'input' });
      return;
    }
    var hol = document.querySelector('input[name=gd-hol]:checked').value;
    var res = G.buildEvents(rules, { start: start, months: +$('gd-months').value,
                                     hol: hol, nenmatsu: nenmatsu });
    if (res.events.length > MAX_EVENTS) {
      errEl.textContent = '予定が多すぎます（' + res.events.length +
        '件）。期間を短くするか、ルールを減らしてください（上限' + MAX_EVENTS + '件）';
      track('tool_error', { code: 'too_many' });
      return;
    }
    lastResult = res;
    lastIcs = G.buildIcs(res.events, { calName: $('gd-calname').value.trim() || 'ごみ出し',
                                       alarm: $('gd-alarm').value, now: Date.now() });
    if (blobUrl) URL.revokeObjectURL(blobUrl);
    blobUrl = URL.createObjectURL(new Blob([lastIcs], { type: 'text/calendar;charset=utf-8' }));
    var counts = {};
    res.events.forEach(function (e) { counts[e.rule.label] = (counts[e.rule.label] || 0) + 1; });
    var preview = res.events.slice(0, 10).map(function (e) {
      return [dateLabel(e.date), e.rule.label + (e.moved ? '（祝日のため翌日）' : ''),
              e.rule.timeMode === 'time' ? e.rule.time + 'から' + e.rule.dur + '分' : '終日'];
    });
    var provNote = G.parts(res.end).y > G.CONFIRMED_UNTIL
      ? '<p class="gd-note">' + (G.CONFIRMED_UNTIL + 1) + '年以降の祝日は、法律の規則で計算した見込みです' +
        '（内閣府の公表は' + G.CONFIRMED_UNTIL + '年まで確認済み）。法改正などで変わる場合があります。</p>' : '';
    rEl.innerHTML =
      '<p class="result">予定は全部で' + res.events.length + '件です（' +
      dateLabel(start) + '〜' + dateLabel(res.end) + '）</p>' +
      '<p>' + Object.keys(counts).map(function (k) { return esc(k) + ' ' + counts[k] + '件'; }).join('、') + '</p>' +
      provNote +
      (res.truncated ? '<p class="gd-note">期間の終わりが2050年を超えるため、2050年12月31日で打ち切りました。</p>' : '') +
      '<p><a id="gd-download" href="' + blobUrl + '" download="garbage-calendar.ics">' +
      '<button type="button">ICSファイルをダウンロード</button></a> ' +
      '<button type="button" id="gd-open">ファイルを開く</button> ' +
      '<button type="button" id="gd-copy">予定をコピー（日付一覧）</button></p>' +
      '<p class="gd-note">ダウンロードできない端末では「ファイルを開く」を試してください。' +
      '通知は取り込み先によって引き継がれない場合があります。取り込み後にカレンダー側の通知設定を確かめてください。</p>' +
      '<h3>最初の10件</h3>' + table(['日付', '名前', '時刻'], preview) +
      (res.skipped.length
        ? '<h3>作らなかった回（' + res.skipped.length + '件）</h3>' +
          table(['日付', '名前', '理由'], res.skipped.slice(0, 20).map(function (s) {
            return [dateLabel(s.date), s.rule.label, s.reason];
          })) +
          (res.skipped.length > 20 ? '<p class="gd-note">ほか' + (res.skipped.length - 20) + '件</p>' : '')
        : '');
    $('gd-download').addEventListener('click', function () { track('tool_export', { kind: 'ics_download' }); });
    $('gd-open').addEventListener('click', function () {
      track('tool_export', { kind: 'ics_open' });
      window.open(blobUrl, '_blank');
    });
    $('gd-copy').addEventListener('click', function () {
      var text = res.events.map(function (e) {
        return G.fmt(e.date) + ' ' + e.rule.label + (e.moved ? '（祝日のため翌日）' : '');
      }).join('\n');
      function done() { $('gd-copy').textContent = 'コピーしました'; }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, function () { errEl.textContent = 'コピーできませんでした'; });
      } else errEl.textContent = 'このブラウザではコピーできません';
      track('tool_export', { kind: 'date_list_copy' });
    });
    saveInput(rules);
    var modes = [];
    rules.forEach(function (r) { if (modes.indexOf(r.mode) < 0) modes.push(r.mode); });
    track('tool_run', { ok: 1, rules_count: rules.length, mode_mix: modes.join('+'),
      events_bucket: res.events.length <= 50 ? '1-50' : res.events.length <= 200 ? '51-200' : '201+' });
  }
  $('gd-run').addEventListener('click', run);

  /* ---- 入力の保存（任意） ---- */
  function saveInput(rules) {
    if (!$('gd-save').checked) return;
    try {
      localStorage.setItem(LS_KEY, JSON.stringify({
        calName: $('gd-calname').value, months: $('gd-months').value,
        alarm: $('gd-alarm').value,
        rules: rules.map(function (r) {
          return { label: r.label, mode: r.mode, weekdays: r.weekdays, nth: r.nth,
                   weekday: r.weekday, base: r.base ? G.fmt(r.base) : null, dom: r.dom,
                   timeMode: r.timeMode, time: r.time, dur: r.dur, memo: r.memo };
        })
      }));
    } catch (e) {}
  }
  $('gd-clear-save').addEventListener('click', function () {
    try { localStorage.removeItem(LS_KEY); } catch (e) {}
    $('gd-clear-save').textContent = '保存した入力を消しました';
  });
  (function restore() {
    var saved = null;
    try { saved = JSON.parse(localStorage.getItem(LS_KEY) || 'null'); } catch (e) {}
    if (saved && saved.rules && saved.rules.length) {
      $('gd-calname').value = saved.calName || 'ごみ出し';
      $('gd-months').value = saved.months || '12';
      $('gd-alarm').value = saved.alarm || 'prev20';
      $('gd-save').checked = true;
      saved.rules.slice(0, MAX_RULES).forEach(function (r) { addRule(r); });
    } else {
      addRule({ label: '燃えるごみ', mode: 'weekly', weekdays: [2, 5] });
    }
  })();
})();
