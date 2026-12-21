<?php
$id = preg_replace('/[^0-9a-f]/', '', $_GET['id'] ?? '');
$file = __DIR__ . '/data/' . $id . '/site/index.html';
if (strlen($id) !== 12 || !is_file($file)) { http_response_code(404); echo '見つかりません（24時間で消えます）'; exit; }
header('Content-Type: text/html; charset=utf-8');
header("Content-Security-Policy: default-src 'self' data:; script-src 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'none'; form-action 'none'; frame-ancestors 'self'");
header('X-Robots-Tag: noindex, nofollow');
$html = file_get_contents($file);
$html = str_replace('assets/', 'asset.php?id=' . $id . '&f=', $html);
echo $html;
