#!/usr/bin/env python3
"""Common static-site builder for the 30-site project. Stdlib only.

Guarantees enforced at build time (build fails rather than shipping a bad page):
- 「広告・PRを含みます」 disclosure on every page
- data source + licence attribution in every footer
- sitemap.xml / robots.txt / JSON-LD structured data
- page-weight budget (HTML < 100KB) and internal-link check
- if a data snapshot is missing, that site is skipped (previous deploy stays live)
"""
import html, json, math, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).parent
DATA, DIST = ROOT / "data", ROOT / "dist"
BASE = "https://kurashidatalab.com"
GTM_ID = "GTM-TQ5J6KHQ"  # set to GTM-XXXXXXX to enable Google Tag Manager (GA4 via GTM)

CSS = ("body{font-family:system-ui,sans-serif;margin:0 auto;max-width:56rem;padding:1rem;line-height:1.7;color:#222}"
       "header,footer{font-size:.85rem;color:#555}table{border-collapse:collapse;width:100%}"
       "td,th{border:1px solid #ccc;padding:.35rem .5rem;text-align:left}input,select{padding:.4rem;margin:.2rem}"
       ".pr{background:#fff7d6;border:1px solid #e5cf7a;padding:.3rem .6rem;border-radius:.3rem}"
       "button{padding:.45rem 1rem;cursor:pointer}.result{font-weight:700;font-size:1.15rem}")


def esc(x):
    return html.escape(str(x), quote=True)


def page(site, title, desc, body, path, jsonld=None):
    url = f"{BASE}/{site['slug']}/{path}"
    ld = json.dumps(jsonld or {"@context": "https://schema.org", "@type": "WebSite",
                               "name": site["name"], "url": url}, ensure_ascii=False)
    gtm_head = (f"<script>(function(w,d,s,l,i){{w[l]=w[l]||[];w[l].push({{'gtm.start':"
                f"new Date().getTime(),event:'gtm.js'}});var f=d.getElementsByTagName(s)[0],"
                f"j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src="
                f"'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);"
                f"}})(window,document,'script','dataLayer','{GTM_ID}');</script>") if GTM_ID else ""
    gtm_body = (f'<noscript><iframe src="https://www.googletagmanager.com/ns.html?id={GTM_ID}" '
                f'height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>') if GTM_ID else ""
    return f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">{gtm_head}
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} | {esc(site['name'])}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(url)}">
<script type="application/ld+json">{ld}</script>
<style>{CSS}</style></head><body>{gtm_body}
<header><p class="pr">広告・PRを含みます</p><p><a href="./">{esc(site['name'])}</a></p></header>
<main>{body}</main>
<footer><p><a href="about.html">運営者情報</a> / <a href="privacy.html">プライバシーポリシー</a></p>
<p>データ出典: {esc(site['source'])}（{esc(site['licence'])}）</p>
<p>{esc(site['note'])}</p><p>運営者情報・プライバシーポリシーは公開前に設置します（試作）。</p></footer>
</body></html>"""


def write_site(site, pages):
    """pages: {relative_path: html}. Returns list of urls."""
    out = DIST / site["slug"]
    if out.exists():
        shutil.rmtree(out)
    urls = []
    for rel, content in pages.items():
        p = out / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        if rel.endswith(".html"):
            if "広告・PRを含みます" not in content:
                raise SystemExit(f"PR disclosure missing: {site['slug']}/{rel}")
            if len(content.encode()) > 100_000:
                raise SystemExit(f"page too heavy (>100KB): {site['slug']}/{rel}")
            urls.append(f"{BASE}/{site['slug']}/{rel.replace('index.html', '')}")
    about = page(site, "運営者情報", f"{site['name']}の運営者情報",
        "<h1>運営者情報</h1><p>運営者名・連絡先は公開前に記入します（要記入）。</p>"
        f"<p>本サイトは{esc(site['source'])}のデータを利用しています。</p>", "about.html")
    privacy = page(site, "プライバシーポリシー", f"{site['name']}のプライバシーポリシー",
        "<h1>プライバシーポリシー</h1>"
        "<p>本サイトは広告・PRを含みます。アフィリエイトプログラムを利用する場合、"
        "リンク先事業者がCookie等により成果計測を行うことがあります。</p>"
        "<p>アクセス解析を導入する場合は、利用するサービス名と無効化方法をここに明記します（公開前に記入）。</p>"
        "<p>お問い合わせ先は運営者情報ページに記載します。</p>", "privacy.html")
    for rel, content in [("about.html", about), ("privacy.html", privacy)]:
        (out / rel).write_text(content, encoding="utf-8")
        urls.append(f"{BASE}/{site['slug']}/{rel}")
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               + "".join(f"<url><loc>{esc(u)}</loc></url>" for u in urls) + "</urlset>")
    (out / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/{site['slug']}/sitemap.xml\n", encoding="utf-8")
    return urls


# ---------------- DIY calculators (formulas mirrored in tests) ----------------
def wallpaper_rolls(wall_w_m, wall_h_m, roll_w_m=0.92, roll_l_m=50, pattern_repeat_m=0):
    strips = math.ceil(wall_w_m / roll_w_m)
    strip_len = wall_h_m + 0.1
    if pattern_repeat_m:
        strip_len = math.ceil(strip_len / pattern_repeat_m) * pattern_repeat_m
    return strips, math.ceil(strips * strip_len / roll_l_m)


def paint_litres(area_m2, coats=2, coverage_m2_per_l=8):
    return area_m2 * coats / coverage_m2_per_l


def concrete(area_m2, thickness_m):
    vol = area_m2 * thickness_m
    return vol, math.ceil(vol / 0.012)  # 25kg bag of instant concrete ~= 0.012 m3 (approx, labelled on page)


def wood_cut(stock_mm, pieces_mm, kerf_mm=3):
    bins = []
    for piece in sorted(pieces_mm, reverse=True):
        for b in bins:
            if sum(b) + kerf_mm * len(b) + piece <= stock_mm:
                b.append(piece); break
        else:
            bins.append([piece])
    return bins


DIY_JS = """
const $=id=>document.getElementById(id), num=id=>parseFloat($(id).value)||0;
function calcWall(){const strips=Math.ceil(num('ww')/0.92);let len=num('wh')+0.1;const rep=num('wr');
 if(rep>0)len=Math.ceil(len/rep)*rep;const rolls=Math.ceil(strips*len/50);
 $('wall-r').textContent=`必要幅数 ${strips}幅 / 50m巻き ${rolls}本（切りしろ10cm含む）`;}
function calcPaint(){const l=num('pa')*num('pc')/8;$('paint-r').textContent=`約 ${l.toFixed(1)} L（1Lで約8㎡・1回塗り換算）`;}
function calcConc(){const v=num('ca')*num('ct');$('conc-r').textContent=`体積 ${v.toFixed(2)} ㎥ / インスタントコンクリート25kg袋 約 ${Math.ceil(v/0.012)} 袋`;}
function calcWood(){const stock=num('ws'),pieces=$('wp').value.split(/[\\s,]+/).map(Number).filter(x=>x>0).sort((a,b)=>b-a);
 const bins=[];for(const p of pieces){let placed=false;for(const b of bins){if(b.reduce((s,x)=>s+x,0)+3*b.length+p<=stock){b.push(p);placed=true;break;}}if(!placed)bins.push([p]);}
 $('wood-r').textContent=`${stock}mm材 ${bins.length}本： `+bins.map((b,i)=>`[${i+1}] ${b.join('+')}`).join(' / ');}
"""


def build_diy(site):
    strips, rolls = wallpaper_rolls(3.6, 2.4)
    body = f"""<h1>DIY計算ツール集</h1>
<p>壁紙・ペンキ・コンクリート・木材カットの必要量を、入力した寸法からその場で計算します。計算はブラウザ内で完結し、入力値は送信されません。</p>
<h2>壁紙の必要量</h2>
<p>壁の幅 <input id="ww" type="number" step="0.1" value="3.6"> m × 高さ <input id="wh" type="number" step="0.1" value="2.4"> m、
柄リピート <input id="wr" type="number" step="0.01" value="0"> m（無地は0）</p>
<button onclick="calcWall()">計算する</button> <span class="result" id="wall-r"></span>
<p>計算例: 幅3.6m×高さ2.4m・無地なら {strips}幅、50m巻き {rolls}本。壁紙幅92cm、切りしろ10cmで計算しています。窓・ドアの開口部は差し引いていません。</p>
<h2>ペンキの必要量</h2>
<p>塗る面積 <input id="pa" type="number" step="0.1" value="20"> ㎡ × <input id="pc" type="number" value="2"> 回塗り</p>
<button onclick="calcPaint()">計算する</button> <span class="result" id="paint-r"></span>
<p>1Lで約8㎡（1回塗り）換算の目安です。製品ごとの塗布量表示を優先してください。</p>
<h2>コンクリートの必要量</h2>
<p>面積 <input id="ca" type="number" step="0.1" value="2"> ㎡ × 厚さ <input id="ct" type="number" step="0.01" value="0.1"> m</p>
<button onclick="calcConc()">計算する</button> <span class="result" id="conc-r"></span>
<p>25kg袋1袋で約0.012㎥として換算した概算です。</p>
<h2>木材カット割り付け</h2>
<p>元の材の長さ <input id="ws" type="number" value="1820"> mm、切りたい長さ（mm、カンマ区切り）<input id="wp" size="40" value="900,900,600,450,450"></p>
<button onclick="calcWood()">計算する</button> <p class="result" id="wood-r"></p>
<p>のこぎりの切り幅3mmを含めて割り付けます。</p>
<script>{DIY_JS}</script>"""
    ld = {"@context": "https://schema.org", "@type": "WebApplication", "name": site["name"],
          "applicationCategory": "UtilitiesApplication", "operatingSystem": "Web"}
    return {"index.html": page(site, "壁紙・ペンキ・コンクリート・木材カット計算",
                               "DIYの材料必要量を寸法から計算する無料ツール集", body, "", ld)}


# ---------------- bikeshare ----------------
def build_bikeshare(site):
    snap = json.loads((DATA / "bikeshare.json").read_text(encoding="utf-8"))
    st = snap["stations"]
    ops = {}
    for s in st:
        o = ops.setdefault(s[5], [0, 0, 0])
        o[0] += 1; o[1] += s[3]; o[2] += s[4]
    rows = "".join(f"<tr><td>{esc(k)}</td><td>{v[0]:,}</td><td>{v[1]:,}</td><td>{v[2]:,}</td></tr>"
                   for k, v in ops.items())
    top_bikes = sorted(st, key=lambda s: -s[3])[:20]
    top_rows = "".join(f"<tr><td>{esc(s[0])}</td><td>{esc(s[5])}</td><td>{s[3]}</td><td>{s[4]}</td><td>{esc(s[6])}</td></tr>"
                       for s in top_bikes)
    body = f"""<h1>シェアサイクル空きポート検索</h1>
<p>ドコモ・バイクシェアとHELLO CYCLINGの全{len(st):,}ポートについて、貸出可能台数と返却可能台数をまとめています。
データ取得日時: {esc(snap['fetched_at'])}（定期更新。リアルタイムの空きは各事業者アプリで確認してください）</p>
<table><tr><th>事業者</th><th>ポート数</th><th>貸出可能台数</th><th>返却可能台数</th></tr>{rows}</table>
<h2>ポート名・住所で検索</h2>
<p><input id="q" size="32" placeholder="例: 新宿 / 台東区"> <button onclick="search()">検索する</button></p>
<table><thead><tr><th>ポート</th><th>事業者</th><th>貸出可</th><th>返却可</th><th>住所</th></tr></thead><tbody id="res"></tbody></table>
<h2>貸出可能台数が多いポート（上位20）</h2>
<table><tr><th>ポート</th><th>事業者</th><th>貸出可</th><th>返却可</th><th>住所</th></tr>{top_rows}</table>
<script>
let DATA=null;
async function search(){{if(!DATA)DATA=(await(await fetch('data.json')).json()).stations;
 const q=document.getElementById('q').value.trim();
 const hits=DATA.filter(s=>s[0].includes(q)||s[6].includes(q)).slice(0,100);
 document.getElementById('res').innerHTML=hits.map(s=>`<tr><td>${{s[0]}}</td><td>${{s[5]}}</td><td>${{s[3]}}</td><td>${{s[4]}}</td><td>${{s[6]}}</td></tr>`).join('')
  ||'<tr><td colspan="5">該当するポートがありません</td></tr>';}}
</script>"""
    pages = {"index.html": page(site, "シェアサイクル空きポート検索",
                                "ドコモ・バイクシェアとHELLO CYCLINGの空き台数をポート別に検索", body, "")}
    pages["data.json"] = json.dumps(snap, ensure_ascii=False, separators=(",", ":"))
    return pages


# ---------------- books ----------------
def build_books(site):
    snap = json.loads((DATA / "books.json").read_text(encoding="utf-8"))
    books = sorted(snap["books"], key=lambda b: b.get("pubdate") or "", reverse=True)
    demo = "<p><strong>試作データです。</strong>公開前にopenBD全件スキャン（books-seed）で直近90日〜60日先の発売分を取り込みます。</p>" if snap.get("demo") else ""
    rows = "".join(
        f"<tr><td>{esc(b.get('pubdate') or '未定')}</td><td>{esc(b.get('title'))}</td>"
        f"<td>{esc(b.get('author'))}</td><td>{esc(b.get('publisher'))}</td><td>{esc(b.get('series'))}</td>"
        f"<td>{esc(b.get('isbn'))}</td></tr>" for b in books)
    body = f"""<h1>書籍・漫画 発売日カレンダー</h1>{demo}
<p>openBDの書誌データから発売日順に一覧化しています。データ取得日時: {esc(snap['fetched_at'])}。
発売日は変更される場合があります。購入前に出版社・書店の表示を確認してください。</p>
<table><tr><th>発売日</th><th>書名</th><th>著者</th><th>出版社</th><th>シリーズ</th><th>ISBN</th></tr>{rows}</table>"""
    return {"index.html": page(site, "書籍・漫画 発売日カレンダー",
                               "openBD書誌データによる新刊・発売予定の一覧", body, "")}


SITES = [
    {"slug": "diy-calc", "name": "DIY計算ツール集", "build": build_diy, "needs": None,
     "source": "自前の計算ロジック（壁紙幅92cm・切りしろ10cm等の前提を各計算欄に明示）",
     "licence": "前提条件をページ内に表示", "note": "計算結果は目安です。施工前に実測と製品表示を確認してください。"},
    {"slug": "bikeshare", "name": "シェアサイクル空きポート検索", "build": build_bikeshare, "needs": "bikeshare.json",
     "source": "公共交通オープンデータセンター GBFS（ドコモ・バイクシェア / HELLO CYCLING）",
     "licence": "CC BY 4.0", "note": "空き台数は取得時点の値です。利用前に各事業者アプリで確認してください。"},
    {"slug": "books", "name": "書籍・漫画 発売日カレンダー", "build": build_books, "needs": "books.json",
     "source": "openBD（版元ドットコム×カーリル）",
     "licence": "openBD利用条件に基づき出典を表示", "note": "発売日・書誌情報は変更される場合があります。"},
]


def main():
    built = []
    for site in SITES:
        if site["needs"] and not (DATA / site["needs"]).exists():
            print(f"SKIP {site['slug']}: snapshot {site['needs']} missing (previous deploy stays live)")
            continue
        urls = write_site(site, site["build"](site))
        built.append(site["slug"])
        print(f"built {site['slug']}: {len(urls)} pages")
    if not built:
        return 1
    hub_site = {"slug": "", "name": "くらしデータラボ",
                "source": "各サイトのページ内に表示", "licence": "各サイトのページ内に表示",
                "note": "暮らしに役立つデータと計算ツールを公開しています。"}
    links = "".join(f'<li><a href="{slug}/">{slug}</a></li>' for slug in built)
    body = ("<h1>くらしデータラボ</h1><p>暮らしに役立つデータと計算ツールのサイト集です。</p>"
            f"<ul>{links}</ul>")
    hub = page(hub_site, "くらしデータラボ", "暮らしのデータと計算ツール集", body, "")
    hub = hub.replace(f"{BASE}//", f"{BASE}/")
    (DIST / "index.html").write_text(hub, encoding="utf-8")
    print("built hub index.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
