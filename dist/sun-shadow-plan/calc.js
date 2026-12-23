/* No.22 季節ごとの日当たり・影の長さ: 計算部品（純粋関数）。
   太陽位置はNOAA（米国海洋大気庁）の公開計算式に基づく自前実装。外部ライブラリなし。
   時刻は日本時間（UTC+9）固定。方位は北を0度として東回り。 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.SunShadow = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  var DEG = Math.PI / 180;
  function rad(d) { return d * DEG; }
  function deg(r) { return r / DEG; }
  function norm360(d) { return ((d % 360) + 360) % 360; }

  /* 都道府県庁所在地の概略座標（緯度, 経度）。
     国土地理院公開データから抜粋とされる表を写したもの（二次資料）。
     一次資料での全件照合は未了。出典は SOURCES.md。 */
  var PREFECTURES = [
    ['北海道', 43.064, 141.347], ['青森県', 40.825, 140.740], ['岩手県', 39.704, 141.153],
    ['宮城県', 38.269, 140.872], ['秋田県', 39.719, 140.103], ['山形県', 38.241, 140.364],
    ['福島県', 37.750, 140.468], ['茨城県', 36.342, 140.447], ['栃木県', 36.566, 139.884],
    ['群馬県', 36.391, 139.061], ['埼玉県', 35.857, 139.649], ['千葉県', 35.605, 140.123],
    ['東京都', 35.690, 139.692], ['神奈川県', 35.448, 139.643], ['新潟県', 37.902, 139.024],
    ['富山県', 36.695, 137.211], ['石川県', 36.595, 136.626], ['福井県', 36.065, 136.222],
    ['山梨県', 35.664, 138.568], ['長野県', 36.651, 138.181], ['岐阜県', 35.391, 136.722],
    ['静岡県', 34.977, 138.383], ['愛知県', 35.180, 136.907], ['三重県', 34.730, 136.509],
    ['滋賀県', 35.005, 135.869], ['京都府', 35.022, 135.756], ['大阪府', 34.687, 135.520],
    ['兵庫県', 34.691, 135.183], ['奈良県', 34.685, 135.833], ['和歌山県', 34.226, 135.168],
    ['鳥取県', 35.504, 134.238], ['島根県', 35.472, 133.051], ['岡山県', 34.662, 133.935],
    ['広島県', 34.397, 132.460], ['山口県', 34.186, 131.471], ['徳島県', 34.066, 134.559],
    ['香川県', 34.340, 134.043], ['愛媛県', 33.842, 132.766], ['高知県', 33.560, 133.531],
    ['福岡県', 33.607, 130.418], ['佐賀県', 33.249, 130.299], ['長崎県', 32.745, 129.874],
    ['熊本県', 32.790, 130.742], ['大分県', 33.238, 131.613], ['宮崎県', 31.911, 131.424],
    ['鹿児島県', 31.560, 130.558], ['沖縄県', 26.213, 127.681]
  ];

  // 太陽の赤緯（度）と均時差（分）。unixMs はUTC時刻
  function sunParams(unixMs) {
    var jd = unixMs / 86400000 + 2440587.5;
    var T = (jd - 2451545.0) / 36525;
    var L0 = norm360(280.46646 + T * (36000.76983 + 0.0003032 * T));
    var M = 357.52911 + T * (35999.05029 - 0.0001537 * T);
    var e = 0.016708634 - T * (0.000042037 + 0.0000001267 * T);
    var C = Math.sin(rad(M)) * (1.914602 - T * (0.004817 + 0.000014 * T)) +
            Math.sin(rad(2 * M)) * (0.019993 - 0.000101 * T) +
            Math.sin(rad(3 * M)) * 0.000289;
    var omega = 125.04 - 1934.136 * T;
    var lambda = L0 + C - 0.00569 - 0.00478 * Math.sin(rad(omega));
    var e0 = 23 + (26 + (21.448 - T * (46.815 + T * (0.00059 - T * 0.001813))) / 60) / 60;
    var eps = e0 + 0.00256 * Math.cos(rad(omega));
    var decl = deg(Math.asin(Math.sin(rad(eps)) * Math.sin(rad(lambda))));
    var y = Math.pow(Math.tan(rad(eps) / 2), 2);
    var eqtime = 4 * deg(y * Math.sin(rad(2 * L0)) - 2 * e * Math.sin(rad(M)) +
      4 * e * y * Math.sin(rad(M)) * Math.cos(rad(2 * L0)) -
      0.5 * y * y * Math.sin(rad(4 * L0)) - 1.25 * e * e * Math.sin(rad(2 * M)));
    return { decl: decl, eqtime: eqtime };
  }

  // y/m/d と日本時間の分（0〜1439）から太陽高度・方位（度）
  function sunPosition(lat, lon, y, m, d, minutesJst) {
    var unixMs = Date.UTC(y, m - 1, d) + (minutesJst - 540) * 60000;
    var p = sunParams(unixMs);
    var tst = ((minutesJst + p.eqtime + 4 * lon - 540) % 1440 + 1440) % 1440;
    var ha = tst / 4 - 180; // 時角（度）
    var cosZen = Math.sin(rad(lat)) * Math.sin(rad(p.decl)) +
                 Math.cos(rad(lat)) * Math.cos(rad(p.decl)) * Math.cos(rad(ha));
    cosZen = Math.max(-1, Math.min(1, cosZen));
    var alt = 90 - deg(Math.acos(cosZen));
    // 大気差の補正（NOAA式）
    var refr;
    if (alt > 85) refr = 0;
    else if (alt > 5) {
      var t = Math.tan(rad(alt));
      refr = (58.1 / t - 0.07 / Math.pow(t, 3) + 0.000086 / Math.pow(t, 5)) / 3600;
    } else if (alt > -0.575) {
      refr = (1735 + alt * (-518.2 + alt * (103.4 + alt * (-12.79 + alt * 0.711)))) / 3600;
    } else refr = (-20.772 / Math.tan(rad(alt))) / 3600;
    alt += refr;
    var az = norm360(deg(Math.atan2(Math.sin(rad(ha)),
      Math.cos(rad(ha)) * Math.sin(rad(lat)) - Math.tan(rad(p.decl)) * Math.cos(rad(lat)))) + 180);
    return { altitude: alt, azimuth: az, declination: p.decl, eqtime: p.eqtime };
  }

  // 日の出・南中・日の入り（日本時間の分）。太陽中心が地平線下0.833度で計算
  function sunTimes(lat, lon, y, m, d) {
    function calc(minutesJst) {
      var p = sunParams(Date.UTC(y, m - 1, d) + (minutesJst - 540) * 60000);
      var cosH = Math.cos(rad(90.833)) / (Math.cos(rad(lat)) * Math.cos(rad(p.decl))) -
                 Math.tan(rad(lat)) * Math.tan(rad(p.decl));
      var H = (cosH < -1 || cosH > 1) ? null : deg(Math.acos(cosH));
      var noon = 720 - 4 * lon - p.eqtime + 540;
      return { noon: noon,
               sunrise: H == null ? null : noon - 4 * H,
               sunset: H == null ? null : noon + 4 * H };
    }
    var first = calc(720);
    var noonPos = sunPosition(lat, lon, y, m, d, Math.round(first.noon));
    return { sunrise: first.sunrise, sunset: first.sunset, noon: first.noon,
             noonAltitude: noonPos.altitude };
  }

  /* ---- 建物と影（x=東, y=北, 原点=建物底面中心） ---- */
  function buildingCorners(w, d, rotDeg) {
    var c = Math.cos(rad(rotDeg)), s = Math.sin(rad(rotDeg));
    return [[-w / 2, -d / 2], [w / 2, -d / 2], [w / 2, d / 2], [-w / 2, d / 2]]
      .map(function (p) { return [p[0] * c + p[1] * s, -p[0] * s + p[1] * c]; });
  }
  function shadowLength(height, altitudeDeg) {
    return height / Math.tan(rad(altitudeDeg));
  }
  // 影の平行移動ベクトル。向きは太陽方位+180度
  function shadowVector(height, altitudeDeg, azimuthDeg) {
    var len = shadowLength(height, altitudeDeg);
    var dir = rad(azimuthDeg + 180);
    return [len * Math.sin(dir), len * Math.cos(dir)];
  }
  function convexHull(points) {
    var pts = points.slice().sort(function (a, b) { return a[0] - b[0] || a[1] - b[1]; });
    if (pts.length < 3) return pts;
    function cross(o, a, b) { return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); }
    var lower = [], upper = [], i;
    for (i = 0; i < pts.length; i++) {
      while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], pts[i]) <= 0) lower.pop();
      lower.push(pts[i]);
    }
    for (i = pts.length - 1; i >= 0; i--) {
      while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], pts[i]) <= 0) upper.pop();
      upper.push(pts[i]);
    }
    lower.pop(); upper.pop();
    return lower.concat(upper);
  }
  function shadowHull(corners, vec) {
    var moved = corners.map(function (p) { return [p[0] + vec[0], p[1] + vec[1]]; });
    return convexHull(corners.concat(moved));
  }
  // 凸多角形（反時計回り）の内側か（境界を含む）
  function pointInConvex(pt, poly) {
    for (var i = 0; i < poly.length; i++) {
      var a = poly[i], b = poly[(i + 1) % poly.length];
      var cross = (b[0] - a[0]) * (pt[1] - a[1]) - (b[1] - a[1]) * (pt[0] - a[0]);
      if (cross < -1e-9) return false;
    }
    return true;
  }
  function pointInBuilding(pt, w, d, rotDeg) {
    var c = Math.cos(rad(rotDeg)), s = Math.sin(rad(rotDeg));
    var x = pt[0] * c - pt[1] * s, y = pt[0] * s + pt[1] * c;
    return Math.abs(x) <= w / 2 && Math.abs(y) <= d / 2;
  }

  /* 地点の日向・日陰時間（分）。5分刻みで走査し、高度が minAlt 以上で影の外なら日向。
     opts: {lat,lon,y,m,day,height,width,depth,rot,point:[x,y],minAlt}
     戻り値 {sunny, shade, inside}（inside=true のとき建物の中） */
  function sunlight(opts) {
    if (pointInBuilding(opts.point, opts.width, opts.depth, opts.rot)) {
      return { sunny: 0, shade: 0, inside: true };
    }
    var corners = buildingCorners(opts.width, opts.depth, opts.rot);
    var sunny = 0, shade = 0;
    for (var min = 0; min < 1440; min += 5) {
      var pos = sunPosition(opts.lat, opts.lon, opts.y, opts.m, opts.day, min);
      if (pos.altitude < opts.minAlt) continue;
      var hull = shadowHull(corners, shadowVector(opts.height, pos.altitude, pos.azimuth));
      if (pointInConvex(opts.point, hull)) shade += 5; else sunny += 5;
    }
    return { sunny: sunny, shade: shade, inside: false };
  }

  return { PREFECTURES: PREFECTURES, sunParams: sunParams, sunPosition: sunPosition,
           sunTimes: sunTimes, buildingCorners: buildingCorners,
           shadowLength: shadowLength, shadowVector: shadowVector,
           convexHull: convexHull, shadowHull: shadowHull,
           pointInConvex: pointInConvex, pointInBuilding: pointInBuilding,
           sunlight: sunlight };
});
