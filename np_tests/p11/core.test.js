"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const zlib = require("node:zlib");
const C = require("../../np_data/p11/core.js");

const OPTS = { space: true, width: true, pageNo: true };

test("ケース1-4: 金額・和暦・表記のみ・期間", () => {
  let r = C.compare("報酬は月額100,000円とする。", "報酬は月額120,000円とする。", OPTS);
  assert.equal(r.entities.length, 1);
  assert.equal(r.entities[0].label, "金額");
  assert.equal(r.entities[0].diff, 20000);
  assert.equal(r.entities[0].rate, 20.0);
  r = C.compare("令和6年4月1日から支払う。", "令和7年4月1日から支払う。", OPTS);
  assert.equal(r.entities[0].diff, 365);
  r = C.compare("代金は百二十万円とする。", "代金は1,200,000円とする。", OPTS);
  assert.equal(r.entities[0].status, "表記のみ違う");
  assert.equal(r.entityChangeCount, 0);
  r = C.compare("解約は30日前までに申し出る。", "解約は60日前までに申し出る。", OPTS);
  assert.equal(r.entities[0].diff, 30);
  assert.equal(r.entities[0].rate, 100.0);
});

test("ケース5-8: 万円・追加条項・割合・年なし日付", () => {
  let r = C.compare("費用は1.5万円。", "費用は15,000円。", OPTS);
  assert.equal(r.entities[0].status, "表記のみ違う");
  r = C.compare("支払条件は月末締め。", "支払条件は月末締め。違約金として500,000円を支払う。", OPTS);
  assert.equal(r.counts.add, 1);
  assert.equal(r.entities.length, 1);
  assert.equal(r.entities[0].status, "追加");
  assert.equal(r.entities[0].newValue, 500000);
  r = C.compare("割引率は10%。", "割引率は12％。", OPTS);
  assert.equal(r.entities[0].label, "割合");
  assert.equal(r.entities[0].diff, 2);
  assert.equal(r.entities[0].diffText, "+2ポイント");
  assert.equal(r.entities[0].rate, 20.0);
  r = C.compare("期限は4月1日。", "期限は4月15日。", OPTS);
  assert.equal(r.entities[0].diff, 14);
});

test("ケース9-10,14-15: 条番号・漢数字金額・単位・漢数字日付", () => {
  let r = C.compare("第3条 本契約は1年間有効とする。", "第4条 本契約は1年間有効とする。", OPTS);
  assert.equal(r.entities.length, 0);
  assert.ok(r.counts.change >= 1);
  r = C.compare("手数料は三千五百円。", "手数料は3,500円。", OPTS);
  assert.equal(r.entities[0].status, "表記のみ違う");
  r = C.compare("厚さは5mmとする。", "厚さは6mmとする。", OPTS);
  assert.equal(r.entities[0].unit, "mm");
  assert.equal(r.entities[0].diff, 1);
  assert.equal(r.entities[0].rate, 20.0);
  r = C.compare("二〇二四年四月一日に開始する。", "二〇二五年四月一日に開始する。", OPTS);
  assert.equal(r.entities[0].label, "日付");
  assert.equal(r.entities[0].diff, 365);
});

test("ケース12,16-18: 同一・漢数字境界・元号境界・存在しない日付", () => {
  const r = C.compare("報酬は月額100,000円とする。", "報酬は月額100,000円とする。", OPTS);
  assert.equal(r.identical, true);
  assert.equal(r.entities.length, 0);
  assert.equal(C.kanjiToNumber("二十"), 20);
  assert.equal(C.kanjiToNumber("千"), 1000);
  assert.equal(C.kanjiToNumber("百二十万"), 1200000);
  assert.equal(C.kanjiToNumber("一億二千三百四十五万"), 123450000);
  assert.equal(C.kanjiToNumber("二〇二四"), 2024);
  assert.equal(C.extractEntities("令和元年5月1日")[0].value, "2019-05-01");
  assert.equal(C.extractEntities("平成31年4月30日")[0].value, "2019-04-30");
  assert.equal(C.extractEntities("昭和64年1月7日")[0].value, "1989-01-07");
  assert.equal(C.extractEntities("2024年2月30日").filter((e) => e.type === "date").length, 0);
});

test("docx表の行抽出とZIPエントリ", () => {
  const xml = "<w:document><w:body><w:p><w:r><w:t>第1条</w:t></w:r></w:p>" +
    "<w:tbl><w:tr><w:tc><w:p><w:r><w:t>品名</w:t></w:r></w:p></w:tc>" +
    "<w:tc><w:p><w:r><w:t>数量</w:t></w:r></w:p></w:tc></w:tr>" +
    "<w:tr><w:tc><w:p><w:r><w:t>りんご</w:t></w:r></w:p></w:tc>" +
    "<w:tc><w:p><w:r><w:t>3個</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>";
  const text = C.docxXmlToText(xml);
  assert.ok(text.includes("品名 | 数量"));
  assert.ok(text.includes("りんご | 3個"));
  // 自前のZIP（No.5の生成器）で作ったdocxのエントリを読む
  const P05 = require("../../np_data/p05/core.js");
  const docx = P05.buildDocx(P05.parseMarkdown("# 見出し\n\n本文100,000円"), {});
  const entries = C.zipEntries(docx);
  const entry = entries.find((e) => e.name === "word/document.xml");
  assert.ok(entry);
  const xml2 = Buffer.from(docx.slice(entry.start, entry.start + entry.compSize)).toString("utf8");
  assert.ok(C.docxXmlToText(xml2).includes("100,000円"));
});

test("CSVはBOM・CRLF・インジェクション対策", () => {
  const r = C.compare("報酬は=100,000円。", "報酬は120,000円。", OPTS);
  const csv = C.toCsv(r);
  assert.ok(csv.startsWith("﻿\"種別\""));
  assert.ok(csv.includes("\r\n"));
  const r2 = { entities: [{ label: "金額", status: "変更", oldRaw: "=1+1", newRaw: "2",
    diff: 1, unit: "円", rate: 50, oldContext: "@x", newContext: "-y" }] };
  const csv2 = C.toCsv(r2);
  assert.ok(csv2.includes("\"'=1+1\""));
  assert.ok(csv2.includes("\"'@x\""));
  assert.ok(csv2.includes("\"'-y\""));
  assert.ok(csv2.includes("\"1\",\"円\",\"50\"")); // 数値列は接頭辞なし
});

test("正規化: PDFページ番号と折り返し", () => {
  const pdf = "本契約は、甲と乙の\n間で締結する。\n- 2 -\n第2条 報酬は100,000円。";
  const n = C.normalize(pdf, OPTS, true);
  assert.ok(!n.includes("- 2 -"));
  assert.ok(n.includes("甲と乙の間で締結する"));
});
