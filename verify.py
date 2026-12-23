import pathlib,re,json,sys,xml.etree.ElementTree as ET
D=pathlib.Path(__file__).parent/"dist"
tools=sorted([p for p in D.iterdir() if p.is_dir() and (p/"index.html").exists() and p.name not in("admin","category","og","fortune-data")])
def main_text(h):
 m=re.search(r"<main>(.*?)</main>",h,re.S); t=m.group(1) if m else ""
 t=re.split(r"関連サービス",t)[0]; t=re.sub(r"<script.*?</script>|<style.*?</style>","",t,flags=re.S)
 return len(re.sub(r"\s","",re.sub(r"<[^>]+>","",t)))
stats={}; fails=[]
for t in tools:
 h=(t/"index.html").read_text(); stats[t.name]={"chars":main_text(h),"a8":h.count("px.a8.net")+h.count("rpx.a8.net"),"gif":h.count("www10.a8.net/0.gif")}
base={"tools":len(tools),"a8_tools":sum(1 for v in stats.values() if v["gif"]),"a8_links":sum(v["a8"] for v in stats.values()),
 "thin_main_lt1200":sum(1 for v in stats.values() if v["chars"]<1200),"wave0":{k:stats[k]["chars"] for k in ["commuter-pass","tsubo-tatami","iss","prompt-builder","text-tools"]}}
pathlib.Path(__file__).with_name("baseline.json").write_text(json.dumps(base,ensure_ascii=False,indent=1))
print(json.dumps(base,ensure_ascii=False))
# checks
delivered=[D/"index.html",D/"about.html",D/"privacy.html",D/"contact.html",D/"404.html"]+[t/"index.html" for t in tools]+list((D/"category").glob("*/index.html"))
for f in delivered:
 h=f.read_text()
 if "広告配信サービスによる広告は掲載していません" in h: fails.append(f"old:{f}")
 for label in ["運営者情報","プライバシーポリシー","お問い合わせ"]:
  if h.count(f">{label}</a>")<1: fails.append(f"footer {label}:{f}")
 for m in re.findall(r'<a href="https?://(?:px|rpx)\.a8\.net[^>]*>',h):
  if "nofollow sponsored" not in m: fails.append(f"rel:{f}")
 if "関連サービス（広告）" in h and "pr-note" not in h: fails.append(f"prnote:{f}")
 for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>',h,re.S):
  try: json.loads(m)
  except: fails.append(f"jsonld:{f}")
for k,v in base["wave0"].items():
 if v<1200: fails.append(f"wave0 {k} {v}")
sm=(D/"sitemap.xml").read_text(); ET.fromstring(sm)
if sm.count("contact.html")!=1: fails.append("sitemap contact")
if (D/"url-mock").exists(): fails.append("url-mock published")
for f in ["admin/.htaccess","ads.txt","contact.html"]:
 if not (D/f).exists(): fails.append(f"missing {f}")
ht=(D/".htaccess").read_text()
if "Options -Indexes" not in ht: fails.append("htaccess safety")
if "RewriteRule ^url-mock(/.*)?$ / [R=301,L]" not in ht: fails.append("url-mock 301 missing")
for _f in ["index.html","sitemap.xml","llms.txt","robots.txt"]:
 if "url-mock" in (D/_f).read_text(): fails.append(f"url-mock in {_f}")
adm=(D/"admin/index.html").read_text()
if "審査中・未設置メモ" in adm: fails.append("admin memo")
todo=sum(f.read_text().count("【要記入")+f.read_text().count("【要確認") for f in delivered)
print("要記入/要確認 count:",todo)
print("FAIL",len(fails)); [print(x) for x in fails[:30]]
sys.exit(1 if fails else 0)
