import * as THREE from 'three'; import { damp, clamp, easeInOut } from '../core/engine.js'; import { ArmReach } from './armIK.js'; import { fitClip } from '../../tools/animation/fitClip.js'; import { hairMaterial, hairDepthMaterial } from '../../tools/hair/hairMaterial.js';
const v1 = new THREE.Vector3(), v2 = new THREE.Vector3(), v3 = new THREE.Vector3(), v4 = new THREE.Vector3(), q1 = new THREE.Quaternion(), q2 = new THREE.Quaternion(), q3 = new THREE.Quaternion(), e1 = new THREE.Euler();

/* ---------- materials ---------- */
// Skin: per-channel wrapped diffuse. Red light travels furthest under skin, so the terminator goes warm instead of grey.
function skinShader(m, u, mask) {
  m.vertexColors = false; m.onBeforeCompile = s => {
    let c = THREE.ShaderChunk.lights_physical_pars_fragment; const a = 'reflectedLight.directDiffuse += irradiance * diffuseBRDF * ( 1.0 - F );';
    if (!c.includes(a)) console.warn('skin: shader chunk changed, subsurface wrap off');
    c = c.replace(a, `vec3 wrapK = vec3( .22, .12, .08 ); // diffuse only: highlights must keep the true angle
      vec3 sss = saturate( ( dot( geometryNormal, directLight.direction ) + wrapK ) / ( 1. + wrapK ) );
      reflectedLight.directDiffuse += sss * directLight.color * diffuseBRDF * ( 1.0 - F );`);
    s.fragmentShader = s.fragmentShader.replace('#include <lights_physical_pars_fragment>', c);
    if (mask) { // COLOR_0.r paints where blood rises: cheeks, nose tip, ears
      s.uniforms.uBlush = u.blush; s.vertexShader = 'attribute vec4 color; varying float vBlush;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vBlush = color.r;');
      s.fragmentShader = 'uniform float uBlush; varying float vBlush;\n' + s.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n diffuseColor.rgb = mix( diffuseColor.rgb, diffuseColor.rgb * vec3( 1.12, .60, .58 ) + vec3( .035, .0, .004 ), vBlush * uBlush );'); }
  }; m.customProgramCacheKey = () => 'skin-sss' + (mask ? '-b' : '');
}
// Eyes have no bones in this rig, so gaze is a rotation about each eyeball's centre, applied before skinning.
function eyeShader(mesh, u) {
  const p = mesh.geometry.attributes.position, L = new THREE.Box3(), R = new THREE.Box3(), all = new THREE.Box3().setFromBufferAttribute(p), mid = (all.min.x + all.max.x) / 2;
  for (let i = 0; i < p.count; i++) { v1.fromBufferAttribute(p, i); (v1.x > mid ? L : R).expandByPoint(v1); }
  u.cL = { value: L.getCenter(new THREE.Vector3()) }; u.cR = { value: R.getCenter(new THREE.Vector3()) }; u.mid = { value: mid };
  mesh.material = mesh.material.clone(); mesh.material.onBeforeCompile = s => {
    Object.assign(s.uniforms, { uGaze: u.gaze, uCL: u.cL, uCR: u.cR, uMid: u.mid });
    s.vertexShader = 'uniform mat3 uGaze; uniform vec3 uCL,uCR; uniform float uMid;\n' + s.vertexShader.replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n objectNormal = uGaze * objectNormal;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n { vec3 ec = position.x > uMid ? uCL : uCR; transformed = ec + uGaze * ( transformed - ec ); }');
  }; mesh.material.customProgramCacheKey = () => 'eye-gaze';
}
const FALLBACK = { shy_idle_f: 'idle_stand_f', shy_glance_f: 'idle_stand_f', tuck_hair_f: 'touch_hair', lean_locker_f: 'idle_stand_f', whisper: 'talk_f', nudge: 'laugh', facepalm: 'sad', sit_talk: 'sit_idle_b', sit_laugh: 'sit_idle_b', sit_shy_f: 'sit_idle_f', rub_neck: 'touch_hair', sit_rub_neck: 'sit_hair', lean_desk: 'lean_watch', lean_desk_side: 'lean_watch', phone_idle: 'idle_stand', dance_boy: 'cheer_a', dance_girl: 'cheer_f', dance_shy: 'clap', sit_ready: 'sit_idle', sit_ready_f: 'sit_idle_f', sit_watch: 'sit_idle_b', sit_flinch: 'sit_idle_b', sit_relief: 'sit_idle', sit_tense: 'sit_desk', sit_win: 'sit_laugh', sit_win_f: 'sit_laugh', sit_win_cool: 'sit_laugh', sit_lose: 'sit_think', sit_lose_f: 'sit_think', sit_lose_desk: 'sit_think', win_rise: 'stand_up', win_stand: 'cheer_a', lose_stand: 'sad', handshake_a: 'nod', handshake_b: 'nod' };
const VIS = ['pp', 'ff', 'th', 'dd', 'ss', 'ch', 'aa', 'ee', 'oh', 'ou'];
export const HAIR_COLORS = [{ id: 'black', name: 'Jet black', c: '#17120f' }, { id: 'espresso', name: 'Espresso', c: '#2c1c14' }, { id: 'chestnut', name: 'Chestnut', c: '#4a2b1a' }, { id: 'copper', name: 'Copper', c: '#7a3d1c' }, { id: 'honey', name: 'Honey tips', c: '#8f6538' }, { id: 'burgundy', name: 'Burgundy', c: '#46151b' }];
export const SKIN_TINTS = ['#ffffff', '#f0d9c6', '#d9b89e', '#b98f74'];

/* ---------- character ---------- */
export class Character {
  constructor(id, gltf, anims, meta) {
    this.id = id; this.root = new THREE.Group(); this.root.name = 'char_' + id; this.model = gltf.scene; this.group3 = new THREE.Group(); this.root.add(this.group3); this.group3.add(this.model); this.anims = anims; this.meta = meta;
    this.bones = {}; this.meshes = {}; this.morphs = []; this.skin = []; this.hair = []; this.actions = {}; this.base = null; this.overlays = {}; this.fading = [];
    this.exprT = {}; this.expr = {}; this.look = { on: 0, w: 0, target: null, yaw: 0, pitch: 0, eyes: true }; this.gaze = { gaze: { value: new THREE.Matrix3() }, blush: { value: 0 } }; this.blushT = 0; this.eye = { x: 0, y: 0, sx: 0, sy: 0, t: 0 };
    this.vis = {}; this.track = null; this.blinkT = 1 + Math.random() * 3; this.blink = -1; this.talkT = 0; this.props = {}; this.mats = []; this.path = null; this.lean = 0; this.leanT = 0;
    this.model.traverse(o => {
      if (o.isBone) this.bones[o.name] = o;
      if (!o.isMesh) return; o.frustumCulled = false; o.castShadow = !/^(teeth|tongue|lashes|brows|eyes)/.test(o.name); o.receiveShadow = true;
      let n = o.name; for (let q = o; q && q !== this.model; q = q.parent) if (/^(body|eyes|brows|lashes|teeth|tongue|outfit_|shoes|hair_|glasses_)/.test(q.name)) { n = q.name; break; }
      n = n.replace(/_\d+$/, ''); o.userData.part = n; (this.meshes[n] ??= []).push(o); if (o.morphTargetDictionary) this.morphs.push(o); this._material(o, n);
    });
    this.model.traverse(o => { if (o.isMesh && o.material?.isMeshStandardMaterial && !this.mats.includes(o.material)) { o.material.userData.env = o.material.envMapIntensity; this.mats.push(o.material); } });
    this.rest = this._restSkeleton(); this.hasVisemes = this.morphs.some(m => 'v_aa' in m.morphTargetDictionary); this.head = this.bones.head; this.mixer = new THREE.AnimationMixer(this.model); this.pelvisRest = this.bones.pelvis?.position.clone(); this.modelH = this._height(); this.eyeH = this.modelH + .085;
  }
  _restSkeleton() { // bone-only clone in rest pose: the reference body for fitClip
    const g = new THREE.Group(), r = this.bones.Root; this.root.updateMatrixWorld(true); const copy = b => { const o = new THREE.Bone(); o.name = b.name; o.position.copy(b.position); o.quaternion.copy(b.quaternion); o.scale.copy(b.scale); for (const c of b.children) if (c.isBone) o.add(copy(c)); return o; };
    const h = new THREE.Group(); new THREE.Matrix4().copy(this.root.matrixWorld).invert().multiply(r.parent.matrixWorld).decompose(h.position, h.quaternion, h.scale); h.add(copy(r)); g.add(h); return g;
  }
  fitted(name) { const k = this._fit ??= new Map(); if (!k.has(name)) { const c = this.anims.get(name); k.set(name, c ? fitClip(c, this.anims.scene, this.rest, this.meta?.[name] ?? {}) : null); } return k.get(name); }
  _height() { this.root.updateWorldMatrix(true, true); return this.head ? this.head.getWorldPosition(v1).y : 1.6; }
  _material(o, n) {
    const m = o.material; if (!m) return; const nm = (m.name || '').toLowerCase();
    if (n === 'body' || nm.startsWith('skin')) { const s = o.material = new THREE.MeshPhysicalMaterial(); THREE.MeshStandardMaterial.prototype.copy.call(s, m); s.defines = { STANDARD: '', PHYSICAL: '' }; s.name = m.name; s.specularIntensity = .55; s.sheen = .22; s.sheenRoughness = .55; s.sheenColor = new THREE.Color('#ffcfb0'); s.envMapIntensity = .9; s.userData.base = s.color.clone(); skinShader(s, this.gaze, !!o.geometry.attributes.color); this.skin.push(s); }
    else if (n === 'eyes') { m.envMapIntensity = .85; eyeShader(o, this.gaze); o.castShadow = false; }
    else if (n.startsWith('hair_')) { const cap = nm.startsWith('hair_cap'), painted = !!o.geometry.attributes.color, h = o.material = painted ? hairMaterial(m) : Object.assign(m.clone(), { side: THREE.DoubleSide, alphaTest: .35, roughness: .6 }); o.castShadow = !cap && this.id === 'player'; if (!cap) { o.customDepthMaterial = hairDepthMaterial(h); h.specularIntensity = 1; h.envMapIntensity = 1.5; h.normalScale.set(.45, .45); h.anisotropy = .5; } this.hair.push(h); }
    else if (n === 'lashes' || n === 'brows') { m.alphaTest = Math.min(m.alphaTest || .2, .3); m.transparent = true; m.depthWrite = false; m.side = THREE.DoubleSide; o.castShadow = false; }
    else if (nm.startsWith('lens')) { m.transparent = true; m.depthWrite = false; m.roughness = .03; const cl = /clear|round|rect|thin/.test(nm); m.envMapIntensity = cl ? .35 : 1.5; if (cl) { m.opacity = .07; m.color.set('#ffffff'); if ('transmission' in m) m.transmission = 0; } o.castShadow = false; }
    else m.envMapIntensity = .85;
  }
  show(prefix, name) { let hit = false; for (const [k, a] of Object.entries(this.meshes)) if (k.startsWith(prefix)) { const on = name != null && (k === name || k.startsWith(name + '_') || k.startsWith(name + '.')); hit ||= on; a.forEach(m => m.visible = on); } return hit; }
  parts(prefix) { return Object.keys(this.meshes).filter(k => k.startsWith(prefix)); }
  style({ hair, hairColor, glasses, outfit, skin, face }) {
    if (face) this.faceShape(face);
    if (hair && this.id === 'player') this.show('hair_', hair); if (glasses !== undefined) this.show('glasses_', glasses === 'none' ? null : glasses);
    if (hairColor) { const c = new THREE.Color(HAIR_COLORS.find(h => h.id === hairColor)?.c ?? hairColor); c.r = c.r * 1.7 + .007; c.g = c.g * 1.7 + .006; c.b = c.b * 1.7 + .0055; this.hair.forEach(m => m.color.copy(c)); }
    if (skin != null) { const c = new THREE.Color(SKIN_TINTS[skin]); this.skin.forEach(m => m.color.copy(m.userData.base).multiply(c)); }
    if (outfit && this.id === 'player') for (const k of this.parts('outfit_')) { const on = k.startsWith('outfit_trousers') || k.startsWith('outfit_' + outfit) || (outfit !== 'shirt' && k.startsWith('outfit_under')); this.meshes[k].forEach(m => m.visible = on); }
  }
  /** First person: cut away everything behind the plane z = zMax, leaving forearms and hands over the desk. */
  pov(on) { on = !!on; this.firstPerson = on; if (!on) this.model.visible = !this.outOfShot; this._armOnly(on); this.headHidden(on); }
  /** Draw only the triangles that belong to the right arm, so the whole forearm and hand stay in one piece from any angle. */
  _armOnly(on) {
    this.model.traverse(o => { if (!o.isSkinnedMesh) return; const g = o.geometry, u = g.userData; u.full ??= g.index; if (!u.arm) {
      const keep = o.skeleton.bones.map(b => /^(upperarm|lowerarm|hand|thumb|index|middle|ring|pinky).*_r$/.test(b.name)), J = g.attributes.skinIndex, W = g.attributes.skinWeight, ok = new Uint8Array(J.count); for (let i = 0; i < J.count; i++) { let w = 0; for (let k = 0; k < 4; k++) if (keep[J.getComponent(i, k)]) w += W.getComponent(i, k); ok[i] = w > .5; }
      const I = u.full, n = I ? I.count : J.count, out = []; for (let i = 0; i < n; i += 3) { const t = I ? [I.getX(i), I.getX(i + 1), I.getX(i + 2)] : [i, i + 1, i + 2]; if (ok[t[0]] && ok[t[1]] && ok[t[2]]) out.push(...t); } u.arm = new THREE.BufferAttribute(J.count > 65535 ? new Uint32Array(out) : new Uint16Array(out), 1); }
      g.setIndex(on ? u.arm : u.full); });
  }
  /* flicking hand: one interface, whichever solver is present */
  _arm() { return this.arm ??= new ArmReach(this); }
  flickReach(point, dir, cock, table) { const A = this._arm(); if (table) A.desk = table; A.set('r', 'goal', { point: new THREE.Vector3(point.x, point.y, point.z), dir, w: 1, speed: 9, pose: 'flick' }); A.cock = cock; this._reachW = 1; clearTimeout(this._rt); }
  flickRelease() { this.arm?.release('r'); clearTimeout(this._rt); this._rt = setTimeout(() => this.flickRest(), 420); }
  flickRest() { this.arm?.set('r', null); this._reachW = 0; }
  /** Thumb and index take the frame at the temple, push it up a touch, let go. */
  grip() { if (!this.parts('glasses_').some(k => this.meshes[k][0].visible)) return; this._arm().grip?.('r', { hold: .5 }); }
  blush(v) { this.blushT = v * .68; }
  /** Party clothes: no tie or badge, plain colours over the same cut. party(null) puts the uniform back. */
  party(color) {
    this.model.traverse(o => { if (!o.isMesh) return; const m = o.material, n = m?.name || ''; if (/^fabric_(tie|crest)/.test(n)) { if (color) { o.userData.pv ??= o.visible; o.visible = false; } else if (o.userData.pv != null) { o.visible = o.userData.pv; delete o.userData.pv; } }
      if (/^fabric_(blazer|sweater|shirt|kurta)/.test(n)) { const u = m.userData; if (color) { u.pm ??= { map: m.map, c: m.color.clone() }; m.map = /shirt/.test(n) && this.id === 'player' ? u.pm.map : null; m.color.set(color); if (!/shirt/.test(n)) m.color.multiplyScalar(.8); m.needsUpdate = true; } else if (u.pm) { m.map = u.pm.map; m.color.copy(u.pm.c); delete u.pm; m.needsUpdate = true; } } });
  }
  headHidden(h) { for (const [k, a] of Object.entries(this.meshes)) if (/^(eyes|brows|lashes|teeth|tongue|hair_|glasses_)/.test(k)) a.forEach(m => { if (h) { m.userData.was ??= m.visible; m.visible = false; } else if (m.userData.was != null) { m.visible = m.userData.was; delete m.userData.was; } }); }

  /* ---------- animation: base layer with crossfades, plus masked overlays ---------- */
  _action(name, mask) {
    const key = name + (mask ? '|' + mask : ''); if (this.actions[key]) return this.actions[key]; let clip = this.fitted(name); if (!clip) { const alt = FALLBACK[name]; if (alt && this.anims.has(alt)) return this._action(alt, mask); console.warn('no clip', name); return null; }
    const rx = mask && { armR: /^(clavicle_r|upperarm_r|lowerarm_r|hand_r|thumb.*_r|index.*_r|middle.*_r|ring.*_r|pinky.*_r)/, fingersR: /^(thumb|index|middle|ring|pinky).*_r/, core: /^(spine|neck|head)/, upper: /^(spine|neck|head|clavicle|upperarm|lowerarm|hand|thumb|index|middle|ring|pinky)/ }[mask];
    clip = clip.clone(); if (rx) clip.tracks = clip.tracks.filter(t => rx.test(t.name.split('.')[0]));
    const a = this.mixer.clipAction(clip); a.enabled = true; a.setEffectiveWeight(0); return this.actions[key] = a;
  }
  play(name, { fade = .35, loop = true, speed = 1, offset = null, then = null, hold = false } = {}) {
    const a = this._action(name); if (!a) return Promise.resolve(); if (this.base?.a === a && loop) { a.timeScale = speed; return Promise.resolve(); }
    if (this.base) { this.base.to = 0; this.base.fade = fade; this.fading.push(this.base); } this.fading = this.fading.filter(f => f.a !== a);
    a.reset(); a.setLoop(loop ? THREE.LoopRepeat : THREE.LoopOnce, Infinity); a.clampWhenFinished = true; a.timeScale = speed; a.time = offset ?? (loop ? Math.random() * a.getClip().duration : 0); a.play();
    this.base = { a, name, w: this.base ? 0 : 1, to: 1, fade }; const d = a.getClip().duration / speed;
    if (loop) return Promise.resolve(); this._seq = (this._seq || 0) + 1; const id = this._seq;
    return new Promise(res => { this.once = { left: Math.max(.05, d - (then ? fade * .8 : 0)), res: () => { if (then && this._seq === id && this.base.a === a) this.play(then, { fade }); res(); } }; });
  }
  overlay(name, { mask = 'armR', fade = .25, loop = false, speed = 1 } = {}) {
    const a = this._action(name, mask); if (!a) return Promise.resolve(); a.reset(); a.setLoop(loop ? THREE.LoopRepeat : THREE.LoopOnce, Infinity); a.clampWhenFinished = true; a.timeScale = speed; a.play();
    const d = a.getClip().duration / speed; return new Promise(res => { this.overlays[name] = { a, w: 0, to: 1, fade, left: loop ? Infinity : d - fade, res }; });
  }
  stopOverlay(name) { const o = this.overlays[name]; if (o) { o.to = 0; o.res?.(); } }
  clipLen(name) { return this.anims.get(name)?.duration ?? 1; }

  /* ---------- face ---------- */
  mood(t, reset = true) { if (reset) for (const k in this.exprT) this.exprT[k] = 0; Object.assign(this.exprT, t); }
  talk(sec) { this.talkT = sec; }
  /** track: { length, sample(t) -> {viseme: weight}, time() -> seconds or null } */
  speak(track) { this.track = track || null; if (this.track) this.vis.on = 1; return !!this.track; }
  faceShape(id) { for (const f of ['square', 'round', 'long', 'sharp']) this._setMorph('face_' + f, f === id ? 1 : 0); }
  lookAt(target, w = 1) { this.look.target = target; this.look.on = target ? w : 0; }
  headPos(out = new THREE.Vector3()) { this.head.getWorldPosition(out); return out.addScaledVector(v4.set(0, 1, 0), .085); }
  _setMorph(k, v) { for (const m of this.morphs) { const i = m.morphTargetDictionary[k]; if (i !== undefined) m.morphTargetInfluences[i] = v; } }

  /* ---------- placement ---------- */
  place(x, y, z, ry = 0) { this.root.position.set(x, y, z); this.root.rotation.y = ry; this.path = null; return this; }
  walk(points, { clip = 'walk_neutral', speed = null, end = 'idle_stand', faceEnd = null, rate = 1 } = {}) {
    const c = new THREE.CatmullRomCurve3(points.map(p => new THREE.Vector3(...p)), false, 'centripetal'), v = (speed ?? this.meta?.[clip]?.speed ?? 1.25) * rate; this.play(clip, { fade: .3, speed: rate });
    return new Promise(res => this.path = { c, len: c.getLength(), d: 0, v, end, faceEnd, res });
  }
  attach(obj, bone, p = [0, 0, 0], r = [0, 0, 0]) { this.bones[bone].add(obj); obj.position.set(...p); obj.rotation.set(...r); const s = this.bones[bone].getWorldScale(v1).x; obj.scale.setScalar(1 / s); obj.position.multiplyScalar(1 / s); return obj; }

  update(dt, rdt = dt) {
    if (!this.root.visible) return;
    if (this.path) {
      const p = this.path; p.d = Math.min(p.len, p.d + p.v * dt); const u = p.d / p.len; p.c.getPointAt(u, this.root.position); p.c.getTangentAt(Math.min(u + .015, 1), v1); let y = Math.atan2(v1.x, v1.z);
      if (p.faceEnd != null && p.len - p.d < .5) y = p.faceEnd; let d = y - this.root.rotation.y; d = Math.atan2(Math.sin(d), Math.cos(d)); this.root.rotation.y += d * (1 - Math.exp(-7 * dt));
      if (u >= 1) { this.path = null; this.play(p.end, { fade: .4 }); p.res(); }
    }
    if (this.once && (this.once.left -= dt) <= 0) { const o = this.once; this.once = null; o.res(); }
    const step = f => { f.w = clamp(f.w + Math.sign(f.to - f.w) * Math.min(Math.abs(f.to - f.w), dt / Math.max(f.fade, .01)), 0, 1); return easeInOut(f.w); };
    if (this.base) this.base.a.setEffectiveWeight(Math.max(step(this.base), .0001)); this.fading = this.fading.filter(f => { f.a.setEffectiveWeight(step(f)); if (f.w <= 0) { f.a.stop(); return false; } return true; });
    for (const [k, o] of Object.entries(this.overlays)) { if ((o.left -= dt) <= 0 && o.to) { o.to = 0; o.res?.(); } const w = Math.min(step(o), .985); o.a.setEffectiveWeight(w / (1 - w)); if (!o.to && o.w <= 0) { o.a.stop(); delete this.overlays[k]; } }
    this.mixer.update(dt); this._post(dt); this.arm?.update(dt); if (this.arm) this._nudge(this.arm.nudge); this._face(dt); if (this.firstPerson) { this._rw = damp(this._rw ?? 0, this._reachW ? 1 : 0, 6, dt); this.model.visible = this._rw > .08; }
  }
  _post(dt) {
    const L = this.look; L.w = damp(L.w, L.on, 5, dt); this.lean = damp(this.lean, this.leanT, 4, dt);
    if (Math.abs(this.lean) > .001 && this.bones.spine_01) this._rotWorldX(this.bones.spine_01, this.lean);
    let wantY = 0, wantP = 0, eyeY = 0, eyeP = 0;
    if (L.target && this.head) {
      this.root.updateWorldMatrix(true, false); const t = L.target.headPos ? L.target.headPos(v2) : L.target.isObject3D ? L.target.getWorldPosition(v2) : v2.copy(L.target); this.headPos(v1); v2.sub(v1).applyQuaternion(q1.copy(this.root.quaternion).invert());
      const y = Math.atan2(v2.x, v2.z), p = Math.atan2(v2.y, Math.hypot(v2.x, v2.z)); wantY = clamp(y, -1.25, 1.25) * .8; wantP = clamp(p, -.6, .5) * .75; eyeY = clamp(y - wantY, -.42, .42); eyeP = clamp(p - wantP, -.3, .3);
    }
    if (L.target && this.head && L.on && /shy|idle|talk|ready|stand|walk|listen/.test(this.base?.name || '') && !/lose/.test(this.base?.name || '')) { // eye contact: take back most of the bow and turn the clip itself puts in
      this._hr ??= (() => { this.rest.updateWorldMatrix(true, true); return this.rest.getObjectByName('head').getWorldQuaternion(new THREE.Quaternion()).invert(); })(); this.head.updateWorldMatrix(true, false); this.head.getWorldQuaternion(q3); q3.premultiply(q1.copy(this.root.quaternion).invert()).multiply(this._hr); v2.set(0, 0, 1).applyQuaternion(q3); wantP += clamp(-Math.asin(clamp(v2.y, -1, 1)), -.25, .55) * .8; wantY += clamp(-Math.atan2(v2.x, v2.z), -.4, .4) * .5; }
    L.yaw = damp(L.yaw, wantY, 5.5, dt); L.pitch = damp(L.pitch, wantP, 5.5, dt);
    if (L.w > .002) { // spread the turn along the chain: a head that turns alone looks like an owl
      for (const [b, k] of [['spine_03', .16], ['neck_01', .34], ['head', .5]]) { const bone = this.bones[b]; if (!bone) continue; bone.parent.updateWorldMatrix(true, false);
        // remove a share of the clip's own head motion, then add ours in the character's frame
        q3.setFromEuler(e1.set(-L.pitch * k * L.w, L.yaw * k * L.w, 0, 'YXZ')); q1.copy(this.root.quaternion).multiply(q3).multiply(q2.copy(this.root.quaternion).invert()); bone.parent.getWorldQuaternion(q2); bone.quaternion.premultiply(q3.copy(q2).invert().multiply(q1).multiply(q2)); }
    }
    const E = this.eye; if ((E.t -= dt) <= 0) { E.t = .5 + Math.random() * 2.2; const a = L.on ? .035 : .16; E.sx = (Math.random() - .5) * 2 * a; E.sy = (Math.random() - .5) * a; }
    E.x = damp(E.x, eyeY * L.w + E.sx, 26, dt); E.y = damp(E.y, eyeP * L.w + E.sy, 26, dt); this.gaze.gaze.value.setFromMatrix4(m4.makeRotationFromEuler(e1.set(-E.y, E.x, 0, 'YXZ')));
  }
  _rotWorldX(bone, a) { bone.parent.updateWorldMatrix(true, false); q1.setFromAxisAngle(v1.set(1, 0, 0).applyQuaternion(this.root.quaternion), a); bone.parent.getWorldQuaternion(q2); bone.quaternion.premultiply(q3.copy(q2).invert().multiply(q1).multiply(q2)); }
  _nudge(v) { if (v === this._nv) return; this._nv = v; for (const k of this.parts('glasses_')) for (const m of this.meshes[k]) { m.morphTargetInfluences; m.bindMatrix.makeTranslation(0, .0035 * v, -.002 * v); m.bindMatrixInverse.copy(m.bindMatrix).invert(); } }
  _face(dt) {
    if (this.blink < 0) { if ((this.blinkT -= dt) <= 0) this.blink = 0; } else { this.blink += dt / .17; if (this.blink >= 1) { this.blink = -1; this.blinkT = Math.random() < .15 ? .12 : 1.6 + Math.random() * 3.8; } }
    const bl = this.blink >= 0 ? Math.sin(Math.min(1, this.blink) * Math.PI) ** .7 : 0; const T = this.exprT, X = this.expr; for (const k of ['smile', 'brow_up', 'brow_down', 'frown', 'squint', 'mouth_open', 'mouth_o', 'mouth_wide', 'blink']) X[k] = damp(X[k] || 0, T[k] || 0, 7, dt);
    this.gaze.blush.value = damp(this.gaze.blush.value, this.blushT, 2.2, dt);
    if (this.track) { const tm = this.track.time(), W = tm == null ? {} : this.track.sample(tm); if (tm != null && tm > this.track.length + .1) this.track = null; let sum = 0; for (const v of VIS) sum += W[v] || 0; const n = sum > .95 ? .95 / sum : 1;
      for (const v of VIS) { const k = 'v_' + v; this.vis[k] = damp(this.vis[k] || 0, (W[v] || 0) * n, 34, dt); if (this.hasVisemes) this._setMorph(k, this.vis[k]); } }
    else if (this.vis.on) { let any = 0; for (const v of VIS) { const k = 'v_' + v; this.vis[k] = damp(this.vis[k] || 0, 0, 18, dt); any += this.vis[k]; this._setMorph(k, this.vis[k]); } this.vis.on = any > .01; }
    let o = 0, r = 0, w = 0; if (this.talkT > 0 && !this.track) { this.talkT -= dt; const t = (this.tt = (this.tt || 0) + dt), env = clamp(this.talkT * 6) * (.55 + .45 * Math.sin(t * 5.1) * Math.sin(t * 2.3 + 1)); o = env * (.5 + .5 * Math.sin(t * 17)) * .55; r = env * Math.max(0, Math.sin(t * 9.3 + 2)) * .35; w = env * Math.max(0, Math.sin(t * 7.1)) * .12; }
    this._m = { a: damp(this._m?.a || 0, o, 24, dt), b: damp(this._m?.b || 0, r, 20, dt), c: damp(this._m?.c || 0, w, 20, dt) };
    this._setMorph('blink_l', clamp(bl + X.blink)); this._setMorph('blink_r', clamp(bl + X.blink)); for (const [k, g] of [['smile', .95], ['brow_up', .8], ['brow_down', .85], ['frown', .8], ['squint', .8]]) this._setMorph(k, k === 'smile' && this.track ? Math.min(X[k] * g, .52) : X[k] * g);
    const V = this.vis, tk = this.track && !this.hasVisemes ? 1 : 0, q = this.track && this.hasVisemes ? 0 : 1; this._setMorph('mouth_open', clamp((X.mouth_open * .7 + this._m.a) * q + tk * ((V.v_aa || 0) * .55 + (V.v_oh || 0) * .25 + (V.v_ee || 0) * .15 + (V.v_dd || 0) * .1), 0, .7)); this._setMorph('mouth_o', clamp((X.mouth_o + this._m.b) * q + tk * ((V.v_ou || 0) * .8 + (V.v_oh || 0) * .5))); this._setMorph('mouth_wide', clamp((X.mouth_wide + this._m.c) * q + tk * ((V.v_ee || 0) * .4 + (V.v_ss || 0) * .3)));
  }
}
const m4 = new THREE.Matrix4();
