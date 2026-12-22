<?php
// URLからモックアップ生成（PHP版）: 対象サイトのHTML/CSS/画像を取得し、
// 外部通信しない静的モックとしてZIP化する。参考用・非公開利用前提。
declare(strict_types=1);

const MAX_ASSET = 8 * 1024 * 1024;
const MAX_ASSETS = 120;
const MAX_TOTAL = 40 * 1024 * 1024;

function fail(string $msg, int $code = 400): void {
    throw new RuntimeException($msg);
}

function isPrivateIp(string $ip): bool {
    return filter_var($ip, FILTER_VALIDATE_IP, FILTER_FLAG_NO_PRIV_RANGE | FILTER_FLAG_NO_RES_RANGE) === false;
}

function assertPublicUrl(string $u): string {
    $p = parse_url($u);
    if (!$p || !in_array($p['scheme'] ?? '', ['http', 'https'], true) || empty($p['host'])) {
        fail('URLの形が正しくありません（https://example.com のように入力してください）');
    }
    $host = $p['host'];
    $ips = filter_var($host, FILTER_VALIDATE_IP) ? [$host] : (gethostbynamel($host) ?: []);
    if (!$ips) fail('サイトのアドレスが見つかりませんでした');
    foreach ($ips as $ip) {
        if (isPrivateIp($ip)) fail('社内・自分のPC内のアドレスは取り込めません（公開されているサイトだけ）');
    }
    return $u;
}

function fetchUrl(string $url): ?array {
    $ch = curl_init($url);
    curl_setopt_array($ch, [
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_FOLLOWLOCATION => true,
        CURLOPT_MAXREDIRS => 5,
        CURLOPT_TIMEOUT => 20,
        CURLOPT_CONNECTTIMEOUT => 8,
        CURLOPT_USERAGENT => 'Mozilla/5.0 (compatible; kurashidatalab-mock/1.0)',
        CURLOPT_ENCODING => '',
        CURLOPT_PROTOCOLS => CURLPROTO_HTTP | CURLPROTO_HTTPS,
    ]);
    $body = curl_exec($ch);
    $code = curl_getinfo($ch, CURLINFO_RESPONSE_CODE);
    $type = (string)curl_getinfo($ch, CURLINFO_CONTENT_TYPE);
    $final = (string)curl_getinfo($ch, CURLINFO_EFFECTIVE_URL);
    curl_close($ch);
    if ($body === false || $code < 200 || $code >= 400) return null;
    return ['body' => $body, 'type' => $type, 'url' => $final];
}

function absUrl(string $base, string $rel): ?string {
    $rel = trim($rel);
    if ($rel === '' || preg_match('/^(data:|#|mailto:|tel:|javascript:)/i', $rel)) return null;
    if (preg_match('#^https?://#i', $rel)) return $rel;
    $b = parse_url($base);
    if (str_starts_with($rel, '//')) return $b['scheme'] . ':' . $rel;
    if (str_starts_with($rel, '/')) return $b['scheme'] . '://' . $b['host'] . (isset($b['port']) ? ':' . $b['port'] : '') . $rel;
    $dir = preg_replace('#/[^/]*$#', '/', $b['path'] ?? '/');
    return $b['scheme'] . '://' . $b['host'] . (isset($b['port']) ? ':' . $b['port'] : '') . $dir . $rel;
}

function generateMock(string $inputUrl): array {
$url = assertPublicUrl(trim($inputUrl));

$page = fetchUrl($url);
if (!$page) fail('サイトを取得できませんでした。URLを確認してください', 502);
$html = $page['body'];
$base = $page['url'];
if (preg_match('/<base[^>]+href=["\']([^"\']+)["\']/i', $html, $m)) {
    $base = absUrl($base, $m[1]) ?? $base;
    $html = preg_replace('/<base[^>]*>/i', '', $html);
}

$assets = [];   // url => local path
$total = 0;
$extMap = ['image/png'=>'png','image/jpeg'=>'jpg','image/gif'=>'gif','image/webp'=>'webp',
    'image/svg+xml'=>'svg','image/avif'=>'avif','image/x-icon'=>'ico','text/css'=>'css',
    'font/woff2'=>'woff2','font/woff'=>'woff','font/ttf'=>'ttf','application/font-woff2'=>'woff2'];

$saveAsset = null;
$saveAsset = function (string $assetUrl) use (&$assets, &$total, $extMap, &$saveAsset): ?string {
    $assetUrl = strtok($assetUrl, '#');
    if (isset($assets[$assetUrl])) return $assets[$assetUrl]['path'];
    if (count($assets) >= MAX_ASSETS || $total >= MAX_TOTAL) return null;
    try { assertPublicUrl($assetUrl); } catch (Throwable) { return null; }
    $r = fetchUrl($assetUrl);
    if (!$r || strlen($r['body']) > MAX_ASSET) return null;
    $ct = strtolower(trim(explode(';', $r['type'])[0]));
    $ext = $extMap[$ct] ?? null;
    if (!$ext && preg_match('/\.([a-z0-9]{2,5})(\?|$)/i', $assetUrl, $m)) $ext = strtolower($m[1]);
    if (!$ext || in_array($ext, ['php','html','htm','js','json'], true)) return null;
    $path = 'assets/' . substr(sha1($assetUrl), 0, 10) . '.' . $ext;
    $body = $r['body'];
    if ($ext === 'css') {
        // CSS内のurl()も取り込む（1段まで）
        $cssBase = $r['url'];
        $body = preg_replace_callback('/url\(\s*([\'"]?)(.*?)\1\s*\)/i',
            function ($m) use ($cssBase, &$saveAsset) {
                $abs = absUrl($cssBase, $m[2]);
                if (!$abs) return $m[0];
                $local = $saveAsset($abs);
                return $local ? 'url(' . basename($local) . ')' : 'url(data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==)';
            }, $body);
        $body = preg_replace('/@import\s+[^;]*;/i', '', $body);
    }
    $assets[$assetUrl] = ['path' => $path, 'body' => $body];
    $total += strlen($body);
    return $path;
};

// 画像・CSS・アイコン等を取り込む
$html = preg_replace_callback(
    '/(<(?:img|source|link|input)[^>]+(?:src|href|srcset|poster)=)(["\'])(.*?)\2/i',
    function ($m) use ($base, $saveAsset) {
        $val = $m[3];
        if (str_contains($m[1], 'srcset')) {
            $parts = array_map(function ($part) use ($base, $saveAsset) {
                $bits = preg_split('/\s+/', trim($part));
                $abs = absUrl($base, $bits[0]);
                $local = $abs ? $saveAsset($abs) : null;
                if ($local) $bits[0] = $local;
                return implode(' ', $bits);
            }, explode(',', $val));
            return $m[1] . $m[2] . implode(', ', $parts) . $m[2];
        }
        $abs = absUrl($base, $val);
        if (!$abs) return $m[0];
        $local = $saveAsset($abs);
        return $local ? $m[1] . $m[2] . $local . $m[2] : $m[0];
    }, $html);

// style属性・styleタグ内のurl()
$html = preg_replace_callback('/url\(\s*([\'"]?)(.*?)\1\s*\)/i',
    function ($m) use ($base, $saveAsset) {
        $abs = absUrl($base, $m[2]);
        if (!$abs) return $m[0];
        $local = $saveAsset($abs);
        return $local ? 'url(' . $local . ')' : $m[0];
    }, $html);

// 元サイトのJS・外部通信・フォーム送信を無効化
$html = preg_replace('/<script\b[^>]*>.*?<\/script>/is', '', $html);
$html = preg_replace('/<script\b[^>]*\/?>/i', '', $html);
$html = preg_replace('/\son\w+="[^"]*"/i', '', $html);
$html = preg_replace("/\son\w+='[^']*'/i", '', $html);
$html = preg_replace('/<form\b[^>]*>/i', '<form onsubmit="return false">', $html);
$html = preg_replace('/<a\b([^>]*?)href=(["\'])https?:\/\/[^"\']*\2/i',
    '<a$1href="#" onclick="return false" title="モックでは移動しません"', $html);

// noindex + モック帯
$banner = '<div style="position:fixed;left:0;right:0;bottom:0;z-index:2147483647;background:#16181d;color:#fff;'
    . 'font:13px/1.6 sans-serif;text-align:center;padding:8px 12px">これはモックアップです（参考用）。'
    . '元サイト: ' . htmlspecialchars($base, ENT_QUOTES) . '</div>';
if (preg_match('/<head[^>]*>/i', $html)) {
    $html = preg_replace('/(<head[^>]*>)/i',
        '$1<meta name="robots" content="noindex,nofollow"><meta charset="utf-8">', $html, 1);
} else {
    $html = '<meta name="robots" content="noindex,nofollow"><meta charset="utf-8">' . $html;
}
$html = str_ireplace('</body>', $banner . '</body>', $html);
if (!str_contains($html, 'モックアップです')) $html .= $banner;

$title = preg_match('/<title[^>]*>(.*?)<\/title>/is', $html, $m) ? trim(strip_tags($m[1])) : '';

// 保存してZIP化
$id = bin2hex(random_bytes(6));
$dir = __DIR__ . '/data/' . $id;
if (!mkdir($dir . '/site/assets', 0775, true) && !is_dir($dir)) fail('保存に失敗しました', 500);
file_put_contents($dir . '/site/index.html', $html);
foreach ($assets as $a) file_put_contents($dir . '/site/' . $a['path'], $a['body']);
file_put_contents($dir . '/site/robots.txt', "User-agent: *\nDisallow: /\n");
file_put_contents($dir . '/site/.htaccess', "AddDefaultCharset UTF-8\nHeader set X-Robots-Tag \"noindex, nofollow\"\n");
file_put_contents($dir . '/site/DEPLOY.txt',
    "モックアップの設置方法\n======================\n元サイト: {$base}\n\n"
    . "1. ZIPを解凍します。\n"
    . "2. 中身すべて（index.htmlがある階層）を自分のサーバーの公開フォルダへアップロードします。サブフォルダに置いても動きます。\n"
    . "3. ブラウザで置いた場所を開きます。\n\n"
    . "使うときの約束: 参考用です。他社サイトのモックは誰でも見られる公開サーバーには置かないでください。"
    . "自分のPC・社内・パスワード付きの確認用の場所までにしてください。"
    . "画面下の「これはモックアップです」の帯は消さないでください。\n");

$zip = new ZipArchive();
$zipPath = $dir . '/mock.zip';
if ($zip->open($zipPath, ZipArchive::CREATE | ZipArchive::OVERWRITE) !== true) fail('ZIP作成に失敗しました', 500);
$it = new RecursiveIteratorIterator(new RecursiveDirectoryIterator($dir . '/site'));
foreach ($it as $f) {
    if ($f->isFile()) $zip->addFile($f->getPathname(), substr($f->getPathname(), strlen($dir . '/site/')));
}
$zip->close();

$host = preg_replace('/[^a-z0-9]+/i', '-', preg_replace('/^www\./', '', parse_url($base, PHP_URL_HOST)));
return [
    'id' => $id,
    'title' => $title,
    'assets' => count($assets),
    'zipBytes' => filesize($zipPath),
    'zipName' => 'mock-' . $host . '-' . date('Ymd') . '.zip',
    'preview' => 'preview.php?id=' . $id,
    'download' => 'download.php?id=' . $id,
];
}
