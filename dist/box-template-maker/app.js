"use strict";
/* No.34 画面側。寸法は端末内だけで使い、送信しない。 */
(function () {
  var B = window.KdlBox, runs = 0, current = null;
  function el(id) { return document.getElementById(id); }
  function track(name, params) {
    window.dataLayer = window.dataLayer || [];
    var o = { event: name, page_path: location.pathname };
    for (var k in params) o[k] = params[k];
    window.dataLayer.push(o);
  }
  var RANGES = { L: [20, 500], W: [20, 500], H: [10, 300], t: [0, 3], g: [5, 25],
                 tuckLen: [8, 30], clr: [0, 2], Hl: [8, 100], margin: [0, 15] };
  var LABELS = { L: "長さ", W: "幅", H: "高さ", t: "紙の厚み", g: "のりしろ",
                 tuckLen: "差し込み長さ", clr: "すき間", Hl: "ふたの高さ", margin: "余白" };
  function readParams() {
    var type = document.querySelector("input[name=type]:checked").value;
    var p = { face: document.querySelector("input[name=face]:checked").value };
    var errors = {};
    Object.keys(RANGES).forEach(function (key) {
      var input = el(key), err = el("err_" + key);
      var s = input.value.trim().normalize("NFKC").replace(/[,、\s]/g, "");
      var v = Number(s), r = RANGES[key];
      if (s === "" || !isFinite(v)) errors[key] = LABELS[key] + "は数字で入力してください";
      else if (v < r[0] || v > r[1]) errors[key] = LABELS[key] + "は" + r[0] + "〜" + r[1] + "mmの範囲で入力してください";
      else p[key] = v;
      err.textContent = errors[key] || ""; err.hidden = !errors[key];
      if (errors[key]) input.setAttribute("aria-invalid", "true");
      else input.removeAttribute("aria-invalid");
    });
    return { type: type, p: p, errors: errors };
  }
  function lines() {
    return { cut: el("line-cut").checked, fold: el("line-fold").checked,
             glue: el("line-glue").checked, text: el("line-text").checked };
  }
  function fmt(v) { return (Math.round(v * 10) / 10).toFixed(1); }
  function build() {
    var r = readParams(), msg = el("msg");
    if (Object.keys(r.errors).length) {
      msg.innerHTML = "<p class=\"err\" role=\"alert\">入力に誤りがあります。展開図は前回の状態のままです。</p>";
      return null;
    }
    var parts = B.buildNet(r.type, r.p);
    var warns = [];
    if (r.p.t > 1) warns.push("段ボールは折り線をつぶして折るため、この補正が合いません。試作で確かめてください。");
    if (r.p.t >= Math.min(r.p.L, r.p.W, r.p.H) / 4)
      warns.push("紙が厚すぎて箱の寸法に対して補正が不正確です。");
    if (r.type === "tray" && r.p.Hl > r.p.H * 3) warns.push("ふたの高さが箱の高さの3倍を超えています。");
    var paper = el("paper").value, ov = 10;
    var info = parts.map(function (part) {
      var pg = B.paginate(part.width, part.height, paper, r.p.margin, ov);
      var name = part.name === "lid" ? "ふた" : part.name === "tray" ? "トレー" : "展開図";
      return { part: part, pg: pg, name: name };
    });
    var totalPages = info.reduce(function (a, x) { return a + x.pg.pages; }, 0);
    var tooBig = parts.some(function (part) { return part.width > 1000 || part.height > 1000; });
    el("preview").innerHTML = info.map(function (x) {
      return "<h3>" + x.name + "（幅" + fmt(x.part.width) + "×高さ" + fmt(x.part.height) +
        "mm）</h3><div class=\"svgwrap\">" + B.buildSvg(x.part, lines()) + "</div>";
    }).join("");
    var html = "<p>必要な用紙: " + paper + " " +
      info.map(function (x) { return x.name + " " + (x.pg.orientation === "landscape" ? "横" : "縦") +
        " " + x.pg.pages + "枚"; }).join("、") + "（合計" + totalPages + "枚）</p>";
    warns.forEach(function (w) { html += "<p class=\"note\">" + w + "</p>"; });
    if (tooBig) html += "<p class=\"err\" role=\"alert\">展開図が1,000mmを超えています。寸法を小さくしてください。</p>";
    if (totalPages > 20) html += "<p class=\"err\" role=\"alert\">大きすぎます。紙を大きくするか寸法を小さくしてください（PDFは20ページまで）。</p>";
    msg.innerHTML = html;
    current = { type: r.type, p: r.p, parts: parts, paper: paper, totalPages: totalPages, tooBig: tooBig };
    return current;
  }
  function download(blob, name) {
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = name;
    document.body.appendChild(a); a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }
  function syncType() {
    var type = document.querySelector("input[name=type]:checked").value;
    el("tuck-only").hidden = type !== "tuck";
    el("tray-only").hidden = type !== "tray";
  }
  document.querySelectorAll("input[name=type]").forEach(function (r) {
    r.addEventListener("change", syncType);
  });
  el("t-preset").addEventListener("change", function () {
    if (this.value !== "") el("t").value = this.value;
  });
  el("go").addEventListener("click", function () {
    if (build() && runs < 5) { runs++; track("tool_run", { tool: "box-template-maker", type: current.type }); }
  });
  el("dl-svg").addEventListener("click", function () {
    var c = build(); if (!c) return;
    c.parts.forEach(function (part) {
      download(new Blob([B.buildSvg(part, lines())], { type: "image/svg+xml" }),
               "box-" + part.name + ".svg");
    });
    track("tool_export", { tool: "box-template-maker", format: "svg" });
  });
  el("dl-pdf").addEventListener("click", function () {
    var c = build(); if (!c) return;
    if (c.tooBig || c.totalPages > 20) return;
    try {
      var pages = B.pdfPages(c.parts, c.paper, c.p.margin, 10, lines());
      download(new Blob([B.toPdfBytes(pages)], { type: "application/pdf" }), "box-template.pdf");
      track("tool_export", { tool: "box-template-maker", format: "pdf" });
    } catch (e) {
      el("msg").innerHTML = "<p class=\"err\" role=\"alert\">PDFの保存に失敗しました。SVGなら保存できます。</p>";
    }
  });
  syncType();
  build();
})();
