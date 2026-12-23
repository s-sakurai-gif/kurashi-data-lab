#!/usr/bin/env python3
"""headless Chromium で p25 を動かす検査。先に
  python3 -m http.server 8725 --directory <np_preview/p25>
を立てておく。使い方: python3 np_tests/p25/browser_test.py
"""
import json, re, sys, pathlib
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8725"
URL = BASE + "/renkyu-calendar-by-year/"
ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
DIST = ROOT / "dist"
ALLOWED = {"127.0.0.1", "www.googletagmanager.com", "www.google-analytics.com", "kurashidatalab.com"}
fails, ok = [], []


def check(cond, msg):
    (ok if cond else fails).append(msg)
    print(("PASS " if cond else "FAIL ") + msg)


with sync_playwright() as p:
    b = p.chromium.launch(headless=True)

    # --- JavaScript 無効
    ctx = b.new_context(java_script_enabled=False)
    pg = ctx.new_page()
    pg.goto(URL)
    t = pg.inner_text("article")
    check("5/1(土)〜5/5(水)" in t, "JS無効でも article.innerText に 5/1(土)〜5/5(水) がある")
    check(pg.locator("section.cr-year").count() == 10, "JS無効: 年セクション10")
    check(pg.locator("tr[data-days]").count() == 216, "JS無効: 表の行216")
    check(pg.locator("tr[data-days]:visible").count() == 216, "JS無効: 全行が見える")
    ctx.close()

    # --- 通常
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    reqs, cons = [], []
    pg.on("request", lambda r: reqs.append(r))
    pg.on("console", lambda m: cons.append((m.type, m.text)))
    pg.on("pageerror", lambda e: cons.append(("pageerror", str(e))))
    pg.goto(URL, wait_until="networkidle")
    errs = [c for c in cons if c[0] in ("error", "pageerror") and "googletagmanager" not in c[1] and "ERR_" not in c[1]]
    check(not errs, f"コンソールエラー0 {errs}")
    hosts = {urlparse(r.url).hostname for r in reqs}
    check(hosts <= ALLOWED, f"リクエスト先が許可ホストのみ {sorted(h for h in hosts if h)}")
    bodies = [r for r in reqs if r.method != "GET" or r.post_data]
    check(not [r for r in bodies if urlparse(r.url).hostname == "127.0.0.1"], "自サイトへの POST・本文つき送信が0")
    own = [urlparse(r.url).path for r in reqs if urlparse(r.url).hostname == "127.0.0.1"]
    check("/renkyu-calendar-by-year/app.js" in own, f"app.js を自サイトから読む {own}")

    src = pg.content()
    raw = (pathlib.Path(__file__).resolve().parent.parent.parent / "np_data/p25/app.js").read_text(encoding="utf-8")
    html_src = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else
        "/private/tmp/claude-502/-Users-s-sakurai-Desktop-ClaudeCode-------/c5f73822-be8d-4229-b9e4-00d7b4f94c5f/scratchpad/np_preview/p25/renkyu-calendar-by-year/index.html").read_text(encoding="utf-8")
    pat = re.compile(r"fetch|XMLHttpRequest|sendBeacon|WebSocket|localStorage")
    gtm_free = re.sub(r"<script>\(function\(w,d,s,l,i\).*?</script>", "", html_src, flags=re.S)
    check(not pat.search(raw) and not pat.search(gtm_free), "ソース(index.html・app.js)に fetch|XMLHttpRequest|sendBeacon|WebSocket|localStorage が0件")
    check("geolocation" not in raw and "mediaDevices" not in raw, "カメラ・マイク・位置情報のAPIを使わない")

    # JSON-LD
    lds = pg.eval_on_selector_all('script[type="application/ld+json"]', "els=>els.map(e=>e.textContent)")
    ld = json.loads(lds[0])
    types = [x["@type"] for x in ld["@graph"]]
    check({"Dataset", "FAQPage", "BreadcrumbList", "WebSite", "WebPage"} <= set(types) and "WebApplication" not in types, f"JSON-LD {types}")
    faq = [x for x in ld["@graph"] if x["@type"] == "FAQPage"][0]
    check(len(faq["mainEntity"]) == 5, "FAQPage 5問")
    ds = [x for x in ld["@graph"] if x["@type"] == "Dataset"][0]
    check(ds["temporalCoverage"] == "2027/2036" and "license" not in ds, "Dataset temporalCoverage=2027/2036・license無し")
    bc = [x for x in ld["@graph"] if x["@type"] == "BreadcrumbList"][0]
    check([i["name"] for i in bc["itemListElement"]][1] == "暦・時間" and bc["itemListElement"][1]["item"].endswith("/category/calendar/"), "パンくず 暦・時間 /category/calendar/")

    # 見出し・title
    check(pg.title() == "連休カレンダー2027〜2036｜三連休以上と有給を足した連休の一覧 | くらしデータラボ", "title")
    check(pg.locator("h1").count() == 1 and pg.inner_text("h1") == "年別の連休カレンダー（三連休以上だけ一覧）", "h1")
    desc = pg.get_attribute('meta[name="description"]', "content")
    check(desc.startswith("2027年から2036年までの三連休以上を年別に一覧。") and desc.endswith("（2028年以降は暫定）。"), "description")
    check(pg.inner_text("p.summary") == desc, "p.summary が description と同文")

    # バッジ
    check(pg.inner_text("#y2027 .cr-badge") == "確定" and pg.inner_text("#y2028 .cr-badge") == "暫定", "バッジ 2027確定・2028暫定")
    check(pg.inner_text("#y2027 .cr-sum") == "三連休以上 7回、最長5連休（5/1〜5/5）、4連休以上 1回", "2027 要約行 " + pg.inner_text("#y2027 .cr-sum"))
    check("（暫定：法律の規則による計算）" in pg.inner_text("#y2028 h3"), "2028の表見出しに暫定の明記")
    check("暫定" not in pg.inner_text("#y2027 h3"), "2027の表見出しに暫定を付けない")
    check(pg.locator("#y2027 .cr-block").count() == 3, "2027: 表3つ")
    check(pg.locator("#y2033 .cr-block").count() == 3 and pg.locator("#y2028 .cr-block").count() == 3, "表が3つ")
    check("該当なし" not in pg.inner_text("article"), "「該当なし」を書かない")

    # 絞り込み
    pg.evaluate("window.dataLayer=window.dataLayer||[]; window.__n=window.dataLayer.length")
    pg.select_option("#cr-min", "4")
    vis = pg.locator("tr[data-days]:visible").count()
    days = pg.eval_on_selector_all("tr[data-days]:not([hidden])", "els=>els.map(e=>+e.dataset.days)")
    check(vis > 0 and min(days) >= 4, f"絞り込み4日以上: 表示{vis}行 最小{min(days)}")
    check("4日以上" in pg.inner_text("#r"), "#r に絞り込みの表示 " + pg.inner_text("#r"))
    hid = pg.eval_on_selector_all(".cr-block", "els=>els.filter(e=>e.hidden).length")
    check(hid > 0 and pg.locator(".cr-block:visible").count() + hid == 30, f"空になった表は隠れる（隠れた表 {hid}）")
    pg.select_option("#cr-min", "5")
    days5 = pg.eval_on_selector_all("tr[data-days]:not([hidden])", "els=>els.map(e=>+e.dataset.days)")
    check(min(days5) >= 5, "絞り込み5日以上")
    pg.select_option("#cr-min", "3")
    check(pg.locator("tr[data-days]:visible").count() == 216 and pg.inner_text("#r") == "", "3日以上で全行に戻る")
    ev = pg.evaluate("window.dataLayer.slice(window.__n)")
    runs_ev = [e for e in ev if e.get("event") == "tool_run"]
    check([e["value"] for e in runs_ev] == [4, 5, 3] and all(e["tool"] == "renkyu-calendar-by-year" and e["ok"] == 1 for e in runs_ev), f"tool_run イベント {runs_ev}")
    check(all({k for k in e if not k.startswith("gtm.")} <= {"event", "tool", "ok", "value", "page_path"} for e in runs_ev), "イベントに入力値・個人情報なし（固定キーのみ）")
    pg.click('nav[aria-label="年"] a[href="#y2030"]')
    ev = pg.evaluate("window.dataLayer.filter(e=>e.event==='nav_year')")
    check(ev and ev[-1]["year"] == "2030", f"nav_year {ev[-1:]}")
    check(pg.evaluate("location.hash") == "#y2030", "年ジャンプ #y2030")

    # 内部リンク
    hrefs = pg.eval_on_selector_all("a[href^='/']", "els=>els.map(e=>e.getAttribute('href'))")
    bad = []
    for h in sorted(set(hrefs)):
        path = h.split("#")[0]
        if path in ("/about.html", "/privacy.html", "/contact.html", "/"):
            continue
        if not (DIST / path.strip("/") / "index.html").exists() and not (DIST / path.strip("/")).exists():
            bad.append(h)
    check(not bad, f"内部リンク切れ0（dist の実在ディレクトリと照合）{sorted(set(hrefs))} 切れ={bad}")
    ctx.close()

    # --- 幅
    for w in (320, 390, 1280):
        ctx = b.new_context(viewport={"width": w, "height": 800})
        pg = ctx.new_page()
        pg.goto(URL, wait_until="networkidle")
        sw = pg.evaluate("document.documentElement.scrollWidth")
        check(sw <= w, f"{w}px: ページ全体が横にはみ出さない (scrollWidth={sw})")
        sc = pg.evaluate("""()=>{const t=[...document.querySelectorAll('.twrap')];
          return {n:t.length, over:t.filter(e=>e.scrollWidth>e.clientWidth+1).length, bad:t.filter(e=>getComputedStyle(e).overflowX!=='auto').length}}""")
        check(sc["bad"] == 0, f"{w}px: 表は .twrap（overflow-x:auto）内 {sc}")
        if w < 600:
            check(sc["over"] > 0, f"{w}px: 表が .twrap 内で横スクロールする")
        ctx.close()
    b.close()

print(f"\n{len(ok)} passed, {len(fails)} failed")
sys.exit(1 if fails else 0)
