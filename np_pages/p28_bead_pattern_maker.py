"""No.28 写真からアイロンビーズの図案を作る（/bead-pattern-maker/）。"""
import html
import json
import pathlib
import re

DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p28"
SLUG = "bead-pattern-maker"
NAME = "写真からアイロンビーズの図案を作る"
TITLE = "写真からアイロンビーズの図案を作る｜必要個数の表つきPDF | くらしデータラボ"
DESC = ("写真や画像を選んで盤の大きさと使う色数を決めると、アイロンビーズの図案を作成します。"
        "色ごとの必要個数の表つきで、手持ちの色も登録できます。画像は端末の外へ送りません。")
SHORT = (NAME, "写真を選んで盤の大きさと色数を決めると、アイロンビーズの図案と色ごとの必要個数表を"
               "作れます。手持ち色の登録、PNG・PDF・CSV保存に対応し、画像は送信しません。")
HUB = "hobby"
BASE = "https://kurashidatalab.com"
LINKS = [("image-print-size", "画像の印刷サイズ換算"), ("color-code", "カラーコード変換"),
         ("color-match", "色の組み合わせ確認"), ("image-compress", "画像圧縮"),
         ("unit-convert", "単位換算")]
FAQ = [
    ("ビーズの色名はなぜ出ないのですか？",
     "メーカー固有の色名や色番号は使わず、赤・青・肌色のような汎用名と色の値（HEX）で表示しています。"
     "お手持ちのビーズに合わせたい場合は、「手持ちの色だけを使う」を選び、色と名前を登録してください。"
     "登録した名前が個数表に出るので、買い足しの確認にそのまま使えます。"),
    ("肌色や空がきれいに出ないときはどうしますか？",
     "使う色数を増やすと、近い色が分かれて表現しやすくなります。盤を大きくすることも有効です。"
     "元の写真のコントラストが弱い場合は、明暗のはっきりした写真を使うと図案にしやすくなります。"
     "それでも画面の色と実物のビーズの色は異なるため、購入前に実物の色見本で確認してください。"),
    ("盤の大きさはどう決めますか？",
     "お手持ちの盤の穴の数を列と行に入れてください。29×29は標準的な盤の大きさとされる値ですが、"
     "製品によって異なる場合があるため、実物の盤で数えて確認してください。大きな図案は盤を複数並べる前提で、"
     "58×58のような大きさも選べます。PDFでは50×50ごとにページを分けて出力します。"),
    ("写真はどこかに送られますか？",
     "送られません。画像の読み込み、色の計算、図案とPDFの作成まで、この端末のブラウザの中で行います。"
     "手持ち色の登録だけは、次回も使えるよう端末内の保存領域に色名と色の値を保存します。画像そのものは保存しません。"),
    ("キャラクターの画像を使ってもよいですか？",
     "このページは、個人で楽しむ私的な範囲での利用を想定しています。図案や完成品を公開・販売するなど私的な範囲を超える使い方は、"
     "著作権者の許諾が必要になる場合があります。個別の判断は、著作権者の案内や専門家に確認してください。"),
]
CSS = """
.tool{margin:1rem 0}.err{color:#b12704;font-weight:700}
.bd-sw{display:inline-block;width:1.1em;height:1.1em;border:1px solid #888;border-radius:3px;vertical-align:-.2em;margin-right:.35em}
.bd-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(14rem,1fr));gap:.5rem 1.2rem;margin:.6rem 0}
.bd-grid label{display:flex;flex-direction:column;gap:.15rem}.bd-grid small{color:var(--sub)}
#preview{max-width:320px;max-height:320px;display:block;margin:.5rem 0}
#pattern{max-width:100%;height:auto;border:1px solid var(--line);background:#fff}
#customList{list-style:none;padding:0}#customList li{margin:.25rem 0}
@media print{.tool fieldset,.tool>p{display:none}}
"""


def _e(x):
    return html.escape(str(x), quote=True)


def _body():
    palette = (DATA / "palette.json").read_text(encoding="utf-8")
    faq = "".join(f"<details><summary>{_e(q)}</summary><p>{_e(a)}</p></details>" for q, a in FAQ)
    links = "".join(f'<li><a href="/{s}/">{_e(n)}</a></li>' for s, n in LINKS)
    return f"""<h1>{NAME}</h1>
<p>好きな写真や画像から、アイロンビーズの図案を作るページです。盤の大きさ（列と行の数）と使う色数を決めると、写真をマス目に分け、近い色同士をまとめて図案にします。色ごとに必要なビーズの個数も表で出るので、作り始める前に買い足しが必要かどうかを確認できます。</p>
<p>画像はこの端末のブラウザ内だけで処理し、外部へ送信しません。キャラクターなど他人の著作物の画像は、個人で楽しむ範囲でお使いください。</p>
<style>{CSS}</style>
<section class="tool" aria-label="アイロンビーズ図案の作成">
<p><label for="img">画像を選ぶ（JPEG・PNG・WebP、20MBまで）</label><br>
<input type="file" id="img" accept="image/jpeg,image/png,image/webp"></p>
<img id="preview" alt="選んだ画像のプレビュー" hidden>
<fieldset><legend>盤の大きさ</legend>
<div class="bd-grid">
<label for="preset">プリセット
<select id="preset">
<option value="29" selected>29×29（標準的な盤とされる大きさ。実物で確認してください）</option>
<option value="15">15×15（ミニ）</option>
<option value="58">58×58（29×29の盤を2×2で並べる）</option>
<option value="free">自由入力</option>
</select></label>
<label for="cols">列（ビーズの数、5〜100）<input type="number" id="cols" value="29" min="5" max="100"></label>
<label for="rows">行（ビーズの数、5〜100）<input type="number" id="rows" value="29" min="5" max="100"></label>
</div>
<p>配置:
<label><input type="radio" name="fit" value="cover" checked> はみ出す部分を切り取る</label>
<label><input type="radio" name="fit" value="contain"> 全体を入れて余白を作る（余白はビーズを置かない）</label></p>
</fieldset>
<fieldset><legend>色の設定</legend>
<div class="bd-grid">
<label for="maxColors">使う色数（2〜40）<input type="number" id="maxColors" value="12" min="2" max="40">
<small>標準の色は30色のため、実際に使われる色は30色以下です。</small></label>
<label for="spare">予備の割合（%、0〜50）<input type="number" id="spare" value="5" min="0" max="50">
<small>個数表の「予備込み個数」に反映します。</small></label>
</div>
<p><label><input type="radio" name="paletteMode" value="standard" checked> 標準の色（30色の汎用パレット）</label>
<label><input type="radio" name="paletteMode" value="custom"> 手持ちの色だけを使う</label></p>
<p><label for="customHex">手持ち色</label> <input type="color" id="customHex" value="#d0021b">
<label for="customName">名前（12文字まで）</label> <input type="text" id="customName" maxlength="12">
<button type="button" id="addColor">追加</button></p>
<ul id="customList"></ul>
<p id="paletteNote"></p>
</fieldset>
<p><button type="button" id="run">図案を作る</button></p>
<p class="err" id="err" role="alert"></p>
<div id="r" aria-live="polite"></div>
</section>
<h2>使い方</h2>
<p>まず画像を選び、盤の大きさと使う色数を決めて「図案を作る」を押します。図案は記号・番号・色のみの3つの見方に切り替えられます。5マスごとに太い線が入るので、盤の上で数える位置を見失いにくくなっています。色ごとの個数表で必要数を確認し、図案はPNGまたはPDF（図案と個数表）で保存できます。盤が50×50より大きい図案は、PDFで50×50ごとにページを分け、ページの位置を表示します。</p>
<p>手持ちのビーズだけで作りたい場合は、色と名前を登録して「手持ちの色だけを使う」を選んでください。登録した色は端末内に保存され、次回開いたときも残ります。色数が少ないと見た目が崩れやすくなるため、登録が4色未満のときは注意を表示します。</p>
<h2>色の決め方と前提</h2>
<p>写真は盤のマス目に合わせて縮小し、各マスの色は簡易な平均で決めています。透明な部分（透明度が半分未満のマス）は、ビーズを置かない背景として扱います。色の近さは、人の目に近い色空間（CIE Lab）での距離で測ります。まずマスの色を k-means という方法で指定した色数のグループにまとめ、各グループの中心に最も近いパレットの色を選び、最後に各マスを最も近い色へ割り当て直します。同じ条件で実行すれば同じ図案になるよう、乱数の種は固定しています。</p>
<p>予備込み個数は「個数×（1＋予備の割合）」を切り上げた値です。作り直しや落とした分の備えとして、5%程度から始めるのが目安です。画面の色と実物のビーズの色は、照明や画面の設定でも変わります。個数表の色名は汎用名のため、実物の色見本と見比べて選んでください。</p>
<h2>具体例</h2>
<p>例1は、29×29の盤で12色を使う場合です。マスは全部で841個で、背景がなければビーズの合計も841個になります。1色で841個使う図案に予備5%を付けると、必要数は884個です。写真の細部は29マスでは表しきれないため、顔の輪郭や模様が大事な場合は盤を大きくするか、色数を増やして試してください。</p>
<p>例2は、手持ち色8色だけで作る場合です。使える色が限られるため、空の水色が青に寄ったり、肌色が薄茶に寄ったりと、元の写真から離れた色になることがあります。個数表は登録した名前で出るので、在庫と見比べながら、足りない色だけを買い足す判断ができます。</p>
<h2>よくある質問</h2>
{faq}
<h2>出典と前提</h2>
<p>色の変換は sRGB（IEC 61966-2-1）から CIE Lab（CIE 1976）への一般的な変換式を自前で実装したものです。標準パレットの色名と色の値は、メーカーの色名・色番号を使わずに自作した汎用値です。PDFは外部ライブラリを使わず、図案と個数表を画像として貼る方式で自前生成しています。そのためPDF内の文字は検索できません。印刷して使う用途を想定しています。</p>
<h2>あわせて使うツール</h2>
<ul>{links}</ul>
<script type="application/json" id="paletteData">{palette}</script>
<script src="lib.js"></script>
<script src="app.js"></script>"""


def register(ctx):
    def build(site):
        faq_ld = {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
        webapp = {"@type": "WebApplication", "name": NAME, "url": f"{BASE}/{SLUG}/",
                  "applicationCategory": "DesignApplication",
                  "operatingSystem": "Any (Web browser)", "inLanguage": "ja",
                  "description": DESC, "isAccessibleForFree": True,
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        h = ctx["page"](site, NAME, DESC, _body(), "", hub=HUB, full_title=TITLE)
        m = re.search(r'<script type="application/ld\+json">(.*?)</script>', h, re.S)
        ld = json.loads(m.group(1))
        ld["@graph"] += [webapp, faq_ld]
        h = h[:m.start()] + '<script type="application/ld+json">' + \
            json.dumps(ld, ensure_ascii=False) + "</script>" + h[m.end():]
        return {"index.html": h,
                "lib.js": (DATA / "lib.js").read_text(encoding="utf-8"),
                "app.js": (DATA / "app.js").read_text(encoding="utf-8"),
                "palette.json": (DATA / "palette.json").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "自前の計算ロジック（sRGBからLabへの変換とk-means）。パレットは自作の汎用色",
            "licence": "前提条件をページ内に表示",
            "note": "画面の色と実物のビーズの色は異なります。画像は端末の外へ送信しません。"}
    return [site], {SLUG: SHORT}
