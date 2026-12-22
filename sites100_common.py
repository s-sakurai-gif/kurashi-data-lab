"""Shared helpers for the 100-site expansion modules (sites100_a..d).

Each module exposes register(ctx) -> (sites, desc) where ctx is a dict with
page/esc/load_snap/snap_note from build.py. Site dicts follow build.py SITES
shape: slug/name/build/needs/source/licence/note. desc maps slug -> (name, blurb).
"""
import html, json


def esc(x):
    return html.escape(str(x), quote=True)


def table(headers, rows):
    head = "".join(f"<th>{esc(h)}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f'<div class="twrap"><table><tr>{head}</tr>{body}</table></div>'


def search_box(table_id="data-table", label="キーワードで検索", placeholder=""):
    return (f'<p><label for="q-{table_id}">{esc(label)}</label> '
            f'<input id="q-{table_id}" size="24" placeholder="{esc(placeholder)}"> '
            f'<button onclick="filterTable(\'{table_id}\')">検索する</button></p>'
            "<script>function filterTable(id){const q=document.getElementById('q-'+id).value.trim();"
            "document.querySelectorAll('#'+id+' tr').forEach((tr,i)=>{if(i===0)return;"
            "tr.style.display=tr.textContent.includes(q)?'':'none';});}</script>")


def table_with_id(table_id, headers, rows):
    head = "".join(f"<th>{esc(h)}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f'<div class="twrap"><table id="{table_id}"><tr>{head}</tr>{body}</table></div>'


def calc_site(ctx, site, title, desc, intro, form_html, result_id, example, premises, js, extra=""):
    """Standard calculator page: intro, form, result, worked example, premises."""
    prem = "".join(f"<li>{p}</li>" for p in premises)
    body = (f"<h1>{esc(site['name'])}</h1><p>{intro}</p>{form_html}"
            f'<span class="result" id="{result_id}"></span>{extra}'
            f"<h2>計算例</h2><p>{example}</p>"
            f"<h2>前提と出典</h2><ul>{prem}</ul>"
            "<p>計算はブラウザ内で完結し、入力値は送信されません。</p>"
            f"<script>{js}</script>")
    return {"index.html": ctx["page"](site, title, desc, body, "")}


def list_site(ctx, site, title, desc, intro, headers, rows, notes=(), search=True):
    note_html = "".join(f"<p>{n}</p>" for n in notes)
    body = (f"<h1>{esc(site['name'])}</h1><p>{intro}</p>"
            + (search_box() if search else "")
            + table_with_id("data-table", headers, rows) + note_html)
    return {"index.html": ctx["page"](site, title, desc, body, "")}


def snap_site(ctx, site, snap_name, title, desc, intro, headers, row_fn, notes=(), limit=200):
    """List page backed by a fetch snapshot; graceful when missing."""
    snap = ctx["load_snap"](snap_name)
    if not snap:
        body = (f"<h1>{esc(site['name'])}</h1><p>{intro}</p>"
                "<p>取得できませんでした（次回更新で再取得します）</p>")
        return {"index.html": ctx["page"](site, title, desc, body, "")}
    items = snap.get("items", [])
    rows = [row_fn(it) for it in items[:limit]]
    note_html = "".join(f"<p>{n}</p>" for n in notes)
    body = (f"<h1>{esc(site['name'])}</h1><p>{ctx['snap_note'](snap)}。{intro}"
            f"掲載{len(rows)}件です。</p>"
            + search_box() + table_with_id("data-table", headers, rows) + note_html)
    return {"index.html": ctx["page"](site, title, desc, body, "")}
