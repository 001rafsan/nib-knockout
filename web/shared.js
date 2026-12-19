/* Shared data, save, synth sound and 2D art (pen previews + table textures). */
const TW = 560, TH = 820;          // table size in world units
const $ = id => document.getElementById(id);
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
const rnd = (a, b) => a + Math.random() * (b - a);
const seeded = s => () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
const tableCache = {};
// ---------------------------------------------------------------- data
const SKINS = [
  { id: 'mint',    name: 'Mint Graphite', L: 210, W: 20, m: 1.0,  price: 0,   desc: 'Balanced all-rounder' },
  { id: 'ink',     name: 'Ink Rocket',    L: 200, W: 24, m: 1.3,  price: 150, desc: 'Heavy fountain pen' },
  { id: 'candy',   name: 'Candy Stripe',  L: 195, W: 22, m: 1.0,  price: 200, desc: 'Sweet and steady' },
  { id: 'marker',  name: 'Neon Marker',   L: 170, W: 32, m: 1.7,  price: 250, desc: 'Short, chunky, hard to move' },
  { id: 'bamboo',  name: 'Bamboo Brush',  L: 245, W: 18, m: 0.8,  price: 300, desc: 'Long reach, light body' },
  { id: 'crystal', name: 'Crystal Quill', L: 215, W: 22, m: 1.1,  price: 400, desc: 'Shiny glass stylus' },
  { id: 'lava',    name: 'Magma Stylus',  L: 205, W: 24, m: 1.45, price: 500, desc: 'Molten heavyweight' },
  { id: 'galaxy',  name: 'Nebula Pen',    L: 228, W: 23, m: 1.25, price: 650, desc: 'Long and weighty' },
];
const TABLES = [
  { id: 'desk', name: 'Study Desk',  fric: 1400, price: 0,   desc: 'Classic grip',          side: '#6b3f22', spark: '#4f7fd6' },
  { id: 'neon', name: 'Neon Arcade', fric: 1250, price: 200, desc: 'Glowing glass top',     side: '#1a0d38', spark: '#00f0ff' },
  { id: 'zen',  name: 'Zen Garden',  fric: 1750, price: 300, desc: 'Slow, grippy stone',    side: '#3b4146', spark: '#ffd28a' },
  { id: 'ice',  name: 'Frozen Lake', fric: 600,  price: 450, desc: 'Super slippery!',       side: '#4f9cc9', spark: '#e8fbff' },
];
const skinById = id => SKINS.find(s => s.id === id) || SKINS[0];
const tableById = id => TABLES.find(t => t.id === id) || TABLES[0];
const REWARD = { easy: 40, medium: 70, hard: 120 };

// ---------------------------------------------------------------- save
const SAVE_KEY = 'nibko_save_v1';
const save = Object.assign(
  { coins: 100, pens: ['mint'], tables: ['desk'], pen: 'mint', table: 'desk', sound: true, music: true, wins: 0, losses: 0 },
  (() => { try { return JSON.parse(localStorage.getItem(SAVE_KEY) || '{}'); } catch (e) { return {}; } })()
);
const persist = () => { try { localStorage.setItem(SAVE_KEY, JSON.stringify(save)); } catch (e) {} };

// ---------------------------------------------------------------- sound (WebAudio synth)
const Snd = {
  ctx: null,
  init() {
    if (this.ctx) { if (this.ctx.state === 'suspended') this.ctx.resume(); return; }
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    const c = this.ctx = new AC();
    this.master = c.createGain(); this.master.gain.value = 0.8; this.master.connect(c.destination);
    this.sfx = c.createGain(); this.sfx.connect(this.master);
    this.mus = c.createGain(); this.mus.gain.value = save.music ? 0.1 : 0; this.mus.connect(this.master);
    const len = c.sampleRate;
    this.noiseBuf = c.createBuffer(1, len, c.sampleRate);
    const d = this.noiseBuf.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
    this.startMusic();
  },
  ok() { return this.ctx && save.sound; },
  noise(t, dur, freq, q, vol, type = 'bandpass', freqEnd) {
    const c = this.ctx, s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain();
    s.buffer = this.noiseBuf; f.type = type; f.Q.value = q;
    f.frequency.setValueAtTime(freq, t);
    if (freqEnd) f.frequency.exponentialRampToValueAtTime(freqEnd, t + dur);
    g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0008, t + dur);
    s.connect(f); f.connect(g); g.connect(this.sfx);
    s.start(t, Math.random() * 0.5); s.stop(t + dur + 0.02);
  },
  tone(t, dur, f0, f1, vol, type = 'sine', dest) {
    const c = this.ctx, o = c.createOscillator(), g = c.createGain();
    o.type = type; o.frequency.setValueAtTime(f0, t);
    if (f1 && f1 !== f0) o.frequency.exponentialRampToValueAtTime(f1, t + dur);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(vol, t + 0.012);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g); g.connect(dest || this.sfx); o.start(t); o.stop(t + dur + 0.03);
  },
  hit(k) {
    if (!this.ok()) return; const t = this.ctx.currentTime; k = clamp(k, 0.05, 1);
    this.noise(t, 0.05, 2600 + Math.random() * 1600, 4, 0.55 * k);
    this.tone(t, 0.09, 1100 + Math.random() * 400, 320, 0.28 * k, 'triangle');
    this.tone(t, 0.14, 180, 90, 0.25 * k, 'sine');
  },
  flick(p) {
    if (!this.ok()) return; const t = this.ctx.currentTime;
    this.noise(t, 0.2, 500, 1.4, 0.3 * p + 0.06, 'bandpass', 3000);
    this.tone(t, 0.05, 260, 140, 0.3, 'square');
  },
  fall() {
    if (!this.ok()) return; const t = this.ctx.currentTime;
    this.tone(t, 0.6, 700, 90, 0.22, 'triangle');
    this.noise(t + 0.55, 0.3, 260, 1, 0.6, 'lowpass');
    this.tone(t + 0.55, 0.25, 110, 50, 0.4, 'sine');
  },
  win() {
    if (!this.ok()) return; const t = this.ctx.currentTime;
    [523, 659, 784, 1047, 1319].forEach((f, i) => this.tone(t + i * 0.1, 0.3, f, f, 0.12, 'square'));
  },
  lose() {
    if (!this.ok()) return; const t = this.ctx.currentTime;
    [392, 330, 262, 196].forEach((f, i) => this.tone(t + i * 0.16, 0.35, f, f * 0.97, 0.18, 'triangle'));
  },
  click() { if (!this.ok()) return; const t = this.ctx.currentTime; this.tone(t, 0.07, 650, 1050, 0.14, 'sine'); },
  coin() {
    if (!this.ok()) return; const t = this.ctx.currentTime;
    this.tone(t, 0.08, 1320, 1320, 0.12, 'square'); this.tone(t + 0.08, 0.2, 1760, 1760, 0.12, 'square');
  },
  // small generative chiptune-ish loop
  startMusic() {
    const c = this.ctx; this.nextT = c.currentTime + 0.2; this.step = 0;
    const roots = [57, 53, 60, 55];                    // A F C G
    const chords = [[0, 3, 7], [0, 4, 7], [0, 4, 7], [0, 4, 7]];
    const pat = [0, 1, 2, 1, 2, 1, 0, 2];
    const mf = m => 440 * Math.pow(2, (m - 69) / 12);
    setInterval(() => {
      if (c.state !== 'running') return;
      while (this.nextT < c.currentTime + 0.4) {
        const s = this.step, t = this.nextT, bar = Math.floor(s / 8) % 4, r = roots[bar];
        if (s % 8 === 0) this.tone(t, 2.2, mf(r - 24), 0, 0.5, 'triangle', this.mus);
        if (s % 4 === 2) this.tone(t, 0.9, mf(r - 12 + chords[bar][1]), 0, 0.18, 'sine', this.mus);
        if (Math.random() > 0.2) {
          const n = r + chords[bar][pat[s % 8]] + (s % 16 >= 8 ? 12 : 0);
          this.tone(t, 0.25, mf(n), 0, 0.22, 'triangle', this.mus);
        }
        this.nextT += 0.28; this.step++;
      }
    }, 120);
  },
  setMusic(on) { if (this.mus) this.mus.gain.setTargetAtTime(on ? 0.1 : 0, this.ctx.currentTime, 0.2); },
};
const vibrate = ms => { if (save.sound && navigator.vibrate) try { navigator.vibrate(ms); } catch (e) {} };
// ---------------------------------------------------------------- drawing helpers
function rr(c, x, y, w, h, r) {
  r = Math.min(r, w / 2, h / 2);
  c.beginPath(); c.moveTo(x + r, y);
  c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r);
  c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath();
}
function vgrad(c, y0, y1, stops) {
  const g = c.createLinearGradient(0, y0, 0, y1);
  stops.forEach((s, i) => g.addColorStop(i / (stops.length - 1), s)); return g;
}
function hgrad(c, x0, x1, stops) {
  const g = c.createLinearGradient(x0, 0, x1, 0);
  stops.forEach((s, i) => g.addColorStop(i / (stops.length - 1), s)); return g;
}
function shine(c, x0, x1, h) {
  c.fillStyle = 'rgba(255,255,255,0.32)'; rr(c, x0, -h * 0.7, x1 - x0, h * 0.32, h * 0.16); c.fill();
}

// ---------------------------------------------------------------- pens (original designs)
function drawPen(c, skin, t) {
  const L = skin.L, W = skin.W, h = W / 2, x0 = -L / 2, x1 = L / 2;
  c.save();
  switch (skin.id) {
    case 'mint': {
      c.fillStyle = vgrad(c, -h, h, ['#ffc2d6', '#ff86ac', '#d65a82']); rr(c, x0, -h, 22, W, 6); c.fill();
      c.fillStyle = vgrad(c, -h, h, ['#f6f6f6', '#b9bcc2', '#767a82']); c.fillRect(x0 + 16, -h, 17, W);
      c.strokeStyle = 'rgba(0,0,0,.25)'; c.lineWidth = 1;
      for (let i = 0; i < 3; i++) { c.beginPath(); c.moveTo(x0 + 20 + i * 5, -h); c.lineTo(x0 + 20 + i * 5, h); c.stroke(); }
      const bx = x0 + 33, bw = L - 33 - 36;
      c.fillStyle = '#b4f3dc'; c.fillRect(bx, -h, bw, W / 3);
      c.fillStyle = '#74d9b4'; c.fillRect(bx, -h + W / 3, bw, W / 3);
      c.fillStyle = '#46b591'; c.fillRect(bx, -h + 2 * W / 3, bw, W / 3);
      c.fillStyle = 'rgba(15,70,50,.65)'; c.font = 'bold 8px sans-serif'; c.fillText('NK-2B', bx + 18, 3);
      c.fillStyle = '#f0c896'; c.beginPath(); c.moveTo(x1 - 36, -h); c.lineTo(x1 - 9, -3.2); c.lineTo(x1 - 9, 3.2); c.lineTo(x1 - 36, h); c.closePath(); c.fill();
      c.fillStyle = '#2f2f35'; c.beginPath(); c.moveTo(x1 - 10, -3.6); c.lineTo(x1, 0); c.lineTo(x1 - 10, 3.6); c.closePath(); c.fill();
      break;
    }
    case 'ink': {
      c.fillStyle = vgrad(c, -h, h, ['#3d55c4', '#1b2a6b', '#0a1033']); rr(c, x0, -h, L - 38, W, h); c.fill();
      c.fillStyle = vgrad(c, -h, h, ['#fff1b8', '#e3b43f', '#9b6d10']);
      c.fillRect(x0 + 72, -h, 6, W);
      rr(c, x0 + 8, -h - 2, 56, 5, 2.5); c.fill();
      c.beginPath(); c.arc(x0 + 62, -h + 0.5, 3.5, 0, 7); c.fill();
      c.fillStyle = vgrad(c, -h, h, ['#555', '#1c1c1c', '#000']);
      c.beginPath(); c.moveTo(x1 - 40, -h); c.lineTo(x1 - 22, -h * 0.65); c.lineTo(x1 - 22, h * 0.65); c.lineTo(x1 - 40, h); c.closePath(); c.fill();
      c.fillStyle = vgrad(c, -h, h, ['#fff1b8', '#e3b43f', '#9b6d10']);
      c.beginPath(); c.moveTo(x1 - 23, -h * 0.62); c.quadraticCurveTo(x1 - 8, -h * 0.5, x1, 0); c.quadraticCurveTo(x1 - 8, h * 0.5, x1 - 23, h * 0.62); c.closePath(); c.fill();
      c.strokeStyle = '#5b3d05'; c.lineWidth = 1; c.beginPath(); c.moveTo(x1 - 14, 0); c.lineTo(x1, 0); c.stroke();
      c.fillStyle = '#5b3d05'; c.beginPath(); c.arc(x1 - 15, 0, 1.6, 0, 7); c.fill();
      shine(c, x0 + 6, x1 - 44, h);
      break;
    }
    case 'candy': {
      c.save(); rr(c, x0, -h, L - 24, W, h); c.clip();
      c.fillStyle = '#fff7f2'; c.fillRect(x0, -h, L, W);
      c.fillStyle = '#e63946';
      for (let x = x0 - 20; x < x1; x += 18) { c.beginPath(); c.moveTo(x, h); c.lineTo(x + 9, h); c.lineTo(x + 19, -h); c.lineTo(x + 10, -h); c.closePath(); c.fill(); }
      c.fillStyle = vgrad(c, -h, h, ['rgba(255,255,255,.4)', 'rgba(255,255,255,0)', 'rgba(0,0,0,.25)']); c.fillRect(x0, -h, L, W);
      c.restore();
      c.fillStyle = vgrad(c, -h, h, ['#7fe0cf', '#2a9d8f', '#16655c']); rr(c, x0, -h, 18, W, h); c.fill();
      c.fillStyle = vgrad(c, -h, h, ['#eee', '#9aa0a6', '#5f6368']);
      c.beginPath(); c.moveTo(x1 - 26, -h * 0.8); c.lineTo(x1 - 4, -2); c.lineTo(x1 - 4, 2); c.lineTo(x1 - 26, h * 0.8); c.closePath(); c.fill();
      c.fillStyle = '#333'; c.beginPath(); c.arc(x1 - 2.5, 0, 2.5, 0, 7); c.fill();
      break;
    }
    case 'marker': {
      c.fillStyle = vgrad(c, -h, h, ['#ffffff', '#e4e4f2', '#a9a9c4']); rr(c, x0 + 50, -h, L - 50 - 16, W, 7); c.fill();
      c.fillStyle = '#ff2bd6'; c.fillRect(x0 + 80, -h, 46, W);
      c.fillStyle = '#fff'; c.font = 'bold 12px sans-serif'; c.fillText('ZAP!', x0 + 86, 4);
      c.save(); c.shadowColor = '#ff2bd6'; c.shadowBlur = 14;
      c.fillStyle = vgrad(c, -h, h, ['#ff8bf0', '#ff2bd6', '#a1008a']); rr(c, x0, -h - 2, 56, W + 4, 9); c.fill();
      c.restore();
      c.fillStyle = 'rgba(0,0,0,.25)'; c.fillRect(x0 + 52, -h - 2, 4, W + 4);
      c.fillStyle = '#222'; c.fillRect(x1 - 18, -h * 0.55, 6, W * 0.55);
      c.fillStyle = '#ff2bd6'; c.beginPath(); c.moveTo(x1 - 12, -h * 0.45); c.lineTo(x1, -h * 0.1); c.lineTo(x1, h * 0.35); c.lineTo(x1 - 12, h * 0.45); c.closePath(); c.fill();
      shine(c, x0 + 56, x1 - 20, h);
      break;
    }
    case 'bamboo': {
      c.fillStyle = vgrad(c, -h, h, ['#e9d891', '#c4ab5a', '#8a7330']); rr(c, x0, -h, L - 45, W, 4); c.fill();
      c.strokeStyle = 'rgba(70,50,10,.55)'; c.lineWidth = 2;
      for (let x = x0 + 40; x < x1 - 50; x += 46) { c.beginPath(); c.moveTo(x, -h); c.lineTo(x, h); c.stroke(); }
      c.strokeStyle = '#c2362f'; c.lineWidth = 2; c.beginPath(); c.ellipse(x0 - 7, 0, 8, 5, 0, 0, 7); c.stroke();
      c.fillStyle = '#4a2c12'; c.fillRect(x1 - 47, -h - 1, 12, W + 2);
      c.fillStyle = '#151515';
      c.beginPath(); c.moveTo(x1 - 36, -h * 0.9); c.quadraticCurveTo(x1 - 18, -h * 1.25, x1, 0); c.quadraticCurveTo(x1 - 18, h * 1.25, x1 - 36, h * 0.9); c.closePath(); c.fill();
      c.strokeStyle = 'rgba(255,255,255,.18)'; c.lineWidth = 0.8;
      for (let i = -2; i <= 2; i++) { c.beginPath(); c.moveTo(x1 - 34, i * 3); c.quadraticCurveTo(x1 - 14, i * 3.2, x1 - 2, 0); c.stroke(); }
      shine(c, x0 + 4, x1 - 50, h);
      break;
    }
    case 'crystal': {
      c.save(); c.shadowColor = '#6ff3ff'; c.shadowBlur = 16;
      c.fillStyle = 'rgba(130,235,255,.55)';
      c.beginPath(); c.moveTo(x0, 0); c.lineTo(x0 + 14, -h); c.lineTo(x1 - 30, -h); c.lineTo(x1 - 30, h); c.lineTo(x0 + 14, h); c.closePath(); c.fill();
      c.restore();
      c.strokeStyle = 'rgba(255,255,255,.75)'; c.lineWidth = 1.2;
      c.beginPath(); c.moveTo(x0, 0); c.lineTo(x0 + 14, -h); c.lineTo(x1 - 30, -h); c.lineTo(x1 - 30, h); c.lineTo(x0 + 14, h); c.closePath(); c.stroke();
      c.strokeStyle = 'rgba(255,255,255,.35)';
      for (let x = x0 + 30; x < x1 - 40; x += 26) { c.beginPath(); c.moveTo(x, -h); c.lineTo(x + 13, h); c.stroke(); }
      c.fillStyle = 'rgba(220,252,255,.8)'; c.fillRect(x0 + 16, -1.5, L - 50, 3);
      c.fillStyle = vgrad(c, -h, h, ['#ffffff', '#b8c6d6', '#6b7a8c']);
      c.beginPath(); c.moveTo(x1 - 31, -h); c.lineTo(x1, 0); c.lineTo(x1 - 31, h); c.closePath(); c.fill();
      break;
    }
    case 'lava': {
      c.fillStyle = vgrad(c, -h, h, ['#3b2e28', '#1b1410', '#080504']); rr(c, x0, -h, L - 26, W, h * 0.7); c.fill();
      const glow = 0.65 + 0.35 * Math.sin(t * 4);
      c.save(); c.shadowColor = '#ff6a00'; c.shadowBlur = 10 * glow;
      c.strokeStyle = `rgba(255,${120 + 60 * glow | 0},20,${0.6 + 0.4 * glow})`; c.lineWidth = 1.8; c.lineJoin = 'round';
      const r = seeded(7);
      for (let k = 0; k < 5; k++) {
        let x = x0 + 14 + k * 34, y = (r() - 0.5) * W * 0.8;
        c.beginPath(); c.moveTo(x, y);
        for (let s = 0; s < 4; s++) { x += 5 + r() * 7; y = clamp(y + (r() - 0.5) * 12, -h + 2, h - 2); c.lineTo(x, y); }
        c.stroke();
      }
      c.fillStyle = '#ff7a1a';
      c.beginPath(); c.moveTo(x1 - 27, -h * 0.75); c.lineTo(x1, 0); c.lineTo(x1 - 27, h * 0.75); c.closePath(); c.fill();
      c.restore();
      c.fillStyle = '#ffe08a'; c.beginPath(); c.moveTo(x1 - 10, -2); c.lineTo(x1, 0); c.lineTo(x1 - 10, 2); c.closePath(); c.fill();
      break;
    }
    case 'galaxy': {
      c.save(); rr(c, x0 + 14, -h, L - 14 - 28, W, h); c.clip();
      c.fillStyle = hgrad(c, x0, x1, ['#5a1f9e', '#2140c4', '#7a1fa2', '#1a0b4d']); c.fillRect(x0, -h, L, W);
      const ng = c.createRadialGradient(x0 + L * 0.55, 0, 2, x0 + L * 0.55, 0, 45);
      ng.addColorStop(0, 'rgba(255,120,220,.65)'); ng.addColorStop(1, 'rgba(255,120,220,0)');
      c.fillStyle = ng; c.fillRect(x0, -h, L, W);
      const r = seeded(42); c.fillStyle = '#fff';
      for (let i = 0; i < 26; i++) { c.globalAlpha = 0.4 + r() * 0.6; c.beginPath(); c.arc(x0 + 14 + r() * (L - 42), (r() - 0.5) * W, r() * 1.3 + 0.3, 0, 7); c.fill(); }
      c.globalAlpha = 1;
      c.fillStyle = vgrad(c, -h, h, ['rgba(255,255,255,.35)', 'rgba(255,255,255,0)', 'rgba(0,0,0,.35)']); c.fillRect(x0, -h, L, W);
      c.restore();
      const chrome = vgrad(c, -h, h, ['#ffffff', '#c3c9d4', '#6b7280', '#d1d5db']);
      c.fillStyle = chrome; rr(c, x0, -h, 18, W, 5); c.fill();
      c.beginPath(); c.moveTo(x1 - 30, -h); c.lineTo(x1 - 3, -2); c.lineTo(x1 - 3, 2); c.lineTo(x1 - 30, h); c.closePath(); c.fill();
      c.fillStyle = '#222'; c.beginPath(); c.arc(x1 - 2.5, 0, 2.2, 0, 7); c.fill();
      break;
    }
  }
  c.restore();
}

// ---------------------------------------------------------------- table tops
function renderTable(id) {
  if (tableCache[id]) return tableCache[id];
  const k = 2, cnv = document.createElement('canvas');
  cnv.width = TW * k; cnv.height = TH * k;
  const c = cnv.getContext('2d'); c.scale(k, k);
  rr(c, 0, 0, TW, TH, 14); c.clip();
  const r = seeded(id.length * 991 + 3);
  if (id === 'desk') {
    c.fillStyle = '#f7f3e6'; c.fillRect(0, 0, TW, TH);
    c.strokeStyle = 'rgba(70,130,220,.22)'; c.lineWidth = 1;
    for (let x = 0; x < TW; x += 22) { c.beginPath(); c.moveTo(x, 0); c.lineTo(x, TH); c.stroke(); }
    for (let y = 0; y < TH; y += 22) { c.beginPath(); c.moveTo(0, y); c.lineTo(TW, y); c.stroke(); }
    c.strokeStyle = 'rgba(230,70,90,.55)'; c.lineWidth = 2; c.beginPath(); c.moveTo(62, 0); c.lineTo(62, TH); c.stroke();
    c.fillStyle = '#d9d2bd';
    for (let y = 90; y < TH; y += 160) { c.beginPath(); c.arc(28, y, 9, 0, 7); c.fill(); }
    c.strokeStyle = 'rgba(120,70,30,.22)'; c.lineWidth = 7;
    c.beginPath(); c.arc(TW * 0.74, TH * 0.17, 48, 0.3, 5.9); c.stroke();
    c.lineWidth = 3; c.beginPath(); c.arc(TW * 0.74 + 3, TH * 0.17 + 2, 43, 2, 6.5); c.stroke();
    c.strokeStyle = 'rgba(60,60,70,.45)'; c.lineWidth = 2; c.lineCap = 'round';
    c.beginPath(); for (let a = 0; a < 18; a += 0.2) c.lineTo(140 + Math.cos(a) * a * 1.7, TH * 0.8 + Math.sin(a) * a * 1.7); c.stroke();
    c.beginPath();
    for (let i = 0; i <= 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rad = i % 2 ? 9 : 22; c.lineTo(TW * 0.8 + Math.cos(a) * rad, TH * 0.7 + Math.sin(a) * rad); }
    c.stroke();
    c.fillStyle = 'rgba(60,60,70,.35)'; c.font = 'italic bold 22px cursive'; c.fillText('flick it!', 110, TH * 0.42);
    c.strokeStyle = 'rgba(40,110,200,.45)'; c.beginPath(); c.moveTo(TW * 0.62, TH * 0.9); c.lineTo(TW * 0.66, TH * 0.86); c.lineTo(TW * 0.64, TH * 0.86); c.lineTo(TW * 0.68, TH * 0.82); c.stroke();
  } else if (id === 'neon') {
    c.fillStyle = vgrad(c, 0, TH, ['#0e1024', '#090a18', '#0e1024']); c.fillRect(0, 0, TW, TH);
    c.strokeStyle = 'rgba(0,240,255,.13)'; c.lineWidth = 1;
    for (let x = 0; x <= TW; x += 40) { c.beginPath(); c.moveTo(x, 0); c.lineTo(x, TH); c.stroke(); }
    for (let y = 0; y <= TH; y += 40) { c.beginPath(); c.moveTo(0, y); c.lineTo(TW, y); c.stroke(); }
    c.shadowColor = '#ff2a8a'; c.shadowBlur = 12; c.strokeStyle = 'rgba(255,42,138,.7)'; c.lineWidth = 3;
    c.beginPath(); c.arc(TW / 2, TH / 2, 80, 0, 7); c.stroke();
    c.beginPath(); c.moveTo(20, TH / 2); c.lineTo(TW / 2 - 80, TH / 2); c.moveTo(TW / 2 + 80, TH / 2); c.lineTo(TW - 20, TH / 2); c.stroke();
    c.shadowColor = '#00f0ff'; c.strokeStyle = 'rgba(0,240,255,.5)'; c.lineWidth = 2; rr(c, 12, 12, TW - 24, TH - 24, 10); c.stroke();
    c.shadowBlur = 0;
  } else if (id === 'zen') {
    c.fillStyle = vgrad(c, 0, TH, ['#7b8186', '#62686d', '#717a7e']); c.fillRect(0, 0, TW, TH);
    for (let i = 0; i < 400; i++) { c.fillStyle = `rgba(${r() < 0.5 ? '255,255,255' : '0,0,0'},${r() * 0.08})`; c.fillRect(r() * TW, r() * TH, 2, 2); }
    c.lineWidth = 2;
    for (let y = 8; y < TH; y += 14) {
      c.strokeStyle = 'rgba(255,255,255,.08)'; c.beginPath();
      for (let x = 0; x <= TW; x += 10) c.lineTo(x, y + Math.sin(x / 60 + y / 90) * 3); c.stroke();
    }
    const spots = [[140, 190], [420, 630]];
    for (const [sx, sy] of spots) {
      c.fillStyle = '#6a7075'; c.beginPath(); c.arc(sx, sy, 118, 0, 7); c.fill();
      c.strokeStyle = 'rgba(255,255,255,.1)';
      for (let rad = 26; rad < 118; rad += 13) { c.beginPath(); c.arc(sx, sy, rad, 0, 7); c.stroke(); }
      c.fillStyle = 'rgba(90,130,80,.55)'; c.beginPath(); c.ellipse(sx, sy, 18, 14, 0.4, 0, 7); c.fill();
    }
  } else if (id === 'ice') {
    c.fillStyle = vgrad(c, 0, TH, ['#d4f2ff', '#a6defa', '#8bcff2']); c.fillRect(0, 0, TW, TH);
    for (let i = 0; i < 14; i++) {
      const x = r() * TW, y = r() * TH, rad = 30 + r() * 80;
      const g = c.createRadialGradient(x, y, 1, x, y, rad); g.addColorStop(0, 'rgba(255,255,255,.45)'); g.addColorStop(1, 'rgba(255,255,255,0)');
      c.fillStyle = g; c.fillRect(x - rad, y - rad, rad * 2, rad * 2);
    }
    c.strokeStyle = 'rgba(255,255,255,.7)'; c.lineWidth = 1.4;
    const crack = (x, y, a, len, depth) => {
      c.beginPath(); c.moveTo(x, y);
      for (let s = 0; s < 6; s++) { a += (r() - 0.5) * 0.8; x += Math.cos(a) * len / 6; y += Math.sin(a) * len / 6; c.lineTo(x, y); }
      c.stroke();
      if (depth > 0) { crack(x, y, a + 0.7, len * 0.6, depth - 1); crack(x, y, a - 0.6, len * 0.5, depth - 1); }
    };
    for (let i = 0; i < 4; i++) crack(r() * TW, r() * TH, r() * 6.3, 90 + r() * 60, 2);
    c.strokeStyle = 'rgba(255,255,255,.35)'; c.lineWidth = 10;
    for (let i = 0; i < 5; i++) { const x = r() * TW, y = r() * TH; c.beginPath(); c.moveTo(x, y); c.lineTo(x + 60, y - 60); c.stroke(); }
  }
  tableCache[id] = cnv;
  return cnv;
}

export { TW as TW2D, TH as TH2D, $, clamp, rnd, seeded, SKINS, TABLES, skinById, tableById, REWARD, save, persist, Snd, vibrate, rr, vgrad, hgrad, drawPen, renderTable };
