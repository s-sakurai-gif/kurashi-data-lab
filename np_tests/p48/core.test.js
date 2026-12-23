const test = require('node:test');
const assert = require('node:assert');
const core = require('../../np_data/p48/core.js');
/* テスト用固定データ: verified 6件のみ（仕様の並び） */
const FIXED = core.CRAWLERS.filter(c =>
  ['OAI-SearchBot', 'GPTBot', 'ChatGPT-User', 'Claude-SearchBot', 'ClaudeBot', 'Claude-User']
    .includes(c.token));
const base = { siteName: 'サンプル商店', siteUrl: 'https://example.com',
  siteDesc: '雑貨を扱う小さなお店です。', siteDetail: '',
  pagesText: 'トップ | https://example.com/ | 店の紹介\n商品一覧 | /products/ | 商品の一覧',
  blockPaths: '/admin/', policies: { search: 'allow', training: 'deny', user: 'allow' },
  customAgents: '', customPolicy: 'deny', sitemapLine: true, useLastmod: false, lastmodDate: '' };

test('1: llms.txt 完全一致', () => {
  const out = core.generate(base, FIXED);
  assert.deepStrictEqual(out.errors, {});
  assert.strictEqual(out.llms,
    '# サンプル商店\n\n> 雑貨を扱う小さなお店です。\n\n## 主要ページ\n\n' +
    '- [トップ](https://example.com/): 店の紹介\n' +
    '- [商品一覧](https://example.com/products/): 商品の一覧\n');
});
test('2: robots.txt 完全一致', () => {
  const out = core.generate(base, FIXED);
  assert.strictEqual(out.robots,
    'User-agent: *\nDisallow: /admin/\nAllow: /\n\n' +
    'User-agent: OAI-SearchBot\nUser-agent: Claude-SearchBot\nDisallow: /admin/\nAllow: /\n\n' +
    'User-agent: GPTBot\nUser-agent: ClaudeBot\nDisallow: /\n\n' +
    'User-agent: ChatGPT-User\nUser-agent: Claude-User\nDisallow: /admin/\nAllow: /\n\n' +
    'Sitemap: https://example.com/sitemap.xml\n');
});
test('3: 日本語パスはパーセントエンコード', () => {
  const out = core.generate({ ...base, pagesText: '日本語 | /日本語/' }, FIXED);
  assert.ok(out.llms.includes('https://example.com/%E6%97%A5%E6%9C%AC%E8%AA%9E/'));
});
test('4: sitemap の & は実体参照', () => {
  const out = core.generate({ ...base, pagesText: '検索 | https://example.com/?a=1&b=2' }, FIXED);
  assert.ok(out.sitemap.includes('<loc>https://example.com/?a=1&amp;b=2</loc>'));
});
test('5: 別ホストは除外して警告', () => {
  const out = core.generate({ ...base, pagesText: '外部 | https://other.example.org/x' }, FIXED);
  assert.strictEqual(out.pages.length, 0);
  assert.ok(out.warnings.join(' ').includes('別のホストの URL は含められません'));
});
test('6: 重複URLは1件に', () => {
  const out = core.generate({ ...base,
    pagesText: 'A | /a/ | x\nB | /a/ | y' }, FIXED);
  assert.strictEqual(out.pages.length, 1);
  assert.ok(out.warnings.join(' ').includes('重複を1件除きました'));
});
test('7: 名前の角括弧をエスケープ', () => {
  const out = core.generate({ ...base, pagesText: 'A[1] | /a/' }, FIXED);
  assert.ok(out.llms.includes('[A\\[1\\]](https://example.com/a/)'));
});
test('8: サイト名が空なら生成しない', () => {
  const out = core.generate({ ...base, siteName: '' }, FIXED);
  assert.strictEqual(out.errors.siteName, 'サイト名を入れてください');
  assert.strictEqual(out.llms, undefined);
});
test('9: 501行は先頭500行', () => {
  const pagesText = Array.from({ length: 501 }, (_, i) => `P${i} | /p${i}/`).join('\n');
  const out = core.generate({ ...base, pagesText }, FIXED);
  assert.strictEqual(out.pages.length, 500);
  assert.ok(out.warnings.length >= 1);
});
test('10: 方針なし・ブロックなし', () => {
  const out = core.generate({ ...base, blockPaths: '',
    policies: { search: 'none', training: 'none', user: 'none' } }, FIXED);
  assert.strictEqual(out.robots,
    'User-agent: *\nAllow: /\n\nSitemap: https://example.com/sitemap.xml\n');
});
test('クローラー一覧: 9件すべて verified・必須キー', () => {
  assert.strictEqual(core.CRAWLERS.length, 9);
  for (const c of core.CRAWLERS) {
    for (const k of ['token', 'vendor', 'group', 'purpose', 'source', 'verifiedAt', 'status'])
      assert.ok(c[k], `${c.token} ${k}`);
    assert.match(c.verifiedAt, /^\d{4}-\d{2}-\d{2}$/);
    assert.strictEqual(c.status, 'verified');
  }
});
