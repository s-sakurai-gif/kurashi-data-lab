// node make_fixtures.js <出力フォルダ> : テスト用PDFを作る（ASCII文字だけ）
const fs = require("fs"), path = require("path");
const { PDFDocument, StandardFonts, degrees } = require("../../np_data/p02/vendor/pdf-lib.min.js");
const out = process.argv[2];
fs.mkdirSync(out, { recursive: true });
const A4 = [595.28, 841.89];

async function text(page, font, s, x, y, size) { page.drawText(s, { x, y, size, font }); }

(async () => {
  // fx3.pdf: A4 3ページ。文書情報つき
  {
    const d = await PDFDocument.create();
    const f = await d.embedFont(StandardFonts.Helvetica);
    d.setTitle("SECRET TITLE"); d.setAuthor("SECRET AUTHOR"); d.setSubject("SECRET SUBJECT"); d.setKeywords(["SECRETKEY"]);
    let p = d.addPage(A4); await text(p, f, "NAME: TARO TEST", 72, 760, 14); await text(p, f, "ID: 1234567890", 72, 700, 14);
    p = d.addPage(A4); await text(p, f, "PAGE TWO KEEP", 72, 760, 14);
    p = d.addPage(A4); await text(p, f, "PAGE THREE", 72, 760, 14);
    fs.writeFileSync(path.join(out, "fx3.pdf"), await d.save());
  }
  // fx_rot90.pdf: 2ページ目が rotate=90
  {
    const d = await PDFDocument.create();
    const f = await d.embedFont(StandardFonts.Helvetica);
    let p = d.addPage(A4); await text(p, f, "ROT PAGE ONE", 72, 760, 14);
    p = d.addPage(A4); p.setRotation(degrees(90)); await text(p, f, "ROT TEXT 5555555", 100, 500, 20);
    fs.writeFileSync(path.join(out, "fx_rot90.pdf"), await d.save());
  }
  // fx_a0.pdf
  {
    const d = await PDFDocument.create();
    const f = await d.embedFont(StandardFonts.Helvetica);
    const p = d.addPage([2384, 3370]); await text(p, f, "A0 SECRET 777", 200, 3000, 120);
    fs.writeFileSync(path.join(out, "fx_a0.pdf"), await d.save());
  }
  // fx_tamper.pdf: 2ページ目に 1234567890 が文字として残っている（改ざんのテスト用）
  {
    const d = await PDFDocument.create();
    const f = await d.embedFont(StandardFonts.Helvetica);
    let p = d.addPage(A4); await text(p, f, "CLEAN PAGE", 72, 760, 14);
    p = d.addPage(A4); await text(p, f, "ID: 1234567890", 72, 700, 14);
    fs.writeFileSync(path.join(out, "fx_tamper.pdf"), await d.save());
  }
  // fx_annot.pdf: 2ページ目にリンク注釈（JavaScript動作つき）と通常のリンク
  {
    const d = await PDFDocument.create();
    const f = await d.embedFont(StandardFonts.Helvetica);
    const { PDFName, PDFString } = require("../../np_data/p02/vendor/pdf-lib.min.js");
    let p = d.addPage(A4); await text(p, f, "SECRET ONE 999", 72, 760, 14);
    p = d.addPage(A4); await text(p, f, "PLAIN PAGE", 72, 760, 14);
    const ctx = d.context;
    const act = ctx.obj({ S: "JavaScript", JS: PDFString.of("app.alert('x')") });
    const link = ctx.register(ctx.obj({ Type: "Annot", Subtype: "Link", Rect: [72, 700, 200, 720], Border: [0, 0, 0], A: act }));
    p.node.set(PDFName.of("Annots"), ctx.obj([link]));
    fs.writeFileSync(path.join(out, "fx_annot.pdf"), await d.save());
  }
  fs.writeFileSync(path.join(out, "broken.pdf"), "%PDF-1.4\n");
  fs.writeFileSync(path.join(out, "notpdf.pdf"), "This is just a text file renamed to pdf.\n");
  console.log("fixtures ok");
})();
