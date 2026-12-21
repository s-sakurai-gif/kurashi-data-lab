<?php
$id = preg_replace('/[^0-9a-f]/', '', $_GET['id'] ?? '');
$f = basename($_GET['f'] ?? '');
$file = __DIR__ . '/data/' . $id . '/site/assets/' . $f;
if (strlen($id) !== 12 || !is_file($file)) { http_response_code(404); exit; }
$mime = ['png'=>'image/png','jpg'=>'image/jpeg','gif'=>'image/gif','webp'=>'image/webp','svg'=>'image/svg+xml','css'=>'text/css','woff2'=>'font/woff2','woff'=>'font/woff','ttf'=>'font/ttf','ico'=>'image/x-icon','avif'=>'image/avif'];
$ext = strtolower(pathinfo($f, PATHINFO_EXTENSION));
header('Content-Type: ' . ($mime[$ext] ?? 'application/octet-stream'));
header('X-Content-Type-Options: nosniff');
readfile($file);
