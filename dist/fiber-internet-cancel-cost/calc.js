/* 光回線 乗り換え・解約月の実質負担: 計算部品（画面に依存しない純粋関数）。ライブラリなし。 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.FiberCalc = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  // 全角数字・カンマ・空白を取り除いて半角の数字列にする
  function normalize(s) {
    return String(s == null ? '' : s)
      .replace(/[０-９]/g, function (c) { return String.fromCharCode(c.charCodeAt(0) - 0xFEE0); })
      .replace(/[,，\s　]/g, '');
  }

  // 戻り値: {ok:true, value} または {ok:false, code:'empty'|'int'|'range'}
  function parseField(raw, min, max) {
    var s = normalize(raw);
    if (s === '') return { ok: false, code: 'empty' };
    if (!/^\d+$/.test(s)) return { ok: false, code: 'int' };
    var n = Number(s);
    if (n < min || n > max) return { ok: false, code: 'range' };
    return { ok: true, value: n };
  }

  var MSG = {
    empty: 'この欄に数字を入れてください',
    int: '0以上の整数で入力してください',
    kgtn: '支払い済みの回数は分割回数以下にしてください'
  };

  // specs: [{id,min,max}]（画面の順）。raw: {id: 文字列}
  function validate(raw, specs) {
    var errors = {}, values = {}, first = null, i, sp, r;
    for (i = 0; i < specs.length; i++) {
      sp = specs[i];
      r = parseField(raw[sp.id], sp.min, sp.max);
      if (r.ok) values[sp.id] = r.value;
      else {
        errors[sp.id] = r.code === 'range'
          ? sp.min.toLocaleString('ja-JP') + '〜' + sp.max.toLocaleString('ja-JP') + 'の範囲で入力してください'
          : MSG[r.code];
        if (!first) first = sp.id;
      }
    }
    if (values.ctorPaid != null && values.ctorN != null && values.ctorPaid > values.ctorN) {
      errors.ctorPaid = MSG.kgtn;
      if (!first) first = 'ctorPaid';
    }
    return { ok: !first, errors: errors, values: values, first: first };
  }

  // 工事費の残り R(t)。整数のまま四捨五入（0.5は切り上げ）
  function remain(C, N, k, t) {
    if (N === 0) return 0;
    return Math.floor((2 * C * Math.max(0, N - k - t) + N) / (2 * N));
  }

  function penaltyAt(P, f, t) { return t < f ? P : 0; }

  function parts(v, t) {
    var H = v.horizon;
    var cb = (t + v.cbMonth <= H) ? v.cashback : 0;
    var p = {
      cur: v.curFee * t,
      remain: remain(v.ctorTotal, v.ctorN, v.ctorPaid, t),
      penalty: penaltyAt(v.penalty, v.freeFrom, t),
      init: v.initCost,
      newCtor: v.newCtor,
      next: v.newFee * (H - t),
      cashback: cb
    };
    p.total = p.cur + p.remain + p.penalty + p.init + p.newCtor + p.next - p.cashback;
    return p;
  }

  function compute(v) {
    var H = v.horizon, sw = [], t;
    for (t = 0; t < H; t++) sw.push(parts(v, t).total);
    var st = v.curFee * H;
    var min = sw[0], minT = 0;
    for (t = 1; t < H; t++) if (sw[t] < min) { min = sw[t]; minT = t; }
    var end = minT;
    while (end + 1 < H && sw[end + 1] === min) end++;
    var diff = st - min;
    return {
      H: H, sw: sw, st: st, min: min, minT: minT, rangeEnd: end, diff: diff,
      kind: diff > 0 ? 'better' : (diff < 0 ? 'worse' : 'same'),
      rows: sw.map(function (x, i) { return { t: i, total: x, diff: st - x }; })
    };
  }

  // グラフの縦軸: 刻み u は {1,2,5}x10^n のうち (max-min)/u<=8 となる最小
  function niceAxis(minV, maxV) {
    var lo0, hi0, rMin = minV, rMax = maxV;
    if (maxV === minV) {
      if (minV === 0) { lo0 = 0; hi0 = 1; rMin = 0; rMax = 1; }
      else { lo0 = minV * 0.9; hi0 = minV * 1.1; rMin = lo0; rMax = hi0; }
    } else { lo0 = minV * 0.95; hi0 = maxV * 1.05; }
    var u = 1, found = false, n, m, c;
    for (n = 0; n < 15 && !found; n++) {
      for (m = 0; m < 3; m++) {
        c = [1, 2, 5][m] * Math.pow(10, n);
        if ((rMax - rMin) / c <= 8) { u = c; found = true; break; }
      }
    }
    return { lo: Math.floor(lo0 / u) * u, hi: Math.ceil(hi0 / u) * u, u: u };
  }

  function csvText(res) {
    var lines = ['解約月(t),総支出,乗り換えない場合との差'];
    res.rows.forEach(function (r) { lines.push(r.t + ',' + r.total + ',' + r.diff); });
    return '﻿' + lines.join('\r\n') + '\r\n';
  }

  function yen(n) { return n.toLocaleString('ja-JP') + '円'; }

  // 見出し結果の文
  function headline(res) {
    if (res.kind === 'better') {
      var s = '最も負担が小さいのは「' + res.minT + 'か月後に乗り換え」：総支出 ' + yen(res.min) +
        '（乗り換えない場合より ' + yen(res.diff) + ' 少ない）';
      var rg = res.rangeEnd > res.minT ? res.minT + '〜' + res.rangeEnd + 'か月後は同額' : '';
      return { main: s, sub: rg };
    }
    if (res.kind === 'worse') {
      return { main: 'この条件では乗り換えない方が ' + yen(-res.diff) + ' 安くなります', sub: '' };
    }
    return { main: 'この条件では乗り換えても総支出は変わりません', sub: '' };
  }

  return {
    normalize: normalize, parseField: parseField, validate: validate, remain: remain,
    penaltyAt: penaltyAt, parts: parts, compute: compute, niceAxis: niceAxis,
    csvText: csvText, headline: headline, yen: yen, MSG: MSG
  };
});
