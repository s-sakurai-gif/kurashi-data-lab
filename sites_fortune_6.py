"""占いカテゴリの検索単位ページ（2026-12-24追加）。

既存11ページのコンテンツ・データを流用し、検索される単位
（星・数字・カード・夢の対象・年別）に分けた個別ページを生成する。
占いの意味文は既存ページ（fortune_content.CONTENT / sites_new3 DREAMS /
sites_fortune_3 TAG_TEXT相当の暦注解説）からそのまま引用し、新規に
創作しない。日付一覧・早見表は既存の計算規則をPythonへ移植して
実データから生成する（吉日は既存2026〜2028年一覧と全件一致を検証済み）。
"""
import html
import json
import re
from datetime import date, timedelta
from pathlib import Path

from fortune_content import CONTENT

ROOT = Path(__file__).parent
BASE = "https://kurashidatalab.com"
DISCLAIMER = ("<p>このページの内容は、占い・暦の習わしを楽しみや参考として読むためのものです。"
              "科学的な根拠に基づく判定ではありません。大切な判断は、結果だけに頼らずに決めてください。</p>")


def esc(x):
    return html.escape(str(x), quote=True)


def _sections(slug, level=4):
    """{見出し: 本文} をCONTENTから抽出（本文は原文のまま）。"""
    out = {}
    pat = r"^#{%d}\s+([^\n]+)\n(.+?)(?=^#{2,%d}\s|\Z)" % (level, level)
    for m in re.finditer(pat, CONTENT[slug], re.M | re.S):
        out[m.group(1).strip()] = m.group(2).strip()
    return out


def _table_rows(slug, section):
    """指定セクション内のMarkdown表を行リストで返す。"""
    text = CONTENT[slug].split(section, 1)[1]
    text = re.split(r"\n#{2,4}\s", text)[0]
    rows = []
    for line in text.splitlines():
        if line.lstrip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-+:?", c or "-") for c in cells):
                continue
            rows.append(cells)
    return rows


def _html_table(rows):
    if not rows:
        return ""
    head = "".join(f"<th>{esc(c)}</th>" for c in rows[0])
    body = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>"
                   for r in rows[1:])
    return f'<div class="twrap"><table><tr>{head}</tr>{body}</table></div>'


def _paras(text):
    return "".join(f"<p>{esc(p.replace(chr(10), ''))}</p>"
                   for p in text.split("\n\n") if p.strip())


def _faq_block(pairs):
    html_out = "<h2>よくある質問</h2>" + "".join(
        f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in pairs)
    jsonld = {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q,
         "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in pairs]}
    return html_out, jsonld


def _links(items):
    lis = "".join(f'<li><a href="/{esc(s)}/">{esc(n)}</a></li>' for s, n in items)
    return f"<ul>{lis}</ul>"


def _desc(text):
    assert 70 <= len(text) <= 110, (len(text), text)
    return text


# ------------------------------------------------------------------ 暦計算
_SEKKI = json.loads((ROOT / "fortune-data" / "sekki.json").read_text(encoding="utf-8"))
_LUNAR = json.loads((ROOT / "fortune-data" / "lunar_months.json").read_text(encoding="utf-8"))
_GAN = "甲乙丙丁戊己庚辛壬癸"
_ZHI = "子丑寅卯辰巳午未申酉戌亥"
_SETSU = {315: 2, 345: 3, 15: 4, 45: 5, 75: 6, 105: 7, 135: 8, 165: 9,
          195: 10, 225: 11, 255: 0, 285: 1}
_MANBAI = {2: "丑午", 3: "酉寅", 4: "子卯", 5: "卯辰", 6: "巳午", 7: "酉午",
           8: "子未", 9: "卯申", 10: "酉午", 11: "酉戌", 0: "亥子", 1: "卯子"}
_SEASON = {2: "春", 3: "春", 4: "春", 5: "夏", 6: "夏", 7: "夏", 8: "秋",
           9: "秋", 10: "秋", 11: "冬", 0: "冬", 1: "冬"}
_TENSHA = {"春": "戊寅", "夏": "甲午", "秋": "戊申", "冬": "甲子"}
_FUJOJU = {1: [3, 11, 19, 27], 2: [2, 10, 18, 26], 3: [1, 9, 17, 25],
           4: [4, 12, 20, 28], 5: [5, 13, 21, 29], 6: [6, 14, 22, 30]}
_ROKUYO = ["大安", "赤口", "先勝", "友引", "先負", "仏滅"]
_SETSU_LIST = [x for x in _SEKKI if x[1] in _SETSU]
_WD = "月火水木金土日"


def kichijitsu_tags(ds):
    """sites_fortune_3 の kichijitsuTags と同一規則（既存一覧と全件一致）。"""
    d = date.fromisoformat(ds)
    idx = ((d - date(2000, 1, 1)).days + 54) % 60
    z = _ZHI[idx % 12]
    k = _GAN[idx % 10] + z
    br = _SETSU[[x for x in _SETSU_LIST if x[0][:10] <= ds][-1][1]]
    tags = []
    if z in _MANBAI[br]:
        tags.append("一粒万倍日")
    if k == _TENSHA[_SEASON[br]]:
        tags.append("天赦日")
    if z == "寅":
        tags.append("寅の日")
    if z == "巳":
        tags.append("己巳の日" if k == "己巳" else "巳の日")
    if k == "甲子":
        tags.append("甲子の日")
    m = [x for x in _LUNAR if x[0] <= ds][-1]
    qd = (d - date.fromisoformat(m[0])).days + 1
    if _ROKUYO[(m[1] + qd) % 6] == "大安":
        tags.append("大安")
    if qd in _FUJOJU[(m[1] - 1) % 6 + 1]:
        tags.append("不成就日")
    return tags


def _year_tags(year):
    out = []
    d = date(year, 1, 1)
    while d.year == year:
        out.append((d, kichijitsu_tags(d.isoformat())))
        d += timedelta(days=1)
    return out


def _fmt(d):
    return f"{d.month}月{d.day}日（{_WD[d.weekday()]}）"


_STARS = ["一白水星", "二黒土星", "三碧木星", "四緑木星", "五黄土星",
          "六白金星", "七赤金星", "八白土星", "九紫火星"]


def _honmei_num(year):
    return ((11 - year % 9) % 9) or 9


def _risshun(year):
    hit = [x for x in _SEKKI if x[1] == 315 and x[0].startswith(str(year))]
    return date.fromisoformat(hit[0][0][:10]) if hit else None


# ------------------------------------------------------------------ ページ定義
# PAGES: slug -> (title, h1, desc, related, (大カテゴリ, 小カテゴリ))
PAGES = {}
_BUILDERS = {}


def _add(slug, title, h1, desc, related, cat, builder):
    PAGES[slug] = (title, h1, _desc(desc), related, cat)
    _BUILDERS[slug] = builder


def _page(ctx, site, title, desc, body, faq_pairs):
    faq_html, jsonld = _faq_block(faq_pairs)
    return {"index.html": ctx["page"](site, title, desc, body + faq_html + DISCLAIMER,
                                      "", jsonld=jsonld, hub="fortune")}


# ---- 1. 吉日 年別×暦注別 ----
_KICHI_TYPES = [
    ("一粒万倍日", "ichiryu-manbai"),
    ("天赦日", "tensha"),
    ("寅の日", "tora"),
    ("己巳の日", "tsuchinoto-mi"),
]
_KICHI_MEANING = {}
for _head, _text in _sections("kichijitsu").items():
    _name = _head.split("（")[0]
    if _name in dict(_KICHI_TYPES):
        _KICHI_MEANING[_name] = _text

for _year in (2027, 2028):
    _yt = _year_tags(_year)
    for _name, _romaji in _KICHI_TYPES:
        _slug = f"kichijitsu-{_year}-{_romaji}"
        _days = [(d, t) for d, t in _yt if _name in t]
        _overlap = [(d, t) for d, t in _days if "一粒万倍日" in t and _name != "一粒万倍日"]
        _tensha_overlap = [(d, t) for d, t in _days if "天赦日" in t and _name != "天赦日"]

        def _build(site, ctx=None, year=_year, name=_name, days=_days,
                   overlap=_overlap, tensha_overlap=_tensha_overlap, slug=_slug):
            rows = [["日付", "曜日", "その日の暦注（すべて）"]]
            rows += [[f"{d.month}月{d.day}日", _WD[d.weekday()], "・".join(t)]
                     for d, t in days]
            first = "、".join(_fmt(d) for d, _ in days[:3])
            body = (
                f"<h1>{year}年の{name}はいつ？全{len(days)}日の一覧</h1>"
                f"<p>{year}年の{name}は全{len(days)}日で、最初の3日は{esc(first)}です。"
                f"このページでは、{year}年1月1日から12月31日までの{name}をすべて並べ、"
                "同じ日に重なるほかの暦注もあわせて表示しています。"
                "判定の規則は吉日カレンダーのページで公開している採用ルールと同じです。</p>"
                f"<h2>{year}年の{name} 一覧（全{len(days)}日）</h2>"
                + _html_table(rows)
                + f"<h2>{name}とは</h2>" + _paras(_KICHI_MEANING[name])
            )
            if overlap:
                body += (f"<h2>一粒万倍日と重なる日</h2><p>{year}年の{name}のうち、"
                         "一粒万倍日とも重なるのは"
                         + "、".join(_fmt(d) for d, _ in overlap) + "です。</p>")
            if tensha_overlap:
                body += (f"<h2>天赦日と重なる日</h2><p>{year}年の{name}のうち、"
                         "天赦日とも重なるのは"
                         + "、".join(_fmt(d) for d, _ in tensha_overlap) + "です。</p>")
            counts = {}
            for _d, _t in _year_tags(year):
                for _x in _t:
                    counts[_x] = counts.get(_x, 0) + 1
            body += (f"<h2>{year}年の暦注別 件数</h2>" + _html_table(
                [["暦注", "件数"]] + [[k, f"{v}日"] for k, v in counts.items()]))
            for _oy in (year - 1, year + 1):
                if 2026 <= _oy <= 2028:
                    _od = [d for d, t in _year_tags(_oy) if name in t]
                    body += (f"<h2>{_oy}年の{name}</h2><p>全{len(_od)}日で、"
                             + "、".join(_fmt(d) for d in _od) + "です。</p>")
            body += ("<h2>ほかの年・ほかの暦注</h2>" + _links(
                [(f"kichijitsu-{y}-{r}", f"{y}年の{n}")
                 for y in (2027, 2028) for n, r in _KICHI_TYPES
                 if f"kichijitsu-{y}-{r}" != slug]
                + [("kichijitsu", "吉日カレンダー（月ごとに調べる）")]))
            faq = [
                (f"{year}年の{name}はいつですか？",
                 f"全{len(days)}日で、" + "、".join(_fmt(d) for d, _ in days) + "です。"),
                (f"{name}とはどんな日ですか？",
                 _KICHI_MEANING[name].replace("\n", "")),
                ("ほかの吉日と重なる日はありますか？",
                 "一覧の「その日の暦注（すべて）」の欄に、同じ日に重なる暦注をすべて表示しています。"
                 + (f"一粒万倍日と重なるのは" + "、".join(_fmt(d) for d, _ in overlap) + "です。"
                    if overlap else "")),
            ]
            return _page(ctx, site, PAGES[slug][0], PAGES[slug][2], body, faq)

        _other = [f"kichijitsu-{_year}-{r}" for n, r in _KICHI_TYPES if n != _name]
        _add(_slug,
             f"{_year}年の{_name}はいつ？全{len(_days)}日の一覧 | くらしデータラボ",
             f"{_year}年の{_name}はいつ？全{len(_days)}日の一覧",
             f"{_year}年の{_name}は全{len(_days)}日。"
             f"{'、'.join(_fmt(d) for d, _ in _days[:2])}など、"
             f"{_year}年の{_name}をすべて並べ、同じ日に重なるほかの暦注も表示します。"
             "判定規則は吉日カレンダーと同じ採用ルールです。",
             _other[:2] + ["kichijitsu", f"yakudoshi-{_year}"],
             ("占い", "吉日・厄年の年別"),
             _build)

# ---- 1b. 厄年 年別 ----
_YAKU_MEANING = _sections("yakudoshi")
for _year in (2027, 2028):
    _slug = f"yakudoshi-{_year}"

    def _yaku_rows(year, hon_list):
        rows = [["区分", "数え年", "生まれ年"]]
        for h in hon_list:
            for kubun, k in (("前厄", h - 1), ("本厄", h), ("後厄", h + 1)):
                by = year - k + 1
                rows.append([kubun, f"{k}歳",
                             f"{by}年（{_ZHI[(by - 4) % 12]}年）生まれ"])
        return rows

    def _build_yaku(site, ctx=None, year=_year, slug=_slug):
        star = _STARS[_honmei_num(year) - 1]
        happo_years = [y for y in range(1930, 2027)
                       if _honmei_num(y) == _honmei_num(year)]
        body = (
            f"<h1>{year}年の厄年早見表（男性・女性）</h1>"
            f"<p>{year}年に厄年に当たるのは、数え年で男性が25歳・42歳・61歳の本厄、"
            "女性が19歳・33歳・37歳・61歳の本厄と、その前後の前厄・後厄です。"
            "数え年は1月1日で年をとる数え方で、生まれ年からそのまま引けます。"
            f"八方塞がりに当たるのは本命星が{star}の人です。</p>"
            f"<h2>{year}年の厄年早見表（女性）</h2>"
            + _html_table(_yaku_rows(year, [19, 33, 37, 61]))
            + f"<h2>{year}年の厄年早見表（男性）</h2>"
            + _html_table(_yaku_rows(year, [25, 42, 61]))
            + "<p>表の生まれ年は1月1日で区切った暦の年です。"
              "干支は、その年の立春以降に生まれた人の干支を示しています。"
              "61歳を厄年に含めない神社・寺院もあります。</p>"
            + f"<h2>{year}年の八方塞がり</h2>"
            + f"<p>{year}年は九星盤の中宮に{star}が入るため、本命星が{star}の人が"
              "八方塞がりに当たります。立春で区切った生まれ年では、"
              + "・".join(str(y) for y in happo_years) + "年生まれです"
              "（1月1日から立春の前日までに生まれた方は、前の年の行を見てください）。</p>"
            + _paras(_YAKU_MEANING.get("八方塞がりに当たる年", ""))
            + "<h2>前厄・本厄・後厄とは</h2>"
            + "".join(f"<h3>{k}</h3>" + _paras(_YAKU_MEANING.get(k, ""))
                      for k in ("前厄", "本厄", "後厄"))
            + "<h2>ほかの年</h2>" + _links(
                [(f"yakudoshi-{y}", f"{y}年の厄年早見表") for y in (2027, 2028)
                 if y != year]
                + [("yakudoshi", "厄年・八方塞がり早見表（生年月日から計算）"),
                   (f"kichijitsu-{year}-tensha", f"{year}年の天赦日")])
        )
        faq = [
            (f"{year}年に本厄の人は何年生まれですか？",
             "女性は" + "・".join(f"{year - h + 1}年生まれ（数え年{h}歳）"
                                   for h in (19, 33, 37, 61))
             + "、男性は" + "・".join(f"{year - h + 1}年生まれ（数え年{h}歳）"
                                       for h in (25, 42, 61)) + "が本厄です。"),
            (f"{year}年に八方塞がりに当たるのは誰ですか？",
             f"本命星が{star}の人です。立春で区切った生まれ年では"
             + "・".join(str(y) for y in happo_years) + "年生まれが当たります。"),
            ("早生まれ（1〜3月生まれ）は数え方が変わりますか？",
             "数え年は1月1日で年をとるので、このページでは誕生日による違いはありません。"
             "ただし立春で区切る寺社では、1月1日〜立春前日の生まれを前の年の生まれとして扱います。"),
        ]
        return _page(ctx, site, PAGES[slug][0], PAGES[slug][2], body, faq)

    _add(_slug,
         f"{_year}年の厄年早見表（男性・女性）何年生まれが本厄か | くらしデータラボ",
         f"{_year}年の厄年早見表（男性・女性）",
         f"{_year}年に前厄・本厄・後厄に当たる生まれ年を、男性・女性別に数え年で一覧にしました。"
         f"八方塞がりに当たる本命星（{_STARS[_honmei_num(_year) - 1]}）と生まれ年もあわせて表示します。",
         ["yakudoshi", f"yakudoshi-{2028 if _year == 2027 else 2027}",
          f"kichijitsu-{_year}-ichiryu-manbai", "kyusei"],
         ("占い", "吉日・厄年の年別"),
         _build_yaku)

# ---- 2a. 九星 星別 ----
_KYU_ROMAJI = ["ippaku-suisei", "jikoku-dosei", "sanpeki-mokusei",
               "shiroku-mokusei", "goou-dosei", "roppaku-kinsei",
               "shichiseki-kinsei", "happaku-dosei", "kyushi-kasei"]
_KYU_SECTIONS = {}
for _head, _text in _sections("kyusei").items():
    _name = _head.split("（")[0]
    if _name in _STARS:
        _KYU_SECTIONS[_name] = (_head, _text)
_KYU_PERIODS = _table_rows("kyusei", "### 本命星の早見表")[1:]
_KYU_GETSUMEI = _table_rows("kyusei", "### 月命星の早見表")

for _i, _star in enumerate(_STARS):
    _slug = f"kyusei-{_KYU_ROMAJI[_i]}"
    _head, _text = _KYU_SECTIONS[_star]
    _periods = [r[0] for r in _KYU_PERIODS if r[1] == _star]
    # 2027〜2031年の期間を節気データから追加
    for _y in range(2027, 2032):
        if _honmei_num(_y) == _i + 1:
            _r0, _r1 = _risshun(_y), _risshun(_y + 1)
            if _r0 and _r1:
                _e = _r1 - timedelta(days=1)
                _periods.append(f"{_r0.year}年{_r0.month}月{_r0.day}日〜"
                                f"{_e.year}年{_e.month}月{_e.day}日")
    _group_col = 1 + (_i % 3)  # 一白・四緑・七赤 / 二黒・五黄・八白 / 三碧・六白・九紫

    def _build_kyu(site, ctx=None, star=_star, head=_head, text=_text,
                   periods=_periods, group_col=_group_col, slug=_slug):
        rows = [["生まれた期間（立春の日から翌年の立春の前日まで）", "本命星"]]
        rows += [[p, star] for p in periods]
        grows = [_KYU_GETSUMEI[0]] + [r for r in _KYU_GETSUMEI[1:]]
        body = (
            f"<h1>{star}の性格・本命星の調べ方</h1>"
            f"<p>{head}は、九星気学の九つの星のひとつです。"
            f"本命星が{star}になるのは、立春で区切った生まれ年が"
            f"{periods[-1].split('〜')[0]}を含む期間など、下の早見表の期間に生まれた人です。"
            "生年月日から本命星と月命星をその場で計算するツールも用意しています。</p>"
            f"<h2>{star}の解説</h2>" + _paras(text)
            + f"<h2>{star}になる生まれた期間（早見表）</h2>"
            + "<p>各年の立春の日から、翌年の立春の前日までに生まれた人の本命星です。"
              "立春の当日に生まれた方は、計算ツールで節入りの時刻を確かめてください。</p>"
            + _html_table(rows)
            + "<h2>月命星の早見表</h2>"
            + "<p>月命星は、本命星のグループと生まれた節月の組み合わせで決まります。"
              f"{star}は「{_KYU_GETSUMEI[0][group_col]}」の列を見てください。</p>"
            + _html_table(grows)
            + "<h2>ほかの星</h2>" + _links(
                [(f"kyusei-{r}", s) for s, r in zip(_STARS, _KYU_ROMAJI)
                 if s != star]
                + [("kyusei", "九星気学 本命星・月命星の計算ツール")])
        )
        faq = [
            (f"{star}は何年生まれですか？",
             "立春で区切った期間で、" + "、".join(periods[-3:])
             + "などに生まれた人が本命星" + star + "です。全期間は早見表をご覧ください。"),
            ("1月生まれなのに前の年の星になるのはなぜですか？",
             "九星気学では立春（2月3日〜5日ごろ）を1年の始まりとするためです。"),
            (f"{star}の月命星はどう決まりますか？",
             f"本命星のグループ（{_KYU_GETSUMEI[0][group_col]}）と、生まれた節月"
             "（節入りから次の節入りの前日まで）の組み合わせで決まります。"
             "月命星の早見表で引けます。"),
        ]
        return _page(ctx, site, PAGES[slug][0], PAGES[slug][2], body, faq)

    _add(_slug,
         f"{_star}の性格・本命星の調べ方（生まれた期間の早見表） | くらしデータラボ",
         f"{_star}の性格・本命星の調べ方",
         f"九星気学の{_star}（{_head.split('（')[1].rstrip('）')}）の解説と、"
         f"本命星が{_star}になる生まれた期間の早見表、月命星の早見表をまとめました。"
         "立春・節入りの実際の日時で区切っています。",
         ["kyusei", f"kyusei-{_KYU_ROMAJI[(_i + 1) % 9]}",
          f"kyusei-{_KYU_ROMAJI[(_i - 1) % 9]}", "yakudoshi"],
         ("占い", "九星気学の星別"),
         _build_kyu)

# ---- 2b. ライフパスナンバー別 ----
_NUM_SECTIONS = {}
for _head, _text in _sections("numerology").items():
    _m = re.match(r"ライフパスナンバー\s*(\d+)", _head)
    if _m:
        _NUM_SECTIONS[int(_m.group(1))] = _text
_NUM_RATIO = {int(r[0]): (r[1], r[2])
              for r in _table_rows("numerology", "### ナンバー別の割合")[1:]}
_NUM_CONV = {}
for _r in _table_rows("numerology", "### 合計からライフパスナンバーへの変換表")[1:]:
    for _a, _b in ((_r[0], _r[1]), (_r[2], _r[3]), (_r[4], _r[5])):
        _NUM_CONV.setdefault(int(_b), []).append(int(_a))

for _n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 22, 33):
    _slug = f"lifepath-{_n}"
    _text = _NUM_SECTIONS[_n]
    _days, _pct = _NUM_RATIO[_n]
    _sums = _NUM_CONV[_n]
    _master = _n in (11, 22, 33)

    def _build_num(site, ctx=None, n=_n, text=_text, days=_days, pct=_pct,
                   sums=_sums, master=_master, slug=_slug):
        body = (
            f"<h1>ライフパスナンバー{n}の意味・計算方法</h1>"
            f"<p>ライフパスナンバー{n}は、生年月日の8桁をすべて足し、"
            + ("途中で11・22・33になったらそこで止める" if master
               else "1桁になるまで足し進める")
            + f"方式で出る数です。1930〜2026年の全日付では{_days}（{pct}）が"
            f"ライフパスナンバー{n}になります（人の数ではなく日付の数の割合です）。</p>"
            f"<h2>ライフパスナンバー{n}の解説</h2>" + _paras(text)
            + "<h2>計算方法（このサイトの方式）</h2>"
            + "<ol><li>生年月日を「年4桁・月2桁・日2桁」の8つの数字に分けます</li>"
              "<li>8つの数字をすべて足します</li>"
              "<li>合計が2桁なら、その2つの数字をさらに足します</li>"
              "<li>1桁になるまで繰り返します。ただし途中で11・22・33になったら、"
              "そこで止めます</li></ol>"
            + f"<p>8桁の合計が{'・'.join(str(s) for s in sums)}のとき、"
            + (f"合計そのものがマスターナンバー{n}として残ります。"
               if master else f"ライフパスナンバーは{n}になります。")
            + "</p>"
            + "<h2>合計からライフパスナンバーへの変換表</h2>"
            + _html_table(_table_rows("numerology",
                                      "### 合計からライフパスナンバーへの変換表"))
            + "<h2>ナンバー別の割合（1930〜2026年の全日付）</h2>"
            + "<p>1930年1月1日から2026年12月31日までの35,429日すべてについて、"
              "この方式でナンバーを計算した結果です。人の数ではなく日付の数の割合です。</p>"
            + _html_table(_table_rows("numerology", "### ナンバー別の割合"))
            + "<h2>ほかのナンバー</h2>" + _links(
                [(f"lifepath-{m}", f"ライフパスナンバー{m}")
                 for m in (1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 22, 33) if m != n]
                + [("numerology", "数秘術 ライフパスナンバーの計算ツール")])
        )
        faq = [
            (f"ライフパスナンバー{n}はどう計算しますか？",
             "生年月日の8桁をすべて足し、2桁ならさらに足して1桁にします。"
             "途中で11・22・33になったらそこで止めます。"
             f"8桁の合計が{'・'.join(str(s) for s in sums)}のときに{n}になります。"),
            (f"ライフパスナンバー{n}の人はどれくらいいますか？",
             f"1930〜2026年の全日付35,429日のうち{_days}（{pct}）が"
             f"ライフパスナンバー{n}になる日付です。人の数ではなく日付の数の割合です。"),
            ("ほかのサイトと結果が違うのはなぜですか？",
             "年・月・日を別々に1桁にしてから足す方式では、8日に1日ほど結果が変わります。"
             "違いが出るのは、どちらかの方式で11・22・33が出る日付です。"),
        ]
        return _page(ctx, site, PAGES[slug][0], PAGES[slug][2], body, faq)

    _add(_slug,
         f"ライフパスナンバー{_n}の意味・計算方法 | くらしデータラボ",
         f"ライフパスナンバー{_n}の意味・計算方法",
         f"数秘術のライフパスナンバー{_n}の解説と、生年月日の全桁を足す計算方法、"
         f"合計が{'・'.join(str(s) for s in _sums)}のときに{_n}になる変換の目安、"
         f"1930〜2026年の全日付に占める割合（{_pct}）をまとめました。",
         ["numerology", f"lifepath-{1 if _n == 33 else _n + 1 if _n < 9 else 11 if _n == 9 else 22 if _n == 11 else 33}",
          "kyusei", "tarot"],
         ("占い", "ライフパスナンバー別"),
         _build_num)

# ---- 2c. タロット大アルカナ別 ----
_TAROT_ROMAJI = ["fool", "magician", "high-priestess", "empress", "emperor",
                 "hierophant", "lovers", "chariot", "strength", "hermit",
                 "wheel-of-fortune", "justice", "hanged-man", "death",
                 "temperance", "devil", "tower", "star", "moon", "sun",
                 "judgement", "world"]
_TAROT_SECTIONS = {}
for _m in re.finditer(r"^### (\d+) ([^（]+)（([^）]+)）\n(.+?)(?=^#{2,3}\s|\Z)",
                      CONTENT["tarot"], re.M | re.S):
    _TAROT_SECTIONS[int(_m.group(1))] = (_m.group(2), _m.group(3),
                                         _m.group(4).strip())
_TAROT_KW = {}
for _r in _table_rows("tarot", "## 78枚の意味一覧")[1:]:
    if _r[0].isdigit():
        _TAROT_KW[int(_r[0])] = (_r[2], _r[3])

for _num in range(22):
    _name, _en, _text = _TAROT_SECTIONS[_num]
    _slug = f"tarot-{_TAROT_ROMAJI[_num]}"
    _kw_up, _kw_rev = _TAROT_KW[_num]

    def _build_tarot(site, ctx=None, num=_num, name=_name, en=_en, text=_text,
                     kw_up=_kw_up, kw_rev=_kw_rev, slug=_slug):
        rows = [["番号", "カード名", "正位置のキーワード", "逆位置のキーワード"]]
        for i in range(22):
            rows.append([str(i), _TAROT_SECTIONS[i][0],
                         _TAROT_KW[i][0], _TAROT_KW[i][1]])
        body = (
            f"<h1>タロット「{name}」の意味（正位置・逆位置）</h1>"
            f"<p>「{name}」（{en}）は大アルカナ{num}番のカードです。"
            f"正位置のキーワードは「{kw_up}」、逆位置のキーワードは「{kw_rev}」です。"
            "逆位置は、正位置の意味が弱まる・行き過ぎる・裏返るといった読み方を"
            "されるのが一般的です。</p>"
            f"<h2>{name}の解説</h2>" + _paras(text)
            + "<h2>大アルカナ22枚のキーワード一覧</h2>" + _html_table(rows)
            + "<h2>ほかのカード</h2>" + _links(
                [(f"tarot-{_TAROT_ROMAJI[i]}", f"{i} {_TAROT_SECTIONS[i][0]}")
                 for i in range(22) if i != num]
                + [("tarot", "タロット78枚の意味一覧と1枚引き")])
        )
        faq = [
            (f"タロット「{name}」の正位置の意味は？",
             f"キーワードは「{kw_up}」です。" + text.replace("\n", "")),
            (f"タロット「{name}」の逆位置の意味は？",
             f"キーワードは「{kw_rev}」です。逆位置は、正位置の意味が弱まったり、"
             "行き過ぎたり、まだ表に出ていなかったりする状態として読まれることが多く、"
             "悪い知らせという決まりはありません。"),
            (f"「{name}」は何番のカードですか？",
             f"大アルカナ{num}番（{en}）です。"),
        ]
        return _page(ctx, site, PAGES[slug][0], PAGES[slug][2], body, faq)

    _add(_slug,
         f"タロット「{_name}」の意味（正位置・逆位置） | くらしデータラボ",
         f"タロット「{_name}」の意味（正位置・逆位置）",
         f"大アルカナ{_num}番「{_name}」の意味を、正位置「{_kw_up}」・"
         f"逆位置「{_kw_rev}」のキーワードと解説でまとめました。"
         "大アルカナ22枚の一覧も載せています。",
         ["tarot", f"tarot-{_TAROT_ROMAJI[(_num + 1) % 22]}",
          f"tarot-{_TAROT_ROMAJI[(_num - 1) % 22]}", "yume-uranai"],
         ("占い", "タロット大アルカナ別"),
         _build_tarot)

# ---- 2d. 夢占い 対象別（既存辞書45語） ----
_YUME_ROMAJI = {
    "空を飛ぶ": "sora-wo-tobu", "落ちる": "ochiru", "追われる": "owareru",
    "歯が抜ける": "ha-ga-nukeru", "走れない": "hashirenai",
    "道に迷う": "michi-ni-mayou", "泳ぐ": "oyogu", "裸・服がない": "hadaka",
    "声が出ない": "koe-ga-denai", "けんか": "kenka", "蛇": "hebi",
    "猫": "neko", "犬": "inu", "鳥": "tori", "虫": "mushi", "家": "ie",
    "学校": "gakkou", "会社・仕事": "kaisha-shigoto", "トイレ": "toire",
    "電車": "densha", "車": "kuruma", "階段・エレベーター": "kaidan-elevator",
    "水": "mizu", "海": "umi", "火": "hi", "雨": "ame", "雪": "yuki",
    "月": "tsuki", "星": "hoshi", "結婚": "kekkon", "赤ちゃん": "akachan",
    "昔の恋人": "mukashi-no-koibito", "友だち": "tomodachi", "家族": "kazoku",
    "試験": "shiken", "遅刻": "chikoku", "死・お葬式": "shi-osoushiki",
    "病気・けが": "byouki-kega", "お金": "okane",
    "忘れ物・なくし物": "wasuremono", "人前で発表": "hitomae-de-happyou",
    "鏡": "kagami", "ドア・扉": "door", "鍵": "kagi", "花": "hana",
}


def _dreams():
    src = (ROOT / "sites_new3.py").read_text(encoding="utf-8")
    return [json.loads(line.rstrip(","))
            for line in src.splitlines() if line.startswith('{"id": "kw')]


def _weathers():
    src = (ROOT / "sites_new3.py").read_text(encoding="utf-8")
    m = re.search(r"const WEATHERS = (\{.*?\});", src, re.S)
    data = json.loads(m.group(1))
    return [(v["name"], v["text"]) for v in data.values()]


_WEATHERS = _weathers()
_DREAMS = _dreams()
assert len(_DREAMS) == 45
assert {d["name"] for d in _DREAMS} == set(_YUME_ROMAJI)

for _d in _DREAMS:
    _slug = f"yume-{_YUME_ROMAJI[_d['name']]}"
    _same_cat = [x for x in _DREAMS if x["cat"] == _d["cat"] and x is not _d]

    def _build_yume(site, ctx=None, d=_d, same_cat=_same_cat, slug=_slug):
        body = (
            f"<h1>{d['name']}の夢の意味</h1>"
            f"<p>{esc(d['message'])}</p>"
            f"<h2>この夢と結びつきやすい気持ち</h2>"
            f"<p>{esc('・'.join(d['feelings']))}</p>"
            f"<h2>おすすめの小さなアクション</h2><p>{esc(d['action'])}</p>"
            "<h2>夢こころ占いで確かめる</h2>"
            "<p>見た夢を選ぶか、ひとことで書くと、こころの天気・メッセージ・"
            "ラッキーアクション・ラッキーカラーが届きます。"
            "入力内容は送信・保存されません。</p>"
            f'<p><a href="/yume-uranai/">夢こころ占いを開く</a></p>'
            "<h2>こころの天気について</h2>"
            "<p>夢こころ占いでは、夢の対象・印象・場面から「こころの天気」を判定します。"
            "天気は次の5つです。</p>"
            + _html_table([["天気", "読み方"]] + [[w[0], w[1]] for w in _WEATHERS])
            + f"<h2>同じ分類（{esc(d['cat'])}）の夢</h2>" + _links(
                [(f"yume-{_YUME_ROMAJI[x['name']]}", f"{x['name']}の夢")
                 for x in same_cat])
            + "<h2>夢の対象 一覧</h2>" + _links(
                [(f"yume-{_YUME_ROMAJI[x['name']]}", f"{x['name']}の夢")
                 for x in _DREAMS if x is not d])
        )
        faq = [
            (f"{d['name']}の夢にはどんな意味がありますか？", d["message"]),
            (f"{d['name']}の夢を見たときのおすすめの行動は？", d["action"]),
            ("夢の内容は送信・保存されますか？",
             "されません。夢こころ占いの判定はお使いの端末の中だけで行われます。"
             "結果は娯楽としてお楽しみください。"),
        ]
        return _page(ctx, site, PAGES[slug][0], PAGES[slug][2], body, faq)

    _add(_slug,
         f"{_d['name']}の夢の意味 | くらしデータラボ",
         f"{_d['name']}の夢の意味",
         f"{_d['name']}の夢の意味を、夢こころ占いの辞書（45語）から紹介します。"
         f"結びつきやすい気持ちは{'・'.join(_d['feelings'])}。"
         "おすすめの小さなアクションと、同じ分類の夢へのリンクも載せています。",
         ["yume-uranai"]
         + [f"yume-{_YUME_ROMAJI[x['name']]}" for x in _same_cat[:3]],
         ("占い", "夢占いの対象別"),
         _build_yume)

# 親ページから子ページへのリンク（build.pyが本文末尾へ注入）
PARENT_LINKS = {
    "kichijitsu": [(s, PAGES[s][1]) for s in PAGES
                   if s.startswith("kichijitsu-2")],
    "yakudoshi": [(s, PAGES[s][1]) for s in PAGES
                  if s.startswith("yakudoshi-2")],
    "kyusei": [(s, PAGES[s][1]) for s in PAGES if s.startswith("kyusei-")],
    "numerology": [(s, PAGES[s][1]) for s in PAGES
                   if s.startswith("lifepath-")],
    "tarot": [(s, PAGES[s][1]) for s in PAGES if s.startswith("tarot-")],
    "yume-uranai": [(s, PAGES[s][1]) for s in PAGES
                    if s.startswith("yume-") and s != "yume-uranai"],
}

_SOURCE = {
    "kichijitsu": "NASA JPL DE421由来の暦データ（/fortune-data/sekki.json・lunar_months.json）",
    "yakudoshi": "自前の計算ロジック（数え年）と節気データ（/fortune-data/sekki.json）",
    "kyusei": "天文計算による節気時刻データ（/fortune-data/sekki.json）",
    "lifepath": "自前の計算ロジック（生年月日の全桁を足す方式、11・22・33は残す）",
    "tarot": "自前作成のカード解説（タロット78枚の意味一覧と同一文面）",
    "yume": "自前作成の夢キーワード辞書（45語）",
}


def _source_of(slug):
    for prefix, src in _SOURCE.items():
        if slug.startswith(prefix):
            return src
    return "自前作成の解説"


def register(ctx):
    sites, desc = [], {}
    for slug, (title, h1, description, related, cat) in PAGES.items():
        builder = _BUILDERS[slug]
        sites.append({
            "slug": slug, "name": h1,
            "build": (lambda b: lambda site: b(site, ctx=ctx))(builder),
            "needs": None,
            "source": _source_of(slug),
            "licence": "前提条件をページ内に表示",
            "note": "占いは娯楽・目安です。入力内容は送信・保存されません。",
        })
        desc[slug] = (h1, description)
    return sites, desc
