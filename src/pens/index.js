// Public pens module. See docs/pens.md.
import * as THREE from 'three';
import { PENS, PEN_BY_ID } from './data.js';
import { createPen } from './models.js';
import { createPenBox } from './box.js';
import { AimGuide } from './aimGuide.js';
import { FightCore, TUNE, AI, initPhysics, planShots, axisOf, other } from './physics.js';

export { PENS, PEN_BY_ID, createPen, createPenBox, initPhysics, TUNE };

const V = (p, o = new THREE.Vector3()) => o.set(p.x, p.y ?? 0, p.z);
export const INPUT = { pickRadius: 0.045, deadZone: 0.010, pullBase: 0.115, pullControl: 0.055, sway: 0.045 };

export class PenFight {
  static async create(opts) { await initPhysics(); return new PenFight(opts); }

  constructor({ parent, center = { x: 0, y: 0.75, z: 1.6 }, halfX = 0.65, halfZ = 0.275, playerPen = 'vidya', rivalPen = 'khatak', skill = 0.55, seed = (Math.random() * 1e9) | 0, floorY = 0, obstacles = [], guide = true }) {
    this.parent = parent; this.root = new THREE.Group(); this.root.name = 'pen_fight'; this.root.position.set(center.x, center.y, center.z); parent.add(this.root);
    const local = obstacles.map(o => ({ half: o.half, pos: { x: o.pos.x - center.x, y: o.pos.y - center.y, z: o.pos.z - center.z } }));
    this.cfg = { halfX, halfZ, deskHeight: center.y - floorY, obstacles: local }; this.timeScale = 1; this.acc = 0; this.clock = 0; this.aim = null; this.handlers = {}; this.path = [];
    this.guide = guide ? new AimGuide(this.root) : null; this.#mount(playerPen, rivalPen, skill, seed);
  }

  #mount(playerPen, rivalPen, skill, seed) {
    this.playerPen = playerPen; this.rivalPen = rivalPen; this.core = new FightCore({ ...this.cfg, playerPen, rivalPen, skill, seed });
    this.playerObj = createPen(playerPen); this.rivalObj = createPen(rivalPen); this.root.add(this.playerObj, this.rivalObj); this.objs = { player: this.playerObj, rival: this.rivalObj };
    this.core.on('*', (e, d) => { const o = { ...d }; if (o.point) o.point = this.toWorld(o.point); this.#emit(e, o); }); this.#sync(1);
  }

  // ---- events
  on(ev, cb) { (this.handlers[ev] ??= new Set()).add(cb); return () => this.handlers[ev]?.delete(cb); }
  off(ev, cb) { this.handlers[ev]?.delete(cb); }
  #emit(ev, d) { for (const cb of [...(this.handlers[ev] ?? [])]) cb(d); }

  // ---- state
  get state() { return this.aim ? 'aiming' : this.core.state; }
  get turn() { return this.core.turn; }
  get nextTurn() { return this.core.nextTurn; }
  get winner() { return this.core.winner; }
  get skill() { return this.core.skill; } set skill(v) { this.core.skill = v; }
  setTurn(who) { this.core.setTurn(who); }
  toWorld(p, out = new THREE.Vector3()) { return this.root.localToWorld(V(p, out)); }

  // ---- aiming (slingshot)
  #onPlane(ray) {
    this.root.updateWorldMatrix(true, false); const r = ray.clone().applyMatrix4(this.root.matrixWorld.clone().invert()), y = this.core.pens.player.spec.radius;
    if (r.direction.y > -1e-4) return null; const t = (y - r.origin.y) / r.direction.y; return t > 0 ? { x: r.origin.x + r.direction.x * t, z: r.origin.z + r.direction.z * t } : null;
  }

  /** Where along the player's pen a pointer ray lands: {strike -1..1, dist} or null. */
  pick(ray) { const p = this.#onPlane(ray); if (!p) return null; const pen = this.core.pens.player, c = pen.cur.p, a = pen.axis, h = pen.spec.length / 2, s = (p.x - c.x) * a.x + (p.z - c.z) * a.z + pen.spec.com, k = Math.max(-h, Math.min(h, s)), q = this.#onAxis(k / h); return { strike: Math.max(-1, Math.min(1, s / (h * TUNE.strikeReach))), dist: Math.hypot(p.x - q.x, p.z - q.z), point: p }; }
  #onAxis(k, who = 'player') { const pen = this.core.pens[who], s = k * pen.spec.length / 2 - pen.spec.com, c = pen.cur.p, a = pen.axis; return { x: c.x + a.x * s, y: c.y + a.y * s, z: c.z + a.z * s }; }

  aimStart(ray, { radius = INPUT.pickRadius } = {}) {
    if (this.core.state !== 'idle' || this.core.turn !== 'player' || this.aim) return false; const h = this.pick(ray); if (!h || h.dist > radius) return false;
    this.aim = { strike: h.strike, grab: h.point, hand: h.point, power: 0, dir: null, key: '' }; return true;
  }

  aimMove(ray) {
    const a = this.aim, p = a && this.#onPlane(ray); if (!p) return; const s = this.#onAxis(a.strike * TUNE.strikeReach), c = PEN_BY_ID[this.playerPen].control;
    // Pull is measured from where the finger went down, so a slightly missed press never adds power or turns the shot.
    const dx = a.grab.x - p.x, dz = a.grab.z - p.z, l = Math.hypot(dx, dz), max = INPUT.pullBase + INPUT.pullControl * c;
    a.power = Math.max(0, Math.min(1, (l - INPUT.deadZone) / (max - INPUT.deadZone))); a.base = l > 1e-4 ? Math.atan2(dz, dx) : a.base; const show = Math.min(l, max * 1.06) / (l || 1); a.hand = { x: s.x - dx * show, z: s.z - dz * show };
    this.#aimShot(); this.#emit('aim', { power: a.power, angle: a.angle, strike: a.strike, dir: a.dir ? new THREE.Vector3(a.dir.x, 0, a.dir.z) : null, point: this.toWorld(s) });
  }

  #aimShot() {
    const a = this.aim; if (!a || a.base === undefined) return; const c = PEN_BY_ID[this.playerPen].control, t = this.clock;
    // Nervy pens tremble when loaded up. The guide always shows exactly what will be released.
    a.angle = a.base + (Math.sin(t * 5.3) * 0.6 + Math.sin(t * 8.9 + 1.7) * 0.4) * INPUT.sway * (1 - c) * a.power * a.power; a.dir = { x: Math.cos(a.angle), y: 0, z: Math.sin(a.angle) };
  }

  #drawAim() {
    const a = this.aim; if (!this.guide) return; if (!a || !a.dir || a.power <= 0.005) { this.guide.hide(); return; }
    const spec = PEN_BY_ID[this.playerPen], key = `${a.power.toFixed(3)}|${a.angle.toFixed(3)}`; if (key !== a.key) { a.key = key; this.core.predict('player', a, this.path); }
    this.guide.show({ strike: this.#onAxis(a.strike * TUNE.strikeReach), dir: a.dir, path: this.path, power: a.power, hand: a.hand, reach: 0.10 + 0.24 * spec.control, top: spec.radius * 2 });
  }

  aimRelease() { const a = this.aim; if (!a) return false; this.aim = null; this.guide?.hide(); if (!a.dir || a.power < 0.03) return false; return this.core.flick('player', { strike: a.strike, dir: a.dir, power: a.power }); }
  aimCancel() { this.aim = null; this.guide?.hide(); }

  // ---- rival
  #plan(p) { const s = this.core.sim, k = this.#onAxis(p.strike * TUNE.strikeReach, p.who); return { ...p, dir: new THREE.Vector3(p.dir.x, 0, p.dir.z), point: this.toWorld(k) }; }
  /** Searches now (hard budget about 40 ms). */
  rivalPlan() { return this.#plan(this.core.plan('rival')); }
  /** Same search, about `ms` of work per frame. */
  async rivalPlanAsync({ ms = 4, who = 'rival', skill = this.core.skill } = {}) {
    const c = this.core, g = planShots(c.ghost, c.snapshot(), who, skill, c.rng, c.heat); let r;
    for (;;) { const t = performance.now(); do { r = g.next(false); } while (!r.done && performance.now() - t < ms); if (r.done) return this.#plan(r.value); await new Promise(f => setTimeout(f, 8)); if (c !== this.core || this.disposed) return null; }
  }
  /** Telegraph for the rival: draws the same guide for a plan, k 0..1 ramps the pull. Pass null to hide. */
  showPlan(plan, k = 1) {
    if (!this.guide) return; if (!plan) { this.planShown = null; this.guide.hide(); return; } const shot = { strike: plan.strike, dir: plan.dir, power: Math.max(0.02, plan.power * k) }; this.core.predict('rival', shot, this.path); this.planShown = plan;
    this.guide.show({ strike: this.#onAxis(plan.strike * TUNE.strikeReach, 'rival'), dir: plan.dir, path: this.path, power: shot.power, reach: 0.08, top: PEN_BY_ID[this.rivalPen].radius * 2 });
  }
  rivalFlick(plan) { this.planShown = null; this.guide?.hide(); return this.core.flick('rival', { strike: plan.strike ?? 0, dir: plan.dir, power: plan.power }); }

  // ---- camera helpers
  isCritical() { return this.core.isCritical(); }
  /** THREE.Vector3 in world space with extra fields .kind ('hit'|'edge'|'approach'|'moving'|'fall'|'rest') and .who. */
  getCinematicFocus(out = new THREE.Vector3()) { const f = this.core.focus(); this.toWorld(f.point, out); out.kind = f.kind; out.who = f.who; return out; }

  // ---- loop
  update(dt) {
    this.clock += dt; const c = this.core, h = c.sim.dt;
    if (c.busy) { this.acc = Math.min(this.acc + Math.min(dt, 0.1) * this.timeScale, 24 * h); while (this.acc >= h) { this.acc -= h; c.step(); if (!c.busy) { this.acc = 0; break; } } this.#sync(c.busy ? this.acc / h : 1); } else { this.acc = 0; this.#sync(1); }
    if (this.aim) { this.#aimShot(); this.#drawAim(); }
    this.guide?.update(dt);
  }

  #sync(k) { for (const w of ['player', 'rival']) { const { prev: a, cur: b } = this.core.pens[w], o = this.objs[w]; o.position.set(a.p.x + (b.p.x - a.p.x) * k, a.p.y + (b.p.y - a.p.y) * k, a.p.z + (b.p.z - a.p.z) * k); o.quaternion.set(a.q.x, a.q.y, a.q.z, a.q.w).slerp(Q.set(b.q.x, b.q.y, b.q.z, b.q.w), k); } }

  /** New round. Optionally swaps pens or skill. Listeners stay. */
  reset({ playerPen = this.playerPen, rivalPen = this.rivalPen, skill = this.core.skill } = {}) {
    this.aimCancel(); this.acc = 0; this.timeScale = 1;
    if (playerPen !== this.playerPen || rivalPen !== this.rivalPen) { const s = (this.core.rng() * 1e9) | 0; this.playerObj.removeFromParent(); this.rivalObj.removeFromParent(); this.core.dispose(); this.#mount(playerPen, rivalPen, skill, s); } else { this.core.skill = skill; this.core.reset(); this.#sync(1); }
  }

  dispose() { this.disposed = true; this.aim = null; this.guide?.dispose(); this.root.removeFromParent(); this.core.dispose(); this.handlers = {}; }
}
const Q = new THREE.Quaternion();
