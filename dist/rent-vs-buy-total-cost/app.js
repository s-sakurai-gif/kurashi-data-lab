/* 賃貸と購入の総額比較: 画面。入力は端末内だけで計算し、保存も送信もしない。 */
(function () {
  'use strict';
  var C = window.RentBuyCalc;
  var LABELS = { rent: '家賃（月額）', rentGrowth: '家賃の年上昇率（%）', renewMonths: '更新料（家賃の何か月分）',
    initMonths: '入居時に戻らない費用（家賃の何か月分）', price: '物件価格', down: '頭金',
    closePct: '購入時の諸費用（物件価格の%）', rate: 'ローン金利（年%）', years: '返済期間（年）',
    tax: '固定資産税・都市計画税（年額）', mnt: '管理費・修繕積立金（月額）',
    appr: '物件価格の年変動率（%・仮定）', sellPct: '売却時の費用（売却価格の%）',
    opp: '手元資金の運用利回り（年%・仮定）', ded: '購入側の税の戻り（円/年）', dedYears: 'その適用年数（年）' };
  var last = null, lastP = null;
  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) {
    return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }

  function readInputs() {
    var p = {}, ok = true, firstBad = null;
    C.FIELDS.forEach(function (f) {
      var id = f[0], el = $(id), err = $('err-' + id);
      var r = C.parseField(el.value, f[1], f[2], f[3]);
      if (!r.ok) {
        ok = false; if (!firstBad) firstBad = el;
        el.setAttribute('aria-invalid', 'true');
        err.textContent = LABELS[id] + 'は' + f[1].toLocaleString('ja-JP') + '〜' +
          f[2].toLocaleString('ja-JP') + 'の数字で入れてください';
      } else {
        el.removeAttribute('aria-invalid'); err.textContent = ''; p[id] = r.value;
      }
    });
    if (ok) {
      var v = C.validate(p);
      if (!v.ok) {
        ok = false; firstBad = $('down');
        $('down').setAttribute('aria-invalid', 'true');
        $('err-down').textContent = v.message;
      }
    }
    return { ok: ok, p: p, firstBad: firstBad };
  }

  function drawChart(res) {
    var cv = $('cv'); if (!cv || !cv.getContext) return;
    var dpr = window.devicePixelRatio || 1, W = 640, H = 320;
    cv.width = W * dpr; cv.height = H * dpr;
    var ctx = cv.getContext('2d'); ctx.scale(dpr, dpr);
    var vals = [];
    res.rows.forEach(function (r) { vals.push(r.rent, r.buy); });
    var max = Math.max.apply(null, vals), min = Math.min(0, Math.min.apply(null, vals));
    var step = Math.pow(10, Math.floor(Math.log10(Math.max(max - min, 1) / 5)));
    [1, 2, 5, 10].some(function (m) { if ((max - min) / (step * m) <= 6) { step = step * m; return true; } return false; });
    var top = Math.ceil(max / step) * step, bot = Math.floor(min / step) * step;
    if (top === bot) top = bot + step;
    var L = 64, R = W - 70, T = 14, B = H - 34;
    function X(t) { return L + (t - 1) / 39 * (R - L); }
    function Y(v) { return B - (v - bot) / (top - bot) * (B - T); }
    ctx.font = '11px sans-serif'; ctx.fillStyle = '#444'; ctx.strokeStyle = '#ccc'; ctx.lineWidth = 1;
    for (var v = bot; v <= top; v += step) {
      ctx.beginPath(); ctx.moveTo(L, Y(v)); ctx.lineTo(R, Y(v)); ctx.stroke();
      ctx.textAlign = 'right'; ctx.fillText(Math.round(v / 10000).toLocaleString('ja-JP') + '万円', L - 4, Y(v) + 4);
    }
    ctx.textAlign = 'center';
    [1, 5, 10, 15, 20, 25, 30, 35, 40].forEach(function (t) { ctx.fillText(t + '年', X(t), H - 14); });
    if (res.breakeven) {
      ctx.strokeStyle = '#888'; ctx.setLineDash([4, 4]);
      ctx.beginPath(); ctx.moveTo(X(res.breakeven), T); ctx.lineTo(X(res.breakeven), B); ctx.stroke();
      ctx.setLineDash([]); ctx.fillStyle = '#333';
      ctx.fillText(res.breakeven + '年', X(res.breakeven), T + 2);
    }
    function line(key, color, dash, label) {
      ctx.strokeStyle = color; ctx.lineWidth = 2.4; ctx.setLineDash(dash);
      ctx.beginPath();
      res.rows.forEach(function (r, i) { if (i === 0) ctx.moveTo(X(r.t), Y(r[key])); else ctx.lineTo(X(r.t), Y(r[key])); });
      ctx.stroke(); ctx.setLineDash([]);
      ctx.fillStyle = color; ctx.textAlign = 'left';
      ctx.fillText(label, R + 6, Y(res.rows[39][key]) + 4);
    }
    line('rent', '#c7511f', [], '賃貸');
    line('buy', '#007185', [6, 4], '購入');
  }

  function detailHtml(p, t) {
    var rp = C.rentParts(p, t), bp = C.buyParts(p, t);
    function row(name, v) { return '<tr><th scope="row">' + name + '</th><td>' + C.fmtYen(v) + '</td></tr>'; }
    var sellName = bp.sellNet < 0 ? '売却手取り（マイナス。不足分が自己負担になります）' : '売却手取り（差し引き）';
    return '<h3>' + t + '年住んだ場合の内訳</h3>' +
      '<div class="twrap"><table><caption>賃貸の内訳</caption><tbody>' +
      row('入居時に戻らない費用', rp.init) + row('家賃の合計', rp.rent) +
      row('更新料の合計', rp.renew) + row('入居時費用の機会費用', rp.opp) +
      '<tr class="sum"><th scope="row">賃貸の総額</th><td>' + C.fmtYen(rp.total) + '</td></tr></tbody></table></div>' +
      '<div class="twrap"><table><caption>購入の内訳</caption><tbody>' +
      row('頭金', bp.down) + row('購入時の諸費用', bp.close) + row('返済の合計', bp.repay) +
      row('固定資産税・都市計画税の合計', bp.tax) + row('管理費・修繕積立金の合計', bp.mnt) +
      row('税の戻り（差し引き）', -bp.ded) + row('頭金・諸費用の機会費用', bp.opp) +
      row(sellName, -bp.sellNet) +
      '<tr class="sum"><th scope="row">購入の実質総額</th><td>' + C.fmtYen(bp.total) + '</td></tr>' +
      row('参考: その時点の残りローン（総額には足していません）', bp.balance) +
      row('参考: 仮定した売却価格', bp.sellPrice) +
      '</tbody></table></div>';
  }

  function run() {
    var inp = readInputs();
    if (!inp.ok) { $('r').innerHTML = '<p class="err">入力を確認してください。結果は出していません。</p>';
      if (inp.firstBad) inp.firstBad.focus(); return; }
    var p = inp.p, res = C.compute(p);
    last = res; lastP = p;
    var head;
    if (res.breakeven) {
      var d = res.rows[res.breakeven - 1].diff;
      head = '購入の総額が賃貸を下回るのは <strong>' + res.breakeven + '年目</strong> からです（' +
        res.breakeven + '年住むと購入のほうが約' + C.fmtMan(Math.abs(d)) + '少なくなります）。';
      if (res.reversal) head += res.breakeven + '年目に一度逆転しますが、その後' + res.reversal +
        '年目に再び賃貸が少なくなります。';
    } else {
      head = '40年住んでも購入の総額は賃貸を下回りません（40年で購入が約' +
        C.fmtMan(res.rows[39].diff) + '多くなります）。';
    }
    var years = [1, 2, 3, 5, 7, 10, 15, 20, 25, 30, 35, 40];
    var trs = years.map(function (t) {
      var r = res.rows[t - 1];
      return '<tr' + (t === res.breakeven ? ' class="min"' : '') + '><td>' + t + '年</td><td>' +
        C.fmtYen(r.rent) + '</td><td>' + C.fmtYen(r.buy) + '</td><td>' + C.fmtSigned(r.diff) + '</td></tr>';
    }).join('');
    var defYear = res.breakeven || 10, opts = '';
    for (var t = 1; t <= 40; t++) opts += '<option value="' + t + '"' + (t === defYear ? ' selected' : '') + '>' + t + '年</option>';
    var premise = C.FIELDS.map(function (f) {
      return '<li>' + esc(LABELS[f[0]]) + ': ' + esc(String(p[f[0]])) + '</li>'; }).join('');
    $('r').innerHTML =
      '<p class="rb-head">' + head + '</p>' +
      '<p>毎月の返済額 約' + C.fmtYen(res.monthly) + '（元利均等・金利は全期間一定の前提）</p>' +
      '<p class="warn">この結果は、入れた前提どおりの計算です。将来の価格や金利の予想ではなく、' +
      '購入・借入・運用を勧める助言でもありません。初期値は機会費用0%・金利一定・突発の修繕なしのため、' +
      '購入の総額は小さく出やすい前提です。</p>' +
      '<canvas id="cv" width="640" height="320" role="img" ' +
      'aria-label="年数ごとの総額の推移。賃貸と購入の折れ線" style="width:100%;height:auto"></canvas>' +
      '<p class="legend">橙の実線が賃貸、青緑の点線が購入です。縦の破線は分岐年です。</p>' +
      '<div class="twrap"><table><thead><tr><th>住む年数</th><th>賃貸の総額</th>' +
      '<th>購入の実質総額</th><th>差（購入−賃貸）</th></tr></thead><tbody>' + trs + '</tbody></table></div>' +
      '<p><label for="detail-year">内訳を見る年数</label> <select id="detail-year">' + opts + '</select></p>' +
      '<div id="detail">' + detailHtml(p, defYear) + '</div>' +
      '<h3>この結果の前提</h3><ul>' + premise + '</ul>' +
      '<p><button type="button" id="btn-copy">結果をコピー</button> ' +
      '<button type="button" id="btn-csv">年別表をCSVで保存</button></p><p id="save-msg" aria-live="polite"></p>';
    drawChart(res);
    $('detail-year').addEventListener('change', function () {
      $('detail').innerHTML = detailHtml(lastP, Number(this.value));
    });
    $('btn-copy').addEventListener('click', copyResult);
    $('btn-csv').addEventListener('click', saveCsv);
  }

  function resultText() {
    var lines = ['賃貸と購入の総額比較（くらしデータラボ）',
      last.breakeven ? '分岐年: ' + last.breakeven + '年目から購入の総額が賃貸を下回ります'
                     : '40年以内では分岐しません',
      '毎月の返済額 約' + C.fmtYen(last.monthly), '年数,賃貸の総額,購入の実質総額,差'];
    last.rows.forEach(function (r) {
      lines.push(r.t + ',' + C.roundHalf(r.rent) + ',' + C.roundHalf(r.buy) + ',' + C.roundHalf(r.diff));
    });
    lines.push('前提:');
    C.FIELDS.forEach(function (f) { lines.push(LABELS[f[0]] + ': ' + lastP[f[0]]); });
    lines.push('入れた前提どおりの計算であり、将来の予想や購入・借入の助言ではありません。');
    return lines.join('\n');
  }
  function copyResult() {
    var txt = resultText();
    function done() { $('save-msg').textContent = '結果をコピーしました。'; }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(txt).then(done, function () { fallback(); });
    } else fallback();
    function fallback() {
      var ta = document.createElement('textarea'); ta.value = txt;
      document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy'); done(); } catch (e) { $('save-msg').textContent = 'コピーできませんでした。'; }
      ta.remove();
    }
  }
  function saveCsv() {
    var lines = ['年数,賃貸の総額,購入の実質総額,差'];
    last.rows.forEach(function (r) {
      lines.push(r.t + ',' + C.roundHalf(r.rent) + ',' + C.roundHalf(r.buy) + ',' + C.roundHalf(r.diff));
    });
    var blob = new Blob(['\ufeff' + lines.join('\r\n') + '\r\n'], { type: 'text/csv;charset=utf-8' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = 'rent-vs-buy.csv';
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
    $('save-msg').textContent = 'CSVを保存しました。';
  }

  document.addEventListener('DOMContentLoaded', function () {
    $('go').addEventListener('click', run);
    $('reset').addEventListener('click', function () {
      C.FIELDS.forEach(function (f) { $(f[0]).value = C.DEFAULTS[f[0]]; $('err-' + f[0]).textContent = ''; });
      $('r').innerHTML = ''; last = null;
    });
    document.querySelectorAll('#f input').forEach(function (el) {
      el.addEventListener('input', function () {
        if (last) $('r').insertAdjacentHTML('afterbegin',
          '<p class="warn" id="stale">入力が変わりました。もう一度「比べる」を押してください。</p>');
        var s = document.querySelectorAll('#stale');
        for (var i = 1; i < s.length; i++) s[i].remove();
      });
    });
  });
})();
