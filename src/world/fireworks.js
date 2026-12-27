import * as THREE from 'three';
/** Fireworks over the skyline: one Points object, bursts recycled on the GPU buffer. start(centre) returns stop(). */
const N = 90, B = 7, COL = ['#ffd28a', '#ff8fa3', '#9fd3ff', '#ffe9c2', '#c6a2ff', '#a8f0c6'];
export function fireworks(engine, centre, { onBurst } = {}) {
  const pos = new Float32Array(N * B * 3), col = new Float32Array(N * B * 3), g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'), r = x.createRadialGradient(32, 32, 0, 32, 32, 32); r.addColorStop(0, '#fff'); r.addColorStop(.25, 'rgba(255,255,255,.75)'); r.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = r; x.fillRect(0, 0, 64, 64);
  const m = new THREE.PointsMaterial({ size: .34, map: new THREE.CanvasTexture(c), vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }), p = new THREE.Points(g, m); p.frustumCulled = false; p.renderOrder = 7; engine.scene.add(p);
  const b = Array.from({ length: B }, () => ({ t: 9, v: new Float32Array(N * 3), o: new THREE.Vector3(), c: new THREE.Color(), rise: 0 })); let next = .2, i = 0;
  const off = engine.onUpdate(dt => {
    if ((next -= dt) < 0) { next = .45 + Math.random() * .9; const q = b[i++ % B]; q.t = -.9; q.o.set(centre.x + (Math.random() - .5) * 15, centre.y + Math.random() * 3.4, centre.z - Math.random() * 3); q.c.set(COL[Math.floor(Math.random() * COL.length)]); const s = 2.1 + Math.random() * 1.7; for (let k = 0; k < N; k++) { const a = Math.random() * 6.283, z = Math.random() * 2 - 1, w = Math.sqrt(1 - z * z), u = s * (.82 + Math.random() * .18); q.v.set([Math.cos(a) * w * u, z * u, Math.sin(a) * w * u], k * 3); } q.done = false; }
    b.forEach((q, j) => { q.t += dt; const t = q.t, up = t < 0; if (!up && !q.done && t < 1) { q.done = true; onBurst?.(q.o); } for (let k = 0; k < N; k++) { const n = (j * N + k) * 3; let f; if (up) { const h = -t / .9; pos[n] = q.o.x; pos[n + 1] = q.o.y - h * h * 6 - k * .012; pos[n + 2] = q.o.z; f = k < 14 ? .5 * (1 - k / 14) : 0; } else { const e = 1 - Math.exp(-2.3 * t); pos[n] = q.o.x + q.v[k * 3] * e; pos[n + 1] = q.o.y + q.v[k * 3 + 1] * e - .55 * t * t; pos[n + 2] = q.o.z + q.v[k * 3 + 2] * e; f = t < 2.4 ? Math.pow(1 - t / 2.4, 1.6) * (t > 1.2 && Math.random() < .35 ? .3 : 1) * 1.7 : 0; } col[n] = q.c.r * f; col[n + 1] = q.c.g * f; col[n + 2] = q.c.b * f; } });
    g.attributes.position.needsUpdate = g.attributes.color.needsUpdate = true;
  });
  return () => { off(); p.removeFromParent(); g.dispose(); m.map.dispose(); m.dispose(); };
}
