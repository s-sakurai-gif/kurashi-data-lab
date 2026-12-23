"""No.1 都道府県別 最低賃金の一覧と年別推移（/pref-minimum-wage/）。

仕様: docs/kurashidatalab/new-pages/specs/batch-01.md 「# 1.」。
データは np_data/p01/min-wage.json（厚労省公表物から np_data/p01/build_data.py で生成）。
画面の部品は np_data/p01/web/（lib.js=純粋な関数, app.js=画面の動き）、グラフは同梱の uPlot 1.6.32。
"""
import datetime
import json
import pathlib
import re
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "np_data" / "p01"
SLUG = "pref-minimum-wage"
BASE = "https://kurashidatalab.com"
TODAY_TZ = datetime.timezone(datetime.timedelta(hours=9))

SRC_PAGES = [
    "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/koyou_roudou/roudoukijun/minimumichiran/",
    "https://www.mhlw.go.jp/stf/newpage_75950.html",
]
LICENSE_URL = "https://www.digital.go.jp/resources/open_data/public_data_license_v1.0"

# 令和8年度の答申発表（2026-09-03・厚労省）。取り込んだ値と突き合わせる
ANNOUNCED_R8 = {
    "max": 1280, "min": 1085, "ratio": 84.8, "avg": 1177, "avg_prev": 1121, "avg_inc": 56,
    "inc_range": (54, 65), "eff_range": ("2026-10-01", "2026-12-02"),
    "inc_dist": {65: 1, 64: 1, 63: 2, 62: 2, 61: 4, 60: 4, 59: 5, 58: 4, 57: 7, 56: 11, 55: 3, 54: 3},
}
ALLOW_DECREASE = {}  # {(県コード, 年度): 理由}  過去に下がった事実が確認できたときだけ書く


# ---------------------------------------------------------------- 計算（lib.js と同じ式）
def half_up(n, d):
    """n/d を四捨五入した整数（正の d）"""
    return (2 * n + d) // (2 * d)


def yoy_pct(cur, prev):
    """前年比(%)を小数1位に四捨五入（lib.js の yoyPct と同じ）"""
    return half_up((cur - prev) * 1000, prev) / 10


def wareki(y):
    return "令和元" if y == 2019 else (f"令和{y-2018}" if y >= 2019 else f"平成{y-1988}")


def fmt_date(iso):
    y, m, d = iso.split("-")
    return f"{y}年{int(m)}月{int(d)}日"


def state_of(today, eff):
    if not eff:
        return "発効日未定"
    return "発効済" if today >= eff else "発効予定"


def kata_to_hira(s):
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in s)


def normalize(s):
    return re.sub(r"[\s　]+", "", kata_to_hira(unicodedata.normalize("NFKC", s))).lower()


# ---------------------------------------------------------------- データ検査（失敗したら公開しない）
def validate_data(data, latest_checks=True):
    prefs = data["prefs"]
    meta = data["meta"]
    errs = []
    if len(prefs) != 47:
        errs.append(f"47県そろっていない: {len(prefs)}")
    codes = [p["code"] for p in prefs]
    if sorted(codes) != [f"{i:02d}" for i in range(1, 48)] or len(set(codes)) != len(codes):
        errs.append("県コードが01〜47で重複なし、になっていない")
    fy = meta["fy_latest"]
    years = sorted(int(y) for y in prefs[0]["hist"]) if prefs else []
    for p in prefs:
        if not re.fullmatch(r"[ぁ-ゖー]+", p.get("kana", "")):
            errs.append(f"{p.get('name')}: kana がひらがなのみになっていない")
        if sorted(int(y) for y in p["hist"]) != years:
            errs.append(f"{p['name']}: 年度がそろっていない")
        if str(fy) not in p["hist"]:
            errs.append(f"{p['name']}: 最新年度({fy})が無い")
        prev = None
        for y in years:
            h = p["hist"].get(str(y))
            if h is None:
                continue
            w = h.get("w")
            if not isinstance(w, int) or isinstance(w, bool) or not 500 <= w <= 2000:
                errs.append(f"{p['name']} {y}: w が整数500〜2000ではない: {w}")
                continue
            d = h.get("d")
            if d is not None:
                try:
                    datetime.date.fromisoformat(d)
                    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
                        raise ValueError
                except Exception:
                    errs.append(f"{p['name']} {y}: 発効日が不正: {d}")
            if prev is not None:
                diff = w - prev
                if diff < 0 and (p["code"], y) not in ALLOW_DECREASE:
                    errs.append(f"{p['name']} {y}: 前年より下がっている ({prev}→{w})")
                if diff > 100 or (diff < 0 and (p["code"], y) not in ALLOW_DECREASE):
                    if diff > 100:
                        errs.append(f"{p['name']} {y}: 前年差が100円超 ({diff})")
            prev = w
    if latest_checks and not errs:
        na = meta["national_avg"]
        if na[str(fy)] - na[str(fy - 1)] != ANNOUNCED_R8["avg_inc"] or na[str(fy)] != ANNOUNCED_R8["avg"]:
            errs.append(f"全国加重平均が厚労省発表と合わない: {na[str(fy)]} / 差 {na[str(fy)] - na[str(fy-1)]}")
        ws = [p["hist"][str(fy)]["w"] for p in prefs]
        incs = [p["hist"][str(fy)]["w"] - p["hist"][str(fy - 1)]["w"] for p in prefs]
        if max(ws) != ANNOUNCED_R8["max"] or min(ws) != ANNOUNCED_R8["min"]:
            errs.append(f"最高額・最低額が発表と合わない: {max(ws)} / {min(ws)}")
        if round(min(ws) / max(ws) * 100 + 1e-9, 1) != ANNOUNCED_R8["ratio"]:
            errs.append("最高額に対する最低額の比が発表と合わない")
        if (min(incs), max(incs)) != ANNOUNCED_R8["inc_range"]:
            errs.append(f"上げ幅の範囲が発表と合わない: {min(incs)}〜{max(incs)}")
        dist = {}
        for i in incs:
            dist[i] = dist.get(i, 0) + 1
        if dist != ANNOUNCED_R8["inc_dist"]:
            errs.append(f"引上げ額の県数の分布が発表と合わない: {dist}")
        effs = [p["hist"][str(fy)].get("d") for p in prefs]
        if None in effs or (min(effs), max(effs)) != ANNOUNCED_R8["eff_range"]:
            errs.append(f"発効日の範囲が発表と合わない: {min(e for e in effs if e)}〜{max(e for e in effs if e)}")
    if errs:
        raise ValueError("データ検査に失敗: " + " / ".join(errs[:10]))
    return True


def load():
    data = json.loads((DATA_DIR / "min-wage.json").read_text(encoding="utf-8"))
    validate_data(data)
    tiles = json.loads((DATA_DIR / "tilegrid.json").read_text(encoding="utf-8"))
    return data, tiles


# ---------------------------------------------------------------- 画面の部品
CSS = r"""
.t-src a,.t-src{overflow-wrap:anywhere;word-break:break-all}
main a{overflow-wrap:anywhere}
.t-lead{margin:.4rem 0 1rem}
.t-sum{display:grid;gap:.7rem;grid-template-columns:repeat(3,1fr);margin:1rem 0 1.4rem}
.t-card{border:1px solid var(--line);border-radius:var(--radius);padding:.8rem .9rem;background:#fafcfc}
.t-card .t-k{display:block;font-size:.85rem;color:var(--sub)}
.t-card .t-v{display:block;font-size:1.55rem;font-weight:700;color:#b12704;line-height:1.3;margin:.1rem 0}
.t-card .t-s{display:block;font-size:.88rem;color:var(--sub)}
.t-filter{display:flex;flex-wrap:wrap;gap:.3rem 1rem;align-items:flex-end;margin:.6rem 0}
.t-filter div{display:flex;flex-direction:column}
.t-note{color:var(--sub);font-size:.9rem;margin:.4rem 0}
#t-table{min-width:36rem}
#t-table td.n,#t-table th.n{text-align:right;font-variant-numeric:tabular-nums}
#t-table tr[hidden]{display:none}
#t-table th[aria-sort]{white-space:nowrap}
#t-table th[aria-sort=ascending] .t-sort::after{content:" ▲"}
#t-table th[aria-sort=descending] .t-sort::after{content:" ▼"}
.t-sort{all:unset;cursor:pointer;font-weight:700;color:var(--accent);min-height:44px;display:inline-flex;align-items:center}
.t-sort:focus-visible{outline:3px solid #c7e8ee;outline-offset:2px}
.t-map{list-style:none;padding:0;margin:.6rem 0;display:grid;grid-template-columns:repeat(13,1fr);gap:2px;max-width:34rem}
.t-tile{aspect-ratio:1;display:flex;flex-direction:column;align-items:center;justify-content:center;border-radius:3px;margin:0;line-height:1.15;overflow:hidden}
.t-tn{font-size:9px;font-weight:700;white-space:nowrap}.t-tv{font-size:8px;font-variant-numeric:tabular-nums}
.t-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.t-b0{background:#dff1f4;color:#0f1111}.t-b1{background:#b5dde5;color:#0f1111}.t-b2{background:#7cc0d0;color:#0f1111}
.t-b3{background:#1f7a92;color:#fff}.t-b4{background:#0b5a70;color:#fff}
.t-legend{list-style:none;display:flex;flex-wrap:wrap;gap:.3rem 1rem;padding:0;margin:.4rem 0;font-size:.88rem}
.t-sw{display:inline-block;width:1rem;height:1rem;border-radius:2px;vertical-align:-.2rem;margin-right:.3rem;border:1px solid #9aa}
.t-pickbox{border:1px solid var(--line);border-radius:var(--radius);padding:.5rem .8rem;margin:.6rem 0}
.t-pick{display:grid;grid-template-columns:repeat(auto-fill,minmax(7.5rem,1fr));max-height:11rem;overflow-y:auto;gap:0 .6rem}
.t-chk{font-weight:400;margin:0;display:flex;align-items:center;gap:.3rem;min-height:36px}
.t-chart{min-height:200px;margin:.6rem 0}
.t-chart .u-legend{font-size:.85rem}
.t-histtbl{font-size:.88rem;font-variant-numeric:tabular-nums}
.t-histtbl td,.t-hist td{text-align:right}
.t-hist{font-size:.82rem;min-width:46rem}
details>summary{cursor:pointer;min-height:44px;display:flex;align-items:center;font-weight:600;color:var(--accent)}
.t-tabs{display:flex;flex-wrap:wrap;gap:.4rem;margin:.8rem 0 0}
.t-tabs [role=tab]{background:#fff;border:1px solid var(--line);border-radius:8px 8px 0 0;box-shadow:none;padding:.5rem .9rem}
.t-tabs [role=tab][aria-selected=true]{background:var(--btn);border-color:#fcd200;font-weight:700}
.t-panel{border:1px solid var(--line);border-radius:0 8px 8px 8px;padding:.8rem 1rem 1rem}
.t-panel[hidden]{display:none}
.t-field{display:flex;flex-direction:column;margin:.3rem 0 .6rem}
.t-err{color:#b12704;font-weight:700;margin:.6rem 0;padding:.5rem .8rem;border:1px solid #b12704;border-radius:6px;background:#fff6f4}
.t-err[hidden]{display:none}
.t-judges{list-style:none;padding:0;margin:.8rem 0}
.t-judges .result{font-size:1.1rem;margin:.1rem 0 .6rem}
.t-lab{font-size:.9rem;color:var(--sub)}
.t-dl{display:grid;grid-template-columns:auto 1fr;gap:.2rem .8rem;margin:.6rem 0}
.t-dl dt{color:var(--sub)}.t-dl dd{margin:0;font-weight:700}
.t-faq dt{font-weight:700;margin-top:1rem}.t-faq dd{margin:.3rem 0 0}
@media(max-width:640px){.t-sum{grid-template-columns:1fr}.t-filter div,.t-filter input,.t-filter select{width:100%}
.t-tn{font-size:9px}.t-tv{font-size:7.5px}.t-l3 .t-tn{font-size:7px;letter-spacing:-.5px}}
@media(min-width:641px){.t-tn{font-size:12px}.t-tv{font-size:11px}}
"""


def _faq():
    return [
        ("最低賃金とは何ですか。地域別と特定（産業別）の違いは？",
         "最低賃金は、使用者が労働者に支払わなければならない賃金の最低額を定めたものです。都道府県ごとに決まる「地域別最低賃金」は、その県内で働く労働者とその使用者に適用されます。"
         "このほか、特定の産業について上乗せして定められる「特定最低賃金（産業別）」があり、地域別と特定の両方が適用される場合は、高いほうの額を下回ってはいけません。このページの一覧は地域別最低賃金です。"),
        ("最低賃金を下回っていたらどうなりますか？",
         "最低賃金額に満たない賃金の定めは、その部分が無効になり、最低賃金額と同額の定めをしたものとみなされます（最低賃金法）。そのため差額の支払いを求めることができます。"
         "気になるときは、勤務先の所在地を管轄する労働基準監督署や都道府県労働局に相談できます。このページは個別の紛争や違反の有無を判断するものではありません。"),
        ("パート・アルバイト・学生・試用期間にも適用されますか？",
         "適用されます。雇用形態にかかわらず、パート、アルバイト、学生アルバイトも対象です。試用期間中などに最低賃金より低い額で働いてもらう「減額の特例」を使うには、都道府県労働局長の許可が必要です。"),
        ("通勤手当や残業代は最低賃金に含まれますか？",
         "含まれません。最低賃金と比べるときは、通勤手当・家族手当・精皆勤手当・時間外や休日の割増賃金など、比較の対象から除く賃金があります。月給制の場合は、比較の対象になる月給を月平均の所定労働時間で割って時給に直してから比べます。"
         "このページのタブBは、その考え方で換算しています。"),
        ("最低賃金はいつ変わりますか。県で発効日が違うのはなぜですか？",
         "毎年夏に中央最低賃金審議会が引上げ額の目安を示し、これを参考に各都道府県の地方最低賃金審議会が審議して答申します。答申のあと、異議申出の手続を経て労働局長が決定するため、県ごとの手続の進み方で発効日がずれます。"
         "令和8年度の発効日は、県によって2026年10月1日から12月2日までの間です（厚生労働省の公表による）。"),
    ]


def _fmt(n):
    return f"{n:,}"


def build(site, ctx=None):
    data, tiles = load()
    meta, prefs = data["meta"], data["prefs"]
    fy = meta["fy_latest"]
    k, kp = str(fy), str(fy - 1)
    now = datetime.datetime.now(TODAY_TZ)
    today = now.date().isoformat()
    era = wareki(fy)
    years = sorted(int(y) for y in prefs[0]["hist"])
    blocks = ["全国", "北海道", "東北", "関東", "甲信越・北陸", "東海", "近畿", "中国", "四国", "九州・沖縄"]

    ws = {p["code"]: p["hist"][k]["w"] for p in prefs}
    mx, mn = max(ws.values()), min(ws.values())
    mx_names = "・".join(p["name"] for p in prefs if ws[p["code"]] == mx)
    mn_names = "・".join(p["name"] for p in prefs if ws[p["code"]] == mn)
    incs = [p["hist"][k]["w"] - p["hist"][kp]["w"] for p in prefs]
    pcts = [yoy_pct(p["hist"][k]["w"], p["hist"][kp]["w"]) for p in prefs]
    na, nap = meta["national_avg"][k], meta["national_avg"][kp]

    title = f"都道府県別 最低賃金の一覧（{era}年度）｜前年差・発効日・年別推移 | くらしデータラボ"
    desc = ("全国47都道府県の地域別最低賃金を、前年からの上げ幅と発効日つきで並べ替えできる一覧です。"
            "年別の推移グラフと、時給が最低賃金を下回っていないかの確認欄つき。出典は厚生労働省。")

    # 要約帯
    sumband = (
        '<div class="t-sum" id="t-sum">'
        f'<div class="t-card"><span class="t-k">全国加重平均（厚労省発表）</span><span class="t-v">{_fmt(na)}円</span>'
        f'<span class="t-s">前年から{na-nap}円増（{era}年度）</span></div>'
        f'<div class="t-card"><span class="t-k">最高額／最低額の県</span><span class="t-v">{_fmt(mx)}円／{_fmt(mn)}円</span>'
        f'<span class="t-s">最高 {mx_names}・最低 {mn_names}</span></div>'
        f'<div class="t-card"><span class="t-k">前年からの上げ幅</span><span class="t-v">{min(incs)}〜{max(incs)}円</span>'
        f'<span class="t-s">前年比 {min(pcts):.1f}〜{max(pcts):.1f}%（47県）</span></div></div>')

    # 一覧表（JSなしでも読める静的な47行）
    trs = []
    for p in prefs:
        h, hp = p["hist"][k], p["hist"][kp]
        diff = h["w"] - hp["w"]
        pct = yoy_pct(h["w"], hp["w"])
        eff = h.get("d") or ""
        trs.append(
            f'<tr data-code="{p["code"]}" data-name="{p["name"]}" data-kana="{p["kana"]}" data-block="{p["block"]}" '
            f'data-w="{h["w"]}" data-diff="{diff}" data-pct="{pct:.1f}" data-eff="{eff}">'
            f'<th scope="row">{p["name"]}</th><td class="n">{_fmt(h["w"])}</td><td class="n">{diff:+d}</td>'
            f'<td class="n">{pct:.1f}</td><td>{fmt_date(eff) if eff else "未定"}</td>'
            f'<td class="t-state">{state_of(today, eff)}</td></tr>')
    table = (
        '<div class="twrap"><table id="t-table"><caption class="t-note">'
        f'{era}年度（{fy}年度）の地域別最低賃金。前年差・前年比は当サイトの計算です。</caption><thead><tr>'
        '<th scope="col" data-key="code">都道府県</th><th scope="col" class="n" data-key="w">最低賃金（円）</th>'
        '<th scope="col" class="n" data-key="diff">前年差（円）</th><th scope="col" class="n" data-key="pct">前年比（%）</th>'
        '<th scope="col" data-key="eff">発効日</th><th scope="col">状態</th></tr></thead><tbody>'
        + "".join(trs) +
        '<tr id="t-empty" hidden><td colspan="6">該当する都道府県がありません</td></tr></tbody></table></div>')
    block_opts = "".join(f'<option value="{b}">{b}</option>' for b in blocks)
    filt = (
        '<div class="t-filter"><div><label for="t-q">都道府県名で絞り込む</label>'
        '<input id="t-q" type="search" name="q" placeholder="例: 東京" autocomplete="off"></div>'
        f'<div><label for="t-block">地域</label><select id="t-block">{block_opts}</select></div></div>'
        f'<p id="t-count" class="t-note" aria-live="polite">{len(prefs)}都道府県を表示しています</p>')

    # 年別の表（JSなしで読める。47県×年度）
    hist_head = "".join(f'<th scope="col" class="n">{y}</th>' for y in years)
    hist_rows = "".join(
        f'<tr><th scope="row">{p["name"]}</th>' + "".join(f'<td>{_fmt(p["hist"][str(y)]["w"])}</td>' for y in years) + "</tr>"
        for p in prefs)
    hist_tbl = (
        '<details id="t-hist"><summary>全都道府県の年別の額を表で見る（円・年度ごと）</summary>'
        '<div class="twrap"><table class="t-hist"><caption class="t-note">年度は、その年度に決まった額です。同額が続く年度は改定がなかった（据え置き）ことを表します。</caption>'
        f'<thead><tr><th scope="col">都道府県</th>{hist_head}</tr></thead><tbody>{hist_rows}</tbody></table></div></details>')

    ex_lo, ex_hi = mn, mx
    tab = (
        '<div class="t-tabs" role="tablist" aria-label="確かめる方法">'
        '<button type="button" role="tab" id="tab-a" aria-selected="true" aria-controls="panel-a">時給で確かめる</button>'
        '<button type="button" role="tab" id="tab-b" aria-selected="false" aria-controls="panel-b" tabindex="-1">月給から時給に直して確かめる</button></div>'
        '<p id="t-err" class="t-err" role="alert" hidden></p>'
        '<div class="t-panel" role="tabpanel" id="panel-a" aria-labelledby="tab-a">'
        '<form id="c-form" novalidate>'
        '<div class="t-field"><label for="c-pref">都道府県</label><select id="c-pref"><option value="13" selected>東京都</option></select></div>'
        '<div class="t-field"><label for="c-wage">時給（円）</label>'
        '<input id="c-wage" name="wage" type="number" inputmode="decimal" min="0" max="100000" step="1"></div>'
        '<div class="t-field"><label for="c-hours">週の所定労働時間（時間）</label>'
        '<input id="c-hours" name="hours" type="number" inputmode="decimal" min="0" max="80" step="0.5" value="40"></div>'
        '<button type="submit" id="c-go">確かめる</button></form>'
        '<div id="c-result" class="t-res" aria-live="polite"></div></div>'
        '<div class="t-panel" role="tabpanel" id="panel-b" aria-labelledby="tab-b" hidden>'
        '<form id="m-form" novalidate>'
        '<div class="t-field"><label for="m-pref">都道府県</label><select id="m-pref"><option value="13" selected>東京都</option></select></div>'
        '<div class="t-field"><label for="m-salary">月給（円）</label>'
        '<input id="m-salary" name="salary" type="number" inputmode="decimal" min="0" max="10000000" step="1" value="190000"></div>'
        '<div class="t-field"><label for="m-days">年間の所定労働日数（日）</label>'
        '<input id="m-days" name="days" type="number" inputmode="decimal" min="1" max="366" step="1" value="245"></div>'
        '<div class="t-field"><label for="m-hday">1日の所定労働時間（時間）</label>'
        '<input id="m-hday" name="hday" type="number" inputmode="decimal" min="0.5" max="24" step="0.5" value="8"></div>'
        '<p class="t-note">通勤手当・家族手当・精皆勤手当・時間外割増などは除いた月給で入れてください。</p>'
        '<button type="submit" id="m-go">確かめる</button></form>'
        '<div id="m-result" class="t-res" aria-live="polite"></div></div>')

    faq = _faq()
    faq_html = '<dl class="t-faq">' + "".join(f"<dt>{q}</dt><dd>{a}</dd>" for q, a in faq) + "</dl>"

    body = f"""<style>{CSS}</style>
<h1>都道府県別 最低賃金の一覧と年別推移</h1>
<p class="t-lead">全国47都道府県の地域別最低賃金（{era}年度）を、前年からの上げ幅と発効日つきで一覧にしました。並べ替え・絞り込み、地図、{years[0]}年度からの推移グラフ、自分の時給が最低賃金を下回っていないかの確認欄がそろっています。データは厚生労働省の公表物です（確認日 2026-12-24）。</p>
<p class="t-note">データの更新日: {meta["updated"]}（{era}年度の額まで）。</p>
<noscript><p class="t-note">並べ替え・地図・グラフ・確認欄はJavaScriptを使います。JavaScriptがなくても、下の一覧表と年別の表は読めます。</p></noscript>
<p id="t-loaderr" class="t-err" role="alert" hidden>データを読み込めませんでした。時間をおいて再読み込みしてください。一覧表は読めます。</p>
{sumband}
<h2 id="t-h-list">全国47都道府県の最低賃金一覧（{era}年度）</h2>
{filt}
{table}
<p class="t-note">「状態」は日本時間の今日の日付と発効日を比べた表示です。一覧の見出しを押すと並べ替えできます。</p>
<h2 id="t-h-map">地図で見る（タイルグリッド）</h2>
<p class="t-note">47都道府県を地理に近い並びの正方形で表し、{era}年度の額を5段階（最低額〜最高額を等間隔に5分割）で色分けしています。色だけでなく額も文字で出しています。</p>
<ol id="t-map" class="t-map" aria-label="都道府県別の最低賃金（タイルグリッド）"></ol>
<ul id="t-legend" class="t-legend" aria-label="色の段階（円）"></ul>
<h2 id="t-h-chart">年別の推移グラフ</h2>
<p class="t-note">グラフに出す都道府県を最大5県まで選べます（初めは東京都・大阪府・北海道・最低額の県・最高額の県）。縦軸は円、横軸は年度です。</p>
<fieldset class="t-pickbox"><legend>グラフに出す都道府県（最大5県）</legend><div id="t-pick" class="t-pick"></div></fieldset>
<p id="t-pick-msg" class="t-note" aria-live="polite"></p>
<div id="t-chart" class="t-chart" role="img" aria-label="選んだ都道府県の最低賃金の年別推移グラフ。同じ数値は下の表にあります"></div>
<div class="twrap"><table id="t-chart-table" class="t-histtbl"></table></div>
{hist_tbl}
<h2 id="t-h-check">自分の時給が最低賃金を下回っていないか確かめる</h2>
<p>都道府県と時給（または月給）を入れると、最新の最低賃金との差を出します。入力した値は端末の外へ送りません。判定は額の比較だけで、法律上の違反かどうかの判断ではありません。</p>
{tab}
<h2>使い方（3ステップ）</h2>
<ol>
<li><strong>一覧で自県を探す。</strong>名前の入力欄に「東京」や「とうきょう」と入れると、ひらがなでも漢字でも絞り込めます。地域の選択で、近い県をまとめて見ることもできます。</li>
<li><strong>推移を見る。</strong>グラフで県を選ぶと、{years[0]}年度から{fy}年度までの額の動きを比べられます。表の見出しを押すと、上げ幅の大きい順や額の高い順にも並べ替えできます。</li>
<li><strong>自分の時給を確かめる。</strong>確かめる欄で県と時給を入れて「確かめる」を押します。月給制の人は、タブBで月給と所定労働日数・時間から時給に直して比べられます。月給と時給の単純な換算は<a href="/wage-convert/">時給・月給・年収の換算</a>でも計算できます。</li>
</ol>
<h2>式と前提</h2>
<ul>
<li><strong>前年差</strong> ＝ その年度の額 − 前の年度の額（円）。<strong>前年比</strong> ＝ 前年差 ÷ 前の年度の額 × 100（%・小数1位に四捨五入）。</li>
<li><strong>月収の目安</strong> ＝ 時給 × 週の所定労働時間 × 52 ÷ 12（円・小数点以下切り捨て）。<strong>年収の目安</strong> ＝ 時給 × 週の所定労働時間 × 52。年52週働き、欠勤や休業がなく、残業手当や各種手当を含まない、と置いた単純な目安です。</li>
<li><strong>月給から時給への換算</strong> ＝ 月給 × 12 ÷（年間の所定労働日数 × 1日の所定労働時間）。月給を月平均の所定労働時間（年間の所定労働時間 ÷ 12）で割る、という最低賃金法の考え方に沿っています。通勤手当・家族手当・精皆勤手当・時間外割増などは除いた月給を入れてください。</li>
<li><strong>判定</strong>は、時給（または換算時給）と選んだ県の最低賃金の額の比較だけです。換算時給は四捨五入する前の値で比べます。最低賃金の対象になる賃金は手当の種類によって変わるため、実際に下回っているかどうかは別に確認が要ります。</li>
<li><strong>年度の見方。</strong>表の年度は、その年度に決まった額です（{era}年度＝{fy}年度）。発効日が翌年になる県もあるため、発効日の列を合わせて見てください。</li>
</ul>
<h2>具体例</h2>
<ul>
<li><strong>例1：時給1,100円・週30時間。</strong>月収の目安は 1,100×30×52÷12 ＝ 143,000円、年収の目安は 1,100×30×52 ＝ 1,716,000円です。</li>
<li><strong>例2：月給190,000円・年245日・1日8時間。</strong>換算時給は 190,000×12÷（245×8）＝ 2,280,000÷1,960 ＝ 約1,163.27円です。たとえば最低賃金が1,150円の県なら、換算時給のほうが約13.27円高く「最低賃金の額以上です」と出ます（1,150円は説明用の数字です）。</li>
</ul>
<h2>よくある質問</h2>
{faq_html}
<h2>データの出典と加工</h2>
<p class="t-src">出典: 厚生労働省「地域別最低賃金の全国一覧」（<a href="{SRC_PAGES[0]}" rel="noopener">{SRC_PAGES[0]}</a>）と、同ページの「平成14年度から令和8年度までの地域別最低賃金改定状況」。令和8年度の全国加重平均・最高額・最低額・上げ幅は報道発表「全ての都道府県で地域別最低賃金の改定額が答申されました」（<a href="{SRC_PAGES[1]}" rel="noopener">{SRC_PAGES[1]}</a>、令和8年9月3日）に拠ります。2026年12月24日に利用しました。</p>
<p class="t-src">当サイトが年度ごとに並べ直し、前年差・前年比を計算しています（国が作成したものではありません）。利用条件は公共データ利用規約（第1.0版、<a href="{LICENSE_URL}" rel="noopener">{LICENSE_URL}</a>）に従っています。全国加重平均は厚労省の発表値で、47県の単純平均ではありません。</p>
<h2>注意書き</h2>
<p>このページは個別の賃金や法律の判断をするものではありません。最低賃金の額・発効日は、答申のあとに変更される場合があります。最終確認は、お住まいの都道府県の労働局、または厚生労働省の公表でお願いします。自分の賃金について不安があるときは、労働基準監督署や都道府県労働局の相談窓口を利用してください。</p>
<p>関連する統計は<a href="/jobs-trend/">有効求人倍率・失業率の推移</a>、都道府県別の別のデータは<a href="/pref-accidents/">都道府県別の事故数</a>や<a href="/municipality-code/">都道府県コードと人口</a>で見られます。通勤費の比較には<a href="/commuter-pass/">定期代と回数券の損益分岐</a>、税金の目安には<a href="/tax-discount/">税込・税抜・割引の計算</a>と<a href="/furusato-tax/">ふるさと納税 控除上限の目安</a>が使えます。</p>
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}, ensure_ascii=False)}</script>
<script src="/{SLUG}/lib.js" defer></script>
<script src="/{SLUG}/app.js" defer></script>
"""
    dataset = {
        "@type": "Dataset", "name": "都道府県別 最低賃金（年別）",
        "description": f"全国47都道府県の地域別最低賃金（円）と発効日。{years[0]}年度（{wareki(years[0])}年度）から{fy}年度（{era}年度）まで。厚生労働省の公表物を並べ直し、前年差・前年比を計算して掲載。",
        "creator": {"@type": "Organization", "name": "厚生労働省", "url": "https://www.mhlw.go.jp/"},
        "temporalCoverage": f"{years[0]}/{fy}", "spatialCoverage": {"@type": "Place", "name": "日本"},
        "license": LICENSE_URL, "inLanguage": "ja", "dateModified": meta["updated"],
        "isBasedOn": SRC_PAGES,
        "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json",
                          "contentUrl": f"{BASE}/{SLUG}/data/min-wage.json"}],
    }
    index = ctx["page"](site, "都道府県別 最低賃金の一覧と年別推移", desc, body, "",
                                 jsonld=dataset, hub="prefecture", full_title=title)
    pages = {"index.html": index}
    pages["data/min-wage.json"] = (DATA_DIR / "min-wage.json").read_text(encoding="utf-8")
    pages["data/tilegrid.json"] = (DATA_DIR / "tilegrid.json").read_text(encoding="utf-8")
    pages["lib.js"] = (DATA_DIR / "web" / "lib.js").read_text(encoding="utf-8")
    pages["app.js"] = (DATA_DIR / "web" / "app.js").read_text(encoding="utf-8")
    vend = DATA_DIR / "vendor"
    pages["vendor/uplot-1.6.32/uPlot.iife.min.js"] = (vend / "uPlot.iife.min.js").read_text(encoding="utf-8")
    pages["vendor/uplot-1.6.32/uPlot.min.css"] = (vend / "uPlot.min.css").read_text(encoding="utf-8")
    pages["vendor/uplot-1.6.32/LICENSE"] = (vend / "LICENSE").read_text(encoding="utf-8")
    return pages


def register(ctx):
    site = {
        "slug": SLUG, "name": "都道府県別 最低賃金の一覧と年別推移", "needs": None,
        "source": "厚生労働省「地域別最低賃金の全国一覧」ほか（2026-12-24に利用。当サイトが並べ直し・計算を加えたもので、国が作成したものではありません）",
        "licence": "公共データ利用規約（第1.0版）",
        "note": "個別の賃金判断・法律判断ではありません。最終確認は都道府県労働局・厚生労働省の公表で行ってください。",
    }
    site["build"] = lambda s: build(s, ctx)
    desc = {SLUG: ("都道府県別 最低賃金の一覧と年別推移",
                   "全国47都道府県の最低賃金を前年差・発効日つきで並べ替え。年別推移と時給の確認欄つき")}
    return [site], desc
