"use strict";
/* No.37 木材・合板: 材積・重さの計算（純粋関数）。仕様書 batch-08 No.37。 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.KdlLumber = factory();
})(typeof self !== "undefined" ? self : this, function () {
  function roundTo(x, k) {
    var p = Math.pow(10, k);
    return Math.round((x + Number.EPSILON) * p) / p;
  }
  function fmt(x, k) { return roundTo(x, k).toFixed(k); }
  /* t,w,L は mm、rho は g/cm3、qty 本数、cap 積載量kg（0なら率なし） */
  function calc(t, w, L, rho, qty, cap) {
    var area = t * w / 100;                 // 断面積 cm2
    var volume = t * w * L / 1e9;           // 1本の材積 m3
    var weight = volume * rho * 1000;       // 1本の重さ kg
    var totalVolume = volume * qty;
    var totalWeight = weight * qty;
    return {
      area: area, volume: volume, weight: weight,
      totalVolume: totalVolume, totalWeight: totalWeight,
      loadRate: cap > 0 ? totalWeight / cap * 100 : null,
      areaText: fmt(area, 2), volumeText: fmt(volume, 5), weightText: fmt(weight, 1),
      totalVolumeText: fmt(totalVolume, 5), totalWeightText: fmt(totalWeight, 1),
      loadRateText: cap > 0 ? fmt(totalWeight / cap * 100, 1) : null
    };
  }
  function parseNum(s) {
    if (s == null) return NaN;
    var norm = String(s).normalize("NFKC").replace(/[,、\s]/g, "");
    if (norm === "") return NaN;
    return Number(norm);
  }
  /* 入力検証。spec: {label,min,max,integer} */
  function validateField(raw, spec) {
    var v = parseNum(raw);
    if (!isFinite(v) || v < spec.min || v > spec.max ||
        (spec.integer && !Number.isInteger(v))) {
      return { ok: false, value: v,
               message: spec.label + "は" + spec.min + "〜" + spec.max + "の" +
                        (spec.integer ? "整数" : "数字") + "で入れてください" };
    }
    return { ok: true, value: v };
  }
  return { calc: calc, roundTo: roundTo, fmt: fmt, parseNum: parseNum,
           validateField: validateField };
});
