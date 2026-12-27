<?php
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
