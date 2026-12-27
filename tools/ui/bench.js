// UI bench. ?screen=name opens one screen, ?bg=bright|dark changes the backdrop, ?audio=1 loads the sound module.
import { ui } from '/src/ui/index.js';
const q = new URLSearchParams(location.search), $ = document.getElementById.bind(document);
// Stand-in for the 3D scene: a sunny out-of-focus classroom with people-shaped shadows.
const c = $('c'), g = c.getContext('2d');
function paint() {
  const W = c.width = innerWidth, H = c.height = innerHeight, bright = q.get('bg') !== 'dark', G = (x0, y0, x1, y1, ...s) => { const a = g.createLinearGradient(x0, y0, x1, y1); s.forEach((k, i) => a.addColorStop(i / (s.length - 1), k)); return a; };
  g.filter = 'none'; g.fillStyle = bright ? G(0, 0, W, H, '#fff3d6', '#e2c69a', '#a7794c', '#5a3b26') : G(0, 0, W, H, '#28405f', '#1b2438', '#120f16'); g.fillRect(0, 0, W, H);
  g.filter = `blur(${W / 90}px)`; for (let i = 0; i < 4; i++) { g.fillStyle = bright ? '#fffdf4' : '#6f90b8'; g.fillRect(W * (.02 + i * .13), H * .08, W * .095, H * .42); }
  g.fillStyle = '#f4efe4'; g.fillRect(W * .62, H * .14, W * .3, H * .28); g.fillStyle = '#7d4f2c'; g.fillRect(0, H * .7, W, H * .3); g.fillStyle = '#d6a26a'; g.fillRect(W * .16, H * .72, W * .66, H * .14);
  [[.2, 1], [.36, .8], [.66, 1.35], [.84, .9]].forEach(([x, k], i) => { const r = H * .062 * k, y = H * (.5 - .06 * k); g.fillStyle = ['#1c2540', '#222c48', '#18203a', '#2a2f45'][i]; g.beginPath(); g.ellipse(W * x, y + r * 4, r * 2.2, r * 3, 0, 0, 7); g.fill(); g.fillStyle = ['#a9714a', '#c58e63', '#b57a50', '#8d5a39'][i]; g.beginPath(); g.ellipse(W * x, y, r * .82, r * 1.1, 0, 0, 7); g.fill(); g.fillStyle = '#17110e'; g.beginPath(); g.ellipse(W * x, y - r * .7, r * .92, r * .7, 0, 0, 7); g.fill(); });
}
paint(); addEventListener('resize', paint);
export const PENS = [['trimax', 'Trimax Glide', 'Light on its feet, quick off the mark.', 4, 6, 8, 5, 0], ['anvil', 'Anvil Metal 05', 'Cold steel. Nobody pushes it twice.', 9, 7, 4, 8, 0], ['gel', 'Neer Gel Fine', 'Soft grip, softer landing.', 5, 4, 9, 9, 2], ['regent', 'Regent Fountain No. 3', 'It belonged to somebody’s grandfather.', 8, 9, 6, 6, 5]].map(([id, name, tagline, weight, power, control, grip, unlockLevel]) => ({ id, name, tagline, weight, power, control, grip, unlockLevel }));
const nm = q.get('name') || 'Vivek', at = (x, y) => ({ x: innerWidth * x, y: innerHeight * y }), log = (...a) => { document.title = a.join(' '); (window.logs ||= []).push(a.join(' ')); };
const hud = o => { ui.hud({ show: true, round: 2, scores: { player: 1, rival: 0 }, turn: 'player', names: { player: nm, rival: 'Kabir' }, ...o }); ui.crowdMeter(.45); ui.pausable = true; };
const S = {
  title: () => ui.title({ onStart: () => log('start') }),
  customize: () => ui.customize({ name: nm, hair: 'curtains', hairColor: '#43291a', glasses: 'wayfarer', outfit: 'blazer', skin: 1, face: 'sharp' }, { onChange: s => log(JSON.stringify(s)), onDone: s => log('done', JSON.stringify(s)) }),
  empty: () => ui.customize({}, { onChange: s => log(JSON.stringify(s)) }),
  letterbox: () => ui.letterbox(true),
  caption: async () => { ui.letterbox(true); ui.pausable = true; log(await ui.caption('Kabir', q.get('text') || 'You brought that to a pen fight? My little cousin has a better pen, and she is six.')); log(await ui.caption('Zoya', 'Ignore him. He practises in front of a mirror.')); },
  longcaption: () => { ui.letterbox(true); ui.caption('Ms. Nasrin', 'Since everybody in the back row seems to have finished chapter nine, perhaps one of you would like to come up and explain electromagnetic induction to the rest of us, slowly, and without looking at Rhea for the answer.', { instant: true }); },
  versuslong: () => ui.versus({ name: 'WWWWWWWWWWWWWW', sub: 'Trimax Glide' }, 'Mmmmmmmmmmmmmm', { ms: 60000 }),
  narrator: () => { ui.letterbox(true); ui.caption('', 'Seven minutes until the bell.', { instant: true }); },
  choices: async () => { ui.letterbox(true); log(await ui.choices([{ id: 'a', label: 'Sit next to Zoya', hint: 'She knows how Kabir plays.' }, { id: 'b', label: 'Take the empty desk', hint: 'Right in front of him.' }, { id: 'c', label: 'Ask to see his pen' }], { prompt: 'Where do you sit?' })); },
  choices2: () => ui.choices([{ id: 'a', label: 'Accept', hint: 'Best of three.' }, { id: 'b', label: 'Laugh it off' }]),
  long130: () => { ui.letterbox(true); ui.caption('Vihaan', 'Listen, if she looks at you, look away. If she looks away, look at your notes. If she laughs, bhai, that is it, call your parents.', { instant: true }); },
  view: () => { hud(); ui.view({ show: true, active: 'lean', hint: true, onStance: id => log('stance', id), onReset: () => log('reset') }); ui.shout('Aim, aim!', at(.02, .97), { ms: 60000 }); },
  viewcap: () => { hud(); ui.view({ show: true }); ui.caption('Zoya', 'Go for the edge.', { instant: true }); },
  note: () => { S.viewcap(); setTimeout(() => dispatchEvent(new KeyboardEvent('keydown', { key: '2' })), 2300); },
  chapter: () => { ui.letterbox(true); ui.chapter('The back bench', 'Tuesday, 11.40 am', { ms: 60000 }); },
  pens: () => ui.penPicker(PENS, { unlocked: ['trimax', 'anvil', 'gel'], onHover: id => log('hover', id) }).then(id => log('pen', id)),
  locked: () => ui.penPicker(PENS, { unlocked: ['trimax', 'anvil', 'gel'], start: 'regent' }),
  versus: () => { ui.letterbox(true); ui.versus({ name: nm, sub: 'Trimax Glide' }, { name: q.get('rival') || 'Kabir', sub: 'Anvil Metal 05' }, { ms: 60000 }); },
  hud: () => { hud(); ui.power(.62, at(.5, .66), -Math.PI / 2 + .3); [['Oooh!', .2, .36], ['Vi-vek! Vi-vek!', .37, .4], ['Finish him!', .68, .3], ['No way', .85, .38], ['Easy, easy', .84, .4]].forEach(([t, x, y], i) => setTimeout(() => ui.shout(t, at(x, y), { ms: 60000 }), i * 60)); },
  hudedge: () => { hud({ turn: 'rival', round: 3, scores: [1, 1], names: ['WWWWWWWWWWWWWW', 'Mmmmmmmmmmmmmm'] }); ui.crowdMeter(-.8); ui.power(.97, at(.995, .99), 2.4); ui.shout('Off the desk!', at(0, 0), { ms: 60000 }); ui.shout('Hahaha', at(1, .5), { ms: 60000 }); },
  win: () => ui.result({ win: true, title: 'Off the desk he goes', text: 'Very neat work. Kabir owes you a samosa.', stats: { 'Rounds': '2 – 1', 'Longest shot': '41 cm', 'Hardest hit': '86', 'Crowd': 'Yours' }, actions: [{ id: 'next', label: 'Next rival' }, { id: 'again', label: 'Play again' }] }).then(log),
  lose: () => ui.result({ win: false, title: 'Your pen is on the floor', text: 'See me after class.', score: '1/3', stats: [['Rounds', '1 – 2'], ['Longest shot', '22 cm'], ['Hardest hit', '54']], actions: [{ id: 'again', label: 'Rematch' }, { id: 'pen', label: 'Change pen' }, { id: 'quit', label: 'Leave' }] }).then(log),
  toast: () => ui.toast('Neer Gel Fine is now in your pencil box', { ms: 60000 }),
  loading: () => ui.loading(.62, 'Sharpening pencils'),
  loadrun: () => { let p = 0; const t = setInterval(() => { ui.loading(p += .02, 'Opening the classroom'); if (p >= 1) clearInterval(t); }, 50); },
  settings: () => ui.settings(),
  pause: () => { hud(); ui.pause(); },
  mixed: () => { hud(); ui.caption('Zoya', 'Go for the edge. He always leaves the left side open.', { instant: true }); ui.toast('Crowd is with you', { ms: 60000 }); },
};
if (q.has('font')) { ui.root.style.setProperty('--serif', 'Georgia, serif'); ui.root.style.setProperty('--hand', '"Chalkboard SE", cursive'); } // wider than the real Windows fallbacks
if (q.has('lang')) ui.setLang(q.get('lang'));
if (q.has('calm')) ui.setSetting('reducedMotion', true, false);
if (q.get('audio')) import('/src/audio/index.js').then(m => { window.audio = m.audio; addEventListener('pointerdown', () => m.audio.unlock(), { once: true }); });
Object.assign(window, { ui, S });
if (S[q.get('screen')]) S[q.get('screen')](); else for (const k in S) { const b = document.createElement('button'); b.textContent = k; b.className = 'pf-ctl'; b.onclick = () => { ui.hideAll({ bars: true }); S[k](); }; $('bench').append(b); }
window.ready = true;
// Finds text or controls that leave the window or are clipped. Used by tools/ui/shots.sh.
window.overflow = () => [...ui.root.querySelectorAll('h1,h2,p,strong,small,button,input,dd,dt,output,.pf-lab,.pf-note')].filter(e => e.offsetParent && !e.closest('.off') && e.textContent + (e.value || '') !== '').flatMap(e => { const r = e.getBoundingClientRect(), o = []; if (r.width && (r.left < -1 || r.top < -1 || r.right > innerWidth + 1 || r.bottom > innerHeight + 1)) o.push('outside'); if (e.scrollWidth > e.clientWidth + 2 && e.clientWidth && !e.matches('.pf-btn') && getComputedStyle(e).display !== 'inline') o.push('wide'); return o.length ? [`${o} ${e.tagName}.${e.className} "${e.textContent.slice(0, 24)}" ${[r.left, r.top, r.right, r.bottom].map(Math.round)}`] : []; });
