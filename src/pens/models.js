// The eight pens. Each builder works in "middle of the pen" coordinates (tip towards +X, clip on +Y) and the result is
// shifted so that the group origin is the centre of mass, exactly as the physics body expects.
import * as THREE from 'three';
import { PEN_BY_ID } from './data.js';
import { DETAIL, Kit, turn, polygon, strip, patch, sphere } from './shapes.js';
import { M, canvasTexture, noiseTex } from './materials.js';

const SANS = '"Avenir Next", "Futura", "Segoe UI", "Helvetica Neue", Arial, sans-serif', SERIF = '"Didot", "Bodoni 72", "Playfair Display", "Times New Roman", serif';
const mm = v => v / 1000, P = a => a.map(([x, r, b]) => [mm(x), mm(r), b === undefined ? undefined : mm(b)]);
const T = (pts, o) => turn(P(pts), o);
const spaced = (g, text, x, y, sp) => { g.save(); g.textAlign = 'left'; for (const ch of text) { g.fillText(ch, x, y); x += g.measureText(ch).width + sp; } g.restore(); return x; };

/** Text band on both flanks of a barrel. */
function label(kit, key, x0, x1, r, tall, draw, opts = {}, r1) {
  const w = 2048, h = Math.max(64, Math.round(w * (tall / (x1 - x0)))), m = M.print(key, w, h, draw, opts), arc = tall / r;
  for (const s of opts.sides ?? [1, -1]) kit.add(m, patch(mm(x0), mm(x1), mm(r) + 0.00005, s * (opts.at ?? 1.02), arc, { flip: s < 0, r1: mm(r1 ?? r) + 0.00005, shape: opts.shape }));
}

const wire = (pts, w, h, o) => strip(pts.map(([x, y, kw = 1, kh = 1]) => ({ x: mm(x), y: mm(y), w: mm(w * kw), h: mm(h * kh) })), o);
const ring = (x0, x1, r, b = 0.18, inner = r - 0.6) => T([[x0, inner], [x0, r, b], [x1, r, b], [x1, inner]]);
/** Rounded bead ring. */
const bead = (x, w, r, inner = r - w * 0.5) => { const n = 8, a = []; for (let i = 0; i <= n; i++) { const t = Math.PI * (1 - i / n); a.push([x + Math.cos(t) * w / 2, inner + Math.sin(t) * (r - inner), 0.02]); } return T(a, { arc: 2 }); };

const build = {
  // Clear hexagonal ball pen with visible refill and a moulded blue cap
  neelam(k) {
    const blue = M.plastic('#1238b4', 0.2), hex = polygon(6, 0.42);
    k.add(M.clear('#c3d8f5', { face: 0.03, rim: 0.6, pow: 2.0 }), T([[-72.4, 2.6], [-72.4, 3.9, 0.35], [24, 3.95]], { shape: hex, seg: 96 })); k.add(M.clear('#c3d8f5', { face: 0.0, rim: 0.3, pow: 3.0 }), T([[24, 2.0], [-71.5, 2.0]].reverse(), { seg: 40 }));
    k.add(blue, T([[-73, 0], [-73, 2.5, 0.35], [-72.4, 2.9, 0.15], [-72.2, 2.0], [-66, 1.9, 0.2], [-66, 0]]));
    // refill, drawn a little fat: a clear wall magnifies what is inside it
    k.add(M.ink('#e9eef2', 0.3), T([[-65, 0], [-65, 1.42, 0.1], [-46.2, 1.42]]));
    k.add(M.ink('#0b1f9c'), T([[-46.2, 1.42], [40, 1.42]]));
    k.add(blue, T([[20.4, 3.6], [20.4, 4.4, 0.25], [21.6, 4.42, 0.1], [22.4, 4.25, 0.2], [66, 4.2, 0.8], [70.5, 3.7, 1.2], [73, 2.5, 0.8], [73, 1.1, 0.2], [71.5, 0.9, 0.2], [71.5, 0]]));
    k.add(blue, wire([[66.5, 3.9, 1.1, 1.6], [62, 5.4, 1.05, 1.2], [55, 6.45], [40, 6.5, 0.95], [28, 6.3, 0.9], [23, 6.0, 0.95, 1.5], [21, 5.7, 0.8, 1]], 3.0, 1.0));
    label(k, 'neelam', -52, 6, 3.94, 2.9, (g, w, h) => { g.fillStyle = '#fff'; g.font = `700 ${h * 0.62}px ${SANS}`; let x = spaced(g, 'NEELA', w * 0.02, h * 0.7, 14); g.font = `italic 500 ${h * 0.5}px ${SANS}`; x = spaced(g, 'fine', x + 36, h * 0.7, 4); g.font = `500 ${h * 0.36}px ${SANS}`; spaced(g, '0.7 mm  ·  MADE IN BANGLADESH', x + 70, h * 0.66, 8); }, { color: '#0c2f9e', at: Math.PI / 3, shape: hex });
  },

  // White barrel classic
  vidya(k) {
    const blue = M.plastic('#123c9c', 0.2), white = M.plastic('#f1efe8', 0.22);
    k.add(white, T([[-73.4, 3.0], [-73.4, 3.95, 0.4], [-60, 4.06, 4], [22, 4.12]]));
    k.add(blue, T([[-74.5, 0], [-74.5, 2.6, 0.6], [-73.9, 3.3, 0.3], [-73.4, 3.3], [-73.4, 0]]));
    k.add(blue, T([[16, 4.0], [16, 4.8, 0.3], [17.6, 4.8, 0.2], [18, 4.62, 0.12], [19, 4.62, 0.12], [19.4, 4.8, 0.2], [60, 4.62, 3], [70, 4.3, 2.4], [74.5, 3.0, 1.4], [74.5, 1.2, 0.25], [73.2, 1.0, 0.2], [73.2, 0]]));
    k.add(blue, wire([[68, 4.2, 1.15, 1.7], [64.5, 6.0, 1.15, 1.25], [59, 7.0, 1.1], [44, 7.05], [28, 6.85, 0.92], [21, 6.6, 0.9, 1.6], [18.5, 6.2, 0.7, 1]], 3.3, 1.05));
    k.add(M.chrome(0.1), ring(14.6, 16, 4.35, 0.2));
    label(k, 'vidya', -58, 8, 4.12, 4.4, (g, w, h) => { g.fillStyle = '#fff'; g.font = `600 ${h * 0.56}px ${SERIF}`; let x = spaced(g, 'Bidya', w * 0.02, h * 0.66, 5); g.font = `700 ${h * 0.5}px ${SANS}`; x = spaced(g, '108', x + 34, h * 0.66, 6); g.fillRect(x + 34, h * 0.24, 4, h * 0.5); g.font = `500 ${h * 0.44}px ${SERIF}`; g.fillText('classic', x + 66, h * 0.64); g.font = `500 ${h * 0.22}px ${SANS}`; spaced(g, 'FINE CARBIDE BALL', x + 330, h * 0.45, 7); spaced(g, 'WRITES 1600 m', x + 330, h * 0.74, 7); }, { color: '#143a96' });
  },

  // Chunky gel pen: clear barrel, thick gel refill, ribbed grip
  jhakaas(k) {
    const teal = M.plastic('#067a63', 0.2), ribs = []; for (let i = 0; i < 9; i++) { const x = 21.4 + i * 3.35; ribs.push([x, 5.35, 0.25], [x + 0.55, 6.0, 0.5], [x + 2.1, 6.0, 0.5], [x + 2.65, 5.35, 0.25]); }
    k.add(M.clear('#c9eadf', { face: 0.03, rim: 0.55, pow: 2.1 }), T([[-32, 5.5], [20.6, 5.6, 0.2], [20.6, 4.4]], { seg: 72 })); k.add(M.clear('#c9eadf', { face: 0.0, rim: 0.3, pow: 3.0 }), T([[-32, 4.4], [20, 4.4]], { seg: 48 }));
    k.add(M.ink('#0a0c10'), T([[-20, 2.75], [34, 2.75]]));
    k.add(M.ink('#bfae6a'), T([[-26, 2.75], [-20, 2.75]]));
    k.add(M.ink('#dfe6e6', 0.3), T([[-34, 0], [-34, 2.95, 0.2], [-26, 2.95, 0.2], [-26, 2.4]]), T([[10, 2.9], [10, 4.3, 0.2], [12, 4.3, 0.2], [12, 2.9]]));
    k.add(M.rubber('#0b5f4f'), T([[20.7, 4.5], [20.7, 5.8, 0.3], ...ribs, [52.2, 5.6, 0.4], [52.6, 4.6]], { seg: 64, arc: 2 }));
    k.add(M.chrome(0.12), T([[52.4, 4.4], [52.4, 5.2, 0.25], [54, 5.2, 0.4], [66.5, 2.5, 0.8], [69, 1.5, 0.3], [71, 1.25, 0.2], [71, 0.7]]), ring(-31.8, -30.2, 5.95, 0.25));
    k.add(M.steel(), T([[71, 0.75, 0.05], [73.3, 0.42, 0.1], [74, 0.2, 0.15], [74, 0]]));
    k.add(teal, T([[-74, 0], [-74, 4.0, 1.4], [-72.5, 5.4, 1.4], [-70, 5.85, 1.2], [-31.8, 5.95, 0.3], [-31.8, 4.4]], { seg: 72 }));
    k.add(teal, wire([[-70, 5.2, 1.1, 1.9], [-67, 7.3, 1.1, 1.3], [-62, 8.35, 1.05], [-48, 8.35], [-34, 8.1, 0.92], [-29, 7.7, 0.95, 1.6], [-27, 7.2, 0.7]], 4.0, 1.25));
    label(k, 'jhakaas', -66, -34, 5.95, 6.2, (g, w, h) => { g.fillStyle = '#fff'; g.font = `italic 800 ${h * 0.56}px ${SANS}`; g.textAlign = 'center'; g.fillText('Jhakkas', w * 0.5, h * 0.6); g.font = `600 ${h * 0.19}px ${SANS}`; g.textAlign = 'left'; spaced(g, 'GEL  1.0', w * 0.36, h * 0.86, 14); }, { color: '#f4f7f2' });
  },

  // Retractable click pen
  khatak(k) {
    const red = M.plastic('#c4180f', 0.18), ribs = []; for (let i = 0; i < 12; i++) { const x = 16 + i * 2.5; ribs.push([x, 5.15, 0.18], [x + 0.3, 4.72, 0.18], [x + 0.95, 4.72, 0.18], [x + 1.25, 5.15, 0.18]); }
    k.add(M.chrome(0.09), T([[-71, 0], [-71, 2.0, 0.7], [-70.2, 2.5, 0.4], [-61, 2.55], [-61, 1.5]]), T([[-61.6, 2.6], [-61.6, 3.9, 0.4], [-59.4, 4.9, 0.4], [-57.8, 5.2, 0.3], [-56.6, 5.2, 0.2], [-56.6, 4]]), ring(-1.1, 0.7, 5.3, 0.3),
      T([[48.6, 4.2], [48.6, 5.0, 0.25], [50.4, 5.0, 0.6], [64.6, 2.35, 1.2], [68.4, 1.55, 0.3], [68.4, 1.0]]));
    k.add(M.steel(), T([[68.4, 0.98], [70.2, 0.66, 0.1], [70.9, 0.3, 0.15], [70.9, 0]]));
    k.add(red, T([[-56.6, 4.6], [-56.6, 5.15, 0.2], [-1.1, 5.2]]), T([[0.7, 5.2], [14.6, 5.18, 0.2], [14.6, 4.6]]));
    k.add(M.rubber('#17181a'), T([[14.8, 4.6], [14.8, 5.2, 0.25], ...ribs, [48.2, 5.1, 0.25], [48.2, 4.6]], { seg: 56, arc: 2 }));
    k.add(M.chrome(0.09), wire([[-60.8, 4.6, 1.15, 1.7], [-60.6, 7.0, 1.15, 1.2], [-57, 7.95, 1.12], [-48, 7.95, 1.05], [-30, 7.5, 0.95], [-21, 6.9, 0.85], [-18.4, 6.2, 0.85, 1.1], [-16.6, 6.9, 0.8]], 3.8, 0.7));
    label(k, 'khatak', -50, -6, 5.2, 4.6, (g, w, h) => { g.fillStyle = '#fff'; g.font = `800 ${h * 0.62}px ${SANS}`; const x = spaced(g, 'KHOTASH', w * 0.03, h * 0.72, 22); g.font = `500 ${h * 0.4}px ${SANS}`; g.fillText('CLICK', x + 40, h * 0.7); }, { color: '#fbf6ee' });
  },

  // Slim brushed steel ball pen
  teer(k) {
    const steel = M.steel(), ch = M.chrome(0.06);
    k.add(ch, T([[-69.5, 0], [-69.5, 2.4, 1.0], [-68.4, 3.4, 0.7], [-66.6, 3.9, 0.4], [-66.6, 3]]), ring(-66.2, -65.2, 4.25, 0.25), ring(-1.4, -0.7, 4.28, 0.15), ring(0.3, 1.0, 4.28, 0.15), ring(52.6, 53.6, 4.2, 0.2));
    k.add(steel, T([[-65.2, 3.5], [-65.2, 4.15, 0.12], [-1.4, 4.2]]), T([[1.0, 4.2], [52.6, 4.1]]));
    k.add(M.metal('#22252a', 0.2), T([[-0.8, 4.05], [0.4, 4.05]]));
    k.add(ch, T([[53.6, 3.95, 0.2], [58, 3.6, 2], [65.4, 1.9, 1.4], [67.4, 1.2, 0.2], [67.4, 0.8]])); k.add(M.gold(0.15), T([[67.4, 0.85], [69, 0.55, 0.15], [69.5, 0.25, 0.1], [69.5, 0]]));
    k.add(ch, wire([[-65.8, 3.6, 1.1, 1.6], [-65.6, 5.4, 1.1, 1.1], [-62.6, 6.3, 1.05], [-52, 6.35, 0.95], [-34, 5.95, 0.7], [-25, 5.5, 0.6], [-22.6, 4.95, 0.62, 1.1], [-20.6, 5.5, 0.4]], 3.0, 0.6));
    k.add(ch, sphere(mm(-23), mm(4.85), 0, mm(0.75), 16));
    label(k, 'teer', 6, 46, 4.19, 3.2, (g, w, h) => { g.strokeStyle = g.fillStyle = '#fff'; g.lineWidth = 7; g.beginPath(); g.moveTo(w * 0.02, h * 0.5); g.lineTo(w * 0.26, h * 0.5); g.moveTo(w * 0.225, h * 0.22); g.lineTo(w * 0.265, h * 0.5); g.lineTo(w * 0.225, h * 0.78); for (let i = 0; i < 4; i++) { g.moveTo(w * (0.02 + i * 0.014), h * 0.2); g.lineTo(w * (0.034 + i * 0.014), h * 0.5); g.lineTo(w * (0.02 + i * 0.014), h * 0.8); } g.stroke(); g.font = `500 ${h * 0.66}px ${SANS}`; const x = spaced(g, 'TEER', w * 0.32, h * 0.73, 40); g.font = `500 ${h * 0.3}px ${SANS}`; spaced(g, 'STAINLESS', x + 30, h * 0.6, 12); }, { color: '#1c1f24', rough: 0.6 });
  },

  // Fat four-colour pen
  chaturang(k) {
    const cream = M.plastic('#efe6d2', 0.2), navy = M.plastic('#14264f', 0.2);
    k.add(cream, T([[-66, 4.0], [-66, 5.2, 0.6], [-64.5, 6.3, 0.8], [-62, 6.45, 0.6], [-6, 6.5, 0.2], [-6, 5.4]], { seg: 80 }));
    k.add(navy, T([[-4.4, 5.4], [-4.4, 6.45, 0.25], [34, 6.3, 12], [56, 4.6, 6], [66, 2.7, 1.5], [70, 1.9, 0.4], [70, 1.2]], { seg: 80 }));
    k.add(M.gold(0.14), ring(-6, -4.4, 6.58, 0.3), T([[70, 1.35], [71.2, 0.8, 0.15], [72, 0.35, 0.15], [72, 0]]));
    k.add(navy, T([[-66, 3.4], [-67.4, 2.6, 0.5], [-68, 2.4, 0.2], [-68, 0]].reverse())); k.add(cream, sphere(mm(-69.4), 0, 0, mm(2.55), 28));
    const cols = ['#12349e', '#c3201a', '#0d0e10', '#0c7a45'];
    cols.forEach((c, i) => {
      const a = [0.95, 2.35, -2.35, -0.95][i], slot = strip([{ x: mm(-60), y: mm(6.42), w: mm(2.0), h: mm(0.3) }, { x: mm(-38), y: mm(6.42), w: mm(2.0), h: mm(0.3) }], { n: 4 }), tab = strip([{ x: mm(-59.5 + (i === 0 ? 9 : 0)), y: mm(6.7), w: mm(2.5), h: mm(1.6) }, { x: mm(-56.5 + (i === 0 ? 9 : 0)), y: mm(7.1), w: mm(2.6), h: mm(1.9) }, { x: mm(-51.5 + (i === 0 ? 9 : 0)), y: mm(6.8), w: mm(2.4), h: mm(1.3) }], { n: 14, sq: 0.55 });
      for (const g of [slot, tab]) g.rotateX(a); k.add(M.matte('#1a1a1c', 0.7), slot); k.add(M.plastic(c, 0.18), tab);
    });
    k.add(cream, wire([[-63, 5.6, 1.05, 2.0], [-61, 7.7, 1.05, 1.4], [-57, 8.75, 1.02], [-42, 8.75], [-24, 8.4, 0.95], [-17, 7.9, 0.95, 1.7], [-14.6, 7.3, 0.8]], 4.6, 1.35));
    label(k, 'chaturang', -34, -9, 6.5, 6.4, (g, w, h) => { g.textAlign = 'center'; g.fillStyle = '#14264f'; g.font = `600 ${h * 0.36}px ${SERIF}`; g.fillText('Chaturang', w * 0.5, h * 0.52); ['#12349e', '#c3201a', '#0d0e10', '#0c7a45'].forEach((c, i) => { g.fillStyle = c; g.beginPath(); g.arc(w * (0.38 + i * 0.08), h * 0.76, h * 0.055, 0, 7); g.fill(); }); }, { at: 1.25, multi: true });
  },

  // Heavy engraved brass executive roller
  rajwada(k) {
    const br = M.brushed('#b8823a', 0.32, 0.55), po = M.metal('#eebf6c', 0.1), dark = M.lacquer('#12090a');
    const jaali = canvasTexture(512, 512, (g, w) => { g.fillStyle = '#fff'; g.fillRect(0, 0, w, w); g.strokeStyle = '#000'; const n = 4, s = w / n; g.lineWidth = 9; for (let i = -1; i <= n; i++) for (let j = -1; j <= n; j++) { const x = i * s, y = j * s; g.beginPath(); g.moveTo(x, y + s / 2); g.quadraticCurveTo(x + s / 2, y + s / 2, x + s / 2, y); g.quadraticCurveTo(x + s / 2, y + s / 2, x + s, y + s / 2); g.quadraticCurveTo(x + s / 2, y + s / 2, x + s / 2, y + s); g.quadraticCurveTo(x + s / 2, y + s / 2, x, y + s / 2); g.stroke(); g.beginPath(); g.arc(x, y, s * 0.16, 0, 7); g.stroke(); g.beginPath(); g.arc(x, y, s * 0.05, 0, 7); g.fillStyle = '#000'; g.fill(); } }, { srgb: false, repeat: [4, 1.06] });
    const eng = new THREE.MeshPhysicalMaterial({ color: '#dca955', metalness: 1, roughness: 0.27, bumpMap: jaali, bumpScale: 1.6, aoMap: null }); eng.map = canvasTexture(512, 512, (g, w) => { g.drawImage(jaali.image, 0, 0); g.globalCompositeOperation = 'lighten'; g.fillStyle = '#6d4b1e'; g.fillRect(0, 0, w, w); }, { repeat: [4, 1.06] });
    k.add(po, T([[-69, 3.6], [-69, 5.0, 0.3], [-67.4, 5.6, 0.4], [-66, 5.6, 0.25], [-66, 4.6]]), bead(-65.2, 1.2, 5.95), ring(-44.6, -43.6, 6.02, 0.25), ring(-14.4, -13.4, 6.02, 0.25), T([[4.6, 5], [4.6, 6.0, 0.35], [8, 6.0, 0.35], [8, 5]]), bead(9.2, 1.1, 5.7), ring(50.6, 51.8, 5.5, 0.3));
    k.add(dark, T([[-70, 0], [-70, 2.2, 1.2], [-69.4, 3.7, 0.6], [-69, 3.8]])); k.add(dark, T([[5.6, 6.02, 0.05], [5.7, 6.06, 0.05], [6.9, 6.06, 0.05], [7, 6.02, 0.05]]));
    k.add(br, T([[-64.6, 5.0], [-64.6, 5.8, 0.2], [-44.6, 5.85]]), T([[-13.4, 5.86], [4.6, 5.86]]), T([[9.8, 5.45], [50.6, 5.3]]));
    k.add(eng, T([[-43.6, 5.86], [-14.4, 5.86]], { seg: 96 }));
    k.add(po, T([[51.8, 5.1, 0.2], [57, 4.5, 3], [65.5, 2.3, 1.2], [67.6, 1.45, 0.3], [67.6, 1.0]])); k.add(M.steel(), T([[67.6, 1.05], [69.3, 0.6, 0.15], [70, 0.3, 0.15], [70, 0]]));
    k.add(po, wire([[-65.4, 5.0, 1.1, 1.8], [-65.2, 7.4, 1.1, 1.3], [-61, 8.5, 1.1], [-50, 8.55, 0.95], [-30, 8.1, 0.72], [-21, 7.6, 0.62], [-18, 7.0, 0.72, 1.2], [-15.8, 7.7, 0.5]], 3.6, 0.85)); k.add(po, sphere(mm(-18.4), mm(6.85), 0, mm(0.95), 18));
    label(k, 'rajwada', 14, 47, 5.45, 4.2, (g, w, h) => { g.fillStyle = '#fff'; g.font = `600 ${h * 0.5}px ${SERIF}`; const x = spaced(g, 'RAJBARI', w * 0.05, h * 0.62, 26); g.font = `500 ${h * 0.34}px ${SERIF}`; g.fillText('BRASS', x + 26, h * 0.6); g.fillRect(w * 0.05, h * 0.8, w * 0.9, 5); }, { color: '#3a2208', rough: 0.55 }, 5.32);
  },

  // Matte black fountain pen, cap posted, two-tone nib
  amavas(k) {
    const black = M.matte('#101114', 0.46), gold = M.gold(0.12), pol = M.lacquer('#08090a');
    k.add(gold, T([[-74, 3.0], [-74, 4.0, 0.3], [-72.8, 4.7, 0.3], [-72.8, 4]]), ring(-19.6, -18.8, 6.34, 0.2), T([[-17.6, 5.5], [-17.6, 6.4, 0.4], [-13.4, 6.4, 0.4], [-13.4, 5.5]]), ring(-11.4, -10.6, 6.3, 0.2), ring(25.4, 26.6, 5.55, 0.3), T([[49.4, 3.4], [49.4, 4.05, 0.3], [50.8, 4.05, 0.3], [50.8, 3.3, 0.2], [50.2, 3.1]]));
    k.add(pol, T([[-75, 0], [-75, 2.0, 0.8], [-74, 3.2, 0.5], [-74, 0]]));
    k.add(black, T([[-72.8, 4.2], [-72.6, 4.8, 0.2], [-66, 5.75, 5], [-40, 6.24, 8], [-19.6, 6.3]], { seg: 80 }), T([[-18.8, 6.3], [-17.6, 6.3]], { seg: 80 }), T([[-13.4, 6.3], [-11.4, 6.3]], { seg: 80 }), T([[-10.6, 6.2, 0.2], [-10.2, 5.9, 0.2], [-10.2, 5.3]], { seg: 80 }), T([[-12, 5.75], [4, 5.72, 8], [25.4, 5.35]], { seg: 80 }));
    k.add(pol, T([[26.6, 4.6], [26.6, 5.0, 0.25], [29, 4.9, 1.5], [38, 4.05, 6], [47, 3.95, 1.4], [50.3, 3.8, 0.1], [50.3, 0]], { seg: 72 }));
    k.add(gold, wire([[-68.6, 4.6, 1.1, 1.8], [-68.2, 7.4, 1.1, 1.2], [-64, 8.65, 1.05], [-54, 8.7, 0.9], [-36, 8.25, 0.7], [-27.5, 7.7, 0.62], [-24.4, 7.15, 0.72, 1.2], [-22.2, 7.9, 0.45]], 3.4, 0.8)); k.add(gold, sphere(mm(-24.8), mm(6.95), 0, mm(0.95), 18));
    // Nib: a rolled plate with shoulders, slit, breather hole and engraving
    const nx = 40, nz = 22, pos = [], uv = [], idx = [], L = 24.6, x0 = 50.2, half = t => { if (t < 0.4) { const u = t / 0.4; return 3.0 + 0.72 * u * u * (3 - 2 * u); } const u = (t - 0.4) / 0.6; return 0.3 + 3.42 * Math.pow(Math.max(0, 1 - Math.pow(u, 1.25)), 0.92) * (1 - 0.16 * Math.sin(u * Math.PI)); };
    for (let i = 0; i <= nx; i++) for (let j = 0; j <= nz; j++) { const t = i / nx, z = (j / nz * 2 - 1) * half(t), R = 3.55 + t * 2.5, y = Math.sqrt(Math.max(0, R * R - z * z)) - R + 3.2 - t * 1.55 - t * t * 0.55; pos.push(mm(x0 + t * L), mm(y), mm(z)); uv.push(t, 0.5 + z / 9); }
    const W = nz + 1; for (let i = 0; i < nx; i++) for (let j = 0; j < nz; j++) { const a = i * W + j, b = a + W; idx.push(a, a + 1, b, a + 1, b + 1, b); }
    const nib = new THREE.BufferGeometry(); nib.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); nib.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); nib.setIndex(idx); nib.computeVertexNormals();
    const draw = bump => (g, w, h) => {
      g.fillStyle = bump ? '#fff' : '#f3c772'; g.fillRect(0, 0, w, h); const ln = bump ? '#555' : '#9b7433', cy = h / 2;
      if (!bump) { g.fillStyle = '#e4e6ea'; g.beginPath(); g.moveTo(w, cy - 60); g.lineTo(w * 0.60, cy - h * 0.10); g.quadraticCurveTo(w * 0.42, cy - h * 0.17, w * 0.30, cy - h * 0.20); g.quadraticCurveTo(w * 0.40, cy, w * 0.30, cy + h * 0.20); g.quadraticCurveTo(w * 0.42, cy + h * 0.17, w * 0.60, cy + h * 0.10); g.lineTo(w, cy + 60); g.fill(); }
      g.strokeStyle = ln; g.lineWidth = 5; for (const s of [1, -1]) { g.beginPath(); g.moveTo(w * 0.04, cy + s * h * 0.30); g.quadraticCurveTo(w * 0.36, cy + s * h * 0.38, w * 0.9, cy + s * h * 0.045); g.stroke(); g.beginPath(); g.arc(w * 0.30, cy + s * h * 0.17, h * 0.07, 0, 4.6); g.stroke(); g.beginPath(); g.arc(w * 0.2, cy + s * h * 0.22, h * 0.05, 2, 6.6); g.stroke(); }
      g.strokeStyle = g.fillStyle = bump ? '#000' : '#120c04'; g.lineWidth = 6; g.beginPath(); g.moveTo(w * 0.44, cy); g.lineTo(w, cy); g.stroke(); g.beginPath(); g.arc(w * 0.43, cy, h * 0.034, 0, 7); g.fill();
      if (!bump) { g.fillStyle = '#6e4d1a'; g.textAlign = 'center'; g.font = `600 ${h * 0.08}px ${SERIF}`; g.fillText('12', w * 0.13, cy + h * 0.03); }
    };
    k.add(new THREE.MeshPhysicalMaterial({ map: canvasTexture(1024, 512, draw(false)), bumpMap: canvasTexture(1024, 512, draw(true), { srgb: false }), bumpScale: 0.8, metalness: 1, roughness: 0.16, side: THREE.DoubleSide }), nib);
    k.add(M.plastic('#0a0a0b', 0.3), strip([{ x: mm(49), y: mm(0.7), w: mm(5.6), h: mm(3.8) }, { x: mm(58), y: mm(0.75), w: mm(4.8), h: mm(3.0) }, { x: mm(66), y: mm(0.55), w: mm(2.5), h: mm(1.7) }, { x: mm(71), y: mm(0.5), w: mm(1.0), h: mm(0.7) }], { sq: 0.8 }));
    k.add(M.steel(), sphere(mm(74.55), mm(1.0), 0, mm(0.42), 14));
    label(k, 'amavas', -9, 24, 5.77, 3.6, (g, w, h) => { g.fillStyle = '#fff'; const cy = h * 0.5; g.beginPath(); g.arc(w * 0.06, cy, h * 0.24, 0.6, 5.68); g.arc(w * 0.075, cy, h * 0.19, 5.3, 0.98, true); g.fill(); g.font = `500 ${h * 0.44}px ${SERIF}`; const x = spaced(g, 'AMABASYA', w * 0.13, h * 0.65, 12); g.font = `italic 400 ${h * 0.36}px ${SERIF}`; g.fillText('No. 12', x + 26, h * 0.64); }, { color: '#f0c878', metal: true }, 5.42);
  },
};

const protos = new Map();
/** THREE.Group along local +X, origin at the centre of mass. Copies share geometry and materials. `low: true` for pens seen from afar or in bulk. */
export function createPen(id, { low = false } = {}) {
  const key = id + (low ? ':low' : '');
  if (!protos.has(key)) {
    const spec = PEN_BY_ID[id]; if (!spec) throw new Error('Unknown pen ' + id);
    const k = new Kit(), g = new THREE.Group(); DETAIL.low = low; try { build[id](k); } finally { DETAIL.low = false; } k.build(g, -spec.com); g.name = 'pen_' + id; protos.set(key, g);
  }
  const g = protos.get(key).clone(true); g.userData.penId = id; g.userData.spec = PEN_BY_ID[id]; return g;
}
