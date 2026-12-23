"""No.46 サブスク棚卸し 年額・解約候補（/subscription-audit-ics/）。

計算と .ics 生成は np_data/p46/core.js、画面は app.js。入力は端末内だけで処理する。
"""
import html
import json
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p46"
SLUG = "subscription-audit-ics"
NAME = "サブスク棚卸し 年額・解約候補"
TITLE = "サブスク棚卸し｜年間総額と解約期限をカレンダーに | くらしデータラボ"
DESC = ("契約中のサブスクの金額・更新日・使う頻度を入れると、年間の合計と1回あたりの費用を計算し、"
        "見直し候補の順に並べます。無料体験の終了日はカレンダー用ファイルで書き出せます。入力は送信しません。")
HUB = "living"
BASE = "https://kurashidatalab.com"
RFC_URL = "https://www.rfc-editor.org/rfc/rfc5545"
OBTAINED = "2026-12-24"

LINKS = [
    ("commuter-pass", "定期代と回数券の損益分岐", "定期券が得になる回数を計算"),
    ("wage-convert", "時給・月給・年収の換算", "給与の単位を相互に換算"),
    ("tax-discount", "税込・税抜・割引の計算", "消費税と割引後の価格を計算"),
    ("holiday-calc", "祝日・営業日計算", "祝日一覧と営業日数の計算"),
]

FAQ = [
    ("年額と月額、どちらが得ですか？",
     "年額プランの価格を月額で割った値が損益分岐の月数です。例えば月額1,490円・年額14,900円なら10.0か月で、"
     "10か月以上続けるなら年額が同じか安くなります。途中解約の返金や縛りの条件は各サービスの規約によります。"),
    ("無料体験はいつまでに解約すればいいですか？",
     "終了日の当日では間に合わず、前日までの手続きが必要なサービスもあります。終了日と締め切りの時刻はサービスごとに違います。"
     "このツールは日付で知らせるだけなので、手続きの期限は各サービスの案内で確認してください。"),
    ("入力したサブスクの情報はどこかに送られますか？",
     "送りません。計算はこの端末のブラウザの中だけで行います。保存も、チェックを入れたときだけこの端末の中に保存します。"
     "ブラウザの開発者ツールのネットワーク表示でも、入力値を含む通信が出ないことを確かめられます。"),
    (".ics がスマホのカレンダーに入りません。",
     "端末によっては、ダウンロード後にファイルを開く操作が必要です。入らない場合は「.ics の中身を表示」から文字をコピーして、"
     "カレンダーに手で登録する方法もあります。共有メニューに対応した端末では、そのボタンも表示されます。"),
    ("「1回あたり」は何の回数で計算しますか？",
     "自分で決めた「使った1回」の数え方で構いません。動画は視聴した本数、音楽は聴いた日数など、目安で十分です。"
     "空欄にすると未入力として扱い、0回にすると「使っていない」として先頭に並びます。"),
]

CSS = r"""
.sa-row{border:1px solid var(--line);border-radius:var(--radius);margin:.8rem 0;padding:.6rem .9rem .9rem}
.sa-row legend{font-weight:700;padding:0 .4rem}
.sa-field{margin:.5rem 0}
.sa-field label{display:block;margin:.1rem 0}
.sa-field input,.sa-field select{min-height:44px;max-width:100%}
.sa-err{color:#b12704;font-size:.9rem;margin:.15rem 0 0;font-weight:600}
.sa-err:empty{display:none}
.sa-btns{display:flex;flex-wrap:wrap;gap:.6rem;margin:.8rem 0}
.sa-btns button,.sa-del{min-height:44px}
.sa-summary{font-weight:700;font-size:1.05rem}
.sa-note{color:var(--sub);font-size:.92rem}
#sa-alert{color:#b12704;font-weight:700}
#sa-alert:empty{display:none}
.sa-settings label{display:block;margin:.4rem 0}
.sa-settings input[type=number]{min-height:44px}
#sa-ics-text{width:100%;min-height:10rem}
@media (max-width:640px){.sa-field input,.sa-field select{width:100%}}
"""


def _e(x):
    return html.escape(str(x), quote=True)


def register(ctx):
    def build(site):
        faq_html = "".join(f"<h3>{_e(q)}</h3><p>{_e(a)}</p>" for q, a in FAQ)
        faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
        webapp = {"@type": "WebApplication", "name": NAME, "url": f"{BASE}/{SLUG}/",
                  "applicationCategory": "FinanceApplication",
                  "operatingSystem": "Any (web browser)", "inLanguage": "ja",
                  "description": DESC, "browserRequirements": "JavaScript が必要",
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        links = "".join(
            f'<li><a href="/{s}/"><strong>{_e(n)}</strong><span>{_e(d)}</span></a></li>'
            for s, n, d in LINKS)
        body = f"""<h1>サブスク棚卸し（年間総額・1回あたり・解約期限のカレンダー）</h1>
<p>契約中のサブスク（定額サービス）を書き出すと、年間の合計と1回あたりの費用を計算し、見直し候補の順に並べます。無料体験の終了日や更新日は、カレンダー用ファイル（.ics）で書き出して、解約の忘れを防げます。入力した内容はこの端末のブラウザの中だけで計算します。保存はチェックを入れたときだけです。銀行連携や口座情報の登録は不要です。</p>
<style>{CSS}</style>
<p id="sa-alert" role="alert"></p>
<div id="subs"></div>
<div class="sa-btns">
<button type="button" id="sa-add">行を追加</button>
<button type="button" id="sa-sample">サンプルを入れる</button>
<button type="button" id="sa-clear">全部消す</button>
<span id="sa-limit" class="sa-note"></span>
</div>
<div class="sa-settings">
<label for="sa-threshold">1回あたりがこの金額以上なら「見直し候補」に表示（円／回）</label>
<input id="sa-threshold" type="number" min="0" max="100000" step="1" value="1000">
<fieldset><legend>カレンダーの通知（複数選べます）</legend>
<label><input type="checkbox" id="sa-alarm-day0"> 当日9時</label>
<label><input type="checkbox" id="sa-alarm-day1" checked> 前日9時</label>
<label><input type="checkbox" id="sa-alarm-day3"> 3日前の9時</label>
<label><input type="checkbox" id="sa-alarm-day7"> 7日前の9時</label>
</fieldset>
</div>
<div id="r" aria-live="polite"></div>
<h2>書き出し</h2>
<div class="sa-btns">
<button type="button" id="sa-ics">カレンダー用ファイル（.ics）をダウンロード</button>
<button type="button" id="sa-share" hidden>共有メニューで開く</button>
<button type="button" id="sa-ics-show">.ics の中身を表示</button>
<button type="button" id="sa-csv">CSVで保存</button>
<button type="button" id="sa-json">JSONで保存</button>
</div>
<p id="sa-ics-note" class="sa-note"></p>
<div id="sa-ics-wrap" hidden>
<label for="sa-ics-text">.ics の中身（コピーして手で登録できます）</label>
<textarea id="sa-ics-text" readonly></textarea>
<button type="button" id="sa-ics-copy">コピー</button>
</div>
<div class="sa-settings">
<label for="sa-json-file">JSONを読み込む</label>
<input id="sa-json-file" type="file" accept=".json,application/json">
<label><input type="checkbox" id="sa-save"> この端末に保存する（チェックを外すと保存済みデータを消します）</label>
<button type="button" id="sa-save-delete">保存したデータを削除</button>
<p id="sa-save-note" class="sa-note"></p>
</div>
<h2>使い方</h2>
<p>手順は4つです。まず「行を追加」で契約の数だけ行を作ります（最大100行）。次に、名前・金額・支払い周期・使った回数の目安を入れます。無料体験中のものはチェックを入れて終了日を、更新日の通知が欲しいものは次の更新日を入れます。結果は入力のたびに更新され、年間の合計と、見直し候補の順番が表示されます。最後に、無料体験の終了日や更新日がある場合は「カレンダー用ファイル（.ics）をダウンロード」で書き出し、カレンダーアプリに取り込んでください。金額は税込の請求額を入れてください。外貨の契約は、円に直した金額を入れてください。</p>
<h2>式と前提</h2>
<p>年間は「金額 × 12 ÷ 周期の月数」です。周期は1・3・6・12か月のいずれかなので、年間は割り切れて整数になります。月あたりは年間を12で割り、表示のときに四捨五入します。合計の月あたりは、年間の合計を12で割って1回だけ丸めます（行ごとに丸めた値を足すと、丸めが積み上がるためです）。1回あたりは「年間 ÷（12 × 月の利用回数）」で、表示は四捨五入です。利用回数が空欄なら未入力、0なら「使っていない」として区別します。並び順は、使っていない行（年間の大きい順）、次に1回あたりの大きい順、最後に未入力の行です。1回あたりが設定した金額以上の行と、使っていない行に「候補」と表示しますが、これは並べ替えの印にすぎず、解約をすすめるものではありません。年額プランとの比較では、月払いの行だけ損益分岐を出します。年額を月額で割って切り上げた月数が「その月数以上続けるなら年額が同じか安い」境目です。途中解約の返金・日割り・年額の縛りは各サービスの規約によります。</p>
<h2>具体例</h2>
<h3>例1: 4件の合計</h3>
<p>月払い1,490円（月4回使用）、年払い12,980円（月2回）、3か月ごと2,970円、6か月ごと5,400円の4件では、年間は順に17,880円、12,980円、11,880円、10,800円で、合計は53,540円、月あたりは4,462円です。1回あたりは、1件目が373円（372.5円を四捨五入）、2件目が541円です。「サンプルを入れる」ボタンで、このうち3件の例をそのまま試せます。</p>
<h3>例2: 月払いと年額の損益分岐</h3>
<p>月額1,490円のサービスに年額14,900円のプランがある場合、年額は月払い10か月分と同じです。10か月以上続ける見込みなら年額が同じか安くなり、10か月未満でやめる可能性があるなら月払いのほうが支出は小さくなります。月額1,200円・年額13,000円なら、13,000÷1,200＝10.83…なので、境目は11か月です。</p>
<h2>よくある質問</h2>
<div class="faq">{faq_html}</div>
<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>
<h2>出典</h2>
<p>カレンダー用ファイルの書式は、IETF「<a href="{RFC_URL}" rel="noopener" target="_blank">RFC 5545（iCalendar）</a>」の規則（改行はCRLF、1行は75オクテット以内で折り返し、テキストのエスケープ、VALARMによる通知）に従って生成しています（確認日 {OBTAINED}）。金額の計算式はこのページの「式と前提」に全文を示しています。実在の事業者の料金データは使っていません。</p>
<h2>注意書き</h2>
<p>このページは家計や契約の助言ではありません。解約の判断と手続きは、利用者自身が行ってください。金額は入力値のみで計算するため、実際の請求とは異なることがあります。端末の日付がずれていると、期限までの日数もずれます。保存したデータは、ブラウザの仕組みで消えることがあるため、大切な期限はカレンダー用ファイルでも残してください。</p>
<h2>あわせて使うツール</h2>
<ul class="cards">{links}</ul>
<script src="core.js" defer></script>
<script src="app.js" defer></script>
<noscript><p>このツールの利用にはJavaScriptが必要です。</p></noscript>"""
        return {
            "index.html": ctx["page"](site, NAME, DESC, body, "",
                                      jsonld=webapp, hub=HUB, full_title=TITLE),
            "core.js": (DATA / "core.js").read_text(encoding="utf-8"),
            "app.js": (DATA / "app.js").read_text(encoding="utf-8"),
        }

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": f"IETF RFC 5545（iCalendar）の書式（確認日 {OBTAINED}）。金額計算は自前の式",
            "licence": "入力は端末内だけで処理",
            "note": "並べ替えは入力値からの機械的な計算です。解約の判断と手続きは各サービスの案内で確認してください。"}
    short = (NAME, "契約中のサブスクの年間合計と1回あたりの費用を計算し、見直し候補の順に並べます。無料体験の終了日や更新日はカレンダー用ファイルで書き出せます。入力は送信しません。")
    return [site], {SLUG: short}
