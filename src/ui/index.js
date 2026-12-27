import './ui.css';
import { h, s, art, clamp, clean, clock, emit, sound } from './dom.js';
import { line, ring, mark, cut, blot, rng } from './ink.js';
import { logotype } from './logo.js';
import { HAIR, GLASSES, OUTFIT, FACE, STANCE } from './art.js';
import { settings, set as setSetting } from './settings.js';
import { T, tx } from './lang.js';

const L = {}; // layers, back to front
const layer = (name, props) => (L[name] = h('div', { class: 'pf-layer pf-' + name, ...props }));
const root = h('div', { id: 'pf-ui' },
  layer('fade'), layer('bars'), layer('hud'), layer('shouts'), layer('power'), layer('film'), layer('view'), layer('screen'), layer('card'), layer('toast'), layer('corner'), layer('sheet'), layer('loading'));
const live = h('div', { class: 'pf-sr', 'aria-live': 'polite' }); root.append(live);
const mount = () => document.body.append(root);
document.body ? mount() : addEventListener('DOMContentLoaded', mount);

const rm = () => settings.reducedMotion;
const ms = n => rm() ? Math.min(n, 120) : n;
/** A piece of fixed interface text. */
const say = (s, tag = 'span', props = {}) => h(tag, { ...props, ...tx(s) }, T(s));
root.lang = 'en';
const syncRoot = () => root.toggleAttribute('data-calm', rm());
syncRoot(); addEventListener('ui:settings', syncRoot);
const show = el => { el.getBoundingClientRect(); el.classList.add('on'); return el; };
const drop = (el, t = 380) => { if (!el || el._gone) return; el._gone = true; el.classList.remove('on'); el.classList.add('off'); el.inert = true; setTimeout(() => el.remove(), rm() ? 130 : t); };
const isCtl = t => t?.closest?.('.pf-ctl, input, button, [role=slider]');
const px = v => `${v.toFixed(1)}px`;
/** Shrinks a one-line name until it fits its column. */
const fit = (el, room) => { el.style.setProperty('--fit', 1); const w = el.scrollWidth, r = room(); if (w > r && r > 0) el.style.setProperty('--fit', (r / w * .985).toFixed(3)); };
const uu = () => parseFloat(getComputedStyle(root).fontSize) || 16;

/* ---------- key routing: topmost handler wins ---------- */
const keys = [];
function onKeys(fn) { keys.push(fn); return () => { const i = keys.indexOf(fn); if (i >= 0) keys.splice(i, 1); }; }
addEventListener('keydown', e => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  for (let i = keys.length - 1; i >= 0; i--) { const r = keys[i](e); if (r === true) { e.preventDefault(); e.stopPropagation(); return; } if (r === 'stop') return; }
  if (e.key === 'Escape' && !e.repeat && ui.pausable) { e.preventDefault(); ui.pause(); }
}, true);
const go = e => !e.repeat && (e.key === ' ' || e.key === 'Enter');

/* ---------- shared controls ---------- */
const btn = (label, onclick, cls = '', extra = {}) => h('button', { type: 'button', class: 'pf-btn pf-ctl ' + cls, onclick, onpointerenter: () => sound('ui_tick', { gain: .5 }), ...extra }, say(label), line({ seed: label.length + 3, t: 3, wob: 1.6 }));
/** Ink-filled primary button, the ink block is a cut slip. */
const inkBtn = (label, onclick, cls = '') => { const b = btn(label, onclick, 'pf-solid ' + cls); b.style.setProperty('--cut', cut(label.length + 11, 3, 7)); return b; };

function radios(label, opts, value, onpick, cls = '') {
  let cur = value; const items = opts.map((o, i) => {
    const b = h('button', { type: 'button', class: 'pf-opt pf-ctl', role: 'radio', title: T(o.label), 'aria-label': T(o.label), onclick: () => pick(i, true) }, o.node || say(o.label), ring(i * 7 + label.length));
    b._id = o.id; return b;
  });
  const paint = () => { const at = Math.max(0, opts.findIndex(o => o.id === cur)); items.forEach((b, i) => { const on = i === at && opts[i].id === cur; b.setAttribute('aria-checked', on); b.tabIndex = i === at ? 0 : -1; }); };
  const pick = (i, foc) => { if (foc) items[i].focus({ preventScroll: true }); if (cur === opts[i].id) return; cur = opts[i].id; paint(); sound('ink', { gain: .5 }); onpick(cur, opts[i]); };
  paint();
  return h('div', { class: 'pf-opts ' + cls, role: 'radiogroup', 'aria-label': label, onkeydown: e => {
    const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (!d) return;
    e.preventDefault(); e.stopPropagation(); const at = items.indexOf(document.activeElement); pick((at + d + items.length) % items.length, true);
  } }, items);
}
function slider(label, value, oninput) {
  let v = value; const out = h('output', {}, Math.round(v * 100));
  const paint = () => { el.style.setProperty('--v', v); el.setAttribute('aria-valuenow', Math.round(v * 100)); out.textContent = Math.round(v * 100); };
  const to = (x, live = true) => { x = clamp(Math.round(x * 20) / 20, 0, 1); if (x === v) return; v = x; paint(); if (live) oninput(v); };
  const at = e => { const r = el.getBoundingClientRect(); to((e.clientX - r.left) / r.width); };
  const el = h('div', { class: 'pf-slider pf-ctl', role: 'slider', tabIndex: 0, 'aria-label': label, 'aria-valuemin': 0, 'aria-valuemax': 100,
    onpointerdown: e => { el.setPointerCapture(e.pointerId); at(e); }, onpointermove: e => { if (el.hasPointerCapture(e.pointerId)) at(e); }, onpointerup: () => sound('ui_tick'),
    onkeydown: e => { const d = { ArrowRight: .05, ArrowUp: .05, ArrowLeft: -.05, ArrowDown: -.05, PageUp: .2, PageDown: -.2, Home: -1, End: 1 }[e.key]; if (d) { e.preventDefault(); e.stopPropagation(); to(v + d); sound('ui_tick'); } } },
    line({ t: 1.4, seed: label.length, cls: 'pf-rule' }), h('i', { class: 'pf-fill' }, line({ t: 4.4, seed: label.length + 2, wob: 1.4 })), h('b'));
  paint(); return h('div', { class: 'pf-slide' }, el, out);
}
function trap(el, first) {
  const f = () => [...el.querySelectorAll('button, input, [tabindex="0"]')].filter(x => !x.disabled && x.tabIndex >= 0 && x.offsetParent);
  el.addEventListener('keydown', e => { if (e.key !== 'Tab') return; const a = f(); if (!a.length) return; const i = a.indexOf(document.activeElement); if (e.shiftKey ? i <= 0 : i === a.length - 1) { e.preventDefault(); a[e.shiftKey ? a.length - 1 : 0].focus(); } });
  requestAnimationFrame(() => (first || f()[0])?.focus({ preventScroll: true }));
}

/* ---------- pending choice bookkeeping so that nothing waits forever ---------- */
const open = new Map(); // slot -> close(value)
const close = (slot, v = null) => { const f = open.get(slot); open.delete(slot); f?.(v); };
function modal(slot, setup) {
  close(slot);
  return new Promise(res => {
    let done = false, off = () => {};
    const end = v => { if (done) return; done = true; if (open.get(slot) === end) open.delete(slot); off(); res(v); };
    open.set(slot, end); off = setup(end) || off;
  });
}

/* ================= title ================= */
function title({ onStart, onSettings, tagline = 'The last pen on the desk wins.', startLabel = 'Begin', actions = [] } = {}) {
  close('screen'); close('caption'); ui.pausable = false;
  const logo = logotype();
  const el = h('section', { class: 'pf-title', 'aria-label': 'Title' },
    h('div', { class: 'pf-title-in' },
      h('i', { class: 'pf-margin' }), h('h1', {}, logo.el), say(tagline, 'p', { class: 'pf-tag' }),
      h('nav', {},
        btn(startLabel, () => { if (el._gone) return; sound('ui_confirm'); end(); onStart?.(); }, 'pf-big'),
        ...actions.map(a => btn(a.label, () => { sound('ui_confirm'); a.onClick?.(); })),
        btn('Settings', () => { sound('ui_confirm'); onSettings ? onSettings() : ui.settings(); }))));
  const nav = el.querySelector('nav');
  const offK = onKeys(e => { const b = [...nav.children], i = b.indexOf(document.activeElement), d = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key]; if (d) { b[(i + d + b.length) % b.length].focus(); sound('ui_tick'); return true; } });
  const end = () => { offK(); drop(el, 700); open.delete('screen'); };
  open.set('screen', end);
  L.screen.append(el); show(el); rm() ? logo.finish() : logo.write(2100);
  requestAnimationFrame(() => nav.firstChild.focus({ preventScroll: true }));
}

/* ================= character customiser ================= */
export const FACE_SHAPES = [['oval', 'Oval'], ['square', 'Square'], ['round', 'Round'], ['long', 'Long'], ['sharp', 'Sharp']];
export const HAIR_STYLES = [['textured_crop', 'Textured crop'], ['curtains', 'Curtains'], ['side_part', 'Side part'], ['messy_fringe', 'Messy fringe'], ['slick_back', 'Slick back'], ['buzz', 'Buzz cut']];
export const HAIR_COLORS = [['#15110f', 'Black'], ['#2a1c14', 'Soft black'], ['#43291a', 'Dark brown'], ['#6b4226', 'Chestnut'], ['#8f5a2e', 'Copper brown'], ['#a9a39a', 'Ash']];
export const GLASS_STYLES = [['none', 'No glasses'], ['aviator', 'Aviator'], ['wayfarer', 'Wayfarer'], ['round', 'Round'], ['clear', 'Clear lenses']];
export const OUTFITS = [['blazer', 'Blazer'], ['shirt', 'Shirt and tie'], ['sweater', 'V-neck sweater']];
export const SKINS = ['#e6bd98', '#cf9b72', '#a87048', '#754a30'];

function customize(state = {}, { onChange, onDone, title: head = 'Admission form', doneLabel = 'Walk in' } = {}) {
  close('screen');
  const st = { name: '', face: 'oval', hair: 'textured_crop', hairColor: HAIR_COLORS[0][0], glasses: 'none', outfit: 'blazer', skin: 1, ...state };
  // Accept both "curtains" and "hair_curtains"; answer in the form that was given.
  const pre = k => String(state[k] ?? '').startsWith(k + '_') ? k + '_' : '', hp = pre('hair'), gp = pre('glasses');
  const bare = (v, p) => String(v || 'none').replace(p, '') || 'none';
  const put = (k, v) => { st[k] = v; onChange?.({ ...st }, k, v); };
  const input = h('input', { type: 'text', id: 'pf-name', maxlength: 14, autocomplete: 'off', spellcheck: 'false', placeholder: T('Write your name'), 'data-tp': 'Write your name', 'aria-label': 'Your name', oninput: () => { const c = clean(input.value); if (c !== input.value) input.value = c; put('name', c.trim()); } });
  input.value = clean(st.name);
  const row = (label, node, cls = '') => h('div', { class: 'pf-row ' + cls }, say(label, 'span', { class: 'pf-lab' }), node);
  const pic = (set, vb = '0 0 48 48') => ([id, label]) => ({ id, label, node: art(set[id], vb) });
  const sw = (id, label, fill, i) => ({ id, label, node: blot(i + 3, fill) });
  const done = () => { if (el._gone) return; sound('ui_confirm'); const out = { ...st, name: clean(st.name).trim() }; end(); onDone?.(out); };
  
  const hs = HAIR_STYLES.map(pic(HAIR)), gs = GLASS_STYLES.map(pic(GLASSES)), os = OUTFITS.map(pic(OUTFIT)), fs = FACE_SHAPES.map(pic(FACE));
  const shown = (opts, id) => opts.find(o => o.id === id)?.label || '';
  const named = (opts, id, pick, label, cls) => { const n = say(shown(opts, id), 'em', { class: 'pf-note' }); return h('div', { class: 'pf-named' }, radios(label, opts, id, (v, o) => { n.dataset.t = o.label; n.textContent = T(o.label); pick(v); }, cls), n); };
  const el = h('section', { class: 'pf-form', 'aria-label': 'Create your character' },
    h('form', { class: 'pf-page pf-ctl', style: { '--cut': cut(5, 5, 26, 'r') }, onsubmit: e => { e.preventDefault(); done(); } },
      h('header', {}, say(head, 'h2'), say('Dhanshiri International School, Class 12', 'p')),
      h('div', { class: 'pf-rows' },
        row('Name', h('div', { class: 'pf-namebox' }, input, line({ seed: 4, t: 2.2 }))),
        row('Face', named(fs, st.face, v => put('face', v), 'Face shape', 'five')),
        row('Hair', named(hs, bare(st.hair, 'hair_'), v => put('hair', hp + v), 'Hair style', 'six')),
        row('Colour', radios('Hair colour', HAIR_COLORS.map(([c, n], i) => sw(c, n, c, i)), String(st.hairColor).toLowerCase(), v => put('hairColor', v), 'blots')),
        row('Glasses', named(gs, bare(st.glasses, 'glasses_'), v => put('glasses', v === 'none' ? 'none' : gp + v), 'Glasses', 'five')),
        row('Uniform', named(os, st.outfit, v => put('outfit', v), 'Uniform', 'three')),
        row('Skin', radios('Skin tone', SKINS.map((c, i) => sw(i, 'Tone ' + (i + 1), c, i + 20)), +st.skin || 0, v => put('skin', v), 'blots'))),
      h('footer', {}, inkBtn(doneLabel, done))));
  const end = () => { drop(el, 600); open.delete('screen'); };
  open.set('screen', end); L.screen.append(el); show(el); sound('page');
  requestAnimationFrame(() => matchMedia('(pointer: coarse)').matches || input.focus({ preventScroll: true }));
}

/* ================= film layer ================= */
const barT = h('i'), barB = h('i'); L.bars.append(barT, barB);
function letterbox(on, { ms: t = 900 } = {}) {
  L.bars.style.setProperty('--t', ms(t) + 'ms'); L.bars.getBoundingClientRect();
  root.toggleAttribute('data-bars', !!on); return new Promise(r => setTimeout(r, ms(t)));
}
function fade(to, t = 600, color = '#05070d') {
  const f = L.fade; if (color) f.style.backgroundColor = color;
  f.getBoundingClientRect(); f.style.transition = `opacity ${t}ms cubic-bezier(.4,0,.3,1)`; f.style.opacity = clamp(+to || 0, 0, 1);
  return new Promise(r => setTimeout(r, t));
}
/** Two lines at most: long lines are set a little smaller instead of growing into the picture. */
function twoLines(p) { let k = 1; const lh = () => parseFloat(getComputedStyle(p).fontSize) * 1.4, tall = () => { const r = document.createRange(); r.selectNodeContents(p); return r.getBoundingClientRect().height > lh() * 2.35; }; while (k > .7 && tall()) p.style.setProperty('--k', (k -= .04).toFixed(2)); }
const CPS = { slow: 26, normal: 42, fast: 75 };
let capEl = null, capDrop = 0;
/** Resolves when the player advances (click, Space, Enter) or, with ms or auto-advance on, by itself. */
function caption(speaker, text, { ms: hold, instant = false } = {}) {
  text = String(text ?? ''); clearTimeout(capDrop);
  return modal('caption', end => {
    drop(capEl, 200);
    const seen = h('span'), rest = h('span', { class: 'pf-unseen' }, text), next = h('i', { class: 'pf-next' }, mark('M8 40 Q40 52 88 44', '0 0 100 80', '', 9));
    const el = capEl = h('div', { class: 'pf-cap' + (speaker ? '' : ' plain') + (settings.subs === 'off' && hold != null ? ' mute' : '') }, h('div', { class: 'pf-cap-in' }, speaker ? h('b', {}, clean(speaker, 24)) : null, h('p', { 'aria-hidden': 'true' }, seen, rest, next)));
    L.film.append(el); twoLines(el.querySelector('p')); show(el); live.textContent = (speaker ? speaker + ': ' : '') + text;
    const cps = CPS[settings.captionSpeed] || 42; let n = 0, wait = 0, full = false, kill = () => {}; const born = performance.now();
    const paint = () => { seen.textContent = text.slice(0, n); rest.textContent = text.slice(n); };
    const finish = () => { if (full) return; full = true; n = text.length; paint(); stop(); el.classList.add('full');
      const auto = hold != null ? Math.max(350, hold - (clock.t - t0)) : settings.autoAdvance ? 1100 + text.length * 34 : 0;
      if (auto) kill = clock.after(auto, leave); };
    const t0 = clock.t; let budget = 0;
    const stop = clock.each(dt => { if (instant || rm()) return finish(); budget += dt; while (budget > wait && n < text.length) { budget -= wait; const c = text[n++]; wait = 1000 / cps * (/[.!?…]/.test(c) ? 8 : /[,;:]/.test(c) ? 4 : 1); } paint(); if (n >= text.length) finish(); });
    const leave = () => { end(true); };
    const adv = () => { if (clock.paused || performance.now() - born < 140) return; if (!full) finish(); else { sound('ui_tick', { gain: .4 }); leave(); } };
    const pd = e => { if (e.button > 0 || isCtl(e.target)) return; adv(); };
    addEventListener('pointerdown', pd); const offK = onKeys(e => { if (go(e) && !isCtl(document.activeElement)) { adv(); return true; } });
    return () => { removeEventListener('pointerdown', pd); offK(); stop(); kill(); live.textContent = ''; capDrop = setTimeout(() => { if (capEl === el) capEl = null; drop(el, 260); }, 60); };
  });
}
function choices(list, { prompt } = {}) {
  return modal('screen', end => {
    const n = list.length, born = performance.now(); let sel = -1, dead = false;
    const pick = i => { if (dead || clock.paused || !items[i] || performance.now() - born < 260) return; dead = true; mark_(i); el.classList.add('chosen'); items[i].classList.add('taken'); sound('ui_confirm'); setTimeout(() => { drop(el, 420); end(list[i].id); }, ms(420)); };
    const mark_ = i => { sel = i; items.forEach((b, j) => b.classList.toggle('sel', i === j)); };
    const items = list.map((o, i) => h('button', { type: 'button', class: 'pf-slip pf-ctl', style: { '--cut': cut(i * 9 + 2 + o.label.length, 3.4, 8), '--tilt': [-.7, .5, -.35][i % 3] + 'deg', '--i': i }, onclick: () => pick(i), onpointerenter: () => { if (sel !== i) { mark_(i); sound('ui_tick', { gain: .5 }); } }, onfocus: () => mark_(i) },
      h('span', { class: 'pf-slip-in' }, h('b', { class: 'pf-num' }, i + 1), h('span', {}, h('strong', {}, o.label, line({ seed: i + 20, t: 3.4, wob: 1.8 })), o.hint ?? o.sub ? h('small', {}, o.hint ?? o.sub) : null))));
    const el = h('div', { class: 'pf-choices n' + n, role: 'group', 'aria-label': prompt || 'Choose' }, prompt ? h('p', { class: 'pf-prompt' }, prompt) : null, h('div', { class: 'pf-slips' }, items));
    L.film.append(el); show(el); sound('page', { gain: .5 });
    requestAnimationFrame(() => { if (!dead) items[0].focus({ preventScroll: true }); });
    const offK = onKeys(e => { const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (d) { items[(Math.max(0, sel) + d + n) % n].focus(); sound('ui_tick'); return true; } if (/^[1-9]$/.test(e.key) && +e.key <= n) { pick(+e.key - 1); return true; } });
    return () => { offK(); if (!dead) drop(el, 300); };
  });
}
function chapter(head, sub, { ms: hold } = {}) {
  return modal('card', end => {
    const t = hold ?? 3400 + String(sub || '').length * 18;
    const el = h('div', { class: 'pf-chapter', role: 'status' }, h('div', { class: 'pf-chapter-in' }, h('h2', {}, h('span', {}, head)), line({ seed: 12, t: 2.6, wob: 1.6 }), sub ? h('p', {}, sub) : null));
    L.card.append(el); show(el); sound('ink');
    const kill = clock.after(t, () => end(true)); let ok = false; const arm = clock.after(700, () => { ok = true; });
    const pd = e => { if (ok && !clock.paused && !isCtl(e.target)) end(true); }; addEventListener('pointerdown', pd);
    const offK = onKeys(e => { if (go(e)) { if (ok && !clock.paused) end(true); return true; } });
    return () => { kill(); arm(); offK(); removeEventListener('pointerdown', pd); drop(el, 700); };
  });
}
function versus(a, b, { ms: hold = 3000, round } = {}) {
  const norm = v => typeof v === 'object' && v ? v : { name: v };
  a = norm(a); b = norm(b);
  return modal('card', end => {
    const side = (o, c) => { const nm = clean(o.name) || (c === 'a' ? 'You' : 'Rival'); return h('div', { class: 'pf-vs-side ' + c }, h('div', {}, h('strong', {}, nm), o.sub || o.pen ? h('small', {}, clean(o.sub || o.pen, 40)) : null)); };
    const el = h('div', { class: 'pf-versus', role: 'status' }, h('div', { class: 'pf-vs-band' }, side(a, 'a'), side(b, 'b'), h('div', { class: 'pf-vs-cut' }, mark('M34.4 2 C27 34 9 96 1.6 126', '0 0 36 128', '', 3.4), h('em', {}, 'vs'))));
    L.card.append(el); el.querySelectorAll('strong').forEach(x => fit(x, () => innerWidth / 2 - uu() * 6.4)); show(el); sound('whoosh'); const hit = clock.after(ms(420), () => sound('subhit', { gain: .7 }));
    const kill = clock.after(hold, () => end(true)); let ok = false; const arm = clock.after(900, () => { ok = true; });
    const pd = e => { if (ok && !clock.paused && !isCtl(e.target)) end(true); }; addEventListener('pointerdown', pd);
    const offK = onKeys(e => { if (go(e)) { if (ok && !clock.paused) end(true); return true; } });
    return () => { kill(); arm(); hit(); offK(); removeEventListener('pointerdown', pd); drop(el, 520); };
  });
}

/* ================= pen picker ================= */
const STATS = [['weight', 'Weight'], ['power', 'Power'], ['control', 'Control'], ['grip', 'Grip']];
function penPicker(pens, { unlocked, onHover, start, lockText, chooseLabel = 'Take this pen', title: head } = {}) {
  const has = p => unlocked == null ? true : typeof unlocked === 'number' ? (p.unlockLevel ?? 0) <= unlocked : (unlocked.has ? unlocked.has(p.id) : unlocked.includes(p.id));
  const top = Math.max(...pens.flatMap(p => STATS.map(([k]) => +p[k] || 0))), scale = top <= 1 ? 1 : top <= 5 ? 5 : top <= 10 ? 10 : 100;
  return modal('screen', end => {
    let i = Math.max(0, start ? pens.findIndex(p => p.id === start) : pens.findIndex(has)), gone = false;
    const nm = h('h2'), tg = h('p', { class: 'pf-pen-tag' }), lock = h('p', { class: 'pf-lock' }), dots = pens.map((p, k) => h('i', { class: has(p) ? '' : 'shut' }));
    const bars = STATS.map(([k, label], n) => { const ink = h('i', { class: 'pf-stat-ink' }, line({ t: 6.5, seed: n * 5 + 2, wob: 1.2, h: 12 })), row = h('div', { class: 'pf-stat', role: 'img' }, say(label), h('div', {}, line({ t: 1.2, seed: n + 60, cls: 'pf-rule', h: 12 }), ink)); return { k, label, row, ink }; });
    const arrow = (d, label) => h('button', { type: 'button', class: 'pf-arrow pf-ctl', 'aria-label': label, onclick: () => step(d) }, mark(d < 0 ? 'M88 42 Q46 50 14 48 M40 20 Q24 36 12 48 Q28 58 42 78' : 'M12 42 Q54 50 86 48 M60 20 Q76 36 88 48 Q72 58 58 78', '0 0 100 96', '', 7));
    const take = inkBtn(chooseLabel, () => choose());
    const choose = () => { if (gone || clock.paused) return; if (!has(pens[i])) { sound('ui_back'); lock.classList.remove('nudge'); lock.getBoundingClientRect(); lock.classList.add('nudge'); return; } gone = true; sound('pen_click'); drop(el, 500); end(pens[i].id); };
    const step = d => { i = (i + d + pens.length) % pens.length; sound('ui_tick'); paint(); };
    const paint = () => {
      const p = pens[i], ok = has(p); nm.textContent = p.name; tg.textContent = p.tagline || '';
      el.classList.toggle('locked', !ok); lock.textContent = ok ? '' : (lockText ? lockText(p) : T('Not yours yet. Win more fights to earn it.')); take.setAttribute('aria-disabled', !ok);
      bars.forEach(b => { const v = clamp((+p[b.k] || 0) / scale, 0, 1); b.ink.style.setProperty('--v', v); b.row.setAttribute('aria-label', `${b.label} ${Math.round(v * 10)} of 10`); });
      dots.forEach((x, k) => x.classList.toggle('at', k === i)); live.textContent = `${p.name}. ${p.tagline || ''} ${ok ? '' : 'Locked.'}`; onHover?.(p.id, p, ok);
    };
    const el = h('section', { class: 'pf-pens', 'aria-label': 'Choose a pen' }, h('div', { class: 'pf-pens-in' },
      arrow(-1, 'Previous pen'), h('div', { class: 'pf-pen-id' }, head ? h('p', { class: 'pf-pens-head' }, head) : null, nm, tg, lock), h('div', { class: 'pf-stats' }, bars.map(b => b.row)),
      h('div', { class: 'pf-pen-go' }, take, h('div', { class: 'pf-dots', 'aria-hidden': 'true' }, dots)), arrow(1, 'Next pen')));
    L.screen.append(el); show(el); paint(); requestAnimationFrame(() => take.focus({ preventScroll: true }));
    const offK = onKeys(e => { if (e.key === 'ArrowLeft') { step(-1); return true; } if (e.key === 'ArrowRight') { step(1); return true; } if (go(e) && !document.activeElement?.closest?.('.pf-arrow')) { choose(); return true; } });
    return () => { offK(); live.textContent = ''; if (!gone) drop(el, 300); };
  });
}

/* ================= fight HUD ================= */
const H = { show: false, round: 1, scores: [0, 0], turn: null, names: ['You', 'Rival'], best: 3 };
const pair = (v, a, b) => Array.isArray(v) ? [v[0], v[1]] : [v.player ?? v.a ?? a, v.rival ?? v.b ?? b];
const hudSide = c => { const n = h('strong'), p = h('span', { class: 'pf-pips' }), t = h('small'); return { el: h('div', { class: 'pf-hud-side ' + c }, h('div', { class: 'pf-hud-name' }, n, line({ seed: c === 'a' ? 3 : 8, t: 3.4, wob: 1.6 })), p, t), n, p, t }; };
const ha = hudSide('a'), hb = hudSide('b'), hr = h('div', { class: 'pf-hud-mid' }), crowdDot = h('b'), crowd = h('div', { class: 'pf-crowd', role: 'img', 'aria-label': 'Crowd support' }, line({ seed: 31, t: 1.8 }), h('i', { class: 'pf-crowd-fill' }, line({ seed: 32, t: 5, taper: 0 })), h('u'), crowdDot, say('crowd', 'small'));
L.hud.append(h('div', { class: 'pf-hud-in' }, ha.el, hr, hb.el, crowd));
const fits = () => [ha, hb].forEach(x => fit(x.n, () => uu() * 15.9)); addEventListener('resize', fits);
function hud(o = {}) {
  if (typeof o === 'boolean') o = { show: o };
  if (o.names) H.names = pair(o.names, ...H.names).map((n, i) => clean(n) || ['You', 'Rival'][i]);
  if (o.scores) H.scores = pair(o.scores, ...H.scores);
  for (const k of ['round', 'turn', 'best']) if (o[k] !== undefined) H[k] = o[k];
  if (o.show !== undefined) { H.show = !!o.show; root.toggleAttribute('data-hud', H.show); }
  hr.textContent = typeof H.round === 'number' ? `Round ${H.round}` : H.round || '';
  [ha, hb].forEach((x, i) => {
    if (x.n.textContent !== H.names[i]) { x.n.textContent = H.names[i]; fits(); } const need = Math.ceil(H.best / 2);
    while (x.p.childElementCount < need) x.p.append(h('i', {}, ring(i * 9 + x.p.childElementCount + 2), mark('M20 54 Q34 66 42 82 Q56 40 92 12', '0 0 100 100', '', 15)));
    while (x.p.childElementCount > need) x.p.lastChild.remove();
    [...x.p.children].forEach((d, k) => d.classList.toggle('won', k < H.scores[i])); x.p.setAttribute('aria-label', `${H.scores[i]} won`);
    const mine = H.turn === (i ? 'rival' : 'player'); x.el.classList.toggle('turn', mine); x.t.textContent = mine ? T(i ? 'to flick' : 'your flick') : '';
  });
}
hud({ show: false });
/** -1 = the room is behind the rival, 1 = behind the player (left, like the names). null hides it. */
function crowdMeter(v) {
  crowd.classList.toggle('on', v != null); if (v == null) return; v = clamp(+v || 0, -1, 1);
  crowd.style.setProperty('--c', -v); crowd.style.setProperty('--a', Math.abs(v)); crowd.classList.toggle('left', v > 0); crowd.setAttribute('aria-label', `Crowd support ${Math.round(v * 100)}`);
}

/* ---------- power readout ---------- */
const pw = (() => {
  const R = 40, bg = s('path', { class: 'bg' }), fg = s('path', { class: 'fg' }), dir = s('path', { class: 'dir' }), num = h('b'), word = h('small');
  const el = h('div', { class: 'pf-gauge', 'aria-hidden': 'true' }, s('svg', { viewBox: '-60 -60 120 120' }, bg, fg, dir), h('span', {}, num, word)); L.power.append(el);
  return { el, bg, fg, dir, num, word, R };
})();
const arcPath = (R, a0, a1, w0, w1, wv) => { const n = 40, o = [], q = []; for (let i = 0; i <= n; i++) { const u = i / n, a = a0 + (a1 - a0) * u, w = (w0 + (w1 - w0) * u) * (1 + .1 * wv * Math.sin(a * 5)); o.push(`${((R + w) * Math.cos(a)).toFixed(1)} ${((R + w) * Math.sin(a)).toFixed(1)}`); q.unshift(`${((R - w) * Math.cos(a)).toFixed(1)} ${((R - w) * Math.sin(a)).toFixed(1)}`); } return 'M' + o.concat(q).join('L') + 'Z'; };
/** v 0..1 (null hides), pos {x,y} or [x,y] in CSS px, angle = direction the pen will travel on screen, radians, y down. */
function power(v, pos, angle) {
  const on = v != null && pos; pw.el.classList.toggle('on', !!on); if (!on) return;
  v = clamp(+v || 0, 0, 1); const x = pos.x ?? pos[0], y = pos.y ?? pos[1], u = uu(), W = innerWidth, Hh = innerHeight, a = angle == null ? -Math.PI / 2 : angle;
  const span = Math.PI * .8; // the arc sits behind the pointer, opposite the shot
  const c = a + Math.PI, a0 = c - span / 2;
  pw.bg.setAttribute('d', arcPath(pw.R, a0, a0 + span, .7, .7, 0)); pw.fg.setAttribute('d', arcPath(pw.R, a0, a0 + span * Math.max(.02, v), 1.2, 1.4 + v * 4.4, 1));
  pw.dir.setAttribute('d', angle == null ? '' : `M${(Math.cos(a) * 24).toFixed(1)} ${(Math.sin(a) * 24).toFixed(1)}L${(Math.cos(a) * (32 + v * 22)).toFixed(1)} ${(Math.sin(a) * (32 + v * 22)).toFixed(1)}`);
  pw.el.classList.toggle('hot', v > .85); pw.num.textContent = Math.round(v * 100); pw.word.textContent = T(v < .25 ? 'soft' : v < .6 ? 'firm' : v < .85 ? 'hard' : 'risky');
  const side = x > W - u * 11 ? -1 : 1, r = u * 3.4;
  pw.el.style.transform = `translate(${px(clamp(x, r, W - r))}, ${px(clamp(y, r, Hh - r))})`; pw.el.classList.toggle('flip', side < 0);
}

/* ---------- shouts ---------- */
let shoutN = 0; const boxes = new Set();
function shout(text, pos, { ms: t = 1500, tone } = {}) {
  text = clean(text, 28); if (!text) return;
  const u = uu(), x = pos?.x ?? pos?.[0] ?? innerWidth / 2, y = pos?.y ?? pos?.[1] ?? innerHeight / 3, n = shoutN++, r = rng(n + 1);
  if (boxes.size > 6) [...boxes][0].kill();
  const el = h('div', { class: 'pf-shout ' + (tone || ''), 'aria-hidden': 'true', style: { '--r': (r() * 10 - 5).toFixed(1) + 'deg' } }, h('span', {}, text), mark('M20 8 Q26 22 34 32 M52 2 Q52 18 52 28 M84 8 Q76 22 70 32', '0 0 104 36', '', 5));
  L.shouts.append(el); const w = el.offsetWidth, hh = el.offsetHeight, m = u * .8, topSafe = H.show ? u * 8 : m, low = !vw ? m : vw.tip.classList.contains('on') ? u * 12.5 : u * 9;
  // Nearest free spot around the head, looking up first, then sideways.
  const fitAt = (dx, dy) => [clamp(x - w / 2 + dx, m, innerWidth - w - m), clamp(y - hh + dy, topSafe, innerHeight - hh - low)], free = (X, Y) => ![...boxes].some(b => X < b.x + b.w + 4 && X + w + 4 > b.x && Y < b.y + b.h && Y + hh > b.y);
  let [X, Y] = fitAt(0, 0); if (!free(X, Y)) search: for (let k = 1; k < 9; k++) for (const [i, j] of [[0, -1], [-.6, -.6], [.6, -.6], [-1, 0], [1, 0], ...(k > 3 ? [[0, 1], [-.6, .7], [.6, .7]] : [])]) { const q = fitAt(i * k * w * .3, j * k * hh * .6); if (free(...q)) { [X, Y] = q; break search; } }
  el.style.left = px(X); el.style.top = px(Y); const box = { x: X, y: Y, w, h: hh, kill() { boxes.delete(box); stop(); drop(el, 260); } }; boxes.add(box);
  show(el); const stop = clock.after(t, () => box.kill());
}

/* ================= result ================= */
function result({ win, title: head, text, stats = [], actions = [{ id: 'continue', label: 'Continue' }], score } = {}) {
  return modal('screen', end => {
    let dead = false; const rows = Array.isArray(stats) ? stats.map(x => Array.isArray(x) ? { label: x[0], value: x[1] } : x) : Object.entries(stats).map(([label, value]) => ({ label, value }));
    const pick = id => { if (dead) return; dead = true; sound('ui_confirm'); drop(el, 600); end(id); };
    const stamp = score ? h('div', { class: 'pf-grade' }, h('b', {}, String(score)), ring(win ? 5 : 9)) : h('div', { class: 'pf-grade' }, win ? mark('M12 58 Q28 70 38 90 Q56 40 94 8', '0 0 100 100', '', 8) : mark('M16 18 Q50 52 84 88 M82 14 Q48 50 18 86', '0 0 100 100', '', 7));
    const el = h('section', { class: 'pf-result ' + (win ? 'win' : 'lose'), role: 'dialog', 'aria-label': head || (win ? 'You won' : 'You lost') }, h('div', { class: 'pf-paper pf-ctl', style: { '--cut': cut(win ? 21 : 34, 4, 20) } },
      h('i', { class: 'pf-margin' }), stamp, say(head || (win ? 'Won' : 'Lost'), 'h2'), text ? h('p', { class: 'pf-remark' }, text) : null,
      rows.length ? h('dl', {}, rows.map((r, i) => h('div', { style: { '--i': i } }, say(r.label, 'dt'), h('dd', {}, String(r.value))))) : null,
      h('footer', {}, actions.map((a, i) => (i ? btn : inkBtn)(a.label, () => pick(a.id))))));
    L.screen.append(el); show(el); sound('page'); setTimeout(() => sound('ink'), ms(700));
    const bs = [...el.querySelectorAll('footer button')]; trap(el, bs[0]);
    const offK = onKeys(e => { const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (d) { bs[(Math.max(0, bs.indexOf(document.activeElement)) + d + bs.length) % bs.length].focus(); sound('ui_tick'); return true; } });
    return () => { offK(); if (!dead) drop(el, 300); };
  });
}

/* ================= toast, loading ================= */
let toastEl = null, toastT = 0;
function toast(text, { ms: t = 2600 } = {}) {
  clearTimeout(toastT); drop(toastEl, 200); const el = toastEl = h('div', { class: 'pf-slipnote', role: 'status', style: { '--cut': cut(String(text).length, 3, 8) } }, h('span', {}, text));
  L.toast.append(el); show(el); toastT = setTimeout(() => drop(el), t);
}
let ld = null;
/** p 0..1. Reaching 1 lifts the page away, unless stay is set (use it for a load error). loading(null) removes it at once. */
function loading(p, label, { stay = false } = {}) {
  if (p == null) { drop(ld?.el, 0); ld = null; return; }
  if (!ld) { if (p >= 1 && !stay) return; const lab = h('span'), num = h('span'); ld = { lab, num, el: h('div', { class: 'pf-load', role: 'progressbar', 'aria-label': 'Loading', 'aria-valuemin': 0, 'aria-valuemax': 100 }, h('i', { class: 'pf-margin' }), h('div', { class: 'pf-load-in' }, h('p', {}, lab, num), h('div', { class: 'pf-load-line' }, line({ seed: 44, t: 3.6, wob: 2.6, h: 16, taper: 0 }), h('b')))) }; L.loading.append(ld.el); ld.el.classList.add('on'); }
  p = clamp(+p, 0, 1); ld.el.style.setProperty('--p', p); ld.el.setAttribute('aria-valuenow', Math.round(p * 100)); if (label != null) ld.lab.textContent = T(label); ld.num.textContent = Math.round(p * 100);
  if (p >= 1 && !stay) { const e = ld.el; ld = null; setTimeout(() => drop(e, 900), ms(450)); }
}

/* ================= fight view: where you sit and look from ================= */
const HINT = 'penfight.hint.view', hintSeen = () => { try { return !!localStorage.getItem(HINT); } catch { return true; } };
const STANCES = { sit: ['Sit', 'Sit: the whole desk in view'], lean: ['Lean in', 'Lean in: eye level with the desk'], side: ['Side', 'Side: look along the desk'] };
let vw = null;
/** Three stances (keys 1 2 3) and reset (R), usable at any moment while shown, also under a caption. Send only what changed.
    A slip above the buttons confirms each change (stance.note, or the built-in text for sit, lean, side) and, once, tells how to look around. */
function view({ show: on, stances, active, onStance, onReset, hint } = {}) {
  if (on === false) { if (vw) { vw.off(); drop(vw.el, 300); vw = null; } return; }
  if (!vw) { if (!on) return;
    const list = h('div', { class: 'pf-stances', role: 'radiogroup', 'aria-label': 'How you sit' }), tip = h('p', { class: 'pf-viewtip', role: 'status', style: { '--cut': cut(41, 3, 9) } }, h('span')), v = vw = { list, tip, items: [], stances: [], active: null, onStance, onReset };
    let kill = () => {}, from = null, how = false; const done = () => { kill(); how = false; tip.classList.remove('on'); };
    const note = (s, t) => { const x = tip.firstChild; x.dataset.t = s; x.textContent = T(s); tip.classList.add('on'); kill(); kill = clock.after(t, done); };
    const busy = () => clock.paused || !!document.activeElement?.closest?.('input') || open.has('screen') || open.has('card');
    const name = s => STANCES[s.id]?.[0] || s.label;
    v.pick = i => { const s = v.stances[i]; if (!s || busy()) return; how = false; if (s.id !== v.active) { v.active = s.id; v.paint(); sound('ink', { gain: .5 }); } note(s.note || STANCES[s.id]?.[1] || s.label, 2400); v.onStance?.(s.id); };
    v.reset = () => { if (busy()) return; how = false; sound('ui_tick'); reset.classList.remove('spin'); reset.getBoundingClientRect(); reset.classList.add('spin'); note('View reset', 1500); v.onReset?.(); };
    v.paint = () => v.items.forEach((b, i) => b.setAttribute('aria-checked', v.stances[i].id === v.active));
    const letGo = e => e.currentTarget.blur(); // keeps Space and Enter for the game after a click
    const inner = (pic, k, label) => h('span', { class: 'pf-chip' }, pic, h('span', {}, h('b', {}, k), say(label)));
    v.build = () => { v.items = v.stances.map((s, i) => h('button', { type: 'button', class: 'pf-stance pf-ctl', role: 'radio', 'aria-label': `${T(name(s))}, ${i + 1}`, style: { '--cut': cut(i * 5 + 63, 3, 9) }, onclick: e => { v.pick(i); if (e.detail) letGo(e); } }, inner(art(STANCE[s.id] || STANCE[['sit', 'lean', 'side'][i]] || STANCE.sit, '0 0 48 48'), i + 1, name(s)))); list.replaceChildren(...v.items); v.paint(); };
    const reset = h('button', { type: 'button', class: 'pf-stance pf-viewreset pf-ctl', 'aria-label': 'Reset the view, R', style: { '--cut': cut(91, 3, 9) }, onclick: e => { v.reset(); if (e.detail) letGo(e); } }, inner(mark('M80 34 C70 12 36 8 20 32 C6 56 24 88 52 86 C70 85 80 74 84 62 M84 12 L81 36 L58 32', '0 0 100 100', '', 9), 'R', 'Reset'));
    v.el = h('div', { class: 'pf-stand', role: 'group', 'aria-label': 'View' }, tip, h('div', { class: 'pf-viewrow' }, list, reset));
    const k = e => { if (e.repeat) return; if (/^[1-9]$/.test(e.key) && +e.key <= v.stances.length) { v.pick(+e.key - 1); return true; } if (e.key === 'r' || e.key === 'R') { v.reset(); return true; } }; keys.unshift(k); // lowest priority: choices and sheets come first
    const pd = e => { from = isCtl(e.target) ? null : [e.clientX, e.clientY]; }, pm = e => { if (how && from && e.buttons && Math.hypot(e.clientX - from[0], e.clientY - from[1]) > 60) { from = null; done(); } }, wh = () => { if (how) done(); };
    addEventListener('pointerdown', pd, true); addEventListener('pointermove', pm, true); addEventListener('wheel', wh, { passive: true });
    v.tell = force => { if (!force && hintSeen()) return; try { localStorage.setItem(HINT, '1'); } catch {} note(matchMedia('(pointer: coarse)').matches ? 'Drag empty space to look around. Pinch to move closer.' : 'Drag empty space to look around. Scroll to move closer.', 9000); how = true; };
    v.off = () => { kill(); const i = keys.indexOf(k); if (i >= 0) keys.splice(i, 1); removeEventListener('pointerdown', pd, true); removeEventListener('pointermove', pm, true); removeEventListener('wheel', wh); };
    L.view.append(v.el); stances ??= [{ id: 'sit' }, { id: 'lean' }, { id: 'side' }]; active ??= stances[0]?.id; hint ??= 'once';
  }
  if (onStance) vw.onStance = onStance; if (onReset) vw.onReset = onReset; if (active !== undefined) vw.active = active;
  if (stances) { vw.stances = stances; vw.build(); } else vw.paint(); show(vw.el); if (hint) vw.tell(hint === true);
}

/* ================= pause and settings ================= */
let sheet = null;
function openSheet(node, label, onclose) {
  const back = document.activeElement; const el = h('div', { class: 'pf-modal pf-ctl', role: 'dialog', 'aria-modal': 'true', 'aria-label': label }, node); L.sheet.append(el); show(el);
  const offK = onKeys(e => { if (e.key === 'Escape' && !e.repeat) { sound('ui_back'); shut(); return true; } return 'stop'; }); trap(el);
  const shut = () => { if (el._gone) return; offK(); drop(el, 320); onclose?.(); if (back?.isConnected) back.focus({ preventScroll: true }); };
  return shut;
}
const word = (v, t) => ({ id: v, label: t });
function settingsSheet() {
  return new Promise(res => {
    const row = (l, n) => h('div', { class: 'pf-row' }, say(l, 'span', { class: 'pf-lab' }), n), sl = (l, k) => row(l, slider(l, settings[k], v => setSetting(k, v))), rd = (l, k, o) => row(l, radios(l, o, settings[k], v => setSetting(k, v), 'words'));
    const yn = [word(true, 'On'), word(false, 'Off')]; let shut;
    const page = h('div', { class: 'pf-paper pf-settings', style: { '--cut': cut(77, 4, 22) } }, h('i', { class: 'pf-margin' }), say('Settings', 'h2'),
      h('div', { class: 'pf-cols' }, h('div', { class: 'pf-rows' }, sl('Overall', 'master'), sl('Voices', 'voiceVol'), sl('Music', 'music'), sl('Effects', 'sfx'), sl('Crowd', 'crowd'), sl('Background noise', 'ambience'), sl('Camera shake', 'cameraShake')),
        h('div', { class: 'pf-rows' }, rd('Subtitles', 'subs', [word('on', 'On'), word('off', 'Off')]), rd('Subtitle speed', 'captionSpeed', [word('slow', 'Slow'), word('normal', 'Normal'), word('fast', 'Fast')]), rd('Auto-advance', 'autoAdvance', yn), rd('Quality', 'quality', [word('low', 'Low'), word('medium', 'Medium'), word('high', 'High')]), rd('Reduce motion', 'reducedMotion', yn), sl('Film grain', 'grain'))),
      h('footer', {}, inkBtn('Done', () => { sound('ui_confirm'); shut(); })));
    shut = openSheet(page, 'Settings', res);
  });
}
function pause() {
  if (sheet) return; clock.paused = true; root.toggleAttribute('data-paused', true); emit('ui:pause'); sound('page'); let quit = false;
  const act = [inkBtn('Resume', () => { sound('ui_confirm'); sheet(); }), btn('Settings', () => { sound('ui_confirm'); settingsSheet(); }), ui.quitLabel ? btn(ui.quitLabel, () => { sound('ui_back'); quit = true; sheet(); }) : null];
  sheet = openSheet(h('div', { class: 'pf-paper pf-pause', style: { '--cut': cut(58, 4, 16) } }, h('i', { class: 'pf-margin' }), say('Paused', 'h2'), h('nav', {}, act)), 'Paused', () => { sheet = null; clock.paused = false; root.removeAttribute('data-paused'); emit('ui:resume'); if (quit) emit('ui:quit'); });
}
const resume = () => sheet?.();
L.corner.append(h('button', { type: 'button', class: 'pf-pausebtn pf-ctl', 'aria-label': 'Pause', onclick: e => { e.currentTarget.blur(); pause(); } }, mark('M34 18 Q30 50 33 82 M66 16 Q70 50 65 84', '0 0 100 100', '', 11)));

/* ================= everything away ================= */
function hideAll({ bars = false } = {}) {
  for (const k of [...open.keys()]) close(k);
  hud({ show: false }); view({ show: false }); crowdMeter(null); power(null); for (const b of [...boxes]) b.kill(); drop(toastEl, 200); if (bars) letterbox(false);
}
let pausable = false;
export const ui = {
  title, customize, hideAll, letterbox, fade, caption, choices, chapter, penPicker, versus, hud, view, power, shout, crowdMeter, result, toast, loading,
  settings: settingsSheet, getSettings: () => ({ ...settings }), setSetting, pause, resume, get paused() { return clock.paused; },
  /** Turns Esc and the corner button on. Off on the title screen. */
  get pausable() { return pausable; }, set pausable(v) { pausable = !!v; root.toggleAttribute('data-pausable', pausable); },
  /** Label of the third pause action, which emits ui:quit. Set to '' to hide it. */
  quitLabel: 'Leave to title',
  on(name, fn) { const n = name.startsWith('ui:') ? name : 'ui:' + name, w = e => fn(e.detail); addEventListener(n, w); return () => removeEventListener(n, w); },
  root,
};
hud({});
