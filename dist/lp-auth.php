<?php
// LP+stepmail member auth. Email -> generated password mailed to user. Free membership.
// Users/sessions stored as JSON outside public_html (lp-users/, 0700). Passwords: password_hash only.
// Session cookie: random token, only sha256 hash stored server-side. HttpOnly/Secure/SameSite=Lax.
header('Content-Type: application/json; charset=utf-8');
header('X-Robots-Tag: noindex, nofollow');
header('Cache-Control: no-store');
$ubase = dirname(__DIR__) . '/lp-users';
if (!is_dir($ubase)) { @mkdir($ubase, 0700, true); }
$LOGIN_URL = 'https://kurashidatalab.com/lp-stepmail/';
function fail($code, $msg) { http_response_code($code); echo json_encode(['error' => $msg], JSON_UNESCAPED_UNICODE); exit; }
function ok($data) { echo json_encode($data, JSON_UNESCAPED_UNICODE); exit; }
function user_file($email) { global $ubase; return $ubase . '/u_' . hash('sha256', $email) . '.json'; }
function load_user($email) {
    $f = user_file($email);
    if (!is_file($f)) { return null; }
    return json_decode(file_get_contents($f), true);
}
function save_user($u) {
    file_put_contents(user_file($u['email']), json_encode($u, JSON_UNESCAPED_UNICODE), LOCK_EX);
    @chmod(user_file($u['email']), 0600);
}
function rate_limit($kind, $max) {
    global $ubase;
    $ip = $_SERVER['REMOTE_ADDR'] ?? 'unknown';
    $f = $ubase . '/rl_' . $kind . '_' . md5($ip) . '.json';
    $now = time(); $hits = [];
    if (is_file($f)) { $hits = json_decode(file_get_contents($f), true) ?: []; }
    $hits = array_values(array_filter($hits, function($t) use ($now) { return $t > $now - 3600; }));
    if (count($hits) >= $max) { fail(429, '試行回数が多すぎます。しばらく待ってからお試しください。'); }
    $hits[] = $now; file_put_contents($f, json_encode($hits), LOCK_EX);
}
function gen_password() {
    $chars = 'abcdefghjkmnpqrstuvwxyzABCDEFGHJKMNPQRSTUVWXYZ23456789';
    $pw = '';
    for ($i = 0; $i < 12; $i++) { $pw .= $chars[random_int(0, strlen($chars) - 1)]; }
    return $pw;
}
function send_mail($to, $subject, $text) {
    $headers = "From: noreply@kurashidatalab.com\r\n"
        . "Reply-To: noreply@kurashidatalab.com\r\n"
        . "MIME-Version: 1.0\r\nContent-Type: text/plain; charset=UTF-8";
    return @mail($to, '=?UTF-8?B?' . base64_encode($subject) . '?=', $text, $headers,
        '-fnoreply@kurashidatalab.com');
}
function session_email() {
    global $ubase;
    $tok = $_COOKIE['lp_session'] ?? '';
    if (!$tok || !preg_match('/^[a-f0-9]{64}$/', $tok)) { return null; }
    $f = $ubase . '/s_' . hash('sha256', $tok) . '.json';
    if (!is_file($f)) { return null; }
    $s = json_decode(file_get_contents($f), true);
    if (!$s || ($s['exp'] ?? 0) < time()) { @unlink($f); return null; }
    return $s['email'] ?? null;
}
function issue_session($email) {
    global $ubase;
    $tok = bin2hex(random_bytes(32));
    $exp = time() + 30 * 24 * 3600;
    $f = $ubase . '/s_' . hash('sha256', $tok) . '.json';
    file_put_contents($f, json_encode(['email' => $email, 'exp' => $exp]), LOCK_EX);
    @chmod($f, 0600);
    setcookie('lp_session', $tok, ['expires' => $exp, 'path' => '/',
        'secure' => true, 'httponly' => true, 'samesite' => 'Lax']);
}
function drop_sessions($email, $keep_hash = null) {
    global $ubase;
    foreach (glob($ubase . '/s_*.json') ?: [] as $f) {
        if ($keep_hash && basename($f) === 's_' . $keep_hash . '.json') { continue; }
        $s = json_decode(file_get_contents($f), true);
        if ($s && ($s['email'] ?? '') === $email) { @unlink($f); }
    }
}

$action = $_GET['action'] ?? '';
$raw = file_get_contents('php://input');
if (strlen($raw) > 20000) { fail(413, 'too large'); }
$body = json_decode($raw, true) ?: [];
$email = strtolower(trim((string)($body['email'] ?? '')));

if ($action === 'me') {
    $me = session_email();
    ok(['logged_in' => $me !== null, 'email' => $me]);
}
// All state-changing actions: POST only (with SameSite=Lax cookie = CSRF mitigation).
if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') { fail(405, 'POST only'); }

$GENERIC = 'メールアドレスが正しければ、パスワードを記載したメールを送信します。受信トレイ（迷惑メールフォルダ含む）をご確認ください。';

if ($action === 'register') {
    rate_limit('register', 5);
    if (filter_var($email, FILTER_VALIDATE_EMAIL)) {
        $u = load_user($email);
        if ($u) {
            // Already registered: do NOT overwrite password (account-takeover guard).
            // Send guidance mail only; password reissue is via action=reset.
            send_mail($email, 'LP＋ステップメール生成ツール 登録について',
                "このメールアドレスは既に登録されています。\n\nログイン: " . $LOGIN_URL . "\n"
                . "パスワードをお忘れの場合は、ログイン画面の「パスワード再発行」から新しいパスワードを発行してください。\n\n"
                . "※心当たりがない場合はこのメールを破棄してください。\nくらしデータラボ");
        } else {
            $pw = gen_password();
            save_user(['email' => $email, 'pass_hash' => password_hash($pw, PASSWORD_DEFAULT),
                'created' => time()]);
            send_mail($email, 'LP＋ステップメール生成ツール パスワード発行',
                "会員登録ありがとうございます。ログイン用パスワードを発行しました。\n\n"
                . "ログインURL: " . $LOGIN_URL . "\nメールアドレス: " . $email . "\nパスワード: " . $pw . "\n\n"
                . "ログイン後、パスワードは変更できます。このメールは大切に保管してください。\n"
                . "※心当たりがない場合はこのメールを破棄してください。\nくらしデータラボ");
        }
    }
    ok(['message' => $GENERIC]);
} elseif ($action === 'reset') {
    rate_limit('reset', 5);
    if (filter_var($email, FILTER_VALIDATE_EMAIL)) {
        $u = load_user($email);
        if ($u) {
            $pw = gen_password();
            $u['pass_hash'] = password_hash($pw, PASSWORD_DEFAULT);
            save_user($u);
            drop_sessions($email);
            send_mail($email, 'LP＋ステップメール生成ツール パスワード再発行',
                "新しいパスワードを発行しました。以前のパスワードは無効です。\n\n"
                . "ログインURL: " . $LOGIN_URL . "\nメールアドレス: " . $email . "\nパスワード: " . $pw . "\n\n"
                . "※心当たりがない場合は、ログイン後にパスワードを変更してください。\nくらしデータラボ");
        }
    }
    ok(['message' => $GENERIC]);
} elseif ($action === 'login') {
    rate_limit('login', 20);
    $pw = (string)($body['password'] ?? '');
    $u = filter_var($email, FILTER_VALIDATE_EMAIL) ? load_user($email) : null;
    // Dummy verify keeps timing similar for unknown emails.
    $hash = $u['pass_hash'] ?? '$2y$10$usesomesillystringfore7hnbRJHxXVLeakoG8K30oukPsA.ztMG';
    if (!$u || !password_verify($pw, $hash)) {
        fail(401, 'メールアドレスまたはパスワードが正しくありません。');
    }
    issue_session($email);
    ok(['logged_in' => true, 'email' => $email]);
} elseif ($action === 'logout') {
    global $ubase;
    $tok = $_COOKIE['lp_session'] ?? '';
    if ($tok && preg_match('/^[a-f0-9]{64}$/', $tok)) {
        @unlink($ubase . '/s_' . hash('sha256', $tok) . '.json');
    }
    setcookie('lp_session', '', ['expires' => time() - 3600, 'path' => '/',
        'secure' => true, 'httponly' => true, 'samesite' => 'Lax']);
    ok(['logged_in' => false]);
} elseif ($action === 'change_password') {
    rate_limit('change', 10);
    $me = session_email();
    if (!$me) { fail(401, 'ログインが必要です。'); }
    $u = load_user($me);
    $cur = (string)($body['current'] ?? '');
    $new = (string)($body['new'] ?? '');
    if (!$u || !password_verify($cur, $u['pass_hash'])) {
        fail(401, '現在のパスワードが正しくありません。');
    }
    if (strlen($new) < 8 || strlen($new) > 200) {
        fail(400, '新しいパスワードは8文字以上にしてください。');
    }
    $u['pass_hash'] = password_hash($new, PASSWORD_DEFAULT);
    save_user($u);
    $tok = $_COOKIE['lp_session'] ?? '';
    drop_sessions($me, $tok ? hash('sha256', $tok) : null);
    ok(['message' => 'パスワードを変更しました。']);
} else {
    fail(400, 'unknown action');
}
