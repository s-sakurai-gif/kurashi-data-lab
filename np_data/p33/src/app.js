"use strict";
/* No.33 画面側。入力値は端末内だけで使い、送信・保存しない。 */
(function () {
  var C = window.KdlPhoneCost;
  var fmt = new Intl.NumberFormat("ja-JP");
  var yen = function (v) { return fmt.format(v) + "円"; };
  var planIds = ["A", "B", "C"];
  var runs = 0;
  function track(name, params) {
    window.dataLayer = window.dataLayer || [];
    var o = { event: name, page_path: location.pathname };
    for (var k in params) o[k] = params[k];
    window.dataLayer.push(o);
  }
  function el(id) { return document.getElementById(id); }
  function readPlan(id) {
    var raw = { prog: el("prog_" + id).checked, rebuy: el("rebuy_" + id).checked };
    C.FIELDS.forEach(function (f) { raw[f[0]] = el(f[0] + "_" + id).value; });
    return raw;
  }
  function showErrors(id, errors) {
    C.FIELDS.forEach(function (f) {
      var e = el("err_" + f[0] + "_" + id), input = el(f[0] + "_" + id);
      if (errors[f[0]]) { e.textContent = errors[f[0]]; e.hidden = false; input.setAttribute("aria-invalid", "true"); }
      else { e.hidden = true; input.removeAttribute("aria-invalid"); }
    });
  }
  function syncProg(id) {
    var on = el("prog_" + id).checked;
    ["k", "g", "f"].forEach(function (key) { el(key + "_" + id).disabled = !on; });
    el("rebuy_" + id).disabled = !on;
  }
  planIds.forEach(function (id) {
    el("prog_" + id).addEventListener("change", function () { syncProg(id); });
    syncProg(id);
  });
  el("add-c").addEventListener("click", function () {
    el("plan-C").hidden = false; el("add-c").hidden = true;
  });
  el("reset").addEventListener("click", function () { location.reload(); });

  el("calc-form").addEventListener("submit", function (ev) {
    ev.preventDefault();
    var Hraw = el("H").value.trim().normalize("NFKC").replace(/[,、\s]/g, "");
    var Herr = el("err_H");
    if (!/^\d+$/.test(Hraw) || +Hraw < 12 || +Hraw > 72) {
      Herr.textContent = "比べる期間は12〜72か月の整数で入力してください"; Herr.hidden = false;
      el("H").focus(); return;
    }
    Herr.hidden = true;
    var H = +Hraw;
    var active = [], firstError = null;
    planIds.forEach(function (id) {
      if (id === "C" && el("plan-C").hidden) return;
      var v = C.validate(readPlan(id));
      showErrors(id, v.empty ? {} : v.errors);
      if (v.empty) return;
      if (!v.ok) { if (!firstError) firstError = id; return; }
      var name = el("name_" + id).value.trim().slice(0, 12) || ("プラン" + id);
      active.push({ id: id, name: name, values: v.values, result: C.calcPlan(v.values, H) });
    });
    var box = el("r");
    if (firstError) {
      box.innerHTML = "<p class=\"err\" role=\"alert\">入力に誤りがあります。赤い表示の欄を直してください。結果は更新していません。</p>";
      var bad = document.querySelector("#plan-" + firstError + " [aria-invalid='true']");
      if (bad) bad.focus();
      return;
    }
    if (active.length === 0) {
      box.innerHTML = "<p class=\"err\" role=\"alert\">少なくとも1つのプランに数字を入れてください。</p>";
      return;
    }
    var cmp = C.compare(active.map(function (a) { return a.result; }));
    var rows = [
      ["端末代（返却できた場合）", function (r) { return yen(r.device); }],
      ["回線料金（割引後）", function (r) { return yen(r.line); }],
      ["オプション", function (r) { return yen(r.option); }],
      ["初期費用・乗り換え費用", function (r) { return yen(r.initial); }],
      ["還元（キャッシュバック＋ポイント換算）", function (r) { return "−" + yen(r.rebate); }],
      ["合計（返却できた場合）", function (r) { return yen(r.totalOk); }],
      ["月あたりの実質負担", function (r) { return yen(r.monthlyOk); }],
      ["返却できなかった場合の合計", function (r) { return yen(r.totalNg); }],
      ["返却できなかった場合の追加負担", function (r) { return yen(r.extra); }],
      ["返却できなかった場合の月あたり", function (r) { return yen(r.monthlyNg); }]
    ];
    var esc = function (s) { return s.replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
    var html = "<h3>" + H + "か月の合計</h3><div class=\"twrap\"><table><thead><tr><th>項目</th>";
    active.forEach(function (a, i) {
      html += "<th>" + esc(a.name) + (cmp.badges[i] ? " <span class=\"badge\">入力条件で合計が最小</span>" : "") + "</th>";
    });
    html += "</tr></thead><tbody>";
    rows.forEach(function (row) {
      html += "<tr><th>" + row[0] + "</th>" + active.map(function (a) {
        return "<td>" + row[1](a.result) + "</td>"; }).join("") + "</tr>";
    });
    html += "</tbody></table></div>";
    if (cmp.incomparable)
      html += "<p class=\"note\">返却後の端末代が含まれていないプランがあります。「返却後は同じ条件で次の端末を買う」を入れて比べてください。</p>";
    if (cmp.almostSame)
      html += "<p class=\"note\">差が合計の1％未満のため、ほぼ同額です。</p>";
    active.forEach(function (a) {
      if (a.result.noDeviceAfter)
        html += "<p class=\"note\">" + esc(a.name) + "は、" + a.values.k +
          "か月以降は別の端末が必要です。その費用は含まれていません。</p>";
      a.result.warnings.forEach(function (w) {
        html += "<p class=\"note\">" + esc(a.name) + ": " + esc(w) + "</p>";
      });
    });
    html += "<p class=\"note\">返却できなかった場合の合計は、条件を満たさなかった場合の目安です。</p>";
    box.innerHTML = html;
    if (runs < 5) { runs++; track("tool_run", { tool: "smartphone-plan-total-cost", plans: active.length }); }
  });
})();
