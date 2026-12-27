import { FightCore, rollout } from '../../src/pens/physics.js'; import { PENS } from '../../src/pens/data.js';
const f = await FightCore.create({ playerPen: process.argv[2] ?? 'vidya', rivalPen: process.argv[3] ?? 'vidya', seed: 3 });
console.log('rest', JSON.stringify(f.snapshot()));
for (const [strike, power] of [[0, .3], [0, .6], [0, 1], [.8, 1], [-.5, .7]]) {
  f.reset(); let log = []; f.handlers['*'] = new Set([(e, d) => log.push(e + (d.who ? ':' + d.who : '') + (d.speed ? '@' + d.speed.toFixed(2) : '') + (d.winner ? ':' + d.winner : ''))]);
  const s = f.snapshot(), a = Math.atan2(s.rival.p.z - s.player.p.z, s.rival.p.x - s.player.p.x); f.setTurn('player');
  f.flick('player', { strike, power, dir: { x: Math.cos(a), z: Math.sin(a) } }); let n = 0, maxy = 0; while (f.busy && n < 5000) { f.step(); n++; maxy = Math.max(maxy, f.pens.player.cur.p.y, f.pens.rival.cur.p.y); }
  const e = f.snapshot(); console.log(strike, power, 'steps', n, 't', f.shotTime.toFixed(2), 'maxy', maxy.toFixed(3), 'mine', e.player.p.x.toFixed(3), e.player.p.z.toFixed(3), 'his', e.rival.p.x.toFixed(3), e.rival.p.z.toFixed(3), log.join(' '));
}
f.reset(); let t = performance.now(); for (let i = 0; i < 10; i++) f.plan('rival', .85); console.log('plan ms', (performance.now() - t) / 10); f.budgetMs = 1e9; t = performance.now(); for (let i = 0; i < 10; i++) f.plan('rival', .85); console.log('unbounded plan ms', (performance.now() - t) / 10); console.log(f.plan('rival', .85));
t = performance.now(); for (let i = 0; i < 2000; i++) f.sim.step(); console.log('us/step', (performance.now() - t) / 2);
