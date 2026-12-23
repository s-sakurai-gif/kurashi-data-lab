"use strict";
(function () {
  var L = window.CopierLib;
  var $ = function (id) { return document.getElementById(id); };
  var KEYS = L.FIELDS.map(function (f) { return f[0]; });
  function yen(x) { return Math.round(x).toLocaleString("ja-JP") + "円"; }
  function run() {
    var v = { taxMode: document.querySelector('input[name="taxMode"]:checked').value };
    KEYS.forEach(function (k) { v[k] = L.parseNum($(k).value); });
    var errors = L.validate(v);
    KEYS.forEach(function (k) {
      var e = $("err-" + k);
      if (e) e.textContent = errors[k] || "";
      $(k).setAttribute("aria-invalid", errors[k] ? "true" : "false");
    });
    if (Object.keys(errors).length) { $("r").innerHTML = ""; return; }
    var r = L.calc(v);
    try { window.dataLayer = window.dataLayer || [];
      window.dataLayer.push({ event: "tool_run", tool_slug: "copier-lease-vs-buy", mode: "calc" }); } catch (e) {}
    var leaseWin = r.lease.exTax < r.buy.exTax, buyWin = r.buy.exTax < r.lease.exTax;
    function row(name, p, win) {
      return "<tr><th>" + name + (win ? ' <span class="cp-badge">安い</span>' : "") + "</th><td>" +
        yen(p.exTax) + "</td><td>" + yen(p.inTax) + "</td><td>" + yen(p.perMonth) + "</td><td>" +
        (p.perSheet == null ? "－" : p.perSheet.toFixed(2) + "円") + "</td></tr>";
    }
    var diffDisp = Math.abs(Math.round(r.lease.exTax) - Math.round(r.buy.exTax));
    var diffText = diffDisp === 0 ? "総額は同額です。" :
      v.term + "か月の総額は、" + (leaseWin ? "リース" : "購入") + "のほうが" +
      diffDisp.toLocaleString("ja-JP") + "円安い計算です（税抜）。";
    var b = r.breakdown;
    var beText;
    if (r.allZero) beText = "条件が同じため、枚数が変わっても同額です。";
    else if (r.breakeven == null) {
      beText = "月間枚数が0〜10倍の範囲では、常に" + (r.diffAt1 < 0 ? "リース" : "購入") + "が安い計算です。";
      if (Math.abs(r.diffAt1) < 0.5) beText = "入力した枚数では同額で、0〜10倍の範囲で符号は変わりません。";
    } else {
      var mono = Math.round(v.sb * r.breakeven), color = Math.round(v.sc * r.breakeven);
      var above = r.leaseAt(r.breakeven + 0.01) > r.buyAt(r.breakeven + 0.01) ? "購入" : "リース";
      beText = "月間枚数が今の約" + r.breakeven.toFixed(2) + "倍（白黒約" + mono.toLocaleString("ja-JP") +
        "枚・カラー約" + color.toLocaleString("ja-JP") + "枚）より多いと" + above + "が有利になります。" +
        (r.breakeven > 3 ? "分岐点はグラフの3倍より右にあります。" : "");
      if (v.sb + v.sc === 0) beText = "印刷枚数が0のため、分岐点は枚数では表せません。";
    }
    var rowsHtml = r.rows.map(function (row) {
      return "<tr><td>×" + row.x + "</td><td>" + yen(row.lease) + "</td><td>" + yen(row.buy) +
        "</td><td>" + (row.diff === 0 ? "同額" : (row.diff < 0 ? "リースが" : "購入が") +
        Math.abs(Math.round(row.diff)).toLocaleString("ja-JP") + "円安い") + "</td></tr>";
    }).join("");
    $("r").innerHTML =
      "<h2>比較結果</h2><p class=\"cp-sum\">" + diffText + "</p>" +
      '<div class="twrap"><table><thead><tr><th>方式</th><th>総額（税抜）</th><th>総額（税込）</th>' +
      "<th>月あたり（税抜）</th><th>1枚あたり（税抜）</th></tr></thead><tbody>" +
      row("リース", r.lease, leaseWin) + row("購入", r.buy, buyWin) + "</tbody></table></div>" +
      (v.sb + v.sc === 0 ? "<p>枚数が0のため、1枚あたり単価は計算できません。</p>" : "") +
      "<h3>内訳（税抜）</h3><div class=\"twrap\"><table><thead><tr><th>項目</th><th>リース</th><th>購入</th></tr></thead><tbody>" +
      "<tr><td>本体／リース料×月数</td><td>" + yen(b.leaseMain) + "</td><td>" + yen(b.buyMain) + "</td></tr>" +
      "<tr><td>保守固定額×月数</td><td>" + yen(b.leaseFix) + "</td><td>" + yen(b.buyFix) + "</td></tr>" +
      "<tr><td>白黒カウンター計</td><td>" + yen(b.leaseMono) + "</td><td>" + yen(b.buyMono) + "</td></tr>" +
      "<tr><td>カラーカウンター計</td><td>" + yen(b.leaseColor) + "</td><td>" + yen(b.buyColor) + "</td></tr>" +
      "<tr><td>売却見込み額（差し引き）</td><td>－</td><td>" + yen(b.resale) + "</td></tr>" +
      "</tbody></table></div>" +
      "<h3>印刷枚数が変わった場合</h3><p>" + beText + "</p>" +
      '<div class="twrap"><table><thead><tr><th>月間枚数の倍率</th><th>リース総額（税抜）</th>' +
      "<th>購入総額（税抜）</th><th>差額</th></tr></thead><tbody>" + rowsHtml + "</tbody></table></div>" +
      '<canvas id="chart" width="640" height="360" role="img" aria-label="月間枚数の倍率と総額の折れ線グラフ"></canvas>' +
      "<p>グラフの線: 青＝リース、赤＝購入。横軸は月間枚数の倍率（0〜3倍）、縦軸は総額（税抜）です。</p>" +
      '<p><button type="button" id="printBtn">この結果を印刷</button></p>';
    drawChart(r);
    $("printBtn").addEventListener("click", function () {
      try { window.dataLayer.push({ event: "tool_output", tool_slug: "copier-lease-vs-buy", format: "print" }); } catch (e) {}
      window.print();
    });
  }
  function drawChart(r) {
    var c = $("chart"); if (!c || !c.getContext) return;
    var ctx = c.getContext("2d"), W = c.width, H = c.height, pad = 56;
    var maxY = 0, x, i;
    for (i = 0; i <= 30; i++) { x = i / 10; maxY = Math.max(maxY, r.leaseAt(x), r.buyAt(x)); }
    if (maxY <= 0) maxY = 1;
    ctx.clearRect(0, 0, W, H);
    ctx.strokeStyle = "#888"; ctx.fillStyle = "#333"; ctx.font = "12px sans-serif";
    ctx.beginPath(); ctx.moveTo(pad, 10); ctx.lineTo(pad, H - 34); ctx.lineTo(W - 10, H - 34); ctx.stroke();
    ctx.fillText("総額（税抜）最大 約" + Math.round(maxY).toLocaleString("ja-JP") + "円", pad, 20);
    [0, 1, 2, 3].forEach(function (v) {
      var px = pad + (W - pad - 14) * v / 3;
      ctx.fillText("×" + v, px - 8, H - 16);
    });
    [["leaseAt", "#1d4e89", "リース"], ["buyAt", "#b12704", "購入"]].forEach(function (s, si) {
      ctx.strokeStyle = s[1]; ctx.lineWidth = 2.5; ctx.beginPath();
      for (i = 0; i <= 60; i++) {
        x = i / 20;
        var px = pad + (W - pad - 14) * x / 3;
        var py = (H - 34) - (H - 64) * r[s[0]](x) / maxY;
        if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      }
      ctx.stroke();
      ctx.fillStyle = s[1]; ctx.fillText(s[2], W - 90, 34 + si * 18);
    });
  }
  $("run").addEventListener("click", run);
  document.querySelector(".tool").addEventListener("keydown", function (e) {
    if (e.key === "Enter" && e.target.tagName === "INPUT") { e.preventDefault(); run(); }
  });
})();
