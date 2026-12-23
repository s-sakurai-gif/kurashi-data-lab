"use strict";
/* No.13 画面側。検索語は送信しない。data.json は同一オリジンから遅延読み込み。 */
(function () {
  var C = window.HouseholdCore;
  var $ = function (id) { return document.getElementById(id); };
  var data = null, loading = null, currentName = null, showAll = false;

  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function fmtVal(v, unit) {
    var s = unit === "円" ? Math.round(v).toLocaleString("ja-JP")
      : Number(v).toLocaleString("ja-JP", { maximumFractionDigits: 2 });
    return s + unit;
  }
  function load() {
    if (data) return Promise.resolve(data);
    if (!loading) {
      loading = fetch("data.json").then(function (r) {
        if (!r.ok) throw new Error("http " + r.status);
        return r.json();
      }).then(function (d) { data = d; return d; })
        .catch(function (e) {
          loading = null;
          $("r").innerHTML = "<p>データを読めませんでした。再読み込みしてください。" +
            "下の代表的な品目の表はそのまま読めます。</p>";
          throw e;
        });
    }
    return loading;
  }
  function metric() {
    var el = document.querySelector('input[name="metric"]:checked');
    return el ? el.value : "amount";
  }
  function renderItem() {
    if (!data || !currentName) return;
    var m = metric();
    var it = C.findItem(data.items, currentName, m) ||
             C.findItem(data.items, currentName, "amount");
    if (!it) return;
    var qty = C.findItem(data.items, currentName, "qty");
    $("metricQtyWrap").style.display = qty ? "" : "none";
    if (!qty && m === "qty") {
      document.querySelector('input[name="metric"][value="amount"]').checked = true;
      m = "amount"; it = C.findItem(data.items, currentName, "amount");
    }
    var values = it.ranks.map(function (r) { return r[1]; });
    var ranks = C.competitionRanks(values);
    var max = values[0] || 1;
    var rows = it.ranks.slice(0, showAll ? 52 : 10).map(function (r, i) {
      var ratio = C.ratioPct(r[1], it.national);
      return "<tr><td>" + ranks[i] + "位</td><td>" + esc(data.cities[r[0]]) +
        '</td><td><span class="hs-bar" style="width:' +
        Math.max(2, r[1] / max * 100).toFixed(1) + '%"></span>' +
        fmtVal(r[1], it.unit) + "</td><td>" +
        (ratio === null ? "—" : ratio.toFixed(1) + "%") + "</td></tr>";
    }).join("");
    $("r").innerHTML =
      "<h3>" + esc(it.name) + "の" + (m === "amount" ? "年間支出額" : "購入数量") +
      "ランキング（" + esc(data.meta.label) + "）</h3>" +
      "<p>全国平均: " + fmtVal(it.national, it.unit) + "</p>" +
      '<div class="twrap"><table><thead><tr><th>順位</th><th>市</th><th>' +
      (m === "amount" ? "年間支出額" : "購入数量") +
      "</th><th>全国平均との比</th></tr></thead><tbody>" + rows + "</tbody></table></div>" +
      (showAll ? "" : '<button type="button" id="showAll">52市すべて見る</button>');
    var btn = $("showAll");
    if (btn) btn.addEventListener("click", function () { showAll = true; renderItem(); });
  }
  function renderCity() {
    if (!data) return;
    var idx = Number($("city").value);
    var view = C.cityView(data, idx);
    function table(title, list, emptyMsg) {
      if (!list.length) return "<h3>" + esc(title) + "</h3><p>" + esc(emptyMsg) + "</p>";
      var rows = list.map(function (x) {
        return "<tr><td>" + x.rank + "位</td><td>" + esc(x.name) + "</td><td>" +
          fmtVal(x.value, "円") + "</td><td>" +
          (x.ratio === null ? "—" : x.ratio.toFixed(1) + "%") + "</td></tr>";
      }).join("");
      return "<h3>" + esc(title) + '</h3><div class="twrap"><table><thead><tr>' +
        "<th>順位</th><th>品目</th><th>年間支出額</th><th>全国平均との比</th></tr></thead>" +
        "<tbody>" + rows + "</tbody></table></div>";
    }
    var cityName = data.cities[idx];
    $("cityResult").innerHTML =
      table(cityName + "が1位の品目（金額）", view.first,
            "この市が1位の品目はありません。") +
      table(cityName + "が上位3位以内の品目（1位を除く）", view.top3,
            "上位3位以内の品目はありません。");
  }
  function choose(name) {
    currentName = name; showAll = false;
    $("q").value = name;
    $("suggest").innerHTML = "";
    load().then(renderItem).catch(function () {});
  }
  var activeIdx = -1;
  function suggest() {
    var q = $("q").value;
    if (!q.trim()) { $("suggest").innerHTML = ""; return; }
    load().then(function () {
      var hits = C.searchNames(data.items, q, 10);
      var html;
      if (hits.length) {
        html = hits.map(function (n, i) {
          return '<li role="option" data-name="' + esc(n) + '" id="sug-' + i + '">' +
            esc(n) + "</li>";
        }).join("");
      } else {
        var near = C.suggestNames(data.items, q, 3);
        html = near.length
          ? '<li class="hs-none">もしかして: ' + near.map(function (n) {
              return '<button type="button" class="hs-chip" data-name="' + esc(n) +
                '">' + esc(n) + "</button>";
            }).join(" ") + "</li>"
          : '<li class="hs-none">見つかりません。品目名の一部で試してください。</li>';
      }
      $("suggest").innerHTML = html;
      activeIdx = -1;
      Array.prototype.forEach.call($("suggest").querySelectorAll("[data-name]"),
        function (el) {
          el.addEventListener("click", function () { choose(el.getAttribute("data-name")); });
        });
    }).catch(function () {});
  }
  $("q").addEventListener("input", suggest);
  $("q").addEventListener("focus", function () { load().catch(function () {}); });
  $("q").addEventListener("keydown", function (e) {
    var items = $("suggest").querySelectorAll("li[data-name]");
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      activeIdx += e.key === "ArrowDown" ? 1 : -1;
      if (activeIdx < 0) activeIdx = items.length - 1;
      if (activeIdx >= items.length) activeIdx = 0;
      Array.prototype.forEach.call(items, function (el, i) {
        el.classList.toggle("hs-active", i === activeIdx);
      });
    } else if (e.key === "Enter") {
      e.preventDefault();
      if (items[activeIdx]) choose(items[activeIdx].getAttribute("data-name"));
      else if (items[0]) choose(items[0].getAttribute("data-name"));
    }
  });
  Array.prototype.forEach.call(document.querySelectorAll('input[name="metric"]'),
    function (el) { el.addEventListener("change", renderItem); });
  $("tabItem").addEventListener("click", function () {
    $("viewItem").hidden = false; $("viewCity").hidden = true;
    $("tabItem").setAttribute("aria-selected", "true");
    $("tabCity").setAttribute("aria-selected", "false");
  });
  $("tabCity").addEventListener("click", function () {
    $("viewItem").hidden = true; $("viewCity").hidden = false;
    $("tabItem").setAttribute("aria-selected", "false");
    $("tabCity").setAttribute("aria-selected", "true");
    load().then(function () {
      if (!$("city").options.length) {
        $("city").innerHTML = data.cities.map(function (c, i) {
          return '<option value="' + i + '">' + esc(c) + "</option>";
        }).join("");
      }
      renderCity();
    }).catch(function () {});
  });
  $("city").addEventListener("change", renderCity);
  Array.prototype.forEach.call(document.querySelectorAll("[data-item]"), function (el) {
    el.addEventListener("click", function () { choose(el.getAttribute("data-item")); });
  });
})();
