"use strict";
/* No.27 複合機リースと購入の総額比較 純粋関数。外部ライブラリなし。 */
(function (root) {
  function parseNum(s) {
    if (typeof s === "number") return s;
    if (s == null) return NaN;
    var t = String(s).normalize("NFKC").replace(/[,\s]/g, "");
    if (t === "") return NaN;
    return Number(t);
  }
  var FIELDS = [
    ["term", "期間", 12, 84, true], ["sb", "月の白黒印刷枚数", 0, 200000, true],
    ["sc", "月のカラー印刷枚数", 0, 200000, true], ["taxRate", "税率", 0, 30, false],
    ["L", "月額リース料", 0, 10000000, false], ["fixL", "リースの月の保守料", 0, 1000000, false],
    ["pbL", "リースの白黒単価", 0, 100, false], ["pcL", "リースのカラー単価", 0, 500, false],
    ["fbL", "リースの白黒無料枚数", 0, 200000, true], ["fcL", "リースのカラー無料枚数", 0, 200000, true],
    ["P", "本体価格", 0, 50000000, false], ["fixB", "購入の月の保守料", 0, 1000000, false],
    ["pbB", "購入の白黒単価", 0, 100, false], ["pcB", "購入のカラー単価", 0, 500, false],
    ["fbB", "購入の白黒無料枚数", 0, 200000, true], ["fcB", "購入のカラー無料枚数", 0, 200000, true],
    ["R", "売却見込み額", 0, 50000000, false]
  ];
  function validate(v) {
    var errors = {};
    FIELDS.forEach(function (f) {
      var key = f[0], label = f[1], min = f[2], max = f[3], isInt = f[4], x = v[key];
      if (x == null || (typeof x === "number" && isNaN(x))) { errors[key] = label + "を入力してください"; return; }
      if (x < min || x > max) { errors[key] = label + "は" + min + "〜" + max + "の範囲で入力してください"; return; }
      if (isInt && !Number.isInteger(x)) errors[key] = label + "は整数で入力してください";
    });
    if (!errors.R && !errors.P && v.R > v.P) errors.R = "売却見込み額は本体価格以下にしてください";
    return errors;
  }
  // 金額欄を税抜にそろえた値で計算する。taxMode: "ex" 税抜入力 / "in" 税込入力
  function calc(v) {
    var div = v.taxMode === "in" ? 1 + v.taxRate / 100 : 1;
    var a = {};
    ["L", "fixL", "pbL", "pcL", "P", "fixB", "pbB", "pcB", "R"].forEach(function (k) { a[k] = v[k] / div; });
    var T = v.term;
    function lease(x) {
      return (a.L + a.fixL) * T + T * (Math.max(0, v.sb * x - v.fbL) * a.pbL +
        Math.max(0, v.sc * x - v.fcL) * a.pcL);
    }
    function buy(x) {
      return a.P + a.fixB * T + T * (Math.max(0, v.sb * x - v.fbB) * a.pbB +
        Math.max(0, v.sc * x - v.fcB) * a.pcB) - a.R;
    }
    function diff(x) { return lease(x) - buy(x); }
    // 分岐点: 0〜10倍を0.001刻みで走査し、符号が変わる最初の点を線形補間
    var breakeven = null, allZero = true, prevX = 0, prevD = diff(0);
    if (prevD !== 0) allZero = false;
    for (var i = 1; i <= 10000; i++) {
      var x = i / 1000, d = diff(x);
      if (d !== 0) allZero = false;
      if (breakeven === null && ((prevD < 0 && d > 0) || (prevD > 0 && d < 0))) {
        breakeven = prevX + (x - prevX) * (0 - prevD) / (d - prevD);
      } else if (breakeven === null && d === 0 && prevD !== 0 && x > 0) {
        breakeven = x;
      }
      prevX = x; prevD = d;
    }
    var sheets = T * (v.sb + v.sc);
    var taxMul = 1 + v.taxRate / 100;
    function pack(total) {
      return { exTax: total, inTax: total * taxMul, perMonth: total / T,
        perSheet: sheets > 0 ? total / sheets : null };
    }
    return {
      lease: pack(lease(1)), buy: pack(buy(1)),
      breakdown: {
        leaseMain: a.L * T, leaseFix: a.fixL * T,
        leaseMono: T * Math.max(0, v.sb - v.fbL) * a.pbL,
        leaseColor: T * Math.max(0, v.sc - v.fcL) * a.pcL,
        buyMain: a.P, buyFix: a.fixB * T,
        buyMono: T * Math.max(0, v.sb - v.fbB) * a.pbB,
        buyColor: T * Math.max(0, v.sc - v.fcB) * a.pcB,
        resale: a.R
      },
      rows: [0.5, 1, 1.5, 2, 3].map(function (x) {
        return { x: x, lease: lease(x), buy: buy(x), diff: diff(x) };
      }),
      breakeven: breakeven, allZero: allZero,
      diffAt1: diff(1), leaseAt: lease, buyAt: buy
    };
  }
  var api = { parseNum: parseNum, validate: validate, calc: calc, FIELDS: FIELDS };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.CopierLib = api;
})(typeof window !== "undefined" ? window : globalThis);
