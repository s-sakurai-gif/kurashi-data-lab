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
import argparse, gzip, json, re, sys, urllib.parse, urllib.request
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target", choices=["bikeshare", "books-demo", "books-seed", "books-diff"])
    ap.add_argument("--max-batches", type=int, default=0)
    a = ap.parse_args()
    try:
        {"bikeshare": fetch_bikeshare, "books-demo": fetch_books_demo,
         "books-seed": lambda: fetch_books_seed(a.max_batches),
         "books-diff": fetch_books_diff}[a.target]()
    except Exception as e:
        print(f"FETCH FAILED ({a.target}): {e} -- previous snapshot kept", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
