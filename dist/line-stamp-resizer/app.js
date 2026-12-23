/* LINEスタンプ画像 規格チェック＆一括変換: 画面の処理。画像は端末内の Canvas だけで扱い、外へは送らない。 */
(function () {
  'use strict';
  var L = window.LSR, SPEC = L.SPEC, TOOL = 'line-stamp-resizer';
  var $ = function (id) { return document.getElementById(id); };
  function eh(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  // 計測は dataLayer.push だけ。利用者の入力・ファイル名・中身は入れない（固定の語と数だけ）
  function track(name, params) {
    try {
      window.dataLayer = window.dataLayer || [];
      var o = { event: name, tool: TOOL };
      for (var k in params) o[k] = params[k];
      window.dataLayer.push(o);
    } catch (e) { /* 計測に失敗しても動作は続ける */ }
  }
  function trackError(code) { track('tool_error', { code: code }); }

  var ROLE_LABEL = { body: '本体', main: 'メイン', tab: 'タブ', skip: '使わない' };
  var items = [];          // {id,file,name,w,h,role,url,err}
  var nextId = 1;
  var previewUrls = [];
  var zipBytes = null, lastNg = 0, busy = false, shown = false;

  if (!document.createElement('canvas').getContext) {
    $('r').innerHTML = '<p>このブラウザはCanvasに対応していないため、利用できません。</p>';
    return;
  }

  // ---------- 画像の読み込み ----------
  function decode(file) {
    if (window.createImageBitmap) {
      return createImageBitmap(file, { imageOrientation: 'from-image' }).catch(function () {
        return createImageBitmap(file);
      }).catch(function () { return decodeViaImage(file); });
    }
    return decodeViaImage(file);
  }
  function decodeViaImage(file) {
    return new Promise(function (resolve, reject) {
      var u = URL.createObjectURL(file), im = new Image();
      im.onload = function () { URL.revokeObjectURL(u); resolve(im); };
      im.onerror = function () { URL.revokeObjectURL(u); reject(new Error('decode')); };
      im.src = u;
    });
  }
  function closeBmp(b) { try { if (b && b.close) b.close(); } catch (e) { /* 無視 */ } }

  function setNotice(t) { $('notice').textContent = t || ''; }

  async function addFiles(fileList) {
    var arr = Array.prototype.slice.call(fileList || []);
    if (!arr.length) return;
    arr.sort(function (a, b) { return L.naturalCompare(a.name, b.name); });
    var msgs = [], overCount = 0;
    for (var i = 0; i < arr.length; i++) {
      var f = arr[i];
      if (items.length >= SPEC.maxFiles) { overCount++; continue; }
      if (f.size > SPEC.maxInputBytes) { msgs.push('1枚10MBを超える画像は追加できません。'); trackError('over_limit'); continue; }
      setNotice('読み込み中 ' + (items.length + 1) + '/' + SPEC.maxFiles);
      var it = { id: nextId++, file: f, name: f.name, w: 0, h: 0, role: L.guessRole(f.name), url: '', err: '' };
      try {
        var bmp = await decode(f);
        it.w = bmp.width; it.h = bmp.height;
        closeBmp(bmp);
        it.url = URL.createObjectURL(f);
      } catch (e) {
        it.err = '読み込めませんでした';
        it.role = 'skip';
        trackError('decode');
      }
      items.push(it);
    }
    if (overCount) { msgs.push('上限のため追加できません（' + overCount + '枚）。最大' + SPEC.maxFiles + '枚です。'); trackError('over_limit'); }
    var uniq = msgs.filter(function (m, k) { return msgs.indexOf(m) === k; });
    setNotice(uniq.join(' '));
    markStale();
    renderList();
  }

  // ---------- 画像リスト ----------
  function renderList() {
    var ul = $('list');
    if (!items.length) { ul.innerHTML = ''; $('listHead').hidden = true; return; }
    $('listHead').hidden = false;
    $('count').textContent = items.length + '/' + SPEC.maxFiles + '枚';
    ul.innerHTML = items.map(function (it, i) {
      var thumb = it.url ? '<img class="thumb" src="' + it.url + '" alt="">' : '<span class="thumb thumb-x" aria-hidden="true">?</span>';
      var opts = ['body', 'main', 'tab', 'skip'].map(function (r) {
        return '<option value="' + r + '"' + (it.role === r ? ' selected' : '') + '>' + ROLE_LABEL[r] + '</option>';
      }).join('');
      var dims = it.err ? '<span class="err">' + eh(it.err) + '</span>' : it.w + '×' + it.h + 'px';
      return '<li data-id="' + it.id + '">' + thumb +
        '<div class="meta"><span class="nm">' + eh(it.name) + '</span><span class="dm">' + dims + '</span></div>' +
        '<label class="rl">役割 <select data-act="role" aria-label="役割">' + opts + '</select></label>' +
        '<span class="btns"><button type="button" data-act="up" aria-label="上へ"' + (i === 0 ? ' disabled' : '') + '>↑</button>' +
        '<button type="button" data-act="down" aria-label="下へ"' + (i === items.length - 1 ? ' disabled' : '') + '>↓</button>' +
        '<button type="button" data-act="del" aria-label="削除">削除</button></span></li>';
    }).join('');
  }
  function findIdx(id) { for (var i = 0; i < items.length; i++) if (items[i].id === id) return i; return -1; }
  $('list').addEventListener('click', function (e) {
    var b = e.target.closest('button[data-act]');
    if (!b) return;
    var li = b.closest('li'), i = findIdx(+li.getAttribute('data-id'));
    if (i < 0) return;
    var act = b.getAttribute('data-act');
    if (act === 'up' && i > 0) { var t = items[i - 1]; items[i - 1] = items[i]; items[i] = t; }
    else if (act === 'down' && i < items.length - 1) { var u = items[i + 1]; items[i + 1] = items[i]; items[i] = u; }
    else if (act === 'del') { if (items[i].url) URL.revokeObjectURL(items[i].url); items.splice(i, 1); }
    markStale(); renderList();
  });
  $('list').addEventListener('change', function (e) {
    var s = e.target.closest('select[data-act="role"]');
    if (!s) return;
    var i = findIdx(+s.closest('li').getAttribute('data-id'));
    if (i >= 0) { items[i].role = s.value; markStale(); }
  });
  $('clearAll').addEventListener('click', function () {
    items.forEach(function (it) { if (it.url) URL.revokeObjectURL(it.url); });
    items = []; setNotice(''); markStale(); renderList();
  });

  // ---------- 追加（選択・ドロップ） ----------
  $('files').addEventListener('change', function () {
    var fl = this.files; addFiles(fl).then(function () { $('files').value = ''; });
  });
  var dz = $('drop');
  ['dragenter', 'dragover'].forEach(function (n) {
    dz.addEventListener(n, function (e) { e.preventDefault(); dz.classList.add('on'); });
  });
  ['dragleave', 'drop'].forEach(function (n) {
    dz.addEventListener(n, function (e) { e.preventDefault(); dz.classList.remove('on'); });
  });
  dz.addEventListener('drop', function (e) { addFiles(e.dataTransfer && e.dataTransfer.files); });

  // ---------- 変換 ----------
  function opts() {
    return {
      autoTrim: $('autoTrim').checked,
      alphaThr: L.clampInt($('alphaThr').value, 0, 255, 8),
      allowUpscale: $('allowUpscale').checked,
      tabMargin: L.clampInt($('tabMargin').value, 0, 10, 4),
      removeBg: $('removeBg').checked,
      bgTol: L.clampInt($('bgTol').value, 0, 60, 20),
      addDpi: $('addDpi').checked
    };
  }
  function markStale() {
    if (shown && !busy) { shown = false; zipBytes = null; $('save').disabled = true; $('r').innerHTML = '<p class="stale">画像や設定を変えたので、もう一度「変換して検査する」を押してください。</p>'; clearPreview(); }
  }
  ['autoTrim', 'alphaThr', 'allowUpscale', 'tabMargin', 'removeBg', 'bgTol', 'addDpi'].forEach(function (id) {
    $(id).addEventListener('change', markStale);
  });
  function clearPreview() {
    previewUrls.forEach(function (u) { URL.revokeObjectURL(u); });
    previewUrls = [];
    $('preview').innerHTML = '';
    $('previewWrap').hidden = true;
  }
  function toBlob(canvas) {
    return new Promise(function (res, rej) {
      canvas.toBlob(function (b) { b ? res(b) : rej(new Error('blob')); }, 'image/png');
    });
  }
  function bytesOf(blob) {
    if (blob.arrayBuffer) return blob.arrayBuffer().then(function (a) { return new Uint8Array(a); });
    return new Promise(function (res, rej) {
      var fr = new FileReader();
      fr.onload = function () { res(new Uint8Array(fr.result)); };
      fr.onerror = function () { rej(fr.error); };
      fr.readAsArrayBuffer(blob);
    });
  }

  // 1枚を処理。戻り値 {bytes, kind, lay, hasAlpha} か {ng: 理由}
  async function processOne(it, kind, o) {
    var bmp;
    try { bmp = await decode(it.file); } catch (e) { return { ng: '読み込めませんでした', code: 'decode' }; }
    var w = bmp.width, h = bmp.height;
    var f = Math.min(1, SPEC.maxSide / Math.max(w, h));
    var ww = Math.max(1, Math.round(w * f)), wh = Math.max(1, Math.round(h * f));
    var c = document.createElement('canvas');
    c.width = ww; c.height = wh;
    var ctx = c.getContext('2d', { willReadFrequently: true });
    ctx.drawImage(bmp, 0, 0, ww, wh);
    closeBmp(bmp);
    var img = ctx.getImageData(0, 0, ww, wh);
    if (o.removeBg) {
      var removed = L.removeBackground(img.data, ww, wh, o.bgTol);
      if (removed / (ww * wh) > 0.95) return { ng: '背景を透明にしすぎて絵が残りません。「背景色との差の許容」を下げてください', code: 'empty' };
      ctx.putImageData(img, 0, 0);
    }
    var hasAlpha = L.hasTransparency(img.data);
    var box = o.autoTrim ? L.trimBox(img.data, ww, wh, o.alphaThr) : { x: 0, y: 0, w: ww, h: wh };
    if (!box) return { ng: '画像が空です', code: 'empty' };
    var lay = L.layout(kind, box.w, box.h, o);
    var out = document.createElement('canvas');
    out.width = lay.W; out.height = lay.H;
    var oc = out.getContext('2d');
    oc.clearRect(0, 0, lay.W, lay.H);
    oc.imageSmoothingEnabled = true;
    oc.imageSmoothingQuality = 'high';
    oc.drawImage(c, box.x, box.y, box.w, box.h, lay.x, lay.y, lay.dw, lay.dh);
    var blob = await toBlob(out);
    var bytes = await bytesOf(blob);
    if (o.addDpi) bytes = L.insertPhys(bytes);
    out.width = 1; c.width = 1; // 大きいキャンバスのメモリを早めに手放す
    return { bytes: bytes, kind: kind, lay: lay, hasAlpha: hasAlpha };
  }

  var ST = { ok: '○', warn: '注意', ng: 'NG' };
  function row(label, st, text) {
    return { label: label, st: st, text: text };
  }

  async function run() {
    if (busy) return;
    var o = opts();
    var use = items.filter(function (it) { return !it.err && it.role !== 'skip'; });
    var failedRead = items.filter(function (it) { return it.err; }).length;
    clearPreview(); zipBytes = null; shown = false; $('save').disabled = true;
    if (!use.length) {
      $('r').innerHTML = '<p class="msg-ng">画像を追加してください。</p>';
      trackError('empty');
      return;
    }
    busy = true; $('run').disabled = true;
    var bodies = [], mains = [], tabs = [], skippedExtra = 0, ngItems = [];
    for (var i = 0; i < use.length; i++) {
      var it = use[i];
      $('progress').textContent = '変換中 ' + (i + 1) + '/' + use.length;
      if (it.role === 'main' && mains.length >= 1) { skippedExtra++; continue; }
      if (it.role === 'tab' && tabs.length >= 1) { skippedExtra++; continue; }
      var res;
      try { res = await processOne(it, it.role, o); } catch (e) { res = { ng: '変換できませんでした', code: 'decode' }; }
      if (res.ng) { ngItems.push({ name: it.name, why: res.ng }); trackError(res.code || 'decode'); continue; }
      (it.role === 'main' ? mains : it.role === 'tab' ? tabs : bodies).push(res);
    }
    $('progress').textContent = '';

    // ZIP
    var files = [];
    bodies.forEach(function (r, k) { files.push({ name: (k < 9 ? '0' : '') + (k + 1) + '.png', data: r.bytes, r: r }); });
    mains.forEach(function (r) { files.push({ name: 'main.png', data: r.bytes, r: r }); });
    tabs.forEach(function (r) { files.push({ name: 'tab.png', data: r.bytes, r: r }); });
    var zip = files.length ? L.zipStore(files) : null;

    // 検査
    var rows = [], n = bodies.length;
    if (L.isAllowedCount(n)) rows.push(row('本体の枚数', 'ok', n + '枚（8・16・24・32・40のいずれか）'));
    else if (n === 0) rows.push(row('本体の枚数', 'ng', '本体の画像がありません。8・16・24・32・40枚のいずれかが必要です'));
    else if (n > 40) rows.push(row('本体の枚数', 'ng', '現在' + n + '枚。本体は最大40枚です'));
    else { var sg = L.suggestCount(n); rows.push(row('本体の枚数', 'ng', '枚数NG: 現在' + n + '枚。あと' + (sg - n) + '枚で' + sg + '枚セットになります')); }
    rows.push(row('メイン画像', mains.length ? 'ok' : 'warn', mains.length ? '1枚（' + SPEC.main.w + '×' + SPEC.main.h + 'px）' : 'メイン画像がありません。役割を「メイン」にした画像を1枚入れてください'));
    rows.push(row('タブ画像', tabs.length ? 'ok' : 'warn', tabs.length ? '1枚（' + SPEC.tab.w + '×' + SPEC.tab.h + 'px）' : 'タブ画像がありません。役割を「タブ」にした画像を1枚入れてください'));
    if (skippedExtra) rows.push(row('役割の重複', 'warn', 'メインまたはタブが複数あるため、最初の1枚だけを使い、残り' + skippedExtra + '枚は使っていません'));
    var up = files.filter(function (f) { return f.r.lay.needUpscale; }).length;
    rows.push(row('各画像の寸法', up ? 'warn' : 'ok',
      '本体は' + SPEC.body.w + '×' + SPEC.body.h + '、メインは' + SPEC.main.w + '×' + SPEC.main.h + '、タブは' + SPEC.tab.w + '×' + SPEC.tab.h + 'に出力（すべて偶数）' +
      (up ? '。ただし' + up + '枚は元の画像が小さいため解像度が足りない可能性があります' : '')));
    rows.push(row('余白', 'ok', '本体・メインは内容の外側に' + SPEC.margin + 'pxの透明な余白を確保しました（規格は「10pxぐらい」）'));
    var opaque = files.filter(function (f) { return !f.r.hasAlpha; }).length;
    rows.push(row('透過', opaque ? 'warn' : 'ok', opaque ? opaque + '枚は背景が透過していません。背景を透明にする設定も試してください' : 'すべて透明な部分があります'));
    rows.push(row('ファイル形式', o.addDpi ? 'ok' : 'warn', o.addDpi ? 'PNG（RGB＋透過）・72dpiの情報つき' : 'PNG（RGB＋透過）。72dpiの情報を付けない設定です'));
    var big = files.filter(function (f) { return L.sizeNg(f.data.length); }).length;
    var zipNg = zip && zip.length > SPEC.zipMaxBytes;
    var capText = '最大 ' + (files.length ? Math.round(Math.max.apply(null, files.map(function (f) { return f.data.length; })) / 1024) : 0) + 'KB / 1枚（上限1MB）、ZIP ' + (zip ? (zip.length / 1048576).toFixed(2) : '0') + 'MB（上限60MB）';
    rows.push(row('容量', (big || zipNg) ? 'ng' : 'ok', (big || zipNg) ? ((big ? big + '枚が1MBを超えています。' : '') + (zipNg ? 'ZIPが60MBを超えています。' : '')) : capText));
    if (ngItems.length) rows.push(row('変換できなかった画像', 'ng', ngItems.length + '枚: ' + ngItems.map(function (x) { return eh(x.name) + '（' + eh(x.why) + '）'; }).join('、')));
    if (failedRead) rows.push(row('読み込めなかった画像', 'warn', failedRead + '枚は読み込めなかったため、変換に含めていません'));

    var ng = rows.filter(function (r) { return r.st === 'ng'; }).length;
    var warn = rows.filter(function (r) { return r.st === 'warn'; }).length;
    lastNg = ng;
    var html = '<p><strong>' + (ng ? 'NG ' + ng + '件' : 'NGなし') + '・注意 ' + warn + '件</strong>（' + files.length + '枚を変換しました）</p>' +
      '<div class="twrap"><table class="chk"><thead><tr><th>検査項目</th><th>結果</th><th>内容</th></tr></thead><tbody>' +
      rows.map(function (r) {
        // text は固定文言か eh 済みの文字列
        var t = r.label === '変換できなかった画像' ? r.text : eh(r.text);
        return '<tr class="st-' + r.st + '"><td>' + eh(r.label) + '</td><td><b>' + ST[r.st] + '</b></td><td>' + t + '</td></tr>';
      }).join('') + '</tbody></table></div>' +
      '<p class="hint">この検査は寸法・余白・枚数・透過・形式の目安です。審査に通ることを保証するものではありません。</p>';
    $('r').innerHTML = html;
    shown = true;

    // プレビュー
    if (files.length) {
      $('preview').innerHTML = '';
      files.forEach(function (f) {
        var u = URL.createObjectURL(new Blob([f.data], { type: 'image/png' }));
        previewUrls.push(u);
        var fig = document.createElement('figure');
        var im = document.createElement('img');
        im.src = u; im.alt = f.name + ' のプレビュー'; im.width = f.r.lay.W; im.height = f.r.lay.H;
        var cap = document.createElement('figcaption');
        cap.textContent = f.name + '  ' + f.r.lay.W + '×' + f.r.lay.H + '  ' + Math.max(1, Math.round(f.data.length / 1024)) + 'KB';
        fig.appendChild(im); fig.appendChild(cap);
        $('preview').appendChild(fig);
      });
      $('previewWrap').hidden = false;
      zipBytes = zip;
      $('save').disabled = false;
    }
    track('tool_run', { count: L.countBand(use.length), ok: ng === 0 ? 1 : 0 });
    busy = false; $('run').disabled = false;
  }
  $('run').addEventListener('click', run);

  // ---------- 保存 ----------
  $('save').addEventListener('click', function () {
    if (!zipBytes) return;
    var blob = new Blob([zipBytes], { type: 'application/zip' });
    var u = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = u; a.download = 'line-stamp.zip';
    document.body.appendChild(a); a.click(); document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(u); }, 2000);
    track('tool_export', { kind: 'zip', ng_count: lastNg });
  });

  // 関連サービス枠のクリック計測（枠の番号だけを送る）
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[rel~="sponsored"]');
    if (!a) return;
    var all = document.querySelectorAll('a[rel~="sponsored"]');
    var slot = Array.prototype.indexOf.call(all, a) + 1;
    track('affiliate_click', { slot: slot });
  });

  window.addEventListener('pagehide', function () {
    items.forEach(function (it) { if (it.url) URL.revokeObjectURL(it.url); });
    previewUrls.forEach(function (u) { URL.revokeObjectURL(u); });
  });
})();
