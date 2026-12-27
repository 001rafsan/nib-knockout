// The PEN FIGHT logotype. Each letter is a pen path; a 38 degree broad nib is swept along it, so the
// thicks and thins are the ones a real nib makes and the word can be written live.
import { s, clock } from './dom.js';
import { wave } from './ink.js';

const NIB = 38 * Math.PI / 180, SLANT = .13;
const cub = (a, b, c, d, t) => { const u = 1 - t; return u * u * u * a + 3 * u * u * t * b + 3 * u * t * t * c + t * t * t * d; };
function sample(str) { // "x y C x y x y x y ..." with L for straight runs, absolute
  const tk = str.trim().split(/\s+/); let p = [+tk[0], +tk[1]], m = 'L'; const out = [p]; let i = 2;
  while (i < tk.length) {
    if (/[CL]/.test(tk[i])) { m = tk[i++]; continue; }
    const v = tk.slice(i, i + (m === 'C' ? 6 : 2)).map(Number); i += v.length;
    const e = v.slice(-2), n = Math.max(6, Math.round((Math.hypot(e[0] - p[0], e[1] - p[1]) + (m === 'C' ? 20 : 0)) / 2.6));
    for (let k = 1; k <= n; k++) { const t = k / n; out.push(m === 'C' ? [cub(p[0], v[0], v[2], v[4], t), cub(p[1], v[1], v[3], v[5], t)] : [p[0] + (e[0] - p[0]) * t, p[1] + (e[1] - p[1]) * t]); }
    p = e;
  }
  return out;
}
// Strokes: [path, nib width factor]
const G = {
  P: ['12 -90 C 16 -62 12 -28 5 6 C 3 14 -4 16 -10 11', '-12 -78 C 4 -100 72 -112 74 -72 C 75 -42 36 -34 16 -42'],
  E: ['60 -88 C 34 -104 10 -96 12 -74 C 13 -58 28 -53 44 -54', '30 -53 C 8 -50 0 -34 4 -17 C 9 6 46 4 66 -14'],
  N: ['6 5 C 14 -22 17 -58 17 -92', '6 -88 C 12 -98 20 -98 26 -86 C 38 -58 52 -28 70 2', '70 2 C 70 -36 72 -76 82 -98 C 87 -108 98 -108 104 -101'],
  F: ['16 -90 C 20 -56 14 -18 4 14 C 0 25 -13 26 -19 17', '-12 -76 C 6 -104 40 -88 62 -92 C 78 -94 88 -100 94 -110', '2 -46 C 18 -52 38 -48 56 -54'],
  G: ['78 -80 C 62 -108 6 -100 4 -44 C 3 4 50 12 72 -12', '46 -42 C 58 -46 72 -45 86 -47', '74 -44 C 76 -18 72 8 62 26'],
  H: ['15 -98 C 18 -62 12 -24 6 5', '2 -46 C 26 -56 54 -46 82 -54', '78 -104 C 72 -66 70 -28 74 -6 C 76 5 86 5 94 -4'],
  T: ['-14 -78 C 4 -106 48 -86 86 -92 C 128 -98 152 -96 186 -122', '46 -90 C 50 -56 46 -20 38 2 C 35 10 27 12 20 7'],
};
function letter(ch, ox, oy, k, seed) {
  return G[ch].map((d, si) => {
    const pts = sample(d).map(([x, y]) => [ox + (x - y * SLANT) * k, oy + y * k]), n = pts.length, w = wave(seed + si * 13), quads = [];
    const nib = i => { const u = i / (n - 1), a = NIB + .05 * w(u * 4), v = 8.7 * k * Math.min(1, .62 + u * 5) * Math.min(1, .5 + (1 - u) * 4.5) * (1 + .05 * w(u * 14)); return [Math.cos(a) * v, -Math.sin(a) * v]; };
    let len = 0;
    for (let i = 0; i < n - 1; i++) {
      const a = pts[i], b = pts[i + 1], p = nib(i), q = nib(i + 1); len += Math.hypot(b[0] - a[0], b[1] - a[1]);
      let c = [[a[0] - p[0], a[1] - p[1]], [a[0] + p[0], a[1] + p[1]], [b[0] + q[0], b[1] + q[1]], [b[0] - q[0], b[1] - q[1]]];
      let area = 0; for (let j = 0; j < 4; j++) { const e = c[j], g = c[(j + 1) % 4]; area += e[0] * g[1] - g[0] * e[1]; }
      if (area < 0) c.reverse(); // same winding everywhere, so overlaps never cancel
      quads.push('M' + c.map(v => v[0].toFixed(1) + ' ' + v[1].toFixed(1)).join('L') + 'Z');
    }
    return { quads, len };
  });
}
/** Ballpoint standing in for the I: tip down, clip to the right. Origin at the tip. */
const PEN = `<path d="M0 0 L-2.2 -7 L-7.4 -25 L7.4 -25 L2.2 -7Z"/><path d="M-8 -27.6 H8 L8.8 -64 H-8.8Z"/><path d="M-8.8 -66.6 H8.8 L7.6 -116 Q7.2 -119.5 4 -119.5 H-4 Q-7.2 -119.5 -7.6 -116Z"/><path d="M-3.4 -122 H3.4 V-130 Q3.4 -132 1.6 -132 H-1.6 Q-3.4 -132 -3.4 -130Z"/><path d="M11 -112 Q14.6 -112 14.4 -108 L13 -76 Q12.6 -72.6 11 -76Z"/>`;

/** Returns {el, write(ms) -> stops when done, finish()}. Two lines unless wide is set. */
export function logotype({ wide = false } = {}) {
  const S = 1.32, y1 = wide ? 170 : 150, y2 = wide ? 170 : 318, x2 = wide ? 440 : 0, x1 = wide ? 0 : 74;
  const L = [['P', 24 + x1, y1], ['E', 128 + x1, y1], ['N', 226 + x1, y1], ['F', x2 + 30, y2], ['G', x2 + 192, y2], ['H', x2 + 316, y2], ['T', x2 + 446, y2]];
  const penX = x2 + 146, box = wide ? '0 0 1150 230' : '-8 -4 716 362';
  const el = s('svg', { viewBox: box, class: 'pf-logo', role: 'img', 'aria-label': 'Pen Fight' });
  const strokes = [];
  L.forEach(([c, x, y], i) => letter(c, x, y, S, i * 31 + 7).forEach(o => { const p = s('path', { fill: 'currentColor', stroke: 'currentColor', 'stroke-width': 1.5, 'stroke-linejoin': 'round' }); el.append(p); strokes.push({ ...o, p, L: i }); }));
  const pen = s('g', { class: 'pf-logo-pen' }), rock = s('g'); rock.innerHTML = PEN; pen.append(rock); el.append(pen);
  const setPen = (a, dy, o) => { pen.setAttribute('transform', `translate(${penX} ${y2 + 2 + dy}) scale(1.13)`); rock.setAttribute('transform', `rotate(${a.toFixed(2)})`); pen.setAttribute('opacity', o); };
  const REST = 15;
  let stop = () => {};
  const finish = () => { stop(); strokes.forEach(k => k.p.setAttribute('d', k.quads.join(''))); setPen(REST, 0, 1); };
  function write(ms = 2300, done) {
    stop(); const gap = 34, total = strokes.reduce((a, k) => a + k.len + gap, 0); strokes.forEach(k => k.p.setAttribute('d', '')); setPen(0, 0, 0);
    let t = 0;
    stop = clock.each(dt => {
      t += dt; let at = Math.min(1, t / ms) * total;
      for (const k of strokes) { const u = Math.max(0, Math.min(1, at / k.len)), e = u < 1 ? u * u * (3 - 2 * u) * .5 + u * .5 : 1, n = Math.round(e * k.quads.length); if (n !== k.n) { k.p.setAttribute('d', k.quads.slice(0, n).join('')); k.n = n; } at -= k.len + gap; }
      // The pen drops in upright, then is knocked over and settles against the G.
      const q = (t - ms * .78) / 1000;
      if (q > 0) { const drop = Math.min(1, q / .2), k = q - .42; const a = k > 0 ? REST * (1 - Math.exp(-k * 5.5) * Math.cos(k * 15)) : 0; setPen(a, -46 * (1 - drop) ** 2, Math.min(1, q / .1)); }
      if (t > ms + 1500) { finish(); done?.(); }
    });
  }
  finish();
  return { el, write, finish };
}
