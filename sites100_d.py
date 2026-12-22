"""Sites No.76-100. register(ctx) -> (sites, desc). See sites100_common."""
from sites100_common import calc_site, esc, list_site, search_box, snap_site, table, table_with_id
import evergreen


def _link(url, label="公式ページ"):
    return (f'<a href="{esc(url)}" target="_blank" rel="noopener">{label}</a>'
            if url else "—")


def _num(v):
    return f"{v:,}" if isinstance(v, (int, float)) else esc(v if v is not None else "—")


def _osm_row(it):
    coord = (f"{it['lat']:.4f}, {it['lon']:.4f}"
             if it.get("lat") is not None and it.get("lon") is not None else "未確認")
    return [esc(it.get("city", "")), esc(it.get("name", "")), esc(it.get("kind", "")),
            coord, _link(it.get("website", ""), "公式サイト")]


OSM_NOTE = ("OpenStreetMapに名前付きで登録された地点のみを主要6都市（東京・大阪・名古屋・"
            "福岡・札幌・仙台）から掲載しています。登録漏れ・閉業・移転が反映されていない"
            "場合があり、網羅的な一覧ではありません。利用前に現地・公式情報を確認してください。")


def register(ctx):
    sites, desc = [], {}

    def add(slug, name, blurb, source, licence, note, build):
        site = {"slug": slug, "name": name, "build": build, "needs": None,
                "source": source, "licence": licence, "note": note}
        sites.append(site)
        desc[slug] = (name, blurb)
        return site

    # 76 ndl-new-books
    s = add("ndl-new-books", "国会図書館の新着書誌", "直近3週間に発行された書誌を国立国会図書館サーチから一覧化",
            "国立国会図書館サーチ（NDL Search）OpenSearch API", "出典を表示して利用",
            "書誌情報は取得時点の登録内容です。発売日順の新刊カレンダーとは切り口が異なります。",
            None)
    s["build"] = lambda site=s: snap_site(
        ctx, site, "ndl-new-books", "直近3週間の新着書誌一覧",
        "国立国会図書館サーチに登録された直近3週間発行の書誌一覧",
        "発行日が直近3週間の書誌を新しい順に掲載しています（納本・登録の時期により"
        "発行直後の本が載らない場合があります）。",
        ["発行日", "書名", "著者", "出版社", "種別", "リンク"],
        lambda it: [esc(it.get("date", "")), esc(it.get("title", "")),
                    esc(it.get("author", "")), esc(it.get("publisher", "")),
                    esc(it.get("kind", "")), _link(it.get("url", ""), "NDLサーチ")],
        notes=["書誌の詳細・所蔵状況はリンク先の国立国会図書館サーチで確認してください。"])

    # 77 aozora-new
    s = add("aozora-new", "青空文庫の新着作品", "青空文庫に最近公開された作品を公開日順に一覧化",
            "青空文庫 公開作品一覧データ（CSV）", "出典を表示して利用",
            "公開日は青空文庫への掲載日です。本文の利用条件は各作品の図書カードを確認してください。",
            None)
    s["build"] = lambda site=s: snap_site(
        ctx, site, "aozora-new", "公開日順の新着作品一覧",
        "青空文庫に最近公開された作品の一覧",
        "青空文庫の公開作品一覧データから、公開日の新しい作品を掲載しています。",
        ["公開日", "作品名", "著者", "文字遣い", "リンク"],
        lambda it: [esc(it.get("date", "")), esc(it.get("title", "")),
                    esc(it.get("author", "")), esc(it.get("kana", "")),
                    _link(it.get("url", ""), "図書カード")])

    # 78 subsidy-list
    s = add("subsidy-list", "補助金・助成金の公募一覧", "Jグランツで受付中の補助金・助成金を締切順に一覧化",
            "Jグランツ（デジタル庁）補助金検索API", "出典を表示して利用",
            "一覧表示のみで、申請可否の判断は行いません。対象・要件は各公募の公式要領を確認してください。",
            None)
    s["build"] = lambda site=s: snap_site(
        ctx, site, "subsidy-list", "受付中の公募一覧（締切順）",
        "Jグランツ受付中の補助金・助成金の一覧",
        "キーワード「補助」「助成」で検索した受付中の公募を、受付終了日の近い順に"
        "掲載しています。検索条件に当たらない公募は含まれません。",
        ["公募名", "実施機関", "対象地域", "受付開始", "受付終了", "上限額（円）"],
        lambda it: [esc(it.get("title", "")), esc(it.get("institution", "") or "—"),
                    esc(it.get("area", "") or "—"), esc(it.get("start", "")),
                    esc(it.get("end", "")), _num(it.get("max_limit"))],
        notes=['詳細・申請は<a href="https://www.jgrants-portal.go.jp/" target="_blank" '
               'rel="noopener">Jグランツ公式サイト</a>で確認してください。'])

    # 79 law-updates
    s = add("law-updates", "法令の新着・改正一覧", "直近120日に公布された法令をe-Gov法令APIから一覧化",
            "e-Gov法令検索 API（デジタル庁）", "出典を表示して利用",
            "一覧表示のみで、法令の解釈や助言は行いません。条文はe-Gov法令検索の公式表示を確認してください。",
            None)
    s["build"] = lambda site=s: snap_site(
        ctx, site, "law-updates", "直近120日に公布された法令一覧",
        "e-Gov法令APIによる直近の公布法令一覧",
        "公布日が直近120日の法令を新しい順に掲載しています。",
        ["公布日", "法令名", "法令番号", "種別", "分野", "改正施行日"],
        lambda it: [esc(it.get("date", "")), esc(it.get("title", "")),
                    esc(it.get("law_num", "")), esc(it.get("kind", "")),
                    esc(it.get("category", "") or "—"), esc(it.get("enforcement", "") or "—")],
        notes=['条文は<a href="https://laws.e-gov.go.jp/" target="_blank" rel="noopener">'
               'e-Gov法令検索</a>で確認してください。'])

    # 80 pypi-trend
    s = add("pypi-trend", "PyPI人気パッケージ推移", "主要Pythonパッケージの直近ダウンロード数を一覧化",
            "pypistats API（PyPIダウンロード統計）", "出典を表示して利用",
            "ダウンロード数にはCI等の自動取得も含まれ、利用者数そのものではありません。",
            None)
    s["build"] = lambda site=s: snap_site(
        ctx, site, "pypi-trend", "直近1週間のダウンロード数ランキング",
        "主要PyPIパッケージの直近ダウンロード数",
        "主要パッケージの直近1週間のダウンロード数が多い順です。",
        ["順位", "パッケージ", "直近1日", "直近1週間", "直近1か月"],
        lambda it: [esc(it.get("_rank", "")), esc(it.get("name", "")),
                    _num(it.get("last_day")), _num(it.get("last_week")),
                    _num(it.get("last_month"))])

    # 81 github-trending
    s = add("github-trending", "GitHubスター急上昇", "直近30日に作成されスターを集めたリポジトリ一覧",
            "GitHub REST API（リポジトリ検索）", "出典を表示して利用",
            "「直近30日に作成＋スター数順」という独自の切り口で、GitHub公式のトレンドではありません。",
            None)
    s["build"] = lambda site=s: snap_site(
        ctx, site, "github-trending", "直近30日作成・スター数順リポジトリ",
        "GitHubで直近30日に作成されスターを集めたリポジトリ一覧",
        "直近30日に作成されたリポジトリをスター数の多い順に掲載しています。",
        ["リポジトリ", "スター数", "言語", "作成日", "説明"],
        lambda it: [_link(it.get("url", ""), it.get("name", "")), _num(it.get("stars")),
                    esc(it.get("language", "") or "—"), esc(it.get("created", "")),
                    esc(it.get("desc", ""))])

    # 82 wikipedia-ranking
    s = add("wikipedia-ranking", "Wikipedia閲覧数ランキング", "日本語版Wikipediaの日別閲覧数上位記事",
            "Wikimedia Pageviews API（日本語版Wikipedia）", "出典を表示して利用",
            "閲覧数はWikimediaの集計値です。特別ページ等は除いています。",
            None)

    def build_wiki(site=s):
        snap = ctx["load_snap"]("wikipedia-ranking")
        target = snap.get("target_date", "") if snap else ""
        return snap_site(
            ctx, site, "wikipedia-ranking", "日別閲覧数ランキング",
            "日本語版Wikipediaの日別閲覧数上位記事",
            f"対象日 {target} の閲覧数上位記事です（集計の都合で数日前の日付になります）。",
            ["順位", "記事名", "閲覧数"],
            lambda it: [esc(it.get("rank", "")), _link(it.get("url", ""), it.get("title", "")),
                        _num(it.get("views"))])
    s["build"] = build_wiki

    # 83 on-this-day
    s = add("on-this-day", "今日は何の日", "日本語版Wikipediaの日付ページから今日のできごと・誕生日・忌日",
            "日本語版Wikipediaの日付ページ（CC BY-SA）", "CC BY-SA（出典表示）",
            "Wikipediaの記述に基づきます。記念日の制定根拠などは各出典を確認してください。",
            None)

    def build_otd(site=s):
        snap = ctx["load_snap"]("on-this-day")
        page = snap.get("page", "") if snap else ""
        return snap_site(
            ctx, site, "on-this-day", f"{page}のできごと・誕生日・忌日",
            "今日の日付にまつわるできごと・誕生日・忌日の一覧",
            f"日本語版Wikipedia「{page}」のできごと・誕生日・忌日を掲載しています。",
            ["区分", "年", "内容"],
            lambda it: [esc(it.get("kind", "")), esc(it.get("year", "") or "—"),
                        esc(it.get("text", ""))], limit=150)
    s["build"] = build_otd

    # 84 rocket-launches
    s = add("rocket-launches", "ロケット打ち上げスケジュール", "今後のロケット打ち上げ予定を日時順に一覧化",
            "Launch Library 2（The Space Devs）", "出典を表示して利用",
            "打ち上げ日時は変更・延期される場合があります。時刻はUTC表示です。",
            None)
    s["build"] = lambda site=s: snap_site(
        ctx, site, "rocket-launches", "今後の打ち上げ予定一覧",
        "ロケット打ち上げスケジュール（UTC）",
        "今後の打ち上げ予定を予定日時の順に掲載しています（時刻はUTC、日本時間は+9時間）。",
        ["予定日時（UTC）", "ミッション", "事業者", "発射場", "状態"],
        lambda it: [esc(it.get("net", "")), esc(it.get("name", "")),
                    esc(it.get("provider", "") or "—"), esc(it.get("pad", "") or "—"),
                    esc(it.get("status", "") or "—")])

    # 85 asteroid-approach
    s = add("asteroid-approach", "地球に接近する小惑星", "今後14日に地球へ近づく小惑星をNASA/JPLデータで一覧化",
            "NASA/JPL SBDB Close Approach Data API", "出典を表示して利用",
            "距離0.05au（約19.5月距離）以内の接近のみ掲載しています。危険度の判断は行いません。",
            None)
    s["build"] = lambda site=s: snap_site(
        ctx, site, "asteroid-approach", "今後14日の接近小惑星一覧",
        "地球に接近する小惑星の一覧（NASA/JPL）",
        "今後14日に地球から0.05au以内へ近づく小惑星です。月距離は地球〜月の平均距離を"
        "1とした目安です。",
        ["接近日時（UTC）", "小惑星", "距離（au）", "距離（月距離）", "相対速度（km/s）", "絶対等級H"],
        lambda it: [esc(it.get("date", "")), esc(it.get("name", "")),
                    esc(it.get("dist_au", "")), esc(it.get("dist_ld", "")),
                    esc(it.get("v_rel", "") if it.get("v_rel") is not None else "—"),
                    esc(it.get("h", "") or "—")],
        notes=['詳細は<a href="https://cneos.jpl.nasa.gov/ca/" target="_blank" rel="noopener">'
               'NASA/JPL CNEOS</a>の公式情報を確認してください。'])

    # 86 solar-activity
    s = add("solar-activity", "オーロラ・太陽活動の予報", "NOAAの地磁気Kp指数の実測・予報と警報一覧",
            "NOAA Space Weather Prediction Center", "出典を表示して利用",
            "Kp指数は地磁気活動の目安です。オーロラの見え方は場所・天気・月明かりでも変わります。",
            None)

    def build_solar(site=s):
        snap = ctx["load_snap"]("solar-activity")
        if not snap:
            body = (f"<h1>{esc(site['name'])}</h1>"
                    "<p>取得できませんでした（次回更新で再取得します）</p>")
            return {"index.html": ctx["page"](site, "Kp指数の実測・予報",
                                              "NOAAの地磁気Kp指数と警報", body, "")}
        rows = [[esc(it.get("time", "")), esc(it.get("kp", "")),
                 esc({"observed": "実測", "estimated": "推定", "predicted": "予報"}.get(
                     it.get("observed", ""), it.get("observed", ""))),
                 esc(it.get("scale", "") or "—")] for it in snap.get("items", [])]
        alerts = "".join(
            f"<li>{esc(a.get('issued', ''))} UTC: {esc(a.get('message', ''))}</li>"
            for a in snap.get("alerts", []))
        body = (f"<h1>{esc(site['name'])}</h1><p>{ctx['snap_note'](snap)}。"
                "NOAA SWPCの惑星Kp指数（3時間ごと、時刻はUTC）です。Kpが大きいほど"
                "地磁気活動が活発で、オーロラが見える範囲が広がる目安になります"
                "（日本付近で見える目安は一般にKp7以上とされます）。</p>"
                + table(["時刻（UTC）", "Kp指数", "区分", "NOAAスケール"], rows)
                + (f"<h2>直近の警報・注意報（原文抜粋）</h2><ul>{alerts}</ul>" if alerts else "")
                + '<p>詳細は<a href="https://www.swpc.noaa.gov/" target="_blank" '
                  'rel="noopener">NOAA SWPC</a>の公式情報を確認してください。</p>')
        return {"index.html": ctx["page"](site, "Kp指数の実測・予報",
                                          "NOAAの地磁気Kp指数と警報一覧", body, "")}
    s["build"] = build_solar

    # 87 meteor-calendar
    s = add("meteor-calendar", "流星群・彗星のカレンダー", "主要流星群の極大日・活動期間・ZHRの目安",
            "自前作成の主要流星群表（極大日は例年の日付）", "前提条件をページ内に表示",
            "極大日は年により前後します。彗星の接近情報は国立天文台等の公式案内を確認してください。",
            None)
    s["build"] = lambda site=s: snap_site(
        ctx, site, "meteor-calendar", "主要流星群の極大日カレンダー",
        "主要流星群の極大日・活動期間・出現数の目安",
        "主要流星群の極大日（例年の日付）を近い順に掲載しています。ZHRは理想条件での"
        "1時間あたり出現数の目安で、実際に見える数は空の暗さ・月明かりで変わります。",
        ["極大日（例年）", "流星群", "活動期間", "ZHR（目安）"],
        lambda it: [esc(it.get("peak", "")), esc(it.get("name", "")),
                    esc(it.get("period", "")), esc(it.get("zhr", ""))],
        notes=['彗星の接近・明るさは<a href="https://www.nao.ac.jp/astro/sky/" '
               'target="_blank" rel="noopener">国立天文台「ほしぞら情報」</a>等の'
               '公式案内を確認してください。'])

    # 88 sea-temperature
    s = add("sea-temperature", "全国の海面水温", "日本周辺の主要海域の海面水温モデル値を一覧化",
            "Open-Meteo Marine（海面水温モデル値）", "CC BY 4.0（Open-Meteo）",
            "モデル値であり実測ではありません。海水浴・漁業等の判断には気象庁等の公式情報を確認してください。",
            None)
    s["build"] = lambda site=s: snap_site(
        ctx, site, "sea-temperature", "主要海域の海面水温一覧",
        "日本周辺の主要海域の海面水温（モデル値）",
        "主要海域の代表地点における海面水温のモデル値です。",
        ["海域", "海面水温（℃）", "対象時刻（JST）", "代表地点（緯度, 経度）"],
        lambda it: [esc(it.get("area", "")), esc(it.get("temp", "")),
                    esc(it.get("time", "")), f"{it.get('lat', '')}, {it.get('lon', '')}"])

    # 89-93 OSM maps
    osm_defs = [
        ("ev-charging", "EV充電スタンドマップ", "主要6都市のEV充電スタンド一覧（OpenStreetMap）",
         "主要6都市でOpenStreetMapに登録されたEV充電スタンドです。充電方式・料金・"
         "利用可否は掲載していないため、利用前に事業者の公式情報を確認してください。"),
        ("wifi-spots", "公衆Wi-Fiスポットマップ", "主要6都市の公衆Wi-Fiスポット一覧（OpenStreetMap）",
         "主要6都市でOpenStreetMapにWi-Fiあり（internet_access=wlan）と登録された地点です。"
         "SSID・接続条件は掲載していないため、現地の案内を確認してください。"),
        ("public-toilets", "公衆トイレマップ", "主要6都市の公衆トイレ一覧（OpenStreetMap）",
         "主要6都市でOpenStreetMapに名前付きで登録された公衆トイレです。"
         "名前のないトイレは含まれません。"),
        ("coin-laundry", "コインランドリーマップ", "主要6都市のコインランドリー一覧（OpenStreetMap）",
         "主要6都市でOpenStreetMapに登録されたコインランドリーです。"
         "料金・営業時間は各店舗の公式情報を確認してください。"),
        ("sento-map", "銭湯マップ", "主要6都市の銭湯・公衆浴場一覧（OpenStreetMap）",
         "主要6都市でOpenStreetMapに登録された銭湯・公衆浴場です（温泉地ガイドとは"
         "別の切り口です）。料金・営業時間・定休日は各施設の公式情報を確認してください。"),
    ]
    for slug, name, blurb, intro in osm_defs:
        s = add(slug, name, blurb, "OpenStreetMap（ODbL）Overpass API", "ODbL",
                "登録漏れ・閉業・移転が反映されていない場合があります。網羅的な一覧ではありません。",
                None)
        s["build"] = (lambda site, sl, intr: lambda _site=None: snap_site(
            ctx, site, sl, site["name"] + "（主要6都市）", desc[sl][1], intr,
            ["都市", "施設名", "種別", "座標（緯度, 経度）", "リンク"], _osm_row,
            notes=[OSM_NOTE], limit=200))(s, slug, intro)

    # 94 size-convert (fixed tables)
    s = add("size-convert", "靴・服・指輪サイズの国別換算", "靴・服・指輪サイズのJP/US/UK/EU対応表",
            "自前作成の一般的なサイズ対応表", "メーカー差がある旨をページ内に表示",
            "対応表は一般的な目安です。メーカー・ブランドにより実寸が異なります。",
            None)

    def build_size(site=s):
        men = [(24.5, 6.5, 6, 39), (25.0, 7, 6.5, 40), (25.5, 7.5, 7, 40.5),
               (26.0, 8, 7.5, 41), (26.5, 8.5, 8, 42), (27.0, 9, 8.5, 42.5),
               (27.5, 9.5, 9, 43), (28.0, 10, 9.5, 44), (28.5, 10.5, 10, 44.5),
               (29.0, 11, 10.5, 45), (30.0, 12, 11.5, 46)]
        women = [(22.0, 5, 3, 35.5), (22.5, 5.5, 3.5, 36), (23.0, 6, 4, 36.5),
                 (23.5, 6.5, 4.5, 37.5), (24.0, 7, 5, 38), (24.5, 7.5, 5.5, 38.5),
                 (25.0, 8, 6, 39), (25.5, 8.5, 6.5, 40), (26.0, 9, 7, 40.5)]
        clothes = [("XS", "XS", "34〜36", "3〜5号"), ("S", "S", "36〜38", "7〜9号"),
                   ("M", "M", "38〜40", "9〜11号"), ("L", "L", "40〜42", "11〜13号"),
                   ("XL", "XL", "42〜44", "13〜15号"), ("XXL", "2XL", "44〜46", "15〜17号")]
        rings = [(7, 3.75, 47), (9, 4.5, 49), (11, 5.25, 51), (13, 6, 53),
                 (15, 7, 55), (17, 8, 57), (19, 9, 59), (21, 10, 61), (23, 11, 63)]
        body = (f"<h1>{esc(site['name'])}</h1>"
                "<p>靴・服・指輪サイズの一般的な国別対応表です（最終確認日: 2026-12-22）。"
                "メーカー・ブランドにより実寸や表記が異なるため、購入前に各ブランドの"
                "サイズ表と実寸を確認してください。</p>"
                + search_box("data-table", "サイズで検索", "例: 27.0")
                + "<h2>靴（メンズ）</h2>"
                + table_with_id("data-table", ["JP（cm）", "US", "UK", "EU"],
                                [[esc(a), esc(b), esc(c), esc(d)] for a, b, c, d in men])
                + "<h2>靴（レディース）</h2>"
                + table(["JP（cm）", "US", "UK", "EU"],
                        [[esc(a), esc(b), esc(c), esc(d)] for a, b, c, d in women])
                + "<h2>服（トップス目安）</h2>"
                + table(["JP", "US", "EU", "JP号数（レディース目安）"],
                        [[esc(a), esc(b), esc(c), esc(d)] for a, b, c, d in clothes])
                + "<h2>指輪</h2>"
                + table(["JP（号）", "US", "EU（内周mm）"],
                        [[esc(a), esc(b), esc(c)] for a, b, c in rings])
                + "<p>指輪のEU表記は内周のmmです。JP号数は内周mmから約40を引いた値が目安です。</p>")
        return {"index.html": ctx["page"](site, "靴・服・指輪サイズ対応表",
                                          "靴・服・指輪サイズのJP/US/UK/EU対応表", body, "")}
    s["build"] = build_size

    # 95 kanji-numbers
    s = add("kanji-numbers", "漢数字・大字変換", "算用数字を漢数字と大字（金額表記）に変換",
            "自前の計算ロジック", "前提条件をページ内に表示",
            "変換結果は表記の目安です。公的書類では提出先の指定表記を確認してください。",
            None)
    s["build"] = lambda site=s: calc_site(
        ctx, site, "漢数字・大字（金額）変換ツール",
        "算用数字を漢数字と大字に変換するツール",
        "金額などの算用数字を、漢数字と大字（壱・弐・参など）に変換します。",
        '<p><label for="kn">数値（0〜9999兆）</label> '
        '<input id="kn" type="number" min="0" max="9999999999999999" value="1234567"> '
        '<button onclick="calcKanji()">変換する</button></p>',
        "kn-r",
        "1,234,567 は漢数字で「百二十三万四千五百六十七」、大字で「壱百弐拾参万四千五百六拾七」です。",
        ["四桁ごとに万・億・兆の単位を付ける一般的な表記です。",
         "大字は壱・弐・参・拾・佰・阡など金額表記で使われる字体です（機関により指定が異なります）。",
         "小数・負数は対象外です。"],
        """
const K='〇一二三四五六七八九',D='〇壱弐参四伍六七八九';
function group(n,digits,ten,hun,thou){let s='';const d=[Math.floor(n/1000),Math.floor(n/100)%10,Math.floor(n/10)%10,n%10];
 const u=[thou,hun,ten,''];for(let i=0;i<4;i++){if(d[i]===0)continue;
  if(!(d[i]===1&&i<3))s+=digits[d[i]];s+=u[i];}return s;}
function conv(n,digits,ten,hun,thou){if(n===0)return digits[0];const units=['','万','億','兆'];let s='',i=0;
 while(n>0){const g=n%10000;if(g>0)s=group(g,digits,ten,hun,thou)+units[i]+s;n=Math.floor(n/10000);i++;}return s;}
function calcKanji(){const n=Math.floor(parseFloat(document.getElementById('kn').value));
 const r=document.getElementById('kn-r');
 if(!(n>=0)||n>9999999999999999){r.textContent='0〜9999兆の整数を入力してください';return;}
 r.textContent='漢数字: '+conv(n,K,'十','百','千')+' / 大字: '+conv(n,D,'拾','佰','阡');}
""", extra=evergreen.kanji())

    # 96 dew-point
    s = add("dew-point", "露点・結露の計算", "気温と湿度から露点温度をMagnus式で計算",
            "Magnus式（露点近似式）による自前の計算", "式の出典をページ内に表示",
            "計算結果は目安です。結露の発生は表面温度・換気・断熱条件でも変わります。",
            None)
    s["build"] = lambda site=s: calc_site(
        ctx, site, "露点温度と結露の目安計算",
        "気温・相対湿度から露点温度を計算するツール",
        "気温と相対湿度から露点温度を計算します。窓や壁の表面温度が露点を下回ると"
        "結露しやすくなります。",
        '<p><label for="dt">気温（℃）</label> <input id="dt" type="number" step="0.1" value="25"> '
        '<label for="dh">相対湿度（%）</label> <input id="dh" type="number" step="1" value="60"> '
        '<label for="ds">表面温度（℃・任意）</label> <input id="ds" type="number" step="0.1" value="15"> '
        '<button onclick="calcDew()">計算する</button></p>',
        "dew-r",
        "気温25℃・相対湿度60%では露点は約16.7℃です。表面温度15℃は露点を下回るため、"
        "その面では結露しやすい状態です。",
        ["露点はMagnus式（a=17.27、b=237.7℃）による近似です。出典: Alduchov &amp; Eskridge (1996) の係数に基づく一般的な近似式。",
         "相対湿度は水面に対する値として扱います。氷点下では霜点との差が出ます。",
         "結露の有無は表面温度の実測値で判断してください。"],
        """
function calcDew(){const t=parseFloat(document.getElementById('dt').value);
 const rh=parseFloat(document.getElementById('dh').value);
 const surf=parseFloat(document.getElementById('ds').value);
 const r=document.getElementById('dew-r');
 if(!(rh>0&&rh<=100)||isNaN(t)){r.textContent='気温と湿度（1〜100%）を入力してください';return;}
 const a=17.27,b=237.7,alpha=Math.log(rh/100)+a*t/(b+t),dew=b*alpha/(a-alpha);
 let s='露点温度 約 '+dew.toFixed(1)+' ℃';
 if(!isNaN(surf))s+=' / 表面温度 '+surf.toFixed(1)+' ℃ は露点より '+(surf<dew?'低いため結露しやすい状態です':'高いため結露しにくい状態です');
 r.textContent=s;}
""")

    # 97 unit-convert
    s = add("unit-convert", "汎用単位換算", "長さ・重さ・温度・速度の単位換算ツール",
            "自前の計算ロジック（国際単位系の定義値）", "前提条件をページ内に表示",
            "換算係数は定義値・一般的な近似値です。取引・計量では法定計量単位を確認してください。",
            None)
    s["build"] = lambda site=s: calc_site(
        ctx, site, "長さ・重さ・温度・速度の単位換算",
        "長さ・重さ・温度・速度の汎用単位換算ツール",
        "数値と単位を選ぶと、同じ種類の各単位に換算します。",
        '<p><label for="uc-cat">種類</label> <select id="uc-cat" onchange="fillUnits()">'
        '<option value="length">長さ</option><option value="weight">重さ</option>'
        '<option value="temp">温度</option><option value="speed">速度</option></select> '
        '<label for="uc-val">数値</label> <input id="uc-val" type="number" step="any" value="1"> '
        '<label for="uc-from">単位</label> <select id="uc-from"></select> '
        '<button onclick="calcUnit()">換算する</button></p>',
        "uc-r",
        "1マイルは約1.609km、100°Fは約37.8℃、60mphは約96.6km/hです。",
        ["1インチ=2.54cm、1フィート=30.48cm、1マイル=1.609344km、1ポンド=453.59237g、1ノット=1.852km/h（定義値）。",
         "温度は ℃ = (°F − 32) × 5/9、K = ℃ + 273.15 で換算します。"],
        """
const U={length:{'mm':0.001,'cm':0.01,'m':1,'km':1000,'インチ':0.0254,'フィート':0.3048,'ヤード':0.9144,'マイル':1609.344},
 weight:{'g':1,'kg':1000,'t':1000000,'ポンド(lb)':453.59237,'オンス(oz)':28.349523125},
 speed:{'km/h':1,'m/s':3.6,'mph':1.609344,'ノット':1.852},
 temp:{'℃':1,'°F':1,'K':1}};
function fillUnits(){const cat=document.getElementById('uc-cat').value,sel=document.getElementById('uc-from');
 sel.innerHTML='';for(const u in U[cat]){const o=document.createElement('option');o.value=u;o.textContent=u;sel.appendChild(o);}}
function calcUnit(){const cat=document.getElementById('uc-cat').value,from=document.getElementById('uc-from').value;
 const v=parseFloat(document.getElementById('uc-val').value),r=document.getElementById('uc-r');
 if(isNaN(v)){r.textContent='数値を入力してください';return;}
 let out=[];
 if(cat==='temp'){let c=from==='℃'?v:from==='°F'?(v-32)*5/9:v-273.15;
  out=['℃: '+c.toFixed(2),'°F: '+(c*9/5+32).toFixed(2),'K: '+(c+273.15).toFixed(2)];}
 else{const base=v*U[cat][from];for(const u in U[cat])out.push(u+': '+(base/U[cat][u]).toPrecision(6).replace(/\\.?0+$/,''));}
 r.textContent=out.join(' / ');}
fillUnits();
""", extra=evergreen.unit())

    # 98 bpm-calc
    s = add("bpm-calc", "BPM・メトロノーム計算", "BPMから1拍・小節の秒数とディレイタイムを計算、タップ計測付き",
            "自前の計算ロジック", "前提条件をページ内に表示",
            "タップ計測はブラウザ内の時刻差による目安です。",
            None)
    s["build"] = lambda site=s: calc_site(
        ctx, site, "BPM換算とタップテンポ計測",
        "BPMから拍・小節の秒数とディレイタイムを計算するツール",
        "BPM（1分間の拍数）から1拍・1小節の長さと、付点・3連のディレイタイムを計算します。"
        "タップボタンでテンポを測ることもできます。",
        '<p><label for="bpm">BPM</label> <input id="bpm" type="number" step="0.1" value="120"> '
        '<label for="beats">1小節の拍数</label> <input id="beats" type="number" step="1" value="4"> '
        '<button onclick="calcBpm()">計算する</button> '
        '<button onclick="tapTempo()">タップで測る</button></p>',
        "bpm-r",
        "BPM120では1拍=0.5秒（500ms）、4/4拍子の1小節=2秒、付点8分=375msです。",
        ["1拍の秒数 = 60 ÷ BPM で計算します。",
         "タップ計測は直近のタップ間隔の平均です。2秒以上空けるとリセットされます。"],
        """
function calcBpm(){const bpm=parseFloat(document.getElementById('bpm').value);
 const beats=parseFloat(document.getElementById('beats').value)||4;
 const r=document.getElementById('bpm-r');
 if(!(bpm>0)){r.textContent='BPMを入力してください';return;}
 const beat=60/bpm;
 r.textContent='1拍 '+(beat*1000).toFixed(0)+' ms / 1小節 '+(beat*beats).toFixed(2)+' 秒'
  +' / 付点8分 '+(beat*750).toFixed(0)+' ms / 8分3連 '+(beat*1000/3).toFixed(0)+' ms';}
let taps=[];
function tapTempo(){const now=performance.now();
 if(taps.length&&now-taps[taps.length-1]>2000)taps=[];
 taps.push(now);if(taps.length>9)taps.shift();
 if(taps.length>=2){const iv=(taps[taps.length-1]-taps[0])/(taps.length-1);
  document.getElementById('bpm').value=(60000/iv).toFixed(1);calcBpm();}}
""")

    # 99 depth-of-field
    s = add("depth-of-field", "写真の被写界深度・露出計算", "焦点距離・絞り・距離から被写界深度とEVを計算",
            "自前の計算ロジック（薄レンズ近似）", "前提条件をページ内に表示",
            "計算結果は目安です。実際のボケ量はレンズ・センサー・表示サイズでも変わります。",
            None)
    s["build"] = lambda site=s: calc_site(
        ctx, site, "被写界深度と露出（EV）計算",
        "焦点距離・絞り・撮影距離から被写界深度を計算するツール",
        "焦点距離・絞り・撮影距離・センサーサイズから、ピントが合って見える範囲"
        "（被写界深度）と過焦点距離、露出値EVを計算します。",
        '<p><label for="df-f">焦点距離（mm）</label> <input id="df-f" type="number" step="1" value="50"> '
        '<label for="df-n">絞り（F値）</label> <input id="df-n" type="number" step="0.1" value="2.8"> '
        '<label for="df-s">撮影距離（m）</label> <input id="df-s" type="number" step="0.1" value="3"> '
        '<label for="df-c">センサー</label> <select id="df-c">'
        '<option value="0.029">フルサイズ</option><option value="0.019">APS-C</option>'
        '<option value="0.015">マイクロフォーサーズ</option></select> '
        '<label for="df-t">シャッター速度（秒の分母）</label> '
        '<input id="df-t" type="number" step="1" value="250"> '
        '<label for="df-iso">ISO</label> <input id="df-iso" type="number" step="1" value="100"> '
        '<button onclick="calcDof()">計算する</button></p>',
        "dof-r",
        "50mm・F2.8・撮影距離3m・フルサイズでは、被写界深度は約2.73m〜3.31m、"
        "過焦点距離は約30.8mです。",
        ["許容錯乱円はフルサイズ0.029mm、APS-C 0.019mm、マイクロフォーサーズ0.015mmとしています。",
         "薄レンズ近似による計算で、回折やレンズ収差は含みません。",
         "EV（ISO100換算）= log2(F値² ÷ シャッター秒数) − log2(ISO ÷ 100) で計算します。"],
        """
function calcDof(){const f=parseFloat(document.getElementById('df-f').value);
 const n=parseFloat(document.getElementById('df-n').value);
 const s=parseFloat(document.getElementById('df-s').value)*1000;
 const c=parseFloat(document.getElementById('df-c').value);
 const t=1/(parseFloat(document.getElementById('df-t').value)||250);
 const iso=parseFloat(document.getElementById('df-iso').value)||100;
 const r=document.getElementById('dof-r');
 if(!(f>0&&n>0&&s>f)){r.textContent='焦点距離・F値・撮影距離を入力してください';return;}
 const h=f*f/(n*c)+f,near=s*(h-f)/(h+s-2*f);
 const far=s<h?s*(h-f)/(h-s):Infinity;
 const ev=Math.log2(n*n/t)-Math.log2(iso/100);
 r.textContent='被写界深度 約 '+(near/1000).toFixed(2)+' m 〜 '
  +(far===Infinity?'無限遠':(far/1000).toFixed(2)+' m')
  +' / 過焦点距離 約 '+(h/1000).toFixed(1)+' m / EV(ISO100換算) 約 '+ev.toFixed(1);}
""")

    # 100 world-heritage (fixed table)
    s = add("world-heritage", "世界遺産の一覧", "日本の世界遺産27件を登録年順に一覧化",
            "文化庁「日本の世界遺産一覧」・UNESCO世界遺産リストに基づく自前表",
            "出典を表示して利用",
            "登録状況は2026-12-22確認時点です。最新の登録・範囲はUNESCO公式リストを確認してください。",
            None)
    heritage = [
        ("法隆寺地域の仏教建造物", "文化", 1993, "奈良県"),
        ("姫路城", "文化", 1993, "兵庫県"),
        ("屋久島", "自然", 1993, "鹿児島県"),
        ("白神山地", "自然", 1993, "青森県・秋田県"),
        ("古都京都の文化財（京都市、宇治市、大津市）", "文化", 1994, "京都府・滋賀県"),
        ("白川郷・五箇山の合掌造り集落", "文化", 1995, "岐阜県・富山県"),
        ("原爆ドーム", "文化", 1996, "広島県"),
        ("厳島神社", "文化", 1996, "広島県"),
        ("古都奈良の文化財", "文化", 1998, "奈良県"),
        ("日光の社寺", "文化", 1999, "栃木県"),
        ("琉球王国のグスク及び関連遺産群", "文化", 2000, "沖縄県"),
        ("紀伊山地の霊場と参詣道", "文化", 2004, "三重県・奈良県・和歌山県"),
        ("知床", "自然", 2005, "北海道"),
        ("石見銀山遺跡とその文化的景観", "文化", 2007, "島根県"),
        ("小笠原諸島", "自然", 2011, "東京都"),
        ("平泉―仏国土（浄土）を表す建築・庭園及び考古学的遺跡群―", "文化", 2011, "岩手県"),
        ("富士山―信仰の対象と芸術の源泉", "文化", 2013, "山梨県・静岡県"),
        ("富岡製糸場と絹産業遺産群", "文化", 2014, "群馬県"),
        ("明治日本の産業革命遺産 製鉄・製鋼、造船、石炭産業", "文化", 2015,
         "福岡県・佐賀県・長崎県・熊本県・山口県・岩手県・静岡県・鹿児島県"),
        ("ル・コルビュジエの建築作品―近代建築運動への顕著な貢献―（国立西洋美術館）",
         "文化", 2016, "東京都"),
        ("「神宿る島」宗像・沖ノ島と関連遺産群", "文化", 2017, "福岡県"),
        ("長崎と天草地方の潜伏キリシタン関連遺産", "文化", 2018, "長崎県・熊本県"),
        ("百舌鳥・古市古墳群―古代日本の墳墓群―", "文化", 2019, "大阪府"),
        ("奄美大島、徳之島、沖縄島北部及び西表島", "自然", 2021, "鹿児島県・沖縄県"),
        ("北海道・北東北の縄文遺跡群", "文化", 2021, "北海道・青森県・岩手県・秋田県"),
        ("佐渡島の金山", "文化", 2024, "新潟県"),
        ("飛鳥・藤原の宮都", "文化", 2026, "奈良県"),
    ]
    s["build"] = lambda site=s: list_site(
        ctx, site, "日本の世界遺産27件一覧（登録年順）",
        "日本の世界文化遺産・自然遺産の一覧",
        "日本国内の世界遺産27件（文化遺産22件・自然遺産5件、2026-12-22確認時点）を"
        "登録年順に掲載しています。",
        ["登録年", "遺産名", "種別", "所在地"],
        [[esc(y), esc(n), esc(k + "遺産"), esc(p)] for n, k, y, p in heritage],
        notes=['最新の登録状況・構成資産は<a href="https://whc.unesco.org/en/list/" '
               'target="_blank" rel="noopener">UNESCO世界遺産リスト</a>と文化庁の公式情報を'
               '確認してください。'])

    # pypi rank injection (snap_site row_fn has no index)
    orig_pypi = sites[4]["build"]

    def build_pypi_ranked(site=sites[4]):
        snap = ctx["load_snap"]("pypi-trend")
        if snap:
            for i, it in enumerate(snap.get("items", [])):
                it["_rank"] = i + 1
        return orig_pypi()
    sites[4]["build"] = build_pypi_ranked

    return sites, desc
