"use strict";
(function () {
  var L = window.BeadLib;
  var $ = function (id) { return document.getElementById(id); };
  var STANDARD = JSON.parse($("paletteData").textContent);
  var custom = [], img = null, result = null, paletteUsed = STANDARD, mode = "symbol";
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  try {
    var saved = JSON.parse(localStorage.getItem("kdl-bead-palette-v1") || "[]");
    if (Array.isArray(saved)) custom = saved.filter(function (p) { return p && p.name && L.hexToRgb(p.hex); });
  } catch (e) { $("paletteNote").textContent = "手持ち色を保存できないため、ページを閉じると消えます。"; }
  function saveCustom() {
    try { localStorage.setItem("kdl-bead-palette-v1", JSON.stringify(custom)); }
    catch (e) { $("paletteNote").textContent = "手持ち色を保存できないため、ページを閉じると消えます。"; }
  }
  function renderCustom() {
    $("customList").innerHTML = custom.map(function (p, i) {
      return '<li><span class="bd-sw" style="background:' + esc(p.hex) + '"></span>' + esc(p.name) +
        " " + esc(p.hex) + ' <button type="button" data-del="' + i + '">削除</button></li>';
    }).join("") || "<li>まだ登録がありません。</li>";
    Array.prototype.forEach.call(document.querySelectorAll("[data-del]"), function (b) {
      b.addEventListener("click", function () {
        custom.splice(Number(b.getAttribute("data-del")), 1); saveCustom(); renderCustom();
      });
    });
  }
  renderCustom();
  $("addColor").addEventListener("click", function () {
    var hex = $("customHex").value, name = $("customName").value.trim().slice(0, 12) || hex;
    if (!L.hexToRgb(hex)) { $("err").textContent = "色は #rrggbb の形式で入れてください。"; return; }
    if (custom.length >= 60) { $("err").textContent = "手持ち色は60件までです。"; return; }
    if (custom.some(function (p) { return p.hex.toLowerCase() === hex.toLowerCase(); })) {
      $("err").textContent = "同じ色がすでに登録されています。"; return;
    }
    custom.push({ id: "c" + Date.now(), name: name, hex: hex.toLowerCase() });
    saveCustom(); renderCustom(); $("err").textContent = "";
  });
  $("preset").addEventListener("change", function () {
    var v = $("preset").value;
    if (v !== "free") { var n = Number(v); $("cols").value = n; $("rows").value = n; }
  });
  $("img").addEventListener("change", function (e) {
    var file = e.target.files[0];
    if (!file) return;
    if (file.size > 20 * 1024 * 1024) { $("err").textContent = "画像は20MBまでです。"; return; }
    var url = URL.createObjectURL(file), image = new Image();
    image.onload = function () {
      img = image;
      var pv = $("preview"); pv.src = url; pv.hidden = false;
      $("err").textContent = "";
    };
    image.onerror = function () { $("err").textContent = "読み込めませんでした。JPEG・PNG・WebPの画像を選んでください。"; };
    image.src = url;
  });
  function cellsFromImage(cols, rows, fit) {
    var c = document.createElement("canvas"); c.width = cols; c.height = rows;
    var ctx = c.getContext("2d", { willReadFrequently: true });
    ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high";
    var iw = img.naturalWidth, ih = img.naturalHeight, scale, dw, dh, dx, dy;
    if (fit === "cover") {
      scale = Math.max(cols / iw, rows / ih);
    } else {
      scale = Math.min(cols / iw, rows / ih);
    }
    dw = iw * scale; dh = ih * scale; dx = (cols - dw) / 2; dy = (rows - dh) / 2;
    ctx.clearRect(0, 0, cols, rows);
    ctx.drawImage(img, dx, dy, dw, dh);
    var d = ctx.getImageData(0, 0, cols, rows).data, cells = [];
    for (var i = 0; i < d.length; i += 4) cells.push({ r: d[i], g: d[i + 1], b: d[i + 2], a: d[i + 3] });
    return cells;
  }
  $("run").addEventListener("click", function () {
    var err = $("err"); err.textContent = "";
    if (!img) { err.textContent = "画像を選んでください。"; return; }
    var cols = Number($("cols").value), rows = Number($("rows").value),
      maxColors = Number($("maxColors").value), spare = Number($("spare").value);
    if (!Number.isInteger(cols) || cols < 5 || cols > 100 ||
        !Number.isInteger(rows) || rows < 5 || rows > 100) {
      err.textContent = "盤の大きさは5〜100の整数で入れてください。"; return; }
    if (!Number.isInteger(maxColors) || maxColors < 2 || maxColors > 40) {
      err.textContent = "使う色数は2〜40の整数で入れてください。"; return; }
    if (!Number.isInteger(spare) || spare < 0 || spare > 50) {
      err.textContent = "予備の割合は0〜50の整数で入れてください。"; return; }
    var useCustom = document.querySelector('input[name="paletteMode"]:checked').value === "custom";
    paletteUsed = useCustom ? custom : STANDARD;
    if (useCustom && !custom.length) { err.textContent = "手持ちの色が登録されていません。"; return; }
    var fit = document.querySelector('input[name="fit"]:checked').value;
    var cells = cellsFromImage(cols, rows, fit);
    result = L.assignCells(cells, paletteUsed, maxColors);
    result.cols = cols; result.rows = rows; result.spare = spare;
    if (!result.used.length) { err.textContent = "ビーズを置く部分がありません。透明でない画像を選んでください。"; result = null; return; }
    try { window.dataLayer = window.dataLayer || [];
      window.dataLayer.push({ event: "tool_run", tool_slug: "bead-pattern-maker",
        mode: useCustom ? "custom_palette" : "standard" }); } catch (e) {}
    var warn = useCustom && custom.length < 4 ? "色が少ないため再現度が下がります。" : "";
    $("r").innerHTML = "<p>使われた色は" + result.used.length + "色、ビーズ合計" +
      result.used.reduce(function (a, u) { return a + u.count; }, 0) + "個、背景" +
      result.background + "マスです。" + warn + "</p>" +
      '<p>表示: <button type="button" data-mode="symbol">記号</button> ' +
      '<button type="button" data-mode="number">番号</button> ' +
      '<button type="button" data-mode="color">色のみ</button></p>' +
      '<canvas id="pattern" aria-label="図案のプレビュー"></canvas>' +
      "<p>画面の色と実物のビーズの色は異なります。購入前に実物の色見本で確認してください。</p>" +
      countTable() +
      '<p><button type="button" id="savePng">PNGで保存</button> ' +
      '<button type="button" id="savePdf">PDFで保存（図案＋個数表）</button> ' +
      '<button type="button" id="saveCsv">個数表をCSVで保存</button> ' +
      '<button type="button" id="printBtn">印刷</button></p>';
    drawPattern($("pattern"), 0, 0, cols, rows, 18);
    Array.prototype.forEach.call(document.querySelectorAll("[data-mode]"), function (b) {
      b.addEventListener("click", function () {
        mode = b.getAttribute("data-mode"); drawPattern($("pattern"), 0, 0, cols, rows, 18);
      });
    });
    $("savePng").addEventListener("click", savePng);
    $("savePdf").addEventListener("click", savePdf);
    $("saveCsv").addEventListener("click", function () {
      download(new Blob([L.buildCsv(result.used, paletteUsed, result.spare)],
        { type: "text/csv" }), "bead-counts.csv", "csv");
    });
    $("printBtn").addEventListener("click", function () { window.print(); });
  });
  function countTable() {
    var total = 0, totalSpare = 0;
    var rows = result.used.map(function (u, i) {
      var p = paletteUsed[u.paletteIndex], sp = L.withSpare(u.count, result.spare);
      total += u.count; totalSpare += sp;
      return "<tr><td>" + u.symbol + "（" + (i + 1) + '）</td><td><span class="bd-sw" style="background:' +
        esc(p.hex) + '"></span>' + esc(p.name) + "</td><td>" + esc(p.hex) + "</td><td>" + u.count +
        "</td><td>" + sp + "</td></tr>";
    }).join("");
    return '<div class="twrap"><table><thead><tr><th>記号（番号）</th><th>色名</th><th>HEX</th>' +
      "<th>個数</th><th>予備込み個数</th></tr></thead><tbody>" + rows +
      "<tr><th>合計</th><td></td><td></td><td>" + total + "</td><td>" + totalSpare +
      "</td></tr></tbody></table></div>";
  }
  function symbolOf(pi) {
    var u = result.used.filter(function (x) { return x.paletteIndex === pi; })[0];
    return u ? u.symbol : "";
  }
  function numberOf(pi) {
    for (var i = 0; i < result.used.length; i++) if (result.used[i].paletteIndex === pi) return i + 1;
    return "";
  }
  function drawPattern(canvas, x0, y0, w, h, cell) {
    canvas.width = w * cell; canvas.height = h * cell;
    var ctx = canvas.getContext("2d");
    ctx.fillStyle = "#ffffff"; ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = Math.max(9, cell * 0.55) + "px sans-serif";
    for (var y = 0; y < h; y++) for (var x = 0; x < w; x++) {
      var pi = result.grid[(y0 + y) * result.cols + (x0 + x)];
      if (pi < 0) continue;
      ctx.fillStyle = paletteUsed[pi].hex;
      ctx.beginPath();
      ctx.arc(x * cell + cell / 2, y * cell + cell / 2, cell * 0.44, 0, Math.PI * 2);
      ctx.fill();
      if (mode !== "color" && cell >= 12) {
        var rgb = L.hexToRgb(paletteUsed[pi].hex);
        var lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2];
        ctx.fillStyle = lum > 150 ? "#222" : "#fff";
        ctx.fillText(mode === "number" ? String(numberOf(pi)) : symbolOf(pi),
          x * cell + cell / 2, y * cell + cell / 2);
      }
    }
    ctx.strokeStyle = "#cccccc"; ctx.lineWidth = 1;
    for (var gx = 0; gx <= w; gx++) {
      ctx.strokeStyle = (x0 + gx) % 5 === 0 ? "#888888" : "#dddddd";
      ctx.beginPath(); ctx.moveTo(gx * cell + .5, 0); ctx.lineTo(gx * cell + .5, canvas.height); ctx.stroke();
    }
    for (var gy = 0; gy <= h; gy++) {
      ctx.strokeStyle = (y0 + gy) % 5 === 0 ? "#888888" : "#dddddd";
      ctx.beginPath(); ctx.moveTo(0, gy * cell + .5); ctx.lineTo(canvas.width, gy * cell + .5); ctx.stroke();
    }
  }
  function download(blob, name, format) {
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
    try { window.dataLayer.push({ event: "tool_output", tool_slug: "bead-pattern-maker", format: format }); } catch (e) {}
  }
  function savePng() {
    var c = document.createElement("canvas");
    drawPattern(c, 0, 0, result.cols, result.rows, 24);
    c.toBlob(function (b) { if (b) download(b, "bead-pattern.png", "png"); }, "image/png");
  }
  function canvasJpeg(canvas) {
    return new Promise(function (res) {
      canvas.toBlob(function (b) { b.arrayBuffer().then(function (buf) { res(new Uint8Array(buf)); }); },
        "image/jpeg", 0.92);
    });
  }
  function savePdf() {
    var pageW = 595.28, pageH = 841.89, jobs = [];
    var chunksX = Math.ceil(result.cols / 50), chunksY = Math.ceil(result.rows / 50);
    var totalPages = chunksX * chunksY;
    for (var cy = 0; cy < chunksY; cy++) for (var cx = 0; cx < chunksX; cx++) {
      (function (cx, cy) {
        jobs.push(function () {
          var w = Math.min(50, result.cols - cx * 50), h = Math.min(50, result.rows - cy * 50);
          var c = document.createElement("canvas"); c.width = 1654; c.height = 2339;
          var ctx = c.getContext("2d");
          ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, c.width, c.height);
          ctx.fillStyle = "#222"; ctx.font = "44px sans-serif";
          ctx.fillText("図案 " + (cy * chunksX + cx + 1) + "/" + totalPages +
            "（左から" + (cx * 50 + 1) + "列目、上から" + (cy * 50 + 1) + "行目）", 70, 80);
          var cell = Math.floor(Math.min((c.width - 140) / w, (c.height - 220) / h));
          var tmp = document.createElement("canvas");
          drawPattern(tmp, cx * 50, cy * 50, w, h, cell);
          ctx.drawImage(tmp, 70, 120);
          return canvasJpeg(c).then(function (jpeg) {
            return { jpeg: jpeg, imgW: c.width, imgH: c.height, pageW: pageW, pageH: pageH };
          });
        });
      })(cx, cy);
    }
    jobs.push(function () {
      var c = document.createElement("canvas"); c.width = 1654; c.height = 2339;
      var ctx = c.getContext("2d");
      ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, c.width, c.height);
      ctx.fillStyle = "#222"; ctx.font = "bold 52px sans-serif";
      ctx.fillText("色ごとの必要個数", 90, 110);
      ctx.font = "40px sans-serif";
      var y = 200;
      result.used.forEach(function (u, i) {
        var p = paletteUsed[u.paletteIndex];
        ctx.fillStyle = p.hex; ctx.fillRect(90, y - 36, 56, 44);
        ctx.strokeStyle = "#888"; ctx.strokeRect(90, y - 36, 56, 44);
        ctx.fillStyle = "#222";
        ctx.fillText(u.symbol + "（" + (i + 1) + "） " + p.name + " " + p.hex + "  " +
          u.count + "個（予備込み " + L.withSpare(u.count, result.spare) + "個）", 180, y);
        y += 64;
      });
      ctx.fillText("合計 " + result.used.reduce(function (a, u) { return a + u.count; }, 0) + "個", 90, y + 30);
      return canvasJpeg(c).then(function (jpeg) {
        return { jpeg: jpeg, imgW: c.width, imgH: c.height, pageW: pageW, pageH: pageH };
      });
    });
    var pages = [];
    (function next(i) {
      if (i >= jobs.length) {
        download(new Blob([L.makePdf(pages)], { type: "application/pdf" }), "bead-pattern.pdf", "pdf");
        return;
      }
      jobs[i]().then(function (p) { pages.push(p); next(i + 1); })
        .catch(function () { $("err").textContent = "PDFの作成に失敗しました。印刷ボタンからPDF保存をお試しください。"; });
    })(0);
  }
})();
