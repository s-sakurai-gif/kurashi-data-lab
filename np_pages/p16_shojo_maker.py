"""No.16 賞状を縦書きで作る（/shojo-maker/）。

配置・和暦・漢数字は np_data/p16/core.js、画面は app.js。
縮小した実装: Webフォントと外部ライブラリは使わず、端末の明朝体で描き、
PDFは各ページを画像として埋め込む（文字は選べない。画面に明記）。
"""
import json
import pathlib

SLUG = "shojo-maker"
NAME = "賞状を縦書きで作る（参加者の名前を一括でPDFに）"
TITLE = "賞状を縦書きで作成｜名前を貼って全員分のPDFに | くらしデータラボ"
DESC = ("賞の名前・本文・日付・贈呈者を入れると縦書きの賞状PDFを作成。参加者名を貼れば"
        "1人1枚で全員分をまとめて出力。A4・B4、和暦の日付、名前の長さに合わせた字間調整に対応。"
        "このページのプログラムは入力を送信しません。")
HUB = "living"
SRC = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p16"

FAQ = [
    ("名前が長いと切れますか。",
     "敬称を含めて15字までは、字の大きさと字間を調整して1列に収めます。"
     "16字以上でも、姓と名の間に空白があり、それぞれが15字以内なら2列に分けて配置します。"
     "それ以外はエラーになり、作成を止めます。"),
    ("和暦の「元年」はどう扱いますか。",
     "改元の日を境に元号を切り替え、1年目は「元年」と書きます。たとえば2019年5月1日は"
     "令和元年五月一日、2019年4月30日は平成三十一年四月三十日です。"
     "昭和の始まる前（1926年12月24日以前）の日付は西暦の漢数字で書きます。"),
    ("プリンタで余白が出て枠が切れます。",
     "印刷設定で「実際のサイズ」（倍率100%）と、用紙の向き「縦」を選んでください。"
     "枠は用紙の端から10mm内側に描いているため、通常のプリンタの印刷可能範囲に収まります。"
     "B4のデータをA4に縮小印刷すると全体が小さくなります。"),
    ("Wordなどに貼れますか。",
     "表示中の1枚はPNG画像で保存できるため、文書に貼ることができます。"
     "PDFはそのまま印刷する用途で、文字の選択や編集はできません。"),
    ("入力した名前は保存されますか。",
     "このページのプログラムは名前や文章を送信しません。保存もしないため、"
     "ページを閉じると消えます。名前のファイルも端末の中で読み取るだけです。"),
]

CSS = """
.sj-form fieldset{border:1px solid var(--line);border-radius:var(--radius);margin:.9rem 0;padding:.6rem .9rem .9rem}
.sj-form legend{font-weight:700;padding:0 .4rem}
.sj-row{margin:.55rem 0}
.sj-row label{display:block;margin:.1rem 0}
.sj-form textarea{width:100%}
.sj-note{background:#fff8e6;border:1px solid #f3a847;border-radius:var(--radius);padding:.6rem .9rem;margin:.8rem 0}
#pv{width:min(26rem,100%);height:auto;border:1px solid var(--line);background:#fff}
#err{color:#b12704;font-weight:600}
.sj-btns{display:flex;flex-wrap:wrap;gap:.6rem;margin:.8rem 0;align-items:center}
"""


def _body(esc):
    faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q,
         "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
    return f"""<style>{CSS}</style>
<h1>賞状を縦書きで作る（参加者の名前を一括でPDFに）</h1>
<p>運動会・発表会・社内表彰・習い事の修了式などで使う縦書きの賞状を、
参加者の名前を貼るだけで1人1枚、全員分まとめてPDFにできます。
A4・B4、和暦の日付、名前の長さに合わせた字間調整に対応しています。</p>
<div class="sj-note">このページのプログラムは入力した名前や文章を送信しません。保存もされません。
書体は端末に入っている明朝体で描きます（Webフォントは読み込みません）。
PDFの中の文字は画像になるため、文字の選択や編集はできません。
人数が多いとPDFのファイルが大きくなります。</div>
<form class="sj-form" onsubmit="return false">
<fieldset><legend>賞の設定</legend>
<div class="sj-row"><label for="kind">題字</label>
<select id="kind"><option selected>賞状</option><option>表彰状</option>
<option>感謝状</option><option>修了証書</option><option>認定証</option>
<option value="custom">自由入力</option></select>
<input type="text" id="kindCustom" maxlength="8" aria-label="題字の自由入力（8字まで）"></div>
<div class="sj-row"><label for="award">賞の名前（20字まで）</label>
<input type="text" id="award" maxlength="20" value="かけっこ 一等賞"></div>
<div class="sj-row"><label for="body">本文（空白は列の区切りの候補、改行は列の区切り）</label>
<textarea id="body" rows="4" maxlength="200">あなたは 運動会のかけっこで すばらしい成績を収められました よってここにこれを賞します</textarea></div>
<div class="sj-row"><label for="date">日付</label>
<input type="date" id="date">
<label><input type="radio" name="dateStyle" value="wareki" checked> 和暦（漢数字）</label>
<label><input type="radio" name="dateStyle" value="seireki"> 西暦（漢数字）</label>
<label><input type="radio" name="dateStyle" value="blank"> 空欄（手書き用）</label></div>
<div class="sj-row"><label for="giver">贈呈者（所属・肩書き・氏名。改行で列が分かれます）</label>
<textarea id="giver" rows="2" maxlength="40">○○小学校 運動会実行委員会</textarea></div>
<div class="sj-row"><label for="paper">用紙</label>
<select id="paper"><option value="A4" selected>A4</option><option value="B4">B4</option></select>
<label for="frame">枠</label>
<select id="frame"><option value="none">枠なし</option><option value="single">一重罫</option>
<option value="double" selected>二重罫</option><option value="corner">四隅飾り付き二重罫</option></select>
<label for="honor">敬称</label>
<select id="honor"><option selected>殿</option><option>様</option><option value="">なし</option></select></div>
<div class="sj-row"><label><input type="checkbox" id="convert" checked>
数字を漢数字に直す（第1回→第一回、10位→十位）</label></div>
</fieldset>
<fieldset><legend>受賞者の名前</legend>
<div class="sj-row"><label for="names">名前（1行に1人。CSVを貼っても使えます。1列目を使います）</label>
<textarea id="names" rows="8" placeholder="山田 太郎&#10;鈴木 花子"></textarea></div>
<div class="sj-row"><label for="file">名前のファイル（CSV・テキスト、1MBまで）</label>
<input type="file" id="file" accept=".csv,.txt,text/csv,text/plain"></div>
<p id="count"></p>
</fieldset>
</form>
<canvas id="pv" width="620" height="877" aria-label="賞状のプレビュー"></canvas>
<div class="sj-btns">
<button type="button" id="prev">前の人</button>
<span id="pos"></span>
<button type="button" id="next">次の人</button>
</div>
<div class="sj-btns">
<button type="button" id="makeAll">PDFをつくる（全員分）</button>
<button type="button" id="makeOne">この1枚だけPDF</button>
<button type="button" id="savePng">この1枚をPNGで保存（300dpi）</button>
<button type="button" id="abort">中止</button>
</div>
<p id="progress" aria-live="polite"></p>
<p id="err" role="alert"></p>
<noscript><p>このツールの利用にはJavaScriptが必要です。</p></noscript>
<h2>使い方</h2>
<ol>
<li>題字・賞の名前・本文・日付・贈呈者を入れます。数字は漢数字に直す設定が初期値です。</li>
<li>受賞者の名前を1行に1人ずつ貼ります。CSVファイルを選んで読み込むこともできます
（文字コードはUTF-8とShift_JISに対応し、見出し行の「氏名」などは除きます）。</li>
<li>プレビューで名前を切り替えて確認し、「PDFをつくる（全員分）」で全員分のPDFを保存します。
名前は200人までです。</li>
<li>印刷は「実際のサイズ」（倍率100%）、用紙の向きは縦で。賞状用紙に印刷する場合は、
枠なしを選ぶと用紙の枠と重なりません。</li>
</ol>
<h2>式と前提</h2>
<p>配置はA4を基準にmmで決め、B4では全体を同じ比率で拡大します。
題字は中央の列に、受賞者名は右側の列に、賞の名前と本文はその左に右から左へ列を進め、
日付と贈呈者は左側に置きます。本文は1列22字で、句読点が行の頭に来ないようにする
禁則処理をします（句読点は列の末尾にぶら下げることがあります）。</p>
<p>名前の字の大きさは、列の高さ150mmに収まるように計算します。敬称を含めて4字なら
22mm、12字なら約10.6mm、15字なら10mmで字間なし、という具合に、長い名前ほど
字が小さく字間が詰まります。16字以上で姓と名に空白がある場合は2列に分けます。</p>
<p>和暦は改元の日（令和は2019年5月1日、平成は1989年1月8日、昭和は1926年12月25日）で切り替え、年・月・日を漢数字で書きます。
数字の漢数字化は、年号などは桁ごとに（2026年は二〇二六年）、それ以外は位取りで
（10は十、24は二十四、1200は千二百）行います。英字は全角に直して1字ずつ縦に置きます。</p>
<p>絵文字など表示できない文字が名前にある場合は、行番号を出して作成を止めます。
異体字の表示は端末の書体によります。プレビューで字の形を確認してください。</p>
<h2>文例</h2>
<ul>
<li>優勝: 「あなたは 本大会において 優秀な成績を収められました よってここにこれを賞します」</li>
<li>皆勤: 「あなたは 一年間 休むことなく 通い続けられました その努力をたたえ ここに賞します」</li>
<li>修了: 「あなたは 所定の課程を 修了されました よってここにこれを証します」</li>
<li>感謝: 「あなたは 長年にわたり 活動を支えてくださいました 深く感謝の意を表します」</li>
<li>努力賞: 「あなたは 最後まで あきらめずに 取り組まれました その姿勢をたたえ ここに賞します」</li>
</ul>
<p>文例はこのページ用に作った短文です。行事や主催者の決まりに合わせて書き換えてください。</p>
<h2>具体例</h2>
<p>運動会の例: 題字「賞状」、賞の名前「かけっこ 一等賞」、本文は初期値のまま、
贈呈者は学校名と実行委員会、児童30人の名前を貼ると、A4二重罫で30ページのPDFができます。
賞の名前を「かけっこ 二等賞」「かけっこ 三等賞」に変えて、順位ごとに分けて作る使い方もできます。</p>
<p>社内表彰の例: 題字「表彰状」、賞の名前を長めにし、本文に業績の説明を入れて、
B4で5人分を作る場合も、名前の列の位置や字の大きさは同じ比率で拡大されます。
贈呈者は改行で「会社名」と「代表者名」の2列に分けられます。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>配置・和暦変換・漢数字変換はこのページの「式と前提」に書いた自作の実装です。
元号の改元の日は一般に知られた日付で、既存の和暦換算ページと同じ値を使っています。
用紙寸法はA4が210×297mm、B4が257×364mmです。外部ライブラリとWebフォントは使っていません。
更新日: 2026-12-24。</p>
<h2>注意書き</h2>
<ul>
<li>印刷結果は用紙とプリンタで異なります。公式な表彰の書式がある場合は主催者の規定に従ってください。</li>
<li>名前の誤字はプレビューで1人ずつ確認してください。同じ名前が複数ある場合は件数を表示します。</li>
</ul>
<h2>あわせて使うツール</h2>
<ul>
<li><a href="/wareki/">和暦・西暦・年齢・干支の換算</a></li>
<li><a href="/kanji-numbers/">漢数字・大字の変換</a></li>
<li><a href="/manner/">冠婚葬祭 表書き生成</a></li>
<li><a href="/print-paper/">印刷用紙・断裁の計算</a></li>
</ul>
<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>
<script src="core.js"></script>
<script src="app.js"></script>
"""


def register(ctx):
    esc = ctx["esc"]

    def build(site):
        webapp = {"@type": "WebApplication", "name": NAME,
                  "applicationCategory": "UtilitiesApplication",
                  "operatingSystem": "Web", "inLanguage": "ja",
                  "url": f"https://kurashidatalab.com/{SLUG}/",
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        html = ctx["page"](site, NAME, DESC, _body(esc), "", jsonld=webapp,
                           hub=HUB, full_title=TITLE)
        return {"index.html": html,
                "core.js": (SRC / "core.js").read_text(encoding="utf-8"),
                "app.js": (SRC / "app.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "配置・和暦・漢数字変換はページ内に全文。外部ライブラリ・Webフォント不使用",
            "licence": "入力した名前・文章は利用者のもの",
            "note": "公式な表彰の書式がある場合は主催者の規定に従ってください。"}
    desc = {SLUG: (NAME, "縦書きの賞状を名前の一括差し込みでPDFに。A4・B4・和暦対応")}
    return [site], desc
