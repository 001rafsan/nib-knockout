// Anatomical arm solver. A hand reaches a point with its fingertip while every joint stays inside human limits.
//   const arm = new ArmReach(character);            // once; hooks character.mixer so nothing accumulates on still clips
//   arm.set('r', 'goal', { point, dir, w: 1, speed: 9, pose: 'flick' });   // or arm.set('r', { point, ... }); arm.set('r', null) lets go
//   arm.cock = 0..1;  arm.release('r');             // index loads behind the thumb, then snaps out and meets `point`
//   arm.grip('r', { hold: .5 })                     // thumb and index take the glasses at the temple; arm.nudge 0..1 moves them
//   arm.update(dt)                                  // every frame, after the mixer and after look-at
// How it works: positions are solved in the body's own space (+Z ahead, +Y up, his right is -X). The elbow swings around the shoulder-wrist line and is
// chosen by cost (low, outside, clear of desk and chest). The hand is never aimed directly: it is built from forearm roll, wrist flexion and wrist deviation,
// each clamped, so an impossible wrist cannot be expressed at all. What a flick direction asks beyond that is ignored.
import * as THREE from 'three';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion(), D = Math.PI / 180;
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), lerp = (a, b, t) => a + (b - a) * t, ss = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }, wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
const perp = (v, n) => v.addScaledVector(n, -v.dot(n)).normalize(), rot = (v, ax, a) => v.applyAxisAngle(ax, a), cross = (a, b) => a.clone().cross(b);
const signed = (a, b, ax) => Math.atan2(cross(a, b).dot(ax), a.dot(b));
const basis = (x, y) => { const z = cross(x, y).normalize(); return new THREE.Matrix4().makeBasis(x, y, z); }; // x, y orthonormal
const frameQ = (wx, wy, lx, ly) => Q().setFromRotationMatrix(basis(wx, wy).multiply(basis(lx, ly).transpose())); // rotation taking local axes lx, ly to world axes wx, wy
/** Hard limits, radians. flex + is towards the palm, dev + is towards the thumb, pron 0 is thumb up and + is palm down. */
export const LIMITS = { flex: 60 * D, ext: 50 * D, radial: 20 * D, ulnar: 30 * D, twist: 8 * D, pron: 80 * D };
const COMFORT = { flex: 35 * D, ext: 38 * D, radial: 14 * D, ulnar: 24 * D };
const FINGERS = ['thumb', 'index', 'middle', 'ring', 'pinky'], SIDES = ['r', 'l'];
const POSES = { open: ['pen_flick', .02], cocked: ['pen_flick', .55], strike: ['pen_flick', .667], follow: ['pen_flick', .74], grip: ['adjust_glasses', .9] }; // finger shapes come from the authored clips
class Spring { constructor(x = 0) { this.x = x; this.v = 0; } snap(x) { this.x = x; this.v = 0; } to(g, w, dt) { const n = Math.max(1, Math.ceil(dt * w / .6)), h = dt / n; for (let i = 0; i < n; i++) { const e = Math.exp(-w * h), d = this.x - g, t = (this.v + w * d) * h; this.v = (this.v - w * t) * e; this.x = g + (d + t) * e; } return this.x; } } // critically damped, exact step

export class ArmReach {
  constructor(character) {
    this.c = character; this.B = character.bones; this.cock = 0; this.nudge = 0; this.desk = { x: 0, z: 1.6, hx: .65, hz: .275, y: .75 }; this.assist = [new Spring(), new Spring(), new Spring()]; this.S = {};
    this._calibrate(); this._hook(); for (const s of SIDES) this.S[s] = { w: new Spring(), to: 0, speed: 9, pose: 'flick', T: [new Spring(), new Spring(), new Spring()], dir: V(0, 0, 1), dirS: [new Spring(), new Spring()], g: ['phi', 'yaw', 'pitch', 'roll', 'dphi', 'ap', 'af', 'ad', 'at'].reduce((o, k) => (o[k] = new Spring(), o), {}), cock: new Spring(), rel: -1, on: false };
  }
  // the mixer only writes values that changed, so give it back its own pose before each step
  _hook() {
    const m = this.c.mixer, up = m.update.bind(m), names = ['pelvis', 'thigh_l', 'thigh_r', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'head', ...SIDES.flatMap(s => ['clavicle_', 'upperarm_', 'lowerarm_', 'hand_', ...FINGERS.flatMap(f => [1, 2, 3].map(i => `${f}_0${i}_`))].map(b => b + s))].filter(n => this.B[n]);
    const mem = this._mem = names.map(n => [this.B[n], this.B[n].quaternion.clone()]); m.update = dt => { for (const [b, q] of mem) b.quaternion.copy(q); const r = up(dt); for (const [b, q] of mem) q.copy(b.quaternion); return r; };
  }
  _calibrate() {
    const g = this.c.rest, r = {}; g.updateMatrixWorld(true); const inv = new THREE.Matrix4().copy(g.matrixWorld).invert(), m = new THREE.Matrix4(); g.traverse(o => { if (o.isBone) { m.multiplyMatrices(inv, o.matrixWorld); const p = V(), q = Q(), s = V(); m.decompose(p, q, s); r[o.name] = { p, q, o }; } }); this.R = r; this.K = {};
    const cl = n => { const c = this.c.anims.get(n); return c && Object.fromEntries(c.tracks.filter(t => t.name.endsWith('.quaternion')).map(t => [t.name.split('.')[0], t.createInterpolant(new Float32Array(4))])); }, cache = {};
    for (const s of SIDES) {
      const P = n => r[n + '_' + s].p, qi = n => r[n + '_' + s].q.clone().invert(), a = P('upperarm'), b = P('lowerarm'), c = P('hand'), u = b.clone().sub(a).normalize(), v = c.clone().sub(b).normalize(), h = cross(u, v).normalize();
      const F = P('middle_01').clone().sub(c).normalize(), R = perp(P('index_01').clone().sub(P('pinky_01')), F), Rf = perp(R.clone(), v), k = this.K[s] = { s, sg: s === 'r' ? -1 : 1, l1: a.distanceTo(b), l2: b.distanceTo(c) };
      k.L = k.l1 + k.l2; k.uL = u.clone().applyQuaternion(qi('upperarm')); k.hL = h.clone().applyQuaternion(qi('upperarm')); k.vL = v.clone().applyQuaternion(qi('lowerarm')); k.RfL = Rf.applyQuaternion(qi('lowerarm')); k.FL = F.applyQuaternion(qi('hand')); k.RL = R.applyQuaternion(qi('hand')); k.fing = {};
      for (const f of FINGERS) for (const i of [1, 2, 3]) { const n = `${f}_0${i}_${s}`, o = r[n]?.o; if (o) k.fing[n] = { pos: o.position.clone(), rest: o.quaternion.clone(), parent: i === 1 ? null : `${f}_0${i - 1}_${s}` }; }
      k.pose = {}; for (const [n, [c2, t]] of Object.entries(POSES)) { const it = cache[c2] ??= cl(c2); k.pose[n] = Object.fromEntries(Object.keys(k.fing).map(b2 => { const src = b2.slice(0, -2) + '_r', i = it?.[src]; if (!i) return [b2, k.fing[b2].rest.clone()]; const q = Q().fromArray(i.evaluate(t)); return [b2, q]; })); }
      if (s === 'l') for (const n in k.pose) { const it = cache.pen_flick; for (const b2 in k.pose[n]) if (it?.[b2]) k.pose[n][b2] = Q().fromArray(it[b2].evaluate(.55)); } // the left hand only rests
      this._cloud(k);
      k.tip = { strike: this._tip(k, 'index', k.pose.strike), open: this._tip(k, 'index', k.pose.open), gi: this._tip(k, 'index', k.pose.grip), gt: this._tip(k, 'thumb', k.pose.grip) };
    }
    const w = r.upperarm_l.p.x - r.upperarm_r.p.x; this.chest = { rx: w * .40, rz: w * .33 };
  }
  /** a few skin points per hand bone, in bone space, to know what the hand really occupies */
  _cloud(k) {
    const mesh = (this.c.meshes.body ?? []).find(m => m.isSkinnedMesh), out = {}; k.cloud = out; k.len = {}; if (!mesh) return;
    const sk = mesh.skeleton, G = mesh.geometry, P = G.attributes.position, SI = G.attributes.skinIndex, SW = G.attributes.skinWeight, want = new Map(); sk.bones.forEach((b, i) => { if (b.name === 'hand_' + k.s || k.fing[b.name]) want.set(i, b.name); }); const p = V(), all = {};
    for (let i = 0; i < P.count; i++) { let bi = 0, bw = -1; for (let j = 0; j < 4; j++) { const w = SW.getComponent(i, j); if (w > bw) { bw = w; bi = SI.getComponent(i, j); } } const n = want.get(bi); if (!n || bw < .5) continue; p.fromBufferAttribute(P, i).applyMatrix4(mesh.bindMatrix).applyMatrix4(sk.boneInverses[bi]); (all[n] ??= []).push(p.clone()); }
    const dirs = []; for (let i = 0; i < 26; i++) { const y = 1 - 2 * (i + .5) / 26, a = i * 2.39996, q = Math.sqrt(1 - y * y); dirs.push(V(q * Math.cos(a), y, q * Math.sin(a))); }
    for (const n in all) { const set = new Set(); for (const d of dirs) { let best = -1e9, bi = null; for (const v of all[n]) { const x = v.dot(d); if (x > best) { best = x; bi = v; } } set.add(bi); } out[n] = [...set]; }
    const scale = new THREE.Vector3(); this.B['hand_' + k.s].getWorldScale(scale); // clouds are in bone units, the same as bone.position
  }
  /** finger joints in hand space for a set of local rotations */
  _fk(k, q) { const o = {}; for (const n in k.fing) { const f = k.fing[n], par = f.parent ? o[f.parent] : null; o[n] = par ? { p: f.pos.clone().applyQuaternion(par.q).add(par.p), q: par.q.clone().multiply(q[n]) } : { p: f.pos.clone(), q: q[n].clone() }; } return o; }
  _tip(k, f, q) { const j = this._fk(k, q)[`${f}_03_${k.s}`], c = k.cloud[`${f}_03_${k.s}`]; if (!j) return V(0, .17, 0); if (!c) return j.p; let y = -1e9; const ax = V(0, 1, 0); for (const p of c) y = Math.max(y, p.dot(ax)); return ax.multiplyScalar(y - .004).applyQuaternion(j.q).add(j.p); }

  /* ---------- control ---------- */
  set(side, kind, o) {
    if (kind && typeof kind === 'object') { o = kind; kind = 'goal'; } const S = this.S[side]; if (!S) return; if (!kind || !o) { S.to = 0; if (o?.speed) S.speed = o.speed; return; }
    S.to = o.w ?? 1; S.speed = o.speed ?? 9; S.pose = o.pose ?? 'flick'; S.point = (S.point ?? V()).copy(o.point); if (o.dir) S.dir = V(o.dir.x, 0, o.dir.z).normalize(); S.gripT = null;
  }
  /** let the loaded finger go: it meets `point` about 45 ms later */
  release(side = 'r') { this.S[side].rel = 0; this.cock = 0; }
  /** Take the glasses at the temple with thumb and index, push them up a little, leave. Resolves when the hand has let go. Read `nudge` 0..1 meanwhile. */
  grip(side = 'r', { hold = .5 } = {}) {
    const S = this.S[side], k = this.K[side], t = this._temple(k); if (!S || !t) return Promise.resolve(false); S.gr?.res(false); Object.assign(S, { to: 0, pose: 'grip', on: false, rel: -1 }); S.w.snap(0);
    return new Promise(res => { S.gr = { t: 0, up: .75, hold, down: .7, temple: t, sol: null, res }; });
  }
  /** the right (or left) temple of the visible glasses, in head space */
  _temple(k) {
    const list = Object.entries(this.c.meshes).filter(([n, a]) => n.startsWith('glasses_') && a[0].visible).flatMap(([, a]) => a); if (!list.length) return null; const h = this.B.head, qi = this.R.head.q.clone().invert(), X = V(1, 0, 0).applyQuaternion(qi), Y = V(0, 1, 0).applyQuaternion(qi), Z = V(0, 0, 1).applyQuaternion(qi), pts = [], p = V(); this.c.root.updateMatrixWorld(true); const hi = new THREE.Matrix4().copy(h.matrixWorld).invert();
    for (const m of list) { const P = m.geometry.attributes.position, sk = m.isSkinnedMesh && m.skeleton.bones.indexOf(h); for (let i = 0; i < P.count; i++) { p.fromBufferAttribute(P, i); if (m.isSkinnedMesh && sk >= 0) p.applyMatrix4(m.bindMatrix).applyMatrix4(m.skeleton.boneInverses[sk]); else p.applyMatrix4(m.matrixWorld).applyMatrix4(hi); pts.push(V(p.dot(X), p.dot(Y), p.dot(Z))); } }
    let zf = -9, ex = 0; for (const q of pts) { zf = Math.max(zf, q.z); ex = Math.max(ex, q.x * k.sg); } const near = pts.filter(q => q.x * k.sg > ex - .010 && q.z < zf - .016 && q.z > zf - .040), l = near.length ? near : pts.filter(q => q.x * k.sg > ex - .010), y = l.reduce((a, q) => a + q.y, 0) / l.length, half = Math.max(...l.map(q => Math.abs(q.y - y)));
    return { X, Y, Z, at: V(ex * k.sg, y, zf - .026), zf, ex, half: Math.min(half, .008) };
  }
  _gripSolve(k, g, base, t, hq, hp) { // heading of the hand that meets the temple from the side, clear of lens and face
    const M = k.tip.gi.clone().add(k.tip.gt).multiplyScalar(.5), E = k.tip.gi.clone().sub(k.tip.gt).normalize(), T = this._inHead(t, t.at, hq, hp), up = t.Y.clone().applyQuaternion(hq), fk = this._fk(k, k.pose.grip), cl = []; for (const n in k.cloud) { const j = fk[n]; for (const c of k.cloud[n]) cl.push(j ? c.clone().applyQuaternion(j.q).add(j.p) : c); }
    const ax = [t.X, t.Y, t.Z].map(a => a.clone().applyQuaternion(hq)), over = (x, lo, hi) => Math.max(0, lo - x, x - hi), cost = x => {
      const h = this._pose(k, x[0], x[1], x[2]), W = T.clone().sub(M.clone().applyQuaternion(h.q)), sh = this._blade(k, base, W).p, el = this._elbow(k, sh, W, x[3]), a = this._fit(k, el, h.F, h.R); let lens = 0, face = 0; const d = V();
      for (const c of cl) { d.copy(c).applyQuaternion(h.q).add(W).sub(hp); const X = d.dot(ax[0]) * k.sg, Y = d.dot(ax[1]), Z = d.dot(ax[2]); if (Z > t.zf - .012 && Math.abs(Y - t.at.y) < .045) lens = Math.max(lens, t.ex - .006 - X); const f = Math.hypot(X / (t.ex + .002), (Y - t.at.y + .02) / .13, (Z - t.zf + .10) / .105); if (Math.abs(Z - t.at.z) > .012 || Math.abs(Y - t.at.y) > .02) face = Math.max(face, (1 - f) * .08); }
      return (1 - E.clone().applyQuaternion(h.q).dot(up)) * .9 + lens * lens * 900 + Math.max(0, lens) * 6 + face * face * 1500 + a.f * a.f * .15 + a.d * a.d * .4 + (a.p - 20 * D) ** 2 * .04 + (over(a.f, -COMFORT.ext, 48 * D) ** 2 + over(a.d, -COMFORT.ulnar, COMFORT.radial) ** 2 + over(a.p, -60 * D, 74 * D) ** 2) * 14 + x[3] * x[3] * .10 + Math.max(0, el.E.y - sh.y + .12) ** 2 * 12 + Math.max(0, k.L * .3 - sh.distanceTo(W)) ** 2 * 200;
    };
    let best = null; const c0 = -k.sg; for (const yw of [.5, 1.1, 1.7, 2.3]) for (const pt of [-.3, -.9]) for (const rl of [0, .9, -.7]) for (const ph of [0, .6]) { let x = [c0 * yw, pt, rl, ph * -k.sg], c = cost(x); for (let st = .3; st > .02; st *= .5) for (let r = 0; r < 2; r++) for (let i = 0; i < 4; i++) for (const s of [st, -st]) { const y = [...x]; y[i] = clamp(y[i] + s, [-4, -1.5, -2, -1.6][i], [4, .7, 2.4, 1.6][i]); const e = cost(y); if (e < c) { c = e; x = y; break; } } if (!best || c < best.c) best = { c, x }; }
    const h = this._pose(k, best.x[0], best.x[1], best.x[2]); return { q: hq.clone().invert().multiply(h.q), phi: best.x[3], cost: best.c, M };
  }
  _inHead(t, v, hq, hp) { return t.X.clone().multiplyScalar(v.x).addScaledVector(t.Y, v.y).addScaledVector(t.Z, v.z).applyQuaternion(hq).add(hp); }
  _gripPlan(k, g, S, A, dt) {
    const G = S.gr, t = G.temple, t1 = G.up, t2 = t1 + .12, t3 = t2 + .28, t4 = t3 + G.hold, t5 = t4 + G.down; G.t += dt; const T = G.t, w = T < t1 ? ss(0, t1, T) : T < t4 ? 1 : 1 - ss(t4, t5, T); this.nudge = T < t2 ? 0 : T < t3 ? ss(t2, t3, T) : 1; if (T >= t5) { S.gr = null; S.w.snap(0); G.res(true); return null; } S.w.snap(Math.max(.003, w));
    const hq = Q(), hp = V(); new THREE.Matrix4().multiplyMatrices(this.inv, this.B.head.matrixWorld).decompose(hp, hq, V()); const base = this._carry(g, A); G.sol ??= this._gripSolve(k, g, base, t, hq, hp);
    const n = this.nudge, at = t.at.clone().add(V(0, .004 * n, -.003 * n)), P = this._inHead(t, at, hq, hp), shut = T < t1 ? ss(t1 - .16, t2 - .02, T) : T < t4 ? 1 : 1 - ss(t4, t4 + .14, T), fing = {}, wf = ss(.05, .6, w); for (const b in k.fing) fing[b] = this.B[b].quaternion.clone().slerp(k.pose.grip[b].clone().slerp(k.pose.open[b], (1 - shut) * .35), wf);
    const HQ = hq.clone().multiply(G.sol.q), F = k.FL.clone().applyQuaternion(HQ), R = k.RL.clone().applyQuaternion(HQ), Wg = P.clone().sub(G.sol.M.clone().applyQuaternion(HQ)), an = this._angles(k, g), x0 = g.c.clone().sub(g.a).normalize(), ph0 = signed(this._pole(k, x0), perp(g.b.clone().sub(g.a), x0), x0), phi = ph0 + wrap(G.sol.phi - ph0) * w;
    const aG = this._clampA(this._fit(k, this._elbow(k, this._blade(k, base, Wg).p, Wg, G.sol.phi), F, R, 20 * D)), a = {}; for (const q of ['p', 'f', 'd', 't']) a[q] = lerp(an[q], q === 'p' ? an.p + wrap(aG.p - an.p) : aG[q], w); const lim = this._clampA(a), fr = 1 - ss(0, .3, w); for (const q in lim) lim[q] = lerp(lim[q], a[q], fr);
    const bump = Math.sin(Math.PI * w), W = g.c.clone().lerp(Wg, w).add(V(k.sg * .05 * bump, 0, .13 * bump)); let sh, el, b; const pose = () => { sh = this._blade(k, base, W); el = this._elbow(k, sh.p, W, phi); b = this._build(k, el.v, el.h, lim); }; pose();
    for (let i = 0; i < 3 && w > .5; i++) { const d = P.clone().sub(G.sol.M.clone().applyQuaternion(b.q).add(el.W)); W.addScaledVector(d, ss(.5, 1, w) * (1 - bump)); pose(); } G.miss = P.distanceTo(G.sol.M.clone().applyQuaternion(b.q).add(el.W)); return { el, b, cq: sh.cq, fing };
  }
  get contactDelay() { return .045; }
  busy(side = 'r') { return this.S[side].w.x > .01 || this.S[side].to > 0; }

  /* ---------- per frame ---------- */
  _read(s) { const g = {}, m = new THREE.Matrix4(); for (const [k, n] of [['a', 'upperarm_'], ['b', 'lowerarm_'], ['c', 'hand_'], ['cl', 'clavicle_']]) { const b = this.B[n + s]; m.multiplyMatrices(this.inv, b.matrixWorld); const p = V(), q = Q(), sc = V(); m.decompose(p, q, sc); g[k] = p; g['q' + k] = q; } return g; }
  _setWorld(bone, q) { const p = Q(), s = V(), m = new THREE.Matrix4().multiplyMatrices(this.inv, bone.parent.matrixWorld); m.decompose(V(), p, s); bone.quaternion.copy(p.invert().multiply(q)).normalize(); bone.updateWorldMatrix(false, true); }
  /** joint angles of an arm as it is posed now */
  _angles(k, g) {
    const v = g.c.clone().sub(g.b).normalize(), h = perp(k.hL.clone().applyQuaternion(g.qa), v), R0 = cross(h, v), Rf = perp(k.RfL.clone().applyQuaternion(g.qb), v), p = k.sg * signed(R0, Rf, v), F = k.FL.clone().applyQuaternion(g.qc), R = k.RL.clone().applyQuaternion(g.qc); return { p, ...this._wrist(k, v, Rf, F, R) };
  }
  _wrist(k, v, Rf, F, R) { const N = k.s === 'r' ? cross(Rf, v) : cross(v, Rf), d = Math.asin(clamp(F.dot(Rf), -1, 1)), f = Math.atan2(F.dot(N), F.dot(v)), R1 = Rf.clone().applyQuaternion(Q().setFromUnitVectors(v, F)); return { d, f, t: k.sg * signed(perp(R1, F), R, F) }; }
  /** forearm and hand axes from joint angles */
  _build(k, v, h, a) {
    const R0 = cross(perp(h.clone(), v), v), Rf = rot(R0, v, k.sg * a.p), N = k.s === 'r' ? cross(Rf, v) : cross(v, Rf), F = Rf.clone().multiplyScalar(Math.sin(a.d)).addScaledVector(v, Math.cos(a.d) * Math.cos(a.f)).addScaledVector(N, Math.cos(a.d) * Math.sin(a.f)).normalize();
    const R = perp(rot(Rf.clone().applyQuaternion(Q().setFromUnitVectors(v, F)), F, k.sg * a.t), F); return { Rf, F, R, q: frameQ(R, F, k.RL, k.FL) };
  }
  _pole(k, x) { const t = ss(.45, .92, -x.y); return perp(V(k.sg * lerp(.55, .42, t), lerp(-.80, -.25, t), lerp(-.28, -.85, t)), x); } // down and out; straight back when the hand hangs below the shoulder, so it never lines up with the arm
  _elbow(k, S, W, phi) { const x = W.clone().sub(S), d = clamp(x.length(), k.L * .25, k.L * .975); x.normalize(); const c = (k.l1 * k.l1 + d * d - k.l2 * k.l2) / (2 * d), e = rot(this._pole(k, x), x, phi), E = S.clone().addScaledVector(x, c).addScaledVector(e, Math.sqrt(Math.max(0, k.l1 * k.l1 - c * c))), W2 = S.clone().addScaledVector(x, d), u = E.clone().sub(S).normalize(), v = W2.clone().sub(E).normalize(); return { E, W: W2, u, v, h: cross(u, v).normalize(), x }; }
  /** how far the point p with radius r has to rise to clear the desk. Falls away quickly outside the edge. */
  _deskUp(p, r) { const d = this.dk, ex = Math.max(Math.abs(p.x * d.c + p.z * d.s - d.ox) - d.hx, Math.abs(-p.x * d.s + p.z * d.c - d.oz) - d.hz, 0); return Math.max(0, d.y + r - Math.max(0, ex - r * .5) * 3 - p.y); }
  _chestIn(p, r) { const t = this.torso, k = clamp((p.y - t.a.y) / Math.max(.01, t.b.y - t.a.y), -.1, 1.05), cx = lerp(t.a.x, t.b.x, k), cz = lerp(t.a.z, t.b.z, k), dx = (p.x - cx) / (this.chest.rx + r), dz = (p.z - cz) / (this.chest.rz + r), q = Math.hypot(dx, dz); return p.y > t.b.y + .05 ? 0 : Math.max(0, 1 - q) * (this.chest.rz + r); }
  _shoulder(k, g, a, W) { return this._blade(k, this._carry(g, a), W); }
  _bend(a, pts) { const pv = this.pv.map(x => x.clone()); for (let i = 0; i < 4; i++) { const q = this._aq(a, this.share[i]); for (const y of [...pts, ...pv.slice(i + 1)]) y.sub(pv[i]).applyQuaternion(q).add(pv[i]); } return pts; } // hips and three spine joints share the lean
  _carry(g, a) { const [p, c] = this._bend(a, [g.a.clone(), g.cl.clone()]); return { p, c }; }
  _blade(k, { p, c }, W) { const need = clamp((p.distanceTo(W) / k.L - .80) / .25, 0, 1), arm = p.clone().sub(c), to = W.clone().sub(c).normalize(), ax = cross(arm.clone().normalize(), to), cq = Q(); if (need > 0 && ax.length() > 1e-3) { cq.setFromAxisAngle(ax.normalize(), need * .24); return { p: arm.applyQuaternion(cq).add(c), cq }; } return { p: p.clone(), cq }; } // then a few degrees of shoulder blade
  _aq(a, k = 1) { return Q().setFromEuler(new THREE.Euler(a[0] * k, a[1] * k, a[2] * k, 'YXZ')); }
  /** hand axes for a heading, a downward pitch and an inward roll of the palm */
  _pose(k, yaw, pitch, roll) { const F = V(Math.sin(yaw) * Math.cos(pitch), -Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch)), N = rot(perp(V(0, -1, 0), F), F, k.sg * -roll), R = k.s === 'r' ? cross(F, N) : cross(N, F); return { F, R, q: frameQ(R, F, k.RL, k.FL) }; }
  /** joint angles that give a forearm this hand */
  _fit(k, el, F, R, p = 55 * D) { const a = { p, f: 0, d: 0, t: 0 }; let w; for (let i = 0; i < 4; i++) { w = this._wrist(k, el.v, rot(cross(el.h, el.v), el.v, k.sg * a.p), F, R); a.p += w.t; } a.p = wrap(a.p); a.f = w.f; a.d = w.d; return a; }
  _clampA(a) { const p = clamp(a.p, -LIMITS.pron * .98, LIMITS.pron * .98); return { p, f: clamp(a.f, -LIMITS.ext * .96, LIMITS.flex * .96), d: clamp(a.d, -LIMITS.ulnar * .96, LIMITS.radial * .96), t: clamp(a.t + a.p - p, -LIMITS.twist * .8, LIMITS.twist * .8) }; }
  /** Best heading, pitch, roll and elbow swing for a fingertip at T. x = [yaw, pitch, roll, phi]. */
  _solve(S, k, base, T, want, tip) {
    const over = (x, lo, hi) => Math.max(0, lo - x, x - hi), eval1 = x => {
      const h = this._pose(k, x[0], x[1], x[2]), W = T.clone().sub(tip.clone().applyQuaternion(h.q)), sh = this._blade(k, base, W).p, dist = sh.distanceTo(W), el = this._elbow(k, sh, W, x[3]), a = this._fit(k, el, h.F, h.R); let desk = 0, ch = 0;
      for (const t of [0, .3, .6, .9]) { const p = el.E.clone().lerp(el.W, t), r = lerp(.05, .036, t); desk = Math.max(desk, this._deskUp(p, r)); ch = Math.max(ch, this._chestIn(p, r)); }
      return .45 * (1 - Math.cos(x[0] - want)) + (x[1] - 9 * D) ** 2 * 1.5 + (x[2] - 14 * D) ** 2 * .5 + x[3] * x[3] * .16 + a.f * a.f * .12 + a.d * a.d * .35 + (a.p - 45 * D) ** 2 * .05
        + (over(a.f, -COMFORT.ext, COMFORT.flex) ** 2 + over(a.d, -COMFORT.ulnar, COMFORT.radial) ** 2 + over(a.p, -10 * D, 72 * D) ** 2 * 3) * 14 + desk * desk * 900 + ch * ch * 500 + Math.max(0, el.E.y - sh.y + .10) ** 2 * 40 + Math.max(0, dist - k.L * .97) ** 2 * 300 + Math.max(0, k.L * .36 - dist) ** 2 * 200;
    };
    const lo = [-9, -6 * D, -5 * D, -100 * D], hi = [9, 38 * D, 50 * D, 100 * D], descend = x => { x = [...x]; let c = eval1(x); for (let st = .32; st > .012; st *= .5) for (let i = 0; i < 4; i++) for (const d of [st, -st]) { const y = [...x]; y[i] = clamp(y[i] + d * (i === 1 || i === 2 ? .5 : 1), lo[i], hi[i]); const e = eval1(y); if (e < c) { c = e; x = y; break; } } return { x, c }; };
    const side = Math.atan2(T.x - base.p.x, T.z - base.p.z), seeds = [0, .7, -.7, 1.4, -1.4].flatMap(d => [0, -k.sg * -.7].map(f => [side + d, 9 * D, 14 * D, f])); let best;
    if (!S.sol) { for (const q of seeds) { const r = descend(q); if (!best || r.c < best.c) best = r; } } else { best = descend(S.sol); S.seed = ((S.seed ?? 0) + 1) % seeds.length; const r = descend(seeds[S.seed]); if (r.c < best.c - .02) best = r; } S.sol = best.x; S.cost = best.c; return best.x;
  }
  update(dt) {
    const c = this.c; dt = Math.min(dt, .1); let any = false; if (this.nudge > 0 && !this.S.r.gr && !this.S.l.gr) this.nudge = Math.max(0, this.nudge - dt / 6); // they slide back down over the next seconds
    for (const s of SIDES) { const S = this.S[s]; if (S.gr) { if (S.to) { S.gr.res(false); S.gr = null; } else { any = true; continue; } } { const w0 = S.w.x, up = S.to > w0, sp = up ? S.speed : Math.min(S.speed, 10), cap = clamp(sp / 9, .5, 2.2) * 2.1 / Math.max(.5, S.plen ?? .8); S.w.to(S.to, sp, dt); const dw = S.w.x - w0; if (Math.abs(dw) > cap * dt) { S.w.x = w0 + Math.sign(dw) * cap * dt; S.w.v = clamp(S.w.v, -cap, cap); } } /* an arm has a top speed */  if (S.to === 0 && S.w.x < .002) { S.w.snap(0); S.on = false; S.rel = -1; } else any = true; }
    const am = this.assist.reduce((m, a) => m + Math.abs(a.x), 0); if (!any && am < .002) { this.assist.forEach(a => a.snap(0)); return; }
    c.root.updateWorldMatrix(true, false); c.bones.pelvis.updateWorldMatrix(true, true); this.inv = new THREE.Matrix4().copy(c.root.matrixWorld).invert(); this.rq = Q(); c.root.matrixWorld.decompose(V(), this.rq, V()); const iq = this.rq.clone().invert();
    const P = n => V().setFromMatrixPosition(this.B[n].matrixWorld).applyMatrix4(this.inv); this.pv = ['pelvis', 'spine_01', 'spine_02', 'spine_03'].map(P); const up = ss(.62, .80, this.pv[0].y), hip = lerp(.30, .45, up); this.share = [hip, (1 - hip) / 3, (1 - hip) / 3, (1 - hip) / 3]; const d = this.desk, dc = V(d.x, d.y, d.z).applyMatrix4(this.inv), ry = Math.atan2(iq.y, iq.w) * 2; this.dk = { y: dc.y, hx: d.hx, hz: d.hz, c: Math.cos(ry), s: -Math.sin(ry) }; this.dk.ox = dc.x * this.dk.c + dc.z * this.dk.s; this.dk.oz = -dc.x * this.dk.s + dc.z * this.dk.c;
    const G = { r: this._read('r'), l: this._read('l') }, neck = P('neck_01'), pel = P('pelvis');
    /* goals */
    const goal = {}; for (const s of SIDES) { const S = this.S[s]; if (!any || S.gr || S.w.x <= 0 && !S.to) continue; const k = this.K[s]; const T = S.point.clone().applyMatrix4(this.inv), dir = S.dir.clone().applyQuaternion(iq); if (!S.on) { S.T.forEach((q, i) => q.snap(T.getComponent(i))); S.dirS[0].snap(dir.x); S.dirS[1].snap(dir.z); S.fresh = S.fresh2 = S.fresh3 = S.fresh4 = true; S.sol = null; S.ez = 0; S.plen = .8; S.under = G[s].c.y < this.dk.y + .02 ? 1 : 0; S.on = true; S.cock.snap(0); }
      const sp = Math.max(8, S.speed * 1.3); S.T.forEach((q, i) => q.to(T.getComponent(i), sp, dt)); S.dirS[0].to(dir.x, 9, dt); S.dirS[1].to(dir.z, 9, dt); const Ts = V(...S.T.map(q => q.x)); S.hover = Math.min(.05, Ts.distanceTo(T) * .5); goal[s] = { S, k, T: Ts, want: Math.atan2(S.dirS[0].x, S.dirS[1].x) }; }
    /* trunk: lean and turn until the shoulder is close enough, no more */
    const as = this.assist.map(a => a.x), tgt = this._goalA ??= [0, 0, 0]; let err = (a, near) => { let e = .010 * a[0] * a[0] + .012 * a[1] * a[1] + .03 * a[2] * a[2]; for (const s in goal) { const o = goal[s], { S, k } = o; const W = S.Wg ?? o.T.clone().add(V(k.sg * .03, .07, -.16)), q = this._shoulder(k, G[s], a, W).p.distanceTo(W); e += Math.max(0, q - k.L * .90) ** 2 * 6 + (near ? Math.max(0, k.L * .58 - q) ** 2 * 14 : 0); } return e; };
    const act = Object.keys(goal).length > 0, lw = Math.max(0, ...Object.values(goal).map(o => ss(.25, 1, o.S.w.x))); if (!act) tgt.fill(0); else { const lo = [-.50, -.62, -.25], hi = [lerp(.92, 1.2, up), .62, .25]; for (let it = 0; it < 4; it++) for (let i = 0; i < 3; i++) { const h = .02, e0 = err(tgt, !i), t1 = [...tgt], t2 = [...tgt]; t1[i] += h; t2[i] -= h; const e1 = err(t1, !i), e2 = err(t2, !i), g1 = (e1 - e2) / (2 * h), g2 = Math.max((e1 + e2 - 2 * e0) / (h * h), .02); tgt[i] = clamp(tgt[i] - clamp(g1 / g2, -.12, .12), lo[i], hi[i]); } }
    this.assist.forEach((a, i) => a.to(tgt[i] * lw, 16, dt)); const A = this.assist.map(a => a.x), aqs = this.share.map(h => this._aq(A, h)), aqf = aqs.reduce((q, r) => q.multiply(r), Q());
    this.torso = { a: pel, b: this._bend(A, [neck.clone()])[0] };
    /* solve before touching any bone */
    const plan = {}; for (const s of SIDES) { const k = this.K[s], g = G[s], o = goal[s]; if (this.S[s].gr) { plan[s] = this._gripPlan(k, g, this.S[s], A, dt); continue; } if (!o) { if (am > .002 || act) plan[s] = this._holdPlan(k, g, A, goal, dt); continue; } plan[s] = this._reachPlan(k, g, o, A, dt); }
    /* write */
    const hq = Q(); new THREE.Matrix4().multiplyMatrices(this.inv, this.B.head.matrixWorld).decompose(V(), hq, V());
    if (Math.abs(A[0]) + Math.abs(A[1]) + Math.abs(A[2]) > 1e-4) { const wq = b => { const q = Q(); new THREE.Matrix4().multiplyMatrices(this.inv, b.matrixWorld).decompose(V(), q, V()); return q; }, th = ['thigh_l', 'thigh_r'].map(n => [this.B[n], wq(this.B[n])]); ['pelvis', 'spine_01', 'spine_02', 'spine_03'].forEach((n, i) => { const b = this.B[n]; this._setWorld(b, aqs[i].clone().multiply(wq(b))); }); for (const [b, q] of th) this._setWorld(b, q); } // the legs stay where they are
    { const n = this.B.neck_01, q = Q(); new THREE.Matrix4().multiplyMatrices(this.inv, n.matrixWorld).decompose(V(), q, V()); this._setWorld(n, aqf.clone().slerp(Q(), .6).multiply(aqf.clone().invert()).multiply(q)); this._setWorld(this.B.head, aqf.clone().slerp(Q(), .85).multiply(hq)); }
    for (const s in plan) { const p = plan[s], k = this.K[s]; if (!p) continue; if (p.cq) this._setWorld(this.B['clavicle_' + s], p.cq.clone().multiply(aqf).multiply(G[s].qcl)); this._setWorld(this.B['upperarm_' + s], frameQ(p.el.u, p.el.h, k.uL, perp(k.hL.clone(), k.uL))); this._setWorld(this.B['lowerarm_' + s], frameQ(p.el.v, p.b.Rf, k.vL, perp(k.RfL.clone(), k.vL))); this._setWorld(this.B['hand_' + s], p.b.q); if (p.fing) for (const n in p.fing) this.B[n].quaternion.copy(p.fing[n]); this.B['hand_' + s].updateWorldMatrix(false, true); }
  }
  /** the other arm keeps its hand where the clip has it while the trunk moves */
  _aside(k, g, goal, dt) { // a hand that rests on the desk moves out of the way of the other one
    const o = goal[k.s === 'r' ? 'l' : 'r'], H = this.H ??= {}, h = H[k.s] ??= [new Spring(), new Spring()]; let x = 0, z = 0; if (o?.S.Wg && o.S.to && g.c.y > this.dk.y - .02) { const a = o.S.Wg.clone().setY(0), b = o.S.point.clone().applyMatrix4(this.inv).setY(0), c = g.c.clone().addScaledVector(k.FL.clone().applyQuaternion(g.qc), .07).setY(0); a.addScaledVector(a.clone().sub(b).normalize(), .10); const ab = b.clone().sub(a), t = clamp(c.clone().sub(a).dot(ab) / ab.lengthSq(), 0, 1), n = c.clone().sub(a.addScaledVector(ab, t)), gap = n.length(), need = Math.max(0, .25 - gap) * (1 - ss(.20, .27, gap)); n.x += k.sg * .10; n.normalize(); x = k.sg * Math.max(need * 1.15, k.sg * n.x * need * 1.3); z = clamp(n.z, -1, .3) * need * .8; }
    return V(h[0].to(x, 9, dt), 0, h[1].to(z, 9, dt)); }
  _holdPlan(k, g, A, goal, dt) { const off = this._aside(k, g, goal, dt); if (off.lengthSq() > 1e-7) g = { ...g, c0: g.c, c: g.c.clone().add(off) }; const { p, cq } = this._shoulder(k, g, A, g.c), an = this._angles(k, g), x = g.c.clone().sub(g.a).normalize(), phi = signed(this._pole(k, x), perp(g.b.clone().sub(g.a), x), x), el = this._elbow(k, p, g.c, phi), F = k.FL.clone().applyQuaternion(g.qc), R = k.RL.clone().applyQuaternion(g.qc), a = { ...an };
    for (let i = 0; i < 3; i++) { const Rf = rot(cross(perp(el.h.clone(), el.v), el.v), el.v, k.sg * a.p), w = this._wrist(k, el.v, Rf, F, R); a.f = clamp(w.f, -LIMITS.ext, LIMITS.flex); a.d = clamp(w.d, -LIMITS.ulnar, LIMITS.radial); a.p = clamp(a.p + w.t - an.t, -LIMITS.pron, LIMITS.pron); a.t = clamp(an.t, -.6, .6); } return { el, b: this._build(k, el.v, el.h, a), cq }; }
  _reachPlan(k, g, o, A, dt) {
    const { S, T } = o, w = S.w.x, sp = S.g, flick = S.pose === 'flick'; const ck = S.cock.to(flick && S.rel < 0 ? this.cock : 0, 14, dt); if (S.rel >= 0) { S.rel += dt; if (S.rel > .7) S.rel = -1; }
    /* finger shape and how far the hand is drawn back */
    const P = k.pose, r = S.rel, hit = r < 0 ? 0 : ss(0, .045, r), aft = r < 0 ? 0 : ss(.12, .5, r); let load = r < 0 ? ck : (S.rc ?? 0) * (1 - hit); if (r < 0) S.rc = ck; const back = flick ? (r < 0 ? .012 + .030 * ck : lerp(.012 + .030 * (S.rc ?? 0), 0, hit) + .03 * aft) : 0;
    const fing = {}, clipQ = n => this.B[n].quaternion, wf = ss(.05, .75, w); for (const n in k.fing) { const q = Q(); if (flick) { q.copy(P.open[n]).slerp(P.cocked[n], ss(0, .55, load)); if (r >= 0) { q.slerp(P.strike[n], ss(0, .045, r)).slerp(P.follow[n], ss(.045, .10, r)).slerp(P.open[n], aft); } } else q.copy((S.pose === 'point' ? P.strike : P.open)[n]); fing[n] = clipQ(n).clone().slerp(q, wf); }
    const tip = flick || S.pose === 'point' ? k.tip.strike : k.tip.open, fk = this._fk(k, fing);
    /* solve for the full reach, then ease heading and elbow towards it */
    const goalT = S.point.clone().applyMatrix4(this.inv), x = this._solve(S, k, this._carry(g, this._goalA), goalT, o.want, tip); const an = this._angles(k, g), x0 = g.c.clone().sub(g.a).normalize(), ph0 = signed(this._pole(k, x0), perp(g.b.clone().sub(g.a), x0), x0);
    [sp.yaw, sp.pitch, sp.roll, sp.phi].forEach((q, i) => { const v = i ? x[i] : q.x + wrap(x[0] - q.x); S.fresh ? q.snap(x[i]) : q.to(v, 16, dt); }); S.fresh = false; const Hq = this._pose(k, sp.yaw.x, sp.pitch.x, sp.roll.x), e = ss(0, 1, w);
    const dph = sp.phi.x - ph0, tn = S.fresh2 ? Math.round(dph / (2 * Math.PI)) : Math.round((dph - S.dph) / (2 * Math.PI)); S.fresh2 = false; S.dph = dph - tn * 2 * Math.PI; let phi = ph0 + S.dph * e;
    const fw = V(Hq.F.x, 0, Hq.F.z).normalize(), Wg = T.clone().sub(tip.clone().applyQuaternion(Hq.q)).addScaledVector(fw, -back); Wg.y += S.hover + back * .15; S.Wg = Wg;
    const free = 1 - ss(0, .3, w), mixA = to => { const o = {}; for (const q of ['p', 'f', 'd', 't']) o[q] = lerp(an[q], q === 'p' ? an.p + wrap(to.p - an.p) : to[q], e); const c = this._clampA(o); for (const q in c) c[q] = lerp(c[q], o[q], free); return c; };
    /* wrist path: straight, or around the desk edge when the hand starts in the lap */
    let W, sh, el, b, a; const at = Wg => { if (w > .9995) return Wg.clone(); if (!S.under) return g.c.clone().lerp(Wg, w).add(V(0, .05 * Math.sin(Math.PI * w), 0)); if (!S.ez) S.ez = this._edge(V(k.sg * this.chest.rx, 0, 0));
      const ez = S.ez, x1 = k.sg * Math.max(this.chest.rx + .15, k.sg * g.c.x), P1 = V(x1, Math.max(g.c.y, this.dk.y - .04), Math.min(ez - .165, g.c.z)), P2 = V(lerp(x1, Wg.x, .22), Math.max(this.dk.y + .11, Wg.y), ez - .10), pt = [g.c, P1, P2, Wg], l1 = g.c.distanceTo(P1), l2 = P1.distanceTo(P2), l3 = P2.distanceTo(Wg), ll = l1 + l2 + l3, b1 = clamp(l1 / ll, .12, .4), b2 = b1 + clamp(l2 / ll, .12, .4), t = w < b1 ? w / b1 : w < b2 ? 1 + (w - b1) / (b2 - b1) : 2 + (w - b2) / (1 - b2), _ = S.plen = ll, i = Math.min(2, Math.floor(t)), f = t - i, tan = j => j === 0 ? pt[1].clone().sub(pt[0]).multiplyScalar(.6) : j === 3 ? pt[3].clone().sub(pt[2]).multiplyScalar(.8) : pt[j + 1].clone().sub(pt[j - 1]).multiplyScalar(.5);
      return pt[i].clone().multiplyScalar(2 * f ** 3 - 3 * f * f + 1).addScaledVector(tan(i), f ** 3 - 2 * f * f + f).addScaledVector(pt[i + 1], -2 * f ** 3 + 3 * f * f).addScaledVector(tan(i + 1), f ** 3 - f * f); }; // out of the lap beside the ribs, over the edge, then to the pen
    const base = this._carry(g, A), roomy = W => { const q = base.p, need = k.L * .46, dx = W.x - q.x, dy = W.y - q.y, h2 = need * need - dx * dx - dy * dy, dz = W.z - q.z; if (h2 > 0) { const z = Math.sqrt(h2), g2 = z - dz; if (g2 > 0) W.z += g2 * ss(.15, .45, w) * (1 - ss(.75, 1, w)); } return W; }; W = roomy(at(Wg));
    { const want = phi, sh0 = this._blade(k, base, W).p, cost = q => { const el = this._elbow(k, sh0, W, q); let ds = 0, ch = 0; for (const t of [0, .3, .6, .9]) { const p = el.E.clone().lerp(el.W, t), r = lerp(.05, .036, t); ds = Math.max(ds, this._deskUp(p, r)); ch = Math.max(ch, this._chestIn(p, r)); } return (q - want) ** 2 * .25 + ds * ds * 900 + ch * ch * 400 + Math.max(0, el.E.y - sh0.y + .15) ** 2 * 60; }; // on the way, the elbow finds its own room
      let bq = want, bc = cost(want); for (let i = -6; i <= 6; i++) { const q = want + i * 15 * D, c = cost(q); if (c < bc) { bc = c; bq = q; } } for (let st = 8 * D; st > .01; st *= .5) for (const q of [bq - st, bq + st]) { const c = cost(q); if (c < bc) { bc = c; bq = q; } } const dv = bq - want; phi = want + (S.fresh3 ? (sp.dphi.snap(dv * e), sp.dphi.x) : sp.dphi.to(dv, 12, dt)) * ss(0, .25, w); S.fresh3 = false; }
    const shG = this._blade(k, base, Wg).p, aF = this._clampA(this._fit(k, this._elbow(k, shG, Wg, sp.phi.x), Hq.F, Hq.R)), aG = {}; for (const q of ['p', 'f', 'd', 't']) aG[q] = S.fresh4 ? (sp['a' + q].snap(aF[q]), aF[q]) : sp['a' + q].to(aF[q], 20, dt); S.fresh4 = false; // joint angles glide, whatever the solver finds
    const pose = () => { sh = this._blade(k, base, W); el = this._elbow(k, sh.p, W, phi); a = mixA(aG); b = this._build(k, el.v, el.h, a); }; pose();
    for (let i = 0; i < 7; i++) { const d = tip.clone().applyQuaternion(Hq.q).sub(tip.clone().applyQuaternion(b.q)); if (e < .5 || d.length() < 4e-4) break; W = roomy(at(Wg)).addScaledVector(d, ss(.5, 1, e)); pose(); } // what the wrist cannot give, the arm makes up
    /* never through the desk */
    const kw = ss(.35, .6, w) || (S.under ? 0 : ss(0, .3, w)); if (kw > 0) for (let i = 0; i < 3; i++) { let up = 0; for (const n in k.cloud) { const j = fk[n] ?? { p: V(), q: Q() }; for (const c of k.cloud[n]) { const y = c.clone().applyQuaternion(j.q).add(j.p).applyQuaternion(b.q).add(el.W); up = Math.max(up, this._deskUp(y, .002)); } } for (const t of [.2, .45, .7, .95]) up = Math.max(up, this._deskUp(el.E.clone().lerp(el.W, t), .034)); if (up < 5e-4) break; W.y += up * kw; pose(); }
    S.short = el.W.distanceTo(W); return { el, b, cq: sh.cq, fing };
  }
  _edge(p) { const d = this.dk; for (const x of [p.x, 0, -p.x]) for (let z = 0; z < 1; z += .01) if (Math.abs(x * d.c + z * d.s - d.ox) < d.hx && Math.abs(-x * d.s + z * d.c - d.oz) < d.hz) return z; return .28; } // how far ahead of the hips the desk begins

  /** Joint angles in degrees as finally posed, measured from the bones, for tests and debugging. */
  measure(s = 'r') {
    this.c.root.updateMatrixWorld(true); this.inv = new THREE.Matrix4().copy(this.c.root.matrixWorld).invert(); const k = this.K[s], g = this._read(s), a = this._angles(k, g), u = g.b.clone().sub(g.a).normalize(), v = g.c.clone().sub(g.b).normalize(), F = k.FL.clone().applyQuaternion(g.qc), R = k.RL.clone().applyQuaternion(g.qc), N = s === 'r' ? cross(R, F) : cross(F, R), h = k.hL.clone().applyQuaternion(g.qa);
    const j = this.B[`index_03_${s}`], q = Q(), p = V(); new THREE.Matrix4().multiplyMatrices(this.inv, j.matrixWorld).decompose(p, q, V()); let y = 0; for (const c of k.cloud[`index_03_${s}`] ?? []) y = Math.max(y, c.y); const tip = V(0, y - .004, 0).applyMatrix4(j.matrixWorld);
    let slab = 0; const w = V(), d = this.desk, th = .03, dig = r => { const e = Math.min(d.hx - Math.abs(w.x - d.x), d.hz - Math.abs(w.z - d.z)), y = w.y - d.y; if (e > 0 && y < r && y > -th - r) slab = Math.max(slab, Math.min(e, r - y, y + th + r)); }; // depth inside the desk top
    for (const n in k.cloud) for (const c of k.cloud[n]) { w.copy(c).applyMatrix4(this.B[n].matrixWorld); dig(0); } const hand = slab; slab = 0;
    for (const t of [0, .25, .5, .75, .9]) { w.setFromMatrixPosition(this.B['lowerarm_' + s].matrixWorld).lerp(V().setFromMatrixPosition(this.B['hand_' + s].matrixWorld), t); dig(lerp(.036, .026, t)); } const fore = slab, low = hand;
    const P = n => V().setFromMatrixPosition(this.B[n].matrixWorld).applyMatrix4(this.inv); this.torso = { a: P('pelvis'), b: P('neck_01') }; let chest = 0; for (const t of [0, .3, .6, 1]) chest = Math.max(chest, this._chestIn(g.b.clone().lerp(g.c, t), .035));
    return { flex: a.f / D, dev: a.d / D, twist: a.t / D, pron: a.p / D, elbow: Math.acos(clamp(u.dot(v), -1, 1)) / D, hinge: cross(u, v).normalize().dot(h), palmDown: -N.y, elbowDrop: g.a.y - g.b.y, elbowOut: (g.b.x - g.a.x) * k.sg, stretch: (g.a.distanceTo(g.b) + g.b.distanceTo(g.c)) / k.L, tip, low, fore, chest, lean: this.assist[0].x / D, turn: this.assist[1].x / D };
  }
}
