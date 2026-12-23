"""No.7 写真の位置情報（Exif）を消す・顔や表札を隠す（/photo-privacy-cleaner/）。

Exif読み取り・モザイク・出力検査は自前実装（np_data/p07/core.js）。
仕様書の自動顔検出（MediaPipe）は、モデル配布条件が未確認で容量も大きいため
初版では搭載せず、手動の範囲指定に縮小した旨を画面に明記している。
"""
import json
import pathlib
import re

DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p07"
SLUG = "photo-privacy-cleaner"
NAME = "写真の位置情報（Exif）を消す・顔や表札を隠す"
TITLE = "写真の位置情報（Exif）を消す・顔や表札を隠す｜端末内で処理 | くらしデータラボ"
DESC = ("写真に入っている撮影場所・日時・機種のExifを一覧で確認し、消した画像を保存。"
        "顔や表札などの手動モザイク・黒塗りも同じ画面で。画像は端末の外に送りません。自分の写真の投稿前確認に。")
HUB = "work-image"
BASE = "https://kurashidatalab.com"

CSS = r"""
.t-note{background:#fff4e5;border:1px solid #f3a847;border-radius:8px;padding:.7rem .9rem;margin:.8rem 0}
.t-err{color:#a12622;font-weight:700}
.t-danger{color:#a12622;font-weight:700}
.t-warn{color:#8a4b00;font-weight:600}
.t-drop{border:2px dashed #888c8c;border-radius:10px;padding:1.1rem;text-align:center;background:#fafafa}
.t-drop.on{border-color:var(--accent);background:#eaf6f8}
#preview{max-width:100%;height:auto;touch-action:none;border:1px solid var(--line)}
.t-row{display:flex;flex-wrap:wrap;gap:.6rem;align-items:center;margin:.6rem 0}
.t-row button{min-height:44px}
"""

FAQ = [
    ("SNSにアップするとExifは消えますか。",
     "サービスによって扱いが異なります。個別の仕様は各サービスで確認してください。"
     "このページで消してから載せれば、サービスの扱いに頼らずに済みます。"
     "ただし、写真の中に写り込んだ景色や文字（表札・看板など）はExifを消しても残るため、投稿前に目で確認してください。"),
    ("位置情報を最初から残さない方法はありますか。",
     "カメラやスマホの設定で、写真への位置情報の付与をオフにできる場合があります。操作は機種やOSで異なるため、"
     "お使いの端末の設定画面で確認してください。すでに撮った写真については、このページで中身を確認してから消した画像を保存できます。"),
    ("顔を自動で隠せますか。",
     "このページの初版には自動顔検出を搭載していません。顔検出モデルの配布条件の確認と、読み込み容量の課題があるためです。"
     "顔・表札・ナンバーなどは、写真の上をドラッグして手動で範囲を指定し、モザイクか黒塗りで隠してください。"
     "隠しても、背景や服装などから個人が分かる可能性は残ります。"),
    ("モザイクは元に戻せますか。",
     "粗いブロックにしても、完全な保証はありません。表札やナンバーなど読み取られたくない部分は、"
     "モザイクより黒塗りが安全側です。このページでは範囲ごとにモザイクと黒塗りを選べます。"
     "重要な部分は黒塗りにし、保存した画像を拡大して目で確認してください。"),
    ("画像は送信されませんか。",
     "このページのプログラムは、選んだ画像を端末の外へ送りません。Exifの読み取りも、隠す処理も、保存もブラウザの中で行います。"
     "確かめる場合は、ブラウザの開発者ツールの通信一覧を開いたまま写真を選んで保存し、"
     "画像の内容を含む通信が無いことをご確認ください。"),
]

LINKS = [
    ("image-compress", "画像圧縮", "用途に合わせて画像を縮小・再圧縮"),
    ("image-print-size", "画像の印刷サイズ", "画素数から印刷できる大きさを確認"),
    ("alt-text-generator", "代替テキスト生成", "画像のalt文を作成"),
    ("banner-resize", "バナーを複数サイズに一括変換", "1枚の画像から媒体別のサイズをまとめて作成"),
    ("ogp-image-maker", "OGP画像作成", "1200×630pxの共有画像とmetaタグ例"),
    ("screenshot-annotate", "スクリーンショット注釈", "矢印・枠・文字を入れる"),
    ("color-match", "配色チェック", "色の組み合わせを確認"),
]


def register(ctx):
    esc = ctx["esc"]

    def build(site):
        faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
        links = "".join(f'<li><a href="/{s}/"><strong>{esc(n)}</strong><span>{esc(d)}</span></a></li>'
                        for s, n, d in LINKS)
        body = f"""<h1>{esc(NAME)}</h1>
<p>フリマ・SNS・ブログに写真を載せる前に、自宅の位置が漏れないか確かめるためのページです。自分の写真・家族の写真の投稿前確認を目的としています。他人の顔や私物を無断で加工して公開するためのものではありません。選んだ画像はこのページのプログラムが端末の中だけで処理し、外部へ送りません。カメラ・マイク・位置情報へのアクセスも行いません（ファイル選択のみです）。</p>
<style>{CSS}</style>
<div class="t-note"><strong>縮小の明記:</strong> 仕様では顔の自動検出も予定していましたが、検出モデルの配布条件が未確認で読み込み容量も大きいため、初版では搭載していません。顔・表札などは手動で範囲を指定して隠してください。Exifの読み取りは外部ライブラリを使わず自前で実装しています。</div>
<h2>手順1　写真を選んで中身を確認</h2>
<div class="t-drop" id="drop">
<p><label for="file">写真を選ぶか、ここへドロップしてください（JPEG・PNG・WebP、1枚ずつ）</label></p>
<p><input type="file" id="file" accept="image/jpeg,image/png,image/webp"></p>
<p>上限は30MB・5,000万画素まで（スマホなどタッチ端末は3,000万画素まで）です。HEIC形式は対応していません。</p>
</div>
<div id="exif" aria-live="polite"></div>
<section id="step2" hidden>
<h2>手順2　隠す範囲（任意）</h2>
<p>写真の上をドラッグ（スマホでは指でなぞる）と、その範囲を隠します。範囲は100個までです。</p>
<div class="t-row" role="radiogroup" aria-label="隠し方">
<label><input type="radio" name="rectMode" value="mosaic" checked> モザイク</label>
<label><input type="radio" name="rectMode" value="black"> 黒塗り</label>
<label for="mosaic">モザイクの粗さ</label>
<select id="mosaic"><option value="1">弱</option><option value="2" selected>中</option><option value="3">強</option></select>
<button type="button" id="undo">ひとつ戻す</button>
</div>
<canvas id="preview" role="img" aria-label="選択した写真のプレビュー。ドラッグで隠す範囲を指定できます"></canvas>
<ul id="rects"></ul>
</section>
<section id="step3" hidden>
<h2>手順3　保存</h2>
<div class="t-row">
<label for="fmt">形式</label>
<select id="fmt"><option value="jpeg" selected>JPEG</option><option value="png">PNG</option></select>
<span id="qualityRow"><label for="quality">画質</label>
<input type="range" id="quality" min="0.6" max="1" step="0.01" value="0.92"></span>
<label for="maxEdge">長辺の上限</label>
<select id="maxEdge"><option value="0" selected>元のまま</option><option value="4096">4096px</option><option value="2048">2048px</option><option value="1600">1600px</option></select>
<button type="button" id="save">Exifを消して保存</button>
</div>
</section>
<div id="r" aria-live="polite"></div>
<noscript><p>このツールの利用にはJavaScriptが必要です。</p></noscript>
<h2>使い方</h2>
<p>写真を選ぶと、まずExifの一覧が出ます。撮影場所が入っている場合は赤字で知らせ、緯度・経度を小数6桁で表示します（地図は出しません。座標をクリックで外部へ渡さないためです）。隠したい部分があれば手順2で範囲を指定し、手順3で形式を選んで保存します。保存後は、出力ファイルを読み直してExifが残っていないかを自動で検査し、結果を表示します。ファイル名は元の名前の末尾に「_clean」を付けたものになります。</p>
<h2>仕組みと前提</h2>
<p>Exifは、撮影日時・機種・位置情報などが画像ファイルの中に記録される仕組みです。このページは、写真を描き直して新しいファイルとして保存するため、元のExifは引き継がれません。写真の向き（Orientation）だけは、先に反映してから描き直します。色の情報（ICCプロファイル）も落ちるため、広色域の写真は色味がやや変わる場合があります。JPEGのExif確認表は自前の読み取りで、PNG・WebPは確認表の対象外ですが、保存時の再エンコードで元のメタデータは含まれなくなります。</p>
<p>モザイクは、指定した範囲を粗いブロックに縮小してから拡大し直す方法です。粗さは弱・中・強の3段階で、範囲の大きさに応じてブロックの大きさが決まります。黒塗りは範囲を黒で塗りつぶします。出力後の検査では、JPEGはExifの区画が残っていないか、PNGはメタデータの区画（eXIf・tEXtなど）が残っていないかを調べます。「完全に消えた」とは表示せず、この検査の範囲で残っていない旨を表示します。</p>
<h2>具体例</h2>
<h3>例1　フリマ出品の写真</h3>
<p>自宅で撮った商品写真を選ぶと、撮影場所の緯度・経度が赤字で表示されることがあります。そのまま「Exifを消して保存」を押すと、位置情報・機種・日時を含まない画像が保存され、検査結果も表示されます。出品には保存したほうのファイルを使ってください。</p>
<h3>例2　子どもの写真と表札</h3>
<p>玄関先の写真では、顔の範囲をドラッグしてモザイクにし、表札の範囲は黒塗りにします。範囲は複数指定でき、間違えたら「ひとつ戻す」や一覧の削除で取り消せます。保存前にプレビューで範囲が足りているか目で確認し、保存した画像も拡大して確かめてください。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>Exifは、カメラ映像機器工業会（CIPA）の規格「DC-008」で定められた形式です（規格書のURLは未確認のため載せていません）。このページの読み取り・モザイク・出力検査はすべて自前実装で、外部ライブラリは使っていません。確認日は2026-12-24です。</p>
<h2>注意書き</h2>
<p>自分や家族の写真の保護が目的のページです。他人の顔や私物を無断で加工して公開しないでください。手動で隠した範囲が足りているかは、保存前に目で確認してください。背景や服装、写り込んだ文字から個人や場所が分かる可能性は残ります。選んだファイルはこのページのプログラムが端末の外へ送ることはありません。</p>
<h2>あわせて使うツール</h2>
<ul class="cards">{links}</ul>
<script src="core.js"></script>
<script src="app.js"></script>"""
        webapp = {"@type": "WebApplication", "name": NAME, "url": f"{BASE}/{SLUG}/",
                  "applicationCategory": "MultimediaApplication", "operatingSystem": "Web browser",
                  "inLanguage": "ja", "description": DESC,
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        h = ctx["page"](site, NAME, DESC, body, "", jsonld=webapp, hub=HUB, full_title=TITLE)
        faq_ld = {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in FAQ]}

        def add_faq(m):
            d = json.loads(m.group(1))
            d["@graph"].append(faq_ld)
            return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>"

        h = re.sub(r'<script type="application/ld\+json">(.*?)</script>', add_faq, h, count=1, flags=re.S)
        return {"index.html": h,
                "core.js": (DATA / "core.js").read_text(encoding="utf-8"),
                "app.js": (DATA / "app.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "Exif形式（CIPA DC-008）の自前読み取り実装。外部ライブラリなし（確認日 2026-12-24）",
            "licence": "自前実装・画像は端末内で処理",
            "note": "自動顔検出は未搭載です。隠す範囲は手動で指定し、保存前に目で確認してください。"}
    return [site], {SLUG: (NAME, DESC)}
