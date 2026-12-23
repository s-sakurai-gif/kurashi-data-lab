"""No.44 祝日入りカレンダーをA4印刷用に作る（/print-calendar/）。仕様書 batch-09。

祝日は np_data/p44/src/calc.js が法律の規則から計算。六曜は
np_data/p44/rokuyo-table.json（2020〜2031年分）から引く目安で、2032年以降は
表示しない（画面に明記）。写真・予定は端末の外へ送信しない。外部ライブラリなし。
"""
import json
import pathlib

SLUG = "print-calendar"
NAME = "祝日入りカレンダーをA4印刷用に作る"
H1 = "祝日入りカレンダーをA4で印刷する"
TITLE = "祝日入りカレンダーをA4で印刷｜月間・年間・予定の書き込み・六曜 | くらしデータラボ"
DESC = ("年と月を選ぶと、祝日と振替休日入りのA4カレンダーを作れます。月曜始まり・縦横・"
        "罫線の濃さ・写真・予定の色分け・六曜に対応。PDFとPNGで保存でき、入力は端末の外へ送りません。")
SHORT_DESC = ("年と月を選ぶと祝日・振替休日・国民の休日入りのA4カレンダーを月間・年間で作れ、"
              "予定の色分け・写真・六曜にも対応してPDF・PNG・印刷で出せます。")
HUB = "calendar"
BASE_DIR = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p44"
SRC = BASE_DIR / "src"
CAO_URL = "https://www8.cao.go.jp/chosei/shukujitsu/gaiyou.html"
NAOJ_URL = "https://www.nao.ac.jp/faq/a0301.html"

FAQ = [
    ("振替休日はどう決まりますか？",
     "祝日が日曜日に当たるとき、その日以後で最も近い「祝日でない日」が休みになります。"
     "たとえば2027年3月21日の春分の日は日曜日なので、翌22日が振替休日です。"
     "前日と翌日がどちらも祝日の平日は「国民の休日」になります"
     "（2026年9月22日が、敬老の日と秋分の日に挟まれた国民の休日です）。"),
    ("2028年以降の祝日は確定していますか？",
     "春分の日と秋分の日以外は、国民の祝日に関する法律の規則で決まっています。"
     "春分・秋分は前年2月ごろの官報告示で決まるため、告示前の年は計算による暫定の日付です。"
     "このページでは暫定の年にその旨を表示します。法改正で変わる場合もあるため、"
     "印刷前に内閣府の発表も確認してください。"),
    ("六曜は信頼できますか？",
     "旧暦の朔日（新月の日）の表から計算した目安です。暦によって1日程度の差が出る場合が"
     "あります。六曜は2020〜2031年分だけ表示し、2032年以降は表が未確認のため表示しません。"
     "吉凶の保証ではなく、習慣としての目安として使ってください。"),
    ("写真や予定は送信されますか？",
     "送信されません。写真は端末の中で読み込み、予定は端末内（ブラウザの保存領域）にだけ"
     "保存します。別の端末やブラウザでは予定は引き継がれません。"),
    ("きれいに印刷するにはどうしますか？",
     "プリンターの設定で用紙をA4、倍率を100%（実際のサイズ）、余白をなしにしてください。"
     "「PDFで保存」してから印刷すると、倍率が安定します。モノクロ印刷向けのチェックを入れると、"
     "色を使わず太字と下線で日曜・祝日を区別します。"),
]

CSS = r"""
.pc-row{margin:.6rem 0}
.pc-row label{font-weight:600;margin-right:.8rem}
.pc-btns{display:flex;flex-wrap:wrap;gap:.6rem;margin:.8rem 0}
button.sub{background:#fff;border:1px solid #888c8c}
#preview{width:100%;max-width:720px;height:auto;border:1px solid var(--line);background:#fff}
#print-img{display:none}
#msg{color:#b12704;font-weight:600}
.twrap{overflow-x:auto}
"""

TOOLS = [
    ("holiday-calc", "祝日・営業日計算"), ("rokuyo-calendar", "六曜・暦注カレンダー"),
    ("kichijitsu", "吉日カレンダー"), ("sekki-calendar", "二十四節気カレンダー"),
    ("wareki", "和暦・西暦の換算"), ("print-paper", "印刷用紙サイズ早見表"),
    ("image-print-size", "画像の印刷サイズ"),
]


def _body(esc):
    faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
    faq_ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage",
                         "mainEntity": [{"@type": "Question", "name": q,
                                         "acceptedAnswer": {"@type": "Answer", "text": a}}
                                        for q, a in FAQ]}, ensure_ascii=False)
    tools = "".join(f'<li><a href="/{s}/">{esc(n)}</a></li>' for s, n in TOOLS)
    months = "".join(f'<option value="{m}">{m}月</option>' for m in range(1, 13))
    return f"""<style>{CSS}</style>
<style id="print-style"></style>
<h1>{H1}</h1>
<p>年と月を選ぶと、祝日と振替休日・国民の休日入りのA4カレンダーを作れます。月間と年間、
縦向きと横向き、日曜始まりと月曜始まり、予定の色分け、写真、六曜に対応します。
PDFとPNGで保存でき、そのまま印刷もできます。写真と予定は端末の外へ送りません。</p>
<p><strong>縮小した点:</strong> 六曜は2020〜2031年分だけ表示します。2032年以降は旧暦の表が
未確認のため、六曜を表示しません（カレンダー自体は2020〜2060年まで作れます）。
年間カレンダーには祝日の名前・六曜・予定は出ません。</p>
<form id="settings" onsubmit="return false">
<fieldset><legend>カレンダーの設定</legend>
<div class="pc-row"><span>種類</span>
<label><input type="radio" name="kind" value="month" checked> 月間</label>
<label><input type="radio" name="kind" value="year"> 年間（横向き）</label></div>
<div class="pc-row"><label for="year">年</label>
<input type="number" id="year" min="2020" max="2060" step="1" inputmode="numeric">
<span id="wareki"></span>
<label for="month">月</label><select id="month">{months}</select></div>
<div class="pc-row"><span>向き（月間のみ）</span>
<label><input type="radio" name="orient" value="portrait" checked> 縦</label>
<label><input type="radio" name="orient" value="landscape"> 横</label>
<span>週の始まり</span>
<label><input type="radio" name="ws" value="0" checked> 日曜</label>
<label><input type="radio" name="ws" value="1"> 月曜</label></div>
<div class="pc-row">
<label><input type="checkbox" id="hname" checked> 祝日の名前</label>
<label><input type="checkbox" id="rokuyo"> 六曜（2020〜2031年のみ）</label>
<label><input type="checkbox" id="adj" checked> 前後の月の日</label>
<label><input type="checkbox" id="mono"> モノクロ印刷向け</label></div>
<div class="pc-row"><label for="line">罫線の濃さ</label>
<select id="line"><option value="thin">薄</option>
<option value="mid" selected>中</option><option value="thick">濃</option></select>
<label for="title">見出しの文字（30文字まで、空なら年月）</label>
<input type="text" id="title" maxlength="30" placeholder="例: 山田家の予定"></div>
<div class="pc-row"><label for="photo">写真（月間のみ、20MBまで、端末内で読みます）</label>
<input type="file" id="photo" accept="image/*"></div>
</fieldset>
<fieldset><legend>予定の追加（月間のみ、最大100件）</legend>
<div class="pc-row">
<label for="evDate">日付</label><input type="date" id="evDate">
<label for="evText">内容（20文字まで）</label><input type="text" id="evText" maxlength="20">
<label for="evColor">色</label>
<select id="evColor"><option value="0">家族1（赤）</option><option value="1">家族2（青）</option>
<option value="2">家族3（緑）</option><option value="3">家族4（紫）</option></select>
<label for="evRepeat">繰り返し</label>
<select id="evRepeat"><option value="none">なし</option><option value="weekly">毎週</option>
<option value="monthly">毎月</option><option value="yearly">毎年</option></select>
<button type="button" id="ev-add" class="sub">追加</button></div>
<p>予定は端末内（ブラウザの保存領域）にだけ保存します。<span id="storage-note"></span></p>
<ul id="event-list"></ul>
</fieldset>
</form>
<p id="msg" role="alert"></p>
<canvas id="preview" aria-label="カレンダーのプレビュー"></canvas>
<img id="print-img" alt="">
<div class="pc-btns">
<button type="button" id="save-pdf">PDFで保存</button>
<button type="button" id="save-png" class="sub">PNGで保存</button>
<button type="button" id="print" class="sub">印刷</button>
</div>
<noscript><p>カレンダーの作成にはJavaScriptが必要です。</p></noscript>
<h2>選んだ年の祝日一覧</h2>
<p id="holiday-note"></p>
<div class="twrap"><table><thead><tr><th>日付</th><th>曜日</th><th>名称</th></tr></thead>
<tbody id="holiday-list"></tbody></table></div>
<h2>使い方</h2>
<ol>
<li>種類（月間／年間）と年・月を選び、向きと週の始まりを決めます。設定を変えると
プレビューが自動で描き直されます。</li>
<li>祝日の名前、六曜（2020〜2031年）、前後の月の日、罫線の濃さ、モノクロ印刷向けを
必要に応じて切り替えます。写真を選ぶと月間カレンダーの上部（横向きでは左側）に入ります。</li>
<li>予定は日付・内容・色・繰り返し（毎週／毎月／毎年）を入れて追加します。
月間カレンダーの日付の欄に色の帯つきで出ます（1日に3件まで、それ以上は「他n件」）。</li>
<li>「PDFで保存」「PNGで保存」「印刷」のいずれかで出力します。印刷時は用紙A4、
倍率100%（実際のサイズ）、余白なしに設定してください。</li>
</ol>
<h2>式と前提</h2>
<ul>
<li><strong>祝日の決め方</strong>: 国民の祝日に関する法律の規則で計算します。固定日
（元日1月1日、建国記念の日2月11日、天皇誕生日2月23日、昭和の日4月29日、憲法記念日5月3日、
みどりの日5月4日、こどもの日5月5日、山の日8月11日、文化の日11月3日、勤労感謝の日11月23日）、
第n月曜日（成人の日・海の日・敬老の日・スポーツの日）、春分の日と秋分の日です。
2020年と2021年は特例の移動（海の日・スポーツの日・山の日）も反映しています。</li>
<li><strong>春分・秋分</strong>は近似式で計算します。正式な日付は前年2月ごろの官報告示で
決まるため、告示前の年は暫定として表示します。近似式は2020〜2027年で内閣府の公表と
一致することを確認しています（2026-12-24確認）。</li>
<li><strong>振替休日</strong>は祝日が日曜のときに次の祝日でない日、<strong>国民の休日</strong>は
前日と翌日がどちらも祝日の平日です。</li>
<li><strong>六曜</strong>は旧暦の朔日の表（2020〜2031年分）から、（旧暦の月＋旧暦の日）を
6で割った余りで決める目安です。閏月は元の月と同じ番号を使います。2032年以降は表が未確認の
ため表示しません。</li>
<li>版面はA4・300dpi相当（縦2480×3508px、横3508×2480px）で描き、PDFは画像を埋め込んだ
1ページです。年間カレンダーには祝日の名前・六曜・予定は出ません。</li>
</ul>
<h2>具体例</h2>
<h3>例1: 2027年3月の月間カレンダー</h3>
<p>2027年3月21日は春分の日で日曜日、翌22日が振替休日です。どちらも赤で表示され、
祝日の名前も入ります。六曜をオンにすると、各日の右上に六曜も出ます。</p>
<h3>例2: 2026年9月の3連休</h3>
<p>2026年9月21日は敬老の日、22日は国民の休日、23日は秋分の日で、3日続けて休みになります。
年間カレンダーでもこの3日は赤で表示されます。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>祝日の規則は国民の祝日に関する法律によるもので、内閣府「
<a href="{CAO_URL}" rel="noopener" target="_blank">国民の祝日について</a>」の公表
（2026年・2027年の祝日表と祝日CSV）で、2020〜2027年の全日が規則の計算と一致することを
確認しました（取得日2026-12-24）。春分・秋分の近似式の検証には国立天文台「
<a href="{NAOJ_URL}" rel="noopener" target="_blank">何年後かの春分の日・秋分の日はわかるの？</a>」
の計算表も参照しています。六曜の旧暦の朔日の表は、当サイトの既存の暦データ
（NASA JPL DE421由来として生成されたもの）から2020〜2031年分を切り出したもので、
2025年の閏6月（7月25日開始）と2026年の旧正月（2月17日）が一致することを確認しました。
内閣府CSVそのものは再配布していません。</p>
<h2>注意書き</h2>
<p>六曜は娯楽・習慣としての目安で、吉凶の保証ではありません。祝日は2026年時点の法律の規則で
計算しており、法改正で変わる場合があります。印刷前に内閣府の最新発表を確認してください。
文字が正しく表示されないときは、別のブラウザをお試しください。写真と予定は端末の外へ
送信されません。</p>
<h2>あわせて使うツール</h2>
<ul>{tools}</ul>
<script type="application/ld+json">{faq_ld}</script>
<script src="calc.js"></script>
<script src="app.js"></script>
"""


def register(ctx):
    esc = ctx["esc"]

    def build(site):
        webapp = {"@type": "WebApplication", "name": NAME,
                  "applicationCategory": "UtilitiesApplication", "operatingSystem": "Any",
                  "inLanguage": "ja", "url": f"https://kurashidatalab.com/{SLUG}/",
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        html = ctx["page"](site, H1, DESC, _body(esc), "", jsonld=webapp,
                           hub=HUB, full_title=TITLE)
        return {"index.html": html,
                "calc.js": (SRC / "calc.js").read_text(encoding="utf-8"),
                "app.js": (SRC / "app.js").read_text(encoding="utf-8"),
                "rokuyo-table.json": (BASE_DIR / "rokuyo-table.json").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "国民の祝日に関する法律の規則（内閣府「国民の祝日について」で2020〜2027年の"
                      "全日一致を確認、取得日2026-12-24）。六曜は旧暦の朔日の表（2020〜2031年）",
            "licence": "前提条件をページ内に表示",
            "note": "春分・秋分は告示前の年は暫定です。六曜は目安で、2032年以降は表示しません。"
                    "印刷前に内閣府の最新発表を確認してください。"}
    return [site], {SLUG: (NAME, SHORT_DESC)}
