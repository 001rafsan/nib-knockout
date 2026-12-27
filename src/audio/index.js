import { render, SFX, SPACES } from './sounds.js';
import { TRACKS, sargam, chord, SA } from './score.js';
import { settings } from '../ui/settings.js';
import * as files from './files.js';
import { voiceKey } from './key.js';
import { track, VISEMES } from './lips.js';
export { voiceKey, VISEMES };

/* ================= bank: rendered once, in a worker when possible ================= */
const raw = new Map(), asked = new Set(), waiting = new Map(); let worker = null;
function put(key, o) { raw.set(key, o); waiting.get(key)?.forEach(f => f()); waiting.delete(key); }
function request(keys) {
  keys = keys.filter(k => !raw.has(k) && !asked.has(k)); if (!keys.length) return; keys.forEach(k => asked.add(k));
  if (worker === null) { try { worker = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' }); worker.onmessage = e => { if (!raw.has(e.data.key) && !e.data.error) put(e.data.key, e.data); }; worker.onerror = () => { worker = false; const left = [...asked].filter(k => !raw.has(k)); slow(left); }; } catch { worker = false; } }
  worker ? worker.postMessage(keys) : slow(keys);
}
function slow(keys) { const next = () => { const k = keys.shift(); if (!k) return; if (!raw.has(k)) try { put(k, render(k)); } catch {} setTimeout(next, 30); }; next(); }
const ready = key => raw.has(key) ? Promise.resolve() : new Promise(r => { request([key]); (waiting.get(key) || waiting.set(key, []).get(key)).push(r); });
const variants = n => Array.from({ length: SFX[n] }, (_, i) => `${n}#${i}`);

/* ================= engine: works on a live or an offline context ================= */
// Per sound: level, reverb send, whether loudness also opens the tone, how much pitch may wander.
const MIX = { ui_tick: [.5, 0], ui_confirm: [.8, .06], ui_back: [.75, .04], whoosh: [.7, .16], subhit: [.95, .1], pen_click: [.6, .1], pen_slide: [.7, .08, 1], pen_hit: [1, .16, 1], pen_hit_metal: [.95, .22, 1], pen_drop: [.85, .32], pen_roll: [.6, .1], flick: [.85, .1, 1], box_open: [.7, .14], box_close: [.8, .16], page: [.7, .05], chair: [.6, .2], step: [.6, .34], door: [.7, .25], bell: [.55, .4], gasp: [.6, .25], ooh: [.62, .25], cheer: [.72, .25], clap_burst: [.8, .25], laugh_burst: [.55, .25], heartbeat: [1, .03], dream_in: [.7, .4], dream_out: [.7, .4], ink: [.5, .02] };
const SHOUTS = new Set(['gasp', 'ooh', 'cheer', 'clap_burst', 'laugh_burst']); // these belong to the crowd bus
const REST = .42; // crowd level while people only watch, 1 = the peak of a reaction
const ROOM_DUCK = .398, MUSIC_DUCK = .6; // under a voice: crowd and room -8 dB, music -4.4 dB
const VOICED = new Set(['gasp', 'ooh', 'cheer', 'laugh_burst', 'bell', 'dream_in', 'dream_out', 'subhit', 'heartbeat', 'ui_confirm', 'ui_back']); // less random pitch
const HEAVY = new Set(['gasp', 'ooh', 'cheer', 'laugh_burst', 'dream_in', 'dream_out', 'bell']); // too slow to render on the main thread, wait for the worker
const taper = v => v * v * (3 - 2 * v) * .35 + v * v * .65; // slider position to gain

export class Engine {
  constructor(ctx, { space = 'classroom' } = {}) {
    this.ctx = ctx; this.bufs = new Map(); this.last = {}; const g = (v = 1, to) => { const n = ctx.createGain(); n.gain.value = v; if (to) n.connect(to); return n; };
    // master: bus -> glue compressor -> limiter -> soft clip that can never pass 0.98
    const clip = ctx.createWaveShaper(), N = 2049, curve = new Float32Array(N); for (let i = 0; i < N; i++) { const x = (i / (N - 1) * 2 - 1) * 2, a = Math.abs(x); curve[i] = Math.sign(x) * (a < .8 ? a : .8 + .18 * Math.tanh((a - .8) / .18)); } clip.curve = curve;
    const pre = g(.5, clip), lim = ctx.createDynamicsCompressor(), glue = ctx.createDynamicsCompressor(); clip.connect(ctx.destination);
    Object.entries({ threshold: -5, knee: 0, ratio: 20, attack: .001, release: .09 }).forEach(([k, v]) => { lim[k].value = v; }); Object.entries({ threshold: -20, knee: 12, ratio: 2, attack: .012, release: .22 }).forEach(([k, v]) => { glue[k].value = v; });
    const lt = g(1.05, pre); lim.connect(lt); const gt = g(.62, lim); glue.connect(gt);
    this.out = clip; this.master = g(1, glue); this.duckAll = g(1, this.master); this.bus = {}; this.duck = g(1, this.duckAll); this.duckRoom = g(1, this.duckAll);
    for (const b of ['music', 'ambience', 'sfx', 'voice', 'crowd']) this.bus[b] = g(1, { music: this.duck, ambience: this.duckRoom, crowd: this.duckRoom }[b] || this.duckAll);
    // crowd: quiet while watching, lifted for a moment by react(). The filter keeps it behind the music and opens a little with the lift.
    this.lift = g(REST, this.bus.crowd); this.crowdIn = ctx.createBiquadFilter(); this.crowdIn.type = 'lowpass'; this.crowdIn.frequency.value = 3200; this.crowdIn.Q.value = .5; this.crowdIn.connect(this.lift); this.bus.beds = this.crowdIn;
    this.plate = this.reverb('plate', this.bus.music, .9); this.room = {}; this.roomIn = g(); for (const s of ['corridor', 'classroom', 'dream']) { const w = g(0, null); this.roomIn.connect(w); this.room[s] = { w, on: false }; } this.setSpace(space, 0); this.g = g;
    this.tracks = []; this.intensity = .3; this.beds = {}; this.crowdLevel = 0;
  }
  buffer(key) { let b = this.bufs.get(key); if (b) return b; if (!raw.has(key)) put(key, render(key)); const o = raw.get(key); b = this.ctx.createBuffer(o.ch.length, o.ch[0].length, o.sr); o.ch.forEach((c, i) => b.copyToChannel(c, i)); this.bufs.set(key, b); return b; }
  reverb(name, out, level = 1) { const c = this.ctx.createConvolver(), g = this.ctx.createGain(); c.normalize = false; g.gain.value = level; c.connect(g); g.connect(out); const load = () => { const o = raw.get('ir:' + name); let k = `ir:${name}`; if (o.sr !== this.ctx.sampleRate) k = this.resampled(k); c.buffer = this.buffer(k); }; raw.has('ir:' + name) ? load() : this.offline ? (render && this.buffer('ir:' + name), load()) : ready('ir:' + name).then(load); return c; }
  resampled(k) { const r = this.ctx.sampleRate, key = `${k}~${r}`; if (!raw.has(key)) { const o = raw.get(k), q = o.sr / r, n = Math.floor(o.ch[0].length / q); raw.set(key, { sr: r, ch: o.ch.map(c => { const y = new Float32Array(n); for (let i = 0; i < n; i++) { const p = i * q, j = p | 0; y[i] = (c[j] + ((c[j + 1] || 0) - c[j]) * (p - j)) * Math.sqrt(q); } return y; }) }); } return key; }
  setSpace(s, t = 1.2) { const now = this.ctx.currentTime; for (const k in this.room) { const r = this.room[k], on = k === s; if (on && !r.on) { r.w.connect(this.reverb(k, this.bus.sfx, 1.35)); r.on = true; } r.w.gain.setTargetAtTime(on ? 1 : 0, now, t / 3 + .001); } }
  play(name, { gain = 1, pan = 0, rate = 1, when = 0 } = {}) {
    const m = MIX[name]; if (!m || gain <= 0) return null;
    if (HEAVY.has(name) && !this.offline) { const have = variants(name).filter(k => raw.has(k)); if (!have.length) { const t0 = performance.now(), a = { gain, pan, rate }; ready(name + '#0').then(() => performance.now() - t0 < 350 && this.play(name, a)); return null; } if (have.length < SFX[name]) return this.start(name, m, +have[Math.floor(Math.random() * have.length)].split('#')[1], { gain, pan, rate, when }); }
    const c = this.ctx, t = Math.max(c.currentTime, when); if (!when && t - (this.last[name] ?? -9) < .022) return null; this.last[name] = t;
    const n = SFX[name]; let v = Math.floor(Math.random() * n); if (v === this.last[name + '#']) v = (v + 1) % n; this.last[name + '#'] = v; return this.start(name, m, v, { gain, pan, rate, when });
  }
  /** Any decoded file through the effects bus, with the same tone, pan and reverb handling as the synth sounds. */
  playFile(name, e, buf, { gain = 1, pan = 0, rate = 1, when = 0 } = {}) {
    const c = this.ctx, t = Math.max(c.currentTime, when), m = MIX[name] || [.8, .15], q = files.region(e, buf, 'sfx'), s = c.createBufferSource(), g = c.createGain(), p = c.createStereoPanner(), w = c.createGain(); this.last[name] = t;
    s.buffer = buf; s.playbackRate.value = rate * q.rate * (1 + (Math.random() - .5) * .04); g.gain.value = m[0] * q.gain * Math.min(1.6, gain); p.pan.value = Math.max(-1, Math.min(1, pan)); w.gain.value = m[1]; s.connect(g).connect(p).connect(this.busFor(name, gain, t)); if (!SHOUTS.has(name)) p.connect(w).connect(this.roomIn); s.onended = () => { p.disconnect(); w.disconnect(); }; s.start(t, q.start, q.len);
    return { stop: (f = .05) => { g.gain.setTargetAtTime(0, c.currentTime, f / 3); try { s.stop(c.currentTime + f * 2); } catch {} }, gain: v => g.gain.setTargetAtTime(m[0] * q.gain * v, c.currentTime, .03) };
  }
  busFor(name, gain, t) { if (!SHOUTS.has(name)) { if (gain > .55 && /^pen_(hit|drop)/.test(name)) this.react(gain * .6, 1, t); return this.bus.sfx; } this.react(gain, name === 'cheer' ? 2.6 : 1.3, t); return this.crowdIn; }
  /** The crowd rises to `amount` (0..1) at once and sinks back to its watching level over about `sec` seconds. */
  react(amount = 1, sec = 1.6, when = 0) {
    const t = Math.max(this.ctx.currentTime, when), a = Math.min(1, Math.max(0, amount)); if (t < this.reactEnd && a < this.reactAt) return; this.reactEnd = t + sec * .6; this.reactAt = a;
    const l = this.lift.gain, f = this.crowdIn.frequency; l.cancelScheduledValues(t); f.cancelScheduledValues(t); l.setTargetAtTime(REST + (1 - REST) * a, t, .05); f.setTargetAtTime(3200 + 3300 * a, t, .05); l.setTargetAtTime(REST, t + sec * .45, sec * .3); f.setTargetAtTime(3200, t + sec * .45, sec * .3);
  }
  /** One line at a time. The rest of the mix ducks until it ends. Returns the length in seconds. */
  speak(e, buf, { gain = 1, pan = 0 } = {}) {
    this.hush(); const c = this.ctx, q = files.region(e, buf, 'voice'), s = c.createBufferSource(), g = this.g(q.gain * gain), hp = c.createBiquadFilter(), p = c.createStereoPanner(), w = this.g(.07, this.roomIn); hp.type = 'highpass'; hp.frequency.value = 85; p.pan.value = pan; s.buffer = buf; s.playbackRate.value = this.paused ? 0 : q.rate; s.connect(g).connect(hp).connect(p).connect(this.bus.voice); p.connect(w);
    const me = this.line = { s, g, rate: q.rate, pos: q.start, at: c.currentTime + .01, end: q.start + q.len }; this.sayDuck(true); s.onended = () => { p.disconnect(); w.disconnect(); if (this.line === me) { this.line = null; this.sayDuck(false); } }; s.start(c.currentTime + .01, q.start, q.len); return q.len / q.rate;
  }
  hush() { const l = this.line; if (!l) return; this.line = null; this.sayDuck(false); l.g.gain.setTargetAtTime(0, this.ctx.currentTime, .02); l.s.stop(this.ctx.currentTime + .12); }
  /** Playback rate 0 holds the line in place while the pause sheet is open. */
  pause(on) { this.paused = on; this.duckAll.gain.setTargetAtTime(on ? .3 : 1, this.ctx.currentTime, .15); const l = this.line; if (!l || !!l.held === on) return; const now = this.ctx.currentTime; if (on) l.pos += Math.max(0, now - l.at) * l.rate; l.at = Math.max(l.at, now); l.held = on; l.s.playbackRate.setValueAtTime(on ? 0 : l.rate, now); }
  /** Seconds into the recording that the listener hears right now, or null when nobody speaks. */
  voiceTime() { const l = this.line; if (!l) return null; const lag = Math.min(.3, this.ctx.outputLatency || this.ctx.baseLatency || 0); return Math.min(l.end, l.held ? l.pos : l.pos + Math.max(0, this.ctx.currentTime - l.at - lag) * l.rate); }
  start(name, m, v, { gain, pan, rate, when }) {
    const c = this.ctx, t = Math.max(c.currentTime, when), s = c.createBufferSource(), g = c.createGain(), p = c.createStereoPanner(); s.buffer = this.buffer(`${name}#${v}`); s.playbackRate.value = rate * (1 + (Math.random() - .5) * (VOICED.has(name) ? .03 : .09)); g.gain.value = m[0] * Math.min(1.6, gain); p.pan.value = Math.max(-1, Math.min(1, pan)); let from = s;
    if (m[2]) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 1400 + 16000 * Math.min(1, gain) ** 1.3; f.Q.value = .4; s.connect(f); from = f; }
    from.connect(g).connect(p).connect(this.busFor(name, gain, t)); if (m[1] && !SHOUTS.has(name)) { const w = c.createGain(); w.gain.value = m[1]; p.connect(w).connect(this.roomIn); s.onended = () => { p.disconnect(); w.disconnect(); }; } else s.onended = () => p.disconnect(); s.start(t);
    return { stop: (f = .05) => { g.gain.setTargetAtTime(0, c.currentTime, f / 3); try { s.stop(c.currentTime + f * 2); } catch {} }, gain: v => g.gain.setTargetAtTime(m[0] * v, c.currentTime, .03) };
  }
  /** Named looping bed with a target level. Sources start when first heard and stop when silent. */
  bed(id, key, level, { lp = 20000, send = 0, fade = 1.4, rate = 1, bus = 'ambience' } = {}) {
    const c = this.ctx; let b = this.beds[id]; if (!b) { if (level <= 0) return; b = this.beds[id] = { g: this.g(0, this.bus[bus]), f: c.createBiquadFilter(), w: this.g(send, bus === 'beds' ? this.bus.beds : this.roomIn), level: 0 }; b.f.type = 'lowpass'; b.f.connect(b.g); if (bus !== 'beds') b.f.connect(b.w); b.wet = send; }
    b.level = level; const own = files.entries('sfx', key)[0]; b.f.frequency.setTargetAtTime(lp, c.currentTime, .4); b.w.gain.setTargetAtTime(send * level, c.currentTime, fade / 3);
    const go = () => { if (this.beds[id] !== b) return; if (b.level > 0 && !b.s) { const s = b.s = c.createBufferSource(); const file = own && files.now(own); s.buffer = file || this.buffer(key); s.loop = true; s.playbackRate.value = rate; const q = file ? files.region(own, file, 'music') : null; if (q) { s.loopStart = q.start; s.loopEnd = q.end; } const k = this.g(q ? q.gain : 1, b.f); s.connect(k); s.start(c.currentTime, q ? q.start + Math.random() * q.len : Math.random() * s.buffer.duration); } b.g.gain.setTargetAtTime(b.level, c.currentTime, fade / 3); if (b.level <= 0 && b.s) { const s = b.s; b.s = null; s.stop(c.currentTime + fade * 2); } };
    if (own && !files.now(own)) files.fetchBuffer(own).catch(() => ready(key)).then(go); else raw.has(key) || own || this.offline ? go() : ready(key).then(go);
  }
  ambience(name) {
    const A = { corridor: { murmur: .17, lp: 1200, send: .3, air: .05, birds: .05 }, classroom: { murmur: .17, lp: 1400, send: .1, air: .12, birds: .2 }, arena: { murmur: .17, lp: 1500, send: .2, air: .08, birds: .07 }, party: { murmur: .2, lp: 1700, send: .15, air: .05 }, dream: { dream: .4 } }[name] || {};
    this.place = name; this.setSpace(name === 'corridor' ? 'corridor' : name === 'dream' ? 'dream' : 'classroom'); this.bed('murmur', 'loop_murmur', A.murmur || 0, { lp: A.lp, send: A.send || 0 }); this.bed('air', 'loop_air', A.air || 0, { lp: 2600 }); this.bed('birds', 'loop_birds', A.birds || 0, { lp: 4000, send: .15 }); this.bed('dreambed', 'loop_dream', A.dream || 0, { fade: 2.4 });
  }
  crowd(v) {
    v = Math.min(1, Math.max(0, +v || 0)); if (v > (this.crowdLevel || 0) + .2 && v > .6) this.react(v, 2.6); this.crowdLevel = v; const up = (a, b) => Math.max(0, Math.min(1, (v - a) / (b - a)));
    this.bed('crowd1', 'loop_murmur', .42 * up(0, .3) * (1 - .35 * up(.6, 1)), { lp: 1700 + 2000 * v, fade: .9, rate: 1.05, bus: 'beds' }); this.bed('crowd2', 'loop_buzz', .5 * up(.25, .75), { lp: 2200 + 2600 * v, fade: .7, bus: 'beds' }); this.bed('crowd3', 'loop_roar', .62 * up(.6, 1) ** 1.2, { lp: 5000, fade: .5, bus: 'beds' });
    this.intensity = Math.max(.15, v);
  }
  /* ---------- music ---------- */
  /** Crossfades over `fade` seconds. The same name again only moves its gain. */
  music(name, at = this.ctx.currentTime + .08, file = null, { gain = 1, fade = 1.2 } = {}) {
    const c = this.ctx, now = c.currentTime, sting = name === 'win' || name === 'lose', curve = f => Float32Array.from({ length: 33 }, (_, i) => f(i / 32 * Math.PI / 2)); fade = Math.max(.03, +fade || 0);
    if (this.now?.name === name) { this.now.vol.gain.setTargetAtTime(gain, now, fade / 3); return; } const old = this.now; this.now = null;
    if (old) { const f = sting ? Math.min(fade, .7) : fade; old.end = now + f; old.fadeOut.gain.setValueCurveAtTime(curve(Math.cos), now, f); old.send?.gain.setTargetAtTime(0, now, f / 3); old.loops.forEach(s => s.stop(now + f + .1)); setTimeout(() => { this.tracks = this.tracks.filter(t => t !== old); old.loops.forEach(s => { try { s.stop(); } catch {} }); old.fadeOut.disconnect(); old.send?.disconnect(); }, (f + 1.5) * 1000); }
    // Two fade stages in a row, so a track that is replaced while still coming in leaves without a jump.
    const strip = () => { const fadeOut = this.g(1, this.bus.music), fadeIn = this.g(1, fadeOut), vol = this.g(gain, fadeIn); if (old && !sting) { fadeIn.gain.value = 0; fadeIn.gain.setValueCurveAtTime(curve(Math.sin), Math.max(now, at), fade); } return { fadeOut, vol }; };
    if (file) { // a recording: overlapping passes of the region, joined with an equal-power crossfade
      const q = files.region(file.e, file.buf, 'music'), st = strip(); this.now = { name, file, q, xf: Math.min(1.6, q.len / 5), ...st, out: st.vol, next: at, n: 0, loops: [], end: Infinity }; this.tracks.push(this.now); return; }
    const T = TRACKS[name]; if (!T) return; const st = strip(), t = { name, T, ...st, out: this.g(T.trim || 1, st.vol), step: 0, next: at, loops: [], end: Infinity }; t.parts = T.parts.map(p => ({ ...p, notes: p.tune && sargam(p.tune), pats: p.pat && p.pat.split('|').map(x => x.trim().split(/\s+/)), arps: p.arp?.split(' '), hits: p.bass?.split(' ') }));
    this.now = t; this.tracks.push(t); const loop = (key, g, rate = 1) => { const go = () => { if (this.now !== t) return; const s = this.ctx.createBufferSource(), k = this.g(0, t.out); s.buffer = this.buffer(key); s.loop = true; s.playbackRate.value = rate; s.connect(k); k.gain.setTargetAtTime(g, this.ctx.currentTime, .9); s.start(Math.max(at, this.ctx.currentTime)); t.loops.push(s); }; raw.has(key) || this.offline ? go() : ready(key).then(go); };
    if (T.drone) loop('loop_tanpura', T.drone); if (T.loopKey) loop(T.loopKey, T.loopGain);
  }
  static keys(name) { const T = TRACKS[name], K = new Set(); if (!T) return []; for (const p of T.parts) { if (p.tune) sargam(p.tune).notes.forEach(n => K.add(`${p.inst}@${SA + n.m + p.oct}`)); if (p.arp) T.chords.forEach(c => p.arp.split(' ').forEach(i => i !== '.' && K.add(`${p.inst}@${SA + chord(c)[i] + p.oct}`))); if (p.bass) T.chords.forEach(c => { K.add(`bass@${SA - 12 + chord(c)[0]}`); if (p.bass.includes('o')) K.add(`bass@${SA + chord(c)[0]}`); }); if (p.chord) ['pad@62', 'pad@74'].forEach(k => K.add(k)); if (p.pat) p.pat.split(/[\s|]+/).forEach(d => d && d !== '.' && (d === 'dha' ? ['na@0', 'ge@0'] : [d + '@0']).forEach(k => K.add(k))); } if (T.drone) K.add('loop_tanpura'); if (T.loopKey) K.add(T.loopKey); K.add('ir:plate'); return [...K]; }
  note(t, key, when, gain, { pan = 0, dur = 0, send = .3, from = 0, lp = 0, rate = 1, loop = false } = {}) {
    if (!raw.has(key) && !this.offline) { request([key]); return; } const c = this.ctx, s = c.createBufferSource(), g = c.createGain(), p = c.createStereoPanner(); s.buffer = this.buffer(key); s.playbackRate.value = rate; s.loop = loop;
    if (from) { s.playbackRate.setValueAtTime(rate * 2 ** (from / 12), when); s.playbackRate.setValueAtTime(rate * 2 ** (from / 12), when + .05); s.playbackRate.exponentialRampToValueAtTime(rate, when + .15); }
    p.pan.value = pan; let n = s; if (lp) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = lp; s.connect(f); n = f; } n.connect(g).connect(p).connect(t.out); const w = c.createGain(); w.gain.value = send; p.connect(w); w.connect(t.send || (t.send = this.sendOf(t)));
    if (loop) { g.gain.setValueAtTime(0, when); g.gain.linearRampToValueAtTime(gain, when + Math.min(1, dur * .3)); g.gain.setValueAtTime(gain, when + dur); g.gain.linearRampToValueAtTime(0, when + dur + .9); s.start(when, Math.random() * 5); s.stop(when + dur + 1); }
    else { g.gain.setValueAtTime(gain, when); if (dur) g.gain.setTargetAtTime(0, when + dur, .09); s.start(when); if (dur) s.stop(when + dur + .7); } s.onended = () => { p.disconnect(); w.disconnect(); };
  }
  sendOf(t) { return this.g((t.T.trim || 1) * t.vol.gain.value, this.plate); }
  /** Schedule every running track up to time `to`. Called by a timer live, once with the full length offline. */
  schedule(to) {
    for (const t of this.tracks) { if (t.file) { while (t.next < to + 1 && t.next < t.end) this.pass(t); continue; } const T = t.T, dt = 60 / T.bpm / T.sub; if (t.next < this.ctx.currentTime - .25) { const skip = Math.ceil((this.ctx.currentTime - t.next) / dt); t.step += skip; t.next += skip * dt; }
      while (t.next < to && t.next < t.end) { this.stepAt(t, t.next + (t.step % 2 && T.sub === 4 ? dt * .08 : 0), dt); t.step++; t.next += dt; } }
  }
  pass(t) {
    const c = this.ctx, q = t.q, once = t.file.e.loop === false, s = c.createBufferSource(), g = c.createGain(), at = Math.max(t.next, c.currentTime), d = q.len / q.rate, xf = t.xf / q.rate, up = t.n ? xf : .04, curve = f => Float32Array.from({ length: 33 }, (_, i) => f(i / 32 * Math.PI / 2) * q.gain); s.buffer = t.file.buf; s.playbackRate.value = q.rate; s.connect(g).connect(t.out);
    g.gain.setValueAtTime(0, at); g.gain.setValueCurveAtTime(curve(Math.sin), at, up); if (!once) g.gain.setValueCurveAtTime(curve(Math.cos), at + d - xf, xf); s.start(at, q.start, q.len); t.loops.push(s); s.onended = () => { t.loops = t.loops.filter(x => x !== s); g.disconnect(); }; t.n++; t.next = once ? Infinity : at + d - xf;
  }
  stepAt(t, when, dt) {
    const T = t.T, abs = Math.floor(t.step / T.bar), st = t.step % T.bar, intro = T.from || 0, rel = abs < intro ? abs : intro + (abs - intro) % T.loop, ch = chord(T.chords[rel % T.chords.length]), I = this.intensity, human = () => .86 + Math.random() * .22, break_ = t.name === 'fight' && abs > 12 && (abs - intro) % 16 === 15 && st >= 8;
    for (const p of t.parts) {
      if (abs < (p.in || 0) || (p.min && I < p.min)) continue; const send = p.drums ? .1 : p.inst === 'bass' ? .02 : .32;
      if (p.pats) { if (break_ && p.gain > .3) continue; const pat = p.pats[abs % p.pats.length], d = pat[st % pat.length]; if (d && d !== '.') for (const k of d === 'dha' ? ['na', 'ge'] : [d]) this.note(t, k + '@0', when + (Math.random() - .5) * .006, p.gain * human() * (st % 4 ? .78 : 1) * (k === 'te' || k === 'ke' ? .7 : 1), { send, pan: k === 'na' || k === 'tin' || k === 'te' ? .1 : k === 'shaker' ? -.3 : 0, rate: 1 + (Math.random() - .5) * .012 }); }
      if (p.hits) { const x = p.hits[st % p.hits.length]; if (x !== '.') this.note(t, `bass@${SA - 12 + ch[0] + (x === 'o' ? 12 : 0)}`, when, p.gain * human(), { send, dur: dt * (T.sub === 4 ? 2.4 : 2.8) }); }
      if (p.chord && st === 0) for (const [i, m] of ch.entries()) { const n = SA + m, base = n > 68 ? 74 : 62; this.note(t, `pad@${base}`, when, p.gain * (i ? .8 : 1), { send: .35, dur: dt * T.bar - .1, lp: p.dark || 2400, rate: 2 ** ((n - base) / 12), loop: true, pan: (i - 1.5) * .3 }); }
      if (p.arps) { const x = p.arps[st % p.arps.length]; if (x !== '.') this.note(t, `${p.inst}@${SA + ch[x] + p.oct}`, when, p.gain * human() * (st % 4 ? .75 : 1), { send, pan: p.pan }); }
      if (p.notes) { const bars = p.notes.steps / T.bar, at = ((abs - (p.in || 0)) % bars) * T.bar + st; for (const n of p.notes.notes) if (n.at >= at && n.at < at + 1) this.note(t, `${p.inst}@${SA + n.m + p.oct}`, when + (n.at - at) * dt, p.gain * human(), { send, pan: p.pan, dur: p.inst === 'santoor' ? 0 : Math.max(.09, n.len * dt * .94), from: n.from == null ? 0 : n.from - ((n.m % 12) + 12) % 12 }); }
    }
  }
  sayDuck(on) { const t = this.ctx.currentTime, k = on ? .08 : .4; this.duck.gain.setTargetAtTime(on ? MUSIC_DUCK : 1, t, k); this.duckRoom.gain.setTargetAtTime(on ? ROOM_DUCK : 1, t, k); }
}

/* ================= public object ================= */
const VOICES = { // pitch, rate, preferred gender
  arjun: [1.02, 1.04, 'm'], kabir: [.84, .95, 'm'], ishaan: [1.12, 1.08, 'm'], dev: [.92, 1, 'm'], vihaan: [1.2, 1.1, 'm'], player: [1, 1, 'm'], zoya: [1.12, 1.02, 'f'], rhea: [1.2, 1.06, 'f'], ananya: [1.06, .98, 'f'], meher: [1.26, 1.04, 'f'], tara: [1, .96, 'f'], teacher: [.9, .92, 'f'], narrator: [.95, .95, 'm'] };
const vol = { ...['master', 'music', 'sfx', 'ambience', 'crowd'].reduce((o, k) => (o[k] = settings[k], o), {}), voice: settings.voiceVol };
let E = null, want = { ambience: undefined, music: undefined, crowd: undefined }, timer = 0;
const lastFile = {}; let sayN = 0;
const has = f => { try { return f(); } catch (e) { if (import.meta.env?.DEV) console.warn('[audio]', e); return null; } };
const BUS = { master: 1.15, music: 1, sfx: 1.75, ambience: .6, voice: 1.5, crowd: .95 };
/** Track names that borrow another one until they have a recording. null means silence. */
const BORROW = { corridor: 'title', class: null, fight2: 'fight', final: 'fight', romance: 'dream', party: 'dream' };
const trackFor = n => files.entries('music', n).length || !(n in BORROW) ? n : BORROW[n];
function applyVol(k, t = .05) { if (!E) return; const n = k === 'master' ? E.master : E.bus[k]; n?.gain.setTargetAtTime(taper(vol[k]) * BUS[k], E.ctx.currentTime, t); }
function pickVoice(lang, sex) {
  const v = speechSynthesis.getVoices(), l = x => x.lang.replace('_', '-').toLowerCase(), F = /female|veena|heera|neerja|isha|tara|samantha|kate|serena|zira|susan|moira|tessa|karen|aditi/i, M = /(^|[^e])male|rishi|ravi|prabhat|daniel|alex|david|george|oliver|arthur|aaron/i, ok = x => (sex === 'f' ? F : M).test(x.name);
  const inn = v.filter(x => l(x) === lang.toLowerCase()), gb = v.filter(x => l(x) === 'en-gb'), en = v.filter(x => l(x).startsWith('en')); return inn.find(ok) || inn[0] || gb.find(ok) || gb[0] || en.find(ok) || en[0] || null;
}
/** Off unless the player turns on "Computer voice" in the settings. Resolves with an estimated length once it starts. */
function browserSay(text, { who, lang = 'en-IN', pitch, rate }) { return new Promise(res => { try {
  if (!('speechSynthesis' in window) || vol.voice * vol.master < .01 || !text) return res(0); const [p, r, sex] = VOICES[who] || VOICES.narrator, u = new SpeechSynthesisUtterance(text.slice(0, 400)), v = pickVoice(lang, sex); if (!v && speechSynthesis.getVoices().length) return res(0); speechSynthesis.cancel(); if (v) u.voice = v; u.lang = v?.lang || lang; u.pitch = pitch ?? p; u.rate = rate ?? r; u.volume = taper(vol.voice) * Math.sqrt(vol.master);
  const off = () => { clearTimeout(t); has(() => E?.sayDuck(false)); res(0); }, t = setTimeout(off, 2500 + text.length * 110); u.onstart = () => { has(() => E?.sayDuck(true)); res(.35 + text.length / 15 / u.rate); }; u.onend = u.onerror = off; audio._u = u; speechSynthesis.speak(u);
} catch { res(0); } }); }
export const audio = {
  /** Call from a user gesture. Safe to call again. */
  unlock() { return has(() => {
    if (!E) { const C = window.AudioContext || window.webkitAudioContext; if (!C) return; const ctx = new C({ latencyHint: 'interactive' }); E = new Engine(ctx); for (const k in vol) applyVol(k, .001); timer = setInterval(() => has(() => ctx.state === 'running' && E.schedule(ctx.currentTime + (document.hidden ? 1.4 : .32))), 70);
      if (want.ambience !== undefined) this.ambience(want.ambience); if (want.crowd !== undefined) this.crowd(want.crowd); if (want.music !== undefined) this.music(want.music, want.musicOpt); }
    if (E.ctx.state === 'suspended') E.ctx.resume(); return true; }); },
  /** Returns {stop(fade), gain(v)} or null. A file that is still loading plays up to 0.5 s late, then is skipped. */
  play(name, o) { if (!E) return null; return has(() => {
    const L = files.entries('sfx', name); if (!L.length) return E.play(name, o); if (!((o?.gain ?? 1) > 0)) return null; if (!o?.when && E.ctx.currentTime - (E.last[name] ?? -9) < .022) return null;
    const k = L.length > 1 ? L.filter(e => e !== lastFile[name]) : L, have = k.filter(files.now), e = (have.length ? have : k)[Math.floor(Math.random() * (have.length || k.length))]; lastFile[name] = e; const b = files.now(e); if (b) return E.playFile(name, e, b, o);
    const t0 = performance.now(); files.fetchBuffer(e).then(b => performance.now() - t0 < 500 && E.playFile(name, e, b, o), () => E.play(name, o)); return null; }); },
  ambience(n) { want.ambience = n; if (E) has(() => E.ambience(n)); },
  /** Crossfades to a track (null stops). gain 0..1.5 and fade in seconds. Names without a recording borrow a related track. */
  music(name, o = {}) { want.music = name; want.musicOpt = o; const still = () => E && want.music === name && want.musicOpt === o;
    if (!name) { if (E) has(() => E.music(null, undefined, null, o)); return; }
    files.loaded.then(async () => { if (want.music !== name || want.musicOpt !== o) return; const n = trackFor(name); if (!n) { if (E) has(() => E.music(null, undefined, null, o)); return; } if (E?.now?.name === n) { has(() => E.music(n, undefined, null, o)); return; }
      const e = files.entries('music', n)[0]; if (e) { try { const buf = await files.fetchBuffer(e, 'music'); if (still()) has(() => E.music(n, undefined, { e, buf }, o)); return; } catch {} }
      const need = Engine.keys(n).filter(k => !k.startsWith('loop')); request(need); if (!need.every(k => raw.has(k))) await Promise.race([Promise.all(need.map(ready)), new Promise(r => setTimeout(r, 6000))]); if (still()) has(() => E.music(n, undefined, null, o)); }); },
  /** 0..1. Also sets how many layers the fight music plays. */
  crowd(v) { want.crowd = v; if (E) has(() => E.crowd(v)); },
  /** A short rise of the crowd bed by itself: amount 0..1, seconds. Shouts, hard hits and falls already cause one. */
  react(amount, sec) { if (E) has(() => E.react(amount, sec)); },
  /** Music intensity on its own, 0..1. The next crowd() call replaces it. */
  intensity(v) { if (E) E.intensity = Math.min(1, Math.max(0, v)); },
  /** Plays the recorded line for voiceKey(who, text). Resolves as soon as it starts, with its length in seconds,
      or with 0 when nothing will be heard. A new line cuts the one before. */
  async say(text, { who = 'narrator', key = voiceKey(who, text), gain, pan, ...rest } = {}) { try {
    const n = ++sayN; await files.loaded; const e = files.entries('voice', key)[0]; if (!e) return settings.browserVoice ? await browserSay(String(text), { who, ...rest }) : 0; if (!E) return 0;
    const b = files.now(e) || await Promise.race([files.fetchBuffer(e), new Promise(r => setTimeout(r, 1500))]); if (!b || n !== sayN || !E) return 0; return has(() => E.speak(e, b, { gain, pan })) || 0;
  } catch { return 0; } },
  /** Seconds the line will last without playing it. 0 if there is no file. */
  async sayLength(text, { who = 'narrator' } = {}) { try { await files.loaded; const e = files.entries('voice', voiceKey(who, text))[0]; if (!e) return 0; const q = files.region(e, await files.fetchBuffer(e), 'voice'); return q.len / q.rate; } catch { return 0; } },
  /** Mouth shapes for a recorded line, or null: {length, sample(t) -> {sil, pp, ff, th, dd, ss, ch, aa, ee, oh, ou}, loudness(t)}. */
  voiceTrack(text, { who = 'narrator', key = voiceKey(who, text) } = {}) { return track(key); },
  /** Seconds into the line now playing, as heard (output delay removed, stands still while paused). null when nobody speaks. */
  voiceTime() { return E ? E.voiceTime() : null; },
  hush() { sayN++; has(() => E?.hush()); try { speechSynthesis.cancel(); } catch {} },
  /** Fetch and decode ahead of time. Keys: 'music/fight', 'sfx/cheer', a voice key 'arjun:1a2b3c4d5e', or {who, text}. Never rejects. */
  async preload(keys = []) { await files.loaded; await Promise.all([keys].flat().map(k => { if (k && typeof k === 'object') k = voiceKey(k.who, k.text); const m = /^(music|sfx|voice)\/(.+)$/.exec(k), kind = m ? m[1] : 'voice'; return Promise.all(files.entries(kind, m ? (kind === 'music' ? trackFor(m[2]) : m[2]) : k).map(e => files.fetchBuffer(e, kind).catch(() => null))); })); },
  /** True when a recording exists: audio.hasFile('voice', key). Only reliable after audio.manifestReady. */
  hasFile: (kind, name) => files.entries(kind, name).length > 0, manifestReady: files.loaded, voiceKey,
  setVolume(bus, v) { if (!(bus in vol)) return; vol[bus] = Math.min(1, Math.max(0, +v || 0)); has(() => applyVol(bus)); },
  /** Renders ahead of time: audio.prepare('fight'). */
  prepare(...tracks) { tracks.forEach(t => request(Engine.keys(t))); },
  names: Object.keys(SFX), door: true, get ready() { return !!E && E.ctx.state === 'running'; }, get engine() { return E; },
};

/* ================= wiring to the UI, all through window events ================= */
if (typeof window !== 'undefined') {
  addEventListener('ui:sound', e => audio.play(e.detail.name, e.detail)); addEventListener('ui:settings', e => { const k = e.detail.key; if (k === 'voiceVol') audio.setVolume('voice', e.detail.value); else if (k in vol && k !== 'voice') audio.setVolume(k, e.detail.value); });
  addEventListener('ui:pause', () => { has(() => E?.pause(true)); has(() => speechSynthesis.pause()); }); addEventListener('ui:resume', () => { has(() => E?.pause(false)); has(() => speechSynthesis.resume()); });
  document.addEventListener('visibilitychange', () => { if (!E) return; document.hidden ? E.ctx.suspend() : E.ctx.resume(); }); 
  // The synth stands in only where there is no recording, so only those sounds are rendered. Most needed first.
  const warm = async () => { const real = await files.loaded; if (real) audio.preload(['music/title']); const fx = l => request(l.filter(n => !files.entries('sfx', n).length).flatMap(variants)), tr = l => l.filter(n => !files.entries('music', n).length).forEach(n => request(Engine.keys(n))), beds = l => request(l.filter(k => !files.entries('sfx', k).length));
    fx(['ui_tick', 'ui_confirm', 'ui_back', 'ink', 'page']); request(['ir:corridor', 'ir:classroom', 'ir:plate']); tr(['title']); beds(['loop_murmur', 'loop_air', 'loop_birds']); fx(['step', 'bell', 'chair', 'door', 'box_open', 'box_close', 'pen_click', 'whoosh', 'subhit', 'heartbeat', 'flick', 'pen_hit', 'pen_hit_metal', 'pen_slide', 'pen_drop', 'pen_roll']); tr(['tension', 'fight']); fx(['gasp', 'ooh', 'cheer', 'clap_burst', 'laugh_burst']); beds(['loop_buzz', 'loop_roar']); fx(['dream_in', 'dream_out']); request(['ir:dream']); tr(['win', 'lose', 'dream']); beds(['loop_dream']); };
  if (!window.__pfNoWarm) setTimeout(warm, 50);
}

/** Offline check used by tools/ui/audio.html: renders `run(engine)` and returns the AudioBuffer. */
export async function offline(seconds, run, { rate = 44100, volumes = {} } = {}) {
  const ctx = new OfflineAudioContext(2, Math.round(seconds * rate), rate); Engine.prototype.offline = true;
  try { for (const k of ['ir:plate', 'ir:classroom', 'ir:corridor', 'ir:dream']) if (!raw.has(k)) put(k, render(k)); const e = new Engine(ctx); const V = { master: .8, music: .7, sfx: .9, ambience: .7, ...volumes }; e.master.gain.value = taper(V.master) * BUS.master; e.bus.music.gain.value = taper(V.music) * BUS.music; e.bus.sfx.gain.value = taper(V.sfx) * BUS.sfx; e.bus.ambience.gain.value = taper(V.ambience) * BUS.ambience; e.bus.voice.gain.value = taper(V.voice ?? .9) * BUS.voice; e.bus.crowd.gain.value = taper(V.crowd ?? .7) * BUS.crowd; run(e); e.schedule(seconds); return await ctx.startRendering(); } finally { Engine.prototype.offline = false; }
}
