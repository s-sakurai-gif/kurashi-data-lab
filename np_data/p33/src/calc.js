"use strict";
/* No.33 スマホ実質総額: 純粋関数。仕様書 batch-07 第33章の式の実装。 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.KdlPhoneCost = factory();
})(typeof self !== "undefined" ? self : this, function () {
  // フィールド定義: [key, label, min, max, unit]
  var FIELDS = [
    ["P", "端末の本体価格", 0, 999999, "円"],
    ["d", "頭金", 0, 999999, "円"],
    ["fee", "分割の手数料の総額", 0, 99999, "円"],
    ["n", "分割回数（一括は1）", 1, 48, "回"],
    ["k", "返却する月（その回数の支払いの後）", 1, 47, "か月"],
    ["g", "返却時の手続き費用", 0, 99999, "円"],
    ["f", "返却できない場合の追加負担（残りの支払いに加えて）", 0, 99999, "円"],
    ["resale", "手放すときの買い取り見込み額", 0, 999999, "円"],
    ["m", "回線の月額料金", 0, 99999, "円/月"],
    ["q", "月額割引", 0, 99999, "円/月"],
    ["L", "割引の期間", 0, 72, "か月"],
    ["o", "オプションの月額", 0, 99999, "円/月"],
    ["O", "オプションの期間", 0, 72, "か月"],
    ["s", "事務手数料などの初期費用", 0, 99999, "円"],
    ["x", "乗り換えの際にかかった費用", 0, 99999, "円"],
    ["cb", "キャッシュバック（受け取れる）", 0, 999999, "円"],
    ["pt", "ポイント還元の合計", 0, 999999, "ポイント"],
    ["pv", "ポイント1つの価値", 0, 100, "％"]
  ];
  function roundHalfUp(x) { // 負は絶対値で丸めて符号を戻す
    return x < 0 ? -Math.floor(-x + 0.5) : Math.floor(x + 0.5);
  }
  function pointValue(pt, pv) { return Math.floor((2 * pt * pv + 100) / 200); }
  /* plan: 数値フィールド＋prog/rebuy(bool)。H: 比べる期間（か月）。
     検証済み入力を前提とする（validate が別にある）。 */
  function calcPlan(p, H) {
    var Bp = p.P - p.d + p.fee;
    var a = Math.floor(Bp / p.n), R = Bp - a * p.n;
    var warnings = [];
    var device, extra = 0, cycles = 0, leftover = 0, noDeviceAfter = false;
    if (!p.prog || H < p.k) {
      device = p.P + p.fee - p.resale;
      if (p.prog && H < p.k) warnings.push("比べる期間が返却する月より短いため、返却は起きないものとして計算しています。");
    } else {
      var paidK = a * p.k + R, remK = a * (p.n - p.k);
      var oneCycle = p.d + paidK + p.g;
      if (!p.rebuy) {
        cycles = 1; device = oneCycle; extra = remK + p.f;
        if (p.k < H) noDeviceAfter = true;
      } else {
        cycles = Math.floor(H / p.k);
        leftover = H - cycles * p.k;
        device = cycles * oneCycle + (leftover > 0 ? p.P + p.fee - p.resale : 0);
        extra = cycles * (remK + p.f);
      }
    }
    var line = 0, discountOver = false;
    for (var t = 1; t <= H; t++) {
      var v = p.m - (t <= p.L ? p.q : 0);
      if (v < 0) { discountOver = true; v = 0; }
      line += v;
    }
    if (discountOver) warnings.push("割引が月額を上回っています。差額は計上していません。");
    if (p.L > H) warnings.push("割引の期間が比べる期間より長いため、比べる期間までで計算しています。");
    var option = p.o * Math.min(p.O, H);
    var rebate = p.cb + pointValue(p.pt, p.pv);
    var totalOk = device + line + option + p.s + p.x - rebate;
    var totalNg = totalOk + extra;
    if (totalOk < 0) warnings.push("還元が支払いを上回っています。条件を満たせない場合は別の金額になります。");
    return {
      device: device, line: line, option: option, initial: p.s + p.x, rebate: rebate,
      totalOk: totalOk, monthlyOk: roundHalfUp(totalOk / H),
      extra: extra, totalNg: totalNg, monthlyNg: roundHalfUp(totalNg / H),
      cycles: cycles, leftover: leftover, noDeviceAfter: noDeviceAfter, warnings: warnings
    };
  }
  /* 入力検証。raw: 文字列のマップ（prog/rebuy は bool）。
     戻り値 {ok, empty, errors:{key:msg}, values} */
  function validate(raw) {
    var errors = {}, values = {}, filled = 0;
    FIELDS.forEach(function (f) {
      var key = f[0], label = f[1], min = f[2], max = f[3];
      var s = raw[key] == null ? "" : String(raw[key]).trim();
      // 返却プログラムを使わないとき、返却関係の欄は空でもよい（0扱い）
      var progOnly = (key === "k" || key === "g" || key === "f");
      if (s === "") {
        if (progOnly && !raw.prog) { values[key] = 0; return; }
        errors[key] = label + "を入力してください"; return;
      }
      filled++;
      var norm = s.normalize("NFKC").replace(/[,、\s]/g, "");
      if (!/^-?\d+$/.test(norm)) { errors[key] = label + "は0以上の整数で入力してください"; return; }
      var v = Number(norm);
      if (v < min || v > max) { errors[key] = label + "は" + min + "〜" + max + "の範囲で入力してください"; return; }
      values[key] = v;
    });
    var empty = filled === 0;
    if (!empty && !errors.d && !errors.P && values.d > values.P)
      errors.d = "頭金が本体価格を超えています";
    if (!empty && raw.prog && !errors.k && !errors.n) {
      if (values.n < 2) errors.k = "分割回数が1回（一括）のときは返却プログラムを選べません";
      else if (values.k < 1 || values.k > values.n - 1)
        errors.k = "返却する月は1以上、分割回数−1（" + (values.n - 1) + "）以下です";
    }
    values.prog = !!raw.prog; values.rebuy = !!raw.rebuy;
    return { ok: empty || Object.keys(errors).length === 0, empty: empty, errors: errors, values: values };
  }
  /* 複数プランの比較判定。results: calcPlan の配列。 */
  function compare(results) {
    var incomparable = results.some(function (r) { return r.noDeviceAfter; });
    var totals = results.map(function (r) { return r.totalOk; });
    var min = Math.min.apply(null, totals), max = Math.max.apply(null, totals);
    var badges = results.map(function () { return false; });
    var almostSame = false;
    if (!incomparable && results.length >= 2) {
      badges = totals.map(function (t) { return t === min; });
      if (min > 0 && (max - min) < min * 0.01) almostSame = true;
    }
    return { incomparable: incomparable, badges: badges, almostSame: almostSame, min: min, max: max };
  }
  return { FIELDS: FIELDS, calcPlan: calcPlan, validate: validate, compare: compare,
           roundHalfUp: roundHalfUp, pointValue: pointValue };
});
