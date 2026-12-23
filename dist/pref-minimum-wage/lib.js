/* 都道府県別 最低賃金: 画面から切り離した純粋な関数（node --test で検査する）。 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.KDLMW = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  var MINUS = '−';
  var EPS = 1e-9;

  function fmtInt(n) { return Math.round(n).toLocaleString('ja-JP'); }
  function fmtNum(n) { return Number(n).toLocaleString('ja-JP', { maximumFractionDigits: 10 }); }

  /* 月収・年収の目安（年52週働く・欠勤なし・手当なし）。floor は小数点以下切り捨て */
  function monthlyIncome(wage, hoursPerWeek) { return Math.floor(wage * hoursPerWeek * 52 / 12 + EPS); }
  function annualIncome(wage, hoursPerWeek) { return Math.floor(wage * hoursPerWeek * 52 + EPS); }

  /* 月給→時給。月平均所定労働時間（年間日数×1日時間÷12）で割る */
  function hourlyFromMonthly(monthly, daysPerYear, hoursPerDay) {
    return monthly * 12 / (daysPerYear * hoursPerDay);
  }

  function round2(x) { return Math.round(x * 100 + EPS) / 100; }

  /* 前年差・前年比（%・小数1位に四捨五入）。前年が無いときは null */
  function yoyDiff(cur, prev) { return (prev == null || cur == null) ? null : cur - prev; }
  function yoyPct(cur, prev) {
    if (prev == null || cur == null) return null;
    return Math.round((cur - prev) * 1000 / prev) / 10;
  }

  /* 判定は額の比較だけ。kind: below | equal | above */
  function judge(wage, min) {
    var d = wage - min;
    if (Math.abs(d) < EPS) return { kind: 'equal', diff: 0 };
    return { kind: d < 0 ? 'below' : 'above', diff: d };
  }
  /* 差の文字列。decimals=0 のときは整数（小数が混じるときは2位）、2 のときは常に小数2位 */
  function fmtDiff(d, decimals) {
    var abs = Math.abs(d);
    var s;
    if (decimals === 2) {
      var r = round2(abs);
      if (abs < EPS) return '0.00';
      if (r === 0) return (d < 0 ? MINUS : '+') + '0.01未満';
      s = r.toFixed(2);
    } else {
      s = Number.isInteger(abs) ? String(abs) : round2(abs).toFixed(2);
    }
    var parts = s.split('.');
    parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    s = parts.join('.');
    return (d < 0 ? MINUS : '+') + s;
  }
  /* geEqual=true（月給からの換算）: 同額も「以上」と表示する。時給の確認欄は「同額です」 */
  function judgeText(j, decimals, geEqual) {
    if (j.kind === 'equal' && !geEqual) return '同額です';
    var head = j.kind === 'below' ? '最低賃金の額を下回る額です' : '最低賃金の額以上です';
    var f = fmtDiff(j.diff, decimals);
    if (/未満$/.test(f)) return head + '（差 ' + f.replace(/未満$/, '円未満') + '）';
    return head + '（差 ' + f + '円）';
  }

  /* 状態: today / eff は YYYY-MM-DD（辞書順で比べられる） */
  function stateOf(today, eff) {
    if (!eff) return '発効日未定';
    return today >= eff ? '発効済' : '発効予定';
  }
  function jpToday(now) {
    return (now || new Date()).toLocaleDateString('sv-SE', { timeZone: 'Asia/Tokyo' });
  }
  function fmtDate(iso) {
    if (!iso) return '未定';
    var p = iso.split('-');
    return p[0] + '年' + Number(p[1]) + '月' + Number(p[2]) + '日';
  }
  function wareki(year) { return year >= 2019 ? (year === 2019 ? '令和元' : '令和' + (year - 2018)) : '平成' + (year - 1988); }
  function yearLabel(year) { return year + '（' + wareki(year) + '）'; }

  /* 絞り込み用の正規化: NFKC → カタカナをひらがなへ → 小文字 → 空白除去 */
  function normalize(s) {
    s = String(s == null ? '' : s).normalize('NFKC');
    s = s.replace(/[ァ-ヶ]/g, function (c) { return String.fromCharCode(c.charCodeAt(0) - 0x60); });
    return s.toLowerCase().replace(/[\s　]+/g, '');
  }
  function matchPref(query, pref) {
    var q = normalize(query);
    if (!q) return true;
    return normalize(pref.name).indexOf(q) !== -1 || normalize(pref.kana).indexOf(q) !== -1;
  }

  /* 地図の色段階（0〜4）。max==min のときは中間 */
  function mapBin(w, min, max) {
    if (max === min) return 2;
    var step = (max - min) / 5;
    return Math.min(4, Math.floor((w - min) / step));
  }

  /* 入力の検査。opt: {label, min, max, firstMessage} */
  function validateNumber(raw, opt) {
    var label = opt.label;
    var empty = raw == null || String(raw).trim() === '' || !isFinite(Number(raw));
    if (empty) return { ok: false, msg: label + 'を入力してください' };
    var v = Number(raw);
    if (v < 0) return { ok: false, msg: (opt.bare ? '' : label + '：') + '0以上の数を入れてください' };
    if (v < opt.min || v > opt.max) {
      return { ok: false, msg: (opt.bare ? '' : label + '：') + fmtNum(opt.min) + '〜' + fmtNum(opt.max) + 'の範囲で入れてください' };
    }
    return { ok: true, value: v };
  }

  /* 最新年度の最高額・最低額の県 */
  function extremes(prefs, year) {
    var key = String(year), max = -Infinity, min = Infinity;
    prefs.forEach(function (p) { var w = p.hist[key].w; if (w > max) max = w; if (w < min) min = w; });
    return {
      max: max, min: min,
      maxPrefs: prefs.filter(function (p) { return p.hist[key].w === max; }),
      minPrefs: prefs.filter(function (p) { return p.hist[key].w === min; })
    };
  }

  /* グラフの初期選択: 東京都・大阪府・北海道・最低額の県・最高額の県。重複を除いて先頭から5つ。
     同額が複数なら県コードの小さい順に1つ */
  function defaultSelection(prefs, year) {
    var e = extremes(prefs, year);
    var byCode = function (a, b) { return a.code < b.code ? -1 : 1; };
    var order = ['13', '27', '01', e.minPrefs.slice().sort(byCode)[0].code, e.maxPrefs.slice().sort(byCode)[0].code];
    var out = [];
    order.forEach(function (c) { if (out.indexOf(c) === -1) out.push(c); });
    return out.slice(0, 5);
  }

  /* 判定に使う額: 今日の時点で有効な最新の額と、まだ発効していない額（あれば） */
  function currentAndUpcoming(pref, today) {
    var years = Object.keys(pref.hist).map(Number).sort(function (a, b) { return b - a; });
    var current = null, upcoming = null;
    for (var i = 0; i < years.length; i++) {
      var h = pref.hist[String(years[i])];
      var effective = h.d && h.d <= today;
      if (effective) { current = { year: years[i], w: h.w, d: h.d }; break; }
      if (!upcoming) upcoming = { year: years[i], w: h.w, d: h.d || null };
    }
    return { current: current, upcoming: upcoming };
  }

  return {
    monthlyIncome: monthlyIncome, annualIncome: annualIncome, hourlyFromMonthly: hourlyFromMonthly,
    round2: round2, yoyDiff: yoyDiff, yoyPct: yoyPct, judge: judge, judgeText: judgeText, fmtDiff: fmtDiff,
    stateOf: stateOf, jpToday: jpToday, fmtDate: fmtDate, wareki: wareki, yearLabel: yearLabel,
    normalize: normalize, matchPref: matchPref, mapBin: mapBin, validateNumber: validateNumber,
    extremes: extremes, defaultSelection: defaultSelection, currentAndUpcoming: currentAndUpcoming,
    fmtInt: fmtInt, fmtNum: fmtNum
  };
});
