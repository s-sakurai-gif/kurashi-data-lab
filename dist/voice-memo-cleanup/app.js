"use strict";
/* No.35 画面側。ファイルは端末内だけで処理し、送信しない。 */
(function () {
  var V = window.KdlVoice, runs = 0;
  var state = { name: "", before: null, after: null, beforeStats: null,
                afterStats: null, ctx: null, source: null, gain: null,
                playing: false, startedAt: 0, offset: 0, which: "after", worker: null };
  function el(id) { return document.getElementById(id); }
  function track(name, params) {
    window.dataLayer = window.dataLayer || [];
    var o = { event: name, page_path: location.pathname };
    for (var k in params) o[k] = params[k];
    window.dataLayer.push(o);
  }
  function isMobile() {
    return (navigator.userAgentData && navigator.userAgentData.mobile) ||
      /Mobile|Android|iPhone|iPad/.test(navigator.userAgent) ||
      (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
  }
  var mobile = isMobile();
  var maxMB = mobile ? 50 : 200;
  var maxMin = mobile ? (navigator.deviceMemory >= 6 ? 10 : 5) : 20;
  el("limits").textContent = "大きさ " + maxMB + "MB まで、長さ " + maxMin + "分まで" +
    (mobile ? "（スマホの上限）" : "（スマホは50MB・5分まで）") + "。";
  function showError(msg) {
    el("msg").innerHTML = "<p class=\"err\" role=\"alert\">" + msg + "</p>";
  }
  function audioCtx() {
    if (!state.ctx) state.ctx = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: 48000 });
    if (state.ctx.state === "suspended") state.ctx.resume();
    return state.ctx;
  }
  el("audio").addEventListener("change", function () {
    var file = this.files && this.files[0];
    if (!file) return;
    if (file.size === 0) { showError("この形式は読み込めませんでした。WAV または MP3、M4A などで試してください。"); return; }
    if (file.size > maxMB * 1024 * 1024) { showError(maxMB + "MBまでです。"); return; }
    state.name = file.name;
    file.arrayBuffer().then(function (buf) {
      return audioCtx().decodeAudioData(buf);
    }).then(function (decoded) {
      if (decoded.duration > maxMin * 60) {
        showError(maxMin + "分までです。短く分けて試してください。"); return;
      }
      var n = decoded.length, mono = new Float32Array(n);
      for (var ch = 0; ch < decoded.numberOfChannels; ch++) {
        var data = decoded.getChannelData(ch);
        for (var i = 0; i < n; i++) mono[i] += data[i] / decoded.numberOfChannels;
      }
      state.before = mono; state.after = null;
      el("fileinfo").textContent = file.name + " / 長さ " + decoded.duration.toFixed(1) +
        "秒 / " + decoded.sampleRate + "Hz / " + decoded.numberOfChannels + "チャンネル（モノラルに変換）";
      el("msg").innerHTML = "<p class=\"note\">読み込みました。設定を選んで「処理する」を押してください。</p>";
      drawWave(el("wave-before"), mono);
      el("process").disabled = false;
    }).catch(function () {
      showError("この形式は読み込めませんでした。WAV または MP3、M4A などで試してください。");
    });
  });
  function drawWave(canvas, samples) {
    var ctx = canvas.getContext("2d");
    var w = canvas.width = canvas.clientWidth * (window.devicePixelRatio || 1);
    var h = canvas.height = 80 * (window.devicePixelRatio || 1);
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = "#007185";
    var per = Math.max(1, Math.floor(samples.length / w));
    for (var x = 0; x < w; x++) {
      var peak = 0;
      for (var i = 0; i < per; i += Math.max(1, Math.floor(per / 50)))
        peak = Math.max(peak, Math.abs(samples[x * per + i] || 0));
      var bh = Math.max(1, peak * h);
      ctx.fillRect(x, (h - bh) / 2, 1, bh);
    }
  }
  function num(id, lo, hi, label) {
    var v = Number(el(id).value);
    if (!isFinite(v) || v < lo || v > hi) throw new Error(label + "は" + lo + "〜" + hi + "の範囲で入力してください。");
    return v;
  }
  el("process").addEventListener("click", function () {
    if (!state.before) return;
    var opts;
    try {
      opts = { denoise: el("denoise").checked, strength: num("strength", 0, 100, "強さ") / 100,
               loud: el("loud").checked, target: num("target", -30, -10, "目標"),
               ceil: num("ceil", -6, 0, "ピークの上限"),
               trim: el("trim").checked, thr: num("thr", -70, -20, "無音のしきい値"),
               minLen: num("minlen", 0.3, 10, "無音の長さ"), keep: num("keep", 0.1, 2, "残す長さ") };
      if (opts.keep > opts.minLen) throw new Error("残す長さは、詰める無音の長さ以下にしてください。");
    } catch (e) { showError(e.message); return; }
    el("process").disabled = true; el("cancel").hidden = false;
    el("progress").hidden = false; el("progress").value = 0;
    var copy = state.before.slice();
    function done(r) {
      state.after = r.samples; state.beforeStats = r.before; state.afterStats = r.after;
      el("process").disabled = false; el("cancel").hidden = true; el("progress").hidden = true;
      drawWave(el("wave-after"), r.samples);
      renderStats(r);
      el("save").disabled = false; el("play").disabled = false;
      if (runs < 5) { runs++; track("tool_run", { tool: "voice-memo-cleanup",
        mode: (opts.denoise ? "y" : "n") + (opts.loud ? "y" : "n") + (opts.trim ? "y" : "n") }); }
    }
    function fail() {
      el("process").disabled = false; el("cancel").hidden = true; el("progress").hidden = true;
      showError("処理が中断されました。短いファイルで試してください。");
    }
    try {
      var worker = new Worker("worker.js");
      state.worker = worker;
      worker.onmessage = function (e) {
        if (e.data.type === "progress") el("progress").value = Math.round(e.data.value * 100);
        else if (e.data.type === "done") {
          worker.terminate();
          done({ samples: new Float32Array(e.data.samples), before: e.data.before,
                 after: e.data.after, notes: e.data.notes });
        } else { worker.terminate(); fail(); }
      };
      worker.onerror = function () { worker.terminate(); fail(); };
      worker.postMessage({ samples: copy.buffer, opts: opts }, [copy.buffer]);
    } catch (e) {
      // Workerが使えない環境では画面側で処理する（遅くなります）
      setTimeout(function () {
        try { done(V.processAudio(copy, opts, null)); } catch (err) { fail(); }
      }, 30);
    }
  });
  el("cancel").addEventListener("click", function () {
    if (state.worker) state.worker.terminate();
    el("process").disabled = false; el("cancel").hidden = true; el("progress").hidden = true;
    showError("処理を中止しました。");
  });
  function fmtStat(v, unit) {
    return v === null || v === undefined || !isFinite(v) ? "測定できません" : v.toFixed(1) + unit;
  }
  function renderStats(r) {
    var rows = [["長さ", r.before.seconds, r.after.seconds, "秒"],
                ["統合ラウドネス", r.before.loudness, r.after.loudness, " LUFS"],
                ["ピーク", r.before.peak, r.after.peak, " dBFS"],
                ["推定ノイズの大きさ", r.before.noise, r.after.noise, " dBFS"]];
    var html = "<table><thead><tr><th>項目</th><th>処理前</th><th>処理後</th><th>差</th></tr></thead><tbody>";
    rows.forEach(function (row) {
      var diff = (row[1] != null && row[2] != null && isFinite(row[1]) && isFinite(row[2]))
        ? (row[2] - row[1]).toFixed(1) + row[3] : "—";
      html += "<tr><th>" + row[0] + "</th><td>" + fmtStat(row[1], row[3]) + "</td><td>" +
              fmtStat(row[2], row[3]) + "</td><td>" + diff + "</td></tr>";
    });
    html += "</tbody></table>";
    (r.notes || []).forEach(function (n) { html += "<p class=\"note\">" + n + "</p>"; });
    el("stats").innerHTML = html;
  }
  /* 試聴（処理前/後の切り替え） */
  function stopSource() {
    if (state.source) { try { state.source.onended = null; state.source.stop(); } catch (e) {} state.source = null; }
  }
  function playFrom(offset) {
    var samples = state.which === "before" ? state.before : state.after;
    if (!samples) return;
    var ctx = audioCtx();
    stopSource();
    var buffer = ctx.createBuffer(1, samples.length, 48000);
    buffer.copyToChannel(samples, 0);
    var src = ctx.createBufferSource(); src.buffer = buffer;
    var gain = ctx.createGain();
    if (state.which === "before" && el("matchvol").checked &&
        state.beforeStats && state.afterStats &&
        state.beforeStats.loudness != null && state.afterStats.loudness != null) {
      var db = Math.min(12, state.afterStats.loudness - state.beforeStats.loudness);
      gain.gain.value = Math.pow(10, db / 20);
    }
    src.connect(gain); gain.connect(ctx.destination);
    state.source = src; state.gain = gain;
    state.offset = offset; state.startedAt = ctx.currentTime;
    src.onended = function () { state.playing = false; el("play").textContent = "再生"; };
    src.start(0, offset % (samples.length / 48000));
    state.playing = true; el("play").textContent = "一時停止";
  }
  function position() {
    if (!state.playing) return state.offset;
    return state.offset + (state.ctx.currentTime - state.startedAt);
  }
  el("play").addEventListener("click", function () {
    if (state.playing) { state.offset = position(); stopSource(); state.playing = false;
      el("play").textContent = "再生"; }
    else playFrom(state.offset);
  });
  document.querySelectorAll("input[name=which]").forEach(function (r) {
    r.addEventListener("change", function () {
      var pos = position(); state.which = this.value;
      if (state.playing) playFrom(pos);
    });
  });
  el("save").addEventListener("click", function () {
    if (!state.after) return;
    var rate = Number(el("outrate").value);
    function save(samples) {
      var bytes = V.encodeWav(samples, rate);
      var a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([bytes], { type: "audio/wav" }));
      a.download = (state.name.replace(/\.[^.]+$/, "") || "recording") + "_整音.wav";
      document.body.appendChild(a); a.click();
      setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
      track("tool_export", { tool: "voice-memo-cleanup", format: "wav" });
    }
    if (rate === 48000) { save(state.after); return; }
    var len = Math.round(state.after.length * rate / 48000);
    var off = new OfflineAudioContext(1, len, rate);
    var buffer = off.createBuffer(1, state.after.length, 48000);
    buffer.copyToChannel(state.after, 0);
    var src = off.createBufferSource(); src.buffer = buffer;
    src.connect(off.destination); src.start();
    off.startRendering().then(function (rendered) { save(rendered.getChannelData(0)); })
      .catch(function () { showError("書き出しに失敗しました。48000Hzで試してください。"); });
  });
})();
