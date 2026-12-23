"use strict";
/* No.15 画面側。入力はこの端末の中だけで計算し、送信・保存しない。 */
(function () {
  var C = window.WaterHeaterCore;
  var $ = function (id) { return document.getElementById(id); };
  var FIELDS = Object.keys(C.RANGES);
  var NAMES = { A: "nameA", B: "nameB", C: "nameC" };
  var COLORS = { A: "#b12704", B: "#007185", C: "#067d62" };
  var DASH = { A: "", B: "6 3", C: "2 3" };

  function fmt(n) { return Math.round(n).toLocaleString("ja-JP"); }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function read() {
    var inp = {};
    FIELDS.forEach(function (k) { inp[k] = $(k).value; });
    return inp;
  }
  function chart(totals, names) {
    var W = 720, H = 300, L = 78, R = 12, T = 14, B = 34;
    var max = 0;
    ["A", "B", "C"].forEach(function (x) {
      totals[x].series.forEach(function (v) { if (v > max) max = v; });
    });
    var step = Math.pow(10, Math.floor(Math.log10(max)));
    var ymax = Math.ceil(max / step) * step;
    function X(n) { return L + (n - 1) / 29 * (W - L - R); }
    function Y(v) { return T + (1 - v / ymax) * (H - T - B); }
    var s = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" ' +
      'aria-label="1年から30年までの総額の推移グラフ" style="width:100%;height:auto">';
    for (var i = 0; i <= 4; i++) {
      var v = ymax * i / 4, y = Y(v);
      s += '<line x1="' + L + '" y1="' + y + '" x2="' + (W - R) + '" y2="' + y +
        '" stroke="#d5d9d9"/><text x="' + (L - 6) + '" y="' + (y + 4) +
        '" text-anchor="end" font-size="11" fill="#565959">' +
        (v >= 10000 ? Math.round(v / 10000) + "万円" : fmt(v)) + "</text>";
    }
    [1, 5, 10, 15, 20, 25, 30].forEach(function (n) {
      s += '<text x="' + X(n) + '" y="' + (H - 10) + '" text-anchor="middle" ' +
        'font-size="11" fill="#565959">' + n + "年</text>";
    });
    ["A", "B", "C"].forEach(function (x) {
      var pts = totals[x].series.map(function (v, i) {
        return X(i + 1).toFixed(1) + "," + Y(v).toFixed(1);
      }).join(" ");
      s += '<polyline points="' + pts + '" fill="none" stroke="' + COLORS[x] +
        '" stroke-width="2.5"' + (DASH[x] ? ' stroke-dasharray="' + DASH[x] + '"' : "") + "/>";
    });
    s += "</svg>";
    s += '<p class="wh-legend">' + ["A", "B", "C"].map(function (x) {
      return '<span style="color:' + COLORS[x] + '">━━</span> ' + esc(names[x]);
    }).join("　") + "</p>";
    s += "<p>耐用年数を過ぎた翌年に買い替え費が加わるため、線に段差が出ます。</p>";
    return s;
  }

  function run() {
    var inp = read();
    var out = C.calc(inp);
    FIELDS.forEach(function (k) {
      var e = $("err-" + k);
      if (e) e.textContent = out.errors[k] || "";
    });
    var r = $("r");
    if (Object.keys(out.errors).length) {
      r.innerHTML = '<p class="wh-warn">入力を確認してください（赤字の欄）。</p>';
      return;
    }
    var years = Number(inp.years);
    var names = {};
    ["A", "B", "C"].forEach(function (x) {
      names[x] = $(NAMES[x]).value.trim() || { A: "ガス給湯器", B: "エコキュート", C: "ハイブリッド" }[x];
    });
    var sorted = ["A", "B", "C"].sort(function (a, b) {
      return out.totals[a].years - out.totals[b].years;
    });
    var best = sorted[0], second = sorted[1];
    var html = '<p class="result">' + years + "年の総額が最も低いのは" + esc(names[best]) +
      "（" + fmt(out.totals[best].years) + "円）。次点との差は" +
      fmt(out.totals[second].years - out.totals[best].years) + "円です。</p>";
    html += '<div class="twrap"><table><thead><tr><th>方式</th><th>年間の光熱費</th><th>' +
      years + '年の総額</th><th>10年の総額</th><th>15年の総額</th></tr></thead><tbody>';
    ["A", "B", "C"].forEach(function (x) {
      html += "<tr" + (x === best ? ' class="wh-best"' : "") + "><th scope=\"row\">" +
        esc(names[x]) + (x === best ? "（この条件で総額が最も低い）" : "") + "</th><td>" +
        fmt(out.annual[x].cost) + "円</td><td>" + fmt(out.totals[x].years) + "円</td><td>" +
        fmt(out.totals[x].y10) + "円</td><td>" + fmt(out.totals[x].y15) + "円</td></tr>";
    });
    html += "</tbody></table></div>";
    html += "<p>初めて" + esc(names.B) + "が" + esc(names.A) + "以下になる年: " +
      (out.crossB ? out.crossB + "年目" : "30年以内には逆転しません") + "<br>" +
      "初めて" + esc(names.C) + "が" + esc(names.A) + "以下になる年: " +
      (out.crossC ? out.crossC + "年目" : "30年以内には逆転しません") + "</p>";
    html += chart(out.totals, names);
    var a = out.annual;
    html += "<details><summary>計算の中身</summary><ul>" +
      "<li>年間の給湯熱量: " + a.Q.toFixed(1) + " MJ（" + a.Qkwh.toFixed(1) + " kWh換算）</li>" +
      "<li>" + esc(names.A) + ": ガス " + a.A.gas.toFixed(1) + " ㎥/年</li>" +
      "<li>" + esc(names.B) + ": 電気 " + a.B.elec.toFixed(1) + " kWh/年</li>" +
      "<li>" + esc(names.C) + ": 電気 " + a.C.elec.toFixed(1) + " kWh/年、ガス " +
      a.C.gas.toFixed(1) + " ㎥/年</li></ul>" +
      "<p>表示は円単位に四捨五入しています。年間光熱費と総額を別々に丸めるため、" +
      "表示された年間光熱費×年数と総額が数円ずれることがあります。</p></details>";
    out.notes.forEach(function (n) { html += '<p class="wh-warn">' + esc(n) + "</p>"; });
    r.innerHTML = html;
  }

  $("run").addEventListener("click", run);
  $("reset").addEventListener("click", function () {
    FIELDS.forEach(function (k) { $(k).value = C.DEFAULTS[k]; });
    $("gastype").value = "city";
    $("gasmj").readOnly = true;
    run();
  });
  $("gastype").addEventListener("change", function () {
    if (this.value === "city") { $("gasmj").value = 45; $("gasmj").readOnly = true; }
    else $("gasmj").readOnly = false;
  });
  run();
})();
