"""No.34 寸法を入れて箱の展開図を作る（/box-template-maker/）。

仕様書 batch-07 第34章 v1（キャラメル箱・トレー＋ふた）の実装。
幾何・SVG・PDF生成は np_data/p34/src/core.js。PDFは外部ライブラリを使わず
線描画だけの最小PDFを自前生成する（画面にも明記）。
"""
import json
import pathlib

SLUG = "box-template-maker"
NAME = "寸法を入れて箱の展開図を作る"
TITLE = "寸法を入れて箱の展開図を作る｜原寸PDF・SVG（紙の厚み補正つき）| くらしデータラボ"
DESC = ("縦・横・高さと紙の厚みを入れると、箱の展開図を原寸のPDFとSVGで保存できます。"
        "キャラメル箱とふた付き箱を選べ、A4に収まらない大きさは自動で分割します。")
HUB = "living"
SRC = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p34" / "src"

FAQ = [
    ("印刷すると大きさが違います。どうすればよいですか？",
     "PDF閲覧ソフトで「実際のサイズ（100%）」を選んで印刷し、ページ内の50mmの目盛りを"
     "定規で測って確かめてください。ブラウザの印刷は倍率が変わりやすいため、"
     "保存したPDFを閲覧ソフトで開いて印刷する方法が確かです。"),
    ("紙の厚みはどう測りますか？",
     "同じ紙を10枚重ねて厚さを測り、10で割ると1枚分が分かります。"
     "紙の重さ（g/㎡）だけから厚みは決まらないため、プリセットの値は目安として扱い、"
     "使う紙で測った値を入れてください。"),
    ("カッティングマシンで使えますか？",
     "SVGはカット線（cut）と折り線（fold-mountain / fold-valley）をグループと色で分けています。"
     "取り込むソフトで線種ごとに分けて設定してください。機種ごとに取り込みの設定が違うため、"
     "小さな寸法で試してから本番の紙を使ってください。"),
    ("A4に収まらない大きさはどうなりますか？",
     "重ねしろ10mmを付けて自動で分割し、ページ番号とトンボ（十字の目印）を付けます。"
     "印刷後に重ねしろの部分を貼り合わせて、トンボが合うように位置を決めてください。"
     "用紙をA3やB4に変えると枚数が減る場合があります。"),
    ("販売する箱に使ってよいですか？",
     "展開図は寸法から機械的に作った図形なので、ご自身の箱作りに使ってください。"
     "表面にデザインや写真を印刷する場合は、その素材の権利に注意してください。"),
]

TOOLS = [
    ("paper-envelope", "紙・封筒サイズ早見"),
    ("print-paper", "印刷用紙・断裁計算"),
    ("moving-calc", "引っ越し・収納計算"),
    ("diy-calc", "DIY計算ツール集"),
    ("ec-fee", "EC手数料・利益計算"),
    ("unit-convert", "汎用単位換算"),
]

CSS = r"""
.tool{border:1px solid var(--line);border-radius:var(--radius);padding:1rem;margin:1rem 0;background:#f7f9f9}
.err{color:#b12704;font-size:.9rem;margin:.2rem 0}
.note{color:var(--sub);font-size:.9rem}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(11rem,1fr));gap:.6rem 1rem}
.grid label{display:block;font-size:.92rem}
.grid input,.grid select{width:100%;min-height:44px;box-sizing:border-box}
.check{display:flex;gap:.5rem;align-items:center;margin:.4rem 0}
.check input{width:1.3rem;height:1.3rem;flex:none}
.svgwrap{border:1px solid var(--line);background:#fff;padding:.5rem;overflow:auto}
.svgwrap svg{width:100%;height:auto;display:block}
@media (prefers-color-scheme:dark){.tool{background:#1d242c}}
"""


def _field(esc, key, label, val, hint=""):
    hint_html = f' <span class="note">（{esc(hint)}）</span>' if hint else ""
    return (f'<div><label for="{key}">{esc(label)}{hint_html}</label>'
            f'<input id="{key}" type="text" inputmode="decimal" value="{val}" autocomplete="off">'
            f'<p class="err" id="err_{key}" role="alert" hidden></p></div>')


def _body(esc):
    faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
    tools = "".join(f'<li><a href="/{s}/">{esc(n)}</a></li>' for s, n in TOOLS)
    fields = "".join([
        _field(esc, "L", "内寸・長さ（mm、20〜500）", 100),
        _field(esc, "W", "内寸・幅（mm、20〜500）", 60),
        _field(esc, "H", "内寸・高さ（mm、10〜300）", 40),
        _field(esc, "t", "紙の厚み（mm、0〜3）", "0.3"),
        _field(esc, "g", "のりしろ（mm、5〜25）", 12),
        _field(esc, "margin", "印刷の余白（mm、0〜15）", 5),
    ])
    return f"""
<style>{CSS}</style>
<h1>{esc(NAME)}</h1>
<p>市販のテンプレートは寸法が固定で、手持ちの品物に合うサイズが見つからないことがあります。このページでは内寸（箱の中に入る大きさ）と紙の厚みを入れると、キャラメル箱（差し込み式）かトレー＋ふた（2ピース）の展開図を原寸で作り、PDFとSVGで保存できます。入力した寸法はこの端末の中だけで処理し、外部へ送信しません。</p>
<p class="note">印刷するときは、拡大・縮小せず「実際のサイズ（100%）」で。ページ内の50mmの目盛りを定規で測って確かめてください。PDFは外部ライブラリを使わず、このページの自前生成です（線と文字だけの最小のPDF）。三角柱・ふた一体型は未対応です。</p>
<div class="tool">
<fieldset><legend>箱の型</legend>
<div class="check"><input type="radio" name="type" id="type-tuck" value="tuck" checked>
<label for="type-tuck">キャラメル箱（差し込み式）</label></div>
<div class="check"><input type="radio" name="type" id="type-tray" value="tray">
<label for="type-tray">トレー＋ふた（2ピース）</label></div>
</fieldset>
<div class="grid">{fields}
<div><label for="t-preset">紙の厚みの目安（未確認の目安値）</label>
<select id="t-preset"><option value="">選ぶと厚み欄に入ります</option>
<option value="0.1">コピー用紙 0.1mm</option><option value="0.2">画用紙 0.2mm</option>
<option value="0.3">厚紙 0.3mm</option><option value="1.5">段ボール E 1.5mm</option>
<option value="3">段ボール B 3.0mm</option></select></div>
<div id="tuck-only">{_field(esc, "tuckLen", "差し込み長さ（mm、8〜30）", 15)}</div>
<div id="tray-only" hidden>
{_field(esc, "clr", "ふたとのすき間（mm、0〜2）", "0.5")}
{_field(esc, "Hl", "ふたの高さ（mm、8〜100）", 20)}
</div>
<div><label for="paper">用紙</label>
<select id="paper"><option value="A4" selected>A4</option><option value="A3">A3</option>
<option value="B5">B5</option><option value="B4">B4</option></select></div>
</div>
<fieldset><legend>印刷面</legend>
<div class="check"><input type="radio" name="face" id="face-outer" value="outer" checked>
<label for="face-outer">外側に印刷（折り線は山折り）</label></div>
<div class="check"><input type="radio" name="face" id="face-inner" value="inner">
<label for="face-inner">内側に印刷（折り線は谷折り）</label></div>
</fieldset>
<fieldset><legend>出力する線</legend>
<div class="check"><input type="checkbox" id="line-cut" checked><label for="line-cut">カット線（黒の実線）</label></div>
<div class="check"><input type="checkbox" id="line-fold" checked><label for="line-fold">折り線（山折りは赤の一点鎖線、谷折りは青の破線）</label></div>
<div class="check"><input type="checkbox" id="line-glue" checked><label for="line-glue">のりしろの斜線</label></div>
<div class="check"><input type="checkbox" id="line-text" checked><label for="line-text">寸法の文字</label></div>
</fieldset>
<p><button type="button" id="go">展開図をつくる</button>
<button type="button" id="dl-pdf">PDFで保存</button>
<button type="button" id="dl-svg">SVGで保存</button></p>
<div id="msg" aria-live="polite"></div>
<div id="preview"></div>
</div>
<h2>使い方</h2>
<ol>
<li>箱の型を選び、入れたい物の大きさに少し余裕を持たせた内寸（長さ・幅・高さ）と、使う紙の厚みを入れます。</li>
<li>「展開図をつくる」を押すと、プレビューと展開図の大きさ、必要な用紙の枚数が出ます。</li>
<li>「PDFで保存」で用紙に割り付け済みの原寸PDFを保存し、PDF閲覧ソフトで「実際のサイズ（100%）」で印刷します。50mmの目盛りを定規で測って、実寸になっているか確かめてください。</li>
<li>カット線に沿って切り、折り線に沿って山折り・谷折りし、斜線ののりしろにのりや両面テープを付けて貼ります。カッティングマシン用にはSVGを保存してください。</li>
<li>本番の紙の前に、同じ厚みの紙で試作して、品物が入るか、ふたが閉まるか確かめることをおすすめします。</li>
</ol>
<h2>式と前提（紙の厚みの補正）</h2>
<p>厚みのある紙を折ると、内側の面から折り線の中心（中立軸）までが厚みの半分ずつずれます。そのため、折り線と折り線のあいだのパネルの寸法は「内寸＋紙の厚み」、折り線と切り端のあいだは「内寸＋厚みの半分」として計算します。のりしろと差し込みタブには補正をかけません。キャラメル箱では計算を単純にするため、壁パネルはすべて折り線間として扱います（差は厚みの半分で、薄い紙では裁断の誤差より小さい大きさです）。</p>
<ul>
<li>キャラメル箱: 壁は のりしろ｜幅｜長さ｜幅｜長さ の順に横一列。展開図の幅＝のりしろ＋2×（幅＋厚み）＋2×（長さ＋厚み）、高さ＝差し込み長さ×2＋（幅＋厚み）×2＋（高さ＋厚み）。</li>
<li>トレー＋ふた: 底を中央に置いた十字形で、壁の高さは「高さ＋厚みの半分」。ふたの内寸は、トレーの外寸にすき間を足した大きさ（長さ・幅とも＋2×（厚み＋すき間））にします。</li>
<li>分割印刷: 印刷できる範囲に重ねしろ10mmを付けて割り付け、縦向き・横向きのうち枚数が少ない方を選びます。PDFは20ページまで、展開図は1,000mmまでです。</li>
<li>この補正は薄い紙から厚紙向けの近似です。段ボールは折り線をつぶして折るため合いません。厚い素材では試作で確かめてください。</li>
</ul>
<h2>具体例</h2>
<h3>例1: キャラメル箱 100×60×40mm、紙厚0.5mm</h3>
<p>補正後のパネルは長さ100.5mm、幅60.5mm、高さ40.5mmです。のりしろ12mm、差し込み15mmとすると、展開図は幅334.0mm×高さ191.5mmになります。A3横なら1枚に収まり、A4では横向き2枚に分割されます。紙厚を0にすると幅332.0mm×高さ190.0mmで、厚みの分だけ展開図が大きくなります。</p>
<h3>例2: トレー＋ふた 100×60×30mm、紙厚0.5mm</h3>
<p>のりしろ10mm、すき間0.5mm、ふたの高さ20mmの例では、トレーの展開図は161.0×121.0mm、ふたは143.0×103.0mmです。ふたはトレーの外側にかぶさるため、内寸が少し大きく作られています。すき間を大きくするとかぶせやすくなりますが、ゆるくなります。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>紙の厚みの補正は、中立軸の考え方による自前の整理で、外部の統計や規格の値ではありません（2026-12-24に作成）。紙の厚みのプリセット値は目安で、一次資料で確認できていないため「未確認の目安値」と表示しています。PDFとSVGの生成は自前実装で、外部ライブラリは使っていません。</p>
<h2>注意書き</h2>
<ul>
<li>試作で寸法と閉まり具合を確かめてから本番の紙を使ってください。補正が実際の折り箱に合うかは未確認です。</li>
<li>カッターやハサミの取り扱いに注意してください。厚い素材では誤差が大きくなります。</li>
<li>入力した寸法は送信されません。</li>
</ul>
<h2>あわせて使うツール</h2>
<ul>{tools}</ul>
<script src="core.js"></script>
<script src="app.js"></script>
"""


def _faq_ld():
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q,
         "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}


def register(ctx):
    esc = ctx["esc"]

    def build(site):
        webapp = {"@type": "WebApplication", "name": NAME,
                  "applicationCategory": "UtilitiesApplication",
                  "operatingSystem": "Any (Web browser)", "inLanguage": "ja",
                  "url": f"https://kurashidatalab.com/{SLUG}/", "description": DESC,
                  "isAccessibleForFree": True,
                  "featureList": ["キャラメル箱", "トレー＋ふた", "原寸PDF", "SVG出力"],
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        body = _body(esc) + ('<script type="application/ld+json">'
                             + json.dumps(_faq_ld(), ensure_ascii=False) + "</script>")
        html = ctx["page"](site, NAME, DESC, body, "", jsonld=webapp,
                           hub=HUB, full_title=TITLE)
        return {"index.html": html,
                "core.js": (SRC / "core.js").read_text(encoding="utf-8"),
                "app.js": (SRC / "app.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "紙の厚みの補正は中立軸の考え方による自前の整理（2026-12-24作成）。紙厚プリセットは未確認の目安値",
            "licence": "展開図は利用者の箱作りに利用可",
            "note": "試作で寸法を確かめてください。印刷は実際のサイズ（100%）で、50mmの目盛りで確認してください。"}
    desc = {SLUG: (NAME, DESC)}
    return [site], desc
