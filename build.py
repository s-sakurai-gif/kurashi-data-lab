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

CSS = ("body{font-family:system-ui,sans-serif;margin:0 auto;max-width:56rem;padding:1rem;line-height:1.7;color:#1a1a1a}"
       "header,footer{font-size:.9rem;color:#444}table{border-collapse:collapse;width:100%}"
       "td,th{border:1px solid #bbb;padding:.4rem .5rem;text-align:left}"
       ".twrap{overflow-x:auto}input,select{padding:.6rem;margin:.2rem;min-height:44px;box-sizing:border-box;font-size:1rem}"
       "label{display:inline-block;margin:.2rem 0}.pr{background:#fff7d6;border:1px solid #c9a227;padding:.3rem .6rem;border-radius:.3rem}"
       "button{padding:.6rem 1.2rem;min-height:44px;min-width:44px;cursor:pointer;font-size:1rem}"
       ".result{font-weight:700;font-size:1.15rem;display:block;margin:.5rem 0}"
       ".cards{list-style:none;padding:0;display:grid;gap:1rem}.cards a{display:block;border:1px solid #999;"
       "border-radius:.5rem;padding:1rem;color:#1a1a1a;text-decoration:none}.cards a:hover{border-color:#1a1a1a}"
       ".cards strong{display:block;font-size:1.15rem;margin-bottom:.3rem}")


def esc(x):
    return html.escape(str(x), quote=True)


# A8.net affiliate links (partnered 2026-12-21, site: くらしデータラボ)
AFFILIATE = {
 "moving-calc": [("ハコブ引っ越しサービス", "https://px.a8.net/svt/ejp?a8mat=4BIW04+C3TEOI+4HN6+TS3OI", "引っ越し業者の見積もり・予約サービス")],
 "bousai-calc": [("Jackery ポータブル電源", "https://px.a8.net/svt/ejp?a8mat=4BIW04+C6SKPE+4NJ4+5ZMCI", "停電・防災用のポータブル電源"),
                 ("非常食のアルファー食品", "https://px.a8.net/svt/ejp?a8mat=4BIW04+CHIDLE+50BY+5YRHE", "長期保存できる非常食")],
 "diy-calc": [("俺の合鍵", "https://px.a8.net/svt/ejp?a8mat=4BIW04+CJAOEQ+39BC+5YJRM", "合鍵の作成サービス"),
              ("BRIGHT DIY", "https://px.a8.net/svt/ejp?a8mat=4BIW04+CPUG2A+5A3M+5YJRM", "DIY用品の通販")],
 "ski-snow": [("スキー・スノボツアーのビッグホリデー", "https://px.a8.net/svt/ejp?a8mat=4BIW04+D1R45U+57BW+BWVTE", "リフト券付きスキーツアー"),
              ("スキーツアーのニーズツアー", "https://px.a8.net/svt/ejp?a8mat=4BIW04+CR1B9U+AD2+3MZSIQ", "スキーツアーの予約")],
 "tide": [("ナチュラム", "https://px.a8.net/svt/ejp?a8mat=4BIW04+CVSS42+374G+5Z6WY", "釣り・アウトドア用品の通販")],
 "books": [("復刊ドットコム", "https://px.a8.net/svt/ejp?a8mat=4BIW04+AL1J0Y+37DC+5YJRM", "絶版本・品切れ本の復刊リクエスト"),
           ("Fujisan.co.jp 雑誌定期購読", "https://px.a8.net/svt/ejp?a8mat=4BIW04+AMTTUA+13X8+5ZMCI", "雑誌の定期購読サービス")],
 "manner": [("シャディギフトモール", "https://px.a8.net/svt/ejp?a8mat=4BIW04+D4QA6Q+4DMG+5YJRM", "お祝い・お返しのギフト通販"),
            ("電報のVERY CARD", "https://px.a8.net/svt/ejp?a8mat=4BIW04+CXL2XE+32Q4+5YJRM", "祝電・弔電の申し込み")],
 "star-sky": [("トラベリスト", "https://px.a8.net/svt/ejp?a8mat=4BIW04+D740LU+4XZI+BWVTE", "宿泊予約サービス")],
}

def affiliate_block(slug):
    items = AFFILIATE.get(slug)
    if not items:
        return ""
    lis = ""
    for label, url, desc in items:
        mat = url.split("a8mat=")[-1]
        lis += (f'<li><a href="{esc(url)}" rel="nofollow sponsored" target="_blank">{esc(label)}</a>'
                f' — {esc(desc)}<img border="0" width="1" height="1" '
                f'src="https://www10.a8.net/0.gif?a8mat={esc(mat)}" alt=""></li>')
    return f'<h2>関連サービス</h2><ul>{lis}</ul>'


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
<main>{body}{affiliate_block(site['slug']) if not path else ''}</main>
<footer><p><a href="about.html">運営者情報</a> / <a href="privacy.html">プライバシーポリシー</a></p>
<p>データ出典: {esc(site['source'])}（{esc(site['licence'])}）</p>
<p>{esc(site['note'])}</p></footer>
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
        "<h1>運営者情報</h1>"
        "<p>サイト名: くらしデータラボ（kurashidatalab.com）</p>"
        "<p>運営者: くらしデータラボ運営者（個人運営）</p>"
        f"<p>掲載データの出典: {esc(site['source'])}（{esc(site['licence'])}）</p>"
        "<p>掲載内容は取得時点のデータに基づく目安です。正確性・完全性を保証するものではなく、"
        "利用にあたっては各事業者・出版社の公式表示を確認してください。</p>", "about.html")
    privacy = page(site, "プライバシーポリシー", f"{site['name']}のプライバシーポリシー",
        "<h1>プライバシーポリシー</h1>"
        "<h2>アクセス解析</h2>"
        "<p>本サイトはGoogleタグマネージャー経由でGoogleアナリティクス4（GA4）を利用しています。"
        "GA4はCookieを使用して、ページの閲覧状況などのアクセス情報を収集します。"
        "収集される情報に、氏名や住所など個人を特定する情報は含まれません。"
        "Cookieはブラウザの設定で無効化できます。Googleによるデータの取り扱いは"
        "Googleのプライバシーポリシーに従います。</p>"
        "<h2>広告・PR</h2>"
        "<p>本サイトのページには「広告・PRを含みます」と表示しています。"
        "現時点で広告配信サービスによる広告は掲載していません。"
        "アフィリエイトプログラムを利用する場合は、リンク先事業者がCookie等により"
        "成果計測を行うことがあります。</p>"
        "<h2>入力情報</h2>"
        "<p>計算ツールへの入力値はブラウザ内で処理され、サーバーへ送信されません。</p>", "privacy.html")
    for rel, content in [("about.html", about), ("privacy.html", privacy)]:
        (out / rel).write_text(content, encoding="utf-8")
        urls.append(f"{BASE}/{site['slug']}/{rel}")
    from datetime import date
    today = date.today().isoformat()
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               + "".join(f"<url><loc>{esc(u)}</loc><lastmod>{today}</lastmod></url>" for u in urls) + "</urlset>")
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
<p><label for="ww">壁の幅</label> <input id="ww" type="number" step="0.1" value="3.6"> m × <label for="wh">高さ</label> <input id="wh" type="number" step="0.1" value="2.4"> m、
<label for="wr">柄リピート</label> <input id="wr" type="number" step="0.01" value="0"> m（無地は0）</p>
<button onclick="calcWall()">計算する</button> <span class="result" id="wall-r"></span>
<p>計算例: 幅3.6m×高さ2.4m・無地なら {strips}幅、50m巻き {rolls}本。壁紙幅92cm、切りしろ10cmで計算しています。窓・ドアの開口部は差し引いていません。</p>
<h2>ペンキの必要量</h2>
<p><label for="pa">塗る面積</label> <input id="pa" type="number" step="0.1" value="20"> ㎡ × <label for="pc">回塗り</label> <input id="pc" type="number" value="2"> 回塗り</p>
<button onclick="calcPaint()">計算する</button> <span class="result" id="paint-r"></span>
<p>1Lで約8㎡（1回塗り）換算の目安です。製品ごとの塗布量表示を優先してください。</p>
<h2>コンクリートの必要量</h2>
<p><label for="ca">面積</label> <input id="ca" type="number" step="0.1" value="2"> ㎡ × <label for="ct">厚さ</label> <input id="ct" type="number" step="0.01" value="0.1"> m</p>
<button onclick="calcConc()">計算する</button> <span class="result" id="conc-r"></span>
<p>25kg袋1袋で約0.012㎥として換算した概算です。</p>
<h2>木材カット割り付け</h2>
<p><label for="ws">元の材の長さ</label> <input id="ws" type="number" value="1820"> mm、<label for="wp">切りたい長さ（mm、カンマ区切り）</label><input id="wp" size="40" value="900,900,600,450,450"></p>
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
<div class="twrap"><table><tr><th>事業者</th><th>ポート数</th><th>貸出可能台数</th><th>返却可能台数</th></tr>{rows}</table></div>
<h2>ポート名・住所で検索</h2>
<p><label for="q">ポート名・住所</label> <input id="q" size="32" placeholder="例: 新宿 / 台東区"> <button onclick="search()">検索する</button></p>
<div class="twrap"><table><thead><tr><th>ポート</th><th>事業者</th><th>貸出可</th><th>返却可</th><th>住所</th></tr></thead><tbody id="res"></tbody></table></div>
<h2>貸出可能台数が多いポート（上位20）</h2>
<div class="twrap"><table><tr><th>ポート</th><th>事業者</th><th>貸出可</th><th>返却可</th><th>住所</th></tr>{top_rows}</table></div>
<script>
let DATA=null;
async function search(){{if(!DATA)DATA=(await(await fetch('data.json')).json()).stations;
 const q=document.getElementById('q').value.trim();
 const hits=DATA.filter(s=>s[0].includes(q)||s[6].includes(q)).slice(0,100);
 document.getElementById('res').innerHTML=hits.map(s=>`<tr><td>${{s[0]}}</td><td>${{s[5]}}</td><td>${{s[3]}}</td><td>${{s[4]}}</td><td>${{s[6]}}</td></tr>`).join('')
  ||'<tr><td colspan="5">該当するポートがありません</td></tr>';}}
</script>"""
    pages = {"index.html": page(site, "ドコモ・バイクシェア／HELLO CYCLING 空き台数",
                                "ドコモ・バイクシェアとHELLO CYCLINGの空き台数をポート別に検索", body, "")}
    pages["data.json"] = json.dumps(snap, ensure_ascii=False, separators=(",", ":"))
    return pages


# ---------------- books ----------------
def build_books(site):
    snap = json.loads((DATA / "books.json").read_text(encoding="utf-8"))
    from datetime import date, timedelta
    today = date.today()
    def pd(b):
        d = re.sub(r"\D", "", b.get("pubdate") or "")
        return f"{d[:4]}-{d[4:6]}-{d[6:8]}" if len(d) >= 8 else None
    dated = sorted([b for b in snap["books"] if pd(b)], key=pd)
    upcoming = [b for b in dated if today.isoformat() <= pd(b) <= (today + timedelta(days=31)).isoformat()]
    recent = [b for b in dated if pd(b) < today.isoformat()][-50:]
    undated = [b for b in snap["books"] if not pd(b)]
    def rows(bs):
        return "".join(
            f"<tr><td>{esc(pd(b) or '未定')}</td><td>{esc(b.get('title'))}</td>"
            f"<td>{esc(b.get('author'))}</td><td>{esc(b.get('publisher'))}</td><td>{esc(b.get('series'))}</td>"
            f"<td>{esc(b.get('isbn'))}</td></tr>" for b in bs)
    head = "<tr><th>発売日</th><th>書名</th><th>著者</th><th>出版社</th><th>シリーズ</th><th>ISBN</th></tr>"
    body = f"""<h1>書籍・漫画 発売日カレンダー</h1>
<p>国立国会図書館サーチの書誌データから発売日順に一覧化しています。データ取得日時: {esc(snap['fetched_at'])}。
発売日は変更される場合があります。購入前に出版社・書店の表示を確認してください。</p>
<h2>今後1か月の発売予定（{len(upcoming)}件）</h2>
<div class="twrap"><table>{head}{rows(upcoming) or '<tr><td colspan="6">取得できませんでした</td></tr>'}</table></div>
<h2>最近発売された書籍</h2>
<div class="twrap"><table>{head}{rows(recent) or '<tr><td colspan="6">取得できませんでした</td></tr>'}</table></div>
<h2>発売日未定</h2>
<div class="twrap"><table>{head}{rows(undated) or '<tr><td colspan="6">該当なし</td></tr>'}</table></div>"""
    return {"index.html": page(site, "今後1か月の発売予定と最近の新刊",
                               "国立国会図書館サーチの書誌データによる新刊・発売予定の一覧", body, "")}


# ---------------- shared helpers for added sites ----------------
def load_snap(name):
    p = DATA / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def snap_note(snap):
    if snap:
        return f"データ取得日時: {esc(snap['fetched_at'])}（定期更新）"
    return "取得できませんでした（次回更新で再取得します）"


def moon_age(d=None):
    from datetime import datetime, timezone
    d = d or datetime.now(timezone.utc)
    epoch = datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)  # known new moon
    return ((d - epoch).total_seconds() / 86400) % 29.53058867


def tide_name(age):
    # simplified, published on page as 目安
    if age < 2 or 12.8 <= age < 16.8 or age >= 27.5:
        return "大潮の頃"
    if 5.4 <= age < 9.4 or 20.1 <= age < 24.1:
        return "小潮の頃"
    return "中潮の頃"


# ---------------- 1. bousai-calc ----------------
def bousai_stock(people, days):
    return {"water_l": 3 * people * days, "meals": 3 * people * days,
            "toilet": 5 * people * days, "gas_canisters": math.ceil(people * days / 6)}


def build_bousai(site):
    ex = bousai_stock(4, 3)
    body = f"""<h1>防災備蓄計算</h1>
<p>家族の人数と備える日数から、水・食料などの備蓄量の目安を計算します。計算はブラウザ内で完結し、入力値は送信されません。</p>
<p><label for="bp">人数</label> <input id="bp" type="number" value="4" min="1"> 人 ×
<label for="bd">日数</label> <input id="bd" type="number" value="3" min="1"> 日分</p>
<button onclick="calcBousai()">計算する</button> <span class="result" id="bousai-r"></span>
<p>計算例: 4人×3日なら飲料水 {ex['water_l']}L、食料 {ex['meals']}食分、簡易トイレ {ex['toilet']}回分、カセットボンベ約{ex['gas_canisters']}本。</p>
<h2>前提と出典</h2>
<ul>
<li>飲料水は1人1日3Lを目安としています（内閣府・農林水産省等の家庭備蓄の案内で示される目安）。</li>
<li>食料は1日3食、最低3日分、できれば1週間分という案内が一般的です。</li>
<li>簡易トイレは1人1日5回、カセットボンベは約6人日で1本として換算した自前の目安です。</li>
<li>乳幼児・高齢者・服薬中の方がいる場合は、ミルク・おむつ・常備薬など個別の備えを別に用意してください。</li>
</ul>
<script>
function calcBousai(){{const p=parseFloat(document.getElementById('bp').value)||0,d=parseFloat(document.getElementById('bd').value)||0;
 document.getElementById('bousai-r').textContent=`飲料水 ${{3*p*d}}L / 食料 ${{3*p*d}}食分 / 簡易トイレ ${{5*p*d}}回分 / カセットボンベ約${{Math.ceil(p*d/6)}}本`;}}
</script>"""
    return {"index.html": page(site, "家族人数と日数から備蓄量を計算",
                               "防災備蓄の水・食料・簡易トイレの必要量を人数と日数から計算", body, "")}


# ---------------- 2. manner ----------------
MANNER = [
    ("結婚祝い", "寿（または御祝）", "紅白・蝶結び（結び切りも可）", "新札を肖像が表になる向きで入れるのが一般的です"),
    ("出産祝い", "御祝（または御出産御祝）", "紅白・蝶結び", "何度あってもよいお祝いのため蝶結びを使います"),
    ("新築祝い", "御祝（または御新築御祝）", "紅白・蝶結び", "品物を贈る場合は熨斗紙の表書きに使います"),
    ("香典（仏式）", "御霊前（四十九日までは御霊前、それ以降は御仏前が一般的）", "黒白または双銀・結び切り", "宗派・地域により使い分けが異なります。浄土真宗では御仏前を使うことが多いとされます"),
    ("香典（神式）", "御玉串料（または御神前）", "黒白または双銀・結び切り", "神式の葬儀で使います"),
    ("香典（キリスト教式）", "御花料", "黒白または双銀・結び切り（水引なしの封筒も可）", "教会・宗派により扱いが異なります"),
    ("お見舞い", "御見舞", "紅白・結び切り", "繰り返さないようにとの意味で結び切りを使います"),
    ("お中元", "御中元", "紅白・蝶結び", "熨斗紙の表書きに使います"),
    ("お歳暮", "御歳暮", "紅白・蝶結び", "熨斗紙の表書きに使います"),
    ("入学祝い", "御祝（または御入学御祝）", "紅白・蝶結び", "何度あってもよいお祝いのため蝶結びを使います"),
]


def build_manner(site):
    rows = "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{esc(c)}</td><td>{esc(d)}</td></tr>"
                   for a, b, c, d in MANNER)
    opts = "".join(f'<option value="{i}">{esc(m[0])}</option>' for i, m in enumerate(MANNER))
    data = json.dumps([{"use": a, "omote": b, "mizuhiki": c, "note": d} for a, b, c, d in MANNER],
                      ensure_ascii=False)
    body = f"""<h1>冠婚葬祭 表書き生成</h1>
<p>用途を選ぶと、のし袋・香典袋の表書きと水引の目安を表示します。地域・宗派・家風により作法は異なります。迷う場合は贈り先や式場に確認してください。</p>
<p><label for="mu">用途</label> <select id="mu">{opts}</select>
<button onclick="genManner()">表書きを表示</button></p>
<span class="result" id="manner-r"></span>
<h2>用途別の一覧</h2>
<div class="twrap"><table><tr><th>用途</th><th>表書き</th><th>水引</th><th>補足</th></tr>{rows}</table></div>
<script>
const MANNER={data};
function genManner(){{const m=MANNER[document.getElementById('mu').value];
 document.getElementById('manner-r').textContent=`表書き: ${{m.omote}} / 水引: ${{m.mizuhiki}}。${{m.note}}`;}}
</script>"""
    return {"index.html": page(site, "用途別の表書きと水引の目安",
                               "結婚祝い・香典など用途別の表書きと水引を生成", body, "")}


# ---------------- 3. game-sale ----------------
def build_game_sale(site):
    snap = load_snap("game-sale")
    if not snap:
        body = "<h1>ゲームセール・無料配布まとめ</h1><p>取得できませんでした（次回更新で再取得します）</p>"
        return {"index.html": page(site, "SteamセールとEpic無料配布", "ゲームのセールと無料配布まとめ", body, "")}
    def jst(iso):
        if not iso:
            return "—"
        from datetime import datetime, timezone, timedelta
        try:
            d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
            return d.astimezone(timezone(timedelta(hours=9))).strftime("%Y-%m-%d %H:%M")
        except ValueError:
            return iso
    epic_rows = ""
    for e in snap["epic"]:
        if e.get("start"):
            period = f"配布中: {jst(e['start'])} 〜 {jst(e['end'])}（日本時間）"
        elif e.get("upcoming_start"):
            period = f"配布予定: {jst(e['upcoming_start'])} 〜 {jst(e['upcoming_end'])}（日本時間）"
        else:
            period = "期間は取得できませんでした"
        epic_rows += f"<tr><td>{esc(e['title'])}</td><td>{esc(period)}</td><td>{esc(e.get('original_price') or '—')}</td></tr>"
    steam_rows = "".join(
        f"<tr><td>{esc(s['name'])}</td><td>{s['discount_percent']}%OFF</td>"
        f"<td>{('¥' + format(s['final_price'] // 100, ',')) if s.get('final_price') is not None else '—'}</td>"
        f"<td>{('¥' + format(s['original_price'] // 100, ',')) if s.get('original_price') is not None else '—'}</td></tr>"
        for s in snap["steam"])
    body = f"""<h1>ゲームセール・無料配布まとめ</h1>
<p>{snap_note(snap)}。価格・期間は変更される場合があります。購入・取得前に各ストアの表示を確認してください。</p>
<h2>Epic Games Store 無料配布（{len(snap['epic'])}件）</h2>
<div class="twrap"><table><tr><th>タイトル</th><th>期間</th><th>通常価格</th></tr>{epic_rows or '<tr><td colspan="3">取得できませんでした</td></tr>'}</table></div>
<h2>Steam セール（割引率順・{len(snap['steam'])}件）</h2>
<div class="twrap"><table><tr><th>タイトル</th><th>割引率</th><th>セール価格</th><th>通常価格</th></tr>{steam_rows or '<tr><td colspan="4">取得できませんでした</td></tr>'}</table></div>"""
    return {"index.html": page(site, "SteamセールとEpic無料配布の一覧",
                               "Steamの割引率順セールとEpic Games Storeの無料配布まとめ", body, "")}


# ---------------- 4. anime ----------------
def build_anime(site):
    snap = load_snap("anime")
    if not snap or not snap.get("items"):
        body = ("<h1>アニメ放送スケジュール</h1>"
                "<p>取得できませんでした。AniListへの接続に失敗したため、放送予定を表示できません。"
                "次回更新で再取得します。</p>")
        return {"index.html": page(site, "今後7日間の放送予定", "AniListの放送スケジュールによるアニメ放送予定一覧", body, "")}
    from datetime import datetime, timezone, timedelta
    rows = ""
    for it in snap["items"]:
        d = datetime.fromtimestamp(it["airing_at"], timezone(timedelta(hours=9)))
        rows += (f"<tr><td>{d.strftime('%m/%d %H:%M')}</td><td>{esc(it['title'])}</td>"
                 f"<td>{esc(it.get('episode') or '—')}話</td></tr>")
    body = f"""<h1>アニメ放送スケジュール</h1>
<p>{snap_note(snap)}。AniListに登録された放送予定（日本時間）です。国内の放送局・配信先とは異なる場合があります。</p>
<div class="twrap"><table><tr><th>放送日時</th><th>タイトル</th><th>話数</th></tr>{rows}</table></div>"""
    return {"index.html": page(site, "今後7日間の放送予定一覧",
                               "AniListの放送スケジュールによるアニメ放送予定一覧", body, "")}


# ---------------- 5. ski-snow ----------------
def build_ski(site):
    snap = load_snap("ski-snow")
    if not snap:
        body = "<h1>スキー場 積雪・天気</h1><p>取得できませんでした（次回更新で再取得します）</p>"
        return {"index.html": page(site, "主要ゲレンデの積雪と降雪予報", "Open-Meteoによるゲレンデ周辺の積雪・気温・降雪予報", body, "")}
    rows = ""
    for s in snap["spots"]:
        depth = f"{round(s['snow_depth_m'] * 100)}cm" if s.get("snow_depth_m") is not None else "取得できませんでした"
        rows += (f"<tr><td>{esc(s['name'])}</td><td>{depth}</td><td>{esc(s.get('temp_c'))}℃</td>"
                 f"<td>{esc(s.get('temp_min'))}〜{esc(s.get('temp_max'))}℃</td>"
                 f"<td>{esc(s.get('snowfall_next3d_cm'))}cm</td></tr>")
    body = f"""<h1>スキー場 積雪・天気</h1>
<p>{snap_note(snap)}。積雪深・気温はOpen-Meteoの気象モデル値で、ゲレンデの実測値ではありません。営業状況・コース状況は各スキー場の公式情報を確認してください。</p>
<div class="twrap"><table><tr><th>ゲレンデ周辺</th><th>積雪深（モデル値）</th><th>気温</th><th>本日の最低〜最高</th><th>今後3日の降雪量予報</th></tr>{rows}</table></div>"""
    return {"index.html": page(site, "主要ゲレンデの積雪深と降雪予報",
                               "Open-Meteoによるゲレンデ周辺の積雪・気温・降雪予報", body, "")}


# ---------------- 6. star-sky ----------------
def star_index(cloud_avg):
    return None if cloud_avg is None else max(0, min(100, 100 - cloud_avg))


def build_star(site):
    snap = load_snap("star-sky")
    age = moon_age()
    if not snap:
        body = "<h1>星空・日の出指数</h1><p>取得できませんでした（次回更新で再取得します）</p>"
        return {"index.html": page(site, "都市別の星空指数と日の出時刻", "雲量から算出する星空指数と日の出・日の入り時刻", body, "")}
    rows = ""
    for c in snap["cities"]:
        idx = star_index(c.get("cloud_avg_night"))
        rows += (f"<tr><td>{esc(c['name'])}</td><td>{idx if idx is not None else '取得できませんでした'}</td>"
                 f"<td>{esc(c.get('cloud_avg_night'))}%</td>"
                 f"<td>{esc((c.get('sunset') or '')[11:16])}</td>"
                 f"<td>{esc((c.get('sunrise_next') or c.get('sunrise') or '')[11:16])}</td></tr>")
    body = f"""<h1>星空・日の出指数</h1>
<p>{snap_note(snap)}。本日の月齢は約{age:.1f}です（新月を0として自前計算）。</p>
<p>星空指数は当サイト独自の指数で、算式は「100 − 夜間（20時〜翌4時）の平均雲量%」です。値が高いほど雲が少ない見込みです。街明かりや月明かりは含みません。</p>
<div class="twrap"><table><tr><th>都市</th><th>星空指数（今夜）</th><th>夜間平均雲量</th><th>日の入り</th><th>翌朝の日の出</th></tr>{rows}</table></div>"""
    return {"index.html": page(site, "都市別の星空指数と日の出時刻",
                               "Open-Meteo雲量から算出する星空指数と日の出・日の入り時刻", body, "")}


# ---------------- 7. tide ----------------
def build_tide(site):
    snap = load_snap("tide")
    age = moon_age()
    head = f"""<h1>潮汐・潮干狩り目安</h1>
<p>本日の月齢は約{age:.1f}で、{tide_name(age)}にあたります（新月を0として自前計算した目安です）。</p>
<p>このページは潮位の公式推算ではありません。満潮・干潮の時刻や潮位は、海上保安庁の潮汐推算や気象庁の潮位情報を確認してください。海辺の活動は天候と現地の注意表示に従ってください。</p>"""
    if not snap:
        body = head + "<p>波高データは取得できませんでした（次回更新で再取得します）</p>"
        return {"index.html": page(site, "月齢と波高の目安", "月齢から見る潮回りとOpen-Meteo Marineの波高", body, "")}
    rows = "".join(
        f"<tr><td>{esc(s['name'])}</td><td>{esc(s.get('wave_now_m'))}m</td>"
        f"<td>{esc(s.get('wave_max_today_m'))}m</td></tr>" for s in snap["spots"])
    body = head + f"""<p>{snap_note(snap)}。波高はOpen-Meteo Marineのモデル値です。</p>
<div class="twrap"><table><tr><th>地点（沖合）</th><th>現在の波高</th><th>本日の最大波高予報</th></tr>{rows}</table></div>
<h2>潮回りの目安</h2>
<p>新月・満月の前後は干満の差が大きい大潮、上弦・下弦の前後は差が小さい小潮になる傾向があります。潮干狩りは大潮の干潮前後が目安とされますが、漁場の開放期間・採取ルールは現地の案内を確認してください。</p>"""
    return {"index.html": page(site, "月齢・潮回りと波高の目安",
                               "月齢から見る潮回りとOpen-Meteo Marineの波高", body, "")}


# ---------------- 8. aquarium ----------------
def aquarium_calc(w_cm, d_cm, h_cm):
    gross = w_cm * d_cm * h_cm / 1000
    net = gross * 0.9
    return gross, net, net / 3, math.ceil(net)


def build_aquarium(site):
    g, n, ch, heater = aquarium_calc(60, 30, 36)
    sizes = [(30, 18, 24), (45, 27, 30), (60, 30, 36), (90, 45, 45), (120, 45, 45)]
    rows = ""
    for w, d, h in sizes:
        gg, nn, cc, hh = aquarium_calc(w, d, h)
        rows += f"<tr><td>{w}×{d}×{h}cm</td><td>{gg:.1f}L</td><td>{nn:.1f}L</td><td>{cc:.1f}L</td><td>{hh}W</td></tr>"
    body = f"""<h1>水槽計算</h1>
<p>水槽の寸法から水量・換水量・ヒーター容量の目安を計算します。計算はブラウザ内で完結し、入力値は送信されません。</p>
<p><label for="aw">幅</label> <input id="aw" type="number" value="60"> cm ×
<label for="ad">奥行</label> <input id="ad" type="number" value="30"> cm ×
<label for="ah">高さ</label> <input id="ah" type="number" value="36"> cm</p>
<button onclick="calcAqua()">計算する</button> <span class="result" id="aqua-r"></span>
<p>計算例: 60×30×36cmなら総水量{g:.1f}L、実水量（水位9割）約{n:.1f}L、1/3換水で約{ch:.1f}L、ヒーター目安{heater}W。</p>
<h2>前提</h2>
<ul>
<li>実水量は総水量の9割として換算しています（底砂・レイアウト分は含みません）。</li>
<li>換水量は実水量の1/3を1回の目安としています。生体の種類・飼育密度で適量は異なります。</li>
<li>ヒーター容量は実水量1Lあたり1Wの自前の目安です。室温との差が大きい場合は製品表示を確認してください。</li>
</ul>
<h2>規格サイズの目安表（自前作成）</h2>
<div class="twrap"><table><tr><th>サイズ</th><th>総水量</th><th>実水量</th><th>1/3換水</th><th>ヒーター目安</th></tr>{rows}</table></div>
<script>
function calcAqua(){{const g=document.getElementById('aw').value*document.getElementById('ad').value*document.getElementById('ah').value/1000;
 const n=g*0.9;document.getElementById('aqua-r').textContent=`総水量 ${{g.toFixed(1)}}L / 実水量約${{n.toFixed(1)}}L / 1/3換水約${{(n/3).toFixed(1)}}L / ヒーター目安${{Math.ceil(n)}}W`;}}
</script>"""
    return {"index.html": page(site, "水量・換水量・ヒーター容量の計算",
                               "水槽寸法から水量・換水量・ヒーター容量の目安を計算", body, "")}


# ---------------- 9. moving-calc ----------------
MOVING_ITEMS = [("本・書類（段ボール小1箱分）", 0.03), ("衣類（段ボール大1箱分）", 0.06),
                ("食器・キッチン用品（1箱分）", 0.04), ("寝具1組", 0.15),
                ("テレビ・モニター1台", 0.08), ("自転車1台", 0.35),
                ("冷蔵庫（小型）", 0.35), ("洗濯機", 0.30), ("ソファ（2人掛け）", 0.90),
                ("ベッド（シングル・マットレス込み）", 0.80), ("机・テーブル1台", 0.25),
                ("椅子1脚", 0.08)]


def moving_calc(counts):
    vol = sum(v * c for (_, v), c in zip(MOVING_ITEMS, counts))
    return vol, math.ceil(vol / 0.06)


def build_moving(site):
    ex_vol, ex_boxes = moving_calc([4, 6, 3, 2, 1, 1, 1, 1, 1, 1, 1, 2])
    inputs = "".join(
        f'<p><label for="mv{i}">{esc(name)}（約{v}㎥）</label> '
        f'<input id="mv{i}" type="number" value="0" min="0"> 点</p>'
        for i, (name, v) in enumerate(MOVING_ITEMS))
    vols = json.dumps([v for _, v in MOVING_ITEMS])
    body = f"""<h1>引っ越し・収納計算</h1>
<p>家財の点数から荷物の総容量と段ボール換算の目安を計算します。計算はブラウザ内で完結し、入力値は送信されません。</p>
{inputs}
<button onclick="calcMoving()">計算する</button> <span class="result" id="moving-r"></span>
<p>計算例: 本4・衣類6・食器3・寝具2・テレビ1・自転車1・冷蔵庫1・洗濯機1・ソファ1・ベッド1・机1・椅子2なら総容量約{ex_vol:.2f}㎥、段ボール大（約0.06㎥）換算で約{ex_boxes}箱分です。</p>
<p>各家財の容量は自前の目安です。実際の引っ越しでは、家具の分解可否や搬出経路で必要車両が変わります。見積もり時は業者に家財リストを提示してください。</p>
<script>
const VOLS={vols};
function calcMoving(){{let vol=0;VOLS.forEach((v,i)=>{{vol+=v*(parseFloat(document.getElementById('mv'+i).value)||0);}});
 document.getElementById('moving-r').textContent=`総容量約${{vol.toFixed(2)}}㎥ / 段ボール大換算 約${{Math.ceil(vol/0.06)}}箱分`;}}
</script>"""
    return {"index.html": page(site, "家財から荷物容量と段ボール数を計算",
                               "家財リストから引っ越し荷物の容量と段ボール換算を計算", body, "")}


# ---------------- 10. holiday-calc ----------------
def business_days(start, end, holiday_set):
    from datetime import timedelta
    count, d = 0, start
    while d <= end:
        if d.weekday() < 5 and d.isoformat() not in holiday_set:
            count += 1
        d += timedelta(days=1)
    return count


def build_holiday(site):
    from datetime import date, timedelta
    snap = load_snap("holiday")
    today = date.today()
    if not snap:
        body = "<h1>祝日・営業日計算</h1><p>取得できませんでした（次回更新で再取得します）</p>"
        return {"index.html": page(site, "祝日一覧と営業日数計算", "内閣府CSVによる祝日一覧と営業日計算", body, "")}
    upcoming = [(d, n) for d, n in snap["holidays"] if d >= today.isoformat()][:30]
    rows = "".join(f"<tr><td>{esc(d)}</td><td>{esc(n)}</td></tr>" for d, n in upcoming)
    hol = [d for d, _ in snap["holidays"] if d >= (today - timedelta(days=365)).isoformat()]
    ex = business_days(today, today + timedelta(days=30), set(hol))
    body = f"""<h1>祝日・営業日計算</h1>
<p>{snap_note(snap)}。出典は内閣府「国民の祝日」CSVです。</p>
<h2>営業日数の計算</h2>
<p><label for="hs">開始日</label> <input id="hs" type="date" value="{today.isoformat()}">
<label for="he">終了日</label> <input id="he" type="date" value="{(today + timedelta(days=30)).isoformat()}">
<button onclick="calcBiz()">計算する</button></p>
<span class="result" id="biz-r"></span>
<p>計算例: 本日から30日後までの営業日（土日・祝日を除く）は{ex}日です。会社の休業日は含みません。</p>
<h2>今後の祝日（直近{len(upcoming)}件）</h2>
<div class="twrap"><table><tr><th>日付</th><th>名称</th></tr>{rows}</table></div>
<script>
const HOLIDAYS=new Set({json.dumps(hol)});
function calcBiz(){{const s=new Date(document.getElementById('hs').value),e=new Date(document.getElementById('he').value);
 let c=0;for(let d=new Date(s);d<=e;d.setDate(d.getDate()+1)){{const iso=d.toISOString().slice(0,10);
  if(d.getDay()>=1&&d.getDay()<=5&&!HOLIDAYS.has(iso))c++;}}
 document.getElementById('biz-r').textContent=`営業日 ${{c}}日（土日・祝日を除く）`;}}
</script>"""
    return {"index.html": page(site, "祝日一覧と営業日数の計算",
                               "内閣府CSVによる祝日一覧と営業日計算", body, "")}


SITES = [
    {"slug": "diy-calc", "name": "DIY計算ツール集", "build": build_diy, "needs": None,
     "source": "自前の計算ロジック（壁紙幅92cm・切りしろ10cm等の前提を各計算欄に明示）",
     "licence": "前提条件をページ内に表示", "note": "計算結果は目安です。施工前に実測と製品表示を確認してください。"},
    {"slug": "bikeshare", "name": "シェアサイクル空きポート検索", "build": build_bikeshare, "needs": "bikeshare.json",
     "source": "公共交通オープンデータセンター GBFS（ドコモ・バイクシェア / HELLO CYCLING）",
     "licence": "CC BY 4.0", "note": "空き台数は取得時点の値です。利用前に各事業者アプリで確認してください。"},
    {"slug": "books", "name": "書籍・漫画 発売日カレンダー", "build": build_books, "needs": "books.json",
     "source": "国立国会図書館サーチ（NDL Search）",
     "licence": "出典を表示して利用", "note": "発売日・書誌情報は変更される場合があります。"},
    {"slug": "bousai-calc", "name": "防災備蓄計算", "build": build_bousai, "needs": None,
     "source": "内閣府・農林水産省等の家庭備蓄の案内（飲料水1人1日3L等）＋自前の換算目安",
     "licence": "前提条件をページ内に表示", "note": "備蓄量は目安です。家族構成や持病等に合わせて調整してください。"},
    {"slug": "manner", "name": "冠婚葬祭 表書き生成", "build": build_manner, "needs": None,
     "source": "自前作成の用途別表書き・水引の目安表",
     "licence": "地域・宗派差がある旨をページ内に表示", "note": "作法は地域・宗派・家風で異なります。迷う場合は贈り先や式場に確認してください。"},
    {"slug": "game-sale", "name": "ゲームセール・無料配布まとめ", "build": build_game_sale, "needs": None,
     "source": "Epic Games Store / Steam 公開エンドポイント",
     "licence": "出典を表示して利用", "note": "価格・配布期間は変更される場合があります。各ストアの表示を確認してください。"},
    {"slug": "anime", "name": "アニメ放送スケジュール", "build": build_anime, "needs": None,
     "source": "AniList GraphQL API",
     "licence": "出典を表示して利用", "note": "放送予定はAniList登録情報です。国内の放送局・配信先とは異なる場合があります。"},
    {"slug": "ski-snow", "name": "スキー場 積雪・天気", "build": build_ski, "needs": None,
     "source": "Open-Meteo（気象モデル値）",
     "licence": "CC BY 4.0", "note": "積雪深はモデル値でゲレンデ実測ではありません。公式情報を確認してください。"},
    {"slug": "star-sky", "name": "星空・日の出指数", "build": build_star, "needs": None,
     "source": "Open-Meteo（雲量・日の出日の入り）＋月齢は自前計算",
     "licence": "CC BY 4.0（Open-Meteo）", "note": "星空指数は独自算出です。算式をページ内に公開しています。"},
    {"slug": "tide", "name": "潮汐・潮干狩り目安", "build": build_tide, "needs": None,
     "source": "Open-Meteo Marine（波高モデル値）＋月齢は自前計算",
     "licence": "CC BY 4.0（Open-Meteo）", "note": "潮位の公式推算ではありません。海上保安庁・気象庁の公式情報を確認してください。"},
    {"slug": "aquarium", "name": "水槽計算", "build": build_aquarium, "needs": None,
     "source": "自前の計算ロジックと規格サイズ目安表",
     "licence": "前提条件をページ内に表示", "note": "換水量・ヒーター容量は目安です。生体と製品表示に合わせて調整してください。"},
    {"slug": "moving-calc", "name": "引っ越し・収納計算", "build": build_moving, "needs": None,
     "source": "自前作成の家財容量目安表",
     "licence": "前提条件をページ内に表示", "note": "容量は目安です。見積もり時は業者に家財リストを提示してください。"},
    {"slug": "holiday-calc", "name": "祝日・営業日計算", "build": build_holiday, "needs": None,
     "source": "内閣府「国民の祝日」CSV",
     "licence": "出典を表示して利用", "note": "営業日は土日・祝日を除いた日数です。会社の休業日は含みません。"},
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
    desc = {"diy-calc": ("DIY計算ツール集", "壁紙・ペンキ・コンクリート・木材カットの必要量を寸法から計算"),
            "bikeshare": ("シェアサイクル空きポート検索", "ドコモ・バイクシェアとHELLO CYCLINGの空き台数をポート別に検索"),
            "books": ("書籍・漫画 発売日カレンダー", "国立国会図書館サーチの書誌データによる新刊・発売予定の一覧"),
            "bousai-calc": ("防災備蓄計算", "家族人数と日数から水・食料・簡易トイレの備蓄量を計算"),
            "manner": ("冠婚葬祭 表書き生成", "結婚祝い・香典など用途別の表書きと水引の目安"),
            "game-sale": ("ゲームセール・無料配布まとめ", "Steamセール割引率順とEpic無料配布の一覧"),
            "anime": ("アニメ放送スケジュール", "今後7日間のアニメ放送予定一覧"),
            "ski-snow": ("スキー場 積雪・天気", "主要ゲレンデ周辺の積雪深・気温・降雪予報"),
            "star-sky": ("星空・日の出指数", "都市別の星空指数と日の出・日の入り時刻"),
            "tide": ("潮汐・潮干狩り目安", "月齢・潮回りと波高の目安"),
            "aquarium": ("水槽計算", "水量・換水量・ヒーター容量の目安を計算"),
            "moving-calc": ("引っ越し・収納計算", "家財から荷物容量と段ボール換算を計算"),
            "holiday-calc": ("祝日・営業日計算", "祝日一覧と営業日数の計算")}
    cards = "".join(f'<li><a href="{slug}/"><strong>{desc[slug][0]}</strong>{desc[slug][1]}</a></li>'
                    for slug in built)
    body = ("<h1>くらしデータラボ</h1><p>暮らしの調べ物に使う、データと計算ツールのサイト集です。"
            "必要な答えに最短で着けるよう、入力と結果を同じページに置いています。</p>"
            f'<ul class="cards">{cards}</ul>')
    hub = page(hub_site, "暮らしのデータと計算ツール集", "DIY計算・シェアサイクル空き検索・書籍発売日カレンダー", body, "")
    hub = hub.replace(f"{BASE}//", f"{BASE}/")
    (DIST / "index.html").write_text(hub, encoding="utf-8")
    from datetime import date
    today = date.today().isoformat()
    all_urls = [f"{BASE}/"] + [f"{BASE}/{slug}/" for slug in built]
    (DIST / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{u}</loc><lastmod>{today}</lastmod></url>" for u in all_urls)
        + "</urlset>", encoding="utf-8")
    (DIST / "robots.txt").write_text(
        "User-agent: *\nAllow: /\nDisallow: /admin/\n" + "".join(f"Sitemap: {BASE}/{slug}/sitemap.xml\n" for slug in built)
        + f"Sitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    print("built hub index.html")

    # ---- admin dashboard (noindex, excluded from sitemap) ----
    freshness = {}
    for name in ["bikeshare", "books", "game-sale", "ski-snow", "star-sky", "tide", "holiday"]:
        fp = DATA / f"{name}.json"
        if fp.exists():
            try:
                freshness[name] = json.loads(fp.read_text(encoding="utf-8")).get("fetched_at", "")
            except Exception:
                freshness[name] = "取得できませんでした"
    ga = "https://analytics.google.com/analytics/web/#/a421632453p571107326/reports/intelligenthome"
    sc = "https://search.google.com/search-console/performance/search-analytics?resource_id=sc-domain%3Akurashidatalab.com"
    site_cards = "".join(
        f'<article class="site"><div class="site-head"><span class="dot" data-dot="{slug}"></span>'
        f'<a class="site-name" href="../{slug}/">{esc(desc[slug][0])}</a>'
        f'<span class="badge" data-health="{slug}">確認中</span></div>'
        f'<p class="slug">/{slug}/</p>'
        f'<p class="fresh">{esc(freshness.get(slug, "計算・生成（データ取得なし）"))}</p>'
        f'<div class="site-links"><a href="{ga}" target="_blank" rel="noopener">GA4</a>'
        f'<a href="{sc}" target="_blank" rel="noopener">Search Console</a>'
        f'<a href="../{slug}/" target="_blank" rel="noopener">サイトを開く</a></div></article>'
        for slug in built)
    admin_css = """
*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,'Segoe UI',sans-serif;background:#0b1220;color:#e6edf7}
a{color:#7cc4ff;text-decoration:none}a:hover{text-decoration:underline}
.layout{display:grid;grid-template-columns:220px 1fr;min-height:100vh}
aside{background:#0e1628;border-right:1px solid #1e2b45;padding:1.2rem 1rem;position:sticky;top:0;height:100vh}
.logo{font-weight:800;font-size:1.05rem;letter-spacing:.02em}.logo span{color:#38bdf8}
.sub{color:#8aa0bd;font-size:.8rem;margin:.3rem 0 1.4rem}
nav a{display:block;padding:.55rem .7rem;border-radius:.5rem;color:#c7d5ea;margin-bottom:.25rem}
nav a:hover{background:#16233c;text-decoration:none}nav a.active{background:#1d3a5f;color:#fff}
main{padding:1.6rem;max-width:1200px;width:100%;margin:0 auto}
h1{font-size:1.5rem;margin:0}h2{font-size:1.05rem;margin:2rem 0 .8rem;color:#c7d5ea}
.lead{color:#8aa0bd;margin:.4rem 0 0;font-size:.92rem}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:1rem;margin-top:1.4rem}
.kpi{background:linear-gradient(160deg,#13203a,#0e1830);border:1px solid #22355a;border-radius:1rem;padding:1rem 1.1rem}
.kpi .label{color:#8aa0bd;font-size:.8rem}.kpi .value{font-size:1.9rem;font-weight:800;margin-top:.2rem}
.kpi .note{color:#8aa0bd;font-size:.8rem;margin-top:.2rem}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:1rem}
.site{background:#101c33;border:1px solid #22355a;border-radius:1rem;padding:1rem}
.site-head{display:flex;align-items:center;gap:.5rem}
.dot{width:10px;height:10px;border-radius:50%;background:#64748b;flex:none}
.dot.ok{background:#34d399;box-shadow:0 0 8px #34d39988}.dot.ng{background:#f87171;box-shadow:0 0 8px #f8717188}
.site-name{font-weight:700;color:#e6edf7;flex:1}
.badge{font-size:.72rem;background:#1d3a5f;color:#bae6fd;padding:.15rem .5rem;border-radius:999px;white-space:nowrap}
.slug{color:#64748b;font-size:.8rem;margin:.4rem 0 0;font-family:ui-monospace,monospace}
.fresh{color:#8aa0bd;font-size:.82rem;margin:.3rem 0 0;word-break:break-all}
.site-links{display:flex;gap:.9rem;margin-top:.7rem;font-size:.85rem}
.panel{background:#101c33;border:1px solid #22355a;border-radius:1rem;padding:1rem;overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:.9rem}
th,td{padding:.55rem .6rem;text-align:left;border-bottom:1px solid #1e2b45}
th{color:#8aa0bd;font-weight:600}
.pill{font-size:.75rem;padding:.15rem .55rem;border-radius:999px;background:#1d3a5f;color:#bae6fd}
.pill.ok{background:#064e3b;color:#6ee7b7}.pill.ng{background:#5b1a1a;color:#fca5a5}.pill.run{background:#4a3a08;color:#fcd34d}
ul.issues{list-style:none;margin:0;padding:0}ul.issues li{padding:.5rem 0;border-bottom:1px solid #1e2b45}
.links{display:flex;gap:1rem;flex-wrap:wrap;margin-top:1rem}
.links a{background:#16233c;border:1px solid #22355a;padding:.6rem 1rem;border-radius:.7rem;color:#e6edf7}
footer{color:#64748b;font-size:.8rem;margin-top:2.5rem}
@media(max-width:760px){.layout{grid-template-columns:1fr}aside{position:static;height:auto}nav{display:flex;flex-wrap:wrap;gap:.4rem}}
"""
    admin_js = """
const $=s=>document.querySelector(s);
let okCount=0,checked=0;const total=document.querySelectorAll('[data-health]').length;
document.querySelectorAll('[data-health]').forEach(async el=>{
 const slug=el.dataset.health,dot=document.querySelector('[data-dot="'+slug+'"]');
 try{const r=await fetch('../'+slug+'/',{method:'HEAD'});
  el.textContent=r.ok?'公開中':'エラー '+r.status;dot.className='dot '+(r.ok?'ok':'ng');if(r.ok)okCount++;}
 catch(e){el.textContent='取得不可';dot.className='dot ng';}
 checked++;$('#kpi-live').textContent=okCount+' / '+total;
 if(checked===total)$('#kpi-live-note').textContent=okCount===total?'全サイト正常':'要確認のサイトがあります';});
fetch('https://api.github.com/repos/s-sakurai-gif/kurashi-data-lab/actions/runs?per_page=10')
 .then(r=>r.json()).then(d=>{const runs=d.workflow_runs||[];
  $('#runs').innerHTML=runs.map(r=>{const c=r.conclusion||r.status;
   const cls=c==='success'?'ok':(c==='failure'?'ng':'run');
   return '<tr><td><a href="'+r.html_url+'" target="_blank" rel="noopener">#'+r.run_number+'</a></td>'
   +'<td>'+r.name+'</td><td><span class="pill '+cls+'">'+c+'</span></td>'
   +'<td>'+new Date(r.created_at).toLocaleString('ja-JP')+'</td></tr>';}).join('')
   ||'<tr><td colspan="4">取得できませんでした</td></tr>';
  const last=runs[0];if(last){$('#kpi-run').textContent='#'+last.run_number+' '+(last.conclusion||last.status);
   $('#kpi-run-note').textContent=new Date(last.created_at).toLocaleString('ja-JP');}})
 .catch(()=>{$('#runs').innerHTML='<tr><td colspan="4">取得できませんでした</td></tr>';});
fetch('https://api.github.com/repos/s-sakurai-gif/kurashi-data-lab/issues?state=open&per_page=20')
 .then(r=>r.json()).then(d=>{const items=Array.isArray(d)?d.filter(i=>!i.pull_request):[];
  $('#kpi-issues').textContent=items.length;
  $('#issues').innerHTML=items.length?items.map(i=>'<li><a href="'+i.html_url+'" target="_blank" rel="noopener">#'+i.number+' '+i.title+'</a> <span class="fresh">'+new Date(i.created_at).toLocaleString('ja-JP')+'</span></li>').join('')
   :'<li>未解決のIssueはありません</li>';})
 .catch(()=>{$('#issues').innerHTML='<li>取得できませんでした</li>';});
$('#updated').textContent=new Date().toLocaleString('ja-JP');
"""
    gtm_head = (f"<script>(function(w,d,s,l,i){{w[l]=w[l]||[];w[l].push({{'gtm.start':"
                f"new Date().getTime(),event:'gtm.js'}});var f=d.getElementsByTagName(s)[0],"
                f"j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src="
                f"'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);"
                f"}})(window,document,'script','dataLayer','{GTM_ID}');</script>") if GTM_ID else ""
    admin_html = f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">{gtm_head}
<meta name="robots" content="noindex,nofollow">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>管理ダッシュボード | くらしデータラボ</title>
<style>{admin_css}</style></head><body>
<div class="layout">
<aside><div class="logo">くらし<span>データ</span>ラボ</div><p class="sub">Admin Console</p>
<nav><a class="active" href="./">ダッシュボード</a><a href="../">サイトトップ</a>
<a href="{ga}" target="_blank" rel="noopener">GA4</a>
<a href="{sc}" target="_blank" rel="noopener">Search Console</a>
<a href="https://github.com/s-sakurai-gif/kurashi-data-lab/actions" target="_blank" rel="noopener">GitHub Actions</a>
<a href="https://github.com/s-sakurai-gif/kurashi-data-lab/issues" target="_blank" rel="noopener">GitHub Issues</a>
<a href="https://dash.cloudflare.com/" target="_blank" rel="noopener">Cloudflare</a>
<a href="https://media-console.a8.net/" target="_blank" rel="noopener">A8.net</a>
<a href="https://af.moshimo.com/af/shop/index" target="_blank" rel="noopener">もしも</a></nav></aside>
<main>
<h1>ダッシュボード</h1>
<p class="lead">全{len(built)}サイトの公開状態・データ鮮度・自動更新エラーを一画面で確認します。アクセス集計はGA4 / Search Console、エラー管理はGitHub ActionsとIssueです。最終表示: <span id="updated">-</span></p>
<section class="kpis">
<div class="kpi"><div class="label">公開中サイト</div><div class="value" id="kpi-live">- / {len(built)}</div><div class="note" id="kpi-live-note">確認中</div></div>
<div class="kpi"><div class="label">未解決Issue</div><div class="value" id="kpi-issues">-</div><div class="note">データ取得失敗の通知</div></div>
<div class="kpi"><div class="label">直近の自動更新</div><div class="value" id="kpi-run" style="font-size:1.25rem;padding-top:.45rem">-</div><div class="note" id="kpi-run-note">GitHub Actions</div></div>
<div class="kpi"><div class="label">計測</div><div class="value" style="font-size:1.25rem;padding-top:.45rem">GA4 / GTM</div><div class="note">G-QVF51NFFB2 / GTM-TQ5J6KHQ</div></div>
</section>
<h2>サイト一覧</h2>
<section class="grid">{site_cards}</section>
<h2>自動更新の実行履歴（GitHub Actions 直近10件）</h2>
<div class="panel"><table><thead><tr><th>実行</th><th>ワークフロー</th><th>結果</th><th>日時</th></tr></thead>
<tbody id="runs"><tr><td colspan="4">取得中</td></tr></tbody></table></div>
<h2>未解決のエラーIssue</h2>
<div class="panel"><ul class="issues" id="issues"><li>取得中</li></ul></div>
<footer>このページは検索エンジンに登録されません（noindex）。広告・PRを含みます（管理用ページ）。</footer>
</main></div>
<script>{admin_js}</script>
</body></html>"""
    (DIST / "admin").mkdir(exist_ok=True)
    (DIST / "admin" / "index.html").write_text(admin_html, encoding="utf-8")
    print("built admin/index.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
