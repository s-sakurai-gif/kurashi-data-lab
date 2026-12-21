"""Shared helpers for fetch100_* modules. Stdlib only, snapshot fallback."""
import json, sys, time, urllib.parse, urllib.request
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
OVERPASS_HOSTS = ["https://overpass-api.de/api/interpreter",
                  "https://z.overpass-api.de/api/interpreter",
                  "https://overpass.kumi.systems/api/interpreter"]


def overpass(query):
    last = None
    for attempt, host in enumerate(OVERPASS_HOSTS):
        try:
            data = urllib.parse.urlencode({"data": query}).encode()
            req = urllib.request.Request(host, data=data, headers=UA)
            with urllib.request.urlopen(req, timeout=70) as r:
                return json.load(r)
        except Exception as ex:
            last = ex
            print(f"overpass attempt {attempt + 1} failed: {ex}", file=sys.stderr)
            time.sleep(5)
    raise RuntimeError(f"Overpass failed on all hosts: {last}")


def fetch_osm(name, selector, label_map, min_items=15):
    """selector: Overpass node selector body like '\"amenity\"=\"toilets\"'."""
    places = []
    for city, s, w, n, e in OSM_CITIES:
        q = f"[out:json][timeout:50];node[{selector}]({s},{w},{n},{e});out 80;"
        try:
            d = overpass(q)
        except RuntimeError as ex:
            print(f"{name} {city}: {ex}", file=sys.stderr)
            continue
        for el in d.get("elements", []):
            tags = el.get("tags", {})
            if not tags.get("name"):
                continue
            kind_key = tags.get("amenity") or tags.get("leisure") or ""
            places.append({"city": city, "name": tags["name"],
                           "kind": label_map.get(kind_key, kind_key),
                           "lat": el.get("lat"), "lon": el.get("lon"),
                           "website": tags.get("website") or tags.get("contact:website", "")})
        time.sleep(6)
    save_items(name, places, "OpenStreetMap（ODbL）Overpass API", min_items=min_items)
    return places
