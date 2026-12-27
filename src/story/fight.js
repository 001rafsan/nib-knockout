import * as THREE from 'three'; import { PenFight, PENS } from '../pens/index.js'; import { clamp, lerp, damp } from '../core/engine.js';
const SH = {
  start: ['It has started!', 'Come, come, look!', 'Pen fight! Pen fight!', 'Give me some space!', 'Make a video!'], hitP: n => ['What a shot!', `${n}! ${n}!`, 'Perfect!', 'Ohhh!', 'He is on fire!'], hitR: n => ['Careful!', `${n}! ${n}!`, 'Ouch!', 'No no no no!'],
  edge: ['Going, going!', 'It is hanging!', 'Nobody breathe!', 'Stop blowing on it!'], winP: n => [`${n}!!!`, 'Unbelievable!', 'Party! Party!', 'He did it!'], winR: n => [`${n}!!!`, 'I told you!', 'One more! One more!'],
};
export const STANCES = [{ id: 'sit', label: 'Sit' }, { id: 'lean', label: 'Lean in' }, { id: 'side', label: 'Side' }];
const VIEW = { sit: { yaw: 0, pitch: .73, dist: .97, fov: 49 }, lean: { yaw: 0, pitch: .4, dist: .7, fov: 50 }, side: { yaw: 1.12, pitch: .62, dist: 1.0, fov: 50 } };
export class Match {
  get say() { return SH; }
  constructor(g, o) { Object.assign(this, { g, music: 'fight', ...o }); this.scores = [0, 0]; this.stats = { flicks: 0, best: 0, hits: 0, falls: 0 }; this.favour = 0; this.off = []; this.view = { stance: 'sit', yaw: 0, pitch: 0, zoom: 1 }; }
  async run() {
    const { g } = this, { ui, audio, e, cast } = g, P = cast.get('player'), R = cast.get(this.rival), A = this.A = g.arena; this.table = { x: A.x, z: A.z, hx: .65, hz: .275, y: A.y }; // {x, y, z, seatP, seatR}
    const names = [g.state.name, g.nm(this.rival)];
    const f = this.f = await PenFight.create({ parent: e.scene, center: { x: A.x, y: A.y, z: A.z }, halfX: .65, halfZ: .275, playerPen: this.playerPen, rivalPen: this.rivalPen, skill: this.skill, seed: Date.now() % 1e6 });
    this._input(); this._events(P, R); this.off.push(e.onUpdate((dt, r) => this._tick(dt, r))); R.play(R.female ? 'sit_idle_f' : 'sit_idle', { fade: .3 }); this.stance('sit', true); this._pov();
    ui.hud({ show: true, round: 1, scores: this.scores, turn: null, names }); this._showView('sit'); audio.music(this.music); g.crowdMood('watch'); g.shoutSome(this.say.start, 2); audio.crowd(.3);
    let starter = Math.random() < .5 ? 'player' : 'rival', round = 0;
    while (Math.max(...this.scores) < 2) {
      round++; if (round > 1) { f.reset(); await e.wait(.6, true); } this.over = null; let who = starter;
      while (!this.over) { f.setTurn(who); ui.hud({ show: true, round, scores: this.scores, turn: who, names }); if (who === 'player') await this._playerTurn(P, R); else await this._rivalTurn(P, R); who = who === 'player' ? 'rival' : 'player'; }
      const w = this.over; window.__log?.push(`round ${round} to ${w}`); this.scores[w === 'player' ? 0 : 1]++; starter = w === 'player' ? 'rival' : 'player'; ui.hud({ show: true, round, scores: this.scores, turn: null, names }); await this._roundEnd(w, P, R);
    }
    const win = this.scores[0] > this.scores[1]; this.dispose(); P.pov(null); P.place(A.x, 0, A.seatP, Math.PI).play('sit_idle', { fade: 0 }); return { win, scores: this.scores, stats: this.stats };
  }
  dispose() { this.off.forEach(x => x()); this.off = []; const { ui, e, cast } = this.g; ui.hud({ show: false }); ui.view?.({ show: false }); ui.power(0, null); this.f?.dispose(); e.timeScale = 1; for (const c of cast.list) { c.flickRest(); c.leanT = 0; if (c.tooClose) { c.tooClose = false; c.model.visible = true; } } }
  /* ---------- stance and free look ---------- */
  stance(id, now) {
    if (this.aiming || (this.cut && !now)) return; const P = this.g.cast.get('player'), A = this.A; this.view.stance = id; this.view.yaw = this.view.pitch = 0; this.view.zoom = 1; this.g.ui.view?.({ active: id }); if (!now) this.g.audio.play('chair', { gain: .35 });
    if (id === 'sit') P.place(A.x, 0, A.seatP, Math.PI).play('sit_idle', { fade: now ? .3 : 0 }); else if (id === 'lean') P.place(A.x, 0, A.seatP - .04, Math.PI).play('sit_idle', { fade: 0 }); else P.place(A.x + 1.0, 0, A.z + .06, -Math.PI / 2).play('lean_desk_side', { fade: 0 }); this._hung = false;
  }
  /** Only the arm is drawn, so it can hang from just under the camera: the shoulder never comes into the picture, whatever the view angle. */
  _step() {
    const v = this.view, A = this.A, P = this.g.cast.get('player'), cam = this.g.e.camera, turned = Math.abs(v.yaw) > .3 || v.zoom < .8;
    if (v.stance !== 'side' && !turned) { if (this._hung) { this._hung = false; P.place(A.x, 0, A.seatP - (v.stance === 'lean' ? .04 : 0), Math.PI).play('sit_idle', { fade: 0 }); } return; } this._hung = true;
    const f = cam.getWorldDirection(new THREE.Vector3()), h = f.clone().setY(0).normalize(), rt = new THREE.Vector3(-h.z, 0, h.x), up = rt.clone().cross(f), pen = this.f.playerObj.getWorldPosition(new THREE.Vector3());
    const S = cam.position.clone().addScaledVector(rt, .2).addScaledVector(up, -.27).addScaledVector(f, -.03), d = S.distanceTo(pen); if (d > .68) S.lerp(pen, 1 - .68 / d); const r = Math.atan2(h.x, h.z);
    P.place(0, 0, 0, r).play('lean_desk_side', { fade: 0, offset: 0 }); P.mixer.update(0); P.root.updateMatrixWorld(true); const o = P.bones.upperarm_r.getWorldPosition(new THREE.Vector3()); P.place(S.x - o.x, S.y - o.y, S.z - o.z, r);
  }
  /** The buttons lose their handlers when hidden, so every showing wires them again. */
  _showView(active) { this.g.ui.view?.({ show: true, stances: STANCES, active, onStance: id => this.stance(id), onReset: () => this.reset() }); }
  reset() { this.view.yaw = this.view.pitch = 0; this.view.zoom = 1; }
  look(dx, dy) { const v = this.view, b = VIEW[v.stance]; v.yaw = clamp(v.yaw - dx * .0042, -1.9 - b.yaw, 1.9 - b.yaw); v.pitch = clamp(v.pitch + dy * .0034, .26 - b.pitch, 1.4 - b.pitch); }
  zoomBy(k) { this.view.zoom = clamp(this.view.zoom * k, .55, 1.75); }
  _tick(dt, rdt) {
    this.f.update(dt); const e = this.g.e, crit = this.f.state === 'moving' && this.f.isCritical?.(); this.crit = damp(this.crit || 0, crit ? 1 : 0, crit ? 14 : 5, rdt); e.timeScale = lerp(1, .22, this.crit);
    if (crit && !this._wasCrit) { this.g.audio.play('subhit', { gain: .6 }); this.g.audio.play('heartbeat', { gain: .7 }); } this._wasCrit = crit; this.favour = damp(this.favour, 0, .05, rdt); this.g.ui.crowdMeter(clamp(this.favour, -1, 1));
    const c = e.camera.position; for (const q of this.g.cast.list) if (q.id !== 'player' && q.root.visible && !q.outOfShot) { const d = Math.hypot(q.root.position.x - c.x, q.root.position.z - c.z), hide = d < (q.tooClose ? .62 : .5) || (this.view.stance === 'side' && Math.hypot(q.root.position.x - this.A.x - 1, q.root.position.z - this.A.z) < .55); if (hide !== !!q.tooClose) { q.tooClose = hide; q.model.visible = !hide; } }
    
  }
  _pov() {
    const { g, A } = this, c = new THREE.Vector3(A.x, A.y, A.z), look = c.clone(), R = g.cast.get(this.rival), s = this.s = { z: 0, x: 0, y: 0, rv: 0, yaw: VIEW.sit.yaw, pitch: VIEW.sit.pitch, dist: VIEW.sit.dist, fov: 49 }; g.cast.get('player').pov(true);
    g.cam.follow(rdt => {
      const b = VIEW[this.view.stance], v = this.view, mv = this.f.state === 'moving', aim = this.f.state === 'aiming', foc = mv ? (this.f.getCinematicFocus?.() ?? c) : c, k = this.looking ? 16 : 6;
      s.yaw = damp(s.yaw, b.yaw + v.yaw, k, rdt); s.pitch = damp(s.pitch, b.pitch + v.pitch, k, rdt); s.dist = damp(s.dist, b.dist * v.zoom, 6, rdt); s.fov = damp(s.fov, b.fov, 4, rdt);
      s.z = damp(s.z, mv ? .55 + .45 * (this.crit || 0) : aim ? .16 : 0, mv ? 5 : 3, rdt); s.x = damp(s.x, this.looking ? 0 : g.ptr.x * .04, 4, rdt); s.y = damp(s.y, this.looking ? 0 : g.ptr.y * .015, 4, rdt); s.rv = damp(s.rv, this.watchRival && !this.looking ? 1 : 0, 2.6, rdt);
      const sy = Math.sin(s.yaw), cy = Math.cos(s.yaw), cp = Math.cos(s.pitch), sp = Math.sin(s.pitch), piv = new THREE.Vector3(c.x, c.y + .055, c.z - .1 * cy);
      const t = piv.clone().lerp(foc, mv ? .75 : 0); const rh = R.headPos(); t.lerp(new THREE.Vector3(rh.x, lerp(c.y, rh.y, .62), lerp(c.z, rh.z, .6)), s.rv * .7); look.lerp(t, 1 - Math.exp(-(this.looking ? 14 : 7) * rdt));
      const p = new THREE.Vector3(piv.x + sy * cp * s.dist + cy * s.x, piv.y + sp * s.dist + s.y, piv.z + cy * cp * s.dist - sy * s.x), near = new THREE.Vector3(foc.x + sy * .38 + cy * .08, c.y + .25, foc.z + cy * .38 - sy * .08); p.lerp(near, s.z * .8);
      return { p, l: look, fov: lerp(s.fov, 36, s.z), roll: s.x * 10 + (this.crit || 0) * 3, focus: s.rv > .5 ? R : mv ? foc : c };
    }, { blend: 1.0, hand: .3, range: .8, bokeh: 2 });
  }
  _input() {
    const { g } = this, cv = g.e.canvas, rc = new THREE.Raycaster(), nd = new THREE.Vector2(), T = new Map(); let pinch = 0; const ray = ev => { nd.set(ev.clientX / innerWidth * 2 - 1, 1 - ev.clientY / innerHeight * 2); rc.setFromCamera(nd, g.e.camera); return rc.ray; };
    const dn = ev => { if (g.e.paused || this.cut) return; T.set(ev.pointerId, [ev.clientX, ev.clientY]); cv.setPointerCapture?.(ev.pointerId); if (T.size === 2) { if (this.aiming) cancel(); this.looking = false; const [a, b] = [...T.values()]; pinch = Math.hypot(a[0] - b[0], a[1] - b[1]); return; } if (ev.button === 0 && this.mine && this.f.aimStart(ray(ev))) { this._step(); this.aiming = true; g.audio.play('pen_slide', { gain: .2 }); } else this.looking = true; };
    const mv = ev => { const o = T.get(ev.pointerId); this.pt = [ev.clientX, ev.clientY]; if (o && T.size === 2) { T.set(ev.pointerId, [ev.clientX, ev.clientY]); const [a, b] = [...T.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch) this.zoomBy(pinch / d); pinch = d; return; } if (this.aiming) this.f.aimMove(ray(ev)); else if (this.looking && o) { this.look(ev.clientX - o[0], ev.clientY - o[1]); T.set(ev.pointerId, [ev.clientX, ev.clientY]); g.save.looked = true; } };
    const up = ev => { T.delete(ev.pointerId); this.looking = false; pinch = 0; if (!this.aiming) return; this.aiming = false; g.ui.power(0, null); if (this.f.aimRelease() === false) g.cast.get('player').flickRest(); }; const cancel = () => { T.clear(); this.looking = false; if (this.aiming) { this.aiming = false; this.f.aimCancel(); g.ui.power(0, null); g.cast.get('player').flickRest(); } };
    const wh = ev => { ev.preventDefault(); this.zoomBy(Math.exp(clamp(ev.deltaY, -80, 80) * .0022)); }; const key = ev => { if (/input/i.test(ev.target.tagName) || g.e.paused || g.ui.view) return; const i = '123'.indexOf(ev.key); if (i >= 0) this.stance(STANCES[i].id); else if (ev.key.toLowerCase() === 'r') this.reset(); }; const menu = ev => ev.preventDefault();
    const L = [[cv, 'pointerdown', dn], [window, 'pointermove', mv], [window, 'pointerup', up], [window, 'pointercancel', cancel], [cv, 'wheel', wh, { passive: false }], [cv, 'contextmenu', menu], [window, 'keydown', key]]; L.forEach(([t, n, h, o]) => t.addEventListener(n, h, o)); this.off.push(() => L.forEach(([t, n, h, o]) => t.removeEventListener(n, h, o)));
  }
  _events(P, R) {
    const { f, g } = this, { audio, ui, cam } = g, pan = p => clamp(((p?.x ?? this.A.x) - this.A.x) * 1.4, -1, 1);
    f.on('aim', a => { this.lastAim = a; ui.power(a.power, this.pt, a.angle); if (a.point && a.dir) P.flickReach(a.point, a.dir, .35 + a.power * .65, this.table); });
    f.on('flick', ({ who, power }) => { audio.play('flick', { gain: .5 + power * .5 }); audio.play('pen_slide', { gain: .3 + power * .4 }); if (who === 'player') { P.flickRelease(); this.stats.flicks++; this.stats.best = Math.max(this.stats.best, power); } this.last = who; this._hit = false; });
    f.on('hit', ({ strength: k, point }) => {
      const metal = [this.playerPen, this.rivalPen].some(id => PENS.find(p => p.id === id)?.sound === 'metal'); audio.play(metal ? 'pen_hit_metal' : 'pen_hit', { gain: .25 + k * .75, pan: pan(point), rate: .92 + Math.random() * .16 });
      if (this._hit || k < .12) return; this._hit = true; cam.shake(k * .9); const mine = this.last === 'player'; if (mine) this.stats.hits++; this.favour += (mine ? 1 : -1) * k * .5; if (k > .3) audio.play(k > .55 ? 'ooh' : 'gasp', { gain: .25 + k * .3 }); audio.crowd(.3 + k * .35); g.e.wait(1.6, true).then(() => audio.crowd(.28)); g.shoutSome(mine ? this.say.hitP(g.state.name) : this.say.hitR(g.nm(this.rival)), k > .5 ? 2 : 1); g.crowdMood(k > .5 ? 'excited' : 'watch'); if (mine && k > .55 && Math.random() < .5) g.e.wait(.5, true).then(() => !this.cut && g.story.quip('y_hit')); if (k > .35) { R.overlay('sit_flinch', { mask: 'core', fade: .1 }); R.mood({ brow_up: .8, mouth_open: .25 }); }
    });
    f.on('edge', ({ who } = {}) => { this.edged = who; audio.play('gasp', { gain: .7 }); g.shoutSome(this.say.edge, 1); }); f.on('fall', () => { this.stats.falls++; }); let fell = 0; f.on('bounce', b => { if (b.surface === 'floor' && g.e.time - fell > 1.2) { fell = g.e.time; audio.play('pen_drop', { gain: .9, pan: pan(b.point) }); } }); f.on('round', ({ winner }) => { this.over = winner; });
  }
  _rest() { return new Promise(res => { const h = this.g.e.onUpdate(() => { if (this.over || (this._flew && this.f.state !== 'moving')) { h(); this._flew = false; res(); } if (this.f.state === 'moving') this._flew = true; }); this.off.push(h); }); }
  /** After every flick both of them show what just nearly happened. */
  async _settle(P, R) { const { g } = this, w = this.edged; this.edged = null; if (this.over) return; if (w === 'player' && !this._near) { this._near = true; g.e.wait(.25, true).then(() => !this.cut && g.story.quip('y_near')); } if (w === 'rival') { R.overlay('sit_relief', { mask: 'core', fade: .3 }); R.mood({ brow_up: .5, smile: .3 }); } }
  async _playerTurn(P, R) {
    this.watchRival = false; this.mine = true; const { g } = this; R.lookAt(this.f.playerObj); R.leanT = Math.max(...this.scores) ? .16 : .09; R.mood(Math.max(...this.scores) ? { brow_down: .3, squint: .25 } : { brow_up: .15 }); if (Math.random() < .3) R.overlay('touch_hair'); if (g.save.flicks < 2) g.ui.toast('Press on your pen, pull back and let go.', { ms: 4200 });
    g.bot?.(this); await this._rest(); this.mine = false; R.stopOverlay('touch_hair'); await this._settle(P, R); g.save.flicks++; await g.e.wait(.35, true);
  }
  async _rivalTurn(P, R) {
    const { g, f } = this; R.leanT = 0; this.watchRival = true; R.lookAt(f.playerObj); R.mood({ squint: .4, brow_down: .25 }); if (Math.random() < .3) R.overlay('touch_hair'); await g.e.wait(1.0 + Math.random() * .6); if (this.over) return;
    const plan = await f.rivalPlanAsync({ ms: 4 }); if (!plan) return; this.watchRival = false; R.stopOverlay('touch_hair'); const dir = new THREE.Vector3(plan.dir.x, 0, plan.dir.z).normalize(); R.flickReach(plan.point, dir, .4 + plan.power * .6, this.table); await g.e.wait(.75); R.flickRelease(); await g.e.wait(.05); f.rivalFlick(plan); await this._rest(); await this._settle(P, R); R.mood({}); await g.e.wait(.35, true);
  }
  async _roundEnd(w, P, R) {
    const { g } = this, { audio, cam, e } = g, win = w === 'player', last = Math.max(...this.scores) >= 2; this.watchRival = false; this.cut = true; g.ui.view?.({ show: false }); audio.play('cheer', { gain: win ? .85 : .5 }); audio.crowd(.8); this.favour = win ? 1 : -1; g.crowdMood(win ? 'cheerP' : 'cheerR'); g.shoutSome(win ? this.say.winP(g.state.name) : this.say.winR(g.nm(this.rival)), 3);
    const W = win ? P : R, X = win ? R : P, n = this.scores[0] + this.scores[1], lose = C => C === P ? (this.scores[1] > 1 ? 'sit_lose_desk' : 'sit_lose') : C.female ? 'sit_lose_f' : 'sit_lose', won = C => C.female ? 'sit_win_f' : C === P || Math.random() < .6 ? 'sit_win' : 'sit_win_cool';
    await e.wait(.55, true); P.pov(null); P.place(this.A.x, 0, this.A.seatP, Math.PI).play('sit_idle', { fade: 0 }); this._hung = false; P.lookAt(R); R.lookAt(P);
    W.play(won(W), { fade: .2, loop: false, hold: true }); W.mood({ smile: .95, mouth_open: .3, brow_up: .5 }); X.play(lose(X), { fade: .25, loop: false, hold: true }); X.mood({ frown: .55, brow_up: .45 });
    const sd = C => C === P ? -1 : 1, shot = (C, a, d) => cam.play({ head: C, keys: [{ p: [a * sd(C), .08, .95], l: [0, -.08, 0], fov: 34 }, { p: [a * .75 * sd(C), .02, .8], l: [0, -.05, 0], fov: 29 }], dur: d, focus: C, hand: .8 });
    if (last) await shot(W, .7, 1.3); // the match ending has its own scene
    else {
      const mine = win ? (n % 2 ? 'y_win1' : 'y_win2') : (n % 2 ? 'y_lose1' : 'y_lose2'), his = `${this.rival}_${win ? 'l' : 'w'}`, talk = async (C, id, d) => { const c = shot(C, .6, d + 6); await Promise.all([e.wait(d, true), g.story.line(id, { look: null })]); c.catch?.(() => {}); };
      if (win) { await talk(P, mine, 1.5); await talk(R, his, 1.4); } else { await talk(R, his, 1.5); await talk(P, mine, 1.5); }
      P.mood({}); R.mood({}); R.play(R.female ? 'sit_idle_f' : 'sit_idle', { fade: .4 }); R.leanT = 0; this.cut = false; const st = this.view.stance; this.stance(st, true); this._pov(); this._showView(st); g.crowdMood('watch'); audio.crowd(.28); }
  }
}
