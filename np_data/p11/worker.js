/* 11番 文書の新旧比較: Web Worker（比較処理をメインスレッドから分ける） */
importScripts("core.js");
self.onmessage = function (e) {
  var d = e.data;
  try {
    var result = self.DocCompareCore.compare(d.oldText, d.newText, d.opts);
    self.postMessage({ ok: true, result: result });
  } catch (err) {
    self.postMessage({ ok: false, error: String(err && err.message || err) });
  }
};
