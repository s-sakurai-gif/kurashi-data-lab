"use strict";
/* No.35 Worker: 処理を画面と分けて行い、進行状況を返す。 */
importScripts("core.js");
self.onmessage = function (e) {
  var samples = new Float32Array(e.data.samples);
  try {
    var r = self.KdlVoice.processAudio(samples, e.data.opts, function (p) {
      self.postMessage({ type: "progress", value: p });
    });
    self.postMessage({ type: "done", samples: r.samples.buffer,
                       before: r.before, after: r.after, notes: r.notes },
                     [r.samples.buffer]);
  } catch (err) {
    self.postMessage({ type: "error", message: String(err && err.message || err) });
  }
};
