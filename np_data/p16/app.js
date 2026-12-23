"use strict";
/* No.16 画面側。名前・文章はこの端末の中だけで処理し、送信・保存しない。
   書体は端末の明朝体、PDFは画像埋め込みの自前組み立て（縮小実装）。 */
(function () {
  var C = window.ShojoCore;
  var $ = function (id) { return document.getElementById(id); };
  var FONT = '"Hiragino Mincho ProN","Yu Mincho","Noto Serif JP","MS Mincho",serif';
  var idx = 0, abort = false;

  function spec() {
    var kind = $("kind").value === "custom" ? $("kindCustom").value : $("kind").value;
    return {
      kind: kind || "賞状", award: $("award").value, body: $("body").value,
      date: $("date").value,
      dateStyle: document.querySelector('input[name="dateStyle"]:checked').value,
      giver: $("giver").value, honor: $("honor").value,
      convert: $("convert").checked
    };
  }
  function names() { return C.parseNames($("names").value); }
  function draw(canvas, name, paper, frame) {
    var dims = C.paperDims(paper);
    canvas.width = dims.pxW; canvas.height = dims.pxH;
    var ctx = canvas.getContext("2d");
    var mm = dims.pxW / dims.wMm, k = dims.k;
    var xOff = (dims.wMm - 210 * k) / 2, yOff = (dims.hMm - 297 * k) / 2;
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.strokeStyle = "#333333";
    function rect(insetMm, widthMm) {
      ctx.lineWidth = widthMm * mm * k;
      ctx.strokeRect((xOff + insetMm * k) * mm, (yOff + insetMm * k) * mm,
                     (210 - insetMm * 2) * k * mm, (297 - insetMm * 2) * k * mm);
    }
    if (frame !== "none") {
      rect(10, 0.8);
      if (frame !== "single") rect(13, 0.3);
      if (frame === "corner") {
        ctx.lineWidth = 0.5 * mm * k;
        [[10, 10], [200, 10], [10, 287], [200, 287]].forEach(function (p) {
          var cx = (xOff + p[0] * k) * mm, cy = (yOff + p[1] * k) * mm, r = 6 * k * mm;
          ctx.beginPath();
          ctx.moveTo(cx - r, cy); ctx.lineTo(cx + r, cy);
          ctx.moveTo(cx, cy - r); ctx.lineTo(cx, cy + r);
          ctx.stroke();
        });
      }
    }
    var result = C.layout(spec(), name);
    ctx.fillStyle = "#000000";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    result.items.forEach(function (it) {
      var sizePx = it.size * k * mm;
      ctx.font = sizePx + "px " + FONT;
      var x = (xOff + it.x * k) * mm, y = (yOff + it.y * k) * mm;
      if (it.rot) {
        ctx.save(); ctx.translate(x, y); ctx.rotate(Math.PI / 2);
        ctx.fillText(it.ch, 0, 0); ctx.restore();
      } else if (it.punct) {
        ctx.fillText(it.ch, x + 0.55 * sizePx, y - 0.55 * sizePx);
      } else {
        ctx.fillText(it.ch, x, y);
      }
    });
    return { dims: dims, errors: result.errors };
  }
  function render() {
    var parsed = names();
    var list = parsed.names.length ? parsed.names : ["山田 太郎"];
    if (idx >= list.length) idx = list.length - 1;
    if (idx < 0) idx = 0;
    $("count").textContent = parsed.names.length + "人（最大200人）" +
      (parsed.duplicates ? "。同じ名前が" + (parsed.duplicates + 1) + "件あります" : "") +
      (parsed.names.length ? "" : "。名前が空のため見本を表示しています");
    $("pos").textContent = (idx + 1) + " / " + list.length + " 人目";
    var r = draw($("pv"), list[idx], $("paper").value, $("frame").value);
    var errs = r.errors.slice();
    Array.from($("names").value).forEach(function () {});
    parsed.names.forEach(function (n, i) {
      if (/\p{Extended_Pictographic}/u.test(n)) {
        errs.push((i + 1) + "行目の名前に表示できない文字が含まれています");
      }
    });
    $("err").textContent = errs.join("。");
    return { parsed: parsed, errors: errs };
  }
  ["kind", "kindCustom", "award", "body", "date", "giver", "paper", "frame",
   "honor", "convert", "names"].forEach(function (id) {
    $(id).addEventListener("input", render);
    $(id).addEventListener("change", render);
  });
  Array.prototype.forEach.call(document.querySelectorAll('input[name="dateStyle"]'),
    function (el) { el.addEventListener("change", render); });
  $("prev").addEventListener("click", function () { idx--; render(); });
  $("next").addEventListener("click", function () { idx++; render(); });

  $("file").addEventListener("change", function () {
    var file = this.files && this.files[0];
    if (!file) return;
    if (file.size > 1024 * 1024) {
      $("err").textContent = "ファイルが大きすぎます（1MBまで）。"; return;
    }
    file.arrayBuffer().then(function (buf) {
      var bytes = new Uint8Array(buf);
      if (bytes.subarray(0, 4096).indexOf(0) >= 0) {
        $("err").textContent = "テキストとして読めません。CSVかテキストファイルを選んでください。";
        return;
      }
      var text;
      try {
        text = new TextDecoder("utf-8", { fatal: true }).decode(bytes);
      } catch (e) {
        text = new TextDecoder("shift_jis").decode(bytes);
      }
      $("names").value = text.replace(/^\uFEFF/, "");
      idx = 0; render();
    });
  });

  function download(bytes, name, type) {
    var url = URL.createObjectURL(new Blob([bytes], { type: type }));
    var a = document.createElement("a");
    a.href = url; a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
  }
  function canvasJpeg(canvas) {
    return new Promise(function (resolve, reject) {
      canvas.toBlob(function (blob) {
        if (!blob) { reject(new Error("blob")); return; }
        blob.arrayBuffer().then(function (b) { resolve(new Uint8Array(b)); }, reject);
      }, "image/jpeg", 0.92);
    });
  }
  function makePdfFor(list) {
    var paper = $("paper").value, frame = $("frame").value;
    var dims = C.paperDims(paper), pages = [], i = 0;
    abort = false;
    $("progress").textContent = "";
    function step() {
      if (abort) { $("progress").textContent = "中止しました。"; return Promise.resolve(null); }
      if (i >= list.length) return Promise.resolve(pages);
      $("progress").textContent = (i + 1) + " / " + list.length + " 人分を作成中…";
      var canvas = document.createElement("canvas");
      draw(canvas, list[i], paper, frame);
      i++;
      return canvasJpeg(canvas).then(function (jpeg) {
        pages.push({ jpeg: jpeg, pxW: dims.pxW, pxH: dims.pxH,
                     ptW: dims.ptW, ptH: dims.ptH });
        return new Promise(function (r) { setTimeout(r, 0); }).then(step);
      });
    }
    return step();
  }
  function checkBefore(list) {
    if (!list.length) { $("err").textContent = "名前を入れてください。"; return false; }
    if (list.length > 50) {
      if (!window.confirm("画像PDFのため、人数が多いとファイルが大きくなります。" +
          list.length + "人分を作りますか？")) return false;
    }
    var bad = [];
    list.forEach(function (n, i) {
      var r = C.layout(spec(), n);
      r.errors.forEach(function (e) { bad.push((i + 1) + "行目: " + e); });
      if (/\p{Extended_Pictographic}/u.test(n)) bad.push((i + 1) + "行目: 表示できない文字");
    });
    if (bad.length) { $("err").textContent = bad.join("。"); return false; }
    return true;
  }
  $("makeAll").addEventListener("click", function () {
    var list = names().names;
    if (list.length > 200) {
      if (!window.confirm("200人までです。先頭200人分で作りますか？")) return;
      list = list.slice(0, 200);
    }
    if (!checkBefore(list)) return;
    makePdfFor(list).then(function (pages) {
      if (!pages) return;
      download(C.makePdf(pages), "shojo_" + list.length + "nin.pdf", "application/pdf");
      $("progress").textContent = list.length + "人分のPDFを作成しました。";
    }).catch(function () { $("err").textContent = "PDFを作れませんでした。人数を減らして試してください。"; });
  });
  $("makeOne").addEventListener("click", function () {
    var list = names().names.length ? names().names : ["山田 太郎"];
    var one = [list[idx]];
    if (!checkBefore(one)) return;
    makePdfFor(one).then(function (pages) {
      if (pages) download(C.makePdf(pages), "shojo_1nin.pdf", "application/pdf");
    });
  });
  $("savePng").addEventListener("click", function () {
    var list = names().names.length ? names().names : ["山田 太郎"];
    var canvas = document.createElement("canvas");
    draw(canvas, list[idx], $("paper").value, $("frame").value);
    canvas.toBlob(function (blob) {
      if (!blob) { $("err").textContent = "画像を作れませんでした。"; return; }
      blob.arrayBuffer().then(function (buf) {
        download(C.addPhys(new Uint8Array(buf), 300), "shojo.png", "image/png");
      });
    }, "image/png");
  });
  $("abort").addEventListener("click", function () { abort = true; });
  if (!$("date").value) {
    var d = new Date();
    $("date").value = d.getFullYear() + "-" +
      String(d.getMonth() + 1).padStart(2, "0") + "-" +
      String(d.getDate()).padStart(2, "0");
  }
  render();
})();
