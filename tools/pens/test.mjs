// Headless checks for the pen simulation. `node tools/pens/test.mjs [group ...]`  Groups run in parallel child processes.
// Groups: energy tunnel rounds rules opening ai plan balance, on 3 worker processes.   Env: N (rounds per pairing in balance, default 8; use 60 for a precise matrix, about 10 minutes on a busy machine)
import { fork } from 'node:child_process'; import { fileURLToPath } from 'node:url';
import { FightCore, PenSim, initPhysics, rngFrom, TUNE, other } from '../../src/pens/physics.js';
import { PENS, inertia } from '../../src/pens/data.js';

const ids = PENS.map(p => p.id), SEP = 1e9;
const run = (f, max = 20000) => { let n = 0; while (f.busy && n++ < max) f.step(); return n; };
const randomShot = (r, minP = 0) => { const a = r() * Math.PI * 2; return { strike: r() * 2 - 1, power: minP + r() * (1 - minP), dir: { x: Math.cos(a), y: 0, z: Math.sin(a) } }; };
const atRival = (f, r, who = 'player') => { const s = f.snapshot(), a = s[who].p, b = s[other(who)].p, t = Math.atan2(b.z - a.z, b.x - a.x) + (r() - 0.5) * 0.5; return { strike: (r() * 2 - 1) * 0.6, power: 0.3 + 0.7 * r(), dir: { x: Math.cos(t), y: 0, z: Math.sin(t) } }; };
const ke = p => { const [ia, it] = inertia(p.spec), a = p.axis, w = p.cur.w, ax = w.x * a.x + w.y * a.y + w.z * a.z, v = p.cur.v; return 0.5 * p.m * (v.x ** 2 + v.y ** 2 + v.z ** 2) + 0.5 * ia * ax * ax + 0.5 * it * (w.x ** 2 + w.y ** 2 + w.z ** 2 - ax * ax) + p.m * 9.81 * p.cur.p.y; };

/** Closest approach of two barrels seen from above, leaving out the last 9 mm at each end where the pens taper to a point.
 * `inside` is false when one pen lies across the top of the other, which is fair play. */
const gap = (a, b) => {
  const ha = a.spec.length / 2 - 0.009, hb = b.spec.length / 2 - 0.009, A = a.axis, B = b.axis, P = a.cur.p, Q = b.cur.p, rx = P.x - Q.x, rz = P.z - Q.z, cl = (v, h) => Math.max(-h, Math.min(h, v));
  const bb = A.x * B.x + A.z * B.z, d = A.x * rx + A.z * rz, e = B.x * rx + B.z * rz, den = 1 - bb * bb; let s = den > 1e-6 ? cl((bb * e - d) / den, ha) : 0, t = cl(bb * s + e, hb); s = cl(bb * t - d, ha);
  const x = rx + A.x * s - B.x * t, z = rz + A.z * s - B.z * t; return { x, z, dist: Math.hypot(x, z), inside: Math.abs(s) < ha && Math.abs(t) < hb && Math.abs(P.y + A.y * s - Q.y - B.y * t) < 0.6 * (a.spec.radius + b.spec.radius) };
};

export async function match(a, b, sa, sb, seed, n, tweak) {   // n rounds, tweak: {penId: {field: value}}, first mover alternates. Returns wins of a, flicks
  for (const p of PENS) Object.assign(p, tweak?.[p.id]);
  const f = await FightCore.create({ playerPen: a, rivalPen: b, seed }); f.budgetMs = SEP; let win = 0, flicks = 0, own = 0, unfinished = 0, one = 0, longest = 0; const len = [];
  for (let i = 0; i < n; i++) {
    f.reset(); let who = i % 2 ? 'rival' : 'player', k = 0;
    while (f.state !== 'over' && k < 120) { k++; f.flick(who, f.plan(who, who === 'player' ? sa : sb)); while (f.state === 'moving') f.step(); who = other(who); }
    flicks += k; len.push(k); longest = Math.max(longest, k); if (f.state !== 'over') { unfinished++; win += 0.5; continue; } if (k === 1) one++; if (f.winner === 'player') win++; if (f.winner !== f.lastFlicker) own++;
  }
  f.dispose(); return { win, n, flicks, own, unfinished, one, longest, len };
}

const groups = {
  async energy() {
    TUNE.ramp = [Math.max(...TUNE.ramp)];                    // every flick at the hardest launch of the game
    const r = rngFrom(11), f = await FightCore.create({ playerPen: 'vidya', rivalPen: 'vidya', seed: 1 }); let worst = 0, worstUp = 0, bad = 0, n = 0; f.dispose();
    for (const id of ids) {
      const g = await FightCore.create({ playerPen: id, rivalPen: ids[(ids.indexOf(id) + 3) % 8], seed: 5 });
      for (let i = 0; i < 40; i++) {
        g.reset(); g.flick('player', atRival(g, r)); const { player, rival } = g.pens; const e0 = ke(player) + ke(rival); let e = e0;
        while (g.busy) { g.step(); const t = ke(player) + ke(rival); worst = Math.max(worst, (t - e0) / e0); worstUp = Math.max(worstUp, player.cur.p.y, rival.cur.p.y); if (!Number.isFinite(t) || t > e0 * 1.03 + 2e-6) { bad++; break; } e = t; } n++;
      }
      g.dispose();
    }
    return { ok: bad === 0, flicks: n, energyGains: bad, worstGainPct: +(worst * 100).toFixed(2), highestPenMetres: +worstUp.toFixed(3) };
  },
  async tunnel() {
    TUNE.ramp = [Math.max(...TUNE.ramp)];
    const r = rngFrom(+(process.env.SEED ?? 21)); let n = 0, desk = 0, pen = 0, floor = 0, deepest = 0; if (process.env.NOSLICE) TUNE.slice = 1;   // NOSLICE=1 shows that the check does catch tunnelling
    for (let i = 0; i < 8; i++) for (const j of [(i + 1) % 8, (i + 5) % 8]) {
      const f = await FightCore.create({ playerPen: ids[i], rivalPen: ids[j], seed: i * 9 + j });
      for (let k = 0; k < 40; k++) {
        f.reset(); const { player, rival } = f.pens; let through = false; const s = k % 4 ? atRival(f, r) : randomShot(r); if (k % 2) s.power = 1;
        let was = gap(player, rival); f.flick('player', s); n++;
        while (f.busy) {
          // Through = the barrels cross, or swap sides within one step.
          f.step(); const g = gap(player, rival); if (player.onDesk && rival.onDesk) { if (g.inside && g.dist < 0.0005 || g.inside && was.inside && g.dist < 0.02 && was.dist < 0.02 && g.x * was.x + g.z * was.z < 0) through = true; } was = g;
          for (const p of [player, rival]) { if (p.margin > 0.004 && p.cur.p.y < 0.0005 && p.cur.p.y > -TUNE.deskThickness) desk++; if (p.cur.p.y < -0.75) floor++; deepest = Math.min(deepest, p.margin > 0.01 && p.cur.p.y > -0.03 ? p.cur.p.y : 0); }
        }
        if (through) pen++;
      }
      f.dispose();
    }
    return { ok: !desk && !pen && !floor, flicks: n, throughDesk: desk, throughPen: pen, throughFloor: floor, noSlicing: !!process.env.NOSLICE || undefined };
  },
  async rounds() {
    const r = rngFrom(31); let rounds = 0, flicks = 0, errs = [], longest = 0;
    for (let i = 0; i < 12; i++) {
      const f = await FightCore.create({ playerPen: ids[i % 8], rivalPen: ids[(i * 3 + 1) % 8], seed: i + 1 }); let log = []; f.on('*', (e, d) => log.push([e, d]));
      for (let k = 0; k < 12; k++) {
        f.reset(); log = []; let who = k % 2 ? 'rival' : 'player', c = 0;
        while (f.state !== 'over' && c < 200) {
          c++; const at = log.length; f.setTurn(who); f.setTurn(who); if (!f.flick(who, atRival(f, r, who))) errs.push('flick refused'); if (f.flick(who, atRival(f, r, who))) errs.push('double flick accepted'); run(f); longest = Math.max(longest, f.shotTime);
          const cnt = e => log.slice(at).filter(x => x[0] === e).length;
          if (cnt('turn') !== 1 || cnt('flick') !== 1 || cnt('settle') !== 1 || cnt('round') > 1) errs.push(`turn ${cnt('turn')} flick ${cnt('flick')} settle ${cnt('settle')} round ${cnt('round')}`);
          for (const w of ['player', 'rival']) if (log.slice(at).filter(x => x[0] === 'edge' && x[1].who === w).length > 1) errs.push('edge twice');
          who = other(who);
        }
        const falls = log.filter(x => x[0] === 'fall').map(x => x[1].who), ends = log.filter(x => x[0] === 'round');
        if (f.state !== 'over') errs.push('round did not end'); if (ends.length !== 1) errs.push('round fired ' + ends.length); if (new Set(falls).size !== falls.length || !falls.length) errs.push('falls ' + falls);
        rounds++; flicks += c;
      }
      f.dispose();
    }
    return { ok: !errs.length, rounds, randomFlicksPerRound: +(flicks / rounds).toFixed(1), longestShotSec: +longest.toFixed(2), errs: errs.slice(0, 5) };
  },
  async rules() {
    const errs = [], f = await FightCore.create({ playerPen: 'vidya', rivalPen: 'jhakaas', seed: 4 }); const poseAt = (who, x, z) => { const y = f.pens[who].spec.radius; f.sim.setPose(who, { p: { x, y, z }, q: { x: 0, y: 0, z: 0, w: 1 } }); };
    // both off: whoever flicked loses. One pen is already tipping over the rim while the other is flicked off.
    let both = 0; for (const [who, ang] of [['player', -Math.PI / 2], ['rival', -Math.PI / 2]]) { f.reset(); let end; const off = f.on('round', d => end = d); poseAt(who, -0.2, -0.2); poseAt(other(who), 0.2, -0.281); f.flick(who, { strike: 0, power: 1, dir: { x: Math.cos(ang), y: 0, z: Math.sin(ang) } }); run(f); off(); if (end?.both) { both++; if (end.winner !== other(who)) errs.push('both-off winner wrong'); } else errs.push('expected both off, got ' + JSON.stringify(end)); }
    // own pen off
    f.reset(); let end; f.on('round', d => end = d); f.flick('player', { strike: 0, power: 1, dir: { x: 0, y: 0, z: 1 } }); run(f); if (end?.winner !== 'rival') errs.push('own pen off');
    f.flick('rival', { strike: 0, power: 1, dir: { x: 0, y: 0, z: 1 } }) && errs.push('flick accepted after round');
    // reset
    f.reset(); const s = f.snapshot(); if (f.state !== 'idle' || f.pens.player.fallen || Math.abs(s.player.p.y - 0.0048) > 0.002 || [s.player.p.z, -s.rival.p.z].some(z => Math.abs(z - TUNE.startZ * 0.275) > 0.012)) errs.push('reset ' + JSON.stringify(s));
    // resting pens do not creep
    const before = f.snapshot(); for (let i = 0; i < 480; i++) f.sim.step(); const after = f.snapshot(), creep = Math.max(...['player', 'rival'].map(w => Math.hypot(after[w].p.x - before[w].p.x, after[w].p.z - before[w].p.z))); if (creep > 0.0005) errs.push('creep ' + creep);
    // a teetering pen: centre of mass 2 mm inside the edge stays, 3 mm outside falls
    for (const [z, falls] of [[0.264, false], [0.279, true]]) { f.reset(); f.sim.setPose('player', { p: { x: 0, y: 0.0052, z }, q: { x: 0, y: Math.SQRT1_2, z: 0, w: Math.SQRT1_2 } }); for (let i = 0; i < 720; i++) f.sim.step(); const y = f.pens.player.cur.p.y; if ((y < -0.02) !== falls) errs.push(`teeter z ${z} y ${y}`); }
    // spin: off-centre strike spins and travels less
    f.reset(); const perp = { x: 0, y: 0, z: -1 }, c = f.sim.launch('player', { strike: 0.02, power: 1, dir: perp }), e = f.sim.launch('player', { strike: 1, power: 1, dir: perp }); if (!(Math.abs(e.w.y) > 15 && Math.abs(e.v.z) < Math.abs(c.v.z) * 0.75)) errs.push('spin');
    // momentum: conserved through the hit, and a heavy pen moves a light one far more than the reverse at the same speed
    const shove = async (a, b) => {
      const g = await FightCore.create({ playerPen: a, rivalPen: b, seed: 2 }), A = g.pens.player, B = g.pens.rival, id = { x: 0, y: 0, z: 0, w: 1 }, r = { gain: 0, kept: 1 };
      for (let k = 0; k < 12; k++) {
        g.reset(); g.sim.setPose('player', { p: { x: 0, y: A.spec.radius, z: 0.05 + k * 0.0013 }, q: id }); g.sim.setPose('rival', { p: { x: 0, y: B.spec.radius, z: -0.05 }, q: id }); g.flick('player', { strike: 0, power: 1, dir: perp });
        let pre = 0, top = 0; for (let i = 0; i < 120; i++) { const u = -A.cur.v.z; g.step(); const v = -B.cur.v.z; if (v < 0.05) continue; if (!pre) { pre = u; r.kept = Math.min(r.kept, (A.spec.massKg * -A.cur.v.z + B.spec.massKg * v) / (A.spec.massKg * u)); } top = Math.max(top, v); }
        r.gain += top / pre / 12;
      }
      g.dispose(); return r;
    };
    const hl = await shove('rajwada', 'neelam'), lh = await shove('neelam', 'rajwada'), kept = Math.min(hl.kept, lh.kept);
    if (kept < 0.95 || kept > 1.02) errs.push('momentum kept ' + kept); if (hl.gain < lh.gain * 2.5) errs.push(`shove ${hl.gain} ${lh.gain}`);
    return { ok: !errs.length, bothOffChecks: both, creepMm: +(creep * 1000).toFixed(3), momentumKeptMin: +kept.toFixed(3), heavyToLightSpeedRatio: +hl.gain.toFixed(2), lightToHeavySpeedRatio: +lh.gain.toFixed(2), errs };
  },
  // How often the very first flick of a round ends it.
  async opening(s) {
    let ko = 0, self = 0, n = 0;
    for (let i = 0; i < 8; i++) { const f = await FightCore.create({ playerPen: ids[(i + 3) % 8], rivalPen: ids[i], seed: i + 9 }); f.budgetMs = SEP; for (let k = 0; k < 15; k++) { f.reset(); f.flick('rival', f.plan('rival', s)); while (f.state === 'moving') f.step(); n++; if (f.winner === 'rival') ko++; if (f.winner === 'player') self++; } f.dispose(); }
    return { rounds: n, knockoutPct: +(ko / n * 100).toFixed(1), selfOutPct: +(self / n * 100).toFixed(1) };
  },
  async plan() {
    // Wall time also counts whatever else the machine is doing, and CPU time also counts the GC and JIT threads, so the main-thread cost is at most the smaller of the two. That is the pass mark.
    const f = await FightCore.create({ playerPen: 'vidya', rivalPen: 'chaturang', seed: 4 }), o = {}; for (let i = 0; i < 10; i++) { f.reset(); f.plan('rival', 0.85); }
    for (const s of [0.25, 0.55, 0.85]) {
      const t = [], c = []; for (let i = 0; i < 40; i++) { f.reset(); const a = performance.now(), u = process.cpuUsage(); f.plan('rival', s); const d = process.cpuUsage(u); t.push(performance.now() - a); c.push(Math.min(t[t.length - 1], (d.user + d.system) / 1000)); }
      const q = (x, k) => +x.sort((a, b) => a - b)[k].toFixed(1); o['skill' + s] = { wallMedianMs: q(t, 20), wallP95Ms: q(t, 37), wallMaxMs: q(t, 39), mainThreadMaxMs: q(c, 39) };
    }
    return { ok: Object.values(o).every(x => x.mainThreadMaxMs < 60), ...o };
  },
};

const [mode, ...rest] = process.argv.slice(2);
if (mode === '--job') {
  await initPhysics(); const j = JSON.parse(rest[0]); process.send(j.group ? await groups[j.group](j.arg) : await match(...j.match)); process.exit(0);
}
const job = j => new Promise(res => { const c = fork(fileURLToPath(import.meta.url), ['--job', JSON.stringify(j)], { stdio: ['ignore', 'inherit', 'inherit', 'ipc'] }); let out; c.on('message', m => out = m); c.on('exit', () => res(out ?? { ok: false, crashed: true })); });
const pool = async (jobs, n = 3, done) => { const out = []; let i = 0; await Promise.all(Array.from({ length: n }, async () => { while (i < jobs.length) { const k = i++; out[k] = await job(jobs[k]); done?.(jobs[k], out[k]); } })); return out; };
const want = process.argv.slice(2), has = g => !want.length || want.includes(g); let fail = 0;
const report = (name, o, ms) => { if (!o.ok) fail++; console.log(`${o.ok ? 'PASS' : 'FAIL'}  ${name}  ${ms ? ms + 's ' : ''}${JSON.stringify({ ...o, ok: undefined })}`); };
const simple = ['energy', 'tunnel', 'rounds', 'rules'].filter(has); let t0 = Date.now(); const sec = () => ((Date.now() - t0) / 1000).toFixed(1);
if (has('plan')) report('plan', await job({ group: 'plan' }), sec());
t0 = Date.now(); await pool(simple.map(group => ({ group })), 3, (j, o) => report(j.group, o, sec()));
const spread = l => { const p = (a, b) => Math.round(l.filter(v => v >= a && v <= b).length / l.length * 100), q = [...l].sort((a, b) => a - b); return { median: q[q.length >> 1], '1': p(1, 1), '2': p(2, 2), '3-6': p(3, 6), '7-10': p(7, 10), '11+': p(11, 999) }; };
if (has('opening')) {
  t0 = Date.now(); const S = [0.24, 0.55, 0.85], r = await pool(S.map(arg => ({ group: 'opening', arg }))), o = {}; S.forEach((s, i) => o['skill' + s] = r[i]);
  report('opening', { ok: r.every(x => x.knockoutPct + x.selfOutPct < 8) && r[0].knockoutPct + r[0].selfOutPct < 3, ...o }, sec());
}
if (has('ai')) {
  t0 = Date.now(); const pairs = [[0.85, 0.25], [0.85, 0.55], [0.55, 0.25], [0.55, 0.55]]; const jobs = pairs.flatMap(([a, b]) => [0, 1, 2].map(k => ({ match: [ids[k * 2 + 1], ids[k * 2 + 1], a, b, 100 + k, 20] }))); const r = await pool(jobs);
  const o = {}; pairs.forEach(([a, b], i) => { const x = r.slice(i * 3, i * 3 + 3), n = x.reduce((s, y) => s + y.n, 0); o[`${a} v ${b}`] = { winPct: +(x.reduce((s, y) => s + y.win, 0) / n * 100).toFixed(1), flicksPerRound: +(x.reduce((s, y) => s + y.flicks, 0) / n).toFixed(1), firstFlickKO: +(x.reduce((s, y) => s + y.one, 0) / n * 100).toFixed(0), selfLossPct: +(x.reduce((s, y) => s + y.own, 0) / n * 100).toFixed(0), flicksPct: spread(x.flatMap(y => y.len)), longestRally: Math.max(...x.map(y => y.longest)), unfinished: x.reduce((s, y) => s + y.unfinished, 0) }; });
  report('ai', { ok: o['0.85 v 0.25'].winPct > 72 && Object.values(o).every(x => !x.unfinished), ...o }, sec());
}
if (has('balance')) {
  t0 = Date.now(); const N = +(process.env.N ?? 8), jobs = [], key = []; for (let i = 0; i < 8; i++) for (let j = i + 1; j < 8; j++) for (let h = 0; h < 2; h++) { jobs.push({ match: [ids[i], ids[j], 0.55, 0.55, 7 + i * 31 + j + h * 1000 + +(process.env.SEED ?? 0) * 7919, N / 2] }); key.push([i, j]); }
  const r = await pool(jobs), W = ids.map(() => ids.map(() => 0)), C = ids.map(() => ids.map(() => 0)); let fl = 0, n = 0, own = 0; r.forEach((x, k) => { const [i, j] = key[k]; W[i][j] += x.win; W[j][i] += x.n - x.win; C[i][j] += x.n; C[j][i] += x.n; fl += x.flicks; n += x.n; own += x.own; });
  const avg = ids.map((_, i) => W[i].reduce((a, b) => a + b, 0) / C[i].reduce((a, b) => a + b, 0) * 100);
  console.log('row wins % vs'.padEnd(14) + ids.map(s => s.slice(0, 8).padStart(9)).join('') + '      avg'); ids.forEach((id, i) => console.log(id.padEnd(14) + ids.map((_, j) => (i === j ? '-' : (W[i][j] / C[i][j] * 100).toFixed(0)).padStart(9)).join('') + avg[i].toFixed(1).padStart(9)));
  report('balance', { ok: Math.max(...avg) <= 62 && Math.min(...avg) >= 38, max: +Math.max(...avg).toFixed(1), min: +Math.min(...avg).toFixed(1), rounds: n, flicksPct: spread(r.flatMap(x => x.len)), flicksPerRound: +(fl / n).toFixed(1), unfinished: r.reduce((s, x) => s + x.unfinished, 0), selfLossPct: +(own / n * 100).toFixed(0) }, sec());
}
process.exit(fail ? 1 : 0);
