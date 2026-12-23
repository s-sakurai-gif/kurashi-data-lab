/* p17 車は持つ？カーシェア？月の分岐回数: 計算部品（純粋関数）。ライブラリなし。
   税額データは一次資料から写したもの（出典・取得日は SOURCES.md と画面の出典欄）。 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.CarShareCalc = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var DATA = {
    asOf: '2026-12-24',
    // 自動車税（自家用乗用車・標準税率・年額）。[排気量の上限cc（以下）, 円]、null=それ超
    autoTax: {
      from2019_10: [[1000, 25000], [1500, 30500], [2000, 36000], [2500, 43500],
        [3000, 50000], [3500, 57000], [4000, 65500], [4500, 75500], [6000, 87000], [null, 110000]],
      before2019_10: [[1000, 29500], [1500, 34500], [2000, 39500], [2500, 45000],
        [3000, 51000], [3500, 58000], [4000, 66500], [4500, 76500], [6000, 88000], [null, 111000]],
      kei: 10800,        // 軽乗用・自家用（2015年4月以降に初度登録）
      keiOld: 7200       // 2015年3月以前に初めて車両番号の指定を受けた軽
    },
    // 自動車重量税（継続検査・2年自家用・エコカー減税なし・13年未満）を年割りにした額
    weightTaxPerYear: { perHalfTon: 4100, kei: 3300 },
    // 自賠責保険料 24か月・離島以外の地域（沖縄県を除く）・2026-11-01以降始期
    jibaiseki24: { normal: 18560, kei: 18660 }
  };

  function normalize(s) {
    return String(s == null ? '' : s)
      .replace(/[０-９．]/g, function (c) { return c === '．' ? '.' : String.fromCharCode(c.charCodeAt(0) - 0xFEE0); })
      .replace(/[,，\s　]/g, '');
  }
  // {ok,value} / {ok:false,code:'empty'|'num'|'range'}。opts: {int, optional}
  function parseField(raw, min, max, opts) {
    opts = opts || {};
    var s = normalize(raw);
    if (s === '') return opts.optional ? { ok: true, value: null } : { ok: false, code: 'empty' };
    if (!/^\d+(\.\d+)?$/.test(s)) return { ok: false, code: 'num' };
    var n = Number(s);
    if (opts.int && !Number.isInteger(n)) return { ok: false, code: 'int' };
    if (n < min || n > max) return { ok: false, code: 'range' };
    return { ok: true, value: n };
  }

  function autoTaxYear(kind, cc, oldReg, keiOld) {
    if (kind === 'kei') return keiOld ? DATA.autoTax.keiOld : DATA.autoTax.kei;
    var table = oldReg ? DATA.autoTax.before2019_10 : DATA.autoTax.from2019_10;
    for (var i = 0; i < table.length; i++) {
      if (table[i][0] === null || cc <= table[i][0]) return table[i][1];
    }
    return table[table.length - 1][1];
  }
  function weightTaxYear(kind, wtKg) {
    if (kind === 'kei') return DATA.weightTaxPerYear.kei;
    return DATA.weightTaxPerYear.perHalfTon * Math.ceil(wtKg / 500);
  }

  // ローン: 元金L・年率rate%・回数n。月返済Mと、mか月時点までのローン関連支出
  function loan(L, rate, n, m) {
    if (n === 0 || L === 0) return { M: 0, paidTotal: 0, balance: 0, interest: 0 };
    var i = rate / 100 / 12;
    var M = i > 0 ? L * i / (1 - Math.pow(1 + i, -n)) : L / n;
    var balance, paidTotal;
    if (m >= n) { balance = 0; paidTotal = M * n; }
    else {
      balance = i > 0 ? L * Math.pow(1 + i, m) - M * (Math.pow(1 + i, m) - 1) / i
                      : L - M * m;
      paidTotal = M * m + balance;
    }
    return { M: M, paidTotal: paidTotal, balance: balance, interest: M * n - L };
  }

  // 分岐点の場合分け。a=F-csFee（固定費差）, b=c-v（1回あたり差）
  // 戻り値 {kind, kStar, threshold} kind: ownAbove|csAlways|ownAlways|ownBelow|csAboveZero|equal
  function breakeven(a, b) {
    var EPS = 1e-9;
    function snap(x) { var r = Math.round(x); return Math.abs(x - r) < EPS ? r : x; }
    if (Math.abs(a) < EPS && Math.abs(b) < EPS) return { kind: 'equal', kStar: null, threshold: null };
    if (a > EPS && b > EPS) {
      var k1 = snap(a / b);
      return { kind: 'ownAbove', kStar: k1, threshold: Math.floor(k1) + 1 };
    }
    if (a > EPS && b <= EPS) return { kind: 'csAlways', kStar: null, threshold: null };
    if (a < -EPS && b < -EPS) {
      var k2 = snap(a / b);
      return { kind: 'ownBelow', kStar: k2, threshold: Math.ceil(k2) - 1 };
    }
    if (Math.abs(a) <= EPS && b < -EPS) return { kind: 'csAboveZero', kStar: 0, threshold: 0 };
    // a<=0 かつ b>0、または a<0 かつ b=0
    return { kind: 'ownAlways', kStar: null, threshold: null, zeroEqual: Math.abs(a) <= EPS };
  }

  /* 入力 v（数値化済み）:
     price,fees,down,rate,loanY,holdY,resale,kind('normal'|'kei'),cc,wt,
     oldReg,keiOld(bool),taxOverride,wtOverride(null可),ins,park,inspCost,jibaiseki,maint,eff,gas,
     k,d,h,csFee,cs15,csKm,subFee,rentFee(null可) */
  function compute(v) {
    var m = 12 * v.holdY, n = 12 * v.loanY;
    var L = v.price - v.down;
    var ln = loan(L, v.rate, n, m);
    var total = n === 0 ? v.price + v.fees - v.resale
                        : v.down + v.fees + ln.paidTotal - v.resale;
    var taxY = v.taxOverride != null ? v.taxOverride
                                     : autoTaxYear(v.kind, v.cc, v.oldReg, v.keiOld);
    var wtY = v.wtOverride != null ? v.wtOverride : weightTaxYear(v.kind, v.wt);
    var parts = {
      depreciation: total / m,
      tax: taxY / 12,
      weightTax: wtY / 12,
      insurance: v.ins / 12,
      parking: v.park,
      inspection: (v.inspCost + v.jibaiseki) / 24,
      maintenance: v.maint / 12
    };
    var F = parts.depreciation + parts.tax + parts.weightTax + parts.insurance +
            parts.parking + parts.inspection + parts.maintenance;
    var fuel = v.d / v.eff * v.gas;                       // 保有の1回あたり燃料代
    var csOnce = Math.ceil(v.h * 4) * v.cs15 + v.d * v.csKm; // カーシェア1回
    var own = function (k) { return F + k * fuel; };
    var cs = function (k) { return v.csFee + k * csOnce; };
    var be = breakeven(F - v.csFee, csOnce - fuel);
    var res = {
      months: m, loanM: ln.M, loanPaidTotal: ln.paidTotal, loanBalance: ln.balance,
      interest: ln.interest, total: total, taxYear: taxY, weightTaxYear: wtY,
      parts: parts, fixed: F, fuelOnce: fuel, csOnce: csOnce,
      ownAtK: own(v.k), csAtK: cs(v.k), diffAtK: own(v.k) - cs(v.k),
      breakeven: be, own: own, cs: cs,
      subAtK: v.subFee != null ? v.subFee + v.k * fuel : null,
      subDiff: v.subFee != null ? F - v.subFee : null,
      rentAtK: v.rentFee != null ? v.k * (v.rentFee + fuel) : null,
      rentBreakeven: (v.rentFee != null && v.rentFee > 0) ? F / v.rentFee : null,
      warnResale: v.resale > v.price
    };
    return res;
  }

  function yen(x) { return Math.round(x).toLocaleString('ja-JP') + '円'; }

  function headline(res, k) {
    var be = res.breakeven;
    switch (be.kind) {
      case 'ownAbove':
        return 'この条件では、月' + be.threshold + '回以上乗るなら車を持つ方が安くなります' +
          '（分岐点は約' + be.kStar.toFixed(1) + '回。回数は整数で数えるため' + be.threshold + '回以上）';
      case 'csAlways': return 'この条件では、乗る回数によらずカーシェアの方が安くなります';
      case 'ownAlways': return 'この条件では、乗る回数によらず車を持つ方が安くなります' +
        (be.zeroEqual ? '（月0回だけ同額です）' : '');
      case 'ownBelow':
        return 'この条件では、月' + be.threshold + '回以下なら車を持つ方が安くなります' +
          '（分岐点は約' + be.kStar.toFixed(1) + '回）';
      case 'csAboveZero': return 'この条件では、月1回以上乗るならカーシェアの方が安くなります（月0回は同額です）';
      default: return 'この条件では、保有とカーシェアは同額です';
    }
  }

  return { DATA: DATA, normalize: normalize, parseField: parseField,
           autoTaxYear: autoTaxYear, weightTaxYear: weightTaxYear, loan: loan,
           breakeven: breakeven, compute: compute, headline: headline, yen: yen };
});
