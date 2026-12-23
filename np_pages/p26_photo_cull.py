"""No.26 ブレた写真・似た写真をまとめて仕分け（/photo-cull/）初版。

目つぶり判定は含まない。ブレ値（ラプラシアン分散）と dHash による
似た写真のグループ化を、端末内の Canvas だけで行う。ZIP は自前実装
（無圧縮）で、外部ライブラリ・CDN は使わない。
"""
import html
import json
import pathlib
import re

DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p26"
SLUG = "photo-cull"
NAME = "ブレた写真・似た写真をまとめて仕分け"
TITLE = "ブレた写真・似た写真をまとめて仕分け｜写真は端末の外へ送りません | くらしデータラボ"
DESC = ("写真を選ぶと、ブレの強さの目安と似た写真のグループを数値つきで並べ、"
        "残す候補を選んでZIPで保存できます。処理はブラウザの中だけで行い、写真は送信しません。")
SHORT = (NAME, "連写や旅行の写真を入れると、ブレの疑いと似た写真のグループを数値つきで並べ、"
               "残す候補を選んでZIP保存できます。写真は端末の外へ送りません。")
HUB = "living"
BASE = "https://kurashidatalab.com"
LINKS = [("image-compress", "画像圧縮"), ("image-diff", "画像の差分比較"),
         ("image-print-size", "画像の印刷サイズ換算"), ("image-upscale", "画像を大きくする"),
         ("color-match", "色の組み合わせ確認")]
FAQ = [
    ("写真はサーバーに送られますか？",
     "送られません。読み込み、縮小、ブレ値と似た写真の計算、ZIPの作成まで、すべてこの端末のブラウザの中で行います。"
     "確かめ方として、ブラウザの開発者ツールのネットワーク欄を開いたまま写真を入れて実行し、通信が増えないことを確認できます。"
     "ページを開いた後であれば、機内モードでも仕分けと保存ができます。"),
    ("ブレの判定が合わないときはどうしますか？",
     "ブレ判定のしきい値を動かしてください。空や壁のように平坦な部分が多い写真は、ピントが合っていてもブレ値が低く出ます。"
     "反対に暗い場所の写真はノイズの影響でブレ値が高く出ることがあります。ブレ値は正誤を決めるものではなく、"
     "似た写真の中でどれが相対的にシャープかを見るための並べ替えの目安として使ってください。"),
    ("目をつぶった写真も見つけられますか？",
     "この初版では目つぶりの判定は含みません。ブレの疑いと似た写真のグループ化だけを行います。"
     "グループ表示で似た写真を並べて見比べると、目をつぶった1枚を目で選びやすくなります。"),
    ("何枚まで扱えますか？",
     "パソコンでは最大300枚、タッチ操作の端末（スマホ・タブレット）では最大100枚、1枚あたり30MBまでです。"
     "上限は、端末のメモリ不足で処理が止まることを避けるための目安です。枚数が多いときはフォルダを分けて実行してください。"),
    ("写真は削除されますか？",
     "削除されません。このページは元のファイルを変更も削除もせず、「残す」に選んだ写真のコピーをZIPで保存するだけです。"
     "不要な写真を消すかどうかは、保存した内容を確認したうえで、ご自身の写真アプリやフォルダで判断してください。"),
]
CSS = """
.tool{margin:1rem 0}.drop{border:2px dashed #888c8c;border-radius:var(--radius);padding:1rem;background:#fafbfb;text-align:center}
.drop.on{border-color:var(--accent);background:#eef7f9}.err{color:#b12704;font-weight:700}
.pc-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:.6rem;margin:.5rem 0}
.pc-card{margin:0;border:1px solid var(--line);border-radius:6px;padding:.4rem;background:#fff;overflow-wrap:anywhere}
.pc-card img{max-width:100%;height:110px;object-fit:contain;display:block;margin:0 auto}
.pc-thumb{border:none;background:none;padding:0;width:100%;cursor:pointer;box-shadow:none}
.pc-ng{opacity:.65}.pc-badge{font-size:.8rem;font-weight:700;border:1px solid;border-radius:999px;padding:0 .5rem}
.pc-blur{color:#8a4b00;border-color:#8a4b00;background:#fff4e5}.pc-rep{color:#0a5c2e;border-color:#0a5c2e;background:#e7f5ec}
.pc-sum{font-weight:700}dialog#viewer{max-width:min(92vw,60rem)}dialog#viewer img{max-width:100%;max-height:75vh}
.settings{display:grid;grid-template-columns:repeat(auto-fit,minmax(15rem,1fr));gap:.4rem 1.2rem;margin:.8rem 0}
.settings label{display:flex;flex-direction:column;gap:.2rem}.settings small{color:var(--sub)}
@media(prefers-color-scheme:dark){.pc-card{background:#1d242c}.drop{background:#1d242c}}
"""


def _e(x):
    return html.escape(str(x), quote=True)


def _body():
    faq = "".join(f"<details><summary>{_e(q)}</summary><p>{_e(a)}</p></details>" for q, a in FAQ)
    links = "".join(f'<li><a href="/{s}/">{_e(n)}</a></li>' for s, n in LINKS)
    return f"""<h1>{NAME}</h1>
<p>運動会や旅行、子どもの連写で増えた写真から、ブレた写真と似た写真をまとめて仕分けるためのページです。写真を選ぶと、1枚ごとにブレの強さの目安（ブレ値）を計算し、構図の似た写真をグループにまとめます。グループの中で最もシャープな1枚には「残す候補」の印が付くので、見比べて残す写真を選ぶ作業が短くなります。</p>
<p><strong>写真はこの端末のブラウザ内だけで処理します。</strong>アップロードは行わず、ファイル名や計算結果も外部へ送信しません。なお、この初版では目つぶりの判定は含みません。対応形式はJPEG・PNG・WebPで、HEICはブラウザによって読めない場合があります（その場合はJPEGに変換してから入れてください）。</p>
<style>{CSS}</style>
<section class="tool" aria-label="写真の仕分け">
<div id="drop" class="drop">
<p><label for="files">写真を選ぶ（パソコン最大300枚、スマホ・タブレット最大100枚、1枚30MBまで）</label></p>
<p><input type="file" id="files" accept="image/jpeg,image/png,image/webp" multiple></p>
<p>ここへドラッグ＆ドロップもできます。</p>
<p id="fileInfo" aria-live="polite"></p>
</div>
<details open><summary>判定の設定</summary>
<div class="settings">
<label>ブレ判定のしきい値（小さいほどブレの疑い。初期値100は仮置きの目安です）
<input type="number" id="blurThreshold" value="100" min="0" max="1000" step="10">
<small>ブレ値がこの値未満の写真を「ブレの疑い」と表示します。</small></label>
<label>似ている写真とみなす差（ビット、0〜32）
<input type="number" id="simThreshold" value="10" min="0" max="32" step="1">
<small>64ビットの指紋（dHash）の違いがこの値以下なら同じグループに入れます。</small></label>
</div></details>
<p><button type="button" id="start">仕分けを始める</button>
<button type="button" id="cancel" hidden>中止</button>
<progress id="prog" value="0" max="1"></progress> <span id="progText" aria-live="polite"></span></p>
<p class="err" id="err" role="alert"></p>
<div id="r" aria-live="polite"></div>
<div id="saveBox" hidden>
<h2>選んだ写真を保存</h2>
<p id="saveInfo"></p>
<p><button type="button" id="saveZip">ZIPで保存</button>
<button type="button" id="saveShare">共有シートで保存</button></p>
<p>ZIPは圧縮せずにまとめる方式のため、ファイルの大きさは元の合計とほぼ同じです。共有シートが使える端末では、写真アプリへの保存も選べます。</p>
</div>
</section>
<dialog id="viewer" aria-label="写真の拡大表示">
<p id="viewerCap"></p><img id="viewerImg" alt="選択した写真の拡大表示">
<p><button type="button" id="viewerClose">閉じる</button>（左右の矢印キーで前後の写真へ移動できます）</p>
</dialog>
<h2>使い方</h2>
<p>手順は4つです。まず写真を選ぶか、枠の中へドラッグ＆ドロップします。次に「仕分けを始める」を押すと、1枚ずつ読み込んでブレ値と似た写真の指紋を計算します。終わると「グループ」「ブレ順」「すべて」の3つの見方で結果が並ぶので、サムネイルを押して拡大しながら「残す」のチェックを調整します。最後に、選んだ写真をZIPまたは共有シートで保存します。処理の途中で中止した場合は、終わった分までの結果を表示します。</p>
<p>初期状態のチェックは、似た写真のグループごとに最もシャープな1枚（ブレの疑いがある場合は付けません）と、グループに入らなかった単独の写真のうちブレの疑いがないものに付きます。「ブレの疑いをすべて外す」「各グループの候補だけ残す」の一括ボタンも用意しています。</p>
<h2>判定の仕組みと前提</h2>
<p>ブレ値は、写真を長辺512pxに縮小して白黒に直し、各画素について上下左右の画素との差（ラプラシアン）を求め、そのばらつき（分散）を計算したものです。輪郭がはっきりした写真ほど値が大きく、ぼやけた写真ほど小さくなります。しきい値の初期値100は一般的な目安を借りた仮置きで、写真の内容によって合う値は変わります。背景がなだらかな写真（空、壁、肌のアップ）はピントが合っていても低い値になり、暗所の写真はノイズで高くなることがあります。</p>
<p>似た写真の判定には dHash という方法を使います。写真を9×8の小さな白黒画像に縮小し、隣り合う画素の明るさの大小を64個のビットに直して「指紋」にします。2枚の指紋のうち異なるビットの数（ハミング距離）が設定値以下なら、似た写真として同じグループに入れます。グループ化はブレ値の大きい順に行い、グループの代表（最初の1枚）と比べる方式です。同じ構図でも人物の位置が少し違うと距離が開くことがあり、反対に別の写真でも明るさの並びが似ていれば近くなることがあります。うまく分かれないときは、差の設定値を前後させて実行し直してください。</p>
<h2>具体例</h2>
<p>例として、連写した12枚を入れた場合を考えます（数値は説明のための例示です）。似た構図の写真が3つのグループに分かれ、そのうち2枚にブレの疑いが付いたとします。グループ表示では各グループの最もシャープな1枚に「残す候補」が付くため、候補同士と単独の写真だけを見比べれば、残す写真を決められます。</p>
<p>夜景のように暗い写真が多い場合は、ノイズの影響でブレ値全体が高く出て、ブレの疑いが付かないことがあります。そのときは「ブレ順」表示で値の小さい順に並べ、相対的に低いものから確認する方法が向いています。しきい値を上げて実行し直す方法もあります。</p>
<h2>よくある質問</h2>
{faq}
<h2>出典と前提</h2>
<p>ブレの目安に使うラプラシアンの分散と、似た画像の指紋に使う dHash は、いずれも画像処理で広く知られた考え方を自前で実装したものです。外部のライブラリやモデルは使っていません。判定はあくまで目安であり、大切な写真を消すかどうかの判断は、拡大表示で内容を確認したうえでご自身で行ってください。顔の判定や個人の識別は行いません。</p>
<h2>あわせて使うツール</h2>
<ul>{links}</ul>
<script src="lib.js"></script>
<script src="app.js"></script>"""


def register(ctx):
    def build(site):
        body = _body()
        faq_ld = {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
        webapp = {"@type": "WebApplication", "name": NAME, "url": f"{BASE}/{SLUG}/",
                  "applicationCategory": "MultimediaApplication",
                  "operatingSystem": "Any (Web browser)", "inLanguage": "ja",
                  "description": DESC, "isAccessibleForFree": True,
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        h = ctx["page"](site, NAME, DESC, body, "", hub=HUB, full_title=TITLE)
        m = re.search(r'<script type="application/ld\+json">(.*?)</script>', h, re.S)
        ld = json.loads(m.group(1))
        ld["@graph"] += [webapp, faq_ld]
        h = h[:m.start()] + '<script type="application/ld+json">' + \
            json.dumps(ld, ensure_ascii=False) + "</script>" + h[m.end():]
        return {"index.html": h,
                "lib.js": (DATA / "lib.js").read_text(encoding="utf-8"),
                "app.js": (DATA / "app.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "自前の計算ロジック（ラプラシアン分散とdHash）。外部ライブラリなし",
            "licence": "前提条件をページ内に表示",
            "note": "写真は端末の外へ送信しません。判定は目安です。目つぶり判定は初版に含みません。"}
    return [site], {SLUG: SHORT}
