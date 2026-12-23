/* No.3 海外の電圧・プラグ形状: 画面。入力は端末の外へ送らない。 */
(function () {
  "use strict";
  var C = window.PlugCore;
  var $ = function (id) { return document.getElementById(id); };
  var countries = [];
  var filteredOnce = false;

  function track(mode) {
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push({ event: "kdl_tool_run", tool_id: "world-plug-voltage", mode: mode });
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function mark(m) { return m === "ok" ? "○" : m === "ng" ? "×" : "△"; }

  function run() {
    var country = C.findCountry(countries, $("p-country").value);
    var out = $("p-result");
    if (!country) {
      out.innerHTML = '<p class="t-err">一覧から国を選んでください（この国は未収録の場合があります）。</p>';
      return;
    }
    var sel = $("p-input").value;
    var dmin, dmax;
    if (sel === "custom") { dmin = Number($("p-vmin").value); dmax = Number($("p-vmax").value); }
    else { var p = sel.split("-"); dmin = Number(p[0]); dmax = Number(p[1]); }
    var wattRaw = $("p-watt").value.trim();
    var device = {
      dmin: dmin, dmax: dmax, hz: $("p-hz").value, plug: $("p-plugtype").value,
      watt: wattRaw === "" ? null : Number(wattRaw)
    };
    var err = C.validateDevice(device);
    if (err) { out.innerHTML = '<p class="t-err">' + esc(err) + "</p>"; return; }
    var r = C.judge(device, country);

    var vText = r.volts.map(function (x) {
      var t = x.result === "ok" ? "そのまま使えます" :
        x.result === "down" ? "降圧の変圧器が必要です" : "昇圧の変圧器が必要です";
      return country.name + "の" + x.v + "V: " + t;
    }).join("／");
    if (r.va) vText += "。変圧器の容量の目安は" + r.va.toLocaleString("ja-JP") + "VA以上です（消費電力×1.3を100VA単位に切り上げ）";
    if (r.bigWatt) {
      vText += '。<strong class="t-err">熱を出す大きな機器は変圧器で使う想定にしないでください。現地で購入するか海外対応品をご検討ください。</strong>';
    }
    var hzText = device.hz === "both" ? "50/60Hz両用のため問題ありません" :
      device.hz === "unknown" ? "家電の表示を確認してください。加熱するだけの機器は影響が小さいことが多いとされます" :
      r.hzMark === "ok" ? "周波数が合っています" :
      "周波数が違います。時計・モーター式の機器は誤動作することがあります";
    var plugText = r.plugOk ? "変換プラグは不要です（A・B型のコンセントに差せます）" :
      "変換プラグが必要です。推奨は" + r.recommended + "型です。複数タイプ対応のマルチタイプもあります" +
      (device.plug === "B" ? "。3本足から2本足系の変換では接地（アース）が使えなくなる場合があります" : "");

    out.innerHTML =
      '<p class="t-conclusion">' + esc(country.name) + ": " + esc(r.conclusion) + "</p>" +
      '<div class="t-cards">' +
      '<div class="t-card"><h3>電圧 ' + mark(r.voltageMark) + "</h3><p>" + vText + "</p></div>" +
      '<div class="t-card"><h3>周波数 ' + mark(r.hzMark) + "</h3><p>" + esc(country.hz.join("・") + "Hz。" + hzText) + "</p></div>" +
      '<div class="t-card"><h3>プラグ ' + mark(r.plugMark) + "</h3><p>" + esc("現地のタイプ: " + country.plugs.join("・") + "。" + plugText) + "</p></div>" +
      "</div>" +
      "<p>" + esc(country.name) + "の基本情報: 電圧" + esc(country.v.join("・")) + "V、周波数" +
      esc(country.hz.join("・")) + "Hz、プラグ" + esc(country.plugs.join("・")) + "型（確認日 2026-12-24）。" +
      (country.note ? esc(country.note) + "。" : "") + "</p>" +
      (country.note && country.note.indexOf("資料により異なる") >= 0 ?
        '<p class="t-note">資料により異なります。出発前に現地・宿泊先の案内で確認してください。</p>' : "") +
      "<p>電圧の±10%の許容は規格の値ではなく、この早見表が置く目安です。機器ごとの実際の許容はメーカー表示によります。</p>";
    track(r.mode);
  }

  function filterTable() {
    var q = $("p-filter").value.trim().toLowerCase();
    var region = $("p-region").value;
    var rows = document.querySelectorAll("#p-table tbody tr");
    var shown = 0;
    rows.forEach(function (row) {
      var hit = (!q || row.getAttribute("data-search").indexOf(q) >= 0) &&
        (!region || row.getAttribute("data-region") === region);
      row.hidden = !hit;
      if (hit) shown++;
    });
    $("p-count").textContent = shown + "か国を表示しています";
    if (!filteredOnce) { filteredOnce = true; track("table_filter"); }
  }

  document.addEventListener("DOMContentLoaded", function () {
    fetch("data/countries.json").then(function (res) { return res.json(); }).then(function (data) {
      countries = data.countries;
      var dl = $("p-countries");
      countries.forEach(function (c) {
        var o = document.createElement("option");
        o.value = c.name; o.label = c.en;
        dl.appendChild(o);
      });
    }).catch(function () {
      $("p-result").innerHTML = '<p class="t-err">国データの読み込みに失敗しました。一覧表はそのまま読めます。</p>';
    });
    $("p-input").addEventListener("change", function () {
      $("p-custom").hidden = $("p-input").value !== "custom";
    });
    $("p-run").addEventListener("click", run);
    $("p-filter").addEventListener("input", filterTable);
    $("p-region").addEventListener("change", filterTable);
  });
})();
