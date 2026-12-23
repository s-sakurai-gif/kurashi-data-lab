"use strict";
/* No.14 画面側。写真はこの端末の中だけで処理し、送信・保存しない。
   カメラ・マイク・位置情報は使わない。背景は四隅の色に近い部分を置き換える簡易方式。 */
(function () {
  var C = window.IdPhotoCore;
  var $ = function (id) { return document.getElementById(id); };
  var img = null;          // 作業用 canvas（長辺2400pxまで）
  var processed = null;    // 背景置換後の canvas
  var bgSample = [255, 255, 255];

  function hexToRgb(hex) {
    return [parseInt(hex.slice(1, 3), 16), parseInt(hex.slice(3, 5), 16),
            parseInt(hex.slice(5, 7), 16)];
  }
  function bgColor() {
    var sel = document.querySelector('input[name="bg"]:checked').value;
    return hexToRgb(sel === "custom" ? $("bgc").value : sel);
  }
  function sizeMm() {
    return { W: Number($("wmm").value), H: Number($("hmm").value) };
  }
  function guides() {
    return {
      yTop: Number($("yTop").value) / 100 * img.height,
      yChin: Number($("yChin").value) / 100 * img.height,
      cx: Number($("cx").value) / 100 * img.width
    };
  }
  function sampleCorners(canvas) {
    var ctx = canvas.getContext("2d");
    var pts = [[0, 0], [canvas.width - 8, 0], [0, canvas.height - 8],
               [canvas.width - 8, canvas.height - 8]];
    var sum = [0, 0, 0], n = 0;
    pts.forEach(function (p) {
      var d = ctx.getImageData(Math.max(0, p[0]), Math.max(0, p[1]), 8, 8).data;
      for (var i = 0; i < d.length; i += 4) {
        sum[0] += d[i]; sum[1] += d[i + 1]; sum[2] += d[i + 2]; n++;
      }
    });
    return sum.map(function (v) { return Math.round(v / n); });
  }
  function processBg() {
    if (!img) return;
    var tol = Number($("tol").value) / 100 + Number($("edge").value) * 0.01;
    var feather = 0.08, bg = bgColor();
    var src = img.getContext("2d").getImageData(0, 0, img.width, img.height);
    var out = new ImageData(img.width, img.height);
    var s = src.data, o = out.data;
    for (var i = 0; i < s.length; i += 4) {
      var dist = C.colorDist([s[i], s[i + 1], s[i + 2]], bgSample);
      var a = C.keyAlpha(dist, tol, feather);
      var rgb = C.compose([s[i], s[i + 1], s[i + 2]], bg, a);
      o[i] = rgb[0]; o[i + 1] = rgb[1]; o[i + 2] = rgb[2]; o[i + 3] = 255;
    }
    processed = document.createElement("canvas");
    processed.width = img.width; processed.height = img.height;
    processed.getContext("2d").putImageData(out, 0, 0);
  }
  function cropRect() {
    var g = guides(), s = sizeMm();
    return C.computeCrop({ yTop: g.yTop, yChin: g.yChin, cx: g.cx,
      W: s.W, H: s.H, headRatio: Number($("headRatio").value),
      imgW: img.width, imgH: img.height });
  }
  function drawPhoto(canvas, dpi) {
    var s = sizeMm();
    canvas.width = C.pxFromMm(s.W, dpi);
    canvas.height = C.pxFromMm(s.H, dpi);
    var ctx = canvas.getContext("2d");
    var bg = bgColor();
    ctx.fillStyle = "rgb(" + bg.join(",") + ")";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    var c = cropRect();
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(processed, c.left, c.top, c.Wc, c.Hc,
                  0, 0, canvas.width, canvas.height);
    return c;
  }
  function render() {
    if (!img) return;
    processBg();
    // 元写真＋ガイド線
    var pv = $("pvOrig");
    pv.width = img.width; pv.height = img.height;
    var ctx = pv.getContext("2d");
    ctx.drawImage(img, 0, 0);
    var g = guides(), c = cropRect();
    ctx.strokeStyle = "#b12704"; ctx.lineWidth = Math.max(2, img.width / 300);
    ctx.setLineDash([10, 6]);
    ctx.strokeRect(c.left, c.top, c.Wc, c.Hc);
    ctx.setLineDash([]);
    ctx.strokeStyle = "#007185";
    [[g.yTop, "頭のてっぺん"], [g.yChin, "あご"]].forEach(function (pair) {
      ctx.beginPath(); ctx.moveTo(0, pair[0]); ctx.lineTo(img.width, pair[0]); ctx.stroke();
      ctx.fillStyle = "#007185";
      ctx.font = Math.max(14, img.width / 28) + "px sans-serif";
      ctx.fillText(pair[1], 8, pair[0] - 6);
    });
    ctx.strokeStyle = "#067d62";
    ctx.beginPath(); ctx.moveTo(g.cx, 0); ctx.lineTo(g.cx, img.height); ctx.stroke();
    // 仕上がり
    drawPhoto($("pvOut"), Number($("dpi").value));
    var s = sizeMm(), dpi = Number($("dpi").value);
    $("outInfo").textContent = "仕上がり: " + C.pxFromMm(s.W, dpi) + "×" +
      C.pxFromMm(s.H, dpi) + "px（" + dpi + "dpi）";
    var sheet = sheetSpec();
    $("sheetInfo").textContent = sheet.count
      ? sheet.count + "枚並びます（" + (sheet.orientation === "landscape" ? "横置き" : "縦置き") + "）"
      : "この用紙には入りません";
    var warns = [];
    if (c.overflowRatio > 0.10) {
      warns.push("写真の余白が足りません。もう少し引いて撮った写真で試してください。");
    }
    if (Math.min(img.width, img.height) < 600) {
      warns.push("解像度が低く、仕上がりが粗くなることがあります。");
    }
    $("warn").textContent = warns.join(" ");
  }
  function sheetSpec() {
    var parts = $("sheet").value.split("x").map(Number);
    var s = sizeMm();
    return C.computeSheet(parts[0], parts[1], s.W, s.H);
  }
  function download(bytes, name) {
    var url = URL.createObjectURL(new Blob([bytes], { type: "image/png" }));
    var a = document.createElement("a");
    a.href = url; a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
  }
  function savePng(canvas, name, dpi) {
    canvas.toBlob(function (blob) {
      if (!blob) { $("err").textContent = "画像を作れませんでした。"; return; }
      blob.arrayBuffer().then(function (buf) {
        download(C.addPhys(new Uint8Array(buf), dpi), name);
      });
    }, "image/png");
  }

  $("photo").addEventListener("change", function () {
    var file = this.files && this.files[0];
    if (!file) return;
    $("err").textContent = "";
    if (file.size > 20 * 1024 * 1024) {
      $("err").textContent = "ファイルが大きすぎます（20MBまで）。"; return;
    }
    var url = URL.createObjectURL(file);
    var image = new Image();
    image.onload = function () {
      URL.revokeObjectURL(url);
      if (image.naturalWidth * image.naturalHeight > 40000000) {
        $("err").textContent = "画像の画素数が大きすぎます。"; return;
      }
      var scale = Math.min(1, 2400 / Math.max(image.naturalWidth, image.naturalHeight));
      img = document.createElement("canvas");
      img.width = Math.round(image.naturalWidth * scale);
      img.height = Math.round(image.naturalHeight * scale);
      var ctx = img.getContext("2d");
      ctx.imageSmoothingEnabled = true;
      ctx.imageSmoothingQuality = "high";
      ctx.drawImage(image, 0, 0, img.width, img.height);
      bgSample = sampleCorners(img);
      $("bgSampleInfo").textContent = "写真の四隅から読み取った背景色: rgb(" +
        bgSample.join(", ") + ")。この色に近い部分を置き換えます。";
      render();
    };
    image.onerror = function () {
      URL.revokeObjectURL(url);
      $("err").textContent = "画像を開けませんでした。JPEG・PNG・WebPの写真を選んでください。";
    };
    image.src = url;
  });
  $("size").addEventListener("change", function () {
    var presets = { resume: [30, 40], card: [35, 45], small: [24, 30] };
    var p = presets[this.value];
    $("wmm").readOnly = $("hmm").readOnly = !!p;
    if (p) { $("wmm").value = p[0]; $("hmm").value = p[1]; }
    render();
  });
  ["wmm", "hmm", "bgc", "headRatio", "edge", "tol", "yTop", "yChin", "cx",
   "dpi", "sheet"].forEach(function (id) {
    $(id).addEventListener("input", render);
    $(id).addEventListener("change", render);
  });
  Array.prototype.forEach.call(document.querySelectorAll('input[name="bg"]'),
    function (el) { el.addEventListener("change", render); });
  // ガイド線のドラッグ（縦位置のみ）
  var dragging = null;
  function pvPos(e) {
    var rect = $("pvOrig").getBoundingClientRect();
    return { x: (e.clientX - rect.left) / rect.width * 100,
             y: (e.clientY - rect.top) / rect.height * 100 };
  }
  $("pvOrig").addEventListener("pointerdown", function (e) {
    if (!img) return;
    var p = pvPos(e);
    var candidates = [["yTop", Math.abs(p.y - Number($("yTop").value))],
                      ["yChin", Math.abs(p.y - Number($("yChin").value))],
                      ["cx", Math.abs(p.x - Number($("cx").value))]];
    candidates.sort(function (a, b) { return a[1] - b[1]; });
    dragging = candidates[0][0];
    $("pvOrig").setPointerCapture(e.pointerId);
  });
  $("pvOrig").addEventListener("pointermove", function (e) {
    if (!dragging) return;
    var p = pvPos(e);
    $(dragging).value = Math.round(C.clamp(dragging === "cx" ? p.x : p.y, 0, 100));
    render();
  });
  $("pvOrig").addEventListener("pointerup", function () { dragging = null; });

  $("saveOne").addEventListener("click", function () {
    if (!img) { $("err").textContent = "先に写真を選んでください。"; return; }
    var s = sizeMm(), dpi = Number($("dpi").value);
    var canvas = document.createElement("canvas");
    drawPhoto(canvas, dpi);
    savePng(canvas, "id-photo_" + s.W + "x" + s.H + "mm_" + dpi + "dpi.png", dpi);
  });
  $("saveSheet").addEventListener("click", function () {
    if (!img) { $("err").textContent = "先に写真を選んでください。"; return; }
    var sheet = sheetSpec(), dpi = Number($("dpi").value), s = sizeMm();
    if (!sheet.count) { $("err").textContent = "この用紙には入りません。"; return; }
    var one = document.createElement("canvas");
    drawPhoto(one, dpi);
    var canvas = document.createElement("canvas");
    canvas.width = C.pxFromMm(sheet.paperW, dpi);
    canvas.height = C.pxFromMm(sheet.paperH, dpi);
    var ctx = canvas.getContext("2d");
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    var mmPx = dpi / 25.4;
    sheet.positions.forEach(function (p) {
      ctx.drawImage(one, p.x * mmPx, p.y * mmPx, s.W * mmPx, s.H * mmPx);
      ctx.strokeStyle = "#999999";
      ctx.lineWidth = Math.max(1, 0.1 * mmPx);
      ctx.strokeRect(p.x * mmPx, p.y * mmPx, s.W * mmPx, s.H * mmPx);
    });
    savePng(canvas, "id-photo-sheet_" + dpi + "dpi.png", dpi);
  });
})();
