/* No.47/No.49 共通の測地計算（自前実装・外部ライブラリなし）。
   WGS84 楕円体: a=6378137 m, 1/f=298.257223563（NGA.STND.0036 の定義値）。
   面積は局所平面への投影＋靴ひも公式、距離は Vincenty 逆解法（収束しなければ球の式）。
   ブラウザでは window.KDLGeo、Node では module.exports。 */
(function (root, factory) {
  var api = factory();
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.KDLGeo = api;
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  var A = 6378137, INV_F = 298.257223563, F = 1 / INV_F, E2 = F * (2 - F);
  var DEG = Math.PI / 180;
  function radii(latDeg) {
    var s = Math.sin(latDeg * DEG), w = 1 - E2 * s * s;
    return { M: A * (1 - E2) / Math.pow(w, 1.5), N: A / Math.sqrt(w) };
  }
  /* 隣り合う2点の距離（局所近似）。p=[lat,lon] */
  function segmentLength(p1, p2) {
    var mid = (p1[0] + p2[0]) / 2, r = radii(mid);
    var dy = (p2[0] - p1[0]) * DEG * r.M;
    var dx = (p2[1] - p1[1]) * DEG * r.N * Math.cos(mid * DEG);
    return Math.hypot(dx, dy);
  }
  function haversine(p1, p2) {
    var R = 6371008.8, dLat = (p2[0] - p1[0]) * DEG, dLon = (p2[1] - p1[1]) * DEG;
    var h = Math.sin(dLat / 2) ** 2 + Math.cos(p1[0] * DEG) * Math.cos(p2[0] * DEG) * Math.sin(dLon / 2) ** 2;
    return 2 * R * Math.asin(Math.min(1, Math.sqrt(h)));
  }
  /* Vincenty 逆解法。収束しなければ球の式にフォールバック。 */
  function vincenty(p1, p2) {
    var L = (p2[1] - p1[1]) * DEG;
    var U1 = Math.atan((1 - F) * Math.tan(p1[0] * DEG));
    var U2 = Math.atan((1 - F) * Math.tan(p2[0] * DEG));
    var sU1 = Math.sin(U1), cU1 = Math.cos(U1), sU2 = Math.sin(U2), cU2 = Math.cos(U2);
    var lambda = L, prev, iter = 0, sSigma, cSigma, sigma, c2SigmaM, sAlpha, cSqAlpha;
    do {
      var sL = Math.sin(lambda), cL = Math.cos(lambda);
      sSigma = Math.hypot(cU2 * sL, cU1 * sU2 - sU1 * cU2 * cL);
      if (sSigma === 0) return 0;
      cSigma = sU1 * sU2 + cU1 * cU2 * cL;
      sigma = Math.atan2(sSigma, cSigma);
      sAlpha = cU1 * cU2 * sL / sSigma;
      cSqAlpha = 1 - sAlpha * sAlpha;
      c2SigmaM = cSqAlpha === 0 ? 0 : cSigma - 2 * sU1 * sU2 / cSqAlpha;
      var C = F / 16 * cSqAlpha * (4 + F * (4 - 3 * cSqAlpha));
      prev = lambda;
      lambda = L + (1 - C) * F * sAlpha * (sigma + C * sSigma * (c2SigmaM + C * cSigma * (-1 + 2 * c2SigmaM * c2SigmaM)));
    } while (Math.abs(lambda - prev) > 1e-12 && ++iter < 200);
    if (iter >= 200) return haversine(p1, p2);
    var b = A * (1 - F), uSq = cSqAlpha * (A * A - b * b) / (b * b);
    var AA = 1 + uSq / 16384 * (4096 + uSq * (-768 + uSq * (320 - 175 * uSq)));
    var BB = uSq / 1024 * (256 + uSq * (-128 + uSq * (74 - 47 * uSq)));
    var dSigma = BB * sSigma * (c2SigmaM + BB / 4 * (cSigma * (-1 + 2 * c2SigmaM ** 2) -
      BB / 6 * c2SigmaM * (-3 + 4 * sSigma ** 2) * (-3 + 4 * c2SigmaM ** 2)));
    return b * AA * (sigma - dSigma);
  }
  function project(pts) {
    var lat0 = 0, lon0 = 0;
    pts.forEach(function (p) { lat0 += p[0]; lon0 += p[1]; });
    lat0 /= pts.length; lon0 /= pts.length;
    var r = radii(lat0), kx = DEG * r.N * Math.cos(lat0 * DEG), ky = DEG * r.M;
    return pts.map(function (p) { return [(p[1] - lon0) * kx, (p[0] - lat0) * ky]; });
  }
  function polygonAreaM2(pts) {
    if (!pts || pts.length < 3) return 0;
    var xy = project(pts), sum = 0;
    for (var i = 0; i < xy.length; i++) {
      var j = (i + 1) % xy.length;
      sum += xy[i][0] * xy[j][1] - xy[j][0] * xy[i][1];
    }
    return Math.abs(sum) / 2;
  }
  function perimeterM(pts, close) {
    var s = 0, n = pts.length, lim = close ? n : n - 1;
    for (var i = 0; i < lim; i++) s += vincenty(pts[i], pts[(i + 1) % n]);
    return s;
  }
  function convertArea(m2) {
    return { m2: m2, a: m2 / 100, ha: m2 / 10000, tsubo: m2 * 121 / 400,
             se: m2 * 121 / 12000, tan: m2 * 121 / 120000, cho: m2 * 121 / 1200000 };
  }
  function segIntersect(a, b, c, d) {
    function cross(o, p, q) { return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0]); }
    var d1 = cross(c, d, a), d2 = cross(c, d, b), d3 = cross(a, b, c), d4 = cross(a, b, d);
    return ((d1 > 0) !== (d2 > 0)) && ((d3 > 0) !== (d4 > 0)) && d1 !== 0 && d2 !== 0 && d3 !== 0 && d4 !== 0;
  }
  function selfIntersects(pts) {
    var xy = project(pts), n = xy.length;
    for (var i = 0; i < n; i++) for (var j = i + 2; j < n; j++) {
      if (i === 0 && j === n - 1) continue;
      if (segIntersect(xy[i], xy[(i + 1) % n], xy[j], xy[(j + 1) % n])) return true;
    }
    return false;
  }
  function normalizeText(s) {
    return String(s).replace(/[０-９．，－＋]/g, function (c) {
      return { '．': '.', '，': ',', '－': '-', '＋': '+' }[c] ||
        String.fromCharCode(c.charCodeAt(0) - 0xFEE0);
    }).replace(/　/g, ' ');
  }
  /* 座標テキスト（1行1点「緯度,経度」）を読む。戻り値 {points, errors:[文字列]} */
  function parseCoords(text, maxPoints) {
    maxPoints = maxPoints || 500;
    var points = [], errors = [], lines = String(text).split(/\r\n|\r|\n/);
    lines.forEach(function (raw, idx) {
      var line = normalizeText(raw).trim();
      if (!line) return;
      var parts = line.split(/[,\s]+/).filter(Boolean);
      var lat = Number(parts[0]), lon = Number(parts[1]);
      if (parts.length !== 2 || !isFinite(lat) || !isFinite(lon) ||
          lat < -90 || lat > 90 || lon < -180 || lon > 180) {
        errors.push((idx + 1) + '行目: 緯度（-90〜90）と経度（-180〜180）を「緯度,経度」の形で入れてください');
        return;
      }
      points.push([lat, lon]);
    });
    if (points.length > maxPoints) {
      errors.push(maxPoints + '点までです（' + points.length + '点ありました）');
      points = points.slice(0, maxPoints);
    }
    return { points: points, errors: errors };
  }
  function toGeoJSON(pts, mode) {
    var coords = pts.map(function (p) {
      return [Math.round(p[1] * 1e6) / 1e6, Math.round(p[0] * 1e6) / 1e6];
    });
    if (mode === 'area') {
      if (coords.length) coords.push(coords[0].slice());
      return { type: 'Polygon', coordinates: [coords] };
    }
    return { type: 'LineString', coordinates: coords };
  }
  function measure(pts, mode) {
    var out = { points: pts.length, mode: mode, warnings: [] };
    if (mode === 'distance') {
      out.distanceM = pts.length >= 2 ? perimeterM(pts, false) : 0;
      out.segments = Math.max(0, pts.length - 1);
      out.walkMin = Math.ceil(out.distanceM / 80);
      return out;
    }
    var lats = pts.map(function (p) { return p[0]; }), lons = pts.map(function (p) { return p[1]; });
    var latSpan = Math.max.apply(null, lats) - Math.min.apply(null, lats);
    var lonSpan = Math.max.apply(null, lons) - Math.min.apply(null, lons);
    out.perimeterM = pts.length >= 3 ? perimeterM(pts, true) : 0;
    if (latSpan > 5 || lonSpan > 5) {
      out.areaM2 = null; out.warnings.push('範囲が広すぎます（緯度・経度の幅が5度を超えています）。面積は出しません。');
      return out;
    }
    out.areaM2 = polygonAreaM2(pts);
    out.converted = convertArea(out.areaM2);
    if (pts.length >= 4 && selfIntersects(pts))
      out.warnings.push('線が交差しています。面積は相殺された値になり、実際の広さと違います。');
    return out;
  }
  return { A: A, INV_F: INV_F, radii: radii, segmentLength: segmentLength,
           haversine: haversine, vincenty: vincenty, project: project,
           polygonAreaM2: polygonAreaM2, perimeterM: perimeterM,
           convertArea: convertArea, selfIntersects: selfIntersects,
           parseCoords: parseCoords, toGeoJSON: toGeoJSON, measure: measure };
});
