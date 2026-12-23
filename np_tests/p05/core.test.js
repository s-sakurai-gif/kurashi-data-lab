// node --test np_tests/p05/core.test.js
const test = require("node:test");
const assert = require("node:assert/strict");
const C = require("../../np_data/p05/core.js");

// 無圧縮ZIPを読む（テスト用）
function unzip(bytes) {
  const files = {};
  let i = 0;
  const u16 = (o) => bytes[o] | (bytes[o + 1] << 8);
  const u32 = (o) => (bytes[o] | (bytes[o + 1] << 8) | (bytes[o + 2] << 16) | (bytes[o + 3] << 24)) >>> 0;
  while (i + 30 <= bytes.length && u32(i) === 0x04034b50) {
    const size = u32(i + 18), nameLen = u16(i + 26), extraLen = u16(i + 28);
    const name = new TextDecoder().decode(bytes.slice(i + 30, i + 30 + nameLen));
    const data = bytes.slice(i + 30 + nameLen + extraLen, i + 30 + nameLen + extraLen + size);
    files[name] = new TextDecoder().decode(data);
    i += 30 + nameLen + extraLen + size;
  }
  return files;
}
function docx(src, opts) {
  return unzip(C.buildDocx(C.parseMarkdown(src), opts || {}));
}
function xlsx(src, opts) {
  return unzip(C.buildXlsx(C.parseMarkdown(src), opts || {}));
}

test("ケース1: 見出し・太字・斜体が書式になり記号が残らない", () => {
  const f = docx("# 見出し\n\n**太字**と*斜体*\n");
  const xml = f["word/document.xml"];
  assert.match(xml, /Heading1|Title/);
  assert.match(xml, /見出し/);
  assert.match(xml, /<w:b\/>.*太字/s);
  assert.match(xml, /<w:i\/>.*斜体/s);
  const text = xml.replace(/<[^>]+>/g, "");
  assert.ok(!text.includes("*") && !text.includes("#"), text);
});

test("ケース2: 入れ子箇条書きの階層と番号付きの振り直し", () => {
  const f = docx("- a\n  - b\n    - c\n");
  const ilvls = [...f["word/document.xml"].matchAll(/<w:ilvl w:val="(\d)"/g)].map((m) => m[1]);
  assert.deepEqual(ilvls, ["0", "1", "2"]);
  const f2 = docx("1. x\n2. y\n\n本文\n\n1. p\n");
  const numIds = [...f2["word/document.xml"].matchAll(/<w:numId w:val="(\d)"/g)].map((m) => m[1]);
  assert.equal(numIds.length, 3);
  assert.notEqual(numIds[0], numIds[2]);
});

test("ケース3: 表の数値化（桁区切り・パーセント・先頭0・等号）", () => {
  const f = xlsx("|品名|数量|率|\n|---|--:|--:|\n|りんご|1,234|12.5%|\n|007|2|=1+1|\n");
  const sheet = f["xl/worksheets/sheet1.xml"];
  assert.match(sheet, /<c r="B2"[^>]*><v>1234<\/v>/);
  assert.match(sheet, /<c r="C2"[^>]*><v>0\.125<\/v>/);
  assert.match(sheet, /<c r="A3"[^>]*t="inlineStr"><is><t[^>]*>007<\/t>/);
  assert.match(sheet, /<c r="C3"[^>]*t="inlineStr"><is><t[^>]*>=1\+1<\/t>/);
  assert.ok(!sheet.includes("<f>"), "数式が含まれている");
  assert.match(f["xl/styles.xml"], /#,##0/);
  assert.match(f["xl/styles.xml"], /0\.0%/);
  assert.match(sheet, /state="frozen"/);
  assert.match(sheet, /autoFilter/);
});

test("ケース4: シート名の禁止文字・31文字・重複", () => {
  const f = xlsx("## 売上[2025]/見込み:概要?\n\n|a|\n|---|\n|1|\n");
  assert.match(f["xl/workbook.xml"], /name="売上2025見込み概要"/);
  const used = [];
  assert.equal(C.sheetName("あ".repeat(40), 1, used).length, 31);
  const used2 = [];
  assert.equal(C.sheetName("売上", 1, used2), "売上");
  assert.equal(C.sheetName("売上", 2, used2), "売上(2)");
  assert.equal(C.sheetName("", 3, []), "表3");
});

test("ケース5: 空入力・表なし", () => {
  assert.match(C.validate("", C.parseMarkdown("")), /入れてください/);
  assert.match(C.validate("  \n ", C.parseMarkdown("  ")), /入れてください/);
  assert.equal(C.buildXlsx(C.parseMarkdown("文章だけ")), null);
  assert.equal(C.stats(C.parseMarkdown("文章だけ")).tables, 0);
});

test("ケース6: 安全性（script・javascript:リンク）", () => {
  const f = docx("<script>alert(1)</script>\n\n[x](javascript:alert(1))\n");
  const xml = f["word/document.xml"];
  assert.ok(xml.includes("&lt;script&gt;"), "scriptが文字として出ていない");
  assert.ok(!xml.includes("<w:hyperlink"), "危険なリンクが作られている");
  const runs = C.parseInline("[x](javascript:alert(1))");
  assert.equal(runs[0].link, undefined);
  const ok = C.parseInline("[x](https://example.com/)");
  assert.equal(ok[0].link, "https://example.com/");
});

test("ケース7: コードブロックは等幅・網掛け・言語名なし", () => {
  const f = docx("```python\nprint(1)\n```\n");
  const xml = f["word/document.xml"];
  assert.match(xml, /Consolas/);
  assert.match(xml, /F2F2F2/);
  assert.ok(xml.includes("print(1)"));
  assert.ok(!xml.replace(/<[^>]+>/g, "").includes("python"));
});

test("ケース8: 上限", () => {
  const big = "あ".repeat(200001);
  assert.match(C.validate(big, C.parseMarkdown(big)), /20万字/);
  const rows201 = "|a|\n|---|\n" + "|1|\n".repeat(201);
  assert.match(C.validate(rows201, C.parseMarkdown(rows201)), /200行/);
  const rows200 = "|a|\n|---|\n" + "|1|\n".repeat(200);
  assert.equal(C.validate(rows200, C.parseMarkdown(rows200)), "");
});

test("ケース9: タスクリストと画像", () => {
  const f = docx("- [x] 済\n- [ ] 未\n\n![図](http://example.com/a.png)\n");
  const text = f["word/document.xml"].replace(/<[^>]+>/g, "");
  assert.ok(text.includes("☑ 済") && text.includes("☐ 未"), text);
  assert.ok(text.includes("[画像: 図]"), text);
});

test("セルの分類の境界", () => {
  assert.deepEqual(C.classifyCell("007", true).isNumber, false);
  assert.equal(C.classifyCell("1,234", true).value, 1234);
  assert.equal(C.classifyCell("12.5%", true).value, 0.125);
  assert.equal(C.classifyCell("¥1,000", true).value, 1000);
  assert.equal(C.classifyCell("1,000円", true).format, '#,##0"円"');
  assert.equal(C.classifyCell("2026-01-01", true).isNumber, false);
  assert.equal(C.classifyCell("090-1234-5678", true).isNumber, false);
  assert.equal(C.classifyCell("**太字**", true).value, "太字");
  assert.equal(C.classifyCell("123", false).isNumber, false);
});

test("ZIPのCRCと構造", () => {
  const bytes = C.zipStore([{ name: "a.txt", data: "hello" }]);
  assert.equal(unzip(bytes)["a.txt"], "hello");
  assert.equal(C.crc32(new TextEncoder().encode("123456789")), 0xCBF43926);
});
