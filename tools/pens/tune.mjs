// Balance helper: nudges maxSpeed per pen until every pen wins about half its rounds at equal skill. node tools/pens/tune.mjs [iterations] [roundsPerPair]
import { fork } from 'node:child_process'; import { PENS } from '../../src/pens/data.js';
const ids = PENS.map(p => p.id), iters = +(process.argv[2] ?? 5), N = +(process.argv[3] ?? 16), sp = Object.fromEntries(PENS.map(p => [p.id, { maxSpeed: p.maxSpeed }]));
if (process.env.START) JSON.parse(process.env.START).forEach((v, i) => sp[ids[i]].maxSpeed = v);
const job = j => new Promise(res => { const c = fork(new URL('./test.mjs', import.meta.url).pathname.replace(/%20/g, ' '), ['--job', JSON.stringify(j)], { stdio: ['ignore', 'inherit', 'inherit', 'ipc'] }); let o; c.on('message', m => o = m); c.on('exit', () => res(o)); });
for (let it = 0; it < iters; it++) {
  const jobs = []; for (let i = 0; i < 8; i++) for (let j = i + 1; j < 8; j++) jobs.push([i, j]); const w = ids.map(() => 0), c = ids.map(() => 0); let k = 0, fl = 0, n = 0, one = 0, un = 0, own = 0;
  await Promise.all(Array.from({ length: 3 }, async () => { while (k < jobs.length) { const [i, j] = jobs[k++]; const r = await job({ match: [ids[i], ids[j], 0.55, 0.55, 1 + it * 97 + i * 8 + j, N, sp] }); w[i] += r.win; w[j] += r.n - r.win; c[i] += r.n; c[j] += r.n; fl += r.flicks; n += r.n; one += r.one; un += r.unfinished; own += r.own; } }));
  const avg = w.map((x, i) => x / c[i] * 100); console.log(ids.map((id, i) => `${id} ${sp[id].maxSpeed.toFixed(3)} ${avg[i].toFixed(0)}%`).join(' | '), ` flicks/round ${(fl / n).toFixed(1)} first-flick ends ${(one / n * 100).toFixed(0)}% self-loss ${(own / n * 100).toFixed(0)}% unfinished ${un}`);
  const g = 0.45 / (1 + it * 0.35); ids.forEach((id, i) => { sp[id].maxSpeed = Math.min(3.5, Math.max(1.0, sp[id].maxSpeed * (1 + g * (50 - avg[i]) / 100))); });
}
console.log(JSON.stringify(ids.map(id => +sp[id].maxSpeed.toFixed(3))));
