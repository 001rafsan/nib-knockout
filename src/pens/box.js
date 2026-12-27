// The pencil box: lacquered tin, gold trim, die-cut felt insert with one cradle per pen, eraser, sharpener, and a steel scale strapped in the lid.
import * as THREE from 'three';
import { PENS, PEN_BY_ID } from './data.js';
import { createPen } from './models.js';
import { M, once, canvasTexture, noiseTex } from './materials.js';
import { roundedBox, turn } from './shapes.js';

const WALL = 0.0018, GAP = 0.0011, RIB = 0.0016, R = 0.007, BASE_H = 0.0175, LID_H = 0.0085, FLOOR = 0.0022, FOAM_TOP = 0.0092;

const rr = (P, x0, y0, x1, y1, r) => { P.moveTo(x0 + r, y0); P.lineTo(x1 - r, y0); P.absarc(x1 - r, y0 + r, r, -Math.PI / 2, 0); P.lineTo(x1, y1 - r); P.absarc(x1 - r, y1 - r, r, 0, Math.PI / 2); P.lineTo(x0 + r, y1); P.absarc(x0 + r, y1 - r, r, Math.PI / 2, Math.PI); P.lineTo(x0, y0 + r); P.absarc(x0 + r, y0 + r, r, Math.PI, Math.PI * 1.5); return P; };
// Extrudes a plan-view shape (x, z) upwards from y0 to y1; bevel stays inside that height.
const slab = (shape, y0, y1, b = 0.0005, seg = 3) => { const g = new THREE.ExtrudeGeometry(shape, { depth: y1 - y0 - 2 * b, bevelEnabled: b > 0, bevelThickness: b, bevelSize: b, bevelOffset: -b, bevelSegments: seg, curveSegments: 14 }); g.rotateX(-Math.PI / 2); g.translate(0, y0 + b, 0); return g; };
const plan = (w, d, r) => rr(new THREE.Shape(), -w / 2, -d / 2, w / 2, d / 2, r);
const ringPlan = (w, d, r, t) => { const s = plan(w, d, r); s.holes.push(rr(new THREE.Path(), -w / 2 + t, -d / 2 + t, w / 2 - t, d / 2 - t, Math.max(0.0005, r - t))); return s; };

const felt = (color, sheen) => once('felt' + color, () => { const n = noiseTex('felt', 512, 0.25, 0.75, { cloud: 0.12, seed: 12, repeat: [26, 26] }); return new THREE.MeshPhysicalMaterial({ color, roughness: 0.96, bumpMap: n, bumpScale: 0.9, map: noiseTex('feltc', 512, 0.72, 0.28, { cloud: 0.25, seed: 4, repeat: [22, 22] }), sheen: 1, sheenRoughness: 0.45, sheenColor: new THREE.Color(sheen) }); });
const tin = () => once('tin', () => new THREE.MeshPhysicalMaterial({ color: '#0b1a38', roughness: 0.34, metalness: 0.25, clearcoat: 1, clearcoatRoughness: 0.07, clearcoatNormalMap: null, bumpMap: noiseTex('tin', 256, 0.4, 0.6, { cloud: 1, seed: 21, repeat: [60, 60] }), bumpScale: 0.05 }));

let measured;
/** Bounding measures of every pen in its own frame: used to cut each cradle to size. */
const measure = () => (measured ??= Object.fromEntries(PENS.map(p => { const b = new THREE.Box3().setFromObject(createPen(p.id)); return [p.id, { x0: b.min.x, x1: b.max.x, low: -b.min.y, half: Math.max(-b.min.z, b.max.z) }]; })));

function crest(g, x, y, s, name = true) {
  g.save(); g.translate(x, y); g.scale(s, s); g.lineWidth = 3; g.lineJoin = 'round'; g.strokeStyle = g.fillStyle = '#fff';
  g.beginPath(); g.moveTo(-46, -56); g.lineTo(46, -56); g.lineTo(46, 8); g.quadraticCurveTo(44, 48, 0, 68); g.quadraticCurveTo(-44, 48, -46, 8); g.closePath(); g.stroke(); g.lineWidth = 1.4; g.beginPath(); g.moveTo(-40, -50); g.lineTo(40, -50); g.lineTo(40, 7); g.quadraticCurveTo(38, 43, 0, 60); g.quadraticCurveTo(-38, 43, -40, 7); g.closePath(); g.stroke();
  g.beginPath(); g.moveTo(-34, 16); g.lineTo(-14, -12); g.lineTo(-5, 0); g.lineTo(10, -24); g.lineTo(34, 16); g.closePath(); g.fill(); g.beginPath(); g.arc(-17, -29, 7, 0, 7); g.fill(); g.lineWidth = 2.4; for (let i = 0; i < 3; i++) { g.beginPath(); g.moveTo(-26 + i * 5, 25 + i * 8); g.quadraticCurveTo(0, 19 + i * 8, 26 - i * 5, 25 + i * 8); g.stroke(); }
  if (name) { g.textAlign = 'center'; g.font = '600 21px "Didot","Bodoni 72","Times New Roman",serif'; g.letterSpacing = '7px'; g.fillText('DHANSHIRI', 3, 104); g.font = '500 10px "Avenir Next","Segoe UI",Arial'; g.letterSpacing = '4px'; g.fillText('INTERNATIONAL SCHOOL', 2, 124); }
  g.restore();
}

export function createPenBox() {
  const group = new THREE.Group(); group.name = 'pen_box'; const m = measure(), mesh = (g, mat, parent = group, cast = true) => { const o = new THREE.Mesh(g, mat); o.castShadow = cast; o.receiveShadow = true; parent.add(o); return o; };
  // Layout: pens lie along X on the left, stacked along Z; accessories live on the right.
  const len = Math.max(...PENS.map(p => p.length)) + 0.0024, widths = PENS.map(p => 2 * (m[p.id].half + GAP / 2)), depthIn = widths.reduce((a, b) => a + b, 0) + RIB * (PENS.length + 1);
  const D = depthIn + 2 * WALL, side = 0.066, W = len + side + 2 * WALL + 0.0085, x0 = -W / 2 + WALL + 0.003, xMid = x0 + len / 2;
  const navy = tin(), gold = M.gold(0.16), red = felt('#5e1420', '#c4606c');

  // Base shell
  mesh(slab(ringPlan(W, D, R, WALL), 0, BASE_H, 0.0006), navy); mesh(slab(plan(W - 0.001, D - 0.001, R), 0.0003, FLOOR - 0.0004, 0.0003), navy);
  mesh(slab(ringPlan(W + 0.0012, D + 0.0012, R + 0.0006, 0.0011), BASE_H - 0.0030, BASE_H - 0.0014, 0.0004), gold);
  // Felt insert with a hole cut for every pen
  const iw = W - 2 * WALL - 0.0002, id = D - 2 * WALL - 0.0002, foam = plan(iw, id, R - WALL), slots = [], cells = []; let z = -id / 2 + RIB;
  const cut = (cx, cz, w, d, r) => foam.holes.push(rr(new THREE.Path(), cx - w / 2, -cz - d / 2, cx + w / 2, -cz + d / 2, r));
  mesh(slab(plan(iw, id, R - WALL), FLOOR - 0.0006, FLOOR, 0.0001, 1), felt('#4a0f19', '#a84c58'), group, false);
  PENS.forEach((p, i) => {
    const w = widths[i], cz = z + w / 2, b = m[p.id], l = b.x1 - b.x0; z += w + RIB;
    cut(xMid, cz, l + GAP, w, Math.min(0.0028, w / 2 - 0.0004));
    const s = new THREE.Object3D(); s.position.set(xMid - (b.x0 + b.x1) / 2, FLOOR + b.low, cz); s.name = 'slot_' + p.id; s.userData.penId = p.id; group.add(s); slots.push(s); cells.push({ cx: xMid, cz, w: l + GAP, d: w });
  });
  // Eraser and sharpener wells
  const ax = x0 + len + 0.002 + side / 2 - 0.001, ez = -id / 2 + 0.019, sz = ez + 0.0355;
  cut(ax, ez, 0.0468, 0.0222, 0.002); cut(ax - 0.0125, sz, 0.0278, 0.0178, 0.002); cut(ax + 0.0165, sz, 0.0178, 0.0178, 0.002);
  mesh(slab(foam, FLOOR, FOAM_TOP, 0.0005, 3), red, group);

  const extras = new THREE.Group(); group.add(extras);
  { // eraser: white block in a printed sleeve
    const e = new THREE.Group(); e.position.set(ax, FLOOR + 0.0055, ez); extras.add(e);
    mesh(roundedBox(0.0455, 0.0110, 0.0208, 0.0016), once('eraser', () => new THREE.MeshPhysicalMaterial({ color: '#f1eee6', roughness: 0.72, sheen: 0.3, bumpMap: noiseTex('grain', 256, 0.3, 0.7), bumpScale: 0.2 })), e);
    mesh(roundedBox(0.0300, 0.01125, 0.0211, 0.0014), once('sleeve', () => new THREE.MeshPhysicalMaterial({ color: '#173a84', roughness: 0.5 })), e).position.x = 0.0045;
    const t = canvasTexture(1024, 720, (g, w, h) => { g.fillStyle = '#173a84'; g.fillRect(0, 0, w, h); g.fillStyle = '#f6f2e8'; g.fillRect(0, h * 0.70, w, h * 0.2); g.fillStyle = '#c62f2a'; g.fillRect(0, h * 0.70, w, h * 0.055); g.fillStyle = '#fff'; g.textAlign = 'center'; g.font = 'italic 800 188px "Avenir Next","Segoe UI",Arial'; g.fillText('Safaai', w / 2, h * 0.42); g.font = '600 50px "Avenir Next","Segoe UI",Arial'; g.letterSpacing = '12px'; g.fillText('DUST FREE ERASER', w / 2, h * 0.58); });
    const l = mesh(new THREE.PlaneGeometry(0.0268, 0.0180), new THREE.MeshPhysicalMaterial({ map: t, roughness: 0.42, clearcoat: 0.3, clearcoatRoughness: 0.3 }), e, false); l.rotation.x = -Math.PI / 2; l.position.set(0.0045, 0.00567, 0);
  }
  const satin = new THREE.MeshPhysicalMaterial({ color: '#c4c8cd', metalness: 0.72, roughness: 0.36 });
  { // sharpener: milled alloy wedge with blade and screw
    const s = new THREE.Group(); s.position.set(ax - 0.0125, FLOOR, sz); extras.add(s); const al = new THREE.MeshPhysicalMaterial({ color: '#a9aeb4', metalness: 0.75, roughness: 0.42 }), sh = new THREE.Shape();
    const pts = [[-0.0128, -0.0062], [0.0128, -0.0078], [0.0128, 0.0078], [-0.0128, 0.0062]]; pts.forEach((p, i) => (i ? sh.lineTo(...p) : sh.moveTo(...p))); sh.closePath(); mesh(slab(sh, 0, 0.0082, 0.0005), al, s);
    for (const g of [-1, 1]) for (let i = 0; i < 6; i++) { const r = mesh(new THREE.BoxGeometry(0.0006, 0.0066, 0.0005), M.metal('#8d9298', 0.3), s, false); r.position.set(-0.006 + i * 0.0017, 0.0041, g * (0.00695 + i * 0.0001)); }
    const bl = mesh(roundedBox(0.0215, 0.0006, 0.0085, 0.0002, 2), satin, s); bl.position.set(0, 0.0086, 0.0012); bl.rotation.y = 0.12;
    const edge = mesh(roundedBox(0.0215, 0.00025, 0.0012, 0.0001, 2), M.metal('#ffffff', 0.05), s, false); edge.position.set(-0.0003, 0.00885, -0.0026); edge.rotation.y = 0.12;
    const hole = mesh(new THREE.CylinderGeometry(0.0036, 0.0036, 0.0002, 32), new THREE.MeshStandardMaterial({ color: '#08090a', roughness: 1 }), s, false); hole.rotation.z = Math.PI / 2; hole.position.set(0.01285, 0.0041, 0);
    const sc = mesh(turn([[0.0083, 0], [0.0083, 0.0021], [0.0098, 0.0021, 0.0005], [0.0100, 0]], { seg: 32 }), gold, s); sc.rotation.z = Math.PI / 2; sc.position.set(0, 0, 0.0012); const slot = mesh(new THREE.BoxGeometry(0.0034, 0.0002, 0.0006), new THREE.MeshStandardMaterial({ color: '#3a2a10', roughness: 0.8 }), s, false); slot.position.set(0, 0.01, 0.0012); slot.rotation.y = 0.7;
  }
  { // two spare ink cartridges beside the sharpener
    for (const k of [-1, 1]) { const c = new THREE.Group(); c.position.set(ax + 0.0165, FLOOR + 0.0036, sz + k * 0.0042); extras.add(c); mesh(turn([[-0.0082, 0], [-0.0082, 0.0032, 0.0006], [0.0052, 0.0032, 0.0008], [0.0062, 0.0016, 0.0003], [0.0082, 0.0014, 0.0004], [0.0082, 0]], { seg: 36 }), k < 0 ? M.ink('#10246e') : M.ink('#7a0f1a'), c); }
  }

  // Embossed plate in the free corner
  { const pz = (sz + 0.0092 + id / 2) / 2 + 0.0006; const p = mesh(roundedBox(0.048, 0.0009, 0.028, 0.0004, 2), gold, group); const ivory = mesh(roundedBox(0.0466, 0.0009, 0.0266, 0.0003, 2), M.lacquer('#efe7d4', 0.25), group, false); ivory.position.set(ax, FOAM_TOP + 0.0005, pz); p.position.set(ax, FOAM_TOP + 0.0003, pz);
    const t = M.print('boxplate', 1024, 600, (g, w, h) => { g.strokeStyle = g.fillStyle = '#fff'; g.lineWidth = 5; g.strokeRect(26, 26, w - 52, h - 52); g.textAlign = 'center'; g.font = '600 116px "Didot","Bodoni 72","Times New Roman",serif'; g.fillText('Kolom Bakso', w / 2, h * 0.42); g.font = '500 62px "Avenir Next","Segoe UI",Arial'; g.fillText('Pencil Box', w / 2, h * 0.62); g.font = '600 38px "Avenir Next","Segoe UI",Arial'; g.letterSpacing = '12px'; g.fillText('CLASS XII · A', w / 2, h * 0.8); }, { color: '#1a2748', rough: 0.4 });
    const l = mesh(new THREE.PlaneGeometry(0.0455, 0.0258), t, group, false); l.rotation.x = -Math.PI / 2; l.position.set(ax, FOAM_TOP + 0.00098, pz); l.renderOrder = 4; }

  // Lid, hinged along the back edge
  const lid = new THREE.Group(); lid.name = 'pen_box_lid'; lid.position.set(0, BASE_H + 0.0002, -D / 2); group.add(lid); const inLid = new THREE.Group(); inLid.position.z = D / 2; lid.add(inLid);
  mesh(slab(ringPlan(W, D, R, WALL), 0, LID_H - 0.0004, 0.0005), navy, inLid); mesh(slab(plan(W, D, R), LID_H - 0.0030, LID_H, 0.0014, 6), navy, inLid);
  mesh(slab(ringPlan(W + 0.0012, D + 0.0012, R + 0.0006, 0.0011), 0.0012, 0.0028, 0.0004), gold, inLid);
  mesh(slab(plan(iw, id, R - WALL), LID_H - 0.0040, LID_H - 0.0028, 0.0002, 1), red, inLid, false);
  const foil = M.print('lidfoil', 2048, Math.round(2048 * (D - 0.01) / (W - 0.01)), (g, w, h) => { g.strokeStyle = '#fff'; g.lineWidth = 5; g.beginPath(); g.roundRect(20, 20, w - 40, h - 40, 34); g.stroke(); g.lineWidth = 2; g.beginPath(); g.roundRect(38, 38, w - 76, h - 76, 24); g.stroke(); crest(g, w / 2, h * 0.41, h / 290); }, { color: '#efc676', metal: true });
  const top = mesh(new THREE.PlaneGeometry(W - 0.01, D - 0.01), foil, inLid, false); top.rotation.x = -Math.PI / 2; top.position.y = LID_H + 0.00006; top.renderOrder = 4;
  { // lid lining: 15 cm steel scale under two elastic straps, gold crest above it
    const y = LID_H - 0.0040, sc = new THREE.Group(); sc.position.set(0, y - 0.0005, -0.020); inLid.add(sc); mesh(roundedBox(0.1585, 0.0008, 0.0245, 0.0003, 2), M.brushed('#c9ced3', 0.3), sc);
    const marks = M.print('scale', 4096, 616, (g, w, h) => { g.fillStyle = '#fff'; const px = w / 158.5, o = 4.25 * px; for (let i = 0; i <= 150; i++) { const l = i % 10 === 0 ? 0.36 : i % 5 === 0 ? 0.27 : 0.18; g.fillRect(o + i * px - 2, 0, 4, h * l); } g.font = '600 92px "Avenir Next","Segoe UI",Arial'; g.textAlign = 'center'; for (let i = 0; i <= 15; i++) g.fillText(i, o + i * 10 * px + (i === 0 ? 14 : 0), h * 0.56); g.font = '600 62px "Avenir Next","Segoe UI",Arial'; g.letterSpacing = '14px'; g.fillText('SEEDHA SCALE   15 cm   STAINLESS STEEL', w / 2, h * 0.86); }, { color: '#15181c', rough: 0.6 });
    const f = mesh(new THREE.PlaneGeometry(0.1585, 0.0238), marks, sc, false); f.rotation.x = Math.PI / 2; f.position.y = -0.00046; f.renderOrder = 4;
    for (const x of [-0.052, 0.052]) { const s = mesh(roundedBox(0.0085, 0.0007, 0.0300, 0.0003, 2), M.matte('#16181d', 0.85), sc, false); s.position.set(x, -0.0009, 0); for (const k of [-1, 1]) { const r = mesh(turn([[0, 0], [0, 0.0014, 0.0003], [0.0005, 0.0014, 0.0003], [0.0006, 0]], { seg: 24 }), gold, sc, false); r.rotation.z = -Math.PI / 2; r.position.set(x, -0.00115, k * 0.0137); } }
    const cr = mesh(new THREE.PlaneGeometry(0.150, 0.050), M.print('lidin', 1536, 512, (g, w, h) => { crest(g, w / 2, h * 0.36, 1.7, false); g.fillStyle = '#fff'; g.textAlign = 'center'; g.font = 'italic 500 58px "Didot","Bodoni 72","Times New Roman",serif'; g.fillText('The last bench remembers.', w / 2, h * 0.78 + 26); }, { color: '#e9bd6c', metal: true }), inLid, false); cr.rotation.x = Math.PI / 2; cr.position.set(0, y - 0.00006, 0.024); cr.renderOrder = 4;
  }
  // hinges and clasp
  for (const x of [-W * 0.3, W * 0.3]) for (let i = -1; i <= 1; i++) { const h = mesh(turn([[-0.0036, 0], [-0.0036, 0.0015, 0.0003], [0.0036, 0.0015, 0.0003], [0.0036, 0]], { seg: 24 }), gold); h.position.set(x + i * 0.0076, BASE_H + 0.0002, -D / 2 - 0.0012); }
  { const c = mesh(roundedBox(0.018, 0.0090, 0.0016, 0.0007), gold, inLid); c.position.set(0, 0.0005, D / 2 + 0.0013); const k = mesh(turn([[0, 0], [0, 0.0019, 0.0004], [0.0008, 0.0016, 0.0004], [0.001, 0]], { seg: 28 }), M.brushed('#d8a552', 0.3), inLid); k.rotation.y = -Math.PI / 2; k.position.set(0, -0.0012, D / 2 + 0.0021); }

  let shown = [];
  const api = {
    group, slots, lid, size: { x: W, y: BASE_H + LID_H, z: D }, openAngle: 1.90, cells,
    /** t 0 closed .. 1 open. Eased, with a small settle at the end. */
    open(t) { const k = Math.min(1, Math.max(0, t)), e = k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; lid.rotation.x = -api.openAngle * (e + 0.018 * Math.sin(k * Math.PI * 5) * k * (1 - k) * 4); },
    /** Shows these pens, each in its own cradle. Unknown or missing ids leave their cradle empty. */
    setPens(ids = PENS.map(p => p.id)) { for (const s of slots) { s.clear(); if (ids.includes(s.userData.penId)) s.add(createPen(s.userData.penId)); } shown = ids.filter(i => PEN_BY_ID[i]); return shown; },
    slotOf: id => slots.find(s => s.userData.penId === id), get pens() { return shown; },
  };
  api.setPens(); api.open(0); return api;
}
