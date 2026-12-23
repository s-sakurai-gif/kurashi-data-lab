/* No.48 画面側。入力は端末内だけで文字にする。crawlers.json は同一オリジンから読む。 */
(function () {
  'use strict';
  var $ = function (id) { return document.getElementById(id); };
  var core = window.KDLFiles;
  var crawlers = core.CRAWLERS;
  var outputs = { llms: '', robots: '', sitemap: '' };
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function track(event, params) {
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push(Object.assign({ event: event, tool_slug: 'llms-txt-maker' }, params || {}));
  }
  function renderCrawlers() {
    ['search', 'training', 'user'].forEach(function (g) {
      var el = $('lm-crawlers-' + g);
      if (!el) return;
      el.innerHTML = crawlers.filter(function (c) { return c.group === g; }).map(function (c) {
        var badge = c.status === 'verified'
          ? '公式ドキュメントで確認済み（' + c.verifiedAt + '）' : '二次情報のみ';
        return '<li><code>' + esc(c.token) + '</code>（' + esc(c.vendor) + '）: ' + esc(c.purpose) +
          ' <span class="lm-badge">' + badge + '</span> ' +
          '<a href="' + esc(c.source) + '" rel="noopener" target="_blank">公式ドキュメント</a></li>';
      }).join('');
    });
  }
  function policy(g) {
    var el = document.querySelector('input[name="lm-policy-' + g + '"]:checked');
    return el ? el.value : 'none';
  }
  function generate() {
    var out = core.generate({
      siteName: $('lm-name').value, siteUrl: $('lm-url').value,
      siteDesc: $('lm-desc').value, siteDetail: $('lm-detail').value,
      pagesText: $('lm-pages').value, blockPaths: $('lm-block').value,
      policies: { search: policy('search'), training: policy('training'), user: policy('user') },
      customAgents: $('lm-custom').value, customPolicy: policy('custom'),
      sitemapLine: $('lm-sitemap-line').checked,
      useLastmod: $('lm-lastmod').checked, lastmodDate: $('lm-lastmod-date').value
    }, crawlers);
    ['siteName', 'siteUrl', 'siteDesc', 'siteDetail', 'blockPaths', 'customAgents', 'lastmodDate']
      .forEach(function (k) {
        var el = $('lm-err-' + k);
        if (el) el.textContent = out.errors[k] || '';
      });
    var errKeys = Object.keys(out.errors);
    $('lm-alert').textContent = errKeys.length ? '入力に' + errKeys.length + 'か所の誤りがあります' : '';
    $('lm-warnings').innerHTML = out.warnings.map(function (w) {
      return '<li>' + esc(w) + '</li>';
    }).join('');
    if (errKeys.length) { $('r').hidden = true; return; }
    outputs = { llms: out.llms, robots: out.robots, sitemap: out.sitemap };
    $('lm-out-llms').value = out.llms;
    $('lm-out-robots').value = out.robots;
    $('lm-out-sitemap').value = out.sitemap;
    $('lm-place-llms').textContent = '設置場所: ' + out.site.origin + '/llms.txt';
    $('lm-place-robots').textContent = '設置場所: ' + out.site.origin + '/robots.txt';
    $('lm-place-sitemap').textContent = '設置場所: ' + out.site.origin + '/sitemap.xml';
    $('r').hidden = false;
    track('tool_run', { mode: 'generate' });
  }
  $('lm-make').addEventListener('click', generate);
  $('lm-sample').addEventListener('click', function () {
    $('lm-name').value = 'サンプル商店';
    $('lm-url').value = 'https://example.com';
    $('lm-desc').value = '雑貨を扱う小さなお店です。';
    $('lm-pages').value = 'トップ | https://example.com/ | 店の紹介\n商品一覧 | /products/ | 商品の一覧';
    generate();
  });
  document.querySelectorAll('[data-copy]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var key = btn.dataset.copy, ta = $('lm-out-' + key);
      ta.select();
      if (navigator.clipboard) navigator.clipboard.writeText(ta.value).catch(function () {});
      else document.execCommand('copy');
      track('tool_output', { format: key, action: 'copy' });
    });
  });
  document.querySelectorAll('[data-download]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var key = btn.dataset.download;
      var names = { llms: 'llms.txt', robots: 'robots.txt', sitemap: 'sitemap.xml' };
      var blob = new Blob([outputs[key]], { type: 'text/plain;charset=utf-8' });
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url; a.download = names[key]; a.click();
      setTimeout(function () { URL.revokeObjectURL(url); }, 10000);
      track('tool_output', { format: key, action: 'download' });
    });
  });
  document.querySelectorAll('[data-tab]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      document.querySelectorAll('[data-tab]').forEach(function (b) {
        b.setAttribute('aria-selected', b === btn ? 'true' : 'false');
      });
      ['llms', 'robots', 'sitemap'].forEach(function (k) {
        $('lm-panel-' + k).hidden = k !== btn.dataset.tab;
      });
    });
  });
  renderCrawlers();
  fetch('crawlers.json').then(function (r) { return r.json(); }).then(function (json) {
    if (json && Array.isArray(json.crawlers) && json.crawlers.length) {
      crawlers = json.crawlers; renderCrawlers();
    }
  }).catch(function () { /* 組み込みの既定値で動かす */ });
})();
