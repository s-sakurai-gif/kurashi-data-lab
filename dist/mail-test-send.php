<?php
// メール到達率診断のテスト送信。悪用防止:
// - 宛先は診断対象ドメインのアドレスのみ（第三者への送信不可）
// - 件名・本文は固定（利用者の入力は本文に入れない）
// - ハニーポット、表示直後の送信拒否、同一IP 1時間3通まで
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
       . '<p><a href="/mail-deliverability-check/">診断ページへ戻る</a> / <a href="/">ホームへ</a></p>'
       . '</main></body></html>';
    exit;
}
if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    done(405, '送信できませんでした', '診断ページのフォームから送信してください。');
}
if (!empty($_POST['website'])) {
    done(200, '送信しました', 'テストメールを送信しました。受信トレイと迷惑メールフォルダをご確認ください。');
}
$ts = (int)($_POST['ts'] ?? 0);
if ($ts > 0 && (microtime(true) * 1000 - $ts) < 3000) {
    done(400, '送信できませんでした', '少し時間をおいてから、もう一度送信してください。');
}
$domain = strtolower(trim((string)($_POST['domain'] ?? '')));
$recipient = trim(str_replace(["\r", "\n"], '', (string)($_POST['recipient'] ?? '')));
if (!preg_match('/^[a-z0-9.-]+\.[a-z]{2,}$/', $domain)
    || !filter_var($recipient, FILTER_VALIDATE_EMAIL)) {
    done(400, '送信できませんでした', '先に診断を実行し、宛先メールアドレスの形式をご確認ください。');
}
$recipientDomain = strtolower(substr(strrchr($recipient, '@'), 1));
if ($recipientDomain !== $domain
    && substr($recipientDomain, -strlen('.' . $domain)) !== '.' . $domain) {
    done(400, '送信できませんでした', '宛先は診断対象ドメイン（' . $domain . '）のアドレスのみ指定できます。');
}
$ip = $_SERVER['REMOTE_ADDR'] ?? 'unknown';
$rateFile = sys_get_temp_dir() . '/kdl_mailtest_' . hash('sha256', $ip) . '.json';
$now = time();
$hits = [];
if (is_file($rateFile)) {
    $hits = json_decode((string)file_get_contents($rateFile), true) ?: [];
}
$hits = array_values(array_filter($hits, fn($t) => $t > $now - 3600));
if (count($hits) >= 3) {
    done(429, '送信できませんでした', '送信回数が上限に達しました。1時間ほどおいてからお試しください。');
}
$subject = '[くらしデータラボ] メール到達率診断 テストメール';
$body = "これは、くらしデータラボのメール到達率診断から送信されたテストメールです。\n"
      . "診断対象ドメイン: {$domain}\n"
      . "送信日時: " . date('Y-m-d H:i:s') . "\n\n"
      . "確認ポイント:\n"
      . "1. 受信トレイに届いたか、迷惑メールに入っていないか\n"
      . "2. メールヘッダーの Authentication-Results で spf / dkim / dmarc の結果\n"
      . "3. 届かない場合は、受信側のフィルタやMXレコードの設定\n\n"
      . "心当たりがない場合は、このメールを破棄してください。返信は不要です。\n";
$headers = "From: noreply@kurashidatalab.com\r\n"
         . "Content-Type: text/plain; charset=UTF-8\r\n";
if (!mb_send_mail($recipient, $subject, $body, $headers)) {
    done(500, '送信できませんでした', '送信処理でエラーが発生しました。時間をおいてお試しください。');
}
$hits[] = $now;
@file_put_contents($rateFile, json_encode($hits), LOCK_EX);
done(200, '送信しました', 'テストメールを送信しました。受信トレイと迷惑メールフォルダをご確認ください。');
