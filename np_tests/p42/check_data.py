"""No.42 data.json の整合と、静的表（モジュール生成）が data.json と一致するか検査。"""
import importlib.util
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
data = json.loads((ROOT / "np_data/p42/data.json").read_text(encoding="utf-8"))

assert len(data["items"]) == 11
ids = set()
for it in data["items"]:
    assert it["id"] not in ids, it["id"]
    ids.add(it["id"])
    assert it["avgYears"] is None or 0 < it["avgYears"] <= 50
    assert it["designYears"] is None or isinstance(it["designYears"], int)
    if not it["designTarget"]:
        assert it["designYears"] is None
assert len(data["meta"]["surveyMonth"]) == 7

spec = importlib.util.spec_from_file_location(
    "p42", ROOT / "np_pages/p42_appliance_replacement_years.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
table = mod._table_html()
for it in data["items"]:
    assert it["name"] in table, it["name"]
    assert f'{it["avgYears"]:.1f}年' in table, it["name"]
print("p42 data check OK:", len(data["items"]), "items, surveyMonth", data["meta"]["surveyMonth"])
sys.exit(0)
