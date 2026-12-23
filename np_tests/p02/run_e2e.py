#!/usr/bin/env python3
"""PDF黒塗りページの画面テスト（Playwright・headless Chromium）。仕様書のテスト1〜9と、通信・スマホ幅の検査。

使い方（kdl_repo で）:
  python3 np_tools/check_page.py np_pages.p02_pdf_redact_local <np_preview/p02>   # 先に書き出す
  python3 np_tests/p02/run_e2e.py
サーバーはこのスクリプトが 127.0.0.1:8702 で立て、終わりに止める。
"""
import base64, os, pathlib, re, subprocess, sys, time, traceback

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SCRATCH = ROOT.parent
PREVIEW = SCRATCH / "np_preview" / "p02"
TMP = SCRATCH / "np_tmp" / "p02"
FX = TMP / "fx"
PORT = 8702
BASE = f"http://127.0.0.1:{PORT}/pdf-redact-local/"
A4W, A4H = 595.28, 841.89

sys.path.insert(0, str(TMP / "pylib"))
from playwright.sync_api import sync_playwright  # noqa: E402
from pypdf import PdfReader, PdfWriter  # noqa: E402

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail and not cond else ""))


def make_fixtures():
    FX.mkdir(parents=True, exist_ok=True)
    subprocess.run(["node", str(HERE / "make_fixtures.js"), str(FX)], check=True)
    r = PdfReader(str(FX / "fx3.pdf"))
    for fn, user in (("fx_enc.pdf", "secretpw"), ("fx_owner.pdf", "")):
        w = PdfWriter()
        for p in r.pages:
            w.add_page(p)
        w.encrypt(user_password=user, owner_password="own", algorithm="RC4-128")
        with open(FX / fn, "wb") as f:
            w.write(f)
    # 大きさの限界を試すファイル
    (FX / "big51.pdf").write_bytes(b"%PDF-1.4\n" + b"0" * (51 * 1024 * 1024))
    node = (
        "const {PDFDocument}=require(process.argv[1]);(async()=>{"
        "for(const [n,fn] of [[201,'p201.pdf'],[61,'p61.pdf']]){const d=await PDFDocument.create();"
        "for(let i=0;i<n;i++)d.addPage([300,300]);require('fs').writeFileSync(process.argv[2]+'/'+fn,await d.save());}})();"
    )
    subprocess.run(["node", "-e", node, str(ROOT / "np_data/p02/vendor/pdf-lib.min.js"), str(FX)], check=True)


def start_server():
    return subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1", "--directory", str(PREVIEW)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class Session:
    def __init__(self, browser, width=1100, height=2400, mobile=False):
        self.ctx = browser.new_context(viewport={"width": width, "height": height}, accept_downloads=True,
                                       has_touch=mobile, is_mobile=mobile)
        self.requests = []
        self.errors = []
        self.ctx.on("request", lambda r: self.requests.append((r.url, r.method, r.post_data or "")))
        self.page = self.ctx.new_page()
        self.page.on("console", lambda m: self.errors.append(m.text) if m.type == "error" else None)
        self.page.on("pageerror", lambda e: self.errors.append("pageerror: " + str(e)))

    def open(self):
        self.page.goto(BASE, wait_until="load")
        return self

    def upload(self, path, wait_ready=True):
        self.page.set_input_files("#r-file", str(path))
        if wait_ready:
            wait_js(self.page, "document.getElementById('r-view').dataset.ready==='1' || !document.getElementById('r-err').hidden", 60000)

    def err(self):
        return self.page.eval_on_selector("#r-err", "e=>e.hidden?'':e.textContent")

    def goto_page(self, n):
        self.page.click(f'#r-thumbs .t-thumb[data-page="{n}"]')
        wait_js(self.page, f"document.getElementById('r-view').dataset.ready==='{n}'", 30000)

    def geom(self):
        return self.page.evaluate("""()=>{const b=document.getElementById('r-boxes').getBoundingClientRect();
          return {l:b.left,t:b.top,w:b.width,h:b.height}}""")

    def drag(self, pw, ph, x0, y0, x1, y1):
        """表示上の座標（pt、左上原点。pw,ph=表示上のページの大きさ）で四角をなぞる。"""
        self.page.evaluate("document.getElementById('r-viewwrap').scrollIntoView({block:'start'})")
        g = self.geom()
        cs = g["w"] / pw
        m = self.page.mouse
        m.move(g["l"] + x0 * cs, g["t"] + y0 * cs)
        m.down()
        m.move(g["l"] + (x0 + x1) / 2 * cs, g["t"] + (y0 + y1) / 2 * cs)
        m.move(g["l"] + x1 * cs, g["t"] + y1 * cs)
        m.up()

    def run_and_wait(self):
        self.page.click("#r-run")
        wait_js(self.page, "(document.querySelectorAll('#r-results li').length>0 && !document.getElementById('r-run').disabled) || !document.getElementById('r-err').hidden", 120000)

    def results_text(self):
        return self.page.eval_on_selector_all("#r-results li", "els=>els.map(e=>e.className+'|'+e.textContent)")

    def save_bytes(self):
        with self.page.expect_download() as dl:
            self.page.click("#r-save")
        p = dl.value.path()
        return pathlib.Path(p).read_bytes(), dl.value.suggested_filename

    def save_disabled(self):
        return self.page.eval_on_selector("#r-save", "b=>b.disabled")


INK_LEAK_JS = """async ([origB64, outB64, pageNo, regions]) => {
  const pdfjs = await import(new URL('vendor/pdfjs-6.5.438/pdf.min.js', document.baseURI).href);
  pdfjs.GlobalWorkerOptions.workerSrc = new URL('vendor/pdfjs-6.5.438/pdf.worker.min.js', document.baseURI).href;
  const dec = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
  async function render(bytes){
    const d = await pdfjs.getDocument({data: bytes, isEvalSupported:false}).promise;
    const p = await d.getPage(pageNo);
    const vp = p.getViewport({scale:1});
    const cv = document.createElement('canvas'); cv.width=Math.ceil(vp.width); cv.height=Math.ceil(vp.height);
    const cx = cv.getContext('2d'); cx.fillStyle='#fff'; cx.fillRect(0,0,cv.width,cv.height);
    await p.render({canvasContext:cx, viewport:vp, background:'#fff'}).promise;
    return {w:cv.width,h:cv.height,data:cx.getImageData(0,0,cv.width,cv.height).data};
  }
  const a = await render(dec(origB64)), b = await render(dec(outB64));
  let ink=0, leak=0, blackMinX=1e9, blackMinY=1e9, blackMaxX=-1, blackMaxY=-1, black=0;
  for (let y=0;y<a.h;y++) for (let x=0;x<a.w;x++){
    const i=(y*a.w+x)*4;
    const la=(a.data[i]+a.data[i+1]+a.data[i+2])/3, lb=(b.data[i]+b.data[i+1]+b.data[i+2])/3;
    if (la<140){ ink++; if (lb>140) leak++; }
    if (lb<40 && la>=140){ black++; blackMinX=Math.min(blackMinX,x); blackMinY=Math.min(blackMinY,y); blackMaxX=Math.max(blackMaxX,x); blackMaxY=Math.max(blackMaxY,y); }
  }
  const regs = (regions||[]).map(([x0,y0,x1,y1]) => { let n=0, od=0, ud=0;
    for (let y=y0;y<y1;y++) for (let x=x0;x<x1;x++){ const i=(y*a.w+x)*4; n++;
      if ((a.data[i]+a.data[i+1]+a.data[i+2])/3<140) od++; if ((b.data[i]+b.data[i+1]+b.data[i+2])/3<140) ud++; }
    return {n, origDark: od/n, outDark: ud/n}; });
  return {ink, leak, black, bbox:[blackMinX,blackMinY,blackMaxX+1,blackMaxY+1], w:a.w, h:a.h, regs};
}"""


def ink_leak(page, orig: pathlib.Path, out_bytes: bytes, page_no: int, regions=None):
    return page.evaluate(INK_LEAK_JS, [base64.b64encode(orig.read_bytes()).decode(), base64.b64encode(out_bytes).decode(), page_no, regions or []])


def wait_js(page, expr, timeout=60000):
    """CSP（unsafe-eval なし）のページでも使える待ち方。page.evaluate を繰り返す。"""
    end = time.time() + timeout / 1000
    while time.time() < end:
        if page.evaluate("() => !!(" + expr + ")"):
            return True
        time.sleep(0.1)
    raise TimeoutError(expr)


def hosts_ok(url):
    return bool(re.match(r"^(http://127\.0\.0\.1:8702/|https://cdn\.jsdelivr\.net/npm/pdfjs-dist@6\.5\.438/|"
                         r"https://www\.googletagmanager\.com/|https://[^/]*\.google-analytics\.com/|https://[^/]*\.analytics\.google\.com/|"
                         r"https://www\.google\.com/|https://[^/]*\.doubleclick\.net/|data:|blob:)", url))


def main():
    make_fixtures()
    srv = start_server()
    time.sleep(1.0)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            try:
                run_tests(browser)
            finally:
                browser.close()
    finally:
        srv.terminate()
        srv.wait(timeout=10)
    n_ok = sum(1 for _, ok, _ in results if ok)
    print(f"\n== 画面テスト: {n_ok}/{len(results)} 件通過")
    return 0 if n_ok == len(results) else 1


def run_tests(browser):
    # ---------- 初回表示 ----------
    s = Session(browser).open()
    p = s.page
    first_reqs = [u for u, _, _ in s.requests]
    check("初回表示でpdf.js・pdf-libを読み込まない", not any("vendor/" in u for u in first_reqs), str(first_reqs))
    check("初回表示のJSは core.js と app.js のみ（自サイト）",
          sorted(u.rsplit("/", 1)[-1] for u in first_reqs if u.endswith(".js") and "127.0.0.1" in u) == ["app.js", "core.js"], str(first_reqs))
    check("ファイル選択前は手順2〜4が出ていない", p.eval_on_selector_all("#r-step2,#r-step3,#r-step4", "e=>e.every(x=>x.hidden)"))
    csp = p.eval_on_selector("meta[http-equiv=Content-Security-Policy]", "e=>e.content")
    check("CSPが付いている", "default-src 'self'" in csp)

    # ---------- テスト1 ----------
    s.upload(FX / "fx3.pdf")
    check("読み込み: ファイル名・ページ数・サイズの表示", "fx3.pdf" in p.inner_text("#r-fileinfo") and "3ページ" in p.inner_text("#r-fileinfo"), p.inner_text("#r-fileinfo"))
    check("出力名の初期値", p.input_value("#r-out") == "fx3_黒塗り.pdf", p.input_value("#r-out"))
    s.drag(A4W, A4H, 68, 120, 200, 150)  # ID: 1234567890（基準線 y=700 → 表示上 141.9）
    check("範囲を選ぶとバッジが1", p.eval_on_selector('#r-thumbs .t-thumb[data-page="1"] .t-badge', "e=>!e.hidden&&e.textContent==='1'"))
    p.fill("#r-verify", "1234567890")
    s.run_and_wait()
    rt = s.results_text()
    ok = lambda i: rt[i].startswith("t-res ok")
    check("テスト1: 検査A〜Eが全て✔", all(ok(i) for i in range(5)), str(rt))
    check("テスト1: 保存ボタンが有効", not s.save_disabled())
    out, fname = s.save_bytes()
    check("保存したファイル名は <元>_黒塗り.pdf", fname == "fx3_黒塗り.pdf", fname)
    (TMP / "out1.pdf").write_bytes(out)
    dlv = p.evaluate("(window.dataLayer||[]).filter(e=>e && typeof e.event==='string' && e.event.startsWith('kdl_')).map(e=>{const o={};Object.keys(e).filter(k=>!k.startsWith('gtm.')).forEach(k=>o[k]=e[k]);return JSON.stringify(o)})")
    check("計測: kdl_tool_run(mode=pass) と kdl_file_export(format=pdf) だけで、ファイル名・語句が入らない",
          '{"event":"kdl_tool_run","mode":"pass"}' in dlv and '{"event":"kdl_file_export","format":"pdf"}' in dlv
          and not any(re.search(r"fx3|1234567890|TARO", x) for x in dlv), str(dlv))
    r = PdfReader(str(TMP / "out1.pdf"))
    check("テスト1: 出力は3ページ", len(r.pages) == 3)
    t = [pg.extract_text() or "" for pg in r.pages]
    check("テスト1: 1ページ目に文字が無い（pypdfで独立に確認）", t[0].strip() == "", repr(t[0]))
    check("テスト1: 2・3ページ目の文字が残る", "PAGE TWO KEEP" in t[1] and "PAGE THREE" in t[2], repr(t))
    leak = ink_leak(p, FX / "fx3.pdf", out, 1, [[74, 130, 150, 144], [72, 70, 150, 86]])
    idr, namer = leak["regs"]
    check("テスト1: ID行の領域が真っ黒（元は文字、出力は塗りつぶし）", idr["origDark"] > 0.05 and idr["outDark"] > 0.99, str(idr))
    check("テスト1: NAME行は塗られない（範囲外は元のまま）", abs(namer["outDark"] - namer["origDark"]) < 0.06 and namer["outDark"] < 0.5, str(namer))

    # ---------- テスト9（検査の有効性） ----------
    tamper = (FX / "fx_tamper.pdf").read_bytes()
    p.evaluate("""async ([b64]) => { const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
      await window.KdlRedact.verify(bytes, {raster: [], fmt: 'jpg', terms: ['1234567890'], notes: []}); }""", [base64.b64encode(tamper).decode()])
    rt = s.results_text()
    c_line = [x for x in rt if "探した語句" in x][0]
    check("テスト9: 改ざんしたPDFで検査Cが✖・ページ番号つき", c_line.startswith("t-res ng") and "2" in c_line, c_line)
    check("テスト9: 保存ボタンが無効のまま", s.save_disabled())

    # ---------- テスト2 ----------
    s2 = Session(browser).open()
    s2.upload(FX / "fx3.pdf")
    s2.run_and_wait()
    check("テスト2: 矩形なし → 黒塗りする範囲がありません", "黒塗りする範囲がありません" in s2.err(), s2.err())
    check("テスト2: 出力なし（結果が空・保存無効）", s2.page.eval_on_selector_all("#r-results li", "e=>e.length") == 0 and s2.save_disabled())

    # ---------- テスト3 ----------
    s2.page.fill("#r-find", "1234567890")
    s2.page.click("#r-findbtn")
    wait_js(s2.page, "document.getElementById('r-findmsg').textContent.includes('件')")
    msg = s2.page.inner_text("#r-findmsg")
    dl3 = s2.page.evaluate("(window.dataLayer||[]).filter(e=>e && e.event==='kdl_tool_run').map(e=>{const o={};Object.keys(e).filter(k=>!k.startsWith('gtm.')).forEach(k=>o[k]=e[k]);return JSON.stringify(o)})")
    check("計測: 自動検索で kdl_tool_run(mode=auto_find)（語句は送らない）", '{"event":"kdl_tool_run","mode":"auto_find"}' in dl3 and not any("1234567890" in x for x in dl3), str(dl3))
    check("テスト3: 1件見つかりました", msg.startswith("1件見つかりました"), msg)
    rects = s2.page.evaluate("document.querySelectorAll('#r-boxes .t-box').length")
    check("テスト3: 矩形が1つ増える", rects == 1, str(rects))
    # 矩形の大きさ（pt）: 文字項目の幅・高さ以上
    info = s2.page.evaluate("""async (b64) => {
      const pdfjs = await import(new URL('vendor/pdfjs-6.5.438/pdf.min.js', document.baseURI).href);
      const d = await pdfjs.getDocument({data: Uint8Array.from(atob(b64), c => c.charCodeAt(0)), isEvalSupported:false}).promise;
      const tc = await (await d.getPage(1)).getTextContent();
      const it = tc.items.find(i => i.str.includes('1234567890'));
      const b = document.getElementById('r-boxes').querySelector('.t-box').getBoundingClientRect();
      const g = document.getElementById('r-boxes').getBoundingClientRect();
      const pad = Number(document.getElementById('r-pad').value);
      return {w:b.width/(g.width/595.28), h:b.height/(g.width/595.28), iw: it.width, ih: it.height, pad};
    }""", base64.b64encode((FX / "fx3.pdf").read_bytes()).decode())
    check("テスト3: 描かれる黒塗り（矩形＋余白×2）が文字項目の幅・高さ＋2×余白 以上",
          info["w"] + 2 * info["pad"] >= info["iw"] + 2 * info["pad"] and info["h"] + 2 * info["pad"] >= info["ih"] + 2 * info["pad"],
          str(info))
    s2.page.fill("#r-verify", "TARO")
    s2.run_and_wait()
    out3, _ = s2.save_bytes()
    leak3 = ink_leak(s2.page, FX / "fx3.pdf", out3, 1, [[72, 128, 150, 146]])
    check("テスト3: 自動選択の黒塗りが ID行を覆う", leak3["regs"][0]["outDark"] > 0.99 and leak3["regs"][0]["origDark"] > 0.05, str(leak3["regs"]))
    s2.page.fill("#r-find", "存在しない語句")
    s2.page.click("#r-findbtn")
    wait_js(s2.page, "document.getElementById('r-findmsg').textContent.includes('見つかりませんでした')")
    check("テスト3: 見つからない文言（スキャンの案内つき）", "画像化されたPDF（スキャン）は文字を探せません" in s2.page.inner_text("#r-findmsg"))

    # ---------- テスト4 回転 ----------
    s4 = Session(browser).open()
    s4.upload(FX / "fx_rot90.pdf")
    s4.goto_page(2)
    # 表示上の大きさ: 841.89 x 595.28。画面で選んだ位置を指定
    sel = (300, 200, 520, 260)
    s4.drag(A4H, A4W, *sel)
    g = s4.geom()
    check("テスト4: 回転ページの表示の幅が 841.89 側", abs(g["w"] / g["h"] - A4H / A4W) < 0.01, str(g))
    box = s4.page.evaluate("""()=>{const b=document.querySelector('#r-boxes .t-box').getBoundingClientRect();const g=document.getElementById('r-boxes').getBoundingClientRect();
      return {cx:(b.left+b.width/2-g.left)/(g.width/841.89), cy:(b.top+b.height/2-g.top)/(g.width/841.89)}}""")
    s4.run_and_wait()
    out4, _ = s4.save_bytes()
    leak4 = ink_leak(s4.page, FX / "fx_rot90.pdf", out4, 2)
    bx = leak4["bbox"]
    cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
    check("テスト4: 画面で選んだ位置と出力の黒の位置が一致（中心差 2px 以内）",
          abs(cx - box["cx"]) <= 2 and abs(cy - box["cy"]) <= 2, f"screen=({box['cx']:.1f},{box['cy']:.1f}) out=({cx:.1f},{cy:.1f})")
    check("テスト4: 出力2ページ目の向き・大きさが表示と同じ(841.89x595.28)", abs(leak4["w"] - 842) <= 1 and abs(leak4["h"] - 596) <= 1, str(leak4))
    # 回転した文字を自動で選ぶ→元の文字が見えない
    s4b = Session(browser).open()
    s4b.upload(FX / "fx_rot90.pdf")
    s4b.page.fill("#r-find", "5555555")
    s4b.page.click("#r-findbtn")
    wait_js(s4b.page, "document.getElementById('r-findmsg').textContent.includes('件')")
    check("テスト4追加: 回転ページの文字を自動検索できる", s4b.page.inner_text("#r-findmsg").startswith("1件"), s4b.page.inner_text("#r-findmsg"))
    s4b.run_and_wait()
    out4b, _ = s4b.save_bytes()
    leak4b = ink_leak(s4b.page, FX / "fx_rot90.pdf", out4b, 2)
    check("テスト4追加: 回転した文字が黒塗りで隠れる（漏れ0）", leak4b["ink"] > 100 and leak4b["leak"] == 0, str(leak4b))

    # 検査A・Bの有効性: 黒塗りしていないPDFを「黒塗りした」と偽って渡す
    p.evaluate("""async ([b64]) => { const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
      await window.KdlRedact.verify(bytes, {raster: [{page:1,w1:595.28,h1:841.89,boxes:[{x0:68,y0:120,x1:200,y1:150}]}], fmt:'jpg', terms: [], notes: []}); }""",
               [base64.b64encode((FX / "fx3.pdf").read_bytes()).decode()])
    rtn = s.results_text()
    check("検査Aの有効性: 文字が残るページを✖にする", rtn[0].startswith("t-res ng"), rtn[0])
    check("検査Bの有効性: 黒くない範囲を✖にする", rtn[1].startswith("t-res ng"), rtn[1])
    check("検査Dの有効性: 文書情報（SECRET TITLE）が残る出力を✖にする", rtn[3].startswith("t-res ng"), rtn[3])
    check("検査の✖があれば保存不可", s.save_disabled())

    # ---------- テスト5・6 ----------
    s5 = Session(browser).open()
    s5.upload(FX / "fx_enc.pdf")
    check("テスト5: パスワード付きPDF", "パスワード付きのPDFは開けません" in s5.err(), s5.err())
    s5.upload(FX / "broken.pdf")
    check("テスト6: 壊れたPDF", s5.err() == "PDFとして読み込めませんでした", s5.err())
    s5.upload(FX / "notpdf.pdf")
    check("テスト6: .pdfに改名したテキスト", s5.err() == "PDFとして読み込めませんでした", s5.err())
    s5.upload(FX / "big51.pdf")
    check("上限: 51MB", "50MBを超える" in s5.err(), s5.err())
    s5.upload(FX / "p201.pdf")
    check("上限: 201ページ", "200ページを超える" in s5.err(), s5.err())

    # ---------- テスト7 A0 ----------
    s7 = Session(browser).open()
    s7.upload(FX / "fx_a0.pdf")
    s7.page.select_option("#r-dpi", "300")
    s7.drag(2384, 3370, 190, 300, 1500, 440)  # 表示は縮小される。A0の文字 y=3000 → 表示370
    s7.run_and_wait()
    rt7 = s7.results_text()
    note = [x for x in rt7 if "解像度を" in x]
    check("テスト7: A0・300dpiで実行でき、下げたdpiを表示", bool(note) and rt7[0].startswith("t-res ok"), str(rt7))
    m = re.search(r"(\d+)dpi", note[0]) if note else None
    dpi = int(m.group(1)) if m else 0
    w1, h1 = 2384, 3370
    sc = dpi / 72
    import math
    check("テスト7: Wpx×Hpx ≤ 16,000,000（表示のdpiから計算）", 0 < dpi < 300 and math.ceil(w1 * sc) * math.ceil(h1 * sc) <= 16000000, f"dpi={dpi}")
    out7, _ = s7.save_bytes()
    from io import BytesIO
    r7 = PdfReader(BytesIO(out7))
    img = r7.pages[0].images[0]
    check("テスト7: 出力画像の寸法が 16,000,000 以下・1辺8,000以下",
          img.image.width * img.image.height <= 16000000 and max(img.image.size) <= 8000, str(img.image.size))

    # ---------- テスト8 メタデータ ----------
    md = PdfReader(str(TMP / "out1.pdf")).metadata or {}
    vals = {k: str(v) for k, v in dict(md).items() if k in ("/Title", "/Author", "/Subject", "/Keywords", "/Producer", "/Creator")}
    check("テスト8: 出力の文書情報が空（pypdfで独立に確認）", all(v == "" for v in vals.values()), str(vals))
    s8 = Session(browser).open()
    s8.upload(FX / "fx3.pdf")
    s8.drag(A4W, A4H, 68, 120, 200, 150)
    s8.page.fill("#r-verify", "SECRET TITLE, SECRET AUTHOR, SECRETKEY")
    s8.run_and_wait()
    rt8 = s8.results_text()
    check("テスト8: 検査Dと検査Cが✔（元の文書情報は引き継がれない）", rt8[2].startswith("t-res ok") and rt8[3].startswith("t-res ok"), str(rt8))
    # 元PDFのタイトルは確かに入っている
    check("テスト8: 入力PDFにはタイトル SECRET TITLE がある（前提）", "SECRET TITLE" in str(PdfReader(str(FX / "fx3.pdf")).metadata))

    # ---------- 追加: 黒塗りしないページ・注釈・暗号化 ----------
    sa = Session(browser).open()
    sa.upload(FX / "fx_annot.pdf")
    sa.drag(A4W, A4H, 68, 60, 250, 100)
    sa.run_and_wait()
    rta = sa.results_text()
    check("追加: JavaScript動作つき注釈があると検査Eが✖・保存不可", rta[4].startswith("t-res ng") and sa.save_disabled(), str(rta))
    sa.page.check("#r-allraster")
    sa.run_and_wait()
    rta = sa.results_text()
    check("追加: 全ページ画像化をONにすると検査Eが✔・保存可", rta[4].startswith("t-res ok") and not sa.save_disabled(), str(rta))
    check("追加: 注釈の件数表示", "注釈: 0件" in rta[4], rta[4])

    so = Session(browser).open()
    so.upload(FX / "fx_owner.pdf")
    check("追加: 所有者パスワードのみのPDFは開ける", so.err() == "", so.err())
    so.drag(A4W, A4H, 68, 120, 200, 150)
    so.run_and_wait()
    check("追加: 所有者パスワードのみ＋黒塗りしないページあり → 案内文言", "保護されたPDFのため" in so.err() or "コピーに失敗" in so.err(), so.err())
    so.page.check("#r-allraster")
    so.run_and_wait()
    check("追加: 全ページ画像化ONなら所有者パスワードPDFも動く", so.results_text() and not so.save_disabled(), so.err())

    s61 = Session(browser).open()
    s61.upload(FX / "p61.pdf")
    s61.drag(300, 300, 20, 20, 120, 60)
    s61.page.check("#r-allraster")
    s61.run_and_wait()
    check("上限: 全ページ画像化で61ページ → 60ページの案内", "60ページ" in s61.err(), s61.err())

    # ---------- 操作: 元に戻す・削除・他ページへ適用・移動モード ----------
    sb = Session(browser).open()
    sb.upload(FX / "fx3.pdf")
    sb.drag(A4W, A4H, 68, 120, 200, 150)
    sb.drag(A4W, A4H, 300, 300, 400, 340)
    n = lambda: sb.page.evaluate("document.querySelectorAll('#r-boxes .t-box').length")
    check("操作: 2つ選べる", n() == 2)
    sb.page.click("#r-undo")
    check("操作: 元に戻す", n() == 1)
    g = sb.geom()
    sb.page.mouse.click(g["l"] + 100 * g["w"] / A4W, g["t"] + 135 * g["w"] / A4W)
    check("操作: タップで選択", sb.page.evaluate("document.querySelectorAll('#r-boxes .t-box.sel').length") == 1)
    sb.page.click("#r-delsel")
    check("操作: 選んだ範囲を削除", n() == 0)
    sb.drag(A4W, A4H, 68, 120, 200, 150)
    sb.page.click("#r-applyall")
    badges = sb.page.eval_on_selector_all("#r-thumbs .t-badge", "es=>es.map(e=>e.hidden?'':e.textContent)")
    check("操作: 他のページにも同じ位置で適用", badges == ["1", "1", "1"], str(badges))
    sb.page.click("#r-mode-move")
    pe = sb.page.eval_on_selector("#r-boxes", "e=>getComputedStyle(e).pointerEvents")
    ta = sb.page.eval_on_selector("#r-viewwrap", "e=>getComputedStyle(e).touchAction")
    check("操作: 移動・拡大モードでは範囲の選択を受けず、枠はネイティブスクロール", pe == "none" and "pan-x" in ta, f"{pe} {ta}")
    sb.page.click("#r-mode-select")
    sb.page.click("#r-zoomin")
    wait_js(sb.page, "document.getElementById('r-view').dataset.ready==='1'")
    z1 = sb.page.eval_on_selector("#r-zoom", "e=>e.value")
    check("操作: 拡大ボタンで拡大率が変わる", z1 not in ("fit",), z1)
    # 余白0・PNG・全ページ画像化の実行
    sb.page.fill("#r-pad", "0")
    sb.page.select_option("#r-fmt", "png")
    sb.page.check("#r-allraster")
    sb.run_and_wait()
    rtb = sb.results_text()
    check("追加: PNG・余白0・全ページ画像化の実行が全✔", all(x.startswith("t-res ok") or x.startswith("t-res skip") for x in rtb[:5]) and not sb.save_disabled(), str(rtb))
    outb, _ = sb.save_bytes()
    rb = PdfReader(BytesIO(outb))
    check("追加: 全ページ画像化で全ページの文字が無い", all((pg.extract_text() or "").strip() == "" for pg in rb.pages))

    # JPEG・150dpi・余白0（検査Bのしきい値の確認 U6）
    sc = Session(browser).open()
    sc.upload(FX / "fx3.pdf")
    sc.page.select_option("#r-dpi", "150")
    sc.page.fill("#r-pad", "0")
    sc.drag(A4W, A4H, 68, 120, 200, 150)
    sc.drag(A4W, A4H, 300, 300, 330, 320)
    sc.run_and_wait()
    rtc = sc.results_text()
    check("検査B(U6): JPEG・150dpi・余白0でも✔（小さい範囲を含む）", rtc[1].startswith("t-res ok") and not sc.save_disabled(), str(rtc[:5]))

    # ファイルを選んだあとにネットワークを切っても動く（機内モード相当）
    so2 = Session(browser).open()
    so2.upload(FX / "fx3.pdf")
    so2.page.wait_for_timeout(800)
    so2.ctx.set_offline(True)
    so2.drag(A4W, A4H, 68, 120, 200, 150)
    so2.run_and_wait()
    rto = so2.results_text()
    check("オフライン: ファイルを選んだあとにネットワークを切っても実行・検査できる", len(rto) >= 5 and rto[0].startswith("t-res ok") and not so2.save_disabled(), str(rto) + so2.err())
    so2.ctx.set_offline(False)

    # ---------- 日本語（フォント埋め込み）のPDFを Chromium で作って自動検索 ----------
    ctx2 = browser.new_context()
    pg = ctx2.new_page()
    pg.set_content("<html><body style='font-size:20px'><p>氏名: 山田太郎</p><p>口座番号: １２３４５６７</p><p>これは残す行です。</p></body></html>")
    ja = pg.pdf(width="210mm", height="297mm")
    ctx2.close()
    (FX / "fx_ja.pdf").write_bytes(ja)
    sj = Session(browser).open()
    sj.upload(FX / "fx_ja.pdf")
    sj.page.fill("#r-find", "山田太郎、1234567")
    sj.page.click("#r-findbtn")
    wait_js(sj.page, "document.getElementById('r-findmsg').textContent.includes('件')")
    mj = sj.page.inner_text("#r-findmsg")
    check("日本語: 全角数字・漢字の語句を自動検索（NFKC）", mj.startswith("2件見つかりました"), mj)
    sj.run_and_wait()
    rtj = sj.results_text()
    check("日本語: 検査A〜Eが✔、検査Cは語句ありで✔", all(x.startswith("t-res ok") for x in rtj[:5]) and not sj.save_disabled(), str(rtj))
    outj, _ = sj.save_bytes()
    leakj = ink_leak(sj.page, FX / "fx_ja.pdf", outj, 1)
    check("日本語: 黒塗り後も「これは残す行です」は読める（黒塗りは2行分だけ）", leakj["ink"] > 0 and 0 < leakj["leak"] < leakj["ink"], str(leakj))
    check("日本語: 隠した語句が出力から消えている（pypdf）", "山田" not in (PdfReader(BytesIO(outj)).pages[0].extract_text() or ""))

    # ---------- 通信・コンソール ----------
    allreq = []
    for sess in (s, s2, s4, s4b, s5, s7, s8, sa, so, s61, sb, sc, sj):
        allreq += sess.requests
    bad = [u for u, _, _ in allreq if not hosts_ok(u)]
    check("通信: 自サイト・版固定のpdf.js配布元・GTM/GA以外への通信が0件", not bad, str(bad[:5]))
    leaks = [u for u, _, body in allreq if not u.startswith("http://127.0.0.1") and not u.startswith("https://cdn.jsdelivr.net")
             and re.search(r"fx3|fx_|1234567890|TARO|SECRET|山田|%E5%B1%B1|黒塗り", u + body)]
    check("通信: GTM/GAへのリクエストにファイル名・語句が含まれない", not leaks, str(leaks[:3]))
    posts = [(u, m) for u, m, _ in allreq if m not in ("GET", "HEAD", "OPTIONS") and u.startswith("http://127.0.0.1")]
    check("通信: 自サイトへのPOST等が0件（ファイルの中身を送らない）", not posts, str(posts))
    allerr = []
    for sess in (s, s2, s4, s4b, s5, s7, s8, sa, so, s61, sb, sc, sj):
        allerr += [e for e in sess.errors if "Failed to load resource" not in e]
    check("コンソールエラーが0件（CSP違反を含む）", not allerr, str(allerr[:5]))
    imps = sorted({u.rsplit('/', 1)[-1] for u, _, _ in allreq if "vendor/" in u})
    check("ファイル選択後に pdf.js・worker・pdf-lib が読まれる（選択前は読まれない）", {"pdf.min.js", "pdf.worker.min.js", "pdf-lib.min.js"} <= set(imps), str(imps))

    # ---------- スマホ幅 375px ----------
    sm = Session(browser, width=375, height=812, mobile=True).open()
    w0 = sm.page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
    check("スマホ幅375px: 初期表示で横スクロールなし", w0[0] <= w0[1], str(w0))
    sm.upload(FX / "fx3.pdf")
    w1 = sm.page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
    check("スマホ幅375px: PDF読み込み後も横スクロールなし", w1[0] <= w1[1], str(w1))
    sm.page.evaluate("document.getElementById('r-viewwrap').scrollIntoView({block:'start'})")
    g = sm.geom()
    cs = g["w"] / A4W
    sm.page.mouse.move(g["l"] + 68 * cs, g["t"] + 120 * cs)
    sm.page.mouse.down(); sm.page.mouse.move(g["l"] + 200 * cs, g["t"] + 150 * cs); sm.page.mouse.up()
    sm.run_and_wait()
    w2 = sm.page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
    check("スマホ幅375px: 検査結果表示後も横スクロールなし", w2[0] <= w2[1], str(w2))
    check("スマホ幅375px: 実行まで通る", len(sm.results_text()) >= 5 and not sm.save_disabled(), str(sm.results_text()))
    sm.ctx.close()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        traceback.print_exc()
        sys.exit(2)
