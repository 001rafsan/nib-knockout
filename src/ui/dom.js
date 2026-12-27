// Small DOM helpers. Anything that can contain user text goes through text nodes, never markup.
const NS = 'http://www.w3.org/2000/svg';

export function h(tag, props = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v == null || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k === 'style') { for (const [p, x] of Object.entries(v)) p.startsWith('--') ? el.style.setProperty(p, x) : el.style[p] = x; }
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k in el && k !== 'role' && typeof v !== 'string') el[k] = v;
    else el.setAttribute(k, v === true ? '' : v);
  }
  add(el, kids);
  return el;
}
function add(el, kids) {
  for (const k of kids) {
    if (k == null || k === false) continue;
    if (Array.isArray(k)) add(el, k);
    else el.append(k.nodeType ? k : document.createTextNode(String(k)));
  }
}
export function s(tag, attrs = {}, ...kids) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) if (v != null) el.setAttribute(k, v);
  el.append(...kids.filter(Boolean));
  return el;
}
/** Parse a constant SVG string from our own art files. Never pass user text here. */
export function art(markup, viewBox, cls = '') {
  const el = s('svg', { viewBox, class: cls, 'aria-hidden': 'true', focusable: 'false' });
  el.innerHTML = markup;
  return el;
}
export const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
export const clean = (t, max = 14) => Array.from(String(t ?? '').replace(/[\u0000-\u001f\u007f\u200b-\u200f\u202a-\u202e\u2066-\u2069]/g, '')).slice(0, max).join('');

/** Game clock: rAF based, stands still while the UI is paused, so timed captions do not run out behind the pause sheet. */
export const clock = {
  paused: false, t: 0, _w: new Set(), _on: false, _last: 0,
  _tick(now) {
    const dt = Math.min(250, now - this._last); this._last = now;
    if (!this.paused) { this.t += dt; for (const w of [...this._w]) w(dt); }
    if (this._w.size) requestAnimationFrame(n => this._tick(n)); else this._on = false;
  },
  each(fn) { // fn(dt) is called every frame until the returned stop function is called
    this._w.add(fn);
    if (!this._on) { this._on = true; this._last = performance.now(); requestAnimationFrame(n => this._tick(n)); }
    return () => this._w.delete(fn);
  },
  after(ms, fn) { let t = 0; const stop = this.each(dt => { if ((t += dt) >= ms) { stop(); fn(); } }); return stop; },
  tween(ms, fn, done) { let t = 0; if (ms <= 0) { fn(1); done?.(); return () => {}; } fn(0); const stop = this.each(dt => { t += dt; const k = Math.min(1, t / ms); fn(k); if (k === 1) { stop(); done?.(); } }); return stop; },
};
export const emit = (name, detail) => window.dispatchEvent(new CustomEvent(name, { detail }));
export const sound = (name, opts) => emit('ui:sound', { name, ...opts });
