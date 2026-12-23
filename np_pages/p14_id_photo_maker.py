"""No.14 証明写真を自宅で作る（/id-photo-maker/）。

縮小した実装: 人物の自動切り抜きAI（MediaPipe）は使わず、写真の四隅の色に
近い部分を背景とみなして置き換える簡易方式。頭頂・あご・中心はガイド線で
利用者が合わせる。カメラ・マイク・位置情報は使わない（ファイル選択のみ）。
計算は np_data/p14/core.js、画面は app.js。
"""
import json
import pathlib

SLUG = "id-photo-maker"
NAME = "証明写真を自宅で作る（背景を替えてサイズに切り出す）"
TITLE = "証明写真を自宅で作る｜背景を白・青に替えてサイズに切り出し（端末内で処理） | くらしデータラボ"
DESC = ("自分で撮った写真の背景を白・青・グレーに替え、履歴書・マイナンバーカードなどの"
        "サイズに切り出します。L判にまとめた印刷用画像も作れます。このページのプログラムは写真を送信しません。")
HUB = "work-image"
SRC = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p14"

FAQ = [
    ("自宅で作った証明写真は、履歴書や申請に使えますか。",
     "提出先の規定によります。履歴書は写真の大きさと背景色の指定だけのことが多い一方、"
     "公的な申請では撮影条件や加工の可否が決まっている場合があります。"
     "このページは規格への適合を保証しません。提出先の案内を確認してください。"),
    ("マイナンバーカードの写真に使えますか。",
     "35×45mmのサイズに合わせて切り出すことはできます。ただし、背景を替えた写真が"
     "認められるか、顔の大きさや撮影条件の規定に合うかは、申請先（J-LISや市区町村）の"
     "案内で確認してください。顔の大きさの規定はこのページでは未確認です。"),
    ("パスポート用の写真は作れますか。",
     "このページでは対応していません。自分で撮った写真や証明写真機の写真が規格を"
     "満たさない場合があると案内されているためです。パスポート用は公式の案内に従って"
     "用意してください。"),
    ("写真はどこかに送られますか。",
     "このページのプログラムは写真を送信しません。保存もしないため、ページを閉じると"
     "消えます。カメラ・マイク・位置情報も使いません。写真はファイル選択で読み込みます。"),
    ("髪の毛の周りや服の一部が背景色になってしまいます。",
     "このページは人物の自動切り抜きではなく、写真の四隅の色に近い部分を背景とみなして"
     "置き換える簡易方式です。背景と同系色の服や髪は一緒に置き換わることがあります。"
     "「背景とみなす色の近さ」を小さくするか、背景と色の違う服で撮り直してください。"),
]

CSS = """
.id-note{background:#fff8e6;border:1px solid #f3a847;border-radius:var(--radius);padding:.6rem .9rem;margin:.8rem 0}
.id-form fieldset{border:1px solid var(--line);border-radius:var(--radius);margin:.9rem 0;padding:.6rem .9rem .9rem}
.id-form legend{font-weight:700;padding:0 .4rem}
.id-row{margin:.55rem 0}
.id-row label{display:block;margin:.1rem 0}
.id-row input[type=range]{width:min(24rem,100%)}
.id-previews{display:flex;flex-wrap:wrap;gap:1rem;align-items:flex-start}
.id-previews figure{margin:0}
.id-previews canvas{max-width:min(22rem,100%);height:auto;border:1px solid var(--line);background:#fff;touch-action:none}
#err{color:#b12704;font-weight:600}
#warn{color:#8a1f03;font-weight:600}
.id-btns{display:flex;flex-wrap:wrap;gap:.6rem;margin:.8rem 0;align-items:center}
"""


def _body(esc):
    faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q,
         "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
    return f"""<style>{CSS}</style>
<h1>証明写真を自宅で作る（背景を替えてサイズに切り出す）</h1>
<p>自分で撮った顔写真を選ぶと、背景を白・青・グレーに替え、履歴書などのサイズに
切り出して画像（PNG）で保存できます。L判などの用紙に複数枚並べた印刷用画像も作れます。</p>
<div class="id-note"><strong>公的な規格に適合するとは限りません。</strong>
提出先の規定を確認してください。背景を替えるなど加工した写真は、申請先によっては
受け付けられない場合があります。パスポート用には対応していません。
自分の写真だけを使ってください。他人の顔を加工する目的には使えません。<br>
このページのプログラムは写真を送信しません。カメラ・マイク・位置情報も使いません。
人物の自動切り抜きAIは使わず、写真の四隅の色に近い部分を背景とみなして置き換える
簡易方式のため、無地の背景で撮った写真に向いています。</div>
<form class="id-form" onsubmit="return false">
<fieldset><legend>手順1 写真を選ぶ</legend>
<div class="id-row"><label for="photo">顔が正面を向いた写真1枚（JPEG・PNG・WebP、20MBまで。
長辺は自動で2,400pxに縮小）</label>
<input type="file" id="photo" accept="image/jpeg,image/png,image/webp"></div>
<p id="bgSampleInfo"></p>
<ul>
<li>明るい場所で、顔の正面から撮る</li>
<li>背景は無地の壁にし、髪や影が背景に重ならないようにする</li>
<li>服は背景と色の違うものを選ぶ（同系色だと一緒に置き換わることがあります）</li>
</ul>
</fieldset>
<fieldset><legend>手順2 サイズと背景</legend>
<div class="id-row"><label for="size">サイズ</label>
<select id="size"><option value="resume" selected>履歴書（30×40mm）</option>
<option value="card">マイナンバーカード等（35×45mm）</option>
<option value="small">小さめ（24×30mm）</option>
<option value="custom">自由入力</option></select></div>
<div class="id-row"><label for="wmm">幅（mm）</label>
<input type="number" id="wmm" value="30" min="5" max="100" step="1" readonly>
<label for="hmm">高さ（mm）</label>
<input type="number" id="hmm" value="40" min="5" max="150" step="1" readonly></div>
<div class="id-row"><span>背景色</span>
<label><input type="radio" name="bg" value="#FFFFFF" checked> 白</label>
<label><input type="radio" name="bg" value="#3B6FB6"> 青</label>
<label><input type="radio" name="bg" value="#D9D9D9"> グレー</label>
<label><input type="radio" name="bg" value="custom"> 色を選ぶ</label>
<input type="color" id="bgc" value="#FFFFFF" aria-label="背景色を選ぶ">
（色は目安です。提出先の指定があればそれに従ってください）</div>
<div class="id-row"><label for="tol">背景とみなす色の近さ（大きいほど広く置き換えます）</label>
<input type="range" id="tol" min="2" max="40" step="1" value="12"></div>
<div class="id-row"><label for="edge">輪郭の調整（−3〜+3）</label>
<input type="range" id="edge" min="-3" max="3" step="1" value="0"></div>
<div class="id-row"><label for="headRatio">顔の大きさ（頭頂からあご÷写真の高さ、0.60〜0.85）</label>
<input type="number" id="headRatio" value="0.75" min="0.60" max="0.85" step="0.01">
提出先の規定に合わせて調整してください。</div>
</fieldset>
<fieldset><legend>ガイド線を合わせる</legend>
<p>元写真の上で線をドラッグするか、下のスライダーで「頭のてっぺん」「あご」「顔の中心」を
合わせてください。赤の破線が切り出し範囲です。</p>
<div class="id-row"><label for="yTop">頭のてっぺん（上からの位置 %）</label>
<input type="range" id="yTop" min="0" max="100" step="1" value="10"></div>
<div class="id-row"><label for="yChin">あご（上からの位置 %）</label>
<input type="range" id="yChin" min="0" max="100" step="1" value="55"></div>
<div class="id-row"><label for="cx">顔の中心（左からの位置 %）</label>
<input type="range" id="cx" min="0" max="100" step="1" value="50"></div>
</fieldset>
</form>
<div class="id-previews">
<figure><canvas id="pvOrig" width="300" height="400"></canvas>
<figcaption>元写真とガイド線</figcaption></figure>
<figure><canvas id="pvOut" width="300" height="400"></canvas>
<figcaption>仕上がり</figcaption></figure>
</div>
<p id="outInfo"></p>
<p id="warn" role="alert"></p>
<p id="err" role="alert"></p>
<fieldset><legend>手順3 保存</legend>
<div class="id-btns"><button type="button" id="saveOne">1枚を画像（PNG）で保存</button></div>
<div class="id-row"><label for="sheet">面付けする用紙</label>
<select id="sheet"><option value="89x127" selected>L判（89×127mm）</option>
<option value="127x178">2L判（127×178mm）</option>
<option value="100x148">はがき（100×148mm）</option>
<option value="210x297">A4（210×297mm）</option></select>
<span id="sheetInfo"></span></div>
<div class="id-row"><label for="dpi">解像度</label>
<select id="dpi"><option value="300" selected>300dpi</option>
<option value="350">350dpi</option></select></div>
<div class="id-btns"><button type="button" id="saveSheet">並べた画像（PNG）を保存</button></div>
</fieldset>
<noscript><p>このツールの利用にはJavaScriptが必要です。</p></noscript>
<h2>撮り方のコツ</h2>
<ul>
<li>窓の近くなど明るい場所で、顔に影が落ちないようにします。眼鏡の反射にも注意してください。</li>
<li>カメラは顔の正面、目の高さに置きます。顔が画面の高さの半分くらいを占める大きさで、
頭の上と左右に余白を残して撮ると、切り出しで余白不足になりにくくなります。</li>
<li>背景は無地の壁が向いています。柄のある背景や、髪と同系色の背景では、
置き換えの境目が粗くなります。</li>
</ul>
<h2>使い方</h2>
<ol>
<li>写真ファイルを選びます。四隅の色を背景色として読み取ります。</li>
<li>サイズと背景色を選び、ガイド線で頭のてっぺん・あご・顔の中心を合わせます。</li>
<li>仕上がりを確認して、1枚のPNGか、用紙に並べたPNGを保存します。</li>
<li>印刷するときは倍率100%（実際のサイズ）で、用紙の種類に合った設定にしてください。</li>
</ol>
<h2>式と前提</h2>
<p>切り出し範囲の高さは、頭頂からあごまでの長さを「顔の大きさ」の割合で割って出します。
幅は高さにサイズの縦横比を掛けます。頭上の余白は写真の高さの9%として、
切り出し範囲の上端を決めます。範囲が写真の外にはみ出す部分は背景色で埋め、
はみ出しが面積の10%を超えたら警告を出します。</p>
<p>出力の画素数は、mmを25.4で割って解像度（dpi）を掛け、四捨五入します。
30×40mmを300dpiで作ると354×472ピクセルです。PNGには解像度情報（pHYs）も入れます。</p>
<p>面付けは余白3mm・すき間2mmで、縦置きと横置きのうち多く並ぶ向きを選びます。
たとえば30×40mmはL判に横置きで6枚、35×45mmはL判に縦置きで4枚並びます。
各枚の周りには細い切り取り線を描きます。</p>
<p>背景の置き換えは、四隅から読み取った背景色との色の距離で判定します。
距離が小さい画素は背景色に、大きい画素は元の色にし、境目はなめらかに混ぜます。
人物の形を理解しているわけではないため、髪の細い縁や背景と同系色の服は粗くなることがあります。</p>
<h2>サイズ早見表</h2>
<div class="twrap"><table>
<thead><tr><th>用途の例</th><th>寸法（幅×高さ）</th><th>備考</th></tr></thead>
<tbody>
<tr><td>履歴書</td><td>30×40mm</td><td>一般に使われる大きさ。公的な規定は未確認のため、提出先の指定を優先してください</td></tr>
<tr><td>マイナンバーカード等</td><td>35×45mm</td><td>申請用写真の寸法。顔の大きさなどの規定は未確認のため、申請先の案内を確認してください</td></tr>
<tr><td>小さめ</td><td>24×30mm</td><td>一般に使われる大きさ。根拠は未確認のため、提出先の指定を優先してください</td></tr>
<tr><td>パスポート</td><td>対応しません</td><td>規格を満たさない場合があると案内されているため、このページでは扱いません</td></tr>
</tbody></table></div>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>切り出し・面付け・背景置換の計算はこのページの「式と前提」に書いた自作の実装です。
外部ライブラリは使っていません。サイズの寸法は上の表のとおりで、未確認のものは
未確認と書いています。更新日: 2026-12-24。</p>
<h2>注意書き</h2>
<ul>
<li>規格への適合は保証しません。提出先の規定を確認してください。</li>
<li>自分の写真だけを使ってください。他人の顔の加工には使えません。</li>
<li>印刷の仕上がりはプリンタと用紙で変わります。倍率100%で印刷し、実寸を測って確認してください。</li>
</ul>
<h2>あわせて使うツール</h2>
<ul>
<li><a href="/image-print-size/">画像の解像度・印刷サイズ換算</a></li>
<li><a href="/remove-background/">背景削除</a></li>
<li><a href="/image-compress/">画像圧縮</a></li>
<li><a href="/paper-envelope/">紙・封筒サイズ早見表</a></li>
</ul>
<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>
<script src="core.js"></script>
<script src="app.js"></script>
"""


def register(ctx):
    esc = ctx["esc"]

    def build(site):
        webapp = {"@type": "WebApplication", "name": NAME,
                  "applicationCategory": "MultimediaApplication",
                  "operatingSystem": "Web", "inLanguage": "ja",
                  "url": f"https://kurashidatalab.com/{SLUG}/",
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        html = ctx["page"](site, NAME, DESC, _body(esc), "", jsonld=webapp,
                           hub=HUB, full_title=TITLE)
        return {"index.html": html,
                "core.js": (SRC / "core.js").read_text(encoding="utf-8"),
                "app.js": (SRC / "app.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "計算はページ内に全文。外部ライブラリ不使用（簡易な背景置換方式）",
            "licence": "写真は利用者のもの",
            "note": "規格への適合は保証しません。提出先の規定を確認してください。"}
    desc = {SLUG: (NAME, "写真の背景を替えて履歴書などのサイズに切り出し、L判面付けも")}
    return [site], desc
