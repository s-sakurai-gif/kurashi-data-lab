/* No.24 家具が搬入できる？ドア・階段・廊下の判定: 計算部品（純粋関数）。単位はcm。
   長方形が長方形の穴を通る条件は、傾けて通す場合を含む判定式を使う（原論文は未読。
   SOURCES.md参照）。ライブラリなし。 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.FurnitureFit = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  /* 断面 p×q（p≥q）が穴 a×b（a≥b）を、傾けてよい条件で通るか */
  function fits(p, q, a, b) {
    if (p < q) { var t = p; p = q; q = t; }
    if (a < b) { var t2 = a; a = b; b = t2; }
    if (p <= a && q <= b) return true;
    if (q > b) return false;
    if (p <= q) return false;
    var u = (a + b) / (p + q), v = (a - b) / (p - q);
    return u * u + v * v >= 2;
  }
  /* 穴の幅・高さを同じ量Δ変えたとき通るようになる最小のΔ（負なら余裕）。
     二分法60回。範囲は −min(a,b)+0.01 〜 500 */
  function delta(p, q, a, b) {
    var lo = -Math.min(a, b) + 0.01, hi = 500;
    if (fits(p, q, a + lo, b + lo)) return lo;
    for (var i = 0; i < 60; i++) {
      var mid = (lo + hi) / 2;
      if (fits(p, q, a + mid, b + mid)) hi = mid; else lo = mid;
    }
    return hi;
  }
  /* 開口部（幅×高さ）: 進行方向の寸法を3通り選び、残り断面で判定。
     戻り値 {ok, margin（余裕cm。負なら不足）, need（あと何cm）, face:[p,q], along} */
  function opening(dims, width, height) {
    var best = null;
    for (var i = 0; i < 3; i++) {
      var face = dims.filter(function (_, j) { return j !== i; });
      var d = delta(face[0], face[1], width, height);
      if (!best || d < best.d) best = { d: d, face: face, along: dims[i] };
    }
    return { ok: best.d <= 0, margin: -best.d, need: Math.max(0, best.d),
             face: best.face, along: best.along };
  }

  /* 直角の曲がり角で、長さL・厚みtの板（床面）が回って通れる最大のL。
     Lmax = min θ (a·cosθ + b·sinθ − t) / (sinθ·cosθ)。0.05度刻み＋三分探索 */
  function cornerLmax(a, b, t) {
    function f(deg) {
      var th = deg * Math.PI / 180, s = Math.sin(th), c = Math.cos(th);
      return (a * c + b * s - t) / (s * c);
    }
    var bestDeg = 45, bestVal = Infinity;
    for (var d = 0.05; d < 90; d += 0.05) {
      var v = f(d);
      if (v < bestVal) { bestVal = v; bestDeg = d; }
    }
    var lo = Math.max(0.01, bestDeg - 0.05), hi = Math.min(89.99, bestDeg + 0.05);
    for (var i = 0; i < 40; i++) {
      var m1 = lo + (hi - lo) / 3, m2 = hi - (hi - lo) / 3;
      if (f(m1) < f(m2)) hi = m2; else lo = m1;
    }
    var deg = (lo + hi) / 2;
    return { lmax: f(deg), deg: deg };
  }
  /* 曲がり角の1つの向き（縦v・長さL・厚みt）の余裕。回さず／回しての大きい方 */
  function cornerMarginOne(a, b, L, t) {
    var straight = Math.max(Math.min(b - L, a - t), Math.min(a - L, b - t));
    var rotated = -Infinity, deg = null, lmax = null;
    if (t < Math.min(a, b)) {
      var r = cornerLmax(a, b, t);
      lmax = r.lmax; deg = r.deg; rotated = lmax - L;
    }
    return { margin: Math.max(straight, rotated), straight: straight,
             rotated: rotated, lmax: lmax, deg: deg };
  }
  /* 曲がり角全体: 縦にする寸法 v≤vmax の候補ごとに評価し、余裕最大の向きを採用。
     通らない場合は、廊下幅を両方Δ広げる最小値を求める */
  function cornerNeed(a, b, L, t) {
    // 廊下幅を両方Δ広げたときの余裕が0になる最小Δ（回さず／回して両方を内包）
    var lo = 0, hi = 500;
    for (var k = 0; k < 50; k++) {
      var mid = (lo + hi) / 2;
      if (cornerMarginOne(a + mid, b + mid, L, t).margin >= 0) hi = mid; else lo = mid;
    }
    return hi;
  }
  function corner(dims, a, b, vmax) {
    var candidates = [];
    for (var i = 0; i < 3; i++) {
      var v = dims[i];
      if (v > vmax) continue;
      var rest = dims.filter(function (_, j) { return j !== i; });
      var L = Math.max(rest[0], rest[1]), t = Math.min(rest[0], rest[1]);
      var m = cornerMarginOne(a, b, L, t);
      candidates.push({ v: v, L: L, t: t, margin: m.margin, straight: m.straight,
                        rotated: m.rotated, lmax: m.lmax, deg: m.deg });
    }
    if (!candidates.length) return { ok: false, margin: -Infinity, need: null, noVertical: true };
    var best = candidates.reduce(function (x, y) { return y.margin > x.margin ? y : x; });
    var need = null;
    if (best.margin < 0) {
      // 通らない場合は「あと何cm」が最小になる向きで報告する
      candidates.forEach(function (c) { c.need = cornerNeed(a, b, c.L, c.t); });
      best = candidates.reduce(function (x, y) { return y.need < x.need ? y : x; });
      need = best.need;
    }
    return { ok: best.margin >= 0, margin: best.margin, need: need,
             v: best.v, L: best.L, t: best.t, straight: best.straight,
             rotated: best.rotated, lmax: best.lmax, deg: best.deg,
             mode: best.straight >= best.rotated ? 'straight' : 'rotate' };
  }

  /* 階段: 勾配と斜面に垂直な高さで開口部判定。曲がりチェック時は曲がり角も追加 */
  function stairs(dims, width, rise, run, headroomV, withCorner) {
    var phi = Math.atan2(rise, run);
    var hp = headroomV * Math.cos(phi);
    var straight = opening(dims, width, hp);
    var result = { phiDeg: phi * 180 / Math.PI, hp: hp, straight: straight,
                   corner: null, ok: straight.ok, margin: straight.margin,
                   need: straight.need };
    if (withCorner) {
      var c = corner(dims, width, width, headroomV);
      result.corner = c;
      result.ok = straight.ok && c.ok;
      result.margin = Math.min(straight.margin, c.margin);
      result.need = Math.max(straight.need || 0, c.need || 0);
    }
    return result;
  }

  /* エレベーターかご: 昇順比較で通れば余裕=差の最小。
     通らなければ回転軸3通り×割り当て6通りで最小Δ */
  function elevatorCage(dims, cage) {
    var d = dims.slice().sort(function (x, y) { return x - y; });
    var c = cage.slice().sort(function (x, y) { return x - y; });
    if (d[0] <= c[0] && d[1] <= c[1] && d[2] <= c[2]) {
      return { ok: true, margin: Math.min(c[0] - d[0], c[1] - d[1], c[2] - d[2]), need: 0 };
    }
    var best = Infinity;
    var perms = [[0, 1, 2], [0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]];
    for (var axis = 0; axis < 3; axis++) {
      // axis方向の寸法はそのまま、残り断面は回転してよい
      var along = dims[axis];
      var face = dims.filter(function (_, j) { return j !== axis; });
      perms.forEach(function (pm) {
        var ca = cage[pm[0]], cb = cage[pm[1]], cc = cage[pm[2]];
        var needAlong = Math.max(0, along - cc);
        var needFace = Math.max(0, delta(face[0], face[1], ca, cb));
        best = Math.min(best, Math.max(needAlong, needFace));
      });
    }
    return { ok: false, margin: -best, need: best };
  }
  function elevator(dims, cage, doorW, doorH) {
    var door = opening(dims, doorW, doorH);
    var box = elevatorCage(dims, cage);
    return { door: door, cage: box, ok: door.ok && box.ok,
             margin: Math.min(door.margin, box.margin),
             need: Math.max(door.need || 0, box.need || 0) };
  }

  // 区分: ○ 余裕3cm以上 / △ 通れるが余裕3cm未満 / × 通れない（3cmは仮置き）
  function grade(ok, margin) {
    if (!ok) return '×';
    return margin >= 3 ? '○' : '△';
  }

  return { fits: fits, delta: delta, opening: opening, cornerLmax: cornerLmax,
           cornerMarginOne: cornerMarginOne, corner: corner, stairs: stairs,
           elevatorCage: elevatorCage, elevator: elevator, grade: grade };
});
