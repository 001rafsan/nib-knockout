import * as THREE from 'three';
import { gltfLoader } from '../core/gltf.js';
import { HDRLoader } from 'three/examples/jsm/loaders/HDRLoader.js';
import LM from './lightmaps.json';
import { backdrop } from './backdrop.js';
// Rhea's rooftop party. A set of its own, 60 m away from the school, loaded only when the story needs it.
export const OFFSET = 60;
let current = null, driver = false; export const getTerrace = () => current; export const driveTerrace = () => { driver = true };
// lights the world borrows while the terrace is on: sun -> moon behind the skyline, arena spot -> warm key above the party. Local coordinates.
export const RIG = { moonDir: new THREE.Vector3(-.36, -.62, .70).normalize(), moonColor: new THREE.Color(.55, .68, 1), keyPos: [-2.4, 6.4, 5.2], keyAt: [.5, .4, -.6], keyColor: new THREE.Color(1, .78, .54) };
// gi: baked light, env: probe on characters, key: warm spot, moon, bulb: visible lamps, sky
export const NIGHT = { day: { gi: 1, env: 1, key: 1, moon: 1, bulb: 1, sky: 1 }, arena: { gi: .62, env: .7, key: 1.15, moon: .9, bulb: .8, sky: .8 }, dream: { gi: 1.12, env: 1.15, key: 1.15, moon: 1.3, bulb: 1.35, sky: 1.25 } };
const V = (x, y, z) => new THREE.Vector3(x + OFFSET, y, z);

export async function loadTerrace(renderer, { onProgress = () => {}, base = import.meta.env?.BASE_URL ?? '/' } = {}) {
  if (current) return current;
  const group = new THREE.Group(); group.name = 'terrace'; group.position.x = OFFSET; group.visible = false; let n = 0, g0 = 0; const tick = () => onProgress(Math.min(1, g0 * .7 + n / 3 * .3)), tl = new THREE.TextureLoader();
  const tex = async u => { const t = await tl.loadAsync(base + u); t.colorSpace = THREE.SRGBColorSpace; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; n++; tick(); return t };
  const [gltf, lm, sky, hdr] = await Promise.all([gltfLoader().loadAsync(`${base}models/terrace.glb`, e => { g0 = e.total ? e.loaded / e.total : .5; tick() }), tex('textures/env/lm_T.webp'), tex('textures/env/skyline.webp'), new HDRLoader().setDataType(THREE.HalfFloatType).loadAsync(`${base}hdri/env_terrace.hdr`).then(t => (n++, tick(), t))]);
  g0 = 1; lm.flipY = false; lm.channel = 1; hdr.mapping = THREE.EquirectangularReflectionMapping; const pm = new THREE.PMREMGenerator(renderer), env = pm.fromEquirectangular(hdr).texture; hdr.dispose(); pm.dispose();
  const U = { gi: { value: new THREE.Color(1, 1, 1) }, t: { value: 0 }, bulb: { value: 1 }, sky: { value: new THREE.Color(1, 1, 1) } }, mats = new Map(), envMats = [], aniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  const EMIT = { bulb: [7, 3.5, 1.25], fairy: [7, 3.7, 1.3], neon: [3.6, 1.55, .55], warmglow: [1.5, .74, .28], flame: [7, 3.6, 1.2] };
  function mat(src, lit) {
    const k = src.name, key = k + lit; if (mats.has(key)) return mats.get(key); let m;
    if (EMIT[k]) { // lamps: steady bulbs, twinkling fairy lights, flickering flames
      m = new THREE.ShaderMaterial({ uniforms: { t: U.t, k: U.bulb, c: { value: new THREE.Vector3(...EMIT[k]) } }, vertexShader: `varying vec3 vP,vN; void main(){ vec3 p=position; vP=(modelMatrix*vec4(p,1.)).xyz; vN=normalize(normalMatrix*normal); gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.); }`,
        fragmentShader: `uniform float t,k; uniform vec3 c; varying vec3 vP,vN; float h(vec3 p){ return fract(sin(dot(floor(p*9.),vec3(12.98,78.23,37.71)))*43758.5); } void main(){ vec3 o=c*k; ${k === 'fairy' ? 'float a=h(vP); o*=.35+.9*pow(.5+.5*sin(t*(.7+a*1.3)+a*40.),2.);' : k === 'flame' ? 'float a=h(vP*.5); o*=.8+.2*sin(t*9.+a*30.)*sin(t*5.3+a*17.);' : k === 'bulb' ? 'o*=.45+.75*abs(normalize(vN).z);' : ''} gl_FragColor=vec4(o,1.);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }` }); m.name = k; mats.set(key, m); return m }
    m = new THREE.MeshStandardMaterial({ name: 't_' + k, map: src.map, normalMap: src.normalMap, roughnessMap: src.roughnessMap, metalnessMap: src.metalnessMap, roughness: src.roughness, metalness: src.metalness, color: src.color, side: src.side, envMap: env }); if (src.normalMap) m.normalScale.copy(src.normalScale); envMats.push(m);
    for (const t of [m.map, m.normalMap, m.roughnessMap]) if (t) t.anisotropy = aniso;
    if (k === 'pal') for (const t of [m.map, m.roughnessMap]) { t.generateMipmaps = false; t.minFilter = t.magFilter = THREE.NearestFilter }
    if (k === 'leaf') { m.side = THREE.DoubleSide; m.roughness = .55 }
    if (k === 'glass') { m.map = null; m.color.set(0xffffff); m.roughness = .03; m.transparent = true; m.depthWrite = false; m.side = THREE.DoubleSide }
    if (lit) { m.lightMap = lm; m.lightMapIntensity = LM.T }
    m.onBeforeCompile = s => { s.uniforms.uGI = U.gi; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 uGI;');
      if (lit) s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_maps>', `vec3 lmE = texture2D( lightMap, vLightMapUv ).rgb * lightMapIntensity * uGI; irradiance += lmE;
        #if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )
          radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness ) * smoothstep( 0., 1.2, dot( lmE, vec3( .3, .59, .11 ) ) + .15 );
        #endif`);
      if (k === 'glass') s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', `float fr = .035 + .965 * pow( 1. - abs( dot( normal, normalize( vViewPosition ) ) ), 5. ); diffuseColor.a = clamp( .02 + fr * .6, 0., .8 ); outgoingLight = totalSpecular / max( diffuseColor.a, .03 );
        #include <opaque_fragment>`) };
    m.customProgramCacheKey = () => 't' + k + lit; mats.set(key, m); return m;
  }
  const nodes = {}, root = gltf.scene; root.updateMatrixWorld(true); root.traverse(o => { if (o.name && !nodes[o.name]) nodes[o.name] = o; if (!o.isMesh) return; let p = o; while (p && !p.userData.zone && p.parent) p = p.parent; const k = o.material.name, lit = !!p?.userData.lm; o.material = mat(o.material, lit); const em = !!EMIT[k]; o.castShadow = !em && k !== 'glass' && k !== 'deck' && k !== 'tart' && !/shell|flowers/.test(p?.name || ''); o.receiveShadow = !em; if (k === 'glass') o.renderOrder = 5 });
  group.add(root);
  // movable furniture: clean groups with their origin on the floor
  for (const [name, x, z] of [['terrace_table', 0, 1], ['terrace_chair_a', 0, 1.52], ['terrace_chair_b', 0, .48]]) { const o = nodes[name], g = new THREE.Group(); g.name = name; g.position.set(x, 0, z); group.add(g); g.updateMatrix(); o.updateMatrix(); root.updateMatrix(); const M = new THREE.Matrix4().copy(o.matrix); o.removeFromParent(); o.matrix.copy(M).premultiply(g.matrix.clone().invert()); o.matrix.decompose(o.position, o.quaternion, o.scale); o.name = name + '_mesh'; g.add(o); nodes[name] = g }
  // soft halos around the bulbs, one draw call
  { const c = [], b = nodes.terrace_bulbs; b.traverse(o => { if (!o.isMesh) return; const p = o.geometry.attributes.position, v = new THREE.Vector3(), seen = new Map(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld); let f = false; for (const [q, l] of seen) if (l.distanceToSquared(v) < .012) { f = true; break } if (!f) { seen.set(i, v.clone()); c.push(v.x, v.y, v.z) } } });
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(c, 3)); const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { k: U.bulb, px: { value: 1 } }, vertexShader: 'uniform float px; void main(){ vec4 v=modelViewMatrix*vec4(position,1.); gl_Position=projectionMatrix*v; gl_PointSize=min(px*.34/-v.z,150.); }', fragmentShader: `uniform float k; void main(){ float r=length(gl_PointCoord-.5)*2.; gl_FragColor=vec4(vec3(1.,.55,.24)*k*.20*pow(max(0.,1.-r),3.4),1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }` });
    const p = new THREE.Points(g, m), s = new THREE.Vector2(); p.renderOrder = 6; p.frustumCulled = false; p.onBeforeRender = (r, _, cam) => { const t = r.getRenderTarget(); m.uniforms.px.value = (t ? t.height : r.getDrawingBufferSize(s).y) * cam.projectionMatrix.elements[5] * .5 }; group.add(p); nodes.terrace_halos = p }
  const dome = backdrop(sky, U.sky, 4, new THREE.Vector3(OFFSET, 1.6, 0)); dome.scale.setScalar(.72); group.add(dome);

  const S = (x, z, r, y = 0) => ({ position: V(x, y, z), rotationY: r }), to = (x, z, tx, tz) => S(x, z, Math.atan2(tx - x, tz - z));
  const spots = { entrance: S(2, 5.1, Math.PI), rhea: S(-.6, -2.6, Math.PI / 2), player: S(.5, -2.6, -Math.PI / 2), friends_1: to(-1.75, .55, 0, 1), friends_2: to(1.75, .5, 0, 1), friends_3: to(-1.6, 2.1, 0, 1), friends_4: to(1.65, 2.2, 0, 1), friends_5: to(-4.35, .55, -2, 1), friends_6: to(-3.6, -2.4, -.6, -2.6), dance_a: S(3.4, -1.9, Math.PI / 2, .03), dance_b: S(4.4, -1.9, -Math.PI / 2, .03), food: S(-4.6, -1.0, -Math.PI / 2) };
  const B = (name, a, b) => ({ type: 'box', name, min: V(...a), max: V(...b) });
  const colliders = [B('terrace_table', [-.65, 0, .725], [.65, .75, 1.275]), B('food_table', [-6, 0, -2.53], [-5.08, .77, .53]), B('pergola', [-2.25, 0, -6], [2.25, 3, -4.3]), B('parapet_n', [-7, 0, -6.2], [7, 1.13, -5.95]), B('parapet_w', [-7.2, 0, -6], [-6.95, 1.13, 6]), B('parapet_e', [6.95, 0, -6], [7.2, 1.13, 6]), B('stair_wall', [-7, 0, 5.95], [7, 3, 6.3]), B('low_table', [-4.75, 0, 3.2], [-3.95, .31, 4])];
  const T = current = { group, nodes, env, spots, colliders, uniforms: U, envMats, offset: OFFSET,
    desk: () => ({ position: V(0, 0, 1), topY: .75, halfX: .65, halfZ: .275, node: nodes.terrace_table }),
    getSeat: s => ({ position: V(0, 0, s === 'b' ? .48 : 1.52), rotationY: s === 'b' ? 0 : Math.PI, seatY: .448, node: nodes['terrace_chair_' + (s === 'b' ? 'b' : 'a')] }),
    tick(dt) { U.t.value += dt }, update(dt) { if (!driver) T.tick(dt) } };
  return T;
}
