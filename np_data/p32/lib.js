"use strict";
/* No.32 都道府県別住宅統計 純粋関数。外部ライブラリなし。 */
(function (root) {
  // 空き家率（小数1位）を整数演算で。vacant,total は同じ単位。
  function vacantRateTenths(vacant, total) {
    // round_half_up(vacant*1000/total)
    return Math.floor((vacant * 2000 + total) / (2 * total));
  }
  function diffTenths(nowRate, prevRate) {
    return Math.round(nowRate * 10) - Math.round(prevRate * 10);
  }
  function valueOf(item, key) {
    if (key === "vacant_diff") {
      if (item.vacant_rate == null || !item.prev || item.prev.vacant_rate == null) return null;
      return diffTenths(item.vacant_rate, item.prev.vacant_rate) / 10;
    }
    if (key === "floor_area") return item.prev ? item.prev.floor_area : null;
    if (key === "rent") return item.prev ? item.prev.rent : null;
    if (key === "code") return Number(item.code);
    var v = item[key];
    return v == null ? null : v;
  }
  // null は昇順・降順どちらでも最後。同値はコード順。
  function sortItems(items, key, dir) {
    var sign = dir === "asc" ? 1 : -1;
    return items.slice().sort(function (a, b) {
      var va = valueOf(a, key), vb = valueOf(b, key);
      if (va == null && vb == null) return Number(a.code) - Number(b.code);
      if (va == null) return 1;
      if (vb == null) return -1;
      if (va !== vb) return (va - vb) * sign;
      return Number(a.code) - Number(b.code);
    });
  }
  // 並べ替え済み配列に対する順位（同値は同順位、次は飛ばす。null は null）
  function ranks(sorted, key) {
    var out = [], prevVal = null, prevRank = 0;
    sorted.forEach(function (item, i) {
      var v = valueOf(item, key);
      if (v == null) { out.push(null); return; }
      if (prevVal !== null && v === prevVal) out.push(prevRank);
      else { prevRank = i + 1; prevVal = v; out.push(prevRank); }
    });
    return out;
  }
  function normalize(s) {
    return String(s || "").normalize("NFKC").replace(/\s+/g, "")
      .replace(/[ァ-ヶ]/g, function (c) { return String.fromCharCode(c.charCodeAt(0) - 0x60); });
  }
  function searchItems(items, q, region) {
    var nq = normalize(q).slice(0, 200);
    return items.filter(function (it) {
      if (region && region !== "すべて" && it.region !== region) return false;
      if (!nq) return true;
      return normalize(it.name).indexOf(nq) >= 0 || normalize(it.kana).indexOf(nq) === 0;
    });
  }
  function buildCsv(national, items) {
    function cell(s) {
      if (s == null) return "";
      s = String(s);
      return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
    }
    var head = ["都道府県", "総住宅数（千戸）", "空き家数（千戸）", "空き家率2023（％）",
      "空き家率2018（％）", "空き家率の差（ポイント）", "賃貸・売却用及び二次的住宅を除く空き家率2023（％）",
      "持ち家率2023（％）", "持ち家率2018（％）", "借家の家賃2018（円/月）", "1住宅当たり延べ面積2018（㎡）"];
    function line(it) {
      return [it.name, it.total_h_k, it.vacant_k, it.vacant_rate,
        it.prev ? it.prev.vacant_rate : null,
        it.prev ? diffTenths(it.vacant_rate, it.prev.vacant_rate) / 10 : null,
        it.excl_vacant_rate, it.owner_rate, it.prev ? it.prev.owner_rate : null,
        it.prev ? it.prev.rent : null, it.prev ? it.prev.floor_area : null].map(cell).join(",");
    }
    var lines = [head.map(cell).join(","), line(national)].concat(items.map(line));
    return "\ufeff" + lines.join("\r\n") + "\r\n";
  }
  var api = { vacantRateTenths: vacantRateTenths, diffTenths: diffTenths, valueOf: valueOf,
    sortItems: sortItems, ranks: ranks, normalize: normalize, searchItems: searchItems,
    buildCsv: buildCsv };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.PrefHousingLib = api;
})(typeof window !== "undefined" ? window : globalThis);
