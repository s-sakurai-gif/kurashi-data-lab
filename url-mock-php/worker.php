<?php
// cron用ワーカー: キューに溜まったジョブを処理する。
// Node.js+Chromiumが使えれば高精度版、使えなければPHP取得版で生成する。
declare(strict_types=1);
if (PHP_SAPI !== 'cli') { http_response_code(403); exit; }
$dataDir = __DIR__ . '/data';
$lock = fopen($dataDir . '/worker.lock', 'c');
if (!flock($lock, LOCK_EX | LOCK_NB)) exit; // 多重起動防止

foreach (glob($dataDir . '/*/job.json') ?: [] as $jobFile) {
    $job = json_decode(file_get_contents($jobFile), true);
    if (($job['status'] ?? '') !== 'queued') continue;
    $id = basename(dirname($jobFile));
    $job['status'] = 'running';
    file_put_contents($jobFile, json_encode($job, JSON_UNESCAPED_UNICODE));
    try {
        $result = runGenerate($job['url']);
        $job = array_merge($job, $result, ['status' => 'done']);
    } catch (Throwable $e) {
        $job['status'] = 'error';
        $job['error'] = $e->getMessage();
    }
    file_put_contents($jobFile, json_encode($job, JSON_UNESCAPED_UNICODE));
    break; // 1回のcronで1件だけ処理
}

// 24時間以上前のジョブを削除
foreach (glob($dataDir . '/*', GLOB_ONLYDIR) ?: [] as $d) {
    if (filemtime($d) < time() - 86400) {
        $it = new RecursiveIteratorIterator(
            new RecursiveDirectoryIterator($d, FilesystemIterator::SKIP_DOTS),
            RecursiveIteratorIterator::CHILD_FIRST);
        foreach ($it as $f) $f->isDir() ? rmdir($f->getPathname()) : unlink($f->getPathname());
        rmdir($d);
    }
}

function runGenerate(string $url): array {
    require_once __DIR__ . '/lib.php';
    return generateMock($url);
}
