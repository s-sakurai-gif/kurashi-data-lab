"""新規ページ No.2 PDFの黒塗り（墨消し）を端末内で・検査つき（/pdf-redact-local/）。

選んだPDFは、ブラウザ内でだけ処理する。ライブラリ（pdf.js・pdf-lib）は自サイトから配信する。
本体のスクリプトは np_data/p02/ の core.js（純粋な関数）と app.js（画面）。
"""
import json
import pathlib
import re

DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p02"
SLUG = "pdf-redact-local"
NAME = "PDFの黒塗り（墨消し）を端末内で・検査つき"
TITLE = "PDFの黒塗り（墨消し）を端末内で｜文字が残っていないか検査つき | くらしデータラボ"
DESC = ("PDFの個人情報を四角で選んで、黒塗りしたページを画像に置き換えて保存。"
        "黒塗りの下に文字情報が残っていないかを自動で検査します。選んだPDFを送信する処理はありません。")
PDFJS_VER = "6.5.438"
PDFLIB_VER = "1.17.1"

# 仕様書の共通CSPに、動かすために必要な3点だけを足している:
# 'wasm-unsafe-eval'（pdf.js の画像デコーダ）、connect-src の cdn.jsdelivr.net（文字コード表・標準フォント・wasm を
# 版固定で読む）、font-src（PDF内のフォント・標準フォントの表示）。
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval' https://www.googletagmanager.com; "
       "connect-src 'self' https://cdn.jsdelivr.net https://www.googletagmanager.com "
       "https://*.google-analytics.com https://*.analytics.google.com; "
       "img-src 'self' data: blob: https:; worker-src 'self' blob:; "
       "style-src 'self' 'unsafe-inline'; font-src 'self' data: blob: https://cdn.jsdelivr.net")

CSS = r"""
.t-note{background:#fff4e5;border:1px solid #f3a847;border-radius:8px;padding:.7rem .9rem;margin:.8rem 0;font-size:.95rem}
.t-step{margin:1.2rem 0}
.t-drop{display:block;width:100%;min-height:84px;border:2px dashed #888c8c;border-radius:10px;padding:1.1rem;text-align:center;background:#fafafa;box-shadow:none;white-space:normal}
.t-drop.over{border-color:var(--accent);background:#eaf6f8}
.t-lim{color:var(--sub);font-size:.9rem;margin:.4rem 0 0}
#r-fileinfo{font-weight:700;margin:.6rem 0 0;overflow-wrap:anywhere}
.t-err{background:#fdecea;color:#a12622;border:1px solid #e0a09b;border-radius:8px;padding:.7rem .9rem;margin:.8rem 0;font-weight:700}
.t-tools{display:flex;flex-wrap:wrap;gap:.45rem;align-items:center;margin:.5rem 0}
.t-tools button,.t-tools select{min-height:44px;padding:.4rem .9rem;font-size:.92rem}
.t-tools button[aria-pressed=true]{background:#232f3e;color:#fff;border-color:#232f3e}
.t-tools input{width:auto}
.t-row{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center;margin:.5rem 0}
.t-row input[type=text]{flex:1 1 14rem;min-width:0}
.t-layout{display:grid;grid-template-columns:116px minmax(0,1fr);gap:.7rem;align-items:start}
#r-thumbs{list-style:none;margin:0;padding:0;max-height:70vh;overflow-y:auto;display:grid;gap:.5rem}
#r-thumbs li{margin:0}
.t-thumb{position:relative;display:block;padding:2px;min-width:0;min-height:0;width:104px;border-radius:6px;background:#fff;border:2px solid var(--line);box-shadow:none;line-height:0}
.t-thumb.on{border-color:var(--accent)}
.t-thumb canvas{width:96px;height:auto;display:block;background:#fff}
.t-tno{position:absolute;left:4px;bottom:4px;background:rgba(35,47,62,.85);color:#fff;font-size:.72rem;line-height:1;padding:2px 5px;border-radius:3px}
.t-badge{position:absolute;right:4px;top:4px;background:#b12704;color:#fff;font-size:.72rem;line-height:1;padding:3px 6px;border-radius:999px}
#r-viewwrap{overflow:auto;max-height:72vh;border:1px solid var(--line);background:#d5d9d9;touch-action:pan-x pan-y;min-width:0}
#r-stage{position:relative;margin:0 auto;line-height:0}
#r-view{display:block;background:#fff}
#r-boxes{position:absolute;left:0;top:0;right:0;bottom:0;touch-action:none;cursor:crosshair;user-select:none;-webkit-user-select:none}
#r-stage.t-moving #r-boxes{pointer-events:none}
.t-box{position:absolute;background:rgba(0,0,0,.6);outline:2px solid #c7511f;pointer-events:none}
.t-box.sel{outline:3px dashed #1a73e8}
.t-rub{position:absolute;border:2px dashed #c7511f;background:rgba(199,81,31,.15);pointer-events:none}
#r-pageinfo{font-size:.9rem;color:var(--sub);margin:.3rem 0}
.t-run{font-size:1.1rem;font-weight:700;padding:.7rem 2rem}
#r-progress{width:100%;max-width:30rem}
.t-results{list-style:none;padding:0;margin:.6rem 0}
.t-res{display:flex;gap:.55rem;align-items:flex-start;margin:.35rem 0;overflow-wrap:anywhere}
.t-mark{flex:0 0 1.4rem;font-weight:700}
.t-res.ok .t-mark{color:#067d3c}
.t-res.ng .t-mark,.t-res.ng{color:#a12622}
.t-res.skip .t-mark{color:var(--sub)}
.t-verdict{font-weight:700;margin:.6rem 0}
.t-verdict.ng{color:#a12622}
.t-pfig{margin:.6rem 0;max-width:100%;overflow:auto}
.t-pfig canvas{max-width:none;border:1px solid var(--line);display:block}
.t-pfig figcaption{font-size:.85rem;color:var(--sub)}
#r-save[disabled]{opacity:.45;cursor:not-allowed}
.t-small{font-size:.9rem;color:var(--sub)}
.t-pad{width:6rem}
.t-faq h3{margin-top:1.1rem}
@media(max-width:640px){
.t-layout{grid-template-columns:minmax(0,1fr)}
#r-thumbs{display:flex;max-height:none;overflow-x:auto;overflow-y:hidden;padding-bottom:.4rem}
#r-thumbs li{flex:0 0 auto}
.t-row input[type=text]{width:auto}
.t-tools select{width:auto}
}
"""


def _faq():
    return [
        ("黒い四角を重ねるだけではなぜだめですか。",
         "PDFでは、黒い四角は元の文字の上に別のものとして描かれるだけで、下の文字のデータは消えません。"
         "そのため、文字を選んでコピーしたり、検索したり、別のソフトで開いたりすると、黒塗りの下の文字が読み取れてしまうことがあります。"
         "このページでは、対象のページを画像に置き換えて黒を焼き込むので、そのページの文字データは出力に含まれなくなります。"),
        ("文字が消えたかどうかは、どう確かめればよいですか。",
         "このページは、保存の前に出力したPDFを読み直し、黒塗りしたページに文字情報が残っていないか、黒塗りの範囲が黒いか、"
         "入力した語句が出力のどこにも見つからないかなどを自動で調べます。"
         "あわせて、保存したPDFを別のPDFリーダーで開き、全体を選択してコピーし、メモ帳などに貼って確かめる方法もあります。"
         "画像として見えている情報は自動の検査では調べられないため、出力のプレビューを拡大して目でも確かめてください。"),
        ("画像にすると、何が変わりますか。",
         "黒塗りしたページは、文字の選択・検索・コピーができなくなります。ファイルの容量は、解像度とページ数によって増えます。"
         "画質は選んだ解像度（150・200・300dpi）によります。元のしおり（アウトライン）とページ内リンクは、"
         "出力のPDF全体で失われます。"),
        ("スキャンしたPDFでも使えますか。",
         "使えます。スキャンしたPDFは、もともとページが画像なので、画像にしたことによる変化は小さくなります。"
         "ただし、文字として取り出せる情報がないため、「文字を探して自動で選ぶ」は使えません。四角を手で選んでください。"),
        ("提出先から書式（PDF/Aなど）を指定されている場合はどうなりますか。",
         "このページで作るPDFが、PDF/Aなどの書式に適合しているかどうかは保証できません。"
         "行政手続・裁判所・開示請求など、提出先の書式や保存の要件がある場合は、提出先にご確認ください。"),
    ]


def _ld_extra(faq):
    return {
        "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq],
    }


def _body(faq, esc):
    faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in faq)
    return f"""<h1>{esc(NAME)}</h1>
<p>住民票・源泉徴収票・請求書・契約書などを第三者へ渡す前に、氏名・住所・口座番号などを消したいときのためのページです。
消したい範囲を四角で選ぶか、語句を入れて探すと、そのページを画像に置き換えて黒を焼き込んだ新しいPDFを作ります。
作ったあとに、黒塗りしたページに文字情報が残っていないかなどを自動で検査します。選んだPDFの内容は、このページのプログラムがブラウザの中でだけ処理します。ファイルを送信する処理はありません。</p>
<noscript><p class="t-err">このページの利用にはJavaScriptが必要です。ブラウザの設定で有効にしてください。</p></noscript>
<div class="t-note">黒塗りしたページは画像になります（文字の選択・検索はできなくなり、容量が増えます）。保存前に、検査結果と出力のプレビューをご確認ください。</div>
<div id="r-js-only" hidden>
<p id="r-err" class="t-err" role="alert" hidden></p>
<section class="t-step" aria-labelledby="r-h1">
<h2 id="r-h1">手順1　PDFを選ぶ</h2>
<button type="button" id="r-drop" class="t-drop">ここにPDFをドロップするか、クリックして選びます</button>
<p><button type="button" id="r-pick">PDFを選ぶ</button></p>
<p class="t-lim">50MBまで・200ページまで</p>
<input type="file" id="r-file" accept="application/pdf,.pdf" hidden>
<p id="r-fileinfo" hidden></p>
</section>
<section class="t-step" id="r-step2" aria-labelledby="r-h2" hidden>
<h2 id="r-h2">手順2　消したい範囲を選ぶ</h2>
<div class="t-tools" role="group" aria-label="操作の切り替え">
<button type="button" id="r-mode-select" aria-pressed="true">範囲を選ぶ</button>
<button type="button" id="r-mode-move" aria-pressed="false">移動・拡大</button>
<button type="button" id="r-undo">元に戻す</button>
<button type="button" id="r-delsel">選んだ範囲を削除</button>
<button type="button" id="r-applyall">このページの全範囲を他のページにも同じ位置で適用</button>
</div>
<div class="t-tools">
<label for="r-zoom">拡大率</label>
<button type="button" id="r-zoomout" aria-label="縮小">−</button>
<select id="r-zoom"><option value="fit" selected>ページ幅に合わせる</option><option value="0.5">50%</option><option value="0.75">75%</option><option value="1">100%</option><option value="1.5">150%</option><option value="2">200%</option><option value="3">300%</option></select>
<button type="button" id="r-zoomin" aria-label="拡大">＋</button>
</div>
<p class="t-small">四角は、黒塗りしたい場所を指やマウスでなぞって選びます。スマホで画面を動かしたいときは「移動・拡大」に切り替えます。選んだ四角をタップすると選択でき、「選んだ範囲を削除」で消せます。</p>
<div class="t-row">
<label for="r-find">文字を探して自動で選ぶ</label>
<input type="text" id="r-find" placeholder="例: 氏名、口座番号（カンマで複数）" autocomplete="off">
<button type="button" id="r-findbtn">探して選ぶ</button>
</div>
<p id="r-findmsg" class="t-small" aria-live="polite"></p>
<div class="t-row">
<label for="r-pad">余白（pt）</label>
<input type="number" id="r-pad" value="2" min="0" max="20" step="1" inputmode="numeric" class="t-pad">
<span class="t-small">選んだ四角を外側へ広げる量です（0〜20）。</span>
</div>
<p id="r-pageinfo" aria-live="polite"></p>
<div class="t-layout">
<ul id="r-thumbs"></ul>
<div id="r-viewwrap"><div id="r-stage"><canvas id="r-view" role="img" aria-label="選択中のページ"></canvas><div id="r-boxes"></div></div></div>
</div>
</section>
<section class="t-step" id="r-step3" aria-labelledby="r-h3" hidden>
<h2 id="r-h3">手順3　保存の設定</h2>
<div class="t-row">
<label for="r-dpi">解像度（dpi）</label>
<select id="r-dpi"><option value="150">150</option><option value="200" selected>200</option><option value="300">300</option></select>
<span class="t-small">大きなページは自動で下げます。</span>
</div>
<div class="t-row">
<label for="r-fmt">画像形式</label>
<select id="r-fmt"><option value="jpg" selected>JPEG（小さい）</option><option value="png">PNG（くっきり）</option></select>
</div>
<p><label><input type="checkbox" id="r-allraster"> 黒塗りしないページも画像にする</label><br>
<span class="t-small">他のページにも、画面に出ていない情報があるかもしれない場合にONにします。</span></p>
<div class="t-row">
<label for="r-out">出力ファイル名</label>
<input type="text" id="r-out" autocomplete="off">
</div>
<p><button type="button" id="r-run" class="t-run">黒塗りして検査する</button> <button type="button" id="r-cancel" hidden>中止</button></p>
<p><progress id="r-progress" value="0" max="1" hidden></progress> <span id="r-progtext" class="t-small" aria-live="polite" hidden></span></p>
</section>
<section class="t-step" id="r-step4" aria-labelledby="r-h4" hidden>
<h2 id="r-h4">手順4　検査結果と保存</h2>
<div class="t-row">
<label for="r-verify">確認したい語句（カンマで複数）</label>
<input type="text" id="r-verify" placeholder="例: 山田太郎、1234567890" autocomplete="off">
<button type="button" id="r-reverify" hidden>この語句で検査し直す</button>
</div>
<p class="t-small">ここに入れた語句と、手順2で探した語句が、出力のどこにも残っていないかを検査します。</p>
<ul id="r-results" class="t-results" aria-live="polite"></ul>
<p id="r-verdict" class="t-verdict"></p>
<p id="r-resultnote" class="t-small" hidden>この検査は、取り出せる文字情報と黒塗り範囲の色を調べるものです。画像として見えている情報（黒塗りの範囲が足りず一部の文字が見えている場合など）は調べられません。出力プレビューを拡大して目で確かめてください。</p>
<p><button type="button" id="r-save" disabled>保存する</button></p>
<p id="r-savemsg" class="t-small" aria-live="polite"></p>
<div id="r-preview-wrap" hidden><h3>出力PDFのプレビュー（黒塗りしたページ）</h3><div id="r-preview"></div></div>
<p class="t-small">ブラウザのタブを閉じる、または更新すると、選んだ内容は消えます（ファイルも範囲も、このブラウザには保存しません）。</p>
</section>
</div>
<h2>使い方</h2>
<ol>
<li>「PDFを選ぶ」でファイルを開きます（またはドロップします）。パスワード付きのPDFは開けません。</li>
<li>ページ一覧から表示するページを選び、黒塗りしたい場所を指やマウスでなぞって四角を作ります。「文字を探して自動で選ぶ」に氏名や口座番号を入れると、その語句を含む文字のかたまり全体を選びます。見つからないとき（スキャンしたPDFなど）は、手で選んでください。</li>
<li>解像度・画像形式・出力ファイル名を確かめ、「黒塗りして検査する」を押します。</li>
<li>検査結果を見て、✖が無ければ「保存する」が押せるようになります。保存の前に、出力プレビューを拡大して目でも確かめてください。</li>
</ol>
<p>スマホでは、「範囲を選ぶ」の間は指でなぞると四角ができ、画面は動きません。画面を動かしたり拡大したりしたいときは「移動・拡大」に切り替え、拡大率の「＋」「−」で大きさを変えます。</p>
<p>ファイルを選んで画面が出たあとは、ネットワークを切っても黒塗りと検査は動きます（機内モードでも確かめられます）。ブラウザの開発者ツールのNetworkタブを開いたままファイルを選ぶと、選んだPDFの内容が送られる通信が無いことを確かめられます。ただし、PDFの中で使われている文字コード表や標準フォントが必要なときだけ、配布元（cdn.jsdelivr.net）から固定した版のデータを読み込むことがあります。これはPDFの内容を送る通信ではありません。</p>
<h2>仕組みと前提</h2>
<p>PDFに黒い四角を重ねただけでは、元の文字のデータは消えず、四角の下に残ります。四角は上から描かれる別の図形にすぎないためです。そこでこのページは、黒塗りを入れるページを画像として描き直し、選んだ範囲を黒で塗りつぶしてから、新しいPDFに画像として入れ直します。画像になったページには、元の文字データがありません。</p>
<p>代わりに、次のことが変わります。黒塗りしたページは文字の選択・検索・コピーができなくなり、容量が増えます。元のしおり（アウトライン）とページ内リンクは、黒塗りしないページも含めて出力のPDF全体で失われます。文書情報（タイトル・作成者など）は新しい文書では空になります。</p>
<p>検査は、出力のPDFを読み直して行います。</p>
<ul>
<li>検査A: 黒塗りしたページに、文字として取り出せる情報が残っていないか。</li>
<li>検査B: 選んだ範囲（各辺2px内側）が黒になっているか。JPEGの場合は、にじみを見込んで少しの濃淡を許します。</li>
<li>検査C: 探した語句・確認したい語句が、出力の全ページの文字と文書情報に見つからないか。語句を指定しなければ省略します。</li>
<li>検査D: 文書情報とXMPが空か。</li>
<li>検査E: 添付ファイル・フォーム・JavaScript・しおりが無いか。黒塗りしないページの注釈（リンクやコメント）は残ることがあり、件数を表示します。「黒塗りしないページも画像にする」をONにすると、すべてのページが画像になります。</li>
</ul>
<p>いずれの検査も、画像として写っている情報の見落としは調べられません。範囲が足りずに文字の一部が見えている、といった場合は、目で確かめる必要があります。</p>
<h2>使用例</h2>
<h3>例1　源泉徴収票の氏名・住所・マイナンバー欄を黒塗りする</h3>
<p>PDFを開き、該当のページで氏名・住所・個人番号の欄を四角で選びます。余白は初期の2ptのままで始め、文字が少しはみ出して見える場合は余白を広げます。「確認したい語句」に、氏名と個人番号の数字を入れてから「黒塗りして検査する」を押すと、出力のどこにもその語句が残っていないかまで検査されます。✖が無いことと、プレビューで欄が隠れていることを確かめて保存します。</p>
<h3>例2　請求書の振込先口座だけを、文字を探して黒塗りする</h3>
<p>「文字を探して自動で選ぶ」に口座番号を入れて「探して選ぶ」を押すと、その番号を含む文字のかたまり全体が選ばれます。口座名義も消したいときは、カンマで区切って並べます。見つからない場合は、スキャンしたPDFであるか、表記が違うか（全角・半角は区別せずに探します）を確かめ、それでも見つからなければ手で四角を選びます。</p>
<h2>よくある質問</h2>
<div class="t-faq">{faq_html}</div>
<h2>出典とライセンス</h2>
<p>このページは、PDFの表示と解析にpdf.js（Mozilla、Apache-2.0、版 {PDFJS_VER}）、PDFの組み立てにpdf-lib（MIT、版 {PDFLIB_VER}）を使っています。いずれも自サイトから配信し、ライセンス文は <a href="vendor/pdfjs-{PDFJS_VER}/LICENSE.txt">pdf.js</a> と <a href="vendor/pdf-lib-{PDFLIB_VER}/LICENSE.txt">pdf-lib</a> に同梱しています。</p>
<h2>注意書き</h2>
<p>このページは、完全な消去を保証するものではありません。提出先の書式・保存の要件（行政手続・裁判所・開示請求など）は、提出先にご確認ください。他人の個人情報を含む書類は、取り扱いの権限がある範囲でお使いください。検査は取り出せる文字情報と黒塗り範囲の色を調べるもので、画像として見える情報は目視でご確認ください。元のファイルの保管・削除は利用者の責任で行ってください。</p>
<h2>ほかのPDF・書類ツール</h2>
<ul>
<li><a href="/pdf-merge-split/">PDFの結合・分割（ページ範囲の指定）</a></li>
<li><a href="/pdf-table-to-sheet/">PDFの表をシートへ（コピーした文字を列に分ける）</a></li>
<li><a href="/mitsumori-pdf/">見積書作成（税率別の消費税を計算してPDF保存）</a></li>
<li><a href="/password-gen/">パスワード・ユーザー名生成</a></li>
<li><a href="/citation-check/">AI回答の出典点検</a></li>
<li><a href="/csv-mojibake-fix/">CSVの文字化け直し</a></li>
<li><a href="/category/work-office/">資料・会議・業務の一覧</a></li>
</ul>
"""


def register(ctx):
    esc = ctx["esc"]
    faq = _faq()

    def build(site):
        body = (_body(faq, esc)
                + '<script src="core.js"></script><script src="app.js"></script>')
        webapp = {
            "@type": "WebApplication", "name": NAME, "url": f"https://kurashidatalab.com/{SLUG}/",
            "description": DESC, "applicationCategory": "UtilitiesApplication",
            "operatingSystem": "Any (modern browser)", "inLanguage": "ja",
            "offers": {"@type": "Offer", "price": 0, "priceCurrency": "JPY"},
            "isAccessibleForFree": True,
        }
        h = ctx["page"](site, TITLE, DESC, body, "", jsonld=webapp, hub="work-office", full_title=TITLE)
        # FAQPage を @graph に足す（page() は構造化データを1件しか受けないため）
        def add_faq(m):
            d = json.loads(m.group(1))
            d["@graph"].append(_ld_extra(faq))
            return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>"
        h = re.sub(r'<script type="application/ld\+json">(.*?)</script>', add_faq, h, count=1, flags=re.S)
        # ツール固有のCSS（.t- 接頭辞）を <head> の <style> の末尾へ足す
        css = re.sub(r"\s*\n\s*", "", CSS.strip())
        h = h.replace("</style></head>", css + "</style></head>", 1)
        # 通信の許可先を絞る（<head> の先頭に置く）
        h = h.replace('<meta charset="utf-8">',
                      '<meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="'
                      + esc(CSP) + '">', 1)
        pages = {"index.html": h,
                 "core.js": (DATA / "core.js").read_text(encoding="utf-8"),
                 "app.js": (DATA / "app.js").read_text(encoding="utf-8")}
        v = DATA / "vendor"
        pages[f"vendor/pdfjs-{PDFJS_VER}/pdf.min.js"] = (v / "pdf.min.js").read_text(encoding="utf-8")
        pages[f"vendor/pdfjs-{PDFJS_VER}/pdf.worker.min.js"] = (v / "pdf.worker.min.js").read_text(encoding="utf-8")
        pages[f"vendor/pdfjs-{PDFJS_VER}/LICENSE.txt"] = (v / "LICENSE-pdfjs.txt").read_text(encoding="utf-8")
        pages[f"vendor/pdf-lib-{PDFLIB_VER}/pdf-lib.min.js"] = (v / "pdf-lib.min.js").read_text(encoding="utf-8")
        pages[f"vendor/pdf-lib-{PDFLIB_VER}/LICENSE.txt"] = (v / "LICENSE-pdf-lib.txt").read_text(encoding="utf-8")
        return pages

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "pdf.js 6.5.438（Mozilla・Apache-2.0）、pdf-lib 1.17.1（MIT）",
            "licence": "ライブラリのライセンス文は同梱",
            "note": "完全な消去を保証するものではありません。提出先の書式・要件は提出先にご確認ください。"
                    "選んだPDFを送信する処理はありません。"}
    desc = {SLUG: (NAME, "PDFの個人情報を四角で選んで黒塗りし、文字が残っていないか検査して保存。ファイルは端末内で処理")}
    return [site], desc
