const test = require('node:test');
const assert = require('node:assert');
const path = require('node:path');
const V = require(path.join(__dirname, '../../np_data/p35/src/core.js'));
const SR = 48000;
function sine(db, sec, freq = 1000) {
  const amp = Math.pow(10, db / 20), x = new Float32Array(SR * sec);
  for (let i = 0; i < x.length; i++) x[i] = amp * Math.sin(2 * Math.PI * freq * i / SR);
  return x;
}
test('1: 1kHz -20dBFS のラウドネスは約-23 LUFS', () => {
  const l = V.loudness(sine(-20, 20));
  assert.ok(Math.abs(l - (-23.0)) <= 0.1, `loudness=${l}`);
});
test('2: ゲイン +7dB', () => {
  const g = V.gainDb(-23.0, -16, -20, -1);
  assert.equal(g.db, 7); assert.ok(Math.abs(g.linear - 2.2387) < 0.001);
  assert.equal(g.limited, false);
});
test('3: ピーク制限で +2dB', () => {
  const g = V.gainDb(-23.0, -16, -3, -1);
  assert.equal(g.db, 2); assert.equal(g.limited, true); assert.equal(g.result, -21);
});
test('4: 無音カット 10秒→7.4秒、短い無音は残る', () => {
  const x = new Float32Array(SR * 10);
  for (let i = 0; i < SR * 3.5; i++) x[i] = 0.1 * Math.sin(i);
  for (let i = SR * 6.5; i < x.length; i++) x[i] = 0.1 * Math.sin(i);
  const y = V.trimSilence(x, -45, 1.0, 0.4);
  assert.ok(Math.abs(y.length / SR - 7.4) < 0.02, `len=${y.length / SR}`);
  const x2 = new Float32Array(SR * 5);
  for (let i = 0; i < SR * 2.1; i++) x2[i] = 0.1;
  for (let i = SR * 2.9; i < x2.length; i++) x2[i] = 0.1; // 0.8秒の無音
  assert.equal(V.trimSilence(x2, -45, 1.0, 0.4).length, x2.length);
});
test('5: WAV 16kHz 10秒', () => {
  const bytes = V.encodeWav(new Float32Array(160000), 16000);
  assert.equal(bytes.length, 320044);
  const view = new DataView(bytes.buffer);
  assert.equal(view.getUint32(24, true), 16000);
  assert.equal(view.getUint16(34, true), 16);
  assert.equal(view.getUint32(40, true), 320000);
});
test('7: 強さ0・全offで入力と一致（量子化のみ）', () => {
  const x = sine(-12, 2);
  const r = V.processAudio(x, {denoise:true, strength:0, trim:false, loud:false});
  assert.equal(r.samples.length, x.length);
  for (let i = 0; i < x.length; i += 997) assert.ok(Math.abs(r.samples[i] - x[i]) < 1e-6);
});
test('8: 無音は音量を測れない', () => {
  const r = V.processAudio(new Float32Array(SR * 2),
    {denoise:false, trim:false, loud:true, target:-16, ceil:-1});
  assert.equal(r.before.loudness, null);
  assert.ok(r.notes.some(n => n.includes('測れません')));
  assert.ok(r.samples.every(v => v === 0));
});
test('10: 白色雑音の推定ノイズが下がる', () => {
  let seed = 7; const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648 - 0.5;
  const x = new Float32Array(SR * 5);
  const scale = Math.pow(10, -30 / 20) / 0.2887; // RMS約-30dBFS
  for (let i = 0; i < x.length; i++) x[i] = rnd() * 2 * scale * 0.5;
  const before = V.noiseDb(x);
  const y = V.denoise(x, 1.0);
  const after = V.noiseDb(y);
  assert.ok(after < before - 3, `before=${before} after=${after}`);
});
test('声（正弦波）は大きく欠けない', () => {
  // 静かな区間＋1kHz音の混在で、音の区間のRMSが保たれるか
  const x = new Float32Array(SR * 4);
  let seed = 3; const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648 - 0.5;
  for (let i = 0; i < x.length; i++) {
    x[i] = rnd() * 0.02;
    if (i > SR && i < SR * 3) x[i] += 0.3 * Math.sin(2 * Math.PI * 1000 * i / SR);
  }
  const rms = (a, s, e) => Math.sqrt(a.slice(s, e).reduce((t, v) => t + v * v, 0) / (e - s));
  const y = V.denoise(x, 0.8);
  const ratio = rms(y, SR * 1.5, SR * 2.5) / rms(x, SR * 1.5, SR * 2.5);
  assert.ok(ratio > 0.8, `ratio=${ratio}`);
});
