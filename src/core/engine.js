import * as THREE from 'three';
import { EffectComposer, RenderPass, EffectPass, BloomEffect, DepthOfFieldEffect, SMAAEffect, SMAAPreset, ToneMappingEffect, ToneMappingMode, Effect, BlendFunction, KernelSize } from 'postprocessing';
import { N8AOPostPass } from 'n8ao';

class GradeEffect extends Effect {
  constructor() {
    super('Grade', /* glsl */`
      uniform float uSat, uCon, uVig, uGrain, uWarm, uDream, uFlash; uniform vec3 uFlashCol;
      float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)) + time*3.1)*43758.5453); }
      void mainImage(const in vec4 c, const in vec2 uv, out vec4 o){
        vec3 k = c.rgb; float l = dot(k, vec3(.2126,.7152,.0722));
        k = mix(vec3(l), k, uSat); k = mix(vec3(.42), k, uCon);
        k *= mix(vec3(1.), vec3(1.035,1.005,.955), uWarm);                     // warm highlights
        k += (1.-smoothstep(0.,.35,l))*vec3(-.004,.002,.010)*uWarm;            // cool shadows
        k = mix(k, mix(vec3(l)*vec3(.80,.90,1.18), vec3(1.05,.95,.78), smoothstep(.3,.9,l))*1.06, uDream*.62);
        vec2 d = uv-.5; d.x *= mix(1., resolution.x/resolution.y, .35);
        k *= 1. - uVig*smoothstep(.28,.86,length(d));
        k += (h(uv*resolution)-.5)*uGrain;
        k = mix(k, uFlashCol, uFlash);
        o = vec4(clamp(k,0.,1.), c.a);
      }`, { uniforms: new Map([['uSat', 1.04], ['uCon', 1.06], ['uVig', .34], ['uGrain', .008], ['uWarm', 1], ['uDream', 0], ['uFlash', 0]].map(([k, v]) => [k, new THREE.Uniform(v)]).concat([['uFlashCol', new THREE.Uniform(new THREE.Color(1, .98, .94))]])) });
  }
  set(k, v) { this.uniforms.get(k).value = v; } get(k) { return this.uniforms.get(k).value; }
}

export class Engine {
  constructor(canvas) {
    this.canvas = canvas; this.scene = new THREE.Scene(); this.camera = new THREE.PerspectiveCamera(40, 1, .03, 90);
    const r = this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, stencil: false, depth: false, powerPreference: 'high-performance' });
    r.localClippingEnabled = true; r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.toneMapping = THREE.NoToneMapping;
    this.time = 0; this.timeScale = 1; this.fast = 1; this.paused = false; this.updaters = new Set(); this.timers = []; this.tweens = new Set();
    this.quality = 'high'; this._ft = 16; this._adapt = 0; this.maxPR = Math.min(devicePixelRatio || 1, 2);
    this.focus = { dist: 3, range: 1.6, bokeh: 2.2 };
    this._build(); addEventListener('resize', () => this.resize()); this.resize();
  }
  _build() {
    const { scene, camera } = this;
    const c = this.composer = new EffectComposer(this.renderer, { frameBufferType: THREE.HalfFloatType, multisampling: 4 });
    c.addPass(new RenderPass(scene, camera));
    const ao = this.ao = new N8AOPostPass(scene, camera, 1, 1);
    Object.assign(ao.configuration, { aoRadius: .55, distanceFalloff: .6, intensity: 2.1, gammaCorrection: false, halfRes: true, depthAwareUpsampling: true }); ao.setQualityMode('Medium'); c.addPass(ao);
    this.dof = new DepthOfFieldEffect(camera, { worldFocusDistance: 3, worldFocusRange: 1.6, bokehScale: 2.2, resolutionScale: .5 });
    this.dofPass = new EffectPass(camera, this.dof); c.addPass(this.dofPass);
    this.bloom = new BloomEffect({ intensity: .38, luminanceThreshold: .95, luminanceSmoothing: .35, mipmapBlur: true, radius: .72 });
    this.tone = new ToneMappingEffect({ mode: ToneMappingMode.AGX }); this.grade = new GradeEffect();
    c.addPass(new EffectPass(camera, this.bloom, this.tone, this.grade));
    c.addPass(new EffectPass(camera, new SMAAEffect({ preset: SMAAPreset.HIGH })));
  }
  setQuality(q) { this.quality = q; this.ao.enabled = q !== 'low'; this.dofPass.enabled = q !== 'low'; this.maxPR = Math.min(devicePixelRatio || 1, q === 'high' ? 2 : q === 'medium' ? 1.25 : 1); this.scale = 1; this.composer.multisampling = q === 'high' ? 4 : 0; this.resize(); }
  resize() {
    const w = innerWidth, h = innerHeight; this.scale ??= 1; const cap = Math.sqrt(3.2e6 / (w * h));         // never shade more than ~3.2 MP
    this.renderer.setPixelRatio(Math.min(this.maxPR, cap) * this.scale); this.composer.setSize(w, h); this.camera.aspect = w / h; this.camera.updateProjectionMatrix();
  }
  // -- time helpers, all in game time so pause, slow motion and fast-forward stay consistent
  wait(s, real = false) { return new Promise(res => this.timers.push({ left: s, res, real })); }
  tween(dur, fn, ease = easeInOut, real = false) { return new Promise(res => { const t = { t: 0, dur: Math.max(dur, 1e-4), fn, ease, res, real }; this.tweens.add(t); }); }
  onUpdate(f) { this.updaters.add(f); return () => this.updaters.delete(f); }
  start() { this._last = performance.now(); this.renderer.setAnimationLoop(() => this.frame()); }
  frame() {
    const now = performance.now(), raw = (now - this._last) / 1000; this._last = now; this._adaptive(raw);
    const rdt = this.paused ? 0 : Math.min(raw, .05) * this.fast, dt = rdt * this.timeScale;
    // fast-forward runs in small steps so physics and animation stay stable
    const n = Math.max(1, Math.ceil(rdt / .05)); for (let i = 0; i < n; i++) this.step(dt / n, rdt / n);
    this.dof.cocMaterial.worldFocusDistance = this.focus.dist; this.dof.cocMaterial.worldFocusRange = this.focus.range; this.dof.bokehScale = this.focus.bokeh;
    this.composer.render(raw);
  }
  step(dt, rdt) {
    this.time += dt;
    for (const t of [...this.tweens]) { t.t = Math.min(t.t + (t.real ? rdt : dt) / t.dur, 1); t.fn(t.ease(t.t)); if (t.t >= 1) { this.tweens.delete(t); t.res(); } }
    const due = []; this.timers = this.timers.filter(t => (t.left -= t.real ? rdt : dt) > 0 || (due.push(t), false)); due.forEach(t => t.res());
    for (const f of this.updaters) f(dt, rdt);
  }
  _adaptive(raw) {
    if (document.hidden || raw > .2) return; this._ft += (raw * 1000 - this._ft) * .04; this._adapt += raw; if (this._adapt < 2.5) return; this._adapt = 0;
    if (this._ft > 21 && this.scale > .62) { this.scale = Math.max(.62, this.scale - .1); this.resize(); } else if (this._ft < 12 && this.scale < 1) { this.scale = Math.min(1, this.scale + .05); this.resize(); }
  }
}
export const lerp = (a, b, t) => a + (b - a) * t, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const easeInOut = t => t * t * (3 - 2 * t), easeOut = t => 1 - (1 - t) ** 3, easeIn = t => t * t * t, linear = t => t, easeBack = t => 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2;
export const damp = (a, b, k, dt) => lerp(a, b, 1 - Math.exp(-k * dt));
