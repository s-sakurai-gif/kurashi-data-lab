/* No.9 年忌法要の早見表: 画面。入力した日付は端末の外へ送らない・保存しない。 */
(function () {
  "use strict";
  var C = window.NenkiCore;
  var $ = function (id) { return document.getElementById(id); };
  var current = null;

  function track(mode) {
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push({ event: "kdl_tool_run", tool_id: "nenki-hoyo-table", mode: mode });
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function tableHtml(caption, rows, showWeekend) {
    var h = '<div class="twrap"><table><caption>' + esc(caption) + "</caption><thead><tr>" +
      "<th>法要名</th><th>数え方</th><th>日付</th><th>和暦</th>" +
      (showWeekend ? "<th>命日より前の直近の土日候補</th>" : "") + "<th>備考</th></tr></thead><tbody>";
    rows.forEach(function (r) {
      h += "<tr><td>" + esc(r.name) + "</td><td>" + esc(r.span) + "</td><td>" + esc(r.date) +
        "</td><td>" + esc(r.wareki) + "</td>" +
        (showWeekend ? "<td>" + esc(r.weekend.length ? r.weekend.join(" / ") : "—") + "</td>" : "") +
        "<td>" + esc(r.note) + "</td></tr>";
    });
    return h + "</tbody></table></div>";
  }
  function render(iso, isExample) {
    var showOptional = $("showOptional").checked;
    var weekend = $("weekend").checked;
    current = C.buildTable(iso, { showOptional: showOptional, weekend: weekend });
    var future = "";
    var today = new Date();
    var todayISO = today.getFullYear() + "-" +
      String(today.getMonth() + 1).padStart(2, "0") + "-" + String(today.getDate()).padStart(2, "0");
    if (!isExample && iso > todayISO) future = '<p class="t-note">これは今日より先の日付です。</p>';
    $("r").innerHTML =
      (isExample ? '<p class="t-note">例: 命日が2023年4月10日の場合の表です。日付を入れると置き換わります。</p>' : "") +
      future +
      "<p><strong>命日: " + esc(current.death) + "（" + esc(current.deathWareki) + "）</strong></p>" +
      '<p class="t-note">三回忌は満2年後（亡くなった年の翌々年）です。「3年後」ではありません。' +
      "日取りの最終確認は、菩提寺や親族の取り決めに合わせてください。</p>" +
      "<h3>忌日法要（命日から数える）</h3>" + tableHtml("忌日法要の一覧", current.kijitsu, weekend) +
      "<h3>年忌法要</h3>" + tableHtml("年忌法要の一覧", current.nenki, weekend) +
      "<p>※将来の改元は考慮していません。年忌の日付の和暦は、令和が続くものとして換算しています。</p>";
  }
  function run() {
    var v = $("deathDate").value;
    var err = C.validate(v);
    $("err").textContent = err;
    if (err) { track("error"); return; }
    render(v, false);
    track($("showOptional").checked ? "optional" : "standard");
  }
  function download(name, text, type) {
    var a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type: type }));
    a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
  }
  document.addEventListener("DOMContentLoaded", function () {
    render("2023-04-10", true);
    $("run").addEventListener("click", run);
    $("deathDate").addEventListener("change", run);
    $("showOptional").addEventListener("change", function () {
      if ($("deathDate").value) run(); else render("2023-04-10", true);
    });
    $("weekend").addEventListener("change", function () {
      if ($("deathDate").value) run(); else render("2023-04-10", true);
    });
    $("copy").addEventListener("click", function () {
      if (!current) return;
      var text = C.toText(current);
      function done() { $("err").textContent = "表をコピーしました。"; }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, function () {
          $("err").textContent = "コピーできませんでした。CSVで保存をお試しください。";
        });
      } else {
        var ta = document.createElement("textarea");
        ta.value = text; document.body.appendChild(ta); ta.select();
        try { document.execCommand("copy"); done(); } catch (e) {
          $("err").textContent = "コピーできませんでした。CSVで保存をお試しください。";
        }
        ta.remove();
      }
      track("copy");
    });
    $("csv").addEventListener("click", function () {
      if (current) download("nenki-hoyo.csv", C.toCsv(current), "text/csv;charset=utf-8");
      track("csv");
    });
    $("print").addEventListener("click", function () { track("print"); window.print(); });
  });
})();
