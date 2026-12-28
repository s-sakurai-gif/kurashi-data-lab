<?php
// LP+stepmail AI job queue. Muse polls pending jobs, generates LP/mockup, uploads result.
// Auth: shared token (sha256 hash below). Jobs stored outside public_html.
header('Content-Type: application/json; charset=utf-8');
header('X-Robots-Tag: noindex, nofollow');
$TOKEN_HASH = 'f1f32e22fd44b1a703be2eddf2de7b1c1a8d5f5ce804a506e15932e556e3427d';
$base = dirname(__DIR__) . '/lp-jobs';
if (!is_dir($base)) { @mkdir($base, 0700, true); }
function fail($code, $msg) { http_response_code($code); echo json_encode(['error' => $msg]); exit; }
function send_notify($j) {
    $notify = $j['inputs']['f-notify'] ?? '';
    if (!$notify || !filter_var($notify, FILTER_VALIDATE_EMAIL)) { return null; }
    $subject = 'LPモックアップが完成しました';
    $text = "LP＋ステップメールの生成が完了しました。\n\n"
        . "LPモックアップ: " . $j['mock_url'] . "\n"
        . "ステップメール原稿（Web）: " . $j['mock_url'] . "stepmail.html\n"
        . "ステップメール原稿（Markdown）: " . $j['mock_url'] . "stepmail.md\n\n"
        . "※モックアップはBasic認証で保護されています。\nくらしデータラボ管理ツール";
    $headers = "From: noreply@kurashidatalab.com\r\n"
        . "Reply-To: noreply@kurashidatalab.com\r\n"
        . "MIME-Version: 1.0\r\nContent-Type: text/plain; charset=UTF-8";
    return @mail($notify, '=?UTF-8?B?' . base64_encode($subject) . '?=', $text, $headers,
        '-fnoreply@kurashidatalab.com');
}
function mails_html($md) {
    $esc = htmlspecialchars($md, ENT_QUOTES, 'UTF-8');
    $parts = preg_split('/^##\s+/m', $esc);
    $body = '';
    foreach ($parts as $i => $part) {
        $part = trim($part);
        if ($part === '') { continue; }
        if ($i === 0) { $body .= '<h1>' . nl2br($part) . '</h1>'; continue; }
        $lines = explode("\n", $part, 2);
        $title = trim($lines[0]);
        $text = trim($lines[1] ?? '');
        $body .= '<section><h2>' . $title . '</h2>'
            . '<button type="button" onclick="copyMail(this)">この通をコピー</button>'
            . '<pre>' . $text . '</pre></section>';
    }
    return '<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">'
        . '<meta name="viewport" content="width=device-width,initial-scale=1">'
        . '<meta name="robots" content="noindex,nofollow"><title>ステップメール原稿</title>'
        . '<style>body{font-family:sans-serif;max-width:760px;margin:0 auto;padding:20px;line-height:1.8}'
        . 'section{border:1px solid #ddd;border-radius:12px;padding:16px;margin:16px 0}'
        . 'pre{white-space:pre-wrap;font-family:inherit}button{padding:8px 16px;border-radius:8px;cursor:pointer}</style>'
        . '</head><body>' . $body
        . '<script>function copyMail(b){var t=b.parentNode.querySelector("h2").textContent+"\\n\\n"'
        . '+b.parentNode.querySelector("pre").textContent;'
        . 'if(navigator.clipboard){navigator.clipboard.writeText(t).then(function(){b.textContent="コピーしました";});}'
        . 'else{var ta=document.createElement("textarea");ta.value=t;document.body.appendChild(ta);'
        . 'ta.select();document.execCommand("copy");ta.remove();b.textContent="コピーしました";}}</script>'
        . '</body></html>';
}
$token = $_SERVER['HTTP_X_JOB_TOKEN'] ?? '';
if (!hash_equals($TOKEN_HASH, hash('sha256', $token))) { fail(403, 'forbidden'); }
$action = $_GET['action'] ?? '';
$raw = file_get_contents('php://input');
if (strlen($raw) > 9000000) { fail(413, 'too large'); }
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
        'mock_url' => $j['mock_url'] ?? null,
        'mail_sent' => $j['mail_sent'] ?? null,
        'has_notify' => !empty($j['inputs']['f-notify'])]);
} elseif ($action === 'resend_mail') {
    $id = preg_replace('/[^a-f0-9]/', '', $_GET['id'] ?? ($body['id'] ?? ''));
    $f = $base . '/' . $id . '.json';
    if (!$id || !is_file($f)) { fail(404, 'not found'); }
    $j = json_decode(file_get_contents($f), true);
    if (($j['status'] ?? '') !== 'done') { fail(400, 'not done'); }
    $sent = send_notify($j);
    $j['mail_sent'] = $sent; $j['mail_resent'] = time();
    file_put_contents($f, json_encode($j, JSON_UNESCAPED_UNICODE), LOCK_EX);
    echo json_encode(['id' => $id, 'mail_sent' => $sent,
        'has_notify' => !empty($j['inputs']['f-notify'])]);
} elseif ($action === 'complete') {
    $id = preg_replace('/[^a-f0-9]/', '', $body['id'] ?? '');
    $f = $base . '/' . $id . '.json';
    if (!$id || !is_file($f)) { fail(404, 'not found'); }
    $html = $body['html'] ?? '';
    if (!$html || strlen($html) > 2500000) { fail(400, 'html required'); }
    $dir = __DIR__ . '/admin/lp-stepmail/mock/' . $id;
    if (!is_dir($dir)) { mkdir($dir, 0755, true); }
    file_put_contents($dir . '/index.html', $html, LOCK_EX);
    $saved_images = [];
    if (!empty($body['images']) && is_array($body['images'])) {
        $total = 0;
        foreach (array_slice($body['images'], 0, 10) as $img) {
            $name = basename((string)($img['name'] ?? ''));
            $name = preg_replace('/[^A-Za-z0-9._-]/', '_', $name);
            if (!preg_match('/\.(png|jpg|jpeg|webp)$/i', $name)) { continue; }
            $data = base64_decode((string)($img['data_base64'] ?? ''), true);
            if ($data === false || strlen($data) > 2000000) { continue; }
            $total += strlen($data);
            if ($total > 5000000) { break; }
            file_put_contents($dir . '/' . $name, $data, LOCK_EX);
            $saved_images[] = $name;
        }
    }
    file_put_contents($dir . '/.htaccess',
        "AddCharset UTF-8 .md .html\n", LOCK_EX);
    if (!empty($body['mails_md'])) {
        file_put_contents($dir . '/stepmail.md', "\xEF\xBB\xBF" . $body['mails_md'], LOCK_EX);
        file_put_contents($dir . '/stepmail.html', mails_html($body['mails_md']), LOCK_EX);
    }
    $j = json_decode(file_get_contents($f), true);
    $j['status'] = 'done'; $j['completed'] = time();
    $j['mock_url'] = 'https://kurashidatalab.com/admin/lp-stepmail/mock/' . $id . '/';
    $j['mail_sent'] = send_notify($j);
    file_put_contents($f, json_encode($j, JSON_UNESCAPED_UNICODE), LOCK_EX);
    echo json_encode(['id' => $id, 'status' => 'done', 'mock_url' => $j['mock_url'],
        'mail_sent' => $j['mail_sent'], 'images' => $saved_images]);
} else { fail(400, 'unknown action'); }
