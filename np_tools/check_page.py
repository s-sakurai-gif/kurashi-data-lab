#!/usr/bin/env python3
"""新規ページ1本を、dist/ を触らずに組み立てて検査する。

使い方: python3 np_tools/check_page.py np_pages.p01_minimum_wage <出力先フォルダ>
出力先に <slug>/index.html などを書き出し、機械で確かめられる項目を検査する。
終了コード 0 = 合格。
"""
import importlib, json, pathlib, re, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402  (読み込むだけ。main() は走らない)


def main_chars(h):
    m = re.search(r"<main>(.*?)</main>", h, re.S)
    t = m.group(1) if m else ""
    t = re.split(r"関連サービス", t)[0]
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
    return len(re.sub(r"\s", "", re.sub(r"<[^>]+>", "", t)))


def main():
    modname, outdir = sys.argv[1], pathlib.Path(sys.argv[2])
    mod = importlib.import_module(modname)
    sites, desc = mod.register(build._CTX)
    fails, report = [], []
    existing = {s["slug"] for s in build.SITES}
    for site in sites:
        slug = site["slug"]
        if slug in existing:
            fails.append(f"slug が既存ページと重複: {slug}")
        if slug not in desc:
            fails.append(f"desc に {slug} が無い")
        for k in ("name", "build", "needs", "source", "licence", "note"):
            if k not in site:
                fails.append(f"site に {k} が無い")
        pages = site["build"](site)
        if "index.html" not in pages:
            fails.append("index.html が無い")
        for rel, content in pages.items():
            p = outdir / slug / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
            size = len(content.encode())
            report.append(f"{slug}/{rel}: {size:,}B")
            if rel.endswith(".html") and size > 100_000:
                fails.append(f"HTMLが100KB超: {rel} {size:,}B")
        h = pages.get("index.html", "")
        chars = main_chars(h)
        report.append(f"本文の字数（検査と同じ数え方）: {chars}")
        if chars < 1500:
            fails.append(f"本文が1,500字未満: {chars}")
        if len(re.findall(r"<h1[\s>]", h)) != 1:
            fails.append("h1 が1つではない")
        for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
            try:
                json.loads(m)
            except Exception as e:
                fails.append(f"構造化データが壊れている: {e}")
        for m in re.findall(r'<a href="https?://(?:px|rpx)\.a8\.net[^>]*>', h):
            if "nofollow sponsored" not in m:
                fails.append("A8リンクに rel=nofollow sponsored が無い")
        if "【要記入" in h or "【要確認" in h or "TODO" in h:
            fails.append("要記入・要確認・TODO が残っている")
        ext = sorted(set(re.findall(r'(?:src|href)="(https?://[^/"]+)', h)))
        report.append("外部の読み込み先・リンク先: " + ", ".join(ext))
        # インラインスクリプトと .js の構文検査
        n = 0
        for rel, content in pages.items():
            blocks = []
            if rel.endswith(".js"):
                blocks = [content]
            elif rel.endswith(".html"):
                blocks = [b for a, b in re.findall(r"<script(?![^>]*(?:src=|ld\+json))([^>]*)>(.*?)</script>", content, re.S)
                          if 'type="module"' not in a and b.strip()]
            for b in blocks:
                n += 1
                with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
                    f.write(b)
                r = subprocess.run(["node", "--check", f.name], capture_output=True, text=True)
                if r.returncode:
                    fails.append(f"JSの構文エラー: {rel}: {r.stderr.strip()[:300]}")
        report.append(f"構文検査したスクリプト: {n}")
    print("\n".join(report))
    print("FAIL", len(fails))
    for x in fails:
        print(" -", x)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
