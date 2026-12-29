<?php
// 動画評価・PDCA管理 (admin Basic認証配下)
// 評価データは public_html の外に保存し、rsync --delete の影響を受けない
$dataFile = dirname(__DIR__, 3) . '/video-review-data.json';
$videos = json_decode(file_get_contents(__DIR__ . '/videos.json'), true);
if (!is_array($videos)) $videos = [];
function load_data($f) {
    if (!file_exists($f)) return [];
    $d = json_decode(file_get_contents($f), true);
    return is_array($d) ? $d : [];
}
$reviews = load_data($dataFile);
// 評価データ取得API (sync_reviews.py用)。Basic認証は .htaccess で api=reviews 時のみ免除し、
// ここでトークン(sha256ハッシュのみ保持)を照合する。平文トークンはリポジトリに置かない。
if (($_GET['api'] ?? '') === 'reviews') {
    $tokenHash = 'edc3a034b734bff71ce31e1619658735291ee1d87d8eab57fb2f657fc3729621';
    $given = $_SERVER['HTTP_X_REVIEW_TOKEN'] ?? ($_GET['token'] ?? '');
    header('Content-Type: application/json; charset=UTF-8');
    header('Cache-Control: no-store');
    if (!hash_equals($tokenHash, hash('sha256', (string)$given))) {
        http_response_code(403);
        echo json_encode(['error' => 'forbidden']);
        exit;
    }
    echo json_encode(['count' => count($reviews), 'reviews' => $reviews], JSON_UNESCAPED_UNICODE);
    exit;
}
$msg = '';
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $axes = ['fun' => '面白さ', 'clear' => '分かりやすさ', 'tempo' => 'テンポ', 'contrast' => '素材の対比', 'sound' => '音・SE'];
    $scores = [];
    foreach ($axes as $k => $label) {
        $v = intval($_POST[$k] ?? 0);
        $scores[$k] = max(1, min(5, $v));
    }
    $avg = round(array_sum($scores) / count($scores), 2);
    $reviews[] = [
        'at' => date('Y-m-d H:i'),
        'video_id' => $_POST['video_id'] ?? '',
        'title' => $_POST['title'] ?? '',
        'scores' => $scores,
        'avg' => $avg,
        'verdict' => $_POST['verdict'] ?? '',
        'good' => trim($_POST['good'] ?? ''),
        'fix' => trim($_POST['fix'] ?? ''),
        'next' => trim($_POST['next'] ?? ''),
    ];
    file_put_contents($dataFile, json_encode($reviews, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT), LOCK_EX);
    $msg = '評価を保存しました（平均 ' . $avg . '）';
}
if (($_GET['export'] ?? '') === 'csv') {
    header('Content-Type: text/csv; charset=UTF-8');
    header('Content-Disposition: attachment; filename="video-reviews.csv"');
    echo "\xEF\xBB\xBF";
    $out = fopen('php://output', 'w');
    fputcsv($out, ['日時', '動画', '面白さ', '分かりやすさ', 'テンポ', '素材の対比', '音・SE', '平均', '判定', '良かった点', '直す点', '次に活かすこと']);
    foreach ($reviews as $r) {
        fputcsv($out, [$r['at'], $r['title'], $r['scores']['fun'], $r['scores']['clear'], $r['scores']['tempo'], $r['scores']['contrast'], $r['scores']['sound'], $r['avg'], $r['verdict'], $r['good'], $r['fix'], $r['next']]);
    }
    fclose($out);
    exit;
}
// 動画ごとの最新評価
$latest = [];
foreach ($reviews as $r) $latest[$r['video_id']] = $r;
$axes = ['fun' => '面白さ', 'clear' => '分かりやすさ', 'tempo' => 'テンポ', 'contrast' => '素材の対比', 'sound' => '音・SE'];
$verdicts = ['投稿OK', '要修正', '没'];
function h($s) { return htmlspecialchars((string)$s, ENT_QUOTES, 'UTF-8'); }
?>
<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>動画評価・PDCA管理</title>
<style>
body{font-family:sans-serif;margin:0;background:#111;color:#eee}
header{background:#000;padding:14px 16px;position:sticky;top:0;z-index:5}
header h1{font-size:19px;margin:0}
header a{color:#0ff;font-size:14px}
main{max-width:760px;margin:0 auto;padding:14px}
.msg{background:#064;color:#fff;padding:10px 14px;border-radius:8px;margin-bottom:12px}
.card{background:#1d1d1d;border-radius:12px;padding:14px;margin-bottom:18px}
.card h2{font-size:17px;margin:0 0 4px}
.note{color:#aaa;font-size:13px;margin-bottom:10px}
video{width:100%;max-height:62vh;background:#000;border-radius:8px}
.badge{display:inline-block;background:#333;border-radius:99px;padding:2px 10px;font-size:12px;margin-left:6px}
.badge.ok{background:#065f46}.badge.fix{background:#92400e}.badge.ng{background:#7f1d1d}
.axis{margin:12px 0}
.axis .label{font-weight:bold;margin-bottom:6px}
.stars{display:flex;gap:6px}
.stars label{flex:1;text-align:center;background:#2a2a2a;border-radius:8px;padding:10px 0;cursor:pointer;font-size:17px}
.stars input{display:none}
.stars label:has(input:checked){background:#f59e0b;color:#000;font-weight:bold}
.verdict{display:flex;gap:6px;margin:12px 0}
.verdict label{flex:1;text-align:center;background:#2a2a2a;border-radius:8px;padding:12px 0;cursor:pointer;font-weight:bold}
.verdict input{display:none}
.verdict label:has(input:checked){background:#0ea5e9;color:#000}
textarea{width:100%;box-sizing:border-box;background:#2a2a2a;color:#eee;border:1px solid #444;border-radius:8px;padding:10px;margin:5px 0 10px;font-size:15px}
button{width:100%;background:#f59e0b;color:#000;border:0;border-radius:8px;padding:14px;font-size:17px;font-weight:bold;cursor:pointer}
table{width:100%;border-collapse:collapse;font-size:13px}
td,th{border-bottom:1px solid #333;padding:7px 5px;text-align:left;vertical-align:top}
.summary{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px}
.summary div{background:#1d1d1d;border-radius:10px;padding:10px 14px;flex:1;min-width:100px;text-align:center}
.summary b{font-size:22px;display:block}
</style></head><body>
<header><h1>動画評価・PDCA管理</h1>
<a href="../">管理トップ</a>　<a href="?export=csv">評価CSVをダウンロード</a></header>
<main>
<?php if ($msg): ?><div class="msg"><?= h($msg) ?></div><?php endif; ?>
<div class="summary">
<div><b><?= count($videos) ?></b>評価対象</div>
<div><b><?= count($reviews) ?></b>評価件数</div>
<div><b><?= count(array_filter($latest, fn($r) => $r['verdict'] === '投稿OK')) ?></b>投稿OK</div>
<div><b><?= $reviews ? round(array_sum(array_column($reviews, 'avg')) / count($reviews), 2) : '-' ?></b>平均スコア</div>
</div>

<?php foreach ($videos as $v): $l = $latest[$v['id']] ?? null; ?>
<section class="card">
<h2>No.<?= h($v['no']) ?> <?= h($v['title']) ?>
<?php if ($l): ?><span class="badge <?= $l['verdict'] === '投稿OK' ? 'ok' : ($l['verdict'] === '没' ? 'ng' : 'fix') ?>"><?= h($l['verdict']) ?> 平均<?= h($l['avg']) ?></span>
<?php else: ?><span class="badge">未評価</span><?php endif; ?></h2>
<div class="note"><?= h($v['note']) ?></div>
<video controls playsinline preload="metadata" src="<?= h($v['file']) ?>"></video>
<form method="post">
<input type="hidden" name="video_id" value="<?= h($v['id']) ?>">
<input type="hidden" name="title" value="<?= h($v['title']) ?>">
<?php foreach ($axes as $k => $label): ?>
<div class="axis"><div class="label"><?= h($label) ?></div><div class="stars">
<?php for ($i = 1; $i <= 5; $i++): ?>
<label><input type="radio" name="<?= $k ?>" value="<?= $i ?>" <?= ($l && $l['scores'][$k] === $i) || (!$l && $i === 3) ? 'checked' : '' ?>><?= $i ?></label>
<?php endfor; ?>
</div></div>
<?php endforeach; ?>
<div class="verdict">
<?php foreach ($verdicts as $vd): ?>
<label><input type="radio" name="verdict" value="<?= h($vd) ?>" <?= ($l && $l['verdict'] === $vd) || (!$l && $vd === '要修正') ? 'checked' : '' ?>><?= h($vd) ?></label>
<?php endforeach; ?>
</div>
<textarea name="good" rows="2" placeholder="良かった点"><?= h($l['good'] ?? '') ?></textarea>
<textarea name="fix" rows="2" placeholder="直す点（具体的に）"><?= h($l['fix'] ?? '') ?></textarea>
<textarea name="next" rows="2" placeholder="次に活かすこと（型への反映）"><?= h($l['next'] ?? '') ?></textarea>
<button type="submit">評価を保存</button>
</form>
</section>
<?php endforeach; ?>

<section class="card"><h2>評価履歴</h2>
<?php if (!$reviews): ?><p class="note">まだ評価がありません。</p><?php else: ?>
<table><tr><th>日時</th><th>動画</th><th>平均</th><th>判定</th><th>直す点</th></tr>
<?php foreach (array_reverse($reviews) as $r): ?>
<tr><td><?= h($r['at']) ?></td><td><?= h($r['title']) ?></td><td><?= h($r['avg']) ?></td><td><?= h($r['verdict']) ?></td><td><?= h($r['fix']) ?></td></tr>
<?php endforeach; ?></table><?php endif; ?>
</section>
</main></body></html>
