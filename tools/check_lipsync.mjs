// 口パク接合の単体チェック（ブラウザなしで出来る範囲）
// 仮音声を ffmpeg で 48kHz f32 に展開し、stub の AnalyserNode 経由で
// keshin/js/lipsync.js の createLipSyncFromAnalyser() に流して、
// 「文の区間では vol が上がり、無音区間では下がる」ことを確かめる。
// 使い方: node tools/check_lipsync.mjs   （ffmpeg が必要）
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const F32 = path.join(tmpdir(), 'poc_check_audio.f32');
execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', path.join(ROOT, 'audio/2026-12-01-ja.mp3'),
  '-ac', '1', '-ar', '48000', '-f', 'f32le', F32]);
const { createLipSyncFromAnalyser } = await import(path.join(ROOT, 'keshin/js/lipsync.js'));

const raw = readFileSync(F32);
const samples = new Float32Array(raw.buffer, raw.byteOffset, raw.byteLength / 4);
const SR = 48000, WIN = 2048, stepSec = WIN / SR;
let cursor = 0, fakeNow = 0;
globalThis.performance = { now: () => fakeNow }; // read() の平滑化は実時間前提なので、時計を音声の進みと合わせる
const stub = { fftSize: WIN, smoothingTimeConstant: 0,
  getFloatTimeDomainData(buf) { for (let i = 0; i < WIN; i++) buf[i] = samples[cursor + i] || 0; cursor += WIN; } };
const ls = createLipSyncFromAnalyser(stub, SR, { gate: 0.012, gain: 1, scale: 1.15, centers: null });
const ep = JSON.parse(readFileSync(path.join(ROOT, 'episodes/2026-12-01-ja.json'), 'utf8'));
const l0 = ep.lines_timed[0], l1 = ep.lines_timed[1];
let inLine = [], inGap = []; const vowels = {};
for (let step = 0; cursor < samples.length; step++) {
  fakeNow += stepSec * 1000;
  const r = ls.read(); const t = step * stepSec;
  if (t >= l0.start + 0.3 && t <= l0.end - 0.3) { inLine.push(r.vol);
    if (r.vol > 0.1) { const top = Object.entries(r.w).sort((a, b) => b[1] - a[1])[0][0]; vowels[top] = (vowels[top] || 0) + 1; } }
  if (t >= l1.end + 0.4 && t <= l1.end + 0.9) inGap.push(r.vol);
}
const avg = (a) => a.length ? a.reduce((x, y) => x + y, 0) / a.length : 0;
console.log('文の区間の平均vol:', avg(inLine).toFixed(3), '/ 無音区間:', avg(inGap).toFixed(3), '/ 母音の最頻出:', JSON.stringify(vowels));
console.log(avg(inLine) > 0.5 && avg(inGap) < 0.1 && Object.keys(vowels).length >= 2 ? 'PASS' : 'CHECK');
