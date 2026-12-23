/* No.48 llms.txt・robots.txt・sitemap.xml 生成 純粋関数（自前実装）。
   クローラー一覧は公式ドキュメントで確認した9件（確認日 2026-12-24）。 */
(function (root, factory) {
  var api = factory();
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.KDLFiles = api;
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  var CRAWLERS = [
    { token: 'OAI-SearchBot', vendor: 'OpenAI', group: 'search',
      purpose: 'ChatGPTの検索結果にサイトを表示するためのクローラー',
      source: 'https://developers.openai.com/api/docs/bots', verifiedAt: '2026-12-24', status: 'verified' },
    { token: 'GPTBot', vendor: 'OpenAI', group: 'training',
      purpose: '生成AIモデルの学習に使われる可能性があるクローラー',
      source: 'https://developers.openai.com/api/docs/bots', verifiedAt: '2026-12-24', status: 'verified' },
    { token: 'ChatGPT-User', vendor: 'OpenAI', group: 'user',
      purpose: '利用者がChatGPTで質問したときにページを取りに来るもの。robots.txtの規則が適用されない場合があると公式が説明',
      source: 'https://developers.openai.com/api/docs/bots', verifiedAt: '2026-12-24', status: 'verified' },
    { token: 'Claude-SearchBot', vendor: 'Anthropic', group: 'search',
      purpose: 'Claudeの検索結果の質を上げるためのクローラー',
      source: 'https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler',
      verifiedAt: '2026-12-24', status: 'verified' },
    { token: 'ClaudeBot', vendor: 'Anthropic', group: 'training',
      purpose: 'モデルの学習に使われる可能性があるクローラー',
      source: 'https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler',
      verifiedAt: '2026-12-24', status: 'verified' },
    { token: 'Claude-User', vendor: 'Anthropic', group: 'user',
      purpose: '利用者がClaudeで質問したときにページを取りに来るもの',
      source: 'https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler',
      verifiedAt: '2026-12-24', status: 'verified' },
    { token: 'PerplexityBot', vendor: 'Perplexity', group: 'search',
      purpose: 'Perplexityの検索結果にサイトを表示するためのクローラー。基盤モデルの学習には使わないと公式が説明',
      source: 'https://docs.perplexity.ai/guides/bots', verifiedAt: '2026-12-24', status: 'verified' },
    { token: 'Perplexity-User', vendor: 'Perplexity', group: 'user',
      purpose: '利用者がPerplexityで質問したときにページを取りに来るもの。robots.txtを通常は無視すると公式が説明',
      source: 'https://docs.perplexity.ai/guides/bots', verifiedAt: '2026-12-24', status: 'verified' },
    { token: 'Google-Extended', vendor: 'Google', group: 'training',
      purpose: 'robots.txt用のトークン（専用のUser-Agent文字列はなく、既存のGoogleのUAで取得）',
      source: 'https://developers.google.com/search/docs/crawling-indexing/google-common-crawlers',
      verifiedAt: '2026-12-24', status: 'verified' }
  ];
  function clean(s) {
    return String(s == null ? '' : s).replace(/[\u0000-\u001F\u007F]/g, ' ').replace(/\s+/g, ' ').trim();
  }
  function parseSite(input) {
    var errors = {}, warnings = [];
    var name = clean(input.siteName);
    if (!name) errors.siteName = 'サイト名を入れてください';
    if ([...name].length > 80) { name = [...name].slice(0, 80).join(''); warnings.push('サイト名を80文字で切りました'); }
    var desc = clean(input.siteDesc);
    if (!desc) errors.siteDesc = 'サイトの説明を入れてください';
    if ([...desc].length > 300) { desc = [...desc].slice(0, 300).join(''); warnings.push('説明を300文字で切りました'); }
    var detail = String(input.siteDetail || '').replace(/\r\n|\r/g, '\n').trim();
    if ([...detail].length > 1000) { detail = [...detail].slice(0, 1000).join(''); warnings.push('補足を1,000文字で切りました'); }
    detail.split('\n').forEach(function (line) {
      if (/^\s*#/.test(line))
        errors.siteDetail = '補足の行頭に # は使えません（見出しの記号は仕様で予約されています）';
    });
    var origin = null, url = null;
    try {
      url = new URL(String(input.siteUrl || '').trim());
      if (url.protocol !== 'https:' && url.protocol !== 'http:') throw new Error('scheme');
      if (url.protocol === 'http:') warnings.push('http:// のURLです。https:// のサイトでは書き換えてください');
      origin = url.origin;
      if (url.pathname !== '/' && url.pathname !== '')
        warnings.push('パス付きのURLのため、ルート（' + origin + '）に置くファイルとして出します');
    } catch (e) {
      errors.siteUrl = 'https:// から始まるURLを入れてください';
    }
    return { name: name, desc: desc, detail: detail, origin: origin, errors: errors, warnings: warnings };
  }
  function parsePages(text, origin) {
    var warnings = [], pages = [], seen = {}, dup = 0;
    var lines = String(text || '').split(/\r\n|\r|\n/);
    if (lines.filter(function (l) { return l.trim(); }).length > 500)
      warnings.push('ページ一覧は先頭500行だけ使いました');
    lines.slice(0, 500).forEach(function (raw, idx) {
      if (!raw.trim()) return;
      if (raw.length > 2000) { warnings.push((idx + 1) + '行目: 長すぎるため除外しました'); return; }
      var parts = raw.split(/\t| \| /).map(function (s) { return s.trim(); });
      var name = clean(parts[0] || '');
      if (!name) { warnings.push((idx + 1) + '行目: 名前がありません'); return; }
      var href;
      try {
        var u = new URL(parts[1] || '/', origin);
        if (u.protocol !== 'http:' && u.protocol !== 'https:') throw new Error('scheme');
        u.hash = '';
        href = u.href;
        if (u.origin !== origin) {
          warnings.push((idx + 1) + '行目: 別のホストの URL は含められません');
          return;
        }
      } catch (e) {
        warnings.push((idx + 1) + '行目: URLを読み取れませんでした');
        return;
      }
      if (href.length > 2048) { warnings.push((idx + 1) + '行目: URLが長すぎるため除外しました'); return; }
      if (seen[href]) { dup++; return; }
      seen[href] = true;
      var desc = clean(parts[2] || '');
      if ([...desc].length > 200) { desc = [...desc].slice(0, 200).join(''); warnings.push((idx + 1) + '行目: 説明を200文字で切りました'); }
      pages.push({ name: name, url: href, desc: desc, section: clean(parts[3] || '') || '主要ページ' });
    });
    if (dup) warnings.push('重複を' + dup + '件除きました');
    return { pages: pages, warnings: warnings };
  }
  function buildLlms(site, pages) {
    var out = ['# ' + site.name, '', '> ' + site.desc, ''];
    if (site.detail) out.push(site.detail, '');
    var sections = [], byName = {};
    pages.forEach(function (p) {
      if (!byName[p.section]) { byName[p.section] = []; sections.push(p.section); }
      byName[p.section].push(p);
    });
    sections.forEach(function (sec) {
      out.push('## ' + sec, '');
      byName[sec].forEach(function (p) {
        var name = p.name.replace(/\[/g, '\\[').replace(/\]/g, '\\]');
        var url = p.url.replace(/\(/g, '%28').replace(/\)/g, '%29');
        out.push('- [' + name + '](' + url + ')' + (p.desc ? ': ' + p.desc : ''));
      });
      out.push('');
    });
    return out.join('\n').replace(/\n+$/, '\n');
  }
  function parseBlockPaths(text) {
    var paths = [], errors = [], lines = String(text || '').split(/\r\n|\r|\n/);
    if (lines.filter(function (l) { return l.trim(); }).length > 100)
      errors.push('見せないパスは100行までです');
    lines.slice(0, 100).forEach(function (raw, idx) {
      var line = raw.trim();
      if (!line) return;
      if (!line.startsWith('/') || /\s|#/.test(line) || line.length > 200) {
        errors.push((idx + 1) + '行目: パスは / から始め、空白と # を含めず200文字以内にしてください');
        return;
      }
      paths.push(encodeURI(line));
    });
    return { paths: paths, errors: errors };
  }
  function parseCustomAgents(text, crawlers) {
    var agents = [], errors = [], seen = {};
    (crawlers || CRAWLERS).forEach(function (c) { seen[c.token.toLowerCase()] = true; });
    var lines = String(text || '').split(/\r\n|\r|\n/);
    if (lines.filter(function (l) { return l.trim(); }).length > 20)
      errors.push('追加クローラーは20件までです');
    lines.slice(0, 20).forEach(function (raw, idx) {
      var name = raw.trim();
      if (!name) return;
      if (!/^[A-Za-z0-9_-]{1,50}$/.test(name)) {
        errors.push((idx + 1) + '行目: 半角英数字・ハイフン・アンダースコアだけ使えます（50文字以内）');
        return;
      }
      if (seen[name.toLowerCase()]) return;
      seen[name.toLowerCase()] = true;
      agents.push(name);
    });
    return { agents: agents, errors: errors };
  }
  function groupBlock(tokens, policy, blockPaths) {
    var lines = tokens.map(function (t) { return 'User-agent: ' + t; });
    if (policy === 'deny') lines.push('Disallow: /');
    else {
      blockPaths.forEach(function (p) { lines.push('Disallow: ' + p); });
      lines.push('Allow: /');
    }
    return lines.join('\n');
  }
  function buildRobots(opts, crawlers) {
    crawlers = crawlers || CRAWLERS;
    var blocks = [groupBlock(['*'], 'allow', opts.blockPaths)];
    ['search', 'training', 'user'].forEach(function (g) {
      var policy = opts.policies[g];
      if (!policy || policy === 'none') return;
      var tokens = crawlers.filter(function (c) { return c.group === g; })
                           .map(function (c) { return c.token; });
      if (tokens.length) blocks.push(groupBlock(tokens, policy, opts.blockPaths));
    });
    if (opts.customAgents && opts.customAgents.length)
      blocks.push(groupBlock(opts.customAgents, opts.customPolicy || 'deny', opts.blockPaths));
    var out = blocks.join('\n\n') + '\n';
    if (opts.sitemapLine) out += '\nSitemap: ' + opts.origin + '/sitemap.xml\n';
    return out;
  }
  function xmlEsc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
                    .replace(/"/g, '&quot;').replace(/'/g, '&apos;');
  }
  function buildSitemap(site, pages, lastmod) {
    var urls = pages.length ? pages.map(function (p) { return p.url; }) : [site.origin + '/'];
    var lines = ['<?xml version="1.0" encoding="UTF-8"?>',
                 '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'];
    urls.forEach(function (u) {
      lines.push('  <url>', '    <loc>' + xmlEsc(u) + '</loc>');
      if (lastmod) lines.push('    <lastmod>' + lastmod + '</lastmod>');
      lines.push('  </url>');
    });
    lines.push('</urlset>');
    return lines.join('\n') + '\n';
  }
  function generate(input, crawlers) {
    var site = parseSite(input);
    var errors = Object.assign({}, site.errors);
    var warnings = site.warnings.slice();
    var bp = parseBlockPaths(input.blockPaths);
    if (bp.errors.length) errors.blockPaths = bp.errors.join(' / ');
    var ca = parseCustomAgents(input.customAgents, crawlers);
    if (ca.errors.length) errors.customAgents = ca.errors.join(' / ');
    var lastmod = null;
    if (input.useLastmod) {
      if (/^\d{4}-\d{2}-\d{2}$/.test(input.lastmodDate || '')) lastmod = input.lastmodDate;
      else errors.lastmodDate = '更新日を入れてください';
    }
    if (Object.keys(errors).length) return { errors: errors, warnings: warnings };
    var parsed = parsePages(input.pagesText, site.origin);
    warnings = warnings.concat(parsed.warnings);
    return {
      errors: {}, warnings: warnings, site: site, pages: parsed.pages,
      llms: buildLlms(site, parsed.pages),
      robots: buildRobots({ origin: site.origin, blockPaths: bp.paths,
        policies: input.policies || {}, customAgents: ca.agents,
        customPolicy: input.customPolicy, sitemapLine: input.sitemapLine !== false }, crawlers),
      sitemap: buildSitemap(site, parsed.pages, lastmod)
    };
  }
  return { CRAWLERS: CRAWLERS, parseSite: parseSite, parsePages: parsePages,
    buildLlms: buildLlms, parseBlockPaths: parseBlockPaths,
    parseCustomAgents: parseCustomAgents, buildRobots: buildRobots,
    buildSitemap: buildSitemap, generate: generate, xmlEsc: xmlEsc };
});
