#!/usr/bin/env python3
"""Common static-site builder for the 130-site project. Stdlib only.

Guarantees enforced at build time (build fails rather than shipping a bad page):
- 「広告・PRを含みます」 disclosure on every page
- data source + licence attribution in every footer
- sitemap.xml / robots.txt / JSON-LD structured data
- page-weight budget (HTML < 100KB) and internal-link check
- if a data snapshot is missing, that site is skipped (previous deploy stays live)
"""
import html, json, math, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).parent
DATA, DIST = ROOT / "data", ROOT / "dist"
BASE = "https://kurashidatalab.com"
GTM_ID = "GTM-TQ5J6KHQ"  # set to GTM-XXXXXXX to enable Google Tag Manager (GA4 via GTM)
ADSENSE_HEAD = ('<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js'
                '?client=ca-pub-2861904565838264" crossorigin="anonymous"></script>')

# 非公開ページ（2026-12-24）: 生成・一覧・カテゴリ・sitemap・llms.txt・関連リンク・
# ポップアップ誘導・アフィリエイトから外し、既存URLはトップへ301する。
HIDDEN_SLUGS = frozenset({
    "line-block-rate-finder",
    "line-emoji-adjust",
    "line-friend-link-check",
    "line-haishin-check",
    "line-richmenu-maker",
    "line-send-time",
    "line-shindan-scenario",
    "line-stamp-resizer",
    "line-test-script",
    "step-delivery-timeline",
    "url-mock",
})

# AdSense再申請対応(2027-01-02, 運営者承認): 占いの派生ページはURLを残したまま
# noindex,follow + canonicalを親ページへ寄せ、sitemap/llms/カテゴリ一覧から外す。
def fortune_parent(slug):
    if not slug or slug in ("yume-uranai","numerology","kyusei","tarot","kichijitsu","yakudoshi"): return None
    for pre,parent in (("lifepath-","numerology"),("kyusei-","kyusei"),("tarot-","tarot"),
                       ("yume-","yume-uranai"),("kichijitsu-2","kichijitsu"),("yakudoshi-2","yakudoshi")):
        if slug.startswith(pre): return parent
    return None
def is_noindex(slug): return fortune_parent(slug) is not None

CSS = (
 ":root{color-scheme:light;--ink:#0f1111;--sub:#565959;--line:#d5d9d9;--accent:#007185;--accent-d:#005a6a;"
 "--btn:#ffd814;--btn-h:#f7ca00;--bg:#eaeded;--card:#fff;--radius:8px}"
 "*{box-sizing:border-box}"
 "body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','Hiragino Kaku Gothic ProN','Noto Sans JP',sans-serif;"
 "margin:0;background:var(--bg);color:var(--ink);line-height:1.65;font-size:16px;-webkit-font-smoothing:antialiased}"
 "a{color:var(--accent);text-decoration:none}a:hover{color:#c7511f;text-decoration:underline}"
 "header.site{background:#131921;color:#fff;padding:.55rem 1rem;display:flex;flex-wrap:wrap;gap:.4rem 1.2rem;align-items:center}"
 "header.site .brand{color:#fff;font-weight:700;font-size:1.15rem}"
 "header.site .brand:hover{color:#fff;text-decoration:none;outline:1px solid #fff;outline-offset:3px}"
 "header.site nav{font-size:.9rem;color:#ccc}header.site nav a{color:#fff}"
 ".pr{margin:0;font-size:.78rem;color:#f3a847;border:1px solid #f3a847;border-radius:4px;padding:.1rem .45rem}"
 "main{max-width:62rem;margin:0 auto;padding:1rem}"
 "article{background:var(--card);border-radius:var(--radius);padding:1.4rem 1.6rem 1.8rem;"
 "box-shadow:0 1px 2px rgba(15,17,17,.08)}"
 "h1{font-size:1.55rem;line-height:1.35;margin:.2rem 0 .7rem;font-weight:700}"
 "h2{font-size:1.18rem;margin:1.8rem 0 .6rem;padding-bottom:.35rem;border-bottom:1px solid var(--line);font-weight:700}"
 "h3{font-size:1.02rem;margin:1.3rem 0 .45rem;font-weight:700}"
 "p{margin:.55rem 0}.summary{color:var(--sub);font-size:1.02rem;margin-bottom:1rem}"
 "table{border-collapse:collapse;width:100%;font-size:.95rem}"
 "td,th{border:1px solid var(--line);padding:.45rem .6rem;text-align:left;vertical-align:top}"
 "th{background:#f0f2f2;font-weight:700}"
 ".twrap{overflow-x:auto;margin:.7rem 0}"
 "label{display:inline-block;margin:.25rem 0;font-weight:600;font-size:.95rem}"
 "input,select,textarea{padding:.55rem .7rem;margin:.2rem 0;min-height:44px;font-size:1rem;"
 "border:1px solid #888c8c;border-radius:6px;background:#fff;color:var(--ink);max-width:100%}"
 "input:focus,select:focus,textarea:focus{outline:3px solid #c7e8ee;border-color:var(--accent)}"
 "input[type=checkbox],input[type=radio]{min-height:auto;width:1.15rem;height:1.15rem;vertical-align:-.2rem}"
 "button{padding:.55rem 1.4rem;min-height:44px;min-width:44px;cursor:pointer;font-size:.98rem;"
 "background:var(--btn);border:1px solid #fcd200;border-radius:999px;color:var(--ink);"
 "box-shadow:0 2px 5px rgba(213,217,217,.5)}"
 "button:hover{background:var(--btn-h)}button:active{background:#f0b800}"
 ".result{font-weight:700;font-size:1.2rem;display:block;margin:.7rem 0;color:#b12704}"
 "#r{margin:.8rem 0}#r:empty{margin:0}"
 ".cards{list-style:none;padding:0;margin:.6rem 0 1.2rem;display:grid;gap:.8rem}"
 ".cards a{display:block;background:#fff;border:1px solid var(--line);border-radius:var(--radius);"
 "padding:.95rem 1.05rem;color:var(--ink);height:100%;transition:box-shadow .15s}"
 ".cards a:hover{text-decoration:none;box-shadow:0 2px 8px rgba(15,17,17,.14)}"
 ".cards strong{display:block;font-size:1.05rem;margin-bottom:.25rem;color:var(--accent)}"
 ".cards a:hover strong{color:#c7511f;text-decoration:underline}"
 ".cards span{color:var(--sub);font-size:.92rem}"
 "footer.site{margin-top:2rem;background:#232f3e;color:#ddd;padding:1.4rem 1rem;text-align:center;font-size:.88rem}"
 "footer.site a{color:#fff}footer.site p{margin:.35rem 0}"
 "ul,ol{padding-left:1.4rem}li{margin:.25rem 0}"
 "@media(max-width:640px){main{padding:.6rem}article{padding:1.1rem 1rem 1.4rem}h1{font-size:1.35rem}"
 "input,select{width:100%}input[type=checkbox],input[type=radio]{width:1.15rem}}"
 # 離脱防止ポップアップ（おすすめ記事への誘導。内部リンクのみ）
 ".kdl-pop[hidden]{display:none}"
 ".kdl-pop{position:fixed;inset:0;z-index:9999;display:flex;align-items:center;justify-content:center;padding:1rem}"
 ".kdl-pop-bg{position:absolute;inset:0;background:rgba(15,17,17,.55)}"
 ".kdl-pop-card{position:relative;background:#fff;border-radius:12px;box-shadow:0 8px 32px rgba(15,17,17,.28);"
 "width:100%;max-width:30rem;max-height:calc(100dvh - 2rem);overflow-y:auto;padding:1.4rem 1.4rem 1.2rem}"
 ".kdl-pop-card h2{margin:0 2.6rem .35rem 0;border:0;padding:0;font-size:1.25rem;color:#131921}"
 ".kdl-pop-lead{color:var(--sub);font-size:.94rem;margin:.2rem 0 .9rem}"
 ".kdl-pop-x{position:absolute;top:.55rem;right:.55rem;width:48px;height:48px;min-width:48px;min-height:48px;"
 "padding:0;border-radius:999px;background:#f0f2f2;border:1px solid var(--line);font-size:1.35rem;line-height:1;box-shadow:none}"
 ".kdl-pop-x:hover{background:#e3e6e6}"
 ".kdl-pop-list{list-style:none;padding:0;margin:0 0 1rem;display:grid;gap:.6rem}"
 ".kdl-pop-list a{display:flex;align-items:center;min-height:52px;background:#fff;border:1px solid var(--line);"
 "border-radius:var(--radius);padding:.75rem 1rem;color:var(--ink);font-weight:600}"
 ".kdl-pop-list a:hover{border-color:#f3a847;text-decoration:none;box-shadow:0 2px 8px rgba(15,17,17,.14);color:var(--ink)}"
 ".kdl-pop-cat{display:inline-flex;align-items:center;justify-content:center;min-height:48px;width:100%;"
 "background:var(--btn);border:1px solid #fcd200;border-radius:999px;color:var(--ink);font-weight:700;"
 "padding:.65rem 1.2rem;box-shadow:0 2px 5px rgba(213,217,217,.5)}"
 ".kdl-pop-cat:hover{background:var(--btn-h);color:var(--ink);text-decoration:none}"
 ".pr-tag{display:inline-block;background:#f3a847;color:#131921;font-size:.72rem;font-weight:700;padding:.05rem .4rem;border-radius:4px;margin-right:.4rem}"
".pr-note{color:var(--sub);font-size:.88rem}"
".ad-cards{display:grid;gap:.8rem;margin:.6rem 0 1.2rem}"
".ad-card{border:1px solid var(--line);border-radius:8px;padding:1rem}"
".ad-head{font-weight:700;margin:.1rem 0 .3rem}"
".ad-body{color:var(--sub);font-size:.94rem;margin:.2rem 0 .7rem}"
".ad-cta{display:inline-flex;align-items:center;min-height:44px;background:var(--btn);border-radius:999px;"
"color:var(--ink);font-weight:700;padding:.5rem 1.3rem}"
".ad-cta:hover{background:var(--btn-h);text-decoration:none}"
".ad-shop{color:var(--sub);font-size:.82rem;margin:.4rem 0 0}"
".kdl-pop-note{color:var(--sub);font-size:.82rem;text-align:center;margin:.75rem 0 0}"
 "@media(max-width:640px){.kdl-pop{padding:.6rem;align-items:flex-end}"
 ".kdl-pop-card{max-width:none;padding:1.2rem 1rem 1rem;border-radius:14px 14px 10px 10px}}"
)


def esc(x):
    return html.escape(str(x), quote=True)


# A8.net affiliate links (partnered 2026-12-21, site: くらしデータラボ)
AI_ROBOTS = ("User-agent: *\nAllow: /\nDisallow: /admin/\n\n"
             "User-agent: GPTBot\nAllow: /\nDisallow: /admin/\n\n"
             "User-agent: OAI-SearchBot\nAllow: /\nDisallow: /admin/\n\n"
             "User-agent: ChatGPT-User\nAllow: /\nDisallow: /admin/\n\n"
             "User-agent: ClaudeBot\nAllow: /\nDisallow: /admin/\n\n"
             "User-agent: Claude-SearchBot\nAllow: /\nDisallow: /admin/\n\n"
             "User-agent: Claude-User\nAllow: /\nDisallow: /admin/\n\n"
             "User-agent: Claude-Web\nAllow: /\nDisallow: /admin/\n\n"
             "User-agent: PerplexityBot\nAllow: /\nDisallow: /admin/\n\n"
             "User-agent: Google-Extended\nAllow: /\nDisallow: /admin/\n\n"
             "User-agent: CCBot\nAllow: /\nDisallow: /admin/\n\n")

CATEGORIES = [
 ("暮らし・住まい", [
   ("住まい・DIY", ["diy-calc","tsubo-tatami","curtain-size","lumen-tatami","detergent-amount","electricity-cost","dew-point","garbage-dictionary","moving-calc","moving-total-cost","aircon-replacement-total-cost","shaken-total-cost"]),
   ("お金・家計", ["tax-discount","warikan","furusato-tax","mortgage-calc","wage-convert","commuter-pass","gasoline-price","fuel-cost"]),
   ("家族・ペット", ["anniversary-counter","baby-months","due-date","pet-age","pet-lifetime-total-cost","aquarium","sleep-cycle","pure-alcohol"]),
   ("冠婚葬祭・マナー", ["manner","kanji-numbers","wedding-total-cost","funeral-form-total-cost"]),
 ]),
 ("料理・食", [
   ("料理の計算", ["cooking-measure","rice-water","bakers-percent","coffee-ratio","bbq-amount","party-drinks"]),
   ("食材・栄養", ["seasonal-food","nutrition-search","food-additives","recall"]),
 ]),
 ("天気・防災・自然", [
   ("天気・気象", ["weekly-weather","heat-index","pm25-air","typhoon-track","sea-temperature","power-supply"]),
   ("防災・災害", ["bousai-calc","earthquake-japan","earthquake-world","evacuation-map","river-water","volcano-level"]),
   ("自然・季節", ["sakura","flower-calendar","garden","nature-obs","tide","sekki-calendar"]),
 ]),
 ("旅行・おでかけ", [
   ("旅行・観光", ["onsen","castle","world-heritage","michi-no-eki","shrine-temple","festival-calendar","beach-water","sento-map"]),
   ("アウトドア", ["camp","camp-supplies","hyakumeizan","hiking-time","ski-snow","star-sky"]),
   ("移動・地図", ["bikeshare","station-search","ev-charging","wifi-spots","public-toilets","coin-laundry","coworking","library-museum"]),
 ]),
 ("エンタメ・趣味", [
   ("本・映画・アニメ", ["books","ndl-new-books","aozora-new","anime","game-sale"]),
   ("音楽・スポーツ", ["chord","bpm-calc","mlb","marathon-pace","bike-gear","tire-size"]),
   ("クイズ・雑学", ["kanji-quiz","country-quiz","periodic-table","birthstone-flower","on-this-day","wikipedia-ranking","lateral-thinking-quiz","ceremony-manners-quiz","prefecture-quiz","kanji-reading-quiz","proverb-quiz","trivia-quiz","mental-math-quiz","food-quiz","animal-quiz","business-manners-quiz","matching-app-check"]),
 ]),
 ("学び・仕事", [
   ("学習・資格", ["shikaku","drill","lessons","reading-pace","researcher-x"]),
   ("統計・データ分析", ["deviation-score","std-dev-variance","mean-median-mode","confidence-interval-mean","confidence-interval-proportion","sample-size-mean","t-test-two-sample","chi-square-test","correlation-coefficient","linear-regression","moving-average","exponential-smoothing","poisson-distribution","binomial-distribution","normal-distribution-probability","standard-normal-table","normal-percentile","z-score-standardize","coefficient-of-variation","weighted-average","geometric-harmonic-mean","percentile-quartile","bayes-update","expected-value","survey-margin-of-error","fisher-exact-test","effect-size-cohens-d","statistical-power","spearman-rank-correlation","one-way-anova"]),
   ("仕事・開発ツール", ["text-tools","json-base64","regex-tester","qr-code","password-gen","color-code","image-print-size","paper-envelope","depth-of-field","npm-trend","pypi-trend","github-trending","url-mock"]),
 ]),
 ("仕事効率化ツール", [
   ("サイト・LP作り", ["screenshot-to-html", "lp-section-breakdown", "sketch-to-wireframe", "color-font-extractor", "site-structure-compare", "first-view-compare", "mobile-preview", "button-copy-ab-maker", "form-order-planner", "sitemap-diagram", "thanks-page-maker", "faq-maker", "pricing-table-builder", "page-speed-check", "kigen-kire-check", "shindan-maker"]),
   ("画像・バナー", ["banner-resize", "remove-background", "image-compress", "image-to-text", "line-richmenu-maker", "favicon-maker", "ogp-image-maker", "color-match", "logo-clearspace-check", "qr-code-maker", "photo-product-description", "image-diff", "screenshot-annotate", "gif-maker", "alt-text-generator", "image-upscale"]),
   ("文章・コピー", ["yasashii-nihongo", "yakkiho-keihyoho-check", "headline-ideas", "yomiage-jikan", "keigo-checker", "summary-maker", "title-description-checker", "desumasu-dearu", "hyoki-yure-check", "line-emoji-adjust", "competitor-copy-analysis", "survey-free-text-sorter", "email-subject-ab", "ja-translate-localize", "ad-text-fit"]),
   ("データ・シート", ["table-to-image", "csv-mojibake-fix", "remove-duplicate-rows", "zenkaku-hankaku", "address-split", "date-format-unify", "table-join", "pdf-table-to-sheet", "sheet-diff", "formula-to-japanese", "formula-maker", "meibo-nayose", "outlier-missing-check", "graph-chooser", "unused-columns-sheets"]),
   ("計測・分析", ["weekly-numbers-reader", "ab-test-checker", "sample-size-calculator", "sales-goal-funnel", "utm-link-builder", "utm-rule-check", "tracking-tag-check", "funnel-chart", "seasonality-check", "payback-period", "report-writer", "anomaly-alert", "mail-deliverability-check"]),
   ("CS運用", ["line-test-script", "line-haishin-check", "line-block-rate-finder", "step-delivery-timeline", "inquiry-classifier", "reply-draft", "chatbot-script-maker", "line-shindan-scenario", "line-friend-link-check", "line-send-time", "segment-ideas", "coupon-max-discount", "cancel-reason-ranking", "handover-sheet"]),
   ("資料・会議・業務", ["gijiroku-seikei", "slide-summary", "slide-layout-fixer", "pdf-merge-split", "mitsumori-pdf", "contract-key-points", "task-priority", "schedule-poll", "survey-question-rewriter", "internal-glossary-maker", "folder-seiri", "batch-rename", "screen-recording-manual", "mane-build-draft"]),
 ]),
 ("AI", [
   ("プロンプト作成", ["prompt-builder","prompt-refine-check","image-prompt-builder","video-prompt-builder","code-review-prompt","debug-prompt","summary-prompt","translate-prompt","meeting-prompt","role-prompt"]),
   ("料金・容量の計算", ["token-estimator","ai-api-cost","context-fit","embedding-cost","rag-chunk-splitter","rag-cost","finetune-cost","batch-api-savings","ai-chat-cost","gpu-memory-calc"]),
   ("チェック・変換", ["prompt-injection-check","ai-output-json","markdown-table-convert","prompt-variable","few-shot-builder","system-prompt-check","ai-text-cleaner","citation-check","ai-usage-checklist","llm-eval-sheet","ai-tool-diagnosis"]),
 ]),
 ("占い", [
   ("生年月日で調べる", ["numerology","kyusei","shichusuimei","tenchusatsu","moon-sign","sukuyo","yakudoshi","birth-moon"]),
   ("カレンダー・カード", ["kichijitsu","tarot","yume-uranai"]),
   ("吉日・厄年の年別", []),
   ("九星気学の星別", []),
   ("ライフパスナンバー別", []),
   ("タロット大アルカナ別", []),
   ("夢占いの対象別", []),
 ]),
 ("業界・実務ツール", [
   ("建設・設備", ["rebar-weight","wire-ampacity","pipe-flow"]),
   ("農業・印刷・物流", ["fertilizer-calc","pesticide-dilution","print-paper","pallet-load"]),
   ("店舗・サービス", ["restaurant-fl","salon-color","torque-convert","funeral-estimate"]),
   ("経営・運用", ["rent-tsubo","takt-oee","inventory-turnover","ec-fee","ad-breakeven"]),
   ("福祉・医療周辺", ["childcare-ratio","care-staff","vet-dose","pharmacy-days"]),
 ]),
 ("暦・時間", [
   ("暦・日付", ["wareki","holiday-calc","world-holidays","rokuyo-calendar","world-clock"]),
 ]),
 ("社会・経済データ", [
   ("統計・経済", ["exchange-rate","cpi-trend","population-trend","jobs-trend","subsidy-list","law-updates"]),
   ("地域・コード早見", ["municipality-code","postal-code","area-code","size-convert","unit-convert"]),
 ]),
 ("都道府県別", [
   ("都道府県別一覧", ["pref-power-spot","pref-accidents","pref-engi-shops","pref-specialty-restaurants"]),
 ]),
 ("宇宙・科学", [
   ("宇宙・天文", ["iss","asteroid-approach","rocket-launches","solar-activity","meteor-calendar"]),
 ]),
]

# 新規ページ40本をカテゴリ一覧へ登録
from np_registry import NP_PAGES as _NP_CAT
for _slug, (_hub, _desc, _rel, (_big, _small)) in _NP_CAT.items():
    for _b, _subs in CATEGORIES:
        if _b == _big:
            for _sn, _slugs in _subs:
                if _sn == _small and _slug not in _slugs:
                    _slugs.append(_slug)

# 占いの検索単位ページ98本をカテゴリ一覧へ登録
from sites_fortune_6 import PAGES as _F6_PAGES, PARENT_LINKS as _F6_PARENT
for _slug, (_t, _h1, _d, _rel, (_big, _small)) in _F6_PAGES.items():
    for _b, _subs in CATEGORIES:
        if _b == _big:
            for _sn, _slugs in _subs:
                if _sn == _small and _slug not in _slugs:
                    _slugs.append(_slug)

# 非公開ページをカテゴリ一覧から除外
CATEGORIES = [
    (_big, [(_sub, [_s for _s in _slugs if _s not in HIDDEN_SLUGS])
            for _sub, _slugs in _subs])
    for _big, _subs in CATEGORIES
]

AFFILIATE = {
 "moving-calc": [("ハコブ引っ越しサービス", "https://px.a8.net/svt/ejp?a8mat=4BIW04+C3TEOI+4HN6+TS3OI", "引っ越し業者の見積もり・予約サービス")],
 "bousai-calc": [("Jackery ポータブル電源", "https://px.a8.net/svt/ejp?a8mat=4BIW04+C6SKPE+4NJ4+5ZMCI", "停電・防災用のポータブル電源"),
                 ("非常食のアルファー食品", "https://px.a8.net/svt/ejp?a8mat=4BIW04+CHIDLE+50BY+5YRHE", "長期保存できる非常食")],
 "diy-calc": [("俺の合鍵", "https://px.a8.net/svt/ejp?a8mat=4BIW04+CJAOEQ+39BC+5YJRM", "合鍵の作成サービス"),
              ("BRIGHT DIY", "https://px.a8.net/svt/ejp?a8mat=4BIW04+CPUG2A+5A3M+5YJRM", "DIY用品の通販")],
 "ski-snow": [("スキー・スノボツアーのビッグホリデー", "https://px.a8.net/svt/ejp?a8mat=4BIW04+D1R45U+57BW+BWVTE", "リフト券付きスキーツアー"),
              ("スキーツアーのニーズツアー", "https://px.a8.net/svt/ejp?a8mat=4BIW04+CR1B9U+AD2+3MZSIQ", "スキーツアーの予約")],
 "tide": [("ナチュラム", "https://px.a8.net/svt/ejp?a8mat=4BIW04+CVSS42+374G+5Z6WY", "釣り・アウトドア用品の通販")],
 "books": [("復刊ドットコム", "https://px.a8.net/svt/ejp?a8mat=4BIW04+AL1J0Y+37DC+5YJRM", "絶版本・品切れ本の復刊リクエスト"),
           ("Fujisan.co.jp 雑誌定期購読", "https://px.a8.net/svt/ejp?a8mat=4BIW04+AMTTUA+13X8+5ZMCI", "雑誌の定期購読サービス")],
 "manner": [("シャディギフトモール", "https://px.a8.net/svt/ejp?a8mat=4BIW04+D4QA6Q+4DMG+5YJRM", "お祝い・お返しのギフト通販"),
            ("電報のVERY CARD", "https://px.a8.net/svt/ejp?a8mat=4BIW04+CXL2XE+32Q4+5YJRM", "祝電・弔電の申し込み")],
 "star-sky": [("トラベリスト", "https://px.a8.net/svt/ejp?a8mat=4BIW04+D740LU+4XZI+BWVTE", "宿泊予約サービス")],
 "sakura": [("日本旅行", "https://px.a8.net/svt/ejp?a8mat=4BIW0A+8TXKWI+Z9G+NZ4J6", "国内旅行・宿泊の予約"),
            ("イオンコンパス 国内宿泊", "https://px.a8.net/svt/ejp?a8mat=4BIW0A+8YP1QQ+5RZ8+5YJRM", "国内宿泊の予約")],
 "iss": [("カメラレンタル APEXレンタル", "https://px.a8.net/svt/ejp?a8mat=4BIW0A+7R8EKY+2MAG+6I1XE", "カメラ・レンズのレンタル")],
 "npm-trend": [("エックスサーバー", "https://px.a8.net/svt/ejp?a8mat=2BYFCG+CZYTCI+CO4+61JSI", "レンタルサーバー"),
               ("XServer VPS", "https://px.a8.net/svt/ejp?a8mat=4BIW0A+95U902+CO4+4ASX02", "VPSサーバー")],
 "mlb": [("ゼビオオンラインストア", "https://px.a8.net/svt/ejp?a8mat=4BIW0A+9B75G2+4ABU+5YJRM", "スポーツ用品の通販"),
         ("スカパー！", "https://px.a8.net/svt/ejp?a8mat=4BIW0A+9BSL1U+461Y+6CHB6", "スポーツ中継の視聴")],
 "castle": [("トラベリスト 国内宿泊", "https://px.a8.net/svt/ejp?a8mat=4BIW04+D740LU+4XZI+BWVTE", "宿泊予約サービス"),
            ("J-TRIP 国内宿泊", "https://px.a8.net/svt/ejp?a8mat=4BIW0A+97147M+40T2+5YJRM", "国内宿泊の予約")],
 "nature-obs": [("カメラレンタル APEXレンタル", "https://px.a8.net/svt/ejp?a8mat=4BIW0A+7R8EKY+2MAG+6I1XE", "カメラ・レンズのレンタル")],
 "recall": [("あかまる防災 防災グッズセット", "https://px.a8.net/svt/ejp?a8mat=4BIW0A+B9GATU+5HQC+5YJRM", "家庭の備え用防災グッズ")],
 "coworking": [("Regus シェアオフィス", "https://px.a8.net/svt/ejp?a8mat=4BIW0A+9VFW0I+4WJ0+5YJRM", "シェアオフィス・コワーキング")],
 "lessons": [("シアーミュージック", "https://px.a8.net/svt/ejp?a8mat=4BIW0A+A0SSGI+2UVW+6XHHE", "音楽教室の体験レッスン")],
 "onsen": [("agoda", "https://px.a8.net/svt/ejp?a8mat=4BIW0A+987ZF6+4X1W+5YRHE", "宿泊予約サービス"),
           ("一休.com", "https://px.a8.net/svt/ejp?a8mat=4BIW0A+90HCK2+1OK+5YRHE", "宿泊予約サービス")],
 "camp": [("ナチュラム", "https://px.a8.net/svt/ejp?a8mat=4BIW04+CVSS42+374G+5ZEMQ", "アウトドア用品の通販")],
 "garden": [("生きてる肥料", "https://px.a8.net/svt/ejp?a8mat=4BIW0A+AHGXEA+5TR4+5YJRM", "家庭菜園用の肥料")],
 "chord": [("イケベ楽器店オンラインストア", "https://px.a8.net/svt/ejp?a8mat=4BIW0A+9LBIQA+5KFA+5YJRM", "楽器の通販"),
           ("シアーミュージック", "https://px.a8.net/svt/ejp?a8mat=4BIW0A+A0SSGI+2UVW+60H7M", "ギターレッスンの体験")],
 "text-tools": [("Aiarty Image Enhancer", "https://px.a8.net/svt/ejp?a8mat=4BIW0A+AP7K9E+428G+HWPVM", "画像高画質化ソフト")],
 "hyakumeizan": [("エルブレス", "https://px.a8.net/svt/ejp?a8mat=4BIW0A+9KQ34I+4ABU+HXSGI", "登山・アウトドア用品の通販")],
}

# affiliate_ops/placements.json（承認済み設置データ）をマージ
try:
    import json as _json, pathlib as _pl
    _placements = _json.loads((_pl.Path(__file__).parent / "affiliate_ops" / "placements.json").read_text(encoding="utf-8"))
    for _item in _placements.get("placements", []):
        if _item["slug"] not in HIDDEN_SLUGS:
            AFFILIATE.setdefault(_item["slug"], []).append((_item["label"], _item["url"], _item["desc"]))
except Exception:
    pass
for _hidden in HIDDEN_SLUGS:
    AFFILIATE.pop(_hidden, None)

# ---- SEO指定表（seo_pages.csv / seo_hubs.json）----
# title・description・H1・関連ツール・ハブは指定表どおり。追加24ページは同じ方針で下記に定義。
import csv as _csv
SEO_PAGES = {}
try:
    with open(ROOT / "seo_pages.csv", encoding="utf-8-sig", newline="") as _f:
        for _r in _csv.DictReader(_f):
            SEO_PAGES[_r["slug"]] = {
                "title": _r["新title"], "desc": _r["新description"], "h1": _r["新H1"],
                "hub": _r["ハブ"], "related": _r["関連ツール"].split(),
            }
except Exception:
    pass
try:
    SEO_HUBS = json.loads((ROOT / "seo_hubs.json").read_text(encoding="utf-8"))
except Exception:
    SEO_HUBS = []
# 指定表作成後（271→295）に追加された24ページ。説明はページ内容に基づき70〜110字。
SEO_EXTRA = {
 "rebar-weight": ("industry", "呼び径・長さ・本数を入れると、D10からD51までの単位質量をもとに鉄筋の総重量を計算できます。ロス率を加えた必要量と、呼び径別の単位質量早見表も同じページに載せています。", ["wire-ampacity", "pipe-flow", "torque-convert", "print-paper"]),
 "wire-ampacity": ("industry", "IV・VVFなどの電線の太さ別に許容電流の目安を早見表で確認でき、負荷電流を入れると候補となる太さを探せます。配線条件で値が変わるため、施工時は適用基準と製品表示の確認が必要です。", ["rebar-weight", "pipe-flow", "torque-convert", "electricity-cost"]),
 "pipe-flow": ("industry", "配管の内径と流速を入れると流量を、内径と流量を入れると流速を計算できます。管の断面積と、内径・流速別の流量早見表も載せているので、配管サイズ検討の目安に使えます。", ["rebar-weight", "wire-ampacity", "torque-convert", "unit-convert"]),
 "fertilizer-calc": ("industry", "10aあたりの目標成分量と肥料の成分割合を入れると、必要な肥料の量を計算できます。栽培面積に合わせた換算と、袋単位での必要数もあわせて表示する施肥量の計算ツールです。", ["pesticide-dilution", "garden", "seasonal-food", "unit-convert"]),
 "pesticide-dilution": ("industry", "希釈倍率と散布液量を入れると、必要な薬剤量と水量を計算できます。タンク1回分に分けた量も表示します。使用量や希釈倍率は、製品ラベルの表示を優先して確認してください。", ["fertilizer-calc", "garden", "unit-convert", "detergent-amount"]),
 "print-paper": ("industry", "全紙の寸法と仕上がり寸法を入れると、1枚から取れる部数と必要枚数を計算できます。予備を含めた枚数も表示するので、印刷用紙の発注量を見積もる目安として使えます。", ["paper-envelope", "image-print-size", "pallet-load", "unit-convert"]),
 "pallet-load": ("industry", "ケースとパレットの寸法を入れると、1段あたりの個数、積める段数、総重量と容積重量を計算できます。積み方や荷姿で変わるため、実際の出荷条件でも確認してください。", ["print-paper", "inventory-turnover", "moving-calc", "unit-convert"]),
 "restaurant-fl": ("industry", "売上・食材費・人件費を入れると、原価率・人件費率・FLコスト比率を計算できます。目標比率から必要な売上や費用の条件を逆算する欄もあり、飲食店の月次確認に使えます。", ["ec-fee", "rent-tsubo", "inventory-turnover", "ad-breakeven"]),
 "salon-color": ("industry", "作りたい総量と1剤・2剤の混合比を入れると、それぞれの配合量をグラム単位で計算できます。総量別の早見表も載せています。混合比は使用する製品の指示を優先してください。", ["unit-convert", "restaurant-fl", "rent-tsubo", "ec-fee"]),
 "torque-convert": ("industry", "トルクの値を入れると、N·m・kgf·m・lbf·ftの単位で相互に換算できます。よく使う値の早見表も載せているので、整備書で指定された単位に合わせて締付トルクを確認できます。", ["unit-convert", "rebar-weight", "pipe-flow", "wire-ampacity"]),
 "funeral-estimate": ("industry", "葬儀費用を項目別に入れると合計額を計算でき、香典返しの目安もあわせて確認できます。費用は地域や式の内容で大きく変わるため、見積もりの内訳確認に使ってください。", ["manner", "kanji-numbers", "rent-tsubo", "warikan"]),
 "rent-tsubo": ("industry", "月額賃料と面積を入れると、坪単価と㎡単価を計算できます。共益費込みと別々の場合の両方を表示するので、物件同士の賃料水準を比べる目安として使えます。", ["tsubo-tatami", "restaurant-fl", "ec-fee", "mortgage-calc"]),
 "takt-oee": ("industry", "稼働時間と必要生産数を入れるとタクトタイムを、時間稼働率・性能稼働率・良品率を入れるとOEE（設備総合効率）を計算できます。工場の生産計画と改善の目安に使えます。", ["inventory-turnover", "pallet-load", "ad-breakeven", "ec-fee"]),
 "inventory-turnover": ("industry", "売上原価と平均在庫額を入れると、在庫回転率・回転日数・GMROIを計算できます。計算式もページ内に載せているので、在庫の持ち方の見直しに使う指標として確認できます。", ["ec-fee", "pallet-load", "restaurant-fl", "ad-breakeven"]),
 "ec-fee": ("industry", "販売価格・原価・手数料率・送料を入れると、EC販売の利益と損益分岐価格を計算できます。手数料率は利用するモールや決済の公式表示の値を入れて使ってください。", ["ad-breakeven", "inventory-turnover", "restaurant-fl", "tax-discount"]),
 "ad-breakeven": ("industry", "客単価と粗利率を入れると、広告の許容CPAと損益分岐ROASを計算できます。実績のCPAやROASと比べる欄もあり、広告費を増やす前の目安として確認できます。", ["ec-fee", "ab-test-checker", "sample-size-calculator", "payback-period"]),
 "childcare-ratio": ("industry", "年齢別の園児数を入れると、配置基準に基づく必要保育士数の目安を計算できます。基準は自治体や施設の区分で異なる場合があるため、実際の配置は所管の基準で確認してください。", ["care-staff", "baby-months", "shikaku", "rent-tsubo"]),
 "care-staff": ("industry", "入所者数と職員の常勤換算数を入れると、介護職員の配置比率の目安を計算できます。施設種別や加算の条件で必要な配置は変わるため、公式の基準でも確認してください。", ["childcare-ratio", "rent-tsubo", "restaurant-fl", "takt-oee"]),
 "vet-dose": ("industry", "動物の体重と、指示された1kgあたりの量（mg/kg）を入れると、投与量と液量を計算できます。薬の選択や量の判断は行わないため、獣医師の指示に基づいて使ってください。", ["pharmacy-days", "pet-age", "unit-convert", "pure-alcohol"]),
 "pharmacy-days": ("industry", "処方の開始日と日数を入れると服用終了日を、残りの量を入れると残薬の日数を計算できます。日付の数え方の前提もページ内に載せているので、服薬管理の目安に使えます。", ["vet-dose", "holiday-calc", "baby-months", "unit-convert"]),
 "pref-power-spot": ("prefecture", "47都道府県ごとに、よく知られた神社・寺院などのパワースポットを1件ずつ、所在地の市区町村とあわせて紹介します。都道府県名で絞り込めます。ご利益を保証するものではありません。", ["pref-engi-shops", "pref-specialty-restaurants", "shrine-temple", "pref-accidents"]),
 "pref-accidents": ("prefecture", "警察庁の統計をもとに、2024年の都道府県別交通事故件数・死亡事故件数・重傷事故件数を一覧にしています。人身事故のみの集計で、物損事故は含まれていません。", ["pref-power-spot", "pref-engi-shops", "municipality-code", "evacuation-map"]),
 "pref-engi-shops": ("prefecture", "門前名物や縁起物で知られる店を、確認できたものだけ都道府県別に紹介します。未掲載の都道府県も明記しています。営業状況は各店の公式情報で確認してください。", ["pref-power-spot", "pref-specialty-restaurants", "michi-no-eki", "pref-accidents"]),
 "pref-specialty-restaurants": ("prefecture", "ジャコウネココーヒーのような希少・高級な食材を扱う特化型の飲食店を、確認できたものだけ都道府県別に紹介します。価格や取り扱いは変わるため、公式情報で確認してください。", ["pref-engi-shops", "pref-power-spot", "coffee-ratio", "onsen"]),
 "yume-uranai": ("fortune", "見た夢から、いまのこころの天気をそっとのぞいてみましょう。夢に出てきたものを選ぶか、ひとことで書くだけで、天気・メッセージ・ラッキーアクション・ラッキーカラーが届く、娯楽の夢占いです。", ["tarot", "moon-sign", "birth-moon", "numerology"]),
 "image-upscale": ("work-image", "小さい・ぼやけた画像を、2倍または4倍の大きさで細かく見えるように整えるサイトです。画像はお使いの端末の中だけで処理し、外部へは送りません。", ["image-compress", "remove-background", "banner-resize", "image-diff"]),
 "ai-tool-diagnosis": ("ai", "6つの質問に答えるだけで、あなたの回答と相性のよいAIツールを3つ紹介する診断です。所要時間は約1分。結果は回答との相性の目安で、ツールの優劣を決めるものではありません。", ["ai-usage-checklist", "prompt-builder", "image-prompt-builder", "ai-api-cost"]),
 "researcher-x": ("study", "生成AI、機械学習、経済、マーケティング、宇宙・天文学、気候変動の6分野から、参考になる有識者のXアカウントを分野ごとに最大10名、肩書きと選定理由つきで紹介します。", ["lessons", "shikaku", "reading-pace", "star-sky"]),
 "lateral-thinking-quiz": ("hobby", "前提を疑って考える水平思考クイズ10問をその場で出題でき、答えと解説つき。問題と答えの一覧をコピーして、飲み会の幹事や授業の導入にもそのまま使えます。", ["trivia-quiz", "proverb-quiz", "kanji-quiz", "country-quiz"]),
 "ceremony-manners-quiz": ("hobby", "入学式・卒業式・表彰式など、式典の場でやってはいけないことと正しい作法を10問のクイズで確認できます。問題と答えの一覧コピーで研修資料にも使えます。", ["business-manners-quiz", "manner", "kanji-numbers", "trivia-quiz"]),
 "prefecture-quiz": ("hobby", "県庁所在地や地方区分など、都道府県の基本を問うクイズ10問です。答えと解説つきで、問題と答えの一覧をコピーして授業やアイスブレイクに使えます。", ["country-quiz", "municipality-code", "pref-power-spot", "trivia-quiz"]),
 "kanji-reading-quiz": ("hobby", "雰囲気・相殺・凡例など、間違えやすい漢字の読み方を10問出題します。答えと解説つきで、問題と答えの一覧コピーで漢字テストの材料にもなります。", ["kanji-quiz", "kanji-numbers", "proverb-quiz", "drill"]),
 "proverb-quiz": ("hobby", "猿も木から落ちる、急がば回れなど、ことわざの意味を問うクイズ10問です。答えと解説つきで、問題と答えの一覧をコピーして国語の授業にも使えます。", ["kanji-reading-quiz", "kanji-quiz", "trivia-quiz", "lateral-thinking-quiz"]),
 "trivia-quiz": ("hobby", "出典の怪しい雑学は使わず、教科書レベルの確かな事実だけを集めた雑学クイズ10問です。答えと解説つきで、一覧コピーでアイスブレイクに使えます。", ["lateral-thinking-quiz", "animal-quiz", "food-quiz", "prefecture-quiz"]),
 "mental-math-quiz": ("hobby", "足し算・引き算・掛け算・割り算をランダムに10問出題する暗算クイズです。再挑戦で新しい問題になり、出題した問題と答えの一覧コピーで計算ドリルにもなります。", ["drill", "trivia-quiz", "lateral-thinking-quiz", "kanji-reading-quiz"]),
 "food-quiz": ("hobby", "料理用語・食材・世界の料理の基本を問うクイズ10問です。答えと解説つきで、問題と答えの一覧をコピーして食育やクイズ大会に使えます。", ["trivia-quiz", "animal-quiz", "seasonal-food", "cooking-measure"]),
 "animal-quiz": ("hobby", "クジラやコウモリの分類など、動物の基本を問うクイズ10問です。答えと解説つきで、問題と答えの一覧をコピーして子ども向けの授業にも使えます。", ["trivia-quiz", "food-quiz", "aquarium", "pet-age"]),
 "business-manners-quiz": ("hobby", "名刺交換・敬語・電話・訪問など、ビジネスマナーの基本を10問のクイズで確認できます。答えと解説つきで、一覧コピーで新入社員研修にも使えます。", ["ceremony-manners-quiz", "manner", "keigo-checker", "trivia-quiz"]),
 "moving-total-cost": ("living", "距離・荷物量・時期を入れると、引っ越し総額の概算を閑散期と繁忙期で比べ、時期をずらした場合の差額を表示します。単価は仮置きの計算例で、見積もり金額に置き換えて使えます。", ["moving-calc", "moving-overlap-rent", "furniture-delivery-fit", "rent-vs-buy-total-cost"]),
 "aircon-replacement-total-cost": ("living", "本体価格・工事費・年間消費電力量を入れると、今のエアコンを使い続けた場合と買い替えた場合の総額を比べ、初期費用の回収年数を表示します。電気代まで含めた判断材料です。", ["appliance-replacement-years", "electricity-cost", "water-heater-total-cost", "lumen-tatami"]),
 "shaken-total-cost": ("living", "重量税・自賠責などの法定費用と整備費を入れると、ディーラー・民間整備工場・ユーザー車検の総額と差額を比べられます。見積もりの内訳確認に使えます。", ["car-ownership-vs-carshare", "fuel-cost", "gasoline-price", "tire-size"]),
 "funeral-form-total-cost": ("living", "直葬・家族葬・一般葬の形式と参列者数を選ぶと、葬儀総額の概算と香典収入を差し引いた自己負担の目安を形式ごとに比べられます。初期値は仮置きの計算例です。", ["funeral-estimate", "manner", "kanji-numbers", "warikan"]),
 "wedding-total-cost": ("living", "招待人数と会場タイプを選ぶと、結婚式総額の概算とご祝儀を差し引いた自己負担額の目安を表示します。人数を変えた場合の負担の変化も確かめられます。", ["manner", "anniversary-counter", "warikan", "kanji-numbers"]),
 "pet-lifetime-total-cost": ("living", "犬・猫の初期費用と月額費用、想定寿命を入れると、飼育の生涯総額と月あたり換算を表示します。医療費の備えも分けて入れられる概算シミュレーターです。", ["pet-age", "aquarium", "vet-dose", "anniversary-counter"]),

 "deviation-score": ("work-analytics", "点数・平均点・標準偏差を入れると偏差値と上位何%かが分かります。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["std-dev-variance", "mean-median-mode", "one-way-anova", "ab-test-checker"]),
 "std-dev-variance": ("work-analytics", "数値のリストを貼ると平均・分散・標準偏差（標本／母集団）を計算します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["mean-median-mode", "confidence-interval-mean", "deviation-score", "ab-test-checker"]),
 "mean-median-mode": ("work-analytics", "数値リストから平均・中央値・最頻値・範囲をまとめて計算します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["confidence-interval-mean", "confidence-interval-proportion", "std-dev-variance", "ab-test-checker"]),
 "confidence-interval-mean": ("work-analytics", "標本平均・標準偏差・人数から、母平均の信頼区間を計算します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["confidence-interval-proportion", "sample-size-mean", "mean-median-mode", "ab-test-checker"]),
 "confidence-interval-proportion": ("work-analytics", "成功数と母数から、比率の信頼区間をWilson法で計算します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["sample-size-mean", "t-test-two-sample", "confidence-interval-mean", "ab-test-checker"]),
 "sample-size-mean": ("work-analytics", "見分けたい平均の差と標準偏差から、必要な人数を計算します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["t-test-two-sample", "chi-square-test", "confidence-interval-proportion", "ab-test-checker"]),
 "t-test-two-sample": ("work-analytics", "2群の平均・標準偏差・人数から、平均の差が有意かを判定します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["chi-square-test", "correlation-coefficient", "sample-size-mean", "ab-test-checker"]),
 "chi-square-test": ("work-analytics", "クロス集計表を貼ると、2つの項目に関連があるかを判定します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["correlation-coefficient", "linear-regression", "t-test-two-sample", "ab-test-checker"]),
 "correlation-coefficient": ("work-analytics", "2列のデータを貼ると相関係数と有意性を計算します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["linear-regression", "moving-average", "chi-square-test", "ab-test-checker"]),
 "linear-regression": ("work-analytics", "2列のデータから回帰直線の式と予測値を計算します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["moving-average", "exponential-smoothing", "correlation-coefficient", "ab-test-checker"]),
 "moving-average": ("work-analytics", "時系列データを貼ると移動平均でならした推移を表示します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["exponential-smoothing", "poisson-distribution", "linear-regression", "ab-test-checker"]),
 "exponential-smoothing": ("work-analytics", "時系列データと平滑化係数から、次期の予測値を計算します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["poisson-distribution", "binomial-distribution", "moving-average", "ab-test-checker"]),
 "poisson-distribution": ("work-analytics", "平均発生回数から、回数ごとの確率と累積確率を計算します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["binomial-distribution", "normal-distribution-probability", "exponential-smoothing", "ab-test-checker"]),
 "binomial-distribution": ("work-analytics", "試行回数と成功確率から、成功回数の確率を計算します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["normal-distribution-probability", "standard-normal-table", "poisson-distribution", "ab-test-checker"]),
 "normal-distribution-probability": ("work-analytics", "平均と標準偏差から、区間に入る確率と上位%を計算します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["standard-normal-table", "normal-percentile", "binomial-distribution", "ab-test-checker"]),
 "standard-normal-table": ("work-analytics", "z値を入れると累積確率と上側確率を表示し、早見表も載せています。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["normal-percentile", "z-score-standardize", "normal-distribution-probability", "ab-test-checker"]),
 "normal-percentile": ("work-analytics", "平均・標準偏差と上位%から、その境目の値を計算します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["z-score-standardize", "coefficient-of-variation", "standard-normal-table", "ab-test-checker"]),
 "z-score-standardize": ("work-analytics", "値を平均と標準偏差で標準化し、異なる単位同士を比べられます。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["coefficient-of-variation", "weighted-average", "normal-percentile", "ab-test-checker"]),
 "coefficient-of-variation": ("work-analytics", "平均と標準偏差から、規模の違うデータの散らばりを比べます。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["weighted-average", "geometric-harmonic-mean", "z-score-standardize", "ab-test-checker"]),
 "weighted-average": ("work-analytics", "値と重み（人数・数量）を入れると加重平均を計算します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["geometric-harmonic-mean", "percentile-quartile", "coefficient-of-variation", "ab-test-checker"]),
 "geometric-harmonic-mean": ("work-analytics", "成長率の平均や速度の平均に使う、幾何平均と調和平均を計算します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["percentile-quartile", "bayes-update", "weighted-average", "ab-test-checker"]),
 "percentile-quartile": ("work-analytics", "実データから四分位数・中央値・任意のパーセンタイルを計算します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["bayes-update", "expected-value", "geometric-harmonic-mean", "ab-test-checker"]),
 "bayes-update": ("work-analytics", "事前確率と検査の精度から、結果を受けた後の確率を計算します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["expected-value", "survey-margin-of-error", "percentile-quartile", "ab-test-checker"]),
 "expected-value": ("work-analytics", "結果と確率の一覧から期待値と標準偏差を計算します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["survey-margin-of-error", "fisher-exact-test", "bayes-update", "ab-test-checker"]),
 "survey-margin-of-error": ("work-analytics", "回答者数から、調査結果の誤差範囲と必要回答者数を計算します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["fisher-exact-test", "effect-size-cohens-d", "expected-value", "ab-test-checker"]),
 "fisher-exact-test": ("work-analytics", "人数の少ない2×2表でも、割合の差を正確に判定します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["effect-size-cohens-d", "statistical-power", "survey-margin-of-error", "ab-test-checker"]),
 "effect-size-cohens-d": ("work-analytics", "平均の差を標準偏差で割り、差の実質的な大きさを測ります。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["statistical-power", "spearman-rank-correlation", "fisher-exact-test", "ab-test-checker"]),
 "statistical-power": ("work-analytics", "人数と効果量から、差を見分けられる確率（検出力）を計算します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["spearman-rank-correlation", "one-way-anova", "effect-size-cohens-d", "ab-test-checker"]),
 "spearman-rank-correlation": ("work-analytics", "順位の関係の強さを測り、外れ値に強い相関を計算します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["one-way-anova", "deviation-score", "statistical-power", "ab-test-checker"]),
 "one-way-anova": ("work-analytics", "3群以上の平均の差をまとめて判定します。入力すると結果と解釈をその場で表示し、判断材料として使えます。計算はブラウザ内で完結し、入力値は送信しません。", ["deviation-score", "std-dev-variance", "spearman-rank-correlation", "ab-test-checker"]),
 "mail-deliverability-check": ("work-analytics", "ドメインのSPF・DKIM・DMARC・MXレコードをDNSから照会し、メール到達率の診断スコアと改善候補を表示します。テスト送信で受信確認もできます。", ["tracking-tag-check", "utm-rule-check", "ab-test-checker", "anomaly-alert"]),
 "shindan-maker": ("work-site", "質問・選択肢・結果を入れるだけでタイプ診断コンテンツを作れます。加点方式と分岐方式に対応し、試し遊びと単体HTMLダウンロード、結果画面から登録ページへの誘導ボタンが付きます。", ["thanks-page-maker", "faq-maker", "form-order-planner", "mail-deliverability-check"]),
 "matching-app-check": ("fortune", "マッチングアプリ相手のプロフィール文とやり取りを貼り付け、写真・行動チェックを入れると、サクラ・業者・なりすましの可能性を示す危険サインを点数化します。入力は送信・保存しません。", ["yume-uranai", "tarot", "shindan-maker"]),
}
for _slug, (_hub, _desc, _rel) in SEO_EXTRA.items():
    SEO_PAGES.setdefault(_slug, {"title": None, "desc": _desc, "h1": None, "hub": _hub, "related": _rel})
from np_registry import NP_PAGES as _NP_PAGES
for _slug, (_hub, _desc, _rel, _cat) in _NP_PAGES.items():
    SEO_PAGES.setdefault(_slug, {"title": None, "desc": _desc, "h1": None, "hub": _hub, "related": _rel})

for _slug, (_title, _h1, _desc, _rel, _cat) in _F6_PAGES.items():
    SEO_PAGES.setdefault(_slug, {"title": _title, "desc": _desc, "h1": _h1,
                                 "hub": "fortune", "related": _rel})

# 非公開ページをSEO指定表から除外し、関連リンクからも外す
for _hidden in HIDDEN_SLUGS:
    SEO_PAGES.pop(_hidden, None)
for _spec in SEO_PAGES.values():
    _spec["related"] = [_r for _r in _spec.get("related", []) if _r not in HIDDEN_SLUGS]
# カテゴリ表示からLINEの文言を外す（URL /category/work-line/ は維持）
for _hub_meta in SEO_HUBS:
    if _hub_meta.get("hub") == "work-line":
        _hub_meta.update({
            "H1": "CS運用のツール一覧",
            "title": "CS運用のツール一覧（お問い合わせ対応・引き継ぎ） | くらしデータラボ",
            "description": "お問い合わせの分類、返信文の下書き、チャットボット台本、セグメント案、クーポン割引の上限、解約理由の整理、引き継ぎ資料など、CS運用のツール7本をまとめました。",
            "本数": 7,
        })
    elif _hub_meta.get("hub") == "work":
        _hub_meta["description"] = _hub_meta["description"].replace("LINE運用", "CS運用")
# 追加ハブ2本（業界・実務／都道府県別）
SEO_HUBS = SEO_HUBS + [
 {"hub": "industry", "url": f"{BASE}/category/industry/", "H1": "業界・実務ツールの計算一覧",
  "title": "業界・実務ツールの計算一覧（建設・農業・店舗・経営） | くらしデータラボ",
  "description": "鉄筋重量、電線の許容電流、施肥量、農薬希釈、飲食店FLコスト、EC手数料、保育士・介護の配置など、業界ごとの実務計算ツール20本をまとめました。前提と注意点は各ページに載せています。", "本数": 20},
 {"hub": "prefecture", "url": f"{BASE}/category/prefecture/", "H1": "都道府県別の一覧ページ",
  "title": "都道府県別の一覧（パワースポット・事故数・縁起のいい店） | くらしデータラボ",
  "description": "都道府県別のパワースポット、2024年の交通事故件数、縁起のいい店、特化型飲食店をまとめた一覧ページ4本です。確認できた情報だけを載せ、未掲載の都道府県はその旨を表示しています。", "本数": 4},
]
HUB_LABELS = {"living": "暮らし・住まい", "cooking": "料理・食", "weather-nature": "天気・防災・自然",
 "travel": "旅行・おでかけ", "hobby": "エンタメ・趣味", "study": "学び・仕事", "ai": "AI活用",
 "fortune": "占い", "calendar": "暦・時間", "society-data": "社会・経済データ", "space-science": "宇宙・科学",
 "work": "仕事効率化", "work-site": "サイト・LP制作", "work-image": "画像・バナー", "work-text": "文章・コピー",
 "work-data": "データ・シート", "work-analytics": "計測・分析", "work-line": "CS運用",
 "work-office": "資料・会議・業務", "industry": "業界・実務", "prefecture": "都道府県別"}
HUB_INTROS = {
 "living": "家電の電気代や住宅ローンの返済額、DIYの材料量、ふるさと納税の目安など、暮らしと住まいで数字を確かめたい場面の計算ツールと早見表をまとめています。金額や量の結果は前提条件で変わるため、各ページに計算の前提を載せています。契約や手続きの判断では、公式の情報でも確認してください。",
 "cooking": "炊飯の水加減や料理の計量換算、パンのベーカーズパーセントなど、台所で使う計算と、食品の栄養成分・旬・リコール情報をまとめています。分量は材料や器具で仕上がりが変わるため、計算結果は目安として使い、製品表示や公式発表もあわせて確認してください。",
 "weather-nature": "地震情報、暑さ指数、潮汐、桜の開花平年値など、天気・防災・自然に関するデータと計算ツールをまとめています。防災備蓄量や避難場所の確認手順も含みます。災害時はこのページの情報だけでなく、気象庁や自治体など公式発表を優先して確認してください。",
 "travel": "キャンプ場や温泉、登山のコースタイム、道の駅、シェアサイクルの空き台数など、おでかけ前に調べたい情報と計算ツールをまとめています。営業状況や空き状況は変わるため、出発前に各施設・事業者の公式情報でも確認してください。",
 "hobby": "今期アニメ、書籍の発売日、ゲームセール、MLB、ギターコードやBPM、クイズなど、趣味の時間に使えるデータと計算ツールをまとめています。発売日やセール期間は変更される場合があるため、各ストアや出版社の表示も確認してください。",
 "study": "カラーコード変換や正規表現テスター、QRコード作成、画像の印刷サイズ換算、資格試験の日程など、学びと仕事の作業を短くするツールをまとめています。入力した内容は原則としてブラウザ内で処理され、外部へ送信されません。",
 "ai": "AI APIの料金やトークン数、プロンプトの組み立て、RAGの費用、出力のJSON整形など、AIを使う前後の計算と下準備のツールをまとめています。料金は契約先で変わるため、公式の料金表の値を入れて計算する方式にしています。",
 "fortune": "数秘術、九星気学、四柱推命、宿曜、天中殺、吉日、厄年、タロット、月の満ち欠けを、計算の仕組みと早見表つきでまとめています。生年月日から一意に決まる計算が中心で、結果は参考として楽しむものです。人生の判断材料としては使わないでください。",
 "calendar": "祝日・営業日の計算、六曜、和暦・西暦・干支の換算、世界時計、世界の祝日など、日付と時間に関する計算ツールと早見表をまとめています。祝日は法改正などで変わる場合があるため、公式発表も確認してください。",
 "society-data": "消費者物価指数、為替レート、失業率、人口、補助金の公募、法令の新着など、社会と経済の公的データを出典つきで見られるページをまとめています。各ページにデータの出典と取得時点を表示しています。",
 "space-science": "ISSの現在位置、流星群、地球に接近する小惑星、ロケット打ち上げ、太陽活動など、宇宙と科学のデータを出典つきでまとめています。位置や日時は取得時点の値のため、観測前には公式案内も確認してください。",
 "work": "サイト・LP制作、画像、文章、データ・シート、計測・分析、CS運用、資料・業務の7分野に分けて、仕事向けツールを目的別に探せるようにまとめています。まず目的に近い分野を選ぶと、必要なツールに早く着けます。入力内容は原則としてブラウザ内で処理されます。",
 "work-site": "LPの構成の分解、ボタン文言のAB案、フォームの設計、サイトマップ作成、表示速度の診断など、サイト・LP作りの作業を短くするツールをまとめています。URLの取得が必要なものは、貼り付け解析の方式である旨を各ページに表示しています。",
 "work-image": "バナーのサイズ変換、背景削除、画像圧縮、OGP画像やファビコンの作成、QRコード、GIFなど、画像・バナーまわりの作業を短くするツールをまとめています。画像は原則としてブラウザ内で処理され、外部へ送信されません。",
 "work-text": "敬語のチェック、表記ゆれの検出、文体の統一、見出し案、要約、広告文の文字数合わせなど、文章とコピーの作業を助けるツールをまとめています。判定はルールに基づく目安のため、最終確認は人の目で行ってください。",
 "work-data": "CSVの文字化け直し、重複行の削除、住所の分割、表の突き合わせ、関数の説明など、表計算とデータ整形の作業を短くするツールをまとめています。貼り付けたデータは原則としてブラウザ内で処理されます。",
 "work-analytics": "ABテストの判定、必要サンプル数の計算、UTMリンクの作成、ファネル図、季節性の確認、投資対効果の試算など、数字を読んで判断するためのツールをまとめています。前提条件で結果が変わるため、各ページの前提も確認してください。",
 "work-line": "お問い合わせの分類、返信文の下書き、チャットボット台本、セグメント案、クーポン割引の上限、解約理由の整理、引き継ぎ資料など、CS運用とお問い合わせ対応のツールをまとめています。送信や公開の前には、実際の画面で内容を確認してください。",
 "work-office": "議事録の整形、見積書の作成、PDFの結合・分割計画、スライドの要約、契約書の要点整理、ファイル名の一括変更など、事務作業を短くするツールをまとめています。契約や金額に関わる内容は、原本でも確認してください。",
 "industry": "鉄筋重量や電線の許容電流、施肥量、農薬希釈、飲食店のFLコスト、EC手数料、保育士・介護職員の配置など、業界ごとの実務計算をまとめています。基準や条件は業種・自治体・製品で異なるため、各ページの前提と公式基準をあわせて確認してください。",
 "prefecture": "都道府県別のパワースポット、2024年の交通事故件数、縁起のいい店、特化型飲食店をまとめた一覧ページです。確認できた情報だけを載せ、確認できていない都道府県は未掲載と表示しています。営業状況などは各店・公式情報で確認してください。",
}
SEO_REVIEW_DATE = "2026-12-23"  # カテゴリページを作成・確認した日（自動更新しない）
PAGE_LASTMOD = {}  # slug -> lastmod（write_siteが設定）

def _site_name(slug):
    spec = SEO_PAGES.get(slug)
    if spec and spec.get("h1"):
        return spec["h1"]
    for s in globals().get("SITES", []):
        if s["slug"] == slug:
            return s["name"]
    return slug

def related_block(slug):
    spec = SEO_PAGES.get(slug)
    if not spec or not spec.get("related"):
        return ""
    lis = "".join(f'<li><a href="/{esc(r)}/">{esc(_site_name(r))}</a></li>' for r in spec["related"] if r not in HIDDEN_SLUGS and not is_noindex(r))
    return f'<h2>あわせて使うツール</h2><ul>{lis}</ul>'


REMOVE_X=[('wage-convert', 'ココナラ'), ('wage-convert', 'Audible'), ('contract-key-points', '楽天アフィリエイト'), ('ad-text-fit', 'シンレンタルサーバー'), ('inquiry-classifier', 'シンレンタルサーバー'), ('meibo-nayose', 'MINISFORUM'), ('line-haishin-check', 'シンレンタルサーバー'), ('drill', 'Audible'), ('drill', '楽天アフィリエイト'), ('funeral-estimate', 'シャディギフトモール'), ('birthstone-flower', 'シャディギフトモール'), ('table-join', 'MINISFORUM'), ('slide-layout-fixer', 'MINISFORUM'), ('line-block-rate-finder', 'シンレンタルサーバー'), ('unused-columns-sheets', 'MINISFORUM'), ('heat-index', '楽天アフィリエイト'), ('qr-code-maker', 'シンレンタルサーバー'), ('ad-breakeven', 'シンレンタルサーバー'), ('ec-fee', 'シンレンタルサーバー'), ('meteor-calendar', 'じゃらんnet宿泊'), ('mitsumori-pdf', '楽天アフィリエイト'), ('yakkiho-keihyoho-check', '楽天アフィリエイト'), ('screen-recording-manual', 'Audible'), ('competitor-copy-analysis', 'シンレンタルサーバー'), ('pm25-air', '楽天アフィリエイト'), ('pdf-table-to-sheet', 'MINISFORUM'), ('json-base64', 'MINISFORUM'), ('date-format-unify', 'MINISFORUM'), ('sekki-calendar', '楽天アフィリエイト'), ('yakudoshi', 'じゃらんnet宿泊'), ('line-test-script', 'シンレンタルサーバー'), ('reply-draft', 'シンレンタルサーバー'), ('context-fit', 'シンレンタルサーバー'), ('rag-cost', 'シンレンタルサーバー'), ('postal-code', '楽天アフィリエイト'), ('postal-code', 'シャディギフトモール'), ('url-mock', 'ココナラ'), ('population-trend', 'ココナラ'), ('population-trend', 'Audible'), ('wareki', 'Audible'), ('wareki', '楽天アフィリエイト'), ('table-to-image', 'MINISFORUM'), ('pref-engi-shops', 'シャディギフトモール'), ('pref-engi-shops', '楽天アフィリエイト'), ('zenkaku-hankaku', 'MINISFORUM'), ('party-drinks', 'シャディギフトモール'), ('task-priority', 'MINISFORUM'), ('ai-chat-cost', 'シンレンタルサーバー'), ('address-split', 'MINISFORUM'), ('remove-duplicate-rows', 'MINISFORUM'), ('garbage-dictionary', 'ココナラ'), ('takt-oee', 'MINISFORUM'), ('image-print-size', 'OM SYSTEM'), ('image-print-size', 'Aiarty Image Enhancer'), ('image-print-size', '楽天アフィリエイト'), ('folder-seiri', 'MINISFORUM'), ('star-sky', 'OM SYSTEM'), ('weekly-weather', '楽天アフィリエイト'), ('regex-tester', 'ココナラ'), ('chatbot-script-maker', 'シンレンタルサーバー'), ('line-friend-link-check', 'シンレンタルサーバー'), ('qr-code', 'ココナラ'), ('internal-glossary-maker', 'MINISFORUM'), ('childcare-ratio', 'Audible'), ('pdf-merge-split', 'MINISFORUM'), ('coupon-max-discount', 'シンレンタルサーバー'), ('slide-summary', 'MINISFORUM'), ('municipality-code', 'じゃらんnet宿泊'), ('line-send-time', 'シンレンタルサーバー'), ('finetune-cost', 'シンレンタルサーバー'), ('commuter-pass', 'じゃらんnet宿泊'), ('image-prompt-builder', 'Aiarty Image Enhancer'), ('rag-chunk-splitter', 'シンレンタルサーバー'), ('nature-obs', 'OM SYSTEM'), ('csv-mojibake-fix', 'MINISFORUM'), ('survey-question-rewriter', 'MINISFORUM'), ('text-tools', 'Aiarty Image Enhancer'), ('reading-pace', 'Audible'), ('formula-maker', 'MINISFORUM'), ('line-shindan-scenario', 'シンレンタルサーバー'), ('cpi-trend', 'ココナラ'), ('cpi-trend', 'Audible'), ('rokuyo-calendar', 'ココナラ電話占い'), ('depth-of-field', 'OM SYSTEM'), ('depth-of-field', 'Aiarty Image Enhancer'), ('graph-chooser', 'MINISFORUM'), ('fuel-cost', 'じゃらんnet宿泊'), ('cancel-reason-ranking', 'シンレンタルサーバー'), ('kichijitsu', 'シャディギフトモール'), ('jobs-trend', 'ココナラ'), ('jobs-trend', 'Audible'), ('mane-build-draft', 'MINISFORUM'), ('paper-envelope', '楽天アフィリエイト'), ('paper-envelope', 'ココナラ'), ('pref-accidents', '楽天アフィリエイト'), ('batch-api-savings', 'シンレンタルサーバー'), ('solar-activity', 'じゃらんnet宿泊'), ('schedule-poll', 'じゃらんnet宿泊'), ('birth-moon', 'OM SYSTEM'), ('step-delivery-timeline', 'シンレンタルサーバー'), ('handover-sheet', 'シンレンタルサーバー'), ('shikaku', 'Audible'), ('shikaku', 'ココナラ'), ('game-sale', 'MINISFORUM'), ('power-supply', '楽天アフィリエイト'), ('unit-convert', '楽天アフィリエイト'), ('unit-convert', 'ココナラ'), ('ai-api-cost', 'シンレンタルサーバー'), ('batch-rename', 'MINISFORUM'), ('sleep-cycle', 'Audible'), ('embedding-cost', 'シンレンタルサーバー'), ('formula-to-japanese', 'MINISFORUM'), ('photo-product-description', 'OM SYSTEM'), ('color-code', 'ココナラ'), ('color-code', 'Aiarty Image Enhancer'), ('size-convert', '楽天アフィリエイト'), ('pref-specialty-restaurants', '楽天アフィリエイト'), ('gpu-memory-calc', '楽天アフィリエイト'), ('sheet-diff', 'MINISFORUM'), ('outlier-missing-check', 'MINISFORUM'), ('library-museum', 'Audible'), ('segment-ideas', 'シンレンタルサーバー'), ('gijiroku-seikei', 'MINISFORUM')]
# ---- 広告コピー: 物販系は「サイト紹介」ではなく商品カテゴリのおすすめ訴求 ----
# 価格・型番・No.1・最安などの未確認情報、体験談風の表現は書かない。商品カテゴリと選び方の助言のみ。
# (見出し, 本文, CTA) を slug 個別 > slugキーワード文脈 > プログラム汎用(3案をslugで分散) の順に選ぶ。
_AD_SPECIFIC = {
 ("camp", "ナチュラム"): ("初めてのキャンプ道具は、テント・寝袋・マットの3点から",
   "泊まるための3点がそろえば、あとはランタンや焚き火台を少しずつ足していけます。テントは使う人数より少し大きめ、寝袋は行く季節の気温に合わせるのが失敗しにくい選び方です。",
   "ナチュラムでキャンプ用品を見る"),
 ("tide", "ナチュラム"): ("潮回りが読めたら、釣り道具の準備を",
   "ロッドとリールは狙う魚と釣り場に合わせて選ぶのが基本です。仕掛けや小物は消耗品なので、予備も一緒にそろえておくと現場で困りません。",
   "ナチュラムで釣り用品を見る"),
 ("bousai-calc", "Jackery ポータブル電源"): ("停電対策に、ポータブル電源という備え",
   "スマホの充電や照明だけなら小型、冷蔵庫や医療機器まで考えるなら容量の大きいものを。使いたい家電の消費電力と、使用時間を目安に選んでください。",
   "Jackeryでポータブル電源を見る"),
 ("bousai-calc", "非常食のアルファー食品"): ("非常食は、家族の人数×日数でそろえる",
   "上の計算で出た必要量を目安に、主食とおかず、甘いものまで組み合わせると食べ続けやすくなります。賞味期限を確認して、日常で食べて補充する回転備蓄がおすすめです。",
   "アルファー食品で非常食を見る"),
 ("diy-calc", "BRIGHT DIY"): ("DIYの材料と道具は、作業内容から逆算してそろえる",
   "切る・留める・塗るのどの作業かで必要な道具が変わります。消耗品は少し多めに、工具は長く使うものほど持ちやすさで選ぶと作業が進みます。",
   "BRIGHT DIYでDIY用品を見る"),
 ("garden", "生きてる肥料"): ("野菜づくりは、土づくりと肥料から",
   "植え付け前の元肥と、生育中の追肥で役割が違います。育てる野菜と土の状態に合わせて、成分表示を見ながら選んでください。",
   "生きてる肥料で家庭菜園用の肥料を見る"),
 ("chord", "イケベ楽器店オンラインストア"): ("ギターを始めるなら、楽器と一緒に小物も",
   "チューナー、カポ、ピック、予備の弦があると練習が止まりません。弦は切れるものなので、最初から予備を用意しておくのがおすすめです。",
   "イケベ楽器店で楽器・小物を見る"),
 ("hyakumeizan", "エルブレス"): ("登山装備は、靴・ザック・雨具の3点から",
   "靴は足に合うものを試し履きして選ぶのが一番大切です。雨具は上下セパレートタイプだと動きやすく、体温を保ちやすくなります。",
   "エルブレスで登山用品を見る"),
 ("mlb", "ゼビオオンラインストア"): ("野球観戦のお供に、応援グッズとスポーツ用品",
   "観戦用のタオルやウェアから、自分でプレーするためのグラブ・バットまで。プレー用は利き手やサイズを確認して選んでください。",
   "ゼビオでスポーツ用品を見る"),
 ("books", "復刊ドットコム"): ("絶版で手に入らない本は、復刊リクエストという手も",
   "古書で高騰している本や、図書館にもない本は、復刊のリクエストを出しておく方法があります。読みたい本のタイトルで探してみてください。",
   "復刊ドットコムで本を探す"),
 ("manner", "シャディギフトモール"): ("お祝い・お返しの品は、相手の暮らしに合わせて",
   "消えもの（食品や日用品）は贈る相手を選ばず喜ばれやすい定番です。のしや名入れの要否も、あわせて確認して選んでください。",
   "シャディギフトモールでギフトを見る"),
 ("recall", "あかまる防災 防災グッズセット"): ("防災グッズは、セットで一式そろえる方法も",
   "水・食料・ライト・衛生用品を一つずつ集めるのが大変なら、セット品から始めて家族構成に合わせて足していくのが現実的です。",
   "あかまる防災で防災グッズを見る"),
}
# label -> [(slugキーワード, 見出し, 本文, CTA), ...]（上から順に最初に当たったものを使う）
_AD_CONTEXT = {
 "楽天アフィリエイト": [
  (("cooking", "rice", "bakers", "coffee", "seasonal-food", "nutrition", "food-additives"),
   "台所仕事が楽になる、キッチン用品の選び方",
   "毎日使う調理器具は、洗いやすさと収納場所まで考えて選ぶと長く使えます。計量や下ごしらえを助ける小物からそろえるのもおすすめです。",
   "楽天でキッチン用品を探す"),
  (("baby", "due-date", "childcare"),
   "育児グッズは、月齢と使う場面で選ぶ",
   "ベビー用品は使う期間が短いものも多いので、月齢の目安と使用場面を確認してから選ぶのがおすすめです。消耗品はまとめ買いも検討してみてください。",
   "楽天でベビー・キッズ用品を探す"),
  (("aquarium",),
   "水槽用品は、生体の種類と水槽サイズに合わせて",
   "フィルターやヒーターは水槽の大きさに対応したものを選ぶのが基本です。水質を保つ消耗品は、予備があると安心です。",
   "楽天で水槽用品を探す"),
  (("pet",),
   "ペット用品は、種類・年齢・体格に合わせて選ぶ",
   "フードやおやつは年齢と体調に合ったものを、用品はサイズ表示を確認して選んでください。消耗品は定期的に補充できる形が便利です。",
   "楽天でペット用品を探す"),
  (("bbq", "party"),
   "バーベキュー・集まりの道具は、人数から逆算して",
   "コンロやテーブルは参加人数に合った大きさを選ぶと準備が楽になります。紙皿やカトラリーなどの消耗品も忘れずに。",
   "楽天でアウトドア・パーティー用品を探す"),
  (("bike", "tire", "marathon"),
   "スポーツ用品は、サイズと用途の確認から",
   "シューズやウェアはサイズ展開と用途（練習用・本番用）を確認して選ぶのがおすすめです。消耗品は予備があると練習が止まりません。",
   "楽天でスポーツ用品を探す"),
  (("sleep",),
   "寝具は、季節と洗いやすさで選ぶ",
   "枕や敷きパッドは、寝姿勢と季節に合ったものを選ぶと眠りやすくなります。洗濯できるかどうかも長く使ううえで大切な確認ポイントです。",
   "楽天で寝具を探す"),
  (("tsubo", "curtain", "lumen", "detergent", "garbage", "coin-laundry"),
   "暮らしの道具は、使う場面と置き場所から選ぶ",
   "住まい用品はサイズ採寸が失敗を防ぐ一番のポイントです。消耗品は詰め替えやまとめ買いで補充しやすい形を選んでみてください。",
   "楽天で暮らし・住まい用品を探す"),
  (("heat", "pm25", "weekly-weather", "public-toilets", "power-supply"),
   "暑さ・災害への備えは、グッズから整える",
   "携帯扇風機や冷却グッズ、非常用の備蓄品など、場面ごとに必要なものが変わります。家族の人数と置き場所を考えてそろえてください。",
   "楽天で防災・暑さ対策グッズを探す"),
  (("fertilizer", "pesticide"),
   "園芸用品は、育てる植物と土の状態に合わせて",
   "肥料や薬剤は成分表示と使用方法を確認して選ぶのが基本です。手袋やじょうろなどの基本道具も一緒にそろえると作業が進みます。",
   "楽天で園芸用品を探す"),
  (("rebar", "wire", "pipe", "torque", "print-paper", "pallet", "inventory", "ec-fee", "restaurant", "salon", "gpu", "mitsumori", "contract", "yakkiho"),
   "仕事道具は、作業効率と消耗品の補充しやすさで選ぶ",
   "業務で使う道具や消耗品は、規格とサイズの確認が第一です。よく使うものは予備を置いておくと、作業が止まる心配が減ります。",
   "楽天で仕事道具・業務用品を探す"),
  (("drill", "kanji", "periodic", "wikipedia", "wareki"),
   "学習用品は、続けやすさで選ぶ",
   "ドリルや参考書は学年と目的に合ったものを、文具は手に合うものを選ぶと続けやすくなります。消耗品の文具は予備があると安心です。",
   "楽天で学習用品・文具を探す"),
  (("game", "anime"),
   "ゲーム・ホビー用品は、対応機種とサイズ確認から",
   "周辺機器は対応機種を、グッズはサイズと素材を確認して選んでください。収納用品と一緒にそろえると部屋も片付きます。",
   "楽天でゲーム・ホビー用品を探す"),
  (("anniversary", "warikan", "birthstone", "furusato", "postal", "pref-engi"),
   "贈り物は、相手の暮らしに合う消えものから",
   "食品や日用品などの消えものは、贈る相手を選ばず喜ばれやすい定番です。のしや配送日の指定ができるかも確認してみてください。",
   "楽天でギフトを探す"),
  (("fuel", "gasoline", "ev-charging", "commuter"),
   "車・通勤グッズは、使う場面から選ぶ",
   "車内用品は車種への適合を、通勤グッズは持ち運びやすさを確認して選ぶのがおすすめです。消耗品は予備があると安心です。",
   "楽天で車用品・通勤グッズを探す"),
 ],
 "MINISFORUM": [
  (("game",),
   "ゲーム用ミニPCは、遊びたいタイトルから逆算して",
   "ミニPCは置き場所を取らないのが魅力です。遊びたいゲームの推奨環境を確認して、グラフィック性能とメモリ容量に余裕のある構成を選んでください。",
   "MINISFORUMでミニPCを見る"),
  (("gpu", "token", "ai", "prompt", "llm"),
   "AI作業用のPCは、メモリ容量に余裕を",
   "ローカルでAIツールを動かすなら、メモリとストレージの容量が効いてきます。省スペースなミニPCなら、作業机の上にも置きやすくなります。",
   "MINISFORUMでミニPCを見る"),
  (("csv", "table", "sheet", "pdf", "slide", "data", "formula", "json", "markdown"),
   "表計算・資料作業の相棒に、省スペースなミニPC",
   "モニターの裏や机の隅に置けるミニPCは、作業スペースを広く使えます。メモリ容量と接続端子の数を確認して選んでください。",
   "MINISFORUMでミニPCを見る"),
 ],
 "OM SYSTEM": [
  (("star", "iss", "meteor", "asteroid", "rocket", "solar", "birth-moon"),
   "星空・天体撮影は、明るいレンズと三脚から",
   "夜空を撮るなら、明るい広角レンズとしっかりした三脚が基本装備です。カメラ本体は長時間露光や手ぶれ補正の仕様を確認して選んでください。",
   "OM SYSTEMでカメラ・レンズを見る"),
  (("nature",),
   "野鳥・自然撮影は、望遠レンズが主役",
   "遠くの被写体を撮るなら望遠レンズと、素早くピントを合わせられる本体の組み合わせが大切です。持ち運びやすさも含めて選んでください。",
   "OM SYSTEMでカメラ・レンズを見る"),
  (("depth", "photo", "image"),
   "写真の表現は、レンズ選びで変わる",
   "ぼけを活かしたいなら明るい単焦点、場面を広く写したいなら広角レンズ。撮りたい写真から逆算してレンズを選ぶのがおすすめです。",
   "OM SYSTEMでカメラ・レンズを見る"),
 ],
 "シャディギフトモール": [
  (("baby", "due-date"),
   "出産祝いは、実用的な消えものが喜ばれやすい",
   "おむつやベビー用品などの消耗品、食品の詰め合わせは贈る相手を選ばない定番です。のしの表書きもあわせて確認してください。",
   "シャディギフトモールで出産祝いを見る"),
  (("funeral",),
   "香典返し・お返しは、品物と挨拶状をセットで",
   "お返しの品は消えものが基本で、挨拶状を添えるのが一般的です。地域の慣習も確認しながら選んでください。",
   "シャディギフトモールでお返しの品を見る"),
  (("anniversary", "birthstone", "rokuyo", "kichijitsu"),
   "結婚・記念日の贈り物は、相手の暮らしに合わせて",
   "食品や日用品の詰め合わせは、相手の好みが分からなくても贈りやすい定番です。名入れやのしの要否も確認して選んでください。",
   "シャディギフトモールでギフトを見る"),
  (("warikan", "party"),
   "お礼・手土産は、人数分に分けやすい品を",
   "個包装のお菓子や飲み物は、職場や集まりへのお礼に配りやすくて便利です。賞味期限と個数を確認して選んでください。",
   "シャディギフトモールでギフトを見る"),
 ],
 "スツーレ": [
  (("evacuation", "earthquake", "volcano"),
   "避難用の備えは、持ち出し袋から整える",
   "水・食料・ライト・モバイルバッテリー・衛生用品を、家族の人数分そろえるのが基本です。置き場所は玄関近くなど、すぐ持ち出せる場所がおすすめです。",
   "スツーレで防災グッズを見る"),
  (("typhoon", "river"),
   "台風・大雨の備えは、停電と断水を想定して",
   "懐中電灯やランタン、携帯トイレ、給水用の容器があると、停電・断水の夜も落ち着いて過ごせます。事前に使い方も確認しておきましょう。",
   "スツーレで防災グッズを見る"),
  (("public-toilets",),
   "携帯トイレは、災害時の必需品",
   "断水時はトイレが一番困ります。携帯トイレは家族の人数×日数分を目安に、車や職場にも分けて置いておくと安心です。",
   "スツーレで防災グッズを見る"),
 ],
 "あかまる防災 防災グッズセット": [
  (("evacuation", "river"),
   "防災セットは、家族構成に合わせて足していく",
   "一式そろったセットから始めると、抜け漏れが少なくなります。乳幼児やペットがいる家庭は、それぞれに必要なものを追加してください。",
   "あかまる防災で防災グッズセットを見る"),
 ],
 "非常食のアルファー食品": [
  (("evacuation", "earthquake", "typhoon"),
   "非常食は、主食＋おかず＋甘いもので組み立てる",
   "同じ味ばかりだと食べ続けにくいので、種類を混ぜてそろえるのがおすすめです。賞味期限を確認して、日常で食べて補充する回転備蓄にしましょう。",
   "アルファー食品で非常食を見る"),
 ],
 "Jackery ポータブル電源": [
  (("electricity-cost", "power-supply"),
   "ポータブル電源は、停電対策と節電の両方に",
   "使いたい家電の消費電力と使用時間を目安に、容量を選んでください。ソーラーパネルと組み合わせれば、停電時も充電を続けられます。",
   "Jackeryでポータブル電源を見る"),
  (("earthquake", "typhoon"),
   "災害時の電源確保に、ポータブル電源",
   "スマホの充電や照明、情報収集のための電源があると安心感が違います。容量は使いたい家電に合わせて選んでください。",
   "Jackeryでポータブル電源を見る"),
 ],
 "ゼビオオンラインストア": [
  (("bike", "tire"),
   "自転車用品は、サイズと規格の確認から",
   "タイヤやチューブはサイズ表記を、ウェアやヘルメットはサイズ展開を確認して選んでください。消耗品は予備があると安心です。",
   "ゼビオで自転車用品を見る"),
  (("marathon",),
   "ランニング用品は、シューズ選びが要",
   "シューズは走る距離と路面に合ったものを、ウェアは季節に合った素材を選ぶのがおすすめです。サイズは足長と幅の両方を確認してください。",
   "ゼビオでランニング用品を見る"),
  (("size", "torque"),
   "スポーツ用品は、サイズ表記を確認して選ぶ",
   "ウェアやシューズはブランドでサイズ感が違うので、サイズ表を見て選ぶのが失敗しにくい方法です。用途に合った機能も確認してください。",
   "ゼビオでスポーツ用品を見る"),
 ],
 "BRIGHT DIY": [
  (("curtain", "tsubo"),
   "住まいのDIYは、採寸と材料選びから",
   "カーテンや棚まわりのDIYは、寸法を測ってから材料を選ぶのが失敗を防ぐコツです。取り付け金具や工具も一緒にそろえてください。",
   "BRIGHT DIYでDIY用品を見る"),
  (("rebar", "wire", "pipe"),
   "現場作業の道具は、規格に合ったものを",
   "工具や消耗品は規格とサイズの確認が第一です。よく使うものは予備を置いておくと作業が止まりません。",
   "BRIGHT DIYで工具・DIY用品を見る"),
  (("dew-point",),
   "結露対策のDIYグッズをそろえる",
   "断熱シートや結露吸水テープなど、窓まわりの対策グッズから始めるのが手軽です。貼る面のサイズを測ってから選んでください。",
   "BRIGHT DIYでDIY用品を見る"),
 ],
 "ナチュラム": [
  (("hiking",),
   "登山・ハイキング装備は、靴とザックから",
   "靴は足に合うものを、ザックは日帰りか泊まりかで容量を選ぶのが基本です。雨具と防寒着も忘れずにそろえてください。",
   "ナチュラムで登山用品を見る"),
  (("camp-supplies",),
   "キャンプ用品は、泊まる・食べる・くつろぐの順に",
   "テントと寝具、調理道具、テーブルとチェアの順にそろえると無駄が少なくなります。使う人数と季節に合わせて選んでください。",
   "ナチュラムでキャンプ用品を見る"),
  (("bbq",),
   "バーベキュー道具は、人数に合ったコンロ選びから",
   "コンロの大きさと炭の量は参加人数で決まります。トングや軍手、クーラーボックスなどの小物も一緒にそろえると準備が楽になります。",
   "ナチュラムでバーベキュー用品を見る"),
  (("beach", "sea-temperature"),
   "海遊びの道具は、安全装備からそろえる",
   "ライフジャケットやマリンシューズなど、安全に関わるものから選ぶのがおすすめです。日焼け対策や防水ケースもあると便利です。",
   "ナチュラムでマリン用品を見る"),
  (("heat",),
   "暑さ対策のアウトドアグッズをそろえる",
   "日よけや冷却グッズ、保冷ボトルなど、屋外で過ごす時間を快適にする道具があります。使う場面に合わせて選んでください。",
   "ナチュラムでアウトドア用品を見る"),
 ],
 "エルブレス": [
  (("hiking",),
   "登山装備は、靴・ザック・雨具の3点から",
   "靴は足に合うものを試し履きして選ぶのが一番大切です。ザックは日帰りか泊まりかで容量を、雨具は上下セパレートタイプを選ぶのがおすすめです。",
   "エルブレスで登山用品を見る"),
  (("camp-supplies",),
   "キャンプ用品は、泊まる道具からそろえる",
   "テント、寝袋、マットの3点がそろえば泊まれます。あとは調理道具やランタンを少しずつ足していくのがおすすめです。",
   "エルブレスでキャンプ用品を見る"),
 ],
 "ONEKOSAMA OINUSAMA": [
  (("pet-age", "vet-dose"),
   "ペット用品は、年齢と体格に合わせて選ぶ",
   "フードやおやつは年齢と体調に合ったものを、用品はサイズ表示を確認して選んでください。消耗品は補充しやすい形が便利です。",
   "ONEKOSAMA OINUSAMAでペット用品を見る"),
  (("aquarium",),
   "ペットまわりの用品をまとめてそろえる",
   "フードや衛生用品などの消耗品は、予備があると安心です。種類とサイズを確認して選んでください。",
   "ONEKOSAMA OINUSAMAでペット用品を見る"),
 ],
 "生きてる肥料": [
  (("fertilizer",),
   "肥料は、成分表示と育てる野菜に合わせて",
   "元肥と追肥で役割が違うので、使うタイミングに合ったものを選んでください。量は表示の目安を守るのが基本です。",
   "生きてる肥料で家庭菜園用の肥料を見る"),
  (("pesticide",),
   "野菜づくりは、土づくりから整える",
   "健康な土は病害虫に強い株を育てます。植え付け前の土づくりと、生育中の追肥を組み合わせて選んでください。",
   "生きてる肥料で家庭菜園用の肥料を見る"),
 ],
 "イケベ楽器店オンラインストア": [
  (("bpm",),
   "楽器の小物は、練習を止めないための必需品",
   "メトロノームやチューナー、予備の弦やスティックなど、消耗品と小物をそろえておくと練習が続けやすくなります。",
   "イケベ楽器店で楽器・小物を見る"),
 ],
 "復刊ドットコム": [
  (("reading", "library", "ndl", "aozora"),
   "絶版で手に入らない本は、復刊リクエストという手も",
   "古書で高騰している本や、図書館にもない本は、復刊のリクエストを出しておく方法があります。読みたい本のタイトルで探してみてください。",
   "復刊ドットコムで本を探す"),
 ],
 "Nice Way": [
  (("care-staff", "pharmacy-days"),
   "介護用品は、使う人と介助する人の両方に合わせて",
   "消耗品はサイズと吸収量などの表示を確認して選ぶのが基本です。日常で使うものは、補充しやすい形を選んでください。",
   "Nice Wayで介護用品を見る"),
 ],
 "ノートンストア": [
  (("password", "wifi"),
   "セキュリティソフトは、台数と期間で選ぶ",
   "守りたい端末の台数と、更新期間を確認して選ぶのが基本です。パスワード管理などの付属機能もあわせて比べてみてください。",
   "ノートンストアでセキュリティソフトを見る"),
 ],
}
# プログラム汎用（文脈に当たらない場合。slugで分散させて同じ文の大量重複を避ける）
_AD_GENERIC = {
 "楽天アフィリエイト": [
  ("暮らしの道具は、使う場面から選ぶ",
   "毎日使うものほど、サイズと置き場所、洗いやすさまで考えて選ぶと長く使えます。消耗品は補充しやすい形も検討してみてください。",
   "楽天で商品を探す"),
  ("買い物は、規格とサイズの確認から",
   "用品はサイズ表記と対応規格を確認して選ぶのが、失敗を防ぐ一番のポイントです。よく使う消耗品は予備があると安心です。",
   "楽天で商品を探す"),
  ("必要なものは、カテゴリから探すと見つけやすい",
   "用途に合ったカテゴリから絞り込むと、候補を比べやすくなります。サイズや素材などの表示を確認して選んでください。",
   "楽天で商品を探す"),
 ],
 "MINISFORUM": [
  ("省スペースなミニPCは、置き場所から選べる",
   "モニターの裏や机の隅に置けるミニPCは、作業スペースを広く使えます。用途に合わせてメモリ容量と接続端子を確認してください。",
   "MINISFORUMでミニPCを見る"),
  ("ミニPC選びは、用途とメモリ容量が要",
   "事務作業か、ゲームか、AI作業かで必要な性能が変わります。ストレージの容量と拡張性もあわせて確認して選んでください。",
   "MINISFORUMでミニPCを見る"),
  ("デスクを広く使いたいなら、ミニPCという選択肢",
   "本体が小さい分、モニターやキーボードにスペースを回せます。接続したい周辺機器の数に合わせて端子を確認してください。",
   "MINISFORUMでミニPCを見る"),
 ],
 "OM SYSTEM": [
  ("カメラ・レンズは、撮りたい写真から逆算して",
   "被写体と撮影場面で必要なレンズが変わります。持ち運びやすさも含めて、長く使える組み合わせを選んでください。",
   "OM SYSTEMでカメラ・レンズを見る"),
  ("レンズ選びで、写真の表現が変わる",
   "広角、標準、望遠で写り方が大きく変わります。撮りたい場面を思い浮かべて選ぶのがおすすめです。",
   "OM SYSTEMでカメラ・レンズを見る"),
  ("撮影機材は、持って出かけたくなる軽さも大切",
   "重い機材は持ち出す機会が減りがちです。性能と携帯性のバランスを見て選んでください。",
   "OM SYSTEMでカメラ・レンズを見る"),
 ],
 "シャディギフトモール": [
  ("贈り物は、相手の暮らしに合う消えものから",
   "食品や日用品の詰め合わせは、相手の好みが分からなくても贈りやすい定番です。のしや配送日の指定も確認してみてください。",
   "シャディギフトモールでギフトを見る"),
  ("お祝い・お返しの品は、のしと表書きまで確認して",
   "品物選びとあわせて、のしの種類と表書きの確認が大切です。消えものは贈る相手を選ばず喜ばれやすい定番です。",
   "シャディギフトモールでギフトを見る"),
  ("ギフトは、個包装で分けやすい品が便利",
   "職場や集まりへの贈り物は、個包装で配りやすい品が重宝します。個数と賞味期限を確認して選んでください。",
   "シャディギフトモールでギフトを見る"),
 ],
 "スツーレ": [
  ("防災グッズは、家族の人数分を目安にそろえる",
   "水・食料・ライト・衛生用品を人数分そろえるのが基本です。置き場所はすぐ持ち出せる場所がおすすめです。",
   "スツーレで防災グッズを見る"),
  ("備えは、停電と断水を想定して整える",
   "懐中電灯やランタン、携帯トイレ、給水用の容器があると安心です。事前に使い方も確認しておきましょう。",
   "スツーレで防災グッズを見る"),
  ("防災用品は、日常でも使えるものから",
   "モバイルバッテリーや懐中電灯など、普段使いできるものからそろえると備えが続きます。消耗品は期限の確認も忘れずに。",
   "スツーレで防災グッズを見る"),
 ],
 "あかまる防災 防災グッズセット": [
  ("防災セットは、家族構成に合わせて足していく",
   "一式そろったセットから始めると抜け漏れが少なくなります。必要なものを追加して、わが家の備えに仕上げてください。",
   "あかまる防災で防災グッズセットを見る"),
  ("備えは、持ち出し袋から整える",
   "水・食料・ライト・衛生用品を家族の人数分そろえるのが基本です。玄関近くなど、すぐ持ち出せる場所に置いてください。",
   "あかまる防災で防災グッズセットを見る"),
  ("防災グッズは、置き場所まで決めてそろえる",
   "買ったまま押し入れの奥では、いざという時に取り出せません。置き場所と中身の確認までセットで考えてください。",
   "あかまる防災で防災グッズセットを見る"),
 ],
 "非常食のアルファー食品": [
  ("非常食は、主食＋おかず＋甘いもので組み立てる",
   "種類を混ぜてそろえると食べ続けやすくなります。賞味期限を確認して、回転備蓄にしましょう。",
   "アルファー食品で非常食を見る"),
  ("非常食は、家族の人数×日数でそろえる",
   "必要量を目安に、水と一緒にそろえるのが基本です。日常で食べて補充する形にすると期限切れを防げます。",
   "アルファー食品で非常食を見る"),
  ("備蓄食は、食べ慣れた味を選ぶ",
   "災害時は食べ慣れた味が安心につながります。普段の食事に近いものを中心にそろえてください。",
   "アルファー食品で非常食を見る"),
 ],
 "Jackery ポータブル電源": [
  ("ポータブル電源は、使いたい家電から容量を選ぶ",
   "スマホの充電や照明だけなら小型、家電まで考えるなら容量の大きいものを。消費電力と使用時間を目安に選んでください。",
   "Jackeryでポータブル電源を見る"),
  ("停電対策に、ポータブル電源という備え",
   "情報収集と照明のための電源があると、停電の夜も落ち着いて過ごせます。容量は使いたい家電に合わせて選んでください。",
   "Jackeryでポータブル電源を見る"),
  ("アウトドアと防災、両方に使える電源を",
   "キャンプや車中泊でも使えるポータブル電源は、備えとしても無駄になりません。重さと容量のバランスで選んでください。",
   "Jackeryでポータブル電源を見る"),
 ],
 "ゼビオオンラインストア": [
  ("スポーツ用品は、サイズと用途の確認から",
   "シューズやウェアはサイズ表を見て選ぶのが失敗しにくい方法です。用途に合った機能も確認してください。",
   "ゼビオでスポーツ用品を見る"),
  ("運動用品は、続けるための道具からそろえる",
   "シューズとウェアがそろえば始められます。消耗品は予備があると練習が止まりません。",
   "ゼビオでスポーツ用品を見る"),
  ("スポーツグッズは、季節に合わせて選ぶ",
   "ウェアは季節に合った素材を、用品は使う場面に合ったものを選ぶのがおすすめです。",
   "ゼビオでスポーツ用品を見る"),
 ],
 "BRIGHT DIY": [
  ("DIYの材料と道具は、作業内容から逆算して",
   "切る・留める・塗るのどの作業かで必要な道具が変わります。消耗品は少し多めにそろえてください。",
   "BRIGHT DIYでDIY用品を見る"),
  ("工具は、持ちやすさで選ぶと作業が進む",
   "長く使う工具ほど、手に合うものを選ぶのが大切です。規格とサイズの確認も忘れずに。",
   "BRIGHT DIYで工具・DIY用品を見る"),
  ("住まいの手入れは、小さなDIYから",
   "補修材や取り付け金具など、小さな作業の道具からそろえると始めやすくなります。",
   "BRIGHT DIYでDIY用品を見る"),
 ],
 "ナチュラム": [
  ("アウトドア用品は、使う場面からそろえる",
   "キャンプ、釣り、登山で必要な道具が変わります。季節と人数に合わせて選んでください。",
   "ナチュラムでアウトドア用品を見る"),
  ("外遊びの道具は、安全装備から",
   "雨具や防寒着、ライトなど、安全に関わるものからそろえるのがおすすめです。",
   "ナチュラムでアウトドア用品を見る"),
  ("アウトドア用品は、消耗品の予備も忘れずに",
   "電池や燃料、仕掛けなどの消耗品は予備があると現場で困りません。",
   "ナチュラムでアウトドア用品を見る"),
 ],
 "エルブレス": [
  ("登山・アウトドア装備は、靴からそろえる",
   "靴は足に合うものを試し履きして選ぶのが一番大切です。雨具と防寒着も忘れずに。",
   "エルブレスで登山・アウトドア用品を見る"),
  ("山の装備は、季節と行程に合わせて",
   "日帰りか泊まりか、季節はどうかで必要な道具が変わります。ザックの容量から逆算して選んでください。",
   "エルブレスで登山・アウトドア用品を見る"),
  ("アウトドア用品は、軽さと丈夫さのバランスで",
   "持って歩く道具は重さが効いてきます。用途に合った範囲で軽いものを選んでください。",
   "エルブレスで登山・アウトドア用品を見る"),
 ],
 "ONEKOSAMA OINUSAMA": [
  ("ペット用品は、種類・年齢・体格に合わせて",
   "フードやおやつは年齢と体調に合ったものを、用品はサイズ表示を確認して選んでください。",
   "ONEKOSAMA OINUSAMAでペット用品を見る"),
  ("ペットの消耗品は、補充しやすい形が便利",
   "フードや衛生用品は切らすと困るので、予備や定期補充の形を検討してみてください。",
   "ONEKOSAMA OINUSAMAでペット用品を見る"),
  ("ペット用品は、使う場面から選ぶ",
   "散歩、食事、衛生管理など場面ごとに必要なものが変わります。サイズと素材を確認して選んでください。",
   "ONEKOSAMA OINUSAMAでペット用品を見る"),
 ],
 "生きてる肥料": [
  ("野菜づくりは、土づくりと肥料から",
   "元肥と追肥で役割が違うので、使うタイミングに合ったものを選んでください。",
   "生きてる肥料で家庭菜園用の肥料を見る"),
  ("肥料は、成分表示を見て選ぶ",
   "育てる野菜と土の状態に合わせて、成分と量の目安を確認して選んでください。",
   "生きてる肥料で家庭菜園用の肥料を見る"),
  ("家庭菜園は、土を整えるところから",
   "健康な土は野菜の生育を支えます。植え付け前の土づくりから始めてください。",
   "生きてる肥料で家庭菜園用の肥料を見る"),
 ],
 "イケベ楽器店オンラインストア": [
  ("楽器と小物は、セットでそろえると練習が続く",
   "チューナーや予備の弦などの小物があると、練習が止まりません。消耗品は予備を用意してください。",
   "イケベ楽器店で楽器・小物を見る"),
  ("楽器選びは、弾きたい曲から逆算して",
   "ジャンルと演奏場面で合う楽器が変わります。小物も一緒にそろえてください。",
   "イケベ楽器店で楽器・小物を見る"),
  ("音楽用品の消耗品は、予備があると安心",
   "弦やピック、スティックなどは切れたり失くしたりするもの。予備を置いておくのがおすすめです。",
   "イケベ楽器店で楽器・小物を見る"),
 ],
 "復刊ドットコム": [
  ("絶版で手に入らない本は、復刊リクエストという手も",
   "古書で高騰している本は、復刊のリクエストを出しておく方法があります。タイトルで探してみてください。",
   "復刊ドットコムで本を探す"),
  ("読みたい本が品切れなら、復刊の可能性を探る",
   "出版社に復刊の希望を届ける仕組みがあります。気になる本のタイトルで確認してみてください。",
   "復刊ドットコムで本を探す"),
  ("本探しは、古書と復刊の両方から",
   "手に入らない本は、古書市場と復刊リクエストの両方を当たるのが近道です。",
   "復刊ドットコムで本を探す"),
 ],
 "Nice Way": [
  ("介護用品は、使う人と介助する人の両方に合わせて",
   "消耗品はサイズなどの表示を確認して選ぶのが基本です。補充しやすい形も検討してください。",
   "Nice Wayで介護用品を見る"),
  ("介護の消耗品は、切らさない工夫を",
   "日常で使うものは予備があると安心です。サイズと種類を確認して選んでください。",
   "Nice Wayで介護用品を見る"),
  ("介護用品は、使う場面から選ぶ",
   "食事、入浴、排泄など場面ごとに必要なものが変わります。表示を確認して選んでください。",
   "Nice Wayで介護用品を見る"),
 ],
 "ノートンストア": [
  ("セキュリティソフトは、台数と期間で選ぶ",
   "守りたい端末の台数と更新期間を確認して選ぶのが基本です。付属機能も比べてみてください。",
   "ノートンストアでセキュリティソフトを見る"),
  ("端末の守りは、ソフトと設定の両方で",
   "セキュリティソフトを入れたら、更新を切らさないことが大切です。台数に合ったプランを選んでください。",
   "ノートンストアでセキュリティソフトを見る"),
  ("セキュリティ対策は、家族の端末までまとめて",
   "守りたい台数を数えてから選ぶと、無駄のないプランにできます。期間もあわせて確認してください。",
   "ノートンストアでセキュリティソフトを見る"),
 ],
}

def _ad_copy(slug, label):
    """物販系なら (見出し, 本文, CTA)、サービス系なら None を返す。"""
    if (slug, label) in _AD_SPECIFIC:
        return _AD_SPECIFIC[(slug, label)]
    for keywords, head, body, cta in _AD_CONTEXT.get(label, []):
        if any(k in slug for k in keywords):
            return (head, body, cta)
    variants = _AD_GENERIC.get(label)
    if not variants:
        return None
    import zlib
    return variants[zlib.crc32(f"{slug}|{label}".encode()) % len(variants)]

# A8リンククリック計測: affiliate_click（program_name / link_text / link_url / page_path）
AFFILIATE_CLICK_JS = "<script>document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[href*=\"px.a8.net\"]');if(!a)return;var p={program_name:a.dataset.program||'',link_text:a.textContent.trim().slice(0,100)};try{dataLayer.push(Object.assign({event:'affiliate_click'},p))}catch(x){}try{gtag('event','affiliate_click',p)}catch(x){}},true)</script>"

def affiliate_block(slug, cap=3):
    items=[i for i in AFFILIATE.get(slug,[]) if (slug,i[0]) not in REMOVE_X][:cap]
    if not items:
        return ""
    cards = ""
    has_product = False
    for label, url, desc in items:
        mat = url.split("a8mat=")[-1]
        copy = _ad_copy(slug, label)
        if copy:
            has_product = True
            head, body, cta = copy
        else:
            head, body, cta = label, desc, f"{label}で詳細を見る"
        cards += ('<div class="ad-card">'
                  f'<p class="ad-head"><span class="pr-tag">PR</span>{esc(head)}</p>'
                  f'<p class="ad-body">{esc(body)}</p>'
                  f'<p><a class="ad-cta" data-program="{esc(label)}" href="{esc(url)}" rel="nofollow sponsored" target="_blank">{esc(cta)}</a>'
                  f'<img border="0" width="1" height="1" src="https://www10.a8.net/0.gif?a8mat={esc(mat)}" alt=""></p>'
                  + (f'<p class="ad-shop">{esc(label)} — {esc(desc)}</p>' if copy else '') + '</div>')
    heading = "おすすめの商品・サービス（広告）" if has_product else "関連サービス（広告）"
    return (f'<h2>{heading}</h2>'
            '<p class="pr-note">【PR】以下は広告（アフィリエイトリンク）です。購入や申込みをすると運営者に報酬が入ることがあります。</p>'
            f'<div class="ad-cards">{cards}</div>' + AFFILIATE_CLICK_JS)



# 離脱ポップアップ: トリガー=マウス上部離脱/滞在15秒+スクロール30%/下部90%到達、?pop=1で即時表示。
# フリークエンシーは1セッションあたり最大2回（sessionStorageに表示回数を記録）。
# 2回目は1回目を閉じた後に再度トリガー条件を満たしたときのみ表示する:
# マウス上部離脱は再度の離脱イベント、滞在条件は閉じてから改めて15秒+30%スクロール、
# 下部条件は一度90%未満へ戻ってから再度90%到達（閉じた直後の即時再表示を防ぐ）。
# GA4計測はGTM用dataLayer.push＋gtag直接対応（GTM経由ではカスタムイベントトリガー→GA4イベントタグが必要）。
EXIT_POPUP_JS = """<script>(function(){
var KEY='kdl-exit-popup-shown-v2',MAX=2,pop=document.getElementById('kdl-pop');
if(!pop)return;
var force=/[?&]pop=1(&|$)/.test(location.search);
var count=0;
try{count=parseInt(sessionStorage.getItem(KEY),10)||0;}catch(e){}
if(!force&&count>=MAX)return;
var open=false,start=Date.now(),at=0,lf=null,trigger='',armed=true;
function mark(){try{sessionStorage.setItem(KEY,String(count));}catch(e){}}
function track(name,params){
params=params||{};params.page_path=location.pathname;
try{window.dataLayer=window.dataLayer||[];var d={event:name};for(var k in params)d[k]=params[k];window.dataLayer.push(d);}catch(e){}
try{if(typeof window.gtag==='function')window.gtag('event',name,params);}catch(e){}
}
function show(t){
if(open)return;
if(count>=MAX&&t!=='manual')return;
open=true;count++;mark();trigger=t||'manual';at=Date.now();
if(trigger==='bottom')armed=false;
lf=document.activeElement;
pop.hidden=false;
track('exit_popup_view',{trigger:trigger,show_count:count});
var x=pop.querySelector('.kdl-pop-x');if(x)x.focus();
}
function close(method){
if(pop.hidden)return;
pop.hidden=true;open=false;
track('exit_popup_close',{close_method:method||'button',trigger:trigger,show_count:count,
dwell_seconds:at?Math.round((Date.now()-at)/100)/10:0});
document.removeEventListener('keydown',onKey,true);
if(lf&&lf.focus)lf.focus();
start=Date.now();
if(scrollRatio()>=0.9)armed=false;
}
pop.querySelectorAll('a[href]').forEach(function(a){
a.addEventListener('click',function(){
track('exit_popup_click',{trigger:trigger,show_count:count,link_url:a.href,
link_text:(a.textContent||'').trim().slice(0,100)});
});
});
function onKey(e){
if(e.key==='Escape'){e.preventDefault();close('esc');return;}
if(e.key!=='Tab')return;
var f=pop.querySelectorAll('a[href],button');
if(!f.length)return;
var first=f[0],last=f[f.length-1];
if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus();}
else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus();}
}
pop.querySelector('.kdl-pop-x').addEventListener('click',function(){close('button');});
pop.querySelector('.kdl-pop-bg').addEventListener('click',function(){close('backdrop');});
document.addEventListener('keydown',function(e){if(!pop.hidden)onKey(e);},true);
document.addEventListener('mouseout',function(e){
if(!e.relatedTarget&&e.clientY<=8)show('mouse_leave');
});
function scrollRatio(){
var d=document.documentElement;
var h=Math.max(d.scrollHeight,document.body?document.body.scrollHeight:0);
if(h<=window.innerHeight)return 1;
return (window.scrollY+window.innerHeight)/h;
}
function checkStay(){
if(open||count>=MAX)return false;
var r=scrollRatio();
if(r<0.9)armed=true;
if(r>=0.9&&armed){show('bottom');return true;}
if(Date.now()-start>=15000&&r>=0.3){show('time_scroll');return true;}
return false;
}
window.addEventListener('scroll',checkStay,{passive:true});
var timer=setInterval(function(){
if(count>=MAX&&!open){clearInterval(timer);return;}
checkStay();
},1000);
if(force)show('manual');
})();</script>"""

def exit_popup(slug, path, hub):
    return ""  # 2027-01-02 運営者承認で自動表示を停止(指示書v3 4-2前倒し)。戻す場合はこの行を消す。
    """離脱防止ポップアップ。おすすめ（関連ツール3件）＋カテゴリへの内部リンクのみ。
    ツールページ／カテゴリページ／ホームに付け、about・privacy・404には付けない。"""
    if slug and not path:
        spec = SEO_PAGES.get(slug) or {}
        recs = [r for r in spec.get("related", []) if r != slug and r not in HIDDEN_SLUGS][:3]
        hub = hub or spec.get("hub")
        if not recs:
            return ""
        cat_url = f"/category/{hub}/" if hub else "/"
        cat_label = f"{HUB_LABELS.get(hub, 'カテゴリ')}の一覧を見る" if hub else "カテゴリ一覧を見る"
    elif path.startswith("category/") and hub:
        recs = [s for s, sp in SEO_PAGES.items()
                if sp.get("hub") == hub or (hub == "work" and str(sp.get("hub", "")).startswith("work-"))][:3]
        if not recs:
            return ""
        cat_url, cat_label = "/", "カテゴリ一覧を見る"
    elif not slug and not path:
        recs = [s for s in ("diy-calc", "bousai-calc", "numerology") if s in SEO_PAGES]
        cat_url, cat_label = "/category/living/", "暮らし・住まいの一覧を見る"
    else:
        return ""
    lis = "".join(f'<li><a href="/{esc(r)}/">{esc(_site_name(r))}</a></li>' for r in recs)
    return (
        '<div class="kdl-pop" id="kdl-pop" hidden>'
        '<div class="kdl-pop-bg"></div>'
        '<div class="kdl-pop-card" role="dialog" aria-modal="true" '
        'aria-labelledby="kdl-pop-title" aria-label="おすすめの記事">'
        '<button type="button" class="kdl-pop-x" aria-label="閉じる">×</button>'
        '<h2 id="kdl-pop-title">おすすめの記事</h2>'
        '<p class="kdl-pop-lead">こちらもあわせてどうぞ。</p>'
        f'<ul class="kdl-pop-list">{lis}</ul>'
        f'<a class="kdl-pop-cat" href="{esc(cat_url)}">{esc(cat_label)}</a>'
        '<p class="kdl-pop-note">広告・PRを含みます</p>'
        '</div></div>' + EXIT_POPUP_JS)


# ---- 占い11ページ＋検索単位ページ: 公開日・更新日とFAQ構造化データ ----
FORTUNE_EXISTING = ["numerology", "kyusei", "shichusuimei", "tenchusatsu",
                    "kichijitsu", "moon-sign", "sukuyo", "tarot",
                    "yakudoshi", "birth-moon", "yume-uranai"]
FORTUNE_DATES = {s: ("2026-12-23", "2026-12-24") for s in FORTUNE_EXISTING}
FORTUNE_DATES.update({s: ("2026-12-24", "2026-12-24") for s in _F6_PAGES})

def _fortune_faq_pairs(slug):
    """既存本文のFAQを抽出。FAQ節が無いページは本文の事実から作る。"""
    from fortune_content import CONTENT as _FC
    if slug in _FC:
        text = _FC[slug]
        pairs = []
        for line in text.splitlines():
            if line.startswith("- Q. ") and " — A. " in line:
                q, a = line[5:].split(" — A. ", 1)
                pairs.append((q.strip(), a.strip()))
        if pairs:
            return pairs, False
        if "よくある質問" in text:
            sec = text.split("よくある質問", 1)[1]
            sec = re.split(r"\n#{2,3}\s", sec)[0]
            for m in re.finditer(r"^#### (.+)\n+(.+)$", sec, re.M):
                pairs.append((m.group(1).strip(), m.group(2).strip()))
            if pairs:
                return pairs, False
    handwritten = {
        "kichijitsu": [
            ("一粒万倍日と天赦日が重なる日はどう探せますか？",
             "年と月を選んだカレンダーで、表示する暦注を「一粒万倍日」と「天赦日」だけに絞り込むと、二つが重なる日を探しやすくなります。2027年・2028年の分は一覧表でも確認できます。"),
            ("ほかのサイトと吉日の判定が違うのはなぜですか？",
             "暦注の選び方は暦の発行元や流派によって違います。このページでは、どの規則で判定したかを採用ルールの表で公開しています。"),
            ("調べられる日付の範囲はどこまでですか？",
             "1920年1月1日から2031年12月31日までです。入力した日付はお使いの端末の中だけで計算し、どこにも送信しません。"),
        ],
        "moon-sign": [
            ("生まれた時刻が分からない場合はどうなりますか？",
             "空欄のままで大丈夫です。そのときは正午に生まれたものとして判定します。月星座がその日のうちに切り替わる場合は、何時から何座になるかを両方表示します。"),
            ("太陽星座と月星座の違いは何ですか？",
             "太陽星座は生まれたときに太陽が十二星座のどの区画にいたか、月星座は同じ瞬間に月がどの区画にいたかを表します。月はおよそ2日半で次の星座へ移るため、同じ月の生まれでも月星座は人によって変わります。"),
            ("海外で生まれた場合はどう入力しますか？",
             "生まれた時刻は日本時間に直して入力してください。判定は日本時間で行います。"),
        ],
        "birth-moon": [
            ("月齢はどの時刻で計算していますか？",
             "生まれた日の正午（日本時間）で計算しています。夜に生まれた人の空の月は、表示より最大で半日分ほど満ちているか欠けています。"),
            ("調べられる日付の範囲はどこまでですか？",
             "1920年から2031年までの日付を調べられます。入力した生年月日は送信も保存もしません。"),
            ("月齢15前後はどんな月ですか？",
             "月齢0に近いほど細く、15前後で丸い満月になります。月齢と月の形・呼び名の対応表をページ内に載せています。"),
        ],
        "yume-uranai": [
            ("夢の内容は送信・保存されますか？",
             "されません。判定はお使いの端末の中だけで行われます。結果は娯楽としてお楽しみください。"),
            ("辞書にない夢はどうなりますか？",
             "夢に出てきたものが辞書（45語）に見つからない場合も、印象や場面を選ぶと結果が表示されます。"),
            ("同じ夢でも結果は変わりますか？",
             "同じ入力・同じ日付なら必ず同じ結果になります。日付が変わると、ラッキーカラーなどが変わることがあります。"),
        ],
    }
    if slug in handwritten:
        return handwritten[slug], True
    return [], False

def page(site, title, desc, body, path, jsonld=None, hub=None, full_title=None, og_hub=None):
    slug = site["slug"]
    spec = SEO_PAGES.get(slug) if slug and not path else None
    if spec:
        if spec.get("title"):
            full_title = spec["title"]
        if spec.get("desc"):
            desc = spec["desc"]
        hub = hub or spec.get("hub")
        if spec.get("h1"):
            body = re.sub(r"(<h1[^>]*>).*?(</h1>)", lambda m: m.group(1) + esc(spec["h1"]) + m.group(2),
                          body, count=1, flags=re.S)
    if slug and not path and slug in _F6_PARENT:
        _lis = "".join(f'<li><a href="/{esc(_s)}/">{esc(_n)}</a></li>'
                       for _s, _n in _F6_PARENT[slug])
        body = body + f"<h2>対象別・年別のページ</h2><ul>{_lis}</ul>"
    if slug and not path and slug in FORTUNE_DATES and "FAQPage" not in str(jsonld):
        _pairs, _visible = _fortune_faq_pairs(slug)
        if _pairs:
            if _visible:
                body = body + "<h2>よくある質問</h2>" + "".join(
                    f"<h3>{esc(_q)}</h3><p>{esc(_a)}</p>" for _q, _a in _pairs)
            _faq_ld = {"@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": _q,
                 "acceptedAnswer": {"@type": "Answer", "text": _a}}
                for _q, _a in _pairs]}
            if isinstance(jsonld, dict) and "@graph" in jsonld:
                jsonld = {"@graph": jsonld["@graph"] + [_faq_ld]}
            elif jsonld:
                jsonld = {"@graph": [jsonld, _faq_ld]}
            else:
                jsonld = _faq_ld
    if slug and not path and "FAQPage" not in str(jsonld):
        _name = _site_name(slug)
        _pairs = [(f"{_name}では何ができますか？", desc),
                  ("結果を使うときの注意点は？",
                   "前提条件や入力値によって結果は変わります。ページ内の出典と前提を確認し、"
                   "重要な判断では公式情報でもあわせて確認してください。")]
        if "よくある質問" not in body:
            body = body + "<h2>よくある質問</h2>" + "".join(
                f"<h3>{esc(_q)}</h3><p>{esc(_a)}</p>" for _q, _a in _pairs)
        _faq_ld = {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": _q,
             "acceptedAnswer": {"@type": "Answer", "text": _a}}
            for _q, _a in _pairs]}
        if isinstance(jsonld, dict) and "@graph" in jsonld:
            jsonld = {"@graph": jsonld["@graph"] + [_faq_ld]}
        elif jsonld:
            jsonld = {"@graph": [jsonld, _faq_ld]}
        else:
            jsonld = _faq_ld
    # h1は1つだけ（2つ目以降はh2へ）
    _seen = [0]
    def _demote(m):
        _seen[0] += 1
        if _seen[0] == 1:
            return m.group(0)
        return m.group(0).replace("<h1", "<h2", 1).replace("</h1>", "</h2>")
    body = re.sub(r"<h1[^>]*>.*?</h1>", _demote, body, flags=re.S)
    # altのない画像に空altを付ける
    body = re.sub(r"<img(?![^>]*\balt=)", '<img alt=""', body)
    body = re.sub(r"<img(?![^>]*\\bloading=)", '<img loading="lazy" decoding="async"', body)
    if not full_title:
        full_title = title if title.endswith("| くらしデータラボ") else f"{title} | {site['name']}"
    url = f"{BASE}/{slug}/{path}" if slug else f"{BASE}/{path}"
    org = {"@type": "Organization", "name": "くらしデータラボ", "url": BASE + "/"}
    graph = [
        {"@type": "WebSite", "name": "くらしデータラボ", "url": BASE + "/",
         "inLanguage": "ja", "publisher": org},
        {"@type": "WebPage", "name": full_title, "description": desc, "url": url,
         "inLanguage": "ja", "isPartOf": {"@type": "WebSite", "name": "くらしデータラボ", "url": BASE + "/"},
         "publisher": org, "about": desc,
         **({"datePublished": FORTUNE_DATES[slug][0],
             "dateModified": FORTUNE_DATES[slug][1]}
            if slug and not path and slug in FORTUNE_DATES else {})},
    ]
    crumbs = [("くらしデータラボ", BASE + "/")]
    if hub:
        crumbs.append((HUB_LABELS.get(hub, hub), f"{BASE}/category/{hub}/"))
    if slug:
        crumbs.append((_site_name(slug) if not path else title, f"{BASE}/{slug}/" if not path else url))
    elif path in ("about.html", "privacy.html"):
        crumbs.append((title, url))
    if len(crumbs) > 1:
        graph.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": u}
            for i, (n, u) in enumerate(crumbs)]})
    if slug and not path:
        graph.append({"@type": "SoftwareApplication", "name": _site_name(slug),
                      "description": desc, "url": url, "applicationCategory": "UtilitiesApplication",
                      "operatingSystem": "Web", "inLanguage": "ja",
                      "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}})
    if jsonld:
        graph.append(jsonld)
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False,
                    separators=(",", ":"))
    gtm_head = (f"<script>(function(w,d,s,l,i){{w[l]=w[l]||[];w[l].push({{'gtm.start':"
                f"new Date().getTime(),event:'gtm.js'}});var f=d.getElementsByTagName(s)[0],"
                f"j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src="
                f"'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);"
                f"}})(window,document,'script','dataLayer','{GTM_ID}');</script>") if GTM_ID else ""
    gtm_body = (f'<noscript><iframe src="https://www.googletagmanager.com/ns.html?id={GTM_ID}" '
                f'height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>') if GTM_ID else ""
    if slug and not path:
        _fr = ROOT / "adsense_fragments" / f"{slug}.html"
        if _fr.exists():
            body = body + _fr.read_text(encoding="utf-8")
    summary = f'<p class="summary">{esc(desc)}</p>' if slug and not path else ""
    if slug and not path and slug in FORTUNE_DATES:
        summary += (f'<p class="dates">公開日: {FORTUNE_DATES[slug][0]} / '
                    f'更新日: {FORTUNE_DATES[slug][1]}</p>')
    og_img = f"{BASE}/og/{og_hub or hub or 'default'}.png"
    extra = ""
    if slug and not path:
        _txt=re.sub(r'<[^>]+>','',re.sub(r'<script.*?</script>|<style.*?</style>','',body,flags=re.S))
        _cap=min(3,1+len(re.sub(r'\s','',_txt))//700)
        extra = affiliate_block(slug,_cap) + related_block(slug)
        if len(re.findall(r"<h2[ >]", body + extra)) < 2:
            extra = (f"<h2>出典と前提</h2><p>データ出典: {esc(site['source'])}（{esc(site['licence'])}）。"
                     f"{esc(site['note'])}</p>") + extra
    crumb_html = " / ".join(
        f'<a href="{esc(u)}">{esc(n)}</a>' if i < len(crumbs) - 1 else esc(n)
        for i, (n, u) in enumerate(crumbs)) if len(crumbs) > 1 else ""
    return f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">{gtm_head}{ADSENSE_HEAD}
<link rel="preconnect" href="https://www.googletagmanager.com"><link rel="preconnect" href="https://pagead2.googlesyndication.com" crossorigin><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="{'noindex,follow' if is_noindex(slug) else 'index,follow,max-snippet:-1,max-image-preview:large,max-video-preview:-1'}">
<meta property="og:type" content="website">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(f'{BASE}/{path}' if slug and path in ('about.html', 'privacy.html') else url)}">
<meta property="og:site_name" content="くらしデータラボ">
<meta property="og:locale" content="ja_JP">
<meta property="og:image" content="{esc(og_img)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="{esc(f'{BASE}/{fortune_parent(slug)}/' if is_noindex(slug) else (f'{BASE}/{path}' if slug and path in ('about.html', 'privacy.html') else url))}">
<script type="application/ld+json">{ld}</script>
<style>{CSS}</style></head><body>{gtm_body}
<header class="site"><a class="brand" href="/">くらしデータラボ</a><nav aria-label="パンくず">{crumb_html}</nav>{('<p class="pr">広告・PRを含みます</p>' if slug and not path and AFFILIATE.get(slug) else '')}</header>
<main><article>{summary}{body}{extra}</article></main>
<footer class="site"><p><a href="/about.html">運営者情報</a> / <a href="/privacy.html">プライバシーポリシー</a> / <a href="/contact.html">お問い合わせ</a></p>
<p>データ出典: {esc(site['source'])}（{esc(site['licence'])}）</p>
<p>{esc(site['note'])}</p></footer>
{exit_popup(slug, path, hub)}
</body></html>"""

def write_site(site, pages):
    """pages: {relative_path: html}. Returns list of urls."""
    out = DIST / site["slug"]
    _old_lastmod = {}
    if (DIST / "sitemap.xml").exists():
        import re as _re0
        for _loc, _lm in _re0.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>",
                                      (DIST / "sitemap.xml").read_text(encoding="utf-8")):
            _old_lastmod[_loc] = _lm
    if (out / "sitemap.xml").exists():
        import re as _re
        for _loc, _lm in _re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>",
                                     (out / "sitemap.xml").read_text(encoding="utf-8")):
            _old_lastmod[_loc] = _lm
    _old_pages = {}
    if out.exists():
        for _f in out.glob("*.html"):
            _old_pages[_f.name] = _f.read_text(encoding="utf-8")
        shutil.rmtree(out)
    urls = []
    for rel, content in pages.items():
        p = out / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        if rel.endswith(".html"):
            if len(content.encode()) > 102_000:
                raise SystemExit(f"page too heavy (>100KB): {site['slug']}/{rel}")
            urls.append(f"{BASE}/{site['slug']}/{rel.replace('index.html', '')}")
    about = page(site, "運営者情報", f"{site['name']}の運営者情報",
        "<h1>運営者情報</h1>"
        "<p>サイト名: くらしデータラボ（kurashidatalab.com）</p>"
        "<p>運営者: くらしデータラボ運営者（個人運営）</p>"
        f"<p>掲載データの出典: {esc(site['source'])}（{esc(site['licence'])}）</p>"
        "<p>掲載内容は取得時点のデータに基づく目安です。正確性・完全性を保証するものではなく、"
        "利用にあたっては各事業者・出版社の公式表示を確認してください。</p>", "about.html")
    privacy = page(site, "プライバシーポリシー", f"{site['name']}のプライバシーポリシー",
        "<h1>プライバシーポリシー</h1>"
        "<h2>アクセス解析</h2>"
        "<p>本サイトはGoogleタグマネージャー経由でGoogleアナリティクス4（GA4）を利用しています。"
        "GA4はCookieを使用して、ページの閲覧状況などのアクセス情報を収集します。"
        "収集される情報に、氏名や住所など個人を特定する情報は含まれません。"
        "Cookieはブラウザの設定で無効化できます。Googleによるデータの取り扱いは"
        "Googleのプライバシーポリシーに従います。</p>"
        "<h2>広告・PR</h2>"
        "<p>本サイトのページには「広告・PRを含みます」と表示しています。"
        ""
        "アフィリエイトプログラムを利用する場合は、リンク先事業者がCookie等により"
        "成果計測を行うことがあります。</p>"
        "<h2>入力情報</h2>"
        "<p>計算ツールへの入力値はブラウザ内で処理され、サーバーへ送信されません。</p>", "privacy.html")
    for rel, content in [("about.html", about), ("privacy.html", privacy)]:
        (out / rel).write_text(content, encoding="utf-8")
    from datetime import datetime, timezone, timedelta
    today = datetime.now(timezone(timedelta(hours=9))).date().isoformat()
    index_url = f"{BASE}/{site['slug']}/"
    new_content = pages.get("index.html")
    if new_content is not None and _old_pages.get("index.html") == new_content and index_url in _old_lastmod:
        PAGE_LASTMOD[site["slug"]] = _old_lastmod[index_url]
    else:
        PAGE_LASTMOD[site["slug"]] = today
    _lic = site['licence']
    _src = site['source'] if _lic in site['source'] else f"{site['source']}（{_lic}）"
    (out / "llms.txt").write_text(
        f"# {site['name']}\n\n> {site['note']}\n\n"
        f"## ページ\n\n- [{site['name']}]({BASE}/{site['slug']}/): トップページ\n"
        f"- [運営者情報]({BASE}/about.html)\n"
        f"- [プライバシーポリシー]({BASE}/privacy.html)\n\n"
        f"## 出典・運営\n\n- データ出典: {_src}\n- 運営: くらしデータラボ（{BASE}/）\n"
        f"- 広告・PRを含みます\n", encoding="utf-8")
    return [index_url]

# ---------------- DIY calculators (formulas mirrored in tests) ----------------
def wallpaper_rolls(wall_w_m, wall_h_m, roll_w_m=0.92, roll_l_m=50, pattern_repeat_m=0):
    strips = math.ceil(wall_w_m / roll_w_m)
    strip_len = wall_h_m + 0.1
    if pattern_repeat_m:
        strip_len = math.ceil(strip_len / pattern_repeat_m) * pattern_repeat_m
    return strips, math.ceil(strips * strip_len / roll_l_m)


def paint_litres(area_m2, coats=2, coverage_m2_per_l=8):
    return area_m2 * coats / coverage_m2_per_l


def concrete(area_m2, thickness_m):
    vol = area_m2 * thickness_m
    return vol, math.ceil(vol / 0.012)  # 25kg bag of instant concrete ~= 0.012 m3 (approx, labelled on page)


def wood_cut(stock_mm, pieces_mm, kerf_mm=3):
    bins = []
    for piece in sorted(pieces_mm, reverse=True):
        for b in bins:
            if sum(b) + kerf_mm * len(b) + piece <= stock_mm:
                b.append(piece); break
        else:
            bins.append([piece])
    return bins


DIY_JS = """
const $=id=>document.getElementById(id), num=id=>parseFloat($(id).value)||0;
function calcWall(){const strips=Math.ceil(num('ww')/0.92);let len=num('wh')+0.1;const rep=num('wr');
 if(rep>0)len=Math.ceil(len/rep)*rep;const rolls=Math.ceil(strips*len/50);
 $('wall-r').textContent=`必要幅数 ${strips}幅 / 50m巻き ${rolls}本（切りしろ10cm含む）`;}
function calcPaint(){const l=num('pa')*num('pc')/8;$('paint-r').textContent=`約 ${l.toFixed(1)} L（1Lで約8㎡・1回塗り換算）`;}
function calcConc(){const v=num('ca')*num('ct');$('conc-r').textContent=`体積 ${v.toFixed(2)} ㎥ / インスタントコンクリート25kg袋 約 ${Math.ceil(v/0.012)} 袋`;}
function calcWood(){const stock=num('ws'),pieces=$('wp').value.split(/[\\s,]+/).map(Number).filter(x=>x>0).sort((a,b)=>b-a);
 const bins=[];for(const p of pieces){let placed=false;for(const b of bins){if(b.reduce((s,x)=>s+x,0)+3*b.length+p<=stock){b.push(p);placed=true;break;}}if(!placed)bins.push([p]);}
 $('wood-r').textContent=`${stock}mm材 ${bins.length}本： `+bins.map((b,i)=>`[${i+1}] ${b.join('+')}`).join(' / ');}
"""


def build_diy(site):
    strips, rolls = wallpaper_rolls(3.6, 2.4)
    body = f"""<h1>DIY計算ツール集</h1>
<p>壁紙・ペンキ・コンクリート・木材カットの必要量を、入力した寸法からその場で計算します。計算はブラウザ内で完結し、入力値は送信されません。</p>
<h2>壁紙の必要量</h2>
<p><label for="ww">壁の幅</label> <input id="ww" type="number" step="0.1" value="3.6"> m × <label for="wh">高さ</label> <input id="wh" type="number" step="0.1" value="2.4"> m、
<label for="wr">柄リピート</label> <input id="wr" type="number" step="0.01" value="0"> m（無地は0）</p>
<button onclick="calcWall()">計算する</button> <span class="result" id="wall-r"></span>
<p>計算例: 幅3.6m×高さ2.4m・無地なら {strips}幅、50m巻き {rolls}本。壁紙幅92cm、切りしろ10cmで計算しています。窓・ドアの開口部は差し引いていません。</p>
<h2>ペンキの必要量</h2>
<p><label for="pa">塗る面積</label> <input id="pa" type="number" step="0.1" value="20"> ㎡ × <label for="pc">回塗り</label> <input id="pc" type="number" value="2"> 回塗り</p>
<button onclick="calcPaint()">計算する</button> <span class="result" id="paint-r"></span>
<p>1Lで約8㎡（1回塗り）換算の目安です。製品ごとの塗布量表示を優先してください。</p>
<h2>コンクリートの必要量</h2>
<p><label for="ca">面積</label> <input id="ca" type="number" step="0.1" value="2"> ㎡ × <label for="ct">厚さ</label> <input id="ct" type="number" step="0.01" value="0.1"> m</p>
<button onclick="calcConc()">計算する</button> <span class="result" id="conc-r"></span>
<p>25kg袋1袋で約0.012㎥として換算した概算です。</p>
<h2>木材カット割り付け</h2>
<p><label for="ws">元の材の長さ</label> <input id="ws" type="number" value="1820"> mm、<label for="wp">切りたい長さ（mm、カンマ区切り）</label><input id="wp" size="40" value="900,900,600,450,450"></p>
<button onclick="calcWood()">計算する</button> <p class="result" id="wood-r"></p>
<p>のこぎりの切り幅3mmを含めて割り付けます。</p>
<script>{DIY_JS}</script>"""
    ld = {"@context": "https://schema.org", "@type": "WebApplication", "name": site["name"],
          "applicationCategory": "UtilitiesApplication", "operatingSystem": "Web"}
    return {"index.html": page(site, "壁紙・ペンキ・コンクリート・木材カット計算",
                               "DIYの材料必要量を寸法から計算する無料ツール集", body, "", ld)}


# ---------------- bikeshare ----------------
def build_bikeshare(site):
    snap = json.loads((DATA / "bikeshare.json").read_text(encoding="utf-8"))
    st = snap["stations"]
    ops = {}
    for s in st:
        o = ops.setdefault(s[5], [0, 0, 0])
        o[0] += 1; o[1] += s[3]; o[2] += s[4]
    rows = "".join(f"<tr><td>{esc(k)}</td><td>{v[0]:,}</td><td>{v[1]:,}</td><td>{v[2]:,}</td></tr>"
                   for k, v in ops.items())
    top_bikes = sorted(st, key=lambda s: -s[3])[:20]
    top_rows = "".join(f"<tr><td>{esc(s[0])}</td><td>{esc(s[5])}</td><td>{s[3]}</td><td>{s[4]}</td><td>{esc(s[6])}</td></tr>"
                       for s in top_bikes)
    body = f"""<h1>シェアサイクル空きポート検索</h1>
<p>ドコモ・バイクシェアとHELLO CYCLINGの全{len(st):,}ポートについて、貸出可能台数と返却可能台数をまとめています。
データ取得日時: {esc(snap['fetched_at'])}（定期更新。リアルタイムの空きは各事業者アプリで確認してください）</p>
<div class="twrap"><table><tr><th>事業者</th><th>ポート数</th><th>貸出可能台数</th><th>返却可能台数</th></tr>{rows}</table></div>
<h2>ポート名・住所で検索</h2>
<p><label for="q">ポート名・住所</label> <input id="q" size="32" placeholder="例: 新宿 / 台東区"> <button onclick="search()">検索する</button></p>
<div class="twrap"><table><thead><tr><th>ポート</th><th>事業者</th><th>貸出可</th><th>返却可</th><th>住所</th></tr></thead><tbody id="res"></tbody></table></div>
<h2>貸出可能台数が多いポート（上位20）</h2>
<div class="twrap"><table><tr><th>ポート</th><th>事業者</th><th>貸出可</th><th>返却可</th><th>住所</th></tr>{top_rows}</table></div>
<script>
let DATA=null;
async function search(){{if(!DATA)DATA=(await(await fetch('data.json')).json()).stations;
 const q=document.getElementById('q').value.trim();
 const hits=DATA.filter(s=>s[0].includes(q)||s[6].includes(q)).slice(0,100);
 document.getElementById('res').innerHTML=hits.map(s=>`<tr><td>${{s[0]}}</td><td>${{s[5]}}</td><td>${{s[3]}}</td><td>${{s[4]}}</td><td>${{s[6]}}</td></tr>`).join('')
  ||'<tr><td colspan="5">該当するポートがありません</td></tr>';}}
</script>"""
    pages = {"index.html": page(site, "ドコモ・バイクシェア／HELLO CYCLING 空き台数",
                                "ドコモ・バイクシェアとHELLO CYCLINGの空き台数をポート別に検索", body, "")}
    pages["data.json"] = json.dumps(snap, ensure_ascii=False, separators=(",", ":"))
    return pages


# ---------------- books ----------------
def build_books(site):
    snap = json.loads((DATA / "books.json").read_text(encoding="utf-8"))
    from datetime import date, timedelta
    today = date.today()
    def pd(b):
        d = re.sub(r"\D", "", b.get("pubdate") or "")
        return f"{d[:4]}-{d[4:6]}-{d[6:8]}" if len(d) >= 8 else None
    dated = sorted([b for b in snap["books"] if pd(b)], key=pd)
    upcoming = [b for b in dated if today.isoformat() <= pd(b) <= (today + timedelta(days=31)).isoformat()]
    recent = [b for b in dated if pd(b) < today.isoformat()][-50:]
    undated = [b for b in snap["books"] if not pd(b)]
    def rows(bs):
        return "".join(
            f"<tr><td>{esc(pd(b) or '未定')}</td><td>{esc(b.get('title'))}</td>"
            f"<td>{esc(b.get('author'))}</td><td>{esc(b.get('publisher'))}</td><td>{esc(b.get('series'))}</td>"
            f"<td>{esc(b.get('isbn'))}</td></tr>" for b in bs)
    head = "<tr><th>発売日</th><th>書名</th><th>著者</th><th>出版社</th><th>シリーズ</th><th>ISBN</th></tr>"
    body = f"""<h1>書籍・漫画 発売日カレンダー</h1>
<p>国立国会図書館サーチの書誌データから発売日順に一覧化しています。データ取得日時: {esc(snap['fetched_at'])}。
発売日は変更される場合があります。購入前に出版社・書店の表示を確認してください。</p>
<h2>今後1か月の発売予定（{len(upcoming)}件）</h2>
<div class="twrap"><table>{head}{rows(upcoming) or '<tr><td colspan="6">取得できませんでした</td></tr>'}</table></div>
<h2>最近発売された書籍</h2>
<div class="twrap"><table>{head}{rows(recent) or '<tr><td colspan="6">取得できませんでした</td></tr>'}</table></div>
<h2>発売日未定</h2>
<div class="twrap"><table>{head}{rows(undated) or '<tr><td colspan="6">該当なし</td></tr>'}</table></div>"""
    return {"index.html": page(site, "今後1か月の発売予定と最近の新刊",
                               "国立国会図書館サーチの書誌データによる新刊・発売予定の一覧", body, "")}


# ---------------- shared helpers for added sites ----------------
def load_snap(name):
    p = DATA / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def snap_note(snap):
    if snap:
        return f"データ取得日時: {esc(snap['fetched_at'])}（定期更新）"
    return "取得できませんでした（次回更新で再取得します）"


def moon_age(d=None):
    from datetime import datetime, timezone
    d = d or datetime.now(timezone.utc)
    epoch = datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)  # known new moon
    return ((d - epoch).total_seconds() / 86400) % 29.53058867


def tide_name(age):
    # simplified, published on page as 目安
    if age < 2 or 12.8 <= age < 16.8 or age >= 27.5:
        return "大潮の頃"
    if 5.4 <= age < 9.4 or 20.1 <= age < 24.1:
        return "小潮の頃"
    return "中潮の頃"


# ---------------- 1. bousai-calc ----------------
def bousai_stock(people, days):
    return {"water_l": 3 * people * days, "meals": 3 * people * days,
            "toilet": 5 * people * days, "gas_canisters": math.ceil(people * days / 6)}


def build_bousai(site):
    ex = bousai_stock(4, 3)
    body = f"""<h1>防災備蓄計算</h1>
<p>家族の人数と備える日数から、水・食料などの備蓄量の目安を計算します。計算はブラウザ内で完結し、入力値は送信されません。</p>
<p><label for="bp">人数</label> <input id="bp" type="number" value="4" min="1"> 人 ×
<label for="bd">日数</label> <input id="bd" type="number" value="3" min="1"> 日分</p>
<button onclick="calcBousai()">計算する</button> <span class="result" id="bousai-r"></span>
<p>計算例: 4人×3日なら飲料水 {ex['water_l']}L、食料 {ex['meals']}食分、簡易トイレ {ex['toilet']}回分、カセットボンベ約{ex['gas_canisters']}本。</p>
<h2>前提と出典</h2>
<ul>
<li>飲料水は1人1日3Lを目安としています（内閣府・農林水産省等の家庭備蓄の案内で示される目安）。</li>
<li>食料は1日3食、最低3日分、できれば1週間分という案内が一般的です。</li>
<li>簡易トイレは1人1日5回、カセットボンベは約6人日で1本として換算した自前の目安です。</li>
<li>乳幼児・高齢者・服薬中の方がいる場合は、ミルク・おむつ・常備薬など個別の備えを別に用意してください。</li>
</ul>
<script>
function calcBousai(){{const p=parseFloat(document.getElementById('bp').value)||0,d=parseFloat(document.getElementById('bd').value)||0;
 document.getElementById('bousai-r').textContent=`飲料水 ${{3*p*d}}L / 食料 ${{3*p*d}}食分 / 簡易トイレ ${{5*p*d}}回分 / カセットボンベ約${{Math.ceil(p*d/6)}}本`;}}
</script>"""
    return {"index.html": page(site, "家族人数と日数から備蓄量を計算",
                               "防災備蓄の水・食料・簡易トイレの必要量を人数と日数から計算", body, "")}


# ---------------- 2. manner ----------------
MANNER = [
    ("結婚祝い", "寿（または御祝）", "紅白・蝶結び（結び切りも可）", "新札を肖像が表になる向きで入れるのが一般的です"),
    ("出産祝い", "御祝（または御出産御祝）", "紅白・蝶結び", "何度あってもよいお祝いのため蝶結びを使います"),
    ("新築祝い", "御祝（または御新築御祝）", "紅白・蝶結び", "品物を贈る場合は熨斗紙の表書きに使います"),
    ("香典（仏式）", "御霊前（四十九日までは御霊前、それ以降は御仏前が一般的）", "黒白または双銀・結び切り", "宗派・地域により使い分けが異なります。浄土真宗では御仏前を使うことが多いとされます"),
    ("香典（神式）", "御玉串料（または御神前）", "黒白または双銀・結び切り", "神式の葬儀で使います"),
    ("香典（キリスト教式）", "御花料", "黒白または双銀・結び切り（水引なしの封筒も可）", "教会・宗派により扱いが異なります"),
    ("お見舞い", "御見舞", "紅白・結び切り", "繰り返さないようにとの意味で結び切りを使います"),
    ("お中元", "御中元", "紅白・蝶結び", "熨斗紙の表書きに使います"),
    ("お歳暮", "御歳暮", "紅白・蝶結び", "熨斗紙の表書きに使います"),
    ("入学祝い", "御祝（または御入学御祝）", "紅白・蝶結び", "何度あってもよいお祝いのため蝶結びを使います"),
]


def build_manner(site):
    rows = "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{esc(c)}</td><td>{esc(d)}</td></tr>"
                   for a, b, c, d in MANNER)
    opts = "".join(f'<option value="{i}">{esc(m[0])}</option>' for i, m in enumerate(MANNER))
    data = json.dumps([{"use": a, "omote": b, "mizuhiki": c, "note": d} for a, b, c, d in MANNER],
                      ensure_ascii=False)
    body = f"""<h1>冠婚葬祭 表書き生成</h1>
<p>用途を選ぶと、のし袋・香典袋の表書きと水引の目安を表示します。地域・宗派・家風により作法は異なります。迷う場合は贈り先や式場に確認してください。</p>
<p><label for="mu">用途</label> <select id="mu">{opts}</select>
<button onclick="genManner()">表書きを表示</button></p>
<span class="result" id="manner-r"></span>
<h2>用途別の一覧</h2>
<div class="twrap"><table><tr><th>用途</th><th>表書き</th><th>水引</th><th>補足</th></tr>{rows}</table></div>
<script>
const MANNER={data};
function genManner(){{const m=MANNER[document.getElementById('mu').value];
 document.getElementById('manner-r').textContent=`表書き: ${{m.omote}} / 水引: ${{m.mizuhiki}}。${{m.note}}`;}}
</script>"""
    return {"index.html": page(site, "用途別の表書きと水引の目安",
                               "結婚祝い・香典など用途別の表書きと水引を生成", body, "")}


# ---------------- 3. game-sale ----------------
def build_game_sale(site):
    snap = load_snap("game-sale")
    if not snap:
        body = "<h1>ゲームセール・無料配布まとめ</h1><p>取得できませんでした（次回更新で再取得します）</p>"
        return {"index.html": page(site, "SteamセールとEpic無料配布", "ゲームのセールと無料配布まとめ", body, "")}
    def jst(iso):
        if not iso:
            return "—"
        from datetime import datetime, timezone, timedelta
        try:
            d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
            return d.astimezone(timezone(timedelta(hours=9))).strftime("%Y-%m-%d %H:%M")
        except ValueError:
            return iso
    epic_rows = ""
    for e in snap["epic"]:
        if e.get("start"):
            period = f"配布中: {jst(e['start'])} 〜 {jst(e['end'])}（日本時間）"
        elif e.get("upcoming_start"):
            period = f"配布予定: {jst(e['upcoming_start'])} 〜 {jst(e['upcoming_end'])}（日本時間）"
        else:
            period = "期間は取得できませんでした"
        epic_rows += f"<tr><td>{esc(e['title'])}</td><td>{esc(period)}</td><td>{esc(e.get('original_price') or '—')}</td></tr>"
    steam_rows = "".join(
        f"<tr><td>{esc(s['name'])}</td><td>{s['discount_percent']}%OFF</td>"
        f"<td>{('¥' + format(s['final_price'] // 100, ',')) if s.get('final_price') is not None else '—'}</td>"
        f"<td>{('¥' + format(s['original_price'] // 100, ',')) if s.get('original_price') is not None else '—'}</td></tr>"
        for s in snap["steam"])
    body = f"""<h1>ゲームセール・無料配布まとめ</h1>
<p>{snap_note(snap)}。価格・期間は変更される場合があります。購入・取得前に各ストアの表示を確認してください。</p>
<h2>Epic Games Store 無料配布（{len(snap['epic'])}件）</h2>
<div class="twrap"><table><tr><th>タイトル</th><th>期間</th><th>通常価格</th></tr>{epic_rows or '<tr><td colspan="3">取得できませんでした</td></tr>'}</table></div>
<h2>Steam セール（割引率順・{len(snap['steam'])}件）</h2>
<div class="twrap"><table><tr><th>タイトル</th><th>割引率</th><th>セール価格</th><th>通常価格</th></tr>{steam_rows or '<tr><td colspan="4">取得できませんでした</td></tr>'}</table></div>"""
    return {"index.html": page(site, "SteamセールとEpic無料配布の一覧",
                               "Steamの割引率順セールとEpic Games Storeの無料配布まとめ", body, "")}


# ---------------- 4. anime (Kitsu; AniList/syoboi returned 403) ----------------
def build_anime(site):
    snap = load_snap("anime")
    if not snap or not snap.get("items"):
        body = ("<h1>アニメ放送スケジュール</h1>"
                "<p>取得できませんでした。次回更新で再取得します。</p>")
        return {"index.html": page(site, "今期・次期アニメ一覧", "Kitsuによる今期・次期アニメ一覧", body, "")}
    def rows(items):
        return "".join(
            f"<tr><td>{esc(i['title'])}</td><td>{esc(i.get('start_date') or '未定')}</td>"
            f"<td>{esc(i.get('episodes') or '未確認')}</td>"
            f"<td>{esc(i.get('rating') or '未確認')}</td><td>{esc(i.get('subtype') or '')}</td></tr>"
            for i in items)
    current = [i for i in snap["items"] if i.get("status") == "current"]
    upcoming = [i for i in snap["items"] if i.get("status") == "upcoming"]
    head = "<tr><th>タイトル</th><th>開始日</th><th>話数</th><th>評価（Kitsu）</th><th>形式</th></tr>"
    body = f"""<h1>アニメ放送スケジュール</h1>
<p>{snap_note(snap)}。Kitsuに登録された今期・次期アニメの一覧です（人気順）。
国内の放送局・配信先や放送時刻とは異なる場合があります。視聴前に各配信サービスの表示を確認してください。</p>
<h2>今期アニメ（{len(current)}件）</h2>
<div class="twrap"><table>{head}{rows(current) or '<tr><td colspan="5">取得できませんでした</td></tr>'}</table></div>
<h2>次期アニメ（{len(upcoming)}件）</h2>
<div class="twrap"><table>{head}{rows(upcoming) or '<tr><td colspan="5">取得できませんでした</td></tr>'}</table></div>"""
    return {"index.html": page(site, "今期・次期アニメ一覧",
                               "Kitsuによる今期・次期アニメの一覧（開始日・話数）", body, "")}


# ---------------- 5. ski-snow ----------------
def build_ski(site):
    snap = load_snap("ski-snow")
    if not snap:
        body = "<h1>スキー場 積雪・天気</h1><p>取得できませんでした（次回更新で再取得します）</p>"
        return {"index.html": page(site, "主要ゲレンデの積雪と降雪予報", "Open-Meteoによるゲレンデ周辺の積雪・気温・降雪予報", body, "")}
    rows = ""
    for s in snap["spots"]:
        depth = f"{round(s['snow_depth_m'] * 100)}cm" if s.get("snow_depth_m") is not None else "取得できませんでした"
        rows += (f"<tr><td>{esc(s['name'])}</td><td>{depth}</td><td>{esc(s.get('temp_c'))}℃</td>"
                 f"<td>{esc(s.get('temp_min'))}〜{esc(s.get('temp_max'))}℃</td>"
                 f"<td>{esc(s.get('snowfall_next3d_cm'))}cm</td></tr>")
    body = f"""<h1>スキー場 積雪・天気</h1>
<p>{snap_note(snap)}。積雪深・気温はOpen-Meteoの気象モデル値で、ゲレンデの実測値ではありません。営業状況・コース状況は各スキー場の公式情報を確認してください。</p>
<div class="twrap"><table><tr><th>ゲレンデ周辺</th><th>積雪深（モデル値）</th><th>気温</th><th>本日の最低〜最高</th><th>今後3日の降雪量予報</th></tr>{rows}</table></div>"""
    return {"index.html": page(site, "主要ゲレンデの積雪深と降雪予報",
                               "Open-Meteoによるゲレンデ周辺の積雪・気温・降雪予報", body, "")}


# ---------------- 6. star-sky ----------------
def star_index(cloud_avg):
    return None if cloud_avg is None else max(0, min(100, 100 - cloud_avg))


def build_star(site):
    snap = load_snap("star-sky")
    age = moon_age()
    if not snap:
        body = "<h1>星空・日の出指数</h1><p>取得できませんでした（次回更新で再取得します）</p>"
        return {"index.html": page(site, "都市別の星空指数と日の出時刻", "雲量から算出する星空指数と日の出・日の入り時刻", body, "")}
    rows = ""
    for c in snap["cities"]:
        idx = star_index(c.get("cloud_avg_night"))
        rows += (f"<tr><td>{esc(c['name'])}</td><td>{idx if idx is not None else '取得できませんでした'}</td>"
                 f"<td>{esc(c.get('cloud_avg_night'))}%</td>"
                 f"<td>{esc((c.get('sunset') or '')[11:16])}</td>"
                 f"<td>{esc((c.get('sunrise_next') or c.get('sunrise') or '')[11:16])}</td></tr>")
    body = f"""<h1>星空・日の出指数</h1>
<p>{snap_note(snap)}。本日の月齢は約{age:.1f}です（新月を0として自前計算）。</p>
<p>星空指数は当サイト独自の指数で、算式は「100 − 夜間（20時〜翌4時）の平均雲量%」です。値が高いほど雲が少ない見込みです。街明かりや月明かりは含みません。</p>
<div class="twrap"><table><tr><th>都市</th><th>星空指数（今夜）</th><th>夜間平均雲量</th><th>日の入り</th><th>翌朝の日の出</th></tr>{rows}</table></div>"""
    return {"index.html": page(site, "都市別の星空指数と日の出時刻",
                               "Open-Meteo雲量から算出する星空指数と日の出・日の入り時刻", body, "")}


# ---------------- 7. tide ----------------
def build_tide(site):
    snap = load_snap("tide")
    age = moon_age()
    head = f"""<h1>潮汐・潮干狩り目安</h1>
<p>本日の月齢は約{age:.1f}で、{tide_name(age)}にあたります（新月を0として自前計算した目安です）。</p>
<p>このページは潮位の公式推算ではありません。満潮・干潮の時刻や潮位は、海上保安庁の潮汐推算や気象庁の潮位情報を確認してください。海辺の活動は天候と現地の注意表示に従ってください。</p>"""
    if not snap:
        body = head + "<p>波高データは取得できませんでした（次回更新で再取得します）</p>"
        return {"index.html": page(site, "月齢と波高の目安", "月齢から見る潮回りとOpen-Meteo Marineの波高", body, "")}
    rows = "".join(
        f"<tr><td>{esc(s['name'])}</td><td>{esc(s.get('wave_now_m'))}m</td>"
        f"<td>{esc(s.get('wave_max_today_m'))}m</td></tr>" for s in snap["spots"])
    body = head + f"""<p>{snap_note(snap)}。波高はOpen-Meteo Marineのモデル値です。</p>
<div class="twrap"><table><tr><th>地点（沖合）</th><th>現在の波高</th><th>本日の最大波高予報</th></tr>{rows}</table></div>
<h2>潮回りの目安</h2>
<p>新月・満月の前後は干満の差が大きい大潮、上弦・下弦の前後は差が小さい小潮になる傾向があります。潮干狩りは大潮の干潮前後が目安とされますが、漁場の開放期間・採取ルールは現地の案内を確認してください。</p>"""
    return {"index.html": page(site, "月齢・潮回りと波高の目安",
                               "月齢から見る潮回りとOpen-Meteo Marineの波高", body, "")}


# ---------------- 8. aquarium ----------------
def aquarium_calc(w_cm, d_cm, h_cm):
    gross = w_cm * d_cm * h_cm / 1000
    net = gross * 0.9
    return gross, net, net / 3, math.ceil(net)


def build_aquarium(site):
    g, n, ch, heater = aquarium_calc(60, 30, 36)
    sizes = [(30, 18, 24), (45, 27, 30), (60, 30, 36), (90, 45, 45), (120, 45, 45)]
    rows = ""
    for w, d, h in sizes:
        gg, nn, cc, hh = aquarium_calc(w, d, h)
        rows += f"<tr><td>{w}×{d}×{h}cm</td><td>{gg:.1f}L</td><td>{nn:.1f}L</td><td>{cc:.1f}L</td><td>{hh}W</td></tr>"
    body = f"""<h1>水槽計算</h1>
<p>水槽の寸法から水量・換水量・ヒーター容量の目安を計算します。計算はブラウザ内で完結し、入力値は送信されません。</p>
<p><label for="aw">幅</label> <input id="aw" type="number" value="60"> cm ×
<label for="ad">奥行</label> <input id="ad" type="number" value="30"> cm ×
<label for="ah">高さ</label> <input id="ah" type="number" value="36"> cm</p>
<button onclick="calcAqua()">計算する</button> <span class="result" id="aqua-r"></span>
<p>計算例: 60×30×36cmなら総水量{g:.1f}L、実水量（水位9割）約{n:.1f}L、1/3換水で約{ch:.1f}L、ヒーター目安{heater}W。</p>
<h2>前提</h2>
<ul>
<li>実水量は総水量の9割として換算しています（底砂・レイアウト分は含みません）。</li>
<li>換水量は実水量の1/3を1回の目安としています。生体の種類・飼育密度で適量は異なります。</li>
<li>ヒーター容量は実水量1Lあたり1Wの自前の目安です。室温との差が大きい場合は製品表示を確認してください。</li>
</ul>
<h2>規格サイズの目安表（自前作成）</h2>
<div class="twrap"><table><tr><th>サイズ</th><th>総水量</th><th>実水量</th><th>1/3換水</th><th>ヒーター目安</th></tr>{rows}</table></div>
<script>
function calcAqua(){{const g=document.getElementById('aw').value*document.getElementById('ad').value*document.getElementById('ah').value/1000;
 const n=g*0.9;document.getElementById('aqua-r').textContent=`総水量 ${{g.toFixed(1)}}L / 実水量約${{n.toFixed(1)}}L / 1/3換水約${{(n/3).toFixed(1)}}L / ヒーター目安${{Math.ceil(n)}}W`;}}
</script>"""
    return {"index.html": page(site, "水量・換水量・ヒーター容量の計算",
                               "水槽寸法から水量・換水量・ヒーター容量の目安を計算", body, "")}


# ---------------- 9. moving-calc ----------------
MOVING_ITEMS = [("本・書類（段ボール小1箱分）", 0.03), ("衣類（段ボール大1箱分）", 0.06),
                ("食器・キッチン用品（1箱分）", 0.04), ("寝具1組", 0.15),
                ("テレビ・モニター1台", 0.08), ("自転車1台", 0.35),
                ("冷蔵庫（小型）", 0.35), ("洗濯機", 0.30), ("ソファ（2人掛け）", 0.90),
                ("ベッド（シングル・マットレス込み）", 0.80), ("机・テーブル1台", 0.25),
                ("椅子1脚", 0.08)]


def moving_calc(counts):
    vol = sum(v * c for (_, v), c in zip(MOVING_ITEMS, counts))
    return vol, math.ceil(vol / 0.06)


def build_moving(site):
    ex_vol, ex_boxes = moving_calc([4, 6, 3, 2, 1, 1, 1, 1, 1, 1, 1, 2])
    inputs = "".join(
        f'<p><label for="mv{i}">{esc(name)}（約{v}㎥）</label> '
        f'<input id="mv{i}" type="number" value="0" min="0"> 点</p>'
        for i, (name, v) in enumerate(MOVING_ITEMS))
    vols = json.dumps([v for _, v in MOVING_ITEMS])
    body = f"""<h1>引っ越し・収納計算</h1>
<p>家財の点数から荷物の総容量と段ボール換算の目安を計算します。計算はブラウザ内で完結し、入力値は送信されません。</p>
{inputs}
<button onclick="calcMoving()">計算する</button> <span class="result" id="moving-r"></span>
<p>計算例: 本4・衣類6・食器3・寝具2・テレビ1・自転車1・冷蔵庫1・洗濯機1・ソファ1・ベッド1・机1・椅子2なら総容量約{ex_vol:.2f}㎥、段ボール大（約0.06㎥）換算で約{ex_boxes}箱分です。</p>
<p>各家財の容量は自前の目安です。実際の引っ越しでは、家具の分解可否や搬出経路で必要車両が変わります。見積もり時は業者に家財リストを提示してください。</p>
<script>
const VOLS={vols};
function calcMoving(){{let vol=0;VOLS.forEach((v,i)=>{{vol+=v*(parseFloat(document.getElementById('mv'+i).value)||0);}});
 document.getElementById('moving-r').textContent=`総容量約${{vol.toFixed(2)}}㎥ / 段ボール大換算 約${{Math.ceil(vol/0.06)}}箱分`;}}
</script>"""
    return {"index.html": page(site, "家財から荷物容量と段ボール数を計算",
                               "家財リストから引っ越し荷物の容量と段ボール換算を計算", body, "")}


# ---------------- 10. holiday-calc ----------------
def business_days(start, end, holiday_set):
    from datetime import timedelta
    count, d = 0, start
    while d <= end:
        if d.weekday() < 5 and d.isoformat() not in holiday_set:
            count += 1
        d += timedelta(days=1)
    return count


def build_holiday(site):
    from datetime import date, timedelta
    snap = load_snap("holiday")
    today = date.today()
    if not snap:
        body = "<h1>祝日・営業日計算</h1><p>取得できませんでした（次回更新で再取得します）</p>"
        return {"index.html": page(site, "祝日一覧と営業日数計算", "内閣府CSVによる祝日一覧と営業日計算", body, "")}
    upcoming = [(d, n) for d, n in snap["holidays"] if d >= today.isoformat()][:30]
    rows = "".join(f"<tr><td>{esc(d)}</td><td>{esc(n)}</td></tr>" for d, n in upcoming)
    hol = [d for d, _ in snap["holidays"] if d >= (today - timedelta(days=365)).isoformat()]
    ex = business_days(today, today + timedelta(days=30), set(hol))
    body = f"""<h1>祝日・営業日計算</h1>
<p>{snap_note(snap)}。出典は内閣府「国民の祝日」CSVです。</p>
<h2>営業日数の計算</h2>
<p><label for="hs">開始日</label> <input id="hs" type="date" value="{today.isoformat()}">
<label for="he">終了日</label> <input id="he" type="date" value="{(today + timedelta(days=30)).isoformat()}">
<button onclick="calcBiz()">計算する</button></p>
<span class="result" id="biz-r"></span>
<p>計算例: 本日から30日後までの営業日（土日・祝日を除く）は{ex}日です。会社の休業日は含みません。</p>
<h2>今後の祝日（直近{len(upcoming)}件）</h2>
<div class="twrap"><table><tr><th>日付</th><th>名称</th></tr>{rows}</table></div>
<script>
const HOLIDAYS=new Set({json.dumps(hol)});
function calcBiz(){{const s=new Date(document.getElementById('hs').value),e=new Date(document.getElementById('he').value);
 let c=0;for(let d=new Date(s);d<=e;d.setDate(d.getDate()+1)){{const iso=d.toISOString().slice(0,10);
  if(d.getDay()>=1&&d.getDay()<=5&&!HOLIDAYS.has(iso))c++;}}
 document.getElementById('biz-r').textContent=`営業日 ${{c}}日（土日・祝日を除く）`;}}
</script>"""
    return {"index.html": page(site, "祝日一覧と営業日数の計算",
                               "内閣府CSVによる祝日一覧と営業日計算", body, "")}


# ---------------- 11. sakura ----------------
def build_sakura(site):
    snap = load_snap("sakura")
    if not snap:
        body = "<h1>桜開花・紅葉前線</h1><p>取得できませんでした（次回更新で再取得します）</p>"
        return {"index.html": page(site, "地点別の開花平年値", "気象庁の生物季節観測による桜開花日の平年値一覧", body, "")}
    rows = "".join(
        f"<tr><td>{esc(s['name'])}</td><td>{s['normal_month']}月{s['normal_day']}日頃</td>"
        f"<td>{esc(s['species'])}</td></tr>" for s in snap["spots"])
    body = f"""<h1>桜開花・紅葉前線</h1>
<p>{snap_note(snap)}。気象庁の生物季節観測による、さくらの開花日の平年値（1991〜2020年の平均）です。
実際の開花日はその年の気温で前後します。開花予想・実況は気象庁や各気象会社の発表を確認してください。</p>
<p>紅葉の見頃は標高と気温で大きく変わるため、このページでは数値を断定せず、桜の平年値のみを掲載しています。</p>
<h2>地点別の開花平年値（早い順・{len(snap['spots'])}地点）</h2>
<div class="twrap"><table><tr><th>地点</th><th>開花日の平年値</th><th>観測種目</th></tr>{rows}</table></div>"""
    return {"index.html": page(site, "地点別の桜開花平年値一覧",
                               "気象庁の生物季節観測による桜開花日の平年値（地点別）", body, "")}


# ---------------- 12. iss ----------------
def iss_period_min(mean_motion_rev_day):
    return 1440 / mean_motion_rev_day if mean_motion_rev_day else None


def build_iss(site):
    snap = load_snap("iss")
    if not snap:
        body = "<h1>ISS・人工衛星 通過予測</h1><p>取得できませんでした（次回更新で再取得します）</p>"
        return {"index.html": page(site, "ISSの現在位置と軌道", "ISSの現在位置・高度・速度と軌道要素", body, "")}
    p = snap["position"]; tle = snap.get("tle") or {}
    period = iss_period_min(tle.get("mean_motion_rev_day"))
    period_txt = f"約{period:.1f}分" if period else "取得できませんでした"
    ex = iss_period_min(15.5)
    body = f"""<h1>ISS・人工衛星 通過予測</h1>
<p>{snap_note(snap)}。国際宇宙ステーション（ISS）の取得時点の位置です。ISSは約90分で地球を1周するため、表示位置はすぐに変わります。</p>
<div class="twrap"><table>
<tr><th>緯度</th><td>{p['latitude']:.2f}度</td></tr>
<tr><th>経度</th><td>{p['longitude']:.2f}度</td></tr>
<tr><th>高度</th><td>約{p['altitude']:.0f}km</td></tr>
<tr><th>速度</th><td>約{p['velocity']:,.0f}km/h</td></tr>
<tr><th>軌道傾斜角</th><td>{esc(tle.get('inclination_deg', '取得できませんでした'))}度</td></tr>
<tr><th>公転周期（軌道要素から計算）</th><td>{period_txt}</td></tr>
</table></div>
<h2>計算の前提</h2>
<p>公転周期は「1440分 ÷ 1日あたりの公転数（平均運動）」で計算しています。計算例: 平均運動15.5回/日なら周期は約{ex:.1f}分です。
地上から見えるかどうかは、通過時刻が日没後・日の出前で、ISSに太陽光が当たっている条件で決まります。
正確な可視通過時刻はJAXA「きぼう」を見よう等の公式案内を確認してください。</p>"""
    return {"index.html": page(site, "ISSの現在位置・高度・公転周期",
                               "ISSの現在位置と軌道要素から計算する公転周期", body, "")}


# ---------------- 13. npm-trend ----------------
def build_npm(site):
    snap = load_snap("npm-trend")
    if not snap:
        body = "<h1>npm 人気推移</h1><p>取得できませんでした（次回更新で再取得します）</p>"
        return {"index.html": page(site, "週間ダウンロード数ランキング", "npmパッケージの週間ダウンロード数ランキング", body, "")}
    rows = "".join(
        f"<tr><td>{i + 1}</td><td>{esc(p['name'])}</td><td>{p['downloads_week']:,}</td></tr>"
        for i, p in enumerate(snap["packages"]))
    period = f"{snap['packages'][0]['start']}〜{snap['packages'][0]['end']}" if snap["packages"] else ""
    body = f"""<h1>npm 人気推移</h1>
<p>{snap_note(snap)}。主要パッケージの直近1週間（{esc(period)}）のダウンロード数です。
ダウンロード数にはCI等の自動取得も含まれるため、利用者数そのものではありません。</p>
<div class="twrap"><table><tr><th>順位</th><th>パッケージ</th><th>週間ダウンロード数</th></tr>{rows}</table></div>"""
    return {"index.html": page(site, "週間ダウンロード数ランキング",
                               "npm主要パッケージの週間ダウンロード数ランキング", body, "")}


# ---------------- 14. mlb ----------------
MLB_DIVISIONS = {200: "ア・リーグ西地区", 201: "ア・リーグ東地区", 202: "ア・リーグ中地区",
                 203: "ナ・リーグ西地区", 204: "ナ・リーグ東地区", 205: "ナ・リーグ中地区"}


def build_mlb(site):
    snap = load_snap("mlb")
    if not snap:
        body = "<h1>MLB順位・日程まとめ</h1><p>取得できませんでした（次回更新で再取得します）</p>"
        return {"index.html": page(site, "地区別順位と今後の試合", "MLB Stats APIによる地区別順位と試合日程", body, "")}
    season = snap["standings"][0]["season"] if snap["standings"] else ""
    sections = ""
    for div_id, div_name in MLB_DIVISIONS.items():
        teams = sorted([t for t in snap["standings"] if t["division_id"] == div_id],
                       key=lambda t: int(t["rank"] or 99))
        if not teams:
            continue
        rows = "".join(
            f"<tr><td>{esc(t['rank'])}</td><td>{esc(t['team'])}</td><td>{esc(t['wins'])}</td>"
            f"<td>{esc(t['losses'])}</td><td>{esc(t['pct'])}</td><td>{esc(t['games_back'])}</td></tr>"
            for t in teams)
        sections += (f"<h2>{esc(div_name)}（{season}年シーズン）</h2>"
                     f'<div class="twrap"><table><tr><th>順位</th><th>チーム</th><th>勝</th><th>敗</th>'
                     f"<th>勝率</th><th>ゲーム差</th></tr>{rows}</table></div>")
    games = snap.get("games") or []
    game_rows = "".join(
        f"<tr><td>{esc(g['date'])}</td><td>{esc(g['away'])}</td><td>{esc(g['home'])}</td>"
        f"<td>{esc(g['status'])}</td></tr>" for g in games)
    games_html = (f'<div class="twrap"><table><tr><th>日付</th><th>ビジター</th><th>ホーム</th>'
                  f"<th>状態</th></tr>{game_rows}</table></div>") if games else \
        "<p>今後14日間の試合予定は取得できませんでした（オフシーズンの可能性があります）。</p>"
    body = f"""<h1>MLB順位・日程まとめ</h1>
<p>{snap_note(snap)}。MLB Stats APIの順位表と今後14日間の試合予定です。日付は米国現地基準です。</p>
{sections}
<h2>今後の試合予定</h2>
{games_html}"""
    return {"index.html": page(site, "地区別順位表と試合日程",
                               "MLB Stats APIによる地区別順位と試合日程", body, "")}


# ---------------- 15. castle ----------------
def build_castle(site):
    snap = load_snap("castle")
    if not snap:
        body = "<h1>城ガイド</h1><p>取得できませんでした（次回更新で再取得します）</p>"
        return {"index.html": page(site, "日本の城一覧", "Wikidataによる日本の城郭一覧（築城年順）", body, "")}
    shown = snap["castles"][:150]
    def coord_txt(c):
        return f"{c['lat']:.3f}, {c['lon']:.3f}" if c["lat"] is not None else "未確認"
    rows = "".join(
        f"<tr><td>{esc(c['name'])}</td>"
        f"<td>{esc(c['inception_year']) + '年頃' if c['inception_year'] else '未確認'}</td>"
        f"<td>{coord_txt(c)}</td>"
        f'<td><a href="{esc(c["url"])}" target="_blank" rel="noopener">Wikidata</a></td></tr>'
        for c in shown)
    body = f"""<h1>城ガイド</h1>
<p>{snap_note(snap)}。Wikidataに登録された日本の城郭{len(snap['castles'])}件のうち、築城年（成立年）の古い順に{len(shown)}件を表示しています。
築城年・座標はWikidataの登録値で、諸説ある城もあります。見学可否・開館時間は各施設の公式情報を確認してください。</p>
<p><label for="cq">城名で検索</label> <input id="cq" size="24" placeholder="例: 姫路">
<button onclick="filterCastle()">検索する</button></p>
<div class="twrap"><table id="castle-table"><tr><th>城名</th><th>築城年</th><th>座標（緯度, 経度）</th><th>出典</th></tr>{rows}</table></div>
<script>
function filterCastle(){{const q=document.getElementById('cq').value.trim();
 document.querySelectorAll('#castle-table tr').forEach((tr,i)=>{{
  if(i===0)return;tr.style.display=tr.textContent.includes(q)?'':'none';}});}}
</script>"""
    return {"index.html": page(site, "日本の城一覧（築城年順）",
                               "Wikidataによる日本の城郭一覧と築城年", body, "")}


# ---------------- 16. nature-obs ----------------
def build_nature(site):
    snap = load_snap("nature-obs")
    if not snap:
        body = "<h1>自然観察マップ</h1><p>取得できませんでした（次回更新で再取得します）</p>"
        return {"index.html": page(site, "直近30日の観察種ランキング", "iNaturalistによる日本国内の観察記録ランキング", body, "")}
    rows = "".join(
        f"<tr><td>{i + 1}</td><td>{esc(s['name'])}</td><td>{esc(s['scientific'])}</td>"
        f"<td>{esc(s['iconic'])}</td><td>{s['count']:,}</td></tr>"
        for i, s in enumerate(snap["species"]))
    body = f"""<h1>自然観察マップ</h1>
<p>{snap_note(snap)}。iNaturalistに投稿された日本国内の観察記録（{esc(snap['since'])}以降、直近30日）で、観察件数の多い種の一覧です。
同定が確定していない記録も含まれます。希少種の正確な位置情報は掲載していません。</p>
<div class="twrap"><table><tr><th>順位</th><th>種名</th><th>学名</th><th>分類</th><th>観察件数</th></tr>{rows}</table></div>"""
    return {"index.html": page(site, "直近30日の観察件数ランキング",
                               "iNaturalistによる日本国内の自然観察記録ランキング", body, "")}


# ---------------- 17. recall ----------------
def build_recall(site):
    snap = load_snap("recall")
    if not snap:
        body = "<h1>製品・食品リコール検索</h1><p>取得できませんでした（次回更新で再取得します）</p>"
        return {"index.html": page(site, "最新の回収情報", "消費者庁リコール情報サイトの新着回収情報", body, "")}
    rows = "".join(
        f"<tr><td>{esc(i['date'])}</td><td>{esc(i.get('category', ''))}</td>"
        f'<td><a href="{esc(i["url"])}" target="_blank" rel="noopener">{esc(i["title"])}</a></td></tr>'
        for i in snap["items"])
    body = f"""<h1>製品・食品リコール検索</h1>
<p>{snap_note(snap)}。消費者庁リコール情報サイトの新着情報です。対象製品・ロットや対応方法は、リンク先の公式発表を確認してください。</p>
<p><label for="rq">製品名・事業者名で検索</label> <input id="rq" size="24" placeholder="例: 冷蔵庫">
<button onclick="filterRecall()">検索する</button></p>
<div class="twrap"><table id="recall-table"><tr><th>公表日</th><th>分類</th><th>件名（公式ページへ）</th></tr>{rows}</table></div>
<script>
function filterRecall(){{const q=document.getElementById('rq').value.trim();
 document.querySelectorAll('#recall-table tr').forEach((tr,i)=>{{
  if(i===0)return;tr.style.display=tr.textContent.includes(q)?'':'none';}});}}
</script>"""
    return {"index.html": page(site, "最新の回収・リコール情報",
                               "消費者庁リコール情報サイトの新着回収情報一覧", body, "")}


# ---------------- 18/19. OSM POI (coworking / lessons) ----------------
def build_osm_poi(site, snap_name, heading, intro):
    snap = load_snap(snap_name)
    if not snap:
        body = f"<h1>{esc(heading)}</h1><p>取得できませんでした（次回更新で再取得します）</p>"
        return {"index.html": page(site, heading, intro, body, "")}
    rows = ""
    for p in snap["places"][:200]:
        coord = f"{p['lat']:.4f}, {p['lon']:.4f}" if p.get("lat") is not None else "未確認"
        web = (f'<a href="{esc(p["website"])}" target="_blank" rel="noopener">公式サイト</a>'
               if p.get("website") else "—")
        rows += (f"<tr><td>{esc(p['city'])}</td><td>{esc(p['name'])}</td><td>{esc(p['kind'])}</td>"
                 f"<td>{coord}</td><td>{web}</td></tr>")
    body = f"""<h1>{esc(heading)}</h1>
<p>{snap_note(snap)}。{esc(intro)}OpenStreetMapに登録された施設{len(snap['places'])}件（主要6都市）です。
登録漏れ・閉業・移転が反映されていない場合があります。料金・営業時間は各施設の公式情報を確認してください。</p>
<p><label for="pq">施設名・都市で検索</label> <input id="pq" size="24" placeholder="例: 東京">
<button onclick="filterPoi()">検索する</button></p>
<div class="twrap"><table id="poi-table"><tr><th>都市</th><th>施設名</th><th>種別</th><th>座標（緯度, 経度）</th><th>リンク</th></tr>{rows}</table></div>
<script>
function filterPoi(){{const q=document.getElementById('pq').value.trim();
 document.querySelectorAll('#poi-table tr').forEach((tr,i)=>{{
  if(i===0)return;tr.style.display=tr.textContent.includes(q)?'':'none';}});}}
</script>"""
    return {"index.html": page(site, heading, intro, body, "")}


def build_coworking(site):
    return build_osm_poi(site, "coworking", "コワーキング・自習室マップ",
                         "主要都市のコワーキングスペース一覧です。")


def build_lessons(site):
    return build_osm_poi(site, "lessons", "習い事・教室マップ",
                         "主要都市の音楽教室・語学教室・自動車学校の一覧です。")



# ---------------- 20. shikaku (self-made schedule table) ----------------
SHIKAKU = [
    ("FP技能士（2級・3級）", "年3回（1月・5月・9月頃）", "試験の約2か月前", "日本FP協会 / 金融財政事情研究会"),
    ("簿記検定（日商2級・3級）", "年3回（2月・6月・11月頃）", "試験の約1〜2か月前", "日本商工会議所"),
    ("宅地建物取引士", "年1回（10月頃）", "7月頃", "不動産適正取引推進機構"),
    ("基本情報技術者", "通年（CBT方式）", "随時", "情報処理推進機構（IPA）"),
    ("応用情報技術者", "年2回（4月・10月頃）", "試験の約3か月前", "情報処理推進機構（IPA）"),
    ("TOEIC L&R", "年10回程度", "試験の約2か月前", "国際ビジネスコミュニケーション協会"),
    ("漢字検定", "年3回（2月・6月・10月頃）", "試験の約1〜2か月前", "日本漢字能力検定協会"),
    ("秘書検定", "年3回（2月・6月・11月頃）", "試験の約1〜2か月前", "実務技能検定協会"),
    ("危険物取扱者（乙種）", "都道府県ごとに年数回", "試験の約1か月前", "消防試験研究センター"),
    ("第二種電気工事士", "年2回（上期・下期）", "3月頃・8月頃", "電気技術者試験センター"),
    ("介護福祉士", "年1回（1月頃）", "8〜9月頃", "社会福祉振興・試験センター"),
    ("保育士", "年2回（4月・10月頃）", "1月頃・7月頃", "全国保育士養成協議会"),
]


def build_shikaku(site):
    rows = "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{esc(c)}</td><td>{esc(d)}</td></tr>"
                   for a, b, c, d in SHIKAKU)
    body = f"""<h1>資格試験 日程・申込締切カレンダー</h1>
<p>主要な資格試験の例年の実施時期と申込時期の目安を自前で整理した表です。
年度により日程は変わります。申込前に各試験団体の公式発表を確認してください。</p>
<div class="twrap"><table><tr><th>資格・検定</th><th>例年の試験時期</th><th>例年の申込時期</th><th>実施団体</th></tr>{rows}</table></div>
<p>この表は「いつ頃申し込むか」の見通し用です。合格のしやすさや取得の要否を判断するものではありません。</p>"""
    return {"index.html": page(site, "主要資格の例年の試験・申込時期",
                               "主要資格試験の例年の実施時期と申込時期の一覧", body, "")}


# ---------------- 21. onsen (self-made table) ----------------
ONSEN = [
    ("草津温泉", "群馬県", "酸性泉", "バスターミナルから湯畑まで徒歩圏"),
    ("箱根湯本温泉", "神奈川県", "単純泉・塩化物泉など", "箱根湯本駅から徒歩圏"),
    ("熱海温泉", "静岡県", "塩化物泉・硫酸塩泉", "熱海駅から徒歩・バス"),
    ("有馬温泉", "兵庫県", "含鉄泉・放射能泉", "有馬温泉駅から徒歩圏"),
    ("道後温泉", "愛媛県", "単純泉", "道後温泉駅から徒歩圏"),
    ("別府温泉", "大分県", "多様（塩化物泉ほか）", "別府駅からバス"),
    ("由布院温泉", "大分県", "単純泉", "由布院駅から徒歩圏"),
    ("黒川温泉", "熊本県", "単純泉・硫酸塩泉など", "バス中心（車が便利）"),
    ("登別温泉", "北海道", "硫黄泉・食塩泉など", "登別駅からバス"),
    ("銀山温泉", "山形県", "含硫黄泉", "大石田駅からバス"),
    ("城崎温泉", "兵庫県", "塩化物泉", "城崎温泉駅から徒歩圏"),
    ("下呂温泉", "岐阜県", "単純泉", "下呂駅から徒歩圏"),
]


def build_onsen(site):
    rows = "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{esc(c)}</td><td>{esc(d)}</td></tr>"
                   for a, b, c, d in ONSEN)
    body = f"""<h1>温泉地・日帰り入浴ガイド</h1>
<p>代表的な温泉地を、所在地・泉質の傾向・アクセスの目安で整理した自前の表です。
泉質は源泉ごとに異なります。効能をうたうものではなく、入浴可否や体調面の判断は各施設・医師の案内に従ってください。
日帰り入浴の営業時間・料金は各施設の公式情報を確認してください。</p>
<div class="twrap"><table><tr><th>温泉地</th><th>所在地</th><th>泉質の傾向</th><th>アクセス目安</th></tr>{rows}</table></div>"""
    return {"index.html": page(site, "代表的な温泉地の泉質とアクセス",
                               "代表的な温泉地の所在地・泉質傾向・アクセス目安の一覧", body, "")}


# ---------------- 22. camp (self-made table) ----------------
CAMP = [
    ("ふもとっぱら", "静岡県富士宮市", "草原サイト・富士山の眺望", "要予約（公式サイト）"),
    ("浩庵キャンプ場", "山梨県身延町", "本栖湖畔・林間サイト", "要予約（公式サイト）"),
    ("ほったらかしキャンプ場", "山梨県山梨市", "夜景・温泉併設エリア", "要予約（公式サイト）"),
    ("スノーピーク奥日田", "大分県日田市", "高原サイト", "要予約（公式サイト）"),
    ("大洗サンビーチキャンプ場", "茨城県大洗町", "海辺・松林", "要予約（公式サイト）"),
    ("休暇村南淡路オートキャンプ場", "兵庫県南あわじ市", "海辺サイト", "要予約（公式サイト）"),
    ("蒜山高原キャンプ場", "岡山県真庭市", "高原・林間", "要予約（公式サイト）"),
    ("支笏湖モラップキャンプ場", "北海道千歳市", "湖畔サイト", "期間・予約は公式確認"),
]


def build_camp(site):
    rows = "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{esc(c)}</td><td>{esc(d)}</td></tr>"
                   for a, b, c, d in CAMP)
    body = f"""<h1>キャンプ場ガイド</h1>
<p>代表的なキャンプ場を所在地と特徴で整理した自前の表です。営業期間・料金・予約方法・設備は変わるため、
利用前に各施設の公式情報を確認してください。天気は出発前に気象庁等の予報を確認してください。</p>
<div class="twrap"><table><tr><th>キャンプ場</th><th>所在地</th><th>特徴</th><th>予約</th></tr>{rows}</table></div>"""
    return {"index.html": page(site, "代表的なキャンプ場の一覧",
                               "代表的なキャンプ場の所在地と特徴の一覧", body, "")}


# ---------------- 23. garden (self-made sowing calendar) ----------------
GARDEN = [
    ("トマト", "3〜4月（育苗）", "5月頃", "7〜9月", "暖かくなってから定植"),
    ("きゅうり", "4月（育苗）", "5月頃", "6〜8月", "つるの支柱が必要"),
    ("なす", "2〜3月（育苗）", "5月頃", "7〜10月", "高温を好む"),
    ("ピーマン", "2〜3月（育苗）", "5月頃", "7〜10月", "高温を好む"),
    ("枝豆", "4〜6月", "—（直播き可）", "7〜9月", "直播きが一般的"),
    ("大根", "9〜10月", "—（直播き）", "11〜1月", "秋まきが一般的"),
    ("にんじん", "3〜4月 / 7〜8月", "—（直播き）", "6〜7月 / 11〜12月", "発芽まで乾燥に注意"),
    ("ほうれん草", "3〜5月 / 9〜11月", "—（直播き）", "播種後約1〜2か月", "暑さに弱い"),
    ("レタス", "2〜3月 / 8〜9月（育苗）", "3〜4月 / 9〜10月", "定植後約1か月", "高温で抽苔しやすい"),
    ("じゃがいも", "2〜3月（植付け）", "—", "6〜7月", "種芋を植える"),
    ("玉ねぎ", "9月（育苗）", "11月頃", "5〜6月", "収穫まで長期間"),
    ("いちご", "—", "10〜11月", "4〜6月", "秋に苗を植える"),
]


def build_garden(site):
    from datetime import date
    month = date.today().month
    rows = "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{esc(c)}</td><td>{esc(d)}</td><td>{esc(e)}</td></tr>"
                   for a, b, c, d, e in GARDEN)
    body = f"""<h1>家庭菜園 播種カレンダー</h1>
<p>代表的な野菜の種まき・植付け・収穫時期の目安（関東平野部を想定した自前の表）です。現在は{month}月です。
地域・品種・その年の気温で時期は前後します。種袋や苗の表示を優先してください。</p>
<div class="twrap"><table><tr><th>野菜</th><th>種まき時期</th><th>植付け時期</th><th>収穫時期</th><th>補足</th></tr>{rows}</table></div>"""
    return {"index.html": page(site, "野菜別の種まき・植付け時期",
                               "家庭菜園の野菜別播種・植付け・収穫時期の目安", body, "")}


# ---------------- 24. chord (self calculation) ----------------
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
CHORD_TYPES = {"major": [0, 4, 7], "minor": [0, 3, 7], "7": [0, 4, 7, 10],
               "maj7": [0, 4, 7, 11], "m7": [0, 3, 7, 10], "dim": [0, 3, 6],
               "aug": [0, 4, 8], "sus4": [0, 5, 7]}


def chord_notes(root_idx, chord_type):
    return [NOTE_NAMES[(root_idx + iv) % 12] for iv in CHORD_TYPES[chord_type]]


def build_chord(site):
    ex = chord_notes(0, "major")
    root_opts = "".join(f'<option value="{i}">{n}</option>' for i, n in enumerate(NOTE_NAMES))
    type_opts = "".join(f'<option value="{t}">{t}</option>' for t in CHORD_TYPES)
    body = f"""<h1>ギター・ピアノ コード生成</h1>
<p>ルート音とコードの種類を選ぶと、構成音を表示します。計算はブラウザ内で完結します。</p>
<p><label for="cr">ルート音</label> <select id="cr">{root_opts}</select>
<label for="ct2">種類</label> <select id="ct2">{type_opts}</select>
<button onclick="genChord()">構成音を表示</button></p>
<span class="result" id="chord-r"></span>
<p>計算例: C major の構成音は {'・'.join(ex)} です。前提: major=長3度+完全5度、minor=短3度+完全5度、
7=長3度+完全5度+短7度など、平均律の半音数で計算しています。押さえ方は楽器・手の大きさで異なります。</p>
<script>
const NOTES={json.dumps(NOTE_NAMES)}, TYPES={json.dumps(CHORD_TYPES)};
function genChord(){{const r=parseInt(document.getElementById('cr').value),
 t=document.getElementById('ct2').value;
 const notes=TYPES[t].map(iv=>NOTES[(r+iv)%12]);
 document.getElementById('chord-r').textContent=NOTES[r]+t+' の構成音: '+notes.join('・');}}
</script>"""
    return {"index.html": page(site, "コードの構成音を生成",
                               "ルート音と種類からコードの構成音を生成", body, "")}


# ---------------- 25. text-tools (self calculation) ----------------
def text_stats(text):
    chars = len(text)
    no_space = len(re.sub(r"\s", "", text))
    lines = text.count("\n") + 1 if text else 0
    return chars, no_space, lines, math.ceil(no_space / 400) if no_space else 0


def build_text_tools(site):
    ex = text_stats("あ" * 800)
    body = f"""<h1>文字ツール集</h1>
<p>文字数・原稿用紙換算・読了時間の目安をブラウザ内で計算します。入力した文章は送信されません。</p>
<p><label for="tt">文章</label><br>
<textarea id="tt" rows="8" cols="60" style="max-width:100%"></textarea></p>
<button onclick="calcText()">数える</button> <span class="result" id="text-r"></span>
<p>計算例: 800文字なら原稿用紙（400字詰め）{ex[3]}枚分です。読了時間は1分あたり400文字として換算した自前の目安です。</p>
<script>
function calcText(){{const t=document.getElementById('tt').value;
 const noSpace=t.replace(/\\s/g,'').length;
 const lines=t?t.split('\\n').length:0;
 document.getElementById('text-r').textContent=
  `文字数 ${{t.length}}字（空白除く ${{noSpace}}字）/ 行数 ${{lines}}行 / 原稿用紙 ${{Math.ceil(noSpace/400)}}枚分 / 読了目安 約${{Math.ceil(noSpace/400)}}分`;}}
</script>"""
    return {"index.html": page(site, "文字数・原稿用紙換算・読了時間",
                               "文字数カウントと原稿用紙換算、読了時間の目安", body, "")}


# ---------------- 26. drill (self generation) ----------------
def build_drill(site):
    body = """<h1>学習ドリル生成</h1>
<p>四則演算の計算問題をランダム生成します。生成はブラウザ内で完結します。印刷して使う場合はブラウザの印刷機能を利用してください。</p>
<p><label for="dl">レベル</label> <select id="dl">
<option value="1">1: 1桁の足し算・引き算</option>
<option value="2">2: 2桁の足し算・引き算</option>
<option value="3">3: 九九・割り算</option>
</select>
<label for="dn">問題数</label> <input id="dn" type="number" value="20" min="1" max="100">
<button onclick="genDrill()">問題を作る</button>
<button onclick="toggleAns()">答えを表示/隠す</button></p>
<div id="drill-out"></div>
<p>前提: 引き算は答えが負にならない範囲、割り算は割り切れる問題のみを生成します。</p>
<script>
let answers=[];
function rnd(n){return Math.floor(Math.random()*n);}
function genDrill(){const lv=document.getElementById('dl').value,
 n=Math.min(100,Math.max(1,parseInt(document.getElementById('dn').value)||20));
 answers=[];let html='<ol>';
 for(let i=0;i<n;i++){let q,a;
  if(lv==='1'){const x=rnd(9)+1,y=rnd(9)+1;
   if(rnd(2)){q=x+' + '+y;a=x+y;}else{const hi=Math.max(x,y),lo=Math.min(x,y);q=hi+' - '+lo;a=hi-lo;}}
  else if(lv==='2'){const x=rnd(90)+10,y=rnd(90)+10;
   if(rnd(2)){q=x+' + '+y;a=x+y;}else{const hi=Math.max(x,y),lo=Math.min(x,y);q=hi+' - '+lo;a=hi-lo;}}
  else{const x=rnd(9)+1,y=rnd(9)+1;
   if(rnd(2)){q=x+' × '+y;a=x*y;}else{q=(x*y)+' ÷ '+x;a=y;}}
  answers.push(a);html+='<li>'+q+' = <span class="ans" style="display:none">'+a+'</span></li>';}
 document.getElementById('drill-out').innerHTML=html+'</ol>';}
function toggleAns(){document.querySelectorAll('.ans').forEach(s=>{
 s.style.display=s.style.display==='none'?'inline':'none';});}
</script>"""
    return {"index.html": page(site, "四則演算ドリルを自動生成",
                               "レベル別の計算ドリルをランダム生成（答え表示付き）", body, "")}


# ---------------- 27. hyakumeizan (self-made table) ----------------
HYAKUMEIZAN = [
    ("富士山", "静岡・山梨", 3776), ("北岳", "山梨", 3193), ("奥穂高岳", "長野・岐阜", 3190),
    ("間ノ岳", "山梨・静岡", 3190), ("槍ヶ岳", "長野・岐阜", 3180), ("悪沢岳", "静岡", 3141),
    ("赤石岳", "長野・静岡", 3121), ("涸沢岳", "長野・岐阜", 3110), ("北穂高岳", "長野・岐阜", 3106),
    ("大喰岳", "長野・岐阜", 3101), ("前穂高岳", "長野", 3090), ("中岳", "長野・岐阜", 3084),
    ("荒川中岳", "静岡", 3084), ("御嶽山", "長野・岐阜", 3067), ("農鳥岳", "山梨", 3051),
    ("塩見岳", "長野・静岡", 3052), ("南岳", "長野・岐阜", 3033), ("仙丈ヶ岳", "山梨・長野", 3033),
    ("乗鞍岳", "長野・岐阜", 3026), ("立山", "富山", 3015), ("聖岳", "長野・静岡", 3013),
    ("剱岳", "富山", 2999), ("水晶岳", "富山", 2986), ("鷲羽岳", "富山", 2924),
]


def build_hyakumeizan(site):
    rows = "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{c:,}m</td></tr>"
                   for a, b, c in sorted(HYAKUMEIZAN, key=lambda h: -h[2]))
    body = f"""<h1>登山・百名山ガイド</h1>
<p>日本百名山のうち標高の高い山を中心に、所在地と標高を整理した自前の表です（{len(HYAKUMEIZAN)}座）。
標高は一般に公表されている値の目安です。登山の可否・装備・天候の判断は行いません。
入山前に気象庁の予報、自治体・山小屋の公式案内、登山届の要否を確認してください。</p>
<div class="twrap"><table><tr><th>山名</th><th>所在地</th><th>標高</th></tr>{rows}</table></div>"""
    return {"index.html": page(site, "標高の高い百名山の一覧",
                               "日本百名山の所在地と標高の一覧", body, "")}



def build_url_mock(site):
    body = """<h1>URLからモックアップ作成ツール</h1>
<p>サイトのURLを入れると、このページ上でモックアップを作成できます。</p>
<p><strong>現在、メンテナンスのため一時停止しています。</strong></p>
<section style="border:1px solid #e2e5ea;border-radius:12px;padding:20px;margin:18px 0">
<h2 style="margin-top:0">その場でモックを作る</h2>
<form id="mock-form" style="display:flex;flex-wrap:wrap;gap:10px">
<input type="url" id="mock-url" placeholder="https://example.com" required style="flex:1 1 300px;padding:12px 14px;font-size:16px;border:1px solid #ccc;border-radius:8px">
<button type="submit" id="mock-go" style="padding:12px 20px;border:0;border-radius:8px;background:#2457e6;color:#fff;font-weight:600;cursor:pointer">モックを作る</button>
</form>
<p id="mock-status" role="status"></p>
<div id="mock-result" style="display:none">
<p style="display:none"><a id="mock-dl" href="#" style="display:inline-block;padding:12px 20px;border-radius:8px;background:#12805c;color:#fff;font-weight:600;text-decoration:none">ZIPをダウンロード</a></p>
<iframe id="mock-pv" title="モックのプレビュー" style="width:100%;height:520px;border:1px solid #e2e5ea;border-radius:8px;background:#fff"></iframe>
<p style="color:#5d6573;font-size:13px">作ったものは24時間で消えます。ZIPを解凍して自社サーバーに置けば、そのまま動作します。</p>
</div>
</section>
<script>
document.getElementById("mock-form").addEventListener("submit", async function(e){
  e.preventDefault();
  var btn=document.getElementById("mock-go"), st=document.getElementById("mock-status");
  btn.disabled=true; st.textContent="受付中です…";
  document.getElementById("mock-result").style.display="none";
  try{
    var r=await fetch("submit.php",{method:"POST",headers:{"content-type":"application/json"},
      body:JSON.stringify({url:document.getElementById("mock-url").value})});
    var j=await r.json();
    if(!r.ok) throw new Error(j.error||"失敗しました");
    st.textContent="作成中です…（最大で数分かかります）";
    var timer=setInterval(async function(){
      try{
        var s=await (await fetch("status.php?id="+j.id)).json();
        if(s.status==="done"){
          clearInterval(timer); btn.disabled=false;
          st.textContent="できました（画像・CSS "+s.assets+"点、ZIP "+(s.zipBytes/1048576).toFixed(1)+"MB）";
          var dl=document.getElementById("mock-dl"); dl.href=s.download; dl.download=s.zipName;
          document.getElementById("mock-pv").src=s.preview;
          document.getElementById("mock-result").style.display="block";
        }else if(s.status==="error"){
          clearInterval(timer); btn.disabled=false; st.textContent=s.error||"失敗しました";
        }
      }catch(x){}
    },3000);
  }catch(x){ st.textContent=x.message; btn.disabled=false; }
});
</script>
<h2>使い方（3ステップ）</h2>
<ol>
<li><strong>準備（最初の1回だけ）</strong>: ZIPを解凍し、フォルダの中で <code>npm install</code> と <code>npx playwright install chromium</code> を実行します（Node.js 18以上が必要）。</li>
<li><strong>起動してURLを入れる</strong>: <code>npm start</code> で起動し、<code>http://127.0.0.1:4173/</code> を開いて、真似たいサイトのURLを入力します。取り込むページ数と、メニュー・タブ等の動きの記録を選べます。</li>
<li><strong>ZIPをダウンロードして置く</strong>: プレビュー確認後「ZIPをダウンロード」でソース一式を受け取り、解凍して自社サーバーの公開フォルダにアップロードすれば、そのままモックが動作します。</li>
</ol>
<h2>他の人にも使わせるとき</h2>
<p><code>HOST=0.0.0.0 URL_MOCK_PASSWORD=パスワード npm start</code> で、パスワード付きで起動できます。</p>
<h2>できること・できないこと</h2>
<ul>
<li>トップページ＋リンク先（最大10ページ）のデザインと、記録できたメニュー・タブ・開閉の動きを再現します。</li>
<li>モックは静的ファイル（HTML/CSS/画像）のみで、データベースやプログラムの設置は不要です。</li>
<li>元サイトのログイン・検索・決済・フォーム送信は動きません（参考用モックのため）。</li>
</ul>
<h2>使うときの約束</h2>
<p>「こういうサイトを作りたい」を形にする参考用です。他社サイトを取り込んでもかまいませんが、誰でも見られる公開サーバーには置かないでください。置き場所は自分のPC・社内だけが見られるサーバー・パスワードをかけた確認用の場所までにしてください。実際に公開するサイトは、文章・画像・デザインを自社のものに作り直してください。</p>
"""
    return {"index.html": page(site, "URLからモックアップ作成ツール",
        "サイトURLを入れると、このページ上でモックアップを作成できるツール。",
        body, "")}


SITES = [
    {"slug": "diy-calc", "name": "DIY計算ツール集", "build": build_diy, "needs": None,
     "source": "自前の計算ロジック（壁紙幅92cm・切りしろ10cm等の前提を各計算欄に明示）",
     "licence": "前提条件をページ内に表示", "note": "計算結果は目安です。施工前に実測と製品表示を確認してください。"},
    {"slug": "bikeshare", "name": "シェアサイクル空きポート検索", "build": build_bikeshare, "needs": "bikeshare.json",
     "source": "公共交通オープンデータセンター GBFS（ドコモ・バイクシェア / HELLO CYCLING）",
     "licence": "CC BY 4.0", "note": "空き台数は取得時点の値です。利用前に各事業者アプリで確認してください。"},
    {"slug": "books", "name": "書籍・漫画 発売日カレンダー", "build": build_books, "needs": "books.json",
     "source": "国立国会図書館サーチ（NDL Search）",
     "licence": "出典を表示して利用", "note": "発売日・書誌情報は変更される場合があります。"},
    {"slug": "bousai-calc", "name": "防災備蓄計算", "build": build_bousai, "needs": None,
     "source": "内閣府・農林水産省等の家庭備蓄の案内（飲料水1人1日3L等）＋自前の換算目安",
     "licence": "前提条件をページ内に表示", "note": "備蓄量は目安です。家族構成や持病等に合わせて調整してください。"},
    {"slug": "manner", "name": "冠婚葬祭 表書き生成", "build": build_manner, "needs": None,
     "source": "自前作成の用途別表書き・水引の目安表",
     "licence": "地域・宗派差がある旨をページ内に表示", "note": "作法は地域・宗派・家風で異なります。迷う場合は贈り先や式場に確認してください。"},
    {"slug": "game-sale", "name": "ゲームセール・無料配布まとめ", "build": build_game_sale, "needs": None,
     "source": "Epic Games Store / Steam 公開エンドポイント",
     "licence": "出典を表示して利用", "note": "価格・配布期間は変更される場合があります。各ストアの表示を確認してください。"},
    {"slug": "anime", "name": "アニメ放送スケジュール", "build": build_anime, "needs": None,
     "source": "Kitsu API",
     "licence": "出典を表示して利用", "note": "作品情報はKitsu登録情報です。国内の放送局・配信先とは異なる場合があります。"},
    {"slug": "ski-snow", "name": "スキー場 積雪・天気", "build": build_ski, "needs": None,
     "source": "Open-Meteo（気象モデル値）",
     "licence": "CC BY 4.0", "note": "積雪深はモデル値でゲレンデ実測ではありません。公式情報を確認してください。"},
    {"slug": "star-sky", "name": "星空・日の出指数", "build": build_star, "needs": None,
     "source": "Open-Meteo（雲量・日の出日の入り）＋月齢は自前計算",
     "licence": "CC BY 4.0（Open-Meteo）", "note": "星空指数は独自算出です。算式をページ内に公開しています。"},
    {"slug": "tide", "name": "潮汐・潮干狩り目安", "build": build_tide, "needs": None,
     "source": "Open-Meteo Marine（波高モデル値）＋月齢は自前計算",
     "licence": "CC BY 4.0（Open-Meteo）", "note": "潮位の公式推算ではありません。海上保安庁・気象庁の公式情報を確認してください。"},
    {"slug": "aquarium", "name": "水槽計算", "build": build_aquarium, "needs": None,
     "source": "自前の計算ロジックと規格サイズ目安表",
     "licence": "前提条件をページ内に表示", "note": "換水量・ヒーター容量は目安です。生体と製品表示に合わせて調整してください。"},
    {"slug": "moving-calc", "name": "引っ越し・収納計算", "build": build_moving, "needs": None,
     "source": "自前作成の家財容量目安表",
     "licence": "前提条件をページ内に表示", "note": "容量は目安です。見積もり時は業者に家財リストを提示してください。"},
    {"slug": "holiday-calc", "name": "祝日・営業日計算", "build": build_holiday, "needs": None,
     "source": "内閣府「国民の祝日」CSV",
     "licence": "出典を表示して利用", "note": "営業日は土日・祝日を除いた日数です。会社の休業日は含みません。"},
    {"slug": "sakura", "name": "桜開花・紅葉前線", "build": build_sakura, "needs": None,
     "source": "気象庁 生物季節観測（さくらの開花日 平年値1991-2020）",
     "licence": "出典を表示して利用", "note": "平年値であり、その年の開花日を保証するものではありません。"},
    {"slug": "iss", "name": "ISS・人工衛星 通過予測", "build": build_iss, "needs": None,
     "source": "Where The ISS At API / CelesTrak TLE",
     "licence": "出典を表示して利用", "note": "位置は取得時点の値です。可視通過は公式案内を確認してください。"},
    {"slug": "npm-trend", "name": "npm 人気推移", "build": build_npm, "needs": None,
     "source": "npm downloads API", "licence": "出典を表示して利用",
     "note": "ダウンロード数には自動取得も含まれます。"},
    {"slug": "mlb", "name": "MLB順位・日程まとめ", "build": build_mlb, "needs": None,
     "source": "MLB Stats API", "licence": "出典を表示して利用",
     "note": "日付は米国現地基準です。"},
    {"slug": "castle", "name": "城ガイド", "build": build_castle, "needs": None,
     "source": "Wikidata（CC0）", "licence": "CC0",
     "note": "築城年・座標はWikidata登録値です。見学情報は公式確認してください。"},
    {"slug": "nature-obs", "name": "自然観察マップ", "build": build_nature, "needs": None,
     "source": "iNaturalist（日本国内の観察記録）", "licence": "出典を表示して利用",
     "note": "同定未確定の記録も含まれます。希少種の位置は掲載していません。"},
    {"slug": "recall", "name": "製品・食品リコール検索", "build": build_recall, "needs": None,
     "source": "消費者庁 リコール情報サイト", "licence": "出典を表示して利用",
     "note": "対象・対応は公式発表を確認してください。"},
    {"slug": "coworking", "name": "コワーキング・自習室マップ", "build": build_coworking, "needs": None,
     "source": "OpenStreetMap（ODbL）", "licence": "ODbL",
     "note": "登録漏れ・閉業が反映されていない場合があります。"},
    {"slug": "lessons", "name": "習い事・教室マップ", "build": build_lessons, "needs": None,
     "source": "OpenStreetMap（ODbL）", "licence": "ODbL",
     "note": "登録漏れ・閉業が反映されていない場合があります。"},
    {"slug": "shikaku", "name": "資格試験 日程・申込締切カレンダー", "build": build_shikaku, "needs": None,
     "source": "自前作成の例年時期表", "licence": "年度で変わる旨をページ内に表示",
     "note": "申込前に各試験団体の公式発表を確認してください。"},
    {"slug": "onsen", "name": "温泉地・日帰り入浴ガイド", "build": build_onsen, "needs": None,
     "source": "自前作成の温泉地表", "licence": "泉質は源泉で異なる旨をページ内に表示",
     "note": "効能をうたうものではありません。営業情報は公式確認してください。"},
    {"slug": "camp", "name": "キャンプ場ガイド", "build": build_camp, "needs": None,
     "source": "自前作成のキャンプ場表", "licence": "公式確認が必要な旨をページ内に表示",
     "note": "営業期間・料金・予約方法は公式情報を確認してください。"},
    {"slug": "garden", "name": "家庭菜園 播種カレンダー", "build": build_garden, "needs": None,
     "source": "自前作成の播種時期表（関東平野部想定）", "licence": "地域差をページ内に表示",
     "note": "種袋・苗の表示を優先してください。"},
    {"slug": "chord", "name": "ギター・ピアノ コード生成", "build": build_chord, "needs": None,
     "source": "自前の計算ロジック（平均律）", "licence": "前提条件をページ内に表示",
     "note": "押さえ方は楽器・手の大きさで異なります。"},
    {"slug": "text-tools", "name": "文字ツール集", "build": build_text_tools, "needs": None,
     "source": "自前の計算ロジック", "licence": "前提条件をページ内に表示",
     "note": "入力文章は送信されません。"},
    {"slug": "drill", "name": "学習ドリル生成", "build": build_drill, "needs": None,
     "source": "自前の問題生成ロジック", "licence": "前提条件をページ内に表示",
     "note": "生成はブラウザ内で完結します。"},
    {"slug": "hyakumeizan", "name": "登山・百名山ガイド", "build": build_hyakumeizan, "needs": None,
     "source": "自前作成の百名山表", "licence": "標高は目安である旨をページ内に表示",
     "note": "登山判断は行いません。公式案内と予報を確認してください。"},
]


# ---- 100-site expansion modules ----
import sites100_a, sites100_b, sites100_c, sites100_d
import sites200_a, sites200_b, sites200_c, sites200_d
import sites_ai
import sites_niche_a, sites_niche_b
import sites_fortune_1, sites_fortune_2, sites_fortune_3, sites_fortune_4, sites_fortune_5, sites_fortune_6
import sites_pref
import sites_new4
import sites_new1
import sites_new3
import sites_new2
import sites_quiz
import sites_total
import sites_stats
import sites_mail
import sites_shindan
import sites_matching
import sites_lpstep
import sites_lpreview
import importlib as _il, pkgutil as _pu, np_pages as _np_pkg
_NP_MODS = [_il.import_module('np_pages.' + _m.name) for _m in sorted(_pu.iter_modules(_np_pkg.__path__), key=lambda x: x.name)]
_CTX = {"page": page, "esc": esc, "load_snap": load_snap, "snap_note": snap_note}
SITES100, DESC100 = [], {}
for _mod in (sites100_a, sites100_b, sites100_c, sites100_d, sites200_a, sites200_b, sites200_c, sites200_d, sites_ai, sites_niche_a, sites_niche_b,
             sites_fortune_1, sites_fortune_2, sites_fortune_3, sites_fortune_4, sites_fortune_5, sites_fortune_6, sites_pref, sites_new4, sites_new1, sites_new3, sites_new2, sites_quiz, sites_total, sites_stats, sites_mail, sites_shindan, sites_matching, *_NP_MODS):
    _sites, _desc = _mod.register(_CTX)
    SITES100 += _sites
    DESC100.update(_desc)
SITES = SITES + SITES100 + [{"slug": "url-mock", "name": "URLからモックアップ作成ツール", "build": build_url_mock, "needs": None,
     "source": "自前作成のツール（Node.js + Playwright）", "licence": "参考用・非公開利用の約束をページ内に表示",
     "note": "他社サイトのモックは公開サーバーに置かないでください。"}]

# 非公開ページは生成しない
SITES = [_s for _s in SITES if _s["slug"] not in HIDDEN_SLUGS]


TOP_HUBS = ["living","cooking","weather-nature","travel","hobby","study","ai","fortune",
            "calendar","society-data","space-science","work","industry","prefecture"]
WORK_SUBHUBS = ["work-site","work-image","work-text","work-data","work-analytics","work-line","work-office"]

def hub_tools(hub, built):
    return [s for s in built if SEO_PAGES.get(s, {}).get("hub") == hub and not is_noindex(s)]

def category_body(hub, built, desc):
    meta = next(h for h in SEO_HUBS if h["hub"] == hub)
    intro = (HUB_INTROS.get(hub, "") + "一覧では各ツールの名前と一言の説明を並べています。"
             "使いたい作業や調べたいことに近いものから開いてください。"
             "出典・計算の前提・注意点は、各ページの中に表示しています。")
    body = f"<h1>{esc(meta['H1'])}</h1><p>{esc(intro)}</p>"
    if hub == "work":
        body += "<h2>分野から探す</h2><ul class=\"cards\">"
        for sub in WORK_SUBHUBS:
            sm = next(h for h in SEO_HUBS if h["hub"] == sub)
            body += (f'<li><a href="/category/{sub}/"><strong>{esc(sm["H1"])}</strong>'
                     f'<span>{esc(sm["description"])}</span></a></li>')
        body += "</ul>"
        for sub in WORK_SUBHUBS:
            sm = next(h for h in SEO_HUBS if h["hub"] == sub)
            reps = hub_tools(sub, built)[:3]
            body += f'<h2>{esc(HUB_LABELS[sub])}の代表ツール</h2><ul class="cards">'
            for slug in reps:
                body += (f'<li><a href="/{slug}/"><strong>{esc(_site_name(slug))}</strong>'
                         f'<span>{esc(desc.get(slug, ("", ""))[1])}</span></a></li>')
            body += "</ul>"
    else:
        body += "<h2>収録ツール一覧</h2><ul class=\"cards\">"
        for slug in hub_tools(hub, built):
            body += (f'<li><a href="/{slug}/"><strong>{esc(_site_name(slug))}</strong>'
                     f'<span>{esc(desc.get(slug, ("", ""))[1])}</span></a></li>')
        body += "</ul>"
    body += f"<p>最終確認日: {SEO_REVIEW_DATE}</p>"
    return body

HTACCESS = """# kurashidatalab.com canonical redirects (SEO)
AddDefaultCharset utf-8
ErrorDocument 404 /404.html
RewriteEngine On
# www -> non-www (https, path preserved)
RewriteCond %{HTTP_HOST} ^www\\.kurashidatalab\\.com$ [NC]
RewriteRule ^(.*)$ https://kurashidatalab.com/$1 [R=301,L]
# http -> https (path preserved)
RewriteCond %{HTTPS} off
RewriteCond %{HTTP:X-Forwarded-Proto} !https
RewriteRule ^(.*)$ https://kurashidatalab.com/$1 [R=301,L]
# /index.html and /<slug>/index.html -> directory
RewriteRule ^(.*/)?index\\.html$ /$1 [R=301,L]
# duplicated per-tool about/privacy -> root pages (files are kept)
RewriteRule ^[^/]+/(about|privacy)\\.html$ /$1.html [R=301,L]
# per-tool sitemap/robots are retired; point to the single root files
RewriteRule ^[^/]+/sitemap\\.xml$ /sitemap.xml [R=301,L]
RewriteRule ^[^/]+/robots\\.txt$ /robots.txt [R=301,L]
# --- safety (added 20261224) ---
Options -Indexes
<IfModule mod_headers.c>
  Header always set X-Content-Type-Options "nosniff"
  Header always set Referrer-Policy "strict-origin-when-cross-origin"
  Header always set X-Frame-Options "SAMEORIGIN"
  Header always set Permissions-Policy "camera=(), microphone=(), geolocation()"
</IfModule>
# --- /safety ---
"""


# 非公開ページの既存URLはトップへ301
HTACCESS = HTACCESS.replace(
    "# /index.html and /<slug>/index.html -> directory\n",
    "# unpublished pages -> top\n"
    + "".join(f"RewriteRule ^{_slug}(/.*)?$ / [R=301,L]\n" for _slug in sorted(HIDDEN_SLUGS))
    + "# /index.html and /<slug>/index.html -> directory\n",
    1,
)

CONTACT_PHP = r"""<?php
// お問い合わせフォーム送信。送信先は公開領域外の設定ファイルで指定する:
//   <ドメインフォルダ>/contact-config.php  (public_html の1つ上)
//   <?php return ['to' => '受信アドレス', 'from' => 'noreply@kurashidatalab.com'];
declare(strict_types=1);
mb_internal_encoding('UTF-8');
function done(int $code, string $title, string $msg): void {
    http_response_code($code);
    header('Content-Type: text/html; charset=UTF-8');
    header('X-Robots-Tag: noindex');
    echo '<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">'
       . '<meta name="viewport" content="width=device-width,initial-scale=1">'
       . '<title>' . htmlspecialchars($title, ENT_QUOTES, 'UTF-8') . ' | くらしデータラボ</title></head><body>'
       . '<main style="max-width:640px;margin:2rem auto;padding:0 1rem;font-family:sans-serif">'
       . '<h1>' . htmlspecialchars($title, ENT_QUOTES, 'UTF-8') . '</h1><p>'
       . htmlspecialchars($msg, ENT_QUOTES, 'UTF-8') . '</p>'
       . '<p><a href="/contact.html">お問い合わせページへ戻る</a> / <a href="/">ホームへ</a></p>'
       . '</main></body></html>';
    exit;
}
if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    done(405, '送信できませんでした', 'お問い合わせページのフォームから送信してください。');
}
// スパム対策: ハニーポット + 表示直後の送信を拒否
if (!empty($_POST['website'])) {
    done(200, '送信しました', 'お問い合わせありがとうございました。');
}
$ts = (int)($_POST['ts'] ?? 0);
if ($ts > 0 && (microtime(true) * 1000 - $ts) < 3000) {
    done(400, '送信できませんでした', '少し時間をおいてから、もう一度送信してください。');
}
// レート制限: 同一IPから1時間に3件まで
$ip = $_SERVER['REMOTE_ADDR'] ?? 'unknown';
$rateFile = sys_get_temp_dir() . '/kdl_contact_' . hash('sha256', $ip) . '.json';
$now = time();
$hits = [];
if (is_file($rateFile)) {
    $hits = json_decode((string)file_get_contents($rateFile), true) ?: [];
}
$hits = array_values(array_filter($hits, fn($t) => $t > $now - 3600));
if (count($hits) >= 3) {
    done(429, '送信できませんでした', '送信回数が上限に達しました。1時間ほどおいてからお試しください。');
}
$name = trim(str_replace(["\r", "\n"], ' ', (string)($_POST['name'] ?? '')));
$email = trim(str_replace(["\r", "\n"], '', (string)($_POST['email'] ?? '')));
$kind = trim(str_replace(["\r", "\n"], ' ', (string)($_POST['kind'] ?? 'その他')));
$message = trim((string)($_POST['message'] ?? ''));
if (mb_strlen($message) < 10 || mb_strlen($message) > 5000) {
    done(400, '送信できませんでした', '内容は10文字以上5000文字以内でご入力ください。');
}
if ($email !== '' && !filter_var($email, FILTER_VALIDATE_EMAIL)) {
    done(400, '送信できませんでした', 'メールアドレスの形式をご確認ください。');
}
$configFile = dirname(__DIR__) . '/contact-config.php';
$config = is_file($configFile) ? include $configFile : null;
if (!is_array($config) || empty($config['to'])) {
    done(503, '現在送信できません', 'フォームの設定が完了していません。時間をおいてお試しください。');
}
$from = $config['from'] ?? 'noreply@kurashidatalab.com';
$subject = '[くらしデータラボ] お問い合わせ: ' . $kind;
$body = "種別: {$kind}\nお名前: " . ($name !== '' ? $name : '（未入力）')
      . "\n返信先: " . ($email !== '' ? $email : '（未入力）')
      . "\n送信日時: " . date('Y-m-d H:i:s') . "\n\n{$message}\n";
$headers = 'From: ' . $from . "\r\n";
if ($email !== '') {
    $headers .= 'Reply-To: ' . $email . "\r\n";
}
if (!mb_send_mail($config['to'], $subject, $body, $headers)) {
    done(500, '送信できませんでした', '送信処理でエラーが発生しました。時間をおいてお試しください。');
}
$hits[] = $now;
@file_put_contents($rateFile, json_encode($hits), LOCK_EX);
done(200, '送信しました', 'お問い合わせありがとうございました。内容を確認のうえ、必要に応じて返信します。');
"""

LP_FETCH_PHP = r"""<?php
// 診断コンテンツ作成ツール用: LP URLの取得と見出し抽出。
// SSRF防止: http/httpsのみ、プライベート/予約IPへの接続拒否、サイズ・時間上限、同一IP 1時間20回まで。
declare(strict_types=1);
header('Content-Type: application/json; charset=utf-8');
header('X-Content-Type-Options: nosniff');
function fail(int $code, string $msg): void {
    http_response_code($code);
    echo json_encode(['ok' => false, 'error' => $msg], JSON_UNESCAPED_UNICODE);
    exit;
}
if ($_SERVER['REQUEST_METHOD'] !== 'POST') fail(405, 'POSTで送信してください。');
$ip = $_SERVER['REMOTE_ADDR'] ?? 'unknown';
$rateFile = sys_get_temp_dir() . '/kdl_lp_' . hash('sha256', $ip) . '.json';
$now = time();
$hits = [];
if (is_file($rateFile)) {
    $decoded = json_decode((string)@file_get_contents($rateFile), true);
    if (is_array($decoded)) $hits = array_values(array_filter($decoded, fn($t) => is_int($t) && $t > $now - 3600));
}
if (count($hits) >= 20) fail(429, '回数の上限に達しました。1時間ほど待ってからお試しください。');
$url = trim((string)($_POST['url'] ?? ''));
$parts = parse_url($url);
if (!$parts || !in_array($parts['scheme'] ?? '', ['http', 'https'], true) || empty($parts['host'])) {
    fail(400, 'http:// または https:// で始まるURLを入力してください。');
}
$host = $parts['host'];
$ips = gethostbynamel($host);
if ($ips === false || $ips === []) fail(400, 'このURLのサーバーが見つかりませんでした。');
foreach ($ips as $candidate) {
    if (filter_var($candidate, FILTER_VALIDATE_IP, FILTER_FLAG_NO_PRIV_RANGE | FILTER_FLAG_NO_RES_RANGE) === false) {
        fail(400, 'このURLは取得できません。');
    }
}
$hits[] = $now;
@file_put_contents($rateFile, json_encode($hits), LOCK_EX);
$ctx = stream_context_create([
    'http' => ['timeout' => 10, 'follow_location' => 1, 'max_redirects' => 3,
               'header' => "User-Agent: KurashiDataLab/1.0 (+https://kurashidatalab.com/)\r\nAccept: text/html\r\n"],
    'ssl' => ['verify_peer' => true, 'verify_peer_name' => true],
]);
$html = @file_get_contents($url, false, $ctx, 0, 2 * 1024 * 1024);
if ($html === false || $html === '') fail(502, 'ページを読み込めませんでした。公開されているページのURLか確認してください。');
if (!mb_check_encoding($html, 'UTF-8')) {
    $html = mb_convert_encoding($html, 'UTF-8', 'SJIS-win,EUC-JP,JIS,UTF-8');
}
$html = preg_replace('#<(script|style|noscript)[^>]*>.*?</\1>#is', ' ', $html);
function clean_text(string $s): string {
    $s = html_entity_decode(strip_tags($s), ENT_QUOTES, 'UTF-8');
    return trim((string)preg_replace('/\s+/u', ' ', $s));
}
$title = '';
if (preg_match('#<title[^>]*>(.*?)</title>#is', $html, $m)) $title = clean_text($m[1]);
$description = '';
if (preg_match('#<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)["\']#i', $html, $m)) {
    $description = clean_text($m[1]);
}
$headings = [];
if (preg_match_all('#<h[1-3][^>]*>(.*?)</h[1-3]>#is', $html, $mm)) {
    foreach ($mm[1] as $h) {
        $t = clean_text($h);
        if ($t !== '' && mb_strlen($t) <= 120 && !in_array($t, $headings, true)) $headings[] = $t;
        if (count($headings) >= 40) break;
    }
}
$ctas = [];
if (preg_match_all('#<(?:a|button)[^>]*>(.*?)</(?:a|button)>#is', $html, $mm)) {
    foreach ($mm[1] as $c) {
        $t = clean_text($c);
        if ($t !== '' && mb_strlen($t) <= 40
            && preg_match('/申込|予約|購入|無料|相談|資料請求|ダウンロード|登録|問い合わせ|始める|試す/u', $t)
            && !in_array($t, $ctas, true)) $ctas[] = $t;
        if (count($ctas) >= 20) break;
    }
}
$body = clean_text($html);
echo json_encode([
    'ok' => true, 'url' => $url, 'title' => $title, 'description' => $description,
    'headings' => $headings, 'ctas' => $ctas, 'body' => mb_substr($body, 0, 8000),
], JSON_UNESCAPED_UNICODE);
"""

MAIL_TEST_PHP = r"""<?php
// メール到達率診断のテスト送信。悪用防止:
// - 宛先は診断対象ドメインのアドレスのみ（第三者への送信不可）
// - 件名・本文は固定（利用者の入力は本文に入れない）
// - ハニーポット、表示直後の送信拒否、同一IP 1時間3通まで
declare(strict_types=1);
mb_internal_encoding('UTF-8');
function done(int $code, string $title, string $msg): void {
    http_response_code($code);
    header('Content-Type: text/html; charset=UTF-8');
    header('X-Robots-Tag: noindex');
    echo '<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">'
       . '<meta name="viewport" content="width=device-width,initial-scale=1">'
       . '<title>' . htmlspecialchars($title, ENT_QUOTES, 'UTF-8') . ' | くらしデータラボ</title></head><body>'
       . '<main style="max-width:640px;margin:2rem auto;padding:0 1rem;font-family:sans-serif">'
       . '<h1>' . htmlspecialchars($title, ENT_QUOTES, 'UTF-8') . '</h1><p>'
       . htmlspecialchars($msg, ENT_QUOTES, 'UTF-8') . '</p>'
       . '<p><a href="/mail-deliverability-check/">診断ページへ戻る</a> / <a href="/">ホームへ</a></p>'
       . '</main></body></html>';
    exit;
}
if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    done(405, '送信できませんでした', '診断ページのフォームから送信してください。');
}
if (!empty($_POST['website'])) {
    done(200, '送信しました', 'テストメールを送信しました。受信トレイと迷惑メールフォルダをご確認ください。');
}
$ts = (int)($_POST['ts'] ?? 0);
if ($ts > 0 && (microtime(true) * 1000 - $ts) < 3000) {
    done(400, '送信できませんでした', '少し時間をおいてから、もう一度送信してください。');
}
$domain = strtolower(trim((string)($_POST['domain'] ?? '')));
$recipient = trim(str_replace(["\r", "\n"], '', (string)($_POST['recipient'] ?? '')));
if (!preg_match('/^[a-z0-9.-]+\.[a-z]{2,}$/', $domain)
    || !filter_var($recipient, FILTER_VALIDATE_EMAIL)) {
    done(400, '送信できませんでした', '先に診断を実行し、宛先メールアドレスの形式をご確認ください。');
}
$recipientDomain = strtolower(substr(strrchr($recipient, '@'), 1));
if ($recipientDomain !== $domain
    && substr($recipientDomain, -strlen('.' . $domain)) !== '.' . $domain) {
    done(400, '送信できませんでした', '宛先は診断対象ドメイン（' . $domain . '）のアドレスのみ指定できます。');
}
$ip = $_SERVER['REMOTE_ADDR'] ?? 'unknown';
$rateFile = sys_get_temp_dir() . '/kdl_mailtest_' . hash('sha256', $ip) . '.json';
$now = time();
$hits = [];
if (is_file($rateFile)) {
    $hits = json_decode((string)file_get_contents($rateFile), true) ?: [];
}
$hits = array_values(array_filter($hits, fn($t) => $t > $now - 3600));
if (count($hits) >= 3) {
    done(429, '送信できませんでした', '送信回数が上限に達しました。1時間ほどおいてからお試しください。');
}
$subject = '[くらしデータラボ] メール到達率診断 テストメール';
$body = "これは、くらしデータラボのメール到達率診断から送信されたテストメールです。\n"
      . "診断対象ドメイン: {$domain}\n"
      . "送信日時: " . date('Y-m-d H:i:s') . "\n\n"
      . "確認ポイント:\n"
      . "1. 受信トレイに届いたか、迷惑メールに入っていないか\n"
      . "2. メールヘッダーの Authentication-Results で spf / dkim / dmarc の結果\n"
      . "3. 届かない場合は、受信側のフィルタやMXレコードの設定\n\n"
      . "心当たりがない場合は、このメールを破棄してください。返信は不要です。\n";
$headers = "From: noreply@kurashidatalab.com\r\n"
         . "Content-Type: text/plain; charset=UTF-8\r\n";
if (!mb_send_mail($recipient, $subject, $body, $headers)) {
    done(500, '送信できませんでした', '送信処理でエラーが発生しました。時間をおいてお試しください。');
}
$hits[] = $now;
@file_put_contents($rateFile, json_encode($hits), LOCK_EX);
done(200, '送信しました', 'テストメールを送信しました。受信トレイと迷惑メールフォルダをご確認ください。');
"""

def main():
    # 過去の生成物が残っていても公開されないよう削除する
    for _hidden in HIDDEN_SLUGS:
        _hidden_dir = DIST / _hidden
        if _hidden_dir.exists():
            shutil.rmtree(_hidden_dir)
    built = []
    for site in SITES:
        if site["needs"] and not (DATA / site["needs"]).exists():
            print(f"SKIP {site['slug']}: snapshot {site['needs']} missing (previous deploy stays live)")
            continue
        urls = write_site(site, site["build"](site))
        built.append(site["slug"])
        print(f"built {site['slug']}: {len(urls)} pages")
    if not built:
        return 1
    hub_site = {"slug": "", "name": "くらしデータラボ",
                "source": "各サイトのページ内に表示", "licence": "各サイトのページ内に表示",
                "note": "暮らしに役立つデータと計算ツールを公開しています。"}
    desc = {"diy-calc": ("DIY計算ツール集", "壁紙・ペンキ・コンクリート・木材カットの必要量を寸法から計算"),
            "bikeshare": ("シェアサイクル空きポート検索", "ドコモ・バイクシェアとHELLO CYCLINGの空き台数をポート別に検索"),
            "books": ("書籍・漫画 発売日カレンダー", "国立国会図書館サーチの書誌データによる新刊・発売予定の一覧"),
            "bousai-calc": ("防災備蓄計算", "家族人数と日数から水・食料・簡易トイレの備蓄量を計算"),
            "manner": ("冠婚葬祭 表書き生成", "結婚祝い・香典など用途別の表書きと水引の目安"),
            "game-sale": ("ゲームセール・無料配布まとめ", "Steamセール割引率順とEpic無料配布の一覧"),
            "anime": ("アニメ放送スケジュール", "今期・次期アニメ一覧"),
            "ski-snow": ("スキー場 積雪・天気", "主要ゲレンデ周辺の積雪深・気温・降雪予報"),
            "star-sky": ("星空・日の出指数", "都市別の星空指数と日の出・日の入り時刻"),
            "tide": ("潮汐・潮干狩り目安", "月齢・潮回りと波高の目安"),
            "aquarium": ("水槽計算", "水量・換水量・ヒーター容量の目安を計算"),
            "moving-calc": ("引っ越し・収納計算", "家財から荷物容量と段ボール換算を計算"),
            "holiday-calc": ("祝日・営業日計算", "祝日一覧と営業日数の計算"),
            "sakura": ("桜開花・紅葉前線", "気象庁の地点別・桜開花平年値一覧"),
            "iss": ("ISS・人工衛星 通過予測", "ISSの現在位置・高度・公転周期"),
            "npm-trend": ("npm 人気推移", "主要パッケージの週間ダウンロード数"),
            "mlb": ("MLB順位・日程まとめ", "地区別順位表と今後の試合予定"),
            "castle": ("城ガイド", "日本の城郭一覧（築城年順）"),
            "nature-obs": ("自然観察マップ", "直近30日の観察件数ランキング"),
            "recall": ("製品・食品リコール検索", "消費者庁の新着回収情報"),
            "coworking": ("コワーキング・自習室マップ", "主要都市のコワーキング一覧"),
            "lessons": ("習い事・教室マップ", "音楽・語学教室と自動車学校の一覧"),
            "shikaku": ("資格試験 日程・申込締切カレンダー", "主要資格の例年の試験・申込時期"),
            "onsen": ("温泉地・日帰り入浴ガイド", "代表的な温泉地の泉質とアクセス"),
            "camp": ("キャンプ場ガイド", "代表的なキャンプ場の一覧"),
            "garden": ("家庭菜園 播種カレンダー", "野菜別の種まき・植付け時期"),
            "chord": ("ギター・ピアノ コード生成", "コードの構成音を生成"),
            "text-tools": ("文字ツール集", "文字数・原稿用紙換算・読了時間"),
            "url-mock": ("URLからモックアップ作成ツール", "サイトURLからモックを作成しZIPでダウンロードできるツールの配布"),
            "drill": ("学習ドリル生成", "四則演算ドリルを自動生成"),
            "hyakumeizan": ("登山・百名山ガイド", "標高の高い百名山の一覧")}
    desc.update(DESC100)
    # ---- TOPページ: カテゴリタブ＋カテゴリカード（keisan風の探しやすさ） ----
    _hub_cat = {"living": "暮らし・住まい", "cooking": "料理・食", "weather-nature": "天気・防災・自然",
                "travel": "旅行・おでかけ", "hobby": "エンタメ・趣味", "study": "学び・仕事",
                "ai": "AI", "fortune": "占い", "calendar": "暦・時間", "society-data": "社会・経済データ",
                "space-science": "宇宙・科学", "work": "仕事効率化ツール", "industry": "業界・実務ツール",
                "prefecture": "都道府県別"}
    _hub_icon = {"living": ("暮", "#c7511f"), "cooking": ("料", "#b12704"), "weather-nature": ("天", "#007185"),
                 "travel": ("旅", "#067d62"), "hobby": ("趣", "#8a5a00"), "study": ("学", "#375623"),
                 "ai": ("AI", "#5b3a8e"), "fortune": ("占", "#93336b"), "calendar": ("暦", "#7a4a12"),
                 "society-data": ("社", "#2f5597"), "space-science": ("宇", "#1f3864"),
                 "work": ("仕", "#005a6a"), "industry": ("業", "#595959"), "prefecture": ("県", "#806000")}
    _cat_by_name = {name: subs for name, subs in CATEGORIES}
    def _tool_name(slug):
        return desc.get(slug, (_site_name(slug), ""))[0]
    _tabs = ""
    _sections = ""
    for hub in TOP_HUBS:
        subs = _cat_by_name.get(_hub_cat[hub], [])
        # 代表ツール: サブカテゴリから順番に1件ずつ拾って偏りをなくす（最大10件）
        reps, seen, total = [], set(), 0
        pools = [[s for s in slugs if s in built] for _, slugs in subs]
        total = len({s for pool in pools for s in pool})
        while len(reps) < 10 and any(pools):
            for pool in pools:
                if pool and len(reps) < 10:
                    s = pool.pop(0)
                    if s not in seen:
                        seen.add(s); reps.append(s)
        icon, color = _hub_icon[hub]
        label = HUB_LABELS[hub]
        _tabs += (f'<a class="tab" href="#cat-{hub}"><span class="ic" style="background:{color}">{icon}</span>'
                  f'{esc(label)}</a>')
        pills = "".join(f'<li><a href="{s}/">{esc(_tool_name(s))}</a></li>' for s in reps)
        sub_names = "／".join(esc(sn) for sn, slugs in subs if any(s in built for s in slugs))
        _sections += (
            f'<section class="kcard" id="cat-{hub}">'
            f'<h2><span class="ic" style="background:{color}">{icon}</span>'
            f'<a href="category/{hub}/">{esc(label)}</a>'
            f'<span class="cnt">全{total}件</span></h2>'
            + (f'<p class="subs">{sub_names}</p>' if sub_names else "")
            + f'<ul class="pills">{pills}</ul>'
            f'<p class="more"><a href="category/{hub}/">{esc(label)}の一覧を見る →</a></p></section>')
    _search_data = json.dumps([[s, _tool_name(s)] for s in built if not is_noindex(s)], ensure_ascii=False, separators=(",", ":"))
    hub_css = ("<style>"
               ".lead{font-size:1.02rem;margin:.2rem 0 1rem}"
               ".lpbnr{position:relative;overflow:hidden;border-radius:16px;margin:0 0 1.1rem;padding:1.6rem 1.5rem;color:#fff;text-decoration:none;display:block;background:linear-gradient(120deg,#1b2340 0%,#3a2a6b 45%,#b35c12 100%);box-shadow:0 10px 28px rgba(27,35,64,.28)}"
               ".lpbnr:hover{text-decoration:none;color:#fff;filter:brightness(1.06)}"
               ".lpbnr .glow{position:absolute;width:340px;height:340px;border-radius:50%;right:-110px;top:-150px;background:radial-gradient(circle,rgba(243,168,71,.55),rgba(243,168,71,0) 70%)}"
               ".lpbnr .ring{position:absolute;width:220px;height:220px;border-radius:50%;right:70px;bottom:-150px;border:2px solid rgba(255,255,255,.22)}"
               ".lpbnr .bdg{position:relative;display:inline-block;background:#f3a847;color:#3a2403;font-weight:800;font-size:.85rem;padding:.28rem .8rem;border-radius:999px;letter-spacing:.06em}"
               ".lpbnr h2{position:relative;color:#fff;font-size:1.65rem;line-height:1.35;margin:.7rem 0 .45rem;border:0;padding:0}"
               ".lpbnr p{position:relative;color:#f2ecff;margin:0 0 1rem;font-size:1rem;max-width:36em}"
               ".lpbnr .cta{position:relative;display:inline-flex;align-items:center;min-height:50px;background:#fff;color:#8a4a08;font-weight:800;padding:.7rem 1.5rem;border-radius:999px;box-shadow:0 4px 14px rgba(0,0,0,.25)}"
               "@media(max-width:640px){.lpbnr{padding:1.25rem 1.1rem}.lpbnr h2{font-size:1.35rem}}"
               ".tabbar{display:flex;gap:.4rem;overflow-x:auto;padding:.5rem .1rem;margin:0 -.1rem .4rem;"
               "scrollbar-width:none;-webkit-overflow-scrolling:touch}"".tabbar::-webkit-scrollbar{display:none}"
               ".tabbar .tab{flex:0 0 auto;display:inline-flex;align-items:center;gap:.45rem;min-height:48px;"
               "padding:.5rem .9rem;border:1px solid var(--line);border-bottom:3px solid var(--line);"
               "border-radius:8px 8px 0 0;background:#f0f2f2;color:var(--ink);font-weight:600;font-size:.95rem;white-space:nowrap}"
               ".tabbar .tab:hover{background:#e3e6e6;text-decoration:none;color:var(--ink)}"
               ".tabbar .tab.on{background:#fff;border-bottom-color:#f3a847}"
               ".ic{display:inline-flex;align-items:center;justify-content:center;width:1.7rem;height:1.7rem;"
               "border-radius:6px;color:#fff;font-weight:700;font-size:.85rem;flex:0 0 auto}"
               "#hubq{width:100%;padding:.75rem 1rem;border:1px solid #888c8c;border-radius:999px;"
               "font-size:1rem;min-height:48px;box-shadow:inset 0 1px 3px rgba(15,17,17,.08)}"
               "#hubres{list-style:none;padding:0;margin:.6rem 0 0;display:flex;flex-wrap:wrap;gap:.45rem}"
               "#hubres:empty{margin:0}"
               ".kgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:1rem;margin-top:1rem}"
               ".kcard{border:1px solid var(--line);border-radius:10px;padding:1rem 1.05rem;background:#fff;"
               "scroll-margin-top:1rem;display:flex;flex-direction:column}"
               ".kcard h2{display:flex;align-items:center;gap:.5rem;font-size:1.12rem;margin:0 0 .35rem;"
               "padding:0;border:0}"
               ".kcard h2 a{color:var(--ink)}.kcard h2 a:hover{color:#c7511f}"
               ".kcard .cnt{margin-left:auto;color:var(--sub);font-size:.82rem;font-weight:400;white-space:nowrap}"
               ".kcard .subs{color:var(--sub);font-size:.85rem;margin:0 0 .7rem}"
               ".pills{list-style:none;padding:0;margin:0;display:flex;flex-wrap:wrap;gap:.45rem}"
               ".pills a,#hubres a{display:inline-flex;align-items:center;min-height:44px;padding:.45rem .85rem;"
               "border:1px solid #b8d4dc;border-radius:999px;background:#f2f8fa;color:var(--accent-d);"
               "font-size:.93rem;line-height:1.35}"
               ".pills a:hover,#hubres a:hover{background:#e0eef3;text-decoration:none;color:#c7511f;border-color:#f3a847}"
               ".kcard .more{margin:auto 0 0;padding-top:.85rem;font-weight:600}"
               ".recent{list-style:none;padding:0;display:flex;flex-wrap:wrap;gap:.45rem}"
               ".recent a{display:inline-flex;align-items:center;min-height:44px;padding:.45rem .85rem;"
               "border:1px solid var(--line);border-radius:999px;background:#fff;color:var(--ink);font-size:.93rem}"
               ".recent a:hover{border-color:#f3a847;text-decoration:none;color:#c7511f}"
               ".recent .d{color:var(--sub);font-size:.82rem;margin-left:.4rem}"
               "@media(max-width:640px){.kgrid{grid-template-columns:1fr}"
               ".tabbar{margin:0 -.6rem .4rem;padding:.5rem .6rem}.pills a{font-size:.95rem}}"
               "</style>")
    hub_js = ("<script>(function(){var D=" + _search_data + ";"
              "var q=document.getElementById('hubq'),r=document.getElementById('hubres');"
              "q.addEventListener('input',function(){var kw=q.value.trim().toLowerCase();r.innerHTML='';"
              "if(!kw)return;var n=0;"
              "for(var i=0;i<D.length&&n<20;i++){"
              "if(D[i][1].toLowerCase().indexOf(kw)>=0||D[i][0].indexOf(kw)>=0){"
              "var li=document.createElement('li'),a=document.createElement('a');"
              "a.href=D[i][0]+'/';a.textContent=D[i][1];li.appendChild(a);r.appendChild(li);n++;}}"
              "if(!n){var li2=document.createElement('li');li2.textContent='見つかりませんでした。別の言葉でお試しください。';r.appendChild(li2);}});"
              "var tabs=document.querySelectorAll('.tabbar .tab');"
              "if('IntersectionObserver' in window){var ob=new IntersectionObserver(function(es){"
              "es.forEach(function(e){if(e.isIntersecting){tabs.forEach(function(t){"
              "t.classList.toggle('on',t.getAttribute('href')==='#'+e.target.id);});}});},"
              "{rootMargin:'-40% 0px -55% 0px'});"
              "document.querySelectorAll('.kcard').forEach(function(s){ob.observe(s);});}"
              "})();</script>")
    recent = sorted(built, key=lambda s: PAGE_LASTMOD.get(s, ""), reverse=True)[:10]
    recent_html = ('<h2>最近更新したページ</h2><ul class="recent">' + "".join(
        f'<li><a href="{s}/">{esc(_site_name(s))}<span class="d">{esc(PAGE_LASTMOD.get(s, ""))}</span></a></li>'
        for s in recent) + "</ul>")
    body = ("<h1>くらしデータラボ</h1>"
            + hub_css
            + f'<p class="lead">暮らし・仕事・占いまで、全{len(built)}の計算ツールとデータ早見表。'
              '目的のカテゴリを選ぶか、キーワードで検索してください。</p>'
            + '<section><h2>総額で比べて、決められる</h2>'
              '<p>くらしデータラボは、月額や本体価格だけでは比べにくい暮らしの選択を、'
              '初期費用・月額・解約時の費用まで含めた総額と、月あたりの金額、'
              '元が取れるまでの期間（損益分岐）に直して比べるためのサイトです。'
              '引っ越し費用、光回線の解約、スマホ料金のように、条件で結論が変わるものほど、'
              '前提を変えて自分の場合で計算し直せる形にしています。</p>'
              '<h3>数字の扱い方</h3><ul>'
              '<li>計算の前提（期間・単価・含める費用）を各ページに明記します。</li>'
              '<li>公的機関などの公開データは出典と確認時点を示します。出典を確認できない相場や料金は載せません。</li>'
              '<li>結果は目安として表示し、契約や購入の前に公式表示で確認するよう案内します。</li>'
              '<li>広告の掲載有無で計算結果を変えません。広告・PRを含むページにはその旨を表示します。</li></ul>'
              '<h3>まず使うなら（引っ越し→通信）</h3><ol>'
              '<li><a href="/moving-calc/">引っ越しの荷物量を計算する</a>（段ボールと家具を分けて見積もる）</li>'
              '<li><a href="/moving-total-cost/">引っ越しの総額を計算する</a>（業者料金だけでなく初期費用まで含める）</li>'
              '<li><a href="/moving-overlap-rent/">家賃の重なり期間を計算する</a>（退去日と入居日の決め方）</li>'
              '<li><a href="/fiber-internet-cancel-cost/">光回線の解約費用と最適な解約月</a></li>'
              '<li><a href="/smartphone-plan-total-cost/">スマホ料金プランの総額比較</a></li></ol>'
              '<p>運営方針と検算の手順は<a href="/about.html">運営者情報</a>にまとめています。'
              '誤りを見つけた場合は<a href="/contact.html">お問い合わせ</a>からご指摘ください。確認できたものは修正します。</p></section>'
            + ('<a class="lpbnr" href="https://kurashidatalab.com/lp-stepmail/">'
               '<span class="glow"></span><span class="ring"></span>'
               '<span class="bdg">無料で使えます</span>'
               '<h2>LP＋ステップメールをAIが自動生成</h2>'
               '<p>商品情報を入れるだけで、訴求設計からキーヴィジュアル入りのLPモックアップと、'
               '教育として成立するステップメール原稿まで完成します。</p>'
               '<span class="cta">無料で生成してみる →</span></a>')
            + '<input id="hubq" type="search" placeholder="ツール名で検索（例: 割り勘、地震、QR）" aria-label="ツール検索">'
            + '<ul id="hubres" aria-live="polite"></ul>'
            + f'<nav class="tabbar" aria-label="カテゴリ">{_tabs}</nav>'
            + f'<div class="kgrid">{_sections}</div>'
            + recent_html + hub_js)
    hub = page(hub_site, "暮らしのデータと計算ツール集",
               "家電の電気代、住宅ローン、防災備蓄、占いの早見表、AIの料金計算まで。暮らしと仕事で使う計算ツールと公的データを、出典と計算の前提を載せて公開しています。",
               body, "", full_title="暮らしのデータと計算ツール集 | くらしデータラボ")
    hub = hub.replace(f"{BASE}//", f"{BASE}/")
    (DIST / "index.html").write_text(hub, encoding="utf-8")
    from datetime import date as _date
    _today = _date.today().isoformat()
    root_about = page(hub_site, "運営者情報", "くらしデータラボの運営者情報",
        "<h1>運営者情報</h1>"
        "<p>サイト名: くらしデータラボ（kurashidatalab.com）</p>"
        "<p>運営者: くらしデータラボ運営者（個人運営）</p>"
        "<p>開設: 2026年12月</p>"
        '<p>連絡先: <a href="/contact.html">お問い合わせページ</a>からご連絡ください。</p>'
        "<p>所在地: 非公開（個人運営のため公開していません。ご連絡はお問い合わせページからお願いします）</p>"
        "<h2>運営の目的</h2><p>暮らしの調べ物（DIY・防災・旅行・お金・天気など）を、数字と計算ツールで手早く確かめられるようにするために運営しています。出典と計算の前提をページ内に示し、根拠を確認できない数字は載せない方針です。</p>"
        "<h2>ツールの作り方と正確さへの姿勢</h2>"
        "<p>計算ツールは計算の前提をページ内に示し、結果は目安として表示します。公開前に計算例で検算し、表の数値とツールの計算結果が一致することを確認しています。</p>"
        "<p>結果の正確性・完全性は保証しません。重要な判断は各事業者・公的機関の公式情報で確認してください。</p>"
        "<p>誤りのご指摘は、お問い合わせページから受け付けます。確認できたものは速やかに修正します。</p>"
        "<h2>データの出どころ</h2><p>公的機関などが公開するデータは出典つきで掲載します。一般的な公表情報から作った自前の表は、その旨と時点を各ページに示します。自動取得するデータは取得日時をページ内に表示します。</p>"
        "<h2>広告の方針</h2>"
        "<p>本サイトはアフィリエイトプログラム「A8.net」を利用しており、広告・PRを含むページにはその旨を表示します。Google AdSenseによる広告掲載も行います（審査・導入の状況により表示されない場合があります）。</p>"
        "<p>広告の掲載有無は、ページの内容や計算結果の表示に影響させません。</p>"
        "<h2>編集・検算の手順</h2><ol>"
        "<li>題材ごとに、利用者が実際に決める場面（契約・購入・申込みの前）を想定し、必要な入力と結果の形を決めます。</li>"
        "<li>計算式と前提をページ内に書き、初期値のまま計算した例と、前提を変えた例で結果が意図どおり変わるか検算します。</li>"
        "<li>公開データを使う場合は出典・対象期間・取得日時を表示し、異なる出典の数字を混ぜて平均しません。</li>"
        "<li>根拠を確認できない相場・料金・口コミ・利用者数は掲載しません。確認できない値は載せないか、未確認と明記します。</li>"
        "<li>誤りのご指摘を受けた場合は内容を確認し、誤りであれば修正したうえで、必要に応じて注意表示を追加します。</li></ol>"
        "<h2>掲載の基準</h2>"
        "<p>医療・美容・健康食品・投資や借入や保険・法律など、専門家の判断が必要な分野では、個別の意思決定を勧めるページは作りません。一般的な計算や公的データの早見に限ります。</p>"
        "<p>似た題材のページは、計算の前提や対象が異なる場合にのみ分け、同じ内容の言い換えだけのページは増やしません。</p>"
        "<h2>更新の方針</h2><p>データ系ページは定期的に取り直します。自動更新は原則2時間ごとに行い、取得に失敗した場合は前回のデータを表示し続けます。固定の表は、根拠となる情報の改定を確認したときに見直します。中身を直していないページの更新日だけを新しくすることはしません。</p>",
        "about.html")
    root_privacy = page(hub_site, "プライバシーポリシー", "くらしデータラボのプライバシーポリシー",
        "<h1>プライバシーポリシー</h1>"
        "<p>くらしデータラボ（kurashidatalab.com。以下「本サイト」）の運営者（くらしデータラボ運営者）は、利用者の情報を次のとおり取り扱います。</p>"
        "<h2>広告の配信について</h2>"
        "<p>本サイトは、第三者配信事業者であるGoogleのGoogle AdSenseを利用して広告を掲載します。Googleなどの第三者配信事業者は、Cookieを使用して、利用者が本サイトや他のサイトに過去にアクセスした際の情報に基づき広告を配信します。</p>"
        "<p>Googleは広告Cookieを使用することで、利用者が本サイトや他のサイトにアクセスした際の情報に基づいて、Googleやそのパートナーが適切な広告を表示できます。</p>"
        '<p>利用者は、Googleの<a href="https://adssettings.google.com/">広告設定</a>でパーソナライズ広告を無効にできます。第三者配信事業者の広告Cookieは、<a href="https://www.aboutads.info/choices/">www.aboutads.info/choices/</a>でも無効にできます。</p>'
        '<p>詳細は「<a href="https://policies.google.com/technologies/partner-sites">Googleのサービスを使用するサイトやアプリから収集した情報のGoogleによる使用</a>」をご覧ください。</p>'
        "<h2>アクセス解析</h2>"
        "<p>Googleタグマネージャー経由で、Googleアナリティクス4（GA4）を利用しています。Cookieなどにより、閲覧ページ・参照元・スクロール・外部リンクのクリック・サイト内検索・端末とブラウザの種類・おおよその地域を収集します。ポップアップ「おすすめの記事」の表示・閉じる・クリックも記録します。氏名・住所など個人を直接特定する情報は収集しません。ユーザー単位・イベント単位のデータの保持期間は、Googleアナリティクスの既定設定に基づき2か月です（集計済みの標準レポートはこの限りではありません）。"
        '<a href="https://tools.google.com/dlpage/gaoptout">Googleアナリティクス オプトアウトアドオン</a>で収集を拒否できます。</p>'
        "<h2>アフィリエイト</h2>"
        "<p>A8.net（株式会社ファンコミュニケーションズ）などのアフィリエイトプログラムを利用しています。「おすすめの商品・サービス（広告）」「関連サービス（広告）」は広告（PR）で、利用者が購入や申込みをすると運営者に報酬が入ります。成果計測のため、リンクのクリック時と、ページ表示時の計測用画像の読み込み時に、A8.netやリンク先事業者へ情報が送られ、Cookieが使われます。</p>"
        "<h2>外部へ送信される情報</h2><ul>"
        "<li>Google（GTM・GA4）: 全ページ。アクセス解析。IPアドレス、閲覧URL、参照元、端末情報、Cookie ID、操作イベント。</li>"
        "<li>A8.net: A8案件のあるページ。成果計測。IPアドレス、参照元、端末情報、Cookie。</li>"
        "<li>Google AdSense: 広告掲載ページ。広告配信と効果測定。IPアドレス、閲覧URL、端末情報、広告Cookie。</li>"
        ""
        "<li>jsDelivr（予備: unpkg）: 画像拡大ツールのみ。AI部品の配信。IPアドレス、端末情報。画像は送りません。</li>"
        "<li>Cloudflare / Google（DNS over HTTPS）: メール到達率診断のみ。DNS照会のため、入力したドメイン名が送信されます。</li>"
        "</ul>"
        "<h2>入力値の扱い</h2>"
        "<p>計算ツールの入力値は、ブラウザ内で処理され送信されません。メール到達率診断のテスト送信で入力した宛先アドレスは、テストメールの送信処理のためだけに使い、保存しません（送信回数の制限用にIPアドレスのハッシュを一時的に保持します）。サーバーには、アクセスログ（IPアドレスなど）が運営環境の仕様で記録され、過去30日分が保持されます。</p>"
        "<h2>お問い合わせの取扱い</h2>"
        "<p>お問い合わせでいただいた内容は、対応のためにのみ使い、法令に基づく場合を除き第三者に提供しません。保存期間は対応完了後1年以内です。お問い合わせフォームは本サイト内に設置しており、送信内容は本サイトのサーバーを経由して運営者にメールで届きます。</p>"
        "<h2>免責</h2><p>掲載データと計算結果は目安で、正確性・完全性を保証しません。利用による損害に責任を負いません。リンク先の内容は各事業者の責任です。</p>"
        '<h2>お問い合わせ</h2><p><a href="/contact.html">お問い合わせページ</a>をご利用ください。</p>'
        "<p>制定日: 2026-12-22 / 最終改定日: 2026-12-27</p>",
        "privacy.html")
    contact = page(hub_site, "お問い合わせ", "くらしデータラボへのお問い合わせ（ご意見・誤りのご指摘・掲載データに関するご連絡）",
        "<h1>お問い合わせ</h1>"
        "<p>ご意見・誤りのご指摘・掲載データに関するご連絡は、下のフォームからお送りください。</p>"
        "<p>返信が必要な場合は、返信先のメールアドレスをご入力ください。</p>"
        "<p>お返事までに数日かかることがあります。内容によってはお返事できない場合があります。</p>"
        "<p>入力いただいた内容は、お問い合わせへの対応にのみ使い、法令に基づく場合を除き第三者に提供しません。保存期間は対応完了後1年以内です。</p>"
        '<p>フォームは本サイト内に設置しており、送信内容は本サイトのサーバーを経由して運営者にメールで届きます。詳細は<a href="/privacy.html">プライバシーポリシー</a>をご覧ください。</p>'
        "<form method=\"post\" action=\"/contact-submit.php\" style=\"max-width:640px\">"
        "<p><label>お名前（任意）<br><input type=\"text\" name=\"name\" maxlength=\"100\" autocomplete=\"name\" style=\"width:100%;min-height:44px;padding:.5rem\"></label></p>"
        "<p><label>返信先メールアドレス（返信が必要な場合）<br><input type=\"email\" name=\"email\" maxlength=\"200\" autocomplete=\"email\" style=\"width:100%;min-height:44px;padding:.5rem\"></label></p>"
        "<p><label>種別<br><select name=\"kind\" style=\"width:100%;min-height:44px;padding:.5rem\"><option>誤りのご指摘</option><option>掲載データに関するご連絡</option><option>ご意見・ご要望</option><option>その他</option></select></label></p>"
        "<p><label>内容（必須）<br><textarea name=\"message\" required minlength=\"10\" maxlength=\"5000\" rows=\"8\" style=\"width:100%;padding:.5rem\"></textarea></label></p>"
        "<p style=\"position:absolute;left:-9999px\" aria-hidden=\"true\"><label>ウェブサイト<input type=\"text\" name=\"website\" tabindex=\"-1\" autocomplete=\"off\"></label></p>"
        "<input type=\"hidden\" name=\"ts\" id=\"contact-ts\" value=\"\">"
        "<p><button type=\"submit\" style=\"min-height:48px;padding:.6rem 2rem\">送信する</button></p>"
        "<script>document.getElementById('contact-ts').value=Date.now();</script>"
        "</form>",
        "contact.html")
    (DIST / "about.html").write_text(root_about, encoding="utf-8")
    (DIST / "privacy.html").write_text(root_privacy, encoding="utf-8")
    (DIST / "contact.html").write_text(contact, encoding="utf-8")
    from datetime import datetime, timezone, timedelta
    today = datetime.now(timezone(timedelta(hours=9))).date().isoformat()
    # カテゴリページ
    for meta in SEO_HUBS:
        hub_name = meta["hub"]
        html_out = page(hub_site, meta["H1"], meta["description"],
                        category_body(hub_name, built, desc), f"category/{hub_name}/",
                        hub=hub_name, full_title=meta["title"], og_hub=hub_name)
        out_dir = DIST / "category" / hub_name
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(html_out, encoding="utf-8")
    # 404ページ
    not_found_body = ("<h1>ページが見つかりません</h1>"
        "<p>お探しのページは移動したか、存在しない可能性があります。"
        "くらしデータラボのホーム、または下のカテゴリから探してください。</p>"
        '<p><a href="/">くらしデータラボのホームへ</a></p><h2>カテゴリから探す</h2><ul>'
        + "".join(f'<li><a href="/category/{h}/">{esc(HUB_LABELS[h])}</a></li>' for h in TOP_HUBS)
        + "</ul>")
    (DIST / "404.html").write_text(
        page(hub_site, "ページが見つかりません", "お探しのページが見つかりませんでした。カテゴリ一覧から目的のツールを探してください。",
             not_found_body, "404.html", full_title="ページが見つかりません | くらしデータラボ"),
        encoding="utf-8")
    (DIST / ".htaccess").write_text(HTACCESS, encoding="utf-8")
    # og画像（事前生成済みPNGをコピー）
    og_src = ROOT / "og"
    if og_src.exists():
        (DIST / "og").mkdir(exist_ok=True)
        for _f in og_src.glob("*.png"):
            shutil.copy(_f, DIST / "og" / _f.name)
    sitemap_entries = [(f"{BASE}/", today), (f"{BASE}/about.html", today), (f"{BASE}/privacy.html", today), (f"{BASE}/contact.html", today)]
    sitemap_entries += [(f"{BASE}/category/{m['hub']}/", SEO_REVIEW_DATE) for m in SEO_HUBS]
    sitemap_entries += [(f"{BASE}/{slug}/", PAGE_LASTMOD.get(slug, today)) for slug in built if not is_noindex(slug)]
    (DIST / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{u}</loc><lastmod>{lm}</lastmod></url>" for u, lm in sitemap_entries)
        + "</urlset>", encoding="utf-8")
    (DIST / "robots.txt").write_text(
        AI_ROBOTS
        + f"Sitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    llms_lines = ["# くらしデータラボ", "",
                  "> 暮らしの調べ物に使う、データと計算ツールのサイト集です。各サイトは公開データの一覧・検索・計算機能で構成され、定期的に自動更新されます。広告・PRを含みます。", ""]
    _seen = set()
    for _cat, _subs in CATEGORIES:
        _cat_lines = []
        for _sub, _slugs in _subs:
            _items = [f"- [{desc[sl][0]}]({BASE}/{sl}/): {desc[sl][1]}" for sl in _slugs if sl in built and not is_noindex(sl)]
            if _items:
                _cat_lines += [f"### {_sub}", ""] + _items + [""]
                _seen.update(sl for sl in _slugs if sl in built and not is_noindex(sl))
        if _cat_lines:
            llms_lines += [f"## {_cat}", ""] + _cat_lines
    _rest = [sl for sl in built if sl not in _seen and not is_noindex(sl)]
    if _rest:
        llms_lines += ["## その他", ""] + [f"- [{desc[sl][0]}]({BASE}/{sl}/): {desc[sl][1]}" for sl in _rest] + [""]
    (DIST / "llms.txt").write_text("\n".join(llms_lines) + "\n", encoding="utf-8")
    import shutil as _sh
    # url-mock-tool.zip is not published (safety A-1)
    _fd = Path(__file__).parent / "fortune-data"
    if _fd.exists():
        _out = DIST / "fortune-data"
        _out.mkdir(parents=True, exist_ok=True)
        for _f in _fd.glob("*.json"):
            _sh.copy(_f, _out / _f.name)
    print("built hub index.html")

    # ---- admin dashboard (noindex, excluded from sitemap) ----
    freshness = {}
    for name in [fp.stem for fp in DATA.glob("*.json")]:
        fp = DATA / f"{name}.json"
        if fp.exists():
            try:
                freshness[name] = json.loads(fp.read_text(encoding="utf-8")).get("fetched_at", "")
            except Exception:
                freshness[name] = "取得できませんでした"
    ga = "https://analytics.google.com/analytics/web/#/a421632453p571107326/reports/intelligenthome"
    sc = "https://search.google.com/search-console/performance/search-analytics?resource_id=sc-domain%3Akurashidatalab.com"
    def ga_page(slug):
        import urllib.parse as _up
        filt = json.dumps([{"type": 1, "fieldName": "pagePath", "evaluationType": 4,
                            "expressionList": [f"/{slug}/"], "complement": False,
                            "isCaseSensitive": True, "expression": ""}], ensure_ascii=False)
        params = "%26".join([
            "_u..nav%3Dmaui",
            "_r.explorerCard..dimensions%3D" + _up.quote('["pagePath"]', safe=""),
            "_r.explorerCard..seldim%3D" + _up.quote('["pagePath"]', safe=""),
            "_r.explorerCard..metrics%3D" + _up.quote('["screenPageViews","activeUsers","sessions"]', safe=""),
            "_r.explorerCard..selmet%3D" + _up.quote('["screenPageViews","activeUsers","sessions"]', safe=""),
            "_r..dataFilters%3D" + _up.quote(filt, safe=""),
            "_r..title%3D" + _up.quote(f"PV: /{slug}/", safe=""),
        ])
        return ("https://analytics.google.com/analytics/web/#/a421632453p571107326"
                f"/assetlibrary/explorer/new?params={params}&r=new-report")
    def sc_page(slug):
        import urllib.parse as _up
        return ("https://search.google.com/search-console/performance/search-analytics"
                "?resource_id=sc-domain%3Akurashidatalab.com&page=" +
                _up.quote(f"!{BASE}/{slug}/", safe=""))
    aff_count = sum(1 for slug in built if AFFILIATE.get(slug))
    auto_count = sum(1 for slug in built if slug in freshness)
    def card(slug):
        aff = AFFILIATE.get(slug, [])
        aff_badge = (f'<span class="badge aff">広告 {len(aff)}件</span>' if aff
                     else '<span class="badge noaff">広告なし</span>')
        aff_list = ("".join(f'<li>{esc(a[0])}</li>' for a in aff) if aff else "<li>未設置</li>")
        kind = "自動更新" if slug in freshness else "計算・固定"
        return (f'<article class="site" data-name="{esc(desc[slug][0])}" data-slug="{slug}" '
                f'data-aff="{"1" if aff else "0"}" data-kind="{kind}">'
                f'<div class="site-head"><span class="dot" data-dot="{slug}"></span>'
                f'<a class="site-name" href="../{slug}/">{esc(desc[slug][0])}</a>'
                f'<span class="badge" data-health="{slug}">確認中</span></div>'
                f'<p class="slug">/{slug}/ ・ {kind}</p>'
                f'<p class="fresh" data-fresh="{esc(freshness.get(slug, ""))}">{esc(freshness.get(slug, "計算・生成（データ取得なし）"))}</p>'
                f'<div class="affrow">{aff_badge}<ul class="afflist">{aff_list}</ul></div>'
                f'<div class="site-links"><a href="{ga_page(slug)}" target="_blank" rel="noopener">GA4（このページ）</a>'
                f'<a href="{sc_page(slug)}" target="_blank" rel="noopener">Search Console（このページ）</a>'
                f'<a href="../{slug}/" target="_blank" rel="noopener">サイトを開く</a>'
                f'<a href="../sitemap.xml" target="_blank" rel="noopener">sitemap</a>'
                f'<a href="../{slug}/llms.txt" target="_blank" rel="noopener">llms.txt</a></div></article>')
    site_cards = "".join(card(slug) for slug in built)
    admin_css = """
*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,'Segoe UI',sans-serif;background:#0b1220;color:#e6edf7}
a{color:#7cc4ff;text-decoration:none}a:hover{text-decoration:underline}
.layout{display:grid;grid-template-columns:220px 1fr;min-height:100vh}
aside{background:#0e1628;border-right:1px solid #1e2b45;padding:1.2rem 1rem;position:sticky;top:0;height:100vh}
.logo{font-weight:800;font-size:1.05rem;letter-spacing:.02em}.logo span{color:#38bdf8}
.sub{color:#8aa0bd;font-size:.8rem;margin:.3rem 0 1.4rem}
nav a{display:block;padding:.55rem .7rem;border-radius:.5rem;color:#c7d5ea;margin-bottom:.25rem}
nav a:hover{background:#16233c;text-decoration:none}nav a.active{background:#1d3a5f;color:#fff}
main{padding:1.6rem;max-width:1200px;width:100%;margin:0 auto}
h1{font-size:1.5rem;margin:0}h2{font-size:1.05rem;margin:2rem 0 .8rem;color:#c7d5ea}
.lead{color:#8aa0bd;margin:.4rem 0 0;font-size:.92rem}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:1rem;margin-top:1.4rem}
.kpi{background:linear-gradient(160deg,#13203a,#0e1830);border:1px solid #22355a;border-radius:1rem;padding:1rem 1.1rem}
.kpi .label{color:#8aa0bd;font-size:.8rem}.kpi .value{font-size:1.9rem;font-weight:800;margin-top:.2rem}
.kpi .note{color:#8aa0bd;font-size:.8rem;margin-top:.2rem}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:1rem}
.site{background:#101c33;border:1px solid #22355a;border-radius:1rem;padding:1rem}
.site-head{display:flex;align-items:center;gap:.5rem}
.dot{width:10px;height:10px;border-radius:50%;background:#64748b;flex:none}
.dot.ok{background:#34d399;box-shadow:0 0 8px #34d39988}.dot.ng{background:#f87171;box-shadow:0 0 8px #f8717188}
.site-name{font-weight:700;color:#e6edf7;flex:1}
.badge{font-size:.72rem;background:#1d3a5f;color:#bae6fd;padding:.15rem .5rem;border-radius:999px;white-space:nowrap}
.slug{color:#94a3b8;font-size:.8rem;margin:.4rem 0 0;font-family:ui-monospace,monospace}
.fresh{color:#8aa0bd;font-size:.82rem;margin:.3rem 0 0;word-break:break-all}
.site-links{display:flex;gap:.9rem;margin-top:.7rem;font-size:.85rem;flex-wrap:wrap}
.badge.aff{background:#064e3b;color:#6ee7b7}.badge.noaff{background:#5b1a1a;color:#fca5a5}
.affrow{margin-top:.6rem}.afflist{list-style:none;margin:.4rem 0 0;padding:0;color:#8aa0bd;font-size:.82rem}
.afflist li::before{content:"・"}
.fresh.stale{color:#fca5a5;font-weight:700}
.toolbar{display:flex;gap:.6rem;flex-wrap:wrap;margin:1rem 0}
.toolbar input,.toolbar select{background:#101c33;color:#e6edf7;border:1px solid #22355a;border-radius:.6rem;padding:.55rem .8rem;font-size:.9rem;min-height:44px}
.toolbar button{background:#16233c;color:#e6edf7;border:1px solid #22355a;border-radius:.6rem;padding:.55rem .9rem;cursor:pointer;min-height:44px}
.toolbar button.active{background:#1d3a5f}
.panel{background:#101c33;border:1px solid #22355a;border-radius:1rem;padding:1rem;overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:.9rem}
th,td{padding:.55rem .6rem;text-align:left;border-bottom:1px solid #1e2b45}
th{color:#8aa0bd;font-weight:600}
.pill{font-size:.75rem;padding:.15rem .55rem;border-radius:999px;background:#1d3a5f;color:#bae6fd}
.pill.ok{background:#064e3b;color:#6ee7b7}.pill.ng{background:#5b1a1a;color:#fca5a5}.pill.run{background:#4a3a08;color:#fcd34d}
ul.issues{list-style:none;margin:0;padding:0}ul.issues li{padding:.5rem 0;border-bottom:1px solid #1e2b45}
.links{display:flex;gap:1rem;flex-wrap:wrap;margin-top:1rem}
.links a{background:#16233c;border:1px solid #22355a;padding:.6rem 1rem;border-radius:.7rem;color:#e6edf7}
footer{color:#94a3b8;font-size:.8rem;margin-top:2.5rem}
@media(max-width:760px){.layout{grid-template-columns:1fr}aside{position:static;height:auto}nav{display:flex;flex-wrap:wrap;gap:.4rem}}
"""
    admin_js = """
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const safeUrl=u=>/^https:\/\/github\.com\//.test(u||'')?u:'#';
const $=s=>document.querySelector(s);
let okCount=0,checked=0;const total=document.querySelectorAll('[data-health]').length;
document.querySelectorAll('[data-health]').forEach(async el=>{
 const slug=el.dataset.health,dot=document.querySelector('[data-dot="'+slug+'"]');
 try{const r=await fetch('../'+slug+'/',{method:'HEAD'});
  el.textContent=r.ok?'公開中':'エラー '+r.status;dot.className='dot '+(r.ok?'ok':'ng');if(r.ok)okCount++;}
 catch(e){el.textContent='取得不可';dot.className='dot ng';}
 checked++;$('#kpi-live').textContent=okCount+' / '+total;
 if(checked===total)$('#kpi-live-note').textContent=okCount===total?'全サイト正常':'要確認のサイトがあります';});
fetch('https://api.github.com/repos/s-sakurai-gif/kurashi-data-lab/actions/runs?per_page=10')
 .then(r=>r.json()).then(d=>{const runs=d.workflow_runs||[];
  $('#runs').innerHTML=runs.map(r=>{const c=r.conclusion||r.status;
   const cls=c==='success'?'ok':(c==='failure'?'ng':'run');
   return '<tr><td><a href="'+safeUrl(r.html_url)+'" target="_blank" rel="noopener">#'+r.run_number+'</a></td>'
   +'<td>'+esc(r.name)+'</td><td><span class="pill '+cls+'">'+c+'</span></td>'
   +'<td>'+new Date(r.created_at).toLocaleString('ja-JP')+'</td></tr>';}).join('')
   ||'<tr><td colspan="4">取得できませんでした</td></tr>';
  const last=runs[0];if(last){$('#kpi-run').textContent='#'+last.run_number+' '+(last.conclusion||last.status);
   $('#kpi-run-note').textContent=new Date(last.created_at).toLocaleString('ja-JP');}})
 .catch(()=>{$('#runs').innerHTML='<tr><td colspan="4">取得できませんでした</td></tr>';});
fetch('https://api.github.com/repos/s-sakurai-gif/kurashi-data-lab/issues?state=open&per_page=20')
 .then(r=>r.json()).then(d=>{const items=Array.isArray(d)?d.filter(i=>!i.pull_request):[];
  $('#kpi-issues').textContent=items.length;
  $('#issues').innerHTML=items.length?items.map(i=>'<li><a href="'+safeUrl(i.html_url)+'" target="_blank" rel="noopener">#'+esc(i.number)+' '+esc(i.title)+'</a> <span class="fresh">'+new Date(i.created_at).toLocaleString('ja-JP')+'</span></li>').join('')
   :'<li>未解決のIssueはありません</li>';})
 .catch(()=>{$('#issues').innerHTML='<li>取得できませんでした</li>';});
$('#updated').textContent=new Date().toLocaleString('ja-JP');
// data staleness: warn if fetched_at older than 48h
let stale=0;document.querySelectorAll('[data-fresh]').forEach(el=>{const v=el.dataset.fresh;
 if(!v)return;const t=Date.parse(v);if(!isNaN(t)&&Date.now()-t>48*3600*1000){el.classList.add('stale');el.textContent+='（48時間以上前）';stale++;}});
$('#kpi-stale').textContent=stale;
// filter / search
const q=$('#q'),grid=$('#grid');let mode='all';
function applyFilter(){const kw=q.value.trim().toLowerCase();let shown=0;
 grid.querySelectorAll('.site').forEach(c=>{const hit=(!kw||c.dataset.name.toLowerCase().includes(kw)||c.dataset.slug.includes(kw))
  &&(mode==='all'||(mode==='aff'&&c.dataset.aff==='1')||(mode==='noaff'&&c.dataset.aff==='0')
     ||(mode==='auto'&&c.dataset.kind==='自動更新')||(mode==='calc'&&c.dataset.kind!=='自動更新'));
  c.style.display=hit?'':'none';if(hit)shown++;});
 $('#shown').textContent=shown;}
q.addEventListener('input',applyFilter);
document.querySelectorAll('[data-mode]').forEach(b=>b.addEventListener('click',()=>{
 document.querySelectorAll('[data-mode]').forEach(x=>x.classList.remove('active'));
 b.classList.add('active');mode=b.dataset.mode;applyFilter();}));
"""
    gtm_head = (f"<script>(function(w,d,s,l,i){{w[l]=w[l]||[];w[l].push({{'gtm.start':"
                f"new Date().getTime(),event:'gtm.js'}});var f=d.getElementsByTagName(s)[0],"
                f"j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src="
                f"'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);"
                f"}})(window,document,'script','dataLayer','{GTM_ID}');</script>") if GTM_ID else ""
    admin_html = f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">{gtm_head}
<meta name="robots" content="noindex,nofollow">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>管理ダッシュボード | くらしデータラボ</title>
<style>{admin_css}</style></head><body>
<div class="layout">
<aside><div class="logo">くらし<span>データ</span>ラボ</div><p class="sub">Admin Console</p>
<nav><a class="active" href="./">ダッシュボード</a><a href="lp-stepmail/">LP＋ステップメール生成</a><a href="lp-review/">LP評価・PDCA</a><a href="video-review/">動画評価・PDCA</a><a href="../">サイトトップ</a>
<a href="{ga}" target="_blank" rel="noopener">GA4</a>
<a href="{sc}" target="_blank" rel="noopener">Search Console</a>
<a href="https://github.com/s-sakurai-gif/kurashi-data-lab/actions" target="_blank" rel="noopener">GitHub Actions</a>
<a href="https://github.com/s-sakurai-gif/kurashi-data-lab/issues" target="_blank" rel="noopener">GitHub Issues</a>
<a href="https://dash.cloudflare.com/" target="_blank" rel="noopener">Cloudflare</a>
<a href="https://media-console.a8.net/" target="_blank" rel="noopener">A8.net</a>
<a href="https://af.moshimo.com/af/shop/index" target="_blank" rel="noopener">もしも</a></nav></aside>
<main>
<h1>ダッシュボード</h1>
<p class="lead">全{len(built)}サイトの公開状態・データ鮮度・自動更新エラーを一画面で確認します。アクセス集計はGA4 / Search Console、エラー管理はGitHub ActionsとIssueです。最終表示: <span id="updated">-</span></p>
<section class="kpis">
<div class="kpi"><div class="label">公開中サイト</div><div class="value" id="kpi-live">- / {len(built)}</div><div class="note" id="kpi-live-note">確認中</div></div>
<div class="kpi"><div class="label">未解決Issue</div><div class="value" id="kpi-issues">-</div><div class="note">データ取得失敗の通知</div></div>
<div class="kpi"><div class="label">直近の自動更新</div><div class="value" id="kpi-run" style="font-size:1.25rem;padding-top:.45rem">-</div><div class="note" id="kpi-run-note">GitHub Actions</div></div>
<div class="kpi"><div class="label">広告リンク設置</div><div class="value">{aff_count} / {len(built)}</div><div class="note">未設置 {len(built)-aff_count}サイト</div></div>
<div class="kpi"><div class="label">自動更新サイト</div><div class="value">{auto_count}</div><div class="note">データ鮮度48時間超: <span id="kpi-stale">-</span>件</div></div>
<div class="kpi"><div class="label">計測</div><div class="value" style="font-size:1.25rem;padding-top:.45rem">GA4 / GTM</div><div class="note">G-QVF51NFFB2 / GTM-TQ5J6KHQ</div></div>
</section>
<h2>サイト一覧（<span id="shown">{len(built)}</span> / {len(built)}）</h2>
<div class="toolbar"><input id="q" type="search" placeholder="サイト名・slugで検索" aria-label="検索">
<button data-mode="all" class="active">すべて</button><button data-mode="aff">広告あり</button>
<button data-mode="noaff">広告なし</button><button data-mode="auto">自動更新</button><button data-mode="calc">計算・固定</button></div>
<section class="grid" id="grid">{site_cards}</section>
</div>
<h2>自動更新の実行履歴（GitHub Actions 直近10件）</h2>
<div class="panel"><table><thead><tr><th>実行</th><th>ワークフロー</th><th>結果</th><th>日時</th></tr></thead>
<tbody id="runs"><tr><td colspan="4">取得中</td></tr></tbody></table></div>
<h2>未解決のエラーIssue</h2>
<div class="panel"><ul class="issues" id="issues"><li>取得中</li></ul></div>
<footer>このページは検索エンジンに登録されません（noindex）。広告・PRを含みます（管理用ページ）。</footer>
</main></div>
<script>{admin_js}</script>
</body></html>"""
    (DIST / "admin").mkdir(exist_ok=True)
    (DIST / "admin" / "index.html").write_text(admin_html, encoding="utf-8")
    print("built admin/index.html")
    (DIST / "admin" / "lp-stepmail").mkdir(parents=True, exist_ok=True)
    (DIST / "admin" / "lp-stepmail" / "index.html").write_text(sites_lpstep.HTML, encoding="utf-8")
    print("built admin/lp-stepmail/index.html")
    _deny = "<IfModule mod_authz_core.c>\n  Require all denied\n</IfModule>\n<IfModule !mod_authz_core.c>\n  Order allow,deny\n  Deny from all\n</IfModule>\n"
    _basic = ("AuthType Basic\nAuthName \"kurashidatalab admin\"\n"
              "AuthUserFile /home/xs623186/kurashidatalab.com/public_html/admin/.htpasswd\n"
              "Require valid-user\n"
              "<FilesMatch \"^\\.ht\">\n" + _deny + "</FilesMatch>\n")
    (DIST / "admin" / ".htaccess").write_text(_basic, encoding="utf-8")
    # .htpasswd is NOT generated here: the hash must not live in the public repo.
    # The server-side admin/.htpasswd is preserved by the deploy rsync exclude;
    # remove any stale copy from dist so Actions cannot recommit it.
    (DIST / "admin" / ".htpasswd").unlink(missing_ok=True)
    _um = DIST / "url-mock"
    if "url-mock" not in HIDDEN_SLUGS and _um.exists():
        (_um / ".htaccess").write_text('<FilesMatch "(?i)\\.(php[0-9]?|phtml|phar|inc|zip)$">\n' + _deny + '</FilesMatch>\n', encoding="utf-8")
        (_um / "data").mkdir(exist_ok=True)
        (_um / "data" / ".htaccess").write_text(_deny, encoding="utf-8")
    (DIST / "contact-submit.php").write_text(CONTACT_PHP, encoding="utf-8")
    (DIST / "mail-test-send.php").write_text(MAIL_TEST_PHP, encoding="utf-8")
    (DIST / "lp-fetch.php").write_text(LP_FETCH_PHP, encoding="utf-8")
    (DIST / "lp-job.php").write_text(sites_lpstep.JOB_PHP, encoding="utf-8")
    (DIST / "lp-auth.php").write_text(sites_lpstep.AUTH_PHP, encoding="utf-8")
    (DIST / "lp-stepmail").mkdir(parents=True, exist_ok=True)
    (DIST / "lp-stepmail" / "index.html").write_text(sites_lpstep.MEMBER_HTML, encoding="utf-8")
    print("built lp-auth.php + lp-stepmail/index.html (member)")
    (DIST / "lp-banner.php").write_text(sites_lpstep.BANNER_PHP, encoding="utf-8")
    (DIST / "admin" / "lp-stepmail" / "lp-assets.css").write_text(sites_lpstep.LP_ASSETS_CSS, encoding="utf-8")
    (DIST / "admin" / "lp-review").mkdir(parents=True, exist_ok=True)
    (DIST / "admin" / "lp-review" / "index.php").write_text(sites_lpreview.REVIEW_PHP, encoding="utf-8")
    _kn = Path(__file__).parent / "lp_industry_knowledge.json"
    if _kn.exists():
        (DIST / "admin" / "lp-review" / "knowledge.json").write_text(_kn.read_text(encoding="utf-8"), encoding="utf-8")
    print("built admin/lp-review/index.php")
    _vr = Path(__file__).parent / "video_review"
    if _vr.exists():
        (DIST / "admin" / "video-review").mkdir(parents=True, exist_ok=True)
        for _f in ("index.php", "videos.json"):
            if (_vr / _f).exists():
                (DIST / "admin" / "video-review" / _f).write_text((_vr / _f).read_text(encoding="utf-8"), encoding="utf-8")
        print("built admin/video-review (videos/ excluded from rsync delete)")
    (DIST / "ads.txt").write_text("google.com, pub-2861904565838264, DIRECT, f08c47fec0942fa0\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
