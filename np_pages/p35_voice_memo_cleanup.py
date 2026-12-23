"""No.35 録音を聞きやすく（/voice-memo-cleanup/）。

仕様書 batch-07 第35章の実装。ノイズ除去は RNNoise(WASM) の代わりに
自前のスペクトル減算に縮小し、画面・本文に明記。処理は Worker 内。
"""
import json
import pathlib

SLUG = "voice-memo-cleanup"
NAME = "録音を聞きやすく（雑音除去・音量そろえ・無音カット）"
TITLE = "録音の雑音除去・音量そろえ・無音カット｜ブラウザ内で処理 | くらしデータラボ"
DESC = ("録音ファイルの背景ノイズを減らし、音量をそろえ、長い無音を詰めます。"
        "処理の前後を波形と試聴で比べられ、ファイルは端末の外へ送りません。WAVで保存できます。")
HUB = "work-office"
SRC = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p35" / "src"

FAQ = [
    ("録音ファイルはどこかに送られますか？",
     "送られません。読み込みから書き出しまで、この端末のブラウザの中で処理します。"
     "機内モードでも動きます。ブラウザの開発者ツールのネットワーク欄を開いたまま実行して、"
     "通信が増えないことを確認できます。"),
    ("雑音除去で声が変になります。どうすればよいですか？",
     "強さを下げてください。強くかけるほど背景の音は減りますが、声の成分も欠けやすくなります。"
     "このページの除去は声の録音向けで、音楽や楽器の録音には向きません。"),
    ("LUFSとは何ですか？どの値にすればよいですか？",
     "人が感じる音量の目安を表す単位です。ポッドキャストなどでは−16前後がよく使われ、"
     "放送の基準は−23（EBU R128）です。配信サービスごとに推奨値が違うため、"
     "再生先の指定があればそれに従ってください。"),
    ("MP3で保存できますか？",
     "保存はWAV（16bit・モノラル）だけです。WAVはファイルが大きいため、"
     "保存後に変換ソフトで圧縮する方法があります。声の保存なら16000Hzでも聞き取りやすく、"
     "ファイルは3分の1になります。"),
    ("長い録音が処理できません。どうすればよいですか？",
     "長さの上限はパソコンで20分、スマホで5分（メモリの多い端末は10分）です。"
     "録音を分割してから処理してください。処理は端末の性能で時間が変わります。"),
]

TOOLS = [
    ("gijiroku-seikei", "議事録整形"),
    ("yomiage-jikan", "読み上げ時間計測"),
    ("screen-recording-manual", "新人向けマニュアル作成"),
    ("meeting-prompt", "議事録指示文生成"),
    ("bpm-calc", "BPM計算"),
    ("text-tools", "文字ツール集"),
]

CSS = r"""
.tool{border:1px solid var(--line);border-radius:var(--radius);padding:1rem;margin:1rem 0;background:#f7f9f9}
.err{color:#b12704;font-size:.9rem;margin:.2rem 0}
.note{color:var(--sub);font-size:.9rem}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(12rem,1fr));gap:.6rem 1rem}
.grid label{display:block;font-size:.92rem}
.grid input,.grid select{width:100%;min-height:44px;box-sizing:border-box}
.check{display:flex;gap:.5rem;align-items:center;margin:.5rem 0}
.check input{width:1.3rem;height:1.3rem;flex:none}
canvas.wave{width:100%;height:80px;border:1px solid var(--line);background:#fff;display:block}
progress{width:100%;height:1.2rem}
@media (prefers-color-scheme:dark){.tool{background:#1d242c}canvas.wave{background:#14181d}}
"""


def _body(esc):
    faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in FAQ)
    tools = "".join(f'<li><a href="/{s}/">{esc(n)}</a></li>' for s, n in TOOLS)
    return f"""
<style>{CSS}</style>
<h1>{esc(NAME)}</h1>
<p>授業や会議の録音は、背景の雑音、場所によって変わる音量、長い無音のせいで聞き返しにくくなります。このページでは録音ファイルを読み込み、背景ノイズを減らし、音量を目標の大きさにそろえ、長い無音を詰めて、WAVで保存できます。処理の前後は波形と数字、試聴で比べられます。</p>
<p class="note">録音の同意: 他人の声を含む録音は、本人の同意が得られた範囲で扱ってください。処理は端末の中だけで行われ、ファイルは送信されません。ノイズ除去は学習済みモデル（RNNoise）ではなく、自前のスペクトル減算に縮小した実装です。反響の除去や複数話者の分離はできません。</p>
<div class="tool">
<p><label for="audio">録音ファイルを選ぶ（WAV・MP3・M4Aなど）</label><br>
<input id="audio" type="file" accept="audio/*,.wav,.mp3,.m4a,.aac,.ogg,.webm,.flac"></p>
<p class="note" id="limits"></p>
<p id="fileinfo" class="note"></p>
<div class="check"><input type="checkbox" id="denoise" checked>
<label for="denoise">ノイズを減らす</label></div>
<div class="grid">
<div><label for="strength">強さ（％、0〜100）</label>
<input id="strength" type="number" min="0" max="100" value="80"></div>
</div>
<div class="check"><input type="checkbox" id="loud" checked>
<label for="loud">音量をそろえる</label></div>
<div class="grid">
<div><label for="target">目標（LUFS、−30〜−10。−16はポッドキャスト等の目安、−23は放送の基準）</label>
<input id="target" type="number" min="-30" max="-10" step="0.5" value="-16"></div>
<div><label for="ceil">ピークの上限（dBFS、−6〜0）</label>
<input id="ceil" type="number" min="-6" max="0" step="0.5" value="-1"></div>
</div>
<div class="check"><input type="checkbox" id="trim">
<label for="trim">長い無音を詰める</label></div>
<div class="grid">
<div><label for="thr">無音の判定のしきい値（dBFS、−70〜−20）</label>
<input id="thr" type="number" min="-70" max="-20" value="-45"></div>
<div><label for="minlen">この長さ以上の無音だけ詰める（秒、0.3〜10）</label>
<input id="minlen" type="number" min="0.3" max="10" step="0.1" value="1"></div>
<div><label for="keep">詰めたあとに残す長さ（秒、0.1〜2）</label>
<input id="keep" type="number" min="0.1" max="2" step="0.1" value="0.4"></div>
<div><label for="outrate">書き出しのサンプルレート</label>
<select id="outrate"><option value="16000" selected>16000 Hz（声の保存に軽い）</option>
<option value="24000">24000 Hz</option><option value="48000">48000 Hz</option></select></div>
</div>
<p><button type="button" id="process" disabled>処理する</button>
<button type="button" id="cancel" hidden>中止</button></p>
<progress id="progress" max="100" value="0" hidden></progress>
<div id="msg" aria-live="polite"></div>
<h3>波形（上: 処理前 / 下: 処理後）</h3>
<canvas class="wave" id="wave-before" role="img" aria-label="処理前の波形"></canvas>
<canvas class="wave" id="wave-after" role="img" aria-label="処理後の波形"></canvas>
<fieldset><legend>試聴</legend>
<div class="check"><input type="radio" name="which" id="which-before" value="before">
<label for="which-before">処理前</label></div>
<div class="check"><input type="radio" name="which" id="which-after" value="after" checked>
<label for="which-after">処理後</label></div>
<div class="check"><input type="checkbox" id="matchvol" checked>
<label for="matchvol">A/Bの音量を合わせる</label></div>
</fieldset>
<p><button type="button" id="play" disabled>再生</button>
<button type="button" id="save" disabled>WAVで保存</button></p>
<div id="stats" aria-live="polite"></div>
</div>
<h2>使い方</h2>
<ol>
<li>録音ファイルを選ぶと、長さと波形が出ます。ファイルは端末の外へ送られません。</li>
<li>ノイズ除去の強さ、音量の目標、無音カットの有無を選び、「処理する」を押します。処理中は進行状況が出て、中止もできます。</li>
<li>波形と数字の比較表（長さ・統合ラウドネス・ピーク・推定ノイズ）で変化を確かめ、「処理前」「処理後」を切り替えて試聴します。音量を合わせるチェックを入れると、大きさの違いに惑わされずに雑音の減り具合を比べられます。</li>
<li>「WAVで保存」で書き出します。声の保存なら16000Hzが軽くて扱いやすい大きさです。</li>
</ol>
<h2>式と前提</h2>
<p>処理の順序は、ノイズ除去、無音カット、音量そろえの順で固定です。読み込んだ音は48kHz・モノラルに変換してから処理します。</p>
<ul>
<li>ノイズ除去: 音を短い区間に分け、周波数ごとに「静かな区間から推定した雑音の大きさ」を差し引くスペクトル減算です。強さは、元の音と除去後の音の混ぜ具合と差し引く量を決めます。学習済みモデルではないため、雑音と声が同じ周波数に重なると声も欠けます。音楽・楽器・環境音には向きません。</li>
<li>音量そろえ: 統合ラウドネス（LUFS）を、K特性のフィルタと400msブロックのゲート（絶対ゲート−70 LUFS、相対ゲート−10 LU）で測る方式（ITU-R BS.1770 / EBU R128）で計算し、目標との差だけ全体を増減します。ピークが上限を超える場合は、上げ幅を制限してその旨を表示します。短すぎる音（400ms未満）や無音だけのファイルは測れません。</li>
<li>無音カット: 10msごとの音量がしきい値未満の区間を無音とし、指定の長さ以上続いた無音だけを、残す長さまで詰めます。削除量は「無音の長さ−残す長さ」で、つなぎ目には5msのフェードを掛けます。</li>
<li>書き出し: 16bit PCM・モノラルのWAVです。ファイルの大きさは 44＋長さ（秒）×サンプルレート×2 バイトで、16000Hzで10分なら約19MBです。</li>
</ul>
<h2>具体例</h2>
<h3>例1: −23.0 LUFSの録音を−16 LUFSにそろえる</h3>
<p>測定値が−23.0 LUFS、目標が−16 LUFSなら、差は+7.0dB（約2.24倍）です。ただしピークが−3dBFSで上限を−1dBFSにしていると、上げられるのは+2.0dBまでで、結果は−21.0 LUFSにとどまります。その場合は画面に「ピークの上限のため、目標まで上げられませんでした」と表示されます。ピークの大きい一瞬の音がある録音では、目標に届かないことがあります。</p>
<h3>例2: 3秒の無音を詰める</h3>
<p>全長10.0秒の録音に3.0秒の無音が1か所あり、「1.0秒以上の無音を0.4秒残して詰める」設定なら、削除量は3.0−0.4＝2.6秒で、仕上がりは7.4秒です。0.8秒の無音は対象の長さ未満なので、そのまま残ります。話の間を残したい場合は、残す長さを大きくしてください。</p>
<h2>よくある質問</h2>
{faq_html}
<h2>出典</h2>
<p>ラウドネスの測り方は ITU-R BS.1770 と EBU R128（EBU Tech 3341/3342）の方式に基づきます。放送の基準−23 LUFS、400msブロックとゲートの考え方は、2026-12-24に確認した解説資料で確かめました。K特性フィルタの係数は仕様書の値を使い、1kHz・−20dBFSの正弦波で−23.0 LUFSになることを検算しています。ノイズ除去と無音カットは自前実装です。</p>
<h2>注意書き</h2>
<ul>
<li>他人の声を含む録音は、本人の同意が得られた範囲で扱ってください。</li>
<li>加工した音声は、法的な証拠としての利用には適しません。元のファイルも残してください。</li>
<li>ファイル名や長さなどの情報は送信されません。</li>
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
                  "applicationCategory": "MultimediaApplication",
                  "operatingSystem": "Any (Web browser)", "inLanguage": "ja",
                  "url": f"https://kurashidatalab.com/{SLUG}/", "description": DESC,
                  "isAccessibleForFree": True,
                  "featureList": ["ノイズ除去", "音量そろえ", "無音カット", "WAV書き出し"],
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        body = _body(esc) + ('<script type="application/ld+json">'
                             + json.dumps(_faq_ld(), ensure_ascii=False) + "</script>")
        html = ctx["page"](site, NAME, DESC, body, "", jsonld=webapp,
                           hub=HUB, full_title=TITLE)
        return {"index.html": html,
                "core.js": (SRC / "core.js").read_text(encoding="utf-8"),
                "app.js": (SRC / "app.js").read_text(encoding="utf-8"),
                "worker.js": (SRC / "worker.js").read_text(encoding="utf-8")}

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": "ラウドネスはITU-R BS.1770 / EBU R128の方式（2026-12-24確認）。ノイズ除去は自前実装",
            "licence": "録音ファイルは利用者のもの",
            "note": "他人の声を含む録音は同意の範囲で扱ってください。ファイルは送信されません。"}
    desc = {SLUG: (NAME, DESC)}
    return [site], desc
