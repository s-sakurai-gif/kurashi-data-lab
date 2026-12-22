"""Shared helpers for fortune pages: markdown rendering + result-card creative."""
import html, re
from fortune_content import CONTENT

def esc(x):
    return html.escape(str(x), quote=True)

def _inline(s):
    s = esc(s)
    s = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', s)
    s = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    return s

def md_to_html(md):
    lines = md.splitlines()
    out, i = [], 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip():
            i += 1; continue
        m = re.match(r'^(#{1,4})\s+(.*)$', line)
        if not m and line.startswith('h1: '):
            out.append(f"<h1>{_inline(line[4:])}</h1>"); i += 1; continue
        if m:
            lvl = len(m.group(1))
            out.append(f"<h{lvl}>{_inline(m.group(2))}</h{lvl}>")
            i += 1; continue
        if line.lstrip().startswith('|'):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith('|'):
                rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')])
                i += 1
            rows = [r for r in rows if not all(re.fullmatch(r':?-+:?', c or '-') for c in r)]
            if rows:
                head = "".join(f"<th>{_inline(c)}</th>" for c in rows[0])
                body = "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
                out.append(f'<div class="twrap"><table><tr>{head}</tr>{body}</table></div>')
            continue
        if re.match(r'^\s*[-*]\s+', line):
            items = []
            while i < len(lines) and re.match(r'^\s*[-*]\s+', lines[i]):
                items.append(re.sub(r'^\s*[-*]\s+', '', lines[i])); i += 1
            out.append("<ul>" + "".join(f"<li>{_inline(x)}</li>" for x in items) + "</ul>")
            continue
        if re.match(r'^\s*\d+\.\s+', line):
            items = []
            while i < len(lines) and re.match(r'^\s*\d+\.\s+', lines[i]):
                items.append(re.sub(r'^\s*\d+\.\s+', '', lines[i])); i += 1
            out.append("<ol>" + "".join(f"<li>{_inline(x)}</li>" for x in items) + "</ol>")
            continue
        if line.strip() in ('---', '***'):
            out.append("<hr>"); i += 1; continue
        para = [line]; i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r'^(#{1,4}\s|\||\s*[-*]\s|\s*\d+\.\s)', lines[i]):
            para.append(lines[i].rstrip()); i += 1
        out.append("<p>" + "<br>".join(_inline(x) for x in para) + "</p>")
    return "\n".join(out)

def content_html(slug):
    return md_to_html(CONTENT[slug])

FORTUNE_CSS = """
<style>
.f-tool{background:linear-gradient(160deg,#1b2340,#2b2a55 55%,#3d2c5e);color:#f5f0ff;border-radius:14px;
 padding:1.3rem 1.2rem 1.5rem;margin:1rem 0;box-shadow:0 6px 24px rgba(27,35,64,.35);position:relative;overflow:hidden}
.f-tool:before{content:"✦ ✧ ✦";position:absolute;top:.5rem;right:1rem;color:#e8c87a;letter-spacing:.6rem;font-size:.9rem;opacity:.85}
.f-tool label{color:#f5f0ff}
.f-tool input,.f-tool select{background:#fff}
.f-tool .hint{color:#cfc8ee;font-size:.88rem}
.f-result{margin-top:1rem}
.f-card{background:linear-gradient(165deg,#fffdf5,#fdf3d8);color:#2b2340;border:2px solid #e8c87a;border-radius:16px;
 padding:1.4rem 1.2rem;text-align:center;box-shadow:0 10px 30px rgba(0,0,0,.35),inset 0 0 0 6px #fffdf5,inset 0 0 0 8px #e8c87a;
 max-width:34rem;margin:0 auto;animation:fpop .45s ease}
@keyframes fpop{from{opacity:0;transform:translateY(10px) scale(.98)}to{opacity:1;transform:none}}
.f-card .f-label{color:#8a6d1f;font-size:.85rem;letter-spacing:.25em;margin:0}
.f-card .f-main{font-size:2.6rem;font-weight:800;line-height:1.25;margin:.35rem 0;color:#2b2a55}
.f-card .f-sub{font-size:1.05rem;color:#5b4a8a;margin:.2rem 0}
.f-card .f-detail{text-align:left;font-size:.95rem;margin:.8rem auto 0;max-width:28rem}
.f-card .f-detail table{font-size:.92rem}
.f-moon{width:110px;height:110px;border-radius:50%;margin:.6rem auto;position:relative;overflow:hidden;
 background:#2b2a55;border:2px solid #e8c87a}
.f-moon .lit{position:absolute;top:0;bottom:0;background:radial-gradient(circle at 40% 40%,#fffbe8,#f3df9e)}
.f-note{color:#cfc8ee;font-size:.85rem;text-align:center;margin-top:.8rem}
.f-copy{margin-top:.9rem}
.f-err{color:#ffd9d9;font-weight:700}
</style>
"""

FORTUNE_JS = r"""
const $=id=>document.getElementById(id);
const escH=s=>String(s).replace(/[&<>\"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function fErr(msg){$('r').innerHTML='<p class="f-err" role="alert">'+escH(msg)+'</p>';}
function fCard(label,main,sub,detail,copyText){
  window._copy=copyText||'';
  $('r').innerHTML='<div class="f-result"><div class="f-card"><p class="f-label">'+escH(label)+'</p>'
   +'<p class="f-main">'+main+'</p>'
   +(sub?'<p class="f-sub">'+sub+'</p>':'')
   +(detail?'<div class="f-detail">'+detail+'</div>':'')
   +(copyText?'<p class="f-copy"><button type="button" onclick="fCopy()">結果をコピー</button> <span id="fmsg"></span></p>':'')
   +'</div><p class="f-note">楽しみとしてお読みください。科学的な裏付けのある判定ではありません。</p></div>';
}
function fCopy(){const t=window._copy||'';const done=()=>{const m=$('fmsg');if(m)m.textContent='コピーしました。';};
  if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(done,()=>fFb(t,done));}else fFb(t,done);}
function fFb(t,done){const ta=document.createElement('textarea');ta.value=t;document.body.appendChild(ta);ta.select();
  try{document.execCommand('copy');}catch(e){}ta.remove();done();}
function parseDate(v){
  const m=/^(\d{4})-(\d{2})-(\d{2})$/.exec(v||'');if(!m)return null;
  const y=+m[1],mo=+m[2],d=+m[3];const t=Date.UTC(y,mo-1,d);const dt=new Date(t);
  if(dt.getUTCFullYear()!==y||dt.getUTCMonth()+1!==mo||dt.getUTCDate()!==d)return 'invalid';
  return {y:y,m:mo,d:d,t:t};
}
async function loadData(name){
  const res=await fetch('/fortune-data/'+name);
  if(!res.ok)throw new Error('data');
  return await res.json();
}
"""

def fortune_page(ctx, site, title, desc, form_html, js, jsonld=None):
    title = re.sub(r"\s*\|\s*くらしデータラボ\s*$", "", title)
    content = content_html(site["slug"])
    tool = f'<div class="f-tool">{form_html}<div id="r" aria-live="polite"></div></div>'
    # h1 + intro paragraph first, then the tool, then the rest of chapter 12
    idx = content.find("</p>")
    if idx != -1:
        content = content[:idx+4] + tool + content[idx+4:]
    else:
        content = tool + content
    body = FORTUNE_CSS + content + f"<script>{FORTUNE_JS}{js}</script>"
    return {"index.html": ctx["page"](site, title, desc, body, "", jsonld=jsonld)}
