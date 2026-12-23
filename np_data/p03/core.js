/* No.3 海外の電圧・プラグ形状: 判定ロジック（純粋な関数）。
   ブラウザでは window.PlugCore、Node では module.exports。 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.PlugCore = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // 電圧判定は整数の比較だけを使う（浮動小数の境界ずれを避ける）。
  // 許容は入力範囲の上+10%・下-10%（規格の値ではなく、この早見表の目安）。
  function judgeVoltage(dmin, dmax, v) {
    if (v * 10 > dmax * 11) return "down"; // 降圧の変圧器が必要
    if (v * 10 < dmin * 9) return "up";    // 昇圧の変圧器が必要
    return "ok";
  }
  function transformerVA(watt) {
    if (watt === null || watt === undefined || watt === "") return null;
    return Math.ceil(watt * 1.3 / 100) * 100;
  }
  // device: {dmin, dmax, hz: "both"|50|60|"unknown", plug: "A"|"B", watt: number|null}
  // country: {v:[], hz:[], plugs:[], note}
  function judge(device, country) {
    var volts = country.v.map(function (v) {
      return { v: v, result: judgeVoltage(device.dmin, device.dmax, v) };
    });
    var needDown = volts.some(function (x) { return x.result === "down"; });
    var needUp = volts.some(function (x) { return x.result === "up"; });
    var voltageMark = (needDown || needUp) ? "ng" : "ok";

    var hzResults = country.hz.map(function (hz) {
      if (device.hz === "both") return { hz: hz, result: "ok" };
      if (device.hz === "unknown") return { hz: hz, result: "caution" };
      return { hz: hz, result: Number(device.hz) === hz ? "ok" : "caution" };
    });
    var hzMark = hzResults.some(function (x) { return x.result !== "ok"; }) ? "caution" : "ok";

    var plugOk;
    if (device.plug === "B") plugOk = country.plugs.indexOf("B") >= 0;
    else plugOk = country.plugs.indexOf("A") >= 0 || country.plugs.indexOf("B") >= 0;
    var plugMark = plugOk ? "ok" : "caution";
    var recommended = plugOk ? null : country.plugs[0];

    var parts = [];
    if (needDown && needUp) parts.push("降圧と昇圧の両方の変圧器が必要な場合があります");
    else if (needDown) parts.push("降圧の変圧器が必要です");
    else if (needUp) parts.push("昇圧の変圧器が必要です");
    else parts.push("変圧器は不要です");
    parts.push(plugOk ? "変換プラグは不要です" : "変換プラグ（" + recommended + "型）が必要です");
    var conclusion = parts.join("、") + "。";
    if (voltageMark === "ok" && plugMark === "ok" && hzMark === "ok") {
      conclusion = "そのまま使えます。";
    } else if (hzMark === "caution") {
      conclusion += "周波数にご注意ください。";
    }
    return {
      volts: volts, needDown: needDown, needUp: needUp, voltageMark: voltageMark,
      hzResults: hzResults, hzMark: hzMark,
      plugOk: plugOk, plugMark: plugMark, recommended: recommended,
      va: (needDown || needUp) ? transformerVA(device.watt) : null,
      bigWatt: !!(device.watt && device.watt > 1000 && (needDown || needUp)),
      conclusion: conclusion,
      mode: voltageMark === "ng" ? "ng" : (plugMark === "caution" || hzMark === "caution" ? "caution" : "ok")
    };
  }
  function validateDevice(device) {
    if (!(device.dmin >= 50 && device.dmin <= 300) || !(device.dmax >= 50 && device.dmax <= 300)) {
      return "入力電圧は50〜300Vの範囲で入れてください";
    }
    if (device.dmin > device.dmax) return "最小は最大以下にしてください";
    if (device.watt !== null && device.watt !== undefined && device.watt !== "" &&
        !(device.watt >= 0 && device.watt <= 5000)) {
      return "消費電力は0〜5000Wの範囲で入れてください";
    }
    return "";
  }
  function findCountry(countries, query) {
    var q = String(query || "").trim().toLowerCase();
    if (!q) return null;
    for (var i = 0; i < countries.length; i++) {
      var c = countries[i];
      if (c.name === query.trim() || c.en.toLowerCase() === q || c.kana === q || c.id.toLowerCase() === q) return c;
    }
    return null;
  }
  return { judgeVoltage: judgeVoltage, transformerVA: transformerVA, judge: judge,
           validateDevice: validateDevice, findCountry: findCountry };
});
