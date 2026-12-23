"use strict";
/* No.37 画面側。寸法・本数は端末内だけで使い、送信しない。 */
(function () {
  var C = window.KdlLumber, data = window.KdlLumberData, runs = 0;
  function el(id) { return document.getElementById(id); }
  function track(name, params) {
    window.dataLayer = window.dataLayer || [];
    var o = { event: name, page_path: location.pathname };
    for (var k in params) o[k] = params[k];
    window.dataLayer.push(o);
  }
  /* タブ（JS無効時は3表とも表示） */
  var tabs = document.querySelectorAll("[data-tab]");
  tabs.forEach(function (btn) {
    btn.addEventListener("click", function () {
      tabs.forEach(function (b) {
        var on = b === btn;
        b.setAttribute("aria-selected", on ? "true" : "false");
        el(b.getAttribute("data-tab")).hidden = !on;
      });
      track("tab_view", { tool: "lumber-plywood-size-chart", tab: btn.getAttribute("data-tab-name") });
    });
  });
  if (tabs.length) tabs[0].click();
  /* 製材の行クリックで寸法型式を選ぶ */
  document.querySelectorAll("#tbl-lumber tbody tr").forEach(function (tr) {
    function pick() {
      el("kind-lumber").checked = true; syncKind();
      el("spec").value = tr.getAttribute("data-spec");
    }
    tr.addEventListener("click", pick);
    tr.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(); }
    });
  });
  document.querySelectorAll("[data-len]").forEach(function (btn) {
    btn.addEventListener("click", function () { el("len").value = btn.getAttribute("data-len"); });
  });
  function kind() { return document.querySelector("input[name=kind]:checked").value; }
  function syncKind() {
    var k = kind();
    el("fields-lumber").hidden = k !== "lumber";
    el("fields-plywood").hidden = k !== "plywood";
    el("fields-custom").hidden = k !== "custom";
    var species = el("species");
    if (k === "plywood") {
      species.value = "plywood";
    } else if (species.value === "plywood") {
      species.value = "spf";
    }
    syncRho();
  }
  function syncRho() {
    var sp = data.species.filter(function (s) { return s.id === el("species").value; })[0];
    if (sp) { el("rho").value = sp.rho; el("rho-note").textContent = sp.note + "。製品の表示があればそちらを優先してください。"; }
  }
  document.querySelectorAll("input[name=kind]").forEach(function (r) {
    r.addEventListener("change", syncKind);
  });
  el("species").addEventListener("change", syncRho);
  el("rho").addEventListener("input", function () {
    el("rho-note").textContent = "手入力の密度です。";
  });
  function drawSection(t, w, label) {
    var canvas = el("cv"), dpr = window.devicePixelRatio || 1;
    canvas.width = 320 * dpr; canvas.height = 220 * dpr;
    canvas.setAttribute("aria-label", label);
    var ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.scale(dpr, dpr);
    ctx.clearRect(0, 0, 320, 220);
    var scale = Math.min(220 / w, 140 / t);
    var rw = w * scale, rh = Math.max(4, t * scale);
    var x = (320 - rw) / 2, y = (220 - rh) / 2;
    ctx.fillStyle = "rgba(0,113,133,.18)";
    ctx.strokeStyle = "#007185"; ctx.lineWidth = 2;
    ctx.fillRect(x, y, rw, rh); ctx.strokeRect(x, y, rw, rh);
    ctx.fillStyle = "#0f1111"; ctx.font = "12px sans-serif"; ctx.textAlign = "center";
    ctx.fillText(w + "mm", 160, y - 8);
    ctx.fillText(t + "mm", Math.min(310, x + rw + 24), y + rh / 2 + 4);
  }
  el("calc").addEventListener("submit", function (ev) {
    ev.preventDefault();
    var k = kind(), t, w, L, dimLabel;
    var checks = [];
    function check(id, label, min, max, integer) {
      var r = C.validateField(el(id).value, { label: label, min: min, max: max, integer: integer });
      checks.push({ id: id, r: r });
      return r;
    }
    if (k === "lumber") {
      var spec = data.lumber.filter(function (s) { return s.spec === el("spec").value; })[0];
      t = spec.t; w = spec.w;
      L = check("len", "長さ", 100, 12000, false).value;
      dimLabel = spec.call + "（" + spec.spec + "）実寸" + t + "×" + w + "mm、長さ" + L + "mm";
    } else if (k === "plywood") {
      var size = data.plywood_sizes[+el("psize").value];
      t = +el("pt").value; w = size.w; L = size.l;
      dimLabel = size.name + " " + w + "×" + L + "mm、厚み" + t + "mm";
    } else {
      t = check("ct", "厚さ", 1, 12000, false).value;
      w = check("cw", "幅", 1, 12000, false).value;
      L = check("cl", "長さ", 1, 12000, false).value;
      dimLabel = "任意寸法 " + t + "×" + w + "×" + L + "mm";
      if (checks.some(function (c) { return !c.r.ok; })) {
        el("r").innerHTML = "<p class=\"err\" role=\"alert\">厚さ・幅・長さをすべて入れてください。</p>";
        return;
      }
    }
    var qty = check("qty", "本数", 1, 999, true).value;
    var rho = check("rho", "密度", 0.2, 1.2, false).value;
    var capRaw = el("cap").value.trim();
    var cap = capRaw === "" ? 0 : C.parseNum(capRaw);
    if (capRaw !== "" && (!isFinite(cap) || cap < 0 || cap > 10000)) {
      checks.push({ id: "cap", r: { ok: false, message: "最大積載量は0〜10000の数字で入れてください" } });
    }
    var bad = checks.filter(function (c) { return !c.r.ok; })[0];
    if (bad) {
      el("r").innerHTML = "<p class=\"err\" role=\"alert\">" + bad.r.message + "</p>";
      el(bad.id).setAttribute("aria-invalid", "true"); el(bad.id).focus();
      return;
    }
    checks.forEach(function (c) { el(c.id).removeAttribute("aria-invalid"); });
    var r = C.calc(t, w, L, rho, qty, cap);
    var html = "<h3>計算結果</h3><p>" + dimLabel + "、密度" + rho + " g/cm³、" + qty + "本（枚）</p><ul>" +
      "<li>断面積: " + r.areaText + " cm²</li>" +
      "<li>1本（枚）あたり: 材積 " + r.volumeText + " m³、重さ 約" + r.weightText + "kg</li>" +
      "<li>合計: 材積 " + r.totalVolumeText + " m³、重さ 約" + r.totalWeightText + "kg</li>";
    if (r.loadRate !== null) {
      html += "<li>積載量（" + cap + "kg）に対する割合: " + r.loadRateText + "%</li></ul>";
      if (r.loadRate >= 100)
        html += "<p class=\"err\" role=\"alert\">最大積載量を超えます。最大積載量を超える積載は法令で制限されています。車検証の値を確認してください。</p>";
      else if (r.loadRate >= 80)
        html += "<p class=\"note\">人・工具・荷台の寸法も含めて余裕を見てください。</p>";
    } else html += "</ul>";
    html += "<p class=\"note\">重さは密度の目安による計算です。含水率や個体差で変わるため、製品表示と車検証を優先してください。</p>";
    el("r").innerHTML = html;
    drawSection(t, w, "断面 " + t + "×" + w + "mm の長方形");
    if (runs < 5) { runs++; track("tool_run", { tool: "lumber-plywood-size-chart", variant: k }); }
  });
  syncKind();
})();
