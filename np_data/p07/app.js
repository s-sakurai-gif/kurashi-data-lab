/* No.7 写真の位置情報を消す・顔や表札を隠す: 画面。
   画像は端末の中だけで処理する。自動顔検出は未搭載（手動の範囲指定のみ）。 */
(function () {
  "use strict";
  var C = window.PhotoCore;
  var $ = function (id) { return document.getElementById(id); };
  var state = { file: null, bitmap: null, w: 0, h: 0, rects: [], exif: null };

  function track(mode) {
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push({ event: "kdl_tool_run", tool_id: "photo-privacy-cleaner", mode: mode });
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function msg(html) { $("r").innerHTML = html; }

  function exifTable(ex) {
    if (!ex || !ex.found) {
      return "<p>Exif情報は見つかりませんでした（すでに削除済みか、形式が対応外です）。保存すると再エンコードされ、元のメタデータは含まれません。</p>";
    }
    var rows = [];
    function row(label, value, warn) {
      if (value === undefined || value === null || value === "") return;
      rows.push("<tr><td>" + esc(label) + '</td><td class="' + (warn || "") + '">' + esc(value) + "</td></tr>");
    }
    if (ex.gps) {
      rows.push('<tr><td>撮影場所（緯度・経度）</td><td class="t-danger">位置情報が入っています: ' +
        ex.gps.lat.toFixed(6) + ", " + ex.gps.lon.toFixed(6) +
        ' <button type="button" id="copyGps">座標をコピー</button></td></tr>');
    }
    row("高度", ex.altitude !== undefined ? ex.altitude + "m" : undefined, "t-danger");
    row("撮影日時", ex.dateTimeOriginal || ex.createDate || ex.dateTime, "t-warn");
    row("機種", [ex.make, ex.model].filter(Boolean).join(" ") || undefined, "t-warn");
    row("レンズ", ex.lensModel);
    row("編集ソフト", ex.software);
    row("向き（Orientation）", ex.orientation);
    row("固有ID・製造番号", ex.imageUniqueID || ex.bodySerialNumber, "t-warn");
    if (ex.thumbnail) row("埋め込みサムネイル", "元の写真が小さく残っている場合があります", "t-warn");
    row("その他のタグ", ex.otherCount + "件");
    return '<div class="twrap"><table><caption>写真に入っているExif情報</caption>' +
      "<thead><tr><th>項目</th><th>内容</th></tr></thead><tbody>" + rows.join("") + "</tbody></table></div>" +
      "<p>地図は表示しません（座標を外部へ渡さないためです）。</p>";
  }

  function drawPreview() {
    var cv = $("preview");
    if (!state.bitmap) return;
    var scale = Math.min(1, 640 / state.w);
    cv.width = Math.round(state.w * scale);
    cv.height = Math.round(state.h * scale);
    var ctx = cv.getContext("2d");
    ctx.drawImage(state.bitmap, 0, 0, cv.width, cv.height);
    state.rects.forEach(function (r) {
      ctx.strokeStyle = "#c00"; ctx.lineWidth = 2;
      ctx.strokeRect(r.x * scale, r.y * scale, r.w * scale, r.h * scale);
      ctx.fillStyle = r.mode === "black" ? "rgba(0,0,0,.85)" : "rgba(200,0,0,.25)";
      ctx.fillRect(r.x * scale, r.y * scale, r.w * scale, r.h * scale);
    });
    renderRectList();
  }
  function renderRectList() {
    var ul = $("rects");
    ul.innerHTML = state.rects.map(function (r, i) {
      return "<li>" + (i + 1) + ". " + (r.mode === "black" ? "黒塗り" : "モザイク") +
        "（" + r.w + "×" + r.h + 'px）<button type="button" data-del="' + i + '">削除</button></li>';
    }).join("");
    ul.querySelectorAll("[data-del]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        state.rects.splice(Number(btn.getAttribute("data-del")), 1);
        drawPreview();
      });
    });
  }

  async function loadFile(file) {
    if (!file) return;
    if (C.isHeic(file.name, file.type)) {
      msg('<p class="t-err">HEIC形式は対応していません。iPhoneは「設定→カメラ→フォーマット→互換性優先」でJPEGにするか、書き出しでJPEGを選んでください（画面名はOSの版で変わる場合があります）。</p>');
      track("error_heic"); return;
    }
    if (file.size > 30 * 1024 * 1024) {
      msg('<p class="t-err">30MBを超えるファイルは読み込めません。</p>'); track("error_too_large"); return;
    }
    var buf = await file.arrayBuffer();
    var isJpeg = /image\/jpeg/.test(file.type) || /\.jpe?g$/i.test(file.name);
    state.exif = isJpeg ? C.parseJpegExif(buf) : null;
    var bitmap;
    try {
      bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
    } catch (e) {
      try { bitmap = await createImageBitmap(file); } catch (e2) {
        msg('<p class="t-err">この画像は読み込めませんでした。</p>'); track("error_decode"); return;
      }
    }
    var touch = navigator.maxTouchPoints > 0 && window.matchMedia("(pointer:coarse)").matches;
    var maxPixels = touch ? 30000000 : 50000000;
    if (bitmap.width * bitmap.height > maxPixels) {
      msg('<p class="t-err">画素数が上限（' + (touch ? "3,000万" : "5,000万") + '画素）を超えるため読み込めません。</p>');
      track("error_too_large"); return;
    }
    state.file = file; state.bitmap = bitmap;
    state.w = bitmap.width; state.h = bitmap.height; state.rects = [];
    $("step2").hidden = false; $("step3").hidden = false;
    $("exif").innerHTML = isJpeg ? exifTable(state.exif) :
      "<p>この形式のメタデータは確認表の対象外です。保存すると再エンコードされ、元のメタデータは含まれません。</p>";
    var copyBtn = $("copyGps");
    if (copyBtn && state.exif && state.exif.gps) {
      copyBtn.addEventListener("click", function () {
        if (navigator.clipboard) {
          navigator.clipboard.writeText(state.exif.gps.lat.toFixed(6) + ", " + state.exif.gps.lon.toFixed(6));
        }
      });
    }
    drawPreview();
    msg("<p>写真を読み込みました（" + state.w + "×" + state.h + "px）。隠したい範囲があれば写真の上をドラッグしてください。</p>");
    track(state.exif && state.exif.gps ? "has_gps" : "no_gps");
  }

  function applyRect(ctx, r, scale) {
    var x = Math.round(r.x * scale), y = Math.round(r.y * scale);
    var w = Math.max(1, Math.round(r.w * scale)), h = Math.max(1, Math.round(r.h * scale));
    if (r.mode === "black") { ctx.fillStyle = "#000"; ctx.fillRect(x, y, w, h); return; }
    var plan = C.mosaicPlan(w, h, Number($("mosaic").value));
    var small = document.createElement("canvas");
    small.width = plan.cols; small.height = plan.rows;
    var sctx = small.getContext("2d");
    sctx.drawImage(ctx.canvas, x, y, w, h, 0, 0, plan.cols, plan.rows);
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(small, 0, 0, plan.cols, plan.rows, x, y, w, h);
    ctx.imageSmoothingEnabled = true;
  }

  async function save() {
    if (!state.bitmap) return;
    var fmt = $("fmt").value;
    var maxEdge = Number($("maxEdge").value) || 0;
    var size = C.outputSize(state.w, state.h, maxEdge || undefined);
    var cv = document.createElement("canvas");
    cv.width = size.w; cv.height = size.h;
    var ctx = cv.getContext("2d");
    ctx.drawImage(state.bitmap, 0, 0, size.w, size.h);
    var scale = size.w / state.w;
    state.rects.forEach(function (r) { applyRect(ctx, r, scale); });
    var type = fmt === "png" ? "image/png" : "image/jpeg";
    var quality = Number($("quality").value);
    cv.toBlob(async function (blob) {
      if (!blob) {
        msg('<p class="t-err">保存に失敗しました。長辺を小さくして再度お試しください。</p>');
        track("error_encode"); return;
      }
      var buf = await blob.arrayBuffer();
      var remains = fmt === "png" ? C.pngHasMetadata(buf) : C.jpegHasExif(buf);
      var base = state.file.name.replace(/\.[^.]+$/, "");
      var a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = base + "_clean." + (fmt === "png" ? "png" : "jpg");
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
      msg(remains
        ? '<p class="t-err">保存しましたが、Exifが残っている可能性があります。別の形式で保存し直してください。</p>'
        : "<p>保存しました。出力ファイルの検査: この検査の範囲では位置情報・機種・日時は残っていません" +
          (size.scaled ? "（この端末で扱える大きさのため、長辺を" + Math.max(size.w, size.h) + "pxに縮小しました）" : "") +
          "。写真の中に写り込んだ景色・文字は消えません。保存前に目で確認してください。</p>");
      track(remains ? "error_exif_remains" : "export_" + fmt);
    }, type, quality);
  }

  document.addEventListener("DOMContentLoaded", function () {
    var input = $("file");
    input.addEventListener("change", function () { loadFile(input.files[0]); });
    var drop = $("drop");
    ["dragover", "dragenter"].forEach(function (ev) {
      drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.add("on"); });
    });
    ["dragleave", "drop"].forEach(function (ev) {
      drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.remove("on"); });
    });
    drop.addEventListener("drop", function (e) {
      if (e.dataTransfer.files.length) loadFile(e.dataTransfer.files[0]);
    });
    $("undo").addEventListener("click", function () { state.rects.pop(); drawPreview(); });
    $("save").addEventListener("click", save);
    $("fmt").addEventListener("change", function () {
      $("qualityRow").hidden = $("fmt").value !== "jpeg";
    });

    var cv = $("preview"), drag = null;
    function pos(e) {
      var rect = cv.getBoundingClientRect();
      return {
        x: (e.clientX - rect.left) / rect.width * state.w,
        y: (e.clientY - rect.top) / rect.height * state.h
      };
    }
    cv.addEventListener("pointerdown", function (e) {
      if (!state.bitmap || state.rects.length >= 100) return;
      cv.setPointerCapture(e.pointerId);
      drag = pos(e);
    });
    cv.addEventListener("pointermove", function (e) {
      if (!drag) return;
      var p = pos(e);
      drawPreview();
      var ctx = cv.getContext("2d");
      var scale = cv.width / state.w;
      ctx.strokeStyle = "#c00"; ctx.lineWidth = 2;
      ctx.strokeRect(Math.min(drag.x, p.x) * scale, Math.min(drag.y, p.y) * scale,
        Math.abs(p.x - drag.x) * scale, Math.abs(p.y - drag.y) * scale);
    });
    cv.addEventListener("pointerup", function (e) {
      if (!drag) return;
      var p = pos(e);
      var r = C.clampRect({
        x: Math.min(drag.x, p.x), y: Math.min(drag.y, p.y),
        w: Math.abs(p.x - drag.x), h: Math.abs(p.y - drag.y)
      }, state.w, state.h);
      drag = null;
      if (C.rectValid(r)) {
        r.mode = document.querySelector('input[name="rectMode"]:checked').value;
        state.rects.push(r);
      }
      drawPreview();
    });
  });
})();
