// node tools/ui/audio-check.mjs [filter] : renders every sound in the bank and prints peak, RMS, DC, NaN, length, brightness, cost.
import { render, SFX, SPACES } from '../../src/audio/sounds.js'; import { writeFileSync, mkdirSync } from 'node:fs';
const f = process.argv[2] || '', keys = [...Object.keys(SFX).map(k => k + '#0'), ...['murmur', 'buzz', 'roar', 'air', 'birds', 'dream', 'tanpura'].map(k => 'loop_' + k), ...['santoor@74', 'sitar@62', 'bass@38', 'flute@74', 'pad@62', 'na@0', 'tin@0', 'te@0', 'ge@0', 'ke@0', 'kick@0', 'clap@0', 'shaker@0', 'tap@0'], ...Object.keys(SPACES).map(k => 'ir:' + k)].filter(k => k.includes(f));
mkdirSync('tools/ui/out/wav', { recursive: true }); let bad = 0;
for (const k of keys) {
  const t = performance.now(), { sr, ch } = render(k), ms = performance.now() - t; let p = 0, e = 0, dc = 0, nan = 0, d = 0; const x = ch[0], n = x.length;
  for (const c of ch) for (let i = 0; i < n; i++) { const v = c[i]; if (!Number.isFinite(v)) nan++; p = Math.max(p, Math.abs(v)); e += v * v; dc += v; if (i) d += (v - c[i - 1]) ** 2; }
  const rms = Math.sqrt(e / n / ch.length), cen = Math.asin(Math.min(1, Math.sqrt(d / e) / 2)) * sr / Math.PI, seam = k.startsWith('loop') ? Math.abs(x[0] - x[n - 1]).toFixed(3) : ''; dc /= n * ch.length; if (nan || (!k.startsWith('ir') && (p > .95 || p < .05 || Math.abs(dc) > .004))) bad++;
  console.log(k.padEnd(18), `${(n / sr).toFixed(2)}s`.padEnd(8), `pk ${p.toFixed(2)}`, `rms ${(20 * Math.log10(rms)).toFixed(1)}`.padEnd(10), `dc ${dc.toFixed(5)}`, `bright ${Math.round(cen)}Hz`.padEnd(14), `nan ${nan}`, `${ms.toFixed(0)}ms`, seam);
  const b = Buffer.alloc(44 + n * 2 * ch.length); b.write('RIFF', 0); b.writeUInt32LE(b.length - 8, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(ch.length, 22); b.writeUInt32LE(sr, 24); b.writeUInt32LE(sr * 2 * ch.length, 28); b.writeUInt16LE(2 * ch.length, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n * 2 * ch.length, 40);
  for (let i = 0, o = 44; i < n; i++) for (const c of ch) { b.writeInt16LE(Math.round(Math.max(-1, Math.min(1, c[i])) * 32767), o); o += 2; } writeFileSync(`tools/ui/out/wav/${k.replace(/[#@:]/g, '_')}.wav`, b);
}
console.log(bad ? `${bad} PROBLEM(S)` : 'all fine');
