// Pen fight simulation. Rapier only: importable in node, no DOM and no three.js.
// The world runs in centimetres and grams because millimetre pens in metres sit below the solver's comfort zone.
import RAPIER from '@dimforge/rapier3d-compat';
import { PEN_BY_ID, inertia } from './data.js';

export const TUNE = {
  hz: 240, ghostHz: 120,
  gravity: 9.81,
  deskThickness: 0.030, deskEdge: 0.003,
  deskFriction: 1.0, deskRestitution: 0.27,      // both multiplied by the pen's own value
  floorFriction: 1.35, floorRestitution: 0.52,
  rollingDecel: 95,                              // rad/s^2 taken off axial spin while a pen lies on the desk
  spinDrag: 1.6,                                 // 1/s, yaw spin loss on the desk (felt-like drag of a flat pen)
  ramp: [0.60, 0.80, 1.05, 1.15],                    // launch speed by flick number in the round, both players: opening shoves, then real blows. The last value repeats
  minLaunch: 0.12,                               // fraction of maxSpeed at zero power
  strikeReach: 0.92,                             // strike = +-1 maps to this fraction of the half length
  slice: 0.0018,                                 // longest relative travel per solver slice near contact, metres
  settleSpeed: 0.010, settleSpin: 0.35, settleTime: 0.12, maxShotTime: 7,
  fallDepth: 0.010, edgeMargin: 0.022, hitMinSpeed: 0.03,
  startX: 0.03,                                  // sideways offset of each pen from the centre line, metres, in opposite directions
  startZ: 0.24,                                  // starting |z| as a fraction of halfZ
};

const S = 100, G = 1000;                          // m -> cm, kg -> g
const other = w => (w === 'player' ? 'rival' : 'player');
export const WHO = ['player', 'rival'];
export { other };

let ready;
export const initPhysics = () => (ready ??= RAPIER.init());

export function rngFrom(seed = 1) {
  let a = (seed >>> 0) || 1;
  const f = () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  f.gauss = () => Math.sqrt(-2 * Math.log(1 - f())) * Math.cos(6.283185307 * f());
  return f;
}

// small quaternion helpers on plain {x,y,z,w}
export const axisOf = (q, out = {}) => { out.x = 1 - 2 * (q.y * q.y + q.z * q.z); out.y = 2 * (q.x * q.y + q.w * q.z); out.z = 2 * (q.x * q.z - q.w * q.y); return out; };
const qMul = (a, b) => ({ x: a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y, y: a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x, z: a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w, w: a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z });
export const poseQuat = (yaw, roll) => qMul({ x: 0, y: Math.sin(yaw / 2), z: 0, w: Math.cos(yaw / 2) }, { x: Math.sin(roll / 2), y: 0, z: 0, w: Math.cos(roll / 2) });

/** Closest points of two pen axes. Returns {point, dist}. All in the units of the input. */
function closestAxes(pa, da, ha, pb, db, hb) {
  const rx = pa.x - pb.x, ry = pa.y - pb.y, rz = pa.z - pb.z;
  const b = da.x * db.x + da.y * db.y + da.z * db.z, d = da.x * rx + da.y * ry + da.z * rz, e = db.x * rx + db.y * ry + db.z * rz;
  const den = 1 - b * b, c = (v, h) => Math.max(-h, Math.min(h, v));
  let s = den > 1e-5 ? c((b * e - d) / den, ha) : 0;
  const t = c(b * s + e, hb); s = c(b * t - d, ha);
  const ax = pa.x + da.x * s, ay = pa.y + da.y * s, az = pa.z + da.z * s, bx = pb.x + db.x * t, by = pb.y + db.y * t, bz = pb.z + db.z * t;
  return { point: { x: (ax + bx) / 2, y: (ay + by) / 2, z: (az + bz) / 2 }, dist: Math.hypot(ax - bx, ay - by, az - bz) };
}

/**
 * One desk, two pens. `ghost: true` builds the light version used for look-ahead (no floor, half step rate, no events).
 * Local frame: origin on the desk surface centre, +Z towards the player. Metres in, metres out.
 */
export class PenSim {
  constructor({ halfX = 0.65, halfZ = 0.275, deskHeight = 0.75, playerPen, rivalPen, ghost = false, obstacles = [] }) {
    this.halfX = halfX; this.halfZ = halfZ; this.ghost = ghost; this.deskHeight = deskHeight;
    this.dt = 1 / (ghost ? TUNE.ghostHz : TUNE.hz);
    const w = this.world = new RAPIER.World({ x: 0, y: -TUNE.gravity * S, z: 0 });
    w.timestep = this.dt; w.numSolverIterations = ghost ? 2 : 4; w.maxCcdSubsteps = ghost ? 1 : 3; w.lengthUnit = 2;
    this.queue = ghost ? null : new RAPIER.EventQueue(true);
    this.surf = new Map();
    const M = RAPIER.CoefficientCombineRule.Multiply;
    const fixed = (desc, name, fr, re) => { const c = w.createCollider(desc.setFriction(fr).setRestitution(re).setFrictionCombineRule(M).setRestitutionCombineRule(M)); this.surf.set(c.handle, name); return c; };
    const e = TUNE.deskEdge * S, ht = TUNE.deskThickness * S / 2;
    fixed((ghost ? RAPIER.ColliderDesc.cuboid(halfX * S - e / 2, ht, halfZ * S - e / 2) : RAPIER.ColliderDesc.roundCuboid(halfX * S - e, ht - e, halfZ * S - e, e)).setTranslation(0, -ht, 0), 'desk', TUNE.deskFriction, TUNE.deskRestitution);
    if (!ghost) {
      fixed(RAPIER.ColliderDesc.cuboid(600, 20, 600).setTranslation(0, -deskHeight * S - 20, 0), 'floor', TUNE.floorFriction, TUNE.floorRestitution);
      for (const o of obstacles) fixed(RAPIER.ColliderDesc.cuboid(o.half.x * S, o.half.y * S, o.half.z * S).setTranslation(o.pos.x * S, o.pos.y * S, o.pos.z * S), 'furniture', 1, 0.5);
    }
    this.pens = { player: this.#makePen('player', playerPen), rival: this.#makePen('rival', rivalPen) };
    this.time = 0;
  }

  #makePen(who, id) {
    const spec = PEN_BY_ID[id]; if (!spec) throw new Error('Unknown pen ' + id);
    const M = RAPIER.CoefficientCombineRule.Multiply;
    const [ia, it] = inertia(spec), k = G * S * S;
    const body = this.world.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setCanSleep(false).setCcdEnabled(!this.ghost)
      .setAdditionalMassProperties(spec.massKg * G, { x: 0, y: 0, z: 0 }, { x: ia * k, y: it * k, z: it * k }, { x: 0, y: 0, z: 0, w: 1 }));
    const add = (x0, x1, y, r) => {
      const c = this.world.createCollider(RAPIER.ColliderDesc.capsule(Math.max(0.01, (x1 - x0) / 2 - r) * S, r * S)
        .setRotation({ x: 0, y: 0, z: Math.SQRT1_2, w: Math.SQRT1_2 }).setTranslation(((x0 + x1) / 2 - spec.com) * S, y * S, 0)
        .setDensity(0).setFriction(spec.friction).setRestitution(spec.restitution).setFrictionCombineRule(M).setRestitutionCombineRule(M)
        .setActiveEvents(this.ghost ? 0 : RAPIER.ActiveEvents.COLLISION_EVENTS), body);
      this.surf.set(c.handle, who);
    };
    const cap = (x0, x1, r) => { const h = (x1 - x0) / 2; if (h < r) throw new Error('segment too short: ' + id); add(x0, x1, 0, r); };
    for (const [x0, x1, r] of spec.segs) cap(x0, x1, r);
    const [cx0, cx1, top, cw] = spec.clip; add(cx0, cx1, top - cw / 2, cw / 2);
    const mk = () => ({ p: { x: 0, y: 0, z: 0 }, q: { x: 0, y: 0, z: 0, w: 1 }, v: { x: 0, y: 0, z: 0 }, w: { x: 0, y: 0, z: 0 } });
    return { who, spec, body, cur: mk(), prev: mk(), fallen: false, margin: 1, speed: 0, spin: 0, axis: { x: 1, y: 0, z: 0 }, knockT: -1, it: it, m: spec.massKg };
  }

  #read(pen) {
    const { p, q, v, w } = pen.cur, b = pen.body;
    b.translation(p); b.rotation(q); b.linvel(v); b.angvel(w);
    p.x /= S; p.y /= S; p.z /= S; v.x /= S; v.y /= S; v.z /= S;
    axisOf(q, pen.axis);
    pen.speed = Math.hypot(v.x, v.y, v.z); pen.spin = Math.hypot(w.x, w.y, w.z);
    pen.margin = Math.min(this.halfX - Math.abs(p.x), this.halfZ - Math.abs(p.z));
    pen.onDesk = pen.margin > -0.002 && p.y > -0.002 && p.y < 0.011;
  }

  setPose(who, { p, q, v, w }) {
    const pen = this.pens[who], b = pen.body, z = { x: 0, y: 0, z: 0 };
    b.setTranslation({ x: p.x * S, y: p.y * S, z: p.z * S }, true); b.setRotation(q, true);
    b.setLinvel(v ? { x: v.x * S, y: v.y * S, z: v.z * S } : z, true); b.setAngvel(w ?? z, true);
    pen.fallen = false; this.#read(pen); this.#copyPrev(pen);
  }

  #copyPrev(pen) { const a = pen.prev, b = pen.cur; Object.assign(a.p, b.p); Object.assign(a.q, b.q); Object.assign(a.v, b.v); Object.assign(a.w, b.w); }

  /** Lays both pens on the desk in their starting places and lets them come to rest. */
  layOut(rng = Math.random) {
    const j = a => (rng() * 2 - 1) * a, z = TUNE.startZ * this.halfZ, sx = TUNE.startX * (rng() < 0.5 ? -1 : 1);
    for (const who of WHO) {
      const pl = who === 'player', r = this.pens[who].spec.radius;
      this.setPose(who, { p: { x: (pl ? sx : -sx) + j(0.03), y: r + 0.0002, z: (pl ? z : -z) + j(0.008) }, q: poseQuat((pl ? 0 : Math.PI) + j(0.24), pl ? -0.3 : 0.3) });
    }
    for (let i = 0; i < 0.6 / this.dt; i++) { this.step(); }
    for (const who of WHO) this.freeze(who);
    this.time = 0; this.queue?.clear?.();
  }

  freeze(who) { const p = this.pens[who], z = { x: 0, y: 0, z: 0 }; p.body.setLinvel(z, true); p.body.setAngvel(z, true); this.#read(p); this.#copyPrev(p); }

  /** Launch velocity for a flick. strike -1..1 along the pen (towards +X local), dir unit vector on the desk, power 0..1. */
  launch(who, { strike = 0, dir, power }) {
    const pen = this.pens[who], { spec, axis, it, m } = pen;
    const s = strike * TUNE.strikeReach * spec.length / 2;
    const off = s - spec.com;                                   // lever arm from the centre of mass
    // The finger delivers the same energy wherever it lands, so an off-centre hit trades travel for spin.
    const flat = Math.hypot(axis.x, axis.z) || 1, ax = axis.x / flat, az = axis.z / flat;
    const cross = az * dir.x - ax * dir.z;                      // y of (axis x dir)
    const eff = 1 / Math.sqrt(1 + (m * off * off * cross * cross) / it);
    const v = spec.maxSpeed * (this.boost ?? 1) * (TUNE.minLaunch + (1 - TUNE.minLaunch) * Math.max(0, Math.min(1, power))) * eff;
    return { v: { x: dir.x * v, y: 0, z: dir.z * v }, w: { x: 0, y: m * v * off * cross / it, z: 0 } };
  }

  flick(who, shot) {
    const { v, w } = this.launch(who, shot), b = this.pens[who].body;
    b.setLinvel({ x: v.x * S, y: 0, z: v.z * S }, true); b.setAngvel(w, true); this.#read(this.pens[who]);
  }

  step(onContact) {
    const { player: a, rival: b } = this.pens, dt = this.dt;
    for (const pen of [a, b]) {
      this.#copyPrev(pen);
      if (!pen.onDesk) continue;
      // Rolling resistance and yaw drag: hard-body contact alone would let a round pen roll for ever.
      const { w } = pen.cur, ax = pen.axis, roll = w.x * ax.x + w.y * ax.y + w.z * ax.z;
      const cut = Math.sign(roll) * Math.min(Math.abs(roll), TUNE.rollingDecel * dt), yaw = 1 - TUNE.spinDrag * dt;
      if (roll || w.y) pen.body.setAngvel({ x: w.x - ax.x * cut, y: (w.y - ax.y * cut) * yaw, z: w.z - ax.z * cut }, true);
    }
    // Pens are 9 mm thick and a fast one covers 13 mm in a step, so the last approach is cut into slices of about 2 mm.
    const rel = Math.hypot(a.cur.v.x - b.cur.v.x, a.cur.v.y - b.cur.v.y, a.cur.v.z - b.cur.v.z) + (a.spin * a.spec.length + b.spin * b.spec.length) / 2, reach = rel * dt;
    const n = reach > TUNE.slice && this.contactPoint().dist - a.spec.radius - b.spec.radius < reach * 1.1 ? Math.min(this.ghost ? 8 : 12, Math.ceil(reach / TUNE.slice)) : 1;
    if (n !== this.n) this.world.timestep = dt / (this.n = n);
    for (let i = 0; i < n; i++) { this.world.step(this.queue ?? undefined); if (this.queue) this.queue.drainCollisionEvents((h1, h2, started) => onContact?.(this.surf.get(h1), this.surf.get(h2), started)); }
    this.time += dt;
    this.#read(a); this.#read(b);
  }

  contactPoint() { const { player: a, rival: b } = this.pens, h = p => p.spec.length / 2 - p.spec.radius; return closestAxes(a.cur.p, a.axis, h(a), b.cur.p, b.axis, h(b)); }

  /** Copies the resting poses of another sim (used by the ghost world). */
  copyFrom(sim) { for (const who of WHO) { const s = sim.pens[who]; this.setPose(who, { p: s.cur.p, q: s.cur.q }); } }

  dispose() { this.queue?.free(); this.world.free(); }
}

/** Runs a flick to its end in the ghost world. Returns resting margins and who fell; optionally the path of the flicked pen. */
export function rollout(ghost, start, who, shot, path) {
  for (const w of WHO) ghost.setPose(w, start[w]);
  ghost.flick(who, shot);
  const me = ghost.pens[who], he = ghost.pens[other(who)], end = Math.round(2.6 / ghost.dt);
  let myOff = false, hisOff = false, hitAt = -1, quiet = 0;
  if (path) path.length = 0;
  for (let i = 0; i < end; i++) {
    ghost.step();
    if (hitAt < 0 && Math.hypot(he.cur.v.x, he.cur.v.z) > 0.025) { hitAt = i; if (path) { path.hit = ghost.contactPoint().point; path.hitIndex = path.length; } }
    if (path) { path.push({ x: me.cur.p.x, z: me.cur.p.z, yaw: Math.atan2(-me.axis.z, me.axis.x), off: me.margin < 0 }); if (hitAt >= 0 && i > hitAt + 40) break; }
    myOff ||= me.margin < -0.003; hisOff ||= he.margin < -0.003;
    if (path) { if (me.cur.p.y < -0.05 || me.speed < 0.02 && i > 8) break; continue; }
    if (myOff && (hisOff || hitAt < 0 || he.speed < 0.08)) break;
    if (hisOff && (me.speed < 0.25 && me.margin > 0.03)) break;
    if (me.speed < 0.03 && he.speed < 0.03 && me.spin < 1.5 && he.spin < 1.5) { if (++quiet > 3) break; } else quiet = 0;
  }
  return { myOff, hisOff, hit: hitAt >= 0, myMargin: me.margin, hisMargin: he.margin, mine: me.cur.p, his: he.cur.p };
}

const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), lerp = (a, b, t) => a + (b - a) * t;

export const AI = {
  candidates: skill => Math.round(lerp(12, 34, skill)), refine: skill => Math.round(lerp(0, 8, clamp((skill - 0.3) / 0.6, 0, 1))),
  angleErr: skill => 0.2 * Math.pow(1 - skill, 1.15) + 0.004, powerErr: skill => lerp(0.24, 0.02, skill), strikeErr: skill => lerp(0.26, 0.03, skill),
  budgetMs: 28, heatFrom: 2, heatSpan: 3,                  // flicks in the round before the AI starts to take risks, and how fast
};

/** `heat` 0..1 rises in a long round: the player cares more about pushing and less about staying safe, so stalemates break. */
function score(r, heat = 0) {
  if (r.myOff && r.hisOff) return -70;                      // the one who flicked loses when both go
  if (r.myOff) return -100;
  if (r.hisOff) return 80 + Math.min(r.myMargin, 0.12) * 300;   // a knockout, best with room to spare
  const reach = lerp(0.2, 0.3, heat), danger = m => 1 - clamp(m / reach, 0, 1);   // how exposed a pen is, 0 centre .. 1 edge
  return (r.hit ? 6 : -14) + danger(r.hisMargin) * lerp(44, 90, heat) - danger(r.myMargin) * lerp(30, 16, heat);
}

/** Generator so that the same search can run at once or be spread over frames. Yields after every rollout; send `true` back in to
 * stop searching early. Returns the plan. */
export function* planShots(ghost, start, who, skill, rng, heat = 0) {
  const me = ghost.pens[who], he = ghost.pens[other(who)], foe = start[other(who)], mine = start[who];
  const ma = axisOf(mine.q), fa = axisOf(foe.q), ml = me.spec.length / 2, fl = he.spec.length / 2;
  const make = (strike, aim, power, twist = 0) => {
    const s = strike * TUNE.strikeReach * ml - me.spec.com, px = mine.p.x + ma.x * s, pz = mine.p.z + ma.z * s;
    const tx = foe.p.x + fa.x * aim * fl, tz = foe.p.z + fa.z * aim * fl, a = Math.atan2(tz - pz, tx - px) + twist;
    return { strike, power, angle: a, dir: { x: Math.cos(a), z: Math.sin(a) } };
  };
  const list = [], n = AI.candidates(skill);
  const run = c => { c.res = rollout(ghost, start, who, c); c.score = score(c.res, heat); return c; };
  const POW = [0.42, 0.64, 0.84, 1], STR = [0, 0.3, -0.3, 0.6, -0.6], AIM = [0, 0.3, -0.3, 0.62, -0.62];
  for (let i = 0; i < n; i++) {
    // Low discrepancy walk over strike, aim and power, with jitter so that two turns never look the same.
    list.push(run(make(STR[i % 5] + (rng() - 0.5) * 0.2, AIM[(i * 2 + (i / 5 | 0)) % 5] + (rng() - 0.5) * 0.2, clamp(POW[(i * 3 + (i / 4 | 0)) % 4] + (rng() - 0.5) * 0.14, 0.3, 1))));
    if (yield) break;
  }
  list.sort((a, b) => b.score - a.score);
  // Skilled players also ask "what if I am slightly off?" and prefer the shot that survives it.
  const ref = AI.refine(skill);
  for (let i = 0; i < ref; i++) {
    const c = list[i % 3], e = (i < 3 ? 1 : i < 6 ? -1 : 0.5) * 0.022, a = c.angle + e;
    const r = rollout(ghost, start, who, { strike: c.strike, power: clamp(c.power + e, 0.2, 1), dir: { x: Math.cos(a), z: Math.sin(a) } });
    c.acc = (c.acc ?? 0) + score(r, heat); c.n = (c.n ?? 0) + 1;
    if (yield) break;
  }
  for (const c of list) if (c.n) c.score = (c.score + c.acc) / (c.n + 1);
  list.sort((a, b) => b.score - a.score);
  // Weak players do not always see the best shot.
  const pick = list[Math.min(list.length - 1, Math.floor(Math.abs(rng.gauss()) * lerp(5, 0, Math.min(1, skill * 1.15))))];
  const steady = lerp(1.35, 0.75, me.spec.control);
  const angle = pick.angle + rng.gauss() * AI.angleErr(skill) * steady;
  return {
    who, strike: clamp(pick.strike + rng.gauss() * AI.strikeErr(skill) * steady, -1, 1), power: clamp(pick.power + rng.gauss() * AI.powerErr(skill) * steady, 0.15, 1),
    angle, dir: { x: Math.cos(angle), y: 0, z: Math.sin(angle) }, score: pick.score, expected: pick.res.hisOff && !pick.res.myOff ? 'knockout' : pick.res.hit ? 'push' : 'position',
  };
}

/**
 * Rules, events and turn state on top of PenSim. No rendering. PenFight (index.js) wraps this one.
 * Events: turn aim flick hit bounce edge fall settle round (see docs/pens.md). Points are in the local desk frame here.
 */
export class FightCore {
  static async create(opts) { await initPhysics(); return new FightCore(opts); }
  constructor({ playerPen, rivalPen, skill = 0.55, seed = 1, halfX, halfZ, deskHeight, obstacles }) {
    this.opts = { halfX, halfZ, deskHeight, obstacles }; this.skill = skill; this.rng = rngFrom(seed);
    this.sim = new PenSim({ ...this.opts, playerPen, rivalPen }); this.ghost = new PenSim({ ...this.opts, playerPen, rivalPen, ghost: true });
    this.handlers = {}; this.turn = null; this.reset();
  }

  on(ev, cb) { (this.handlers[ev] ??= new Set()).add(cb); return () => this.handlers[ev].delete(cb); }
  emit(ev, d) { for (const cb of [...(this.handlers[ev] ?? [])]) cb(d); for (const cb of [...(this.handlers['*'] ?? [])]) cb(ev, d); }

  get pens() { return this.sim.pens; }
  get nextTurn() { return this.lastFlicker ? other(this.lastFlicker) : this.turn ?? 'player'; }

  get heat() { return clamp((this.flicks - AI.heatFrom) / AI.heatSpan, 0, 1); }

  reset() {
    this.state = 'idle'; this.flicks = 0; this.lastFlicker = null; this.shotTime = 0; this.quiet = 0; this.touching = 0; this.hitWin = null; this.lastSep = -1; this.lastHit = null; this.hits = 0;
    this.edgeSeen = {}; this.floorTime = 0; this.winner = null; this.turn = null;
    this.sim.layOut(this.rng); this.#ramp();
  }

  /** Launch speeds grow over the first flicks of a round. The aim guide and the AI read the same value, so they always tell the truth. */
  #ramp() { this.sim.boost = this.ghost.boost = TUNE.ramp[Math.min(this.flicks, TUNE.ramp.length - 1)]; }

  setTurn(who) { if (this.turn === who || this.state === 'over') return; this.turn = who; this.emit('turn', { who }); }

  snapshot() { const g = p => ({ p: { ...p.cur.p }, q: { ...p.cur.q } }); return { player: g(this.pens.player), rival: g(this.pens.rival) }; }

  flick(who, shot) {
    if (this.state === 'moving' || this.state === 'over') return false;
    this.sim.flick(who, shot);
    this.state = 'moving'; this.flicks++; this.lastFlicker = who; this.turn = who; this.shotTime = 0; this.quiet = 0; this.edgeSeen = {}; this.hitWin = null; this.lastHit = null; this.hits = 0;
    this.emit('flick', { who, power: shot.power, strike: shot.strike ?? 0, dir: shot.dir });
    return true;
  }

  plan(who = 'rival', skill = this.skill) {
    const g = planShots(this.ghost, this.snapshot(), who, skill, this.rng, this.heat), t0 = performance.now();
    let r; do { r = g.next(performance.now() - t0 > (this.budgetMs ?? AI.budgetMs)); } while (!r.done); return r.value;
  }

  predict(who, shot, path = []) { rollout(this.ghost, this.snapshot(), who, shot, path); return path; }

  #contact = (a, b, started) => {
    const pa = a === 'player' || a === 'rival', pb = b === 'player' || b === 'rival';
    if (pa && pb) {
      if (started) {
        if (this.touching++ === 0 && !this.hitWin && this.sim.time - this.lastSep > 0.03) {
          const h = this.pens[other(this.lastFlicker ?? 'player')];
          this.hitWin = { pen: h, v0: { ...h.prev.v }, n: 0, best: 0, still: 0, point: this.sim.contactPoint().point };
        }
      } else if (--this.touching <= 0) { this.touching = 0; this.lastSep = this.sim.time; }
    } else if (started && this.state !== 'idle') {
      const pen = this.pens[pa ? a : b], surface = pa ? b : a, vy = -pen.prev.v.y;
      if (vy > 0.12 && this.sim.time - pen.knockT > 0.045) { pen.knockT = this.sim.time; this.emit('bounce', { who: pen.who, surface, impulse: vy * pen.m, speed: vy, point: { ...pen.cur.p } }); }
    }
  };

  /** One fixed step. */
  step() {
    const sim = this.sim, { player, rival } = this.pens; sim.step(this.#contact); this.shotTime += sim.dt;
    if (this.hitWin) {
      const h = this.hitWin, v = h.pen.cur.v, dv = Math.hypot(v.x - h.v0.x, v.y - h.v0.y, v.z - h.v0.z); h.n++;
      if (dv > h.best * 1.02 + 0.004) { h.best = dv; h.still = 0; h.point = sim.contactPoint().point; } else h.still++;
      if ((h.best > TUNE.hitMinSpeed && h.still >= 2) || h.n > 14) {
        this.hitWin = null;
        if (h.best > TUNE.hitMinSpeed) { this.hits++; this.lastHit = { impulse: h.best * h.pen.m, speed: h.best, strength: Math.min(1, h.best / 1.1), point: h.point, time: sim.time, first: this.hits === 1 }; this.emit('hit', this.lastHit); }
      }
    }
    for (const pen of [player, rival]) {
      if (pen.fallen) continue;
      const { who, margin } = pen;
      if (this.state === 'moving' && !this.edgeSeen[who] && pen.onDesk && margin < TUNE.edgeMargin && pen.speed < 0.7 && (pen.speed > 0.02 || this.#moved(pen))) { this.edgeSeen[who] = true; this.emit('edge', { who, margin, point: this.edgePoint(pen) }); }
      if (pen.cur.p.y < -TUNE.fallDepth) { pen.fallen = true; this.emit('fall', { who, point: { ...pen.cur.p } }); }
    }
    if (this.state === 'moving') {
      // A pen see-sawing on the rim gets a couple of seconds of suspense, then friction wins.
      if (this.shotTime > 2.5) for (const p of [player, rival]) if (!p.fallen && p.onDesk) { const w = p.cur.w, k = 1 - 5 * sim.dt; p.body.setAngvel({ x: w.x * k, y: w.y * k, z: w.z * k }, true); }
      const rest = p => p.fallen || (p.speed < TUNE.settleSpeed && p.spin < TUNE.settleSpin);
      this.quiet = rest(player) && rest(rival) ? this.quiet + sim.dt : 0;
      if (this.quiet > TUNE.settleTime || this.shotTime > TUNE.maxShotTime) this.#settle();
    } else this.floorTime += sim.dt;
  }

  #moved(pen) { return pen.who === this.lastFlicker || this.hits > 0; }

  #settle() {
    const { player, rival } = this.pens;
    // Stop the clock on pens that are still up; a pen already in the air decides the round by falling, not here.
    for (const p of [player, rival]) if (!p.fallen) this.sim.freeze(p.who);
    this.#ramp();
    const a = player.fallen, b = rival.fallen;
    if (a || b) { this.state = 'over'; this.floorTime = 0; this.winner = a && b ? other(this.lastFlicker) : a ? 'rival' : 'player'; } else this.state = 'idle';
    this.emit('settle', { who: this.lastFlicker, next: this.state === 'over' ? null : other(this.lastFlicker) });
    if (this.winner && this.state === 'over') this.emit('round', { winner: this.winner, both: a && b, by: this.lastFlicker });
  }

  /** True while there is something to simulate (a shot, or a fallen pen still rattling on the floor). */
  get busy() { return this.state === 'moving' || (this.state === 'over' && this.floorTime < 6 && [this.pens.player, this.pens.rival].some(p => p.fallen && (p.speed > 0.01 || p.spin > 0.3 || this.floorTime < 0.3))); }

  /** Point of the desk rim closest to where this pen would go over. */
  edgePoint(pen) {
    const { x, y, z } = pen.cur.p, sx = this.sim.halfX - Math.abs(x), sz = this.sim.halfZ - Math.abs(z);
    return sx < sz ? { x: Math.sign(x) * this.sim.halfX, y, z } : { x, y, z: Math.sign(z) * this.sim.halfZ };
  }

  /** Something worth slowing time for: a fast approach about to connect, a fresh heavy hit, or a pen on its way over the edge. */
  isCritical() {
    if (this.state !== 'moving') return false;
    const { player: a, rival: b } = this.pens, T = this.sim.time;
    if (this.lastHit && T - this.lastHit.time < 0.12 && this.lastHit.speed > 0.35) return true;
    for (const p of [a, b]) {
      if (p.fallen) continue;
      const { x, z } = p.cur.p, v = p.cur.v, out = sx => Math.max(0, sx), t = Math.min(out(v.x * Math.sign(x)) > 0.03 ? (this.sim.halfX - Math.abs(x)) / (v.x * Math.sign(x)) : 9, out(v.z * Math.sign(z)) > 0.03 ? (this.sim.halfZ - Math.abs(z)) / (v.z * Math.sign(z)) : 9);
      if (p.margin < 0.045 && t < 0.35 || p.margin < 0.012 && p.speed > 0.015) return true;
    }
    if (!this.hits) {
      const c = this.sim.contactPoint(), gap = c.dist - a.spec.radius - b.spec.radius, va = a.cur.v, vb = b.cur.v;
      const dx = b.cur.p.x - a.cur.p.x, dz = b.cur.p.z - a.cur.p.z, d = Math.hypot(dx, dz) || 1, close = ((va.x - vb.x) * dx + (va.z - vb.z) * dz) / d;
      if (close > 0.5 && gap > 0 && gap / close < 0.07) return true;
    }
    return false;
  }

  /** {point, kind, who}: where the camera should look. */
  focus() {
    const { player: a, rival: b } = this.pens, T = this.sim.time;
    if (this.state === 'moving') {
      if (this.lastHit && T - this.lastHit.time < 0.16) return { point: this.lastHit.point, kind: 'hit', who: null };
      const live = [a, b].filter(p => !p.fallen && p.margin < 0.05 && (p.speed > 0.015 || p.margin < 0.012)).sort((p, q) => p.margin - q.margin)[0];
      if (live) return { point: live.cur.p, kind: 'edge', who: live.who };
      if (!this.hits && !a.fallen && !b.fallen) return { point: this.sim.contactPoint().point, kind: 'approach', who: this.lastFlicker };
    }
    const f = [a, b].find(p => p.fallen);
    if (f && this.floorTime < 1.2) return { point: f.cur.p, kind: 'fall', who: f.who };
    const m = a.speed > b.speed ? a : b;
    if (this.state === 'moving') return { point: m.cur.p, kind: 'moving', who: m.who };
    return { point: { x: (a.cur.p.x + b.cur.p.x) / 2, y: 0.006, z: (a.cur.p.z + b.cur.p.z) / 2 }, kind: 'rest', who: null };
  }

  dispose() { this.sim.dispose(); this.ghost.dispose(); this.handlers = {}; }
}
