/* PDFの黒塗り（墨消し）を端末内で・検査つき
   選んだPDFは、このページのプログラムがブラウザ内でだけ処理する。
   ここでは通信を行うコードを書かない（ライブラリは <script> と import() で自サイトから読む）。 */
(function () {
  "use strict";
  var C = window.RedactCore;
  var L = C.LIMITS;
  var VENDOR = "vendor/";
  var PDFJS_DIR = VENDOR + "pdfjs-6.5.438/";
  var PDFLIB_FILE = VENDOR + "pdf-lib-1.17.1/pdf-lib.min.js";
  /* 同梱できないバイナリ（文字コード表・標準フォント・wasm）だけ、版を固定した配布元から読む。 */
  var PDFJS_BIN = "https://cdn.jsdelivr.net/npm/pdfjs-dist@6.5.438/";

  var MSG = {
    pw: "パスワード付きのPDFは開けません。パスワードを解除したPDFを用意してください",
    bad: "PDFとして読み込めませんでした",
    big: "50MBを超えるファイルは扱えません。",
    pages: "200ページを超えるPDFは扱えません。",
    nobrowser: "このブラウザでは動きません。新しいブラウザでお試しください",
    norect: "黒塗りする範囲がありません。範囲を選んでください",
    mem: "メモリが足りません。解像度を下げるか、ページ数を減らしてください",
    enc: "保護されたPDFのため、黒塗りしないページはコピーできません。『黒塗りしないページも画像にする』をONにして、もう一度お試しください",
    copyfail: "黒塗りしないページのコピーに失敗しました。『黒塗りしないページも画像にする』をONにして、もう一度お試しください",
    over60: "60ページずつに分けて実行してください。全ページ画像化がONのときは、60ページ以内のPDFにしてください",
    rectcap: "1ページに選べる範囲は100個までです。"
  };

  var $ = function (id) { return document.getElementById(id); };
  var S = {
    pdfjs: null, doc: null, bytes: null, name: "", n: 0,
    rects: {}, cur: 1, zoom: "fit", mode: "select", sel: null, undo: [],
    nextId: 1, cancelled: false, running: false, out: null, outDocs: [],
    viewTask: null, viewSeq: 0, cssVp: null, thumbQueue: Promise.resolve(), thumbIO: null,
    blocked: false
  };

  function dl(ev, params) {
    try {
      window.dataLayer = window.dataLayer || [];
      var o = { event: ev };
      for (var k in params) o[k] = params[k];
      window.dataLayer.push(o);
    } catch (e) { /* 計測が使えなくても動かす */ }
  }

  function showErr(msg) {
    var el = $("r-err");
    el.textContent = msg || "";
    el.hidden = !msg;
  }
  function tick() { return new Promise(function (r) { setTimeout(r, 0); }); }
  function fmtSize(b) {
    if (b >= 1048576) return (b / 1048576).toFixed(1) + "MB";
    return Math.max(1, Math.round(b / 1024)) + "KB";
  }

  /* ---------- ライブラリの遅延読み込み ---------- */
  async function loadPdfjs() {
    if (S.pdfjs) return S.pdfjs;
    var m = await import(new URL(PDFJS_DIR + "pdf.min.js", document.baseURI).href);
    m.GlobalWorkerOptions.workerSrc = new URL(PDFJS_DIR + "pdf.worker.min.js", document.baseURI).href;
    S.pdfjs = m;
    return m;
  }
  function loadPdfLib() {
    if (window.PDFLib) return Promise.resolve(window.PDFLib);
    return new Promise(function (resolve, reject) {
      var s = document.createElement("script");
      s.src = new URL(PDFLIB_FILE, document.baseURI).href;
      s.onload = function () { window.PDFLib ? resolve(window.PDFLib) : reject(new Error("pdf-lib")); };
      s.onerror = function () { reject(new Error("pdf-lib")); };
      document.head.appendChild(s);
    });
  }
  async function openDoc(bytes) {
    var pdfjs = await loadPdfjs();
    var task = pdfjs.getDocument({
      data: new Uint8Array(bytes.slice(0)),
      cMapUrl: PDFJS_BIN + "cmaps/", cMapPacked: true,
      standardFontDataUrl: PDFJS_BIN + "standard_fonts/",
      wasmUrl: PDFJS_BIN + "wasm/",
      isEvalSupported: false
    });
    return task.promise;
  }

  /* ---------- 読み込み ---------- */
  function resetAll() {
    if (S.doc) { try { S.doc.destroy(); } catch (e) {} }
    destroyOut();
    S.doc = null; S.bytes = null; S.rects = {}; S.cur = 1; S.sel = null; S.undo = [];
    S.viewSeq++; if (S.viewTask) { try { S.viewTask.cancel(); } catch (e) {} S.viewTask = null; }
    if (S.thumbIO) { S.thumbIO.disconnect(); S.thumbIO = null; }
    $("r-thumbs").textContent = "";
    $("r-boxes").textContent = "";
    $("r-step2").hidden = true; $("r-step3").hidden = true; $("r-step4").hidden = true;
    $("r-fileinfo").hidden = true;
    resetResults();
  }
  function destroyOut() {
    S.out = null;
    S.outDocs.forEach(function (d) { try { d.destroy(); } catch (e) {} });
    S.outDocs = [];
    $("r-preview").textContent = "";
    $("r-save").disabled = true;
    $("r-savemsg").textContent = "";
  }
  function resetResults() {
    $("r-results").textContent = "";
    $("r-resultnote").hidden = true;
    $("r-reverify").hidden = true;
    $("r-save").disabled = true;
    $("r-preview-wrap").hidden = true;
  }

  async function handleFile(file) {
    showErr("");
    if (!file) return;
    if (S.blocked) { showErr(MSG.nobrowser); return; }
    resetAll();
    if (file.size > L.maxBytes) { showErr(MSG.big); return; }
    var buf;
    try { buf = await file.arrayBuffer(); } catch (e) { showErr(MSG.bad); return; }
    var doc;
    try {
      doc = await openDoc(buf);
    } catch (e) {
      var nm = e && e.name;
      if (nm === "PasswordException") showErr(MSG.pw);
      else if (/^(TypeError|ReferenceError|SyntaxError)$/.test(nm || "") && !S.pdfjs) { S.blocked = true; $("r-file").disabled = true; showErr(MSG.nobrowser); }
      else showErr(MSG.bad);
      return;
    }
    if (doc.numPages > L.maxPages) { try { doc.destroy(); } catch (e) {} showErr(MSG.pages); return; }
    S.doc = doc; S.bytes = buf; S.n = doc.numPages; S.name = file.name;
    S.cur = 1;
    $("r-fileinfo").textContent = file.name + "／" + S.n + "ページ／" + fmtSize(file.size);
    $("r-fileinfo").hidden = false;
    $("r-out").value = C.defaultOutName(file.name);
    $("r-step2").hidden = false; $("r-step3").hidden = false; $("r-step4").hidden = false;
    loadPdfLib().catch(function () { /* 実行時にもう一度試す */ });
    buildThumbs();
    await showPage(1);
  }

  /* ---------- ページ一覧 ---------- */
  function buildThumbs() {
    var ul = $("r-thumbs");
    ul.textContent = "";
    if (S.thumbIO) S.thumbIO.disconnect();
    S.thumbIO = ("IntersectionObserver" in window) ? new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        if (e.isIntersecting) { S.thumbIO.unobserve(e.target); queueThumb(e.target); }
      });
    }, { root: ul, rootMargin: "200px" }) : null;
    for (var i = 1; i <= S.n; i++) {
      var li = document.createElement("li");
      var b = document.createElement("button");
      b.type = "button"; b.className = "t-thumb"; b.dataset.page = String(i);
      b.setAttribute("aria-label", i + "ページ目を表示");
      var cv = document.createElement("canvas"); cv.width = 96; cv.height = 128;
      var no = document.createElement("span"); no.className = "t-tno"; no.textContent = String(i);
      var bd = document.createElement("span"); bd.className = "t-badge"; bd.hidden = true;
      b.appendChild(cv); b.appendChild(no); b.appendChild(bd);
      b.addEventListener("click", (function (p) { return function () { showPage(p); }; })(i));
      li.appendChild(b); ul.appendChild(li);
      if (S.thumbIO) S.thumbIO.observe(b); else queueThumb(b);
    }
    updateBadges();
  }
  function queueThumb(btn) {
    var doc = S.doc;
    S.thumbQueue = S.thumbQueue.then(async function () {
      if (S.doc !== doc || btn.dataset.done) return;
      btn.dataset.done = "1";
      try {
        var page = await doc.getPage(Number(btn.dataset.page));
        var v1 = page.getViewport({ scale: 1 });
        var sc = 96 / v1.width;
        var vp = page.getViewport({ scale: sc });
        var cv = btn.querySelector("canvas");
        cv.width = Math.ceil(vp.width); cv.height = Math.ceil(vp.height);
        await page.render({ canvasContext: cv.getContext("2d"), viewport: vp, background: "#ffffff",
          annotationMode: S.pdfjs.AnnotationMode.ENABLE }).promise;
        page.cleanup();
      } catch (e) { /* サムネイルが描けなくても操作は続けられる */ }
    });
  }
  function updateBadges() {
    var bs = document.querySelectorAll("#r-thumbs .t-thumb");
    bs.forEach(function (b) {
      var p = Number(b.dataset.page);
      var n = (S.rects[p] || []).length;
      var bd = b.querySelector(".t-badge");
      bd.hidden = n === 0; bd.textContent = String(n);
      b.classList.toggle("on", p === S.cur);
    });
  }

  /* ---------- 大きい表示 ---------- */
  var ZOOMS = [0.5, 0.75, 1, 1.5, 2, 3];
  function currentCssScale(v1) {
    if (S.zoom === "fit") {
      var w = $("r-viewwrap").clientWidth - 4;
      return Math.max(0.1, w / v1.width);
    }
    return S.zoom;
  }
  async function showPage(n) {
    if (!S.doc) return;
    var seq = ++S.viewSeq;
    S.cur = n; S.sel = null;
    $("r-pageinfo").textContent = n + " / " + S.n + " ページ";
    updateBadges();
    if (S.viewTask) { try { S.viewTask.cancel(); } catch (e) {} S.viewTask = null; }
    var page;
    try { page = await S.doc.getPage(n); } catch (e) { return; }
    if (seq !== S.viewSeq) return;
    var v1 = page.getViewport({ scale: 1 });
    var css = currentCssScale(v1);
    var cssVp = page.getViewport({ scale: css });
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var px = Math.min(css * dpr, Math.sqrt(12000000 / (v1.width * v1.height)));
    var pxVp = page.getViewport({ scale: px });
    var cv = $("r-view");
    cv.width = Math.ceil(pxVp.width); cv.height = Math.ceil(pxVp.height);
    cv.style.width = cssVp.width + "px"; cv.style.height = cssVp.height + "px";
    var stage = $("r-stage");
    stage.style.width = cssVp.width + "px"; stage.style.height = cssVp.height + "px";
    S.cssVp = cssVp;
    drawBoxes();
    var ctx = cv.getContext("2d");
    ctx.fillStyle = "#ffffff"; ctx.fillRect(0, 0, cv.width, cv.height);
    try {
      S.viewTask = page.render({ canvasContext: ctx, viewport: pxVp, background: "#ffffff",
        annotationMode: S.pdfjs.AnnotationMode.ENABLE });
      await S.viewTask.promise;
    } catch (e) { /* 描画を切り替えたときの中断 */ }
    if (seq === S.viewSeq) { cv.dataset.ready = String(n); page.cleanup(); }
  }

  /* ---------- 矩形 ---------- */
  function pageRects(p) { return S.rects[p] || (S.rects[p] = []); }
  function snapshot() {
    S.undo.push(JSON.stringify(S.rects));
    if (S.undo.length > 60) S.undo.shift();
  }
  function undo() {
    if (!S.undo.length) return;
    S.rects = JSON.parse(S.undo.pop());
    S.sel = null; drawBoxes(); updateBadges();
  }
  function addRect(p, r, skipSnapshot) {
    if (C.rectTooSmall(r)) return false;
    var list = pageRects(p);
    if (list.length >= L.maxRectsPerPage) { showErr(MSG.rectcap); return false; }
    if (list.some(function (q) { return C.sameRect(q, r); })) return false;
    if (!skipSnapshot) snapshot();
    list.push({ id: S.nextId++, x: r.x, y: r.y, w: r.w, h: r.h });
    return true;
  }
  function drawBoxes() {
    var host = $("r-boxes");
    host.textContent = "";
    if (!S.cssVp) return;
    (S.rects[S.cur] || []).forEach(function (r) {
      var p1 = S.cssVp.convertToViewportPoint(r.x, r.y);
      var p2 = S.cssVp.convertToViewportPoint(r.x + r.w, r.y + r.h);
      var q = [p1[0], p1[1], p2[0], p2[1]];
      var d = document.createElement("div");
      d.className = "t-box" + (S.sel === r.id ? " sel" : "");
      d.dataset.id = String(r.id);
      d.style.left = Math.min(q[0], q[2]) + "px";
      d.style.top = Math.min(q[1], q[3]) + "px";
      d.style.width = Math.abs(q[2] - q[0]) + "px";
      d.style.height = Math.abs(q[3] - q[1]) + "px";
      host.appendChild(d);
    });
  }
  function hitRect(pdfX, pdfY) {
    var list = S.rects[S.cur] || [];
    for (var i = list.length - 1; i >= 0; i--) {
      var r = list[i];
      if (pdfX >= r.x && pdfX <= r.x + r.w && pdfY >= r.y && pdfY <= r.y + r.h) return r;
    }
    return null;
  }

  var drag = null;
  function overlayPos(ev) {
    var b = $("r-boxes").getBoundingClientRect();
    return [ev.clientX - b.left, ev.clientY - b.top];
  }
  function onDown(ev) {
    if (S.mode !== "select" || !S.cssVp || (ev.button != null && ev.button !== 0)) return;
    ev.preventDefault();
    var p = overlayPos(ev);
    drag = { start: p, cur: p, id: ev.pointerId };
    try { $("r-boxes").setPointerCapture(ev.pointerId); } catch (e) {}
    var rub = document.createElement("div"); rub.className = "t-rub"; rub.id = "r-rub";
    $("r-boxes").appendChild(rub);
    placeRub();
  }
  function placeRub() {
    var rub = $("r-rub"); if (!rub || !drag) return;
    rub.style.left = Math.min(drag.start[0], drag.cur[0]) + "px";
    rub.style.top = Math.min(drag.start[1], drag.cur[1]) + "px";
    rub.style.width = Math.abs(drag.cur[0] - drag.start[0]) + "px";
    rub.style.height = Math.abs(drag.cur[1] - drag.start[1]) + "px";
  }
  function onMove(ev) {
    if (!drag) return;
    drag.cur = overlayPos(ev); placeRub();
  }
  function onUp(ev) {
    if (!drag) return;
    var d = drag; drag = null;
    var rub = $("r-rub"); if (rub) rub.remove();
    try { $("r-boxes").releasePointerCapture(d.id); } catch (e) {}
    var a = S.cssVp.convertToPdfPoint(d.start[0], d.start[1]);
    var b = S.cssVp.convertToPdfPoint(d.cur[0], d.cur[1]);
    var r = C.rectFromPoints(a, b);
    if (C.rectTooSmall(r)) {
      /* ほぼ動かさなかった = タップ。既存の範囲を選ぶ／選択解除 */
      var h = hitRect(b[0], b[1]);
      S.sel = h ? h.id : null; drawBoxes(); return;
    }
    if (addRect(S.cur, r)) { showErr(""); S.sel = null; }
    drawBoxes(); updateBadges();
  }

  function setMode(m) {
    S.mode = m;
    $("r-mode-select").setAttribute("aria-pressed", m === "select");
    $("r-mode-move").setAttribute("aria-pressed", m === "move");
    $("r-stage").classList.toggle("t-moving", m === "move");
  }
  function delSelected() {
    if (S.sel == null) return;
    var list = pageRects(S.cur);
    var i = list.findIndex(function (r) { return r.id === S.sel; });
    if (i < 0) return;
    snapshot(); list.splice(i, 1); S.sel = null; drawBoxes(); updateBadges();
  }
  function applyAll() {
    var src = (S.rects[S.cur] || []).slice();
    if (!src.length) { showErr("このページに範囲がありません。"); return; }
    showErr("");
    snapshot();
    for (var p = 1; p <= S.n; p++) {
      if (p === S.cur) continue;
      src.forEach(function (r) { addRect(p, r, true); });
    }
    drawBoxes(); updateBadges();
  }
  function setZoom(z) { S.zoom = z; $("r-zoom").value = String(z); showPage(S.cur); }
  function stepZoom(dir) {
    var cur = S.zoom === "fit" && S.cssVp ? S.cssVp.scale : S.zoom;
    if (S.zoom === "fit") {
      var idx = ZOOMS.findIndex(function (z) { return z > cur + 0.001; });
      if (dir < 0) idx = (idx < 0 ? ZOOMS.length : idx) - 1;
      if (idx < 0) idx = ZOOMS.length - 1;
      setZoom(ZOOMS[Math.max(0, Math.min(ZOOMS.length - 1, idx))]);
      return;
    }
    var i = ZOOMS.indexOf(cur);
    setZoom(ZOOMS[Math.max(0, Math.min(ZOOMS.length - 1, i + dir))]);
  }

  /* ---------- 文字を探して自動で選ぶ ---------- */
  async function findAndSelect() {
    showErr("");
    var msg = $("r-findmsg");
    var terms = C.uniqNormalizedTerms(C.parseTerms($("r-find").value));
    if (!terms.length) { msg.textContent = "探す語句を入れてください。"; return; }
    if (!S.doc) return;
    msg.textContent = "探しています…";
    var total = 0, added = 0;
    snapshot();
    for (var p = 1; p <= S.n; p++) {
      var page = await S.doc.getPage(p);
      var tc = await page.getTextContent();
      var pt = C.buildPageText(tc.items);
      var m = C.findMatchItems(pt, terms);
      total += m.count;
      m.items.forEach(function (idx) {
        if (addRect(p, C.itemRect(tc.items[idx]), true)) added++;
      });
      page.cleanup();
      if (p % 10 === 0) await tick();
    }
    drawBoxes(); updateBadges();
    dl("kdl_tool_run", { mode: "auto_find" });
    if (total > 0) msg.textContent = total + "件見つかりました（語句を含む文字のかたまり全体を選びます。範囲を " + added + " 個追加）。";
    else {
      S.undo.pop();
      msg.textContent = "見つかりませんでした。画像化されたPDF（スキャン）は文字を探せません。手で選んでください";
    }
  }

  /* ---------- 黒塗りの実行 ---------- */
  function Cancelled() { this.cancelled = true; }
  function checkCancel() { if (S.cancelled) throw new Cancelled(); }

  function setBusy(on) {
    S.running = on;
    $("r-run").disabled = on;
    $("r-cancel").hidden = !on;
    $("r-progress").hidden = !on;
    $("r-progtext").hidden = !on;
  }
  function progress(i, n, label) {
    $("r-progress").max = n; $("r-progress").value = i;
    $("r-progtext").textContent = (label || "") + " " + i + "/" + n;
  }

  async function run() {
    if (S.running || !S.doc) return;
    showErr("");
    var pages = Object.keys(S.rects).map(Number).filter(function (p) { return S.rects[p].length > 0; });
    if (!pages.length) { showErr(MSG.norect); return; }
    var allraster = $("r-allraster").checked;
    var rasterSet = {};
    if (allraster) for (var q = 1; q <= S.n; q++) rasterSet[q] = true;
    else pages.forEach(function (p) { rasterSet[p] = true; });
    var rasterCount = Object.keys(rasterSet).length;
    if (rasterCount > L.maxRasterPages) { showErr(MSG.over60); return; }

    var dpi = Number($("r-dpi").value) || 200;
    var fmt = $("r-fmt").value === "png" ? "png" : "jpg";
    var pad = Math.max(0, Math.min(20, Number($("r-pad").value) || 0));
    var findTerms = C.parseTerms($("r-find").value);
    destroyOut(); resetResults();
    S.cancelled = false;
    setBusy(true);
    var notes = [];
    try {
      var PL = await loadPdfLib();
      var out = await PL.PDFDocument.create();
      var srcDoc = null;
      var rasterInfo = [];
      var loweredTo = null;
      progress(0, S.n, "ページ");
      for (var i = 1; i <= S.n; i++) {
        checkCancel();
        if (rasterSet[i]) {
          var page = await S.doc.getPage(i);
          var vp1 = page.getViewport({ scale: 1 });
          var w1 = vp1.width, h1 = vp1.height;
          var rs = C.computeRaster(dpi, w1, h1);
          if (rs.lowered && (loweredTo == null || rs.dpi < loweredTo)) loweredTo = rs.dpi;
          var vp = page.getViewport({ scale: rs.scale });
          var cv = document.createElement("canvas");
          cv.width = rs.Wpx; cv.height = rs.Hpx;
          var ctx = cv.getContext("2d");
          if (!ctx) throw new Error("MEM");
          ctx.fillStyle = "#ffffff"; ctx.fillRect(0, 0, rs.Wpx, rs.Hpx);
          await page.render({ canvasContext: ctx, viewport: vp, background: "#ffffff",
            annotationMode: S.pdfjs.AnnotationMode.ENABLE }).promise;
          var conv = function (x, y) { return vp.convertToViewportPoint(x, y); };
          ctx.fillStyle = "#000000";
          var boxes1 = [];
          (S.rects[i] || []).forEach(function (r) {
            var b = C.rectToPixels(r, pad, conv, rs.Wpx, rs.Hpx);
            ctx.fillRect(b.x0, b.y0, b.x1 - b.x0, b.y1 - b.y0);
            var f1 = vp1.convertToViewportPoint(r.x, r.y), f2 = vp1.convertToViewportPoint(r.x + r.w, r.y + r.h);
            boxes1.push({ x0: Math.min(f1[0], f2[0]), y0: Math.min(f1[1], f2[1]),
              x1: Math.max(f1[0], f2[0]), y1: Math.max(f1[1], f2[1]) });
          });
          var blob = await new Promise(function (res) {
            if (fmt === "png") cv.toBlob(res, "image/png"); else cv.toBlob(res, "image/jpeg", 0.92);
          });
          if (!blob) { cv.width = 0; throw new Error("MEM"); }
          var ab = await blob.arrayBuffer();
          cv.width = 0;
          var img = fmt === "png" ? await out.embedPng(ab) : await out.embedJpg(ab);
          var np = out.addPage([w1, h1]);
          np.drawImage(img, { x: 0, y: 0, width: w1, height: h1 });
          rasterInfo.push({ page: i, w1: w1, h1: h1, boxes: boxes1 });
          page.cleanup();
        } else {
          if (!srcDoc) {
            try { srcDoc = await PL.PDFDocument.load(S.bytes); }
            catch (e) {
              if (e && e.name === "EncryptedPDFError") throw new Error("ENC");
              throw new Error("COPY");
            }
          }
          var cp;
          try { cp = (await out.copyPages(srcDoc, [i - 1]))[0]; }
          catch (e) { throw new Error("COPY"); }
          ["Metadata", "PieceInfo", "AA"].forEach(function (k) { cp.node.delete(PL.PDFName.of(k)); });
          out.addPage(cp);
        }
        progress(i, S.n, "ページ");
        await tick();
      }
      checkCancel();
      out.setTitle(""); out.setAuthor(""); out.setSubject(""); out.setKeywords([]);
      out.setProducer(""); out.setCreator("");
      var now = new Date(); out.setCreationDate(now); out.setModificationDate(now);
      var outBytes = await out.save({ useObjectStreams: true });
      if (loweredTo != null) notes.push("大きなページのため、解像度を " + loweredTo + "dpi に下げました。");
      var terms = findTerms.concat(C.parseTerms($("r-verify").value));
      await verify(outBytes, { raster: rasterInfo, fmt: fmt, terms: terms, notes: notes, origPages: S.n });
    } catch (e) {
      if (e && e.cancelled) showErr("中止しました。");
      else if (e && e.message === "MEM") showErr(MSG.mem);
      else if (e && e.message === "ENC") showErr(MSG.enc);
      else if (e && e.message === "COPY") showErr(MSG.copyfail);
      else if (e && /memory|allocation|Array buffer/i.test(String(e.message || e))) showErr(MSG.mem);
      else showErr("処理に失敗しました。別の設定でもう一度お試しください。");
    } finally {
      setBusy(false);
    }
  }

  /* ---------- 検査（出力バイト列を読み直して確かめる） ---------- */
  var INFO_KEYS = ["Title", "Author", "Subject", "Keywords", "Producer", "Creator"];

  async function verify(outBytes, ctx) {
    var pdfjs = await loadPdfjs();
    var PL = await loadPdfLib();
    destroyOut();
    S.out = { bytes: outBytes, ctx: ctx };
    var doc = await openDoc(outBytes);
    S.outDocs.push(doc);
    var res = [];
    var raster = ctx.raster || [];
    var rasterPages = raster.map(function (r) { return r.page; });

    /* A: 黒塗りしたページに文字情報が残っていない */
    var aBad = [];
    for (var k = 0; k < raster.length; k++) {
      var pg = await doc.getPage(raster[k].page);
      var tc = await pg.getTextContent();
      var cnt = tc.items.filter(function (it) { return typeof it.str === "string"; }).length;
      if (cnt > 0) aBad.push(raster[k].page);
      pg.cleanup();
    }
    res.push(raster.length
      ? { st: aBad.length ? "ng" : "ok", t: "黒塗りしたページに文字情報が残っていない",
          d: aBad.length ? "文字情報が残っているページ: " + aBad.join(", ") : "" }
      : { st: "skip", t: "黒塗りしたページに文字情報が残っていない", d: "黒塗りしたページがありません" });

    /* B: 黒塗りの範囲が真っ黒 */
    var thr = ctx.fmt === "png" ? 8 : 32;
    var bBad = [], skippedSmall = 0, checked = 0;
    for (var m = 0; m < raster.length; m++) {
      var ri = raster[m];
      var pg2 = await doc.getPage(ri.page);
      var vp = pg2.getViewport({ scale: 1 });
      var cv = document.createElement("canvas");
      cv.width = Math.ceil(vp.width); cv.height = Math.ceil(vp.height);
      var cx = cv.getContext("2d", { willReadFrequently: true });
      if (!cx) throw new Error("MEM");
      cx.fillStyle = "#ffffff"; cx.fillRect(0, 0, cv.width, cv.height);
      await pg2.render({ canvasContext: cx, viewport: vp, background: "#ffffff",
        annotationMode: pdfjs.AnnotationMode.ENABLE }).promise;
      ri.boxes.forEach(function (bx) {
        var sb = C.shrinkBox(bx, 2, cv.width, cv.height);
        if (!sb) { skippedSmall++; return; }
        checked++;
        var data = cx.getImageData(sb.x0, sb.y0, sb.x1 - sb.x0, sb.y1 - sb.y0).data;
        for (var q = 0; q < data.length; q += 4) {
          if (data[q] > thr || data[q + 1] > thr || data[q + 2] > thr) { if (bBad.indexOf(ri.page) < 0) bBad.push(ri.page); break; }
        }
      });
      cv.width = 0; pg2.cleanup();
      await tick();
    }
    var bd = skippedSmall ? "小さい範囲は検査していません（" + skippedSmall + "個）" : "";
    res.push(raster.length
      ? { st: bBad.length ? "ng" : "ok", t: "黒塗りの範囲が真っ黒",
          d: (bBad.length ? "黒くない部分があるページ: " + bBad.join(", ") + "。" : "") + bd }
      : { st: "skip", t: "黒塗りの範囲が真っ黒", d: "黒塗りしたページがありません" });

    /* C: 探した語句が出力のどこにも見つからない */
    var normTerms = C.uniqNormalizedTerms(ctx.terms || []);
    if (!normTerms.length) {
      res.push({ st: "skip", t: "探した語句が出力のどこにも見つからない", d: "語句の指定なし（検査Cは省略）" });
    } else {
      var texts = [];
      for (var p = 1; p <= doc.numPages; p++) {
        var pg3 = await doc.getPage(p);
        var t3 = await pg3.getTextContent();
        texts.push(t3.items.map(function (it) { return typeof it.str === "string" ? it.str : ""; }).join(""));
        pg3.cleanup();
      }
      var found = C.findTermsInPages(texts, normTerms);
      var md = await doc.getMetadata();
      var metaTxt = Object.keys(md.info || {}).map(function (kk) { return typeof md.info[kk] === "string" ? md.info[kk] : ""; }).join(" ");
      var xmp = md.metadata && md.metadata.getRaw ? md.metadata.getRaw() : "";
      var metaFound = C.findTermsInPages([metaTxt + " " + xmp], normTerms).length > 0;
      var ds = [];
      var pgs = []; found.forEach(function (f) { if (pgs.indexOf(f.page) < 0) pgs.push(f.page); });
      if (pgs.length) ds.push("見つかったページ: " + pgs.join(", "));
      if (metaFound) ds.push("文書情報またはXMPに含まれています");
      res.push({ st: ds.length ? "ng" : "ok", t: "探した語句が出力のどこにも見つからない", d: ds.join("。") });
    }

    /* D: 文書情報が空 */
    var md2 = await doc.getMetadata();
    var dBad = INFO_KEYS.filter(function (kk) { var v = (md2.info || {})[kk]; return typeof v === "string" ? v.trim() !== "" : (v != null && v !== ""); });
    var hasXmp = !!md2.metadata;
    res.push({ st: dBad.length || hasXmp ? "ng" : "ok", t: "文書情報（タイトル・作成者など）とXMPが空",
      d: (dBad.length ? "値が入っている項目: " + dBad.join(", ") + "。" : "") + (hasXmp ? "XMPがあります。" : "") });

    /* E: 添付ファイル・フォーム・JavaScript・しおりがない */
    var eBad = [], annots = 0, jsAnnots = 0;
    try {
      var chk = await PL.PDFDocument.load(outBytes);
      var cat = chk.catalog;
      ["Names", "AcroForm", "OpenAction", "Outlines", "AA"].forEach(function (kk) {
        if (cat.get(PL.PDFName.of(kk))) eBad.push(kk);
      });
      chk.getPages().forEach(function (pp) {
        var an = pp.node.lookup(PL.PDFName.of("Annots"));
        if (an && an.size) {
          for (var z = 0; z < an.size(); z++) {
            annots++;
            var a = an.lookup(z);
            if (a && a.get) {
              if (a.get(PL.PDFName.of("AA"))) jsAnnots++;
              var act = a.lookup(PL.PDFName.of("A"));
              if (act && act.get) {
                var s = act.lookup(PL.PDFName.of("S"));
                if (s && String(s) === "/JavaScript") jsAnnots++;
              }
            }
          }
        }
      });
    } catch (e) { eBad.push("読み直し失敗"); }
    var ed = [];
    if (eBad.length) ed.push("残っている項目: " + eBad.join(", "));
    if (jsAnnots) ed.push("動作（JavaScript等）つきの注釈が " + jsAnnots + " 件あります。『黒塗りしないページも画像にする』をONにしてください");
    ed.push("黒塗りしないページの注釈: " + annots + "件");
    res.push({ st: (eBad.length || jsAnnots) ? "ng" : "ok", t: "添付ファイル・フォーム・JavaScriptがない", d: ed.join("。") });

    renderResults(res, ctx);
    await renderPreview(doc, rasterPages);
    var pass = !res.some(function (r) { return r.st === "ng"; });
    $("r-save").disabled = !pass;
    dl("kdl_tool_run", { mode: pass ? "pass" : "fail" });
    return { pass: pass, results: res };
  }

  function renderResults(res, ctx) {
    var ul = $("r-results"); ul.textContent = "";
    res.forEach(function (r) {
      var li = document.createElement("li");
      li.className = "t-res " + r.st;
      var mark = document.createElement("span"); mark.className = "t-mark";
      mark.textContent = r.st === "ok" ? "✔" : r.st === "ng" ? "✖" : "－";
      mark.setAttribute("aria-label", r.st === "ok" ? "問題なし" : r.st === "ng" ? "問題あり" : "対象なし");
      var tx = document.createElement("span");
      tx.textContent = r.t + (r.d ? "（" + r.d + "）" : "");
      li.appendChild(mark); li.appendChild(tx); ul.appendChild(li);
    });
    var li2 = document.createElement("li"); li2.className = "t-res skip";
    var m2 = document.createElement("span"); m2.className = "t-mark"; m2.textContent = "ℹ";
    var t2 = document.createElement("span");
    t2.textContent = "元のしおり（アウトライン）とページ内リンクは、出力のPDF全体で失われます。";
    li2.appendChild(m2); li2.appendChild(t2); ul.appendChild(li2);
    (ctx.notes || []).forEach(function (n) {
      var l = document.createElement("li"); l.className = "t-res skip";
      var mm = document.createElement("span"); mm.className = "t-mark"; mm.textContent = "ℹ";
      var tt = document.createElement("span"); tt.textContent = n;
      l.appendChild(mm); l.appendChild(tt); ul.appendChild(l);
    });
    $("r-resultnote").hidden = false;
    $("r-reverify").hidden = false;
    var ng = res.some(function (r) { return r.st === "ng"; });
    $("r-verdict").textContent = ng ? "✖ があるため保存できません。範囲や設定を見直して、もう一度実行してください。" : "検査の項目に ✖ はありません。出力プレビューを拡大して目で確かめてから保存してください。";
    $("r-verdict").className = "t-verdict " + (ng ? "ng" : "ok");
  }

  async function renderPreview(doc, rasterPages) {
    var host = $("r-preview"); host.textContent = "";
    $("r-preview-wrap").hidden = false;
    if (!rasterPages.length) { host.textContent = "黒塗りしたページはありません。"; return; }
    for (var i = 0; i < rasterPages.length; i++) {
      var pn = rasterPages[i];
      var pg = await doc.getPage(pn);
      var v1 = pg.getViewport({ scale: 1 });
      var sc = Math.min(1.4, 640 / v1.width);
      var vp = pg.getViewport({ scale: sc });
      var fig = document.createElement("figure"); fig.className = "t-pfig";
      var cv = document.createElement("canvas");
      cv.width = Math.ceil(vp.width); cv.height = Math.ceil(vp.height);
      var cx = cv.getContext("2d");
      cx.fillStyle = "#fff"; cx.fillRect(0, 0, cv.width, cv.height);
      await pg.render({ canvasContext: cx, viewport: vp, background: "#ffffff",
        annotationMode: S.pdfjs.AnnotationMode.ENABLE }).promise;
      var cap = document.createElement("figcaption"); cap.textContent = pn + "ページ目（黒塗り後）";
      fig.appendChild(cv); fig.appendChild(cap); host.appendChild(fig);
      pg.cleanup();
      if (i >= 29) { var more = document.createElement("p"); more.textContent = "プレビューは30ページ分までです。"; host.appendChild(more); break; }
    }
  }

  async function reverify() {
    if (!S.out || S.running) return;
    var c = S.out.ctx;
    var bytes = S.out.bytes;
    setBusy(true); $("r-cancel").hidden = true; $("r-progress").hidden = true; $("r-progtext").hidden = true;
    try {
      c.terms = C.parseTerms($("r-find").value).concat(C.parseTerms($("r-verify").value));
      await verify(bytes, c);
    } catch (e) { showErr("検査に失敗しました。"); }
    finally { setBusy(false); }
  }

  /* ---------- 保存 ---------- */
  function save() {
    if (!S.out || $("r-save").disabled) return;
    var name = C.finalOutName($("r-out").value, S.name);
    var blob = new Blob([S.out.bytes], { type: "application/pdf" });
    var url = URL.createObjectURL(blob);
    var msg = $("r-savemsg");
    var inApp = /(Line\/|FBAN|FBAV|Instagram|MicroMessenger|Twitter)/i.test(navigator.userAgent || "");
    var canDl = ("download" in HTMLAnchorElement.prototype) && !inApp;
    if (canDl) {
      var a = document.createElement("a");
      a.href = url; a.download = name; a.rel = "noopener";
      document.body.appendChild(a); a.click(); a.remove();
      msg.textContent = "保存しました（" + name + "）。元のファイルの保管・削除は、ご自身で行ってください。";
    } else {
      window.open(url, "_blank");
      msg.textContent = "ブラウザで開いて保存してください。";
    }
    dl("kdl_file_export", { format: "pdf" });
    setTimeout(function () { URL.revokeObjectURL(url); }, 60000);
  }

  /* ---------- 画面の結線 ---------- */
  function init() {
    var drop = $("r-drop"), file = $("r-file");
    $("r-pick").addEventListener("click", function () { file.click(); });
    drop.addEventListener("click", function () { file.click(); });
    drop.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); file.click(); } });
    ["dragenter", "dragover"].forEach(function (t) { drop.addEventListener(t, function (e) { e.preventDefault(); drop.classList.add("over"); }); });
    ["dragleave", "drop"].forEach(function (t) { drop.addEventListener(t, function (e) { e.preventDefault(); drop.classList.remove("over"); }); });
    drop.addEventListener("drop", function (e) {
      var f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
      if (f) handleFile(f);
    });
    file.addEventListener("change", function () {
      var f = file.files && file.files[0];
      if (f) handleFile(f);
      file.value = "";
    });
    var ov = $("r-boxes");
    ov.addEventListener("pointerdown", onDown);
    ov.addEventListener("pointermove", onMove);
    ov.addEventListener("pointerup", onUp);
    ov.addEventListener("pointercancel", function () { drag = null; var r = $("r-rub"); if (r) r.remove(); });
    $("r-mode-select").addEventListener("click", function () { setMode("select"); });
    $("r-mode-move").addEventListener("click", function () { setMode("move"); });
    $("r-undo").addEventListener("click", undo);
    $("r-delsel").addEventListener("click", delSelected);
    $("r-applyall").addEventListener("click", applyAll);
    $("r-zoom").addEventListener("change", function () { var v = $("r-zoom").value; setZoom(v === "fit" ? "fit" : Number(v)); });
    $("r-zoomin").addEventListener("click", function () { stepZoom(1); });
    $("r-zoomout").addEventListener("click", function () { stepZoom(-1); });
    $("r-findbtn").addEventListener("click", findAndSelect);
    $("r-find").addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); findAndSelect(); } });
    $("r-run").addEventListener("click", run);
    $("r-cancel").addEventListener("click", function () { S.cancelled = true; });
    $("r-reverify").addEventListener("click", reverify);
    $("r-save").addEventListener("click", save);
    var lastW = window.innerWidth, t = null;
    window.addEventListener("resize", function () {
      if (window.innerWidth === lastW) return;
      lastW = window.innerWidth;
      clearTimeout(t); t = setTimeout(function () { if (S.doc && S.zoom === "fit") showPage(S.cur); }, 250);
    });
    setMode("select");
    $("r-js-only").hidden = false;
    window.KdlRedact = { verify: verify };
  }
  init();
})();
