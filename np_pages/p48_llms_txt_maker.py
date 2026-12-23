"""No.48 llms.txt・robots.txt・sitemap.xml を作る（/llms-txt-maker/）。

生成は np_data/p48/core.js、画面は app.js、クローラー一覧は crawlers.json。
入力は端末内だけで処理する。
"""
import html
import json
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "np_data" / "p48"
SLUG = "llms-txt-maker"
NAME = "llms.txt・robots.txt・sitemap.xml を作って書き出す"
TITLE = "llms.txt・robots.txt・sitemap.xml 作成ツール | くらしデータラボ"
DESC = ("サイト名・URL・説明とページ一覧を入れると、llms.txt・robots.txt・sitemap.xml の3ファイルを"
        "まとめて生成します。AI向けクローラーへの方針も選べます。入力は端末内だけで処理します。")
HUB = "work-site"
BASE = "https://kurashidatalab.com"
OBTAINED = "2026-12-24"
SOURCES = [
    ("OpenAI のボット一覧（OAI-SearchBot・GPTBot・ChatGPT-User）",
     "https://developers.openai.com/api/docs/bots"),
    ("Anthropic のクローラー説明（ClaudeBot・Claude-User・Claude-SearchBot）",
     "https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler"),
    ("Perplexity のボット一覧（PerplexityBot・Perplexity-User）",
     "https://docs.perplexity.ai/guides/bots"),
    ("Google の一般的なクローラー（Google-Extended を含む）",
     "https://developers.google.com/search/docs/crawling-indexing/google-common-crawlers"),
    ("llms.txt の提案仕様（llmstxt.org）", "https://llmstxt.org/"),
    ("robots.txt の仕様 RFC 9309", "https://www.rfc-editor.org/rfc/rfc9309"),
    ("sitemap の仕様（sitemaps.org）", "https://www.sitemaps.org/protocol.html"),
]

LINKS = [
    ("sitemap-diagram", "サイトマップ図", "ページ構成を図で整理"),
    ("title-description-checker", "タイトル・説明文チェッカー", "検索結果での見え方を確認"),
    ("faq-maker", "FAQ構造化データ作成", "よくある質問のマークアップを作成"),
    ("utm-link-builder", "UTMパラメータ作成", "計測用リンクを作成"),
]

FAQ = [
    ("llms.txt を置くとAIに読んでもらえますか？",
     "確認されていません。llms.txt は提案中の仕様で、主要なAIサービスが読み取ると公に確認されているわけではありません。"
     "置くこと自体は簡単ですが、検索や引用への影響は約束できません。"),
    ("robots.txt で拒否すれば、AIの学習に使われなくなりますか？",
     "robots.txt は「お願い」で、強制力はありません。公式ドキュメントで対応を表明している事業者はありますが、"
     "利用者の依頼でページを読むタイプ（ChatGPT-User など）は、robots.txt が適用されない場合があると公式に説明されています。"),
    ("ファイルはどこに置きますか？",
     "3ファイルとも、サイトのルート（ドメインの直下）に置きます。例えば https://example.com/llms.txt のような場所です。"
     "サブディレクトリに置いても、通常は読み取られません。"),
    ("検索用と学習用のクローラーは何が違いますか？",
     "検索用は検索結果や回答の引用に使う索引を作るため、学習用はモデルの学習データ収集のため、"
     "利用者依頼型は利用者が頼んだページをその場で読むためのものです。事業者ごとに名前が分かれているので、方針を分けて選べます。"),
    ("ページ一覧は全ページを書く必要がありますか？",
     "いいえ。代表的なページだけでも構いません。sitemap.xml には、検索エンジンに知らせたいページを載せます。"
     "最大500行まで入力でき、別ホストのURLや重複は自動で除きます。"),
]

CSS = r"""
.lm-field{margin:.6rem 0}
.lm-field label{display:block;font-weight:600;margin:.1rem 0}
.lm-field input,.lm-field textarea{width:100%;min-height:44px}
.lm-err{color:#b12704;font-weight:700;font-size:.92rem;margin:.15rem 0 0}
.lm-err:empty{display:none}
.lm-badge{background:#eef6ee;border:1px solid #9db89d;border-radius:999px;padding:.05rem .5rem;font-size:.85rem}
.lm-policy label{display:block;margin:.3rem 0}
.lm-btns{display:flex;flex-wrap:wrap;gap:.6rem;margin:.8rem 0}
.lm-btns button{min-height:44px}
.lm-tabs{display:flex;flex-wrap:wrap;gap:.4rem;margin:.8rem 0}
.lm-tabs button{min-height:44px}
.lm-tabs button[aria-selected=true]{font-weight:700;text-decoration:underline}
.lm-out{width:100%;min-height:14rem;font-family:monospace}
.lm-note{color:var(--sub);font-size:.92rem}
#lm-alert{color:#b12704;font-weight:700}
#lm-alert:empty{display:none}
"""


def _e(x):
    return html.escape(str(x), quote=True)


def _policy_fieldset(group, title, desc, default):
    opts = []
    for value, label in [("allow", "許可する"), ("deny", "拒否する"), ("none", "書かない")]:
        checked = " checked" if value == default else ""
        opts.append(f'<label><input type="radio" name="lm-policy-{group}" value="{value}"{checked}> {label}</label>')
    return (f'<fieldset class="lm-policy"><legend>{title}</legend>'
            f'<p class="lm-note">{desc}</p><ul id="lm-crawlers-{group}"></ul>'
            + "".join(opts) + "</fieldset>")


def register(ctx):
    def build(site):
        faq_html = "".join(f"<h3>{_e(q)}</h3><p>{_e(a)}</p>" for q, a in FAQ)
        faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
        webapp = {"@type": "WebApplication", "name": NAME, "url": f"{BASE}/{SLUG}/",
                  "applicationCategory": "DeveloperApplication",
                  "operatingSystem": "Any (web browser)", "inLanguage": "ja",
                  "description": DESC, "browserRequirements": "JavaScript が必要",
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"}}
        links = "".join(
            f'<li><a href="/{s}/"><strong>{_e(n)}</strong><span>{_e(d)}</span></a></li>'
            for s, n, d in LINKS)
        sources = "".join(
            f'<li><a href="{u}" rel="noopener" target="_blank">{_e(t)}</a></li>'
            for t, u in SOURCES)
        panels = ""
        for key, fname in [("llms", "llms.txt"), ("robots", "robots.txt"),
                           ("sitemap", "sitemap.xml")]:
            hidden = "" if key == "llms" else " hidden"
            panels += f"""<div id="lm-panel-{key}"{hidden}>
<p id="lm-place-{key}" class="lm-note"></p>
<label for="lm-out-{key}">{fname} の中身</label>
<textarea id="lm-out-{key}" class="lm-out" readonly></textarea>
<div class="lm-btns">
<button type="button" data-copy="{key}">コピー</button>
<button type="button" data-download="{key}">{fname} をダウンロード</button>
</div></div>"""
        body = f"""<h1>llms.txt・robots.txt・sitemap.xml を作って書き出す</h1>
<p>サイト名・URL・説明とページ一覧を入れると、サイトのルートに置く3つのファイルをまとめて生成します。llms.txt はAI向けにサイトの概要と主要ページを伝える提案仕様のファイル、robots.txt はクローラーへのお願いを書くファイル、sitemap.xml はページ一覧を検索エンジンに知らせるファイルです。入力はこの端末のブラウザの中だけで処理します。</p>
<p><strong>llms.txt の効果は確認されていません。</strong>提案中の仕様であり、主要なAIサービスが読み取ると公に確認されているわけではありません。robots.txt も「お願い」で、従うかどうかは相手次第です。この前提で使ってください。</p>
<style>{CSS}</style>
<p id="lm-alert" role="alert"></p>
<ul id="lm-warnings"></ul>
<div class="lm-field"><label for="lm-name">サイト名（必須・80字まで）</label>
<input id="lm-name" type="text" maxlength="120"><p class="lm-err" id="lm-err-siteName"></p></div>
<div class="lm-field"><label for="lm-url">サイトのURL（必須）</label>
<input id="lm-url" type="url" placeholder="https://example.com"><p class="lm-err" id="lm-err-siteUrl"></p></div>
<div class="lm-field"><label for="lm-desc">サイトの説明（必須・300字まで）</label>
<textarea id="lm-desc"></textarea><p class="lm-err" id="lm-err-siteDesc"></p></div>
<div class="lm-field"><label for="lm-detail">補足（任意・1000字まで。llms.txt にそのまま入ります）</label>
<textarea id="lm-detail"></textarea><p class="lm-err" id="lm-err-siteDetail"></p></div>
<div class="lm-field"><label for="lm-pages">ページ一覧（1行に「名前 | URL | 説明 | セクション名」。説明とセクション名は省略できます。最大500行）</label>
<textarea id="lm-pages" placeholder="トップ | https://example.com/ | サイトの紹介"></textarea></div>
<div class="lm-field"><label for="lm-block">robots.txt で全クローラーに拒否するパス（1行に1つ。例: /admin/）</label>
<textarea id="lm-block"></textarea><p class="lm-err" id="lm-err-blockPaths"></p></div>
<h2>AI向けクローラーへの方針</h2>
<p>事業者の公式ドキュメントで確認できた名前だけを載せています（確認日 {OBTAINED}）。「書かない」を選ぶと、そのグループは robots.txt に出ません。</p>
{_policy_fieldset("search", "検索・引用のための索引", "検索結果や回答の引用に使う索引を作るクローラーです。", "allow")}
{_policy_fieldset("training", "学習データの収集", "モデルの学習に使うデータを集めるクローラーです。", "deny")}
{_policy_fieldset("user", "利用者の依頼でページを読むもの", "利用者が頼んだページをその場で読むものです。robots.txt が適用されない、または通常無視する場合があると公式に説明されています。", "allow")}
<fieldset class="lm-policy"><legend>追加のクローラー名</legend>
<div class="lm-field"><label for="lm-custom">名前（1行に1つ。半角英数・ハイフン・アンダースコア。最大20件）</label>
<textarea id="lm-custom"></textarea><p class="lm-err" id="lm-err-customAgents"></p></div>
<label><input type="radio" name="lm-policy-custom" value="allow"> 許可する</label>
<label><input type="radio" name="lm-policy-custom" value="deny" checked> 拒否する</label>
<label><input type="radio" name="lm-policy-custom" value="none"> 書かない</label>
</fieldset>
<div class="lm-field">
<label><input type="checkbox" id="lm-sitemap-line" checked> robots.txt の最後に Sitemap: の行を入れる</label>
<label><input type="checkbox" id="lm-lastmod"> sitemap.xml に最終更新日（lastmod）を入れる（正確な日付のときだけ）</label>
<label for="lm-lastmod-date">最終更新日</label>
<input id="lm-lastmod-date" type="date"><p class="lm-err" id="lm-err-lastmodDate"></p>
</div>
<div class="lm-btns">
<button type="button" id="lm-make">3ファイルを作る</button>
<button type="button" id="lm-sample">サンプルを入れる</button>
</div>
<div id="r" hidden>
<div class="lm-tabs" role="tablist">
<button type="button" data-tab="llms" aria-selected="true">llms.txt</button>
<button type="button" data-tab="robots" aria-selected="false">robots.txt</button>
<button type="button" data-tab="sitemap" aria-selected="false">sitemap.xml</button>
</div>
{panels}
</div>
<h2>使い方</h2>
<p>サイト名・URL・説明を入れて「3ファイルを作る」を押すと、下に3つのタブで結果が出ます。各タブでコピーするか、ファイルとしてダウンロードして、サイトのルートに置いてください。ページ一覧は「名前 | URL | 説明 | セクション名」の形式で、説明とセクション名は省略できます。URLは「/products/」のような相対パスでも書けます。別ホストのURL、重複したURLは自動で除き、除いた件数は警告として表示します。日本語のパスはパーセントエンコードして出力します。</p>
<h2>生成の規則と前提</h2>
<p>llms.txt は提案仕様の形に沿って、先頭に「# サイト名」、次に「&gt; 説明」、補足、セクションごとの見出しとリンク一覧の順で書きます。robots.txt は、先頭に全クローラー向けのグループ（拒否パスと「Allow: /」）を置き、方針を選んだグループごとに許可または拒否を書きます。robots.txt のグループは引き継がれないため、許可するグループにも拒否パスを繰り返します。拒否するグループは「Disallow: /」だけです。sitemap.xml は sitemaps.org の形式で、ページ一覧が空ならトップページ1件だけを入れます。最終更新日は、正確な日付が分かるときだけ入れてください。</p>
<h2>具体例</h2>
<h3>例1: 小さなお店のサイト</h3>
<p>「サンプルを入れる」を押すと、サイト名「サンプル商店」、URL「https://example.com」、ページ2件の例が入ります。llms.txt は見出しと概要、ページ一覧の順になり、robots.txt は検索用を許可・学習用を拒否する形、sitemap.xml は2件のURL一覧になります。</p>
<h3>例2: 管理画面を隠したい場合</h3>
<p>拒否パスに「/admin/」と入れると、全クローラー向けのグループと、許可するグループの両方に「Disallow: /admin/」が入ります。ただし robots.txt は公開ファイルなので、パスの存在自体は見えてしまいます。秘密の場所を守る手段には使えません。</p>
<h2>よくある質問</h2>
<div class="faq">{faq_html}</div>
<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>
<h2>出典</h2>
<p>クローラーの名前と役割は、各事業者の公式ドキュメントで確認しました（確認日 {OBTAINED}）。</p>
<ul>{sources}</ul>
<h2>注意書き</h2>
<p>クローラーの名前や扱いは事業者の都合で変わります。設置前に公式ドキュメントで現在の名前を確認してください。robots.txt を置き換えるときは、今ある内容（検索エンジン向けの指定など）を消してしまわないよう、既存ファイルと見比べてください。</p>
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
            "crawlers.json": (DATA / "crawlers.json").read_text(encoding="utf-8"),
        }

    site = {"slug": SLUG, "name": NAME, "build": build, "needs": None,
            "source": f"各事業者の公式ドキュメント、llmstxt.org、RFC 9309、sitemaps.org（確認日 {OBTAINED}）",
            "licence": "入力は端末内だけで処理",
            "note": "llms.txt の効果は確認されていません。robots.txt は強制力のない「お願い」です。"}
    short = (NAME, "サイト名・URL・説明とページ一覧から llms.txt・robots.txt・sitemap.xml を生成。AI向けクローラーへの方針も選べます。")
    return [site], {SLUG: short}
