"use strict";
// node --test np_tests/p25/   （仕様書 batch-05 第25章 テストケース1〜11 ほか）
const test = require("node:test");
const assert = require("node:assert");
const path = require("path");
const D = path.join(__dirname, "..", "..", "np_data", "p25");
const R = require(path.join(D, "holiday-rules.js"));
const chk = require(path.join(D, "check-holidays.js"));
const { build } = require(path.join(D, "build-renkyu.js"));

const fmt = (r) => R.mdw(r.start) + "〜" + R.mdw(r.end) + " " + r.days;

test("1 春分・秋分の式", () => {
  assert.deepStrictEqual([2027, 2028, 2031, 2032, 2033].map(R.springEquinox), [21, 20, 21, 20, 20]);
  assert.deepStrictEqual([2027, 2028, 2031, 2032, 2033].map(R.autumnEquinox), [23, 22, 23, 22, 23]);
});

test("1b 春分・秋分の式は国立天文台の2020〜2050年の計算表と一致", () => {
  const t = require(path.join(D, "naoj_equinox.json"));
  let n = 0;
  Object.keys(t).forEach((y) => {
    if (+y < 2020) return;
    n++;
    assert.strictEqual(R.springEquinox(+y), t[y].spring, y + " 春分");
    assert.strictEqual(R.autumnEquinox(+y), t[y].autumn, y + " 秋分");
  });
  assert.strictEqual(n, 31);
});

test("2 runs(2027,3)", () => {
  assert.deepStrictEqual(R.runs(2027, 3).map(fmt), [
    "1/1(金)〜1/3(日) 3", "1/9(土)〜1/11(月) 3", "3/20(土)〜3/22(月) 3", "5/1(土)〜5/5(水) 5",
    "7/17(土)〜7/19(月) 3", "9/18(土)〜9/20(月) 3", "10/9(土)〜10/11(月) 3"]);
  const r = R.runs(2027, 3).find((x) => x.start === "2027-03-20");
  assert.deepStrictEqual(r.names, ["春分の日", "休日（振替）"]);
  assert.deepStrictEqual(R.runs(2027, 3).find((x) => x.start === "2027-05-01").names, ["憲法記念日", "みどりの日", "こどもの日"]);
});

test("3 runs(2028,3)", () => {
  const r = R.runs(2028, 3);
  assert.strictEqual(r.length, 11);
  const max = r.reduce((a, b) => (b.days > a.days ? b : a));
  assert.strictEqual(fmt(max), "5/3(水)〜5/7(日) 5");
  assert.ok(r.map(fmt).includes("12/30(土)〜1/1(月) 3"));
  assert.strictEqual(r.filter((x) => x.days === 5).length, 1);
});

test("4 runs(2032,3)", () => {
  const r = R.runs(2032, 3).map(fmt);
  assert.strictEqual(r.length, 6);
  assert.ok(r.includes("9/18(土)〜9/22(水) 5"));
  assert.ok(r.includes("5/1(土)〜5/5(水) 5"));
  assert.strictEqual(R.holidayName("2032-09-21"), "休日（国民の休日）");
});

test("5 年ごとの三連休以上の件数 2027〜2036", () => {
  const n = [];
  for (let y = 2027; y <= 2036; y++) n.push(R.runs(y, 3).length);
  assert.deepStrictEqual(n, [7, 11, 10, 10, 10, 6, 10, 9, 10, 10]);
});

test("6 振替休日", () => {
  ["2029-02-12", "2030-05-06", "2034-01-02", "2027-03-22"].forEach((d) =>
    assert.strictEqual(R.holidayName(d), "休日（振替）", d));
});

test("7 leaveWindows(2027,1,4)", () => {
  const l = R.leaveWindows(2027, 1, 4);
  assert.strictEqual(l.length, 11);
  const longs = l.filter((x) => x.days > 4);
  assert.strictEqual(longs.length, 1);
  assert.strictEqual(fmt(longs[0]), "4/29(木)〜5/5(水) 7");
  assert.deepStrictEqual(longs[0].leave, ["2027-04-30"]);
  l.filter((x) => x.days <= 4).forEach((x) => assert.strictEqual(x.days, 4));
});

test("8 leaveWindows(2027,2,6)", () => {
  const l = R.leaveWindows(2027, 2, 6);
  assert.deepStrictEqual(l.map(fmt), ["5/1(土)〜5/9(日) 9", "9/18(土)〜9/23(木) 6"]);
  assert.deepStrictEqual(l.map((x) => x.leave), [["2027-05-06", "2027-05-07"], ["2027-09-21", "2027-09-22"]]);
});

test("9 leaveWindows(2028,2,6)", () => {
  const l = R.leaveWindows(2028, 2, 6);
  assert.deepStrictEqual(l.map(fmt), ["4/29(土)〜5/7(日) 9"]);
  assert.deepStrictEqual(l[0].leave, ["2028-05-01", "2028-05-02"]);
});

test("10 規則と内閣府CSV（2022〜2027年）が全年一致", () => {
  const res = chk.compare(chk.loadCsv(path.join(D, "syukujitsu.csv")), 2022, 2027);
  assert.deepStrictEqual(res.map((r) => r.csvCount), [16, 17, 21, 19, 18, 17]);
  res.forEach((r) => assert.ok(r.ok, r.year + " " + r.missing + " " + r.extra));
});

test("11 バッジ: 2028年は暫定、CONFIRMED_YEARSを空にすると全年暫定", () => {
  assert.deepStrictEqual(R.CONFIRMED_YEARS, [2026, 2027]);
  const f = build(2027, [2026, 2027]).fragment;
  assert.match(f, /<h2>2027年の連休 <span class="cr-badge cr-ok">確定<\/span>/);
  assert.match(f, /<h2>2028年の連休 <span class="cr-badge cr-prov">暫定<\/span>/);
  const e = build(2027, []).fragment;
  assert.strictEqual((e.match(/cr-prov">暫定/g) || []).length, 10);
  assert.strictEqual((e.match(/cr-ok/g) || []).length, 0);
  assert.match(e, /三連休以上（暫定：法律の規則による計算）/);
});

test("12 生成した表の行数が runs・leaveWindows の結果と一致（断片を再パース）", () => {
  const { fragment } = build(2027, [2026, 2027]);
  let total = 0;
  for (let y = 2027; y <= 2036; y++) {
    const sec = fragment.split('<section id="y' + y + '"')[1].split("</section>")[0];
    const blocks = sec.split('<div class="cr-block">').slice(1);
    const rowsOf = (title) => {
      const b = blocks.find((x) => x.startsWith("<h3>" + title));
      return b ? (b.match(/<tr data-days=/g) || []).length : 0;
    };
    assert.strictEqual(rowsOf("三連休以上"), R.runs(y, 3).length, y + " 三連休");
    assert.strictEqual(rowsOf("有給を1日足すと"), R.leaveWindows(y, 1, 4).length, y + " 有給1");
    assert.strictEqual(rowsOf("有給を2日足すと"), R.leaveWindows(y, 2, 6).length, y + " 有給2");
    total += blocks.reduce((a, b) => a + (b.match(/<tr data-days=/g) || []).length, 0);
  }
  assert.strictEqual(total, 216);
});

test("13 本文に埋める例（vars）", () => {
  const v = build(2027, [2026, 2027]).vars;
  assert.strictEqual(v.firstProv, 2028);
  assert.strictEqual(v.gw.range, "5/1(土)〜5/5(水)");
  assert.strictEqual(v.gw1.range, "4/29(木)〜5/5(水)");
  assert.strictEqual(v.gw1.leave, "4/30(金)");
  assert.strictEqual(v.gw2.range, "5/1(土)〜5/9(日)");
  assert.strictEqual(v.gw2.leave, "5/6(木)・5/7(金)");
  assert.deepStrictEqual(v.kokuminYears, [2026, 2032, 2037]);
  assert.strictEqual(v.kokumin.year, 2032);
  assert.strictEqual(v.kokumin.range, "9/18(土)〜9/22(水)");
  assert.strictEqual(R.holidayName("2026-09-22"), "休日（国民の休日）");
  assert.strictEqual(R.holidayName("2037-09-22"), "休日（国民の休日）");
});

test("14 範囲外の年は扱わない", () => {
  assert.throws(() => R.holidays(1979), RangeError);
  assert.throws(() => R.holidays(2100), RangeError);
});

test("15 同じ長さの別の取り方を併記（代表は最も早い開始）", () => {
  const all = [];
  for (let y = 2027; y <= 2036; y++) [[1, 4], [2, 6]].forEach(([k, m]) => R.leaveWindows(y, k, m).forEach((g) => all.push(g)));
  const withAlt = all.filter((g) => g.alts.length);
  withAlt.forEach((g) => g.alts.forEach((a) => {
    assert.strictEqual(a.days, g.days);
    assert.ok(a.start > g.start, "代表が最も早い開始");
  }));
  console.log("  別の取り方あり:", withAlt.length, "グループ");
});

test("16 generated.json が現在の規則から作った結果と一致（更新漏れ検知）", () => {
  const g = require(path.join(D, "generated.json"));
  const b = build(g.vars.startYear);
  assert.strictEqual(g.fragment, b.fragment);
  assert.deepStrictEqual(g.vars, b.vars);
});

test("14 最長の連休が4件以上の年は「最長N連休（N連休がM回）」と書き、回数の意味を取り違えない", () => {
  const { fragment, vars } = build(2027, [2026, 2027]);
  const s33 = vars.stats.find((x) => x.year === 2033);
  assert.strictEqual(s33.maxDays, 3);
  assert.strictEqual(s33.longestStr, "3連休が10回");
  assert.ok(fragment.includes("最長3連休（3連休が10回）"));
  assert.ok(!fragment.includes("最長3連休（10回）"));
  // 3件以下の年は従来どおり日付を出す
  const s27 = vars.stats.find((x) => x.year === 2027);
  assert.ok(/\d+\/\d+〜\d+\/\d+/.test(s27.longestStr));
});
