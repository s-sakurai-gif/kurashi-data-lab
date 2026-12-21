#!/usr/bin/env python3
"""Data fetchers with snapshot fallback. Stdlib only (budget 0, no pip installs).

Usage:
  python3 fetch.py bikeshare          # GBFS (ODPT) -> data/bikeshare.json
  python3 fetch.py books-demo         # openBD demo ISBNs -> data/books.json
  python3 fetch.py books-seed --max-batches 5   # openBD coverage seed scan (resumable state)
  python3 fetch.py books-diff         # openBD coverage diff vs stored ISBN list

On fetch failure the previous snapshot is kept untouched and exit code is 2,
so the build can continue with old data and the workflow can notify.
"""
import argparse, gzip, json, re, sys, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "data"
JST = timezone(timedelta(hours=9))
UA = {"User-Agent": "revenue-sites/0.1 (personal project; contact via site)"}


def now_jst():
    return datetime.now(JST).isoformat(timespec="seconds")


def get_json(url, timeout=60):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def save_snapshot(name, payload):
    DATA.mkdir(exist_ok=True)
    tmp = DATA / f"{name}.json.tmp"
    tmp.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(DATA / f"{name}.json")  # atomic: never leave a half-written snapshot


# ---------------- bikeshare (GBFS via ODPT, CC BY 4.0) ----------------
OPERATORS = {
    "docomo-cycle": "ドコモ・バイクシェア",
    "hellocycling": "HELLO CYCLING",
}


def fetch_bikeshare():
    stations = []
    for system, label in OPERATORS.items():
        base = f"https://api-public.odpt.org/api/v4/gbfs/{system}"
        info = get_json(f"{base}/station_information.json")
        status = get_json(f"{base}/station_status.json")
        by_id = {s["station_id"]: s for s in status["data"]["stations"]}
        for st in info["data"]["stations"]:
            s = by_id.get(st["station_id"], {})
            stations.append([
                st.get("name", ""), round(st["lat"], 5), round(st["lon"], 5),
                s.get("num_bikes_available", 0), s.get("num_docks_available", 0),
                label, st.get("address", ""),
            ])
    if len(stations) < 1000:
        raise RuntimeError(f"station count suspiciously low: {len(stations)}")
    save_snapshot("bikeshare", {
        "fetched_at": now_jst(),
        "source": "公共交通オープンデータセンター GBFS（ドコモ・バイクシェア / HELLO CYCLING）CC BY 4.0",
        "columns": ["name", "lat", "lon", "bikes", "docks", "operator", "address"],
        "stations": stations,
    })
    print(f"bikeshare: {len(stations)} stations")


# ---------------- books (openBD) ----------------
DEMO_ISBNS = ["9784873118703", "9784089089026", "9784069980893", "9784099432560", "9784049725339"]


def openbd_get(isbns, timeout=120):
    """POST batch (max 10000 per API spec); returns summary dicts."""
    out = []
    for i in range(0, len(isbns), 1000):
        batch = isbns[i:i + 1000]
        if len(batch) <= 100:  # GET is faster/more reliable for small batches
            req = urllib.request.Request(
                "https://api.openbd.jp/v1/get?isbn=" + ",".join(batch), headers=UA)
        else:
            data = urllib.parse.urlencode({"isbn": ",".join(batch)}).encode()
            req = urllib.request.Request("https://api.openbd.jp/v1/get", data=data, headers=UA)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            for rec in json.load(r):
                if rec and rec.get("summary"):
                    out.append(rec["summary"])
    return out


def parse_pubdate(v):
    digits = re.sub(r"\D", "", v or "")
    if len(digits) >= 8:
        return f"{digits[:4]}-{digits[4:6]}-{digits[6:8]}"
    if len(digits) == 6:
        return f"{digits[:4]}-{digits[4:6]}-01"
    return None


def fetch_books_demo():
    books = openbd_get(DEMO_ISBNS)
    save_snapshot("books", {
        "fetched_at": now_jst(), "demo": True,
        "source": "openBD（版元ドットコム×カーリル）",
        "books": books,
    })
    print(f"books-demo: {len(books)} books (DEMO snapshot; run books-seed before publishing)")


def stream_coverage():
    req = urllib.request.Request("https://api.openbd.jp/v1/coverage", headers=UA)
    buf = ""
    with urllib.request.urlopen(req, timeout=180) as r:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            buf += chunk.decode("utf-8", "ignore")
            found = re.findall(r"97[89]\d{10}", buf)
            buf = buf[-20:]  # carry partial ISBN across chunk boundary
            yield from found


def fetch_books_seed(max_batches):
    """Full scan: ~1.96M ISBNs. Resumable via data/books_seed_state.json.
    Keeps only books with pubdate in [-90d, +60d]. Run in GitHub Actions, not by hand."""
    state_path = DATA / "books_seed_state.json"
    state = json.loads(state_path.read_text()) if state_path.exists() else {"done_batches": 0, "books": []}
    today = datetime.now(JST).date()
    lo, hi = today - timedelta(days=90), today + timedelta(days=60)
    batch, batch_no = [], 0
    for isbn in stream_coverage():
        batch.append(isbn)
        if len(batch) < 10000:
            continue
        batch_no += 1
        if batch_no <= state["done_batches"]:
            batch = []
            continue
        for s in openbd_get(batch, timeout=300):
            pd = parse_pubdate(s.get("pubdate"))
            if pd and lo.isoformat() <= pd <= hi.isoformat():
                state["books"].append(s)
        state["done_batches"] = batch_no
        state_path.write_text(json.dumps(state, ensure_ascii=False))
        print(f"seed batch {batch_no} done, kept {len(state['books'])}")
        batch = []
        if max_batches and batch_no - (state["done_batches"] - 1) > max_batches:
            break
    save_snapshot("books", {"fetched_at": now_jst(), "demo": False,
                            "source": "openBD（版元ドットコム×カーリル）", "books": state["books"]})
    print(f"books-seed: {len(state['books'])} books in window")


def fetch_books_diff():
    """Daily: new ISBNs since last coverage + refresh near-release books."""
    seen_path = DATA / "books_isbn_seen.txt.gz"
    current = list(stream_coverage())
    if seen_path.exists():
        old = set(gzip.decompress(seen_path.read_bytes()).decode().split())
        added = [i for i in current if i not in old]
    else:
        added = []
        print("no previous coverage list; stored baseline only (run books-seed first)")
    snap_path = DATA / "books.json"
    books = json.loads(snap_path.read_text())["books"] if snap_path.exists() else []
    by_isbn = {b["isbn"]: b for b in books}
    today = datetime.now(JST).date()
    refresh = [b["isbn"] for b in books
               if (parse_pubdate(b.get("pubdate")) or "9999") >= (today - timedelta(days=14)).isoformat()]
    targets = added + [i for i in refresh if i not in set(added)]
    for s in openbd_get(targets):
        by_isbn[s["isbn"]] = s
    lo = (today - timedelta(days=90)).isoformat()
    kept = [b for b in by_isbn.values() if (parse_pubdate(b.get("pubdate")) or "9999") >= lo]
    save_snapshot("books", {"fetched_at": now_jst(), "demo": False,
                            "source": "openBD（版元ドットコム×カーリル）", "books": kept})
    seen_path.write_bytes(gzip.compress("\n".join(current).encode()))
    print(f"books-diff: +{len(added)} new, refreshed {len(refresh)}, kept {len(kept)}")


def fetch_books_ndl():
    """NDL Search OpenSearch: books issued in [-14d, +31d]. Replaces the
    openBD full-coverage seed scan, which timed out repeatedly."""
    from datetime import date
    today = datetime.now(JST).date()
    frm, until = today - timedelta(days=14), today + timedelta(days=31)
    books, seen = [], set()
    for idx in range(1, 2001, 200):
        url = (f"https://ndlsearch.ndl.go.jp/api/opensearch?cnt=200&idx={idx}"
               f"&from={frm.isoformat()}&until={until.isoformat()}")
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers=UA)
                with urllib.request.urlopen(req, timeout=120) as r:
                    root = ET.fromstring(r.read())
                break
            except urllib.error.HTTPError as e:
                if e.code != 429 or attempt == 2:
                    raise
                time.sleep(30)
        items = root.findall(".//item")
        if not items:
            break
        for it in items:
            f = {}
            for c in it:
                k = c.tag.split("}")[-1]
                if k not in f and c.text:
                    f[k] = c.text.strip()
            cats = [c.text for c in it if c.tag.split("}")[-1] == "category"]
            isbn = next((c.text.strip() for c in it
                         if c.tag.split("}")[-1] == "identifier" and c.text
                         and re.fullmatch(r"97[89]\d{10}", c.text.strip())), None)
            issued = f.get("issued") or f.get("date") or ""
            if "図書" not in cats or not isbn or isbn in seen:
                continue
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", issued):
                continue
            if not (frm.isoformat() <= issued <= until.isoformat()):
                continue
            seen.add(isbn)
            books.append({"isbn": isbn, "title": f.get("title", ""), "author": f.get("creator", ""),
                          "publisher": f.get("publisher", ""), "series": f.get("seriesTitle", ""),
                          "pubdate": issued.replace("-", "")})
        upcoming = sum(1 for b in books if b["pubdate"] >= today.strftime("%Y%m%d"))
        print(f"ndl idx={idx}: kept {len(books)} (upcoming {upcoming})")
        if upcoming >= 80:
            break
        time.sleep(5)
    if len(books) < 20:
        raise RuntimeError(f"NDL books suspiciously few: {len(books)}")
    books.sort(key=lambda b: b["pubdate"])
    save_snapshot("books", {"fetched_at": now_jst(), "demo": False,
                            "source": "国立国会図書館サーチ（NDL Search）", "books": books})
    print(f"books-ndl: {len(books)} books")

# ---------------- game sale (Epic / Steam, no key) ----------------
def fetch_game_sale():
    epic = []
    try:
        d = get_json("https://store-site-backend-static-ipv4.ak.epicgames.com/freeGamesPromotions"
                     "?locale=ja&country=JP&allowCountries=JP", timeout=60)
        for e in d["data"]["Catalog"]["searchStore"]["elements"]:
            promos = ((e.get("promotions") or {}).get("promotionalOffers") or [])
            upcoming = ((e.get("promotions") or {}).get("upcomingPromotionalOffers") or [])
            def window(groups):
                for g in groups:
                    for o in g.get("promotionalOffers", []):
                        return o.get("startDate"), o.get("endDate")
                return None, None
            start, end = window(promos)
            ustart, uend = window(upcoming)
            price = ((e.get("price") or {}).get("totalPrice") or {})
            epic.append({"title": e.get("title", ""), "start": start, "end": end,
                         "upcoming_start": ustart, "upcoming_end": uend,
                         "original_price": price.get("fmtPrice", {}).get("originalPrice", "")})
    except Exception as ex:
        print(f"epic fetch failed: {ex}", file=sys.stderr)
    steam = []
    try:
        d = get_json("https://store.steampowered.com/api/featuredcategories?cc=jp&l=japanese", timeout=60)
        seen = set()
        for cat in ("specials", "top_sellers"):
            for i in d.get(cat, {}).get("items", []):
                if i.get("discount_percent") and i["id"] not in seen:
                    seen.add(i["id"])
                    steam.append({"id": i["id"], "name": i.get("name", ""),
                                  "discount_percent": i["discount_percent"],
                                  "original_price": i.get("original_price"),
                                  "final_price": i.get("final_price")})
        steam.sort(key=lambda x: -x["discount_percent"])
    except Exception as ex:
        print(f"steam fetch failed: {ex}", file=sys.stderr)
    if not epic and not steam:
        raise RuntimeError("both Epic and Steam fetch failed")
    save_snapshot("game-sale", {"fetched_at": now_jst(), "epic": epic, "steam": steam,
                                "source": "Epic Games Store / Steam 公開エンドポイント"})
    print(f"game-sale: epic {len(epic)}, steam {len(steam)}")


# ---------------- anime (AniList GraphQL, no key) ----------------
def fetch_anime():
    now = int(datetime.now(timezone.utc).timestamp())
    query = ("query($from:Int,$to:Int,$page:Int){Page(page:$page,perPage:50){"
             "airingSchedules(airingAt_greater:$from,airingAt_lesser:$to,sort:TIME){"
             "airingAt episode media{title{romaji native} siteUrl}}}}")
    items = []
    for page_no in (1, 2):
        payload = json.dumps({"query": query, "variables": {
            "from": now, "to": now + 7 * 86400, "page": page_no}}).encode()
        req = urllib.request.Request("https://graphql.anilist.co", data=payload,
                                     headers={**UA, "Content-Type": "application/json",
                                              "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            d = json.load(r)
        rows = d["data"]["Page"]["airingSchedules"]
        for row in rows:
            t = row["media"]["title"]
            items.append({"airing_at": row["airingAt"], "episode": row.get("episode"),
                          "title": t.get("native") or t.get("romaji") or "",
                          "url": row["media"].get("siteUrl", "")})
        if len(rows) < 50:
            break
    if not items:
        raise RuntimeError("AniList returned no airing schedules")
    save_snapshot("anime", {"fetched_at": now_jst(), "items": items, "source": "AniList GraphQL API"})
    print(f"anime: {len(items)} schedules")


# ---------------- Open-Meteo helpers (no key, CC BY 4.0) ----------------
def meteo_multi(spots, hourly, daily=None, marine=False):
    lats = ",".join(str(s[1]) for s in spots)
    lons = ",".join(str(s[2]) for s in spots)
    base = "https://marine-api.open-meteo.com/v1/marine" if marine else "https://api.open-meteo.com/v1/forecast"
    url = (f"{base}?latitude={lats}&longitude={lons}&hourly={hourly}"
           f"&forecast_days=4&timezone=Asia%2FTokyo")
    if daily:
        url += f"&daily={daily}"
    d = get_json(url, timeout=90)
    return d if isinstance(d, list) else [d]


def _hour_index(times):
    now = datetime.now(JST).strftime("%Y-%m-%dT%H:00")
    for i, t in enumerate(times):
        if t >= now:
            return i
    return max(0, len(times) - 1)


SKI_SPOTS = [("ニセコ（北海道）", 42.86, 140.70), ("ルスツ（北海道）", 42.75, 140.90),
             ("富良野（北海道）", 43.34, 142.33), ("蔵王（山形）", 38.16, 140.40),
             ("苗場（新潟）", 36.79, 138.78), ("野沢温泉（長野）", 36.92, 138.44),
             ("志賀高原（長野）", 36.72, 138.50), ("白馬八方尾根（長野）", 36.70, 137.86),
             ("妙高杉ノ原（新潟）", 36.87, 138.21), ("びわ湖バレイ（滋賀）", 35.21, 135.89),
             ("だいせんホワイトリゾート（鳥取）", 35.40, 133.52), ("九重森林公園（大分）", 33.10, 131.22)]


def fetch_ski_snow():
    res = meteo_multi(SKI_SPOTS, "snow_depth,temperature_2m,snowfall",
                      daily="snowfall_sum,temperature_2m_max,temperature_2m_min")
    spots = []
    for (name, lat, lon), r in zip(SKI_SPOTS, res):
        h = r["hourly"]; i = _hour_index(h["time"])
        spots.append({"name": name, "lat": lat, "lon": lon,
                      "snow_depth_m": h["snow_depth"][i], "temp_c": h["temperature_2m"][i],
                      "snowfall_next3d_cm": round(sum(x or 0 for x in r["daily"]["snowfall_sum"][:3]), 1),
                      "temp_max": r["daily"]["temperature_2m_max"][0],
                      "temp_min": r["daily"]["temperature_2m_min"][0]})
    save_snapshot("ski-snow", {"fetched_at": now_jst(), "spots": spots,
                               "source": "Open-Meteo（気象モデル値。ゲレンデ実測ではありません）"})
    print(f"ski-snow: {len(spots)} spots")


STAR_CITIES = [("札幌", 43.06, 141.35), ("仙台", 38.27, 140.87), ("東京", 35.68, 139.69),
               ("名古屋", 35.18, 136.91), ("大阪", 34.69, 135.50), ("広島", 34.39, 132.46),
               ("福岡", 33.59, 130.40), ("那覇", 26.21, 127.68),
               ("阿智村（長野）", 35.44, 137.75), ("美星町（岡山）", 34.67, 133.57)]


def fetch_star_sky():
    res = meteo_multi(STAR_CITIES, "cloud_cover", daily="sunrise,sunset")
    cities = []
    for (name, lat, lon), r in zip(STAR_CITIES, res):
        h = r["hourly"]
        night = [c for t, c in zip(h["time"], h["cloud_cover"])
                 if c is not None and (int(t[11:13]) >= 20 or int(t[11:13]) <= 4)]
        avg = round(sum(night) / len(night)) if night else None
        cities.append({"name": name, "lat": lat, "lon": lon, "cloud_avg_night": avg,
                       "sunrise": r["daily"]["sunrise"][0], "sunset": r["daily"]["sunset"][0],
                       "sunrise_next": r["daily"]["sunrise"][1] if len(r["daily"]["sunrise"]) > 1 else None})
    save_snapshot("star-sky", {"fetched_at": now_jst(), "cities": cities,
                               "source": "Open-Meteo（雲量・日の出日の入り）"})
    print(f"star-sky: {len(cities)} cities")


TIDE_SPOTS = [("東京湾（横浜沖）", 35.30, 139.65), ("相模湾（江の島沖）", 35.25, 139.48),
              ("伊勢湾（名古屋沖）", 34.85, 136.85), ("大阪湾（神戸沖）", 34.60, 135.25),
              ("瀬戸内海（広島沖）", 34.25, 132.40), ("有明海（大牟田沖）", 32.95, 130.35),
              ("仙台湾（石巻沖）", 38.35, 141.35), ("駿河湾（清水沖）", 34.95, 138.55)]


def fetch_tide():
    res = meteo_multi(TIDE_SPOTS, "wave_height", marine=True)
    spots = []
    for (name, lat, lon), r in zip(TIDE_SPOTS, res):
        h = r["hourly"]; i = _hour_index(h["time"])
        today = [w for t, w in zip(h["time"], h["wave_height"])
                 if w is not None and t[:10] == h["time"][i][:10]]
        spots.append({"name": name, "lat": lat, "lon": lon, "wave_now_m": h["wave_height"][i],
                      "wave_max_today_m": max(today) if today else None})
    save_snapshot("tide", {"fetched_at": now_jst(), "spots": spots,
                           "source": "Open-Meteo Marine（波高モデル値）＋月齢は自前計算"})
    print(f"tide: {len(spots)} spots")


# ---------------- holidays (Cabinet Office CSV) ----------------
def fetch_holiday():
    req = urllib.request.Request("https://www8.cao.go.jp/chosei/shukujitsu/syukujitsu.csv", headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        text = r.read().decode("shift_jis", "replace")
    holidays = []
    for line in text.splitlines()[1:]:
        parts = line.split(",")
        if len(parts) < 2:
            continue
        m = re.match(r"(\d{4})/(\d{1,2})/(\d{1,2})", parts[0].strip())
        if m:
            holidays.append([f"{int(m[1]):04d}-{int(m[2]):02d}-{int(m[3]):02d}", parts[1].strip()])
    if len(holidays) < 100:
        raise RuntimeError(f"holiday rows suspiciously few: {len(holidays)}")
    save_snapshot("holiday", {"fetched_at": now_jst(), "holidays": holidays,
                              "source": "内閣府「国民の祝日」CSV"})
    print(f"holiday: {len(holidays)} rows, last {holidays[-1]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target", choices=["bikeshare", "books-demo", "books-seed", "books-diff", "books-ndl",
                          "game-sale", "anime", "ski-snow", "star-sky", "tide", "holiday"])
    ap.add_argument("--max-batches", type=int, default=0)
    a = ap.parse_args()
    try:
        {"bikeshare": fetch_bikeshare, "books-demo": fetch_books_demo,
         "books-seed": lambda: fetch_books_seed(a.max_batches),
         "books-diff": fetch_books_diff, "books-ndl": fetch_books_ndl,
         "game-sale": fetch_game_sale, "anime": fetch_anime, "ski-snow": fetch_ski_snow,
         "star-sky": fetch_star_sky, "tide": fetch_tide, "holiday": fetch_holiday}[a.target]()
    except Exception as e:
        print(f"FETCH FAILED ({a.target}): {e} -- previous snapshot kept", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
