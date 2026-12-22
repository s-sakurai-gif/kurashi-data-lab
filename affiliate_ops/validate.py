#!/usr/bin/env python3
"""placements.json 検証: 除外ジャンル・URL形式・1ページ上限。"""
import json, pathlib, sys
BANNED = ["医療", "美容", "健康食品", "サプリ", "投資", "借入", "ローン審査", "保険", "法律", "弁護士"]
p = pathlib.Path(__file__).parent / "placements.json"
data = json.loads(p.read_text(encoding="utf-8"))
errors, counts = [], {}
for i, item in enumerate(data.get("placements", [])):
    for k in ("slug", "label", "url", "desc"):
        if not item.get(k):
            errors.append(f"#{i} {k} 欠落")
    if item.get("url") and "px.a8.net" not in item["url"]:
        errors.append(f"#{i} A8リンクでない: {item['url']}")
    text = item.get("label", "") + item.get("desc", "")
    for b in BANNED:
        if b in text:
            errors.append(f"#{i} 除外ジャンル疑い: {b}")
    counts[item.get("slug")] = counts.get(item.get("slug"), 0) + 1
for slug, n in counts.items():
    if n > 3:
        errors.append(f"{slug} 設置{n}件（上限3）")
print("NG:\n" + "\n".join(errors) if errors else f"OK: {len(data.get('placements', []))}件")
sys.exit(1 if errors else 0)
