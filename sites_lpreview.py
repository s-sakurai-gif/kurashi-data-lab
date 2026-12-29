# LP review / PDCA admin (Basic auth under /admin/lp-review/).
# Reviews + industry tags stored outside public_html; jobs read from lp-jobs/.
REVIEW_PHP = r"""<?php
// LP＋ステップメール 評価・PDCA管理 (admin Basic認証配下)
// 評価データは public_html の外に保存し、rsync --delete の影響を受けない
$root = dirname(__DIR__, 3);            // kurashidatalab.com/
$jobsDir = $root . '/lp-jobs';
$dataFile = $root . '/lp-review-data.json';
$knowledgeFile = __DIR__ . '/knowledge.json';
$AXES = ['copy' => 'コピー', 'design' => 'デザイン', 'cta' => 'CTA', 'kv' => 'KV画像', 'mail' => 'ステップメール'];
$VERDICTS = ['採用OK', '要修正', '没'];
$INDUSTRIES = ['物販', '教育・講座', '情報商材', 'BtoBサービス', '健康食品', '化粧品', '医療・美容', 'その他'];
function h($s) { return htmlspecialchars((string)$s, ENT_QUOTES, 'UTF-8'); }
function load_json($f, $def) {
    if (!is_file($f)) return $def;
    $d = json_decode(file_get_contents($f), true);
    return is_array($d) ? $d : $def;
}
$data = load_json($dataFile, ['reviews' => [], 'tags' => []]);
$reviews = $data['reviews'] ?? [];
$tags = $data['tags'] ?? [];
$knowledge = load_json($knowledgeFile, ['industries' => []]);

// ---- jobs ----
$jobs = [];
foreach (glob($jobsDir . '/*.json') ?: [] as $f) {
    if (strpos(basename($f), 'rl_') === 0) continue;
    $j = load_json($f, null);
    if (!$j || empty($j['id'])) continue;
    $j['_industry'] = $tags[$j['id']] ?? ($j['inputs']['f-cat'] ?? 'その他');
    $j['_title'] = trim((string)($j['inputs']['f-name'] ?? '')) ?: ('ジョブ ' . $j['id']);
    $jobs[] = $j;
}
usort($jobs, fn($a, $b) => ($b['created'] ?? 0) <=> ($a['created'] ?? 0));
$jobById = [];
foreach ($jobs as $j) $jobById[$j['id']] = $j;
$latest = [];
foreach ($reviews as $r) $latest[$r['job_id']] = $r;

// ---- learning aggregation (industry laws from reviews) ----
function aggregate($reviews, $axes) {
    $by = [];
    foreach ($reviews as $r) {
        $ind = $r['industry'] ?? 'その他';
        if (!isset($by[$ind])) $by[$ind] = ['n' => 0, 'axis_sum' => [], 'verdicts' => [], 'good' => [], 'fix' => [], 'next' => []];
        $by[$ind]['n']++;
        foreach ($axes as $k => $label) $by[$ind]['axis_sum'][$k] = ($by[$ind]['axis_sum'][$k] ?? 0) + ($r['scores'][$k] ?? 0);
        $by[$ind]['verdicts'][$r['verdict']] = ($by[$ind]['verdicts'][$r['verdict']] ?? 0) + 1;
        if (($r['avg'] ?? 0) >= 4 && trim($r['good'] ?? '') !== '') $by[$ind]['good'][] = $r['good'];
        if (($r['avg'] ?? 0) <= 3 && trim($r['fix'] ?? '') !== '') $by[$ind]['fix'][] = $r['fix'];
        if (trim($r['next'] ?? '') !== '') $by[$ind]['next'][] = $r['next'];
    }
    foreach ($by as $ind => $v) {
        $avg = [];
        foreach ($axes as $k => $label) $avg[$k] = $v['n'] ? round($v['axis_sum'][$k] / $v['n'], 2) : null;
        $by[$ind]['axis_avg'] = $avg;
        unset($by[$ind]['axis_sum']);
        // 評価が少ないうちは効きを弱く: weight = n/(n+5) (n=5で0.5, n=15で0.75)
        $by[$ind]['weight'] = round($v['n'] / ($v['n'] + 5), 2);
        foreach (['good', 'fix', 'next'] as $k) $by[$ind][$k] = array_slice(array_reverse($by[$ind][$k]), 0, 10);
    }
    return $by;
}
$learned = aggregate($reviews, $AXES);

$msg = '';
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $jobId = preg_replace('/[^a-f0-9]/', '', $_POST['job_id'] ?? '');
    if ($jobId && isset($jobById[$jobId])) {
        $industry = in_array($_POST['industry'] ?? '', $INDUSTRIES, true) ? $_POST['industry'] : 'その他';
        $tags[$jobId] = $industry;
        if (($_POST['action'] ?? '') === 'review') {
            $scores = [];
            foreach ($AXES as $k => $label) $scores[$k] = max(1, min(5, intval($_POST[$k] ?? 3)));
            $avg = round(array_sum($scores) / count($scores), 2);
            $reviews[] = [
                'at' => date('Y-m-d H:i'), 'job_id' => $jobId,
                'title' => $jobById[$jobId]['_title'], 'industry' => $industry,
                'scores' => $scores, 'avg' => $avg,
                'verdict' => in_array($_POST['verdict'] ?? '', $VERDICTS, true) ? $_POST['verdict'] : '要修正',
                'good' => trim($_POST['good'] ?? ''), 'fix' => trim($_POST['fix'] ?? ''),
                'next' => trim($_POST['next'] ?? ''),
            ];
            $msg = '評価を保存しました（平均 ' . $avg . '）。業種別法則に反映されます。';
        } else {
            $msg = '業種タグを保存しました。';
        }
        file_put_contents($dataFile, json_encode(['reviews' => $reviews, 'tags' => $tags],
            JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT), LOCK_EX);
        $latest = [];
        foreach ($reviews as $r) $latest[$r['job_id']] = $r;
        $learned = aggregate($reviews, $AXES);
        foreach ($jobs as $i => $j) $jobs[$i]['_industry'] = $tags[$j['id']] ?? $j['_industry'];
    }
}

if (($_GET['export'] ?? '') === 'csv') {
    header('Content-Type: text/csv; charset=UTF-8');
    header('Content-Disposition: attachment; filename="lp-reviews.csv"');
    echo "\xEF\xBB\xBF";
    $out = fopen('php://output', 'w');
    fputcsv($out, array_merge(['日時', 'ジョブID', '商品名', '業種'], array_values($AXES), ['平均', '判定', '良かった点', '直す点', '次に活かすこと']));
    foreach ($reviews as $r) {
        $row = [$r['at'], $r['job_id'], $r['title'], $r['industry']];
        foreach ($AXES as $k => $label) $row[] = $r['scores'][$k] ?? '';
        fputcsv($out, array_merge($row, [$r['avg'], $r['verdict'], $r['good'], $r['fix'], $r['next']]));
    }
    fclose($out);
    exit;
}
if (($_GET['export'] ?? '') === 'knowledge') {
    header('Content-Type: application/json; charset=utf-8');
    echo json_encode(['initial' => $knowledge['industries'] ?? [], 'learned' => $learned],
        JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT);
    exit;
}

$view = $_GET['view'] ?? 'list';
$selId = preg_replace('/[^a-f0-9]/', '', $_GET['job'] ?? '');
$sel = $selId && isset($jobById[$selId]) ? $jobById[$selId] : null;
$filterInd = $_GET['industry'] ?? '';
?>
<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>LP評価・PDCA管理</title>
<style>
body{font-family:sans-serif;margin:0;background:#111;color:#eee}
header{background:#000;padding:14px 16px;position:sticky;top:0;z-index:5}
header h1{font-size:19px;margin:0 0 6px}
header a{color:#0ff;font-size:14px;margin-right:14px}
main{max-width:900px;margin:0 auto;padding:14px}
.msg{background:#064;color:#fff;padding:10px 14px;border-radius:8px;margin-bottom:12px}
.card{background:#1d1d1d;border-radius:12px;padding:14px;margin-bottom:16px}
.card h2{font-size:17px;margin:0 0 6px}
.note{color:#aaa;font-size:13px}
.badge{display:inline-block;background:#333;border-radius:99px;padding:2px 10px;font-size:12px;margin-left:6px}
.badge.ok{background:#065f46}.badge.fix{background:#92400e}.badge.ng{background:#7f1d1d}.badge.ind{background:#1e3a5f}
.summary{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px}
.summary div{background:#1d1d1d;border-radius:10px;padding:10px 14px;flex:1;min-width:100px;text-align:center}
.summary b{font-size:22px;display:block}
table{width:100%;border-collapse:collapse;font-size:14px}
td,th{border-bottom:1px solid #333;padding:8px 6px;text-align:left;vertical-align:top}
a{color:#7dd3fc}
iframe{width:100%;height:70vh;border:1px solid #444;border-radius:8px;background:#fff}
.axis{margin:12px 0}.axis .label{font-weight:bold;margin-bottom:6px}
.stars{display:flex;gap:6px}
.stars label{flex:1;text-align:center;background:#2a2a2a;border-radius:8px;padding:10px 0;cursor:pointer;font-size:17px}
.stars input{display:none}
.stars label:has(input:checked){background:#f59e0b;color:#000;font-weight:bold}
.verdict{display:flex;gap:6px;margin:12px 0}
.verdict label{flex:1;text-align:center;background:#2a2a2a;border-radius:8px;padding:12px 0;cursor:pointer;font-weight:bold}
.verdict input{display:none}
.verdict label:has(input:checked){background:#0ea5e9;color:#000}
textarea,select{width:100%;box-sizing:border-box;background:#2a2a2a;color:#eee;border:1px solid #444;border-radius:8px;padding:10px;margin:5px 0 10px;font-size:15px}
button{background:#f59e0b;color:#000;border:0;border-radius:8px;padding:14px 28px;font-size:16px;font-weight:bold;cursor:pointer}
.filters a{margin-right:10px;font-size:14px}
ul{margin:4px 0 10px;padding-left:20px}li{margin:3px 0;font-size:14px}
.weight{color:#f59e0b;font-weight:bold}
</style></head><body>
<header><h1>LP＋ステップメール 評価・PDCA管理</h1>
<a href="../">管理トップ</a><a href="../lp-stepmail/">生成ツール</a><a href="./">生成物一覧</a>
<a href="?view=knowledge">業種別法則</a><a href="?export=csv">評価CSV</a><a href="?export=knowledge">法則JSON</a></header>
<main>
<?php if ($msg): ?><div class="msg"><?= h($msg) ?></div><?php endif; ?>

<?php if ($view === 'knowledge'): ?>
<p class="note">初期ナレッジ（Claude Code側ナレッジから抽出した型）に、評価から学習した法則を重ねます。
学習の効き weight = 評価数/(評価数+5)。評価が少ない業種は参考程度に留め、生成時は初期ナレッジを優先します。</p>
<?php $common = $knowledge['common'] ?? null; if ($common): ?>
<section class="card"><h2>共通型（全業種）<span class="badge ind">業種別型と矛盾する場合は業種別を優先</span></h2>
<?php foreach (['appeal' => '訴求', 'structure' => '構成', 'design' => 'デザイン', 'cta' => 'CTA', 'kv' => 'KV被写体', 'mail' => 'ステップメール', 'avoid' => '避けること'] as $kk => $kl): if (!empty($common[$kk])): ?>
<b><?= h($kl) ?></b><ul><?php foreach ((array)$common[$kk] as $item): ?><li><?= h($item) ?></li><?php endforeach; ?></ul>
<?php endif; endforeach; ?>
</section>
<?php endif; ?>
<?php foreach ($INDUSTRIES as $ind): $k = $knowledge['industries'][$ind] ?? null; $l = $learned[$ind] ?? null; ?>
<section class="card"><h2><?= h($ind) ?>
<?php if ($l): ?><span class="badge ind">評価<?= $l['n'] ?>件</span> <span class="weight">weight <?= $l['weight'] ?></span>
<?php else: ?><span class="badge">評価なし（初期ナレッジのみ）</span><?php endif; ?></h2>
<?php if ($l): ?>
<p class="note">軸平均: <?php foreach ($AXES as $ak => $al): ?><?= h($al) ?> <?= $l['axis_avg'][$ak] ?>　<?php endforeach; ?>
判定: <?php foreach ($l['verdicts'] as $vd => $c): ?><?= h($vd) ?> <?= $c ?>件　<?php endforeach; ?></p>
<?php if ($l['good']): ?><b>高評価で効いた点</b><ul><?php foreach ($l['good'] as $g): ?><li><?= h($g) ?></li><?php endforeach; ?></ul><?php endif; ?>
<?php if ($l['fix']): ?><b>低評価の直す点</b><ul><?php foreach ($l['fix'] as $g): ?><li><?= h($g) ?></li><?php endforeach; ?></ul><?php endif; ?>
<?php if ($l['next']): ?><b>次に活かすこと</b><ul><?php foreach ($l['next'] as $g): ?><li><?= h($g) ?></li><?php endforeach; ?></ul><?php endif; ?>
<?php endif; ?>
<?php if ($k): foreach (['appeal' => '訴求', 'structure' => '構成', 'design' => 'デザイン', 'cta' => 'CTA', 'kv' => 'KV被写体', 'mail' => 'ステップメール', 'avoid' => '避けること'] as $kk => $kl): if (!empty($k[$kk])): ?>
<b><?= h($kl) ?></b><ul><?php foreach ((array)$k[$kk] as $item): ?><li><?= h($item) ?></li><?php endforeach; ?></ul>
<?php endif; endforeach; ?>
<p class="note">根拠: <?= h($k['source'] ?? '') ?></p>
<?php else: ?><p class="note">初期ナレッジ未登録</p><?php endif; ?>
</section>
<?php endforeach; ?>

<?php elseif ($sel): $l = $latest[$sel['id']] ?? null; ?>
<section class="card">
<h2><?= h($sel['_title']) ?><span class="badge ind"><?= h($sel['_industry']) ?></span>
<?php if ($l): ?><span class="badge <?= $l['verdict'] === '採用OK' ? 'ok' : ($l['verdict'] === '没' ? 'ng' : 'fix') ?>"><?= h($l['verdict']) ?> 平均<?= h($l['avg']) ?></span>
<?php else: ?><span class="badge">未評価</span><?php endif; ?></h2>
<p class="note">作成 <?= date('Y-m-d H:i', $sel['created'] ?? 0) ?> ／ 状態 <?= h($sel['status'] ?? '') ?>
<?php if (!empty($sel['inputs']['f-price'])): ?> ／ 価格 <?= h($sel['inputs']['f-price']) ?>円<?php endif; ?>
<?php if (!empty($sel['inputs']['f-target'])): ?> ／ ターゲット <?= h($sel['inputs']['f-target']) ?><?php endif; ?></p>
<p><a href="../lp-stepmail/mock/<?= h($sel['id']) ?>/" target="_blank">LPを別タブで開く</a>　
<a href="../lp-stepmail/mock/<?= h($sel['id']) ?>/stepmail.html" target="_blank">ステップメール原稿</a></p>
<?php if (($sel['status'] ?? '') === 'done'): ?>
<iframe src="../lp-stepmail/mock/<?= h($sel['id']) ?>/" title="LPプレビュー"></iframe>
<?php else: ?><p class="note">生成完了前です。</p><?php endif; ?>
</section>
<section class="card"><h2>評価入力</h2>
<form method="post">
<input type="hidden" name="action" value="review">
<input type="hidden" name="job_id" value="<?= h($sel['id']) ?>">
<label>業種<select name="industry">
<?php foreach ($INDUSTRIES as $ind): ?><option <?= $ind === $sel['_industry'] ? 'selected' : '' ?>><?= h($ind) ?></option><?php endforeach; ?>
</select></label>
<?php foreach ($AXES as $k => $label): ?>
<div class="axis"><div class="label"><?= h($label) ?></div><div class="stars">
<?php for ($i = 1; $i <= 5; $i++): ?>
<label><input type="radio" name="<?= $k ?>" value="<?= $i ?>" <?= ($l && ($l['scores'][$k] ?? 3) === $i) || (!$l && $i === 3) ? 'checked' : '' ?>><?= $i ?></label>
<?php endfor; ?></div></div>
<?php endforeach; ?>
<div class="verdict">
<?php foreach ($VERDICTS as $vd): ?>
<label><input type="radio" name="verdict" value="<?= h($vd) ?>" <?= ($l && $l['verdict'] === $vd) || (!$l && $vd === '要修正') ? 'checked' : '' ?>><?= h($vd) ?></label>
<?php endforeach; ?></div>
<label>良かった点<textarea name="good" rows="2"><?= h($l['good'] ?? '') ?></textarea></label>
<label>直す点<textarea name="fix" rows="2"><?= h($l['fix'] ?? '') ?></textarea></label>
<label>次に活かすこと（業種の法則として学習）<textarea name="next" rows="2"><?= h($l['next'] ?? '') ?></textarea></label>
<button type="submit">評価を保存</button>
</form></section>
<?php $hist = array_reverse(array_filter($reviews, fn($r) => $r['job_id'] === $sel['id'])); if ($hist): ?>
<section class="card"><h2>評価履歴</h2><table>
<tr><th>日時</th><th>平均</th><th>判定</th><th>コメント</th></tr>
<?php foreach ($hist as $r): ?><tr><td><?= h($r['at']) ?></td><td><?= h($r['avg']) ?></td><td><?= h($r['verdict']) ?></td>
<td><?= h(trim($r['good'] . ' / ' . $r['fix'] . ' / ' . $r['next'], ' /')) ?></td></tr><?php endforeach; ?>
</table></section>
<?php endif; ?>

<?php else: ?>
<div class="summary">
<div><b><?= count($jobs) ?></b>生成物</div>
<div><b><?= count($reviews) ?></b>評価件数</div>
<div><b><?= count(array_filter($latest, fn($r) => $r['verdict'] === '採用OK')) ?></b>採用OK</div>
<div><b><?= $reviews ? round(array_sum(array_column($reviews, 'avg')) / count($reviews), 2) : '-' ?></b>平均スコア</div>
</div>
<p class="filters">業種:
<a href="./">すべて</a>
<?php foreach ($INDUSTRIES as $ind): ?><a href="?industry=<?= urlencode($ind) ?>"><?= h($ind) ?></a><?php endforeach; ?></p>
<section class="card"><table>
<tr><th>商品名</th><th>業種</th><th>作成</th><th>状態</th><th>最新評価</th><th></th></tr>
<?php foreach ($jobs as $j): if ($filterInd && $j['_industry'] !== $filterInd) continue; $l = $latest[$j['id']] ?? null; ?>
<tr><td><a href="?job=<?= h($j['id']) ?>"><?= h($j['_title']) ?></a></td>
<td><?= h($j['_industry']) ?></td>
<td><?= date('m/d H:i', $j['created'] ?? 0) ?></td>
<td><?= h($j['status'] ?? '') ?></td>
<td><?php if ($l): ?><span class="badge <?= $l['verdict'] === '採用OK' ? 'ok' : ($l['verdict'] === '没' ? 'ng' : 'fix') ?>"><?= h($l['verdict']) ?> <?= h($l['avg']) ?></span>
<?php else: ?><span class="badge">未評価</span><?php endif; ?></td>
<td><a href="?job=<?= h($j['id']) ?>">評価する</a></td></tr>
<?php endforeach; ?>
</table>
<?php if (!$jobs): ?><p class="note">生成物はまだありません。生成ツールからジョブを作成してください。</p><?php endif; ?>
</section>
<?php endif; ?>
</main></body></html>
"""
