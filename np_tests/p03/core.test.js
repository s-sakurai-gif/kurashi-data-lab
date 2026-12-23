// node --test np_tests/p03/core.test.js
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const C = require("../../np_data/p03/core.js");

// 仕様書のテスト用固定データ（実データの確認値ではない）
const UK = { v: [230], hz: [50], plugs: ["G"], note: "" };
const US = { v: [120], hz: [60], plugs: ["A", "B"], note: "" };
const TW = { v: [110], hz: [60], plugs: ["A", "B"], note: "" };
const BR = { v: [127, 220], hz: [60], plugs: ["N", "A", "B", "C"], note: "" };
const dev = (dmin, dmax, hz, watt) => ({ dmin, dmax, hz: hz || "both", plug: "A", watt: watt ?? null });

test("ケース1: 100-240V・両用・30W → UK", () => {
  const r = C.judge(dev(100, 240, "both", 30), UK);
  assert.equal(r.voltageMark, "ok");
  assert.equal(r.hzMark, "ok");
  assert.equal(r.plugOk, false);
  assert.equal(r.recommended, "G");
  assert.equal(r.conclusion, "変圧器は不要です、変換プラグ（G型）が必要です。");
});

test("ケース2: 100Vのみ・1200W → UK は降圧1600VA・大電力の注意", () => {
  const r = C.judge(dev(100, 100, "both", 1200), UK);
  assert.equal(r.needDown, true);
  assert.equal(r.va, 1600);
  assert.equal(r.bigWatt, true);
});

test("ケース3: 100Vのみ・60W → US は降圧100VA・プラグ不要", () => {
  const r = C.judge(dev(100, 100, "both", 60), US);
  assert.equal(r.needDown, true);
  assert.equal(r.va, 100);
  assert.equal(r.plugOk, true);
});

test("ケース4: 100Vのみ → TW(110V) は境界で○・そのまま使える", () => {
  const r = C.judge(dev(100, 100, "both"), TW);
  assert.equal(r.conclusion, "そのまま使えます。");
});

test("ケース5: 100V・50Hzのみ → US は降圧＋周波数△", () => {
  const r = C.judge(dev(100, 100, 50), US);
  assert.equal(r.needDown, true);
  assert.equal(r.hzMark, "caution");
  assert.match(r.conclusion, /周波数にご注意ください/);
});

test("ケース6: 220-240V → US(120V) は昇圧", () => {
  const r = C.judge(dev(220, 240, "both"), US);
  assert.equal(r.needUp, true);
});

test("ケース7: 複数電圧の国は最悪の結果を結論に", () => {
  const r1 = C.judge(dev(100, 100, "both"), BR);
  assert.deepEqual(r1.volts.map((x) => x.result), ["down", "down"]);
  const r2 = C.judge(dev(100, 240, "both"), BR);
  assert.equal(r2.voltageMark, "ok");
});

test("ケース8: 入力検証", () => {
  assert.match(C.validateDevice(dev(240, 100)), /最小は最大以下/);
  assert.match(C.validateDevice(dev(40, 100)), /50〜300/);
  assert.match(C.validateDevice({ dmin: 100, dmax: 240, watt: 6000 }), /0〜5000/);
  assert.equal(C.validateDevice(dev(100, 240)), "");
  assert.equal(C.findCountry([{ name: "タイ", en: "Thailand", kana: "たい", id: "TH" }], ""), null);
  assert.equal(C.findCountry([{ name: "タイ", en: "Thailand", kana: "たい", id: "TH" }], "たい").id, "TH");
});

test("ケース9: 境界値は整数比較", () => {
  assert.equal(C.judgeVoltage(100, 100, 110), "ok");
  assert.equal(C.judgeVoltage(100, 100, 111), "down");
  assert.equal(C.judgeVoltage(100, 240, 90), "ok");
  assert.equal(C.judgeVoltage(100, 240, 89), "up");
});

test("3本足プラグの判定", () => {
  const r = C.judge({ dmin: 100, dmax: 240, hz: "both", plug: "B", watt: null }, UK);
  assert.equal(r.plugOk, false);
  const r2 = C.judge({ dmin: 100, dmax: 240, hz: "both", plug: "B", watt: null }, US);
  assert.equal(r2.plugOk, true);
});

test("データ検査: 60か国以上・重複なし・値の範囲", () => {
  const data = JSON.parse(fs.readFileSync(
    path.join(__dirname, "../../np_data/p03/countries.json"), "utf8"));
  const cs = data.countries;
  assert.ok(cs.length >= 60, cs.length + "か国");
  assert.equal(new Set(cs.map((c) => c.id)).size, cs.length);
  assert.equal(new Set(cs.map((c) => c.name)).size, cs.length);
  for (const c of cs) {
    assert.ok(c.v.length >= 1 && c.hz.length >= 1 && c.plugs.length >= 1, c.name);
    for (const v of c.v) assert.ok(Number.isInteger(v) && v >= 100 && v <= 260, c.name + " " + v);
    for (const h of c.hz) assert.ok(h === 50 || h === 60, c.name);
    for (const p of c.plugs) assert.match(p, /^[A-O]$/, c.name);
  }
});
