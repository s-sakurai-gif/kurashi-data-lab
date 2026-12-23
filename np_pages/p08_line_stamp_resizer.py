"""No.8 LINEスタンプ画像 規格チェック＆一括変換（/line-stamp-resizer/）。

画像は端末内の Canvas だけで処理し、外へ送らない。規格の数値は np_data/p08/core.js の SPEC に集約し、
確認日（SPEC_CHECKED）は core.js から読んで本文に出す。
"""
import json
import pathlib
import re

DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p08"
SLUG = "line-stamp-resizer"
NAME = "LINEスタンプ画像 規格チェック＆一括変換"
TITLE = "LINEスタンプの画像サイズを一括変換・規格チェック｜370×320・240×240・96×74"
DESC = ("LINEスタンプの本体・メイン画像・タブ画像を規格サイズ（余白10px・偶数・PNG）に自動で整え、"
        "番号つきのZIPで保存。規格に合わない点は一覧で警告します。端末内で処理します。")
HUB = "work-image"
BASE = "https://kurashidatalab.com"

CSS = r"""
.tool{margin:1rem 0}
.drop{border:2px dashed #888c8c;border-radius:var(--radius);padding:1rem;background:#fafbfb;text-align:center}
.drop.on{border-color:var(--accent);background:#eef7f9}
.drop p{margin:.3rem 0}
.limits{font-size:.9rem;color:var(--sub)}
#notice{min-height:1.4em;color:#b12704;font-size:.95rem;margin:.4rem 0}
#progress{color:var(--sub);font-size:.95rem;margin-left:.6rem}
.listhead{display:flex;justify-content:space-between;align-items:center;margin:.8rem 0 .2rem}
.listhead span{font-weight:700}
#list{list-style:none;margin:0;padding:0;display:grid;gap:.5rem}
#list li{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem .8rem;border:1px solid var(--line);border-radius:var(--radius);padding:.5rem .7rem;background:#fff}
#list .thumb{width:56px;height:56px;object-fit:contain;border-radius:4px;flex:none;
background:repeating-conic-gradient(#e6e6e6 0 25%,#fff 0 50%) 0 0/12px 12px}
#list .thumb-x{display:inline-flex;align-items:center;justify-content:center;color:var(--sub);font-weight:700}
#list .meta{display:flex;flex-direction:column;min-width:0;flex:1 1 9rem}
#list .nm{font-weight:600;overflow-wrap:anywhere}
#list .dm{font-size:.88rem;color:var(--sub)}
#list .err{color:#b12704;font-weight:700}
#list .rl{margin:0;font-weight:600}
#list select{min-height:40px}
#list .btns{display:flex;gap:.3rem}
#list .btns button{padding:.3rem .7rem;min-height:40px;font-size:.9rem}
#list .btns button:disabled{opacity:.4;cursor:default}
.settings{display:grid;grid-template-columns:repeat(auto-fit,minmax(15rem,1fr));gap:.4rem 1.2rem;margin:.8rem 0}
.settings .s{display:flex;flex-direction:column}
.settings .s small{color:var(--sub);font-size:.85rem}
.settings input[type=number]{width:7rem}
.actions{margin:.8rem 0;display:flex;flex-wrap:wrap;gap:.6rem;align-items:center}
.actions button:disabled{opacity:.5;cursor:default}
button.sub{background:#fff;border:1px solid #888c8c;box-shadow:none}
table.chk td:nth-child(2){white-space:nowrap}
tr.st-ok td:nth-child(2){color:#067d62}
tr.st-warn td:nth-child(2){color:#8a5a00}
tr.st-ng td:nth-child(2){color:#b12704}
tr.st-ng td{background:#fdf1ef}
.hint,.stale{color:var(--sub);font-size:.92rem}
.msg-ng{color:#b12704;font-weight:700}
#preview{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:.6rem;margin:.5rem 0}
#preview figure{margin:0;border:1px solid var(--line);border-radius:6px;padding:.3rem;background:#fff;text-align:center}
#preview img{max-width:100%;height:auto;background:repeating-conic-gradient(#e0e0e0 0 25%,#fff 0 50%) 0 0/14px 14px}
#preview figcaption{font-size:.78rem;color:var(--sub);overflow-wrap:anywhere}
.faq h3{margin-top:1rem}
.note-box{border:1px solid var(--line);border-radius:var(--radius);padding:.6rem .9rem;background:#fafbfb}
"""

FAQ = [
    ("申請前に何を確認すればよいですか？",
     "このページでは、画像の寸法・外枠との余白・本体の枚数・背景の透過・ファイル形式と容量を、申請前に機械で検査できます。"
     "ただし審査で見られる点はこれだけではなく、スタンプの内容そのもの（日常会話で使いやすいか、公序良俗に反しないか等）の基準もあります。"
     "検査結果は目安であり、審査に通ることを約束するものではありません。最終確認はLINE Creators Marketの公式ガイドラインと審査ガイドラインで行ってください。"),
    ("動くスタンプにも使えますか？",
     "使えません。このページは静止画のスタンプ（PNG）だけが対象です。アニメーションスタンプなどは、画像の形式や大きさの規格が別に定められています。"
     "公式の制作ガイドラインで種類ごとの規格をご確認ください。"),
    ("枚数はなぜ8・16・24・32・40枚なのですか？",
     "LINE Creators Marketの制作ガイドラインで、静止画スタンプのセットの個数が8個・16個・24個・32個・40個から選ぶ形式と示されているためです。"
     "審査をリクエストしたあとは個数を変えられないとも書かれているので、申請前にこのページで枚数を確かめておくと安心です。"),
    ("変換すると画像が荒くなりませんか？",
     "元の画像が小さいと、規格の大きさに合わせて拡大したときに荒れます。このツールは既定では小さい画像を拡大せず、元の大きさのまま中央に置いて注意を出します。"
     "最初から大きめに描いておくと、縮小で綺麗に仕上がりやすくなります（あくまで目安で、規格の数値ではありません）。"),
    ("規格が変わったらどうなりますか？",
     "規格は改定されることがあります。このページには規格を確認した日を表示していますが、実際の申請時には最新のガイドラインを公式ページでお確かめください。"
     "数値が変わった場合は、このページの規格の定数と確認日を更新します。"),
]

LINKS = [
    ("banner-resize", "バナーを複数サイズに一括変換", "1枚の画像から媒体別のサイズをまとめて作成"),
    ("line-richmenu-maker", "LINEリッチメニュー作成", "ボタン数と文言から画像と座標JSONを生成"),
    ("image-compress", "画像圧縮", "用途に合わせて画像を縮小・再圧縮"),
    ("ogp-image-maker", "OGP画像作成", "1200×630pxの共有画像とmetaタグ例"),
    ("image-print-size", "画像の印刷サイズ", "画素数から印刷できる大きさを確認"),
    ("table-to-image", "表を画像にする", "表を画像として保存"),
    ("line-haishin-check", "LINE配信文チェック", "配信前に文面の注意点を確認"),
]


def _spec_checked():
    m = re.search(r"SPEC_CHECKED\s*=\s*'([0-9-]+)'", (DATA / "core.js").read_text(encoding="utf-8"))
    return m.group(1)


def _esc(s, ctx):
    return ctx["esc"](s)


def register(ctx):
    esc = ctx["esc"]

    def build(site):
        checked = _spec_checked()
        faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
        faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
        webapp = {"@type": "WebApplication", "name": NAME, "url": f"{BASE}/{SLUG}/",
                  "applicationCategory": "DesignApplication", "operatingSystem": "Web browser",
                  "inLanguage": "ja", "description": DESC,
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        links = "".join(f'<li><a href="/{s}/"><strong>{esc(n)}</strong><span>{esc(d)}</span></a></li>'
                        for s, n, d in LINKS)
        body = f"""<h1>LINEスタンプ画像 規格チェック＆一括変換</h1>
<p>LINEクリエイターズマーケットへ静止画のスタンプを申請する前に、画像の寸法・余白・枚数・透過・形式をまとめて整えて検査するページです。複数の画像を選ぶと、本体（最大370×320px）・メイン画像（240×240px）・トークルームタブ画像（96×74px）の大きさに合わせたPNGを作り、規格に合わない点を一覧で知らせます。動くスタンプ（アニメーション）は対象外です。</p>
<p>規格の確認日: <time id="specChecked" datetime="{checked}">{checked}</time>（LINE Creators Market公式ガイドライン）。画像はこの端末の中だけで処理し、外部へは送信しません。</p>
<style>{CSS}</style>
<section class="tool" aria-label="LINEスタンプ画像の変換">
<div id="drop" class="drop">
<p><label for="files">画像ファイルを選ぶか、ここへドロップしてください（PNG・JPEG・WebP）</label></p>
<p><input type="file" id="files" multiple accept="image/png,image/jpeg,image/webp"></p>
<p class="limits">上限は1枚10MB・最大42枚（本体40＋メイン1＋タブ1）です。</p>
</div>
<div id="notice" role="status" aria-live="polite"></div>
<div class="listhead" id="listHead" hidden><span id="count"></span><button type="button" class="sub" id="clearAll">すべて削除</button></div>
<ul id="list"></ul>
<h2>設定</h2>
<div class="settings">
<div class="s"><label for="autoTrim"><input type="checkbox" id="autoTrim" checked> 透明な余白を自動で切り詰める</label><small>絵の外側の透明部分を取り除いてから大きさを合わせます。</small></div>
<div class="s"><label for="alphaThr">透明とみなす不透明度のしきい値（0〜255）</label><input type="number" id="alphaThr" value="8" min="0" max="255"><small>トリミングの判定に使います。</small></div>
<div class="s"><label for="allowUpscale"><input type="checkbox" id="allowUpscale"> 小さい画像を拡大する</label><small>オフのときは元の大きさのまま中央に置きます。</small></div>
<div class="s"><label for="tabMargin">タブ画像の余白（0〜10px）</label><input type="number" id="tabMargin" value="4" min="0" max="10"><small>ガイドラインに規定が見当たらないため調整式にしています。</small></div>
<div class="s"><label for="removeBg"><input type="checkbox" id="removeBg"> 背景色（四隅の色）を透明にする</label><small>背景が不透明な画像向けです。</small></div>
<div class="s"><label for="bgTol">背景色との差の許容（0〜60）</label><input type="number" id="bgTol" value="20" min="0" max="60"><small>大きいほど近い色まで透明にします。</small></div>
<div class="s"><label for="addDpi"><input type="checkbox" id="addDpi" checked> PNGに72dpiの情報を付ける</label><small>解像度72dpi以上の要件への対応です。</small></div>
</div>
<div class="actions"><button type="button" id="run">変換して検査する</button><span id="progress" aria-live="polite"></span></div>
</section>
<div id="r" aria-live="polite"></div>
<div id="previewWrap" hidden><h2>出力のプレビュー</h2><p class="hint">格子柄の部分が透明です。</p><div id="preview"></div></div>
<div class="actions"><button type="button" id="save" disabled>ZIPで保存</button></div>
<p class="hint">ZIPの中のファイル名は、本体が01.png・02.png…、メインがmain.png、タブがtab.pngです。ファイル名はLINEの入力画面の指定に合わせて変えてください。</p>
<h2>使い方</h2>
<ol>
<li>「画像ファイルを選ぶ」から、スタンプ画像をまとめて選びます。ファイル名の数字の順（自然順）で並びます。</li>
<li>画像ごとの役割を「本体」「メイン」「タブ」「使わない」から選び、必要なら「↑」「↓」で順番を入れ替えます。ファイル名に main や tab を含む画像は、自動でその役割になります。</li>
<li>設定を確認します。ふつうは初期値のままで構いません。背景が白などで不透明な画像は「背景色を透明にする」をオンにします。</li>
<li>「変換して検査する」を押すと、出力のプレビューと検査結果の表が出ます。NGと注意の項目を見て、必要なら元の画像を直してやり直します。</li>
<li>問題がなければ「ZIPで保存」を押します。保存したZIPの中身を、LINEの入力画面へアップロードしてください。</li>
</ol>
<h2>規格と前提</h2>
<p>このページが使っている規格は、LINE Creators Marketの制作ガイドライン（スタンプ）に書かれている次の内容です。確認日は{checked}です。</p>
<div class="twrap"><table>
<thead><tr><th>種類</th><th>必要数</th><th>サイズ</th><th>容量</th></tr></thead>
<tbody>
<tr><td>メイン画像</td><td>1個</td><td>横240px × 縦240px</td><td>1MB以下</td></tr>
<tr><td>スタンプ画像（本体）</td><td>8・16・24・32・40個から選ぶ</td><td>最大 横370px × 縦320px</td><td>1個あたり1MB以下</td></tr>
<tr><td>トークルームタブ画像</td><td>1個</td><td>横96px × 縦74px</td><td>1MB以下</td></tr>
</tbody></table></div>
<ul>
<li>フォーマットはすべてPNG形式、画像のサイズは自動的に縮小されるため偶数にする、解像度は72dpi以上、カラーモードはRGBです。</li>
<li>イラストなどの背景は透過にします。</li>
<li>すべての画像をZIPにまとめてアップロードする場合は、ZIPを60MB以下にします。</li>
<li>トリミングされた画像の外枠とコンテンツの間には、10pxぐらいの余白が必要とされています。原文は「ぐらい」という書き方で、厳密な最小値ではありません。このページでは余裕をもって、本体とメインには10pxの余白を確保する作りにしています。</li>
</ul>
<p>本体の大きさは「最大370×320px」です。このページは、どの画像も常に370×320pxの透明なキャンバスの中央に置く方式で出力します。絵の縦横比を保ったまま、余白の10pxを引いた350×300pxの枠に収まるように縮小し、はみ出さない最大の大きさにします。メイン画像は余白を引いた220×220pxの枠、タブ画像は余白（初期値4px）を引いた88×66pxの枠が目安です。出力のキャンバスはいずれも偶数なので、偶数の規定を満たします。</p>
<h2>具体例① 800×600の絵を本体に変換する</h2>
<p>背景が不透明な800×600pxの絵を本体として変換すると、350×300pxの枠に収めるための倍率は、横が350÷800＝0.4375、縦が300÷600＝0.5で、小さいほうの0.4375になります。描画サイズは350×262.5pxで、四捨五入して350×263pxです。出力は370×320pxで、左端から10px、上端から28pxの位置に置かれます。上下の余白は28pxと29pxになり、左右は10pxずつです。</p>
<h2>具体例② 余白の多い画像を切り詰める</h2>
<p>400×400pxの画像の中央200×200pxだけに絵があり、周囲の100pxずつが透明な場合、自動トリミングをオンにすると絵の部分だけを切り出して200×200pxにします。本体の枠350×300pxに対して拡大の必要はないので倍率は1で、出力370×320pxの左端から85px、上端から60pxの位置に置かれます。透明な余白が広すぎる画像は、トリミングで絵が小さくなりすぎるのを防げます。</p>
<h2>設定の意味</h2>
<div class="twrap"><table>
<thead><tr><th>設定</th><th>初期値</th><th>はたらき</th></tr></thead>
<tbody>
<tr><td>透明な余白を自動で切り詰める</td><td>オン</td><td>アルファ（不透明度）がしきい値を超える画素の外接矩形を求め、その範囲だけを使います。</td></tr>
<tr><td>透明とみなすしきい値</td><td>8</td><td>0〜255。この値以下の不透明度の画素は、トリミングで透明として扱います。</td></tr>
<tr><td>小さい画像を拡大する</td><td>オフ</td><td>オフのときは、枠より小さい画像を元の大きさのまま中央に置きます。</td></tr>
<tr><td>タブ画像の余白</td><td>4px</td><td>0〜10px。タブ画像は小さいので、余白を調整できるようにしています。</td></tr>
<tr><td>背景色を透明にする</td><td>オフ</td><td>四隅の色を背景色とみなし、画像の外周とつながっている同じ色の部分だけを透明にします。絵の中の閉じた部分（目の白など）は残ります。</td></tr>
<tr><td>背景色との差の許容</td><td>20</td><td>0〜60。色の差（RGBの距離）がこの値以下なら背景とみなします。</td></tr>
<tr><td>72dpiの情報を付ける</td><td>オン</td><td>PNGに解像度の情報（pHYsチャンク）を入れます。</td></tr>
</tbody></table></div>
<h2>よくある質問</h2>
<div class="faq">{faq_html}</div>
<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>
<h2>出典</h2>
<p>LINE Creators Market「制作ガイドライン（スタンプ）」（<a href="https://creator.line.me/ja/guideline/sticker/" rel="noopener" target="_blank">creator.line.me/ja/guideline/sticker/</a>）。規格の確認日は{checked}です。同ページには最終改定日の表示とファイル名の規則の記載が見当たらないため、確認日のみを記載しています。ZIP内のファイル名は運営者の慣習で付けたものです。</p>
<h2>注意書き</h2>
<div class="note-box">
<ul>
<li>審査ではこのページで検査する規格以外（スタンプの内容に関する基準など）も見られます。最終確認は公式のガイドラインと、LINEの入力画面で行ってください。</li>
<li>画像はこの端末の中だけで処理し、サーバーへは送信しません。</li>
<li>他人の著作物や、権利を持たない画像は使わないでください。</li>
<li>このページは非公式のツールで、LINE社（LY Corporation）とは関係がありません。「LINE」はLINE社の商標です。</li>
<li>審査に通ることを約束するものではありません。</li>
</ul>
</div>
<h2>関連するツール</h2>
<ul class="cards">{links}</ul>
<script src="core.js"></script>
<script src="app.js"></script>
<noscript><p>このツールの利用にはJavaScriptが必要です。</p></noscript>"""
        pages = {
            "index.html": ctx["page"](site, NAME, DESC, body, "", jsonld=webapp, hub=HUB, full_title=TITLE),
            "core.js": (DATA / "core.js").read_text(encoding="utf-8"),
            "app.js": (DATA / "app.js").read_text(encoding="utf-8"),
        }
        return pages

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": f"LINE Creators Market 制作ガイドライン（スタンプ）の規格（確認日 {_spec_checked()}）",
            "licence": "規格の数値のみ参照・画像は端末内で処理",
            "note": "非公式のツールです。審査に通ることを約束するものではありません。最終確認は公式ガイドラインで行ってください。"}
    desc = {SLUG: (NAME, "LINEスタンプの本体・メイン・タブ画像を規格サイズに整えて検査し、ZIPで保存")}
    return [site], desc
