"""研究分野から探す 有識者Xガイド（設計書 04____X.md の実装）。

分野（大分類3×小分類6）を選ぶと、表示条件を満たした有識者のXアカウントを
最大10名カード表示する。人物データは設計書第5章の固定データのみ（外部APIなし）。
状態が「要確認」の人物は画面に出さない。文言・データは設計書どおり。
"""
from sites100_common import esc

CSS = r"""
#rx{--bg:#f7f6f2;--surface:#ffffff;--text:#1f2933;--text-sub:#52606d;--accent:#1d4e89;
--accent-text:#ffffff;--border:#d9d6cc;--warn-bg:#fff4e5;--warn-text:#8a4b00;
--error-bg:#fdecea;--error-text:#a12622;--radius:12px;--gap:16px;
background:var(--bg);color:var(--text);border-radius:var(--radius);
font-family:system-ui,-apple-system,"Hiragino Sans","Yu Gothic UI","Meiryo",sans-serif;
font-size:16px;line-height:1.7;max-width:720px;margin:0 auto;padding:16px;box-sizing:border-box}
@media (prefers-color-scheme:dark){#rx{--bg:#14181d;--surface:#1d242c;--text:#e8ecef;
--text-sub:#a9b4bd;--accent:#7fb2ee;--accent-text:#0b1620;--border:#33404b;
--warn-bg:#3a2a12;--warn-text:#ffd08a;--error-bg:#3a1a18;--error-text:#ffb3ae}}
#rx *{box-sizing:border-box}
#rx h1{font-size:22px;line-height:1.4;margin:.4em 0 .6em;border:none;padding:0}
#rx h2{font-size:18px;border:none;padding:0;margin:0}
#rx p{margin:.5em 0}
#rx button{font:inherit;min-height:48px;border-radius:var(--radius);cursor:pointer;
background:var(--surface);color:var(--text);border:1px solid var(--border);padding:.6em 1em}
#rx button:focus-visible,#rx a:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
#rx .rx-head{display:flex;justify-content:space-between;align-items:center;gap:var(--gap);
flex-wrap:wrap;border-bottom:1px solid var(--border);padding-bottom:8px;margin-bottom:8px}
#rx .rx-sitename{font-weight:700}
#rx .rx-about-btn{border:none;background:transparent;color:var(--accent);text-decoration:underline}
#rx .rx-foot{border-top:1px solid var(--border);margin-top:24px;padding-top:12px;
color:var(--text-sub);font-size:.9em;overflow-wrap:anywhere}
#rx .rx-major{width:100%;display:flex;justify-content:space-between;align-items:center;
margin-top:12px;font-weight:700;text-align:left}
#rx .rx-panel{padding:8px 0 0}
#rx .rx-field{width:100%;display:flex;justify-content:space-between;align-items:center;
gap:var(--gap);margin-top:8px;text-align:left}
#rx .rx-field:disabled{color:var(--text-sub);cursor:not-allowed}
#rx .rx-count{color:var(--text-sub);white-space:nowrap}
#rx .rx-card{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);
padding:16px;margin-top:16px;overflow-wrap:anywhere;animation:rxfade .2s ease}
#rx .rx-pending{border:1px dashed var(--text-sub);color:var(--text-sub);background:transparent}
@keyframes rxfade{from{opacity:0}to{opacity:1}}
#rx .rx-card-head{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
#rx .rx-icon{width:40px;height:40px;border-radius:50%;background:var(--accent);
color:var(--accent-text);display:inline-flex;align-items:center;justify-content:center;
font-weight:700;flex:none}
#rx .rx-org{font-size:.8em;border:1px solid var(--border);border-radius:999px;padding:0 .6em;
color:var(--text-sub)}
#rx .rx-title{color:var(--text-sub)}
#rx .rx-lang{font-size:.85em;color:var(--text-sub)}
#rx .rx-reason-h{font-weight:700;margin-top:12px}
#rx .rx-x{display:inline-flex;align-items:center;justify-content:center;min-height:48px;
background:var(--accent);color:var(--accent-text);border-radius:var(--radius);
padding:.6em 1.4em;text-decoration:none;font-weight:700;margin-top:12px}
#rx .rx-x:hover{text-decoration:none;opacity:.9}
#rx .rx-handle,#rx .rx-verified{color:var(--text-sub);font-size:.9em}
#rx .rx-crumb{color:var(--text-sub);font-size:.95em}
#rx .rx-error{background:var(--error-bg);color:var(--error-text);
border:1px solid var(--error-text);border-radius:var(--radius);padding:12px 16px}
#rx .rx-note{color:var(--text-sub);font-size:.95em;margin-top:16px}
#rx .rx-live{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);
white-space:nowrap}
#rx .rx-overlay{position:fixed;inset:0;background:rgba(0,0,0,.5);display:flex;
align-items:center;justify-content:center;padding:16px;z-index:50}
#rx .rx-dialog{background:var(--surface);color:var(--text);border-radius:var(--radius);
max-width:640px;width:100%;max-height:90vh;overflow:auto;padding:20px;overflow-wrap:anywhere}
#rx .rx-dialog h2{font-size:20px;margin-bottom:.5em}
#rx .rx-dialog h3{font-size:16px;margin:1em 0 .2em}
@media (prefers-reduced-motion:reduce){#rx *{animation:none!important;transition:none!important}}
"""

JS = r"""
const CONFIG = {"SITE_TITLE": "研究分野から探す 有識者Xガイド", "DATA_VERIFIED_DATE": "2026-12-23", "CONTACT": "【人が決める：取り下げ・訂正の連絡先（メールアドレスまたは問い合わせフォームURL）】", "TARGET_PER_FIELD": 10, "HUMAN_VERIFIER_REQUIRED": false};
const MAJORS = [{"id": "m-ai", "name": "AI"}, {"id": "m-soc", "name": "経済・ビジネス"}, {"id": "m-sci", "name": "宇宙・地球"}];
const FIELDS = [{"id": "genai", "major": "m-ai", "name": "生成AI・大規模言語モデル", "desc": "文章や画像を生み出すAIと大規模言語モデルの動向・使い方に関する分野です。"}, {"id": "ai-ml", "major": "m-ai", "name": "機械学習・深層学習の研究", "desc": "モデルや学習手法など、AI技術そのものの研究に関する情報が得られる分野です。"}, {"id": "macro", "major": "m-soc", "name": "経済・経済政策", "desc": "景気、物価、財政・金融政策、労働や成長など経済全体の動きに関する分野です。"}, {"id": "mkt", "major": "m-soc", "name": "マーケティング", "desc": "顧客理解、ブランド、販売の考え方と実践に関する分野です。"}, {"id": "cosmo", "major": "m-sci", "name": "宇宙・天文学", "desc": "宇宙の成り立ち、天体の観測・研究、宇宙開発・探査に関する分野です。"}, {"id": "climate", "major": "m-sci", "name": "気候変動", "desc": "地球温暖化の科学と、その影響・対策に関する分野です。"}];
const PEOPLE = [{"id": "p-hillbig", "name": "岡野原 大輔", "kind": "個人", "title": "Preferred Networks 共同創業者、代表取締役社長", "affiliation": "", "handle": "hillbig", "profileUrl": "https://hillbig.github.io", "reason": "深層学習・AIの分野で、研究と事業に携わっています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["genai"]}, {"id": "p-chokkanorg", "name": "岡崎 直観", "kind": "個人", "title": "東京科学大学情報理工学院情報工学系 教授", "affiliation": "", "handle": "chokkanorg", "profileUrl": "https://chokkan.org/index.ja.html", "reason": "自然言語処理・大規模言語モデルを研究しています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["genai", "ai-ml"]}, {"id": "p-matsuo_lab", "name": "松尾・岩澤研究室", "kind": "組織", "title": "東京大学の研究室", "affiliation": "", "handle": "Matsuo_Lab", "profileUrl": "https://weblab.t.u-tokyo.ac.jp/", "reason": "LLMを含むAI研究や講座の情報を公開しています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["genai"]}, {"id": "p-karpathy", "name": "Andrej Karpathy", "kind": "個人", "title": "AI researcher", "affiliation": "", "handle": "karpathy", "profileUrl": "https://karpathy.ai", "reason": "ニューラルネットワークとLLMの仕組みを解説する教材を公開しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["genai"]}, {"id": "p-rasbt", "name": "Sebastian Raschka", "kind": "個人", "title": "ML/AI researcher and author", "affiliation": "", "handle": "rasbt", "profileUrl": "https://magazine.sebastianraschka.com/about", "reason": "LLMの実装や論文の解説を、コード付きで公開しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["genai"]}, {"id": "p-simonw", "name": "Simon Willison", "kind": "個人", "title": "Developer and blogger", "affiliation": "", "handle": "simonw", "profileUrl": "https://simonwillison.net/about/", "reason": "LLMの使い方や挙動についての記事を公開しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["genai"]}, {"id": "p-emollick", "name": "Ethan Mollick", "kind": "個人", "title": "Faculty, The Wharton School, University of Pennsylvania", "affiliation": "", "handle": "emollick", "profileUrl": "https://www.oneusefulthing.org/about", "reason": "生成AIの仕事・教育での活用を研究しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["genai"]}, {"id": "p-lilianweng", "name": "Lilian Weng", "kind": "個人", "title": "Researcher", "affiliation": "", "handle": "lilianweng", "profileUrl": "https://lilianweng.github.io", "reason": "LLMエージェントやプロンプト、強化学習などをまとめたブログを公開しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["genai"]}, {"id": "p-chipro", "name": "Chip Huyen", "kind": "個人", "title": "AI/ML writer and engineer", "affiliation": "", "handle": "chipro", "profileUrl": "https://huyenchip.com", "reason": "生成AIアプリの運用や評価について書いています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["genai"]}, {"id": "p-andrewyng", "name": "Andrew Ng", "kind": "個人", "title": "Founder of DeepLearning.AI／Adjunct Professor, Stanford University", "affiliation": "", "handle": "AndrewYNg", "profileUrl": "https://www.andrewng.org", "reason": "機械学習とオンライン教育に取り組み、教育コースを提供しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["genai"]}, {"id": "p-ymatsuo", "name": "松尾 豊", "kind": "個人", "title": "東京大学大学院工学系研究科 教授", "affiliation": "", "handle": "ymatsuo", "profileUrl": "https://ymatsuo.com/", "reason": "深層学習を中心とする人工知能を研究しています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["ai-ml"]}, {"id": "p-hirokatukataoka", "name": "片岡 裕雄", "kind": "個人", "title": "産業技術総合研究所 チーフシニアリサーチャー", "affiliation": "", "handle": "hirokatukataoka", "profileUrl": "https://hirokatsukataoka.net/", "reason": "画像認識・深層学習を研究しています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["ai-ml"]}, {"id": "p-yoshua_bengio", "name": "Yoshua Bengio（ヨシュア・ベンジオ）", "kind": "個人", "title": "Professor of Computer Science, Université de Montréal／Founder of Mila", "affiliation": "", "handle": "Yoshua_Bengio", "profileUrl": "https://yoshuabengio.org/profile/", "reason": "深層学習の基礎研究を行っています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["ai-ml"]}, {"id": "p-danqi_chen", "name": "Danqi Chen", "kind": "個人", "title": "Associate Professor of Computer Science, Princeton University", "affiliation": "", "handle": "danqi_chen", "profileUrl": "https://www.cs.princeton.edu/~danqic/", "reason": "言語モデルと自然言語処理を研究しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["ai-ml"]}, {"id": "p-kchonyc", "name": "Kyunghyun Cho（キョンヒョン・チョ）", "kind": "個人", "title": "Professor, Courant Institute and Center for Data Science, New York University", "affiliation": "", "handle": "kchonyc", "profileUrl": "https://kyunghyuncho.me/", "reason": "機械学習・深層学習を研究しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["ai-ml"]}, {"id": "p-ch402", "name": "Chris Olah（クリス・オラー）", "kind": "個人", "title": "Co-founder of Anthropic", "affiliation": "", "handle": "ch402", "profileUrl": "https://colah.github.io/about.html", "reason": "ニューラルネットワークの解釈可能性を研究しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["ai-ml"]}, {"id": "p-seb_ruder", "name": "Sebastian Ruder（セバスチャン・ルーダー）", "kind": "個人", "title": "Researcher", "affiliation": "", "handle": "seb_ruder", "profileUrl": "https://ruder.io/", "reason": "自然言語処理と転移学習の解説記事を公開しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["ai-ml"]}, {"id": "p-davidduvenaud", "name": "David Duvenaud（デイビッド・デュブノー）", "kind": "個人", "title": "Researcher, University of Toronto", "affiliation": "", "handle": "DavidDuvenaud", "profileUrl": "https://www.cs.toronto.edu/~duvenaud/", "reason": "確率的深層モデルを研究しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["ai-ml"]}, {"id": "p-yoavartzi", "name": "Yoav Artzi（ヨアブ・アルツィ）", "kind": "個人", "title": "Associate Professor, Department of Computer Science and Cornell Tech, Cornell University", "affiliation": "", "handle": "yoavartzi", "profileUrl": "https://yoavartzi.com/", "reason": "自然言語処理と機械学習を研究しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["ai-ml"]}, {"id": "p-sy_mc", "name": "山口慎太郎", "kind": "個人", "title": "東京大学 教授（経済学）", "affiliation": "", "handle": "sy_mc", "profileUrl": "https://shintaroyamaguchi.github.io/", "reason": "労働・家族の経済学を研究しています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["macro"]}, {"id": "p-yukionoguchi10", "name": "野口悠紀雄", "kind": "個人", "title": "経済学者", "affiliation": "", "handle": "yukionoguchi10", "profileUrl": "https://note.com/yukionoguchi", "reason": "日本経済・金融について執筆しています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["macro"]}, {"id": "p-yagena", "name": "安田洋祐", "kind": "個人", "title": "経済学者", "affiliation": "", "handle": "yagena", "profileUrl": "https://yagena.github.io/", "reason": "ミクロ経済学・ゲーム理論を研究しています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["macro"]}, {"id": "p-dacemoglumit", "name": "Daron Acemoglu", "kind": "個人", "title": "Faculty, Department of Economics, MIT", "affiliation": "", "handle": "DAcemogluMIT", "profileUrl": "https://economics.mit.edu/people/faculty/daron-acemoglu", "reason": "制度・成長・技術と経済を研究しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["macro"]}, {"id": "p-benbernanke", "name": "Ben Bernanke", "kind": "個人", "title": "Researcher, Brookings Institution", "affiliation": "", "handle": "BenBernanke", "profileUrl": "https://www.brookings.edu/people/ben-s-bernanke/", "reason": "金融政策・マクロ経済を研究しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["macro"]}, {"id": "p-ojblanchard1", "name": "Olivier Blanchard", "kind": "個人", "title": "Economist, Peterson Institute for International Economics (PIIE)", "affiliation": "", "handle": "ojblanchard1", "profileUrl": "https://www.piie.com/experts/senior-research-staff/olivier-blanchard", "reason": "マクロ経済学を研究しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["macro"]}, {"id": "p-davidautor", "name": "David Autor", "kind": "個人", "title": "Faculty, Department of Economics, MIT", "affiliation": "", "handle": "davidautor", "profileUrl": "https://economics.mit.edu/people/faculty/david-h-autor", "reason": "労働市場と技術・貿易の影響を研究しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["macro"]}, {"id": "p-chadjonesecon", "name": "Chad Jones", "kind": "個人", "title": "Economist, Stanford University", "affiliation": "", "handle": "ChadJonesEcon", "profileUrl": "https://web.stanford.edu/~chadj/", "reason": "経済成長論を研究しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["macro"]}, {"id": "p-jasonfurman", "name": "Jason Furman", "kind": "個人", "title": "Economist, Peterson Institute for International Economics (PIIE)", "affiliation": "", "handle": "jasonfurman", "profileUrl": "https://www.piie.com/experts/senior-research-staff/jason-furman", "reason": "マクロ経済政策を研究しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["macro"]}, {"id": "p-kclausing", "name": "Kimberly Clausing", "kind": "個人", "title": "Economist, Peterson Institute for International Economics (PIIE)", "affiliation": "", "handle": "kclausing", "profileUrl": "https://www.piie.com/experts/senior-research-staff/kimberly-clausing", "reason": "税・貿易政策を研究しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["macro"]}, {"id": "p-prcnaoj", "name": "国立天文台", "kind": "組織", "title": "国立天文台（NAOJ）", "affiliation": "", "handle": "prcnaoj", "profileUrl": "https://www.nao.ac.jp/", "reason": "天文台として、天文学の観測・研究を行っています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["cosmo"]}, {"id": "p-jaxa_jp", "name": "宇宙航空研究開発機構", "kind": "組織", "title": "宇宙航空研究開発機構（JAXA）", "affiliation": "", "handle": "JAXA_jp", "profileUrl": "https://www.jaxa.jp/", "reason": "日本の宇宙開発を担う機関として、宇宙開発プロジェクトを手がけています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["cosmo"]}, {"id": "p-isas_jaxa", "name": "宇宙科学研究所", "kind": "組織", "title": "JAXA 宇宙科学研究所（ISAS）", "affiliation": "", "handle": "ISAS_JAXA", "profileUrl": "https://www.isas.jaxa.jp/", "reason": "探査機・天文衛星など、宇宙科学ミッションを手がけています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["cosmo"]}, {"id": "p-aki_hoshide", "name": "星出彰彦", "kind": "個人", "title": "JAXA 宇宙飛行士", "affiliation": "", "handle": "Aki_Hoshide", "profileUrl": "https://iss.jaxa.jp/astro/hoshide/", "reason": "JAXAの宇宙飛行士として、有人宇宙活動に携わっています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["cosmo"]}, {"id": "p-astro_satoshi", "name": "古川聡", "kind": "個人", "title": "JAXA 宇宙飛行士", "affiliation": "", "handle": "Astro_Satoshi", "profileUrl": "https://iss.jaxa.jp/astro/furukawa/", "reason": "JAXAの宇宙飛行士として、有人宇宙活動に携わっています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["cosmo"]}, {"id": "p-astro_onishi", "name": "大西卓哉", "kind": "個人", "title": "JAXA 宇宙飛行士", "affiliation": "", "handle": "Astro_Onishi", "profileUrl": "https://iss.jaxa.jp/astro/onishi/", "reason": "JAXAの宇宙飛行士として、有人宇宙活動に携わっています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["cosmo"]}, {"id": "p-astrokatie", "name": "Katie Mack（ケイティ・マック）", "kind": "個人", "title": "Physicist (cosmology / astrophysics)", "affiliation": "", "handle": "astrokatie", "profileUrl": "https://astrokatie.com", "reason": "宇宙論・天体物理を研究しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["cosmo"]}, {"id": "p-chrislintott", "name": "Chris Lintott（クリス・リントット）", "kind": "個人", "title": "Professor, University of Oxford Department of Physics", "affiliation": "", "handle": "chrislintott", "profileUrl": "https://www.physics.ox.ac.uk/our-people/lintott", "reason": "オックスフォード大学物理学科の教授で、天文学に携わっています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["cosmo"]}, {"id": "p-alanstern", "name": "Alan Stern（アラン・スターン）", "kind": "個人", "title": "Planetary scientist (New Horizons)", "affiliation": "", "handle": "AlanStern", "profileUrl": "https://alanstern.space/about/", "reason": "惑星科学を研究し、探査機ニュー・ホライズンズに関わっています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["cosmo"]}, {"id": "p-starstryder", "name": "Pamela Gay（パメラ・ゲイ）", "kind": "個人", "title": "Astronomer and technologist", "affiliation": "", "handle": "starstryder", "profileUrl": "https://www.starstryder.com", "reason": "天文学を専門とし、メディアを通じた天文学の普及に取り組んでいます。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["cosmo"]}, {"id": "p-nies_jp", "name": "国立環境研究所", "kind": "組織", "title": "国立環境研究所（NIES）公式", "affiliation": "", "handle": "NIES_JP", "profileUrl": "https://www.nies.go.jp/", "reason": "気候変動を含む地球環境を研究しています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["climate"]}, {"id": "p-jma_kenkyusho", "name": "気象研究所", "kind": "組織", "title": "気象庁 気象研究所 公式", "affiliation": "", "handle": "JMA_Kenkyusho", "profileUrl": "https://www.mri-jma.go.jp/", "reason": "気象・気候を研究しています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["climate"]}, {"id": "p-utokyo_aori", "name": "東京大学 大気海洋研究所", "kind": "組織", "title": "東京大学大気海洋研究所 公式", "affiliation": "", "handle": "UTokyo_AORI", "profileUrl": "https://www.aori.u-tokyo.ac.jp/staff/index.html", "reason": "気候システムなどを研究しています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["climate"]}, {"id": "p-seitaemori", "name": "江守正多", "kind": "個人", "title": "東京大学大学院総合文化研究科 江守研究室 教授", "affiliation": "", "handle": "seitaemori", "profileUrl": "https://webpark2354.sakura.ne.jp/notice/", "reason": "気候変動問題を研究しています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "要確認", "fields": ["climate"]}, {"id": "p-hausfath", "name": "Zeke Hausfather（ジーク・ハウスファーザー）", "kind": "個人", "title": "Climate scientist", "affiliation": "", "handle": "hausfath", "profileUrl": "https://zekehausfather.com/", "reason": "地球温暖化の観測と将来予測を研究しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["climate"]}, {"id": "p-ed_hawkins", "name": "Ed Hawkins（エド・ホーキンス）", "kind": "個人", "title": "Climate scientist (Climate Lab Book)", "affiliation": "", "handle": "ed_hawkins", "profileUrl": "https://www.climate-lab-book.ac.uk/", "reason": "気候データの可視化（ウォーミング・ストライプス）を手がけています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["climate"]}, {"id": "p-hannahritchie", "name": "Hannah Ritchie（ハンナ・リッチー）", "kind": "個人", "title": "Team member, Our World in Data", "affiliation": "", "handle": "_HannahRitchie", "profileUrl": "https://ourworldindata.org/team/hannah-ritchie", "reason": "気候・環境問題をデータで解説しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["climate"]}, {"id": "p-climateofgavin", "name": "Gavin Schmidt", "kind": "個人", "title": "Climate modeler, NASA Goddard Institute for Space Studies (RealClimate contributor)", "affiliation": "", "handle": "ClimateOfGavin", "profileUrl": "https://www.realclimate.org/index.php/archives/2004/12/gavin-schmidt/", "reason": "気候モデルを研究しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["climate"]}, {"id": "p-copernicusecmwf", "name": "Copernicus Climate Change Service (C3S)", "kind": "組織", "title": "Copernicus気候変動サービス（ECMWF運営）", "affiliation": "", "handle": "CopernicusECMWF", "profileUrl": "https://climate.copernicus.eu", "reason": "気候観測データや月次の気候状況を公開しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["climate"]}, {"id": "p-wmo", "name": "World Meteorological Organization (WMO)", "kind": "組織", "title": "世界気象機関", "affiliation": "", "handle": "WMO", "profileUrl": "https://wmo.int", "reason": "気候・気象に関する国際協力を担っています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["climate"]}, {"id": "p-metoffice", "name": "Met Office", "kind": "組織", "title": "Met Office, the UK's national weather service", "affiliation": "", "handle": "metoffice", "profileUrl": "https://www.metoffice.gov.uk", "reason": "英国の国立気象機関として、気象と気候に関する情報を発信しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["climate"]}, {"id": "p-tokuriki", "name": "徳力基彦", "kind": "個人", "title": "noteプロデューサー／ブロガー", "affiliation": "", "handle": "tokuriki", "profileUrl": "https://note.com/tokuriki", "reason": "企業のSNS・note活用の啓発に携わっています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["mkt"]}, {"id": "p-masanorikanda", "name": "神田昌典", "kind": "個人", "title": "マーケティング分野の実務家・著者", "affiliation": "", "handle": "masanorikanda", "profileUrl": "https://www.kandamasanori.com", "reason": "マーケティングに関する著書があります。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["mkt"]}, {"id": "p-advertimes", "name": "アドタイ（宣伝会議）", "kind": "組織", "title": "宣伝会議が運営する広告・マーケティング情報メディア", "affiliation": "", "handle": "advertimes", "profileUrl": "https://www.advertimes.com", "reason": "広告・マーケティングの業界ニュースを掲載しています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["mkt"]}, {"id": "p-jmraoffice", "name": "日本マーケティング・リサーチ協会", "kind": "組織", "title": "日本マーケティング・リサーチ協会（JMRA）", "affiliation": "", "handle": "JMRAoffice", "profileUrl": "https://www.jmra-net.or.jp", "reason": "マーケティング・リサーチ業界の協会として活動しています。", "lang": "ja", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["mkt"]}, {"id": "p-profgalloway", "name": "Scott Galloway", "kind": "個人", "title": "Professor of Marketing, NYU Stern School of Business", "affiliation": "", "handle": "profgalloway", "profileUrl": "https://www.stern.nyu.edu/faculty/bio/scott-galloway", "reason": "マーケティングを研究・教育しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["mkt"]}, {"id": "p-aaker", "name": "Jennifer Aaker", "kind": "個人", "title": "General Atlantic Professor, Stanford Graduate School of Business", "affiliation": "", "handle": "aaker", "profileUrl": "https://www.gsb.stanford.edu/faculty-research/faculty/jennifer-aaker", "reason": "消費者行動・ブランドを研究しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["mkt"]}, {"id": "p-robertcialdini", "name": "Robert Cialdini", "kind": "個人", "title": "Founder of Influence At Work／researcher and author on persuasion", "affiliation": "", "handle": "robertcialdini", "profileUrl": "https://www.robertcialdini.com", "reason": "説得・影響力を研究し、著書があります。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["mkt"]}, {"id": "p-profbyron", "name": "Byron Sharp", "kind": "個人", "title": "Professor of Marketing Science, University of South Australia／Director, Ehrenberg-Bass Institute for Marketing Science", "affiliation": "", "handle": "ProfByron", "profileUrl": "https://www.byronsharp.com", "reason": "ブランド成長を実証研究し、『How Brands Grow』を著しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["mkt"]}, {"id": "p-ehrenbergbass", "name": "Ehrenberg-Bass Institute for Marketing Science", "kind": "組織", "title": "Marketing science research institute, University of South Australia", "affiliation": "", "handle": "ehrenbergbass", "profileUrl": "https://www.marketingscience.info", "reason": "ブランド成長とマーケティングを実証研究しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["mkt"]}, {"id": "p-ama_marketing", "name": "American Marketing Association", "kind": "組織", "title": "American Marketing Association (AMA)", "affiliation": "", "handle": "ama_marketing", "profileUrl": "https://www.ama.org", "reason": "マーケティング分野の専門職・研究者団体として活動しています。", "lang": "en", "langVerified": false, "verifiedDate": "2026-12-23", "verifier": "Claude（公式ページのリンクを2回取得して確認）", "status": "確認済み", "fields": ["mkt"]}];
const HANDLE_RE = /^[A-Za-z0-9_]{1,15}$/;
let bgShown = false;
let returnHash = '';
let openMajors = new Set();
let prevScreen = '';
let prevField = null;
let aboutOpener = null;
let pendingFocus = null;
const view = document.getElementById('rx-view');
const live = document.getElementById('rx-live');
const modalRoot = document.getElementById('rx-modal');

function el(tag, cls, text) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text != null) n.textContent = text;
  return n;
}
function isDisplayable(p) {
  if (p.status !== '確認済み') return false;
  if (!HANDLE_RE.test(p.handle || '')) return false;
  if (!p.reason || !p.title || !p.name) return false;
  if (!p.verifiedDate || !p.verifier) return false;
  if (CONFIG.HUMAN_VERIFIER_REQUIRED && p.verifier.startsWith('Claude')) return false;
  return true;
}
function peopleOf(fieldId) {
  const seenId = new Set(), seenHandle = new Set(), out = [];
  for (const p of PEOPLE) {
    if (!p.fields.includes(fieldId) || !isDisplayable(p)) continue;
    const h = p.handle.toLowerCase();
    if (seenId.has(p.id) || seenHandle.has(h)) continue;
    seenId.add(p.id); seenHandle.add(h); out.push(p);
  }
  return out.slice(0, CONFIG.TARGET_PER_FIELD);
}
function validate() {
  const majorIds = new Set(MAJORS.map(m => m.id));
  const fieldIds = new Set(FIELDS.map(f => f.id));
  for (const f of FIELDS) if (!majorIds.has(f.major)) return false;
  for (const p of PEOPLE) for (const fid of p.fields) if (!fieldIds.has(fid)) return false;
  const seen = new Set();
  for (const p of PEOPLE) {
    if (seen.has(p.id)) console.warn('duplicate person id: ' + p.id);
    seen.add(p.id);
    if (!HANDLE_RE.test(p.handle || '')) console.warn('invalid handle: ' + p.id);
  }
  return true;
}
const DATA_OK = validate();

function showS01() {
  bgShown = true;
  view.textContent = '';
  view.appendChild(el('h1', null, '研究したい分野を選んでください'));
  if (!DATA_OK) {
    view.appendChild(el('p', 'rx-error',
      'データの読み込みに失敗しました。ページを再読み込みしてください。'));
    return;
  }
  view.appendChild(el('p', null,
    '分野ごとに、参考になる有識者のXアカウントをご紹介します。国内の方を先に、続いて海外の方をご紹介します。'));
  const counts = {};
  let anyField = false, anyPending = false;
  for (const f of FIELDS) {
    counts[f.id] = peopleOf(f.id).length;
    if (counts[f.id] >= 1) anyField = true; else anyPending = true;
  }
  if (!anyField) {
    view.appendChild(el('p', null, '現在準備中です。公開までしばらくお待ちください。'));
    return;
  }
  for (const m of MAJORS) {
    const subs = FIELDS.filter(f => f.major === m.id);
    const x = subs.filter(f => counts[f.id] >= 1).length;
    const btn = el('button', 'rx-major');
    btn.type = 'button';
    btn.appendChild(el('span', null, m.name));
    btn.appendChild(el('span', 'rx-count', x + '/' + subs.length));
    const panel = el('div', 'rx-panel');
    panel.id = 'rx-panel-' + m.id;
    btn.setAttribute('aria-controls', panel.id);
    const setOpen = open => {
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      panel.hidden = !open;
      if (open) openMajors.add(m.id); else openMajors.delete(m.id);
    };
    for (const f of subs) {
      const n = counts[f.id];
      const fb = el('button', 'rx-field');
      fb.type = 'button';
      fb.appendChild(el('span', null, f.name));
      if (n >= 1) {
        fb.appendChild(el('span', 'rx-count',
          Math.min(n, CONFIG.TARGET_PER_FIELD) + '名'));
        fb.addEventListener('click', () => { location.hash = f.id; });
      } else {
        fb.disabled = true;
        fb.setAttribute('aria-disabled', 'true');
        fb.appendChild(el('span', 'rx-count', '準備中'));
      }
      panel.appendChild(fb);
    }
    btn.addEventListener('click', () => setOpen(panel.hidden));
    view.appendChild(btn);
    view.appendChild(panel);
    setOpen(openMajors.has(m.id));
  }
  if (anyPending) {
    view.appendChild(el('p', 'rx-note', '現在、準備中の分野があります。順次追加します。'));
  }
}

function backButton() {
  const b = el('button', null, '← 別の分野を選ぶ');
  b.type = 'button';
  b.addEventListener('click', () => { location.hash = ''; });
  return b;
}
function card(p) {
  const c = el('section', 'rx-card');
  const head = el('div', 'rx-card-head');
  const icon = el('span', 'rx-icon', p.name.charAt(0));
  icon.setAttribute('aria-hidden', 'true');
  head.appendChild(icon);
  head.appendChild(el('h2', null, p.name));
  if (p.kind === '組織') head.appendChild(el('span', 'rx-org', '組織'));
  c.appendChild(head);
  c.appendChild(el('p', 'rx-title',
    p.affiliation ? p.title + ' ' + p.affiliation : p.title));
  if (p.langVerified) {
    c.appendChild(el('p', 'rx-lang', p.lang === 'ja' ? '日本語' : '英語'));
  }
  c.appendChild(el('p', 'rx-reason-h', 'なぜおすすめか'));
  c.appendChild(el('p', null, p.reason));
  const a = el('a', 'rx-x', 'Xで見る');
  a.href = 'https://x.com/' + p.handle;
  a.target = '_blank';
  a.rel = 'noopener noreferrer';
  a.setAttribute('aria-label', p.name + 'のXを新しいタブで開く');
  c.appendChild(a);
  c.appendChild(el('p', 'rx-handle', '@' + p.handle));
  c.appendChild(el('p', 'rx-verified', '確認日 ' + p.verifiedDate));
  return c;
}
function showS02(f, list) {
  bgShown = true;
  const major = MAJORS.find(m => m.id === f.major);
  view.textContent = '';
  view.appendChild(backButton());
  view.appendChild(el('p', 'rx-crumb', major.name + ' ＞ ' + f.name));
  const h1 = el('h1', null, f.name + 'のおすすめアカウント');
  h1.tabIndex = -1;
  view.appendChild(h1);
  view.appendChild(el('p', null, f.desc));
  const n = list.length;
  if (n === 0) {
    view.appendChild(el('p', null, 'この分野は準備中です。'));
    view.appendChild(el('p', null, '確認が取れた有識者から順に追加します。'));
    const b = el('button', null, '別の分野を選ぶ');
    b.type = 'button';
    b.addEventListener('click', () => { location.hash = ''; });
    view.appendChild(b);
  } else {
    view.appendChild(el('p', null, n >= CONFIG.TARGET_PER_FIELD
      ? CONFIG.TARGET_PER_FIELD + '名をご紹介します'
      : '現在 ' + n + '名をご紹介できます（あと' +
        (CONFIG.TARGET_PER_FIELD - n) + '名は準備中です）'));
    for (const p of list) view.appendChild(card(p));
    if (n < CONFIG.TARGET_PER_FIELD) {
      const pend = el('section', 'rx-card rx-pending',
        'あと' + (CONFIG.TARGET_PER_FIELD - n) +
        '名は準備中です。確認が取れた方から追加します。');
      view.appendChild(pend);
    }
    view.appendChild(el('p', 'rx-note',
      '掲載は各アカウントの発言内容を保証するものではありません。' +
      'リンク先のプロフィールで最新の状況をご確認ください。' +
      '開かない場合は、ブラウザのポップアップ設定をご確認ください。'));
    const b2 = el('button', null, '別の分野を選ぶ');
    b2.type = 'button';
    b2.addEventListener('click', () => { location.hash = ''; });
    view.appendChild(b2);
  }
  live.textContent = f.name + 'を表示しました（' + n + '名）';
  window.scrollTo(0, 0);
  h1.focus();
}

function openAbout() {
  modalRoot.textContent = '';
  const overlay = el('div', 'rx-overlay');
  const dialog = el('div', 'rx-dialog');
  dialog.setAttribute('role', 'dialog');
  dialog.setAttribute('aria-modal', 'true');
  dialog.setAttribute('aria-labelledby', 'rx-about-title');
  const h = el('h2', null, 'このサイトについて');
  h.id = 'rx-about-title';
  h.tabIndex = -1;
  dialog.appendChild(h);
  const items = [
    ['掲載基準',
     '次の条件で掲載する方を選んでいます。(1) 所属機関・公式サイト・著書の著者ページなど、' +
     '本人のものと確認できるページからXアカウントへのリンクがあること。' +
     '(2) アカウントが凍結・削除されておらず、直近6か月以内に投稿があること' +
     '（この確認は人が行い、確認が済んだ方から順に反映します）。' +
     '(3) その分野の専門性が、所属・業績などの公開情報で確認できること。確認できない方は掲載しません。'],
    ['データの確認日',
     CONFIG.DATA_VERIFIED_DATE + ' に確認しました。アカウントの状況は変わることがあります。'],
    ['ご注意',
     '掲載は各アカウントの発言内容を保証するものではありません。' +
     '投稿の内容は本人の見解であり、当サイトの見解ではありません。'],
    ['掲載の取り下げ・訂正',
     '掲載されている方ご本人、または関係者の方からのお申し出があれば、掲載を取り下げます。' +
     'ご連絡先: ' + CONFIG.CONTACT],
  ];
  for (const [t, body] of items) {
    dialog.appendChild(el('h3', null, t));
    dialog.appendChild(el('p', null, body));
  }
  const close = el('button', null, '閉じる');
  close.type = 'button';
  close.addEventListener('click', closeAbout);
  dialog.appendChild(close);
  overlay.appendChild(dialog);
  modalRoot.appendChild(overlay);
  dialog.addEventListener('keydown', e => {
    if (e.key === 'Escape') { closeAbout(); return; }
    if (e.key !== 'Tab') return;
    const focusables = dialog.querySelectorAll('button, a[href], [tabindex="-1"]');
    if (!focusables.length) return;
    const first = focusables[0], last = focusables[focusables.length - 1];
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault(); last.focus();
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault(); first.focus();
    }
  });
  h.focus();
}
function closeAbout() {
  modalRoot.textContent = '';
  pendingFocus = aboutOpener;
  location.hash = returnHash;
}

function render() {
  const id = location.hash.replace('#', '');
  if (id === 'about') {
    if (!bgShown) { showS01(); prevScreen = 's01'; }
    openAbout();
    return;
  }
  modalRoot.textContent = '';
  returnHash = id;
  const f = FIELDS.find(x => x.id === id);
  if (!f) {
    if (prevScreen === 'field' && prevField) {
      openMajors = new Set([prevField.major]);
    }
    showS01();
    prevScreen = 's01';
  } else {
    showS02(f, peopleOf(f.id));
    prevScreen = 'field';
    prevField = f;
  }
  if (pendingFocus) { pendingFocus.focus(); pendingFocus = null; }
}

document.getElementById('rx-sitename').textContent = CONFIG.SITE_TITLE;
document.getElementById('rx-foot').textContent =
  '掲載データの確認日: ' + CONFIG.DATA_VERIFIED_DATE +
  '／各アカウントの発言内容を保証するものではありません。' +
  '／掲載の取り下げ・訂正のご連絡: ' + CONFIG.CONTACT;
const aboutBtn = document.getElementById('rx-about-btn');
aboutBtn.addEventListener('click', () => {
  aboutOpener = aboutBtn;
  location.hash = 'about';
});
window.addEventListener('hashchange', render);
render();
"""

DESC = ("生成AI、機械学習、経済、マーケティング、宇宙・天文学、気候変動の6分野から、"
        "参考になる有識者のXアカウントを分野ごとに最大10名、肩書きと選定理由つきで紹介します。")


def register(ctx):
    def build(site):
        body = (
            '<link rel="icon" href="data:,">'
            f"<style>{CSS}</style>"
            '<div id="rx">'
            '<div class="rx-head"><span class="rx-sitename" id="rx-sitename"></span>'
            '<button type="button" class="rx-about-btn" id="rx-about-btn">'
            "このサイトについて</button></div>"
            '<div id="rx-view"></div>'
            '<p class="rx-live" id="rx-live" aria-live="polite"></p>'
            '<div class="rx-foot" id="rx-foot"></div>'
            '<div id="rx-modal"></div>'
            "</div>"
            "<noscript><p>このページの表示にはJavaScriptが必要です。"
            "ブラウザの設定で有効にしてください。</p></noscript>"
            + f"<script>{JS}</script>"
        )
        return {"index.html": ctx["page"](
            site, "研究分野から探す 有識者Xガイド", DESC, body, "",
            hub="study",
            full_title="研究分野から探す 有識者Xガイド | くらしデータラボ")}
    site = {"slug": "researcher-x", "name": "研究分野から探す 有識者Xガイド",
            "build": build, "needs": None,
            "source": "本人または所属機関の公式ページでXアカウントへのリンクを確認した掲載データ"
                      "（確認日 2026-12-23）",
            "licence": "掲載基準をページ内に表示",
            "note": "各アカウントの発言内容を保証するものではありません。"
                    "リンク先のプロフィールで最新の状況をご確認ください。"}
    desc = {"researcher-x": ("研究分野から探す 有識者Xガイド",
                             "生成AI・経済・宇宙など6分野の有識者Xアカウントを最大10名ずつ紹介")}
    return [site], desc
