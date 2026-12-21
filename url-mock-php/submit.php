<?php
declare(strict_types=1);
header('Content-Type: application/json; charset=utf-8');
$in = json_decode(file_get_contents('php://input') ?: '', true);
$url = trim((string)($in['url'] ?? ''));
$p = parse_url($url);
if (!$p || !in_array($p['scheme'] ?? '', ['http','https'], true) || empty($p['host'])) {
    http_response_code(400);
    echo json_encode(['error' => 'URLの形が正しくありません（https://example.com のように入力してください）'], JSON_UNESCAPED_UNICODE);
    exit;
}
$id = bin2hex(random_bytes(6));
$dir = __DIR__ . '/data/' . $id;
mkdir($dir, 0775, true);
file_put_contents($dir . '/job.json', json_encode(['url' => $url, 'status' => 'queued', 'created' => time()]));
echo json_encode(['id' => $id, 'status' => 'queued'], JSON_UNESCAPED_UNICODE);
