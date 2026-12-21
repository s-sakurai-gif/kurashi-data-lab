"""Fetchers for sites No.51-75 (module C). Stdlib only.

FETCHERS maps target name -> function. Each saves data/<slug>.json as
{fetched_at, source, items:[...]} via fetch_common.save_items and raises on
failure (caller keeps the previous snapshot).
Switched to self-made tables (no fetcher): power-supply, river-water,
volcano-level, gasoline-price -- see sites100_c.py notes.
"""
import math
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

from fetch_common import get_json, get_text, save_items, now_jst

JST = timezone(timedelta(hours=9))

# (都道府県, 県庁所在地, lat, lon)
PREFS = [
    ("北海道", "札幌", 43.06, 141.35), ("青森県", "青森", 40.82, 140.74),
    ("岩手県", "盛岡", 39.70, 141.15), ("宮城県", "仙台", 38.27, 140.87),
    ("秋田県", "秋田", 39.72, 140.10), ("山形県", "山形", 38.24, 140.36),
    ("福島県", "福島", 37.75, 140.47), ("茨城県", "水戸", 36.34, 140.45),
    ("栃木県", "宇都宮", 36.57, 139.88), ("群馬県", "前橋", 36.39, 139.06),
    ("埼玉県", "さいたま", 35.86, 139.65), ("千葉県", "千葉", 35.61, 140.12),
    ("東京都", "東京", 35.69, 139.69), ("神奈川県", "横浜", 35.45, 139.64),
    ("新潟県", "新潟", 37.90, 139.06), ("富山県", "富山", 36.70, 137.21),
    ("石川県", "金沢", 36.59, 136.63), ("福井県", "福井", 36.07, 136.22),
    ("山梨県", "甲府", 35.66, 138.57), ("長野県", "長野", 36.65, 138.18),
    ("岐阜県", "岐阜", 35.39, 136.72), ("静岡県", "静岡", 34.98, 138.38),
    ("愛知県", "名古屋", 35.18, 136.91), ("三重県", "津", 34.73, 136.51),
    ("滋賀県", "大津", 35.00, 135.87), ("京都府", "京都", 35.02, 135.76),
    ("大阪府", "大阪", 34.69, 135.50), ("兵庫県", "神戸", 34.69, 135.18),
    ("奈良県", "奈良", 34.69, 135.83), ("和歌山県", "和歌山", 34.23, 135.17),
    ("鳥取県", "鳥取", 35.50, 134.24), ("島根県", "松江", 35.47, 133.05),
    ("岡山県", "岡山", 34.66, 133.92), ("広島県", "広島", 34.40, 132.46),
    ("山口県", "山口", 34.19, 131.47), ("徳島県", "徳島", 34.07, 134.56),
    ("香川県", "高松", 34.34, 134.04), ("愛媛県", "松山", 33.84, 132.77),
    ("高知県", "高知", 33.56, 133.53), ("福岡県", "福岡", 33.61, 130.42),
    ("佐賀県", "佐賀", 33.25, 130.30), ("長崎県", "長崎", 32.74, 129.87),
    ("熊本県", "熊本", 32.79, 130.74), ("大分県", "大分", 33.24, 131.61),
    ("宮崎県", "宮崎", 31.91, 131.42), ("鹿児島県", "鹿児島", 31.56, 130.56),
    ("沖縄県", "那覇", 26.21, 127.68),
]


def _multi(base, params):
    lats = ",".join(str(p[2]) for p in PREFS)
    lons = ",".join(str(p[3]) for p in PREFS)
    d = get_json(f"{base}?latitude={lats}&longitude={lons}&{params}&timezone=Asia%2FTokyo")
    if isinstance(d, dict):
        d = [d]
    if len(d) != len(PREFS):
        raise RuntimeError(f"multi-location count {len(d)} != {len(PREFS)}")
    return d


# ---------------- 62 earthquake-japan (JMA) ----------------
def fetch_earthquake_japan():
    data = get_json("https://www.jma.go.jp/bosai/quake/data/list.json")
    seen, items = set(), []
    for e in data:
        eid = e.get("eid") or e.get("ctt")
        if eid in seen or not e.get("mag"):
            continue
        seen.add(eid)
        at = (e.get("at") or "")[:16].replace("T", " ")
        items.append({"time": at, "place": e.get("anm", ""), "mag": e.get("mag", ""),
                      "maxi": e.get("maxi", ""), "title": e.get("ttl", "")})
        if len(items) >= 100:
            break
    save_items("earthquake-japan", items, "気象庁 地震情報JSON（bosai/quake）", min_items=5)


# ---------------- 63 earthquake-world (USGS) ----------------
def fetch_earthquake_world():
    d = get_json("https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_week.geojson")
    items = []
    for f in d.get("features", []):
        p = f.get("properties", {})
        t = datetime.fromtimestamp(p["time"] / 1000, tz=JST).strftime("%Y-%m-%d %H:%M")
        coords = (f.get("geometry") or {}).get("coordinates") or [None, None, None]
        items.append({"time": t, "mag": p.get("mag"), "place": p.get("place", ""),
                      "depth_km": round(coords[2], 1) if coords[2] is not None else None,
                      "url": p.get("url", "")})
    items.sort(key=lambda x: x["time"], reverse=True)
    save_items("earthquake-world", items[:150],
               "USGS Earthquake Hazards Program GeoJSON（M4.5以上・過去7日）", min_items=10)


# ---------------- 64 weekly-weather (Open-Meteo) ----------------
def fetch_weekly_weather():
    d = _multi("https://api.open-meteo.com/v1/forecast",
               "daily=weather_code,temperature_2m_max,temperature_2m_min,"
               "precipitation_probability_max&forecast_days=7")
    items = []
    for (pref, city, *_), loc in zip(PREFS, d):
        dy = loc["daily"]
        days = [{"date": dy["time"][i], "code": dy["weather_code"][i],
                 "tmax": dy["temperature_2m_max"][i], "tmin": dy["temperature_2m_min"][i],
                 "pop": dy["precipitation_probability_max"][i]}
                for i in range(len(dy["time"]))]
        items.append({"pref": pref, "city": city, "days": days})
    save_items("weekly-weather", items, "Open-Meteo Forecast API（気象モデル値）", min_items=47)


# ---------------- 65 heat-index (Open-Meteo + WBGT approx) ----------------
def _wbgt_approx(t, rh):
    """Shade WBGT approximation: Stull (2011) wet-bulb + 0.7Tw+0.3T."""
    tw = (t * math.atan(0.151977 * math.sqrt(rh + 8.313659))
          + math.atan(t + rh) - math.atan(rh - 1.676331)
          + 0.00391838 * rh ** 1.5 * math.atan(0.023101 * rh) - 4.686035)
    return round(0.7 * tw + 0.3 * t, 1)


def fetch_heat_index():
    d = _multi("https://api.open-meteo.com/v1/forecast",
               "current=temperature_2m,relative_humidity_2m")
    items = []
    for (pref, city, *_), loc in zip(PREFS, d):
        c = loc["current"]
        t, rh = c["temperature_2m"], c["relative_humidity_2m"]
        items.append({"pref": pref, "city": city, "time": c["time"].replace("T", " "),
                      "temp": t, "humidity": rh, "wbgt": _wbgt_approx(t, rh)})
    items.sort(key=lambda x: -x["wbgt"])
    save_items("heat-index", items,
               "Open-Meteo Forecast API（気温・湿度）＋WBGT近似は自前計算", min_items=47)


# ---------------- 66 pm25-air (Open-Meteo Air Quality) ----------------
def fetch_pm25_air():
    d = _multi("https://air-quality-api.open-meteo.com/v1/air-quality",
               "current=pm2_5,pm10,ozone,nitrogen_dioxide")
    items = []
    for (pref, city, *_), loc in zip(PREFS, d):
        c = loc["current"]
        items.append({"pref": pref, "city": city, "time": c["time"].replace("T", " "),
                      "pm25": c.get("pm2_5"), "pm10": c.get("pm10"),
                      "ozone": c.get("ozone"), "no2": c.get("nitrogen_dioxide")})
    items.sort(key=lambda x: -(x["pm25"] or 0))
    save_items("pm25-air", items, "Open-Meteo Air Quality API（モデル値）", min_items=47)


# ---------------- 70 typhoon-track (JMA) ----------------
def fetch_typhoon_track():
    data = get_json("https://www.jma.go.jp/bosai/typhoon/data/targetTc.json")
    items = []
    if isinstance(data, list):
        for tc in data:
            if isinstance(tc, dict):
                items.append({"name": tc.get("name") or tc.get("typhoonName") or str(tc)[:80],
                              "detail": str(tc)[:200]})
            else:
                items.append({"name": str(tc), "detail": ""})
    # 0件（台風なし）は正常な状態として保存する
    save_items("typhoon-track", items, "気象庁 台風情報JSON（bosai/typhoon）", min_items=0)


# ---------------- 71 exchange-rate (ECB) ----------------
def fetch_exchange_rate():
    xml = get_text("https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.xml")
    root = ET.fromstring(xml)
    ns = {"e": "http://www.ecb.int/vocabulary/2002-08-01/eurofxref"}
    items = []
    for day in root.findall(".//e:Cube[@time]", ns):
        rates = {c.get("currency"): float(c.get("rate"))
                 for c in day.findall("e:Cube", ns)}
        if "JPY" in rates and "USD" in rates:
            items.append({"date": day.get("time"),
                          "eur_jpy": rates["JPY"], "eur_usd": rates["USD"],
                          "usd_jpy": round(rates["JPY"] / rates["USD"], 2),
                          "eur_gbp": rates.get("GBP"), "eur_aud": rates.get("AUD")})
    items.sort(key=lambda x: x["date"], reverse=True)
    save_items("exchange-rate", items,
               "欧州中央銀行（ECB）ユーロ参照レート（過去90日）", min_items=30)


# ---------------- 73/74/75 World Bank ----------------
def _wb(indicator):
    d = get_json(f"https://api.worldbank.org/v2/country/JPN/indicator/{indicator}"
                 "?format=json&per_page=40&date=1990:2026")
    rows = [r for r in (d[1] or []) if r.get("value") is not None]
    rows.sort(key=lambda r: r["date"])
    return rows


def fetch_cpi_trend():
    rows = _wb("FP.CPI.TOTL")
    items, prev = [], None
    for r in rows:
        v = r["value"]
        items.append({"year": r["date"], "cpi": round(v, 1),
                      "yoy": round((v / prev - 1) * 100, 2) if prev else None})
        prev = v
    items.reverse()
    save_items("cpi-trend", items,
               "World Bank Open Data FP.CPI.TOTL（消費者物価指数 2010年=100）", min_items=20)


def fetch_population_trend():
    rows = _wb("SP.POP.TOTL")
    items, prev = [], None
    for r in rows:
        v = int(r["value"])
        items.append({"year": r["date"], "population": v,
                      "change": v - prev if prev else None})
        prev = v
    items.reverse()
    save_items("population-trend", items,
               "World Bank Open Data SP.POP.TOTL（日本の総人口）", min_items=20)


def fetch_jobs_trend():
    rows = _wb("SL.UEM.TOTL.ZS")
    items = [{"year": r["date"], "unemployment": round(r["value"], 2)} for r in rows]
    items.reverse()
    save_items("jobs-trend", items,
               "World Bank Open Data SL.UEM.TOTL.ZS（失業率・ILOモデル推計）", min_items=20)


FETCHERS = {
    "earthquake-japan": fetch_earthquake_japan,
    "earthquake-world": fetch_earthquake_world,
    "weekly-weather": fetch_weekly_weather,
    "heat-index": fetch_heat_index,
    "pm25-air": fetch_pm25_air,
    "typhoon-track": fetch_typhoon_track,
    "exchange-rate": fetch_exchange_rate,
    "cpi-trend": fetch_cpi_trend,
    "population-trend": fetch_population_trend,
    "jobs-trend": fetch_jobs_trend,
}

if __name__ == "__main__":
    import sys
    names = sys.argv[1:] or list(FETCHERS)
    for n in names:
        FETCHERS[n]()
