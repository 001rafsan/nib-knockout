/* Nib Knockout — original pen-flicking duel game.
   All graphics and sounds are generated in code (no external assets). */
'use strict';
(() => {
const TW = 560, TH = 820;          // table size in world units
const MAXDRAG = 220;               // drag distance for full power
const JMAX = 1750;                 // impulse at full power (mass 1)
const $ = id => document.getElementById(id);
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
const rnd = (a, b) => a + Math.random() * (b - a);
const seeded = s => () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };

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

// ---------------------------------------------------------------- physics
function makeBody(skin, x, y, a) {
  return { skin, x, y, a, vx: 0, vy: 0, w: 0, L: skin.L, W: skin.W, m: skin.m,
    I: skin.m * (skin.L * skin.L + skin.W * skin.W) / 12, falling: 0, out: false, alive: true };
}
const axes = b => { const c = Math.cos(b.a), s = Math.sin(b.a); return [c, s, -s, c]; };
function corners(b) {
  const [ux, uy, vx, vy] = axes(b), hx = b.L / 2, hy = b.W / 2;
  return [[b.x + ux * hx + vx * hy, b.y + uy * hx + vy * hy], [b.x - ux * hx + vx * hy, b.y - uy * hx + vy * hy],
          [b.x - ux * hx - vx * hy, b.y - uy * hx - vy * hy], [b.x + ux * hx - vx * hy, b.y + uy * hx - vy * hy]];
}
function inOBB(px, py, b, pad = 0) {
  const [ux, uy, vx, vy] = axes(b), dx = px - b.x, dy = py - b.y;
  return Math.abs(dx * ux + dy * uy) <= b.L / 2 + pad && Math.abs(dx * vx + dy * vy) <= b.W / 2 + pad;
}
function localToWorld(b, lx, ly) {
  const [ux, uy, vx, vy] = axes(b);
  return { x: b.x + ux * lx + vx * ly, y: b.y + uy * lx + vy * ly };
}
function segInt(p1, p2, p3, p4) {
  const d = (p2[0] - p1[0]) * (p4[1] - p3[1]) - (p2[1] - p1[1]) * (p4[0] - p3[0]);
  if (Math.abs(d) < 1e-9) return null;
  const t = ((p3[0] - p1[0]) * (p4[1] - p3[1]) - (p3[1] - p1[1]) * (p4[0] - p3[0])) / d;
  const u = ((p3[0] - p1[0]) * (p2[1] - p1[1]) - (p3[1] - p1[1]) * (p2[0] - p1[0])) / d;
  if (t < 0 || t > 1 || u < 0 || u > 1) return null;
  return [p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])];
}
function applyImp(b, jx, jy, rx, ry) { b.vx += jx / b.m; b.vy += jy / b.m; b.w += (rx * jy - ry * jx) / b.I; }

function collide(A, B, onHit) {
  const a = axes(A), b = axes(B);
  const list = [[a[0], a[1]], [a[2], a[3]], [b[0], b[1]], [b[2], b[3]]];
  const dx = B.x - A.x, dy = B.y - A.y;
  let minO = 1e9, nx = 0, ny = 0;
  for (const [x, y] of list) {
    const rA = A.L / 2 * Math.abs(a[0] * x + a[1] * y) + A.W / 2 * Math.abs(a[2] * x + a[3] * y);
    const rB = B.L / 2 * Math.abs(b[0] * x + b[1] * y) + B.W / 2 * Math.abs(b[2] * x + b[3] * y);
    const d = dx * x + dy * y, o = rA + rB - Math.abs(d);
    if (o <= 0) return false;
    if (o < minO) { minO = o; const sg = d < 0 ? -1 : 1; nx = x * sg; ny = y * sg; }
  }
  // contact point = average of penetrating corners + edge crossings
  const cA = corners(A), cB = corners(B);
  let px = 0, py = 0, n = 0;
  for (const p of cA) if (inOBB(p[0], p[1], B, 0.5)) { px += p[0]; py += p[1]; n++; }
  for (const p of cB) if (inOBB(p[0], p[1], A, 0.5)) { px += p[0]; py += p[1]; n++; }
  for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) {
    const q = segInt(cA[i], cA[(i + 1) % 4], cB[j], cB[(j + 1) % 4]);
    if (q) { px += q[0]; py += q[1]; n++; }
  }
  if (n) { px /= n; py /= n; } else { px = (A.x + B.x) / 2; py = (A.y + B.y) / 2; }

  const tm = 1 / A.m + 1 / B.m;
  const corr = Math.max(minO - 0.2, 0) / tm * 0.8;
  A.x -= nx * corr / A.m; A.y -= ny * corr / A.m; B.x += nx * corr / B.m; B.y += ny * corr / B.m;

  const rax = px - A.x, ray = py - A.y, rbx = px - B.x, rby = py - B.y;
  const rvx = (B.vx - B.w * rby) - (A.vx - A.w * ray);
  const rvy = (B.vy + B.w * rbx) - (A.vy + A.w * rax);
  const vn = rvx * nx + rvy * ny;
  if (vn >= 0) return true;
  const raN = rax * ny - ray * nx, rbN = rbx * ny - rby * nx;
  const k = tm + raN * raN / A.I + rbN * rbN / B.I;
  const j = -(1 + 0.5) * vn / k;
  applyImp(A, -j * nx, -j * ny, rax, ray); applyImp(B, j * nx, j * ny, rbx, rby);
  let tx = rvx - vn * nx, ty = rvy - vn * ny; const tl = Math.hypot(tx, ty);
  if (tl > 1e-6) {
    tx /= tl; ty /= tl;
    const vt = rvx * tx + rvy * ty, raT = rax * ty - ray * tx, rbT = rbx * ty - rby * tx;
    const kt = tm + raT * raT / A.I + rbT * rbT / B.I;
    const jt = clamp(-vt / kt, -0.25 * j, 0.25 * j);
    applyImp(A, -jt * tx, -jt * ty, rax, ray); applyImp(B, jt * tx, jt * ty, rbx, rby);
  }
  if (onHit) onHit(-vn, px, py);
  return true;
}

function stepWorld(bodies, dt, fric, sim, onHit, onFall) {
  for (const b of bodies) {
    if (!b.alive) continue;
    b.x += b.vx * dt; b.y += b.vy * dt; b.a += b.w * dt;
    if (b.falling > 0) { b.falling += dt; if (b.falling > 0.75) b.alive = false; continue; }
    const sp = Math.hypot(b.vx, b.vy);
    if (sp > 0) { const ns = Math.max(0, sp - fric * dt); b.vx *= ns / sp; b.vy *= ns / sp; }
    const aw = Math.abs(b.w);
    if (aw > 0) { const na = Math.max(0, aw - fric * 6 / b.L * dt); b.w *= na / aw; }
    if (Math.abs(b.x) > TW / 2 || Math.abs(b.y) > TH / 2) {
      b.out = true;
      if (sim) b.alive = false; else { b.falling = 1e-4; onFall && onFall(b); }
    }
  }
  for (let i = 0; i < bodies.length; i++) for (let j = i + 1; j < bodies.length; j++) {
    const A = bodies[i], B = bodies[j];
    if (A.alive && B.alive && !A.falling && !B.falling) collide(A, B, onHit);
  }
}

// ---------------------------------------------------------------- CPU brain
const edgeDist = b => Math.min(TW / 2 - Math.abs(b.x), TH / 2 - Math.abs(b.y));
function simulateShot(bodies, me, plan, fric) {
  const c = bodies.map(b => ({ ...b }));
  const b = c[me], g = localToWorld(b, plan.lx, plan.ly);
  const J = plan.pw * JMAX * Math.pow(b.m, 0.6);
  applyImp(b, Math.cos(plan.ang) * J, Math.sin(plan.ang) * J, g.x - b.x, g.y - b.y);
  let hit = false; const onHit = () => { hit = true; };
  for (let f = 0; f < 330; f++) {
    for (let s = 0; s < 4; s++) stepWorld(c, 1 / 240, fric, true, onHit);
    if (c.every(q => !q.alive || (q.vx === 0 && q.vy === 0 && q.w === 0))) break;
  }
  const mine = c[me], opp = c[1 - me];
  if (mine.out && opp.out) return -800;
  if (mine.out) return -1000;
  if (opp.out) return 1000 + Math.random() * 10;
  return edgeDist(mine) - edgeDist(opp) * 1.6 + (hit ? 25 : 0);
}
function computePlan(bodies, me, diff, fric) {
  const cfg = { easy: { n: 6, an: 0.26, pn: 0.25 }, medium: { n: 22, an: 0.1, pn: 0.12 }, hard: { n: 60, an: 0.04, pn: 0.06 } }[diff];
  const b = bodies[me], o = bodies[1 - me];
  let best = null, bs = -1e9;
  for (let k = 0; k < cfg.n; k++) {
    const lx = rnd(-0.45, 0.45) * b.L, ly = (Math.random() < 0.5 ? -1 : 1) * b.W / 2;
    const g = localToWorld(b, lx, ly);
    const ang = Math.random() < 0.8 ? Math.atan2(o.y - g.y, o.x - g.x) + rnd(-0.5, 0.5) : rnd(0, Math.PI * 2);
    const plan = { lx, ly, ang, pw: rnd(0.25, 1) };
    const s = simulateShot(bodies, me, plan, fric);
    if (s > bs) { bs = s; best = plan; }
  }
  best.ang += rnd(-1, 1) * cfg.an;
  best.pw = clamp(best.pw * (1 + rnd(-1, 1) * cfg.pn), 0.12, 1);
  return best;
}

// ---------------------------------------------------------------- canvas & view
const cv = $('game'), ctx = cv.getContext('2d');
let W = 0, H = 0, DPR = 1;
const view = { s: 1, cx: 0, cy: 0 };
let bgCanvas = null;
const tableCache = {};

function resize() {
  DPR = Math.min(window.devicePixelRatio || 1, 2);
  W = window.innerWidth; H = window.innerHeight;
  cv.width = Math.round(W * DPR); cv.height = Math.round(H * DPR);
  const top = 70, bottom = 40, availH = H - top - bottom;
  view.s = Math.min((W - 24) / TW, (availH - 20) / (TH + 18));
  view.cx = W / 2; view.cy = top + availH / 2 - 9 * view.s;
  bgCanvas = renderBG(G.table.id);
  initAmbient();
}
const toWorld = e => ({ x: (e.clientX - view.cx) / view.s, y: (e.clientY - view.cy) / view.s });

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

// ---------------------------------------------------------------- backgrounds
function renderBG(id) {
  const cnv = document.createElement('canvas');
  cnv.width = Math.round(W * DPR); cnv.height = Math.round(H * DPR);
  const c = cnv.getContext('2d'); c.scale(DPR, DPR);
  const r = seeded(77), M = Math.max(W, H);
  if (id === 'desk') {
    const g = c.createRadialGradient(W * 0.25, H * 0.08, 10, W * 0.5, H * 0.5, M);
    g.addColorStop(0, '#9a6a3e'); g.addColorStop(0.45, '#4d301c'); g.addColorStop(1, '#170d07');
    c.fillStyle = g; c.fillRect(0, 0, W, H);
    c.strokeStyle = 'rgba(0,0,0,.22)'; c.lineWidth = 2;
    for (let x = 0; x < W; x += 95) { c.beginPath(); c.moveTo(x, 0); c.lineTo(x, H); c.stroke(); }
    c.strokeStyle = 'rgba(255,220,170,.05)'; c.lineWidth = 1;
    for (let i = 0; i < 60; i++) { const x = r() * W, y = r() * H; c.beginPath(); c.moveTo(x, y); c.bezierCurveTo(x + 10, y + 40, x - 10, y + 80, x + 4, y + 130); c.stroke(); }
  } else if (id === 'neon') {
    const hz = H * 0.62;
    c.fillStyle = vgrad(c, 0, hz, ['#05001a', '#25064a', '#6a0f6b']); c.fillRect(0, 0, W, hz);
    for (let i = 0; i < 90; i++) { c.fillStyle = `rgba(255,255,255,${r() * 0.8})`; c.fillRect(r() * W, r() * hz * 0.8, 1.5, 1.5); }
    const sr = Math.min(W, H) * 0.24;
    c.fillStyle = vgrad(c, hz - sr, hz, ['#ffe259', '#ff7a45', '#ff2975']);
    c.beginPath(); c.arc(W / 2, hz, sr, Math.PI, 0); c.fill();
    c.fillStyle = '#6a0f6b';
    for (let i = 0; i < 6; i++) c.fillRect(W / 2 - sr, hz - sr * 0.45 + i * sr * 0.08, sr * 2, 2 + i * 1.3);
    c.fillStyle = '#12002a'; c.fillRect(0, hz, W, H - hz);
    c.strokeStyle = 'rgba(255,41,117,.65)'; c.lineWidth = 1.5;
    for (let i = 1; i < 18; i++) { const y = hz + Math.pow(i / 17, 2.2) * (H - hz); c.beginPath(); c.moveTo(0, y); c.lineTo(W, y); c.stroke(); }
    for (let i = -14; i <= 14; i++) { c.beginPath(); c.moveTo(W / 2 + i * 8, hz); c.lineTo(W / 2 + i * W * 0.18, H); c.stroke(); }
  } else if (id === 'zen') {
    c.fillStyle = vgrad(c, 0, H, ['#eef4e8', '#b4cdb9', '#56786a']); c.fillRect(0, 0, W, H);
    c.fillStyle = 'rgba(255,250,230,.7)'; c.beginPath(); c.arc(W * 0.75, H * 0.14, Math.min(W, H) * 0.09, 0, 7); c.fill();
    const layers = [['rgba(90,125,110,.28)', 0.42], ['rgba(70,105,90,.38)', 0.55], ['rgba(50,85,70,.5)', 0.7]];
    layers.forEach(([col, base], li) => {
      c.fillStyle = col; c.beginPath(); c.moveTo(0, H);
      for (let x = 0; x <= W; x += 8) c.lineTo(x, H * base - Math.abs(Math.sin(x / (110 + li * 40) + li * 2)) * H * 0.12 - Math.sin(x / 37 + li) * 6);
      c.lineTo(W, H); c.fill();
    });
    const bamboo = (bx, bw) => {
      c.fillStyle = vgrad(c, 0, H, ['#7aa35f', '#4e7a3c']); c.fillRect(bx, 0, bw, H);
      c.fillStyle = 'rgba(30,60,20,.5)'; for (let y = 40; y < H; y += 120) c.fillRect(bx - 1, y, bw + 2, 4);
    };
    bamboo(8, 14); bamboo(30, 9); bamboo(W - 24, 15); bamboo(W - 42, 8);
  } else if (id === 'ice') {
    c.fillStyle = vgrad(c, 0, H, ['#020617', '#0b1d3a', '#15426a']); c.fillRect(0, 0, W, H);
    for (let i = 0; i < 140; i++) { c.fillStyle = `rgba(255,255,255,${r() * 0.9})`; c.fillRect(r() * W, r() * H * 0.7, 1.4, 1.4); }
    c.globalCompositeOperation = 'lighter';
    [['rgba(60,255,170,.10)', 0.18, 0], ['rgba(80,200,255,.09)', 0.26, 2], ['rgba(170,90,255,.07)', 0.34, 4]].forEach(([col, base, ph]) => {
      for (let w = 70; w > 10; w -= 15) {
        c.strokeStyle = col; c.lineWidth = w; c.beginPath();
        for (let x = -20; x <= W + 20; x += 12) c.lineTo(x, H * base + Math.sin(x / 120 + ph) * 40 + Math.sin(x / 47) * 10);
        c.stroke();
      }
    });
    c.globalCompositeOperation = 'source-over';
    c.fillStyle = '#e6f6ff'; c.beginPath(); c.moveTo(0, H);
    for (let x = 0; x <= W; x += 10) c.lineTo(x, H * 0.9 - Math.sin(x / 90) * 18 - Math.sin(x / 31) * 5);
    c.lineTo(W, H); c.fill();
  }
  return cnv;
}

// ambient particles per theme
let ambient = [];
function initAmbient() {
  ambient = [];
  for (let i = 0; i < 40; i++) ambient.push({ x: Math.random() * W, y: Math.random() * H, s: Math.random(), r: Math.random() * 6.28 });
}
function drawAmbient(dt) {
  const id = G.table.id;
  for (const p of ambient) {
    if (id === 'desk') { p.x += Math.sin(G.time * 0.5 + p.r) * 6 * dt; p.y -= (4 + p.s * 6) * dt; }
    else if (id === 'neon') { p.y -= (20 + p.s * 40) * dt; }
    else if (id === 'zen') { p.x += (18 + p.s * 20) * dt; p.y += (25 + p.s * 25) * dt; p.r += dt * 2; }
    else { p.y += (20 + p.s * 40) * dt; p.x += Math.sin(G.time + p.r) * 10 * dt; }
    if (p.y < -10) p.y = H + 10; if (p.y > H + 10) p.y = -10; if (p.x > W + 10) p.x = -10; if (p.x < -10) p.x = W + 10;
    ctx.save(); ctx.translate(p.x, p.y);
    if (id === 'desk') { ctx.fillStyle = `rgba(255,225,170,${0.15 + p.s * 0.25})`; ctx.beginPath(); ctx.arc(0, 0, 1 + p.s * 1.5, 0, 7); ctx.fill(); }
    else if (id === 'neon') { ctx.fillStyle = p.s > 0.5 ? 'rgba(0,240,255,.6)' : 'rgba(255,42,138,.6)'; ctx.fillRect(-1.5, -1.5, 3, 3); }
    else if (id === 'zen') { ctx.rotate(p.r); ctx.fillStyle = 'rgba(255,170,200,.8)'; ctx.beginPath(); ctx.ellipse(0, 0, 5, 2.6, 0, 0, 7); ctx.fill(); }
    else { ctx.fillStyle = 'rgba(255,255,255,.85)'; ctx.beginPath(); ctx.arc(0, 0, 1 + p.s * 2, 0, 7); ctx.fill(); }
    ctx.restore();
  }
}

// ---------------------------------------------------------------- game state
const G = {
  state: 'menu', mode: 'cpu', diff: 'medium', table: tableById(save.table), bodies: [],
  turn: 0, shooter: 0, scores: [0, 0], round: 1, aim: null, ai: null, time: 0, moveT: 0,
  particles: [], popups: [], shake: 0, lastHit: 0, after: null, prevState: null, skins: [],
};
const isHuman = i => !G.auto && (G.mode === '2p' || i === 0);

function setupDemo() {
  G.table = tableById(save.table);
  const p1 = skinById(save.pen), p2 = SKINS[(SKINS.indexOf(p1) + 3) % SKINS.length];
  G.bodies = [makeBody(p1, -40, TH * 0.26, -0.15), makeBody(p2, 40, -TH * 0.26, Math.PI + 0.2)];
  G.particles = []; G.popups = [];
}

function startMatch(mode, diff) {
  G.mode = mode; G.diff = diff || G.diff;
  G.table = tableById(save.table);
  const p1 = skinById(save.pen);
  let p2;
  if (mode === 'cpu') { const others = SKINS.filter(s => s !== p1); p2 = others[Math.floor(Math.random() * others.length)]; }
  else p2 = SKINS[(SKINS.indexOf(p1) + 1) % SKINS.length];
  G.skins = [p1, p2];
  G.scores = [0, 0]; G.round = 1; G.turn = 0;
  bgCanvas = renderBG(G.table.id); initAmbient();
  showScreen(null); $('hud').classList.remove('hidden'); $('hint').classList.remove('hidden');
  $('p1name').textContent = mode === 'cpu' ? 'YOU' : 'P1';
  $('p2name').textContent = mode === 'cpu' ? 'CPU' : 'P2';
  startRound();
}

function startRound() {
  const j = () => rnd(-0.18, 0.18);
  G.bodies = [makeBody(G.skins[0], rnd(-60, 60), TH * 0.27, j()), makeBody(G.skins[1], rnd(-60, 60), -TH * 0.27, Math.PI + j())];
  G.particles = []; G.popups = []; G.aim = null;
  banner('ROUND ' + G.round);
  G.state = 'wait';
  G.after = { t: 1.1, fn: beginTurn };
  updHUD();
}

function beginTurn() {
  G.aim = null;
  if (!isHuman(G.turn)) {
    G.state = 'cpu';
    G.ai = { t: 0, plan: computePlan(G.bodies, G.turn, G.diff, G.table.fric) };
  } else G.state = 'aim';
  updHUD();
}

function shoot(i, lx, ly, dx, dy, pw) {
  const b = G.bodies[i], g = localToWorld(b, lx, ly);
  const J = pw * JMAX * Math.pow(b.m, 0.6);
  applyImp(b, dx * J, dy * J, g.x - b.x, g.y - b.y);
  Snd.flick(pw); vibrate(12);
  G.state = 'moving'; G.moveT = 0; G.shooter = i; G.aim = null; G.ai = null;
  updHUD();
}

function settled() {
  for (const b of G.bodies) {
    if (!b.alive) continue;
    if (b.falling > 0) return false;
    if (Math.hypot(b.vx, b.vy) > 3 || Math.abs(b.w) > 0.05) return false;
  }
  return true;
}

function endTurn() {
  for (const b of G.bodies) { b.vx = b.vy = b.w = 0; }
  const o0 = G.bodies[0].out, o1 = G.bodies[1].out;
  if (o0 || o1) roundEnd(o0 && o1 ? 1 - G.shooter : (o0 ? 1 : 0));
  else { G.turn = 1 - G.turn; beginTurn(); }
}

function roundEnd(w) {
  G.scores[w]++; G.state = 'roundover'; updHUD();
  const human = G.mode === '2p' || w === 0;
  if (human) Snd.win(); else Snd.lose();
  const label = G.mode === 'cpu' ? (w === 0 ? 'NICE HIT!' : 'CPU SCORES') : `P${w + 1} SCORES`;
  banner(label);
  G.after = {
    t: 1.8, fn: () => {
      if (G.scores[w] >= 2) matchEnd(w);
      else { G.round++; G.turn = 1 - w; startRound(); }
    }
  };
}

function matchEnd(w) {
  G.state = 'over';
  $('hud').classList.add('hidden'); $('hint').classList.add('hidden');
  let title, reward;
  if (G.mode === 'cpu') {
    if (w === 0) { title = 'VICTORY!'; reward = REWARD[G.diff]; save.wins++; Snd.win(); }
    else { title = 'DEFEAT'; reward = 10; save.losses++; Snd.lose(); }
  } else { title = `PLAYER ${w + 1} WINS!`; reward = 15; Snd.win(); }
  save.coins += reward; persist();
  setTimeout(() => Snd.coin(), 600);
  $('resTitle').textContent = title;
  $('resScore').textContent = `${G.scores[0]} - ${G.scores[1]}`;
  $('resReward').innerHTML = `<span class="coin"></span>+${reward}`;
  showScreen('result');
}

function updHUD() {
  const dots = n => '<i class="' + (n >= 1 ? 'on' : '') + '"></i><i class="' + (n >= 2 ? 'on' : '') + '"></i>';
  $('p1dots').innerHTML = dots(G.scores[0]); $('p2dots').innerHTML = dots(G.scores[1]);
  $('roundText').textContent = 'ROUND ' + G.round + (G.mode === 'cpu' ? ' · ' + G.diff.toUpperCase() : '');
  let t = '';
  if (G.state === 'aim') t = G.mode === 'cpu' ? 'YOUR TURN' : `PLAYER ${G.turn + 1}`;
  else if (G.state === 'cpu') t = 'CPU AIMING…';
  $('turnText').textContent = t;
  $('turnText').style.color = G.turn === 0 ? '#7cf0c0' : '#ff8fb8';
}

function banner(text) {
  const b = $('banner'); b.textContent = text;
  b.classList.remove('show'); void b.offsetWidth; b.classList.add('show');
}

// physics event callbacks
function onHit(v, px, py) {
  if (v < 40 || G.time - G.lastHit < 0.07) return;
  G.lastHit = G.time;
  const k = v / 900;
  Snd.hit(k); if (v > 300) vibrate(20);
  G.shake = Math.min(14, v / 70);
  const n = Math.min(26, 4 + v / 40 | 0);
  for (let i = 0; i < n; i++) {
    const a = Math.random() * 6.28, s = rnd(60, 160 + v * 0.4);
    G.particles.push({ x: px, y: py, vx: Math.cos(a) * s, vy: Math.sin(a) * s, life: 0, max: rnd(0.25, 0.6), c: i % 3 ? G.table.spark : '#fff', sz: rnd(2, 5) });
  }
  if (v > 650) G.popups.push({ x: px, y: py, t: 0, text: ['BAM!', 'WHACK!', 'POW!', 'CRACK!'][Math.random() * 4 | 0] });
}
function onFall(b) {
  Snd.fall(); vibrate(60);
  G.popups.push({ x: clamp(b.x, -TW / 2 + 60, TW / 2 - 60), y: clamp(b.y, -TH / 2 + 30, TH / 2 - 30), t: 0, text: 'OUT!' });
}

// ---------------------------------------------------------------- input
cv.addEventListener('pointerdown', e => {
  Snd.init();
  if (G.state !== 'aim' || !isHuman(G.turn) || G.aim) return;
  const p = toWorld(e), b = G.bodies[G.turn];
  if (!inOBB(p.x, p.y, b, 45)) return;
  const [ux, uy, vx, vy] = axes(b);
  const lx = clamp((p.x - b.x) * ux + (p.y - b.y) * uy, -b.L / 2, b.L / 2);
  const ly = clamp((p.x - b.x) * vx + (p.y - b.y) * vy, -b.W / 2, b.W / 2);
  G.aim = { lx, ly, px: p.x, py: p.y, id: e.pointerId };
  try { cv.setPointerCapture(e.pointerId); } catch (err) {}
});
cv.addEventListener('pointermove', e => {
  if (!G.aim || e.pointerId !== G.aim.id) return;
  const p = toWorld(e); G.aim.px = p.x; G.aim.py = p.y;
});
const release = e => {
  if (!G.aim || e.pointerId !== G.aim.id) return;
  const a = aimInfo();
  if (e.type === 'pointerup' && a.pw > 0.06 && G.state === 'aim') shoot(G.turn, G.aim.lx, G.aim.ly, a.dx, a.dy, a.pw);
  G.aim = null;
};
cv.addEventListener('pointerup', release);
cv.addEventListener('pointercancel', release);

function aimInfo() {
  const b = G.bodies[G.turn], g = localToWorld(b, G.aim.lx, G.aim.ly);
  const ddx = G.aim.px - g.x, ddy = G.aim.py - g.y, d = Math.hypot(ddx, ddy) || 1;
  return { g, dx: -ddx / d, dy: -ddy / d, pw: Math.min(d / MAXDRAG, 1), fx: G.aim.px, fy: G.aim.py };
}

// ---------------------------------------------------------------- loop
let last = performance.now();
function frame(now) {
  const dt = Math.min(0.033, (now - last) / 1000); last = now;
  update(dt); render(dt);
  requestAnimationFrame(frame);
}

function update(dt) {
  G.time += dt;
  if (G.state === 'paused') return;
  if (G.after) { G.after.t -= dt; if (G.after.t <= 0) { const f = G.after.fn; G.after = null; f(); } }
  if (G.state === 'moving' || G.state === 'roundover' || G.state === 'wait') {
    const sub = 8;
    for (let i = 0; i < sub; i++) stepWorld(G.bodies, dt / sub, G.table.fric, false, onHit, onFall);
    if (G.state === 'moving') { G.moveT += dt; if (settled() || G.moveT > 14) endTurn(); }
  } else if (G.state === 'cpu' && G.ai) {
    G.ai.t += dt;
    if (G.ai.t > 1.05) { const p = G.ai.plan; shoot(G.turn, p.lx, p.ly, Math.cos(p.ang), Math.sin(p.ang), p.pw); }
  }
  for (const p of G.particles) { p.life += dt; p.x += p.vx * dt; p.y += p.vy * dt; p.vx *= 0.92; p.vy *= 0.92; }
  G.particles = G.particles.filter(p => p.life < p.max);
  for (const p of G.popups) p.t += dt;
  G.popups = G.popups.filter(p => p.t < 1);
  G.shake *= Math.pow(0.002, dt);
}

function drawBody(b, active) {
  const f = b.falling > 0 ? b.falling / 0.75 : 0, sc = 1 - 0.55 * f;
  ctx.save(); ctx.globalAlpha = 1 - f * 0.9;
  ctx.save(); ctx.translate(b.x + 5 + f * 30, b.y + 8 + f * 40); ctx.rotate(b.a); ctx.scale(sc, sc);
  ctx.fillStyle = 'rgba(0,0,0,.32)'; rr(ctx, -b.L / 2, -b.W / 2, b.L, b.W, b.W / 2); ctx.fill();
  ctx.restore();
  ctx.translate(b.x, b.y); ctx.rotate(b.a); ctx.scale(sc, sc);
  if (active) {
    const pulse = 0.5 + 0.5 * Math.sin(G.time * 6);
    ctx.strokeStyle = `rgba(255,255,255,${0.35 + pulse * 0.5})`; ctx.lineWidth = 3;
    rr(ctx, -b.L / 2 - 8, -b.W / 2 - 8, b.L + 16, b.W + 16, b.W / 2 + 8); ctx.stroke();
  }
  drawPen(ctx, b.skin, G.time);
  ctx.restore();
}

function drawAimArrow(g, dx, dy, pw, fx, fy) {
  ctx.save();
  ctx.setLineDash([8, 8]); ctx.strokeStyle = 'rgba(255,255,255,.6)'; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(g.x, g.y); ctx.lineTo(fx, fy); ctx.stroke(); ctx.setLineDash([]);
  const len = 40 + pw * 260, ex = g.x + dx * len, ey = g.y + dy * len;
  const col = `hsl(${120 - 120 * pw},95%,55%)`;
  ctx.shadowColor = col; ctx.shadowBlur = 12;
  ctx.strokeStyle = col; ctx.lineWidth = 7; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(g.x, g.y); ctx.lineTo(ex - dx * 14, ey - dy * 14); ctx.stroke();
  ctx.fillStyle = col; ctx.beginPath();
  ctx.moveTo(ex + dx * 8, ey + dy * 8); ctx.lineTo(ex - dx * 18 - dy * 14, ey - dy * 18 + dx * 14); ctx.lineTo(ex - dx * 18 + dy * 14, ey - dy * 18 - dx * 14);
  ctx.closePath(); ctx.fill();
  ctx.shadowBlur = 0;
  ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(g.x, g.y, 7, 0, 7); ctx.fill();
  ctx.font = 'bold 22px sans-serif'; ctx.textAlign = 'center';
  ctx.lineWidth = 4; ctx.strokeStyle = 'rgba(0,0,0,.6)';
  const tx = fx, ty = fy + (fy > g.y ? 34 : -22);
  ctx.strokeText(Math.round(pw * 100) + '%', tx, ty); ctx.fillText(Math.round(pw * 100) + '%', tx, ty);
  ctx.restore();
}

function render(dt) {
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  if (bgCanvas) ctx.drawImage(bgCanvas, 0, 0, W, H);
  drawAmbient(dt);
  ctx.save();
  const sh = G.shake;
  ctx.translate(view.cx + rnd(-sh, sh), view.cy + rnd(-sh, sh)); ctx.scale(view.s, view.s);

  // table body
  ctx.save(); ctx.shadowColor = 'rgba(0,0,0,.6)'; ctx.shadowBlur = 40; ctx.shadowOffsetY = 25;
  ctx.fillStyle = G.table.side; rr(ctx, -TW / 2, -TH / 2, TW, TH + 18, 14); ctx.fill(); ctx.restore();
  ctx.fillStyle = 'rgba(0,0,0,.25)'; rr(ctx, -TW / 2, TH / 2 - 6, TW, 24, 10); ctx.fill();
  ctx.drawImage(renderTable(G.table.id), -TW / 2, -TH / 2, TW, TH);
  if (G.table.id === 'neon') {
    ctx.save(); const p = 0.6 + 0.4 * Math.sin(G.time * 2.5);
    ctx.shadowColor = '#ff2a8a'; ctx.shadowBlur = 25 * p; ctx.strokeStyle = `rgba(255,42,138,${0.5 + 0.5 * p})`; ctx.lineWidth = 4;
    rr(ctx, -TW / 2 + 2, -TH / 2 + 2, TW - 4, TH - 4, 13); ctx.stroke(); ctx.restore();
  }

  const active = (G.state === 'aim' && isHuman(G.turn) && !G.aim) ? G.turn : -1;
  G.bodies.forEach((b, i) => { if (b.alive) drawBody(b, i === active); });

  if (G.aim && G.state === 'aim') { const a = aimInfo(); drawAimArrow(a.g, a.dx, a.dy, a.pw, a.fx, a.fy); }
  if (G.state === 'cpu' && G.ai && G.ai.t > 0.2) {
    const p = G.ai.plan, b = G.bodies[G.turn], g = localToWorld(b, p.lx, p.ly);
    const pw = p.pw * Math.min(1, (G.ai.t - 0.2) / 0.7), dx = Math.cos(p.ang), dy = Math.sin(p.ang);
    drawAimArrow(g, dx, dy, pw, g.x - dx * pw * MAXDRAG, g.y - dy * pw * MAXDRAG);
  }

  for (const p of G.particles) {
    ctx.globalAlpha = 1 - p.life / p.max; ctx.fillStyle = p.c;
    ctx.beginPath(); ctx.arc(p.x, p.y, p.sz, 0, 7); ctx.fill();
  }
  ctx.globalAlpha = 1;
  ctx.textAlign = 'center'; ctx.font = '900 40px sans-serif';
  for (const p of G.popups) {
    const s = p.t < 0.15 ? p.t / 0.15 * 1.2 : 1.2 - Math.min(0.2, (p.t - 0.15));
    ctx.save(); ctx.globalAlpha = 1 - Math.max(0, p.t - 0.6) / 0.4;
    ctx.translate(p.x, p.y - p.t * 40); ctx.scale(s, s); ctx.rotate(-0.1);
    ctx.lineWidth = 8; ctx.strokeStyle = '#2b0b3a'; ctx.strokeText(p.text, 0, 0);
    ctx.fillStyle = p.text === 'OUT!' ? '#ff4d6d' : '#ffd23f'; ctx.fillText(p.text, 0, 0);
    ctx.restore();
  }
  ctx.restore();
}

// ---------------------------------------------------------------- UI
const screens = ['menu', 'diff', 'shop', 'pause', 'result'];
function showScreen(id) {
  screens.forEach(s => $(s).classList.toggle('show', s === id));
  document.querySelectorAll('.coinVal').forEach(el => el.textContent = save.coins);
  if (id === 'menu') {
    $('statsLine').textContent = save.wins + save.losses ? `Wins ${save.wins} · Losses ${save.losses}` : 'Tip: hit near the end of your pen to make it spin';
    $('btnSound').classList.toggle('off', !save.sound); $('btnMusic').classList.toggle('off', !save.music);
  }
}
function goMenu() {
  G.state = 'menu'; G.after = null; G.aim = null; G.ai = null;
  $('hud').classList.add('hidden'); $('hint').classList.add('hidden');
  setupDemo(); bgCanvas = renderBG(G.table.id); initAmbient();
  showScreen('menu');
}
const onClick = (id, fn) => $(id).addEventListener('click', () => { Snd.init(); Snd.click(); fn(); });
onClick('btnCpu', () => showScreen('diff'));
onClick('btn2p', () => startMatch('2p'));
onClick('btnShop', () => { buildShop(shopTab); showScreen('shop'); });
onClick('btnSound', () => { save.sound = !save.sound; persist(); showScreen('menu'); });
onClick('btnMusic', () => { save.music = !save.music; persist(); Snd.setMusic(save.music); showScreen('menu'); });
onClick('pauseBtn', () => pauseGame());
onClick('btnResume', () => { showScreen(null); G.state = G.prevState; });
onClick('btnRestart', () => startMatch(G.mode, G.diff));
onClick('btnQuit', goMenu);
onClick('btnRematch', () => startMatch(G.mode, G.diff));
onClick('btnMenu', goMenu);
document.querySelectorAll('[data-diff]').forEach(b => b.addEventListener('click', () => { Snd.init(); Snd.click(); startMatch('cpu', b.dataset.diff); }));
document.querySelectorAll('[data-back]').forEach(b => b.addEventListener('click', () => { Snd.click(); goMenu(); }));

function pauseGame() {
  if (['menu', 'over', 'paused'].includes(G.state)) return;
  G.prevState = G.state; G.state = 'paused'; G.aim = null; showScreen('pause');
}

// shop
let shopTab = 'pens';
document.querySelectorAll('.tab').forEach(t => t.addEventListener('click', () => {
  Snd.click(); shopTab = t.dataset.tab;
  document.querySelectorAll('.tab').forEach(x => x.classList.toggle('active', x === t));
  buildShop(shopTab);
}));
function buildShop(tab) {
  const grid = $('shopGrid'); grid.innerHTML = '';
  const items = tab === 'pens' ? SKINS : TABLES;
  const owned = tab === 'pens' ? save.pens : save.tables;
  const eqId = tab === 'pens' ? save.pen : save.table;
  for (const it of items) {
    const card = document.createElement('div');
    card.className = 'card' + (it.id === eqId ? ' equipped' : '');
    const pc = document.createElement('canvas');
    if (tab === 'pens') {
      pc.width = 320; pc.height = 110;
      const c = pc.getContext('2d'), s = Math.min(280 / it.L, 70 / it.W);
      c.translate(160, 55); c.rotate(-0.14); c.scale(s, s); drawPen(c, it, 0);
    } else {
      pc.width = 240; pc.height = 300;
      const c = pc.getContext('2d');
      c.fillStyle = it.side; rr(c, 30, 14, 180, 272, 10); c.fill();
      c.drawImage(renderTable(it.id), 30, 10, 180, 263);
    }
    card.appendChild(pc);
    const nm = document.createElement('div'); nm.className = 'nm'; nm.textContent = it.name; card.appendChild(nm);
    const ds = document.createElement('div'); ds.className = 'ds'; ds.textContent = it.desc; card.appendChild(ds);
    const bar = (label, v) => { const d = document.createElement('div'); d.className = 'bar'; d.innerHTML = `<span>${label}</span><div><i style="width:${clamp(v, 0.08, 1) * 100}%"></i></div>`; card.appendChild(d); };
    if (tab === 'pens') { bar('Weight', (it.m - 0.6) / 1.2); bar('Length', (it.L - 150) / 110); }
    else bar('Grip', (it.fric - 400) / 1500);
    const btn = document.createElement('button');
    if (it.id === eqId) { btn.textContent = 'EQUIPPED'; btn.className = 'on'; }
    else if (owned.includes(it.id)) {
      btn.textContent = 'EQUIP'; btn.className = 'eq';
      btn.onclick = () => { Snd.click(); if (tab === 'pens') save.pen = it.id; else save.table = it.id; persist(); afterShopChange(); };
    } else {
      btn.innerHTML = `<span class="coin"></span>${it.price}`; btn.className = 'buy' + (save.coins < it.price ? ' cant' : '');
      btn.onclick = () => {
        if (save.coins < it.price) { Snd.lose(); return; }
        save.coins -= it.price; owned.push(it.id);
        if (tab === 'pens') save.pen = it.id; else save.table = it.id;
        persist(); Snd.coin(); afterShopChange();
      };
    }
    card.appendChild(btn);
    grid.appendChild(card);
  }
}
function afterShopChange() {
  setupDemo(); bgCanvas = renderBG(G.table.id); initAmbient();
  buildShop(shopTab); document.querySelectorAll('.coinVal').forEach(el => el.textContent = save.coins);
}

// pause/resume on app switch
document.addEventListener('visibilitychange', () => {
  if (document.hidden) { pauseGame(); if (Snd.ctx) Snd.ctx.suspend(); }
  else if (Snd.ctx) Snd.ctx.resume();
});

// Android hardware back button (Capacitor)
const CapApp = window.Capacitor && window.Capacitor.Plugins && window.Capacitor.Plugins.App;
if (CapApp) {
  CapApp.addListener('backButton', () => {
    if ($('menu').classList.contains('show')) CapApp.exitApp();
    else if ($('pause').classList.contains('show')) { showScreen(null); G.state = G.prevState; }
    else if (['aim', 'cpu', 'moving', 'wait', 'roundover'].includes(G.state)) pauseGame();
    else goMenu();
  });
}

window.addEventListener('resize', resize);
setupDemo();
resize();
showScreen('menu');
requestAnimationFrame(frame);
// debug: #autoplay makes the CPU play both sides
if (location.hash === '#autoplay') { G.auto = true; startMatch('cpu', 'hard'); }
})();
