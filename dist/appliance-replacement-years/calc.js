/* 家電の買い替え年数: 比較の計算部品（純粋関数）。外部ライブラリなし。
   平均使用年数は寿命ではなく、買い替えた世帯の使用年数の平均。 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.ApplianceCalc = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  function round1(x) { return Math.round(x * 10) / 10; }
  function fmt1(x) { return round1(x).toFixed(1); }
  // 購入年月 "YYYY-MM" と現在 {y, m} から使用年数（小数1桁）。未来は null。
  function yearsFromBought(bought, now) {
    var m = /^(\d{4})-(\d{2})$/.exec(String(bought || ''));
    if (!m) return null;
    var months = (now.y * 12 + now.m) - (+m[1] * 12 + +m[2]);
    if (months < 0) return null;
    return round1(months / 12);
  }
  function axisMax(values) {
    var vs = values.filter(function (v) { return v != null && v > 0; });
    if (!vs.length) return 5;
    return Math.ceil(Math.max.apply(null, vs) * 1.1 / 5) * 5;
  }
  function pos(value, max) { return value / max * 100; }
  /* item: {name, avgYears, designYears, designTarget, note}
     designYears が null の対象品目は、本体表示の年数を designInput で受け取る（任意）。 */
  function compare(item, years, designInput) {
    var lines = [], diffAvg = null, diffDesign = null;
    if (item.avgYears == null) {
      lines.push('この品目は調査表に平均使用年数がありません。');
    } else {
      diffAvg = round1(years - item.avgYears);
      if (diffAvg > 0) lines.push('買い替えた世帯の平均（' + fmt1(item.avgYears) + '年）より' +
        fmt1(Math.abs(diffAvg)) + '年長く使っています。');
      else if (diffAvg < 0) lines.push('買い替えた世帯の平均（' + fmt1(item.avgYears) + '年）より' +
        fmt1(Math.abs(diffAvg)) + '年短い使用年数です。');
      else lines.push('買い替えた世帯の平均（' + fmt1(item.avgYears) + '年）と同じ年数です。');
    }
    var design = item.designYears != null ? item.designYears
      : (designInput != null && designInput > 0 ? designInput : null);
    if (!item.designTarget) {
      lines.push('この品目は、設計上の標準使用期間を表示する制度（長期使用製品安全表示制度）の対象外です。');
    } else if (design == null) {
      lines.push('この品目は表示制度の対象ですが、設計上の標準使用期間の年数は機種ごとにメーカーが' +
        '設定するため、このページには載せていません。本体や取扱説明書の表示を確認し、上の欄に入れると比べられます。');
    } else {
      diffDesign = round1(years - design);
      if (diffDesign > 0) lines.push('設計上の標準使用期間（' + fmt1(design) + '年）を' +
        fmt1(Math.abs(diffDesign)) + '年超えています。標準使用期間は、標準的な使用条件で使った場合に' +
        '安全上支障なく使用できる標準的な期間としてメーカーが機種ごとに設定したもので、保証期間とは別です。' +
        '超えたからといって直ちに故障や事故になるわけではありません。点検や買い替えの検討材料にしてください。');
      else if (diffDesign === 0) lines.push('ちょうど設計上の標準使用期間（' + fmt1(design) + '年）に達しています。');
      else lines.push('設計上の標準使用期間（' + fmt1(design) + '年）まで残り' + fmt1(Math.abs(diffDesign)) + '年です。');
    }
    var max = axisMax([years, item.avgYears, item.designTarget ? design : null]);
    return { diffAvg: diffAvg, diffDesign: diffDesign, design: item.designTarget ? design : null,
             lines: lines, axisMax: max,
             positions: { you: pos(years, max),
                          avg: item.avgYears == null ? null : pos(item.avgYears, max),
                          design: item.designTarget && design != null ? pos(design, max) : null } };
  }
  function validYears(v) { return isFinite(v) && v >= 0 && v <= 50; }
  return { round1: round1, fmt1: fmt1, yearsFromBought: yearsFromBought,
           axisMax: axisMax, pos: pos, compare: compare, validYears: validYears };
});
