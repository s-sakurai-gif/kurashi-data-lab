"""python3 -m unittest discover -s np_tests/p01 -p 'test_data.py'  （リポジトリ直下から）"""
import copy, json, pathlib, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
from np_pages import p01_pref_minimum_wage as m  # noqa: E402

DATA = json.loads((ROOT / "np_data/p01/min-wage.json").read_text(encoding="utf-8"))


class DataChecks(unittest.TestCase):
    def test_real_data_passes(self):
        self.assertTrue(m.validate_data(DATA))
        self.assertEqual(len(DATA["prefs"]), 47)
        self.assertEqual(sum(len(p["hist"]) for p in DATA["prefs"]), 517)

    def test_46_prefs_fails(self):
        d = copy.deepcopy(DATA); d["prefs"].pop()
        with self.assertRaises(ValueError): m.validate_data(d)

    def test_decrease_fails(self):
        d = copy.deepcopy(DATA); p = d["prefs"][12]
        p["hist"]["2026"]["w"] = p["hist"]["2025"]["w"] - 1
        with self.assertRaises(ValueError) as c: m.validate_data(d, latest_checks=False)
        self.assertIn("下がっている", str(c.exception))

    def test_increase_101_fails(self):
        d = copy.deepcopy(DATA); p = d["prefs"][0]
        p["hist"]["2026"]["w"] = p["hist"]["2025"]["w"] + 101
        with self.assertRaises(ValueError) as c: m.validate_data(d, latest_checks=False)
        self.assertIn("100円超", str(c.exception))

    def test_missing_kana_and_bad_date_and_range_fail(self):
        d = copy.deepcopy(DATA); d["prefs"][3]["kana"] = "ミヤギ"
        with self.assertRaises(ValueError): m.validate_data(d)
        d = copy.deepcopy(DATA); d["prefs"][3]["hist"]["2026"]["d"] = "2026-02-30"
        with self.assertRaises(ValueError): m.validate_data(d)
        d = copy.deepcopy(DATA); d["prefs"][3]["hist"]["2026"]["w"] = 2001
        with self.assertRaises(ValueError): m.validate_data(d, latest_checks=False)

    def test_announcement_mismatch_fails(self):
        # 厚労省の発表（最高額・分布・全国平均）と合わない値は止まる
        d = copy.deepcopy(DATA)
        for p in d["prefs"]:
            if p["name"] == "東京都": p["hist"]["2026"]["w"] = 1279
        with self.assertRaises(ValueError): m.validate_data(d)
        d = copy.deepcopy(DATA); d["meta"]["national_avg"]["2026"] = 1176
        with self.assertRaises(ValueError): m.validate_data(d)

    def test_pct_matches_mhlw_pdf(self):
        # 厚労省PDFの前年比（北海道 5.2%・青森 5.9%・東京 4.4%）と当サイトの計算
        by = {p["name"]: p for p in DATA["prefs"]}
        for name, pct in (("北海道", 5.2), ("青森県", 5.9), ("東京都", 4.4)):
            h = by[name]["hist"]
            self.assertEqual(m.yoy_pct(h["2026"]["w"], h["2025"]["w"]), pct)
        self.assertEqual(m.yoy_pct(1080, 1023), 5.6)
        self.assertEqual(m.yoy_pct(1056, 1000), 5.6)

    def test_normalize(self):
        for q in ("とうきょう", "東京", "ﾄｳｷｮｳ", "トウキョウ"):
            hit = [p["name"] for p in DATA["prefs"] if m.normalize(q) in m.normalize(p["name"]) or m.normalize(q) in m.normalize(p["kana"])]
            self.assertEqual(hit, ["東京都"], q)


if __name__ == "__main__":
    unittest.main()
