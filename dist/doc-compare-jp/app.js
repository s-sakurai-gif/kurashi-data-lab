/* 11番 文書の新旧比較: 画面。ファイル・文章は端末の外へ送らない。 */
(function () {
  "use strict";
  var C = window.DocCompareCore;
  var $ = function (id) { return document.getElementById(id); };
  var PDFJS_VER = "6.5.438";
  var state = { old: { text: null, kind: null, name: "" }, new: { text: null, kind: null, name: "" },
                result: null, worker: null, timer: null };

  function track(mode) {
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push({ event: "kdl_tool_run", tool_id: "doc-compare-jp", mode: mode });
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function err(msg) { $("err").textContent = msg; }

  async function inflate(bytes, method) {
    if (method === 0) return bytes;
    var stream = new Blob([bytes]).stream()
      .pipeThrough(new DecompressionStream("deflate-raw"));
    return new Uint8Array(await new Response(stream).arrayBuffer());
  }
  async function readDocx(file) {
    var buf = new Uint8Array(await file.arrayBuffer());
    var entries = C.zipEntries(buf);
    var entry = entries.filter(function (e) { return e.name === "word/document.xml"; })[0];
    if (!entry) throw new Error("open_failed");
    var xmlBytes = await inflate(buf.slice(entry.start, entry.start + entry.compSize), entry.method);
    return C.docxXmlToText(new TextDecoder().decode(xmlBytes));
  }
  async function readPdf(file) {
    var pdfjs = await import(new URL("vendor/pdfjs-" + PDFJS_VER + "/pdf.min.js", document.baseURI).href);
    pdfjs.GlobalWorkerOptions.workerSrc =
      new URL("vendor/pdfjs-" + PDFJS_VER + "/pdf.worker.min.js", document.baseURI).href;
    var data = new Uint8Array(await file.arrayBuffer());
    var doc = await pdfjs.getDocument({
      data: data,
      cMapUrl: "https://cdn.jsdelivr.net/npm/pdfjs-dist@" + PDFJS_VER + "/cmaps/",
      cMapPacked: true, isEvalSupported: false
    }).promise;
    if (doc.numPages > 100) throw new Error("too_large");
    var pages = [], totalChars = 0, rotated = 0, items = 0;
    for (var p = 1; p <= doc.numPages; p++) {
      var page = await doc.getPage(p);
      var tc = await page.getTextContent();
      var lines = [], cur = "";
      tc.items.forEach(function (it) {
        if (!("str" in it)) return;
        items++;
        if (it.transform && Math.abs(it.transform[1]) > Math.abs(it.transform[0])) rotated++;
        cur += it.str;
        if (it.hasEOL) { lines.push(cur); cur = ""; }
      });
      if (cur) lines.push(cur);
      totalChars += lines.join("").length;
      pages.push(lines.join("\n"));
    }
    if (totalChars < doc.numPages * 20) throw new Error("pdf_no_text");
    if (items && rotated / items > 0.3) {
      err("縦書きの可能性があります。文字の順序が崩れる場合があります。");
    }
    return pages.join("\n\n");
  }
  async function readFile(side, file) {
    var info = $(side + "Info");
    if (file.size > 20 * 1024 * 1024) {
      err("大きすぎます（ファイルは20MB・PDFは100ページ・文字は30万字まで）。");
      track("error_too_large"); return;
    }
    var ext = (file.name.split(".").pop() || "").toLowerCase();
    try {
      var text, kind;
      if (ext === "docx") { text = await readDocx(file); kind = "docx"; }
      else if (ext === "pdf") { text = await readPdf(file); kind = "pdf"; }
      else if (ext === "txt") {
        text = await file.text(); kind = "text";
        var bad = (text.match(/�/g) || []).length;
        if (text.length && bad / text.length > 0.01) throw new Error("encoding");
      } else {
        err("この形式には対応していません。.docxに保存し直してください（.doc・.xlsx・.pptx・画像は対象外です）。");
        track("error_unsupported"); return;
      }
      if (text.length > 300000) {
        err("大きすぎます（ファイルは20MB・PDFは100ページ・文字は30万字まで）。");
        track("error_too_large"); return;
      }
      state[side] = { text: text, kind: kind, name: file.name };
      info.textContent = file.name + "（" + Math.round(file.size / 1024) + "KB）を使います";
    } catch (e) {
      var code = e && e.message;
      if (code === "pdf_no_text") err("文字が取れませんでした（スキャン画像のPDFは未対応です）。");
      else if (code === "encoding") err("文字コードを読めませんでした（UTF-8のみ対応です）。");
      else if (code === "too_large") err("大きすぎます（ファイルは20MB・PDFは100ページ・文字は30万字まで）。");
      else err("開けませんでした（パスワード付き、または壊れている可能性があります）。");
      track("error_" + (code || "open_failed"));
    }
  }
  function sideText(side) {
    if (state[side].text !== null) return state[side];
    var t = $(side + "Text").value;
    return { text: t, kind: "text", name: "" };
  }
  function render(result) {
    state.result = result;
    var c = result.counts;
    var html = "";
    if (result.identical) {
      html += "<p><strong>違いは見つかりませんでした</strong>（設定により空白・全角半角などの違いを無視している場合があります）。</p>";
    } else {
      html += "<p><strong>追加 " + c.add + "か所 / 削除 " + c.del + "か所 / 変更 " + c.change +
        "か所。うち金額・日付・数量の変更 " + result.entityChangeCount + "件</strong></p>";
    }
    html += '<div id="entityList"><h3>金額・日付・数量の変更</h3>';
    if (!result.entities.length) {
      html += "<p>金額・日付・数量の変更は見つかりませんでした。</p>";
    } else {
      html += '<div class="twrap"><table><caption>金額・日付・数量の変更一覧</caption><thead><tr>' +
        "<th>種別</th><th>状態</th><th>旧</th><th>新</th><th>差</th><th>旧の前後</th><th>新の前後</th></tr></thead><tbody>";
      result.entities.forEach(function (e) {
        html += "<tr><td>" + esc(e.label) + "</td><td>" + esc(e.status) + "</td><td>" +
          esc(e.oldRaw) + "</td><td>" + esc(e.newRaw) + "</td><td>" +
          esc(e.diffText + (e.rate !== null ? "（" + (e.rate > 0 ? "+" : "") + e.rate + "%）" : "")) +
          "</td><td>" + esc(e.oldContext) + "</td><td>" + esc(e.newContext) + "</td></tr>";
      });
      html += "</tbody></table></div>";
    }
    html += "</div>";
    html += '<div class="t-btns"><button type="button" id="saveCsv">変更一覧をCSVで保存</button>' +
      '<button type="button" id="printList">印刷（変更一覧だけ）</button></div>';
    html += "<h3>全文の違い</h3><div class=\"t-diff\">" +
      '<div class="t-col" id="oldCol"><h4>旧版</h4>' + diffHtml(result, "old") + "</div>" +
      '<div class="t-col" id="newCol"><h4>新版</h4>' + diffHtml(result, "new") + "</div></div>";
    $("r").innerHTML = html;
    $("saveCsv").addEventListener("click", function () {
      var d = new Date();
      function z(n) { return String(n).padStart(2, "0"); }
      var name = "doc-compare_" + d.getFullYear() + z(d.getMonth() + 1) + z(d.getDate()) +
        "-" + z(d.getHours()) + z(d.getMinutes()) + ".csv";
      var blob = new Blob([C.toCsv(result)], { type: "text/csv;charset=utf-8" });
      var a = document.createElement("a");
      a.href = URL.createObjectURL(blob); a.download = name;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
      track("save_csv");
    });
    $("printList").addEventListener("click", function () {
      document.body.classList.add("print-list");
      window.addEventListener("afterprint", function () {
        document.body.classList.remove("print-list");
      }, { once: true });
      track("save_print");
      window.print();
    });
    var oc = $("oldCol"), nc = $("newCol"), syncing = false;
    [oc, nc].forEach(function (col, idx) {
      col.addEventListener("scroll", function () {
        if (syncing) return;
        syncing = true;
        (idx === 0 ? nc : oc).scrollTop = col.scrollTop;
        syncing = false;
      });
    });
  }
  function diffHtml(result, side) {
    return result.paragraphs.map(function (p) {
      if (p.kind === "same") return "<p>" + esc(p[side]) + "</p>";
      if (p.kind === "add") return side === "new" ? '<p class="t-add">' + esc(p.new) + "</p>" : "<p></p>";
      if (p.kind === "del") return side === "old" ? '<p class="t-del">' + esc(p.old) + "</p>" : "<p></p>";
      var tokens = side === "old" ? p.oldTokens : p.newTokens;
      var html = p.tokenOps.map(function (op) {
        if (side === "old") {
          if (op.kind === "add") return "";
          var t = esc(tokens[op.a]);
          return op.kind === "del" ? "<del>" + t + "</del>" : t;
        }
        if (op.kind === "del") return "";
        var t2 = esc(tokens[op.b]);
        return op.kind === "add" ? "<ins>" + t2 + "</ins>" : t2;
      }).join("");
      return "<p>" + html + "</p>";
    }).join("");
  }
  function run() {
    err("");
    var oldS = sideText("old"), newS = sideText("new");
    if (!oldS.text.trim() || !newS.text.trim()) {
      err("旧版と新版の両方を入れてください。"); track("error_empty"); return;
    }
    if (oldS.text.length > 300000 || newS.text.length > 300000) {
      err("大きすぎます（ファイルは20MB・PDFは100ページ・文字は30万字まで）。");
      track("error_too_large"); return;
    }
    var opts = {
      space: $("optSpace").checked, width: $("optWidth").checked,
      pageNo: $("optPageNo").checked,
      oldPdf: oldS.kind === "pdf", newPdf: newS.kind === "pdf"
    };
    var mode = oldS.kind === newS.kind ? oldS.kind + "+" + newS.kind : "mixed";
    $("progWrap").hidden = false;
    $("progText").textContent = "比較中…";
    function done(result) {
      $("progWrap").hidden = true;
      render(result);
      track(mode);
    }
    if (window.Worker) {
      if (state.worker) state.worker.terminate();
      state.worker = new Worker("worker.js");
      state.timer = setTimeout(function () {
        state.worker.terminate(); state.worker = null;
        $("progWrap").hidden = true;
        err("時間内に終わりませんでした。文書が大きすぎるか、違いが多すぎます。章ごとに分けて試してください。");
        track("error_timeout");
      }, 20000);
      state.worker.onmessage = function (e) {
        clearTimeout(state.timer);
        if (e.data.ok) done(e.data.result);
        else { $("progWrap").hidden = true; err("比較に失敗しました。"); }
      };
      state.worker.onerror = function () {
        clearTimeout(state.timer);
        done(C.compare(oldS.text, newS.text, opts));
      };
      state.worker.postMessage({ oldText: oldS.text, newText: newS.text, opts: opts });
    } else {
      done(C.compare(oldS.text, newS.text, opts));
    }
  }
  document.addEventListener("DOMContentLoaded", function () {
    ["old", "new"].forEach(function (side) {
      $(side + "File").addEventListener("change", function () {
        var f = $(side + "File").files[0];
        if (f) readFile(side, f);
      });
    });
    $("sample").addEventListener("click", function () {
      state.old = { text: null, kind: null, name: "" };
      state.new = { text: null, kind: null, name: "" };
      $("oldInfo").textContent = ""; $("newInfo").textContent = "";
      $("oldText").value = "第3条 報酬は月額100,000円とし、令和6年4月1日から支払う。解約は30日前までに申し出る。";
      $("newText").value = "第3条 報酬は月額120,000円とし、令和7年4月1日から支払う。解約は60日前までに申し出る。";
    });
    $("clear").addEventListener("click", function () {
      state.old = { text: null, kind: null, name: "" };
      state.new = { text: null, kind: null, name: "" };
      $("oldText").value = ""; $("newText").value = "";
      $("oldInfo").textContent = ""; $("newInfo").textContent = "";
      $("r").innerHTML = ""; err("");
    });
    $("run").addEventListener("click", run);
    $("cancel").addEventListener("click", function () {
      if (state.worker) { state.worker.terminate(); state.worker = null; }
      clearTimeout(state.timer);
      $("progWrap").hidden = true;
      err("比較を中止しました。");
    });
  });
})();
