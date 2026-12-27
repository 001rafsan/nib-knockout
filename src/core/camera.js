import * as THREE from 'three'; import { easeInOut, lerp, clamp } from './engine.js';
const V = a => a?.isVector3 ? a.clone() : new THREE.Vector3(...a), Y = new THREE.Vector3(0, 1, 0);
const cr = (a, b, c, d, t) => .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t);
// Shots are keyframed: {t,p,l,fov,roll}. Positions may be relative to a moving character (rel) so tracking shots are trivial.
export class CameraDirector {
  constructor(engine) { this.e = engine; this.cam = engine.camera; this.shot = null; this.hand = .5; this.shakeAmt = 0; this.shakeScale = 1; this.seed = 0; this.pos = new THREE.Vector3(0, 1.6, 4); this.look = new THREE.Vector3(0, 1.4, 0); this.fov = 40; this.roll = 0; this.key = new THREE.PointLight('#fff1e2', 0, 1.9, 2); engine.scene.add(this.key); this.keyGain = 1; engine.onUpdate((dt, r) => this.update(dt, r)); }
  /** @returns promise resolved at the end; the last frame is held (and keeps tracking) until the next shot */
  play({ keys, dur = 4, rel = null, ease = easeInOut, hand = .5, focus = null, range = 1.3, bokeh = 2.4, blend = 0, yaw = true, real = false, head = null, clear = true, keep = null }) {
    this.shot?.res?.(); const K = keys.map((k, i) => ({ t: k.t ?? (keys.length > 1 ? i / (keys.length - 1) : 0), p: V(k.p), l: V(k.l), fov: k.fov ?? keys[0].fov ?? 38, roll: (k.roll ?? 0) * Math.PI / 180 }));
    return new Promise(res => { this.shot = { K, dur, t: 0, rel, head, clear, keep, ease, focus, range, bokeh, yaw, res, real, hand, blend, b: 0, from: blend ? { p: this.pos.clone(), l: this.look.clone(), fov: this.fov, roll: this.roll } : null }; });
  }
  cut(p, l, fov = 38, o = {}) { return this.play({ keys: [{ p, l, fov, roll: o.roll }], dur: .001, ...o }); }
  /** drive the camera from a function every frame: fn(dt) -> {p,l,fov,roll,focus} */
  follow(fn, { blend = .6, hand = .3, range = 1.2, bokeh = 2 } = {}) { this.shot?.res?.(); this.shot = { fn, t: 0, dur: Infinity, hand, range, bokeh, blend, b: 0, from: { p: this.pos.clone(), l: this.look.clone(), fov: this.fov, roll: this.roll } }; }
  /** Close-ups stay clean: anyone between the lens and the subject steps out of the shot. */
  _clear(s, p, foc) {
    const S = foc?.head && s.clear ? foc : null, F = S?.headPos(), d = F ? p.distanceTo(F) : 9; for (const c of this.cast?.list ?? []) {
      let hide = false; if (S && d < 3 && c !== S && c !== s.keep && c.root.visible) { const q = c.root.position, bx = F.x - p.x, bz = F.z - p.z, L = bx * bx + bz * bz || 1, t = ((q.x - p.x) * bx + (q.z - p.z) * bz) / L, k = Math.min(1, Math.max(0, t)), dx = q.x - p.x - bx * k, dz = q.z - p.z - bz * k; hide = t < .92 && Math.hypot(dx, dz) < (c.outOfShot ? .72 : .62); }
      if (hide !== !!c.outOfShot) { c.outOfShot = hide; if (!c.firstPerson) c.model.visible = !hide; }
    }
  }
  shake(a) { this.shakeAmt = Math.min(1.5, this.shakeAmt + a); }
  update(dt, rdt) {
    const s = this.shot; if (!s) return; let p, l, fov, roll, foc = s.focus;
    if (s.fn) { const o = s.fn(rdt); p = V(o.p); l = V(o.l); fov = o.fov ?? 40; roll = (o.roll ?? 0) * Math.PI / 180; foc = o.focus; }
    else {
      s.t = Math.min(1, s.t + (s.real ? rdt : dt) / s.dur); const K = s.K, u = s.ease(s.t); let i = 0; while (i < K.length - 2 && u > K[i + 1].t) i++;
      const b = K[i], c = K[Math.min(i + 1, K.length - 1)], a = K[Math.max(i - 1, 0)], d = K[Math.min(i + 2, K.length - 1)], t = c === b ? 0 : clamp((u - b.t) / (c.t - b.t || 1));
      const mix = k => new THREE.Vector3(cr(a[k].x, b[k].x, c[k].x, d[k].x, t), cr(a[k].y, b[k].y, c[k].y, d[k].y, t), cr(a[k].z, b[k].z, c[k].z, d[k].z, t));
      p = mix('p'); l = mix('l'); fov = lerp(b.fov, c.fov, t); roll = lerp(b.roll, c.roll, t);
      if (s.head) { const h = s.head.headPos(); s.hn = (s.hn ?? 0) + 1; s.hp && s.hn > 6 ? s.hp.lerp(h, 1 - Math.exp(-5 * rdt)) : (s.hp = h); s.hy ??= s.head.root.rotation.y; for (const v of [p, l]) v.applyAxisAngle(Y, s.hy).add(s.hp); }
      if (s.rel) { const o = s.rel.root ?? s.rel, hk = s.rel.eyeH ? s.rel.eyeH / 1.58 : 1; p.y *= hk; l.y *= hk; const y = s.yaw ? o.rotation.y : 0; p.applyAxisAngle(Y, y).add(o.position); l.applyAxisAngle(Y, y).add(o.position); }
      if (s.t >= 1 && s.res) { const r = s.res; s.res = null; r(); }
    }
    if (s.blend && s.b < 1) { s.b = Math.min(1, s.b + rdt / s.blend); const k = easeInOut(s.b); p.lerpVectors(s.from.p, p, k); l.lerpVectors(s.from.l, l, k); fov = lerp(s.from.fov, fov, k); roll = lerp(s.from.roll, roll, k); }
    this.pos.copy(p); this.look.copy(l); this.fov = fov; this.roll = roll;
    // operator: slow layered noise reads as a real handheld or Steadicam
    const T = this.seed += rdt, n = (f, o) => Math.sin(T * f + o) * .6 + Math.sin(T * f * 2.17 + o * 1.7) * .3 + Math.sin(T * f * 4.3 + o * 2.9) * .1, h = s.hand * (this.handScale ?? 1) * .006 * (fov / 40), sh = (this.shakeAmt *= Math.exp(-6 * rdt)) * .012 * this.shakeScale;
    const c = this.cam; c.position.copy(p); c.position.x += n(1.1, 0) * h + n(31, 1) * sh; c.position.y += n(1.4, 2) * h + n(37, 3) * sh; c.position.z += n(.9, 4) * h;
    c.up.copy(Y); c.lookAt(l.x + n(.8, 5) * h, l.y + n(1.0, 6) * h + n(29, 7) * sh, l.z); c.rotateZ(roll + n(.7, 8) * h * .6);
    { const F = foc?.head ? foc.headPos() : null, d = F ? p.distanceTo(F) : 9, want = F && d < 2.2 ? .62 * this.keyGain : 0; // upper left of the lens, about 0.9 m from the face
      this.key.intensity = lerp(this.key.intensity, want, 1 - Math.exp(-8 * rdt)); if (F) { const v = p.clone().sub(F).setY(0).normalize(), sd = new THREE.Vector3(v.z, 0, -v.x); this.key.position.copy(F).addScaledVector(v, .72).addScaledVector(sd, -.5); this.key.position.y += .38; } }
    this._clear(s, p, foc);
    const portrait = c.aspect < 1.2 ? 1.25 : 1; const F = fov * portrait; if (Math.abs(c.fov - F) > .001) { c.fov = F; c.updateProjectionMatrix(); }
    const f = foc ? (foc.isVector3 ? foc : foc.head ? foc.headPos() : V(foc)) : l; const e = this.e.focus; e.dist = lerp(e.dist, p.distanceTo(f), 1 - Math.exp(-9 * Math.max(rdt, .001))); if (!s.seen && !s.blend) e.dist = p.distanceTo(f); s.seen = true; e.range = s.range; e.bokeh = s.bokeh * this.e.camera.zoom;
  }
}
