// Fit a clip from anims.glb to one character: feet on the floor, seat on the chair, hands on the desk, whatever the body size.
//   import { fitClip } from '.../tools/animation/fitClip.js'
//   const clip = fitClip(gltfAnims.animations.find(a => a.name === n), gltfAnims.scene, character.scene, animsJson.clips[n])
// Call once per clip and character at load time, while the character is still in its rest pose. Returns a new AnimationClip (same name).
import { AnimationClip, Group, Matrix4, Quaternion, Vector3, VectorKeyframeTrack, QuaternionKeyframeTrack } from 'three';
const V = () => new Vector3(), Q = () => new Quaternion(), mix = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x) };
function skel(root) { // light copy of the bones, in the space of root
  root.updateMatrixWorld(true); const r = root.getObjectByName('Root'), g = new Group(), h = new Group(), bones = {}; const m = new Matrix4().copy(root.matrixWorld).invert().multiply(r.parent.matrixWorld); m.decompose(h.position, h.quaternion, h.scale); g.add(h);
  const copy = (b, p) => { const o = new Group(); o.name = b.name; o.position.copy(b.position); o.quaternion.copy(b.quaternion); o.scale.copy(b.scale); p.add(o); bones[b.name] = o; for (const c of b.children) if (!c.isMesh) copy(c, o) }; copy(r, h); g.updateMatrixWorld(true); return { g, bones }
}
const pos = o => V().setFromMatrixPosition(o.matrixWorld), wq = o => o.getWorldQuaternion(Q());
const setWQ = (o, q) => { o.quaternion.copy(wq(o.parent).invert().multiply(q)); o.updateMatrixWorld(true) };
const turn = (o, from, to) => setWQ(o, Q().setFromUnitVectors(from.normalize(), to.normalize()).multiply(wq(o)));
function ik(u, l, e, target) { // two-bone, keeps the bend plane and the world rotation of the end bone
  const a = pos(u), b = pos(l), c = pos(e), keep = wq(e), L1 = a.distanceTo(b), L2 = b.distanceTo(c), v = target.clone().sub(a), d = Math.min(Math.max(v.length(), Math.abs(L1 - L2) * 1.05), (L1 + L2) * .998), x = v.normalize();
  const x0 = c.clone().sub(a).normalize(), p = b.clone().sub(a).applyQuaternion(Q().setFromUnitVectors(x0, x)); p.addScaledVector(x, -p.dot(x)).normalize(); const ca = (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d);
  const b2 = a.clone().addScaledVector(x, L1 * ca).addScaledVector(p, L1 * Math.sqrt(Math.max(0, 1 - ca * ca))), c2 = a.clone().addScaledVector(x, d);
  turn(u, b.sub(a), b2.clone().sub(a)); const bb = pos(l); turn(l, pos(e).sub(bb), c2.sub(bb)); setWQ(e, keep)
}
export function fitClip(clip, animRoot, charRoot, info = {}, fps = 30) {
  const S = skel(animRoot), C = skel(charRoot), s = S.bones, c = C.bones, k = pos(c.thigh_l).y / pos(s.thigh_l).y; const arm = B => pos(B.upperarm_l).distanceTo(pos(B.lowerarm_l)) + pos(B.lowerarm_l).distanceTo(pos(B.hand_l)), ka = arm(c) / arm(s);
  const rs = s.pelvis.position.clone(), rc = c.pelvis.position.clone(), ankS = pos(s.foot_l).y, ankC = pos(c.foot_l).y, desk = info.deskY, seat = info.seatY;
  const eye = V().set(0, 1.608, .150).sub(pos(s.head)).applyQuaternion(wq(s.head).invert()); // between the eyes, reference body
  const names = ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'head', ...['l', 'r'].flatMap(x => ['thigh_', 'calf_', 'foot_', 'ball_', 'clavicle_', 'upperarm_', 'lowerarm_', 'hand_'].map(b => b + x))].filter(b => s[b] && c[b]);
  // bone axes differ between bodies (female spines by up to 17 degrees, their toe bones by up to 90): trunk and feet take the change from rest, limbs take the direction itself
  const off = Object.fromEntries(names.map(b => [b, /^(thigh|calf|upperarm|lowerarm|hand)/.test(b) ? Q() : wq(s[b]).invert().multiply(wq(c[b]))]));
  const tr = clip.tracks.map(t => { const [b, p] = t.name.split('.'); return { b, p, i: t.createInterpolant(new Float32Array(t.getValueSize())) } }).filter(t => s[t.b] && c[t.b]);
  const sample = t => { for (const { b, p, i } of tr) { const v = i.evaluate(t); s[b][p].fromArray(v); c[b][p].fromArray(v) } }; // no mixer: it skips values that did not change
  const n = Math.round(clip.duration * fps), times = new Float32Array(n + 1), out = Object.fromEntries(names.map(b => [b, new Float32Array(4 * n + 4)])), pp = new Float32Array(3 * n + 3), X = new Vector3(1, 0, 0); let lean = null;
  const lift = seat === undefined ? 0 : 1, dy = V();
  const pose = i => {
    const t = Math.min(i / fps, clip.duration - 1e-5); sample(t); S.g.updateMatrixWorld(true); c.pelvis.position.copy(s.pelvis.position).sub(rs).multiplyScalar(k).add(rc); C.g.updateMatrixWorld(true); for (const b of names) setWQ(c[b], wq(s[b]).multiply(off[b]));
    if (lift) { const p = pos(c.pelvis), y0 = pos(s.pelvis).y, w = 1 - mix(seat + .16, seat + .3, y0); dy.set(p.x, p.y + w * (seat + (y0 - seat) * k - p.y), p.z); c.pelvis.parent.worldToLocal(dy); c.pelvis.position.copy(dy); C.g.updateMatrixWorld(true) }
  };
  const bend = a => { if (!a) return; const r = Q().setFromAxisAngle(X, a), nk = wq(c.neck_01); setWQ(c.spine_01, r.multiply(wq(c.spine_01))); setWQ(c.neck_01, Q().setFromAxisAngle(X, a * .15).multiply(nk)) };
  const face = B => V().set(0, 0, 0).applyMatrix4(B.head.matrixWorld).add(V().copy(eye).applyQuaternion(wq(B.head)));
  const sh = B => (pos(B.upperarm_l).y + pos(B.upperarm_r).y) / 2;
  if (desk !== undefined) { // lean the trunk until the shoulders sit over the desk as they do on the reference body
    pose(Math.round((info.contactTime ?? 0) * fps)); const want = desk + (sh(s) - desk) * ka; lean = 0; for (let q = 0; q < 8; q++) { const e = sh(c) - want, y = pos(c.spine_01), f = (pos(c.upperarm_l).z + pos(c.upperarm_r).z) / 2 - y.z, step = Math.max(-.12, Math.min(.12, e / Math.max(f, .15))); const l2 = Math.max(-.05, Math.min(.35, lean + step)); bend(l2 - lean); lean = l2 }
  }
  for (let i = 0; i <= n; i++) {
    pose(i); times[i] = Math.min(i / fps, clip.duration); if (lean) bend(lean);
    { const L = pos(s.hand_l), R = pos(s.hand_r), d = L.distanceTo(R), w = 1 - mix(.24, .38, d); if (w > 0) { const l = pos(c.hand_l), r = pos(c.hand_r), m = l.clone().add(r).multiplyScalar(.5), h = L.sub(R).multiplyScalar(.5 * Math.sqrt(ka)); ik(c.upperarm_l, c.lowerarm_l, c.hand_l, l.lerp(m.clone().add(h), w)); ik(c.upperarm_r, c.lowerarm_r, c.hand_r, r.lerp(m.sub(h), w)) } } // hands that work together stay together
    for (const x of ['l', 'r']) {
      const f = pos(s['foot_' + x]); ik(c['thigh_' + x], c['calf_' + x], c['foot_' + x], f.set(f.x * k, ankC + (f.y - ankS) * k, f.z * k));
      { const h = pos(s['hand_' + x]), a = pos(s.head), g = pos(c['hand_' + x]), w = 1 - mix(.24, .40, h.distanceTo(face(s))); if (w > 0) ik(c['upperarm_' + x], c['lowerarm_' + x], c['hand_' + x], g.lerp(h.sub(a).multiplyScalar(Math.sqrt(ka)).add(pos(c.head)), w)) } // hands at the face stay at the face
      if (desk !== undefined) { const h = pos(s['hand_' + x]), g = pos(c['hand_' + x]), w = 1 - mix(desk + .12, desk + .3, h.y), flick = info.contactTime !== undefined && x === 'r'; if (w > 0) { const goal = V().set(flick ? h.x : g.x, desk + (h.y - desk) * (flick ? 1 : ka), flick ? h.z : g.z); ik(c['upperarm_' + x], c['lowerarm_' + x], c['hand_' + x], g.lerp(goal, w)) } }
    }
    for (const [t0, t1, t2, t3] of info.fixed ?? []) { const T = i / fps, w = Math.min(mix(t0, t1, T), 1 - mix(t2, t3, T)); if (w > 0) ik(c.upperarm_r, c.lowerarm_r, c.hand_r, pos(c.hand_r).lerp(pos(s.hand_r), w)) } // paired clips: the right hand is at the same place for every body size
    for (const b of names) c[b].quaternion.toArray(out[b], i * 4); c.pelvis.position.toArray(pp, i * 3)
  }
  for (const b of names) { const a = out[b]; for (let i = 4; i < a.length; i += 4) if (a[i] * a[i - 4] + a[i + 1] * a[i - 3] + a[i + 2] * a[i - 2] + a[i + 3] * a[i - 1] < 0) for (let j = 0; j < 4; j++) a[i + j] *= -1 }
  const tracks = clip.tracks.filter(t => !names.includes(t.name.split('.')[0])); tracks.push(new VectorKeyframeTrack('pelvis.position', times, pp), ...names.map(b => new QuaternionKeyframeTrack(b + '.quaternion', times, out[b]))); return new AnimationClip(clip.name, clip.duration, tracks).optimize()
}
