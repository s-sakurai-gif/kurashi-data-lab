"""Shared helpers for fetch100_* modules. Stdlib only, snapshot fallback."""
import json, os, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "data"
JST = timezone(timedelta(hours=9))
UA = {"User-Agent": "kurashidatalab/0.1 (personal project; https://kurashidatalab.com/)"}


def now_jst():
    return datetime.now(JST).isoformat(timespec="seconds")


def get_json(url, timeout=60, headers=None):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def get_text(url, timeout=60, encoding="utf-8", headers=None):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode(encoding, "ignore")


def save_snapshot(name, payload):
    DATA.mkdir(exist_ok=True)
    tmp = DATA / f"{name}.json.tmp"
    tmp.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(DATA / f"{name}.json")


def save_items(name, items, source, min_items=1, **extra):
    if len(items) < min_items:
        raise RuntimeError(f"{name} items suspiciously few: {len(items)}")
    save_snapshot(name, {"fetched_at": now_jst(), "source": source, "items": items, **extra})
    print(f"{name}: {len(items)} items")


OSM_CITIES = [("東京", 35.65, 139.68, 35.75, 139.82), ("大阪", 34.64, 135.46, 34.72, 135.55),
              ("名古屋", 35.14, 136.88, 35.20, 136.96), ("福岡", 33.57, 130.38, 33.62, 130.45),
              ("札幌", 43.04, 141.32, 43.09, 141.38), ("仙台", 38.24, 140.85, 38.29, 140.90)]
# 2026-12-22 実測: overpass-api.de は容量不足で502/タイムアウト多発、
# z.overpass-api.de も502。kumi は成功時1〜2秒だが障害時はHTMLエラーを返す。
# 成功率の高い順に並べ、短いタイムアウトで次へ回す。
OVERPASS_HOSTS = ["https://overpass.kumi.systems/api/interpreter",
                  "https://overpass-api.de/api/interpreter",
                  "https://z.overpass-api.de/api/interpreter",
                  "https://overpass.private.coffee/api/interpreter"]


def snapshot_age_hours(name):
    """既存スナップショットの経過時間。無ければ None。"""
    try:
        d = json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))
        fetched = datetime.fromisoformat(d["fetched_at"])
        return (datetime.now(JST) - fetched).total_seconds() / 3600
    except Exception:
        return None


def overpass(query):
    last = None
    for attempt, host in enumerate(OVERPASS_HOSTS):
        try:
            data = urllib.parse.urlencode({"data": query}).encode()
            req = urllib.request.Request(host, data=data, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.load(r)  # 障害時はHTMLが返りここで失敗する
            if "elements" not in d:
                raise RuntimeError(f"unexpected response from {host}")
            return d
        except Exception as ex:
            last = ex
            print(f"overpass {host} failed: {ex}", file=sys.stderr)
            if attempt < len(OVERPASS_HOSTS) - 1:
                time.sleep(8 * (attempt + 1))
    raise RuntimeError(f"Overpass failed on all hosts: {last}")


def fetch_osm(name, selector, label_map, min_items=15, key="items", max_age_hours=24 * 7):
    """selector: Overpass node selector body like '"amenity"="toilets"'.

    POI一覧は変化が遅いため、スナップショットが新しい間は再取得しない
    (2時間ごとの全件再取得がOverpassの容量不足・502を招いていた)。
    FORCE_FETCH=1 で強制再取得。都市単位で失敗した場合はその都市だけ
    前回データを引き継ぎ、全都市失敗時のみエラーにする。
    """
    age = snapshot_age_hours(name)
    if age is not None and age < max_age_hours and not os.environ.get("FORCE_FETCH"):
        print(f"{name}: snapshot {age:.0f}h old (<{max_age_hours}h), skip refetch")
        return []
    prev_by_city = {}
    try:
        prev = json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))
        for it in prev.get(key, []):
            prev_by_city.setdefault(it.get("city"), []).append(it)
    except Exception:
        pass
    places, updated, consecutive_fail = [], [], 0
    for city, s, w, n, e in OSM_CITIES:
        q = f"[out:json][timeout:25];node[{selector}]({s},{w},{n},{e});out 80;"
        try:
            d = overpass(q)
        except RuntimeError as ex:
            print(f"{name} {city}: {ex} (keep previous {len(prev_by_city.get(city, []))})",
                  file=sys.stderr)
            places.extend(prev_by_city.get(city, []))
            consecutive_fail += 1
            if consecutive_fail >= 2 and not updated:
                # 全ミラー障害が続く場合は残り都市を試さず即終了
                raise RuntimeError(f"{name}: Overpass down (2 cities, all hosts), "
                                   "previous snapshot kept")
            continue
        city_places = []
        for el in d.get("elements", []):
            tags = el.get("tags", {})
            if not tags.get("name"):
                continue
            kind_key = tags.get("amenity") or tags.get("leisure") or tags.get("shop") or ""
            city_places.append({"city": city, "name": tags["name"],
                                "kind": label_map.get(kind_key, kind_key),
                                "lat": el.get("lat"), "lon": el.get("lon"),
                                "website": tags.get("website") or tags.get("contact:website", "")})
        if city_places:
            consecutive_fail = 0
            updated.append(city)
            places.extend(city_places)
        else:  # 0件は取得異常とみなし前回を引き継ぐ
            print(f"{name} {city}: 0 named places (keep previous)", file=sys.stderr)
            places.extend(prev_by_city.get(city, []))
        time.sleep(3)
    if not updated:
        raise RuntimeError(f"{name}: all cities failed, previous snapshot kept")
    if len(places) < min_items:
        raise RuntimeError(f"{name} items suspiciously few: {len(places)}")
    save_snapshot(name, {"fetched_at": now_jst(),
                         "source": "OpenStreetMap（ODbL）Overpass API",
                         key: places, "cities_updated": updated})
    print(f"{name}: {len(places)} items (updated: {','.join(updated)})")
    return places
