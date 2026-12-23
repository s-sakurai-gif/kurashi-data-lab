/* 賃貸と購入の総額比較: 計算部品（画面に依存しない純粋関数）。外部ライブラリなし。
   式は仕様書 batch-08 No.38 の 5.2 のとおり。入力は端末内だけで処理する。 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.RentBuyCalc = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var DEFAULTS = {
    rent: 120000, rentGrowth: 0, renewMonths: 1.0, initMonths: 3.0,
    price: 45000000, down: 4500000, closePct: 5.0, rate: 1.0, years: 35,
    tax: 150000, mnt: 30000, appr: -1.0, sellPct: 4.0,
    opp: 0, ded: 0, dedYears: 0
  };
  // id, 最小, 最大, 整数か
  var FIELDS = [
    ['rent', 10000, 2000000, 0], ['rentGrowth', -5, 10, 0],
    ['renewMonths', 0, 3, 0], ['initMonths', 0, 10, 0],
    ['price', 1000000, 500000000, 0], ['down', 0, 500000000, 0],
    ['closePct', 0, 15, 0], ['rate', 0, 10, 0], ['years', 1, 50, 1],
    ['tax', 0, 3000000, 0], ['mnt', 0, 500000, 0],
    ['appr', -10, 10, 0], ['sellPct', 0, 10, 0],
    ['opp', 0, 10, 0], ['ded', 0, 1000000, 0], ['dedYears', 0, 20, 1]
  ];

  function normalize(s) {
    return String(s == null ? '' : s).normalize('NFKC').replace(/[,，\s　]/g, '');
  }
  function parseField(raw, min, max, isInt) {
    var s = normalize(raw);
    if (s === '') return { ok: false, code: 'empty' };
    if (!/^-?(\d+\.?\d*|\.\d+)$/.test(s)) return { ok: false, code: 'nan' };
    var n = Number(s);
    if (isInt && Math.floor(n) !== n) return { ok: false, code: 'int' };
    if (n < min || n > max) return { ok: false, code: 'range' };
    return { ok: true, value: n };
  }
  // 負数も絶対値で丸めてから符号を戻す
  function roundHalf(x) { return (x < 0 ? -1 : 1) * Math.round(Math.abs(x)); }
  function fmtYen(x) {
    var v = roundHalf(x), sign = v < 0 ? '−' : '';
    return sign + Math.abs(v).toLocaleString('ja-JP') + '円';
  }
  function fmtSigned(x) {
    var v = roundHalf(x);
    return (v > 0 ? '+' : v < 0 ? '−' : '±') + Math.abs(v).toLocaleString('ja-JP') + '円';
  }
  function fmtMan(x) { // 万円・小数1位
    var v = roundHalf(x / 1000) / 10;
    return (v < 0 ? '−' : '') + Math.abs(v).toLocaleString('ja-JP', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + '万円';
  }

  function monthly(p) {
    var L = p.price - p.down, n = 12 * p.years, r = p.rate / 100 / 12;
    if (L <= 0) return 0;
    if (r === 0) return L / n;
    return L * r / (1 - Math.pow(1 + r, -n));
  }
  function balance(p, k) {
    var L = p.price - p.down, n = 12 * p.years, r = p.rate / 100 / 12;
    var kk = Math.min(k, n), M = monthly(p), b;
    if (L <= 0) return 0;
    if (r === 0) b = L - M * kk;
    else b = L * Math.pow(1 + r, kk) - M * (Math.pow(1 + r, kk) - 1) / r;
    return Math.abs(b) < 0.5 ? 0 : b;
  }
  function rentParts(p, t) {
    var g = p.rentGrowth / 100, q = p.opp / 100;
    var init = p.initMonths * p.rent, rentSum = 0, renew = 0, y, k;
    for (y = 1; y <= t; y++) rentSum += 12 * p.rent * Math.pow(1 + g, y - 1);
    for (k = 1; k <= Math.floor((t - 1) / 2); k++) renew += p.renewMonths * p.rent * Math.pow(1 + g, 2 * k);
    var opp = init * (Math.pow(1 + q, t) - 1);
    return { init: init, rent: rentSum, renew: renew, opp: opp, total: init + rentSum + renew + opp };
  }
  function buyParts(p, t) {
    var M = monthly(p), close = p.closePct / 100 * p.price, q = p.opp / 100;
    var repay = 12 * M * Math.min(t, p.years);
    var tax = p.tax * t, mnt = 12 * p.mnt * t;
    var ded = p.ded * Math.min(t, p.dedYears);
    var opp = (p.down + close) * (Math.pow(1 + q, t) - 1);
    var sellPrice = p.price * Math.pow(1 + p.appr / 100, t);
    var sellNet = sellPrice * (1 - p.sellPct / 100) - balance(p, 12 * t);
    var total = p.down + close + repay + tax + mnt - ded + opp - sellNet;
    return { down: p.down, close: close, repay: repay, tax: tax, mnt: mnt, ded: ded,
             opp: opp, sellNet: sellNet, sellPrice: sellPrice, balance: balance(p, 12 * t), total: total };
  }
  function compute(p) {
    var rows = [], t;
    for (t = 1; t <= 40; t++) {
      var nr = rentParts(p, t).total, nb = buyParts(p, t).total;
      rows.push({ t: t, rent: nr, buy: nb, diff: nb - nr });
    }
    var breakeven = null, reversal = null;
    rows.forEach(function (r) { if (breakeven === null && r.diff <= 0) breakeven = r.t; });
    if (breakeven !== null) {
      rows.forEach(function (r) { if (reversal === null && r.t > breakeven && r.diff > 0) reversal = r.t; });
    }
    return { monthly: monthly(p), rows: rows, breakeven: breakeven, reversal: reversal };
  }
  function validate(p) {
    if (p.down > p.price) return { ok: false, code: 'down_gt_price', field: 'down',
      message: '頭金は物件価格以下にしてください' };
    return { ok: true };
  }
  return { DEFAULTS: DEFAULTS, FIELDS: FIELDS, normalize: normalize, parseField: parseField,
           roundHalf: roundHalf, fmtYen: fmtYen, fmtSigned: fmtSigned, fmtMan: fmtMan,
           monthly: monthly, balance: balance, rentParts: rentParts, buyParts: buyParts,
           compute: compute, validate: validate };
});
