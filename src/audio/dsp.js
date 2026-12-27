// Pure signal code: no WebAudio, no DOM. Runs in the worker, on the main thread and in node (tools/ui/audio-check.mjs).
export const TAU = Math.PI * 2;
export function rng(seed = 1) { let a = (seed * 2654435761) >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export const hash = s => { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h >>> 0; };
export const buf = (sec, sr) => new Float32Array(Math.max(1, Math.round(sec * sr)));
export const mix = (r, a, b) => a + r() * (b - a);
export const mtof = m => 440 * 2 ** ((m - 69) / 12);

/** RBJ biquad with changeable coefficients. */
export class Biquad {
  constructor(sr) { this.sr = sr; this.z1 = this.z2 = 0; }
  set(type, f, q = .707, db = 0) {
    const w = TAU * Math.min(f, this.sr * .48) / this.sr, c = Math.cos(w), al = Math.sin(w) / (2 * q); let b0, b1, b2, a0 = 1 + al, a1 = -2 * c, a2 = 1 - al;
    if (type === 'lp') { b1 = 1 - c; b0 = b2 = b1 / 2; } else if (type === 'hp') { b1 = -(1 + c); b0 = b2 = -b1 / 2; } else if (type === 'bp') { b0 = al; b1 = 0; b2 = -al; }
    else { const A = 10 ** (db / 40); b0 = 1 + al * A; b1 = -2 * c; b2 = 1 - al * A; a0 = 1 + al / A; a2 = 1 - al / A; }
    this.b0 = b0 / a0; this.b1 = b1 / a0; this.b2 = b2 / a0; this.a1 = a1 / a0; this.a2 = a2 / a0; return this;
  }
  run(x) { const y = this.b0 * x + this.z1; this.z1 = this.b1 * x - this.a1 * y + this.z2; this.z2 = this.b2 * x - this.a2 * y; return y; }
}
export function filt(b, sr, type, f, q, db) { const k = new Biquad(sr).set(type, f, q, db); for (let i = 0; i < b.length; i++) b[i] = k.run(b[i]); return b; }
/** Swept filter: f(u) gives the cutoff for u = 0..1. */
export function sweep(b, sr, type, f, q) { const k = new Biquad(sr), n = b.length; for (let i = 0; i < n; i++) { if (i % 32 === 0) k.set(type, f(i / n), typeof q === 'function' ? q(i / n) : q); b[i] = k.run(b[i]); } return b; }
export function noise(sec, sr, r, env = () => 1) { const b = buf(sec, sr), n = b.length; for (let i = 0; i < n; i++) b[i] = (r() * 2 - 1) * env(i / sr, i / n); return b; }
export function add(out, src, at = 0, g = 1) { for (let i = 0, j = Math.max(0, Math.round(at)); i < src.length && j < out.length; i++, j++) out[j] += src[i] * g; return out; }
export const peak = b => { let p = 0; for (let i = 0; i < b.length; i++) p = Math.max(p, Math.abs(b[i])); return p; };
export function finish(ch, to = .8, fadeMs = 6, sr = 44100) { // remove DC, set the peak, fade the tail so nothing clicks
  if (ch instanceof Float32Array) ch = [ch]; let p = 0;
  for (const b of ch) { const k = new Biquad(sr).set('hp', 24, .7); if (!fadeMs) for (let i = 0; i < b.length; i++) k.run(b[i]); for (let i = 0; i < b.length; i++) b[i] = k.run(b[i]); p = Math.max(p, peak(b)); } // loops prime the filter first, so the seam stays continuous
  const g = p ? to / p : 0, n = Math.round(fadeMs / 1000 * sr); for (const b of ch) for (let i = 0; i < b.length; i++) { b[i] *= g; const k = b.length - i; if (k < n) b[i] *= k / n; }
  return { sr, ch };
}
/** Struck object: a half-sine contact pulse excites decaying modes [freq, t60, amp]. Short contact = hard and bright. */
export function strike(out, sr, at, modes, { g = 1, contact = .0004, r, spread = .012, tick = .3 } = {}) {
  const s0 = Math.round(at * sr), c = Math.max(2, Math.round(contact * sr));
  for (const [f0, t60, a] of modes) {
    const f = f0 * (1 + (r ? (r() * 2 - 1) * spread : 0)); if (f > sr * .46) continue;
    const w = TAU * f / sr, R = Math.exp(-6.91 / (t60 * sr)), c1 = 2 * R * Math.cos(w), c2 = R * R, n = Math.min(out.length - s0, Math.round(t60 * 1.15 * sr)), k = a * g * Math.sin(w) * 2 / c * 1.6; let y1 = 0, y2 = 0;
    for (let i = 0; i < n; i++) { const x = i < c ? Math.sin(Math.PI * (i + .5) / c) * k : 0, y = x + c1 * y1 - c2 * y2; y2 = y1; y1 = y; out[s0 + i] += y; }
  }
  if (tick && r) for (let i = 0, n = Math.round(.004 * sr); i < n && s0 + i < out.length; i++) out[s0 + i] += (r() * 2 - 1) * g * tick * Math.exp(-i / (contact * 2.2 * sr));
}
/** Generated impulse response: early reflections, then noise whose top end dies faster than its bottom. */
export function impulse(sr, { t60 = 1.8, damp = .35, pre = .012, early = 10, size = .05, seed = 3, bright = 9000 } = {}) {
  const n = Math.round(sr * Math.min(6, t60 * 1.15)), ch = [];
  for (let c = 0; c < 2; c++) {
    const r = rng(seed + c * 17), lo = buf(n / sr, sr), hi = buf(n / sr, sr), p = Math.round(pre * sr);
    for (let i = p; i < n; i++) { const t = (i - p) / sr, on = Math.min(1, t / .02 + .15); lo[i] = (r() * 2 - 1) * Math.exp(-6.91 * t / t60) * on; hi[i] = (r() * 2 - 1) * Math.exp(-6.91 * t / (t60 * damp)) * on; }
    filt(lo, sr, 'lp', 1500, .6); filt(lo, sr, 'hp', 110, .6); filt(hi, sr, 'hp', 1500, .6); filt(hi, sr, 'lp', bright, .6);
    for (let i = 0; i < n; i++) lo[i] = lo[i] * 1.25 + hi[i] * .7;
    for (let k = 0; k < early; k++) { const t = pre + size * (k + r()) / early * 1.4; add(lo, [r() < .5 ? -1 : 1], t * sr, .9 * (1 - k / early * .7)); }
    let e = 0; for (const x of lo) e += x * x; const g = 1 / Math.sqrt(e); for (let i = 0; i < n; i++) lo[i] *= g; ch.push(lo);
  }
  return { sr, ch };
}

/* ---------- voices: glottal pulse through moving formants ---------- */
export const V = { a: [760, 1180, 2600], A: [700, 1650, 2550], o: [490, 860, 2450], u: [330, 780, 2300], e: [470, 1950, 2600], i: [290, 2250, 3000], x: [520, 1450, 2500] };
/** Adds one voice to a stereo pair. f0(u) in Hz, vow = [[u, 'a'], ...], amp(t, u). wrap makes it loop. */
export function voice(L, R, sr, r, { at = 0, dur, f0, vow, amp, pan = 0, fem = false, breath = .12, shout = .4, wrap = false, g = 1 }) {
  const n = Math.round(dur * sr), s0 = Math.round(at * sr), k = fem ? 1.17 : 1, F = [0, 1, 2].map(() => new Biquad(sr)), top = new Biquad(sr).set('hp', 90, .7), gl = Math.cos((pan + 1) * Math.PI / 4) * g, gr = Math.sin((pan + 1) * Math.PI / 4) * g, G = [1, .72 + shout * .5, .3 + shout * .55], len = L.length;
  let ph = r(), prev = 0, jit = 0, vib = r() * 6, vi = 0; const vr = mix(r, 4.6, 6.2), tune = 1 + (r() - .5) * .02;
  for (let i = 0; i < n; i++) {
    const u = i / n, t = i / sr;
    if (i % 48 === 0) { while (vi < vow.length - 2 && u > vow[vi + 1][0]) vi++; const A = vow[vi], B = vow[Math.min(vi + 1, vow.length - 1)], m = B === A ? 0 : Math.min(1, Math.max(0, (u - A[0]) / (B[0] - A[0] || 1))), z = m * m * (3 - 2 * m); for (let j = 0; j < 3; j++) F[j].set('bp', (V[A[1]][j] * (1 - z) + V[B[1]][j] * z) * k * tune, [5, 8, 9][j]); jit = jit * .9 + (r() - .5) * .012; }
    const f = f0(u) * (1 + jit + .008 * Math.sin(vib + t * vr * TAU)); ph += f / sr; if (ph >= 1) ph -= 1;
    const oq = .62 - shout * .14, fl = ph < oq ? Math.sin(Math.PI * ph / oq) ** 2 * (ph / oq) : 0, d = (fl - prev) * sr / f * .16; prev = fl;
    const x = (d * (1 - breath) + (r() * 2 - 1) * breath * (.25 + fl)) * amp(t, u); let y = 0; for (let j = 0; j < 3; j++) y += F[j].run(x) * G[j]; y = top.run(y);
    let q = s0 + i; if (wrap) q %= len; else if (q >= len) break; L[q] += y * gl; R[q] += y * gr;
  }
}
export const bell = (a, d) => (t, u) => Math.min(1, t / a) * Math.min(1, (1 - u) / d);

/* ---------- strings ---------- */
/** Karplus-Strong string with fractional tuning. b = loop damping 0..1, t60 seconds. */
export function string(sr, r, f, sec, { t60 = 2, b = .3, pos = .13, soft = 4000, g = 1 } = {}) {
  const P = sr / f, N = Math.floor(P - b), fr = P - b - N, ap = (1 - fr) / (1 + fr), out = buf(sec, sr), d = new Float32Array(N), rho = 10 ** (-3 / (f * t60));
  const ex = noise(N / sr, sr, r); filt(ex, sr, 'lp', soft, .6); const q = Math.max(1, Math.round(N * pos)); let m = 0; for (let i = 0; i < N; i++) { d[i] = ex[i] - ex[(i - q + N) % N]; m += d[i]; } m /= N; let pk = 0; for (let i = 0; i < N; i++) { d[i] -= m; pk = Math.max(pk, Math.abs(d[i])); }
  for (let i = 0; i < N; i++) d[i] *= g / (pk || 1);
  let z = 0, x1 = 0, y1 = 0, p = 0;
  for (let i = 0; i < out.length; i++) { const x = d[p]; out[i] = x; const l = rho * ((1 - b) * x + b * z); z = x; const y = ap * l + x1 - ap * y1; x1 = l; y1 = y; d[p] = y; if (++p >= N) p = 0; }
  return out;
}
