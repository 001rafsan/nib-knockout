// Procedural pen marks: every rule, underline, circle and meter in the UI comes from here, seeded so it is stable.
import { s } from './dom.js';

export function rng(seed = 1) { let a = (seed * 2654435761) >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
/** Smooth 1D noise in -1..1. */
export function wave(seed) { const r = rng(seed), p = [r() * 7, r() * 7, r() * 7], a = [.55, .3, .15]; return x => a[0] * Math.sin(x * 1.1 + p[0]) + a[1] * Math.sin(x * 2.7 + p[1]) + a[2] * Math.sin(x * 6.3 + p[2]); }
const f = n => n.toFixed(2);

/** Filled outline around a polyline whose half width is w(u), u = 0..1. */
export function ribbon(pts, w) {
  const L = [], R = [], n = pts.length;
  for (let i = 0; i < n; i++) {
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1, k = w(i / (n - 1));
    L.push([pts[i][0] - dy / l * k, pts[i][1] + dx / l * k]); R.push([pts[i][0] + dy / l * k, pts[i][1] - dx / l * k]);
  }
  return 'M' + [...L, ...R.reverse()].map(p => f(p[0]) + ' ' + f(p[1])).join('L') + 'Z';
}
/** A ruled stroke that stretches to its box. Colour is currentColor. Revealed with the .draw class. */
export function line({ t = 2.2, seed = 1, wob = 1, h: H = 10, taper = 1, cls = '' } = {}) {
  const y = wave(seed), q = wave(seed + 50), W = 400, pts = [];
  for (let i = 0; i <= 60; i++) pts.push([i / 60 * W, H / 2 + y(i / 60 * 5) * wob]);
  const d = ribbon(pts, u => t / 2 * (1 + .28 * q(u * 9)) * (1 - taper * .75 * Math.max(0, (u - .82) / .18) ** 1.6) * Math.min(1, .55 + u * 14));
  return s('svg', { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: 'none', class: 'pf-line ' + cls, 'aria-hidden': 'true' }, s('path', { d, fill: 'currentColor' }));
}
/** The circle an examiner draws around an answer: overshoots and never quite closes. */
export function ring(seed = 1, cls = '') {
  const w = wave(seed), r = rng(seed), a0 = -2.5 + r() * .5, pts = [];
  for (let i = 0; i <= 64; i++) { const u = i / 64, a = a0 + u * (Math.PI * 2 + .55), k = 1 + .035 * w(u * 5) - .07 * (u - .5); pts.push([50 + Math.cos(a) * 46 * k, 50 + Math.sin(a) * 45 * k]); }
  return s('svg', { viewBox: '0 0 100 100', preserveAspectRatio: 'none', class: 'pf-ring ' + cls, 'aria-hidden': 'true' },
    s('path', { d: 'M' + pts.map(p => f(p[0]) + ' ' + f(p[1])).join('L'), fill: 'none', stroke: 'currentColor', 'vector-effect': 'non-scaling-stroke' }));
}
/** Free stroke from SVG path data, for ticks, slashes and arrows. */
export function mark(d, viewBox = '0 0 100 100', cls = '', sw = 6) {
  return s('svg', { viewBox, class: 'pf-mark ' + cls, 'aria-hidden': 'true' }, s('path', { d, fill: 'none', stroke: 'currentColor', 'stroke-width': sw, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', pathLength: 1 }));
}
/** Slightly uneven hand-cut paper edge as a clip-path polygon. amp in px. */
export function cut(seed = 1, amp = 2.4, n = 9, sides = 'trbl') {
  const r = rng(seed), o = () => f(r() * amp), P = [];
  const e = (on, fn) => { for (let i = 0; i < n; i++) P.push(fn(i / n * 100, sides.includes(on) ? o() : 0)); };
  e('t', (u, k) => `${f(u)}% ${k}px`); e('r', (u, k) => `calc(100% - ${k}px) ${f(u)}%`);
  e('b', (u, k) => `${f(100 - u)}% calc(100% - ${k}px)`); e('l', (u, k) => `${k}px ${f(100 - u)}%`);
  return `polygon(${P.join(',')})`;
}
/** An ink blot used for colour swatches. */
export function blot(seed, fill) {
  const w = wave(seed), pts = [];
  for (let i = 0; i < 40; i++) { const a = i / 40 * Math.PI * 2, k = 15.2 + 1.1 * w(Math.cos(a) * 1.6) + .8 * w(Math.sin(a) * 1.7 + 9); pts.push(f(20 + Math.cos(a) * k) + ' ' + f(20 + Math.sin(a) * k)); }
  return s('svg', { viewBox: '0 0 40 40', class: 'pf-blot', 'aria-hidden': 'true' }, s('path', { d: 'M' + pts.join('L') + 'Z', fill }), s('path', { d: 'M12 14 Q15 9.5 21 9.4', fill: 'none', stroke: '#fff', 'stroke-opacity': .32, 'stroke-width': 1.6, 'stroke-linecap': 'round' }));
}
