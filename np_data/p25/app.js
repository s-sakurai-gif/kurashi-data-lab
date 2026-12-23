/* 年別の連休カレンダー: 連休の長さでの絞り込み（表示の切り替えのみ。通信なし・保存なし） */
(function () {
  "use strict";
  var TOOL = "renkyu-calendar-by-year";
  function track(name, params) {
    params = params || {};
    params.page_path = location.pathname;
    try {
      window.dataLayer = window.dataLayer || [];
      var d = { event: name };
      for (var k in params) d[k] = params[k];
      window.dataLayer.push(d);
    } catch (e) {}
  }

  var sel = document.getElementById("cr-min");
  var msg = document.getElementById("r");

  function apply(min) {
    var rows = document.querySelectorAll("tr[data-days]");
    var i, shown = 0;
    for (i = 0; i < rows.length; i++) {
      var show = parseInt(rows[i].getAttribute("data-days"), 10) >= min;
      rows[i].hidden = !show;
      if (show) shown++;
    }
    var blocks = document.querySelectorAll(".cr-block");
    for (i = 0; i < blocks.length; i++) {
      blocks[i].hidden = blocks[i].querySelectorAll("tr[data-days]:not([hidden])").length === 0;
    }
    if (msg) {
      msg.textContent = min > 3 ? "連休の長さが" + min + "日以上の行だけを表示しています（" + shown + "行）。" : "";
    }
  }

  if (sel) {
    sel.addEventListener("change", function () {
      var n = parseInt(sel.value, 10);
      if (!(n >= 3 && n <= 5)) n = 3;
      apply(n);
      track("tool_run", { tool: TOOL, ok: 1, value: n });
    });
  }

  document.addEventListener("click", function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest("a") : null;
    if (!a) return;
    if (a.closest && a.closest('nav[aria-label="年"]')) {
      track("nav_year", { tool: TOOL, year: (a.getAttribute("href") || "").replace("#y", "") });
      return;
    }
    var rel = a.getAttribute("rel") || "";
    if (/(^|\s)sponsored(\s|$)/.test(rel)) {
      var all = document.querySelectorAll("a[rel~=sponsored]");
      var slot = 0;
      for (var i = 0; i < all.length; i++) if (all[i] === a) slot = i + 1;
      track("affiliate_click", { tool: TOOL, slot: slot });
    }
  });
})();
