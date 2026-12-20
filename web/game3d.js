/* Nib Knockout 3D — original pen-flicking duel.
   Rendering: three.js   Physics: Rapier (WASM rigid bodies, CCD, gravity, real tipping off edges)
   All art & sound are generated in code. */
import * as THREE from 'three';
import RAPIER from './lib/rapier.mjs';
await RAPIER.init();
import { TW2D, TH2D, $, clamp, rnd, SKINS, TABLES, skinById, tableById, REWARD, save, persist, Snd, vibrate, rr, drawPen, renderTable } from './shared.js';

// ------------------------------------------------------------------ constants
const S = 0.01, TW = TW2D * S, TD = TH2D * S;       // table 5.6 x 8.2
const FLOOR_Y = -4.2, GRAV = 38, OUT_Y = -0.45;
// where each pen's weight sits along its body (fraction of half-length, + = tip end). Heavy nib / cap = uneven spin.
const COM = { mint: 0, ink: 0.22, candy: 0.06, marker: -0.28, bamboo: -0.12, crystal: 0.1, lava: 0.18, galaxy: -0.1 };
const grams = sk => Math.round(sk.m * 10) + ' g';
const JMAX = 16, LIFT = 0.02, MAXDRAG = 2.3;
const FRIC = { desk: 0.32, neon: 0.26, zen: 0.42, ice: 0.14 };
const AI_CFG = { easy: { n: 6, an: 0.26, pn: 0.25 }, medium: { n: 18, an: 0.1, pn: 0.12 }, hard: { n: 40, an: 0.04, pn: 0.06 } };

Snd.thud = function (k) {
  if (!this.ok()) return; const t = this.ctx.currentTime; k = clamp(k, 0.05, 1);
  this.noise(t, 0.14, 240, 1, 0.55 * k, 'lowpass'); this.tone(t, 0.16, 150, 55, 0.4 * k, 'sine');
};

// ------------------------------------------------------------------ renderer / scene
const canvas = $('game');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
const MAX_ANISO = renderer.capabilities.getMaxAnisotropy();

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 200);
const hemi = new THREE.HemisphereLight(0xffffff, 0x444444, 0.8);
scene.add(hemi);
const sun = new THREE.DirectionalLight(0xffffff, 2.2);
sun.position.set(4, 14, 7); sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -8, right: 8, top: 8, bottom: -8, near: 1, far: 45 });
sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02;
scene.add(sun, sun.target);

// ------------------------------------------------------------------ texture helpers
function canvasTex(w, h, draw, repeat) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = MAX_ANISO;
  if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(repeat[0], repeat[1]); }
  return t;
}
const std = (color, o = {}) => new THREE.MeshStandardMaterial(Object.assign({ color, roughness: 0.5, metalness: 0 }, o));
const texCache = {};
const once = (k, f) => texCache[k] || (texCache[k] = f());

// ------------------------------------------------------------------ pen models (original designs)
function cylX(r0, r1, x0, x1, mat, seg = 24) {
  const g = new THREE.CylinderGeometry(r1, r0, x1 - x0, seg, 1);
  g.rotateZ(-Math.PI / 2);
  const m = new THREE.Mesh(g, mat); m.position.x = (x0 + x1) / 2;
  m.castShadow = true; m.receiveShadow = true; return m;
}
function sph(r, x, mat, sx = 0.6) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(r, 20, 14), mat);
  m.position.x = x; m.scale.x = sx; m.castShadow = true; return m;
}
function makePenMesh(skin) {
  const L = skin.L * S, r = skin.W * S / 2, x0 = -L / 2, x1 = L / 2;
  const g = new THREE.Group(); const add = m => (g.add(m), m);
  const gold = std('#e3b43f', { metalness: 1, roughness: 0.25 });
  const chrome = std('#d9dee6', { metalness: 1, roughness: 0.15 });
  g.userData.pulse = [];
  switch (skin.id) {
    case 'mint':
      add(cylX(r, r, x0, x0 + 0.2, std('#ff86ac', { roughness: 0.85 }), 20));
      add(cylX(r * 1.05, r * 1.05, x0 + 0.16, x0 + 0.33, std('#c9ccd2', { metalness: 0.9, roughness: 0.3 }), 20));
      add(cylX(r, r, x0 + 0.33, x1 - 0.36, std('#74d9b4', { roughness: 0.5, flatShading: true }), 6));
      add(cylX(r, 0.035, x1 - 0.36, x1 - 0.09, std('#f0c896', { roughness: 0.9, flatShading: true }), 6));
      add(cylX(0.035, 0.002, x1 - 0.09, x1, std('#2f2f35', { roughness: 0.4 }), 12));
      break;
    case 'ink': {
      const navy = std('#1b2a6b', { metalness: 0.35, roughness: 0.18 });
      add(cylX(r, r, x0 + 0.05, x1 - 0.4, navy));
      add(sph(r, x0 + 0.05, navy, 0.7));
      add(cylX(r * 1.07, r * 1.07, x0 + 0.72, x0 + 0.78, gold));
      const clip = add(new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.03, 0.06), gold)); clip.position.set(x0 + 0.38, r + 0.015, 0); clip.castShadow = true;
      add(cylX(r, r * 0.65, x1 - 0.4, x1 - 0.22, std('#111', { roughness: 0.3 })));
      const nib = add(cylX(r * 0.62, 0.004, x1 - 0.22, x1, gold, 16)); nib.scale.z = 0.45;
      break;
    }
    case 'candy': {
      const stripes = once('candy', () => canvasTex(256, 256, (c, w, h) => {
        c.fillStyle = '#fff7f2'; c.fillRect(0, 0, w, h); c.fillStyle = '#e63946';
        for (let x = -h; x < w + h; x += 64) { c.beginPath(); c.moveTo(x, h); c.lineTo(x + 32, h); c.lineTo(x + 32 + h, 0); c.lineTo(x + h, 0); c.fill(); }
      }, [1, 3]));
      const teal = std('#2a9d8f', { roughness: 0.35 });
      add(cylX(r, r, x0 + 0.18, x1 - 0.26, std('#ffffff', { map: stripes, roughness: 0.3 })));
      add(cylX(r, r, x0 + 0.04, x0 + 0.18, teal)); add(sph(r, x0 + 0.04, teal));
      add(cylX(r * 0.85, 0.025, x1 - 0.26, x1 - 0.03, chrome)); add(sph(0.026, x1 - 0.025, std('#222'), 1));
      break;
    }
    case 'marker': {
      const mag = std('#ff2bd6', { emissive: '#ff2bd6', emissiveIntensity: 0.45, roughness: 0.35 });
      add(cylX(r, r, x0 + 0.5, x1 - 0.16, std('#f2f2fa', { roughness: 0.4 })));
      add(cylX(r * 1.08, r * 1.08, x0 + 0.06, x0 + 0.56, mag)); add(sph(r * 1.08, x0 + 0.06, mag, 0.5));
      add(cylX(r * 1.01, r * 1.01, x0 + 0.8, x0 + 1.26, mag));
      add(cylX(r * 0.5, r * 0.5, x1 - 0.16, x1 - 0.1, std('#222')));
      add(cylX(r * 0.45, r * 0.12, x1 - 0.1, x1, mag, 4));
      g.userData.pulse.push(mag);
      break;
    }
    case 'bamboo': {
      const bam = once('bamboo', () => canvasTex(64, 512, (c, w, h) => {
        c.fillStyle = '#cdb565'; c.fillRect(0, 0, w, h);
        for (let i = 0; i < 40; i++) { c.fillStyle = `rgba(120,90,30,${Math.random() * 0.15})`; c.fillRect(Math.random() * w, 0, 1 + Math.random() * 2, h); }
        for (let y = 60; y < h; y += 128) { c.fillStyle = '#7a6224'; c.fillRect(0, y, w, 7); c.fillStyle = '#e8d690'; c.fillRect(0, y + 7, w, 3); }
      }, [1, 1]));
      add(cylX(r, r, x0, x1 - 0.45, std('#ffffff', { map: bam, roughness: 0.6 }), 16));
      add(cylX(r * 1.08, r * 1.08, x1 - 0.47, x1 - 0.35, std('#4a2c12', { roughness: 0.5 })));
      const hair = std('#151515', { roughness: 0.9 });
      add(cylX(r, r * 1.35, x1 - 0.35, x1 - 0.2, hair, 16)); add(cylX(r * 1.35, 0.003, x1 - 0.2, x1, hair, 16));
      const loop = add(new THREE.Mesh(new THREE.TorusGeometry(0.07, 0.012, 8, 20), std('#c2362f')));
      loop.position.x = x0 - 0.06; loop.rotation.y = Math.PI / 2;
      break;
    }
    case 'crystal': {
      const glass = new THREE.MeshPhysicalMaterial({ color: '#7fe9ff', transparent: true, opacity: 0.6, roughness: 0.05, metalness: 0,
        emissive: '#1aa6c4', emissiveIntensity: 0.45, clearcoat: 1, flatShading: true });
      add(cylX(r, r, x0 + 0.14, x1 - 0.3, glass, 6));
      add(cylX(0.01, r, x0, x0 + 0.14, glass, 6));
      add(cylX(r * 0.25, r * 0.25, x0 + 0.1, x1 - 0.3, new THREE.MeshBasicMaterial({ color: '#e6fdff' }), 8));
      add(cylX(r, 0.003, x1 - 0.3, x1, chrome, 6));
      g.userData.pulse.push(glass);
      break;
    }
    case 'lava': {
      const cracks = once('lava', () => canvasTex(256, 256, (c, w, h) => {
        c.fillStyle = '#000'; c.fillRect(0, 0, w, h);
        c.strokeStyle = '#ff7a1a'; c.lineWidth = 4; c.shadowColor = '#ffb000'; c.shadowBlur = 8; c.lineJoin = 'round';
        for (let k = 0; k < 9; k++) {
          let x = Math.random() * w, y = Math.random() * h; c.beginPath(); c.moveTo(x, y);
          for (let s = 0; s < 6; s++) { x += (Math.random() - 0.5) * 50; y += 10 + Math.random() * 25; c.lineTo(x, y); }
          c.stroke();
        }
      }, [1, 2]));
      const rock = std('#1b1410', { emissive: '#ff5a00', emissiveMap: cracks, emissiveIntensity: 1.6, roughness: 0.75 });
      add(cylX(r, r, x0 + 0.05, x1 - 0.27, rock)); add(sph(r, x0 + 0.05, rock, 0.6));
      const tip = std('#ff7a1a', { emissive: '#ff5a00', emissiveIntensity: 1.2 });
      add(cylX(r * 0.8, 0.004, x1 - 0.27, x1, tip));
      g.userData.pulse.push(rock, tip);
      break;
    }
    case 'galaxy': {
      const gal = once('galaxy', () => canvasTex(256, 512, (c, w, h) => {
        const gr = c.createLinearGradient(0, 0, 0, h);
        ['#5a1f9e', '#2140c4', '#7a1fa2', '#1a0b4d'].forEach((s, i) => gr.addColorStop(i / 3, s));
        c.fillStyle = gr; c.fillRect(0, 0, w, h);
        for (let i = 0; i < 6; i++) {
          const x = Math.random() * w, y = Math.random() * h, rad = 40 + Math.random() * 80;
          const ng = c.createRadialGradient(x, y, 2, x, y, rad); ng.addColorStop(0, 'rgba(255,120,220,.5)'); ng.addColorStop(1, 'rgba(255,120,220,0)');
          c.fillStyle = ng; c.fillRect(0, 0, w, h);
        }
        c.fillStyle = '#fff';
        for (let i = 0; i < 160; i++) { c.globalAlpha = Math.random(); c.fillRect(Math.random() * w, Math.random() * h, 2, 2); }
      }, [1, 1]));
      add(cylX(r, r, x0 + 0.18, x1 - 0.3, std('#ffffff', { map: gal, roughness: 0.22, metalness: 0.25, emissive: '#2a0a55', emissiveIntensity: 0.6 })));
      add(cylX(r, r, x0 + 0.04, x0 + 0.18, chrome)); add(sph(r, x0 + 0.04, chrome));
      add(cylX(r, 0.025, x1 - 0.3, x1 - 0.03, chrome)); add(sph(0.026, x1 - 0.025, std('#222'), 1));
      break;
    }
  }
  // bigger invisible grab zone (easier on phones)
  const hitGeo = new THREE.CylinderGeometry(0.45, 0.45, L + 0.5, 8); hitGeo.rotateZ(-Math.PI / 2);
  const hit = new THREE.Mesh(hitGeo, new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false }));
  g.add(hit); g.userData.hit = hit;
  return g;
}

// ------------------------------------------------------------------ environments
const THEME3D = {
  desk: { sky: ['#4a2e1b', '#24160d'], fog: '#24160d', hs: '#ffe8cc', hg: '#3a2414', hi: 0.75, sun: '#ffe2b8', si: 2.4, rough: 0.85, metal: 0,
    spark: '#4f7fd6', amb: { color: '#ffe1a8', size: 0.06, n: 120 } },
  neon: { sky: ['#05001a', '#2a0650'], fog: '#14002a', hs: '#9a7cff', hg: '#200040', hi: 0.5, sun: '#d8c8ff', si: 1.5, rough: 0.12, metal: 0.35,
    spark: '#00f0ff', amb: { color: '#ff2a8a', size: 0.09, n: 160 } },
  zen: { sky: ['#f3f7ee', '#b9d1bf'], fog: '#c8dccb', hs: '#ffffff', hg: '#6e8f7d', hi: 0.95, sun: '#fff4dd', si: 2.3, rough: 0.95, metal: 0,
    spark: '#ffd28a', amb: { color: '#ffb3cf', size: 0.14, n: 120 } },
  ice: { sky: ['#020617', '#15426a'], fog: '#0d2440', hs: '#bfe6ff', hg: '#1a3050', hi: 0.75, sun: '#dff3ff', si: 2.0, rough: 0.18, metal: 0.1,
    spark: '#e8fbff', amb: { color: '#ffffff', size: 0.1, n: 260 } },
};
let env = null, ambient = null, envPulse = [];

function skyTex(id) {
  const T = THEME3D[id];
  return canvasTex(16, 512, (c, w, h) => {
    const g = c.createLinearGradient(0, 0, 0, h); g.addColorStop(0, T.sky[0]); g.addColorStop(0.6, T.sky[1]); g.addColorStop(1, T.fog);
    c.fillStyle = g; c.fillRect(0, 0, w, h);
  });
}
function floorTex(id) {
  if (id === 'desk') return canvasTex(512, 512, (c, w, h) => {
    for (let y = 0; y < h; y += 64) {
      c.fillStyle = `hsl(${24 + Math.random() * 6},${40 + Math.random() * 10}%,${22 + Math.random() * 8}%)`; c.fillRect(0, y, w, 64);
      c.strokeStyle = 'rgba(0,0,0,.35)'; c.lineWidth = 3; c.beginPath(); c.moveTo(0, y); c.lineTo(w, y); c.stroke();
      const off = Math.random() * w; c.beginPath(); c.moveTo(off, y); c.lineTo(off, y + 64); c.stroke();
      c.strokeStyle = 'rgba(255,220,170,.06)'; c.lineWidth = 1;
      for (let k = 0; k < 6; k++) { const yy = y + 6 + Math.random() * 52; c.beginPath(); c.moveTo(0, yy); c.bezierCurveTo(w / 3, yy + 4, w / 2, yy - 4, w, yy); c.stroke(); }
    }
  }, [12, 12]);
  if (id === 'neon') return canvasTex(256, 256, (c, w, h) => {
    c.fillStyle = '#07001a'; c.fillRect(0, 0, w, h);
    c.strokeStyle = '#ff2a8a'; c.lineWidth = 4; c.shadowColor = '#ff2a8a'; c.shadowBlur = 10; c.strokeRect(0, 0, w, h);
  }, [40, 40]);
  if (id === 'zen') return canvasTex(512, 512, (c, w, h) => {
    c.fillStyle = '#e3d6b4'; c.fillRect(0, 0, w, h);
    for (let y = 0; y < h; y += 16) {
      c.strokeStyle = 'rgba(120,100,60,.25)'; c.lineWidth = 3; c.beginPath();
      for (let x = 0; x <= w; x += 8) c.lineTo(x, y + Math.sin(x / w * Math.PI * 4) * 4); c.stroke();
    }
  }, [10, 10]);
  return canvasTex(512, 512, (c, w, h) => {
    c.fillStyle = '#e8f6ff'; c.fillRect(0, 0, w, h);
    for (let i = 0; i < 60; i++) {
      const x = Math.random() * w, y = Math.random() * h, rad = 20 + Math.random() * 70;
      const g = c.createRadialGradient(x, y, 1, x, y, rad); g.addColorStop(0, 'rgba(160,205,235,.35)'); g.addColorStop(1, 'rgba(160,205,235,0)');
      c.fillStyle = g; c.fillRect(0, 0, w, h);
    }
  }, [10, 10]);
}
function disposeTree(o) {
  o.traverse(n => {
    if (n.geometry) n.geometry.dispose();
    if (n.material) (Array.isArray(n.material) ? n.material : [n.material]).forEach(m => { if (m.map && !Object.values(texCache).includes(m.map)) m.map.dispose(); m.dispose(); });
  });
}
function buildEnv(table) {
  if (env) { scene.remove(env); disposeTree(env); }
  if (ambient) { scene.remove(ambient); disposeTree(ambient); }
  env = new THREE.Group(); scene.add(env); envPulse = [];
  const id = table.id, T = THEME3D[id];
  if (scene.background && scene.background.dispose) scene.background.dispose();
  scene.background = skyTex(id);
  scene.fog = new THREE.Fog(T.fog, 16, 50);
  hemi.color.set(T.hs); hemi.groundColor.set(T.hg); hemi.intensity = T.hi;
  sun.color.set(T.sun); sun.intensity = T.si;

  // table top texture (reuse 2D art, fill the rounded corners with the side colour)
  const topTex = canvasTex(TW2D * 2, TH2D * 2, (c, w, h) => { c.fillStyle = table.side; c.fillRect(0, 0, w, h); c.drawImage(renderTable(id), 0, 0); });
  const side = std(table.side, { roughness: 0.6 });
  const top = std('#ffffff', { map: topTex, roughness: T.rough, metalness: T.metal });
  const slab = new THREE.Mesh(new THREE.BoxGeometry(TW, 0.3, TD), [side, side, top, side, side, side]);
  slab.position.y = -0.15; slab.receiveShadow = true; slab.castShadow = true; env.add(slab);
  const legH = -0.3 - FLOOR_Y;
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
    const leg = new THREE.Mesh(new THREE.BoxGeometry(0.3, legH, 0.3), side);
    leg.position.set(sx * (TW / 2 - 0.35), -0.3 - legH / 2, sz * (TD / 2 - 0.35)); leg.castShadow = true; env.add(leg);
  }
  const ft = floorTex(id);
  const floorMat = id === 'neon' ? std('#ffffff', { map: ft, emissive: '#ffffff', emissiveMap: ft, emissiveIntensity: 0.8, roughness: 0.4 })
                                 : std('#ffffff', { map: ft, roughness: 0.9 });
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(140, 140), floorMat);
  floor.rotation.x = -Math.PI / 2; floor.position.y = FLOOR_Y; floor.receiveShadow = true; env.add(floor);

  if (id === 'desk') {
    const rug = new THREE.Mesh(new THREE.CircleGeometry(8, 48), std('#7a2b3a', { roughness: 1 }));
    rug.rotation.x = -Math.PI / 2; rug.position.y = FLOOR_Y + 0.01; rug.receiveShadow = true; env.add(rug);
    const ring = new THREE.Mesh(new THREE.RingGeometry(7, 7.4, 48), std('#d9a441', { roughness: 1 }));
    ring.rotation.x = -Math.PI / 2; ring.position.y = FLOOR_Y + 0.02; env.add(ring);
    const lamp = new THREE.PointLight('#ffc27a', 40, 30); lamp.position.set(-6, 6, -4); env.add(lamp);
  } else if (id === 'neon') {
    const glow = new THREE.MeshBasicMaterial({ color: '#ff2a8a' });
    const e = 0.05, hy = 0.01;
    [[TW, e, 0, TD / 2], [TW, e, 0, -TD / 2], [e, TD, TW / 2, 0], [e, TD, -TW / 2, 0]].forEach(([w, d, x, z]) => {
      const s = new THREE.Mesh(new THREE.BoxGeometry(w + e, 0.06, d + e), glow); s.position.set(x, hy, z); env.add(s);
    });
    envPulse.push(glow);
    const p1 = new THREE.PointLight('#00f0ff', 30, 25); p1.position.set(-5, 3, 3);
    const p2 = new THREE.PointLight('#ff2a8a', 30, 25); p2.position.set(5, 3, -3); env.add(p1, p2);
  } else if (id === 'zen') {
    const stalk = std('#6f9a52', { roughness: 0.6 }), node = std('#3f6a2c');
    for (let i = 0; i < 26; i++) {
      const a = Math.random() * Math.PI * 2, d = 7.5 + Math.random() * 7, hgt = 10 + Math.random() * 8, rad = 0.12 + Math.random() * 0.1;
      const s = new THREE.Mesh(new THREE.CylinderGeometry(rad, rad, hgt, 10), stalk);
      s.position.set(Math.cos(a) * d, FLOOR_Y + hgt / 2, Math.sin(a) * d); s.rotation.z = (Math.random() - 0.5) * 0.12; s.castShadow = true; env.add(s);
      for (let y = 1.4; y < hgt; y += 1.6) { const n = new THREE.Mesh(new THREE.TorusGeometry(rad, 0.03, 6, 12), node); n.rotation.x = Math.PI / 2; n.position.y = y - hgt / 2; s.add(n); }
    }
    const rockMat = std('#7d8286', { roughness: 1, flatShading: true });
    for (let i = 0; i < 9; i++) {
      const a = Math.random() * Math.PI * 2, d = 5 + Math.random() * 6, sz = 0.5 + Math.random() * 1.1;
      const rk = new THREE.Mesh(new THREE.DodecahedronGeometry(sz, 0), rockMat);
      rk.position.set(Math.cos(a) * d, FLOOR_Y + sz * 0.4, Math.sin(a) * d); rk.scale.y = 0.6; rk.rotation.y = Math.random() * 3; rk.castShadow = true; env.add(rk);
    }
  } else if (id === 'ice') {
    const iceMat = new THREE.MeshPhysicalMaterial({ color: '#bfe9ff', transparent: true, opacity: 0.85, roughness: 0.1, emissive: '#2a6c9a', emissiveIntensity: 0.3 });
    const addIcicles = (count, fn) => { for (let i = 0; i < count; i++) {
      const len = 0.25 + Math.random() * 0.6, ic = new THREE.Mesh(new THREE.ConeGeometry(0.06 + Math.random() * 0.04, len, 6), iceMat);
      ic.rotation.x = Math.PI; const [x, z] = fn(i / count); ic.position.set(x, -0.3 - len / 2, z); env.add(ic);
    } };
    addIcicles(18, t => [-TW / 2 + t * TW, TD / 2]); addIcicles(18, t => [-TW / 2 + t * TW, -TD / 2]);
    addIcicles(24, t => [TW / 2, -TD / 2 + t * TD]); addIcicles(24, t => [-TW / 2, -TD / 2 + t * TD]);
    const snow = std('#f4fbff', { roughness: 1 });
    for (let i = 0; i < 12; i++) {
      const a = Math.random() * Math.PI * 2, d = 6 + Math.random() * 9, sz = 1 + Math.random() * 2;
      const m = new THREE.Mesh(new THREE.SphereGeometry(sz, 16, 10), snow); m.scale.y = 0.35;
      m.position.set(Math.cos(a) * d, FLOOR_Y, Math.sin(a) * d); m.receiveShadow = true; env.add(m);
    }
    const aur = new THREE.PointLight('#40ffb0', 25, 30); aur.position.set(0, 6, -8); env.add(aur);
  }

  // ambient particles
  const A = T.amb, pos = new Float32Array(A.n * 3);
  for (let i = 0; i < A.n; i++) { pos[i * 3] = rnd(-14, 14); pos[i * 3 + 1] = rnd(FLOOR_Y, 9); pos[i * 3 + 2] = rnd(-14, 14); }
  const ag = new THREE.BufferGeometry(); ag.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  ambient = new THREE.Points(ag, new THREE.PointsMaterial({ color: A.color, size: A.size, transparent: true, opacity: 0.8, depthWrite: false,
    blending: id === 'zen' ? THREE.NormalBlending : THREE.AdditiveBlending }));
  ambient.userData.seed = Array.from({ length: A.n }, () => Math.random());
  scene.add(ambient);
  sparkMat.color.set(T.spark);
}
function updateAmbient(dt) {
  if (!ambient) return;
  const id = G.table.id, p = ambient.geometry.attributes.position, a = p.array, sd = ambient.userData.seed;
  for (let i = 0; i < sd.length; i++) {
    const k = i * 3, s = sd[i];
    if (id === 'desk') { a[k + 1] += (0.08 + s * 0.1) * dt; a[k] += Math.sin(G.time * 0.6 + s * 9) * 0.1 * dt; }
    else if (id === 'neon') { a[k + 1] += (0.5 + s * 1.2) * dt; }
    else if (id === 'zen') { a[k + 1] -= (0.4 + s * 0.4) * dt; a[k] += (0.4 + s * 0.3) * dt; a[k + 2] += Math.sin(G.time + s * 7) * 0.3 * dt; }
    else { a[k + 1] -= (0.8 + s * 1.2) * dt; a[k] += Math.sin(G.time + s * 7) * 0.25 * dt; }
    if (a[k + 1] > 9) a[k + 1] = FLOOR_Y; if (a[k + 1] < FLOOR_Y) a[k + 1] = 9;
    if (a[k] > 14) a[k] = -14;
  }
  p.needsUpdate = true;
}

// ------------------------------------------------------------------ physics (Rapier)
const STEP = 1 / 120, PEN_FRIC = 0.2;   // pen-pen friction; table value = FRIC[] via Multiply rule
const MUL = RAPIER.CoefficientCombineRule.Multiply, MIN = RAPIER.CoefficientCombineRule.Min;
const _q = new THREE.Quaternion(), _v = new THREE.Vector3();
function inertia(m, L, hy, r) {          // solid bar: realistic resistance to spinning, depends on weight AND length
  const h = 2 * hy, w = 2 * r;
  return { x: m / 12 * (h * h + w * w), y: m / 12 * (L * L + w * w), z: m / 12 * (L * L + h * h) };
}
class Pen {
  constructor(world, skin) {
    this.skin = skin; this.r = skin.W * S / 2; this.L = skin.L * S; this.mass = skin.m; this.out = false;
    this.hy = this.r * 0.8;                                    // flattened profile: slides & spins, doesn't roll away
    const rr = Math.min(0.03, this.hy * 0.45);
    this.rb = world.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setLinearDamping(0.05).setAngularDamping(0.45).setCcdEnabled(true));
    this.col = world.createCollider(RAPIER.ColliderDesc.roundCuboid(this.L / 2 - rr, this.hy - rr, this.r - rr, rr)
      .setMassProperties(skin.m, { x: (COM[skin.id] || 0) * this.L / 2, y: 0, z: 0 }, inertia(skin.m, this.L, this.hy, this.r), { x: 0, y: 0, z: 0, w: 1 })
      .setFriction(PEN_FRIC).setRestitution(0.45).setActiveEvents(RAPIER.ActiveEvents.COLLISION_EVENTS), this.rb);
  }
  get position() { const t = this.rb.translation(); return new THREE.Vector3(t.x, t.y, t.z); }
  get quaternion() { const q = this.rb.rotation(); return new THREE.Quaternion(q.x, q.y, q.z, q.w); }
  get velocity() { const v = this.rb.linvel(); return new THREE.Vector3(v.x, v.y, v.z); }
  get angularVelocity() { const v = this.rb.angvel(); return new THREE.Vector3(v.x, v.y, v.z); }
  pointToWorldFrame(p) { return p.clone().applyQuaternion(this.quaternion).add(this.position); }
  pointToLocalFrame(p) { return p.clone().sub(this.position).applyQuaternion(this.quaternion.invert()); }
}
function buildPhysics(fric) {
  const world = new RAPIER.World({ x: 0, y: -GRAV, z: 0 });
  world.timestep = STEP;
  const table = world.createRigidBody(RAPIER.RigidBodyDesc.fixed().setTranslation(0, -0.15, 0));
  const tableCol = world.createCollider(RAPIER.ColliderDesc.cuboid(TW / 2, 0.15, TD / 2).setFriction(fric / PEN_FRIC).setFrictionCombineRule(MUL).setRestitution(0.1).setRestitutionCombineRule(MIN), table);
  const floor = world.createRigidBody(RAPIER.RigidBodyDesc.fixed().setTranslation(0, FLOOR_Y - 0.1, 0));
  const floorCol = world.createCollider(RAPIER.ColliderDesc.cuboid(60, 0.1, 60).setFriction(0.6 / PEN_FRIC).setFrictionCombineRule(MUL).setRestitution(0.3).setRestitutionCombineRule(MIN), floor);
  // the 4 table legs, so a falling pen can clack against them
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
    const leg = world.createRigidBody(RAPIER.RigidBodyDesc.fixed().setTranslation(sx * (TW / 2 - 0.35), (-0.3 + FLOOR_Y) / 2, sz * (TD / 2 - 0.35)));
    world.createCollider(RAPIER.ColliderDesc.cuboid(0.15, (-0.3 - FLOOR_Y) / 2, 0.15), leg);
  }
  return { world, events: new RAPIER.EventQueue(true), tableCol, floorCol, acc: 0 };
}
function placePen(b, x, z, yaw) {
  b.rb.setTranslation({ x, y: b.hy + 0.003, z }, true);
  b.rb.setRotation({ x: 0, y: Math.sin(yaw / 2), z: 0, w: Math.cos(yaw / 2) }, true);
  b.rb.setLinvel({ x: 0, y: 0, z: 0 }, true); b.rb.setAngvel({ x: 0, y: 0, z: 0 }, true);
  b.out = false;
}
function copyState(a, b) {
  b.rb.setTranslation(a.rb.translation(), true); b.rb.setRotation(a.rb.rotation(), true);
  b.rb.setLinvel(a.rb.linvel(), true); b.rb.setAngvel(a.rb.angvel(), true);
}
function applyShot(b, lx, ang, pw) {
  const p = b.pointToWorldFrame(new THREE.Vector3(lx, 0, 0));
  const J = pw * JMAX * Math.pow(b.mass, 0.3);    // same finger: heavy pens travel slower but hit much harder
  b.rb.applyImpulseAtPoint({ x: Math.cos(ang) * J, y: J * LIFT, z: Math.sin(ang) * J }, { x: p.x, y: b.position.y, z: p.z }, true);
}
const edgeDist = b => { const t = b.rb.translation(); return Math.min(TW / 2 - Math.abs(t.x), TD / 2 - Math.abs(t.z)); };
const speed = b => { const v = b.rb.linvel(); return Math.hypot(v.x, v.y, v.z); };
const spin = b => { const v = b.rb.angvel(); return Math.hypot(v.x, v.y, v.z); };
const yOf = b => b.rb.translation().y;

// ------------------------------------------------------------------ game state
const G = {
  state: 'menu', mode: 'cpu', diff: 'medium', table: tableById(save.table), skins: [],
  turn: 0, shooter: 0, scores: [0, 0], round: 1, time: 0, moveT: 0, calm: 0,
  view: 0, swipe: null, aim: null, ai: null, after: null, prevState: null, shake: 0, slow: 0, lastHit: 0, lastThud: 0, auto: false,
};
let P = null, SIM = null, pens = [], simPens = [], penMeshes = [];
const inMatch = () => ['aim', 'cpu', 'moving', 'wait', 'roundover'].includes(G.state);
const isHuman = i => !G.auto && (G.mode === '2p' || i === 0);

function handleCollisions() {
  P.events.drainCollisionEvents((h1, h2, started) => {
    if (!started) return;
    const i1 = pens.findIndex(p => p.col.handle === h1), i2 = pens.findIndex(p => p.col.handle === h2);
    if (i1 >= 0 && i2 >= 0) {
      const v = pens[0].velocity.sub(pens[1].velocity).length();
      if (v < 0.6 || G.time - G.lastHit < 0.06) return;
      G.lastHit = G.time;
      let p = pens[0].position.add(pens[1].position).multiplyScalar(0.5);
      P.world.contactPair(pens[0].col, pens[1].col, m => { if (m.numSolverContacts() > 0) { const c = m.solverContactPoint(0); p = new THREE.Vector3(c.x, c.y, c.z); } });
      const heft = (pens[0].mass + pens[1].mass) / 2;
      Snd.hit(v * heft / 12); if (v > 5) vibrate(Math.round(15 * heft));
      G.shake = Math.min(0.28, v * heft / 40);
      spawnSparks(p, Math.min(30, 5 + v * 2 | 0), v);
      if (v > 9) popup(['Bam!', 'Whack!', 'Pow!', 'Crack!'][Math.random() * 4 | 0], p, '');
    } else {
      const pen = pens[i1 >= 0 ? i1 : i2]; if (!pen) return;
      const v = Math.abs(pen.velocity.y);
      if (v > 2.5 && G.time - G.lastThud > 0.08) { G.lastThud = G.time; Snd.thud(v * pen.mass / 14); if (v > 6) { G.shake = Math.min(0.2, v * pen.mass / 60); vibrate(25); } }
    }
  });
}

function setupWorld(skinA, skinB) {
  if (P) P.world.free(); if (SIM) SIM.world.free();
  P = buildPhysics(FRIC[G.table.id]); SIM = buildPhysics(FRIC[G.table.id]);
  SIM.world.timestep = 1 / 90;
  pens = [new Pen(P.world, skinA), new Pen(P.world, skinB)];
  simPens = [new Pen(SIM.world, skinA), new Pen(SIM.world, skinB)];
  penMeshes.forEach(m => { scene.remove(m); disposeTree(m); });
  penMeshes = [makePenMesh(skinA), makePenMesh(skinB)];
  penMeshes.forEach(m => scene.add(m));
}
function resetPens() {
  placePen(pens[0], rnd(-0.6, 0.6), TD * 0.27, rnd(-0.18, 0.18));
  placePen(pens[1], rnd(-0.6, 0.6), -TD * 0.27, Math.PI + rnd(-0.18, 0.18));
  syncMeshes();
}
function syncMeshes() {
  pens.forEach((b, i) => { penMeshes[i].position.copy(b.position); penMeshes[i].quaternion.copy(b.quaternion); });
}

function setupDemo() {
  G.state = 'menu';
  G.table = tableById(save.table); buildEnv(G.table);
  const p1 = skinById(save.pen), p2 = SKINS[(SKINS.indexOf(p1) + 3) % SKINS.length];
  setupWorld(p1, p2); resetPens();
}
function startMatch(mode, diff) {
  G.mode = mode; G.diff = diff || G.diff;
  G.table = tableById(save.table); buildEnv(G.table);
  const p1 = skinById(save.pen);
  const p2 = mode === 'cpu' ? (() => { const o = SKINS.filter(s => s !== p1); return o[Math.random() * o.length | 0]; })()
                            : SKINS[(SKINS.indexOf(p1) + 1) % SKINS.length];
  G.skins = [p1, p2]; setupWorld(p1, p2);
  G.scores = [0, 0]; G.round = 1; G.turn = 0;
  showScreen(null); $('hud').classList.remove('hidden'); $('hint').classList.remove('hidden'); $('camCtl').classList.remove('hidden'); updCamDots();
  $('p1name').textContent = mode === 'cpu' ? 'You' : 'Player 1';
  $('p2name').textContent = mode === 'cpu' ? 'CPU' : 'Player 2';
  startRound();
}
function startRound() {
  resetPens(); G.aim = null; G.slow = 0;
  banner('Round ' + G.round);
  G.state = 'wait'; G.after = { t: 1.1, fn: beginTurn };
  updHUD();
}
function beginTurn() {
  G.aim = null;
  if (!isHuman(G.turn)) { G.state = 'cpu'; G.ai = { i: 0, n: AI_CFG[G.diff].n, best: null, bs: -1e9, done: false, t: 0 }; }
  else G.state = 'aim';
  updHUD();
}
function shoot(i, lx, ang, pw) {
  applyShot(pens[i], lx, ang, pw);
  Snd.flick(pw); vibrate(12);
  G.state = 'moving'; G.moveT = 0; G.calm = 0; G.shooter = i; G.aim = null; G.ai = null;
  hideAim(); updHUD();
}
function settledNow() {
  for (const b of pens) {
    if (b.out) { if (yOf(b) > FLOOR_Y + 0.8 && G.moveT < 6) return false; continue; }
    if (speed(b) > 0.1 || spin(b) > 0.5) return false;
  }
  return true;
}
function endTurn() {
  const o0 = pens[0].out, o1 = pens[1].out;
  if (o0 || o1) roundEnd(o0 && o1 ? 1 - G.shooter : (o0 ? 1 : 0));
  else { G.turn = 1 - G.turn; beginTurn(); }
}
function roundEnd(w) {
  G.scores[w]++; G.state = 'roundover'; updHUD();
  if (G.mode === '2p' || w === 0) Snd.win(); else Snd.lose();
  banner(G.mode === 'cpu' ? (w === 0 ? 'Nice hit' : 'CPU scores') : `Player ${w + 1} scores`);
  G.after = { t: 1.9, fn: () => { if (G.scores[w] >= 2) matchEnd(w); else { G.round++; G.turn = 1 - w; startRound(); } } };
}
function matchEnd(w) {
  G.state = 'over'; hideAim();
  $('hud').classList.add('hidden'); $('hint').classList.add('hidden'); $('camCtl').classList.add('hidden');
  let title, reward;
  if (G.mode === 'cpu') {
    if (w === 0) { title = 'Victory'; reward = REWARD[G.diff]; save.wins++; Snd.win(); }
    else { title = 'Defeat'; reward = 10; save.losses++; Snd.lose(); }
  } else { title = `Player ${w + 1} wins`; reward = 15; Snd.win(); }
  save.coins += reward; persist();
  setTimeout(() => Snd.coin(), 600);
  $('resTitle').textContent = title;
  $('resScore').textContent = `${G.scores[0]} – ${G.scores[1]}`;
  $('resReward').innerHTML = `<span class="coin"></span>+${reward}`;
  showScreen('result');
  if (G.auto) console.log('[MATCH OVER]', w, G.scores.join('-'), 't=' + G.time.toFixed(1));
}

// ------------------------------------------------------------------ CPU brain (simulates candidate flicks in a hidden physics world)
function simulate(me, plan) {
  for (let i = 0; i < 2; i++) copyState(pens[i], simPens[i]);
  applyShot(simPens[me], plan.lx, plan.ang, plan.pw);
  const mine = simPens[me], opp = simPens[1 - me];
  let hit = false;
  for (let s = 0; s < 270; s++) {
    SIM.world.step();
    if (!hit && speed(opp) > 0.5) hit = true;
    if (s % 9 === 8) {
      if (yOf(mine) < OUT_Y || yOf(opp) < OUT_Y) { if (s > 45) break; }
      else if (speed(mine) < 0.1 && speed(opp) < 0.1 && spin(mine) < 0.5 && spin(opp) < 0.5) break;
    }
  }
  const mo = yOf(mine) < OUT_Y, oo = yOf(opp) < OUT_Y;
  if (mo && oo) return -800;
  if (mo) return -1000;
  if (oo) return 1000 + Math.random() * 10;
  return edgeDist(mine) * 100 - edgeDist(opp) * 160 + (hit ? 25 : 0);
}
function aiThink() {
  const A = G.ai, me = G.turn, b = pens[me], o = pens[1 - me];
  const t0 = performance.now();
  for (let k = 0; A.i < A.n && (k === 0 || performance.now() - t0 < 9); k++, A.i++) {   // ~9ms budget per frame
    const lx = rnd(-0.45, 0.45) * b.L;
    const g = b.pointToWorldFrame(new THREE.Vector3(lx, 0, 0)), op = o.position;
    const ang = Math.random() < 0.8 ? Math.atan2(op.z - g.z, op.x - g.x) + rnd(-0.5, 0.5) : rnd(0, Math.PI * 2);
    const plan = { lx, ang, pw: rnd(0.25, 1) };
    const s = simulate(me, plan);
    if (s > A.bs) { A.bs = s; A.best = plan; }
  }
  if (A.i >= A.n) {
    const c = AI_CFG[G.diff];
    A.best.ang += rnd(-1, 1) * c.an;
    A.best.pw = clamp(A.best.pw * (1 + rnd(-1, 1) * c.pn), 0.12, 1);
    A.done = true; A.t = 0;
  }
}

// ------------------------------------------------------------------ aiming visuals
const arrowShape = new THREE.Shape();
arrowShape.moveTo(0, -0.06); arrowShape.lineTo(0.76, -0.06); arrowShape.lineTo(0.76, -0.17); arrowShape.lineTo(1, 0);
arrowShape.lineTo(0.76, 0.17); arrowShape.lineTo(0.76, 0.06); arrowShape.lineTo(0, 0.06); arrowShape.closePath();
const arrowGeo = new THREE.ShapeGeometry(arrowShape); arrowGeo.rotateX(-Math.PI / 2);
const arrowMat = new THREE.MeshBasicMaterial({ color: '#3ddc84', transparent: true, opacity: 0.92, depthTest: false });
const arrow = new THREE.Mesh(arrowGeo, arrowMat); arrow.renderOrder = 10; arrow.visible = false; scene.add(arrow);
const bandMat = new THREE.LineDashedMaterial({ color: '#ffffff', dashSize: 0.14, gapSize: 0.1, transparent: true, opacity: 0.8, depthTest: false });
const bandGeo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3(1, 0, 0)]);
const band = new THREE.Line(bandGeo, bandMat); band.renderOrder = 10; band.visible = false; scene.add(band);
const knob = new THREE.Mesh(new THREE.CircleGeometry(0.09, 20).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#fff', depthTest: false }));
knob.renderOrder = 11; knob.visible = false; scene.add(knob);
const glowTex = canvasTex(256, 64, (c, w, h) => {
  c.setTransform(1, 0, 0, h / w, 0, 0);
  const g = c.createRadialGradient(w / 2, w / 2, 2, w / 2, w / 2, w / 2);
  g.addColorStop(0, 'rgba(255,255,255,.9)'); g.addColorStop(0.5, 'rgba(255,255,255,.35)'); g.addColorStop(1, 'rgba(255,255,255,0)');
  c.fillStyle = g; c.fillRect(0, 0, w, w);
});
const glow = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2),
  new THREE.MeshBasicMaterial({ map: glowTex, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, color: '#7cf0c0' }));
glow.position.y = 0.012; glow.visible = false; scene.add(glow);
const powerEl = $('power');

function showAim(g, ang, pw, fx, fz) {
  const len = 0.5 + pw * 3.2, col = new THREE.Color().setHSL((120 - 120 * pw) / 360, 0.95, 0.55);
  arrow.visible = true; arrow.position.set(g.x, 0.03, g.z); arrow.rotation.y = -ang; arrow.scale.set(len, 1, 1); arrowMat.color.copy(col);
  const pa = bandGeo.attributes.position; pa.setXYZ(0, g.x, 0.04, g.z); pa.setXYZ(1, fx, 0.04, fz); pa.needsUpdate = true;
  band.computeLineDistances(); band.visible = true;
  knob.visible = true; knob.position.set(g.x, 0.05, g.z);
  const v = new THREE.Vector3(fx, 0.05, fz).project(camera);
  powerEl.style.display = 'block'; powerEl.style.left = ((v.x + 1) / 2 * innerWidth) + 'px'; powerEl.style.top = ((1 - v.y) / 2 * innerHeight) + 'px';
  powerEl.style.color = '#' + col.getHexString(); powerEl.textContent = Math.round(pw * 100) + '%';
}
function hideAim() { arrow.visible = band.visible = knob.visible = false; powerEl.style.display = 'none'; }

// ------------------------------------------------------------------ fx: sparks + popups
const SPARKS = 90, sparkPos = new Float32Array(SPARKS * 3).fill(-999), sparks = [];
const sparkGeo = new THREE.BufferGeometry(); sparkGeo.setAttribute('position', new THREE.BufferAttribute(sparkPos, 3));
const sparkMat = new THREE.PointsMaterial({ color: '#fff', size: 0.12, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false });
scene.add(new THREE.Points(sparkGeo, sparkMat));
for (let i = 0; i < SPARKS; i++) sparks.push({ p: new THREE.Vector3(0, -999, 0), v: new THREE.Vector3(), life: 1, max: 1 });
let sparkIdx = 0;
function spawnSparks(p, n, v) {
  for (let i = 0; i < n; i++) {
    const s = sparks[sparkIdx++ % SPARKS];
    s.p.copy(p); s.v.set(rnd(-1, 1), rnd(0.2, 1.2), rnd(-1, 1)).normalize().multiplyScalar(rnd(1.5, 3 + v * 0.4));
    s.life = 0; s.max = rnd(0.25, 0.6);
  }
}
function updateSparks(dt) {
  for (let i = 0; i < SPARKS; i++) {
    const s = sparks[i];
    if (s.life < s.max) { s.life += dt; s.v.y -= 12 * dt; s.p.addScaledVector(s.v, dt); if (s.life >= s.max) s.p.y = -999; }
    sparkPos[i * 3] = s.p.x; sparkPos[i * 3 + 1] = s.p.y; sparkPos[i * 3 + 2] = s.p.z;
  }
  sparkGeo.attributes.position.needsUpdate = true;
}
function popup(text, p, cls) {
  const v = p.clone().project(camera), el = document.createElement('div');
  el.className = 'popup ' + cls; el.textContent = text;
  el.style.left = clamp((v.x + 1) / 2 * innerWidth, 60, innerWidth - 60) + 'px';
  el.style.top = clamp((1 - v.y) / 2 * innerHeight, 90, innerHeight - 60) + 'px';
  $('popups').appendChild(el); setTimeout(() => el.remove(), 1000);
}
function onFall(b) {
  Snd.fall(); vibrate(70);
  const bp = b.position; popup('Out', new THREE.Vector3(clamp(bp.x, -TW / 2, TW / 2), 0, clamp(bp.z, -TD / 2, TD / 2)), 'out');
  G.slow = 0.45;                      // short slow-mo, the fall itself stays heavy
}

// ------------------------------------------------------------------ camera (4 view angles)
const EL = THREE.MathUtils.degToRad(57);
const camDs = [16, 16];                  // fitted distance for end view / side view
let camAz = 0;
const camTarget = new THREE.Vector3();
function placeCam(az, d) {
  camTarget.set(0.35 * Math.sin(az), -0.4, 0.35 * Math.cos(az));
  camera.position.set(camTarget.x + Math.sin(az) * Math.cos(EL) * d, camTarget.y + Math.sin(EL) * d, camTarget.z + Math.cos(az) * Math.cos(EL) * d);
  camera.lookAt(camTarget); camera.updateMatrixWorld();
}
const camDist = az => { const k = Math.sin(az) ** 2; return camDs[0] * (1 - k) + camDs[1] * k; };
function fitCamera() {
  const pts = [];
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) { pts.push(new THREE.Vector3(sx * (TW / 2 + 0.15), 0, sz * (TD / 2 + 0.15))); pts.push(new THREE.Vector3(sx * TW / 2, -0.3, sz * TD / 2)); }
  [0, Math.PI / 2].forEach((az, i) => {
    for (let d = 6; d < 70; d += 0.2) {
      placeCam(az, d);
      if (pts.every(p => { const v = p.clone().project(camera); return Math.abs(v.x) < 0.93 && v.y < 0.72 && v.y > -0.88; })) { camDs[i] = d; break; }
    }
  });
  const far = Math.max(...camDs);
  scene.fog && (scene.fog.near = far * 1.15, scene.fog.far = far * 3.2);
}
function rotateView(dir) {
  G.view = (G.view + dir + 4) % 4; Snd.click(); updCamDots();
}
function updCamDots() { document.querySelectorAll('#camDots i').forEach((d, i) => d.classList.toggle('on', i === G.view)); }
function resize() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
  fitCamera();
}

// ------------------------------------------------------------------ input
const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(), aimPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), -0.1), tmpV = new THREE.Vector3();
function setRay(e) { ndc.set(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight) * 2 + 1); ray.setFromCamera(ndc, camera); }
canvas.addEventListener('pointerdown', e => {
  Snd.init();
  if (inMatch()) G.swipe = { x: e.clientX, id: e.pointerId };      // drag on empty space = rotate view
  if (G.state !== 'aim' || !isHuman(G.turn) || G.aim) return;
  setRay(e);
  const hits = ray.intersectObject(penMeshes[G.turn].userData.hit, false);
  if (!hits.length) return;
  G.swipe = null;
  const b = pens[G.turn], h = hits[0].point;
  const lp = b.pointToLocalFrame(new THREE.Vector3(h.x, h.y, h.z));
  if (!ray.ray.intersectPlane(aimPlane, tmpV)) return;
  G.aim = { lx: clamp(lp.x, -b.L / 2, b.L / 2), fx: tmpV.x, fz: tmpV.z, id: e.pointerId };
  try { canvas.setPointerCapture(e.pointerId); } catch (err) {}
});
canvas.addEventListener('pointermove', e => {
  if (G.swipe && e.pointerId === G.swipe.id && !G.aim) {
    const dx = e.clientX - G.swipe.x;
    if (Math.abs(dx) > 70) { rotateView(dx > 0 ? -1 : 1); G.swipe.x = e.clientX; }
    return;
  }
  if (!G.aim || e.pointerId !== G.aim.id) return;
  setRay(e); if (ray.ray.intersectPlane(aimPlane, tmpV)) { G.aim.fx = tmpV.x; G.aim.fz = tmpV.z; }
});
const release = e => {
  if (G.swipe && e.pointerId === G.swipe.id) G.swipe = null;
  if (!G.aim || e.pointerId !== G.aim.id) return;
  const a = aimInfo();
  if (e.type === 'pointerup' && a.pw > 0.06 && G.state === 'aim') shoot(G.turn, G.aim.lx, a.ang, a.pw);
  G.aim = null; hideAim();
};
canvas.addEventListener('pointerup', release);
canvas.addEventListener('pointercancel', release);
function aimInfo() {
  const b = pens[G.turn], g = b.pointToWorldFrame(new THREE.Vector3(G.aim.lx, 0, 0));
  const dx = G.aim.fx - g.x, dz = G.aim.fz - g.z, d = Math.hypot(dx, dz) || 1e-6;
  return { g, ang: Math.atan2(-dz, -dx), pw: Math.min(d / MAXDRAG, 1) };
}

// ------------------------------------------------------------------ main loop
let last = performance.now();
function loop(now) {
  const dt = Math.min(0.05, (now - last) / 1000); last = now;
  update(dt); renderer.render(scene, camera);
  requestAnimationFrame(loop);
}
function update(dt) {
  G.time += dt;
  updateAmbient(dt); updateSparks(dt);
  // camera: slow orbit on menu, flips to the active side in 2-player
  let azT = G.view * Math.PI / 2;
  if (G.state === 'menu' || G.state === 'over') azT = camAz + dt * 0.12;
  else if (G.mode === '2p' && (G.state === 'moving' || G.state === 'roundover' ? G.shooter : G.turn) === 1) azT += Math.PI;
  if (G.state === 'menu' || G.state === 'over') camAz = azT;
  else { const two = Math.PI * 2; camAz = ((camAz % two) + two) % two; let d = azT - camAz; if (d > Math.PI) d -= two; if (d < -Math.PI) d += two; camAz += d * Math.min(1, dt * 3); }
  placeCam(camAz, camDist(camAz));
  if (G.shake > 0.001) { camera.position.x += rnd(-G.shake, G.shake); camera.position.y += rnd(-G.shake, G.shake); G.shake *= Math.pow(0.002, dt); }

  const pulse = 0.6 + 0.4 * Math.sin(G.time * 4);
  penMeshes.forEach(m => m.userData.pulse.forEach(mt => mt.emissiveIntensity = (mt.userData.base ??= mt.emissiveIntensity) * (0.6 + 0.5 * pulse)));
  envPulse.forEach(m => m.color.setHSL(0.92, 1, 0.45 + 0.15 * pulse));

  if (G.state === 'paused') return;
  if (G.after) { G.after.t -= dt; if (G.after.t <= 0) { const f = G.after.fn; G.after = null; f(); } }

  const ts = G.slow > 0 ? 0.55 : 1;
  if (G.slow > 0) G.slow -= dt;
  P.acc = Math.min(P.acc + dt * ts, STEP * 8);
  while (P.acc >= STEP) { P.world.step(P.events); P.acc -= STEP; }
  handleCollisions();
  syncMeshes();

  if (G.state === 'moving' || G.state === 'roundover' || G.state === 'wait') {
    pens.forEach(b => { if (!b.out && yOf(b) < OUT_Y) { b.out = true; if (G.state === 'moving') onFall(b); } });
  }
  if (G.state === 'moving') {
    G.moveT += dt;
    G.calm = settledNow() ? G.calm + dt : 0;
    if (G.calm > 0.35 || G.moveT > 10) endTurn();
  } else if (G.state === 'cpu' && G.ai) {
    if (!G.ai.done) aiThink();
    else {
      G.ai.t += dt;
      const p = G.ai.best, b = pens[G.turn], g = b.pointToWorldFrame(new THREE.Vector3(p.lx, 0, 0));
      const pw = p.pw * Math.min(1, G.ai.t / 0.7);
      showAim(g, p.ang, pw, g.x - Math.cos(p.ang) * pw * MAXDRAG, g.z - Math.sin(p.ang) * pw * MAXDRAG);
      if (G.ai.t > 0.95) shoot(G.turn, p.lx, p.ang, p.pw);
    }
  }
  if (G.aim && G.state === 'aim') { const a = aimInfo(); showAim(a.g, a.ang, a.pw, G.aim.fx, G.aim.fz); }

  // glow under the pen you can flick
  if (G.state === 'aim' && isHuman(G.turn)) {
    const b = pens[G.turn], dir = new THREE.Vector3(1, 0, 0).applyQuaternion(b.quaternion), bp = b.position;
    glow.visible = true; glow.position.x = bp.x; glow.position.z = bp.z;
    glow.rotation.y = Math.atan2(-dir.z, dir.x); glow.scale.set(b.L + 0.7, 1, 0.9);
    glow.material.opacity = 0.35 + 0.35 * pulse; glow.material.color.set(G.turn === 0 ? '#7cf0c0' : '#ff8fb8');
  } else glow.visible = false;
}

// ------------------------------------------------------------------ HUD / UI
function updHUD() {
  $('s1').textContent = G.scores[0]; $('s2').textContent = G.scores[1];
  $('roundText').textContent = 'Round ' + G.round + (G.mode === 'cpu' ? ' · ' + G.diff[0].toUpperCase() + G.diff.slice(1) : '');
  if (G.skins[0]) { $('p1pen').textContent = G.skins[0].name + ' · ' + grams(G.skins[0]); $('p2pen').textContent = G.skins[1].name + ' · ' + grams(G.skins[1]); }
  let t = '';
  if (G.state === 'aim') t = G.mode === 'cpu' ? 'Your turn' : `Player ${G.turn + 1}'s turn`;
  else if (G.state === 'cpu') t = 'CPU is thinking…';
  $('turnText').textContent = t;
  const live = G.state === 'aim' || G.state === 'cpu';
  $('hudP1').classList.toggle('active', live && G.turn === 0);
  $('hudP2').classList.toggle('active', live && G.turn === 1);
}
function banner(text) { const b = $('banner'); b.textContent = text; b.classList.remove('show'); void b.offsetWidth; b.classList.add('show'); }

const screens = ['menu', 'diff', 'shop', 'pause', 'result'];
function showScreen(id) {
  screens.forEach(s => $(s).classList.toggle('show', s === id));
  document.querySelectorAll('.coinVal').forEach(el => el.textContent = save.coins);
  if (id === 'menu') {
    $('statsLine').textContent = save.wins + save.losses ? `Wins ${save.wins} · Losses ${save.losses}` : 'Tip: flick near the end of your pen to make it spin';
    $('btnSound').classList.toggle('off', !save.sound); $('btnMusic').classList.toggle('off', !save.music);
  }
}
function goMenu() {
  G.after = null; G.aim = null; G.ai = null; hideAim();
  $('hud').classList.add('hidden'); $('hint').classList.add('hidden'); $('camCtl').classList.add('hidden');
  setupDemo(); fitCamera(); showScreen('menu');
}
function pauseGame() {
  if (['menu', 'over', 'paused'].includes(G.state)) return;
  G.prevState = G.state; G.state = 'paused'; G.aim = null; hideAim(); showScreen('pause');
}
const onClick = (id, fn) => $(id).addEventListener('click', () => { Snd.init(); Snd.click(); fn(); });
onClick('btnCpu', () => showScreen('diff'));
onClick('btn2p', () => { startMatch('2p'); fitCamera(); });
onClick('btnShop', () => { buildShop(shopTab); showScreen('shop'); });
onClick('btnSound', () => { save.sound = !save.sound; persist(); showScreen('menu'); });
onClick('btnMusic', () => { save.music = !save.music; persist(); Snd.setMusic(save.music); showScreen('menu'); });
onClick('pauseBtn', pauseGame);
$('camL').addEventListener('click', () => rotateView(-1));
$('camR').addEventListener('click', () => rotateView(1));
window.addEventListener('keydown', e => {
  if (!inMatch()) return;
  if (e.key === 'ArrowLeft' || e.key === 'q' || e.key === 'Q') rotateView(-1);
  if (e.key === 'ArrowRight' || e.key === 'e' || e.key === 'E') rotateView(1);
});
onClick('btnResume', () => { showScreen(null); G.state = G.prevState; });
onClick('btnRestart', () => { startMatch(G.mode, G.diff); fitCamera(); });
onClick('btnQuit', goMenu);
onClick('btnRematch', () => { startMatch(G.mode, G.diff); fitCamera(); });
onClick('btnMenu', goMenu);
document.querySelectorAll('[data-diff]').forEach(b => b.addEventListener('click', () => { Snd.init(); Snd.click(); startMatch('cpu', b.dataset.diff); fitCamera(); }));
document.querySelectorAll('[data-back]').forEach(b => b.addEventListener('click', () => { Snd.click(); goMenu(); }));

let shopTab = 'pens';
document.querySelectorAll('.tab').forEach(t => t.addEventListener('click', () => {
  Snd.click(); shopTab = t.dataset.tab;
  document.querySelectorAll('.tab').forEach(x => x.classList.toggle('active', x === t));
  buildShop(shopTab);
}));
function buildShop(tab) {
  const grid = $('shopGrid'); grid.innerHTML = '';
  const items = tab === 'pens' ? SKINS : TABLES, owned = tab === 'pens' ? save.pens : save.tables, eqId = tab === 'pens' ? save.pen : save.table;
  for (const it of items) {
    const card = document.createElement('div'); card.className = 'card' + (it.id === eqId ? ' equipped' : '');
    const pc = document.createElement('canvas');
    if (tab === 'pens') {
      pc.width = 320; pc.height = 110; const c = pc.getContext('2d'), s = Math.min(280 / it.L, 70 / it.W);
      c.translate(160, 55); c.rotate(-0.14); c.scale(s, s); drawPen(c, it, 0);
    } else {
      pc.width = 240; pc.height = 300; const c = pc.getContext('2d');
      c.fillStyle = it.side; rr(c, 30, 14, 180, 272, 10); c.fill(); c.drawImage(renderTable(it.id), 30, 10, 180, 263);
    }
    card.appendChild(pc);
    card.insertAdjacentHTML('beforeend', `<div class="nm">${it.name}</div><div class="ds">${it.desc}</div>`);
    const bar = (label, v) => card.insertAdjacentHTML('beforeend', `<div class="bar"><span>${label}</span><div><i style="width:${clamp(v, 0.08, 1) * 100}%"></i></div></div>`);
    if (tab === 'pens') { bar('Weight ' + grams(it), (it.m - 0.6) / 1.2); bar('Length', (it.L - 150) / 110); }
    else bar('Grip', FRIC[it.id] / 0.45);
    const btn = document.createElement('button');
    if (it.id === eqId) { btn.textContent = 'Equipped'; btn.className = 'on'; }
    else if (owned.includes(it.id)) {
      btn.textContent = 'Equip'; btn.className = 'eq';
      btn.onclick = () => { Snd.click(); if (tab === 'pens') save.pen = it.id; else save.table = it.id; persist(); afterShop(); };
    } else {
      btn.innerHTML = `<span class="coin"></span>${it.price}`; btn.className = 'buy' + (save.coins < it.price ? ' cant' : '');
      btn.onclick = () => {
        if (save.coins < it.price) { Snd.lose(); return; }
        save.coins -= it.price; owned.push(it.id);
        if (tab === 'pens') save.pen = it.id; else save.table = it.id;
        persist(); Snd.coin(); afterShop();
      };
    }
    card.appendChild(btn); grid.appendChild(card);
  }
}
function afterShop() { setupDemo(); fitCamera(); buildShop(shopTab); document.querySelectorAll('.coinVal').forEach(el => el.textContent = save.coins); }

document.addEventListener('visibilitychange', () => {
  if (document.hidden) { pauseGame(); if (Snd.ctx) Snd.ctx.suspend(); }
  else if (Snd.ctx) Snd.ctx.resume();
});
const CapApp = window.Capacitor && window.Capacitor.Plugins && window.Capacitor.Plugins.App;
if (CapApp) CapApp.addListener('backButton', () => {
  if ($('menu').classList.contains('show')) CapApp.exitApp();
  else if ($('pause').classList.contains('show')) { showScreen(null); G.state = G.prevState; }
  else if (['aim', 'cpu', 'moving', 'wait', 'roundover'].includes(G.state)) pauseGame();
  else goMenu();
});

// ------------------------------------------------------------------ boot
window.addEventListener('resize', resize);
setupDemo();
resize();
showScreen('menu');
$('loading').remove();
requestAnimationFrame(loop);
if (location.hash === '#autoplay') { G.auto = true; startMatch('cpu', 'hard'); fitCamera(); }
window.__G = G;
