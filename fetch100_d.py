"""Fetchers for sites No.76-93 (fetch100_d). Stdlib only, no API keys.

FETCHERS maps target name (= slug) to a zero-arg function writing
data/<slug>.json as {fetched_at, source, items:[...]} via fetch_common.
"""
import csv, io, re, sys, time, urllib.parse, urllib.request, zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta

from fetch_common import (JST, UA, fetch_osm, get_json, get_text, now_jst,
                          save_items, snapshot_age_hours)


def _today():
    return datetime.now(JST).date()


# 76 ndl-new-books: NDL Search OpenSearch, issued in last 21 days (納本・新着の切り口)
def fetch_ndl_new_books():
    today = _today()
    frm, until = today - timedelta(days=21), today
    items, seen = [], set()
    for idx in range(1, 601, 200):
        url = (f"https://ndlsearch.ndl.go.jp/api/opensearch?cnt=200&idx={idx}"
               f"&from={frm.isoformat()}&until={until.isoformat()}")
        root = None
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers=UA)
                with urllib.request.urlopen(req, timeout=120) as r:
                    root = ET.fromstring(r.read())
                break
            except Exception as ex:
                print(f"ndl idx={idx} attempt {attempt + 1}: {ex}", file=sys.stderr)
                time.sleep(10)
        if root is None:
            break
        found = root.findall(".//item")
        if not found:
            break
        for it in found:
            f, cats = {}, []
            for c in it:
                k = c.tag.split("}")[-1]
                if k == "category" and c.text:
                    cats.append(c.text.strip())
                elif k not in f and c.text:
                    f[k] = c.text.strip()
            issued = f.get("issued") or f.get("date") or ""
            title = f.get("title", "")
            if not title or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", issued):
                continue
            if not (frm.isoformat() <= issued <= until.isoformat()):
                continue
            key = (title, issued, f.get("creator", ""))
            if key in seen:
                continue
            seen.add(key)
            items.append({"date": issued, "title": title, "author": f.get("creator", ""),
                          "publisher": f.get("publisher", ""),
                          "kind": "・".join(cats[:2]), "url": f.get("link", "")})
        print(f"ndl-new-books idx={idx}: kept {len(items)}")
        if len(items) >= 120:
            break
        time.sleep(5)
    items.sort(key=lambda x: x["date"], reverse=True)
    save_items("ndl-new-books", items[:120],
               "国立国会図書館サーチ（NDL Search）OpenSearch API", min_items=10)


# 77 aozora-new: 青空文庫 公開作品一覧CSV(zip) の公開日順
def fetch_aozora_new():
    url = "https://www.aozora.gr.jp/index_pages/list_person_all_extended_utf8.zip"
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        blob = r.read()
    z = zipfile.ZipFile(io.BytesIO(blob))
    rows = list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8-sig")))
    rows = [r for r in rows if re.fullmatch(r"\d{4}-\d{2}-\d{2}", r.get("公開日") or "")]
    rows.sort(key=lambda r: r["公開日"], reverse=True)
    items, seen = [], set()
    for r in rows:
        wid = r.get("作品ID", "")
        if wid in seen:
            continue
        seen.add(wid)
        author = f"{r.get('姓', '')}{r.get('名', '')}".strip()
        items.append({"date": r["公開日"], "title": r.get("作品名", ""), "author": author,
                      "kana": r.get("文字遣い種別", ""), "url": r.get("図書カードURL", "")})
        if len(items) >= 100:
            break
    save_items("aozora-new", items, "青空文庫 公開作品一覧データ（CSV）", min_items=20)


# 78 subsidy-list: J-Grants public API (keyword required; empty keyword -> 400)
def fetch_subsidy_list():
    items, seen = [], set()
    for kw in ("補助", "助成"):
        q = urllib.parse.urlencode({"keyword": kw, "sort": "acceptance_end_datetime",
                                    "order": "ASC", "acceptance": "1"})
        d = get_json(f"https://api.jgrants-portal.go.jp/exp/v1/public/subsidies?{q}", timeout=60)
        for r in d.get("result", []):
            if r.get("id") in seen or not r.get("title"):
                continue
            seen.add(r.get("id"))
            items.append({"title": r["title"], "institution": r.get("institution_name") or "",
                          "area": r.get("target_area_search") or "",
                          "start": (r.get("acceptance_start_datetime") or "")[:10],
                          "end": (r.get("acceptance_end_datetime") or "")[:10],
                          "max_limit": r.get("subsidy_max_limit")})
        time.sleep(2)
    items.sort(key=lambda x: x["end"] or "9999")
    save_items("subsidy-list", items[:150],
               "Jグランツ（デジタル庁）補助金検索API", min_items=10)


# 79 law-updates: e-Gov法令API v2, promulgated in last 120 days
LAW_TYPE = {"Act": "法律", "CabinetOrder": "政令", "ImperialOrder": "勅令",
            "MinisterialOrdinance": "省令", "Rule": "規則", "Constitution": "憲法"}


def fetch_law_updates():
    frm = (_today() - timedelta(days=120)).isoformat()
    d = get_json(f"https://laws.e-gov.go.jp/api/2/laws?limit=100"
                 f"&promulgation_date_from={frm}", timeout=60)
    items = []
    for law in d.get("laws", []):
        info, rev = law.get("law_info", {}), law.get("revision_info", {})
        if not rev.get("law_title"):
            continue
        items.append({"date": info.get("promulgation_date", ""), "title": rev["law_title"],
                      "law_num": info.get("law_num", ""),
                      "kind": LAW_TYPE.get(info.get("law_type", ""), info.get("law_type", "")),
                      "category": rev.get("category") or "",
                      "enforcement": rev.get("amendment_enforcement_date") or ""})
    items.sort(key=lambda x: x["date"], reverse=True)
    save_items("law-updates", items[:100], "e-Gov法令検索 API（デジタル庁）", min_items=3)


# 80 pypi-trend: pypistats recent downloads for major packages
PYPI_PACKAGES = ["requests", "numpy", "pandas", "django", "flask", "fastapi", "pytest",
                 "pillow", "matplotlib", "scipy", "scikit-learn", "tensorflow", "torch",
                 "boto3", "sqlalchemy", "pydantic", "uvicorn", "celery", "redis",
                 "beautifulsoup4", "openpyxl", "selenium", "playwright", "httpx"]


def fetch_pypi_trend():
    # ダウンロード統計は日次更新のため、20時間以内の再取得はしない
    # (2時間ごとの24件連続取得が pypistats の429と長時間リトライを招いていた)
    age = snapshot_age_hours("pypi-trend")
    if age is not None and age < 20:
        print(f"pypi-trend: snapshot {age:.0f}h old (<20h), skip refetch")
        return
    items = []
    for name in PYPI_PACKAGES:
        for attempt in range(2):  # pypistats rate-limits bursts (429 observed)
            try:
                d = get_json(f"https://pypistats.org/api/packages/{name}/recent", timeout=15)
                v = d.get("data", {})
                items.append({"name": name, "last_day": v.get("last_day", 0),
                              "last_week": v.get("last_week", 0),
                              "last_month": v.get("last_month", 0)})
                break
            except Exception as ex:
                print(f"pypi {name} attempt {attempt + 1}: {ex}", file=sys.stderr)
                time.sleep(15)
        time.sleep(2)
    items.sort(key=lambda x: -x["last_week"])
    save_items("pypi-trend", items, "pypistats API（PyPIダウンロード統計）", min_items=10)


# 81 github-trending: recently created repos sorted by stars (急上昇の目安)
def fetch_github_trending():
    since = (_today() - timedelta(days=30)).isoformat()
    q = urllib.parse.urlencode({"q": f"created:>{since}", "sort": "stars",
                                "order": "desc", "per_page": "50"})
    d = get_json(f"https://api.github.com/search/repositories?{q}", timeout=60,
                 headers={"Accept": "application/vnd.github+json"})
    items = [{"name": r.get("full_name", ""), "desc": (r.get("description") or "")[:120],
              "stars": r.get("stargazers_count", 0), "language": r.get("language") or "",
              "created": (r.get("created_at") or "")[:10], "url": r.get("html_url", "")}
             for r in d.get("items", []) if r.get("full_name")]
    save_items("github-trending", items, "GitHub REST API（リポジトリ検索）", min_items=10)


# 82 wikipedia-ranking: Wikimedia Pageviews top (ja), latest available day
def fetch_wikipedia_ranking():
    last = None
    for back in range(1, 6):
        day = _today() - timedelta(days=back)
        url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/top/ja.wikipedia/"
               f"all-access/{day:%Y/%m/%d}")
        try:
            d = get_json(url, timeout=60)
        except Exception as ex:
            last = ex
            print(f"pageviews {day}: {ex}", file=sys.stderr)
            continue
        arts = d["items"][0]["articles"]
        items = []
        for a in arts:
            title = a["article"]
            if title.startswith(("特別:", "メインページ", "Wikipedia:", "Portal:", "ファイル:")):
                continue
            items.append({"rank": len(items) + 1, "title": title.replace("_", " "),
                          "views": a["views"],
                          "url": "https://ja.wikipedia.org/wiki/" + urllib.parse.quote(title)})
            if len(items) >= 100:
                break
        save_items("wikipedia-ranking", items,
                   "Wikimedia Pageviews API（日本語版Wikipedia）",
                   min_items=20, target_date=day.isoformat())
        return
    raise RuntimeError(f"pageviews unavailable: {last}")


# 83 on-this-day: ja Wikipedia date page (On this day API has no ja edition)
def _clean_wiki(text):
    text = re.sub(r"\{\{[^{}]*\}\}", "", text)
    text = re.sub(r"\[\[([^|\]]*)\|([^\]]*)\]\]", r"\2", text)
    text = re.sub(r"\[\[([^\]]*)\]\]", r"\1", text)
    text = re.sub(r"'''?", "", text)
    text = re.sub(r"<ref[^>]*>.*?</ref>|<ref[^>]*/>", "", text, flags=re.S)
    return re.sub(r"\s+", " ", text).strip(" -")


def fetch_on_this_day():
    today = _today()
    page = f"{today.month}月{today.day}日"
    q = urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext",
                                "format": "json", "formatversion": "2"})
    d = get_json(f"https://ja.wikipedia.org/w/api.php?{q}", timeout=60)
    wikitext = d["parse"]["wikitext"]
    items, section = [], ""
    for line in wikitext.splitlines():
        m = re.match(r"==\s*(できごと|誕生日|忌日|記念日・年中行事)\s*==", line)
        if m:
            section = m.group(1)
            continue
        if line.startswith("=="):
            section = ""
            continue
        if section and line.startswith("*") and not line.startswith("**"):
            text = _clean_wiki(line[1:])
            if len(text) < 8:
                continue
            ym = re.match(r"((?:紀元前)?\d+年)", text)
            items.append({"kind": section, "year": ym.group(1) if ym else "",
                          "text": text[:220]})
    save_items("on-this-day", items[:150],
               f"日本語版Wikipedia「{page}」（CC BY-SA）", min_items=10,
               target_date=today.isoformat(), page=page)


# 84 rocket-launches: Launch Library 2 (prod, dev fallback on 429)
def fetch_rocket_launches():
    last = None
    for host in ("ll.thespacedevs.com", "lldev.thespacedevs.com"):
        try:
            d = get_json(f"https://{host}/2.2.0/launch/upcoming/?limit=30&mode=list",
                         timeout=60)
            break
        except Exception as ex:
            last = ex
            print(f"launch {host}: {ex}", file=sys.stderr)
            time.sleep(5)
    else:
        raise RuntimeError(f"Launch Library 2 unavailable: {last}")
    items = []
    for r in d.get("results", []):
        prov = r.get("launch_service_provider")
        pad = r.get("pad")
        items.append({"net": (r.get("net") or "").replace("T", " ")[:16],
                      "name": r.get("name", ""),
                      "provider": prov.get("name", "") if isinstance(prov, dict) else (prov or ""),
                      "pad": pad.get("name", "") if isinstance(pad, dict) else (pad or ""),
                      "status": (r.get("status") or {}).get("name", "")
                      if isinstance(r.get("status"), dict) else ""})
    save_items("rocket-launches", items, "Launch Library 2（The Space Devs）", min_items=5)


# 85 asteroid-approach: NASA/JPL SBDB Close Approach API (no key; NeoWs needs a key)
def fetch_asteroid_approach():
    today = _today()
    q = urllib.parse.urlencode({"date-min": today.isoformat(),
                                "date-max": (today + timedelta(days=14)).isoformat(),
                                "dist-max": "0.05", "sort": "date"})
    d = get_json(f"https://ssd-api.jpl.nasa.gov/cad.api?{q}", timeout=120)
    fields = d.get("fields", [])
    items = []
    for row in d.get("data", []):
        r = dict(zip(fields, row))
        try:
            dist_au = float(r["dist"])
        except (KeyError, TypeError, ValueError):
            continue
        items.append({"name": r.get("des", ""), "date": r.get("cd", ""),
                      "dist_au": round(dist_au, 5), "dist_ld": round(dist_au * 389.17, 1),
                      "v_rel": round(float(r["v_rel"]), 1) if r.get("v_rel") else None,
                      "h": r.get("h", "")})
    save_items("asteroid-approach", items,
               "NASA/JPL SBDB Close Approach Data API", min_items=1)


# 86 solar-activity: NOAA SWPC planetary K-index forecast + alerts
def fetch_solar_activity():
    rows = get_json("https://services.swpc.noaa.gov/products/"
                    "noaa-planetary-k-index-forecast.json", timeout=60)
    items = [{"time": (r.get("time_tag") or "").replace("T", " ")[:16],
              "kp": r.get("kp"), "observed": r.get("observed", ""),
              "scale": r.get("noaa_scale") or ""} for r in rows]
    items = items[-40:]
    alerts = []
    try:
        raw = get_json("https://services.swpc.noaa.gov/products/alerts.json", timeout=60)
        for a in raw[:5]:
            msg = re.sub(r"\s+", " ", a.get("message", "")).strip()
            alerts.append({"issued": a.get("issue_datetime", ""), "message": msg[:300]})
    except Exception as ex:
        print(f"swpc alerts: {ex}", file=sys.stderr)
    save_items("solar-activity", items, "NOAA Space Weather Prediction Center",
               min_items=5, alerts=alerts)


# 87 meteor-calendar: fixed shower table, peak dates generated for this/next year
METEORS = [
    ("しぶんぎ座流星群", (1, 4), "12月28日〜1月12日頃", 110),
    ("こと座流星群", (4, 22), "4月16日〜25日頃", 18),
    ("みずがめ座η流星群", (5, 6), "4月19日〜5月28日頃", 50),
    ("みずがめ座δ南流星群", (7, 30), "7月12日〜8月23日頃", 25),
    ("ペルセウス座流星群", (8, 13), "7月17日〜8月24日頃", 100),
    ("オリオン座流星群", (10, 21), "10月2日〜11月7日頃", 20),
    ("おうし座南流星群", (11, 5), "9月10日〜11月20日頃", 5),
    ("しし座流星群", (11, 18), "11月6日〜30日頃", 15),
    ("ふたご座流星群", (12, 14), "12月4日〜20日頃", 150),
    ("こぐま座流星群", (12, 22), "12月17日〜26日頃", 10),
]


def fetch_meteor_calendar():
    today = _today()
    items = []
    for year in (today.year, today.year + 1):
        for name, (m, d), period, zhr in METEORS:
            peak = datetime(year, m, d).date()
            if peak < today - timedelta(days=30):
                continue
            items.append({"name": name, "peak": peak.isoformat(), "period": period,
                          "zhr": zhr})
    items.sort(key=lambda x: x["peak"])
    save_items("meteor-calendar", items[:14],
               "自前作成の主要流星群表（極大日は例年の日付、ZHRは目安）", min_items=5)


# 88 sea-temperature: Open-Meteo Marine, major sea areas around Japan
SEA_POINTS = [
    ("北海道・オホーツク海（網走沖）", 44.1, 144.4), ("北海道・太平洋（釧路沖）", 42.9, 144.5),
    ("青森・太平洋（八戸沖）", 40.6, 141.6), ("宮城・仙台湾", 38.2, 141.3),
    ("千葉・房総沖", 35.0, 140.4), ("東京湾", 35.5, 139.85),
    ("静岡・駿河湾", 34.8, 138.6), ("愛知・伊勢湾", 34.6, 136.9),
    ("大阪湾", 34.55, 135.2), ("高知・土佐湾", 33.3, 133.6),
    ("福岡・玄界灘", 33.8, 130.2), ("長崎・五島灘", 32.9, 129.3),
    ("鹿児島・薩南海域", 30.9, 130.6), ("沖縄・那覇沖", 26.1, 127.6),
    ("新潟・日本海", 38.0, 138.9), ("秋田・日本海", 39.8, 139.9),
]


def fetch_sea_temperature():
    lats = ",".join(str(p[1]) for p in SEA_POINTS)
    lons = ",".join(str(p[2]) for p in SEA_POINTS)
    url = ("https://marine-api.open-meteo.com/v1/marine"
           f"?latitude={lats}&longitude={lons}"
           "&hourly=sea_surface_temperature&forecast_days=2&timezone=Asia%2FTokyo")
    d = get_json(url, timeout=60)
    blocks = d if isinstance(d, list) else [d]
    now = datetime.now(JST).strftime("%Y-%m-%dT%H:00")
    items = []
    for (area, lat, lon), block in zip(SEA_POINTS, blocks):
        hourly = block.get("hourly", {})
        times, temps = hourly.get("time", []), hourly.get("sea_surface_temperature", [])
        pick = None
        for t, v in zip(times, temps):
            if v is not None and t <= now:
                pick = (t, v)
        if pick is None:
            pick = next(((t, v) for t, v in zip(times, temps) if v is not None), None)
        if pick:
            items.append({"area": area, "lat": lat, "lon": lon,
                          "temp": pick[1], "time": pick[0].replace("T", " ")})
    save_items("sea-temperature", items, "Open-Meteo Marine（海面水温モデル値）",
               min_items=8)


# 89-93 OSM POI (fetch_osm: named nodes in 6 cities, per-city failure tolerated)
def fetch_ev_charging():
    fetch_osm("ev-charging", '"amenity"="charging_station"',
              {"charging_station": "EV充電スタンド"}, min_items=5)


def fetch_wifi_spots():
    fetch_osm("wifi-spots", '"internet_access"="wlan"',
              {"": "Wi-Fiスポット", "cafe": "カフェ", "library": "図書館",
               "restaurant": "飲食店", "fast_food": "飲食店", "hotel": "宿泊施設",
               "station": "駅", "public_building": "公共施設"}, min_items=10)


def fetch_public_toilets():
    fetch_osm("public-toilets", '"amenity"="toilets"',
              {"toilets": "公衆トイレ"}, min_items=5)


def fetch_coin_laundry():
    fetch_osm("coin-laundry", '"shop"="laundry"',
              {"": "コインランドリー"}, min_items=10)


def fetch_sento_map():
    fetch_osm("sento-map", '"amenity"="public_bath"',
              {"public_bath": "銭湯・公衆浴場"}, min_items=5)


FETCHERS = {
    "ndl-new-books": fetch_ndl_new_books,
    "aozora-new": fetch_aozora_new,
    "subsidy-list": fetch_subsidy_list,
    "law-updates": fetch_law_updates,
    "pypi-trend": fetch_pypi_trend,
    "github-trending": fetch_github_trending,
    "wikipedia-ranking": fetch_wikipedia_ranking,
    "on-this-day": fetch_on_this_day,
    "rocket-launches": fetch_rocket_launches,
    "asteroid-approach": fetch_asteroid_approach,
    "solar-activity": fetch_solar_activity,
    "meteor-calendar": fetch_meteor_calendar,
    "sea-temperature": fetch_sea_temperature,
    "ev-charging": fetch_ev_charging,
    "wifi-spots": fetch_wifi_spots,
    "public-toilets": fetch_public_toilets,
    "coin-laundry": fetch_coin_laundry,
    "sento-map": fetch_sento_map,
}

if __name__ == "__main__":
    targets = sys.argv[1:] or list(FETCHERS)
    failed = []
    for t in targets:
        try:
            FETCHERS[t]()
        except Exception as ex:
            print(f"FETCH FAILED ({t}): {ex}", file=sys.stderr)
            failed.append(t)
    sys.exit(2 if failed else 0)
