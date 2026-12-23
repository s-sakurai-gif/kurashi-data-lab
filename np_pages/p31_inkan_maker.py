"""No.31 電子印鑑を作る（/inkan-maker/）初版。

印影（丸印・角印・日付印）の透明PNG作成のみ。PDFへの押印と専用フォント
同梱は初版に含めず、画面にも明記する。書体は端末の明朝・ゴシックを使う。
"""
import html
import json
import pathlib
import re

DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p31"
SLUG = "inkan-maker"
NAME = "電子印鑑を作る（丸印・角印・日付印）"
TITLE = "電子印鑑を作る｜丸印・角印・日付印の透明PNG（アップロードなし） | くらしデータラボ"
DESC = ("名前や社名を入れて、丸印・角印・日付印の透明PNGを作れます。文字や印影はブラウザの外へ送りません。"
        "画像だけでは本人確認にならない点も説明します。")
SHORT = (NAME, "名前や社名を入れると丸印・角印・日付印の印影を透明PNGで作れます。色・大きさ・線の太さ・"
               "かすれを調整でき、入力内容は端末の外へ送信しません。")
HUB = "work-office"
BASE = "https://kurashidatalab.com"
LINKS = [("mitsumori-pdf", "見積書PDF作成"), ("pdf-merge-split", "PDF結合・分割"),
         ("image-compress", "画像圧縮"), ("contract-key-points", "契約書の要点抜き出し"),
         ("paper-envelope", "用紙・封筒サイズ")]
FAQ = [
    ("電子印鑑に法的な効力はありますか？",
     "このページで作る印影は画像であり、本人確認の仕組みを持ちません。押印欄に画像を載せる用途を想定していますが、"
     "相手方の指定や社内規程に従ってください。電子署名や電子契約サービスとは別物で、契約の成立や本人確認が必要な場面では、"
     "それらの仕組みを使ってください。"),
    ("実印・銀行印の代わりに使えますか？",
     "使えません。印鑑登録や金融機関への届出は、実物の印影が対象です。この印影は、社内の申請書や見積書のように、"
     "相手方が画像の貼り付けを受け付けている書類向けです。"),
    ("名前や書類は外部に送られますか？",
     "送られません。印影の描画とPNGの作成は、この端末のブラウザの中で行います。ブラウザの開発者ツールのネットワーク欄を"
     "開いたまま操作して、通信が増えないことを確認できます。ページを開いた後であれば機内モードでも作成と保存ができます。"),
    ("他人の名前の印影を作ってよいですか？",
     "自分や自社の書類に使う範囲を想定しています。本人の許可なく他人名義の書類に印影を押すことは、文書の偽造などに"
     "あたりうるため行わないでください。"),
    ("PDFに直接押せますか？",
     "この初版ではPDFへの押印には対応していません。透明PNGを保存して、PDF編集ソフトや文書作成ソフトで書類に貼り付けてください。"
     "電子署名が付いたPDFは、編集して保存すると署名が無効になる場合があるため、署名の扱いは署名した側の案内を確認してください。"),
]
CSS = """
.tool{margin:1rem 0}.err{color:#b12704;font-weight:700}
.ik-note{border:1px solid #b12704;background:#fdf1ef;border-radius:var(--radius);padding:.7rem 1rem}
.ik-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(14rem,1fr));gap:.5rem 1.2rem;margin:.6rem 0}
.ik-grid label{display:flex;flex-direction:column;gap:.15rem}.ik-grid small{color:var(--sub)}
#stamp{max-width:240px;width:100%;height:auto;border:1px solid var(--line);
background:repeating-conic-gradient(#e6e6e6 0 25%,#fff 0 50%) 0 0/16px 16px}
.ik-sw{display:inline-block;width:1em;height:1em;border:1px solid #888;border-radius:3px;vertical-align:-.15em}
@media(prefers-color-scheme:dark){.ik-note{background:#3a1a18}}
"""


def _e(x):
    return html.escape(str(x), quote=True)


def _body():
    faq = "".join(f"<details><summary>{_e(q)}</summary><p>{_e(a)}</p></details>" for q, a in FAQ)
    links = "".join(f'<li><a href="/{s}/">{_e(n)}</a></li>' for s, n in LINKS)
    return f"""<h1>{NAME}</h1>
<p class="ik-note">この印影は画像です。実印・銀行印の代わりにはなりません。契約書など相手方の本人確認が必要な書類では、電子署名や電子契約サービスを使ってください。</p>
<p>申請書・請求書・見積書の押印欄に載せる印影を、名前や社名から作るページです。丸印・角印・日付印の3種類に対応し、色・大きさ・線の太さ・かすれを調整して、背景が透明なPNGで保存できます。文字や印影はこの端末のブラウザ内だけで処理し、外部へ送信しません。</p>
<p>この初版では、PDFへ直接押印する機能は含みません。保存したPNGを、PDF編集ソフトや文書作成ソフトで書類に貼り付けてお使いください。また、書体は端末に入っている明朝体・ゴシック体を使うため、見た目はお使いの環境によって変わります。異体字の表示も端末の書体に依存します。</p>
<style>{CSS}</style>
<section class="tool" aria-label="印鑑の作成">
<p>種類:
<label><input type="radio" name="kind" value="round" checked> 丸印</label>
<label><input type="radio" name="kind" value="square"> 角印</label>
<label><input type="radio" name="kind" value="date"> 日付印</label></p>
<div class="ik-grid">
<label for="text">文字（丸印1〜6字、角印1〜12字、日付印1〜4字）
<input type="text" id="text" value="山田" maxlength="12"></label>
<label for="size">大きさ（px、100〜600）<input type="number" id="size" value="200" min="100" max="600">
<small>出力PNGの一辺の長さです。</small></label>
<label for="stroke">線の太さ（%、2〜8）<input type="range" id="stroke" value="4" min="2" max="8" step="0.5"></label>
<label for="wear">かすれ（%、0〜30）<input type="range" id="wear" value="0" min="0" max="30" step="1">
<small>同じ文字では同じかすれ方になります。</small></label>
<label for="font">書体
<select id="font"><option value="serif" selected>明朝（端末の書体）</option>
<option value="sans">ゴシック（端末の書体）</option></select></label>
</div>
<div id="dateFields" hidden>
<div class="ik-grid">
<label for="date">日付<input type="date" id="date"></label>
<label for="datefmt">日付の表示形式
<select id="datefmt">
<option value="1" selected>2026.12.24</option>
<option value="2">26.12.24</option>
<option value="3">R8.12.24（和暦略号）</option>
</select></label>
<label for="label">下段の文字（0〜3字、空でも可）<input type="text" id="label" maxlength="3"></label>
</div>
</div>
<p>色:
<label><input type="radio" name="color" value="#C8161D" checked> <span class="ik-sw" style="background:#C8161D"></span> 朱</label>
<label><input type="radio" name="color" value="#111111"> <span class="ik-sw" style="background:#111111"></span> 黒</label>
<label><input type="radio" name="color" value="#1F4E9E"> <span class="ik-sw" style="background:#1F4E9E"></span> 青</label></p>
<p><canvas id="stamp" width="200" height="200" aria-label="印影のプレビュー"></canvas></p>
<p class="err" id="err" role="alert"></p>
<p><button type="button" id="savePng">PNGで保存</button></p>
</section>
<h2>使い方</h2>
<p>種類を選んで文字を入れると、プレビューがその場で更新されます。丸印は1〜6字、角印は1〜12字、日付印は上段に1〜4字と日付を入れます。日付印の下段には、担当名などの短い文字を入れられます。色・大きさ・線の太さ・かすれを調整し、「PNGで保存」を押すと背景が透明な画像が保存されます。書類に貼るときは、押印欄の大きさに合わせて画像を縮小してください。大きめのpx数で保存しておくと、縮小したときに文字がつぶれにくくなります。</p>
<p>使える文字は、ひらがな・カタカナ・漢字・英数字と「々」「ー」です。記号など使えない文字を入れると、その文字を示して知らせます。</p>
<h2>配置の決め方と前提</h2>
<p>丸印の文字は、縦書きで右の列から左へ、各列は上から下へ配置します。文字数で格子が決まり、1字は1×1、2字は1×2、3字は1×3、4字は2×2、5〜6字は2×3です。1マスの一辺は、円の内側に格子全体が収まるよう、内径を格子の対角線の長さで割って決めます。例えば一辺200px、線の太さ4%の丸印では内径が152pxとなり、2字のとき1マスは約68px、文字の大きさはその0.92倍です。</p>
<p>角印は文字数で列数が変わり、3字までは1列、6字までは2列、それ以上は3列です。1マスの一辺は、枠の内側を列数と行数の大きい方で割って決めます。一辺200px、線の太さ5%では内側が156pxとなり、4字（2×2）では1マス78px、9字（3×3）では52pxです。</p>
<p>日付印は円の中を2本の横線で3段に分け、上段に文字、中段に日付、下段に任意の文字を置きます。和暦略号の形式では、2019年5月1日以降を令和（R）、それ以前の1989年1月8日以降を平成（H）として年を換算します。例えば2026年12月24日は「R8.12.24」、2019年4月30日は「H31.4.30」です。かすれは、種類と文字から決まる疑似乱数で小さな円を消す方式のため、同じ入力では同じ見た目になります。</p>
<h2>具体例</h2>
<p>例1は「山田」の丸印です。2字は1列2段の縦書きになり、一辺200px・線の太さ4%では1マス約68pxで配置されます。朱色で保存し、見積書の押印欄に貼る使い方を想定しています。</p>
<p>例2は日付印です。上段に部署名などの短い文字、中段に日付、下段に担当名を入れると、受付印のような形になります。日付の表示形式は西暦・西暦下2桁・和暦略号から選べます。日付は端末の今日の日付が初期値に入るため、使う日ごとに確認してください。</p>
<h2>よくある質問</h2>
{faq}
<h2>出典と前提</h2>
<p>文字の配置と日付の換算は自前の計算です。和暦の改元日（令和は2019年5月1日から、平成は1989年1月8日から）に基づいて換算しています。外部のライブラリやフォントは読み込んでいません。この印影は画像であり、法的効力や本人確認の仕組みを持つものではありません。悪用を防ぐ技術的な仕組みもないため、自分や自社の書類に限ってお使いください。</p>
<h2>あわせて使うツール</h2>
<ul>{links}</ul>
<script src="lib.js"></script>
<script src="app.js"></script>"""


def register(ctx):
    def build(site):
        faq_ld = {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
        webapp = {"@type": "WebApplication", "name": NAME, "url": f"{BASE}/{SLUG}/",
                  "applicationCategory": "BusinessApplication",
                  "operatingSystem": "Any (Web browser)", "inLanguage": "ja",
                  "description": DESC, "isAccessibleForFree": True,
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"},
                  "featureList": ["丸印", "角印", "日付印", "透明PNG出力"]}
        h = ctx["page"](site, NAME, DESC, _body(), "", hub=HUB, full_title=TITLE)
        m = re.search(r'<script type="application/ld\+json">(.*?)</script>', h, re.S)
        ld = json.loads(m.group(1))
        ld["@graph"] += [webapp, faq_ld]
        h = h[:m.start()] + '<script type="application/ld+json">' + \
            json.dumps(ld, ensure_ascii=False) + "</script>" + h[m.end():]
        return {"index.html": h,
                "lib.js": (DATA / "lib.js").read_text(encoding="utf-8"),
                "app.js": (DATA / "app.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "自前の描画ロジック。書体は端末の明朝・ゴシックを使用",
            "licence": "前提条件をページ内に表示",
            "note": "印影は画像です。実印・銀行印の代わりにはなりません。PDF押印は初版に含みません。"}
    return [site], {SLUG: SHORT}
