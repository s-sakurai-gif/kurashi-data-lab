<?php
// お問い合わせフォーム送信。送信先は公開領域外の設定ファイルで指定する:
//   <ドメインフォルダ>/contact-config.php  (public_html の1つ上)
//   <?php return ['to' => '受信アドレス', 'from' => 'noreply@kurashidatalab.com'];
declare(strict_types=1);
mb_internal_encoding('UTF-8');
function done(int $code, string $title, string $msg): void {
    http_response_code($code);
    header('Content-Type: text/html; charset=UTF-8');
    header('X-Robots-Tag: noindex');
    echo '<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">'
       . '<meta name="viewport" content="width=device-width,initial-scale=1">'
       . '<title>' . htmlspecialchars($title, ENT_QUOTES, 'UTF-8') . ' | くらしデータラボ</title></head><body>'
       . '<main style="max-width:640px;margin:2rem auto;padding:0 1rem;font-family:sans-serif">'
       . '<h1>' . htmlspecialchars($title, ENT_QUOTES, 'UTF-8') . '</h1><p>'
       . htmlspecialchars($msg, ENT_QUOTES, 'UTF-8') . '</p>'
       . '<p><a href="/contact.html">お問い合わせページへ戻る</a> / <a href="/">ホームへ</a></p>'
       . '</main></body></html>';
    exit;
}
if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    done(405, '送信できませんでした', 'お問い合わせページのフォームから送信してください。');
}
// スパム対策: ハニーポット + 表示直後の送信を拒否
if (!empty($_POST['website'])) {
    done(200, '送信しました', 'お問い合わせありがとうございました。');
}
$ts = (int)($_POST['ts'] ?? 0);
if ($ts > 0 && (microtime(true) * 1000 - $ts) < 3000) {
    done(400, '送信できませんでした', '少し時間をおいてから、もう一度送信してください。');
}
// レート制限: 同一IPから1時間に3件まで
$ip = $_SERVER['REMOTE_ADDR'] ?? 'unknown';
$rateFile = sys_get_temp_dir() . '/kdl_contact_' . hash('sha256', $ip) . '.json';
$now = time();
$hits = [];
if (is_file($rateFile)) {
    $hits = json_decode((string)file_get_contents($rateFile), true) ?: [];
}
$hits = array_values(array_filter($hits, fn($t) => $t > $now - 3600));
if (count($hits) >= 3) {
    done(429, '送信できませんでした', '送信回数が上限に達しました。1時間ほどおいてからお試しください。');
}
$name = trim(str_replace(["\r", "\n"], ' ', (string)($_POST['name'] ?? '')));
$email = trim(str_replace(["\r", "\n"], '', (string)($_POST['email'] ?? '')));
$kind = trim(str_replace(["\r", "\n"], ' ', (string)($_POST['kind'] ?? 'その他')));
$message = trim((string)($_POST['message'] ?? ''));
if (mb_strlen($message) < 10 || mb_strlen($message) > 5000) {
    done(400, '送信できませんでした', '内容は10文字以上5000文字以内でご入力ください。');
}
if ($email !== '' && !filter_var($email, FILTER_VALIDATE_EMAIL)) {
    done(400, '送信できませんでした', 'メールアドレスの形式をご確認ください。');
}
$configFile = dirname(__DIR__) . '/contact-config.php';
$config = is_file($configFile) ? include $configFile : null;
if (!is_array($config) || empty($config['to'])) {
    done(503, '現在送信できません', 'フォームの設定が完了していません。時間をおいてお試しください。');
}
$from = $config['from'] ?? 'noreply@kurashidatalab.com';
$subject = '[くらしデータラボ] お問い合わせ: ' . $kind;
$body = "種別: {$kind}\nお名前: " . ($name !== '' ? $name : '（未入力）')
      . "\n返信先: " . ($email !== '' ? $email : '（未入力）')
      . "\n送信日時: " . date('Y-m-d H:i:s') . "\n\n{$message}\n";
$headers = 'From: ' . $from . "\r\n";
if ($email !== '') {
    $headers .= 'Reply-To: ' . $email . "\r\n";
}
if (!mb_send_mail($config['to'], $subject, $body, $headers)) {
    done(500, '送信できませんでした', '送信処理でエラーが発生しました。時間をおいてお試しください。');
}
$hits[] = $now;
@file_put_contents($rateFile, json_encode($hits), LOCK_EX);
done(200, '送信しました', 'お問い合わせありがとうございました。内容を確認のうえ、必要に応じて返信します。');
