<?php
$id = preg_replace('/[^0-9a-f]/', '', $_GET['id'] ?? '');
$file = __DIR__ . '/data/' . $id . '/mock.zip';
if (strlen($id) !== 12 || !is_file($file)) { http_response_code(404); echo '見つかりません'; exit; }
header('Content-Type: application/zip');
header('Content-Length: ' . filesize($file));
header('Content-Disposition: attachment; filename="mock.zip"');
readfile($file);
