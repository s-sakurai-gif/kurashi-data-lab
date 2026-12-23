"""No.45 学年別漢字配当表（小1〜小6）一覧（/kanji-by-school-grade/）。

学年と字だけの一覧。データは np_data/p45/kanji.json（文部科学省の配当表から写したもの）。
画面は app.js、絞り込みと印刷レイアウトの計算は core.js。
"""
import html
import json
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p45"
SLUG = "kanji-by-school-grade"
NAME = "学年別漢字配当表（小1〜小6）一覧"
TITLE = "学年別漢字配当表 小1〜小6の1,026字一覧と書き取りシート | くらしデータラボ"
DESC = ("小学校で習う漢字1,026字を学年別に一覧にしました。字を入れて何年生で習うか調べたり、"
        "都道府県名に用いる20字だけを絞り込んだりできます。印刷用の一覧と書き取りシートも作れます。")
HUB = "study"
BASE = "https://kurashidatalab.com"
MEXT_URL = "https://www.mext.go.jp/content/1413522_001.pdf"
NIER_URL = "https://erid.nier.go.jp/files/COFS/h29e/chap2-1.htm"
OBTAINED = "2026-12-24"

LINKS = [
    ("kanji-quiz", "難読漢字クイズ", "読み方のクイズで漢字に慣れる"),
    ("kanji-numbers", "漢数字変換", "数字と漢数字を相互に変換"),
    ("drill", "学習ドリル生成", "計算などのドリルを作って印刷"),
    ("municipality-code", "都道府県コード", "都道府県名とコードの早見表"),
]

FAQ = [
    ("小学校で習う漢字は全部で何字ですか？",
     "1,026字です。学年別では1年80字、2年160字、3年200字、4年202字、5年193字、6年191字で、"
     "合計は80＋160＋200＋202＋193＋191＝1,026字になります。"),
    ("都道府県名の漢字はいつから習いますか？",
     "2020年度から使われている配当表で、都道府県名に用いる20字（茨・媛・岡・潟・岐・熊・香・佐・埼・崎・滋・鹿・縄・井・沖・栃・奈・梨・阪・阜）が"
     "第4学年に加わりました。このページでは色を付け、絞り込みもできます。"),
    ("このページに読み方や画数は載っていますか？",
     "載せていません。このページは配当表そのもの（どの字を何年生で習うか）だけを扱い、"
     "読み方・画数・部首の列は入れていません。読み方や書き順は、教科書や漢字辞典で確認してください。"),
    ("配当表の学年どおりに授業で習いますか？",
     "配当表は学年の目安です。学習指導要領では、児童の学習負担に配慮しつつ、必要に応じて前後の学年で指導することもできるとされています。"
     "教科書や学校によって習う時期が前後する場合があります。"),
    ("印刷用のシートは使ってよいですか？",
     "家庭・学校での学習用に印刷する想定で作っています。配布や再利用をする場合は、出典（文部科学省の配当表）を添えてください。"),
]

CSS = r"""
.kg-controls{display:flex;flex-wrap:wrap;gap:.7rem;align-items:end;margin:.8rem 0}
.kg-controls label{display:block;font-weight:600}
.kg-controls input,.kg-controls select{min-height:44px}
.kg-chars{font-size:1.7rem;line-height:1.9;letter-spacing:.18em}
.kg-chars span{display:inline-block;min-width:1.15em;text-align:center}
.kg-pref{background:#fff3c4;border-radius:6px}
.kg-row{display:flex;align-items:center;gap:2mm;margin:0 0 3mm;break-inside:avoid}
.kg-row-label{width:30mm;flex:none;color:var(--sub)}
.kg-box{border:1px solid #999;display:inline-flex;align-items:center;justify-content:center;flex:none}
.kg-ghost{color:#bbb;font-size:11mm;line-height:1}
.kg-print-list{font-size:14mm;line-height:1.5}
.kg-print-list span{display:inline-block;width:18mm;text-align:center}
@media print{
  header.site,footer.site,.kdl-pop{display:none!important}
  article>*{display:none!important}
  article>#kg-print-wrap{display:block!important}
  @page{size:A4;margin:15mm}
}
"""


def _e(x):
    return html.escape(str(x), quote=True)


def register(ctx):
    data = json.loads((DATA / "kanji.json").read_text(encoding="utf-8"))
    pref = set(data["meta"]["prefecture20"])

    def build(site):
        sections = ""
        for g in "123456":
            chars = "".join(
                f'<span{" class=kg-pref" if c in pref else ""}>{_e(c)}</span>'
                for c in data["grades"][g])
            sections += (f"<h3>{g}年（{len(data['grades'][g])}字）</h3>"
                         f'<p class="kg-chars">{chars}</p>')
        faq_html = "".join(f"<h3>{_e(q)}</h3><p>{_e(a)}</p>" for q, a in FAQ)
        faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
        webapp = {"@type": "WebApplication", "name": NAME, "url": f"{BASE}/{SLUG}/",
                  "applicationCategory": "EducationalApplication",
                  "operatingSystem": "Web browser", "inLanguage": "ja",
                  "description": DESC,
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        links = "".join(
            f'<li><a href="/{s}/"><strong>{_e(n)}</strong><span>{_e(d)}</span></a></li>'
            for s, n, d in LINKS)
        body = f"""<h1>学年別漢字配当表（小1〜小6）一覧</h1>
<p>小学校で習う漢字1,026字を、学年ごとに一覧にしました。出典は文部科学省「小学校学習指導要領（平成29年告示）」の別表「学年別漢字配当表」で、2020年度から使われている配当です。子どもの宿題や学習計画で「この漢字は何年生で習うか」を調べるときに使ってください。入力した字はこの端末の中だけで照合し、外部へは送りません。</p>
<style>{CSS}</style>
<div class="kg-controls">
<div><label for="kg-grade">学年</label>
<select id="kg-grade"><option value="0">全学年（1,026字）</option>
<option value="1">1年（80字）</option><option value="2">2年（160字）</option>
<option value="3">3年（200字）</option><option value="4">4年（202字）</option>
<option value="5">5年（193字）</option><option value="6">6年（191字）</option></select></div>
<div><label for="kg-q">字で探す（1字）</label>
<input id="kg-q" type="text" maxlength="30" placeholder="例: 漢"></div>
<div><label for="kg-pref"><input id="kg-pref" type="checkbox"> 都道府県名に用いる20字だけ</label></div>
<button type="button" id="kg-reset">絞り込みをリセット</button>
</div>
<p id="kg-count" aria-live="polite">1,026字が見つかりました</p>
<div id="kg-list">{sections}</div>
<h2>印刷用の一覧と書き取りシート</h2>
<div class="kg-controls">
<div><label for="kg-sheet-grade">学年</label>
<select id="kg-sheet-grade"><option value="1">1年</option><option value="2">2年</option>
<option value="3">3年</option><option value="4">4年</option>
<option value="5">5年</option><option value="6">6年</option></select></div>
<div><label for="kg-boxes">1行あたりの枠の数（5〜12）</label>
<input id="kg-boxes" type="number" min="5" max="12" value="8"></div>
<div><label for="kg-ghost"><input id="kg-ghost" type="checkbox" checked> 見本の字を薄く入れる</label></div>
<button type="button" id="kg-sheet">書き取りシートを作る</button>
<button type="button" id="kg-list-print">印刷用の一覧を作る</button>
</div>
<div id="kg-print-wrap" hidden>
<div id="kg-print"></div>
<button type="button" id="kg-print-btn">印刷する</button>
</div>
<h2>使い方</h2>
<p>学年の選択で、見たい学年だけに絞れます。「字で探す」に漢字を1字入れると、その字が配当されている学年の見出しの下にだけ表示されます。配当表にない字を入れると「見つかりませんでした」と出ます。色の付いた字は、2020年度からの配当表で第4学年に加わった、都道府県名に用いる20字です。チェックを入れるとその20字だけを表示します。印刷用の一覧と書き取りシートは、学年を選んでボタンを押すと下に表示され、「印刷する」でA4用紙向けの表示になります。書き取りシートは1行に1字、枠の数を5〜12で選べ、最初の枠に見本の字を薄く入れるかどうかも選べます。</p>
<h2>配当表について（前提）</h2>
<p>学年別漢字配当表は、小学校学習指導要領の別表で、小学校6年間で習う漢字を学年ごとに割り当てた表です。現行の表は平成29年（2017年）に告示され、2020年度から使われています。字数は1年80字、2年160字、3年200字、4年202字、5年193字、6年191字の合計1,026字です。改定前は1,006字で、都道府県名に用いる20字が第4学年に加わり、あわせて一部の字の配当学年が移りました。そのため、保護者が習ったころと学年が違う字があります。配当表が決めているのは「どの字を何年生で習うか」と字体の標準で、読み方の割り振りは別の表で扱われます。このページでは配当表の範囲だけを扱い、読み方・画数・部首の列は入れていません。また、学習指導要領では、学年ごとに配当されている漢字を、児童の学習負担に配慮しつつ必要に応じて前後の学年で指導することもできるとされています。実際の授業の時期は教科書や学校の計画によります。</p>
<h2>具体例</h2>
<h3>例1: 「漢」は何年生で習うか</h3>
<p>「字で探す」に「漢」と入れると、3年の見出しの下に1字だけ表示されます。3年は200字で、1年からの累計では440字まで進んだ段階です。宿題で出てきた字が今の学年より後の配当かどうかを、この方法で確かめられます。</p>
<h3>例2: 都道府県名の字だけを練習する</h3>
<p>「都道府県名に用いる20字だけ」にチェックを入れると、茨・媛・岡・潟・岐・熊・香・佐・埼・崎・滋・鹿・縄・井・沖・栃・奈・梨・阪・阜の20字が表示されます。いずれも4年の配当です。書き取りシートの学年を4年にして作ると、4年の202字分のシートになります。1行20mm・1ページ12行で計算すると、202字では17ページです。1年の80字なら7ページ、6年の191字なら16ページになります。</p>
<h2>よくある質問</h2>
<div class="faq">{faq_html}</div>
<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>
<h2>出典</h2>
<p>文部科学省「<a href="{MEXT_URL}" rel="noopener" target="_blank">小学校学習指導要領（平成29年告示）</a>」第2章第1節 国語 別表「学年別漢字配当表」。字の一覧は、国立教育政策研究所「<a href="{NIER_URL}" rel="noopener" target="_blank">学習指導要領データベース</a>」の同別表の表示から写しました（取得日 {OBTAINED}）。同ページの表示で第4学年の「埼」が「崎」と重なって見えた箇所は、告示の並び（最・埼・材・崎）に合わせて写しています。学年別の字数が80・160・200・202・193・191字で合計1,026字になること、重複がないことは、機械で検査しています。</p>
<h2>注意書き</h2>
<p>この一覧は学習の目安です。学校や検定の基準は、各機関の資料で確認してください。字体は配当表に示す字形が標準とされていますが、画面のフォントによって見え方が異なる場合があります。</p>
<h2>あわせて使うツール</h2>
<ul class="cards">{links}</ul>
<script src="core.js" defer></script>
<script src="app.js" defer></script>
<noscript><p>絞り込みとシート作成にはJavaScriptが必要です。一覧はそのまま読めます。</p></noscript>"""
        return {
            "index.html": ctx["page"](site, NAME, DESC, body, "",
                                      jsonld=webapp, hub=HUB, full_title=TITLE),
            "core.js": (DATA / "core.js").read_text(encoding="utf-8"),
            "app.js": (DATA / "app.js").read_text(encoding="utf-8"),
            "kanji.json": (DATA / "kanji.json").read_text(encoding="utf-8"),
        }

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": f"文部科学省「小学校学習指導要領（平成29年告示）」別表 学年別漢字配当表（取得日 {OBTAINED}）",
            "licence": "出典を表示して利用",
            "note": "配当学年は目安です。実際の授業の時期は教科書や学校の計画によります。"}
    short = (NAME, "小学校で習う漢字1,026字を学年別に一覧にしました。字を入れて何年生で習うか調べられ、都道府県名に用いる20字の絞り込み、印刷用の一覧と書き取りシートの作成もできます。")
    return [site], {SLUG: short}
