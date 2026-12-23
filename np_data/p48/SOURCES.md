# No.48 llms.txt・robots.txt・sitemap.xml — 出典

- 確認日: 2026-12-24（各事業者の公式ページを直接開いて確認）
- OpenAI: https://developers.openai.com/api/docs/bots
  OAI-SearchBot（検索用）/ GPTBot（学習用）/ ChatGPT-User（利用者依頼型。
  robots.txt が適用されない場合があると公式説明）
- Anthropic: https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler
  ClaudeBot（学習用）/ Claude-User（利用者依頼型）/ Claude-SearchBot（検索用）
- Perplexity: https://docs.perplexity.ai/guides/bots
  PerplexityBot（検索用、学習には使わないと公式説明）/ Perplexity-User（利用者依頼型。
  robots.txt を通常無視すると公式説明）
- Google: https://developers.google.com/search/docs/crawling-indexing/google-common-crawlers
  Google-Extended（学習用のトークンのみ、専用UAなし）
- llms.txt: https://llmstxt.org/ の提案仕様（H1必須、概要の引用、H2別リンク一覧）。
  効果は確認されていない旨を画面に明記。「Optional」セクションは特別扱いしていない。
- robots.txt: RFC 9309 https://www.rfc-editor.org/rfc/rfc9309
- sitemap.xml: https://www.sitemaps.org/protocol.html
- crawlers.json と core.js 内蔵 CRAWLERS は同内容（9件、全て verified、確認日 2026-12-24）。
- 外部ライブラリ: なし（自前実装）。
