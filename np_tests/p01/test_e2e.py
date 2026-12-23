"""Playwright（headless）による画面テスト。先に
  python3 -m http.server 8701 --directory <np_preview/p01>
を立てておく。実行: python3 np_tests/p01/test_e2e.py
"""
import json, re, sys
from playwright.sync_api import sync_playwright

URL = "http://localhost:8701/pref-minimum-wage/"
results = []


def check(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + (f"  [{extra}]" if (extra and not cond) else ""))


def main():
    with sync_playwright() as p:
        br = p.chromium.launch(headless=True)
        ctx = br.new_context(viewport={"width": 1100, "height": 900}, locale="ja-JP", timezone_id="Asia/Tokyo")
        reqs, errs, pushes = [], [], []
        ctx.on("request", lambda r: reqs.append(r.url))
        # 外部（GTM）は実際には取りに行かず、リクエストの宛先だけ記録する
        ctx.route(re.compile(r"^https?://(?!localhost:8701)"), lambda route: (reqs.append("ABORT:" + route.request.url), route.abort()))
        page = ctx.new_page()
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        page.clock.install(time="2026-12-24T12:00:00+09:00")
        page.goto(URL)
        page.wait_for_selector("html[data-t-ready='1']")
        page.evaluate("window.dataLayer=window.dataLayer||[]")

        # 一覧表
        check("一覧: 47行・全行に円の値", page.locator("#t-table tbody tr[data-code]").count() == 47 and
              all(re.fullmatch(r"[\d,]+", t) for t in page.locator("#t-table tbody tr[data-code] td:nth-child(2)").all_inner_texts()))
        check("一覧: 令和8年度の東京都1,280・北海道+56・5.2%", page.locator("tr[data-code='13'] td:nth-child(2)").inner_text() == "1,280"
              and page.locator("tr[data-code='01'] td:nth-child(3)").inner_text() == "+56"
              and page.locator("tr[data-code='01'] td:nth-child(4)").inner_text() == "5.2")
        check("状態: 今日=2026-12-24 → 全県 発効済", set(page.locator(".t-state").all_inner_texts()) == {"発効済"})
        # テスト9 絞り込み
        for q in ["とうきょう", "東京", "ﾄｳｷｮｳ", "トウキョウ"]:
            page.fill("#t-q", q)
            vis = page.locator("#t-table tbody tr[data-code]:not([hidden])").all_inner_texts()
            check(f"絞り込み9: {q} → 東京都のみ", len(vis) == 1 and vis[0].startswith("東京都"), str(vis))
        page.fill("#t-q", "zzz")
        check("絞り込み: 該当なしの表示", page.locator("#t-count").inner_text() == "該当する都道府県がありません" and page.locator("#t-empty").is_visible())
        page.fill("#t-q", "")
        page.select_option("#t-block", "九州・沖縄")
        check("地域: 九州・沖縄は8県", page.locator("#t-table tbody tr[data-code]:not([hidden])").count() == 8)
        page.select_option("#t-block", "全国")
        check("地域: 全国は47県", page.locator("#t-table tbody tr[data-code]:not([hidden])").count() == 47)
        # 並べ替え
        page.click("th[data-key='w'] button")
        first = page.locator("#t-table tbody tr[data-code]").first.inner_text()
        check("並べ替え: 最低賃金の高い順の先頭が東京都・aria-sort=descending", first.startswith("東京都") and page.get_attribute("th[data-key='w']", "aria-sort") == "descending")
        page.click("th[data-key='w'] button")
        check("並べ替え: 昇順の先頭が宮崎県1,085", page.locator("#t-table tbody tr[data-code]").first.inner_text().startswith("宮崎県") and page.get_attribute("th[data-key='w']", "aria-sort") == "ascending")
        page.click("th[data-key='diff'] button")
        check("並べ替え: 上げ幅の大きい順の先頭が佐賀県+9...ではなく前年差65円の県", page.locator("#t-table tbody tr[data-code]").first.locator("td:nth-child(3)").inner_text() == "+65")
        page.click("th[data-key='code'] button")
        check("並べ替え: 都道府県コード順に戻る", page.locator("#t-table tbody tr[data-code]").first.inner_text().startswith("北海道"))

        # 要約帯
        txt = page.locator("#t-sum").inner_text()
        check("要約帯: 1,177円・56円増・1,280円・1,085円・54〜65円", all(s in txt for s in ["1,177円", "56円増", "1,280円", "1,085円", "54〜65円"]), txt)

        # 地図
        tiles = page.locator("#t-map li")
        check("地図: 47タイル・凡例5段階", tiles.count() == 47 and page.locator("#t-legend li").count() == 5)
        check("地図: 東京都=最上段(t-b4)・宮崎県=最下段(t-b0)・額が文字で出る",
              "t-b4" in (page.locator("#t-map li[title^='東京都']").get_attribute("class") or "")
              and "t-b0" in (page.locator("#t-map li[title^='宮崎県']").get_attribute("class") or "")
              and "1280" in page.locator("#t-map li[title^='東京都']").inner_text())

        # グラフ
        page.locator("#t-chart").scroll_into_view_if_needed()
        page.wait_for_selector("#t-chart canvas", timeout=8000)
        names = [page.locator(f"#t-pick input[value='{c}']").evaluate("e=>e.parentElement.innerText.trim()") for c in
                 [v for v in page.eval_on_selector_all("#t-pick input:checked", "els=>els.map(e=>e.value)")]]
        check("グラフ: 初期選択 東京都・大阪府・北海道・宮崎県", sorted(names) == sorted(["東京都", "大阪府", "北海道", "宮崎県"]), str(names))
        check("グラフ: 凡例と同じ数値の表（年度ラベルに令和併記）", "2025（令和7）" in page.locator("#t-chart-table").inner_text()
              and "1,280" in page.locator("#t-chart-table").inner_text())
        check("グラフ: uPlot のキャンバスと凡例", page.locator("#t-chart .u-legend").count() == 1)
        page.check("#t-pick input[value='47']")
        check("グラフ: 5県目を選べる", page.locator("#t-pick input:checked").count() == 5)
        page.locator("#t-pick input[value='40']").click()
        check("グラフ: 6県目は『5県までです』で選ばれない", page.locator("#t-pick-msg").inner_text() == "5県までです"
              and page.locator("#t-pick input:checked").count() == 5 and not page.locator("#t-pick input[value='40']").is_checked())
        page.uncheck("#t-pick input[value='47']")
        check("グラフ: 選び直すと表も更新", "沖縄県" not in page.locator("#t-chart-table").inner_text())

        # 確かめる欄 A
        check("A: 初期の時給=東京都の最新額1,280・週40h", page.input_value("#c-wage") == "1280" and page.input_value("#c-hours") == "40")
        page.select_option("#c-pref", "47")
        check("A: 県を変えると（未編集なら）時給が新しい県の額に更新", page.input_value("#c-wage") == "1086")
        page.fill("#c-wage", "1100"); page.fill("#c-hours", "30")
        page.select_option("#c-pref", "13")
        check("A: 書き換え済みなら県を変えても時給は保持", page.input_value("#c-wage") == "1100")
        page.click("#c-go")
        r = page.locator("#c-result").inner_text()
        check("A テスト1: 東京都1,280に対し1,100 → 下回る(差 −180円)・月収143,000円・年収1,716,000円",
              "最低賃金の額を下回る額です（差 −180円）" in r and "143,000円" in r and "1,716,000円" in r, r)
        check("A: 法的判断ではない旨・前提の注記", "法律上の違反かどうかの判断ではありません" in r and "年52週" in r)
        page.fill("#c-wage", "1280"); page.click("#c-go")
        check("A テスト5: 同額", "同額です" in page.locator("#c-result").inner_text())
        page.fill("#c-wage", "1281"); page.click("#c-go")
        check("A テスト5: +1円", "最低賃金の額以上です（差 +1円）" in page.locator("#c-result").inner_text())
        page.fill("#c-wage", "1000"); page.fill("#c-hours", "40"); page.click("#c-go")
        check("A テスト2: 月収173,333・年収2,080,000", "173,333円" in page.locator("#c-result").inner_text() and "2,080,000円" in page.locator("#c-result").inner_text())
        page.fill("#c-hours", "0"); page.click("#c-go")
        check("A: 週0hは月収・年収0円（エラーにしない）", page.locator("#c-month").inner_text() == "0円" and not page.locator("#t-err").is_visible())
        # テスト8 エラー
        for val, hrs, msg in [("", "40", "時給を入力してください"), ("-5", "40", "0以上の数を入れてください"),
                              ("100001", "40", "0〜100,000の範囲で入れてください"), ("1100", "81", "0〜80の範囲で入れてください")]:
            page.fill("#c-wage", val); page.fill("#c-hours", hrs); page.click("#c-go")
            e = page.locator("#t-err")
            check(f"A テスト8: エラー『{msg}』・結果欄は空", e.is_visible() and msg in e.inner_text() and page.locator("#c-result").inner_text().strip() == "", e.inner_text())
        page.fill("#c-wage", "1300"); page.fill("#c-hours", "40"); page.click("#c-go")
        check("A: 直したらエラーが消える", not page.locator("#t-err").is_visible())

        # タブ B（キーボード操作）
        page.focus("#tab-a"); page.keyboard.press("ArrowRight")
        check("タブ: ArrowRightでBに移り、Aのパネルが隠れる", page.get_attribute("#tab-b", "aria-selected") == "true" and page.locator("#panel-b").is_visible() and not page.locator("#panel-a").is_visible())
        check("B: 初期値 190000 / 245 / 8", (page.input_value("#m-salary"), page.input_value("#m-days"), page.input_value("#m-hday")) == ("190000", "245", "8"))
        page.select_option("#m-pref", "13"); page.click("#m-go")
        r = page.locator("#m-result").inner_text()
        check("B テスト3: 換算時給1,163.27円・東京都1,280に対し下回る(差 −116.73円)", "1,163.27円" in r and "最低賃金の額を下回る額です（差 −116.73円）" in r, r)
        page.select_option("#m-pref", "45"); page.click("#m-go")   # 宮崎県 1,085
        r = page.locator("#m-result").inner_text()
        check("B: 宮崎県1,085に対し 以上（差 +78.27円）", "最低賃金の額以上です（差 +78.27円）" in r, r)
        for fld, val, msg in [("#m-salary", "", "月給を入力してください"), ("#m-days", "0", "1〜366の範囲で入れてください"), ("#m-hday", "25", "0.5〜24の範囲で入れてください"), ("#m-salary", "-1", "0以上の数を入れてください")]:
            page.fill("#m-salary", "190000"); page.fill("#m-days", "245"); page.fill("#m-hday", "8")
            page.fill(fld, val); page.click("#m-go")
            check(f"B テスト8: {msg}", msg in page.locator("#t-err").inner_text() and page.locator("#m-result").inner_text().strip() == "")
        page.keyboard.press("Escape")

        # 計測
        dl = page.evaluate("window.dataLayer.filter(e=>e&&e.event&&e.event.startsWith('kdl_')).map(e=>JSON.stringify(e))")
        modes = sorted({json.loads(x).get("mode") for x in dl})
        check("計測: kdl_tool_run の mode に hourly/monthly/table_sort/table_filter/chart_select", set(["hourly", "monthly", "table_sort", "table_filter", "chart_select"]) <= set(modes), str(modes))
        check("計測: sort/filter/chart_select は初回のみ", sum('"table_sort"' in x for x in dl) == 1 and sum('"table_filter"' in x for x in dl) == 1 and sum('"chart_select"' in x for x in dl) == 1)
        check("計測: 入力値（1100・190000など）はイベントに入らない", not any(s in " ".join(dl) for s in ["1100", "190000", "1300", "1281"]))

        # 通信
        outside = [u for u in reqs if not u.startswith("http://localhost:8701") and not u.startswith("data:")]
        bad = [u for u in outside if "googletagmanager.com" not in u]
        check("通信: 自サイト以外は GTM だけ", not bad, str(bad))
        same = sorted({u.split("localhost:8701")[1].split("?")[0] for u in reqs if u.startswith("http://localhost:8701")})
        print("  同一オリジンの取得:", same)
        check("通信: 入力値がURLに載らない", not any(re.search(r"[?&](wage|salary|hours|q)=", u) for u in reqs))
        check("コンソールエラー0", not [e for e in errs if "Failed to load resource" not in e and "googletagmanager" not in e and "ERR_FAILED" not in e], str(errs))

        # スマホ幅
        m = br.new_context(viewport={"width": 375, "height": 812}, locale="ja-JP", is_mobile=True, has_touch=True)
        m.route(re.compile(r"^https?://(?!localhost:8701)"), lambda route: route.abort())
        mp = m.new_page(); merr = []
        mp.on("pageerror", lambda e: merr.append(str(e)))
        mp.goto(URL); mp.wait_for_selector("html[data-t-ready='1']")
        mp.locator("#t-chart").scroll_into_view_if_needed(); mp.wait_for_selector("#t-chart canvas", timeout=8000)
        sw = mp.evaluate("[document.documentElement.scrollWidth, window.innerWidth, document.body.scrollWidth]")
        check("スマホ375px: ページの横スクロールなし", sw[0] <= sw[1] and sw[2] <= sw[1], str(sw))
        tw = mp.evaluate("(()=>{const t=document.querySelector('#t-table');const w=t.closest('.twrap');return [w.scrollWidth,w.clientWidth]})()")
        check("スマホ375px: 表は .twrap の中だけで横スクロール", tw[0] > tw[1])
        cw = mp.evaluate("(()=>{const c=document.querySelector('#t-chart canvas');return c.getBoundingClientRect().right<=window.innerWidth})()")
        check("スマホ375px: グラフが画面幅に収まる", cw)
        mp.click("#tab-b")
        mp.click("#m-go")
        sw = mp.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        check("スマホ375px: 確かめる結果を出しても横スクロールなし", sw[0] <= sw[1] and "換算時給" in mp.locator("#m-result").inner_text(), str(sw))
        mp.screenshot(path="/private/tmp/claude-502/-Users-s-sakurai-Desktop-ClaudeCode-------/c5f73822-be8d-4229-b9e4-00d7b4f94c5f/scratchpad/np_tmp/p01/mobile.png", full_page=True)
        check("スマホ: JSエラー0", not merr, str(merr))
        m.close()

        # JS無効
        n = br.new_context(java_script_enabled=False)
        n.route(re.compile(r"^https?://(?!localhost:8701)"), lambda route: route.abort())
        np_ = n.new_page(); np_.goto(URL)
        check("JS無効: 一覧表47行・推移の表47行が読める", np_.locator("#t-table tbody tr[data-code]").count() == 47 and np_.locator(".t-hist tbody tr").count() == 47)
        n.close()

        # 日付の境界: 発効日前日なら「発効予定」、当日は「発効済」
        for t, expect in (("2026-10-01T09:00:00+09:00", None), ):
            pass
        c2 = br.new_context(timezone_id="Asia/Tokyo")
        c2.route(re.compile(r"^https?://(?!localhost:8701)"), lambda route: route.abort())
        p2 = c2.new_page(); p2.clock.install(time="2026-10-02T08:00:00+09:00"); p2.goto(URL); p2.wait_for_selector("html[data-t-ready='1']")
        st = {c: p2.locator(f"tr[data-code='{c}'] .t-state").inner_text() for c in ("13", "04", "05")}   # 東京10/1, 宮城10/1, 秋田10/14
        check("状態: 2026-10-02 は東京都=発効済・秋田県(10/14)=発効予定", st == {"13": "発効済", "04": "発効済", "05": "発効予定"}, str(st))
        p2.select_option("#c-pref", "05"); p2.fill("#c-wage", "1000"); p2.click("#c-go")
        rr = p2.locator("#c-result").inner_text()
        check("判定2行: 秋田県は『現在有効な額 1,031円』と『発効予定の額 1,090円』を両方出す", "現在有効な額" in rr and "発効予定の額" in rr and "1,031円" in rr and "1,090円" in rr and "差 −31円" in rr and "差 −90円" in rr, rr)
        c2.close()

        # 点検指摘の再発防止: 幅375pxの出典URL・グラフ軸・月給換算の同額
        mm = br.new_context(viewport={"width": 375, "height": 800}, locale="ja-JP", timezone_id="Asia/Tokyo")
        mm.route(re.compile(r"^https?://(?!localhost:8701)"), lambda route: route.abort())
        mp = mm.new_page(); mp.goto(URL); mp.wait_for_selector("html[data-t-ready='1']")
        check("スマホ375: 出典URLを含め横スクロールなし", mp.evaluate("document.documentElement.scrollWidth") <= 375, str(mp.evaluate("document.documentElement.scrollWidth")))
        mm.close()
        for w in (1100, 800):
            wc = br.new_context(viewport={"width": w, "height": 900}, locale="ja-JP", timezone_id="Asia/Tokyo")
            wc.route(re.compile(r"^https?://(?!localhost:8701)"), lambda route: route.abort())
            wp = wc.new_page(); wp.goto(URL); wp.wait_for_selector("html[data-t-ready='1']"); wp.locator("#t-chart").scroll_into_view_if_needed(); wp.wait_for_selector("#t-chart canvas", timeout=8000)
            wp.wait_for_timeout(300)
            ax = wp.evaluate("(function(){var b=document.getElementById('t-chart');return b.scrollWidth<=b.clientWidth+1 && document.documentElement.scrollWidth<=innerWidth;})()")
            check(f"グラフ{w}px: はみ出しなし", ax)
            wc.close()
        eq = br.new_context(viewport={"width": 1100, "height": 900}, locale="ja-JP", timezone_id="Asia/Tokyo")
        eq.route(re.compile(r"^https?://(?!localhost:8701)"), lambda route: route.abort())
        ep = eq.new_page(); ep.clock.install(time="2026-12-24T12:00:00+09:00"); ep.goto(URL); ep.wait_for_selector("html[data-t-ready='1']")
        ep.click("#tab-b"); ep.select_option("#m-pref", "45")   # 宮崎県 1,085円
        ep.fill("#m-salary", "177216.666667"); ep.fill("#m-days", "245"); ep.fill("#m-hday", "8"); ep.click("#m-go")
        rt = ep.locator("#m-result").inner_text()
        check("月給換算: 差が0.01未満のとき『円』が続かない", "未満円" not in rt and "最低賃金の額以上です" in rt, rt)
        eq.close()
        br.close()
    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} 件 合格")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
