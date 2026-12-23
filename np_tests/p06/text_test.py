"""本文の出典表記と入力欄の仕様差を確かめる（headless不要）。"""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import build  # noqa
import np_pages.p06_fiber_internet_cancel_cost as M
sites, _ = M.register(build._CTX)
html = sites[0]["build"](sites[0])["index.html"]
fails = []
def ck(n, ok):
    print(("PASS " if ok else "FAIL ") + n)
    if not ok: fails.append(n)
ck("出典に令和6年1月付と明記", "令和6年1月付の資料" in html)
ck("取得日の書き方が資料日付と区別されている", "2026年12月24日に取得" in html)
ck("旧文言（取得日時点の資料）が残っていない", "取得日（2026年12月24日）時点の資料" not in html)
ck("制度変更の可能性に触れている", "その後に制度が変わっている場合があるため" in html)
ck("入力欄は type=text inputmode=numeric", 'type="text"' in html and 'inputmode="numeric"' in html)
ck("type=number の入力欄がない", 'type="number"' not in html)
sys.exit(1 if fails else 0)
