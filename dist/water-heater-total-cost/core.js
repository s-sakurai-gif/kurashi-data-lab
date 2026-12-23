"use strict";
/* No.15 給湯器の買い替え 10年総額で比較: 純粋な計算関数（ブラウザ・Node 共用）。
   式は仕様書 batch-03 15.5 のとおり。初期値は説明用の例で、実勢の統計ではない。 */
(function (root, factory) {
  var api = factory();
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.WaterHeaterCore = api;
})(typeof self !== "undefined" ? self : this, function () {
  var RANGES = {
    people: [1, 10, true], liters: [5, 300], thot: [30, 60], tin: [0, 30],
    gasmj: [20, 130], gasprice: [0, 1000], geff: [50, 100], eprice: [0, 100],
    cope: [1.0, 6.0], hpshare: [0, 100], coph: [1.0, 6.0], growth: [-5, 10],
    years: [1, 30, true], gasbase: [0, 100000]
  };
  ["A", "B", "C"].forEach(function (x) {
    RANGES["init" + x] = [0, 5000000];
    RANGES["sub" + x] = [0, 1000000];
    RANGES["main" + x] = [0, 200000];
    RANGES["life" + x] = [1, 30, true];
  });

  function validate(inp) {
    var errors = {};
    Object.keys(RANGES).forEach(function (k) {
      var v = inp[k], r = RANGES[k];
      if (v === "" || v === null || v === undefined || (typeof v === "string" && v.trim() === "")) {
        errors[k] = "数字を入れてください"; return;
      }
      var n = Number(v);
      if (!isFinite(n)) { errors[k] = "数字を入れてください"; return; }
      if (r[2] && Math.floor(n) !== n) { errors[k] = "整数を入れてください"; return; }
      if (n < r[0] || n > r[1]) errors[k] = r[0] + "〜" + r[1] + "の範囲で入れてください";
    });
    if (isFinite(Number(inp.thot)) && isFinite(Number(inp.tin)) && inp.thot !== "" && inp.tin !== "" && Number(inp.thot) <= Number(inp.tin)) {
      errors.thot = "給湯温度は給水温度より高くしてください";
    }
    return errors;
  }

  function num(inp, k) { return Number(inp[k]); }

  /* 年間光熱費と熱量。costB は gasbase を引いて0未満にしない。 */
  function annual(inp) {
    var Q = num(inp, "people") * num(inp, "liters") * 4.186 *
      (num(inp, "thot") - num(inp, "tin")) / 1000 * 365; // MJ/年
    var Qkwh = Q / 3.6;
    var gasDenom = num(inp, "geff") / 100 * num(inp, "gasmj");
    var gasA = Q / gasDenom;
    var elecB = Qkwh / num(inp, "cope");
    var share = num(inp, "hpshare") / 100;
    var elecC = Qkwh * share / num(inp, "coph");
    var gasC = Q * (1 - share) / gasDenom;
    return {
      Q: Q, Qkwh: Qkwh,
      A: { gas: gasA, elec: 0, cost: gasA * num(inp, "gasprice") },
      B: { gas: 0, elec: elecB, cost: Math.max(0, elecB * num(inp, "eprice") - num(inp, "gasbase")) },
      C: { gas: gasC, elec: elecC, cost: elecC * num(inp, "eprice") + gasC * num(inp, "gasprice") }
    };
  }

  function growthSum(growthPct, n) {
    var g = growthPct / 100;
    if (g === 0) return n;
    return (Math.pow(1 + g, n) - 1) / g;
  }

  function total(inp, ann, x, n) {
    var init = num(inp, "init" + x), sub = num(inp, "sub" + x);
    var life = num(inp, "life" + x);
    var replacements = Math.max(0, Math.ceil(n / life) - 1);
    return Math.max(0, init - sub)
      + ann[x].cost * growthSum(num(inp, "growth"), n)
      + num(inp, "main" + x) * n
      + init * replacements;
  }

  function crossover(inp, ann, x) {
    for (var n = 1; n <= 30; n++) {
      if (total(inp, ann, x, n) <= total(inp, ann, "A", n)) return n;
    }
    return null;
  }

  function calc(inp) {
    var errors = validate(inp);
    if (Object.keys(errors).length) return { errors: errors };
    var ann = annual(inp), years = num(inp, "years"), out = { errors: {}, annual: ann, totals: {}, notes: [] };
    ["A", "B", "C"].forEach(function (x) {
      out.totals[x] = {
        years: total(inp, ann, x, years),
        y10: total(inp, ann, x, 10),
        y15: total(inp, ann, x, 15),
        series: []
      };
      for (var n = 1; n <= 30; n++) out.totals[x].series.push(total(inp, ann, x, n));
      if (num(inp, "sub" + x) > num(inp, "init" + x)) {
        out.notes.push(x + "は補助金などが本体＋工事費より大きいため、初回の負担は0円として計算しています。");
      }
    });
    out.crossB = crossover(inp, ann, "B");
    out.crossC = crossover(inp, ann, "C");
    if (num(inp, "people") * num(inp, "liters") > 1500) out.notes.push("入力が大きい値です（1日の湯量が1,500Lを超えています）。");
    if (num(inp, "gasprice") === 0 || num(inp, "eprice") === 0) out.notes.push("単価が0円の項目があります。");
    if (num(inp, "hpshare") === 0) out.notes.push("ハイブリッドのヒートポンプ負担率が0%のため、Cはガスのみで計算しています。");
    if (num(inp, "hpshare") === 100) out.notes.push("ハイブリッドのヒートポンプ負担率が100%のため、Cはヒートポンプのみで計算しています。");
    return out;
  }

  var DEFAULTS = {
    people: 4, liters: 115, thot: 40, tin: 15, gasmj: 45, gasprice: 180,
    geff: 95, eprice: 30, cope: 3.3, hpshare: 70, coph: 3.0, growth: 0,
    years: 10, gasbase: 0,
    initA: 250000, subA: 0, mainA: 0, lifeA: 10,
    initB: 600000, subB: 0, mainB: 0, lifeB: 15,
    initC: 700000, subC: 0, mainC: 0, lifeC: 15
  };

  return { RANGES: RANGES, DEFAULTS: DEFAULTS, validate: validate,
           annual: annual, growthSum: growthSum, total: total,
           crossover: crossover, calc: calc };
});
