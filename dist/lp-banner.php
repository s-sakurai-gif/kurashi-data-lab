<?php
// LP banner generator: crafted SVG banner (gradient + decoration + typography).
// Query: title, sub, badge, color (hex, e.g. f3a847), w, h. Public but noindex.
header('Content-Type: image/svg+xml; charset=utf-8');
header('X-Robots-Tag: noindex, nofollow');
header('Cache-Control: public, max-age=86400');

function esc($s) { return htmlspecialchars((string)$s, ENT_QUOTES, 'UTF-8'); }
function clampi($v, $min, $max, $def) {
    $v = intval($v ?? $def);
    return max($min, min($max, $v));
}
function shade($hex, $f) {
    $r = hexdec(substr($hex, 0, 2)); $g = hexdec(substr($hex, 2, 2)); $b = hexdec(substr($hex, 4, 2));
    if ($f >= 0) { $r += (255 - $r) * $f; $g += (255 - $g) * $f; $b += (255 - $b) * $f; }
    else { $r *= (1 + $f); $g *= (1 + $f); $b *= (1 + $f); }
    return sprintf('#%02x%02x%02x', (int)$r, (int)$g, (int)$b);
}
function wrap_jp($text, $per) {
    $lines = []; $len = mb_strlen($text);
    for ($i = 0; $i < $len; $i += $per) { $lines[] = mb_substr($text, $i, $per); }
    return array_slice($lines, 0, 3);
}

$title = mb_substr(trim($_GET['title'] ?? 'タイトル'), 0, 60);
$sub   = mb_substr(trim($_GET['sub'] ?? ''), 0, 80);
$badge = mb_substr(trim($_GET['badge'] ?? ''), 0, 24);
$color = preg_replace('/[^0-9a-fA-F]/', '', $_GET['color'] ?? 'f3a847');
if (strlen($color) !== 6) { $color = 'f3a847'; }
$w = clampi($_GET['w'] ?? null, 300, 1600, 1200);
$h = clampi($_GET['h'] ?? null, 160, 900, 480);

$c0 = shade($color, 0.55); $c1 = '#' . strtolower($color); $c2 = shade($color, -0.28);
$ink = '#26221c';
$pad = (int)($w * 0.055);
$titleSize = (int)max(28, min(64, $w / 15));
$per = max(6, (int)(($w - $pad * 2 - $w * 0.16) / ($titleSize * 0.98)));
$lines = wrap_jp($title, $per);
$lineH = (int)($titleSize * 1.32);
$blockH = count($lines) * $lineH + ($sub !== '' ? 44 : 0) + ($badge !== '' ? 52 : 0);
$y = (int)(($h - $blockH) / 2);

$dots = '';
for ($r = 0; $r < 5; $r++) {
    for ($c = 0; $c < 8; $c++) {
        $dots .= '<circle cx="' . ($w - $pad - $c * 26) . '" cy="' . ($pad + $r * 26)
            . '" r="4" fill="#ffffff" opacity="0.35"/>';
    }
}
$badgeW = $badge !== '' ? (int)(mb_strlen($badge) * 17 + 40) : 0;

echo '<?xml version="1.0" encoding="UTF-8"?>' . "\n";
?>
<svg xmlns="http://www.w3.org/2000/svg" width="<?= $w ?>" height="<?= $h ?>" viewBox="0 0 <?= $w ?> <?= $h ?>" role="img" aria-label="<?= esc($title) ?>">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="<?= $c0 ?>"/><stop offset="0.55" stop-color="<?= $c1 ?>"/><stop offset="1" stop-color="<?= $c2 ?>"/>
</linearGradient>
<linearGradient id="sheen" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#ffffff" stop-opacity="0.35"/><stop offset="0.5" stop-color="#ffffff" stop-opacity="0"/>
</linearGradient>
</defs>
<rect width="<?= $w ?>" height="<?= $h ?>" fill="url(#bg)"/>
<circle cx="<?= (int)($w * 0.92) ?>" cy="<?= (int)(-$h * 0.25) ?>" r="<?= (int)($h * 0.75) ?>" fill="#ffffff" opacity="0.14"/>
<circle cx="<?= (int)($w * 0.86) ?>" cy="<?= (int)($h * 1.12) ?>" r="<?= (int)($h * 0.62) ?>" fill="<?= $ink ?>" opacity="0.10"/>
<polygon points="<?= (int)($w * 0.62) ?>,<?= $h ?> <?= $w ?>,<?= (int)($h * 0.42) ?> <?= $w ?>,<?= $h ?>" fill="#ffffff" opacity="0.10"/>
<?= $dots ?>
<rect width="<?= $w ?>" height="<?= $h ?>" fill="url(#sheen)"/>
<rect x="0" y="<?= $h - 10 ?>" width="<?= $w ?>" height="10" fill="<?= $ink ?>" opacity="0.85"/>
<g font-family="'Hiragino Sans','Hiragino Kaku Gothic ProN','Noto Sans JP',sans-serif">
<?php if ($badge !== ''): ?>
<rect x="<?= $pad ?>" y="<?= $y ?>" width="<?= $badgeW ?>" height="38" rx="19" fill="<?= $ink ?>"/>
<text x="<?= $pad + 20 ?>" y="<?= $y + 26 ?>" font-size="17" font-weight="700" fill="#ffffff" letter-spacing="1"><?= esc($badge) ?></text>
<?php $y += 56; endif; ?>
<rect x="<?= $pad ?>" y="<?= $y + 6 ?>" width="54" height="7" rx="3.5" fill="<?= $ink ?>"/>
<?php $y += 30; foreach ($lines as $i => $line): ?>
<text x="<?= $pad ?>" y="<?= $y + $titleSize + $i * $lineH ?>" font-size="<?= $titleSize ?>" font-weight="900" fill="<?= $ink ?>" letter-spacing="0.5"><?= esc($line) ?></text>
<?php endforeach; $y += count($lines) * $lineH + 14; ?>
<?php if ($sub !== ''): ?>
<text x="<?= $pad ?>" y="<?= $y + 24 ?>" font-size="<?= (int)max(16, $titleSize * 0.42) ?>" font-weight="600" fill="<?= $ink ?>" opacity="0.82"><?= esc($sub) ?></text>
<?php endif; ?>
</g>
<g transform="translate(<?= $w - $pad - 56 ?>,<?= $h - $pad - 56 ?>)">
<circle r="28" fill="<?= $ink ?>"/>
<path d="M-10 0 H12 M4 -9 L13 0 L4 9" stroke="#ffffff" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
</g>
</svg>
