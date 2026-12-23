"use strict";
/* No.34 箱の展開図: 幾何・SVG・PDF生成の純粋関数。仕様書 batch-07 第34章 v1（tuck / tray）。
   PDFは外部ライブラリを使わず、線描画だけの最小のPDFを自前で組み立てる。 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.KdlBox = factory();
})(typeof self !== "undefined" ? self : this, function () {
  var PAPERS = { A4: [210, 297], A3: [297, 420], B5: [182, 257], B4: [257, 364] };
  function clamp(v, lo, hi) { return Math.min(hi, Math.max(lo, v)); }
  /* のりしろ多角形: 辺PQの外向き法線nへ幅gで張り出す台形 */
  function tab(P, Q, n, g) {
    var dx = Q[0] - P[0], dy = Q[1] - P[1], len = Math.hypot(dx, dy);
    var u = [dx / len, dy / len], c = Math.min(g, 0.25 * len);
    return [P.slice(),
      [P[0] + c * u[0] + g * n[0], P[1] + c * u[1] + g * n[1]],
      [Q[0] - c * u[0] + g * n[0], Q[1] - c * u[1] + g * n[1]],
      Q.slice()];
  }
  function bbox(prims) {
    var minX = 1e9, minY = 1e9, maxX = -1e9, maxY = -1e9;
    prims.forEach(function (p) {
      var pts = p.pts || [p.from, p.to] || [p.at];
      if (p.kind === "text") pts = [p.at];
      pts.forEach(function (q) {
        minX = Math.min(minX, q[0]); minY = Math.min(minY, q[1]);
        maxX = Math.max(maxX, q[0]); maxY = Math.max(maxY, q[1]);
      });
    });
    return { minX: minX, minY: minY, maxX: maxX, maxY: maxY,
             width: maxX - minX, height: maxY - minY };
  }
  function normalize(prims) {
    var b = bbox(prims.filter(function (p) { return p.kind !== "text"; }));
    prims.forEach(function (p) {
      var pts = p.pts || (p.from ? [p.from, p.to] : [p.at]);
      pts.forEach(function (q) { q[0] -= b.minX; q[1] -= b.minY; });
    });
    return { width: b.width, height: b.height };
  }
  function fmt(v) { return Math.round(v * 10) / 10; }

  function buildTuck(p) {
    var Lt = p.L + p.t, Wt = p.W + p.t, Ht = p.H + p.t, g = p.g, T = p.tuckLen;
    var dust = clamp(Wt / 2, 8, 20), cc = Math.min(4, dust / 2), ctab = Math.min(T, 4);
    var y0 = T + Wt, y1 = y0 + Ht;               // 壁の上下
    var xA = g, xB = g + Wt, xC = xB + Lt, xD = xC + Wt, xE = xD + Lt;
    var mv = p.face === "inner" ? "valley" : "mountain";
    var prims = [];
    function dustFlap(x0, top) { // A/C のダストフラップ外周（左→右、上向きなら top=true）
      var xa = x0 + 0.5, xb = x0 + Wt - 0.5;
      if (top) return [[xa, y0], [xa, y0 - dust + cc], [xa + cc, y0 - dust],
                       [xb - cc, y0 - dust], [xb, y0 - dust + cc], [xb, y0]];
      return [[xb, y1], [xb, y1 + dust - cc], [xb - cc, y1 + dust],
              [xa + cc, y1 + dust], [xa, y1 + dust - cc], [xa, y1]];
    }
    var glueTab = tab([xA, y0], [xA, y1], [-1, 0], g);
    var outline = [[xA, y0]]
      .concat(dustFlap(xA, true).slice(1))
      .concat([[xB, y0], [xB, T], [xB + 1, T], [xB + 1, ctab], [xB + 1 + ctab, 0],
               [xC - 1 - ctab, 0], [xC - 1, ctab], [xC - 1, T], [xC, T], [xC, y0]])
      .concat(dustFlap(xC, true).slice(1))
      .concat([[xE, y0], [xE, y1], [xE, y1 + Wt], [xE - 1, y1 + Wt],
               [xE - 1, y1 + Wt + T - ctab], [xE - 1 - ctab, y1 + Wt + T],
               [xD + 1 + ctab, y1 + Wt + T], [xD + 1, y1 + Wt + T - ctab],
               [xD + 1, y1 + Wt], [xD, y1 + Wt], [xD, y1]])
      .concat(dustFlap(xC, false).slice(1))
      .concat([[xC, y1], [xB, y1]])
      .concat(dustFlap(xA, false).slice(1))
      .concat([[xA, y1], glueTab[2], glueTab[1]]);
    prims.push({ kind: "cut", pts: outline, closed: true });
    prims.push({ kind: "glue", pts: glueTab });
    [xA, xB, xC, xD].forEach(function (x) {
      prims.push({ kind: "fold", from: [x, y0], to: [x, y1], mv: mv });
    });
    prims.push({ kind: "fold", from: [xB, y0], to: [xC, y0], mv: mv });
    prims.push({ kind: "fold", from: [xB + 1, T], to: [xC - 1, T], mv: mv });
    prims.push({ kind: "fold", from: [xD, y1], to: [xE, y1], mv: mv });
    prims.push({ kind: "fold", from: [xD + 1, y1 + Wt], to: [xE - 1, y1 + Wt], mv: mv });
    [xA, xC].forEach(function (x) {
      prims.push({ kind: "fold", from: [x + 0.5, y0], to: [x + Wt - 0.5, y0], mv: mv });
      prims.push({ kind: "fold", from: [x + 0.5, y1], to: [x + Wt - 0.5, y1], mv: mv });
    });
    prims.push({ kind: "text", at: [(xB + xC) / 2, (y0 + y1) / 2], s: fmt(Lt) + "x" + fmt(Ht) });
    prims.push({ kind: "text", at: [(xA + xB) / 2, (y0 + y1) / 2], s: fmt(Wt) });
    var size = normalize(prims);
    return [{ name: "tuck", prims: prims, width: size.width, height: size.height,
              panels: { Lt: Lt, Wt: Wt, Ht: Ht } }];
  }

  function buildTrayPart(L, W, H, t, g, mv, name) {
    var Lt = L + t, Wt = W + t, wh = H + t / 2;
    var x0 = wh, x1 = wh + Lt, y0 = wh, y1 = wh + Wt, Wtot = x1 + wh, Htot = y1 + wh;
    var tabs = [
      tab([x1, y0], [Wtot, y0], [0, -1], g),   // 右壁の上
      tab([Wtot, y1], [x1, y1], [0, 1], g),    // 右壁の下
      tab([x0, y1], [0, y1], [0, 1], g),       // 左壁の下
      tab([0, y0], [x0, y0], [0, -1], g)       // 左壁の上
    ];
    var outline = [[x0, 0], [x1, 0], [x1, y0], tabs[0][1], tabs[0][2], [Wtot, y0],
      [Wtot, y1], tabs[1][1], tabs[1][2], [x1, y1], [x1, Htot], [x0, Htot], [x0, y1],
      tabs[2][1], tabs[2][2], [0, y1], [0, y0], tabs[3][1], tabs[3][2], [x0, y0]];
    var prims = [{ kind: "cut", pts: outline, closed: true }];
    tabs.forEach(function (tb) { prims.push({ kind: "glue", pts: tb }); });
    prims.push({ kind: "fold", from: [x0, y0], to: [x0, y1], mv: mv });
    prims.push({ kind: "fold", from: [x1, y0], to: [x1, y1], mv: mv });
    prims.push({ kind: "fold", from: [x0, y0], to: [x1, y0], mv: mv });
    prims.push({ kind: "fold", from: [x0, y1], to: [x1, y1], mv: mv });
    [[x1, y0, Wtot, y0], [x1, y1, Wtot, y1], [0, y1, x0, y1], [0, y0, x0, y0]]
      .forEach(function (s) {
        prims.push({ kind: "fold", from: [s[0], s[1]], to: [s[2], s[3]], mv: mv });
      });
    prims.push({ kind: "text", at: [(x0 + x1) / 2, (y0 + y1) / 2], s: fmt(Lt) + "x" + fmt(Wt) });
    var size = normalize(prims);
    return { name: name, prims: prims, width: size.width, height: size.height,
             panels: { Lt: Lt, Wt: Wt, wh: wh } };
  }
  function buildTray(p) {
    var mv = p.face === "inner" ? "valley" : "mountain";
    var tray = buildTrayPart(p.L, p.W, p.H, p.t, p.g, mv, "tray");
    var Lp = p.L + 2 * (p.t + p.clr), Wp = p.W + 2 * (p.t + p.clr);
    var lid = buildTrayPart(Lp, Wp, p.Hl, p.t, p.g, mv, "lid");
    return [tray, lid];
  }
  function buildNet(type, p) { return type === "tray" ? buildTray(p) : buildTuck(p); }

  function paginate(netW, netH, paper, margin, ov) {
    var size = PAPERS[paper] || PAPERS.A4;
    function tryDir(pageW, pageH) {
      var printW = pageW - 2 * margin, printH = pageH - 2 * margin;
      var nx = netW <= printW ? 1 : Math.ceil((netW - ov) / (printW - ov));
      var ny = netH <= printH ? 1 : Math.ceil((netH - ov) / (printH - ov));
      return { pageW: pageW, pageH: pageH, printW: printW, printH: printH,
               nx: nx, ny: ny, pages: nx * ny };
    }
    var portrait = tryDir(size[0], size[1]);
    var landscape = tryDir(size[1], size[0]);
    var pick;
    if (landscape.pages < portrait.pages) pick = landscape;
    else if (portrait.pages < landscape.pages) pick = portrait;
    else pick = netW > netH ? landscape : portrait;
    pick.orientation = pick.pageW > pick.pageH ? "landscape" : "portrait";
    return pick;
  }

  function escXml(s) { return String(s).replace(/[&<>"]/g, function (c) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function ptsAttr(pts) { return pts.map(function (q) {
    return (Math.round(q[0] * 100) / 100) + "," + (Math.round(q[1] * 100) / 100); }).join(" "); }
  /* lines: {cut, fold, glue, text} の表示可否 */
  function buildSvg(part, lines) {
    var w = Math.round(part.width * 100) / 100, h = Math.round(part.height * 100) / 100;
    var cut = [], fm = [], fv = [], glue = [], texts = [];
    part.prims.forEach(function (p) {
      if (p.kind === "cut" && lines.cut)
        cut.push('<polygon points="' + ptsAttr(p.pts) + '"/>');
      else if (p.kind === "fold" && lines.fold) {
        var el = '<line x1="' + p.from[0] + '" y1="' + p.from[1] + '" x2="' + p.to[0] +
                 '" y2="' + p.to[1] + '"/>';
        (p.mv === "valley" ? fv : fm).push(el);
      } else if (p.kind === "glue" && lines.glue)
        glue.push('<polygon points="' + ptsAttr(p.pts) + '"/>');
      else if (p.kind === "text" && lines.text)
        texts.push('<text x="' + p.at[0] + '" y="' + p.at[1] +
                   '" font-size="4" text-anchor="middle" fill="#555">' + escXml(p.s) + "</text>");
    });
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + w + " " + h +
      '" width="' + w + 'mm" height="' + h + 'mm">' +
      '<defs><pattern id="hatch" width="3" height="3" patternUnits="userSpaceOnUse" ' +
      'patternTransform="rotate(45)"><rect width="3" height="3" fill="#eef3f3"/>' +
      '<line x1="0" y1="0" x2="0" y2="3" stroke="#9bb" stroke-width="0.3"/></pattern></defs>' +
      '<g id="glue" fill="url(#hatch)" stroke="none">' + glue.join("") + "</g>" +
      '<g id="cut" stroke="#000" fill="none" stroke-width="0.25">' + cut.join("") + "</g>" +
      '<g id="fold-mountain" stroke="#d00" fill="none" stroke-width="0.25" ' +
      'stroke-dasharray="6 1.5 1 1.5">' + fm.join("") + "</g>" +
      '<g id="fold-valley" stroke="#06c" fill="none" stroke-width="0.25" ' +
      'stroke-dasharray="3 2">' + fv.join("") + "</g>" +
      '<g id="labels">' + texts.join("") + "</g></svg>";
  }

  var MM = 72 / 25.4;
  /* pages: [{w,h (mm), clip:{x,y,w,h}|null, items:[{pts,closed,color:[r,g,b],dash,width,fill}],
              texts:[{at,s,size}]}] 座標は左上原点mm。PDFバイト列を返す。 */
  function buildPdf(pages) {
    var objects = [];
    function addObj(body) { objects.push(body); return objects.length; }
    var fontId = 3, pagesId = 2;
    var pageIds = [];
    var contents = pages.map(function (pg) {
      var s = "";
      function X(x) { return (x * MM).toFixed(2); }
      function Y(y) { return ((pg.h - y) * MM).toFixed(2); }
      if (pg.clip) {
        s += "q " + X(pg.clip.x) + " " + Y(pg.clip.y + pg.clip.h) + " " +
             (pg.clip.w * MM).toFixed(2) + " " + (pg.clip.h * MM).toFixed(2) + " re W n\n";
      }
      var drawItems = function (list) { list.forEach(function (it) {
        var col = it.color || [0, 0, 0];
        s += (it.fill ? col.join(" ") + " rg\n" : col.join(" ") + " RG\n");
        s += ((it.width || 0.25) * MM).toFixed(2) + " w\n";
        if (it.dash) s += "[" + it.dash.map(function (d) { return (d * MM).toFixed(2); }).join(" ") + "] 0 d\n";
        else s += "[] 0 d\n";
        it.pts.forEach(function (q, i) {
          s += X(q[0]) + " " + Y(q[1]) + (i === 0 ? " m\n" : " l\n");
        });
        if (it.closed) s += "h\n";
        s += it.fill ? "f\n" : "S\n";
      }); };
      drawItems((pg.items || []).filter(function (it) { return !it._afterClip; }));
      if (pg.clip) s += "Q\n";
      drawItems((pg.items || []).filter(function (it) { return it._afterClip; }));
      (pg.texts || []).forEach(function (t) {
        var txt = String(t.s).replace(/[\\()]/g, "\\$&").replace(/[^\x20-\x7e]/g, "?");
        s += "BT /F1 " + (t.size || 9) + " Tf 0 0 0 rg " + X(t.at[0]) + " " + Y(t.at[1]) +
             " Td (" + txt + ") Tj ET\n";
      });
      return s;
    });
    // 1:Catalog 2:Pages 3:Font 以降に Page/Content を並べる
    var kids = [];
    contents.forEach(function (content, i) {
      var pageId = 4 + i * 2, contentId = 5 + i * 2;
      kids.push(pageId + " 0 R");
      pageIds.push([pageId, contentId]);
    });
    objects[0] = "<< /Type /Catalog /Pages 2 0 R >>";
    objects[1] = "<< /Type /Pages /Kids [" + kids.join(" ") + "] /Count " + pages.length + " >>";
    objects[2] = "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>";
    pages.forEach(function (pg, i) {
      var ids = pageIds[i];
      objects[ids[0] - 1] = "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 " +
        (pg.w * MM).toFixed(2) + " " + (pg.h * MM).toFixed(2) +
        "] /Resources << /Font << /F1 3 0 R >> >> /Contents " + ids[1] + " 0 R >>";
      objects[ids[1] - 1] = "<< /Length " + contents[i].length + " >>\nstream\n" +
        contents[i] + "endstream";
    });
    var out = "%PDF-1.4\n", offsets = [];
    objects.forEach(function (body, i) {
      offsets[i] = out.length;
      out += (i + 1) + " 0 obj\n" + body + "\nendobj\n";
    });
    var xref = out.length;
    out += "xref\n0 " + (objects.length + 1) + "\n0000000000 65535 f \n";
    offsets.forEach(function (o) {
      out += String(o).padStart(10, "0") + " 00000 n \n";
    });
    out += "trailer\n<< /Size " + (objects.length + 1) + " /Root 1 0 R >>\nstartxref\n" +
           xref + "\n%%EOF\n";
    var bytes = new Uint8Array(out.length);
    for (var i = 0; i < out.length; i++) bytes[i] = out.charCodeAt(i) & 0xff;
    return bytes;
  }
  /* 展開図部品を用紙へ割り付けたPDFページ群を作る */
  function pdfPages(parts, paper, margin, ov, lines) {
    var pages = [], total = 0, plans = parts.map(function (part) {
      var pg = paginate(part.width, part.height, paper, margin, ov);
      total += pg.pages; return pg;
    });
    parts.forEach(function (part, pi) {
      var pg = plans[pi];
      for (var row = 0; row < pg.ny; row++) for (var col = 0; col < pg.nx; col++) {
        var ox = margin - col * (pg.printW - ov), oy = margin - row * (pg.printH - ov);
        var items = [];
        part.prims.forEach(function (p) {
          if (p.kind === "cut" && lines.cut)
            items.push({ pts: p.pts.map(function (q) { return [q[0] + ox, q[1] + oy]; }),
                         closed: true, color: [0, 0, 0], width: 0.25 });
          else if (p.kind === "fold" && lines.fold)
            items.push({ pts: [[p.from[0] + ox, p.from[1] + oy], [p.to[0] + ox, p.to[1] + oy]],
                         color: p.mv === "valley" ? [0, 0.4, 0.8] : [0.85, 0, 0],
                         dash: p.mv === "valley" ? [3, 2] : [6, 1.5, 1, 1.5], width: 0.25 });
          else if (p.kind === "glue" && lines.glue)
            items.push({ pts: p.pts.map(function (q) { return [q[0] + ox, q[1] + oy]; }),
                         closed: true, color: [0.92, 0.95, 0.95], fill: true });
        });
        var texts = [];
        if (lines.text) part.prims.forEach(function (p) {
          if (p.kind === "text") texts.push({ at: [p.at[0] + ox, p.at[1] + oy], s: p.s, size: 9 });
        });
        pages.push({ w: pg.pageW, h: pg.pageH,
                     clip: { x: margin, y: margin, w: pg.printW, h: pg.printH },
                     items: items, texts: texts, part: part.name,
                     col: col, row: row, plan: pg });
      }
    });
    // トンボ・ページ番号・50mm目盛り（クリップ外に描くため別途追加）
    pages.forEach(function (pg, i) {
      var m = margin;
      [[m, m], [pg.w - m, m], [m, pg.h - m], [pg.w - m, pg.h - m]].forEach(function (c) {
        pg.items.push({ pts: [[c[0] - 2.5, c[1]], [c[0] + 2.5, c[1]]], color: [0.5, 0.5, 0.5], width: 0.15, _outside: true });
        pg.items.push({ pts: [[c[0], c[1] - 2.5], [c[0], c[1] + 2.5]], color: [0.5, 0.5, 0.5], width: 0.15, _outside: true });
      });
      var yb = pg.h - Math.max(m, 7);
      pg.items.push({ pts: [[m, yb], [m + 50, yb]], color: [0, 0, 0], width: 0.3, _outside: true });
      pg.items.push({ pts: [[m, yb - 2], [m, yb + 2]], color: [0, 0, 0], width: 0.3, _outside: true });
      pg.items.push({ pts: [[m + 50, yb - 2], [m + 50, yb + 2]], color: [0, 0, 0], width: 0.3, _outside: true });
      pg.texts.push({ at: [m + 52, yb + 1], s: "50mm", size: 8 });
      pg.texts.push({ at: [pg.w - m - 14, yb + 1], s: (i + 1) + "/" + pages.length, size: 9 });
    });
    // クリップ対象と対象外を分けて描く: 対象外は clip なしページとして再構成
    return pages.map(function (pg) {
      var inside = pg.items.filter(function (it) { return !it._outside; });
      var outside = pg.items.filter(function (it) { return it._outside; });
      return { w: pg.w, h: pg.h, clip: pg.clip, items: inside,
               _outside: outside, texts: pg.texts, part: pg.part, plan: pg.plan };
    });
  }
  /* pdfPages の結果（クリップ内＋外）を buildPdf 用に変換 */
  function toPdfBytes(pages) {
    var flat = pages.map(function (pg) {
      // buildPdf は clip 内の items しか描かないため、外側の線は clip を広げて別に足す
      return { w: pg.w, h: pg.h, clip: pg.clip, items: pg.items,
               texts: pg.texts, _outside: pg._outside };
    });
    // 外側の線も描けるよう、buildPdf 互換の形に寄せる（clip は items のみに適用される実装に依存）
    return buildPdfWithOutside(flat);
  }
  function buildPdfWithOutside(pages) {
    // buildPdf を拡張せず、clip 内→Q の後に外側を描くため、items に印を付けて渡す
    var prepared = pages.map(function (pg) {
      return { w: pg.w, h: pg.h, clip: pg.clip,
               items: pg.items.concat((pg._outside || []).map(function (it) {
                 var c = Object.assign({}, it); c._afterClip = true; return c;
               })), texts: pg.texts };
    });
    return buildPdf(prepared);
  }
  return { PAPERS: PAPERS, tab: tab, buildNet: buildNet, paginate: paginate,
           buildSvg: buildSvg, buildPdf: buildPdf, pdfPages: pdfPages,
           toPdfBytes: toPdfBytes, MM: MM, bbox: bbox };
});
