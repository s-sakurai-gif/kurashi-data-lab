#!/usr/bin/env python3
"""No.13 品目別 消費額ランキング: 統計局 家計調査 rank01〜14.xlsx を取り込み data.json を作る。

標準ライブラリのみ。取得元:
  https://www.stat.go.jp/data/kakei/5.html （品目別ランキングの案内ページ）
  https://www.stat.go.jp/data/kakei/zuhyou/rank01.xlsx 〜 rank14.xlsx
原本は raw/ に保存する（再配布しない）。検証に1つでも失敗したら異常終了し JSON を書かない。
更新手順: 年1回、5.html の期間表記が変わったころにこのスクリプトを再実行し、
差分（期間・品目数・代表品目の1位）を確認してから公開する。
"""
import json
import pathlib
import re
import time
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
RAW = HERE / "raw"
BASE = "https://www.stat.go.jp/data/kakei/zuhyou/"
PAGE_URL = "https://www.stat.go.jp/data/kakei/5.html"
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
FEATURED = ["米", "食パン", "パン", "ぎょうざ", "納豆", "豆腐", "牛乳", "卵",
            "牛肉", "豚肉", "りんご", "チョコレート", "緑茶", "コーヒー",
            "ビール", "清酒", "外食", "すし（外食）", "中華そば", "電気代",
            "都市ガス", "上下水道料", "ガソリン", "映画・演劇等入場料"]
# 市の表示順（北から南。政令市は所在する都道府県の位置）。集合が元データと一致するか検証する。
CITY_ORDER = ["札幌市", "青森市", "盛岡市", "仙台市", "秋田市", "山形市", "福島市",
              "水戸市", "宇都宮市", "前橋市", "さいたま市", "千葉市", "東京都区部",
              "横浜市", "川崎市", "相模原市", "新潟市", "富山市", "金沢市", "福井市",
              "甲府市", "長野市", "岐阜市", "静岡市", "浜松市", "名古屋市", "津市",
              "大津市", "京都市", "大阪市", "堺市", "神戸市", "奈良市", "和歌山市",
              "鳥取市", "松江市", "岡山市", "広島市", "山口市", "徳島市", "高松市",
              "松山市", "高知市", "福岡市", "北九州市", "佐賀市", "長崎市", "熊本市",
              "大分市", "宮崎市", "鹿児島市", "那覇市"]


def fetch(name):
    p = RAW / name
    if p.exists() and p.stat().st_size > 1000:
        return p
    req = urllib.request.Request(BASE + name, headers={
        "User-Agent": "kurashidatalab data build (contact via site contact page)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    if len(data) < 1000 or data[:2] != b"PK":
        raise SystemExit(f"{name}: xlsx として読めない応答 ({len(data)} bytes)")
    p.write_bytes(data)
    time.sleep(1)
    return p


def col_index(ref):
    m = re.match(r"([A-Z]+)(\d+)", ref)
    n = 0
    for ch in m.group(1):
        n = n * 26 + (ord(ch) - 64)
    return n - 1, int(m.group(2))


def read_xlsx(path):
    z = zipfile.ZipFile(path)
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        root = ET.fromstring(z.read("xl/sharedStrings.xml"))
        for si in root.findall("m:si", NS):
            shared.append("".join(t.text or "" for t in si.iter(
                "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")))
    sheets = [n for n in z.namelist()
              if re.match(r"xl/worksheets/sheet\d+\.xml$", n)]
    if len(sheets) != 1:
        raise SystemExit(f"{path.name}: シートが1枚ではない {sheets}")
    root = ET.fromstring(z.read(sheets[0]))
    cells = {}
    for c in root.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}c"):
        ref = c.get("r")
        if not ref:
            continue
        v = c.find("m:v", NS)
        is_el = c.find("m:is", NS)
        if c.get("t") == "s" and v is not None:
            val = shared[int(v.text)]
        elif is_el is not None:
            val = "".join(t.text or "" for t in is_el.iter(
                "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t"))
        elif v is not None:
            val = v.text
        else:
            continue
        cells[col_index(ref)] = val
    return cells


def num(x):
    f = round(float(x), 2)
    return int(f) if f == int(f) else f


def parse(path):
    cells = read_xlsx(path)
    period = str(cells.get((0, 1), "")).strip()
    if not period:
        raise SystemExit(f"{path.name}: A1 に期間が無い")
    max_col = max(c for c, r in cells if r in (3, 4))
    items = []
    for col in range(1, max_col + 1, 2):  # 偶数列(1始まり)=市名、奇数列=値
        name = str(cells.get((col, 3), "")).strip()
        metric_raw = re.sub(r"[\s　]", "", str(cells.get((col, 4), "")))
        if not name:
            continue
        if "金額" in metric_raw:
            metric, unit = "amount", "円"
        elif "数量" in metric_raw:
            metric = "qty"
            unit = unicodedata.normalize(
                "NFKC", metric_raw.split("数量")[-1]).strip(" :：-<>")
        else:
            raise SystemExit(f"{path.name} 列{col}: 指標が読めない {metric_raw!r}")
        national = cells.get((col + 1, 5))
        if national is None:
            raise SystemExit(f"{path.name} {name}: 全国値が無い")
        ranks = []
        for row in range(6, 58):
            city = str(cells.get((col, row), "")).strip()
            val = cells.get((col + 1, row))
            if not city or val is None:
                raise SystemExit(f"{path.name} {name}: {row}行目が欠けている")
            ranks.append((city, num(val)))
        vals = [v for _, v in ranks]
        if vals != sorted(vals, reverse=True):
            raise SystemExit(f"{path.name} {name}: 値が降順でない")
        if len({c for c, _ in ranks}) != 52:
            raise SystemExit(f"{path.name} {name}: 市が52で一意でない")
        items.append({"name": name, "metric": metric, "unit": unit,
                      "national": num(national), "ranks": ranks,
                      "file": path.name})
    if not items:
        raise SystemExit(f"{path.name}: 品目列が0")
    return period, items


def main():
    periods, all_items = set(), []
    for i in range(1, 15):
        period, items = parse(fetch(f"rank{i:02d}.xlsx"))
        periods.add(period)
        all_items += items
        print(f"rank{i:02d}.xlsx: {len(items)}列 / {period}")
    if len(periods) != 1:
        raise SystemExit(f"期間がファイルで食い違う: {periods}")
    label = periods.pop()
    m = re.search(r"(\d{4}).*?(\d{4})", label)
    period = f"{m.group(1)}-{m.group(2)}" if m else label
    cities = CITY_ORDER
    city_set = set(cities)
    if len(cities) != 52 or len(city_set) != 52:
        raise SystemExit("CITY_ORDER が52市で一意でない")
    for it in all_items:
        if {c for c, _ in it["ranks"]} != city_set:
            raise SystemExit(f"{it['name']}: 市の集合が一致しない")
    idx = {c: i for i, c in enumerate(cities)}
    seen = {}
    out_items = []
    for it in all_items:
        key = (it["name"], it["metric"])
        name = it["name"]
        if key in seen:
            name = f"{name}（{it['file'].replace('.xlsx', '')}）"
            print(f"重複品目を区別: {key} -> {name}")
        seen[(name, it["metric"])] = True
        out_items.append({
            "id": f"{name}:{it['metric']}", "name": name,
            "metric": it["metric"], "unit": it["unit"], "group": "",
            "national": it["national"],
            "ranks": [[idx[c], v] for c, v in it["ranks"]]})
    names = {it["name"] for it in out_items if it["metric"] == "amount"}
    featured = [f for f in FEATURED if f in names]
    missing = [f for f in FEATURED if f not in names]
    print("featured 実在:", featured)
    print("featured 不在（表から外す）:", missing)
    data = {
        "meta": {"period": period, "label": label,
                 "source": "総務省統計局「家計調査（家計収支編）二人以上の世帯 "
                           "品目別ランキング（県庁所在市および政令指定都市）」",
                 "sourceUrl": PAGE_URL, "builtAt": "2026-12-24",
                 "cityCount": 52, "itemCount": len(out_items)},
        "cities": cities, "items": out_items, "featured": featured}
    (HERE / "data.json").write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")
    print(f"items={len(out_items)} cities={len(cities)} "
          f"data.json={(HERE / 'data.json').stat().st_size:,}B period={label}")


if __name__ == "__main__":
    main()
