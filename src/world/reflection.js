import * as THREE from 'three';
// Planar mirror for polished terrazzo at y = 0, shared by both floors. Half resolution, two blur levels, once per camera per frame.
const QV = 'varying vec2 vU; void main(){ vU = uv; gl_Position = vec4(position.xy, 0., 1.); }';
export class FloorReflection {
  constructor(renderer) {
    this.enabled = true; this.hide = []; this.floors = []; this.scale = .5; this.size = new THREE.Vector2(); this.frame = -1; this.busy = false;
    const rt = (d = false) => new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: d, samples: 0 });
    this.main = rt(true); this.b0 = rt(); this.b1 = rt(); this.t2 = rt(); this.b2 = rt(); this.cam = new THREE.PerspectiveCamera(); this.matrix = new THREE.Matrix4();
    // mirror pixels whose floor point lies outside the rooms are not reflections at all: mask them so the blur cannot bleed sky along the skirting
    this.mask = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, toneMapped: false, uniforms: { t: { value: null }, iv: { value: new THREE.Matrix4() }, e: { value: new THREE.Vector3() } }, vertexShader: QV, fragmentShader: `uniform sampler2D t; uniform mat4 iv; uniform vec3 e; varying vec2 vU;
      float bx(vec2 p, vec4 b){ return step(b.x,p.x)*step(p.x,b.y)*step(b.z,p.y)*step(p.y,b.w); }
      void main(){ vec4 q = iv * vec4( vU*2.-1., 1., 1. ); vec3 d = q.xyz/q.w - e; float a = 0.; if( d.y > 1e-5 ){ vec2 p = e.xz - d.xz * ( e.y / d.y ); a = max( max( bx(p,vec4(-4.5,4.5,-4.96,5.)), bx(p,vec4(4.7,7.66,-7.,22.)) ), bx(p,vec4(4.4,4.8,-4.2,-3.2)) ); } gl_FragColor = vec4( min( texture2D(t,vU).rgb, vec3(14.) ) * a, a ); }` });
    this.uniforms = { tR1: { value: this.b1.texture }, tR2: { value: this.b2.texture }, uRM: { value: this.matrix }, uRK: { value: 1 } };
    this.pars = `varying vec3 vWP; uniform sampler2D tR1, tR2; uniform mat4 uRM; uniform float uRK;
      vec3 floorReflection( vec3 wp, float rough ) { vec4 p = uRM * vec4( wp, 1. ); vec2 uv = p.xy / p.w; float w = clamp( ( rough - .16 ) * 4.2, .35, .8 ); vec4 c = mix( texture2D( tR1, uv ), texture2D( tR2, uv ), w ); return c.rgb / max( c.a, .03 ) * uRK; }`;
    this.blur = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, toneMapped: false, uniforms: { t: { value: null }, d: { value: new THREE.Vector2() } }, vertexShader: QV, fragmentShader: `uniform sampler2D t; uniform vec2 d; varying vec2 vU; void main(){ vec4 c = texture2D(t,vU) * .1964; float w[4]; w[0]=.1747; w[1]=.1210; w[2]=.0702; w[3]=.0359; for(int i=0;i<4;i++){ vec2 o=d*(float(i)+1.); c+=( texture2D(t,vU+o) + texture2D(t,vU-o) )*w[i]; } gl_FragColor=c; }` });
    this.qs = new THREE.Scene(); this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.blur); this.quad.frustumCulled = false; this.qs.add(this.quad); this.qc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); this.renderer = renderer;
  }
  attach(mesh) { this.floors.push(mesh); mesh.onBeforeRender = (r, s, c) => this.render(r, s, c) }
  // called once per frame: resolution for the zone, and whether the mirror is due (every second frame, at once after a camera cut)
  prepare(frame, scale, every = 2) { this.scale = scale; this.due = every < 2 || frame % 2 === 1; this.setSize() }
  // does any part of the floor project onto the screen? (grid of view rays against the two room footprints)
  sees(camera) { const o = this._o ??= new THREE.Vector3(), d = this._d ??= new THREE.Vector3(); o.setFromMatrixPosition(camera.matrixWorld); for (let j = 0; j < 7; j++) for (let i = 0; i < 7; i++) { d.set(i / 3 - 1, j / 3 - 1, .5).unproject(camera).sub(o); if (d.y > -1e-4) continue; const k = -o.y / d.y, x = o.x + d.x * k, z = o.z + d.z * k; if ((x > -4.5 && x < 4.6 && z > -5 && z < 5) || (x >= 4.6 && x < 7.7 && z > -7 && z < 22)) return true } return false }
  setSize() { const v = this.renderer.getDrawingBufferSize(new THREE.Vector2()); if (v.equals(this.size) && this._s === this.scale) return; this.size.copy(v); this._s = this.scale; this.fresh = true; const w = Math.max(4, v.x * this.scale | 0), h = Math.max(4, v.y * this.scale | 0); this.main.setSize(w, h); this.b0.setSize(w, h); this.b1.setSize(w, h); this.t2.setSize(w >> 1, h >> 1); this.b2.setSize(w >> 1, h >> 1) }
  pass(r, src, dst, dx, dy) { this.blur.uniforms.t.value = src.texture; this.blur.uniforms.d.value.set(dx, dy); r.setRenderTarget(dst); r.render(this.qs, this.qc) }
  render(r, scene, camera) {
    if (this.busy || !camera.isPerspectiveCamera) return; const f = r.info.render.frame; if (this.last === f && this.lastCam === camera) return; this.last = f; this.lastCam = camera;
    this.uniforms.uRK.value = this.enabled ? 1 : 0; if (!this.enabled) return;
    const L = this._last ??= new THREE.Matrix4(), M = camera.matrixWorld.elements, l = L.elements, cut = this.fresh || Math.hypot(M[12] - l[12], M[13] - l[13], M[14] - l[14]) > .12 || M[8] * l[8] + M[9] * l[9] + M[10] * l[10] < .998; if (this.due === false && !cut) return; if (!this.sees(camera)) return; L.copy(camera.matrixWorld); this.fresh = false; this.due = false; this.busy = true; if (this.size.x === 0) this.setSize();
    const c = this.cam, e = new THREE.Vector3().setFromMatrixPosition(camera.matrixWorld), q = new THREE.Matrix4().extractRotation(camera.matrixWorld), fw = new THREE.Vector3(0, 0, -1).applyMatrix4(q), up = new THREE.Vector3(0, 1, 0).applyMatrix4(q);
    c.position.set(e.x, -e.y, e.z); c.up.set(up.x, -up.y, up.z).negate(); c.up.set(-up.x, up.y, -up.z); c.lookAt(e.x + fw.x, -(e.y + fw.y), e.z + fw.z); c.near = camera.near; c.far = camera.far; c.projectionMatrix.copy(camera.projectionMatrix); c.updateMatrixWorld();
    this.matrix.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse);
    this.mask.uniforms.iv.value.copy(c.projectionMatrix).invert().premultiply(c.matrixWorld); this.mask.uniforms.e.value.copy(c.position);
    // oblique near plane on the floor so nothing below it shows
    const pl = new THREE.Plane(new THREE.Vector3(0, 1, 0), -.004).applyMatrix4(c.matrixWorldInverse), cp = new THREE.Vector4(pl.normal.x, pl.normal.y, pl.normal.z, pl.constant), P = c.projectionMatrix.elements, Q = new THREE.Vector4((Math.sign(cp.x) + P[8]) / P[0], (Math.sign(cp.y) + P[9]) / P[5], -1, (1 + P[10]) / P[14]); cp.multiplyScalar(2 / cp.dot(Q)); P[2] = cp.x; P[6] = cp.y; P[10] = cp.z + 1; P[14] = cp.w;
    // parts of people that a blurred floor can never show
    if (!this._people || (this._n = (this._n || 0) + 1) % 40 === 0) { this._people = []; scene.traverse(o => { if (o.isSkinnedMesh && (o.material.transparent || /teeth|tongue|eyes|brows|lashes|buckle|crest|glasses/.test(o.name))) this._people.push(o) }) }
    const people = this._people.filter(o => o.visible); people.forEach(o => o.visible = false);
    const prev = r.getRenderTarget(), au = r.shadowMap.autoUpdate, ac = r.autoClear, vis = this.hide.map(o => o.visible), fv = this.floors.map(o => o.visible); this.hide.forEach(o => o.visible = false); this.floors.forEach(o => o.visible = false); r.shadowMap.autoUpdate = false; r.autoClear = true;
    r.setRenderTarget(this.main); r.render(scene, c); people.forEach(o => o.visible = true); this.hide.forEach((o, i) => o.visible = vis[i]); this.floors.forEach((o, i) => o.visible = fv[i]);
    const w = this.main.width, h = this.main.height; this.quad.material = this.mask; this.mask.uniforms.t.value = this.main.texture; r.setRenderTarget(this.b0); r.render(this.qs, this.qc); this.quad.material = this.blur; this.pass(r, this.b0, this.b2, 1.2 / w, 0); this.pass(r, this.b2, this.b1, 0, 1.6 / h); this.pass(r, this.b1, this.t2, 3.2 / w, 0); this.pass(r, this.t2, this.b2, 0, 5.4 / h); this.pass(r, this.b2, this.t2, 5 / w, 0); this.pass(r, this.t2, this.b2, 0, 8 / h);
    r.shadowMap.autoUpdate = au; r.autoClear = ac; r.setRenderTarget(prev); this.last = r.info.render.frame; this.busy = false;
  }
}
