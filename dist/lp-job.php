<?php
// LP+stepmail AI job queue. Muse polls pending jobs, generates LP/mockup, uploads result.
// Auth: shared token (sha256 hash below). Jobs stored outside public_html.
header('Content-Type: application/json; charset=utf-8');
header('X-Robots-Tag: noindex, nofollow');
$TOKEN_HASH = 'f1f32e22fd44b1a703be2eddf2de7b1c1a8d5f5ce804a506e15932e556e3427d';
$base = dirname(__DIR__) . '/lp-jobs';
if (!is_dir($base)) { @mkdir($base, 0700, true); }
function fail($code, $msg) { http_response_code($code); echo json_encode(['error' => $msg]); exit; }
$token = $_SERVER['HTTP_X_JOB_TOKEN'] ?? '';
if (!hash_equals($TOKEN_HASH, hash('sha256', $token))) { fail(403, 'forbidden'); }
$action = $_GET['action'] ?? '';
$raw = file_get_contents('php://input');
if (strlen($raw) > 1200000) { fail(413, 'too large'); }
$body = json_decode($raw, true);
if ($action === 'create') {
    if (!is_array($body) || empty($body['inputs'])) { fail(400, 'inputs required'); }
    $ip = $_SERVER['REMOTE_ADDR'] ?? 'unknown';
    $rl = $base . '/rl_' . md5($ip) . '.json';
    $now = time(); $hits = [];
    if (is_file($rl)) { $hits = json_decode(file_get_contents($rl), true) ?: []; }
    $hits = array_values(array_filter($hits, function($t) use ($now) { return $t > $now - 3600; }));
    if (count($hits) >= 20) { fail(429, 'rate limit'); }
    $hits[] = $now; file_put_contents($rl, json_encode($hits), LOCK_EX);
    $id = bin2hex(random_bytes(8));
    $job = ['id' => $id, 'status' => 'pending', 'created' => $now, 'inputs' => $body['inputs']];
    file_put_contents($base . '/' . $id . '.json', json_encode($job, JSON_UNESCAPED_UNICODE), LOCK_EX);
    echo json_encode(['id' => $id, 'status' => 'pending']);
} elseif ($action === 'pending') {
    $out = [];
    foreach (glob($base . '/*.json') ?: [] as $f) {
        if (strpos(basename($f), 'rl_') === 0) { continue; }
        $j = json_decode(file_get_contents($f), true);
        if ($j && ($j['status'] ?? '') === 'pending') { $out[] = $j; }
    }
    echo json_encode(['jobs' => $out], JSON_UNESCAPED_UNICODE);
} elseif ($action === 'status') {
    $id = preg_replace('/[^a-f0-9]/', '', $_GET['id'] ?? '');
    $f = $base . '/' . $id . '.json';
    if (!$id || !is_file($f)) { fail(404, 'not found'); }
    $j = json_decode(file_get_contents($f), true);
    echo json_encode(['id' => $id, 'status' => $j['status'] ?? 'unknown',
        'mock_url' => $j['mock_url'] ?? null]);
} elseif ($action === 'complete') {
    $id = preg_replace('/[^a-f0-9]/', '', $body['id'] ?? '');
    $f = $base . '/' . $id . '.json';
    if (!$id || !is_file($f)) { fail(404, 'not found'); }
    $html = $body['html'] ?? '';
    if (!$html || strlen($html) > 1000000) { fail(400, 'html required'); }
    $dir = __DIR__ . '/admin/lp-stepmail/mock/' . $id;
    if (!is_dir($dir)) { mkdir($dir, 0755, true); }
    file_put_contents($dir . '/index.html', $html, LOCK_EX);
    if (!empty($body['mails_md'])) {
        file_put_contents($dir . '/stepmail.md', $body['mails_md'], LOCK_EX);
    }
    $j = json_decode(file_get_contents($f), true);
    $j['status'] = 'done'; $j['completed'] = time();
    $j['mock_url'] = 'https://kurashidatalab.com/admin/lp-stepmail/mock/' . $id . '/';
    file_put_contents($f, json_encode($j, JSON_UNESCAPED_UNICODE), LOCK_EX);
    $notify = $j['inputs']['f-notify'] ?? '';
    if ($notify && filter_var($notify, FILTER_VALIDATE_EMAIL)) {
        $subject = 'LPモックアップが完成しました';
        $text = "LP＋ステップメールの生成が完了しました。\n\n"
            . "LPモックアップ: " . $j['mock_url'] . "\n"
            . "ステップメール原稿: " . $j['mock_url'] . "stepmail.md\n\n"
            . "※モックアップはBasic認証で保護されています。\nくらしデータラボ管理ツール";
        $headers = "From: noreply@kurashidatalab.com\r\nContent-Type: text/plain; charset=UTF-8";
        @mail($notify, '=?UTF-8?B?' . base64_encode($subject) . '?=', $text, $headers);
    }
    echo json_encode(['id' => $id, 'status' => 'done', 'mock_url' => $j['mock_url']]);
} else { fail(400, 'unknown action'); }
