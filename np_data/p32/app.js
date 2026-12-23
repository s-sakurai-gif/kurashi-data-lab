"use strict";
(function () {
  var L = window.PrefHousingLib;
  var $ = function (id) { return document.getElementById(id); };
  var DATA;
  try { DATA = JSON.parse($("housingData").textContent); }
  catch (e) { $("count").textContent = "並べ替えは今ご利用いただけません。"; return; }
  if (!DATA.items || DATA.items.length !== 47) {
    $("count").textContent = "並べ替えは今ご利用いただけません。"; return;
  }
  var tracked = false;
  function fmt(n) { return n == null ? "－" : Number(n).toLocaleString("ja-JP"); }
  function pct(n) { return n == null ? "－" : Number(n).toFixed(1); }
  function signed(n) { return (n > 0 ? "+" : "") + n.toFixed(1); }
  function rowHtml(it, rank, maxRate, showPrev) {
    var diff = L.diffTenths(it.vacant_rate, it.prev.vacant_rate) / 10;
    var bar = Math.round(it.vacant_rate / maxRate * 100);
    return "<tr><td>" + (rank == null ? "－" : rank) + "</td><th>" + it.name + "</th><td>" +
      fmt(it.total_h_k) + "</td><td>" + fmt(it.vacant_k) + '</td><td class="ph-rate" style="--w:' +
      bar + '%">' + pct(it.vacant_rate) + "</td>" +
      (showPrev ? "<td>" + signed(diff) + "</td>" : "") +
      "<td>" + pct(it.excl_vacant_rate) + "</td><td>" + pct(it.owner_rate) + "</td>" +
      (showPrev ? "<td>" + fmt(it.prev.rent) + "</td><td>" + Number(it.prev.floor_area).toFixed(2) + "</td>" : "") +
      "</tr>";
  }
  function render() {
    var key = $("sortkey").value, dir = document.querySelector('input[name="sortdir"]:checked').value;
    var showPrev = $("showprev").checked;
    var filtered = L.searchItems(DATA.items, $("q").value, $("region").value);
    var sorted = L.sortItems(filtered, key, dir);
    var ranks = L.ranks(sorted, key);
    var maxRate = Math.max.apply(null, DATA.items.map(function (i) { return i.vacant_rate; }));
    $("count").textContent = "47件中 " + sorted.length + " 件を表示しています。";
    document.querySelectorAll("[data-prev-col]").forEach(function (el) { el.hidden = !showPrev; });
    $("tbody").innerHTML = sorted.length ?
      sorted.map(function (it, i) { return rowHtml(it, key === "code" ? null : ranks[i], maxRate, showPrev); }).join("") :
      '<tr><td colspan="10">見つかりません</td></tr>';
    try {
      var hash = "#sort=" + key + "&dir=" + dir + "&region=" + encodeURIComponent($("region").value) +
        "&q=" + encodeURIComponent($("q").value) + "&showprev=" + (showPrev ? "1" : "0");
      history.replaceState(null, "", hash);
    } catch (e) {}
    if (!tracked) {
      tracked = true;
      try { window.dataLayer = window.dataLayer || [];
        window.dataLayer.push({ event: "tool_run", tool_slug: "pref-housing-rent-vacancy" }); } catch (e) {}
    }
  }
  function applyHash() {
    var h = {};
    location.hash.replace(/^#/, "").split("&").forEach(function (kv) {
      var p = kv.split("="); if (p.length === 2) h[p[0]] = decodeURIComponent(p[1]);
    });
    if (h.sort && $("sortkey").querySelector('option[value="' + h.sort + '"]')) $("sortkey").value = h.sort;
    if (h.dir === "asc" || h.dir === "desc") {
      document.querySelector('input[name="sortdir"][value="' + h.dir + '"]').checked = true;
    }
    if (h.region) $("region").value = h.region;
    if (h.q) $("q").value = h.q;
    if (h.showprev === "0") $("showprev").checked = false;
  }
  $("sortkey").addEventListener("change", function () {
    var key = $("sortkey").value;
    document.querySelector('input[name="sortdir"][value="' + (key === "code" ? "asc" : "desc") + '"]').checked = true;
    render();
  });
  ["region", "showprev"].forEach(function (id) { $(id).addEventListener("change", render); });
  Array.prototype.forEach.call(document.querySelectorAll('input[name="sortdir"]'), function (r) {
    r.addEventListener("change", render);
  });
  $("q").addEventListener("input", render);
  Array.prototype.forEach.call(document.querySelectorAll("th[data-sort]"), function (th) {
    th.addEventListener("click", function () {
      $("sortkey").value = th.getAttribute("data-sort");
      document.querySelector('input[name="sortdir"][value="desc"]').checked = true;
      render();
    });
  });
  $("csv").addEventListener("click", function () {
    var blob = new Blob([L.buildCsv(DATA.national, DATA.items)], { type: "text/csv" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "都道府県別_住宅統計_2023.csv";
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
    try { window.dataLayer.push({ event: "tool_output", tool_slug: "pref-housing-rent-vacancy", format: "csv" }); } catch (e) {}
  });
  applyHash();
  render();
})();
