"use strict";
/* No.13 品目別 消費額ランキング: 検索・順位・市から見るの純粋関数。
   データは data.json（統計局 家計調査 rank01〜14.xlsx を加工）。 */
(function (root, factory) {
  var api = factory();
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.HouseholdCore = api;
})(typeof self !== "undefined" ? self : this, function () {
  var ALIASES = { "餃子": "ぎょうざ", "ギョウザ": "ぎょうざ", "玉子": "卵" };

  function normalize(s) {
    var t = String(s == null ? "" : s).normalize("NFKC");
    t = t.replace(/[ァ-ヶ]/g, function (c) {
      return String.fromCharCode(c.charCodeAt(0) - 0x60);
    });
    return t.toLowerCase().replace(/ー/g, "う").replace(/[\s　・･]/g, "");
  }

  /* 品目名の一覧（金額の列がある品目を先に）。戻り値は品目名の配列。 */
  function itemNames(items) {
    var seen = {}, names = [];
    items.forEach(function (it) {
      if (!seen[it.name]) { seen[it.name] = true; names.push(it.name); }
    });
    return names;
  }

  function searchNames(items, query, limit) {
    var q = normalize(query);
    if (!q) return [];
    var alias = ALIASES[String(query).trim()];
    if (alias) q = normalize(alias);
    var scored = [];
    itemNames(items).forEach(function (name) {
      var n = normalize(name), rank = -1;
      if (n === q) rank = 0;
      else if (n.indexOf(q) === 0) rank = 1;
      else if (n.indexOf(q) >= 0) rank = 2;
      if (rank >= 0) scored.push({ name: name, rank: rank, len: n.length });
    });
    scored.sort(function (a, b) {
      return a.rank - b.rank || a.len - b.len || (a.name < b.name ? -1 : 1);
    });
    return scored.slice(0, limit || 10).map(function (x) { return x.name; });
  }

  function bigrams(s) {
    var out = {};
    for (var i = 0; i + 1 < s.length; i++) out[s.slice(i, i + 2)] = true;
    return out;
  }
  function dice(a, b) {
    var A = bigrams(a), B = bigrams(b);
    var ka = Object.keys(A), kb = Object.keys(B);
    if (!ka.length || !kb.length) return 0;
    var hit = ka.filter(function (k) { return B[k]; }).length;
    return 2 * hit / (ka.length + kb.length);
  }
  function suggestNames(items, query, limit) {
    var q = normalize(query);
    if (q.length < 2) return [];
    return itemNames(items)
      .map(function (name) { return { name: name, d: dice(q, normalize(name)) }; })
      .filter(function (x) { return x.d > 0; })
      .sort(function (a, b) { return b.d - a.d; })
      .slice(0, limit || 3).map(function (x) { return x.name; });
  }

  /* 競争順位: 順位 = 1 + 自分より値が大きい件数（同値は同じ順位）。 */
  function competitionRanks(values) {
    return values.map(function (v) {
      return 1 + values.filter(function (x) { return x > v; }).length;
    });
  }
  function ratioPct(value, national) {
    if (!national) return null;
    return Math.round(value / national * 1000) / 10;
  }
  function findItem(items, name, metric) {
    for (var i = 0; i < items.length; i++) {
      if (items[i].name === name && items[i].metric === metric) return items[i];
    }
    return null;
  }
  /* 市から見る: 金額で1位の品目と、2〜3位の品目（全国比の高い順）。 */
  function cityView(data, cityIdx) {
    var first = [], top3 = [];
    data.items.forEach(function (it) {
      if (it.metric !== "amount") return;
      var values = it.ranks.map(function (r) { return r[1]; });
      var mine = null;
      it.ranks.forEach(function (r) { if (r[0] === cityIdx) mine = r[1]; });
      if (mine === null) return;
      var rank = 1 + values.filter(function (v) { return v > mine; }).length;
      if (rank > 3) return;
      var entry = { name: it.name, value: mine, national: it.national,
                    ratio: ratioPct(mine, it.national), rank: rank };
      (rank === 1 ? first : top3).push(entry);
    });
    var byRatio = function (a, b) { return (b.ratio || 0) - (a.ratio || 0); };
    first.sort(byRatio); top3.sort(byRatio);
    return { first: first, top3: top3 };
  }

  return { ALIASES: ALIASES, normalize: normalize, itemNames: itemNames,
           searchNames: searchNames, suggestNames: suggestNames, dice: dice,
           competitionRanks: competitionRanks, ratioPct: ratioPct,
           findItem: findItem, cityView: cityView };
});
