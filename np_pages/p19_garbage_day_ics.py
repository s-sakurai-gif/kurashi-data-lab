"""p19 ごみ出し日を毎週のカレンダー予定にする（/garbage-day-ics/）。

計算は np_data/p19/calc.js（祝日の規則・ICS生成の純粋関数）、画面は app.js。
出典は np_data/p19/SOURCES.md。アフィリエイトリンクは書かない。
"""
import json
import pathlib
import re

SLUG = "garbage-day-ics"
NAME = "ごみ出し日を毎週のカレンダー予定にする"
H1 = "ごみ出し日を毎週のカレンダー予定にする（ICSファイル作成）"
TITLE = "ごみ出し日をカレンダーに登録｜第2第4水曜もICSで作成｜くらしデータラボ"
DESC = ("曜日や「第2・第4水曜」などのルールを入れると、ごみ出し日をICSファイルで作成。"
        "Googleカレンダーなどに取り込めます。祝日・年末年始の休止にも対応。"
        "入力は端末の外へ送りません。")
HUB = "calendar"
DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p19"
CAO_URL = "https://www8.cao.go.jp/chosei/shukujitsu/gaiyou.html"
RFC_URL = "https://www.rfc-editor.org/rfc/rfc5545"

FAQ = [
    ("自治体の収集日は載っていますか？",
     "載っていません。収集日は自治体や地区ごとに違うため、このページは収集日のデータを持たず、"
     "お住まいの自治体の収集カレンダーを見ながらルールを入力してもらう作りです。"
     "「燃えるごみは毎週火・金」「プラスチックは第1・第3水曜」のように、自治体の案内のとおりに入れてください。"),
    ("祝日に収集しない地域では、どう設定しますか？",
     "「祝日の扱い」で「その回はなし」を選んでください。祝日に当たる回は予定を作らず、"
     "プレビューの「作らなかった回」に理由つきで表示します。翌日に収集が移る地域では「翌日に移す」を選びます。"
     "年末年始の休止は、休止する期間（初期値は12月29日〜1月3日）を入れて有効にしてください。"
     "自治体によって扱いが違うため、公式の収集カレンダーで確かめてください。"),
    ("取り込んだ予定を後で直すにはどうしますか？",
     "このツールは、繰り返し規則ではなく1回ごとの予定として書き出します。そのため、カレンダー側で"
     "「以降すべて」をまとめて直すことはできません。ルールが変わったら、取り込んだ予定を消して、"
     "このページで作り直して取り込み直してください。同じルールで作り直した場合は、予定の識別子（UID）が"
     "同じになるため、取り込み先によっては上書きされる場合がありますが、動作は取り込み先によります。"),
    ("通知が鳴らないときはどうしますか？",
     "通知（前日の20時など）はICSファイルの中に書いていますが、取り込み先のカレンダーによっては"
     "通知が引き継がれない場合があります。取り込み後に、カレンダー側で予定を開き、通知の設定を"
     "確かめてください。カレンダーアプリ自体の通知がオフになっている場合も鳴りません。"),
    ("ごみ以外にも使えますか？",
     "使えます。資源回収、支払日、植物の水やり、習い事など、「毎週」「第n曜日」「隔週」「毎月X日」で"
     "表せる繰り返しの予定なら何でも作れます。名前とメモは自由に入力できます。"
     "ただし、入力した名前やメモはこの端末の中だけで扱い、外部へ送信しません。"
     "入力の保存を有効にした場合だけ、この端末のブラウザ内に保存されます。"),
]

CSS = r"""
.gd-form fieldset{border:1px solid var(--line);border-radius:var(--radius);margin:.9rem 0;padding:.6rem .9rem .9rem}
.gd-form legend{font-weight:700;padding:0 .4rem}
.gd-field{margin:.55rem 0}
.gd-field>label{display:block}
.gd-legend{display:block;font-weight:600;margin-bottom:.2rem}
.gd-inline{display:inline-block;margin-right:.9rem;font-weight:600}
.gd-inline input{width:auto}
.gd-note{color:var(--sub);font-size:.92rem}
#err{color:#a12622;font-weight:700}
.gd-del{background:#fff;box-shadow:none}
"""


def _month_day_select(esc, prefix, m, d):
    months = "".join(
        f'<option value="{i}"{" selected" if i == m else ""}>{i}月</option>' for i in range(1, 13))
    days = "".join(
        f'<option value="{i}"{" selected" if i == d else ""}>{i}日</option>' for i in range(1, 32))
    return (f'<label for="{prefix}m">月</label> <select id="{prefix}m">{months}</select> '
            f'<label for="{prefix}d">日</label> <select id="{prefix}d">{days}</select>')


def _body(esc):
    faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
    return f"""<style>{CSS}</style>
<h1>{esc(H1)}</h1>
<p>曜日や「第2・第4水曜」といったルールを入れると、ごみ出しの日を1回ごとの予定にしたICSファイルを作ります。GoogleカレンダーやiPhoneのカレンダーなどに取り込んで、通知つきで使えます。自治体の収集日データは持っていません。お住まいの自治体の収集カレンダーを見ながら、ルールを入力してください。</p>
<form class="gd-form" id="gd-form" onsubmit="return false" novalidate>
<fieldset><legend>共通の設定</legend>
<div class="gd-field"><label for="gd-calname">カレンダー名（30字まで）</label>
<input id="gd-calname" type="text" maxlength="30" value="ごみ出し"></div>
<div class="gd-field"><label for="gd-start">開始日</label>
<input id="gd-start" type="date">
<label for="gd-months">期間</label>
<select id="gd-months"><option value="6">6か月</option><option value="12" selected>12か月</option><option value="24">24か月</option></select></div>
<div class="gd-field"><label for="gd-alarm">通知</label>
<select id="gd-alarm"><option value="none">なし</option><option value="prev20" selected>前日の20:00</option><option value="day630">当日の朝6:30</option><option value="day700">当日の朝7:00</option><option value="both">前日20:00と当日7:00の両方</option></select>
<p class="gd-note">通知は取り込み先によって引き継がれない場合があります。取り込み後にカレンダー側の通知設定を確かめてください。</p></div>
<div class="gd-field"><span class="gd-legend">祝日の扱い</span>
<label class="gd-inline"><input type="radio" name="gd-hol" value="keep" checked> そのまま出す</label>
<label class="gd-inline"><input type="radio" name="gd-hol" value="skip"> その回はなし</label>
<label class="gd-inline"><input type="radio" name="gd-hol" value="next"> 翌日に移す</label></div>
<div class="gd-field"><label class="gd-inline"><input type="checkbox" id="gd-nenmatsu"> 年末年始は休止する</label><br>
休止の開始 {_month_day_select(esc, "gd-ny1", 12, 29)} から
休止の終了 {_month_day_select(esc, "gd-ny2", 1, 3)} まで</div>
<div class="gd-field"><label class="gd-inline"><input type="checkbox" id="gd-save"> 入力をこの端末に保存して次回も使う</label>
<button type="button" id="gd-clear-save">保存した入力を消す</button>
<p class="gd-note">保存先はこの端末のブラウザ内だけです。共有のパソコンでは、メモなどに個人の情報を書かないでください。</p></div>
</fieldset>
<div id="gd-rules"></div>
<p><button type="button" id="gd-add">ルールを足す（最大10件）</button></p>
<p><button type="button" id="gd-run">ICSファイルを作る</button></p>
<p class="gd-note">このページのプログラムは入力を送信しません。ICSファイルはブラウザの中で作ります。</p>
</form>
<div id="err" role="alert"></div>
<div id="r" aria-live="polite"></div>
<noscript><p>このツールの利用にはJavaScriptが必要です。</p></noscript>
<h2>使い方</h2>
<ol>
<li>自治体の収集カレンダーを見ながら、ごみの種類ごとにルールを入れます。「毎週」は曜日を複数選べます。「第n曜日」は第1〜第5・最終を複数選んで曜日を1つ決めます。「隔週」は曜日と、出す週の基準日を入れます。「毎月X日」は日付を入れます。</li>
<li>共通の設定で、開始日と期間、通知、祝日の扱い、年末年始の休止を決めます。</li>
<li>「ICSファイルを作る」を押すと、件数と最初の10件のプレビュー、作らなかった回の一覧が出ます。</li>
<li>「ICSファイルをダウンロード」で保存し、カレンダーに取り込みます。ダウンロードできない端末では「ファイルを開く」を試してください。取り込みの手順は環境で異なるため、下の折りたたみを参考にしてください。</li>
</ol>
<details><summary>カレンダーへの取り込み手順（環境で異なります）</summary>
<ul>
<li>iPhone: ダウンロードしたICSファイルを開くと、カレンダーに追加する案内が出る場合があります。出ない場合は「ファイル」アプリからICSファイルを開いてください。</li>
<li>Googleカレンダー: パソコンのブラウザでGoogleカレンダーの設定を開き、「インポート」からICSファイルを選んでください。通知が引き継がれない場合があるため、取り込み後に通知設定を確かめてください。</li>
<li>Outlook: カレンダーの「予定表の追加」やインポートの機能からICSファイルを選んでください。画面の名称はバージョンで異なります。</li>
</ul>
<p>取り込みの動作（終日予定の表示、通知、同じファイルの再取り込み時の重複）は、アプリとバージョンで異なります。うまくいかない場合は、まず短い期間（6か月）で試してください。</p>
</details>
<h2>式と前提</h2>
<p>日付はすべて暦日（年月日）として計算し、端末のタイムゾーンの影響を受けません。期間は開始日を含み、「開始日＋期間の月数−1日」までです。開始日が月末で、数か月後に同じ日が無い月は、その月の末日に丸めてから1日引きます。たとえば開始日が2026年8月31日で6か月なら、2027年2月27日までです。</p>
<p>「第n曜日」は、その月の1日の曜日から数えて求めます。第5曜日が存在しない月は、その月の予定を作りません（エラーにはしません）。「最終」は、その月の末日から遡って最初に曜日が合う日です。「隔週」は、基準日との日数の差が14の倍数になる日です。基準日が期間より前でもかまいません。「毎月X日」は、その月にX日が存在する月だけ作ります。31日を指定した場合、30日までの月は作りません。</p>
<p>祝日は、国民の祝日に関する法律の規則で計算します。固定日の祝日、第n月曜日の祝日、春分の日・秋分の日（近似式）、振替休日、国民の休日を含みます。内閣府が公表済みの年（2027年まで確認済み）は確定、それより後は法律の規則による見込みです。法改正や臨時の祝日の移動は織り込めません。年末年始の休止は、ルールや祝日の設定より優先して除外します。祝日を「翌日に移す」設定で、移し先も祝日や休止期間の場合は、その回は作りません。</p>
<p>ICSファイルは、繰り返し規則（RRULE）を使わず、1回ごとに独立した予定として書き出します。祝日で外す・翌日に移す・年末年始に休止する、といった例外を表すためです。その代わり、取り込み後に「以降すべて」をまとめて変更することはできません。同じルールで作り直したときは予定の識別子が同じになるよう、ルールの内容から識別子を作っています。時刻指定の予定は日本時間（Asia/Tokyo）で書き出します。海外で使う場合は、現地の時刻に換算されて表示されることがあります。予定は全部で1,500件まで作れます。</p>
<h2>具体例</h2>
<h3>例1: 燃えるごみ・プラスチック・資源</h3>
<p>「燃えるごみ 毎週火・金」「プラスチック 第1・第3水曜」「資源 第2月曜」の3つのルールを、12か月分、前日20時の通知で作る例です。ルールを3件追加し、それぞれ種類と曜日を選びます。祝日に収集しない地域なら、祝日の扱いを「その回はなし」にし、年末年始の休止も有効にします。プレビューで最初の10件と、作らなかった回の理由を確かめてからダウンロードしてください。</p>
<h3>例2: ペットボトルの隔週回収</h3>
<p>「ペットボトル 隔週木曜」で、祝日の翌日に収集が移る地域の例です。種類に「隔週」を選び、曜日を木曜、基準日に「出す週」の木曜の日付を入れます。祝日の扱いは「翌日に移す」にします。祝日に当たった回は金曜の予定になり、名前の後ろに「（祝日のため翌日）」が付きます。翌日も祝日の場合は、その回は作られず、理由が一覧に出ます。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>祝日は、内閣府「<a href="{CAO_URL}" target="_blank" rel="noopener">国民の祝日について</a>」の公表と、国民の祝日に関する法律の規則に基づきます。2026年と2027年の祝日は、内閣府の祝日CSVと全件一致することを確認しました（2026年12月24日確認）。ICSファイルの形式は、RFC 5545（<a href="{RFC_URL}" target="_blank" rel="noopener">Internet Calendaring and Scheduling Core Object Specification</a>）に従います。春分の日・秋分の日は近似式で計算しており、官報で公表される日と一致しない場合があります。</p>
<h2>注意書き</h2>
<ul>
<li>収集日の最終確認は、自治体の公式情報でお願いします。祝日や年末年始の扱いは自治体で異なります。</li>
<li>祝日は法令の改正などで変わる場合があります。2028年以降は見込みです。</li>
<li>このページのプログラムは入力を送信しません。入力の保存を有効にした場合だけ、この端末のブラウザ内に保存されます。</li>
</ul>
<h2>あわせて使うツール</h2>
<ul>
<li><a href="/garbage-dictionary/">ゴミ分別の品目辞典</a></li>
<li><a href="/holiday-calc/">祝日・営業日計算</a></li>
<li><a href="/moving-calc/">引っ越し・収納計算</a></li>
<li><a href="/anniversary-counter/">記念日カウンター</a></li>
</ul>
<script src="calc.js"></script>
<script src="app.js"></script>
"""


def register(ctx):
    esc = ctx["esc"]

    def build(site):
        webapp = {"@type": "WebApplication", "name": NAME,
                  "applicationCategory": "UtilitiesApplication",
                  "operatingSystem": "Web", "inLanguage": "ja",
                  "url": f"https://kurashidatalab.com/{SLUG}/",
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"},
                  "featureList": ["毎週・第n曜日・隔週・毎月X日のルール", "ICSファイル作成",
                                  "通知付き", "祝日・年末年始の休止に対応"]}
        h = ctx["page"](site, NAME, DESC, _body(esc), "", jsonld=webapp,
                        hub=HUB, full_title=TITLE)
        faq_ld = {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}

        def add_faq(m):
            d = json.loads(m.group(1))
            d["@graph"].append(faq_ld)
            return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>"
        h = re.sub(r'<script type="application/ld\+json">(.*?)</script>', add_faq, h, count=1, flags=re.S)
        return {"index.html": h,
                "calc.js": (DATA / "calc.js").read_text(encoding="utf-8"),
                "app.js": (DATA / "app.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "祝日は内閣府「国民の祝日について」と国民の祝日に関する法律の規則"
                      "（2026-12-24確認）。ICS形式はRFC 5545",
            "licence": "出典を表示して利用",
            "note": "収集日の最終確認は自治体の公式情報でお願いします。"
                    "2028年以降の祝日は法律の規則による見込みです。"}
    return [site], {SLUG: (NAME, "曜日や第2・第4水曜などのルールから、通知つきのごみ出し予定をICSで作成")}
