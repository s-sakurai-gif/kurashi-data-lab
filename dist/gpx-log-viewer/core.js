/* No.49 GPXログ分析 純粋関数（自前実装・外部ライブラリなし）。
   GPX の読み取りは名前空間に依存しない文字列解析（DOCTYPE/ENTITY を含むものは読まない）。
   距離は No.47 の geo.js（KDLGeo）を共用する。 */
(function (root, factory) {
  var geo = (typeof module !== 'undefined' && module.exports)
    ? require('../p47/geo.js') : root.KDLGeo;
  var api = factory(geo);
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.KDLGpx = api;
})(typeof self !== 'undefined' ? self : this, function (geo) {
  'use strict';
  var SPEED_LIMIT = { walk: 6, run: 10, bike: 25 };
  function childText(block, tag) {
    var m = new RegExp('<(?:[A-Za-z0-9_-]+:)?' + tag + '(?:\\s[^>]*)?>([^<]*)</(?:[A-Za-z0-9_-]+:)?' + tag + '>').exec(block);
    return m ? m[1].trim() : null;
  }
  function parseTime(s) {
    if (!s) return null;
    var m = /^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?)(Z|[+-]\d{2}:\d{2})?$/.exec(s.trim());
    if (!m) return null;
    var t = Date.parse(m[1] + (m[2] || 'Z'));
    return isFinite(t) ? t : null;
  }
  function parsePointsIn(segmentXml, tag, stats) {
    var pts = [];
    var re = new RegExp('<(?:[A-Za-z0-9_-]+:)?' + tag + '\\b([^>]*?)(/>|>([\\s\\S]*?)</(?:[A-Za-z0-9_-]+:)?' + tag + '>)', 'g');
    var m;
    while ((m = re.exec(segmentXml)) !== null) {
      var attrs = m[1] || '', inner = m[3] || '';
      var latM = /\blat="([^"]*)"/.exec(attrs), lonM = /\blon="([^"]*)"/.exec(attrs);
      var lat = latM ? Number(latM[1]) : NaN, lon = lonM ? Number(lonM[1]) : NaN;
      if (!isFinite(lat) || !isFinite(lon) || lat < -90 || lat > 90 || lon < -180 || lon > 180) {
        stats.dropped++; continue;
      }
      var eleRaw = childText(inner, 'ele');
      var ele = eleRaw === null || eleRaw === '' ? null : Number(eleRaw);
      if (ele !== null && !isFinite(ele)) ele = null;
      if (ele !== null && (ele < -500 || ele > 9000)) { ele = null; stats.eleOutliers++; }
      var timeRaw = childText(inner, 'time');
      var time = parseTime(timeRaw);
      if (timeRaw && time === null) stats.badTimes++;
      pts.push({ lat: lat, lon: lon, ele: ele, time: time });
    }
    return pts;
  }
  /* GPX テキスト -> {segments:[[point...]], stats} / {error} */
  function parseGpx(text) {
    var stats = { dropped: 0, badTimes: 0, eleOutliers: 0, backInTime: 0, tracks: 0 };
    if (!text || !String(text).trim()) return { error: 'GPXとして読めませんでした' };
    if (/<!DOCTYPE|<!ENTITY/i.test(text)) return { error: 'GPXとして読めませんでした' };
    if (!/<(?:[A-Za-z0-9_-]+:)?gpx[\s>]/i.test(text)) return { error: 'GPXとして読めませんでした' };
    var segments = [];
    var trkRe = /<(?:[A-Za-z0-9_-]+:)?trk(?:\s[^>]*)?>([\s\S]*?)<\/(?:[A-Za-z0-9_-]+:)?trk>/g, tm;
    var foundTrk = false;
    while ((tm = trkRe.exec(text)) !== null) {
      foundTrk = true; stats.tracks++;
      var segRe = /<(?:[A-Za-z0-9_-]+:)?trkseg(?:\s[^>]*)?>([\s\S]*?)<\/(?:[A-Za-z0-9_-]+:)?trkseg>/g, sm, anySeg = false;
      while ((sm = segRe.exec(tm[1])) !== null) {
        anySeg = true;
        var pts = parsePointsIn(sm[1], 'trkpt', stats);
        if (pts.length) segments.push(pts);
      }
      if (!anySeg) {
        var pts2 = parsePointsIn(tm[1], 'trkpt', stats);
        if (pts2.length) segments.push(pts2);
      }
    }
    if (!segments.length) {
      var rte = parsePointsIn(text, 'rtept', stats);
      if (rte.length) segments.push(rte);
    }
    if (!segments.length)
      return { error: foundTrk ? '点が足りません' : 'トラックまたはルートがありません' };
    var total = segments.reduce(function (s, x) { return s + x.length; }, 0);
    if (total > 200000) return { error: '点が多すぎます（20万点まで）' };
    if (total < 2) return { error: '点が足りません' };
    /* 時刻が戻る点を捨てる */
    segments = segments.map(function (seg) {
      var out = [], last = null;
      seg.forEach(function (p) {
        if (p.time !== null && last !== null && p.time < last) { stats.backInTime++; return; }
        if (p.time !== null) last = p.time;
        out.push(p);
      });
      return out;
    }).filter(function (s) { return s.length; });
    return { segments: segments, stats: stats };
  }
  function fillElevation(pts) {
    var idx = pts.map(function (p, i) { return p.ele !== null ? i : -1; }).filter(function (i) { return i >= 0; });
    if (!idx.length) return null;
    var out = pts.map(function (p) { return p.ele; });
    for (var i = 0; i < pts.length; i++) {
      if (out[i] !== null) continue;
      var prev = null, next = null;
      idx.forEach(function (j) { if (j < i) prev = j; if (j > i && next === null) next = j; });
      if (prev === null) out[i] = pts[next].ele;
      else if (next === null) out[i] = pts[prev].ele;
      else out[i] = pts[prev].ele + (pts[next].ele - pts[prev].ele) * (i - prev) / (next - prev);
    }
    return out;
  }
  function medianSmooth(e) {
    return e.map(function (_, i) {
      var k = Math.min(2, i, e.length - 1 - i);
      var win = e.slice(i - k, i + k + 1).sort(function (a, b) { return a - b; });
      return win[Math.floor(win.length / 2)];
    });
  }
  function zigzag(e, T) {
    if (!e || e.length < 2) return { gain: 0, loss: 0 };
    if (!T) {
      var g = 0, l = 0;
      for (var i = 1; i < e.length; i++) {
        var d = e[i] - e[i - 1];
        if (d > 0) g += d; else l -= d;
      }
      return { gain: g, loss: l };
    }
    var gain = 0, loss = 0, base = e[0], cand = e[0], dir = 0;
    for (var j = 1; j < e.length; j++) {
      var v = e[j];
      if (dir === 0) {
        if (v - base >= T) { dir = 1; cand = v; }
        else if (base - v >= T) { dir = -1; cand = v; }
      } else if (dir === 1) {
        if (v > cand) cand = v;
        else if (cand - v >= T) { gain += cand - base; base = cand; dir = -1; cand = v; }
      } else {
        if (v < cand) cand = v;
        else if (v - cand >= T) { loss += base - cand; base = cand; dir = 1; cand = v; }
      }
    }
    if (dir === 1) gain += cand - base;
    if (dir === -1) loss += base - cand;
    return { gain: gain, loss: loss };
  }
  function gradeClass(g) {
    if (g >= 10) return '急な登り';
    if (g >= 3) return '登り';
    if (g > -3) return '平ら';
    if (g > -10) return '下り';
    return '急な下り';
  }
  function analyze(parsed, opts) {
    opts = opts || {};
    var activity = opts.activity || 'walk';
    var threshold = opts.threshold === undefined ? 3 : opts.threshold;
    var segLen = opts.segLen || 500;
    var restSpeed = opts.restSpeed === undefined ? 0.5 : opts.restSpeed;
    var gapSec = opts.gapSec || 600;
    var limit = SPEED_LIMIT[activity] || 6;
    var flat = []; /* {lat,lon,ele,time,dist(累積),seg} */
    var distance = 0, movingSec = 0, outliers = 0, gaps = 0, hasTime = false;
    parsed.segments.forEach(function (seg, si) {
      var eles = fillElevation(seg);
      seg.forEach(function (p, i) {
        var rec = { lat: p.lat, lon: p.lon, ele: eles ? eles[i] : null,
                    rawEle: p.ele, time: p.time, seg: si, dist: distance, excluded: false };
        if (i > 0) {
          var prev = seg[i - 1];
          var d = geo.segmentLength([prev.lat, prev.lon], [p.lat, p.lon]);
          if (d > 5000) d = geo.vincenty([prev.lat, prev.lon], [p.lat, p.lon]);
          var dt = (p.time !== null && prev.time !== null) ? (p.time - prev.time) / 1000 : null;
          if (dt !== null && dt > gapSec) { gaps++; rec.excluded = true; }
          else if (dt !== null && dt > 0 && d / dt > limit) { outliers++; rec.excluded = true; }
          else {
            distance += d;
            if (dt !== null && dt > 0 && d / dt >= restSpeed) movingSec += dt;
          }
          rec.dist = distance;
        }
        if (p.time !== null) hasTime = true;
        flat.push(rec);
      });
    });
    var times = flat.filter(function (p) { return p.time !== null; }).map(function (p) { return p.time; });
    var elapsedSec = times.length >= 2 ? (Math.max.apply(null, times) - Math.min.apply(null, times)) / 1000 : null;
    var eleAll = flat.every(function (p) { return p.ele !== null; }) && flat.length > 0;
    var smoothed = null, gainLoss = null, rawGainLoss = null, maxEle = null, minEle = null;
    if (eleAll) {
      var raw = flat.map(function (p) { return p.ele; });
      rawGainLoss = zigzag(raw, 0);
      smoothed = threshold === 0 ? raw.slice() : medianSmooth(raw);
      gainLoss = zigzag(smoothed, threshold);
      maxEle = Math.max.apply(null, smoothed);
      minEle = Math.min.apply(null, smoothed);
      flat.forEach(function (p, i) { p.eleSmooth = smoothed[i]; });
    }
    var paceSecPerKm = (hasTime && distance > 0 && movingSec > 0)
      ? Math.round(movingSec / (distance / 1000)) : null;
    var speedKmh = (hasTime && movingSec > 0) ? (distance / 1000) / (movingSec / 3600) : null;
    /* 区間表: 累積距離で切る。標高・時刻は線形補間。 */
    var sections = buildSections(flat, distance, segLen, eleAll, hasTime);
    return {
      points: flat, distanceM: distance, gain: gainLoss ? gainLoss.gain : null,
      loss: gainLoss ? gainLoss.loss : null,
      rawGain: rawGainLoss ? rawGainLoss.gain : null,
      rawLoss: rawGainLoss ? rawGainLoss.loss : null,
      maxEle: maxEle, minEle: minEle, hasEle: eleAll, hasTime: hasTime,
      elapsedSec: elapsedSec, movingSec: hasTime ? movingSec : null,
      restSec: elapsedSec !== null ? elapsedSec - movingSec : null,
      paceSecPerKm: paceSecPerKm, speedKmh: speedKmh,
      startTime: times.length ? Math.min.apply(null, times) : null,
      outliers: outliers, gaps: gaps, sections: sections, segLen: segLen
    };
  }
  function interpAt(flat, dist) {
    if (dist <= 0) return flat[0];
    for (var i = 1; i < flat.length; i++) {
      if (flat[i].dist >= dist) {
        var a = flat[i - 1], b = flat[i], span = b.dist - a.dist;
        var t = span > 0 ? (dist - a.dist) / span : 0;
        return { dist: dist,
          eleSmooth: (a.eleSmooth !== undefined && b.eleSmooth !== undefined)
            ? a.eleSmooth + (b.eleSmooth - a.eleSmooth) * t : null,
          time: (a.time !== null && b.time !== null) ? a.time + (b.time - a.time) * t : null };
      }
    }
    return flat[flat.length - 1];
  }
  function buildSections(flat, distance, segLen, hasEle, hasTime) {
    if (!flat.length || distance <= 0) return [];
    var L = segLen, guard = 0;
    while (Math.ceil(distance / L) > 2000 && guard++ < 20) L *= 2;
    var bounds = [0];
    for (var d = L; d < distance; d += L) bounds.push(d);
    bounds.push(distance);
    if (bounds.length >= 3 && bounds[bounds.length - 1] - bounds[bounds.length - 2] < 0.2 * L)
      bounds.splice(bounds.length - 2, 1);
    var out = [];
    for (var i = 0; i + 1 < bounds.length; i++) {
      var a = interpAt(flat, bounds[i]), b = interpAt(flat, bounds[i + 1]);
      var len = bounds[i + 1] - bounds[i];
      var eleDiff = (hasEle && a.eleSmooth !== null && b.eleSmooth !== null)
        ? b.eleSmooth - a.eleSmooth : null;
      var grade = eleDiff !== null && len > 0 ? eleDiff / len * 100 : null;
      var sec = (hasTime && a.time !== null && b.time !== null) ? (b.time - a.time) / 1000 : null;
      out.push({ from: bounds[i], to: bounds[i + 1], length: len, eleDiff: eleDiff,
        grade: grade, gradeClass: grade === null ? null : gradeClass(grade),
        sec: sec, paceSecPerKm: sec !== null && len > 0 ? Math.round(sec / (len / 1000)) : null });
    }
    return out;
  }
  function planCompare(result, restPct, planTotalMin, targetPaceMinKm) {
    if (result.gain === null) return null;
    var walkH = result.distanceM / 1000 / 4 + result.gain / 600 + result.loss / 1200;
    var walkMin = walkH * 60, withRestMin = walkMin * (1 + restPct / 100);
    var out = { walkMin: walkMin, withRestMin: withRestMin };
    if (result.movingSec !== null) {
      out.movingDiffMin = result.movingSec / 60 - walkMin;
      out.movingDiffPct = walkMin ? out.movingDiffMin / walkMin * 100 : null;
    }
    if (result.elapsedSec !== null) {
      out.elapsedDiffMin = result.elapsedSec / 60 - withRestMin;
      out.elapsedDiffPct = withRestMin ? out.elapsedDiffMin / withRestMin * 100 : null;
    }
    if (planTotalMin && result.elapsedSec !== null)
      out.planDiffMin = result.elapsedSec / 60 - planTotalMin;
    if (targetPaceMinKm && result.paceSecPerKm !== null)
      out.paceDiffSec = result.paceSecPerKm - targetPaceMinKm * 60;
    return out;
  }
  function fmtDuration(sec) {
    if (sec === null || sec === undefined) return 'データなし';
    sec = Math.round(sec);
    var h = Math.floor(sec / 3600), m = Math.floor(sec % 3600 / 60), s = sec % 60;
    return (h ? h + '時間' : '') + m + '分' + String(s).padStart(2, '0') + '秒';
  }
  function fmtPace(secPerKm) {
    if (secPerKm === null || secPerKm === undefined) return 'データなし';
    return Math.floor(secPerKm / 60) + '分' + String(secPerKm % 60).padStart(2, '0') + '秒/km';
  }
  return { SPEED_LIMIT: SPEED_LIMIT, parseGpx: parseGpx, parseTime: parseTime,
    fillElevation: fillElevation, medianSmooth: medianSmooth, zigzag: zigzag,
    gradeClass: gradeClass, analyze: analyze, planCompare: planCompare,
    fmtDuration: fmtDuration, fmtPace: fmtPace };
});
