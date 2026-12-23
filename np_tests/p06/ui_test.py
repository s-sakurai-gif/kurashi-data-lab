"""Playwright(headless)でのUI検査。事前に np_preview/p06 を http.server(8706) で配信しておく。
統合後の見え方（関連ツール・離脱ポップアップ）は、SEO_PAGES に仮登録して _integrated/ に別出力して確かめる。"""
import json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import build  # noqa
import np_pages.p06_fiber_internet_cancel_cost as M
from playwright.sync_api import sync_playwright

PREV = pathlib.Path(sys.argv[1])
BASE = "http://127.0.0.1:8706"
SLUG = M.SLUG
RELATED = ["payback-period", "moving-calc", "tax-discount", "electricity-cost", "commuter-pass"]

# 統合後の出力
build.SEO_PAGES[SLUG] = {"title": None, "desc": M.DESC, "h1": None, "hub": "living", "related": RELATED}
sites, _ = M.register(build._CTX)
pages = sites[0]["build"](sites[0])
idir = PREV / "_integrated" / SLUG
idir.mkdir(parents=True, exist_ok=True)
for k, v in pages.items():
    (idir / k).write_text(v, encoding="utf-8")

CASES = [
    (1, dict(curFee=5500, ctorTotal=26400, ctorN=24, ctorPaid=12, penalty=4000, freeFrom=6, newFee=4400, initCost=3300, newCtor=0, cashback=30000, cbMonth=1, horizon=36),
     {0: 148900, 5: 148900, 6: 144900, 12: 144900, 13: 146000}, "最も負担が小さいのは「6か月後に乗り換え」：総支出 144,900円（乗り換えない場合より 53,100円 少ない）", "6〜12か月後は同額"),
    (2, dict(curFee=6000, ctorTotal=0, ctorN=0, ctorPaid=0, penalty=0, freeFrom=0, newFee=4000, initCost=3000, newCtor=0, cashback=0, cbMonth=1, horizon=24),
     {0: 99000, 10: 119000}, "最も負担が小さいのは「0か月後に乗り換え」：総支出 99,000円（乗り換えない場合より 45,000円 少ない）", ""),
    (3, dict(curFee=4000, ctorTotal=0, ctorN=0, ctorPaid=0, penalty=0, freeFrom=0, newFee=5000, initCost=0, newCtor=0, cashback=0, cbMonth=1, horizon=12),
     {11: 49000}, "この条件では乗り換えない方が 1,000円 安くなります", ""),
    (4, dict(curFee=5000, ctorTotal=0, ctorN=0, ctorPaid=0, penalty=0, freeFrom=0, newFee=5000, initCost=3000, newCtor=0, cashback=40000, cbMonth=1, horizon=24),
     {0: 83000, 23: 83000}, "最も負担が小さいのは「0か月後に乗り換え」：総支出 83,000円（乗り換えない場合より 37,000円 少ない）", "0〜23か月後は同額"),
    (5, dict(curFee=6000, ctorTotal=0, ctorN=0, ctorPaid=0, penalty=10000, freeFrom=12, newFee=4000, initCost=0, newCtor=0, cashback=0, cbMonth=1, horizon=24),
     {0: 106000, 11: 128000, 12: 120000}, "最も負担が小さいのは「0か月後に乗り換え」：総支出 106,000円（乗り換えない場合より 38,000円 少ない）", ""),
    (7, dict(curFee=5000, ctorTotal=0, ctorN=0, ctorPaid=0, penalty=0, freeFrom=0, newFee=5000, initCost=0, newCtor=0, cashback=40000, cbMonth=30, horizon=24),
     {0: 120000, 23: 120000}, "この条件では乗り換えても総支出は変わりません", ""),
]
results, fails = [], []
def check(name, ok, info=""):
    results.append(name)
    if not ok:
        fails.append(f"{name} {info}")

def fill(page, vals):
    for k, v in vals.items():
        if k == "horizon":
            page.select_option("#horizon", str(v))
        else:
            page.fill("#" + k, str(v))

SENT = "SENTINEL_9f3a71"
with sync_playwright() as pw:
    br = pw.chromium.launch(headless=True)
    ctx = br.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
    page = ctx.new_page()
    reqs, cons = [], []
    page.on("request", lambda r: reqs.append((r.url, r.method, r.post_data or "", json.dumps(r.headers))))
    page.on("console", lambda m: cons.append((m.type, m.text)) if m.type in ("error", "warning") else None)
    page.on("pageerror", lambda e: cons.append(("pageerror", str(e))))
    url = f"{BASE}/{SLUG}/"
    page.goto(url, wait_until="load")
    page.evaluate("window.dataLayer=window.dataLayer||[]")

    # 初期値でそのまま計算（テスト1）
    for no, vals, pts, head, rng in CASES:
        page.goto(url, wait_until="load")
        fill(page, vals)
        page.click("#run")
        txt = page.inner_text("#r .result")
        check(f"case{no} 見出し", txt == head, txt)
        full = page.inner_text("#r")
        if rng:
            check(f"case{no} 同額範囲", rng in full, full[:200])
        else:
            check(f"case{no} 同額範囲なし", "か月後は同額" not in full)
        page.evaluate("document.getElementById('allrows').open=true")
        rows = page.eval_on_selector_all("#allrows table tr", "e=>e.map(r=>[...r.cells].map(c=>c.innerText))")
        for t, val in pts.items():
            cell = rows[t + 1][1]
            check(f"case{no} Sw({t})", cell == f"{val:,}円", cell)
        # スライダー初期位置は最小の月
        sel = int(page.input_value("#tSel"))
        mn = min(range(len(rows) - 1), key=lambda i: (int(rows[i + 1][1].replace(",", "").replace("円", "")), i))
        check(f"case{no} スライダー初期=最小の月", sel == mn, f"{sel} {mn}")
    # 内訳表（テスト1・t=13）
    page.goto(url, wait_until="load"); page.click("#run")
    page.evaluate("(()=>{const s=document.getElementById('tSel');s.value=13;s.dispatchEvent(new Event('input'))})()")
    bd = page.inner_text("#bd")
    check("内訳 t=13 合計", "146,000円" in bd and "工事費の残り\t0円" in bd.replace("  ", "\t") or "146,000円" in bd, bd)
    check("内訳 還元", "−30,000円" in bd, bd)
    # 初期値で計算するとテスト1と同じ、グラフ
    cw = page.evaluate("(()=>{const c=document.getElementById('chart');return [c.width,c.height,c.getBoundingClientRect().width]})()")
    check("canvas 描画サイズ", cw[0] > 0 and cw[1] > 0 and abs(cw[2] - (cw[0] / (page.evaluate('window.devicePixelRatio')))) < 2, str(cw))
    px = page.evaluate("(()=>{const c=document.getElementById('chart');const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<d.length;i+=4)if(d[i]>0&&(d[i-3]<200||d[i-2]<200))n++;return n})()")
    check("canvas に線が描かれている", px > 500, str(px))

    # テスト8: k>N
    page.goto(url, wait_until="load")
    page.fill("#ctorPaid", "25"); page.click("#run")
    check("case8 エラー文", page.inner_text("#err-ctorPaid") == "支払い済みの回数は分割回数以下にしてください")
    check("case8 計算しない", page.inner_text("#r").strip() == "")
    check("case8 フォーカス", page.evaluate("document.activeElement.id") == "ctorPaid")
    # テスト9: カンマ・全角
    for s in ("5,500", "５，５００"):
        page.goto(url, wait_until="load")
        page.fill("#curFee", s); page.click("#run")
        check(f"case9 {s}", page.inner_text("#err-curFee") == "" and page.inner_text("#r .result") != "")
    # 例外
    page.goto(url, wait_until="load")
    page.fill("#newFee", ""); page.click("#run")
    check("空欄", page.inner_text("#err-newFee") == "この欄に数字を入れてください")
    for s in ("-3", "1.5", "1e3", "abc"):
        page.fill("#newFee", s); page.click("#run")
        check(f"整数以外 {s}", page.inner_text("#err-newFee") == "0以上の整数で入力してください", page.inner_text("#err-newFee"))
    page.fill("#newFee", "100001"); page.click("#run")
    check("範囲外", "範囲" in page.inner_text("#err-newFee"))
    page.fill("#newFee", "0"); page.click("#run")
    check("新月額0の注意", "新しい月額が0円です。入力を確認してください" in page.inner_text("#r"))
    # リセット
    page.fill("#curFee", "1"); page.click("#reset")
    check("リセット", page.input_value("#curFee") == "5500" and page.inner_text("#r").strip() == "")

    # CSV
    page.goto(url, wait_until="load"); page.click("#run")
    page.evaluate("document.getElementById('allrows').open=true")
    with page.expect_download() as dl:
        page.click("#csvBtn")
    p = dl.value.path()
    raw = pathlib.Path(p).read_bytes()
    check("CSV BOM", raw[:3] == b"\xef\xbb\xbf")
    check("CSV CRLF/列", raw.decode("utf-8-sig").split("\r\n")[0] == "解約月(t),総支出,乗り換えない場合との差" and b"\r\n" in raw and raw.count(b"\n") == raw.count(b"\r\n"))
    check("CSV 行数", len(raw.decode("utf-8-sig").strip().split("\r\n")) == 37)
    check("CSV 1行目", raw.decode("utf-8-sig").split("\r\n")[1] == "0,148900,49100")
    ev = page.evaluate("window.dataLayer.filter(e=>e.event&&e.event.startsWith('tool_')||e.event==='affiliate_click')")
    names = [e["event"] for e in ev]
    check("計測 tool_run/tool_export", "tool_run" in names and "tool_export" in names, str(names))
    check("計測 値の中身", all({k for k in e if not k.startswith("gtm.")} <= {"event", "tool", "ok", "kind", "code", "slot"} for e in ev), str(ev))
    page.goto(url, wait_until="load"); page.fill("#curFee", "x"); page.click("#run")
    ev = page.evaluate("window.dataLayer.filter(e=>e.event==='tool_error'||e.event==='tool_run')")
    check("計測 入力エラーは tool_error code=input のみ", [(e["event"], e.get("code")) for e in ev] == [("tool_error", "input")], str(ev))

    # 外部送信の検査（合言葉を入れて実行）
    page.goto(url, wait_until="load")
    n0 = len(reqs)
    page.fill("#curFee", SENT); page.click("#run")
    page.fill("#curFee", "5500"); page.click("#run")
    allowed = ("127.0.0.1", "www.googletagmanager.com", "www.google-analytics.com")
    bad = [r for r in reqs if not any(h in r[0] for h in allowed) and not r[0].startswith("data:")]
    check("許可ホスト以外への通信なし", not bad, str([b[0] for b in bad]))
    leak = [r[0] for r in reqs if SENT in r[0] or SENT in r[2] or SENT in r[3]]
    check("合言葉が通信に含まれない", not leak, str(leak))
    # 画面の入力値を残したままGTM通信が増えていないか（入力操作後の新規通信）
    after = [r[0] for r in reqs[n0:] if "127.0.0.1" not in r[0]]
    check("入力操作後に外部通信が増えない", not [a for a in after if "collect" in a or "g/collect" in a], str(after))

    # 幅ごとの横スクロール・Canvas再描画
    for w in (320, 375, 390, 1280):
        page.set_viewport_size({"width": w, "height": 800})
        page.goto(url, wait_until="load"); page.click("#run")
        page.evaluate("document.getElementById('allrows').open=true")
        page.wait_for_timeout(150)
        sw = page.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
        check(f"横スクロールなし {w}px", sw[0] <= sw[1], str(sw))
        cw = page.evaluate("(()=>{const c=document.getElementById('chart');const r=c.getBoundingClientRect();return [r.width,r.height,c.parentNode.clientWidth]})()")
        check(f"canvas が親幅に収まる {w}px", cw[0] <= cw[2] + 1 and cw[1] > 100, str(cw))
    # リサイズ後の再描画
    page.set_viewport_size({"width": 1280, "height": 800})
    page.goto(url, wait_until="load"); page.click("#run")
    a = page.evaluate("document.getElementById('chart').width")
    page.set_viewport_size({"width": 390, "height": 800}); page.wait_for_timeout(300)
    b = page.evaluate("document.getElementById('chart').width")
    px = page.evaluate("(()=>{const c=document.getElementById('chart');const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<d.length;i+=4)if(d[i]>0)n++;return n})()")
    check("リサイズでcanvas幅が変わり再描画される", b < a and px > 500, f"{a}->{b} px={px}")
    # Canvas非対応
    ctx2 = br.new_context(viewport={"width": 1280, "height": 800})
    p2 = ctx2.new_page(); c2 = []
    p2.add_init_script("HTMLCanvasElement.prototype.getContext=function(){return null}")
    p2.on("pageerror", lambda e: c2.append(str(e)))
    p2.goto(url, wait_until="load"); p2.click("#run")
    check("canvas無しでも表が出る", p2.inner_text("#r .result") != "" and p2.is_visible("#chart") is False and not c2, str(c2))
    p2.evaluate("document.getElementById('allrows').open=true")
    check("canvas無し 全表", p2.locator("#allrows table tr").count() == 37)

    # 本文字数・メタ
    page.goto(url, wait_until="load")
    n = page.evaluate("document.querySelector('article').innerText.length")
    check("article 可視テキスト>=1500", n >= 1500, str(n))
    meta = page.evaluate("[document.title, document.querySelector('meta[name=description]').content, document.querySelectorAll('h1').length]")
    check("title<=60", len(meta[0]) <= 60); check("description 80-120", 80 <= len(meta[1]) <= 120, str(len(meta[1]))); check("h1 1個", meta[2] == 1)
    ld = page.evaluate("[...document.querySelectorAll('script[type=\"application/ld+json\"]')].map(s=>s.textContent)")
    types = []
    for t in ld:
        j = json.loads(t)
        for x in (j["@graph"] if "@graph" in j else [j]):
            types.append(x["@type"])
            if x["@type"] == "FAQPage":
                check("FAQ 5問", len(x["mainEntity"]) == 5)
    check("JSON-LD types", {"WebApplication", "FAQPage", "BreadcrumbList"} <= set(types), str(types))
    # 補助ファイル
    for f in ("calc.js", "app.js"):  # about/privacy/llms.txt は build.write_site が出す（ここでは作らない）
        r = page.request.get(f"{BASE}/{SLUG}/{f}")
        check(f"{f} 200", r.status == 200, str(r.status))

    # 統合後（関連ツール・離脱ポップアップ）
    iurl = f"{BASE}/_integrated/{SLUG}/"
    page.set_viewport_size({"width": 1280, "height": 800})
    page.goto(iurl + "?pop=1", wait_until="load")
    html = page.content()
    links = page.eval_on_selector_all("article ul li a[href^='/']", "e=>e.map(a=>a.getAttribute('href'))")
    check("あわせて使うツール 5本", links == [f"/{r}/" for r in RELATED], str(links))
    pl = page.eval_on_selector_all(".kdl-pop-list a", "e=>e.map(a=>a.getAttribute('href'))")
    check("ポップアップ3本", pl == ["/payback-period/", "/moving-calc/", "/tax-discount/"], str(pl))
    check("ポップアップ表示", page.is_visible("#kdl-pop"))
    dist = ROOT / "dist"
    for r in RELATED + ["wage-convert"]:
        check(f"内部リンク先が実在 {r}", (dist / r / "index.html").exists())
    check("統合後のコンソールエラー無し", not [c for c in cons if c[0] in ("error", "pageerror")], str(cons))
    br.close()

print(f"検査 {len(results)} 件 / 失敗 {len(fails)} 件")
for f in fails:
    print(" -", f)
print("コンソール:", cons)
sys.exit(1 if fails else 0)
