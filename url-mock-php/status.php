<?php
declare(strict_types=1);
header('Content-Type: application/json; charset=utf-8');
$id = preg_replace('/[^0-9a-f]/', '', $_GET['id'] ?? '');
$file = __DIR__ . '/data/' . $id . '/job.json';
if (strlen($id) !== 12 || !is_file($file)) {
    http_response_code(404);
    echo json_encode(['error' => '見つかりません（24時間で消えます）'], JSON_UNESCAPED_UNICODE);
    exit;
}
echo file_get_contents($file);
