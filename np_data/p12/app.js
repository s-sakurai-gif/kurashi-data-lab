"use strict";
/* No.12 画面側。文章はこの端末の中だけで処理し、送信・保存しない。
   書体は端末の明朝体を使う（Webフォントは読み込まない縮小実装）。 */
(function () {
  var C = window.GenkouCore;
  var $ = function (id) { return document.getElementById(id); };
  var FONT = '"Hiragino Mincho ProN","Yu Mincho","Noto Serif JP","MS Mincho",serif';
  var pageIdx = 0, current = null;

  function opts() {
    return {
      per: $("format").value === "200" ? 10 : 20,
      indent: $("indent").checked,
      digits: $("digits").value,
      lower: $("lower").checked,
      head: $("head").value === "sakubun",
      title: $("title").value, name: $("name").value
    };
  }
  function drawPage(canvas, lines, o, pageNo, pageCount) {
    var paper = $("paper").value;
    var g = C.geometry(paper, o.per);
    canvas.width = g.pxW; canvas.height = g.pxH;
    var ctx = canvas.getContext("2d");
    var mm = g.pxW / g.paperWmm;
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, g.pxW, g.pxH);
    var cell = g.cellMm * mm;
    var gridRight = g.gridRightMm * mm, gridTop = g.gridTopMm * mm;
    var gridLeft = gridRight - 20 * cell;
    if ($("grid").checked) {
      ctx.strokeStyle = $("line").value;
      ctx.lineWidth = 0.25 * mm;
      ctx.beginPath();
      for (var col = 0; col <= 20; col++) {
        var x = gridLeft + col * cell;
        ctx.moveTo(x, gridTop); ctx.lineTo(x, gridTop + o.per * cell);
      }
      for (var row = 0; row <= o.per; row++) {
        var y = gridTop + row * cell;
        ctx.moveTo(gridLeft, y); ctx.lineTo(gridRight, y);
      }
      ctx.stroke();
      ctx.lineWidth = 0.5 * mm;
      ctx.strokeRect(gridLeft, gridTop, 20 * cell, o.per * cell);
    }
    var f = 0.78 * cell;
    ctx.fillStyle = "#000000";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    function glyph(ch, x, y, size) {
      ctx.font = size + "px " + FONT;
      if (C.ROT.indexOf(ch) >= 0) {
        ctx.save(); ctx.translate(x, y); ctx.rotate(Math.PI / 2);
        ctx.fillText(ch, 0, 0); ctx.restore();
      } else if ("、。，．".indexOf(ch) >= 0) {
        ctx.fillText(ch, x + 0.55 * size, y - 0.55 * size);
      } else if (C.SMALL.indexOf(ch) >= 0) {
        ctx.fillText(ch, x + 0.12 * size, y - 0.12 * size);
      } else {
        ctx.fillText(ch, x, y);
      }
    }
    (lines || []).forEach(function (line, col) {
      line.forEach(function (cellObj, row) {
        var x = gridRight - (col + 0.5) * cell;
        var y = gridTop + (row + 0.5) * cell;
        if (cellObj.ch) {
          if (Array.from(cellObj.ch).length === 2) {
            // 1マスに2字（縦中横・小文字2字）: 横に並べる
            ctx.font = (f * 0.62) + "px " + FONT;
            ctx.fillText(cellObj.ch, x, y);
          } else if (cellObj.hung && $("kinsoku").value === "join") {
            glyph(cellObj.ch, x, y - 0.14 * f, f);
          } else {
            glyph(cellObj.ch, x, y, f);
          }
        }
        if (cellObj.hung) {
          if ($("kinsoku").value === "join") {
            glyph(cellObj.hung, x + 0.30 * cell, y + 0.30 * cell, f * 0.6);
          } else {
            glyph(cellObj.hung, x, y + cell, f);
          }
        }
      });
    });
    ctx.font = (3.5 * mm) + "px " + FONT;
    ctx.textAlign = "right";
    ctx.fillText(pageNo + "/" + pageCount, g.pxW - 10 * mm, g.pxH - 8 * mm);
    return g;
  }

  function render() {
    var o = opts();
    current = C.layout($("src").value, o);
    if (pageIdx >= current.pageCount) pageIdx = current.pageCount - 1;
    if (pageIdx < 0) pageIdx = 0;
    drawPage($("pv"), current.pages[pageIdx], o, pageIdx + 1, current.pageCount);
    $("pageInfo").textContent = (pageIdx + 1) + " / " + current.pageCount;
    $("count").textContent = "字数: " + current.charCount + "字 / " + current.pageCount + "枚";
    var warns = current.warnings.slice();
    if (!$("src").value.trim()) warns.unshift("文章を入れてください（空の原稿用紙を表示しています）。");
    $("warn").textContent = warns.join(" ");
  }
  var timer = null;
  function schedule() { clearTimeout(timer); timer = setTimeout(render, 150); }
  ["src", "title", "name", "format", "indent", "head", "kinsoku", "digits",
   "lower", "paper", "line", "grid"].forEach(function (id) {
    $(id).addEventListener("input", schedule);
    $(id).addEventListener("change", schedule);
  });
  $("example").addEventListener("click", function () {
    $("src").value = "吾輩は猫である。名前はまだ無い。どこで生れたかとんと見当がつかぬ。";
    render();
  });
  $("prev").addEventListener("click", function () { pageIdx--; render(); });
  $("next").addEventListener("click", function () { pageIdx++; render(); });

  function download(bytes, name, type) {
    var url = URL.createObjectURL(new Blob([bytes], { type: type }));
    var a = document.createElement("a");
    a.href = url; a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
  }
  function canvasBytes(canvas, type, quality) {
    return new Promise(function (resolve, reject) {
      canvas.toBlob(function (blob) {
        if (!blob) { reject(new Error("blob")); return; }
        blob.arrayBuffer().then(function (buf) { resolve(new Uint8Array(buf)); }, reject);
      }, type, quality);
    });
  }
  $("savePng").addEventListener("click", function () {
    var canvas = document.createElement("canvas");
    drawPage(canvas, current.pages[pageIdx], opts(), pageIdx + 1, current.pageCount);
    canvasBytes(canvas, "image/png").then(function (bytes) {
      download(C.addPhys(bytes, 300), "genkou_p" + (pageIdx + 1) + ".png", "image/png");
    }).catch(function () {
      $("warn").textContent = "画像を作れませんでした。用紙をA4にして試してください。";
    });
  });
  $("savePdf").addEventListener("click", function () {
    var o = opts(), pages = [];
    var chain = Promise.resolve();
    current.pages.forEach(function (lines, i) {
      chain = chain.then(function () {
        var canvas = document.createElement("canvas");
        var g = drawPage(canvas, lines, o, i + 1, current.pageCount);
        return canvasBytes(canvas, "image/jpeg", 0.92).then(function (jpeg) {
          pages.push({ jpeg: jpeg, pxW: g.pxW, pxH: g.pxH, ptW: g.ptW, ptH: g.ptH });
        });
      });
    });
    chain.then(function () {
      var d = new Date();
      var stamp = d.getFullYear() + String(d.getMonth() + 1).padStart(2, "0") +
        String(d.getDate()).padStart(2, "0");
      download(C.makePdf(pages), "genkou_" + stamp + ".pdf", "application/pdf");
    }).catch(function () {
      $("warn").textContent = "PDFを作れませんでした。用紙をA4にして試してください。";
    });
  });
  render();
})();
