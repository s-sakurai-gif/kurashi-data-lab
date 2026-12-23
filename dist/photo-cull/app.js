"use strict";
(function () {
  var L = window.PhotoCullLib;
  var $ = function (id) { return document.getElementById(id); };
  var coarse = window.matchMedia && matchMedia("(pointer:coarse)").matches;
  var MAXN = coarse ? 100 : 300, MAXSIZE = 30 * 1024 * 1024;
  var files = [], items = [], keep = [], groups = [], cancelled = false, tab = "group";
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function track(mode, bucket) {
    try { window.dataLayer = window.dataLayer || [];
      window.dataLayer.push({ event: "tool_run", tool_slug: "photo-cull", mode: mode, count_bucket: bucket }); } catch (e) {}
  }
  function bucket(n) { return n <= 10 ? "1-10" : n <= 50 ? "11-50" : n <= 100 ? "51-100" : "101-300"; }
  function setFiles(list) {
    var arr = Array.prototype.slice.call(list || []);
    var note = "";
    if (arr.length > MAXN) { note = MAXN + "枚を超えた分は含めていません。"; arr = arr.slice(0, MAXN); }
    files = arr;
    $("fileInfo").textContent = files.length ? files.length + "枚を選んでいます。" + note : note;
  }
  $("files").addEventListener("change", function (e) { setFiles(e.target.files); });
  var drop = $("drop");
  ["dragover", "dragenter"].forEach(function (ev) { drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.add("on"); }); });
  ["dragleave", "drop"].forEach(function (ev) { drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.remove("on"); }); });
  drop.addEventListener("drop", function (e) { setFiles(e.dataTransfer.files); });
  function loadBitmap(file) {
    if (window.createImageBitmap) {
      return createImageBitmap(file, { imageOrientation: "from-image" }).catch(function () { return createImageBitmap(file); });
    }
    return new Promise(function (res, rej) {
      var url = URL.createObjectURL(file), img = new Image();
      img.onload = function () { URL.revokeObjectURL(url); res(img); };
      img.onerror = function () { URL.revokeObjectURL(url); rej(new Error("load")); };
      img.src = url;
    });
  }
  function grayOf(canvas) {
    var ctx = canvas.getContext("2d", { willReadFrequently: true });
    var d = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
    var g = new Float64Array(canvas.width * canvas.height);
    for (var i = 0, j = 0; i < d.length; i += 4, j++) g[j] = 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
    return g;
  }
  function scaledCanvas(src, w, h) {
    var c = document.createElement("canvas"); c.width = w; c.height = h;
    var ctx = c.getContext("2d"); ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high";
    ctx.drawImage(src, 0, 0, w, h); return c;
  }
  function analyze(file) {
    if (file.size > MAXSIZE) return Promise.resolve({ name: file.name, file: file, error: "30MBを超えています" });
    return loadBitmap(file).then(function (bmp) {
      var W = bmp.width, H = bmp.height;
      if (Math.max(W, H) < 64) { if (bmp.close) bmp.close();
        return { name: file.name, file: file, error: "小さすぎるため解析対象外です（長辺64px未満）" }; }
      var s = Math.min(1, 512 / Math.max(W, H));
      var aw = Math.max(3, Math.round(W * s)), ah = Math.max(3, Math.round(H * s));
      var blur = L.laplacianVariance(grayOf(scaledCanvas(bmp, aw, ah)), aw, ah);
      var hash = L.dhash(grayOf(scaledCanvas(bmp, 9, 8)));
      var ts = Math.min(1, 256 / Math.max(W, H));
      var thumb = scaledCanvas(bmp, Math.max(1, Math.round(W * ts)), Math.max(1, Math.round(H * ts))).toDataURL("image/jpeg", 0.7);
      if (bmp.close) bmp.close();
      return { name: file.name, file: file, blur: blur, hash: hash, thumb: thumb, w: W, h: H };
    }).catch(function () {
      var heic = /\.hei[cf]$/i.test(file.name) || /hei[cf]/i.test(file.type || "");
      return { name: file.name, file: file, error: heic ?
        "この形式はこのブラウザで読めません。JPEGに変換してから入れてください" : "読み込めませんでした" };
    });
  }
  $("cancel").addEventListener("click", function () { cancelled = true; });
  $("start").addEventListener("click", function () {
    var err = $("err"); err.textContent = "";
    if (!files.length) { err.textContent = "写真を選んでください。"; return; }
    var blurThr = Number($("blurThreshold").value), simThr = Number($("simThreshold").value);
    if (!(blurThr >= 0 && blurThr <= 1000) || !(simThr >= 0 && simThr <= 32)) {
      err.textContent = "しきい値の範囲を確認してください（ブレ0〜1000、似た写真0〜32）。"; return; }
    cancelled = false; items = [];
    $("start").disabled = true; $("cancel").hidden = false;
    track("blur_dhash", bucket(files.length));
    var i = 0;
    function step() {
      if (cancelled || i >= files.length) { finish(blurThr, simThr); return; }
      $("prog").max = files.length; $("prog").value = i;
      $("progText").textContent = i + " / " + files.length + "枚";
      analyze(files[i]).then(function (it) {
        items.push(it); i++;
        requestAnimationFrame(step);
      });
    }
    step();
  });
  function finish(blurThr, simThr) {
    $("start").disabled = false; $("cancel").hidden = true;
    $("prog").value = items.length;
    $("progText").textContent = items.length + " / " + files.length + "枚" + (cancelled ? "（中止しました）" : "");
    var ok = items.filter(function (it) { return !it.error; });
    var res = L.groupPhotos(ok, simThr);
    groups = res.groups;
    // ok の添字から items 全体の添字へ戻す
    var okIdx = items.map(function (it, i) { return it.error ? -1 : i; }).filter(function (i) { return i >= 0; });
    groups = groups.map(function (g) { return g.map(function (j) { return okIdx[j]; }); });
    keep = L.initialKeep(items.map(function (it) { return { blur: it.error ? -1 : it.blur }; }), groups, blurThr);
    render(blurThr);
  }
  function card(idx, blurThr, isRep) {
    var it = items[idx];
    if (it.error) return '<figure class="pc-card pc-ng"><figcaption>' + esc(it.name) +
      '<br><span class="err">' + esc(it.error) + "</span></figcaption></figure>";
    var blurry = it.blur < blurThr;
    return '<figure class="pc-card"><button type="button" class="pc-thumb" data-view="' + idx +
      '" aria-label="' + esc(it.name) + 'を拡大"><img alt="" src="' + it.thumb + '"></button>' +
      "<figcaption>" + esc(it.name) + "<br>ブレ値 " + Math.round(it.blur) +
      (blurry ? ' <span class="pc-badge pc-blur">ブレの疑い</span>' : "") +
      (isRep ? ' <span class="pc-badge pc-rep">残す候補</span>' : "") +
      '<br><label><input type="checkbox" data-keep="' + idx + '"' + (keep[idx] ? " checked" : "") +
      "> 残す</label></figcaption></figure>";
  }
  function render(blurThr) {
    var ok = items.filter(function (it) { return !it.error; });
    var blurry = ok.filter(function (it) { return it.blur < blurThr; }).length;
    var multi = groups.filter(function (g) { return g.length > 1; });
    var inMulti = multi.reduce(function (a, g) { return a + g.length; }, 0);
    var html = "<p class=\"pc-sum\">" + items.length + "枚中、ブレの疑い" + blurry +
      "枚、似た写真のグループ" + multi.length + "組（" + inMulti + "枚）です。</p>";
    html += '<div role="tablist" aria-label="表示切替">' +
      [["group", "グループ"], ["blur", "ブレ順"], ["all", "すべて"]].map(function (t) {
        return '<button type="button" role="tab" data-tab="' + t[0] + '" aria-selected="' +
          (tab === t[0]) + '">' + t[1] + "</button>"; }).join("") + "</div>";
    html += '<p><button type="button" id="bulkBlur">ブレの疑いをすべて外す</button> ' +
      '<button type="button" id="bulkRep">各グループの候補だけ残す</button></p>';
    if (tab === "group") {
      multi.forEach(function (g, gi) {
        html += "<h3>グループ" + (gi + 1) + "（" + g.length + "枚）</h3><div class=\"pc-grid\">" +
          g.map(function (idx, j) { return card(idx, blurThr, j === 0); }).join("") + "</div>";
      });
      var singles = groups.filter(function (g) { return g.length === 1; }).map(function (g) { return g[0]; });
      if (singles.length) html += "<h3>単独の写真（" + singles.length + "枚）</h3><div class=\"pc-grid\">" +
        singles.map(function (idx) { return card(idx, blurThr, false); }).join("") + "</div>";
    } else {
      var idxs = items.map(function (_, i) { return i; });
      if (tab === "blur") idxs.sort(function (a, b) {
        return (items[a].error ? -1 : items[a].blur) - (items[b].error ? -1 : items[b].blur); });
      var reps = {};
      groups.forEach(function (g) { if (g.length > 1) reps[g[0]] = 1; });
      html += '<div class="pc-grid">' + idxs.map(function (idx) { return card(idx, blurThr, !!reps[idx]); }).join("") + "</div>";
    }
    $("r").innerHTML = html;
    $("saveBox").hidden = false;
    updateSaveInfo();
    Array.prototype.forEach.call(document.querySelectorAll("[data-tab]"), function (b) {
      b.addEventListener("click", function () { tab = b.getAttribute("data-tab"); render(blurThr); }); });
    Array.prototype.forEach.call(document.querySelectorAll("[data-keep]"), function (c) {
      c.addEventListener("change", function () { keep[Number(c.getAttribute("data-keep"))] = c.checked; updateSaveInfo(); }); });
    Array.prototype.forEach.call(document.querySelectorAll("[data-view]"), function (b) {
      b.addEventListener("click", function () { view(Number(b.getAttribute("data-view"))); }); });
    $("bulkBlur").addEventListener("click", function () {
      items.forEach(function (it, i) { if (!it.error && it.blur < blurThr) keep[i] = false; }); render(blurThr); });
    $("bulkRep").addEventListener("click", function () {
      keep = items.map(function () { return false; });
      groups.forEach(function (g) { if (items[g[0]].blur >= blurThr) keep[g[0]] = true; }); render(blurThr); });
  }
  var viewIdx = -1;
  function view(idx) {
    viewIdx = idx;
    var it = items[idx], dlg = $("viewer");
    $("viewerImg").src = URL.createObjectURL(it.file);
    $("viewerCap").textContent = it.name + "（ブレ値 " + Math.round(it.blur) + "）";
    if (dlg.showModal) dlg.showModal(); else dlg.setAttribute("open", "");
  }
  $("viewer").addEventListener("keydown", function (e) {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    var okIdx = items.map(function (it, i) { return it.error ? -1 : i; }).filter(function (i) { return i >= 0; });
    var pos = okIdx.indexOf(viewIdx) + (e.key === "ArrowRight" ? 1 : -1);
    if (pos >= 0 && pos < okIdx.length) view(okIdx[pos]);
  });
  $("viewerClose").addEventListener("click", function () { $("viewer").close(); });
  function selected() { return items.filter(function (it, i) { return keep[i] && !it.error; }); }
  function updateSaveInfo() {
    var sel = selected(), bytes = sel.reduce(function (a, it) { return a + it.file.size; }, 0);
    $("saveInfo").textContent = "選んだ写真 " + sel.length + "枚、合計約" +
      (bytes / 1048576).toFixed(1) + "MB。元のファイルは変更・削除しません。このページは写真を削除しません。";
  }
  function download(blob, name) {
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
  }
  $("saveZip").addEventListener("click", function () {
    var sel = selected();
    if (!sel.length) { $("err").textContent = "残す写真が選ばれていません。"; return; }
    var names = L.uniqueNames(sel.map(function (it) { return it.name; }));
    Promise.all(sel.map(function (it) { return it.file.arrayBuffer(); })).then(function (bufs) {
      var zip = L.makeZip(bufs.map(function (b, i) { return { name: names[i], data: new Uint8Array(b) }; }));
      download(new Blob([zip], { type: "application/zip" }), "photo-cull.zip");
      try { window.dataLayer.push({ event: "tool_output", tool_slug: "photo-cull", format: "zip" }); } catch (e) {}
    }).catch(function () { $("err").textContent = "保存に失敗しました。枚数を減らして再度お試しください。"; });
  });
  $("saveShare").addEventListener("click", function () {
    var sel = selected();
    if (!sel.length) { $("err").textContent = "残す写真が選ばれていません。"; return; }
    if (navigator.canShare && navigator.canShare({ files: sel.map(function (it) { return it.file; }) })) {
      navigator.share({ files: sel.map(function (it) { return it.file; }) }).catch(function () {});
    } else { $("err").textContent = "この環境では共有できません。ZIPで保存してください。"; }
  });
})();
