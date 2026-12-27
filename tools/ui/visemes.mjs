// Lip sync data. node tools/ui/visemes.mjs [--plot key,key] [--report]
// Reads public/audio/manifest.json and the line texts (tools/voice_lines.mjs --json), aligns each text to its recording, writes public/audio/visemes.json.
// Alignment: phonemes by rule, then a segmental Viterbi search over loudness, spectral balance, voicing and MFCCs with a duration model.
// Sound models start from hand-set priors and are re-estimated from the recordings themselves for a few rounds.
import { execFileSync } from 'node:child_process'; import { readFileSync, writeFileSync, existsSync, mkdirSync } from 'node:fs'; import { fileURLToPath } from 'node:url';
import { words } from './g2p.mjs'; import { VISEMES } from '../../src/audio/lips.js';
const ROOT = new URL('../../', import.meta.url), path = p => fileURLToPath(new URL(p, ROOT));
const SR = 16000, HOP = 160, WIN = 400, N = 512, FD = HOP / SR, FPS = 60;
export const decode = file => { const b = execFileSync('ffmpeg', ['-v', 'error', '-i', file, '-ac', '1', '-ar', String(SR), '-f', 'f32le', '-'], { maxBuffer: 1 << 28 }); return new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + (b.length & ~3))); };

/* ---- features: [loudness dB, hiss, middle, sh balance, voicing, mfcc 1..12] per 10 ms ---- */
const cosT = Float64Array.from({ length: N }, (_, i) => Math.cos(2 * Math.PI * i / N)), sinT = Float64Array.from({ length: N }, (_, i) => Math.sin(2 * Math.PI * i / N));
function fft(re, im) { for (let i = 1, j = 0; i < N; i++) { let b = N >> 1; for (; j & b; b >>= 1) j ^= b; j ^= b; if (i < j) { [re[i], re[j]] = [re[j], re[i]]; [im[i], im[j]] = [im[j], im[i]]; } } for (let L = 2; L <= N; L <<= 1) { const h = L >> 1, st = N / L; for (let i = 0; i < N; i += L) for (let k = 0; k < h; k++) { const c = cosT[k * st], s = -sinT[k * st], a = i + k, b = a + h, x = re[b] * c - im[b] * s, y = re[b] * s + im[b] * c; re[b] = re[a] - x; im[b] = im[a] - y; re[a] += x; im[a] += y; } } }
const mel = f => 2595 * Math.log10(1 + f / 700), imel = m => 700 * (10 ** (m / 2595) - 1), FB = Array.from({ length: 24 }, (_, i) => { const p = k => imel(mel(80) + (mel(7600) - mel(80)) * k / 25) / SR * N, a = p(i), b = p(i + 1), c = p(i + 2), o = []; for (let k = Math.ceil(a); k <= c; k++) o.push([k, k < b ? (k - a) / (b - a) : (c - k) / (c - b)]); return o; });
const dB = v => 10 * Math.log10(v + 1e-10);
export function features(x) {
  const T = Math.max(1, Math.floor(x.length / HOP)), F = [], win = Float64Array.from({ length: WIN }, (_, i) => .5 - .5 * Math.cos(2 * Math.PI * i / WIN));
  for (let t = 0; t < T; t++) {
    const c = t * HOP + HOP / 2 - WIN / 2, re = new Float64Array(N), im = new Float64Array(N), s = new Float64Array(WIN); let e = 0; for (let i = 0; i < WIN; i++) { s[i] = x[c + i] || 0; e += s[i] * s[i]; re[i] = (s[i] - .95 * (x[c + i - 1] || 0)) * win[i]; }
    fft(re, im); const P = k => re[k] * re[k] + im[k] * im[k], band = (a, b) => { let v = 0; for (let k = Math.round(a / SR * N); k < Math.round(b / SR * N); k++) v += P(k); return v; };
    let vo = 0; for (let L = 40; L < 200; L += 2) { let a = 0, p = 1e-9, q = 1e-9; for (let i = 0; i + L < WIN; i += 2) { a += s[i] * s[i + L]; p += s[i] * s[i]; q += s[i + L] * s[i + L]; } vo = Math.max(vo, a / Math.sqrt(p * q)); }
    const m = FB.map(f => Math.log(f.reduce((v, [k, w]) => v + P(k) * w, 1e-9))), cc = Array.from({ length: 12 }, (_, j) => m.reduce((v, y, i) => v + y * Math.cos(Math.PI * (j + 1) * (i + .5) / 24), 0));
    F.push([dB(e / WIN), dB(band(4200, 7800)) - dB(band(100, 1000)), dB(band(1100, 3000)) - dB(band(100, 900)), dB(band(2000, 4000)) - dB(band(4500, 7800)), vo, ...cc]);
  }
  const top = F.map(f => f[0]).sort((a, b) => a - b)[Math.floor(T * .95)]; F.forEach(f => { f[0] = Math.max(-60, f[0] - top); });
  const loud = F.filter(f => f[0] > -25); for (let j = 5; j < 17; j++) { const mu = loud.reduce((s, f) => s + f[j], 0) / loud.length, sd = Math.sqrt(loud.reduce((s, f) => s + (f[j] - mu) ** 2, 0) / loud.length) || 1; F.forEach(f => { f[j] = (f[j] - mu) / sd; }); }
  return F;
}

/* ---- sound classes: prior means of the first five features, and expected length in ms ---- */
const open = [-5, -28, -8, 6, .85], front = [-9, -24, -11, 5, .85], back = [-9, -34, -19, 5, .85], S0 = [8, 11, 9, 8, .22];
const M = { AA: [open, 115], AE: [open, 105], AH: [[-8, -29, -10, 6, .8], 65], AO: [[-6, -33, -15, 5, .85], 115], AW: [open, 145], AY: [open, 140], EH: [[-7, -26, -9, 6, .85], 80], ER: [[-9, -30, -12, 8, .85], 95], EY: [front, 125], IH: [front, 65], IY: [front, 100], OW: [back, 130], OY: [back, 150], UH: [back, 65], UW: [back, 95],
  M: [[-14, -36, -23, 5, .85], 70], N: [[-14, -33, -21, 5, .85], 60], NG: [[-14, -35, -22, 5, .8], 70], L: [[-11, -34, -18, 5, .85], 60], R: [[-11, -33, -14, 8, .8], 55], W: [[-12, -37, -23, 5, .85], 60], Y: [[-12, -26, -14, 5, .85], 50],
  S: [[-17, 13, 2, -7, .2], 100], Z: [[-18, 6, -4, -7, .4], 80], SH: [[-15, 7, 6, 3, .2], 105], ZH: [[-16, 0, 0, 3, .5], 80], F: [[-27, 2, -4, -3, .25], 85], TH: [[-28, 2, -4, -3, .25], 70], V: [[-19, -22, -17, 0, .6], 55], DH: [[-19, -22, -15, 0, .6], 40], HH: [[-22, -12, -5, 2, .4], 55],
  _v: [[-32, -12, -9, 1, .3], 55], _d: [[-21, -28, -20, 2, .65], 45], _p: [[-20, -4, -1, 0, .3], 28], _t: [[-20, 4, 3, -2, .25], 40], _k: [[-20, -4, 4, 3, .25], 42], _b: [[-14, -20, -8, 2, .6], 14], sil: [[-48, -9, -9, 0, .25], 200] };
const STOP = { P: ['_v', '_p'], T: ['_v', '_t'], K: ['_v', '_k'], B: ['_d', '_b'], D: ['_d', '_b'], G: ['_d', '_b'], CH: ['_v', 'SH'], JH: ['_d', 'SH'] };
/** Text to a state sequence. Stops become a closure and a release. */
export function states(text) {
  const W = words(text), S = [{ m: 'sil', ph: 'sil', w: -1, skip: .5 }];
  W.forEach((w, wi) => { const last = w.pause || wi === W.length - 1; w.ph.forEach((p, i) => { const tail = last && i >= w.ph.length - 2 ? 1.35 : 1, k = STOP[p]; if (k) { S.push({ m: k[0], ph: p, w: wi, first: i === 0, len: tail * (p === 'JH' ? .8 : 1) }); S.push({ m: k[1], ph: p, w: wi, rel: true, len: k[1] === 'SH' ? .6 : 1, skip: k[1] === 'SH' ? undefined : 1.2 }); } else S.push({ m: p, ph: p, w: wi, first: i === 0, len: tail }); });
    S.push({ m: 'sil', ph: 'sil', w: -1, gap: w.pause, skip: wi === W.length - 1 ? .5 : [.3, 1.5, 4][w.pause] }); });
  return { W, S };
}
export const models = () => Object.fromEntries(Object.entries(M).map(([k, [m]]) => [k, { mu: [...m, ...Array(12).fill(0)], sd: [...S0, ...Array(12).fill(1)], n: 0 }]));
const AW = .55, CW = .16; // weight of the hand-made features and of each MFCC once learned
function logp(F, g) { const o = new Float64Array(F.length); for (let t = 0; t < F.length; t++) { let s = 0; for (let j = 0; j < 5; j++) { const z = (F[t][j] - g.mu[j]) / g.sd[j]; s -= AW * (Math.min(16, z * z) / 2 + Math.log(g.sd[j] / S0[j])); } if (g.n) for (let j = 5; j < 17; j++) { const z = (F[t][j] - g.mu[j]) / g.sd[j]; s -= CW * (Math.min(16, z * z) / 2 + Math.log(g.sd[j])); } o[t] = s; } return o; }
/** Best segmentation. Returns the states with {a, b} frame ranges; skipped ones have a === b. */
export function align(F, S, G, rate = 1) {
  const T = F.length, J = S.length, C = {}; for (const s of S) C[s.m] ??= (() => { const l = logp(F, G[s.m]); if (s.m === 'sil') F.forEach((f, t) => { if (f[0] > -24) l[t] -= Math.min(5, (f[0] + 24) * .6); }); const c = new Float64Array(T + 1); for (let t = 0; t < T; t++) c[t + 1] = c[t] + l[t]; return c; })();
  let prev = new Float64Array(T + 1).fill(-Infinity); prev[0] = 0; const back = [];
  for (let j = 0; j < J; j++) {
    const s = S[j], c = C[s.m], cur = new Float64Array(T + 1).fill(-Infinity), bk = new Int32Array(T + 1), sil = s.m === 'sil', ex = sil ? 0 : Math.max(1.4, M[s.m][1] * (s.len || 1) * rate / 10), mx = sil ? T : Math.min(T, Math.ceil(ex * 6 + 4)), mn = sil ? 4 : ex < 4 ? 1 : ex < 7 ? 2 : 3, L = new Float64Array(mx + 1);
    for (let d = mn; d <= mx; d++) L[d] = sil ? -.5 - (s.gap === 0 ? 1.5 : 0) : -(Math.log(d / ex) ** 2) / (2 * .42 ** 2) * (d > ex ? 1.3 : 1);
    for (let t = 0; t <= T; t++) { let best = s.skip != null ? prev[t] - s.skip : -Infinity, at = t; for (let d = mn; d <= mx && d <= t; d++) { const v = prev[t - d] + c[t] - c[t - d] + L[d]; if (v > best) { best = v; at = t - d; } } cur[t] = best; bk[t] = at; }
    back.push(bk); prev = cur;
  }
  const out = S.map(s => ({ ...s })); let t = T; for (let j = J - 1; j >= 0; j--) { out[j].b = t; t = out[j].a = back[j][t]; } out.score = prev[T] / T; return out;
}
export const rateOf = (F, S) => { const talk = F.filter(f => f[0] > -32).length * 10, want = S.reduce((s, x) => s + (x.m === 'sil' ? 0 : M[x.m][1] * (x.len || 1)), 0); return Math.min(2.4, Math.max(.6, talk / want)); };
/** Joint training over all items [{F, S}]. */
export function train(items, rounds = 5) {
  let G = models(); items.forEach(i => { i.rate = rateOf(i.F, i.S); });
  for (let r = 0; r <= rounds; r++) {
    items.forEach(i => { i.A = align(i.F, i.S, G, i.rate); }); if (r === rounds) break;
    const acc = {}; for (const { F, A } of items) for (const s of A) for (let t = s.a + (s.b - s.a > 4 ? 1 : 0); t < s.b - (s.b - s.a > 4 ? 1 : 0); t++) (acc[s.m] ??= []).push(F[t]);
    const P = models(); G = Object.fromEntries(Object.entries(P).map(([k, p]) => { const X = acc[k] || [], n = X.length, K = 25, mu = p.mu.map((m, j) => (m * K + X.reduce((s, f) => s + f[j], 0)) / (K + n)), sd = p.sd.map((d, j) => Math.max(j < 5 ? S0[j] * .45 : .4, Math.sqrt((d * d * K + X.reduce((s, f) => s + (f[j] - mu[j]) ** 2, 0)) / (K + n)))); return [k, { mu, sd, n }]; }));
  }
  return G;
}

/* ---- mouth shapes ---- */
const Vi = Object.fromEntries(VISEMES.map((v, i) => [v, i]));
const SHAPE = { AA: [['aa', 1]], AE: [['aa', .85]], AH: [['aa', .55]], AO: [['oh', .95]], AW: [['aa', .95, .55], ['ou', .75]], AY: [['aa', .95, .58], ['ee', .65]], EH: [['ee', .7]], ER: [['oh', .45]], EY: [['ee', .75, .5], ['ee', .95]], IH: [['ee', .6]], IY: [['ee', 1]], OW: [['oh', .95, .55], ['ou', .85]], OY: [['oh', .95, .55], ['ee', .7]], UH: [['ou', .65]], UW: [['ou', 1]],
  M: [['pp', 1]], B: [['pp', 1]], P: [['pp', 1]], F: [['ff', 1]], V: [['ff', .9]], TH: [['th', .9]], DH: [['th', .7]], T: [['dd', .6]], D: [['dd', .65]], N: [['dd', .6]], NG: [['dd', .35]], K: [['dd', .35]], G: [['dd', .35]], L: [['dd', .75]], S: [['ss', .85]], Z: [['ss', .8]], SH: [['ch', .95]], ZH: [['ch', .85]], CH: [['ch', .95]], JH: [['ch', .9]], R: [['ou', .4]], W: [['ou', .95]], Y: [['ee', .7]], sil: [['sil', 1]] };
const VOW = new Set('AA AE AH AO AW AY EH ER EY IH IY OW OY UH UW'.split(' '));
export function keysOf(A, F, length) {
  const segs = []; A.forEach((s, j) => { if (s.b <= s.a) return; const a = s.a * FD, b = s.b * FD;
    // After the burst of p, b the lips are already on their way to the next sound; h has the mouth of the vowel after it.
    let ph = s.ph; if (s.rel && (ph === 'P' || ph === 'B')) { segs.push([a, Vi.dd, .15, b]); return; } if (ph === 'HH') ph = A.slice(j + 1).find(x => VOW.has(x.ph))?.ph || 'AH';
    let lo = 0; for (let t = s.a; t < s.b; t++) lo = Math.max(lo, F[t][0]); const k = VOW.has(ph) ? Math.min(1.05, Math.max(.5, 1.08 + lo / 32)) * (s.ph === 'HH' ? .7 : 1) : 1; let at = a; for (const [v, w, part] of SHAPE[ph]) { const e = part ? a + (b - a) * part : b; segs.push([at, Vi[v], w * k, e]); at = e; } });
  for (let i = 1; i < segs.length; i++) { const s = segs[i], p = segs[i - 1]; if (s[1] === Vi.pp || s[1] === Vi.ff) { const need = .06 - (s[3] - s[0]); if (need > 0) { const m = Math.max(p[0] + .02, s[0] - need); if (m < s[0]) s[0] = p[3] = m; } } if (s[1] === Vi.ou && s[2] > .8 && p[1] !== Vi.pp && p[1] !== Vi.ff && p[3] - p[0] > .07) s[0] = p[3] = s[0] - .03; } // rounding starts early
  const T = []; for (const [t, v, w] of segs) { const l = T.at(-1), W = +w.toFixed(2); if (l && l[1] === v && Math.abs(l[2] - W) < .06) continue; T.push([+t.toFixed(3), v, W]); } if (T.length && T[0][0] > 0) T.unshift([0, 0, 1]); return T;
}
export function envelope(x) { const n = Math.ceil(x.length / SR * FPS), e = new Float64Array(n), h = SR / FPS; for (let i = 0; i < n; i++) { let s = 0, c = 0; for (let k = Math.round((i - .75) * h); k < (i + .75) * h; k++) { const v = x[k] || 0; s += v * v; c++; } e[i] = Math.sqrt(s / c); } const top = [...e].sort((a, b) => a - b)[Math.floor(n * .97)] || 1; return Uint8Array.from(e, v => Math.round(255 * Math.min(1, v / top) ** .7)); }

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const lines = JSON.parse(execFileSync('node', [path('tools/voice_lines.mjs'), '--json'], { maxBuffer: 1 << 26 })), man = JSON.parse(readFileSync(path('public/audio/manifest.json'), 'utf8')), text = Object.fromEntries(lines.map(l => [l.key, l.text])), items = [], miss = [];
  for (const [key, v] of Object.entries(man.voice || {})) { const f = path('public/audio/' + (v.file || v)); if (!text[key]) { miss.push(key + ' has no text'); continue; } if (!existsSync(f)) { miss.push(key + ' has no file'); continue; } const x = decode(f), { W, S } = states(text[key]); items.push({ key, text: text[key], x, W, S, F: features(x) }); }
  if (!items.length) { console.log('no recordings with text'); process.exit(1); }
  train(items); const out = {}; for (const i of items) { const length = +(i.x.length / SR).toFixed(3); i.T = keysOf(i.A, i.F, length); out[i.key] = { fps: FPS, length, t: i.T, env: Buffer.from(envelope(i.x)).toString('base64') }; }
  writeFileSync(path('public/audio/visemes.json'), JSON.stringify(out)); console.log(`${items.length} lines, ${(JSON.stringify(out).length / 1024).toFixed(0)} KB`); miss.forEach(m => console.log('skipped:', m));
  if (process.argv.includes('--report') || process.argv.includes('--plot')) {
    const mean = a => a.reduce((s, v) => s + v, 0) / (a.length || 1), of = (f, j) => { const on = [], off = []; for (const i of items) for (const s of i.A) for (let t = s.a; t < s.b; t++) (f(s) ? on : off).push(i.F[t][j]); return [mean(on), mean(off)].map(v => v.toFixed(1)).join(' vs '); };
    const auc = (f, j, sign) => { const on = [], off = []; for (const i of items) for (const s of i.A) if (s.b > s.a && s.m !== 'sil') (f(s) ? on : off).push(sign * mean(i.F.slice(s.a, s.b).map(x => x[j]))); let c = 0; for (const a of on) for (const b of off) c += a > b ? 1 : a === b ? .5 : 0; return (c / on.length / off.length).toFixed(3); };
    console.log('hiss dB in S Z SH vs rest:', of(s => /^(S|Z|SH)$/.test(s.m), 1), ' segment AUC', auc(s => /^(S|Z|SH)$/.test(s.m), 1, 1)); console.log('loudness dB in silence vs rest:', of(s => s.m === 'sil', 0)); console.log('loudness dB in closures vs rest:', of(s => /^_[vd]$/.test(s.m), 0), ' segment AUC', auc(s => /^_[vd]$/.test(s.m), 0, -1));
    let dip = 0, nd = 0; for (const i of items) i.A.forEach(s => { if (!/^[PBM]$/.test(s.ph) || s.rel || s.b <= s.a) return; const e = (a, b) => mean(i.F.slice(Math.max(0, a), b).map(f => f[0])); nd++; if (e(s.a, s.b) < Math.max(e(s.a - 6, s.a), e(s.b, s.b + 6)) - 2) dip++; }); console.log(`p b m on a loudness dip: ${dip} of ${nd}`);
    let miss2 = 0, qu = 0; for (const i of items) { const sil = new Uint8Array(i.F.length); i.A.forEach(s => { if (s.m === 'sil') sil.fill(1, s.a, s.b); }); let r = 0; for (let t = 0; t <= i.F.length; t++) { if (t < i.F.length && i.F[t][0] < -38) r++; else { if (r >= 15) { qu++; let c = 0; for (let k = t - r; k < t; k++) c += sil[k]; if (c < r * .6) miss2++; } r = 0; } } } console.log(`quiet stretches over 150 ms labelled as silence: ${qu - miss2} of ${qu}`);
    let lost = 0, loud = 0; for (const i of items) for (const s of i.A) for (let t = s.a; t < s.b; t++) if (i.F[t][0] > -18) { loud++; if (s.m === 'sil') lost++; } console.log(`loud frames with a resting mouth: ${(100 * lost / loud).toFixed(2)}%`);
    for (const i of items) if (i.A.score < -3.2 || process.argv.includes('-v')) console.log(i.A.score.toFixed(2), i.rate.toFixed(2), i.key, i.text.slice(0, 60));
  }
  const pi = process.argv.indexOf('--plot'); if (pi > 0) { mkdirSync(path('tools/ui/out'), { recursive: true }); for (const k of process.argv[pi + 1].split(',')) { const i = items.find(x => x.key === k); writeFileSync(path(`tools/ui/out/align_${k.replace(':', '_')}.json`), JSON.stringify({ text: i.text, words: i.W.map(w => w.word), segs: i.A.filter(s => s.b > s.a).map(s => [s.a * FD, s.b * FD, s.ph, s.w, !!s.first]), keys: i.T, names: VISEMES, F: i.F.map(f => f.slice(0, 5)), x: Array.from({ length: Math.floor(i.x.length / 80) }, (_, j) => Math.max(...i.x.subarray(j * 80, j * 80 + 80).map(Math.abs))) })); } }
}
