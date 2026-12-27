// Geometry helpers: turned (lathe) parts with true bevels and exact normals, swept strips for clips, curved print decals.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

/** Set while building distant pens: fewer segments everywhere. */
export const DETAIL = { low: false };

const geo = (pos, nor, uv, idx) => {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); return g;
};

/** Rounds the corners of a polyline [[x, r, bevel?], ...] and returns samples {x, r, nx, nr, s}. */
export function profile(points, arc = 6) {
  const n = points.length, P = points.map(([x, r, b = 0.0002]) => ({ x, r, b })), out = [];
  const seg = i => { const a = P[i], b = P[i + 1], dx = b.x - a.x, dr = b.r - a.r, l = Math.hypot(dx, dr) || 1e-9; return { dx: dx / l, dr: dr / l, l }; };
  const push = (x, r, dx, dr) => { const l = Math.hypot(dx, dr) || 1; out.push({ x, r: Math.max(0, r), nx: -dr / l, nr: dx / l }); };
  for (let i = 0; i < n; i++) {
    const A = i ? seg(i - 1) : null, B = i < n - 1 ? seg(i) : null, p = P[i];
    if (!A) { push(p.x, p.r, B.dx, B.dr); continue; } if (!B) { push(p.x, p.r, A.dx, A.dr); continue; }
    const t = Math.min(p.b, A.l * 0.48, B.l * 0.48);
    if (t < 1e-7) { push(p.x, p.r, A.dx, A.dr); push(p.x, p.r, B.dx, B.dr); continue; }
    const x0 = p.x - A.dx * t, r0 = p.r - A.dr * t, x1 = p.x + B.dx * t, r1 = p.r + B.dr * t;
    for (let k = 0; k <= arc; k++) {
      const u = k / arc, v = 1 - u;
      push(v * v * x0 + 2 * u * v * p.x + u * u * x1, v * v * r0 + 2 * u * v * p.r + u * u * r1, A.dx * v + B.dx * u, A.dr * v + B.dr * u);
    }
  }
  let s = 0; out.forEach((o, i) => { if (i) s += Math.hypot(o.x - out[i - 1].x, o.r - out[i - 1].r); o.s = s; });
  return out;
}

/**
 * Turned part around the X axis. theta 0 is +Y, theta 90 deg is +Z. `shape(theta)` optionally returns a radius multiplier (hex barrels, facets).
 * uv: u once around, v in centimetres along the profile.
 */
export function turn(points, { seg = 64, shape = null, arc = 6 } = {}) {
  if (DETAIL.low) { seg = shape ? 36 : 20; arc = 1; }
  const S = profile(points, arc), pos = [], nor = [], uv = [], idx = [], W = seg + 1;
  const k = [], cn = [];
  for (let j = 0; j <= seg; j++) {
    const t = j / seg * Math.PI * 2, f = shape ? shape(t) : 1; k.push(f);
    if (shape) { const e = 1e-3, a = shape(t - e), b = shape(t + e), d = (b - a) / (2 * e), y = f * Math.cos(t) + d * Math.sin(t), z = f * Math.sin(t) - d * Math.cos(t), l = Math.hypot(y, z); cn.push([y / l, z / l]); } else cn.push([Math.cos(t), Math.sin(t)]);
  }
  for (const p of S) for (let j = 0; j <= seg; j++) {
    const t = j / seg * Math.PI * 2, r = p.r * k[j]; pos.push(p.x, r * Math.cos(t), r * Math.sin(t)); nor.push(p.nx, p.nr * cn[j][0], p.nr * cn[j][1]); uv.push(j / seg, p.s * 100);
  }
  for (let i = 0; i < S.length - 1; i++) { if (S[i + 1].s - S[i].s < 1e-9) continue; for (let j = 0; j < seg; j++) { const a = i * W + j, b = a + W; idx.push(a, a + 1, b, a + 1, b + 1, b); } }
  return geo(pos, nor, uv, idx);
}

/** Rounded polygon cross-section, circumscribed so that the corners sit at radius 1. */
export const polygon = (sides, round = 0.35) => { const p = 2 + 30 * (1 - round); return t => { let s = 0; for (let i = 0; i < sides; i++) { const c = Math.cos(t - (i + 0.5) * 2 * Math.PI / sides); if (c > 0) s += Math.pow(c / Math.cos(Math.PI / sides), p); } return Math.min(1.0, 0.985 * Math.pow(s, -1 / p)); }; };

/** Swept strip with a soft rectangular section. path: [{x, y, w, h}], swept in the XY plane, width along Z. */
export function strip(path, { n = 40, sq = 0.45, cs = 20, caps = true } = {}) {
  if (DETAIL.low) { n = Math.min(n, 14); cs = 8; }
  const c = new THREE.CatmullRomCurve3(path.map(p => new THREE.Vector3(p.x, p.y, 0)), false, 'centripetal'), P = [];
  const at = (k, t) => { const f = t * (path.length - 1), i = Math.min(path.length - 2, Math.floor(f)), u = f - i; return path[i][k] * (1 - u) + path[i + 1][k] * u; };
  const ts = []; if (caps) for (let i = 0; i < 6; i++) ts.push([0, i / 6]); for (let i = 0; i <= n; i++) ts.push([i / n, 1]); if (caps) for (let i = 5; i >= 0; i--) ts.push([1, i / 6]);
  const pos = [], uv = [], idx = [];
  ts.forEach(([t, k], row) => {
    const q = c.getPoint(t), d = c.getTangent(t), e = Math.sqrt(1 - (1 - k) * (1 - k)), w = at('w', t) / 2, h = at('h', t) / 2, off = k < 1 ? (t === 0 ? -1 : 1) * (0.0004 - k * 0.0004 - 0.0004) * -1 : 0;
    const ext = k < 1 ? (1 - k) * Math.min(w, 0.0009) * (t === 0 ? -1 : 1) : 0;
    for (let j = 0; j <= cs; j++) {
      const a = j / cs * Math.PI * 2, ca = Math.cos(a), sa = Math.sin(a), z = Math.sign(ca) * Math.pow(Math.abs(ca), sq) * w * (0.35 + 0.65 * (k < 1 ? e : 1)) * (k === 0 ? 0 : 1), v = Math.sign(sa) * Math.pow(Math.abs(sa), sq) * h * (k < 1 ? e : 1);
      pos.push(q.x - d.y * v + d.x * ext, q.y + d.x * v + d.y * ext, z); uv.push(j / cs, row * 0.1);
    }
  });
  const W = cs + 1; for (let i = 0; i < ts.length - 1; i++) for (let j = 0; j < cs; j++) { const a = i * W + j, b = a + W; idx.push(a, b, a + 1, a + 1, b, b + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
  const N = g.attributes.normal; for (let i = 0; i < ts.length; i++) { const a = i * W, b = a + cs, x = N.getX(a) + N.getX(b), y = N.getY(a) + N.getY(b), z = N.getZ(a) + N.getZ(b), l = Math.hypot(x, y, z) || 1; N.setXYZ(a, x / l, y / l, z / l); N.setXYZ(b, x / l, y / l, z / l); }
  return g;
}

/** Print on a barrel: a curved patch of radius r between x0 and x1, centred on theta, `arc` radians tall. Reads left to right along +X when facing +Z. */
export function patch(x0, x1, r, theta, arc, { flip = false, r1 = r, nx = 8, na = 24, shape = null } = {}) {
  const pos = [], nor = [], uv = [], idx = [];
  for (let i = 0; i <= nx; i++) for (let j = 0; j <= na; j++) {
    const u = i / nx, v = j / na, t = theta + (v - 0.5) * arc, x = x0 + (x1 - x0) * u, k = (r + (r1 - r) * u) * (shape ? shape(t) : 1), sl = (r - r1) / (x1 - x0);
    pos.push(x, k * Math.cos(t), k * Math.sin(t)); nor.push(sl, Math.cos(t), Math.sin(t)); const top = theta > 0 ? 1 - v : v; uv.push(flip ? 1 - u : u, top);
  }
  for (let i = 0; i < nx; i++) for (let j = 0; j < na; j++) { const a = i * (na + 1) + j, b = a + na + 1; idx.push(a, a + 1, b, a + 1, b + 1, b); }
  return geo(pos, nor, uv, idx);
}

export function sphere(x, y, z, r, seg = 24) { if (DETAIL.low) seg = 10; const g = new THREE.SphereGeometry(r, seg, seg >> 1); g.translate(x, y, z); return g; }

/** Box with rounded edges as one smooth indexed mesh. */
export function roundedBox(w, h, d, r, s = 4) {
  const g = new THREE.BoxGeometry(1, 1, 1, 2 * s + 2, 2 * s + 2, 2 * s + 2), P = g.attributes.position, N = g.attributes.normal, H = [w / 2, h / 2, d / 2], m = s + 1;
  for (let i = 0; i < P.count; i++) {
    const v = [P.getX(i), P.getY(i), P.getZ(i)].map((c, a) => { const k = Math.round((c + 0.5) * 2 * m) - m, q = Math.abs(k) / m, sg = Math.sign(k), f = m > 1 ? (Math.abs(k) - 1) / (m - 1) : 1; return k === 0 ? [0, 0] : [sg * (H[a] - r), sg * Math.max(0, f)]; });
    const ang = v.map(([, f]) => Math.sign(f) * Math.tan(Math.abs(f) * Math.PI / 4)), l = Math.hypot(...ang) || 1, n = ang.map(c => c / l);
    P.setXYZ(i, ...v.map(([b], a) => b + n[a] * r)); N.setXYZ(i, ...n);
  }
  return g;
}

/** Collects parts and merges them to one mesh per material. */
export class Kit {
  constructor() { this.parts = new Map(); }
  add(mat, ...geos) { if (!this.parts.has(mat)) this.parts.set(mat, []); for (const g of geos.flat()) this.parts.get(mat).push(g); return this; }
  build(group, shiftX = 0) {
    for (const [mat, list] of this.parts) {
      for (const g of list) for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(k)) g.deleteAttribute(k);
      const g = list.length > 1 ? mergeGeometries(list) : list[0]; if (shiftX) g.translate(shiftX, 0, 0); g.computeBoundingSphere(); g.computeBoundingBox();
      const add = (m, order) => { const me = new THREE.Mesh(g, m); me.castShadow = !m.userData.decal; me.receiveShadow = !m.userData.inner && (!m.transparent || !!m.userData.decal); me.renderOrder = order; group.add(me); };
      if (mat.userData.back) { add(mat.userData.back, 1); add(mat, 3); } else add(mat, mat.userData.decal ? 4 : 0);
    }
    return group;
  }
}
