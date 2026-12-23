"use strict";
(function () {
  var L = window.InkanLib;
  var $ = function (id) { return document.getElementById(id); };
  var strokeTouched = false, valid = false;
  function kind() { return document.querySelector('input[name="kind"]:checked').value; }
  function color() { return document.querySelector('input[name="color"]:checked').value; }
  function fontFamily() {
    return $("font").value === "sans" ?
      '"Hiragino Sans","Yu Gothic UI","Meiryo",sans-serif' :
      '"Hiragino Mincho ProN","Yu Mincho","MS Mincho",serif';
  }
  function todayIso() {
    var d = new Date();
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" +
      String(d.getDate()).padStart(2, "0");
  }
  if (!$("date").value) $("date").value = todayIso();
  function draw() {
    var k = kind(), text = $("text").value.trim();
    var size = Math.min(600, Math.max(100, Number($("size").value) || 200));
    var stroke = Number($("stroke").value), wear = Number($("wear").value);
    $("dateFields").hidden = k !== "date";
    var v = L.validateText(k, text);
    var err = $("err");
    if (!v.ok) { err.textContent = v.error; valid = false; $("savePng").disabled = true; return; }
    var dateStr = null;
    if (k === "date") {
      dateStr = L.fmtDate($("date").value, $("datefmt").value);
      if (!dateStr) { err.textContent = "日付を入れてください（1900〜2099年）"; valid = false; $("savePng").disabled = true; return; }
      var label = $("label").value.trim();
      if (Array.from(label).length > 3) { err.textContent = "下段の文字は3字までです"; valid = false; $("savePng").disabled = true; return; }
      if (label && !L.validateText("date", label).ok) {
        err.textContent = L.validateText("date", label).error; valid = false; $("savePng").disabled = true; return;
      }
    }
    err.textContent = ""; valid = true; $("savePng").disabled = false;
    var c = $("stamp"); c.width = size; c.height = size;
    var ctx = c.getContext("2d");
    ctx.clearRect(0, 0, size, size);
    ctx.strokeStyle = color(); ctx.fillStyle = color();
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    var t = size * stroke / 100;
    if (k === "square") {
      var lay = L.layout(k, size, stroke, v.chars.length);
      ctx.lineWidth = t;
      var r = 0.02 * size, inset = t / 2;
      ctx.beginPath();
      if (ctx.roundRect) ctx.roundRect(inset, inset, size - t, size - t, r);
      else ctx.rect(inset, inset, size - t, size - t);
      ctx.stroke();
      drawChars(ctx, k, v.chars, size, lay);
    } else if (k === "round") {
      ctx.lineWidth = t;
      ctx.beginPath(); ctx.arc(size / 2, size / 2, (size - t) / 2, 0, Math.PI * 2); ctx.stroke();
      drawChars(ctx, k, v.chars, size, L.layout(k, size, stroke, v.chars.length));
    } else {
      ctx.lineWidth = t;
      ctx.beginPath(); ctx.arc(size / 2, size / 2, (size - t) / 2, 0, Math.PI * 2); ctx.stroke();
      ctx.lineWidth = t * 0.6;
      [0.36, 0.64].forEach(function (f) {
        var y = f * size, dy = y - size / 2, rad = (size - t) / 2;
        var half = Math.sqrt(Math.max(0, rad * rad - dy * dy));
        ctx.beginPath(); ctx.moveTo(size / 2 - half, y); ctx.lineTo(size / 2 + half, y); ctx.stroke();
      });
      fitText(ctx, text, size / 2, 0.20 * size, 0.16 * size, 0.7 * size);
      fitText(ctx, dateStr, size / 2, 0.50 * size, 0.2 * size, 0.8 * size);
      var label2 = $("label").value.trim();
      if (label2) fitText(ctx, label2, size / 2, 0.82 * size, 0.14 * size, 0.6 * size);
    }
    if (wear > 0) applyWear(ctx, k, text, size, wear);
  }
  function drawChars(ctx, k, chars, size, lay) {
    var p = L.placements(k, chars);
    var gridW = p.cols * lay.cell, gridH = p.rows * lay.cell;
    var x0 = (size - gridW) / 2, y0 = (size - gridH) / 2;
    ctx.font = "bold " + lay.fontSize + "px " + fontFamily();
    p.items.forEach(function (it) {
      ctx.fillText(it.ch, x0 + (it.col + 0.5) * lay.cell, y0 + (it.row + 0.5) * lay.cell);
    });
  }
  function fitText(ctx, text, cx, cy, fontSize, maxW) {
    ctx.font = "bold " + fontSize + "px " + fontFamily();
    var w = ctx.measureText(text).width;
    if (w > maxW) {
      fontSize = fontSize * maxW / w;
      ctx.font = "bold " + fontSize + "px " + fontFamily();
    }
    ctx.fillText(text, cx, cy);
  }
  function applyWear(ctx, k, text, size, wear) {
    var rnd = L.mulberry32(L.seedOf(k + text));
    var count = Math.round(size * size * wear / 100 / 4);
    ctx.save();
    ctx.globalCompositeOperation = "destination-out";
    for (var i = 0; i < count; i++) {
      var x = rnd() * size, y = rnd() * size;
      var rad = (0.5 + rnd()) * size / 200;
      ctx.beginPath(); ctx.arc(x, y, rad, 0, Math.PI * 2); ctx.fill();
    }
    ctx.restore();
  }
  ["text", "date", "datefmt", "label", "size", "font"].forEach(function (id) {
    $(id).addEventListener("input", draw); $(id).addEventListener("change", draw);
  });
  $("stroke").addEventListener("input", function () { strokeTouched = true; draw(); });
  $("wear").addEventListener("input", draw);
  Array.prototype.forEach.call(document.querySelectorAll('input[name="kind"]'), function (r) {
    r.addEventListener("change", function () {
      if (!strokeTouched) $("stroke").value = kind() === "square" ? 5 : 4;
      draw();
    });
  });
  Array.prototype.forEach.call(document.querySelectorAll('input[name="color"]'), function (r) {
    r.addEventListener("change", draw);
  });
  $("savePng").addEventListener("click", function () {
    if (!valid) return;
    $("stamp").toBlob(function (b) {
      if (!b) return;
      var a = document.createElement("a");
      a.href = URL.createObjectURL(b);
      a.download = "印鑑_" + kind() + ".png";
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
      try { window.dataLayer = window.dataLayer || [];
        window.dataLayer.push({ event: "tool_output", tool_slug: "inkan-maker", format: "png" }); } catch (e) {}
    }, "image/png");
  });
  draw();
  try { window.dataLayer = window.dataLayer || [];
    window.dataLayer.push({ event: "tool_run", tool_slug: "inkan-maker", mode: "stamp" }); } catch (e) {}
})();
