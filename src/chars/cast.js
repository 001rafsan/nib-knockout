import * as THREE from 'three'; import { gltfLoader } from '../core/gltf.js'; import { Character } from './character.js';
export const NAMES = { arjun: 'Arjun Das', kabir: 'Kabir Chowdhury', zoya: 'Zoya Khan', ishaan: 'Ishan Karim', rhea: 'Ria Rahman', ananya: 'Ananya Barua', dev: 'Deb Saha', meher: 'Meher Akter', vihaan: 'Bihan Siddique', tara: 'Tara Hossain', harman: 'Arman Hossain', rohan: 'Rohan Ahmed', aarav: 'Abir Hasan', naina: 'Naina Islam', ishita: 'Ishita Roy', pihu: 'Mim Sultana', teacher: 'Ms. Nasrin', papa: 'Mr. Rahman' };
export const FEMALE = new Set(['zoya', 'rhea', 'ananya', 'meher', 'tara', 'naina', 'ishita', 'pihu', 'teacher']);
export class Cast {
  constructor(engine) { this.e = engine; this.all = {}; this.group = new THREE.Group(); engine.scene.add(this.group); this.fr = new THREE.Frustum(); this.m4 = new THREE.Matrix4(); this.sp = new THREE.Sphere(new THREE.Vector3(), 1.5); this.n = 0; engine.onUpdate((dt, r) => this._tick(dt, r)); }
  /** Off-screen people are neither posed nor drawn (their walk, voice and timers go on), distant ones are posed every second frame. */
  _tick(dt, r) {
    const cam = this.e.camera; this.n++; this.fr.setFromProjectionMatrix(this.m4.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); let i = 0;
    for (const c of this.list) { i++; if (!c.root.visible) continue; const p = c.root.position; this.sp.center.set(p.x, p.y + .95, p.z); const on = this.fr.intersectsSphere(this.sp) || c.id === 'player' || c.path || c.once, far = p.distanceToSquared(cam.position) > 30 && !c.path && c.id !== 'player' && !c.track; c.owed = (c.owed || 0) + dt; if (!!c.off !== !on) { c.off = !on; c.group3.visible = on; } if (!on || (far && (this.n + i) % 2)) continue; c.update(c.owed, r); c.owed = 0; }
    this._light();
  }
  /** People keep more of the room's bounce light than the set does when the lights go down, as a film crew would light them. */
  _light() { const s = this.e.scene, env = s.environment, i = s.environmentIntensity; this.day = Math.max(this.day ?? 0, i); const k = Math.max(i, this.day * .95); if (env === this._env && Math.abs(k - (this._k ?? 0)) < .004) return; this._env = env; this._k = k; for (const c of this.list) for (const m of c.mats) { m.envMap = env; m.envMapIntensity = m.userData.env * k; } }
  get list() { return Object.values(this.all); }
  /** First the people the title needs, the rest of the class while the player is still choosing a hairstyle. */
  async load(first, rest, onProgress = () => {}) {
    const L = this.L = gltfLoader(); let n = 0; const tick = () => onProgress(++n / (first.length + 1));
    const [an, meta] = await Promise.all([L.loadAsync('/models/anims.glb'), fetch('/models/anims.json').then(r => r.json()).catch(() => ({}))]); tick(); const clips = new Map(an.animations.map(a => [a.name, a])); clips.scene = an.scene; this.clips = clips; this.meta = meta.clips ?? meta;
    await Promise.all(first.map(id => this._one(id).then(tick))); this.prefit(); this.complete = false; this._rest = rest; return this;
  }
  /** The rest of the class. Starts loading when first asked for (Begin on the title), so a visitor who only looks at the title does not pay for everyone. */
  get ready() { return this._ready ??= (async () => { const q = [...(this._rest ?? [])]; await Promise.all([0, 1, 2].map(async () => { while (q.length) await this._one(q.shift(), true); })); this.complete = true; this.prefit(); })(); }
  /** One person who appears late in the story. */
  extra(id) { return (this._extra ??= {})[id] ??= this.all[id] ? Promise.resolve() : this._one(id, true).then(() => this.prefit()); }
  async _one(id, late) {
    try { const g = await this.L.loadAsync(`/models/characters/${id}.glb`), c = new Character(id, g, this.clips, this.meta); c.female = FEMALE.has(id); c.root.visible = false; this.all[id] = c; this.group.add(c.root); if (id !== 'player') { const h = c.parts('hair_').find(k => k !== 'hair_beard'); c.style({ hairColor: 'black' }); void h; }
      if (late && this.warm) await this.warm(c); } catch (e) { console.warn('character missing', id, e.message); }
  }
  /** Fit the clips a scene is about to use, a few milliseconds per frame, so nothing hitches when they start. */
  prefit() {
    const base = c => c.female ? ['idle_stand_f', 'sit_idle_f', 'sit_desk_f', 'talk_f', 'laugh_f', 'cheer_f', 'cheer_f_b', 'clap_f', 'lean_watch', 'shy_glance_f', 'whisper', ...(c.id === 'rhea' ? ['tuck_hair_f', 'shy_idle_f', 'lean_locker_f'] : []), ...(c.id === 'teacher' ? ['walk_f', 'present_f'] : [])] : ['idle_stand', 'idle_stand_b', 'sit_idle', 'sit_idle_b', 'sit_desk', 'talk', 'talk_cool', 'talk_excited', 'cheer_a', 'cheer_b', 'cheer_c', 'clap', 'lean_watch', 'facepalm', 'nudge', 'nod', 'touch_hair', 'pen_spin', ...(c.id === 'player' ? ['walk_cool', 'adjust_glasses', 'sit_turn_back', 'sit_desk_think', 'sit_rub_neck', 'stand_up', 'wave', 'lean_desk', 'lean_desk_side', 'pen_flick'] : [])];
    const q = this.list.flatMap(c => base(c).filter(n => this.clips.has(n) && !c._fit?.has(n)).map(n => [c, n])).sort((a, b) => (b[0].id === 'player') - (a[0].id === 'player')); const run = () => { const t = performance.now(); while (q.length && performance.now() - t < 6) { const [c, n] = q.shift(); c.fitted(n); } if (q.length) (globalThis.requestIdleCallback ?? (f => setTimeout(f, 30)))(run); }; run();
  }
  get(id) { return this.all[id]; }
  idle(c) { return c.female ? 'idle_stand_f' : Math.random() < .5 ? 'idle_stand' : 'idle_stand_b'; }
  sit(c) { return c.female ? 'sit_idle_f' : Math.random() < .5 ? 'sit_idle' : 'sit_idle_b'; }
  desk(c) { return c.female ? 'sit_desk_f' : 'sit_desk'; }
}
