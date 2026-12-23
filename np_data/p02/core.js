/* PDF黒塗りツールの純粋な関数群（画面・pdf.js・pdf-lib に依存しない）。
   ブラウザでは window.RedactCore、Node では module.exports として使う。 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.RedactCore = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  var LIMITS = {
    maxBytes: 50 * 1024 * 1024,
    maxPages: 200,
    maxRectsPerPage: 100,
    maxRasterPages: 60,
    maxSide: 8000,
    maxArea: 15900000,
    minRectPt: 3
  };

  /* NFKC正規化し、空白を除き、小文字にした文字列と、
     「正規化後の i 文字目は元の何文字目か」の対応表を返す。 */
  function normalizeText(str) {
    var text = "";
    var map = [];
    var s = String(str == null ? "" : str);
    var idx = 0;
    for (var ch of s) {
      var n = ch.normalize("NFKC").toLowerCase();
      for (var c of n) {
        if (!/\s/.test(c)) {
          text += c;
          map.push(idx);
        }
      }
      idx += ch.length;
    }
    return { text: text, map: map };
  }

  function normalizeTerm(t) {
    return normalizeText(t).text;
  }

  /* カンマ（, ， 、）区切りの語句を配列にする。空は捨てる。 */
  function parseTerms(str) {
    return String(str || "")
      .split(/[,，、]/)
      .map(function (s) { return s.trim(); })
      .filter(function (s) { return s.length > 0; });
  }

  function uniqNormalizedTerms(list) {
    var seen = {};
    var out = [];
    list.forEach(function (t) {
      var n = normalizeTerm(t);
      if (n && !seen[n]) { seen[n] = 1; out.push(n); }
    });
    return out;
  }

  /* getTextContent() の items を読み順につなぎ、各文字がどの項目のものかの対応を持つ。 */
  function buildPageText(items) {
    var text = "";
    var itemOf = [];
    for (var i = 0; i < items.length; i++) {
      var it = items[i];
      if (!it || typeof it.str !== "string" || it.str === "") continue;
      var n = normalizeText(it.str);
      text += n.text;
      for (var k = 0; k < n.text.length; k++) itemOf.push(i);
    }
    return { text: text, itemOf: itemOf };
  }

  /* 正規化済みの語句 terms（配列）が現れる数と、重なる項目の番号集合を返す。 */
  function findMatchItems(pageText, normTerms) {
    var count = 0;
    var hit = {};
    normTerms.forEach(function (t) {
      if (!t) return;
      var pos = 0;
      while (true) {
        var at = pageText.text.indexOf(t, pos);
        if (at < 0) break;
        count++;
        for (var k = at; k < at + t.length; k++) hit[pageText.itemOf[k]] = true;
        pos = at + t.length;
      }
    });
    return { count: count, items: Object.keys(hit).map(Number).sort(function (a, b) { return a - b; }) };
  }

  /* 文字項目の外接矩形（PDFの用紙座標・pt、左下原点）。
     文字は基準線の下に 0.3×高さ、上に 1.0×高さまで含め、左右にも 0.5pt ずつ足す（多めに隠す側）。回転した文字にも対応。 */
  function itemRect(item) {
    var t = item.transform;
    var a = t[0], b = t[1], c = t[2], d = t[3], e = t[4], f = t[5];
    var h = item.height > 0 ? item.height : Math.hypot(c, d);
    var w = item.width > 0 ? item.width : 0;
    var ul = Math.hypot(a, b) || 1;
    var vl = Math.hypot(c, d) || 1;
    var ux = a / ul, uy = b / ul;
    var vx = c / vl, vy = d / vl;
    var xs = [], ys = [];
    [0, w].forEach(function (s) {
      [-0.3 * h, 1.0 * h].forEach(function (u) {
        xs.push(e + ux * s + vx * u);
        ys.push(f + uy * s + vy * u);
      });
    });
    var x0 = Math.min.apply(null, xs), x1 = Math.max.apply(null, xs);
    var y0 = Math.min.apply(null, ys), y1 = Math.max.apply(null, ys);
    return { x: x0 - 0.5, y: y0, w: x1 - x0 + 1, h: y1 - y0 };
  }

  function rectTooSmall(r) {
    return r.w < LIMITS.minRectPt && r.h < LIMITS.minRectPt;
  }

  function sameRect(a, b, tol) {
    tol = tol == null ? 0.5 : tol;
    return Math.abs(a.x - b.x) <= tol && Math.abs(a.y - b.y) <= tol &&
      Math.abs(a.w - b.w) <= tol && Math.abs(a.h - b.h) <= tol;
  }

  /* 2点（PDF座標）から矩形を作る（4隅の最小・最大）。 */
  function rectFromPoints(p, q) {
    var x0 = Math.min(p[0], q[0]), x1 = Math.max(p[0], q[0]);
    var y0 = Math.min(p[1], q[1]), y1 = Math.max(p[1], q[1]);
    return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
  }

  /* 画像化の解像度。1辺 8,000px 以下・面積 15,900,000px 以下に収める。
     w1,h1: 回転込みの用紙の大きさ(pt)。 */
  function computeRaster(dpi, w1, h1) {
    var scale = dpi / 72;
    scale = Math.min(scale, LIMITS.maxSide / Math.max(w1, h1), Math.sqrt(LIMITS.maxArea / (w1 * h1)));
    return {
      scale: scale,
      Wpx: Math.ceil(w1 * scale),
      Hpx: Math.ceil(h1 * scale),
      dpi: Math.round(scale * 72),
      lowered: Math.round(scale * 72) < dpi
    };
  }

  /* 矩形に余白 pad(pt) を足し、convert(x,y)->[px,py] で画像の座標へ移して、
     外側へ丸めた整数の範囲 {x0,y0,x1,y1} を返す（画像の外へははみ出さない）。 */
  function rectToPixels(rect, pad, convert, Wpx, Hpx) {
    var xs = [], ys = [];
    [[rect.x - pad, rect.y - pad], [rect.x + rect.w + pad, rect.y - pad],
     [rect.x - pad, rect.y + rect.h + pad], [rect.x + rect.w + pad, rect.y + rect.h + pad]].forEach(function (p) {
      var q = convert(p[0], p[1]);
      xs.push(q[0]); ys.push(q[1]);
    });
    var x0 = Math.floor(Math.min.apply(null, xs));
    var y0 = Math.floor(Math.min.apply(null, ys));
    var x1 = Math.ceil(Math.max.apply(null, xs));
    var y1 = Math.ceil(Math.max.apply(null, ys));
    return {
      x0: Math.max(0, x0), y0: Math.max(0, y0),
      x1: Math.min(Wpx, x1), y1: Math.min(Hpx, y1)
    };
  }

  /* 検査B用: 範囲を各辺 inset px 内側へ縮める（内側へ丸める）。小さすぎれば null。 */
  function shrinkBox(box, inset, W, H) {
    var x0 = Math.max(0, Math.ceil(box.x0 + inset));
    var y0 = Math.max(0, Math.ceil(box.y0 + inset));
    var x1 = Math.min(W, Math.floor(box.x1 - inset));
    var y1 = Math.min(H, Math.floor(box.y1 - inset));
    if (x1 - x0 <= 0 || y1 - y0 <= 0) return null;
    return { x0: x0, y0: y0, x1: x1, y1: y1 };
  }

  function sanitizeFilename(name) {
    var s = String(name || "").replace(/[\\\/:*?"<>|\u0000-\u001f\u007f]/g, "_").trim();
    s = s.replace(/^\.+/, "_");
    return s;
  }

  function defaultOutName(original) {
    var base = String(original || "output").replace(/\.pdf$/i, "");
    return sanitizeFilename(base || "output") + "_黒塗り.pdf";
  }

  function finalOutName(input, original) {
    var s = sanitizeFilename(input);
    if (!s) s = defaultOutName(original);
    if (!/\.pdf$/i.test(s)) s += ".pdf";
    return s;
  }

  /* 検査C: 出力の各ページの文字列から語句を探し、見つかった語句とページ番号を返す。 */
  function findTermsInPages(pageTexts, normTerms) {
    var found = [];
    pageTexts.forEach(function (txt, i) {
      var n = normalizeText(txt).text;
      normTerms.forEach(function (t) {
        if (n.indexOf(t) >= 0) found.push({ page: i + 1, term: t });
      });
    });
    return found;
  }

  return {
    LIMITS: LIMITS,
    normalizeText: normalizeText,
    normalizeTerm: normalizeTerm,
    parseTerms: parseTerms,
    uniqNormalizedTerms: uniqNormalizedTerms,
    buildPageText: buildPageText,
    findMatchItems: findMatchItems,
    itemRect: itemRect,
    rectTooSmall: rectTooSmall,
    sameRect: sameRect,
    rectFromPoints: rectFromPoints,
    computeRaster: computeRaster,
    rectToPixels: rectToPixels,
    shrinkBox: shrinkBox,
    sanitizeFilename: sanitizeFilename,
    defaultOutName: defaultOutName,
    finalOutName: finalOutName,
    findTermsInPages: findTermsInPages
  };
});
