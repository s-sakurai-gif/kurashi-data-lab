"""総額比較ページ7本（2026-12-26追加）。

USP「総額で比べて、決められる」に沿い、各ページに計算機能と
総額・差額・分岐点の表示を持たせる。初期値はすべて「仮置き」の
計算例で、相場として断定しない。利用者が自分の見積もり・条件に
置き換えて使う前提をページ内に明記する。
"""
from sites100_common import esc

CSS = """
.tc{max-width:760px;margin:0 auto}
.tc .tc-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:.7rem;margin:1rem 0}
.tc label{display:block;font-weight:600;font-size:.92rem}
.tc input,.tc select{width:100%;min-height:46px;font:inherit;padding:.45rem .6rem;margin-top:.25rem;
border:1px solid var(--line,#ccc);border-radius:8px;background:#fff;color:inherit}
.tc .tc-out{border:2px solid #f3a847;border-radius:12px;padding:1rem 1.1rem;background:#fff;margin:1rem 0}
.tc .tc-out p{margin:.35rem 0;line-height:1.7}
.tc .tc-big{font-size:1.35rem;font-weight:800}
.tc table{width:100%;border-collapse:collapse;margin:.8rem 0}
.tc th,.tc td{border:1px solid var(--line,#ccc);padding:.45rem .6rem;text-align:right}
.tc th:first-child,.tc td:first-child{text-align:left}
.tc .tc-note{color:var(--sub,#555);font-size:.9rem;line-height:1.7}
"""

# 共通JS: 数値取得・円表示・入力変更で再計算
JS_HEAD = r"""
function v(id){var e=document.getElementById(id);var n=parseFloat(e.value);return isNaN(n)?0:n;}
function yen(n){return Math.round(n).toLocaleString('ja-JP')+'円';}
function man(n){return (Math.round(n/1000)/10).toLocaleString('ja-JP')+'万円';}
function set(id,html){document.getElementById(id).innerHTML=html;}
"""
JS_TAIL = r"""
document.querySelectorAll('.tc input,.tc select').forEach(function(e){
 e.addEventListener('input',calc);e.addEventListener('change',calc);});
calc();
"""


def fields(spec):
    """spec: [(id, label, value, step)] または (id,label,[(val,text)],None) でselect"""
    out = []
    for fid, label, val, step in spec:
        if isinstance(val, list):
            opts = "".join(f'<option value="{esc(v)}">{esc(t)}</option>' for v, t in val)
            out.append(f'<label>{esc(label)}<select id="{fid}">{opts}</select></label>')
        else:
            out.append(f'<label>{esc(label)}<input id="{fid}" type="number" '
                       f'value="{val}" step="{step or 1}" min="0" inputmode="decimal"></label>')
    return '<div class="tc-grid">' + "".join(out) + "</div>"


PAGES = []


def page(slug, name, blurb, intro, field_spec, calc_js, howto, premise, related_note=""):
    PAGES.append(dict(slug=slug, name=name, blurb=blurb, intro=intro,
                      fields=field_spec, calc=calc_js, howto=howto,
                      premise=premise, related_note=related_note))


# 1. 引っ越し総額
page(
 "moving-total-cost", "引っ越し総額シミュレーター",
 "距離・荷物量・時期を入れると引っ越し総額の概算と繁忙期・閑散期の差額を比べられます",
 "引っ越し料金は距離・荷物量・時期で大きく変わります。条件を入れると、"
 "閑散期と繁忙期それぞれの総額の概算と、その差額を表示します。"
 "単価は仮置きの計算例です。実際の見積もり金額に置き換えて比べてください。",
 [("dist", "距離（km）", 30, 1),
  ("vol", "荷物量", [("1", "単身・少なめ"), ("1.8", "単身・多め／2人"), ("3", "家族（3〜4人）")], None),
  ("base", "基本料金の仮置き（円）", 30000, 1000),
  ("perkm", "距離単価の仮置き（円/km）", 300, 10),
  ("peak", "繁忙期の割増率（倍）", 1.5, 0.1),
  ("opt", "オプション費用（円）", 10000, 1000)],
 r"""
function calc(){
 var base=v('base')*v('vol')+v('dist')*v('perkm')*v('vol');
 var off=base+v('opt'), pk=base*v('peak')+v('opt');
 set('tc-out',
  '<p>閑散期の総額（概算）: <span class="tc-big">'+yen(off)+'</span>（'+man(off)+'）</p>'+
  '<p>繁忙期の総額（概算）: <span class="tc-big">'+yen(pk)+'</span>（'+man(pk)+'）</p>'+
  '<p>時期をずらした場合の差額: <strong>'+yen(pk-off)+'</strong></p>'+
  '<p class="tc-note">繁忙期は一般に3〜4月の引っ越しシーズンや月末・週末です。'+
  '日程をずらせる場合は、差額と自分の都合を比べて決めてください。</p>');
}
""",
 "距離と荷物量を選び、基本料金・距離単価は業者からもらった見積もりの水準に合わせて"
 "書き換えてください。繁忙期の割増率は業者・時期で異なるため、見積もりで確認した倍率を入れるのが確実です。",
 "基本料金・距離単価・割増率の初期値は計算例（仮置き）で、相場を示すものではありません。"
 "実際の引っ越し料金は業者・地域・建物条件（階数、エレベーターの有無など）で変わります。"
 "複数業者の見積もりを同じ条件で比べてください。")

# 5. エアコン買い替え総額
page(
 "aircon-replacement-total-cost", "エアコン買い替え総額シミュレーター",
 "本体価格・工事費・年間電気代を入れると10年総額と買い替えの分岐年数を計算できます",
 "エアコンは本体価格だけでなく、工事費と毎年の電気代まで含めた総額で比べると判断が変わります。"
 "今のエアコンを使い続けた場合と、買い替えた場合の10年総額と、差額が回収できる年数を表示します。",
 [("price", "新しいエアコンの本体価格（円）", 120000, 1000),
  ("install", "工事費・取り外し費（円）", 25000, 1000),
  ("oldkwh", "今のエアコンの年間消費電力量（kWh）", 900, 10),
  ("newkwh", "新しいエアコンの年間消費電力量（kWh）", 650, 10),
  ("unit", "電気料金単価（円/kWh）", 31, 1),
  ("years", "比べる年数（年）", 10, 1)],
 r"""
function calc(){
 var y=v('years'), init=v('price')+v('install');
 var oldY=v('oldkwh')*v('unit'), newY=v('newkwh')*v('unit');
 var keep=oldY*y, buy=init+newY*y, save=oldY-newY;
 var be = save>0 ? (init/save) : 0;
 set('tc-out',
  '<p>今のまま'+y+'年: <span class="tc-big">'+yen(keep)+'</span>（電気代のみ）</p>'+
  '<p>買い替えて'+y+'年: <span class="tc-big">'+yen(buy)+'</span>（本体＋工事費＋電気代）</p>'+
  '<p>'+y+'年の差額: <strong>'+yen(Math.abs(keep-buy))+'</strong>（'+(keep>buy?'買い替えが安い計算':'今のままが安い計算')+'）</p>'+
  '<p>年間の電気代の差: '+yen(save)+' ／ 初期費用の回収目安: '+(save>0?('約'+(Math.round(be*10)/10)+'年'):'回収できない計算')+'</p>'+
  '<p class="tc-note">故障リスクや冷暖房の効きは金額に入っていません。回収年数が使用予定年数より短いかが分岐点です。</p>');
}
""",
 "年間消費電力量は製品の省エネラベルやカタログの「期間消費電力量」を入れてください。"
 "電気料金単価は検針票や契約プランで確認できます。",
 "初期値は計算例（仮置き）です。実際の消費電力量は部屋の広さ・断熱・使い方で大きく変わります。"
 "工事費は配管の長さや追加工事で変わるため、見積もりで確認してください。")

# 6. 車検総額
page(
 "shaken-total-cost", "車検総額シミュレーター",
 "法定費用と整備費を入れるとディーラー・民間・ユーザー車検の総額を比べられます",
 "車検の総額は、どこに頼むかで整備費・代行料が変わります。法定費用（重量税・自賠責・印紙代）は"
 "頼み先によらず同じ前提で、3つの頼み先の総額と差額を表示します。",
 [("tax", "自動車重量税（円）", 16400, 100),
  ("jibai", "自賠責保険料（円）", 17650, 100),
  ("stamp", "印紙代・検査手数料（円）", 2200, 100),
  ("dealer", "ディーラーの整備費・代行料（円）", 80000, 1000),
  ("shop", "民間整備工場の整備費・代行料（円）", 55000, 1000),
  ("user", "ユーザー車検の検査場費用等（円）", 3000, 100)],
 r"""
function calc(){
 var legal=v('tax')+v('jibai')+v('stamp');
 var rows=[['ディーラー',legal+v('dealer')],['民間整備工場',legal+v('shop')],['ユーザー車検',legal+v('user')]];
 var min=Math.min(rows[0][1],rows[1][1],rows[2][1]);
 var html='<p>法定費用の合計: <strong>'+yen(legal)+'</strong>（頼み先によらず共通の前提）</p><table>'+
  '<tr><th>頼み先</th><th>総額（概算）</th><th>最安との差</th></tr>';
 rows.forEach(function(r){html+='<tr><td>'+r[0]+'</td><td>'+yen(r[1])+'</td><td>'+(r[1]===min?'—':yen(r[1]-min))+'</td></tr>';});
 html+='</table><p class="tc-note">部品交換が必要になると整備費は増えます。見積もりの内訳で「法定費用」と「整備費」を分けて比べるのが分岐点です。</p>';
 set('tc-out',html);
}
""",
 "重量税・自賠責は車両区分と経過年数で変わります。車検証や前回の車検明細の金額を入れてください。"
 "整備費は見積もり金額に置き換えて比べられます。",
 "初期値は計算例（仮置き）で、特定の車両の法定費用を示すものではありません。"
 "重量税・自賠責保険料は制度改定で変わる場合があります。金額は見積もり・公式案内で確認してください。")

# 7. 葬儀形式別総額
page(
 "funeral-form-total-cost", "葬儀総額シミュレーター（形式別）",
 "形式と参列者数を選ぶと葬儀総額の概算と自己負担の目安を形式ごとに比べられます",
 "葬儀は形式（直葬・家族葬・一般葬）で総額が大きく変わります。形式ごとの基本費用の仮置きと"
 "参列者数から、総額の概算、香典収入を差し引いた自己負担の目安を表示します。"
 "項目別に積み上げたい場合は「葬儀費用見積もり計算」も使えます。",
 [("form", "形式", [("300000", "直葬（火葬のみ）"), ("900000", "家族葬"), ("1800000", "一般葬")], None),
  ("guests", "参列者数（人）", 30, 1),
  ("food", "飲食・返礼品の1人あたり（円）", 8000, 500),
  ("koden", "香典の平均（円/人）", 5000, 500),
  ("kodenrate", "香典をいただく割合（%）", 80, 5)],
 r"""
function calc(){
 var base=v('form'), g=v('guests');
 var total=base+g*v('food');
 var income=g*v('koden')*v('kodenrate')/100;
 set('tc-out',
  '<p>総額の概算: <span class="tc-big">'+yen(total)+'</span>（'+man(total)+'）</p>'+
  '<p>香典収入の目安: '+yen(income)+' ／ 自己負担の目安: <strong>'+yen(total-income)+'</strong></p>'+
  '<p class="tc-note">形式を切り替えると総額の差が分かります。宗教者へのお礼や墓地・仏壇の費用は含んでいません。</p>');
}
""",
 "形式を選んで参列者数を入れると概算が出ます。葬儀社から見積もりをもらったら、"
 "形式の基本費用をその金額に近い形で読み替えて、飲食・返礼品の単価も実態に合わせて調整してください。",
 "形式ごとの基本費用の初期値は計算例（仮置き）で、相場を断定するものではありません。"
 "費用は地域・式場・内容で大きく変わります。香典の平均額・割合も慣習で異なるため、"
 "あくまで自己負担の目安として使ってください。")

# 8. 結婚式総額
page(
 "wedding-total-cost", "結婚式総額シミュレーター",
 "招待人数と会場タイプを選ぶと結婚式総額と自己負担額の目安を計算できます",
 "結婚式の総額は招待人数と会場タイプで決まります。人数に比例する費用（料理・引き出物）と"
 "固定費を分けて、総額と、ご祝儀を差し引いた自己負担額の目安を表示します。",
 [("guests", "招待人数（人）", 60, 1),
  ("venue", "会場タイプ（固定費の仮置き）",
   [("800000", "レストラン・小規模"), ("1500000", "ゲストハウス"), ("2000000", "ホテル")], None),
  ("perguest", "料理・引き出物等の1人あたり（円）", 25000, 1000),
  ("goshugi", "ご祝儀の平均（円/人）", 30000, 1000),
  ("support", "親からの援助等（円）", 0, 10000)],
 r"""
function calc(){
 var g=v('guests'), total=v('venue')+g*v('perguest');
 var income=g*v('goshugi')+v('support');
 set('tc-out',
  '<p>総額の概算: <span class="tc-big">'+yen(total)+'</span>（'+man(total)+'）</p>'+
  '<p>ご祝儀・援助の目安: '+yen(income)+' ／ 自己負担額の目安: <strong>'+yen(total-income)+'</strong></p>'+
  '<p>1人あたり総額: '+yen(g>0?total/g:0)+'</p>'+
  '<p class="tc-note">人数を増やすと総額は増えますが、ご祝儀も増えるため自己負担の増え方は緩やかになります。人数を変えて分岐を確かめてください。</p>');
}
""",
 "招待人数と会場タイプを選び、1人あたり費用は見積もりの料理・飲み物・引き出物の単価合計に"
 "置き換えてください。衣装・写真など固定費に含めたいものは会場タイプの仮置きに足して読み替えます。",
 "会場タイプの固定費と単価の初期値は計算例（仮置き）で、相場を断定するものではありません。"
 "実際の費用は会場・時期・プランで大きく変わります。見積もりの内訳で確認してください。")

# 9. ペット生涯総額
page(
 "pet-lifetime-total-cost", "ペット飼育生涯総額シミュレーター",
 "犬・猫の初期費用と月額費用、寿命を入れると生涯総額と月あたりを計算できます",
 "ペットは迎えた後も食費・医療費などが毎月かかります。初期費用と月額費用、想定寿命から"
 "生涯総額と月あたりの負担を表示します。犬・猫で初期値を切り替えて比べられます。",
 [("kind", "種類", [("dog", "犬"), ("cat", "猫")], None),
  ("initial", "初期費用（生体・用品・ワクチン等、円）", 200000, 10000),
  ("monthly", "月額費用（食費・消耗品・医療積立、円）", 15000, 1000),
  ("years", "想定寿命（年）", 14, 1),
  ("medical", "生涯の大きな医療費の備え（円）", 300000, 10000)],
 r"""
var PRESET={dog:[200000,15000,14],cat:[100000,10000,16]};
document.getElementById('kind').addEventListener('change',function(){
 var p=PRESET[this.value];
 document.getElementById('initial').value=p[0];
 document.getElementById('monthly').value=p[1];
 document.getElementById('years').value=p[2];
 calc();
});
function calc(){
 var total=v('initial')+v('monthly')*12*v('years')+v('medical');
 set('tc-out',
  '<p>生涯総額の概算: <span class="tc-big">'+yen(total)+'</span>（'+man(total)+'）</p>'+
  '<p>月あたり換算: <strong>'+yen(v('years')>0?total/(v('years')*12):0)+'</strong> ／ 年あたり: '+yen(v('years')>0?total/v('years'):0)+'</p>'+
  '<p class="tc-note">月額費用と寿命が総額を決めます。医療費は年齢とともに増える傾向があるため、備えを分けて入れています。</p>');
}
""",
 "犬・猫を選ぶと初期値が切り替わります。月額費用はフード・消耗品に、ワクチンや健診の年額を12で割った分を足すと実態に近づきます。",
 "初期値は計算例（仮置き）です。費用は種類・体格・健康状態・飼い方で大きく変わります。"
 "寿命は想定値であり、個体差があります。医療費の備えは必要額を保証するものではありません。")


def register(ctx):
    sites, desc = [], {}
    for p in PAGES:
        def build(site, p=p):
            body = (
                f"<h1>{esc(p['name'])}</h1>"
                f"<p>{esc(p['intro'])}</p>"
                f"<style>{CSS}</style>"
                '<div class="tc">'
                + fields(p["fields"])
                + '<div class="tc-out" id="tc-out" aria-live="polite"></div>'
                f"<h2>使い方</h2><p>{esc(p['howto'])}</p>"
                "<h2>出典と前提</h2>"
                f"<p>{esc(p['premise'])}</p>"
                "<p>計算はこの端末のブラウザの中だけで行い、入力値は送信しません。"
                "表示はすべて概算です。更新日: 2026年12月26日。</p>"
                "</div>"
                "<noscript><p>計算にはJavaScriptが必要です。</p></noscript>"
                "<script>" + JS_HEAD + p["calc"] + JS_TAIL + "</script>"
            )
            return {"index.html": ctx["page"](
                site, p["name"], p["blurb"], body, "", hub="living",
                full_title=f"{p['name']}｜総額で比べて決める | くらしデータラボ")}
        sites.append({"slug": p["slug"], "name": p["name"], "build": build, "needs": None,
                      "source": "自前の計算式（初期値は仮置きの計算例）",
                      "licence": "前提をページ内に表示",
                      "note": "表示は概算です。実際の金額は見積もり・公式案内で確認してください。"})
        desc[p["slug"]] = (p["name"], p["blurb"])
    return sites, desc
