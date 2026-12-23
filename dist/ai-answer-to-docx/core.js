/* No.5 ChatGPTの回答をWord・Excelにする: 純粋な関数群（自前実装・外部ライブラリなし）。
   Markdown解析（見出し・段落・箇条書き・表・コード・引用・リンク）と、
   DOCX / XLSX の生成（ZIP無圧縮＋XML）を行う。
   ブラウザでは window.AiDocCore、Node では module.exports。 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.AiDocCore = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  var LIMITS = { chars: 200000, tables: 30, tableRows: 200, tableCols: 50, cellChars: 5000 };

  function escXml(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  /* ---------- インライン解析 ---------- */
  // runs: [{text, bold, italic, strike, code, link}]
  function parseInline(text) {
    var runs = [], buf = "", i = 0;
    function flush() { if (buf) { runs.push({ text: buf }); buf = ""; } }
    function pushRun(t, style) {
      if (!t) return;
      var r = { text: t };
      Object.keys(style || {}).forEach(function (k) { r[k] = style[k]; });
      runs.push(r);
    }
    while (i < text.length) {
      var rest = text.slice(i), m;
      if ((m = /^!\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)/.exec(rest))) {
        flush(); pushRun("[画像: " + m[1] + "]", {}); i += m[0].length;
      } else if ((m = /^\[([^\]]+)\]\(([^)\s]+)(?:\s+"[^"]*")?\)/.exec(rest))) {
        flush();
        var url = m[2];
        var inner = parseInline(m[1]);
        inner.forEach(function (r) {
          if (/^(https?:|mailto:)/i.test(url)) r.link = url;
          runs.push(r);
        });
        i += m[0].length;
      } else if ((m = /^`([^`]+)`/.exec(rest))) {
        flush(); pushRun(m[1], { code: true }); i += m[0].length;
      } else if ((m = /^\*\*([^*]+)\*\*/.exec(rest)) || (m = /^__([^_]+)__/.exec(rest))) {
        flush();
        parseInline(m[1]).forEach(function (r) { r.bold = true; runs.push(r); });
        i += m[0].length;
      } else if ((m = /^~~([^~]+)~~/.exec(rest))) {
        flush();
        parseInline(m[1]).forEach(function (r) { r.strike = true; runs.push(r); });
        i += m[0].length;
      } else if ((m = /^\*([^*\n]+)\*/.exec(rest)) || (m = /^_([^_\n]+)_/.exec(rest))) {
        flush();
        parseInline(m[1]).forEach(function (r) { r.italic = true; runs.push(r); });
        i += m[0].length;
      } else if ((m = /^<br\s*\/?>/i.exec(rest))) {
        flush(); pushRun("\n", {}); i += m[0].length;
      } else {
        buf += text[i]; i++;
      }
    }
    flush();
    return runs;
  }
  function plainText(runs) { return runs.map(function (r) { return r.text; }).join(""); }

  /* ---------- ブロック解析 ---------- */
  function splitTableRow(line) {
    var s = line.trim();
    if (s.startsWith("|")) s = s.slice(1);
    if (s.endsWith("|")) s = s.slice(0, -1);
    return s.split("|").map(function (c) { return c.trim(); });
  }
  function isTableSep(line) {
    return /^\s*\|?[\s:|-]+\|?\s*$/.test(line) && line.indexOf("-") >= 0 && line.indexOf("|") >= 0;
  }
  function parseMarkdown(src) {
    var lines = String(src).replace(/\r\n?/g, "\n").split("\n");
    var blocks = [], i = 0;
    while (i < lines.length) {
      var line = lines[i];
      if (!line.trim()) { i++; continue; }
      var m;
      if ((m = /^```/.exec(line))) { // コードブロック
        var code = []; i++;
        while (i < lines.length && !/^```/.test(lines[i])) { code.push(lines[i]); i++; }
        i++; // 閉じフェンス
        blocks.push({ type: "code", text: code.join("\n") });
      } else if ((m = /^(#{1,6})\s+(.*)$/.exec(line))) {
        blocks.push({ type: "heading", level: m[1].length, runs: parseInline(m[2].trim()) });
        i++;
      } else if (/^\s*(-{3,}|\*{3,}|_{3,})\s*$/.test(line)) {
        blocks.push({ type: "hr" }); i++;
      } else if (line.indexOf("|") >= 0 && i + 1 < lines.length && isTableSep(lines[i + 1])) {
        var header = splitTableRow(line);
        var aligns = splitTableRow(lines[i + 1]).map(function (c) {
          var l = c.startsWith(":"), r = c.endsWith(":");
          return l && r ? "center" : r ? "right" : l ? "left" : null;
        });
        i += 2;
        var rows = [];
        while (i < lines.length && lines[i].trim() && lines[i].indexOf("|") >= 0) {
          rows.push(splitTableRow(lines[i])); i++;
        }
        var cols = Math.max(header.length, Math.max.apply(null, rows.map(function (r) { return r.length; }).concat([0])));
        function pad(r) { while (r.length < cols) r.push(""); return r; }
        blocks.push({
          type: "table", header: pad(header.slice()), aligns: aligns,
          rows: rows.map(function (r) { return pad(r.slice()); })
        });
      } else if (/^\s*>/.test(line)) { // 引用
        var q = [];
        while (i < lines.length && /^\s*>/.test(lines[i])) {
          q.push(lines[i].replace(/^\s*>\s?/, "")); i++;
        }
        blocks.push({ type: "quote", blocks: parseMarkdown(q.join("\n")) });
      } else if (/^(\s*)([-*+]|\d+[.)])\s+/.test(line)) { // リスト
        var items = [], ordered = null, start = 1;
        while (i < lines.length) {
          var lm = /^(\s*)([-*+]|\d+[.)])\s+(.*)$/.exec(lines[i]);
          if (!lm) break;
          var isOrd = /\d/.test(lm[2]);
          if (ordered === null) { ordered = isOrd; start = isOrd ? parseInt(lm[2], 10) : 1; }
          if (isOrd !== ordered && lm[1].length === 0) break;
          var level = Math.min(5, Math.floor(lm[1].replace(/\t/g, "  ").length / 2));
          var text = lm[3], task = null;
          var tm = /^\[([ xX])\]\s+(.*)$/.exec(text);
          if (tm) { task = tm[1].toLowerCase() === "x"; text = tm[2]; }
          items.push({ level: level, ordered: isOrd, task: task, runs: parseInline(text) });
          i++;
        }
        blocks.push({ type: "list", ordered: ordered, start: start, items: items });
      } else { // 段落（空行まで。ただし見出し・表・リスト等の開始で止める）
        var para = [line.trim()]; i++;
        while (i < lines.length && lines[i].trim() &&
               !/^(#{1,6})\s+/.test(lines[i]) && !/^```/.test(lines[i]) &&
               !/^\s*>/.test(lines[i]) && !/^(\s*)([-*+]|\d+[.)])\s+/.test(lines[i]) &&
               !(lines[i].indexOf("|") >= 0 && i + 1 < lines.length && isTableSep(lines[i + 1]))) {
          para.push(lines[i].trim()); i++;
        }
        blocks.push({ type: "paragraph", runs: parseInline(para.join("\n")) });
      }
    }
    return blocks;
  }
  function stats(blocks) {
    var s = { headings: 0, tables: 0, listItems: 0, codeBlocks: 0 };
    (function walk(bs) {
      bs.forEach(function (b) {
        if (b.type === "heading") s.headings++;
        else if (b.type === "table") s.tables++;
        else if (b.type === "list") s.listItems += b.items.length;
        else if (b.type === "code") s.codeBlocks++;
        else if (b.type === "quote") walk(b.blocks);
      });
    })(blocks);
    return s;
  }
  function validate(src, blocks) {
    if (!String(src).trim()) return "変換する文章を入れてください";
    if (src.length > LIMITS.chars) return "20万字を超えています。分けてお試しください";
    var tables = [];
    (function walk(bs) {
      bs.forEach(function (b) {
        if (b.type === "table") tables.push(b);
        if (b.type === "quote") walk(b.blocks);
      });
    })(blocks);
    if (tables.length > LIMITS.tables) return "表が30個を超えています。分けてお試しください";
    for (var i = 0; i < tables.length; i++) {
      var t = tables[i];
      if (t.rows.length > LIMITS.tableRows) return "表の行数が200行を超えています";
      if (t.header.length > LIMITS.tableCols) return "表の列数が50列を超えています";
      var cells = [t.header].concat(t.rows);
      for (var r = 0; r < cells.length; r++) {
        for (var c = 0; c < cells[r].length; c++) {
          if (cells[r][c].length > LIMITS.cellChars) return "1つのセルが5,000字を超えています";
        }
      }
    }
    return "";
  }

  /* ---------- ZIP（無圧縮） ---------- */
  var CRC_TABLE = null;
  function crc32(bytes) {
    if (!CRC_TABLE) {
      CRC_TABLE = [];
      for (var n = 0; n < 256; n++) {
        var c = n;
        for (var k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1;
        CRC_TABLE[n] = c >>> 0;
      }
    }
    var crc = 0xFFFFFFFF;
    for (var i = 0; i < bytes.length; i++) crc = CRC_TABLE[(crc ^ bytes[i]) & 0xFF] ^ (crc >>> 8);
    return (crc ^ 0xFFFFFFFF) >>> 0;
  }
  function utf8(s) {
    if (typeof TextEncoder !== "undefined") return new TextEncoder().encode(s);
    var out = [];
    var enc = unescape(encodeURIComponent(s));
    for (var i = 0; i < enc.length; i++) out.push(enc.charCodeAt(i));
    return new Uint8Array(out);
  }
  // files: [{name, data: string|Uint8Array}]
  function zipStore(files) {
    var parts = [], central = [], offset = 0;
    function u16(v) { return [v & 255, (v >> 8) & 255]; }
    function u32(v) { return [v & 255, (v >> 8) & 255, (v >> 16) & 255, (v >>> 24) & 255]; }
    files.forEach(function (f) {
      var name = utf8(f.name);
      var data = typeof f.data === "string" ? utf8(f.data) : f.data;
      var crc = crc32(data);
      var local = [].concat(u32(0x04034b50), u16(20), u16(0x0800), u16(0),
        u16(0), u16(0x21), u32(crc), u32(data.length), u32(data.length),
        u16(name.length), u16(0));
      parts.push(new Uint8Array(local), name, data);
      central.push(new Uint8Array([].concat(u32(0x02014b50), u16(20), u16(20), u16(0x0800),
        u16(0), u16(0), u16(0x21), u32(crc), u32(data.length), u32(data.length),
        u16(name.length), u16(0), u16(0), u16(0), u16(0), u32(0), u32(offset))), name);
      offset += local.length + name.length + data.length;
    });
    var centralSize = central.reduce(function (a, p) { return a + p.length; }, 0);
    var end = new Uint8Array([].concat(u32(0x06054b50), u16(0), u16(0),
      u16(files.length), u16(files.length), u32(centralSize), u32(offset), u16(0)));
    var all = parts.concat(central, [end]);
    var total = all.reduce(function (a, p) { return a + p.length; }, 0);
    var out = new Uint8Array(total), pos = 0;
    all.forEach(function (p) { out.set(p, pos); pos += p.length; });
    return out;
  }

  /* ---------- DOCX ---------- */
  function runXml(r, linkIds) {
    var props = "";
    if (r.bold) props += "<w:b/>";
    if (r.italic) props += "<w:i/>";
    if (r.strike) props += "<w:strike/>";
    if (r.code) props += '<w:rFonts w:ascii="Consolas" w:eastAsia="MS Gothic"/><w:shd w:fill="F2F2F2"/>';
    if (r.link) props += '<w:color w:val="0563C1"/><w:u w:val="single"/>';
    var parts = String(r.text).split("\n");
    var inner = parts.map(function (p, idx) {
      return (idx ? "<w:br/>" : "") +
        (p ? '<w:t xml:space="preserve">' + escXml(p) + "</w:t>" : "");
    }).join("");
    var run = "<w:r>" + (props ? "<w:rPr>" + props + "</w:rPr>" : "") + inner + "</w:r>";
    if (r.link && linkIds[r.link]) {
      return '<w:hyperlink r:id="' + linkIds[r.link] + '">' + run + "</w:hyperlink>";
    }
    return run;
  }
  function runsXml(runs, linkIds) {
    return runs.map(function (r) { return runXml(r, linkIds); }).join("");
  }
  function collectLinks(blocks, into) {
    blocks.forEach(function (b) {
      var lists = [];
      if (b.runs) lists.push(b.runs);
      if (b.items) b.items.forEach(function (it) { lists.push(it.runs); });
      if (b.type === "table") {
        [b.header].concat(b.rows).forEach(function (row) {
          row.forEach(function (cell) { lists.push(parseInline(cell)); });
        });
      }
      if (b.blocks) collectLinks(b.blocks, into);
      lists.forEach(function (runs) {
        runs.forEach(function (r) { if (r.link && into.indexOf(r.link) < 0) into.push(r.link); });
      });
    });
    return into;
  }
  function buildDocx(blocks, opts) {
    opts = opts || {};
    var font = opts.font || "Yu Gothic";
    var links = collectLinks(blocks, []);
    var linkIds = {};
    links.forEach(function (u, i) { linkIds[u] = "rId" + (i + 1); });
    var numDefs = [], numIdSeq = 0, titleUsed = false;

    function para(runs, pPr) {
      return "<w:p>" + (pPr ? "<w:pPr>" + pPr + "</w:pPr>" : "") + runsXml(runs, linkIds) + "</w:p>";
    }
    function blockXml(b) {
      if (b.type === "heading") {
        var style = "Heading" + b.level;
        if (opts.titleAsTitle && b.level === 1 && !titleUsed) { style = "Title"; titleUsed = true; }
        var text = plainText(b.runs);
        return para([{ text: text }], '<w:pStyle w:val="' + style + '"/>');
      }
      if (b.type === "paragraph") return para(b.runs, "");
      if (b.type === "hr") {
        return '<w:p><w:pPr><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="1" w:color="999999"/></w:pBdr></w:pPr></w:p>';
      }
      if (b.type === "code") {
        return b.text.split("\n").map(function (line) {
          return para([{ text: line || " ", code: true }],
            '<w:shd w:fill="F2F2F2"/><w:ind w:left="240" w:right="240"/>');
        }).join("");
      }
      if (b.type === "quote") {
        return b.blocks.map(function (inner) {
          if (inner.type === "paragraph") {
            var runs = inner.runs.map(function (r) {
              var c = Object.assign({}, r); return c;
            });
            return "<w:p><w:pPr>" +
              '<w:pBdr><w:left w:val="single" w:sz="18" w:space="8" w:color="999999"/></w:pBdr>' +
              '<w:ind w:left="360"/></w:pPr>' +
              runs.map(function (r) {
                return runXml(Object.assign({}, r, { text: r.text }), linkIds)
                  .replace("<w:r>", '<w:r><w:rPr><w:color w:val="595959"/></w:rPr>');
              }).join("") + "</w:p>";
          }
          return blockXml(inner);
        }).join("");
      }
      if (b.type === "list") {
        numIdSeq++;
        var numId = numIdSeq;
        numDefs.push({ numId: numId, ordered: b.ordered, start: b.start });
        return b.items.map(function (it) {
          var runs = it.runs.slice();
          if (it.task !== null) runs = [{ text: (it.task ? "☑ " : "☐ ") }].concat(runs);
          return para(runs, '<w:pStyle w:val="ListParagraph"/><w:numPr><w:ilvl w:val="' +
            it.level + '"/><w:numId w:val="' + numId + '"/></w:numPr>');
        }).join("");
      }
      if (b.type === "table") {
        var cols = b.header.length;
        var borders = opts.border === false ? "" :
          "<w:tblBorders>" + ["top", "left", "bottom", "right", "insideH", "insideV"].map(function (s) {
            return '<w:' + s + ' w:val="single" w:sz="4" w:space="0" w:color="B0B0B0"/>';
          }).join("") + "</w:tblBorders>";
        function cell(text, isHeader, align) {
          var runs = parseInline(text);
          if (isHeader) runs = runs.map(function (r) { return Object.assign({}, r, { bold: true }); });
          var jc = align ? '<w:jc w:val="' + align + '"/>' : "";
          return "<w:tc><w:tcPr>" + (isHeader ? '<w:shd w:fill="D9E2F3"/>' : "") + "</w:tcPr>" +
            para(runs, jc) + "</w:tc>";
        }
        var grid = "<w:tblGrid>" + b.header.map(function () {
          return '<w:gridCol w:w="' + Math.floor(9000 / cols) + '"/>';
        }).join("") + "</w:tblGrid>";
        var headRow = '<w:tr><w:trPr><w:tblHeader w:val="true"/></w:trPr>' +
          b.header.map(function (c, i) { return cell(c, true, b.aligns[i]); }).join("") + "</w:tr>";
        var bodyRows = b.rows.map(function (row) {
          return "<w:tr>" + row.map(function (c, i) { return cell(c, false, b.aligns[i]); }).join("") + "</w:tr>";
        }).join("");
        return '<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/>' + borders + "</w:tblPr>" +
          grid + headRow + bodyRows + "</w:tbl>" + para([], "");
      }
      return "";
    }
    var bodyXml = blocks.map(blockXml).join("");
    var paper = opts.paper || "a4p";
    var pg = paper === "a4l" ? { w: 16838, h: 11906, orient: "landscape" } :
      paper === "letter" ? { w: 12240, h: 15840, orient: "portrait" } :
      { w: 11906, h: 16838, orient: "portrait" };
    var sectPr = '<w:sectPr><w:pgSz w:w="' + pg.w + '" w:h="' + pg.h + '" w:orient="' + pg.orient + '"/>' +
      '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134"/></w:sectPr>';
    var documentXml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
      '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" ' +
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">' +
      "<w:body>" + bodyXml + sectPr + "</w:body></w:document>";

    var headingStyles = [1, 2, 3, 4, 5, 6].map(function (n) {
      var sz = [36, 32, 28, 26, 24, 22][n - 1];
      return '<w:style w:type="paragraph" w:styleId="Heading' + n + '">' +
        '<w:name w:val="heading ' + n + '"/><w:basedOn w:val="Normal"/>' +
        '<w:pPr><w:outlineLvl w:val="' + (n - 1) + '"/><w:spacing w:before="240" w:after="120"/></w:pPr>' +
        '<w:rPr><w:b/><w:sz w:val="' + sz + '"/></w:rPr></w:style>';
    }).join("");
    var stylesXml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
      '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">' +
      '<w:docDefaults><w:rPrDefault><w:rPr>' +
      '<w:rFonts w:ascii="Calibri" w:eastAsia="' + escXml(font) + '"/><w:sz w:val="21"/>' +
      "</w:rPr></w:rPrDefault></w:docDefaults>" +
      '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>' +
      '<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/>' +
      '<w:pPr><w:jc w:val="center"/><w:spacing w:after="240"/></w:pPr>' +
      '<w:rPr><w:b/><w:sz w:val="44"/></w:rPr></w:style>' +
      headingStyles +
      '<w:style w:type="paragraph" w:styleId="ListParagraph"><w:name w:val="List Paragraph"/>' +
      '<w:basedOn w:val="Normal"/></w:style></w:styles>';

    function abstractNum(id, ordered) {
      var bullets = ["•", "◦", "▪"];
      var lvls = "";
      for (var l = 0; l < 6; l++) {
        var fmt = ordered ? (l % 3 === 0 ? "decimal" : l % 3 === 1 ? "lowerLetter" : "lowerRoman") : "bullet";
        var txt = ordered ? "%" + (l + 1) + (l % 3 === 0 ? "." : ")") : bullets[l % 3];
        lvls += '<w:lvl w:ilvl="' + l + '"><w:start w:val="1"/><w:numFmt w:val="' + fmt + '"/>' +
          '<w:lvlText w:val="' + escXml(txt) + '"/>' +
          '<w:pPr><w:ind w:left="' + (720 + l * 360) + '" w:hanging="360"/></w:pPr></w:lvl>';
      }
      return '<w:abstractNum w:abstractNumId="' + id + '">' + lvls + "</w:abstractNum>";
    }
    var numberingXml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
      '<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">' +
      abstractNum(0, false) + abstractNum(1, true) +
      numDefs.map(function (d) {
        return '<w:num w:numId="' + d.numId + '"><w:abstractNumId w:val="' + (d.ordered ? 1 : 0) + '"/>' +
          (d.ordered && d.start !== 1
            ? '<w:lvlOverride w:ilvl="0"><w:startOverride w:val="' + d.start + '"/></w:lvlOverride>' : "") +
          "</w:num>";
      }).join("") + "</w:numbering>";

    var rels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' +
      '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>';
    var docRels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' +
      '<Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>' +
      '<Relationship Id="rIdNumbering" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>' +
      links.map(function (u, i) {
        return '<Relationship Id="rId' + (i + 1) + '" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="' +
          escXml(u) + '" TargetMode="External"/>';
      }).join("") + "</Relationships>";
    var contentTypes = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
      '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">' +
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>' +
      '<Default Extension="xml" ContentType="application/xml"/>' +
      '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>' +
      '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>' +
      '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/></Types>';
    return zipStore([
      { name: "[Content_Types].xml", data: contentTypes },
      { name: "_rels/.rels", data: rels },
      { name: "word/document.xml", data: documentXml },
      { name: "word/styles.xml", data: stylesXml },
      { name: "word/numbering.xml", data: numberingXml },
      { name: "word/_rels/document.xml.rels", data: docRels }
    ]);
  }

  /* ---------- XLSX ---------- */
  function classifyCell(raw, numeric) {
    var s = plainText(parseInline(String(raw))).trim();
    if (!numeric || s === "") return { value: s, format: null, isNumber: false };
    var m;
    if (/^-?(0|[1-9]\d*)(\.\d+)?$/.test(s) && s.replace(/[-.]/g, "").length <= 16) {
      return { value: Number(s), format: null, isNumber: true };
    }
    if ((m = /^(-?\d{1,3}(?:,\d{3})+(?:\.\d+)?)$/.exec(s))) {
      var dec = s.indexOf(".") >= 0 ? s.split(".")[1].length : 0;
      return { value: Number(s.replace(/,/g, "")),
               format: "#,##0" + (dec ? "." + "0".repeat(dec) : ""), isNumber: true };
    }
    if ((m = /^(-?\d+(?:\.\d+)?)%$/.exec(s))) {
      var dec2 = s.indexOf(".") >= 0 ? s.split(".")[1].replace("%", "").length : 0;
      return { value: Number(m[1]) / 100,
               format: "0" + (dec2 ? "." + "0".repeat(dec2) : "") + "%", isNumber: true };
    }
    if (/^¥-?[\d,]+$/.test(s)) {
      return { value: Number(s.replace(/[¥,]/g, "")), format: '"¥"#,##0', isNumber: true };
    }
    if (/^-?[\d,]+円$/.test(s)) {
      return { value: Number(s.replace(/[,円]/g, "")), format: '#,##0"円"', isNumber: true };
    }
    return { value: s, format: null, isNumber: false };
  }
  function sheetName(raw, index, used) {
    var name = String(raw || "").replace(/[\[\]:*?\/\\]/g, "").trim();
    if (!name) name = "表" + index;
    name = name.slice(0, 31);
    if (used.indexOf(name) >= 0) {
      var n = 2;
      while (used.indexOf(name.slice(0, 31 - String(n).length - 2) + "(" + n + ")") >= 0) n++;
      name = name.slice(0, 31 - String(n).length - 2) + "(" + n + ")";
    }
    used.push(name);
    return name;
  }
  function displayWidth(s) {
    var w = 0;
    for (var ch of String(s)) w += /[ -~｡-ﾟ]/.test(ch) ? 1 : 2;
    return w;
  }
  function colName(i) {
    var s = "";
    i++;
    while (i > 0) { var r = (i - 1) % 26; s = String.fromCharCode(65 + r) + s; i = Math.floor((i - 1) / 26); }
    return s;
  }
  function tablesWithHeadings(blocks) {
    var out = [], lastHeading = "";
    blocks.forEach(function (b) {
      if (b.type === "heading") lastHeading = plainText(b.runs);
      else if (b.type === "table") out.push({ table: b, heading: lastHeading });
    });
    return out;
  }
  function buildXlsx(blocks, opts) {
    opts = opts || {};
    var items = tablesWithHeadings(blocks);
    if (!items.length) return null;
    var sheets = []; // {name, rows: [{cells:[{value,format,isNumber,header,align}], headingRow:bool}]}
    var used = [];
    if (opts.sheets === "one") {
      var rows = [];
      items.forEach(function (it, idx) {
        if (idx > 0) rows.push({ cells: [], blank: true });
        if (it.heading) rows.push({ cells: [{ value: it.heading, isNumber: false, header: true }], headingRow: true });
        rows.push({ cells: it.table.header.map(function (c, i) {
          return Object.assign(classifyCell(c, false), { header: true, align: it.table.aligns[i] });
        }), headerRow: true });
        it.table.rows.forEach(function (row) {
          rows.push({ cells: row.map(function (c, i) {
            return Object.assign(classifyCell(c, opts.numeric !== false), { align: it.table.aligns[i] });
          }) });
        });
      });
      sheets.push({ name: sheetName("表", 1, used), rows: rows, single: true });
    } else {
      items.forEach(function (it, idx) {
        var rows2 = [{ cells: it.table.header.map(function (c, i) {
          return Object.assign(classifyCell(c, false), { header: true, align: it.table.aligns[i] });
        }), headerRow: true }];
        it.table.rows.forEach(function (row) {
          rows2.push({ cells: row.map(function (c, i) {
            return Object.assign(classifyCell(c, opts.numeric !== false), { align: it.table.aligns[i] });
          }) });
        });
        sheets.push({ name: sheetName(it.heading, idx + 1, used), rows: rows2 });
      });
    }

    // スタイル集約
    var formats = [], formatIds = {};
    function formatId(fmt) {
      if (!fmt) return 0;
      if (!(fmt in formatIds)) { formatIds[fmt] = 164 + formats.length; formats.push(fmt); }
      return formatIds[fmt];
    }
    var xfList = [], xfIds = {};
    function xfId(cell) {
      var key = [cell.format || "", cell.header ? 1 : 0, cell.align || "",
                 opts.border === false ? 0 : 1,
                 String(cell.value).indexOf("\n") >= 0 ? 1 : 0].join("|");
      if (!(key in xfIds)) {
        xfIds[key] = xfList.length;
        xfList.push({ numFmtId: formatId(cell.format), fontId: cell.header ? 1 : 0,
          fillId: cell.header ? 2 : 0, borderId: opts.border === false ? 0 : 1,
          align: cell.align, wrap: String(cell.value).indexOf("\n") >= 0 });
      }
      return xfIds[key];
    }
    sheets.forEach(function (sh) {
      sh.rows.forEach(function (row) { row.cells.forEach(function (c) { c.xf = xfId(c); }); });
    });
    var stylesXml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
      '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">' +
      (formats.length ? '<numFmts count="' + formats.length + '">' + formats.map(function (f, i) {
        return '<numFmt numFmtId="' + (164 + i) + '" formatCode="' + escXml(f) + '"/>';
      }).join("") + "</numFmts>" : "") +
      '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font>' +
      '<font><b/><sz val="11"/><name val="Calibri"/></font></fonts>' +
      '<fills count="3"><fill><patternFill patternType="none"/></fill>' +
      '<fill><patternFill patternType="gray125"/></fill>' +
      '<fill><patternFill patternType="solid"><fgColor rgb="FFD9E2F3"/></patternFill></fill></fills>' +
      '<borders count="2"><border/><border>' +
      ["left", "right", "top", "bottom"].map(function (s) {
        return '<' + s + ' style="thin"><color rgb="FFB0B0B0"/></' + s + '>';
      }).join("") + "</border></borders>" +
      '<cellXfs count="' + xfList.length + '">' + xfList.map(function (x) {
        return '<xf numFmtId="' + x.numFmtId + '" fontId="' + x.fontId + '" fillId="' + x.fillId +
          '" borderId="' + x.borderId + '" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1">' +
          (x.align || x.wrap
            ? '<alignment' + (x.align ? ' horizontal="' + x.align + '"' : "") +
              (x.wrap ? ' wrapText="1"' : "") + "/>"
            : "") + "</xf>";
      }).join("") + "</cellXfs></styleSheet>";

    var sheetXmls = sheets.map(function (sh) {
      var maxCols = Math.max.apply(null, sh.rows.map(function (r) { return r.cells.length; }).concat([1]));
      var widths = [];
      for (var c = 0; c < maxCols; c++) {
        var w = 8;
        sh.rows.forEach(function (row) {
          if (row.cells[c]) w = Math.max(w, displayWidth(row.cells[c].value) + 2);
        });
        widths.push(Math.min(60, w));
      }
      var cols = "<cols>" + widths.map(function (w, i) {
        return '<col min="' + (i + 1) + '" max="' + (i + 1) + '" width="' + w + '" customWidth="1"/>';
      }).join("") + "</cols>";
      var view = opts.head === false || sh.single ? "" :
        '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>';
      var filter = opts.head === false || sh.single || !sh.rows.length ? "" :
        '<autoFilter ref="A1:' + colName(maxCols - 1) + sh.rows.length + '"/>';
      var rowsXml = sh.rows.map(function (row, ri) {
        if (row.blank) return '<row r="' + (ri + 1) + '"/>';
        return '<row r="' + (ri + 1) + '">' + row.cells.map(function (cell, ci) {
          var ref = colName(ci) + (ri + 1);
          if (cell.isNumber) {
            return '<c r="' + ref + '" s="' + cell.xf + '"><v>' + cell.value + "</v></c>";
          }
          return '<c r="' + ref + '" s="' + cell.xf + '" t="inlineStr"><is><t xml:space="preserve">' +
            escXml(cell.value) + "</t></is></c>";
        }).join("") + "</row>";
      }).join("");
      return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">' +
        view + cols + "<sheetData>" + rowsXml + "</sheetData>" + filter + "</worksheet>";
    });

    var workbookXml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
      '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" ' +
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>' +
      sheets.map(function (sh, i) {
        return '<sheet name="' + escXml(sh.name) + '" sheetId="' + (i + 1) + '" r:id="rId' + (i + 1) + '"/>';
      }).join("") + "</sheets></workbook>";
    var wbRels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' +
      sheets.map(function (sh, i) {
        return '<Relationship Id="rId' + (i + 1) + '" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet' + (i + 1) + '.xml"/>';
      }).join("") +
      '<Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>';
    var contentTypes = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
      '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">' +
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>' +
      '<Default Extension="xml" ContentType="application/xml"/>' +
      '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>' +
      '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>' +
      sheets.map(function (sh, i) {
        return '<Override PartName="/xl/worksheets/sheet' + (i + 1) + '.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>';
      }).join("") + "</Types>";
    var rels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' +
      '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>';
    var files = [
      { name: "[Content_Types].xml", data: contentTypes },
      { name: "_rels/.rels", data: rels },
      { name: "xl/workbook.xml", data: workbookXml },
      { name: "xl/_rels/workbook.xml.rels", data: wbRels },
      { name: "xl/styles.xml", data: stylesXml }
    ];
    sheetXmls.forEach(function (xml, i) {
      files.push({ name: "xl/worksheets/sheet" + (i + 1) + ".xml", data: xml });
    });
    return zipStore(files);
  }

  return {
    LIMITS: LIMITS, parseInline: parseInline, parseMarkdown: parseMarkdown,
    plainText: plainText, stats: stats, validate: validate,
    classifyCell: classifyCell, sheetName: sheetName, displayWidth: displayWidth,
    buildDocx: buildDocx, buildXlsx: buildXlsx, zipStore: zipStore, crc32: crc32
  };
});
