#!/usr/bin/env python3
"""No.36 年別行事日のデータ生成（2020〜2040年）。

太陽黄経と朔（新月）を自前の天文計算（Meeus の低精度式）で求め、
日本時間の日付に直す。外部ライブラリなし。
2027年分は国立天文台「令和9年(2027)暦要項」と照合済み（SOURCES.md）。
使い方: python3 build_events.py [--verify]  （events.json を同フォルダへ書く）
"""
import datetime as dt
import json
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
JST = dt.timedelta(hours=9)


def jd_of(t):  # datetime(UTC) -> ユリウス日
    return t.timestamp() / 86400.0 + 2440587.5


def sun_longitude(t):
    """太陽の視黄経（度）。Meeus 低精度式（誤差約0.01度）。"""
    T = (jd_of(t) - 2451545.0) / 36525.0
    L0 = 280.46646 + T * (36000.76983 + 0.0003032 * T)
    M = math.radians(357.52911 + T * (35999.05029 - 0.0001537 * T))
    C = ((1.914602 - T * (0.004817 + 0.000014 * T)) * math.sin(M)
         + (0.019993 - 0.000101 * T) * math.sin(2 * M)
         + 0.000289 * math.sin(3 * M))
    omega = math.radians(125.04 - 1934.136 * T)
    return (L0 + C - 0.00569 - 0.00478 * math.sin(omega)) % 360.0


# 月の黄経の主要項 (D, M, M', F, 係数[1e-6度]) Meeus 表47A の上位項
MOON_TERMS = [
    (0, 0, 1, 0, 6288774), (2, 0, -1, 0, 1274027), (2, 0, 0, 0, 658314),
    (0, 0, 2, 0, 213618), (0, 1, 0, 0, -185116), (0, 0, 0, 2, -114332),
    (2, 0, -2, 0, 58793), (2, -1, -1, 0, 57066), (2, 0, 1, 0, 53322),
    (2, -1, 0, 0, 45758), (0, 1, -1, 0, -40923), (1, 0, 0, 0, -34720),
    (0, 1, 1, 0, -30383), (2, 0, 0, -2, 15327), (0, 0, 1, 2, -12528),
    (0, 0, 1, -2, 10980), (4, 0, -1, 0, 10675), (0, 0, 3, 0, 10034),
    (4, 0, -2, 0, 8548), (2, 1, -1, 0, -7888), (2, 1, 0, 0, -6766),
    (1, 0, -1, 0, -5163), (1, 1, 0, 0, 4987), (2, -1, 1, 0, 4036),
    (2, 0, 2, 0, 3994), (4, 0, 0, 0, 3861), (2, 0, -3, 0, 3665),
    (0, 1, -2, 0, -2689), (2, 0, -1, 2, -2602),
]


def moon_longitude(t):
    T = (jd_of(t) - 2451545.0) / 36525.0
    Lp = 218.3164477 + 481267.88123421 * T
    D = math.radians(297.8501921 + 445267.1114034 * T)
    M = math.radians(357.5291092 + 35900.0502909 * T)
    Mp = math.radians(134.9633964 + 477198.8675055 * T)
    F = math.radians(93.2720950 + 483202.0175233 * T)
    E = 1 - 0.002516 * T - 0.0000074 * T * T
    s = 0.0
    for d, m, mp, f, coef in MOON_TERMS:
        s += coef * (E ** abs(m)) * math.sin(d * D + m * M + mp * Mp + f * F)
    return (Lp + s / 1e6) % 360.0


def _diff(a, b):
    return (a - b + 180.0) % 360.0 - 180.0


def find_sun(lon, start):
    """start 以降で太陽黄経が lon になる瞬間（UTC）。二分法。"""
    lo, hi = start, start + dt.timedelta(days=400)
    # まず1日刻みで符号変化を探す
    prev_t, prev_v = lo, _diff(sun_longitude(lo), lon)
    t = lo
    while t < hi:
        t += dt.timedelta(days=1)
        v = _diff(sun_longitude(t), lon)
        if prev_v < 0 <= v:
            a, b = prev_t, t
            for _ in range(50):
                mid = a + (b - a) / 2
                if _diff(sun_longitude(mid), lon) < 0:
                    a = mid
                else:
                    b = mid
            return b
        prev_t, prev_v = t, v
    raise ValueError(f"sun longitude {lon} not found")


def find_new_moons(year):
    """year-1年末〜year+1年初の朔（新月）の日本時間の日付一覧。"""
    start = dt.datetime(year - 1, 12, 1, tzinfo=dt.timezone.utc)
    end = dt.datetime(year + 1, 2, 1, tzinfo=dt.timezone.utc)
    out, prev_t = [], start
    prev_v = _diff(moon_longitude(start), sun_longitude(start))
    t = start
    while t < end:
        t += dt.timedelta(hours=12)
        v = _diff(moon_longitude(t), sun_longitude(t))
        if prev_v < 0 <= v and abs(v - prev_v) < 180:
            a, b = prev_t, t
            for _ in range(50):
                mid = a + (b - a) / 2
                if _diff(moon_longitude(mid), sun_longitude(mid)) < 0:
                    a = mid
                else:
                    b = mid
            out.append((b + JST).date())
        prev_t, prev_v = t, v
    return out


def jdate(t):
    return (t + JST).date()


BRANCH = "子丑寅卯辰巳午未申酉戌亥"
GAN = "甲乙丙丁戊己庚辛壬癸"
EHO = {"甲": "東北東", "己": "東北東", "乙": "西南西", "庚": "西南西",
       "丙": "南南東", "戊": "南南東", "辛": "南南東", "癸": "南南東",
       "丁": "北北西", "壬": "北北西"}


def year_events(y):
    utc = dt.timezone.utc
    risshun = jdate(find_sun(315, dt.datetime(y, 1, 1, tzinfo=utc)))
    shunbun = jdate(find_sun(0, dt.datetime(y, 3, 1, tzinfo=utc)))
    shubun = jdate(find_sun(180, dt.datetime(y, 9, 1, tzinfo=utc)))
    toji = jdate(find_sun(270, dt.datetime(y, 12, 1, tzinfo=utc)))
    doyo_in = jdate(find_sun(117, dt.datetime(y, 6, 1, tzinfo=utc)))
    risshu = jdate(find_sun(135, dt.datetime(y, 7, 1, tzinfo=utc)))
    doyo_out = risshu - dt.timedelta(days=1)
    ushi = []
    d = doyo_in
    while d <= doyo_out:
        if BRANCH[(d.toordinal() + 1721425 + 1) % 12] == "丑":
            ushi.append(d)
        d += dt.timedelta(days=1)
    # 十五夜: 秋分を含む朔月を旧暦8月とし、その朔+14日
    moons = find_new_moons(y)
    m8 = max(m for m in moons if m <= shubun)
    jugoya = m8 + dt.timedelta(days=14)
    gan = GAN[(y - 4) % 10]
    iso = lambda d: d.isoformat()  # noqa: E731
    return {
        "setsubun": iso(risshun - dt.timedelta(days=1)),
        "eho": {"gan": gan, "dir": EHO[gan]},
        "haru": {"in": iso(shunbun - dt.timedelta(days=3)), "mid": iso(shunbun),
                 "out": iso(shunbun + dt.timedelta(days=3))},
        "doyo": {"in": iso(doyo_in), "ushi": [iso(u) for u in ushi], "out": iso(doyo_out)},
        "jugoya": iso(jugoya),
        "aki": {"in": iso(shubun - dt.timedelta(days=3)), "mid": iso(shubun),
                "out": iso(shubun + dt.timedelta(days=3))},
        "toji": iso(toji),
    }


def verify(data):
    """仕様書のアサーション＋2027年暦要項との照合。失敗したら例外。"""
    years = data["years"]
    assert len(years) == 21, len(years)
    for y, e in years.items():
        p = lambda s: dt.date.fromisoformat(s)  # noqa: E731
        assert p(e["haru"]["mid"]).month == 3 and 19 <= p(e["haru"]["mid"]).day <= 21, y
        assert p(e["aki"]["mid"]).month == 9 and p(e["aki"]["mid"]).day in (22, 23), y
        assert p(e["toji"]).month == 12 and p(e["toji"]).day in (21, 22), y
        assert 1 <= len(e["doyo"]["ushi"]) <= 2, y
        for u in e["doyo"]["ushi"]:
            assert p(e["doyo"]["in"]) <= p(u) <= p(e["doyo"]["out"]), y
            assert BRANCH[(p(u).toordinal() + 1721425 + 1) % 12] == "丑", y
        j = p(e["jugoya"])
        assert (j.month == 9 and j.day >= 7) or (j.month == 10 and j.day <= 8), (y, j)
    # 国立天文台 令和9年(2027)暦要項（二十四節気および雑節）との照合
    e27 = years["2027"]
    assert e27["setsubun"] == "2027-02-03", e27
    assert e27["haru"] == {"in": "2027-03-18", "mid": "2027-03-21", "out": "2027-03-24"}
    assert e27["aki"] == {"in": "2027-09-20", "mid": "2027-09-23", "out": "2027-09-26"}
    assert e27["doyo"]["in"] == "2027-07-20" and e27["doyo"]["out"] == "2027-08-07"
    assert e27["toji"] == "2027-12-22"
    print("verify OK: 21年分アサーション＋2027年暦要項照合")


def main():
    data = {
        "v": 1,
        "generated": "2026-12-24",
        "timezone": "Asia/Tokyo",
        "method": "self-implemented solar longitude / new moon (Meeus low-precision), JST dates",
        "checked": {"2027": ["setsubun", "haru", "doyo_in", "doyo_out", "aki", "toji"]},
        "years": {str(y): year_events(y) for y in range(2020, 2041)},
    }
    verify(data)
    if "--verify" not in sys.argv:
        (HERE / "events.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        print("wrote", HERE / "events.json")


if __name__ == "__main__":
    main()
