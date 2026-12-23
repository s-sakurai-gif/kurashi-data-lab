/* 11番 文書の新旧比較: 純粋な関数群（自前実装）。
   正規化・数値/日付/金額の抽出・段落と語の差分・変更一覧・CSV・docxのXML解析。
   ブラウザでは window.DocCompareCore、Node では module.exports。Workerからも読む。 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.DocCompareCore = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  /* ---------- 漢数字 ---------- */
  var KANJI_DIGIT = { "〇": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
                      "壱": 1, "弐": 2, "参": 3 };
  function kanjiToNumber(s) {
    if (!/[十拾百千万億兆]/.test(s)) { // 位取り記数: 二〇二四 → 2024
      var out = "";
      for (var i = 0; i < s.length; i++) {
        if (!(s[i] in KANJI_DIGIT)) return NaN;
        out += KANJI_DIGIT[s[i]];
      }
      return Number(out);
    }
    var total = 0, section = 0, cur = 0;
    var small = { "十": 10, "拾": 10, "百": 100, "千": 1000 };
    var big = { "万": 1e4, "億": 1e8, "兆": 1e12 };
    for (var j = 0; j < s.length; j++) {
      var ch = s[j];
      if (ch in KANJI_DIGIT) cur = KANJI_DIGIT[ch];
      else if (ch in small) { section += (cur || 1) * small[ch]; cur = 0; }
      else if (ch in big) { section += cur; total += (section || 1) * big[ch]; section = 0; cur = 0; }
      else return NaN;
    }
    return total + section + cur;
  }

  /* ---------- 正規化 ---------- */
  function normalize(text, opts, isPdf) {
    opts = opts || {};
    var s = String(text).replace(/^﻿/, "");
    if (opts.width !== false) s = s.normalize("NFKC").toLowerCase();
    if (isPdf && opts.pageNo !== false) {
      s = s.split("\n").filter(function (line) {
        return !(/^\s*[-‐−ー]?\s*\d{1,4}\s*[-‐−ー]?\s*$/.test(line) ||
                 /^\s*\d{1,4}\s*\/\s*\d{1,4}\s*$/.test(line) ||
                 /^\s*(page|ページ)\s*\d{1,4}.*$/i.test(line));
      }).join("\n");
    }
    if (opts.space !== false) {
      if (isPdf) {
        s = s.replace(/([぀-ヿ㐀-鿿])\n([぀-ヿ㐀-鿿])/g, function (m, a, b) {
          return /[。．：]/.test(a) ? m : a + b;
        });
      }
      s = s.split("\n").map(function (line) {
        return line.replace(/[\s　]+/g, " ").trim();
      }).join("\n");
      s = s.replace(/\n{3,}/g, "\n\n");
    }
    return s;
  }

  /* ---------- 数値・日付・金額の抽出 ---------- */
  function validDate(y, m, d) {
    if (m < 1 || m > 12 || d < 1 || d > 31) return false;
    var t = new Date(Date.UTC(y, m - 1, d));
    return t.getUTCFullYear() === y && t.getUTCMonth() === m - 1 && t.getUTCDate() === d;
  }
  function pad2(n) { return (n < 10 ? "0" : "") + n; }
  var UNITS = ["か月", "ヵ月", "ヶ月", "カ月", "ケ月", "週間", "営業日", "日間", "時間", "年間",
    "ポイント", "個", "本", "台", "件", "名", "人", "枚", "回", "部", "冊", "式", "日", "年",
    "分", "秒", "kg", "mg", "km", "cm", "mm", "m2", "ml", "mL", "g", "m", "L", "l", "㎡",
    "口", "席", "室", "戸", "階"].sort(function (a, b) { return b.length - a.length; });
  function normUnit(u) {
    if (["ヵ月", "ヶ月", "カ月", "ケ月"].indexOf(u) >= 0) return "か月";
    if (u === "m2") return "㎡";
    if (u === "l") return "L";
    return u;
  }
  var KANJI_RE = "[〇一二三四五六七八九十百千万億兆壱弐参拾]+";

  function extractEntities(rawText) {
    var text = String(rawText).normalize("NFKC");
    var found = [];
    function add(type, raw, value, unit, start, priority) {
      found.push({ type: type, raw: raw, value: value, unit: unit || "",
                   start: start, end: start + raw.length, priority: priority });
    }
    var m;
    // (a) 日付: 西暦
    var reDate = /(\d{4})\s*[年\/.\-]\s*(\d{1,2})\s*[月\/.\-]\s*(\d{1,2})\s*日?/g;
    while ((m = reDate.exec(text))) {
      if (validDate(+m[1], +m[2], +m[3])) {
        add("date", m[0], m[1] + "-" + pad2(+m[2]) + "-" + pad2(+m[3]), "", m.index, 0);
      }
    }
    // 和暦（漢字・略号）
    var eraBase = { "令和": 2018, "平成": 1988, "昭和": 1925, "R": 2018, "H": 1988, "S": 1925 };
    var reEra = /(令和|平成|昭和)\s*(元|\d{1,2})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日?/g;
    while ((m = reEra.exec(text))) {
      var y = eraBase[m[1]] + (m[2] === "元" ? 1 : +m[2]);
      if (validDate(y, +m[3], +m[4])) add("date", m[0], y + "-" + pad2(+m[3]) + "-" + pad2(+m[4]), "", m.index, 0);
    }
    var reEraShort = /(?<![A-Za-z0-9])([RHS])\s*(\d{1,2})\s*[.\-\/]\s*(\d{1,2})\s*[.\-\/]\s*(\d{1,2})/g;
    while ((m = reEraShort.exec(text))) {
      var y2 = eraBase[m[1]] + (+m[2]);
      if (validDate(y2, +m[3], +m[4])) add("date", m[0], y2 + "-" + pad2(+m[3]) + "-" + pad2(+m[4]), "", m.index, 0);
    }
    // 漢数字の日付
    var reKanjiDate = new RegExp("(" + KANJI_RE + ")年(" + KANJI_RE + ")月(" + KANJI_RE + ")日", "g");
    while ((m = reKanjiDate.exec(text))) {
      var ky = kanjiToNumber(m[1]), km = kanjiToNumber(m[2]), kd = kanjiToNumber(m[3]);
      if (ky >= 1000 && validDate(ky, km, kd)) {
        add("date", m[0], ky + "-" + pad2(km) + "-" + pad2(kd), "", m.index, 0);
      }
    }
    // 年なし月日
    var reMD = /(?<!\d)(\d{1,2})\s*月\s*(\d{1,2})\s*日/g;
    while ((m = reMD.exec(text))) {
      if (validDate(2000, +m[1], +m[2])) add("date", m[0], "--" + pad2(+m[1]) + "-" + pad2(+m[2]), "", m.index, 0);
    }
    // (b) 金額
    var mult = { "兆": 1e12, "億": 1e8, "千万": 1e7, "百万": 1e6, "万": 1e4, "千": 1e3, "百": 1e2 };
    var reMoney = /([△▲\-−])?\s*(?:¥\s*([0-9][0-9,]*(?:\.[0-9]+)?)|([0-9][0-9,]*(?:\.[0-9]+)?)\s*(兆|億|千万|百万|万|千|百)?\s*円)/g;
    while ((m = reMoney.exec(text))) {
      var sign = m[1] ? -1 : 1;
      var num = Number((m[2] || m[3]).replace(/,/g, ""));
      var value = sign * num * (m[4] ? mult[m[4]] : 1);
      value = Math.round(value * 10000) / 10000;
      add("money", m[0], value, "円", m.index, 1);
    }
    var reKanjiMoney = new RegExp("([△▲\\-−])?\\s*(" + KANJI_RE + ")円", "g");
    while ((m = reKanjiMoney.exec(text))) {
      var kv = kanjiToNumber(m[2]);
      if (!isNaN(kv)) add("money", m[0], (m[1] ? -1 : 1) * kv, "円", m.index, 1);
    }
    // (c) 割合
    var reRatio = /(\d+(?:\.\d+)?)\s*(%|パーセント)/g;
    while ((m = reRatio.exec(text))) add("ratio", m[0], Number(m[1]), "%", m.index, 2);
    var reWari = /(\d+(?:\.\d+)?)\s*割(?!合|引)/g;
    while ((m = reWari.exec(text))) add("ratio", m[0], Number(m[1]) * 10, "%", m.index, 2);
    // (d) 期間・数量
    var unitAlt = UNITS.map(function (u) { return u.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }).join("|");
    var reQty = new RegExp("([0-9][0-9,]*(?:\\.[0-9]+)?|" + KANJI_RE + ")\\s*(" + unitAlt + ")(?![A-Za-z])", "g");
    while ((m = reQty.exec(text))) {
      var before = text.slice(Math.max(0, m.index - 1), m.index);
      if (before === "第") continue; // 条番号など
      var lineStart = text.lastIndexOf("\n", m.index - 1) + 1;
      if (/^\s*$/.test(text.slice(lineStart, m.index)) &&
          /^[.)）]/.test(text.slice(m.index + m[0].length))) continue;
      var v = /^[0-9]/.test(m[1]) ? Number(m[1].replace(/,/g, "")) : kanjiToNumber(m[1]);
      if (isNaN(v)) continue;
      add("qty", m[0], v, normUnit(m[2]), m.index, 3);
    }
    // 優先順に重なりを除く
    found.sort(function (a, b) { return a.priority - b.priority || a.start - b.start; });
    var accepted = [];
    found.forEach(function (e) {
      var overlap = accepted.some(function (a) { return e.start < a.end && a.start < e.end; });
      if (!overlap) accepted.push(e);
    });
    accepted.sort(function (a, b) { return a.start - b.start; });
    accepted.forEach(function (e) { delete e.priority; });
    return accepted;
  }

  /* ---------- 差分（LCS） ---------- */
  function diffArrays(a, b) {
    // 共通の前後を切り取り、真ん中だけDP。大きすぎる場合は位置順の対応に落とす。
    var start = 0;
    while (start < a.length && start < b.length && a[start] === b[start]) start++;
    var endA = a.length, endB = b.length;
    while (endA > start && endB > start && a[endA - 1] === b[endB - 1]) { endA--; endB--; }
    var ops = [];
    var i, j;
    for (i = 0; i < start; i++) ops.push({ kind: "same", a: i, b: i });
    var ma = a.slice(start, endA), mb = b.slice(start, endB);
    if (ma.length * mb.length > 4000000) {
      var n = Math.max(ma.length, mb.length);
      for (i = 0; i < n; i++) {
        if (i < ma.length && i < mb.length) {
          ops.push(ma[i] === mb[i] ? { kind: "same", a: start + i, b: start + i }
                                   : { kind: "del", a: start + i }, { kind: "add", b: start + i });
          if (ma[i] === mb[i]) ops.pop();
        } else if (i < ma.length) ops.push({ kind: "del", a: start + i });
        else ops.push({ kind: "add", b: start + i });
      }
    } else if (ma.length || mb.length) {
      var dp = [];
      for (i = 0; i <= ma.length; i++) { dp.push(new Array(mb.length + 1).fill(0)); }
      for (i = ma.length - 1; i >= 0; i--) {
        for (j = mb.length - 1; j >= 0; j--) {
          dp[i][j] = ma[i] === mb[j] ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1]);
        }
      }
      i = 0; j = 0;
      while (i < ma.length && j < mb.length) {
        if (ma[i] === mb[j]) { ops.push({ kind: "same", a: start + i, b: start + j }); i++; j++; }
        else if (dp[i + 1][j] >= dp[i][j + 1]) { ops.push({ kind: "del", a: start + i }); i++; }
        else { ops.push({ kind: "add", b: start + j }); j++; }
      }
      while (i < ma.length) { ops.push({ kind: "del", a: start + i }); i++; }
      while (j < mb.length) { ops.push({ kind: "add", b: start + j }); j++; }
    }
    for (i = endA, j = endB; i < a.length; i++, j++) ops.push({ kind: "same", a: i, b: j });
    return ops;
  }
  function bigrams(s) {
    var map = {}, total = 0;
    for (var i = 0; i + 1 < s.length; i++) {
      var g = s.slice(i, i + 2);
      map[g] = (map[g] || 0) + 1; total++;
    }
    return { map: map, total: total };
  }
  function dice(a, b) {
    if (a === b) return 1;
    if (a.length < 2 || b.length < 2) return 0;
    var A = bigrams(a), B = bigrams(b), hit = 0;
    Object.keys(A.map).forEach(function (g) { hit += Math.min(A.map[g], B.map[g] || 0); });
    return 2 * hit / (A.total + B.total);
  }
  function tokenize(text) {
    var entities = extractEntities(text);
    var tokens = [], pos = 0;
    function pushPlain(s) {
      if (!s) return;
      if (typeof Intl !== "undefined" && Intl.Segmenter) {
        try {
          var seg = new Intl.Segmenter("ja", { granularity: "word" });
          for (var part of seg.segment(s)) tokens.push(part.segment);
          return;
        } catch (e) { /* 代替分割へ */ }
      }
      var re = /[A-Za-z0-9]+|[一-鿿]+|[ぁ-ん]+|[ァ-ヶー]+|\s+|./g, m;
      while ((m = re.exec(s))) {
        var t = m[0];
        while (t.length > 10) { tokens.push(t.slice(0, 10)); t = t.slice(10); }
        tokens.push(t);
      }
    }
    entities.forEach(function (e) {
      pushPlain(text.slice(pos, e.start));
      tokens.push(text.slice(e.start, e.end));
      pos = e.end;
    });
    pushPlain(text.slice(pos));
    return tokens;
  }

  /* ---------- 比較 ---------- */
  var TYPE_LABEL = { money: "金額", date: "日付", qty: "期間・数量", ratio: "割合" };
  function dateValueMs(v) {
    var m = /^(?:--(\d{2})-(\d{2})|(\d{4})-(\d{2})-(\d{2}))$/.exec(v);
    if (!m) return null;
    if (m[1]) return Date.UTC(2000, +m[1] - 1, +m[2]);
    return Date.UTC(+m[3], +m[4] - 1, +m[5]);
  }
  function fmtNum(n) {
    return Number.isInteger(n) ? n.toLocaleString("ja-JP") : String(Math.round(n * 1000) / 1000);
  }
  function compare(oldRaw, newRaw, opts) {
    opts = opts || {};
    var oldText = normalize(oldRaw, opts, opts.oldPdf);
    var newText = normalize(newRaw, opts, opts.newPdf);
    var oldParas = oldText.split("\n").filter(function (p) { return p.trim() !== ""; });
    var newParas = newText.split("\n").filter(function (p) { return p.trim() !== ""; });
    var ops = diffArrays(oldParas, newParas);

    // 連続する削除→追加を対応づける
    var paragraphs = [], counts = { add: 0, del: 0, change: 0 };
    var i = 0;
    while (i < ops.length) {
      if (ops[i].kind === "same") {
        paragraphs.push({ kind: "same", old: oldParas[ops[i].a], new: newParas[ops[i].b] });
        i++;
      } else {
        var dels = [], adds = [];
        while (i < ops.length && ops[i].kind === "del") { dels.push(oldParas[ops[i].a]); i++; }
        while (i < ops.length && ops[i].kind === "add") { adds.push(newParas[ops[i].b]); i++; }
        var di = 0, ai = 0;
        while (di < dels.length || ai < adds.length) {
          if (di < dels.length && ai < adds.length &&
              (dels.length > 200 || adds.length > 200 ||
               dels[di].includes(adds[ai]) || adds[ai].includes(dels[di]) ||
               dice(dels[di], adds[ai]) >= 0.5)) {
            paragraphs.push({ kind: "change", old: dels[di], new: adds[ai] });
            di++; ai++;
          } else if (di < dels.length && (ai >= adds.length ||
                     (ai < adds.length && dice(dels[di], adds[ai]) < 0.5 && di + 1 < dels.length &&
                      dice(dels[di + 1], adds[ai]) >= 0.5))) {
            paragraphs.push({ kind: "del", old: dels[di], new: "" }); di++;
          } else if (ai < adds.length) {
            // 対応づけできない追加。ただし削除が残っていて類似度が低い場合は削除を先に
            if (di < dels.length && ai + 1 < adds.length &&
                dice(dels[di], adds[ai + 1]) >= 0.5) {
              paragraphs.push({ kind: "add", old: "", new: adds[ai] }); ai++;
            } else if (di < dels.length) {
              paragraphs.push({ kind: "del", old: dels[di], new: "" }); di++;
            } else {
              paragraphs.push({ kind: "add", old: "", new: adds[ai] }); ai++;
            }
          }
        }
      }
    }
    // 語段階の差分と件数
    paragraphs.forEach(function (p) {
      if (p.kind === "same") return;
      if (p.kind === "add") { counts.add++; return; }
      if (p.kind === "del") { counts.del++; return; }
      var ot = tokenize(p.old), nt = tokenize(p.new);
      p.oldTokens = ot; p.newTokens = nt;
      var tops = diffArrays(ot, nt);
      p.tokenOps = tops;
      var k = 0;
      while (k < tops.length) {
        if (tops[k].kind === "same") { k++; continue; }
        var hasDel = false, hasAdd = false;
        while (k < tops.length && tops[k].kind !== "same") {
          if (tops[k].kind === "del") hasDel = true; else hasAdd = true;
          k++;
        }
        if (hasDel && hasAdd) counts.change++;
        else if (hasDel) counts.del++;
        else counts.add++;
      }
    });

    // 数値エンティティの対応づけ
    var oldEnts = [], newEnts = [];
    paragraphs.forEach(function (p) {
      if (p.kind === "change" || p.kind === "del") {
        extractEntities(p.old).forEach(function (e) { e.context = contextOf(p.old, e); oldEnts.push(e); });
      }
      if (p.kind === "change" || p.kind === "add") {
        extractEntities(p.new).forEach(function (e) { e.context = contextOf(p.new, e); newEnts.push(e); });
      }
    });
    function contextOf(text, e) {
      return text.slice(Math.max(0, e.start - 20), Math.min(text.length, e.end + 20))
        .replace(/\n/g, " ");
    }
    var usedNew = new Set(), entities = [];
    oldEnts.forEach(function (oe) {
      var matchIdx = -1;
      for (var k = 0; k < newEnts.length; k++) {
        if (!usedNew.has(k) && newEnts[k].type === oe.type && newEnts[k].unit === oe.unit) {
          matchIdx = k; break;
        }
      }
      if (matchIdx < 0) {
        entities.push(makeEntity(oe, null, "削除"));
      } else {
        usedNew.add(matchIdx);
        var ne = newEnts[matchIdx];
        if (oe.value === ne.value && oe.raw === ne.raw) return; // 同じ
        entities.push(makeEntity(oe, ne, oe.value === ne.value ? "表記のみ違う" : "変更"));
      }
    });
    newEnts.forEach(function (ne, k) {
      if (!usedNew.has(k)) entities.push(makeEntity(null, ne, "追加"));
    });
    function makeEntity(oe, ne, status) {
      var e = oe || ne;
      var diff = null, diffText = "—", rate = null;
      if (oe && ne && status === "変更") {
        if (e.type === "date") {
          diff = Math.round((dateValueMs(ne.value) - dateValueMs(oe.value)) / 86400000);
          diffText = (diff > 0 ? "+" : "") + diff + "日";
        } else if (Math.abs(oe.value) <= Number.MAX_SAFE_INTEGER &&
                   Math.abs(ne.value) <= Number.MAX_SAFE_INTEGER) {
          diff = Math.round((ne.value - oe.value) * 10000) / 10000;
          var unit = e.type === "ratio" ? "ポイント" : e.unit;
          diffText = (diff > 0 ? "+" : "") + fmtNum(diff) + unit;
          if (oe.value !== 0) rate = Math.round((ne.value - oe.value) / oe.value * 1000) / 10;
        }
      }
      return {
        type: e.type, label: TYPE_LABEL[e.type], status: status,
        oldRaw: oe ? oe.raw : "", newRaw: ne ? ne.raw : "",
        oldValue: oe ? oe.value : null, newValue: ne ? ne.value : null,
        unit: e.type === "date" ? "日" : e.type === "ratio" ? "ポイント" : e.unit,
        diff: diff, diffText: diffText, rate: rate,
        oldContext: oe ? oe.context : "", newContext: ne ? ne.context : ""
      };
    }
    var entityChangeCount = entities.filter(function (e) { return e.status !== "表記のみ違う"; }).length;
    return { counts: counts, entities: entities, entityChangeCount: entityChangeCount,
             paragraphs: paragraphs,
             identical: counts.add + counts.del + counts.change === 0 };
  }

  /* ---------- CSV ---------- */
  function toCsv(result) {
    function guard(s) {
      s = String(s == null ? "" : s);
      if (/^[=+\-@\t\r]/.test(s)) s = "'" + s;
      return '"' + s.replace(/"/g, '""') + '"';
    }
    var rows = [["種別", "状態", "旧", "新", "差", "単位", "率", "旧の前後", "新の前後"]];
    result.entities.forEach(function (e) {
      rows.push([e.label, e.status, e.oldRaw, e.newRaw,
        e.diff === null ? "" : e.diff, e.unit,
        e.rate === null ? "" : e.rate, e.oldContext, e.newContext]
        .map(function (v, idx) {
          return idx === 4 || idx === 6
            ? '"' + String(v).replace(/"/g, '""') + '"' : guard(v);
        }).join(","));
    });
    return "﻿" + rows.map(function (r) { return Array.isArray(r) ? r.map(guard).join(",") : r; })
      .join("\r\n") + "\r\n";
  }

  /* ---------- docx の document.xml からテキスト ---------- */
  function xmlText(fragment) {
    var out = "";
    var re = /<w:t(?:\s[^>]*)?>([\s\S]*?)<\/w:t>|<w:tab\/>|<w:br\/>/g, m;
    while ((m = re.exec(fragment))) {
      if (m[1] !== undefined) {
        out += m[1].replace(/&lt;/g, "<").replace(/&gt;/g, ">")
          .replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&amp;/g, "&");
      } else out += m[0].indexOf("tab") >= 0 ? "\t" : "\n";
    }
    return out;
  }
  function docxXmlToText(xml) {
    var blocks = [];
    var rest = String(xml);
    var tokenRe = /<w:tbl>[\s\S]*?<\/w:tbl>|<w:p(?:\s[^>]*)?>[\s\S]*?<\/w:p>/g, m;
    while ((m = tokenRe.exec(rest))) {
      var frag = m[0];
      if (frag.startsWith("<w:tbl>")) {
        var rows = frag.match(/<w:tr(?:\s[^>]*)?>[\s\S]*?<\/w:tr>/g) || [];
        rows.forEach(function (row) {
          var cells = row.match(/<w:tc>[\s\S]*?<\/w:tc>/g) || [];
          blocks.push(cells.map(function (c) { return xmlText(c).trim(); }).join(" | "));
        });
      } else {
        var t = xmlText(frag);
        if (t.trim()) blocks.push(t);
      }
    }
    return blocks.join("\n");
  }
  // ZIPの中央ディレクトリからエントリ一覧（展開は呼び出し側）
  function zipEntries(buf) {
    var b = buf instanceof Uint8Array ? buf : new Uint8Array(buf);
    function u16(o) { return b[o] | (b[o + 1] << 8); }
    function u32(o) { return (b[o] | (b[o + 1] << 8) | (b[o + 2] << 16) | (b[o + 3] << 24)) >>> 0; }
    var entries = [], i = 0;
    while (i + 30 <= b.length && u32(i) === 0x04034b50) {
      var method = u16(i + 8);
      var compSize = u32(i + 18);
      var nameLen = u16(i + 26), extraLen = u16(i + 28);
      var name = new TextDecoder().decode(b.slice(i + 30, i + 30 + nameLen));
      var dataStart = i + 30 + nameLen + extraLen;
      // サイズが0でデータディスクリプタ形式の場合は中央ディレクトリを探す
      if (compSize === 0 && (u16(i + 6) & 0x08)) {
        var cd = -1;
        for (var k = dataStart; k + 4 <= b.length; k++) {
          if (u32(k) === 0x02014b50) { cd = k; break; }
        }
        if (cd < 0) break;
        // 中央ディレクトリを走査して同名エントリのサイズを取る
        var p = cd;
        while (p + 46 <= b.length && u32(p) === 0x02014b50) {
          var nLen = u16(p + 28), eLen = u16(p + 30), cLen = u16(p + 32);
          var n = new TextDecoder().decode(b.slice(p + 46, p + 46 + nLen));
          if (n === name) { compSize = u32(p + 20); break; }
          p += 46 + nLen + eLen + cLen;
        }
      }
      entries.push({ name: name, method: method, start: dataStart, compSize: compSize });
      i = dataStart + compSize;
    }
    return entries;
  }

  return {
    kanjiToNumber: kanjiToNumber, normalize: normalize,
    extractEntities: extractEntities, diffArrays: diffArrays, dice: dice,
    tokenize: tokenize, compare: compare, toCsv: toCsv,
    docxXmlToText: docxXmlToText, zipEntries: zipEntries
  };
});
