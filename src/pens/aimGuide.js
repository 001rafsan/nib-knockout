// In-world aim guide: a tapered arrow that follows the predicted path, fading dots beyond it, a contact ring, the pull line and the strike marker.
import * as THREE from 'three';

const N = 96, HALF = 0.021;                       // rows along the strip, half width of the strip in metres
const vert = /* glsl */`attribute vec2 sd; varying vec2 vS; varying vec2 vUv2; void main(){ vS = sd; vUv2 = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;
const head = /* glsl */`varying vec2 vS; varying vec2 vUv2; uniform float uPower, uFade, uLen, uTime, uEnd;

// Ink blue, amber, correction red: deep and saturated, because the desk is pale and the film curve washes light colours out.
vec3 heat(float p){ vec3 b = vec3(0.012, 0.055, 0.46), a = vec3(1.0, 0.27, 0.002), r = vec3(0.78, 0.008, 0.012); return mix(mix(b, a, smoothstep(0.35, 0.44, p)), r, smoothstep(0.62, 0.92, p)); }
float cover(float d){ float w = max(fwidth(d), 1e-6); return clamp(0.5 - d / w, 0.0, 1.0); }
// d: signed distance in metres. Colour, a thin darker rim, then a soft contact shadow on the wood.
void put(vec3 c, float d, float rim, float soft, float a){
  float f = cover(d), o = cover(d - rim), sh = 0.60 * exp(-max(d - rim, 0.0) / soft), al = max(o, sh) * a * uFade; if (al < 0.004) discard;
  gl_FragColor = vec4(mix(vec3(0.018, 0.010, 0.006), mix(c * 0.16, c, f), o), al);
#include <colorspace_fragment>
}`;
const arrowFrag = head + /* glsl */`void main(){
  float s = vS.x, d = abs(vS.y), hl = min(0.027, uLen * 0.55), neck = uLen - hl;
  float w = mix(0.0015, 0.0050, smoothstep(0.0, 1.0, s / max(uLen, 1e-3)));
  float body = max(d - w, s - neck), tri = max(d * 0.90 - (uLen - s) * 0.43, neck - 0.0055 * (1.0 - d / 0.0129) - s);   // swept-back tail
  float sheen = 0.16 * smoothstep(0.75, 1.0, sin(s * 90.0 - uTime * 5.0));
  put(heat(uPower) * (1.0 + sheen), min(body, tri), 0.0009, 0.0032, smoothstep(0.0, 0.022, s) * (1.0 - smoothstep(0.016, 0.0205, d)));
}`;
const dotFrag = head + /* glsl */`void main(){
  float s = vS.x - uLen - 0.005, c = 0.0135, q = mod(s, c) - c * 0.5, t = clamp(s / max(uEnd - uLen, 1e-3), 0.0, 1.0); if (s < 0.0 || vS.x > uEnd) discard;
  put(heat(uPower), length(vec2(q, vS.y)) - mix(0.0027, 0.0013, t), 0.0006, 0.0014, 1.0 - t * t * 0.7);
}`;
const ringFrag = head + /* glsl */`uniform float uDot, uSize; void main(){
  vec2 p = (vUv2 - 0.5) * 2.0; float r = length(p), d = abs(r - 0.60) - mix(0.075, 0.115, uDot), a = atan(p.y, p.x);
  if (uDot < 0.5) d = max(d, 0.20 - abs(fract(a / 1.5707963 + uTime * 0.10) - 0.5)); else d = min(d, r - 0.17);
  put(mix(heat(uPower), vec3(1.0, 0.97, 0.90), uDot * step(r, 0.36)), d * uSize, 0.0007, 0.0014, 1.0 - smoothstep(0.86, 1.0, r));
}`;
const pullFrag = head + /* glsl */`void main(){
  float t = vS.x / uLen, d = max(abs(vS.y) - mix(0.0016, 0.0007, t), vS.x - uLen); d = min(d, length(vec2(vS.x - uLen, vS.y)) - 0.0038);
  put(heat(uPower), d, 0.0006, 0.0018, 0.9);
}`;

export class AimGuide {
  constructor(parent) {
    this.group = new THREE.Group(); this.group.name = 'aim_guide'; this.group.visible = false; parent.add(this.group); this.fade = 0; this.want = 0;
    this.u = { uPower: { value: 0 }, uFade: { value: 0 }, uTime: { value: 0 } };
    const mat = (f, extra, depthTest = true) => new THREE.ShaderMaterial({ vertexShader: vert, fragmentShader: f, uniforms: { ...this.u, uLen: { value: 0.1 }, uEnd: { value: 0.1 }, ...extra }, transparent: true, depthWrite: false, depthTest, side: THREE.DoubleSide, toneMapped: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 });
    const strip = () => { const g = new THREE.BufferGeometry(), idx = []; g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 6), 3)); g.setAttribute('sd', new THREE.BufferAttribute(new Float32Array(N * 4), 2)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(N * 4), 2)); for (let i = 0; i < N - 1; i++) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } g.setIndex(idx); return g; };
    const add = (g, m, o) => { const e = new THREE.Mesh(g, m); e.frustumCulled = false; e.renderOrder = o; e.castShadow = e.receiveShadow = false; this.group.add(e); return e; };
    const path = strip(), q = new THREE.PlaneGeometry(1, 1); q.rotateX(-Math.PI / 2); q.setAttribute('sd', new THREE.BufferAttribute(new Float32Array(8), 2));
    this.dots = add(path, mat(dotFrag), 20); this.arrow = add(path, mat(arrowFrag), 21); this.pull = add(strip(), mat(pullFrag), 22);
    this.hit = add(q, mat(ringFrag, { uDot: { value: 0 }, uSize: { value: 0.018 } }), 23); this.mark = add(q, mat(ringFrag, { uDot: { value: 1 }, uSize: { value: 0.0135 } }, false), 24); this.hit.scale.setScalar(0.036); this.mark.scale.setScalar(0.027);
  }

  #lay(mesh, pts, y) {   // pts: [{x, z}], evenly resampled to N rows
    const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i].x - pts[i - 1].x, pts[i].z - pts[i - 1].z)); const total = L.at(-1), pos = mesh.geometry.attributes.position, sd = mesh.geometry.attributes.sd; let k = 0, dx = 0, dz = 0;
    for (let i = 0; i < N; i++) {
      const s = total * i / (N - 1); while (k < L.length - 2 && L[k + 1] < s) k++; const a = pts[k], b = pts[k + 1], l = (L[k + 1] - L[k]) || 1e-6, t = (s - L[k]) / l, ex = (b.x - a.x) / l, ez = (b.z - a.z) / l;
      if (i === 0) { dx = ex; dz = ez; } else { dx += (ex - dx) * 0.35; dz += (ez - dz) * 0.35; } const n = Math.hypot(dx, dz) || 1, x = a.x + (b.x - a.x) * t, z = a.z + (b.z - a.z) * t;
      pos.setXYZ(i * 2, x - dz / n * HALF, y, z + dx / n * HALF); pos.setXYZ(i * 2 + 1, x + dz / n * HALF, y, z - dx / n * HALF); sd.setXY(i * 2, s, HALF); sd.setXY(i * 2 + 1, s, -HALF);
    }
    pos.needsUpdate = sd.needsUpdate = true; return total;
  }

  /** strike {x,y,z} on the pen, dir {x,z}, path [{x,z}] of the pen centre (with .hit), power 0..1, hand {x,z}|null, reach metres of dots beyond the arrow. */
  show({ strike, dir, path, power, hand = null, reach = 0.2, top = 0.006 }) {
    this.want = 1; this.group.visible = true; this.u.uPower.value += (power - this.u.uPower.value) * 0.6;
    // Start on the strike point and blend over to the centre path so that the arrow always leaves the finger.
    const base = path.length > 2 ? path : [{ x: strike.x, z: strike.z }, { x: strike.x + dir.x * 0.1, z: strike.z + dir.z * 0.1 }], ox = strike.x - base[0].x, oz = strike.z - base[0].z, full = 0.055 + power * 0.150, want = full + 0.012 + reach;
    const pts = []; let run = 0, atHit = Infinity; for (let i = 0; i < base.length && run < want; i++) { const p = base[i]; if (i) run += Math.hypot(p.x - base[i - 1].x, p.z - base[i - 1].z); if (path.hit && i === path.hitIndex) atHit = run; const k = Math.exp(-run * 9), q = { x: p.x + ox * k, z: p.z + oz * k }; if (!pts.length || Math.hypot(q.x - pts.at(-1).x, q.z - pts.at(-1).z) > 1e-4) pts.push(q); }
    // The solid arrow stops where the pens meet; the dots carry on along the way your own pen will go.
    const len = Math.max(0.045, Math.min(full, atHit));
    if (run < len + 0.004 || pts.length < 3) { const e = pts.at(-1), g = pts.length > 2 ? pts.at(-3) : null, dx = g ? e.x - g.x : dir.x, dz = g ? e.z - g.z : dir.z, l = Math.hypot(dx, dz) || 1; for (let i = 1; i <= 6; i++) pts.push({ x: e.x + dx / l * (len - run + 0.004) * i / 6, z: e.z + dz / l * (len - run + 0.004) * i / 6 }); }
    const total = this.#lay(this.arrow, pts, 0.0007); this.arrow.material.uniforms.uLen.value = this.dots.material.uniforms.uLen.value = Math.min(len, total - 0.002); this.dots.material.uniforms.uEnd.value = total;
    const h = path.hit && run >= 0 ? path.hit : null; this.hit.visible = !!h; if (h) this.hit.position.set(h.x, 0.0009, h.z);
    this.mark.position.set(strike.x, top + 0.0008, strike.z);
    this.pull.visible = !!hand && Math.hypot(hand.x - strike.x, hand.z - strike.z) > 0.006; if (this.pull.visible) { const l = Math.hypot(hand.x - strike.x, hand.z - strike.z), e = 1 + 0.004 / l; const t = this.#lay(this.pull, [strike, { x: strike.x + (hand.x - strike.x) * e, z: strike.z + (hand.z - strike.z) * e }], 0.0009); this.pull.material.uniforms.uLen.value = t - 0.004; }
  }

  hide() { this.want = 0; }
  update(dt) { this.u.uTime.value += dt; if (this.fade === this.want) return; const s = dt * (this.want ? 14 : 7); this.fade += Math.max(-s, Math.min(s, this.want - this.fade)); this.u.uFade.value = this.fade * this.fade * (3 - 2 * this.fade); this.group.visible = this.fade > 0.001; }
  dispose() { this.group.removeFromParent(); this.group.traverse(o => { o.geometry?.dispose(); o.material?.dispose(); }); }
}
