"use strict";
/* No.36 年別行事日: 画面側。年だけを扱い、送信しない。 */
(function () {
  var data = window.KdlEventsData;
  var WDAY = "日月火水木金土", runs = 0;
  function el(id) { return document.getElementById(id); }
  function track(name, params) {
    window.dataLayer = window.dataLayer || [];
    var o = { event: name, page_path: location.pathname };
    for (var k in params) o[k] = params[k];
    window.dataLayer.push(o);
  }
  function parse(s) { var p = s.split("-"); return { y: +p[0], m: +p[1], d: +p[2] }; }
  function fmt(s) {
    var p = parse(s), w = WDAY[new Date(Date.UTC(p.y, p.m - 1, p.d)).getUTCDay()];
    return p.y + "年" + p.m + "月" + p.d + "日（" + w + "）";
  }
  function rows(y) {
    var e = data.years[String(y)];
    if (!e) return [];
    var checked = (data.checked[String(y)] || []);
    function badge(key) {
      return checked.indexOf(key) >= 0 ? "暦要項と照合済み" : "計算値";
    }
    var r = [
      ["節分", e.setsubun, "恵方は" + e.eho.dir + "（" + e.eho.gan + "の年）・" + badge("setsubun")],
      ["恵方", null, e.eho.dir],
      ["春の彼岸入り", e.haru.in, badge("haru")],
      ["春分の日（彼岸の中日）", e.haru.mid, "祝日・" + badge("haru")],
      ["春の彼岸明け", e.haru.out, badge("haru")],
      ["夏の土用入り", e.doyo.in, badge("doyo_in")]
    ];
    e.doyo.ushi.forEach(function (u, i) {
      r.push(["土用の丑の日" + (e.doyo.ushi.length > 1 ? (i === 0 ? "（一の丑）" : "（二の丑）") : ""),
              u, "算出値（暦要項には載りません）"]);
    });
    r.push(["夏の土用明け", e.doyo.out, badge("doyo_out")]);
    r.push(["十五夜（中秋の名月）", e.jugoya, "算出値（暦要項には載りません）。満月の日とずれる年があります"]);
    r.push(["秋の彼岸入り", e.aki.in, badge("aki")]);
    r.push(["秋分の日（彼岸の中日）", e.aki.mid, "祝日・" + badge("aki")]);
    r.push(["秋の彼岸明け", e.aki.out, badge("aki")]);
    r.push(["冬至", e.toji, badge("toji")]);
    return r;
  }
  function todayJst() {
    try {
      return new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Tokyo" }).format(new Date());
    } catch (e) { return new Date().toISOString().slice(0, 10); }
  }
  function nextEvent() {
    var today = todayJst(), best = null;
    Object.keys(data.years).forEach(function (y) {
      rows(+y).forEach(function (r) {
        if (!r[1] || r[0] === "恵方") return;
        if (r[1] >= today && (!best || r[1] < best[1])) best = r;
      });
    });
    return { today: today, best: best };
  }
  var ne = nextEvent();
  if (ne.best) {
    var p = parse(ne.best[1]), t = parse(ne.today);
    var days = Math.round((Date.UTC(p.y, p.m - 1, p.d) - Date.UTC(t.y, t.m - 1, t.d)) / 86400000);
    el("next").innerHTML = "<h2>次の行事</h2><p><strong>" + ne.best[0] + "</strong> " +
      fmt(ne.best[1]) + (days === 0 ? "（今日）" : "（あと" + days + "日）") + "</p>";
  }
  var select = el("year");
  var params = new URLSearchParams(location.search);
  var yParam = params.get("y");
  var year = ne.best ? parse(ne.best[1]).y : 2027;
  if (yParam !== null) {
    if (/^\d{4}$/.test(yParam) && +yParam >= 2020 && +yParam <= 2040) year = +yParam;
    else el("msg").textContent = "2020〜2040年の範囲で選んでください。";
  }
  function render(y) {
    select.value = String(y);
    el("prev-year").disabled = y <= 2020;
    el("next-year").disabled = y >= 2040;
    var html = "<table><thead><tr><th>行事</th><th>日付</th><th>補足</th></tr></thead><tbody>";
    rows(y).forEach(function (r) {
      html += "<tr><th>" + r[0] + "</th><td>" + (r[1] ? fmt(r[1]) : "—") +
              "</td><td>" + r[2] + "</td></tr>";
    });
    el("tbl-year").innerHTML = html + "</tbody></table>";
    // 比較表（5年分）
    var start = Math.min(y, 2036), years = [0, 1, 2, 3, 4].map(function (i) { return start + i; });
    var names = ["節分", "春の彼岸入り", "春分の日", "夏の土用入り", "土用の丑の日",
                 "十五夜", "秋の彼岸入り", "秋分の日", "冬至"];
    function cell(yy, name) {
      var e = data.years[String(yy)];
      var map = { "節分": e.setsubun, "春の彼岸入り": e.haru.in, "春分の日": e.haru.mid,
                  "夏の土用入り": e.doyo.in, "十五夜": e.jugoya,
                  "秋の彼岸入り": e.aki.in, "秋分の日": e.aki.mid, "冬至": e.toji };
      if (name === "土用の丑の日")
        return e.doyo.ushi.map(function (u) { var p = parse(u); return p.m + "/" + p.d; }).join("・");
      var p = parse(map[name]); return p.m + "/" + p.d;
    }
    var mh = "<table><thead><tr><th>行事</th>" + years.map(function (yy) {
      return "<th" + (yy === y ? " class=\"sel\"" : "") + ">" + yy + "年</th>"; }).join("") +
      "</tr></thead><tbody>";
    names.forEach(function (name) {
      mh += "<tr><th>" + name + "</th>" + years.map(function (yy) {
        return "<td" + (yy === y ? " class=\"sel\"" : "") + ">" + cell(yy, name) + "</td>";
      }).join("") + "</tr>";
    });
    el("tbl-multi").innerHTML = mh + "</tbody></table>";
    try { history.replaceState(null, "", "?y=" + y); } catch (e) {}
  }
  select.addEventListener("change", function () {
    render(+select.value);
    if (runs < 5) { runs++; track("tool_run", { tool: "year-events-dates", variant: "year_change" }); }
  });
  el("prev-year").addEventListener("click", function () { render(+select.value - 1); });
  el("next-year").addEventListener("click", function () { render(+select.value + 1); });
  el("btn-copy").addEventListener("click", function () {
    var y = +select.value;
    var text = y + "年の行事日\n" + rows(y).filter(function (r) { return r[1]; })
      .map(function (r) { return r[0] + "\t" + r[1] + "（" +
        WDAY[new Date(Date.UTC(...r[1].split("-").map(function (v, i) { return i === 1 ? +v - 1 : +v; }))).getUTCDay()] + "）"; })
      .join("\n");
    if (navigator.clipboard) navigator.clipboard.writeText(text).then(function () {
      el("msg").textContent = "コピーしました。";
      track("tool_save", { tool: "year-events-dates", format: "copy" });
    });
  });
  el("btn-ics").addEventListener("click", function () {
    var y = +select.value, e = data.years[String(y)];
    var stamp = new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d+/, "");
    var events = [["節分", e.setsubun, "setsubun"], ["春の彼岸入り", e.haru.in, "haru_in"],
      ["春分の日", e.haru.mid, "haru_mid"], ["夏の土用入り", e.doyo.in, "doyo_in"],
      ["十五夜", e.jugoya, "jugoya"], ["秋の彼岸入り", e.aki.in, "aki_in"],
      ["秋分の日", e.aki.mid, "aki_mid"], ["冬至", e.toji, "toji"]];
    e.doyo.ushi.forEach(function (u, i) {
      events.push(["土用の丑の日" + (e.doyo.ushi.length > 1 ? (i === 0 ? "（一の丑）" : "（二の丑）") : ""),
                   u, "doyo_ushi_" + (i + 1)]);
    });
    var lines = ["BEGIN:VCALENDAR", "VERSION:2.0",
      "PRODID:-//kurashidatalab.com//year-events-dates//JA", "CALSCALE:GREGORIAN"];
    events.forEach(function (ev) {
      var p = parse(ev[1]);
      var end = new Date(Date.UTC(p.y, p.m - 1, p.d + 1));
      var endStr = end.getUTCFullYear() + String(end.getUTCMonth() + 1).padStart(2, "0") +
                   String(end.getUTCDate()).padStart(2, "0");
      lines.push("BEGIN:VEVENT",
        "UID:year-events-dates-" + y + "-" + ev[2] + "@kurashidatalab.com",
        "DTSTAMP:" + stamp,
        "DTSTART;VALUE=DATE:" + ev[1].replace(/-/g, ""),
        "DTEND;VALUE=DATE:" + endStr,
        "SUMMARY:" + ev[0].replace(/([,;\\])/g, "\\$1"), "END:VEVENT");
    });
    lines.push("END:VCALENDAR");
    var blob = new Blob([lines.join("\r\n") + "\r\n"], { type: "text/calendar;charset=utf-8" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = "gyouji-" + y + ".ics";
    document.body.appendChild(a); a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
    track("tool_save", { tool: "year-events-dates", format: "ics" });
  });
  render(year);
})();
