import * as THREE from 'three'; import { Engine } from './core/engine.js'; import { halfTextures } from './core/gltf.js'; import { CameraDirector } from './core/camera.js'; import { Cast } from './chars/cast.js'; import { Story } from './story/story.js'; import { loadWorld } from './world/index.js'; import { ui } from './ui/index.js'; import { audio } from './audio/index.js';
const q = new URLSearchParams(location.search), KEY = 'penfight.v1', def = { name: 'Rafi', hair: 'hair_side_part', hairColor: '#15110f', glasses: 'glasses_aviator', outfit: 'blazer', skin: 0, face: 'oval' };
let save = { level: 1, wins: 0, flicks: 0, state: def }; try { save = { ...save, ...JSON.parse(localStorage.getItem(KEY) || '{}') }; } catch {}
const e = new Engine(document.getElementById('view')), cam = new CameraDirector(e), cast = new Cast(e); cam.cast = cast;
const g = window.__g = { e, cam, cast, ui, audio, save, state: { ...def, ...save.state }, ptr: { x: 0, y: 0 }, persist() { try { localStorage.setItem(KEY, JSON.stringify(save)); } catch {} }, THREE };
addEventListener('pointermove', v => { g.ptr.x = v.clientX / innerWidth * 2 - 1; g.ptr.y = 1 - v.clientY / innerHeight * 2; });
addEventListener('pointerdown', () => audio.unlock(), { once: true }); addEventListener('keydown', () => audio.unlock(), { once: true });
// hold F to fast-forward a cutscene
let baseFast = +(q.get('fast') || 1); e.fast = baseFast; addEventListener('keydown', v => { if (v.key.toLowerCase() === 'f' && !/input/i.test(v.target.tagName)) e.fast = 5; }); addEventListener('keyup', v => { if (v.key.toLowerCase() === 'f') e.fast = baseFast; });
addEventListener('ui:pause', () => e.paused = true); addEventListener('ui:resume', () => { e.paused = false; e._last = performance.now(); });
const apply = s => { if (s.quality && s.quality !== e.quality) e.setQuality(s.quality); g.world?.setQuality?.(e.quality); if (s.grain != null) e.grade.set('uGrain', .03 * s.grain); cam.shakeScale = s.reducedMotion ? 0 : (s.cameraShake ?? .7); cam.handScale = s.reducedMotion ? .15 : 1; };
apply(ui.getSettings()); halfTextures(e.quality !== 'high'); addEventListener('ui:settings', v => apply(v.detail.all)); addEventListener('ui:quit', () => location.assign(location.pathname));
g.loadTerrace = () => g._terrace ??= Promise.all([import('./world/terrace.js').then(m => m.loadTerrace(e.renderer, {})), cast.extra('papa')]).then(([t]) => { if (!t.group.parent) e.scene.add(t.group); return g.terrace = t; });
g.preloadVoices = () => fetch('/audio/manifest.json').then(r => r.json()).then(m => audio.preload(Object.keys(m.voice || {}))).catch(() => {});
(async () => {
  ui.fade(1, 0); ui.loading(0, 'Sharpening pencils'); const pr = { w: 0, c: 0 }, up = () => ui.loading(pr.w * .45 + pr.c * .5, pr.w < 1 ? 'Opening the school gates' : 'Taking attendance');
  const first = ['player', 'rhea', 'naina', 'dev', 'ananya'], rest = ['ishaan', 'vihaan', 'arjun', 'harman', 'kabir', 'zoya', 'meher', 'tara', 'rohan', 'aarav', 'pihu', 'ishita', 'teacher'];
  cast.warm = async c => { c.root.visible = true; c.root.position.set(6.2, -30, 0); try { await e.renderer.compileAsync(c.root, e.camera, e.scene); } catch {} c.root.visible = false; };
  const [world, , track] = await Promise.all([loadWorld(e.renderer, { onProgress: p => { pr.w = p; up(); } }), cast.load(first, rest, p => { pr.c = p; up(); }), fetch('/models/pen_spin_track.json').then(r => r.json()).catch(() => null)]); g.penTrack = track?.position ? track : null; g.world = world; world.setQuality?.(e.quality); e.scene.add(world.group); if (world.environment) e.scene.environment = world.environment; if (world.background) e.scene.background = world.background; e.onUpdate(dt => world.update(dt, e.camera));
  const story = g.story = new Story(g); cast.get('player')?.style(g.state); cam.cut([6.6, 1.4, 11.4], [6.2, 1.3, 7], 34); for (const c of cast.list) c.root.visible = true; e.renderer.compile(e.scene, e.camera); for (const c of cast.list) c.root.visible = false;
  ui.loading(1, 'Ready'); e.start(); await e.wait(.3, true); if (q.has('auto')) autoplay(q.get('auto'));
  window.__ready = true; ui.pausable = true; if (q.get('at')) g.preloadVoices(); await story.run(q.get('at') || 'title', { quick: q.has('quick') });
})().catch(err => { console.error(err); ui.loading(1, 'Something went wrong while loading. Please refresh the page.', { stay: true }); });

// Test bot: ?auto=yes,no,... answers choices in that order (then always the first option) and plays its own flicks.
function autoplay(path) {
  const ans = path.split(',').filter(Boolean), log = window.__log = [], w = (s, v) => e.wait(s, true).then(() => v), L = m => { log.push(e.time.toFixed(1) + ' ' + m); };
  const cap = ui.caption; ui.caption = (a, t, o) => { L('say ' + a + ': ' + t); return cap.call(ui, a, t, { ...o, ms: Math.min(o?.ms ?? 2200, 2200) }); };
  ui.choices = l => { const a = ans.shift(), c = l.find(x => x.id === a) ?? l[0]; L('choose ' + c.id); return w(.8, c.id); };
  ui.penPicker = (p, o) => { const id = [...o.unlocked][Math.floor(Math.random() * o.unlocked.length)]; o.onHover?.(id); L('pen ' + id); return w(1.6, id); };
  ui.result = o => { L('result ' + (o.win ? 'WIN ' : 'LOSE ') + o.title); return w(1.5, (o.actions.find(a => a.id === ans[0]) ? ans.shift() : o.actions[0].id)); };
  g.bot = async m => { await e.wait(.5, true); const f = m.f, p = f.playerObj.position, r = f.rivalObj.position; const plan = f.planFor ? await f.planFor('player') : null; L('bot flick'); if (plan) return f.flickPlan('player', plan); const o = new THREE.Vector3(), down = (x, z) => new THREE.Ray(new THREE.Vector3(x, 2, z), new THREE.Vector3(0, -1, 0)); f.playerObj.getWorldPosition(o); const d = f.rivalObj.getWorldPosition(new THREE.Vector3()).sub(o).setY(0).normalize(), pull = .08 + Math.random() * .05; if (!f.aimStart(down(o.x, o.z))) return L('aim refused'); for (let i = 1; i <= 8; i++) { f.aimMove(down(o.x - d.x * pull * i / 8, o.z - d.z * pull * i / 8)); await e.wait(.05, true); } if (!f.aimRelease()) L('release refused'); };
}

// Screen coordinates of the player's pen and a pull-back point, for automated input tests.
g.aimPts = (dx = 0, dz = .11) => { const o = new THREE.Vector3(); g.story.match.f.playerObj.getWorldPosition(o); const w = o.clone(); w.x += dx; w.z += dz; return [o, w].flatMap(v => { v.project(e.camera); return [(v.x + 1) / 2 * innerWidth, (1 - v.y) / 2 * innerHeight]; }); };
