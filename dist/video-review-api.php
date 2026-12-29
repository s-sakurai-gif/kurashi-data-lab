<?php
// 動画評価データ取得API (sync_reviews.py用)。/admin/ のBasic認証外に置き、
// トークン(sha256ハッシュのみ保持)で守る。平文トークンはリポジトリに置かない。
header('Content-Type: application/json; charset=UTF-8');
header('Cache-Control: no-store');
$tokenHash = 'edc3a034b734bff71ce31e1619658735291ee1d87d8eab57fb2f657fc3729621';
$given = $_SERVER['HTTP_X_REVIEW_TOKEN'] ?? ($_GET['token'] ?? '');
if (!hash_equals($tokenHash, hash('sha256', (string)$given))) {
    http_response_code(403);
    echo json_encode(['error' => 'forbidden']);
    exit;
}
$dataFile = dirname(__DIR__) . '/video-review-data.json';
$reviews = [];
if (file_exists($dataFile)) {
    $d = json_decode(file_get_contents($dataFile), true);
    if (is_array($d)) $reviews = $d;
}
echo json_encode(['count' => count($reviews), 'reviews' => $reviews], JSON_UNESCAPED_UNICODE);
