"""厚労省の公表物（raw/ に保存）から min-wage.csv と min-wage.json を作り、3つの資料の突き合わせを行う。
実行: python3 -I build_data.py   （np_data/p01/ で）
"""
import csv, datetime, json, pathlib, re, sys
import fitz, openpyxl

HERE = pathlib.Path(__file__).resolve().parent
RAW = HERE / "raw"

# 都道府県の固定情報（統計値ではない。JIS X 0401 のコード・読み・地域区分）
PREFS = [
 ("01","北海道","ほっかいどう","北海道"),("02","青森県","あおもり","東北"),("03","岩手県","いわて","東北"),
 ("04","宮城県","みやぎ","東北"),("05","秋田県","あきた","東北"),("06","山形県","やまがた","東北"),
 ("07","福島県","ふくしま","東北"),("08","茨城県","いばらき","関東"),("09","栃木県","とちぎ","関東"),
 ("10","群馬県","ぐんま","関東"),("11","埼玉県","さいたま","関東"),("12","千葉県","ちば","関東"),
 ("13","東京都","とうきょう","関東"),("14","神奈川県","かながわ","関東"),("15","新潟県","にいがた","甲信越・北陸"),
 ("16","富山県","とやま","甲信越・北陸"),("17","石川県","いしかわ","甲信越・北陸"),("18","福井県","ふくい","甲信越・北陸"),
 ("19","山梨県","やまなし","甲信越・北陸"),("20","長野県","ながの","甲信越・北陸"),("21","岐阜県","ぎふ","東海"),
 ("22","静岡県","しずおか","東海"),("23","愛知県","あいち","東海"),("24","三重県","みえ","東海"),
 ("25","滋賀県","しが","近畿"),("26","京都府","きょうと","近畿"),("27","大阪府","おおさか","近畿"),
 ("28","兵庫県","ひょうご","近畿"),("29","奈良県","なら","近畿"),("30","和歌山県","わかやま","近畿"),
 ("31","鳥取県","とっとり","中国"),("32","島根県","しまね","中国"),("33","岡山県","おかやま","中国"),
 ("34","広島県","ひろしま","中国"),("35","山口県","やまぐち","中国"),("36","徳島県","とくしま","四国"),
 ("37","香川県","かがわ","四国"),("38","愛媛県","えひめ","四国"),("39","高知県","こうち","四国"),
 ("40","福岡県","ふくおか","九州・沖縄"),("41","佐賀県","さが","九州・沖縄"),("42","長崎県","ながさき","九州・沖縄"),
 ("43","熊本県","くまもと","九州・沖縄"),("44","大分県","おおいた","九州・沖縄"),("45","宮崎県","みやざき","九州・沖縄"),
 ("46","鹿児島県","かごしま","九州・沖縄"),("47","沖縄県","おきなわ","九州・沖縄"),
]
YEARS = list(range(2016, 2027))


def norm(s):  # 「東　京」「東  京」「茨　城　」→ 先頭1〜2字で引ける形
    return re.sub(r"[\s　]", "", s)


def short(name):  # 東京都→東京, 北海道→北海道
    return name if name == "北海道" else name[:-1]


def xl_date(v):
    if isinstance(v, datetime.datetime):
        return v.date().isoformat()
    if isinstance(v, (int, float)):
        return (datetime.date(1899, 12, 30) + datetime.timedelta(days=int(v))).isoformat()
    raise ValueError(v)


def read_xlsx():
    ws = openpyxl.load_workbook(RAW / "mhlw_h14-r8_revisions.xlsx", data_only=True).active
    rows = [r for r in ws.iter_rows(values_only=True)]
    head = rows[0]
    # 年度の列位置: 平成14年度 が列1。 西暦 = 2002 + (列-1)/2
    ycol = {}
    for k in range(25):
        ycol[2002 + k] = 1 + 2 * k
    # ヘッダの年度名で整合を確かめる（平成28→2016、令和8→2026）
    assert rows[0][ycol[2016]] == "平成28年度", rows[0][ycol[2016]]
    assert rows[0][ycol[2026]] == "令和８年度", rows[0][ycol[2026]]
    assert rows[0][ycol[2019]] == "令和元年度", rows[0][ycol[2019]]
    data = {}
    avg = {}
    for r in rows[2:]:
        if r[0] is None:
            continue
        n = norm(r[0])
        if n == "全国加重平均額":
            for y in YEARS:
                avg[y] = r[ycol[y]]
            continue
        data[n] = {y: (int(r[ycol[y]]), xl_date(r[ycol[y] + 1])) for y in YEARS}
    return data, avg


def read_pdf_rows(path, kind):
    """kind='toshin': 県名,ランク,目安額,改定額,(旧額),引上げ,目安差,発効日。 kind='ichiran': 県名,改定額,(旧),引上げ,前年比%,発効日"""
    t = fitz.open(path)[0].get_text().split("\n")
    out = {}
    i = 0
    while i < len(t):
        n = norm(t[i])
        if n in {norm(p[1]) for p in PREFS} | {"北海道"} or n in {short(p[1]) for p in PREFS}:
            if kind == "toshin":
                rec = t[i + 1: i + 8]  # ランク, 目安額, 改定額, (改定前), 引上げ額, 目安差額, 発効日
                wage = int(rec[2].replace(",", "")); old = int(re.search(r"[\d,]+", rec[3]).group(0).replace(",", ""))
                inc = int(rec[4]); eff = rec[6]
                out[n] = dict(w=wage, old=old, inc=inc, d=eff)
                i += 8
            else:
                rec = t[i + 1: i + 6]
                wage = int(rec[0].replace(",", "")); old = int(re.search(r"[\d,]+", rec[1]).group(0).replace(",", ""))
                inc = int(rec[2]); pct = rec[3]; eff = rec[4]
                out[n] = dict(w=wage, old=old, inc=inc, pct=pct, d=eff)
                i += 6
        else:
            i += 1
    return out


def wareki_to_iso(s):
    m = re.match(r"令和(\d+)年(\d+)月(\d+)日", s.strip())
    return datetime.date(2018 + int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()


def main():
    xl, avg = read_xlsx()
    toshin = read_pdf_rows(RAW / "mhlw_r8_toshin_besshi.pdf", "toshin")
    ichiran = read_pdf_rows(RAW / "mhlw_r8_zenkoku_ichiran.pdf", "ichiran")
    assert len(xl) == 47 and len(toshin) == 47 and len(ichiran) == 47, (len(xl), len(toshin), len(ichiran))
    problems = []
    keymap = {}
    for code, name, kana, block in PREFS:
        k = norm(name) if norm(name) in xl else short(name)
        if k not in xl:
            problems.append(f"xlsxに無い: {name}")
        keymap[code] = k
    for code, name, kana, block in PREFS:
        k = keymap[code]
        x26 = xl[k][2026]; x25 = xl[k][2025]
        for src, label in ((toshin, "答申別紙PDF"), (ichiran, "全国一覧PDF")):
            r = src.get(norm(name)) or src.get(short(name))
            if r is None:
                problems.append(f"{label}に無い: {name}"); continue
            if r["w"] != x26[0]: problems.append(f"{name} 2026額 xlsx={x26[0]} {label}={r['w']}")
            if r["old"] != x25[0]: problems.append(f"{name} 2025額 xlsx={x25[0]} {label}旧額={r['old']}")
            if r["inc"] != x26[0] - x25[0]: problems.append(f"{name} 引上げ額 {label}")
            if wareki_to_iso(r["d"]) != x26[1]: problems.append(f"{name} 2026発効日 xlsx={x26[1]} {label}={wareki_to_iso(r['d'])}")
            if label == "全国一覧PDF":
                calc = f"{round((x26[0]-x25[0])/x25[0]*1000+1e-9)/10:.1f}%"
                if calc != r["pct"]: problems.append(f"{name} 前年比 計算={calc} PDF={r['pct']}")
    print("突き合わせの不一致:", len(problems))
    for p in problems: print(" -", p)
    # CSV
    with open(HERE / "min-wage.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f); wr.writerow(["year", "code", "wage", "effective"])
        for code, name, kana, block in PREFS:
            for y in YEARS:
                w, d = xl[keymap[code]][y]
                wr.writerow([y, code, w, d])
    # JSON
    prefs = []
    for code, name, kana, block in PREFS:
        hist = {str(y): {"w": xl[keymap[code]][y][0], "d": xl[keymap[code]][y][1]} for y in YEARS}
        prefs.append({"code": code, "name": name, "kana": kana, "block": block, "hist": hist})
    meta = {
        "fy_latest": 2026, "updated": "2026-12-24",
        "national_avg": {str(y): int(round(avg[y])) for y in YEARS},
        "status": {"2026": "発効済"},
        "source": "厚生労働省「地域別最低賃金の全国一覧」「平成14年度から令和8年度までの地域別最低賃金改定状況」ほか",
        "license_note": "公共データ利用規約（第1.0版）。出典を表示し、加工した旨を明記",
        "license_url": "https://www.digital.go.jp/resources/open_data/public_data_license_v1.0",
    }
    (HERE / "min-wage.json").write_text(json.dumps({"meta": meta, "prefs": prefs}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("avg", meta["national_avg"])
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
