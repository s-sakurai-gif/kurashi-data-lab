"""No.3 海外の電圧・プラグ形状 国別早見表（/world-plug-voltage/）。

国別データは np_data/p03/countries.json（出典・限界は np_data/p03/SOURCES.md）。
判定は np_data/p03/core.js。外部ライブラリなし。一覧表は静的HTMLに出力する。
"""
import json
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p03"
SLUG = "world-plug-voltage"
NAME = "海外の電圧・プラグ形状 国別早見表（変圧器はいる？）"
TITLE = "海外の電圧・プラグ形状 国別早見表｜変圧器・変換プラグはいる？ | くらしデータラボ"
DESC = ("主要な渡航先の電圧・周波数・コンセントのタイプを国別に一覧。"
        "家電の「入力」表示（100V、100-240Vなど）を選ぶと、変圧器と変換プラグが要るかを判定します。")
HUB = "travel"
BASE = "https://kurashidatalab.com"
CHECKED = "2026-12-24"
SRC_URL = "https://brieftravel.us/e/plug-types-by-country"
IEC_URL = "https://www.iec.ch/world-plugs"

CSS = r"""
.t-note{background:#fff4e5;border:1px solid #f3a847;border-radius:8px;padding:.7rem .9rem;margin:.8rem 0}
.t-err{color:#a12622;font-weight:700}
.t-form{display:grid;gap:.8rem;margin:1rem 0}
.t-form label{font-weight:600}
.t-form small{display:block;color:var(--sub);font-weight:400}
.t-conclusion{font-size:1.15rem;font-weight:700}
.t-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(14rem,1fr));gap:.7rem;margin:.8rem 0}
.t-card{border:1px solid var(--line);border-radius:8px;padding:.7rem .9rem}
.t-card h3{margin:.2rem 0}
.t-plugs{display:grid;grid-template-columns:repeat(auto-fill,minmax(13rem,1fr));gap:.6rem;margin:.8rem 0}
.t-plugs details{border:1px solid var(--line);border-radius:8px;padding:.6rem .8rem}
.t-plugs svg{display:block;margin:.4rem auto}
"""

# プラグ形状の自前SVG（ピンの位置の模式図。寸法は実物と異なる）
_PINS = {
    "A": '<rect x="18" y="14" width="5" height="22"/><rect x="37" y="14" width="5" height="22"/>',
    "B": '<rect x="14" y="12" width="5" height="20"/><rect x="41" y="12" width="5" height="20"/><circle cx="30" cy="42" r="4"/>',
    "C": '<circle cx="20" cy="30" r="5"/><circle cx="40" cy="30" r="5"/>',
    "D": '<circle cx="30" cy="16" r="5"/><circle cx="17" cy="40" r="5"/><circle cx="43" cy="40" r="5"/>',
    "E": '<circle cx="20" cy="34" r="5"/><circle cx="40" cy="34" r="5"/><circle cx="30" cy="16" r="3" fill="none" stroke="#333" stroke-width="2"/>',
    "F": '<circle cx="20" cy="30" r="5"/><circle cx="40" cy="30" r="5"/><rect x="4" y="24" width="4" height="12"/><rect x="52" y="24" width="4" height="12"/>',
    "G": '<rect x="27" y="8" width="6" height="16"/><rect x="12" y="34" width="6" height="16"/><rect x="42" y="34" width="6" height="16"/>',
    "H": '<path d="M14 12 L24 30 L14 30 Z"/><path d="M46 12 L36 30 L46 30 Z"/><path d="M30 34 L36 48 L24 48 Z"/>',
    "I": '<rect x="14" y="14" width="5" height="20" transform="rotate(30 16 24)"/><rect x="41" y="14" width="5" height="20" transform="rotate(-30 43 24)"/><rect x="27" y="36" width="5" height="16"/>',
    "J": '<circle cx="20" cy="24" r="4"/><circle cx="40" cy="24" r="4"/><circle cx="30" cy="42" r="4"/>',
    "K": '<circle cx="20" cy="26" r="5"/><circle cx="40" cy="26" r="5"/><rect x="27" y="40" width="6" height="10" rx="3"/>',
    "L": '<circle cx="14" cy="30" r="4"/><circle cx="30" cy="30" r="4"/><circle cx="46" cy="30" r="4"/>',
    "M": '<circle cx="30" cy="14" r="7"/><circle cx="15" cy="42" r="6"/><circle cx="45" cy="42" r="6"/>',
    "N": '<circle cx="20" cy="22" r="4"/><circle cx="40" cy="22" r="4"/><circle cx="30" cy="42" r="4"/>',
    "O": '<circle cx="20" cy="22" r="4"/><circle cx="40" cy="22" r="4"/><circle cx="30" cy="40" r="4"/>',
}
PLUG_INFO = {
    "A": ("平行な2枚刃", "日本・北米・台湾など"),
    "B": ("平行な2枚刃と丸いアースピン", "北米など"),
    "C": ("丸い2本ピン（ユーロプラグ）", "ヨーロッパの多くの国"),
    "D": ("丸い3本ピン（三角形）", "インドなど"),
    "E": ("丸い2本ピンとアースの穴", "フランス・ベルギーなど"),
    "F": ("丸い2本ピンと側面のアース接点", "ドイツなどヨーロッパ"),
    "G": ("角い3本ピン", "イギリス・香港・シンガポールなど"),
    "H": ("V字に開いた3本ピン", "イスラエル"),
    "I": ("斜めの2枚刃（アース付きは縦1枚追加）", "オーストラリア・ニュージーランド・中国など"),
    "J": ("丸い3本ピン（細め）", "スイス"),
    "K": ("丸い2本ピンとアースピン", "デンマーク"),
    "L": ("丸い3本ピンが一列", "イタリア・チリなど"),
    "M": ("太い丸い3本ピン", "南アフリカ・インドなど"),
    "N": ("丸い3本ピン", "ブラジルなど"),
    "O": ("丸い3本ピン", "タイ"),
}

FAQ = [
    ("変圧器と変換プラグの違いは何ですか。",
     "変換プラグはコンセントの形を合わせるだけの部品で、電圧は変わりません。変圧器は電圧そのものを変える機器です。"
     "家電の入力表示が渡航先の電圧を含んでいれば、形を合わせる変換プラグだけで使えます。"
     "含まれていない場合は、変換プラグだけでは電圧が合わないため、変圧器か海外対応品が必要になります。"),
    ("100-240Vの表示があればそのまま使えますか。",
     "電圧の面ではそのまま使えます。あとはコンセントの形が合うかどうかで、合わなければ変換プラグを用意します。"
     "周波数の表示（50/60Hzなど）と消費電力もあわせて確認してください。"
     "見るのは本体や充電器の「INPUT（入力）」の表示で、「OUTPUT（出力）」ではありません。"),
    ("ドライヤーやヘアアイロンはどうすればよいですか。",
     "日本の100V専用で消費電力が大きいものは、変圧器の容量が大きくなり、連続使用時間に制限がある製品もあります。"
     "電圧切替式などの海外対応品のほうが安全側です。このページの判定でも、1000Wを超える機器に変圧器が必要な場合は、"
     "現地購入や海外対応品の検討を案内しています。"),
    ("国の中で電圧が違うことはありますか。",
     "あります。ブラジルやインドネシア、モロッコなどは地域で電圧が異なるため、このページでは複数の電圧を併記し、"
     "判定は最も悪い結果を結論にしています。宿泊先や現地の案内で、実際のコンセントの電圧を確認してください。"),
    ("USBで充電する機器はどう判断しますか。",
     "ケーブルだけでは判断できません。USBアダプター（充電器）側のINPUT表示を見てください。"
     "多くの充電器は100-240V対応と表示されていますが、機種ごとに表示が違うため、手持ちの充電器の表示で判定してください。"),
]

LINKS = [
    ("world-clock", "世界時計・時差計算", "主要都市の現在時刻と時差"),
    ("world-holidays", "世界の祝日カレンダー", "国別の祝日を一覧"),
    ("country-quiz", "国名・首都・通貨クイズ", "世界の国をクイズで確認"),
    ("exchange-rate", "為替レート推移", "主要通貨のレートの動き"),
    ("electricity-cost", "家電の電気代計算", "消費電力と使用時間から電気代を試算"),
    ("wifi-spots", "公衆Wi-Fiスポット", "国内のWi-Fiスポット一覧"),
]


def _plug_svg(letter):
    return (f'<svg width="60" height="60" viewBox="0 0 60 60" role="img" '
            f'aria-label="{letter}型プラグの模式図"><rect x="2" y="2" width="56" height="56" rx="10" '
            f'fill="none" stroke="#888"/>{_PINS[letter]}</svg>')


def register(ctx):
    esc = ctx["esc"]
    data = json.loads((DATA / "countries.json").read_text(encoding="utf-8"))
    countries = data["countries"]

    def build(site):
        rows = "".join(
            f'<tr data-region="{esc(c["region"])}" data-search="{esc((c["name"] + " " + c["en"] + " " + c["kana"]).lower())}">'
            f'<td>{esc(c["name"])}</td><td>{esc(c["region"])}</td>'
            f'<td>{"・".join(str(v) for v in c["v"])}V</td>'
            f'<td>{"・".join(str(h) for h in c["hz"])}Hz</td>'
            f'<td>{"・".join(c["plugs"])}</td><td>{esc(c["note"])}</td></tr>'
            for c in countries)
        plugs_html = "".join(
            f'<details><summary>{letter}型</summary>{_plug_svg(letter)}'
            f'<p>{esc(info[0])}。主な地域: {esc(info[1])}。</p></details>'
            for letter, info in PLUG_INFO.items())
        faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
        links = "".join(f'<li><a href="/{s}/"><strong>{esc(n)}</strong><span>{esc(d)}</span></a></li>'
                        for s, n, d in LINKS)
        regions = ["アジア", "オセアニア", "北米", "中南米", "ヨーロッパ", "中東", "アフリカ"]
        region_opts = "".join(f'<option value="{r}">{r}</option>' for r in regions)
        body = f"""<h1>{esc(NAME)}</h1>
<p>海外旅行・出張・赴任の前に、手持ちのドライヤー、スマホ充電器、電気ケトル、PCアダプターが現地で使えるか、変圧器か変換プラグが要るかを確かめるページです。渡航先と家電の入力表示を選ぶと判定し、下の一覧表では{len(countries)}か国・地域の電圧・周波数・プラグのタイプを国別に見られます。データの確認日は{CHECKED}です。入力した内容はこのページのプログラムが端末の外へ送ることはありません。</p>
<style>{CSS}</style>
<h2>あなたの家電を判定する</h2>
<div class="t-form">
<p><label for="p-country">渡航先</label><br>
<input id="p-country" list="p-countries" placeholder="例: タイ" autocomplete="off">
<datalist id="p-countries"></datalist></p>
<p><label for="p-input">家電の入力表示</label><br>
<select id="p-input">
<option value="100-100">100Vのみ（日本国内専用）</option>
<option value="100-120">100〜120V</option>
<option value="100-240" selected>100〜240V（海外対応）</option>
<option value="220-240">220〜240V</option>
<option value="custom">手入力</option>
</select>
<small>本体や充電器のラベルの「INPUT（入力）」を見てください。「OUTPUT（出力）」ではありません。</small></p>
<p id="p-custom" hidden><label>手入力の範囲（V）</label><br>
<input type="number" id="p-vmin" min="50" max="300" step="1" value="100"> 〜
<input type="number" id="p-vmax" min="50" max="300" step="1" value="240"></p>
<p><label for="p-plugtype">家電のプラグ</label><br>
<select id="p-plugtype"><option value="A" selected>2本足（A型）</option><option value="B">3本足（接地つき・B型）</option></select>
<small>機器の電源プラグの形を見てください。パソコンのACアダプターは3本足のことがあります。</small></p>
<p><label for="p-hz">周波数の表示</label><br>
<select id="p-hz"><option value="both">50/60Hz両用</option><option value="50">50Hzのみ</option><option value="60">60Hzのみ</option><option value="unknown" selected>表示なし・不明</option></select></p>
<p><label for="p-watt">消費電力（W、任意）</label><br>
<input type="number" id="p-watt" min="0" max="5000" step="1" placeholder="例: 1200">
<small>変圧器の容量の目安を出すときに使います。空欄でも判定できます。</small></p>
<p><button type="button" id="p-run">判定する</button></p>
</div>
<div id="p-result" aria-live="polite"></div>
<noscript><p>判定にはJavaScriptが必要です。下の一覧表はそのまま読めます。</p></noscript>
<h2>国別の一覧表</h2>
<p><label for="p-filter">国名で絞り込む</label> <input id="p-filter" type="search" placeholder="例: たい / Thailand">
<label for="p-region">地域</label> <select id="p-region"><option value="">すべて</option>{region_opts}</select></p>
<p id="p-count">{len(countries)}か国を表示しています</p>
<div class="twrap"><table id="p-table"><caption>国別の電圧・周波数・プラグのタイプ（確認日 {CHECKED}）</caption>
<thead><tr><th>国名</th><th>地域</th><th>電圧</th><th>周波数</th><th>プラグ</th><th>備考</th></tr></thead>
<tbody>{rows}</tbody></table></div>
<h2>プラグ形状の解説（A〜O型）</h2>
<p>図はピンの位置を示す模式図で、寸法は実物と異なります。日本の変換プラグ製品では、同じ形に別の呼び名（B・BF・C・O・SEなど）が使われることがあるため、購入時は形そのもので照合してください。</p>
<div class="t-plugs">{plugs_html}</div>
<h2>使い方</h2>
<p>渡航先の国名を入れ、家電のラベルのINPUT表示に合う選択肢を選び、「判定する」を押します。結果は「電圧」「周波数」「プラグ」の3枚のカードで、○（そのまま使える）・△（注意）・×（このままでは使えない）と理由を表示します。たとえば「100-240V」は100Vから240Vまでの電圧に対応するという意味で、「50/60Hz」と書かれていればどちらの周波数でも使えます。国名が一覧に無い場合は未収録です。</p>
<h2>式と前提（判定のルール）</h2>
<p>電圧の判定は、家電の入力範囲に対して渡航先の電圧が上の許容+10%・下の許容-10%の内側にあるかどうかで決めます。たとえば100Vのみの家電は、110Vまでは○、111Vからは降圧の変圧器が必要という判定になります。この±10%は規格の値ではなく、この早見表が置く目安です。機器ごとの実際の許容はメーカー表示によります。変圧器の容量の目安は、消費電力に1.3を掛けて100VA単位に切り上げた値です。変換プラグは形を合わせるだけで電圧を変えず、変圧器は電圧を変えます。</p>
<p>プラグの判定は、家電が2本足（A型）の場合、現地にA型またはB型のコンセントがあれば変換プラグ不要としています。B型の差込口はA型プラグを受けられる設計のものが一般的とされますが、差せない例外がある場合は備考欄と現地の案内で確認してください。国に複数の電圧がある場合は、電圧ごとに判定して最も悪い結果を結論にします。</p>
<h2>具体例</h2>
<h3>例1　スマホ充電器（100-240V）をヨーロッパで使う</h3>
<p>ドイツ（230V・50Hz・C/F型）では、電圧は範囲内なので変圧器は不要で、変換プラグ（C型）だけが必要です。充電器の表示が「INPUT: 100-240V〜50/60Hz」となっていれば、周波数も問題ありません。</p>
<h3>例2　日本のドライヤー（100V専用・1200W）を海外で使う</h3>
<p>イギリス（230V）では降圧の変圧器が必要という判定になり、容量の目安は1200×1.3を切り上げて1600VA以上です。ただし熱を出す大きな機器は、変圧器の連続使用時間の制限や容量の問題があるため、このページでは現地購入や海外対応品の検討を案内しています。台湾（110V）では100V専用でも許容の境界内で○になりますが、精密な機器はメーカー表示を優先してください。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>国別の電圧・周波数・プラグのタイプは、IEC（国際電気標準会議）の「World Plugs」国別リストの値です。同ガイドは2026年に終了し、現在は<a href="{IEC_URL}" rel="noopener" target="_blank">iec.ch/world-plugs</a>で終了の案内が出ています。このページの値は、2026年8月16日時点のアーカイブに基づく転記ページ（<a href="{SRC_URL}" rel="noopener" target="_blank">brieftravel.us/e/plug-types-by-country</a>）から2026-12-24に写したもので、IECの一次資料そのものを直接取得できたわけではありません。そのため、資料によって値が異なる国には備考に「資料により異なる」と書き、判定結果にも出発前の確認を案内しています。プラグの図は自前で描いた模式図です。外部ライブラリは使っていません。</p>
<h2>注意書き</h2>
<p>このページの判定は目安であり、機器の故障や事故が起きないことを約束するものではありません。使う前に、メーカーの表示と現地・宿泊先の案内で確認してください。海外旅行用の変圧器には、熱を出す機器について連続使用時間の制限がある製品があるため、変圧器側の表示も確認してください。古い建物やホテルでは、表と違うタイプのコンセントが残っている場合があります。</p>
<h2>あわせて使うツール</h2>
<ul class="cards">{links}</ul>
<script src="core.js"></script>
<script src="app.js"></script>"""
        webapp = {"@type": "WebApplication", "name": NAME, "url": f"{BASE}/{SLUG}/",
                  "applicationCategory": "UtilitiesApplication", "operatingSystem": "Web browser",
                  "inLanguage": "ja", "description": DESC,
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        h = ctx["page"](site, NAME, DESC, body, "", jsonld=webapp, hub=HUB, full_title=TITLE)
        faq_ld = {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in FAQ]}
        dataset = {"@type": "Dataset", "name": "国別の電圧・周波数・プラグのタイプ",
                   "description": DESC, "url": f"{BASE}/{SLUG}/", "inLanguage": "ja",
                   "temporalCoverage": "2026", "spatialCoverage": "世界",
                   "creator": {"@type": "Organization", "name": "くらしデータラボ", "url": BASE + "/"},
                   "isBasedOn": SRC_URL}
        import re as _re

        def add_ld(m):
            d = json.loads(m.group(1))
            d["@graph"].append(faq_ld)
            d["@graph"].append(dataset)
            return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>"

        h = _re.sub(r'<script type="application/ld\+json">(.*?)</script>', add_ld, h, count=1, flags=_re.S)
        return {"index.html": h,
                "core.js": (DATA / "core.js").read_text(encoding="utf-8"),
                "app.js": (DATA / "app.js").read_text(encoding="utf-8"),
                "data/countries.json": (DATA / "countries.json").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": f"IEC World Plugs国別リスト（2026年終了）のアーカイブ転記から写した値（確認日 {CHECKED}、資料により異なる国は備考に明記）",
            "licence": "事実値のみ参照・図は自前作成",
            "note": "判定は目安です。メーカー表示と現地の案内で確認してください。"}
    return [site], {SLUG: (NAME, DESC)}
