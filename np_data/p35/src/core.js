"use strict";
/* No.35 録音を聞きやすく: 音声処理の純粋関数。仕様書 batch-07 第35章。
   ノイズ除去は RNNoise(WASM) の代わりに、自前のスペクトル減算に縮小した実装
   （画面・本文に明記）。ラウドネスは BS.1770 の K特性＋ゲート方式。 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.KdlVoice = factory();
})(typeof self !== "undefined" ? self : this, function () {
  var SR = 48000;
  /* ---- ラウドネス（ITU-R BS.1770、モノラル、48kHz） ---- */
  var SHELF = { b: [1.53512485958697, -2.69169618940638, 1.19839281085285],
                a: [1, -1.69065929318241, 0.73248077421585] };
  var HP = { b: [1, -2, 1], a: [1, -1.99004745483398, 0.99007225036621] };
  function biquad(x, f) {
    var y = new Float64Array(x.length), x1 = 0, x2 = 0, y1 = 0, y2 = 0;
    for (var i = 0; i < x.length; i++) {
      var v = f.b[0] * x[i] + f.b[1] * x1 + f.b[2] * x2 - f.a[1] * y1 - f.a[2] * y2;
      x2 = x1; x1 = x[i]; y2 = y1; y1 = v; y[i] = v;
    }
    return y;
  }
  /* 統合ラウドネス LUFS。測れないときは null。 */
  function loudness(samples) {
    var block = 19200, hop = 4800; // 400ms、75%重ね
    if (samples.length < block) return null;
    var y = biquad(biquad(samples, SHELF), HP);
    var zs = [];
    for (var start = 0; start + block <= y.length; start += hop) {
      var sum = 0;
      for (var i = start; i < start + block; i++) sum += y[i] * y[i];
      zs.push(sum / block);
    }
    function gated(list) {
      if (!list.length) return null;
      var mean = list.reduce(function (a, b) { return a + b; }, 0) / list.length;
      return -0.691 + 10 * Math.log10(mean);
    }
    var abs = zs.filter(function (z) { return -0.691 + 10 * Math.log10(z) >= -70; });
    var first = gated(abs);
    if (first === null) return null;
    var rel = abs.filter(function (z) { return -0.691 + 10 * Math.log10(z) >= first - 10; });
    return gated(rel);
  }
  function peakDb(samples) {
    var p = 0;
    for (var i = 0; i < samples.length; i++) p = Math.max(p, Math.abs(samples[i]));
    return p === 0 ? -Infinity : 20 * Math.log10(p);
  }
  /* フレームRMS(dBFS)の下位10％点＝推定ノイズの大きさ */
  function noiseDb(samples) {
    var frame = 480, vals = [];
    for (var s = 0; s + frame <= samples.length; s += frame) {
      var sum = 0;
      for (var i = s; i < s + frame; i++) sum += samples[i] * samples[i];
      vals.push(20 * Math.log10(Math.max(Math.sqrt(sum / frame), 1e-9)));
    }
    if (!vals.length) return null;
    vals.sort(function (a, b) { return a - b; });
    return vals[Math.floor(vals.length * 0.1)];
  }
  function stats(samples) {
    return { seconds: samples.length / SR, loudness: loudness(samples),
             peak: peakDb(samples), noise: noiseDb(samples) };
  }
  /* ゲイン決定: 目標との差とピーク上限の小さい方 */
  function gainDb(measured, target, peak, ceil) {
    var g = target - measured, gMax = ceil - peak, limited = false;
    if (g > gMax) { g = gMax; limited = true; }
    if (Math.abs(g) < 0.1) g = 0;
    return { db: g, linear: Math.pow(10, g / 20), limited: limited,
             result: measured + g };
  }
  /* ---- 無音を詰める ---- */
  function trimSilence(samples, thrDb, minLen, keep) {
    var frame = 480; // 10ms
    var nFrames = Math.floor(samples.length / frame);
    var silent = [];
    for (var f = 0; f < nFrames; f++) {
      var sum = 0;
      for (var i = 0; i < frame; i++) { var v = samples[f * frame + i]; sum += v * v; }
      var db = 20 * Math.log10(Math.max(Math.sqrt(sum / frame), 1e-9));
      silent.push(db < thrDb);
    }
    if (silent.every(function (s) { return s; })) return samples.slice();
    var keepFrames = Math.round(keep * 100), minFrames = Math.round(minLen * 100);
    var remove = new Array(nFrames).fill(false);
    var run = 0;
    for (var j = 0; j <= nFrames; j++) {
      if (j < nFrames && silent[j]) { run++; continue; }
      if (run >= minFrames) {
        var startF = j - run, endF = j; // [startF, endF) が無音
        var headKeep = startF === 0 ? 0 : Math.floor(keepFrames / 2);
        var tailKeep = endF === nFrames ? 0 : keepFrames - headKeep;
        if (startF === 0) tailKeep = Math.floor(keepFrames / 2);
        if (endF === nFrames) headKeep = Math.floor(keepFrames / 2);
        for (var k = startF + headKeep; k < endF - tailKeep; k++) remove[k] = true;
      }
      run = 0;
    }
    var out = [];
    var fade = 240; // 5ms
    var prevRemoved = false;
    for (var m = 0; m < nFrames; m++) {
      if (remove[m]) { prevRemoved = true; continue; }
      var chunk = samples.slice(m * frame, (m + 1) * frame);
      if (prevRemoved && out.length) {
        // つなぎ目: 前の末尾にフェードアウト、この先頭にフェードイン
        var prev = out[out.length - 1];
        for (var a = 0; a < fade; a++) {
          prev[frame - fade + a] *= 1 - (a + 1) / (fade + 1);
          chunk[a] *= (a + 1) / (fade + 1);
        }
      }
      out.push(chunk); prevRemoved = false;
    }
    var tail = samples.slice(nFrames * frame);
    var total = out.reduce(function (a, c) { return a + c.length; }, 0) + tail.length;
    var result = new Float32Array(total), pos = 0;
    out.forEach(function (c) { result.set(c, pos); pos += c.length; });
    result.set(tail, pos);
    return result;
  }
  /* ---- スペクトル減算によるノイズ除去（自前実装） ---- */
  function fft(re, im, invert) {
    var n = re.length;
    for (var i = 1, j = 0; i < n; i++) {
      var bit = n >> 1;
      for (; j & bit; bit >>= 1) j ^= bit;
      j ^= bit;
      if (i < j) {
        var tr = re[i]; re[i] = re[j]; re[j] = tr;
        var ti = im[i]; im[i] = im[j]; im[j] = ti;
      }
    }
    for (var len = 2; len <= n; len <<= 1) {
      var ang = 2 * Math.PI / len * (invert ? 1 : -1);
      var wr = Math.cos(ang), wi = Math.sin(ang);
      for (var i2 = 0; i2 < n; i2 += len) {
        var cwr = 1, cwi = 0;
        for (var k = 0; k < len / 2; k++) {
          var ur = re[i2 + k], ui = im[i2 + k];
          var vr = re[i2 + k + len / 2] * cwr - im[i2 + k + len / 2] * cwi;
          var vi = re[i2 + k + len / 2] * cwi + im[i2 + k + len / 2] * cwr;
          re[i2 + k] = ur + vr; im[i2 + k] = ui + vi;
          re[i2 + k + len / 2] = ur - vr; im[i2 + k + len / 2] = ui - vi;
          var nwr = cwr * wr - cwi * wi; cwi = cwr * wi + cwi * wr; cwr = nwr;
        }
      }
    }
    if (invert) for (var m = 0; m < n; m++) { re[m] /= n; im[m] /= n; }
  }
  /* strength 0..1。静かなフレーム（RMS下位20％）から雑音スペクトルを推定する。 */
  function denoise(samples, strength, onProgress) {
    if (strength <= 0) return samples.slice();
    var N = 1024, hop = 512, bins = N / 2 + 1;
    var win = new Float64Array(N);
    for (var i = 0; i < N; i++) win[i] = 0.5 - 0.5 * Math.cos(2 * Math.PI * i / N);
    var frames = Math.max(0, Math.floor((samples.length - N) / hop) + 1);
    if (frames === 0) return samples.slice();
    var rms = new Float64Array(frames);
    for (var f = 0; f < frames; f++) {
      var sum = 0;
      for (var j = 0; j < N; j += 4) { var v = samples[f * hop + j]; sum += v * v; }
      rms[f] = Math.sqrt(sum / (N / 4));
    }
    var sorted = Array.from(rms).sort(function (a, b) { return a - b; });
    var thr = sorted[Math.floor(frames * 0.2)];
    var noise = new Float64Array(bins), noiseCount = 0;
    var re = new Float64Array(N), im = new Float64Array(N);
    function load(f) {
      for (var j = 0; j < N; j++) { re[j] = samples[f * hop + j] * win[j]; im[j] = 0; }
      fft(re, im, false);
    }
    for (var f2 = 0; f2 < frames; f2++) {
      if (rms[f2] > thr) continue;
      load(f2); noiseCount++;
      for (var b = 0; b < bins; b++) noise[b] += Math.hypot(re[b], im[b]);
    }
    if (noiseCount) for (var b2 = 0; b2 < bins; b2++) noise[b2] /= noiseCount;
    var out = new Float64Array(samples.length), norm = new Float64Array(samples.length);
    var floor = 1 - strength * 0.95;
    for (var f3 = 0; f3 < frames; f3++) {
      load(f3);
      for (var b3 = 0; b3 < N; b3++) {
        var bin = b3 < bins ? b3 : N - b3;
        var mag = Math.hypot(re[b3], im[b3]);
        var gain = mag > 0 ? Math.max(1 - 1.5 * strength * noise[bin] / mag, floor) : floor;
        re[b3] *= gain; im[b3] *= gain;
      }
      fft(re, im, true);
      for (var j2 = 0; j2 < N; j2++) {
        out[f3 * hop + j2] += re[j2] * win[j2];
        norm[f3 * hop + j2] += win[j2] * win[j2];
      }
      if (onProgress && f3 % 200 === 0) onProgress(f3 / frames);
    }
    var result = new Float32Array(samples.length);
    for (var i2 = 0; i2 < samples.length; i2++) {
      var denoised = norm[i2] > 1e-6 ? out[i2] / norm[i2] : samples[i2];
      result[i2] = strength * denoised + (1 - strength) * samples[i2];
    }
    if (onProgress) onProgress(1);
    return result;
  }
  /* ---- WAV書き出し（16bit PCM モノラル） ---- */
  function encodeWav(samples, rate) {
    var bytes = new Uint8Array(44 + samples.length * 2);
    var view = new DataView(bytes.buffer);
    function str(off, s) { for (var i = 0; i < s.length; i++) view.setUint8(off + i, s.charCodeAt(i)); }
    str(0, "RIFF"); view.setUint32(4, 36 + samples.length * 2, true); str(8, "WAVE");
    str(12, "fmt "); view.setUint32(16, 16, true); view.setUint16(20, 1, true);
    view.setUint16(22, 1, true); view.setUint32(24, rate, true);
    view.setUint32(28, rate * 2, true); view.setUint16(32, 2, true);
    view.setUint16(34, 16, true); str(36, "data");
    view.setUint32(40, samples.length * 2, true);
    for (var i = 0; i < samples.length; i++) {
      var v = Math.max(-32768, Math.min(32767, Math.round(samples[i] * 32767)));
      view.setInt16(44 + i * 2, v, true);
    }
    return bytes;
  }
  /* 全工程: ノイズ除去 → 無音カット → 音量そろえ。opts は画面の設定。 */
  function processAudio(samples, opts, onProgress) {
    var before = stats(samples);
    var work = samples;
    var notes = [];
    if (opts.denoise) work = denoise(work, opts.strength, onProgress);
    if (opts.trim) work = trimSilence(work, opts.thr, opts.minLen, opts.keep);
    if (opts.loud) {
      var measured = loudness(work);
      if (measured === null) notes.push("音が小さすぎて音量を測れませんでした。音量そろえは行っていません。");
      else {
        var g = gainDb(measured, opts.target, peakDb(work), opts.ceil);
        if (g.db !== 0) {
          var scaled = new Float32Array(work.length);
          for (var i = 0; i < work.length; i++)
            scaled[i] = Math.max(-1, Math.min(1, work[i] * g.linear));
          work = scaled;
        }
        if (g.limited) notes.push("ピークの上限のため、目標まで上げられませんでした（実際は約" +
                                  g.result.toFixed(1) + " LUFS）。");
      }
    }
    return { samples: work, before: before, after: stats(work), notes: notes };
  }
  return { SR: SR, loudness: loudness, peakDb: peakDb, noiseDb: noiseDb, stats: stats,
           gainDb: gainDb, trimSilence: trimSilence, denoise: denoise,
           encodeWav: encodeWav, processAudio: processAudio };
});
