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
    if (!empty($j['owner'])) {
        $text = "LP＋ステップメールの生成が完了しました。\n\n"
            . "結果の確認（ログインが必要です）: https://kurashidatalab.com/lp-stepmail/\n"
            . "LPモックアップ: https://kurashidatalab.com/lp-job.php?action=result&id=" . $j['id'] . "\n"
            . "ステップメール原稿: https://kurashidatalab.com/lp-job.php?action=result_mails&id=" . $j['id'] . "\n\n"
            . "くらしデータラボ";
    } else {
        $text = "LP＋ステップメールの生成が完了しました。\n\n"
            . "LPモックアップ: " . $j['mock_url'] . "\n"
            . "ステップメール原稿（Web）: " . $j['mock_url'] . "stepmail.html\n"
            . "ステップメール原稿（Markdown）: " . $j['mock_url'] . "stepmail.md\n\n"
            . "※モックアップはBasic認証で保護されています。\nくらしデータラボ管理ツール";
    }
    $headers = "From: noreply@kurashidatalab.com\r\n"
        . "Reply-To: noreply@kurashidatalab.com\r\n"
        . "MIME-Version: 1.0\r\nContent-Type: text/plain; charset=UTF-8";
    return @mail($notify, '=?UTF-8?B?' . base64_encode($subject) . '?=', $text, $headers,
        '-fnoreply@kurashidatalab.com');
}
function mails_html($md) {
    // Display spec (2026-12-30): schedule table (timing/subject list) always visible;
    // each mail body hidden behind a toggle (details/summary), opened on click.
    $esc = htmlspecialchars($md, ENT_QUOTES, 'UTF-8');
    $parts = preg_split('/^##\s+/m', $esc);
    $body = '';
    foreach ($parts as $i => $part) {
        $part = trim($part);
        if ($part === '') { continue; }
        if ($i === 0) {
            $lines = explode("\n", $part, 2);
            $body .= '<h1>' . trim(str_replace('# ', '', $lines[0])) . '</h1>';
            $memo = trim($lines[1] ?? '');
            if ($memo !== '') {
                $body .= '<details class="memo"><summary>設計メモ（配信者向け）</summary>'
                    . '<pre>' . $memo . '</pre></details>';
            }
            $body .= '<p class="tools"><button type="button" onclick="toggleAll(true)">すべて開く</button> '
                . '<button type="button" onclick="toggleAll(false)">すべて閉じる</button></p>';
            continue;
        }
        $lines = explode("\n", $part, 2);
        $title = trim($lines[0]);
        $text = trim($lines[1] ?? '');
        if (strpos($title, '配信スケジュール') !== false) {
            $rows = '';
            foreach (explode("\n", $text) as $row) {
                $row = trim($row);
                if ($row === '' || preg_match('/^\|[\s:\-\|]+\|$/', $row)) { continue; }
                $cells = array_map('trim', explode('|', trim($row, '|')));
                $tag = ($rows === '') ? 'th' : 'td';
                $rows .= '<tr><' . $tag . '>' . implode('</' . $tag . '><' . $tag . '>', $cells)
                    . '</' . $tag . '></tr>';
            }
            $body .= '<section class="schedule"><h2>' . $title . '</h2>'
                . '<div class="tblwrap"><table>' . $rows . '</table></div></section>';
            continue;
        }
        $body .= '<details class="mail"><summary>' . $title . '</summary>'
            . '<button type="button" onclick="copyMail(this)">この通をコピー</button>'
            . '<pre>' . $text . '</pre></details>';
    }
    return '<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">'
        . '<meta name="viewport" content="width=device-width,initial-scale=1">'
        . '<meta name="robots" content="noindex,nofollow"><title>ステップメール原稿</title>'
        . '<style>body{font-family:sans-serif;max-width:860px;margin:0 auto;padding:20px;line-height:1.8;color:#222}'
        . 'h1{font-size:22px;line-height:1.5}h2{font-size:18px}'
        . 'details.mail,details.memo{border:1px solid #ddd;border-radius:12px;padding:4px 16px;margin:12px 0;background:#fff}'
        . 'details.mail summary,details.memo summary{cursor:pointer;font-weight:700;padding:12px 0;list-style-position:outside}'
        . 'details.mail summary:hover,details.memo summary:hover{color:#b3540a}'
        . 'details[open]{border-color:#c9a86a}'
        . 'pre{white-space:pre-wrap;font-family:inherit;margin:8px 0 16px}'
        . 'button{padding:8px 16px;border-radius:8px;cursor:pointer;border:1px solid #bbb;background:#f7f3ea}'
        . '.tools{margin:16px 0}'
        . '.schedule{margin:20px 0}.tblwrap{overflow-x:auto}'
        . 'table{border-collapse:collapse;width:100%;font-size:14px;line-height:1.6}'
        . 'th,td{border:1px solid #ddd;padding:8px 10px;text-align:left;vertical-align:top}'
        . 'th{background:#f7f3ea;white-space:nowrap}td:first-child,td:nth-child(2){white-space:nowrap}</style>'
        . '</head><body>' . $body
        . '<script>function copyMail(b){var d=b.closest("details");'
        . 'var t=d.querySelector("summary").textContent+"\n\n"+d.querySelector("pre").textContent;'
        . 'if(navigator.clipboard){navigator.clipboard.writeText(t).then(function(){b.textContent="コピーしました";});}'
        . 'else{var ta=document.createElement("textarea");ta.value=t;document.body.appendChild(ta);'
        . 'ta.select();document.execCommand("copy");ta.remove();b.textContent="コピーしました";}}'
        . 'function toggleAll(open){document.querySelectorAll("details.mail").forEach(function(d){d.open=open;});}</script>'
        . '</body></html>';
}
$token = $_SERVER['HTTP_X_JOB_TOKEN'] ?? '';
$token_ok = hash_equals($TOKEN_HASH, hash('sha256', $token));
function session_email() {
    $ubase = dirname(__DIR__) . '/lp-users';
    $tok = $_COOKIE['lp_session'] ?? '';
    if (!$tok || !preg_match('/^[a-f0-9]{64}$/', $tok)) { return null; }
    $f = $ubase . '/s_' . hash('sha256', $tok) . '.json';
    if (!is_file($f)) { return null; }
    $s = json_decode(file_get_contents($f), true);
    if (!$s || ($s['exp'] ?? 0) < time()) { return null; }
    return $s['email'] ?? null;
}
$member = session_email();
$action = $_GET['action'] ?? '';
// pending/complete/resend_mail: token only. create/status/result*: token or member session.
if (in_array($action, ['pending', 'complete', 'resend_mail', 'knowledge', 'optins'], true) && !$token_ok) {
    fail(403, 'forbidden');
}
if (in_array($action, ['create', 'status', 'result', 'result_mails', 'result_mails_md', 'result_file'], true)
    && !$token_ok && !$member) {
    fail(401, 'login required');
}
$raw = file_get_contents('php://input');
if (strlen($raw) > 9000000) { fail(413, 'too large'); }
$body = json_decode($raw, true);
if ($action === 'pending_count') {
    // Public, count only (event-driven wake check). No personal data / inputs.
    $n = 0;
    foreach (glob($base . '/*.json') ?: [] as $f) {
        if (strpos(basename($f), 'rl_') === 0) { continue; }
        $j = json_decode(file_get_contents($f), true);
        if ($j && ($j['status'] ?? '') === 'pending') { $n++; }
    }
    echo json_encode(['count' => $n]);
} elseif ($action === 'create') {
    if (!is_array($body) || empty($body['inputs'])) { fail(400, 'inputs required'); }
    $ip = $_SERVER['REMOTE_ADDR'] ?? 'unknown';
    $rl = $base . '/rl_' . md5($ip) . '.json';
    $now = time(); $hits = [];
    if (is_file($rl)) { $hits = json_decode(file_get_contents($rl), true) ?: []; }
    $hits = array_values(array_filter($hits, function($t) use ($now) { return $t > $now - 3600; }));
    if (count($hits) >= 20) { fail(429, 'rate limit'); }
    $hits[] = $now; file_put_contents($rl, json_encode($hits), LOCK_EX);
    $id = bin2hex(random_bytes(8));
    $inputs = $body['inputs'];
    if ($member && empty($inputs['f-notify'])) { $inputs['f-notify'] = $member; }
    $job = ['id' => $id, 'status' => 'pending', 'created' => $now, 'inputs' => $inputs,
        'owner' => $member];
    file_put_contents($base . '/' . $id . '.json', json_encode($job, JSON_UNESCAPED_UNICODE), LOCK_EX);
    echo json_encode(['id' => $id, 'status' => 'pending']);
} elseif ($action === 'public_status') {
    // Counts only, no personal data. Hook detector polls this (no secret needed).
    $pending = 0;
    foreach (glob($base . '/*.json') ?: [] as $f) {
        if (strpos(basename($f), 'rl_') === 0) { continue; }
        $j = json_decode(file_get_contents($f), true);
        if ($j && ($j['status'] ?? '') === 'pending') { $pending++; }
    }
    $members = count(glob(dirname(__DIR__) . '/lp-users/u_*.json') ?: []);
    echo json_encode(['pending' => $pending, 'members' => $members]);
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
    if (!$token_ok && (($j['owner'] ?? null) !== $member)) { fail(403, 'forbidden'); }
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
} elseif (in_array($action, ['result', 'result_mails', 'result_mails_md', 'result_file'], true)) {
    $id = preg_replace('/[^a-f0-9]/', '', $_GET['id'] ?? '');
    $f = $base . '/' . $id . '.json';
    if (!$id || !is_file($f)) { fail(404, 'not found'); }
    $j = json_decode(file_get_contents($f), true);
    if (!$token_ok && (($j['owner'] ?? null) !== $member)) { fail(403, 'forbidden'); }
    $dir = __DIR__ . '/admin/lp-stepmail/mock/' . $id;
    header_remove('Content-Type');
    if ($action === 'result_file') {
        $name = basename((string)($_GET['name'] ?? ''));
        if (!preg_match('/^[A-Za-z0-9._-]+\.(png|jpg|jpeg|webp)$/i', $name)
            || !is_file($dir . '/' . $name)) { fail(404, 'not found'); }
        $ext = strtolower(pathinfo($name, PATHINFO_EXTENSION));
        $mime = ['png' => 'image/png', 'jpg' => 'image/jpeg', 'jpeg' => 'image/jpeg',
            'webp' => 'image/webp'][$ext];
        header('Content-Type: ' . $mime);
        header('Cache-Control: private, max-age=3600');
        readfile($dir . '/' . $name);
    } elseif ($action === 'result_mails_md') {
        if (!is_file($dir . '/stepmail.md')) { fail(404, 'not found'); }
        header('Content-Type: text/plain; charset=utf-8');
        readfile($dir . '/stepmail.md');
    } else {
        $file = $action === 'result' ? 'index.html' : 'stepmail.html';
        if (!is_file($dir . '/' . $file)) { fail(404, 'not ready'); }
        $html = file_get_contents($dir . '/' . $file);
        // Rewrite relative image references to the authenticated file endpoint.
        $html = preg_replace_callback(
            '/(src|href)="(?!https?:|data:|#|\/)([A-Za-z0-9._-]+\.(?:png|jpg|jpeg|webp))"/i',
            function($m) use ($id) {
                return $m[1] . '="/lp-job.php?action=result_file&id=' . $id
                    . '&name=' . $m[2] . '"';
            }, $html);
        header('Content-Type: text/html; charset=utf-8');
        header('Cache-Control: private, no-store');
        echo $html;
    }
} elseif ($action === 'knowledge') {
    $ind = $_GET['industry'] ?? '';
    $kn = json_decode(@file_get_contents(__DIR__ . '/admin/lp-review/knowledge.json'), true);
    $initial = $kn['industries'] ?? [];
    $data = json_decode(@file_get_contents(dirname(__DIR__) . '/lp-review-data.json'), true);
    $reviews = $data['reviews'] ?? [];
    $by = [];
    foreach ($reviews as $r) {
        $k = $r['industry'] ?? 'その他';
        if (!isset($by[$k])) $by[$k] = ['n' => 0, 'sum' => 0, 'good' => [], 'fix' => [], 'next' => []];
        $by[$k]['n']++; $by[$k]['sum'] += ($r['avg'] ?? 0);
        if (($r['avg'] ?? 0) >= 4 && trim($r['good'] ?? '') !== '') $by[$k]['good'][] = $r['good'];
        if (($r['avg'] ?? 0) <= 3 && trim($r['fix'] ?? '') !== '') $by[$k]['fix'][] = $r['fix'];
        if (trim($r['next'] ?? '') !== '') $by[$k]['next'][] = $r['next'];
    }
    foreach ($by as $k => $v) {
        $by[$k]['avg'] = $v['n'] ? round($v['sum'] / $v['n'], 2) : null;
        $by[$k]['weight'] = round($v['n'] / ($v['n'] + 5), 2);
        unset($by[$k]['sum']);
        foreach (['good','fix','next'] as $kk) $by[$k][$kk] = array_slice(array_reverse($by[$k][$kk]), 0, 10);
    }
    if ($ind !== '') {
        echo json_encode(['industry' => $ind, 'initial' => $initial[$ind] ?? null,
            'learned' => $by[$ind] ?? ['n' => 0, 'weight' => 0]], JSON_UNESCAPED_UNICODE);
    } else {
        echo json_encode(['initial' => $initial, 'learned' => $by], JSON_UNESCAPED_UNICODE);
    }
} elseif ($action === 'optins') {
    // Opt-in list export for PDCA sheet sync (token only). Never returns pass_hash.
    $ubase = dirname(__DIR__) . '/lp-users';
    $jobs_by = [];
    foreach (glob($base . '/*.json') ?: [] as $f) {
        if (strpos(basename($f), 'rl_') === 0) { continue; }
        $j = json_decode(file_get_contents($f), true);
        $owner = $j['owner'] ?? null;
        if (!$owner) { continue; }
        if (!isset($jobs_by[$owner])) { $jobs_by[$owner] = ['count' => 0, 'last' => 0]; }
        $jobs_by[$owner]['count']++;
        $jobs_by[$owner]['last'] = max($jobs_by[$owner]['last'], $j['created'] ?? 0);
    }
    $out = [];
    foreach (glob($ubase . '/u_*.json') ?: [] as $f) {
        $u = json_decode(file_get_contents($f), true);
        if (!$u || empty($u['email'])) { continue; }
        $jb = $jobs_by[$u['email']] ?? ['count' => 0, 'last' => 0];
        $out[] = ['email' => $u['email'], 'created' => $u['created'] ?? null,
            'jobs' => $jb['count'], 'last_job' => $jb['last'] ?: null];
    }
    usort($out, function($a, $b) { return ($a['created'] ?? 0) <=> ($b['created'] ?? 0); });
    echo json_encode(['count' => count($out), 'optins' => $out], JSON_UNESCAPED_UNICODE);
} else { fail(400, 'unknown action'); }
