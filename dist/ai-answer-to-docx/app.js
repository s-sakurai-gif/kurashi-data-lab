/* No.5 ChatGPTの回答をWord・Excelにする: 画面。入力は端末の外へ送らない・保存しない。 */
(function () {
  "use strict";
  var C = window.AiDocCore;
  var $ = function (id) { return document.getElementById(id); };

  function track(mode) {
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push({ event: "kdl_tool_run", tool_id: "ai-answer-to-docx", mode: mode });
  }
  function opts() {
    return {
      font: $("a-font").value, paper: $("a-paper").value,
      border: $("a-border").checked, titleAsTitle: $("a-title").checked,
      sheets: document.querySelector('input[name="a-sheets"]:checked').value,
      numeric: $("a-num").checked, head: $("a-head").checked
    };
  }
  function runsToDom(runs, parent) {
    runs.forEach(function (r) {
      var node = document.createTextNode(r.text);
      var el = node;
      if (r.code) { var c = document.createElement("code"); c.appendChild(el); el = c; }
      if (r.strike) { var s = document.createElement("s"); s.appendChild(el); el = s; }
      if (r.italic) { var i2 = document.createElement("em"); i2.appendChild(el); el = i2; }
      if (r.bold) { var b = document.createElement("strong"); b.appendChild(el); el = b; }
      if (r.link) {
        var a = document.createElement("a");
        a.href = r.link; a.rel = "noopener noreferrer"; a.appendChild(el); el = a;
      }
      parent.appendChild(el);
    });
  }
  function blockToDom(b, parent) {
    var el, i;
    if (b.type === "heading") {
      el = document.createElement("h" + Math.min(6, b.level + 1));
      runsToDom(b.runs, el); parent.appendChild(el);
    } else if (b.type === "paragraph") {
      el = document.createElement("p"); runsToDom(b.runs, el); parent.appendChild(el);
    } else if (b.type === "hr") {
      parent.appendChild(document.createElement("hr"));
    } else if (b.type === "code") {
      el = document.createElement("pre");
      var code = document.createElement("code");
      code.textContent = b.text; el.appendChild(code); parent.appendChild(el);
    } else if (b.type === "quote") {
      el = document.createElement("blockquote");
      b.blocks.forEach(function (inner) { blockToDom(inner, el); });
      parent.appendChild(el);
    } else if (b.type === "list") {
      el = document.createElement(b.ordered ? "ol" : "ul");
      if (b.ordered && b.start !== 1) el.start = b.start;
      b.items.forEach(function (it) {
        var li = document.createElement("li");
        li.style.marginLeft = (it.level * 1.5) + "em";
        if (it.task !== null) li.appendChild(document.createTextNode(it.task ? "☑ " : "☐ "));
        runsToDom(it.runs, li); el.appendChild(li);
      });
      parent.appendChild(el);
    } else if (b.type === "table") {
      var wrap = document.createElement("div"); wrap.className = "twrap";
      var table = document.createElement("table");
      var thead = document.createElement("thead"), tr = document.createElement("tr");
      b.header.forEach(function (cell, ci) {
        var th = document.createElement("th");
        if (b.aligns[ci]) th.style.textAlign = b.aligns[ci];
        runsToDom(C.parseInline(cell), th); tr.appendChild(th);
      });
      thead.appendChild(tr); table.appendChild(thead);
      var tbody = document.createElement("tbody");
      b.rows.forEach(function (row) {
        var tr2 = document.createElement("tr");
        row.forEach(function (cell, ci) {
          var td = document.createElement("td");
          if (b.aligns[ci]) td.style.textAlign = b.aligns[ci];
          runsToDom(C.parseInline(cell), td); tr2.appendChild(td);
        });
        tbody.appendChild(tr2);
      });
      table.appendChild(tbody); wrap.appendChild(table); parent.appendChild(wrap);
    }
  }
  function refresh() {
    var src = $("a-in").value;
    $("a-count").textContent = src.length.toLocaleString("ja-JP") + " / 200,000字";
    var blocks = C.parseMarkdown(src);
    var st = C.stats(blocks);
    $("a-stat").textContent = "見出し " + st.headings + " 個・表 " + st.tables +
      " 個・箇条書き " + st.listItems + " 項目・コードブロック " + st.codeBlocks + " 個" +
      (st.tables === 0 ? "（表が見つからないため、Excelは使えません）" : "");
    $("a-xlsx").disabled = st.tables === 0;
    var prev = $("a-prev");
    prev.textContent = "";
    blocks.forEach(function (b) { blockToDom(b, prev); });
    return blocks;
  }
  function fileName(ext) {
    var d = new Date();
    function z(n) { return String(n).padStart(2, "0"); }
    return "ai-answer-" + d.getFullYear() + z(d.getMonth() + 1) + z(d.getDate()) + "." + ext;
  }
  function download(bytes, name, type) {
    var blob = new Blob([bytes], { type: type });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url; a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
  }
  function convert(kind) {
    var src = $("a-in").value;
    var blocks = C.parseMarkdown(src);
    var err = C.validate(src, blocks);
    $("a-err").textContent = err;
    if (err) return;
    if (kind === "docx") {
      download(C.buildDocx(blocks, opts()), fileName("docx"),
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document");
    } else if (kind === "xlsx") {
      var bytes = C.buildXlsx(blocks, opts());
      if (!bytes) { $("a-err").textContent = "表が見つからないため、Excelは使えません"; return; }
      download(bytes, fileName("xlsx"),
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet");
    }
    track(kind);
  }
  var SAMPLE = "# 会議メモ\n\n**決定事項**は次のとおりです。\n\n- 予算は *120万円* まで\n- 期限は `2027-01-31`\n  - 担当は営業部\n\n## 売上\n\n| 品名 | 数量 | 率 |\n|---|--:|--:|\n| りんご | 1,234 | 12.5% |\n| みかん | 007 | 3% |\n\n```\nprint(\"hello\")\n```\n";
  document.addEventListener("DOMContentLoaded", function () {
    $("a-in").addEventListener("input", refresh);
    $("a-sample").addEventListener("click", function () {
      $("a-in").value = SAMPLE; refresh(); track("sample");
    });
    $("a-clear").addEventListener("click", function () {
      $("a-in").value = ""; refresh();
    });
    $("a-file").addEventListener("change", function () {
      var f = $("a-file").files[0];
      if (!f) return;
      if (f.size > 1024 * 1024) { $("a-err").textContent = "ファイルは1MBまでです"; return; }
      if (!/\.(md|markdown|txt)$/i.test(f.name)) {
        $("a-err").textContent = ".md / .txt ファイルを選んでください"; return;
      }
      f.text().then(function (t) { $("a-in").value = t; refresh(); });
    });
    $("a-docx").addEventListener("click", function () { convert("docx"); });
    $("a-xlsx").addEventListener("click", function () { convert("xlsx"); });
    $("a-pdf").addEventListener("click", function () {
      var src = $("a-in").value;
      var err = C.validate(src, C.parseMarkdown(src));
      $("a-err").textContent = err;
      if (err) return;
      var paper = $("a-paper").value;
      var size = paper === "a4l" ? "A4 landscape" : paper === "letter" ? "letter portrait" : "A4 portrait";
      var style = document.createElement("style");
      style.id = "a-pagestyle";
      style.textContent = "@page{size:" + size + ";margin:15mm}";
      document.head.appendChild(style);
      $("a-err").textContent = "印刷画面で、送信先に「PDFに保存」を選んでください。";
      window.addEventListener("afterprint", function () { style.remove(); }, { once: true });
      track("pdf_print");
      window.print();
    });
    refresh();
  });
})();
