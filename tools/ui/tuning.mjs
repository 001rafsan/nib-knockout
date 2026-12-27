// Pitch of every melodic instrument against equal temperament, in cents.
import { render } from '../../src/audio/sounds.js'; import { mtof } from '../../src/audio/dsp.js';
for (const k of ['santoor@57', 'santoor@62', 'santoor@74', 'santoor@86', 'santoor@90', 'sitar@57', 'sitar@62', 'sitar@74', 'bass@26', 'bass@38', 'flute@74', 'pad@62', 'pad@74']) {
  const { sr, ch } = render(k), x = ch[0], f = mtof(+k.split('@')[1]), a = Math.round(.12 * sr), n = Math.round(1.1 * sr); let best = [0, 0];
  for (let c = -60; c <= 60; c += 1) { const w = 2 * Math.PI * f * 2 ** (c / 1200) / sr; let re = 0, im = 0; for (let i = 0; i < n; i++) { const h = .5 - .5 * Math.cos(2 * Math.PI * i / n), v = x[a + i] * h; re += v * Math.cos(w * i); im += v * Math.sin(w * i); } const m = re * re + im * im; if (m > best[1]) best = [c, m]; }
  console.log(k.padEnd(12), f.toFixed(1) + ' Hz', best[0] + ' cents');
}
