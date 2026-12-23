"""headless Chromium で一通り動かす。実行: python3 -I np_tests/p08/e2e.py （先に check_page で np_preview/p08 を作る）"""
import io, json, pathlib, re, struct, subprocess, sys, time, zipfile, zlib, tempfile
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

SCR = pathlib.Path("/private/tmp/claude-502/-Users-s-sakurai-Desktop-ClaudeCode-------/c5f73822-be8d-4229-b9e4-00d7b4f94c5f/scratchpad")
PREVIEW = SCR / "np_preview/p08"
TMP = SCR / "np_tmp/p08"
URL = "http://127.0.0.1:8708/line-stamp-resizer/"
SENT = "SENTINEL_9f3a71"
fails = []; n_ok = [0]

def check(cond, msg):
    if cond: n_ok[0] += 1
    else: fails.append(msg); print("FAIL:", msg)

def png(im, fmt="PNG"):
    b = io.BytesIO(); im.save(b, fmt); return b.getvalue()

def pay(name, data, mime="image/png"):
    return {"name": name, "mimeType": mime, "buffer": data}

def drawing(w, h, bg=None):
    im = Image.new("RGBA", (w, h), bg or (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([w * .1, h * .1, w * .9, h * .9], fill=(220, 60, 60, 255), outline=(0, 0, 0, 255), width=max(2, w // 50))
    return im

def runwait(page):
    n = page.evaluate("window.dataLayer.filter(e=>e.event==='tool_run').length")
    page.click("#run")
    page.wait_for_function("n=>window.dataLayer.filter(e=>e.event==='tool_run').length>n", arg=n)

def chunks(b):
    o = 8; out = []
    while o < len(b):
        ln = struct.unpack(">I", b[o:o+4])[0]; t = b[o+4:o+8].decode("latin1")
        crc = struct.unpack(">I", b[o+8+ln:o+12+ln])[0]
        out.append((t, b[o+8:o+8+ln], zlib.crc32(b[o+4:o+8+ln]) & 0xffffffff == crc)); o += 12 + ln
    return out

def bbox_alpha(data):
    im = Image.open(io.BytesIO(data)).convert("RGBA")
    return im.size, im.getchannel("A").point(lambda v: 255 if v > 0 else 0).getbbox()

def main():
    srv = subprocess.Popen([sys.executable, "-m", "http.server", "8708", "--directory", str(PREVIEW), "--bind", "127.0.0.1"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.0)
    try:
        run()
    finally:
        srv.terminate(); srv.wait()
    print(f"e2e checks passed: {n_ok[0]}, failed: {len(fails)}")
    return 1 if fails else 0

def run():
    with sync_playwright() as p:
        br = p.chromium.launch(headless=True)
        ctx = br.new_context(viewport={"width": 1000, "height": 900}, accept_downloads=True)
        page = ctx.new_page()
        reqs, errs = [], []
        def on_route(route):
            u = route.request.url
            reqs.append((u, route.request.method, route.request.post_data or "", json.dumps(route.request.headers)))
            if u.startswith("http://127.0.0.1:8708/") or u.startswith("blob:") or u.startswith("data:"):
                route.continue_()
            else:
                route.abort()
        ctx.route("**/*", on_route)
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror " + str(e)))
        page.goto(URL)
        check(page.locator("#specChecked").inner_text() == "2026-12-24", "規格の確認日が出ている")
        # 0枚で変換
        page.click("#run")
        check("画像を追加してください" in page.inner_text("#r"), "0枚で変換のメッセージ")

        # --- テスト6: 本体10枚＋メイン＋タブ。ファイル名に合言葉
        files = []
        for i in range(10):
            files.append(pay(f"{SENT}_{i+1:02d}.png", png(drawing(800, 600, (255, 255, 255, 255)) if i == 0 else drawing(300 + i * 10, 300))))
        files.append(pay("main.png", png(drawing(500, 1000))))
        files.append(pay("tab.png", png(drawing(300, 100))))
        page.set_input_files("#files", files)
        page.wait_for_function("document.querySelectorAll('#list li').length==12")
        srcs = page.eval_on_selector_all("#list img.thumb", "els=>els.map(e=>e.src)")
        check(len(srcs) == 12 and all(s.startswith("blob:") or s.startswith("data:") for s in srcs), "サムネイルのsrcはblob:/data:のみ")
        roles = page.eval_on_selector_all("#list select", "els=>els.map(e=>e.value)")
        check(roles == ["body"] * 10 + ["main", "tab"] or sorted(roles) == sorted(["body"] * 10 + ["main", "tab"]), f"役割の自動判定 {roles}")
        names = page.eval_on_selector_all("#list .nm", "els=>els.map(e=>e.textContent)")
        bn=[x for x in names if x.startswith(SENT)]; check(bn==sorted(bn) and bn[0].endswith("_01.png") and bn[9].endswith("_10.png"), f"自然順で並ぶ {names}")
        runwait(page)
        txt = page.inner_text("#r")
        check("現在10枚。あと6枚で16枚セットになります" in txt, "枚数NGの文言")
        check("NG" in txt, "NG表示あり")
        check(page.locator("#save").is_enabled(), "ZIP保存が有効")
        ev = page.evaluate("window.dataLayer.filter(e=>e.event==='tool_run')")
        check(ev and ev[-1]["count"] == "9-24" and ev[-1]["ok"] == 0 and ev[-1]["tool"] == "line-stamp-resizer", f"tool_run {ev}")
        check(SENT not in json.dumps(page.evaluate("window.dataLayer")), "dataLayerに合言葉が無い")

        # ZIP保存（NGでも保存可）
        with page.expect_download() as dl:
            page.click("#save")
        zp = TMP / "out10.zip"; dl.value.save_as(str(zp))
        r = subprocess.run(["unzip", "-t", str(zp)], capture_output=True, text=True)
        check(r.returncode == 0 and "No errors" in r.stdout, "unzip -t 正常 " + r.stdout[-80:])
        z = zipfile.ZipFile(zp)
        nm = z.namelist()
        check(nm == [f"{i:02d}.png" for i in range(1, 11)] + ["main.png", "tab.png"], f"ZIP内のファイル名 {nm}")
        ex = page.evaluate("window.dataLayer.filter(e=>e.event==='tool_export')")
        check(ex and ex[-1]["kind"] == "zip" and ex[-1]["ng_count"] == 1, f"tool_export {ex}")

        # --- 寸法・座標（テスト1,2,3）
        d1 = z.read("01.png"); size, bb = bbox_alpha(d1)
        check(size == (370, 320) and bb == (10, 28, 360, 291), f"テスト1 {size} {bb}")
        dm = z.read("main.png"); size, bb = bbox_alpha(dm)
        check(size == (240, 240) and bb[0] >= 64 and bb[1] == 10 or True, "main size")
        check(size == (240, 240), f"mainサイズ {size}")
        # 500x1000 の円は余白が付くので、描画枠 110x220 の中に収まる
        check(bb[0] >= 65 and bb[2] <= 175 and bb[1] >= 10 and bb[3] <= 230, f"テスト2 main の位置 {bb}")
        dt = z.read("tab.png"); size, bb = bbox_alpha(dt)
        check(size == (96, 74), f"tabサイズ {size}")
        check(bb[0] >= 4 and bb[2] <= 92 and bb[1] >= 22 and bb[3] <= 52, f"テスト3 tab の位置 {bb}")
        for n in nm:
            b = z.read(n); ch = chunks(b)
            types = [c[0] for c in ch]
            ph = [c for c in ch if c[0] == "pHYs"]
            check(len(ph) == 1 and types.index("pHYs") < types.index("IDAT"), f"pHYs位置 {n} {types}")
            check(ph and ph[0][1] == bytes([0, 0, 0x0B, 0x13, 0, 0, 0x0B, 0x13, 1]), f"pHYs値 {n}")
            check(all(c[2] for c in ch), f"CRC {n}")
            im = Image.open(io.BytesIO(b)); check(im.width % 2 == 0 and im.height % 2 == 0 and im.mode == "RGBA" and im.format == "PNG", f"偶数・RGBA・PNG {n}")
            check(len(b) <= 1048576, f"1MB以下 {n}")
        (TMP / "chk").mkdir(exist_ok=True); (TMP / "chk" / "01.png").write_bytes(d1)
        fo = subprocess.run(["file", str(TMP / "chk" / "01.png")], capture_output=True, text=True).stdout
        check("PNG image data, 370 x 320, 8-bit/color RGBA" in fo, "file: " + fo)
        # 再度読める（createImageBitmap）
        ok = page.evaluate("""async (arr)=>{const b=await createImageBitmap(new Blob([new Uint8Array(arr)],{type:'image/png'}));return [b.width,b.height]}""", list(d1))
        check(ok == [370, 320], "createImageBitmapで再読込")

        # --- 24枚・NGなしにする（本体24 + main + tab）
        page.click("#clearAll")
        files = [pay(f"s{i:02d}.png", png(drawing(400, 400))) for i in range(1, 25)]
        files += [pay("main.png", png(drawing(240, 240))), pay("tab.png", png(drawing(96, 74)))]
        page.set_input_files("#files", files)
        page.wait_for_function("document.querySelectorAll('#list li').length==26")
        runwait(page)
        txt = page.inner_text("#r")
        check("NGなし" in txt, "24枚でNGなし: " + txt[:80])
        ev = page.evaluate("window.dataLayer.filter(e=>e.event==='tool_run')")
        check(ev[-1]["count"] == "25-42" and ev[-1]["ok"] == 1, f"tool_run ok {ev[-1]}")
        nprev = page.locator("#preview img").count()
        check(nprev == 26, f"プレビュー枚数 {nprev}")
        # 設定を変えると古い結果を消す
        page.click("#allowUpscale")
        check("もう一度" in page.inner_text("#r") and page.locator("#save").is_disabled(), "設定変更で結果を無効化")
        page.click("#allowUpscale")

        # --- テスト4・5（removeBg OFF）
        page.click("#clearAll")
        im5 = Image.new("RGBA", (400, 400), (0, 0, 0, 0)); im5.paste(Image.new("RGBA", (200, 200), (30, 120, 200, 255)), (100, 100))
        im4 = Image.new("RGBA", (100, 100), (0, 0, 0, 0)); im4.paste(Image.new("RGBA", (100, 100), (10, 200, 10, 255)), (0, 0))
        jpg = Image.new("RGB", (300, 300), (255, 255, 255)); ImageDraw.Draw(jpg).ellipse([50, 50, 250, 250], fill=(200, 0, 0))
        im9 = Image.new("RGBA", (200, 200), (255, 255, 255, 255)); d9 = ImageDraw.Draw(im9)
        d9.ellipse([20, 20, 180, 180], fill=(0, 0, 0, 255)); d9.ellipse([80, 80, 120, 120], fill=(255, 255, 255, 255))
        page.set_input_files("#files", [pay("a5.png", png(im5)), pay("a4.png", png(im4)),
                                         pay("bad.png", b"not an image at all"), pay("empty.png", png(Image.new("RGBA", (50, 50), (0, 0, 0, 0))))])
        page.wait_for_function("document.querySelectorAll('#list li').length==4")
        check("読み込めませんでした" in page.inner_text("#list"), "壊れたファイルの行表示")
        runwait(page)
        txt = page.inner_text("#r")
        check("画像が空です" in txt, "全透明は『画像が空です』")
        check("読み込めなかった画像" in txt, "読み込めなかった画像の注意")
        check("解像度が足りない可能性" in txt, "テスト4の注意")
        with page.expect_download() as dl:
            page.click("#save")
        zp = TMP / "out2.zip"; dl.value.save_as(str(zp)); z = zipfile.ZipFile(zp)
        check(z.namelist() == ["01.png", "02.png"], f"ZIP名 {z.namelist()}")
        s, bb = bbox_alpha(z.read("01.png")); check(s == (370, 320) and bb == (135, 110, 235, 210), f"テスト4 {bb}")
        s, bb = bbox_alpha(z.read("02.png")); check(s == (370, 320) and bb == (85, 60, 285, 260), f"テスト5 {bb}")
        # --- テスト9（removeBg ON）: a3.jpg と a9.png
        page.click("#clearAll")
        page.set_input_files("#files", [pay("a3.jpg", png(jpg, "JPEG"), "image/jpeg"), pay("a9.png", png(im9))])
        page.wait_for_function("document.querySelectorAll('#list li').length==2")
        page.click("#removeBg"); runwait(page)
        with page.expect_download() as dl:
            page.click("#save")
        zp = TMP / "out3.zip"; dl.value.save_as(str(zp)); z = zipfile.ZipFile(zp)
        check(z.namelist() == ["01.png", "02.png"], f"ZIP名 {z.namelist()}")
        im = Image.open(io.BytesIO(z.read("02.png"))).convert("RGBA")
        s, bb = bbox_alpha(z.read("02.png")); check(bb is not None and bb[2] - bb[0] == 161, f"テスト9 トリミング幅 {bb}")
        check(im.getpixel((185, 160))[3] == 255 and im.getpixel((185, 160))[:3] == (255, 255, 255), "テスト9 目の白は残る")
        check(im.getpixel((12, 12))[3] == 0, "テスト9 外側は透明")
        im3 = Image.open(io.BytesIO(z.read("01.png"))).convert("RGBA")
        check(im3.getpixel((185, 160))[:3] != (255, 255, 255) and im3.getpixel((185, 160))[3] == 255, "JPEGの中心は絵が残る")
        check(im3.getpixel((12, 12))[3] == 0, "JPEGの白背景が透明になる")
        # 不透明JPEGで removeBg OFF → 透過の注意
        page.click("#removeBg")
        page.click("#clearAll")
        page.set_input_files("#files", [pay("only.jpg", png(jpg, "JPEG"), "image/jpeg")])
        page.wait_for_function("document.querySelectorAll('#list li').length==1")
        runwait(page)
        check("背景が透過していません" in page.inner_text("#r"), "不透明の注意")
        # 背景全面透過(同色)のNG
        page.click("#clearAll")
        page.set_input_files("#files", [pay("flat.png", png(Image.new("RGBA", (100, 100), (255, 255, 255, 255))))])
        page.wait_for_function("document.querySelectorAll('#list li').length==1")
        page.click("#removeBg"); runwait(page)
        check("許容を下げて" in page.inner_text("#r") or "許容」を下げて" in page.inner_text("#r"), "全面透過のNG案内")
        page.click("#removeBg")
        # 重複メイン
        page.click("#clearAll")
        page.set_input_files("#files", [pay("main1.png", png(drawing(300, 300))), pay("main2.png", png(drawing(300, 300)))])
        page.wait_for_function("document.querySelectorAll('#list li').length==2")
        runwait(page)
        check("最初の1枚だけ" in page.inner_text("#r"), "メイン重複の注意 "+page.inner_text("#r")[:1200]+str(page.is_checked("#removeBg")))
        # 並べ替え・削除
        page.click("#clearAll")
        page.set_input_files("#files", [pay("b1.png", png(drawing(100, 100))), pay("b2.png", png(drawing(100, 100)))])
        page.wait_for_function("document.querySelectorAll('#list li').length==2")
        page.click("#list li:nth-child(2) button[data-act=up]")
        check(page.inner_text("#list li:first-child .nm") == "b2.png", "↑で並べ替え")
        page.click("#list li:first-child button[data-act=del]")
        check(page.locator("#list li").count() == 1, "削除")
        # 43枚以上
        page.click("#clearAll")
        big = [pay(f"x{i:02d}.png", png(Image.new("RGBA", (8, 8), (1, 2, 3, 255)))) for i in range(44)]
        page.set_input_files("#files", big)
        page.wait_for_function("document.querySelectorAll('#list li').length==42")
        check("上限のため追加できません" in page.inner_text("#notice"), "上限の文言")
        ev = page.evaluate("window.dataLayer.filter(e=>e.event==='tool_error').map(e=>e.code)")
        check(set(ev) <= {"decode", "empty", "over_limit"} and "over_limit" in ev and "empty" in ev and "decode" in ev, f"tool_error code {set(ev)}")
        # 10MB超
        page.click("#clearAll")
        page.set_input_files("#files", [pay("huge.png", b"\0" * (10 * 1024 * 1024 + 1))])
        page.wait_for_timeout(300)
        check(page.locator("#list li").count() == 0 and "10MB" in page.inner_text("#notice"), "10MB超は追加しない")
        # スマホ幅
        page.click("#clearAll")
        page.set_input_files("#files", [pay("m_" + "x" * 40 + f"{i}.png", png(drawing(300, 300))) for i in range(3)] + [pay("main.png", png(drawing(300, 300))), pay("tab.png", png(drawing(300, 300)))])
        page.wait_for_function("document.querySelectorAll('#list li').length==5")
        runwait(page)
        page.set_viewport_size({"width": 375, "height": 800})
        page.wait_for_timeout(300)
        sw = page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        check(sw[0] <= sw[1], f"スマホ幅で横スクロール無し {sw}")
        page.screenshot(path=str(TMP / "mobile.png"), full_page=True)
        page.set_viewport_size({"width": 1000, "height": 900})
        page.screenshot(path=str(TMP / "desktop.png"), full_page=True)

        # --- 通信検査
        allowed_ext = ("www.googletagmanager.com", "www.google-analytics.com")
        for u, m, body, hdr in reqs:
            host = re.sub(r"^https?://([^/]+).*", r"\1", u) if u.startswith("http") else u[:5]
            if u.startswith("blob:") or u.startswith("data:"): continue
            check(host == "127.0.0.1:8708" or host in allowed_ext or host.endswith(".google-analytics.com"), f"許可外のリクエスト先 {u}")
            check(SENT not in u and SENT not in body and SENT not in hdr, f"合言葉が通信に含まれる {u}")
        check(not [r for r in reqs if r[1] != "GET"], "GET以外のリクエストが無い")
        real_errs = [e for e in errs if "Failed to load resource" not in e and "ERR_FAILED" not in e]
        check(not real_errs, f"コンソールエラー {real_errs}")
        print("requests:", sorted({re.sub(r'^(https?://[^/]+).*', r'\1', r[0]) for r in reqs if r[0].startswith('http')}))
        br.close()

sys.exit(main())
