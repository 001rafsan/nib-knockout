import * as THREE from 'three';
import { gltfLoader } from '../core/gltf.js';
import { HDRLoader } from 'three/examples/jsm/loaders/HDRLoader.js';
import LM from './lightmaps.json';
import { drawSlide, BOARD_W, BOARD_H } from './board.js';
import { FloorReflection } from './reflection.js';
import { backdrop } from './backdrop.js';
import { getTerrace, driveTerrace, RIG, NIGHT, OFFSET } from './terrace.js';
export { loadTerrace } from './terrace.js';

// ---- light rig: must match tools/environment/lights.py
const ELEV = THREE.MathUtils.degToRad(25), AZ = .28;
export const SUN_DIR = new THREE.Vector3(Math.cos(ELEV) / Math.hypot(1, AZ), -Math.sin(ELEV), -AZ * Math.cos(ELEV) / Math.hypot(1, AZ)); // travel direction
const SUN = 8.5, SUN_COLOR = new THREE.Color(1, .86, .68), LED = 13, GAIN = 1.4; // GAIN lifts the baked ambient and the probes together
const DESK_X = [-2.7, 0, 2.7], DESK_Z = [-1.8, -.1, 1.6, 3.3], TOP = .75;
const WINDOWS = { classroom: [-4.66, .85, 2.86, [[-4.55, -3.24], [-3.24, -1.93], [-1.93, -.62], [-.18, 1.0], [1.0, 2.185], [2.185, 3.3675], [3.3675, 4.55]]], corridor: [4.47, .46, 2.7, [[10.8, 11.8], [11.8, 12.8], [13.1, 14.1], [14.1, 15.1], [15.4, 16.4], [16.4, 17.4], [17.7, 18.7], [18.7, 19.7]]] };
// gi: tint of baked light, sun, env: probe light on characters and reflections, led, sky: backdrop, spot: arena lamp, dust, shaft
const MOODS = {
  day: { gi: [1.0, 1.0, 1.01], sun: 1, env: 1, led: 1, sky: [1, 1, 1], spot: 0, dust: 1, shaft: 1, screen: 1 },
  arena: { gi: [.36, .335, .335], sun: .34, env: .42, led: .28, sky: [.48, .46, .5], spot: 1, dust: 1.5, shaft: 1.6, screen: .55 },
  dream: { gi: [.98, 1.08, 1.45], sun: 1.05, env: 1.15, led: 1.1, sky: [.95, 1.08, 1.5], spot: 0, dust: 3, shaft: 3.4, screen: 1 },
};
const ATL = Object.keys(LM).filter(k => k !== 'T'); // T belongs to the terrace
const flat = m => [...m.gi, m.sun, m.env, m.led, ...m.sky, m.spot, m.dust, m.shaft, m.screen];

export async function loadWorld(renderer, { onProgress = () => {}, base = import.meta.env?.BASE_URL ?? '/', reflections = true } = {}) {
  const group = new THREE.Group(); group.name = 'world'; const school = new THREE.Group(); school.name = 'school'; group.add(school);
  const parts = { glb: 0, tex: 0 }; let nTex = 0; const total = ATL.length + 4;
  const tick = () => onProgress(Math.min(1, parts.glb * .7 + nTex / total * .3));
  const tl = new THREE.TextureLoader(), hl = new HDRLoader().setDataType(THREE.HalfFloatType); const maxAniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  const T = async (url, cs = THREE.SRGBColorSpace) => { const t = await tl.loadAsync(base + url); t.colorSpace = cs; nTex++; tick(); return t };
  const pm = new THREE.PMREMGenerator(renderer);
  const E = async n => { const t = await hl.loadAsync(`${base}hdri/env_${n}.hdr`); t.mapping = THREE.EquirectangularReflectionMapping; const r = pm.fromEquirectangular(t).texture; t.dispose(); nTex++; tick(); return r };
  const gl = gltfLoader();
  const [gltf, sky, envC, envK, envD, ...lms] = await Promise.all([
    gl.loadAsync(`${base}models/school.glb`, e => { parts.glb = e.total ? e.loaded / e.total : .5; tick() }), T('textures/env/exterior.webp'), E('classroom'), E('corridor'), E('door'),
    ...ATL.map(async k => { const t = await T(`textures/env/lm_${k}.webp`); t.flipY = false; t.channel = 1; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.anisotropy = 1; return [k, t] })]);
  parts.glb = 1; pm.dispose(); const lmap = Object.fromEntries(lms), env = { classroom: envC, corridor: envK, door: envD };

  const U = { gi: { value: new THREE.Color(1, 1, 1) }, sky: { value: new THREE.Color(1, 1, 1) }, time: { value: 0 }, dust: { value: 1 }, shaft: { value: 1 }, sunCol: { value: SUN_COLOR.clone() } };
  const refl = reflections ? new FloorReflection(renderer) : null;
  const mats = new Map(), leds = [], envMats = []; let screenMat;

  function makeMat(src, zone, lm, inst = false) {
    const key = src.name + '|' + zone + '|' + (lm || '') + (inst ? '|i' : ''); if (mats.has(key)) return mats.get(key);
    const n = src.name; let m;
    if (n === 'led') { m = new THREE.MeshBasicMaterial({ name: key }); m.userData.base = new THREE.Color(1, .93, .82).multiplyScalar(LED); m.color.copy(m.userData.base); leds.push(m); mats.set(key, m); return m }
    if (n === 'glow') { m = new THREE.MeshBasicMaterial({ name: key, map: src.map || src.emissiveMap }); m.userData.base = new THREE.Color(1.3, 1.3, 1.3); m.color.copy(m.userData.base); leds.push(m); mats.set(key, m); return m }
    m = new THREE.MeshStandardMaterial({ name: key, map: src.map, normalMap: src.normalMap, roughnessMap: src.roughnessMap, metalnessMap: src.metalnessMap, roughness: src.roughness, metalness: src.metalness, color: src.color, side: src.side });
    if (src.normalMap) m.normalScale.copy(src.normalScale);
    for (const t of [m.map, m.normalMap, m.roughnessMap]) if (t && t.magFilter !== THREE.NearestFilter) t.anisotropy = maxAniso;
    if (n === 'pal') { m.map.generateMipmaps = false; m.map.minFilter = m.map.magFilter = THREE.NearestFilter; m.roughnessMap.minFilter = m.roughnessMap.magFilter = THREE.NearestFilter; m.roughnessMap.generateMipmaps = false }
    if (n.startsWith('decal')) { m.color.set(n === 'decal' ? 0x3a2a1c : n === 'decald' ? 0x26324a : 0xf2f5f4); m.metalness = n === 'decal' ? .35 : 0; m.roughness = n === 'decalw' ? .9 : .34; m.transparent = true; m.depthWrite = false; m.polygonOffset = true; m.polygonOffsetFactor = -2; m.opacity = n === 'decalw' ? .82 : 1; if (n === 'decalw') m.side = THREE.DoubleSide }
    if (n === 'glass') { m.color.set(0xffffff); m.map = null; m.roughness = .02; m.metalness = 0; m.transparent = true; m.opacity = 1; m.depthWrite = false; m.side = THREE.DoubleSide }
    if (n === 'leaf') { m.side = THREE.DoubleSide; m.roughness = .5 }
    m.envMap = zone === 'corridor' ? envK : envC; envMats.push(m);
    if (lm && lmap[lm]) { m.lightMap = lmap[lm]; m.lightMapIntensity = LM[lm] } // texture holds E / range, sRGB coded
    const isFloor = n === 'terrazzo' && refl;
    m.onBeforeCompile = s => {
      s.uniforms.uGI = U.gi; let decl = 'uniform vec3 uGI;\n';
      if (isFloor) { Object.assign(s.uniforms, refl.uniforms); decl += refl.pars; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP;').replace('#include <project_vertex>', '#include <project_vertex>\nvWP = (modelMatrix * vec4(transformed, 1.)).xyz;') }
      if (inst) s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 lmOff;').replace('#include <uv_vertex>', '#include <uv_vertex>\nvLightMapUv += lmOff;');
      // terrazzo chips and frosted dots flicker when the camera moves: lower their contrast, more so far away
      if (n === 'terrazzo') s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', 'vec4 tz = texture2D( map, vMapUv, .5 ), ta = textureLod( map, vMapUv, 9. ); vec2 tw = fwidth( vMapUv ); diffuseColor *= mix( ta, tz, mix( .74, .42, smoothstep( .0008, .0045, max( tw.x, tw.y ) ) ) );');
      if (n === 'decalw') s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', 'float df = max( fwidth( vMapUv.x ), fwidth( vMapUv.y ) ) * 2048.; diffuseColor.a *= mix( textureLod( map, vMapUv, 3.6 ).a, texture2D( map, vMapUv, .4 ).a, .55 * ( 1. - smoothstep( .8, 2.2, df ) ) );');
      if (n === 'leaf') { decl += 'uniform vec3 uSunC;\n'; s.uniforms.uSunC = U.sunCol }
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + decl);
      if (m.lightMap) s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_maps>', `
        vec3 lmE = texture2D( lightMap, vLightMapUv ).rgb * lightMapIntensity * uGI;
        irradiance += lmE;
        #if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )
          ${isFloor ? 'vec3 iblRadiance = uRK > .5 ? floorReflection( vWP, material.roughness ) : getIBLRadiance( geometryViewDir, geometryNormal, .35 ) * .8 * smoothstep( 0., .9, dot( lmE, vec3( .3, .59, .11 ) ) + .06 );' : `vec3 iblRadiance = getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );
          iblRadiance *= ${n === 'oak' || n.startsWith('decal') ? '.32 * ' : ''}smoothstep( 0., .9, dot( lmE, vec3( .3, .59, .11 ) ) + .06 );`}
          radiance += iblRadiance;
        #endif`);
      if (n === 'glass') s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', `float fr = .035 + .965 * pow( 1. - abs( dot( normal, normalize( vViewPosition ) ) ), 5. );
        outgoingLight = totalSpecular; diffuseColor.a = clamp( .03 + fr * .9, 0., .92 ); outgoingLight /= max( diffuseColor.a, .03 );
        #include <opaque_fragment>`);
    };
    m.customProgramCacheKey = () => 'w' + n + (m.lightMap ? 1 : 0) + (isFloor ? 1 : 0) + (inst ? 'i' : '');
    mats.set(key, m); return m;
  }

  // ---- scene
  const nodes = {}, root = gltf.scene, smalls = []; root.updateMatrixWorld(true);
  root.traverse(o => {
    let p = o; while (p && !p.userData.zone && p.parent) p = p.parent; const { zone = 'classroom', lm } = p?.userData || {};
    if (o.name && !nodes[o.name]) nodes[o.name] = o; if (!o.isMesh) return;
    const nm = p?.name || o.name, src = o.material; o.userData.src = src; o.material = makeMat(src, zone, lm && (lm.length > 1 ? 'E' : lm)); o.userData.zone = zone;
    const ghost = ['glass', 'glow', 'screen', 'terrazzo', 'art1', 'art2'].includes(src.name) || src.name.startsWith('decal'); o.castShadow = !ghost; o.receiveShadow = !['led', 'glow', 'glass'].includes(src.name);
    if (/wallart|facade/.test(nm)) o.castShadow = false;
    if (src.name === 'glass' || src.name.startsWith('decal')) o.renderOrder = src.name === 'glass' ? 5 : 1;
    if (/decal|glass_|props/.test(nm) && !/school/.test(nm)) smalls.push(o); // left out of the floor mirror
  });
  school.add(root);
  if (refl) { for (const f of ['floor_classroom', 'floor_corridor']) nodes[f]?.traverse(o => { if (o.isMesh) refl.attach(o) }); refl.hide = smalls }
  // quantised meshes carry an offset in their node: give every addressable item a clean group with its real origin
  const repivot = (name, x, z) => { const o = nodes[name]; if (!o) return; const g = new THREE.Group(); g.name = name; g.position.set(x, 0, z); g.userData.zone = o.userData.zone; school.add(g); g.updateMatrixWorld(true); g.attach(o); o.name = name + '_mesh'; nodes[name] = g };
  repivot('door_leaf', 4.5, -3.2); if (nodes.door_glass) nodes.door_leaf.attach(nodes.door_glass);
  for (let c = 0; c < 3; c++) for (let r = 0; r < 4; r++) { repivot(`desk_c${c}_r${r}`, DESK_X[c], DESK_Z[r]); for (const [s, d] of [['a', -.32], ['b', .32]]) repivot(`chair_c${c}_r${r}_${s}`, DESK_X[c] + d, DESK_Z[r] + .52) }
  const leaf = nodes.door_leaf;
  // desks and chairs: one instanced mesh per part. Their named groups stay in the scene and drive the instances (position, rotation, visible).
  const packs = []; function instance(names) {
    const parts = n => { const l = []; nodes[n].updateMatrixWorld(true); nodes[n].traverse(o => o.isMesh && l.push(o)); return l }, first = parts(names[0]), inv = nodes[names[0]].matrixWorld.clone().invert(), min = m => { const a = m.geometry.attributes.uv1; let x = 9, y = 9; for (let i = 0; i < a.count; i++) { x = Math.min(x, a.getX(i)); y = Math.min(y, a.getY(i)) } return [x, y] };
    const off = names.map(n => { let x = 9, y = 9; for (const m of parts(n)) { const a = min(m); x = Math.min(x, a[0]); y = Math.min(y, a[1]) } return [x, y] });
    const meshes = first.map(m => { const g = m.geometry.clone(), a = new Float32Array(names.length * 2); off.forEach((o, i) => { a[i * 2] = o[0] - off[0][0]; a[i * 2 + 1] = o[1] - off[0][1] }); g.setAttribute('lmOff', new THREE.InstancedBufferAttribute(a, 2)); const im = new THREE.InstancedMesh(g, makeMat(m.userData.src, 'classroom', 'E', true), names.length); im.frustumCulled = false; im.castShadow = im.receiveShadow = true; im.name = names[0].split('_')[0] + '_instances'; im.userData.local = new THREE.Matrix4().multiplyMatrices(inv, m.matrixWorld); school.add(im); return im });
    for (const n of names) for (const m of parts(n)) { m.removeFromParent(); m.geometry.dispose() } packs.push({ groups: names.map(n => nodes[n]), meshes, last: names.map(() => null) });
  }
  const M4 = new THREE.Matrix4(), ZERO = new THREE.Matrix4().makeScale(0, 0, 0);
  function syncInstances() { let moved = false; for (const p of packs) { let d = false; p.groups.forEach((g, i) => { if (g.matrixAutoUpdate) g.updateMatrix(); const vis = g.visible && g.parent, l = p.last[i]; if (l && l.vis === !!vis && l.m.equals(g.matrix)) return; p.last[i] = { vis: !!vis, m: g.matrix.clone() }; for (const im of p.meshes) im.setMatrixAt(i, vis ? M4.multiplyMatrices(g.matrix, im.userData.local) : ZERO); d = true }); if (d) { p.meshes.forEach(im => im.instanceMatrix.needsUpdate = true); moved = true } } return moved }
  { const D = [], C = []; for (let c = 0; c < 3; c++) for (let r = 0; r < 4; r++) { D.push(`desk_c${c}_r${r}`); C.push(`chair_c${c}_r${r}_a`, `chair_c${c}_r${r}_b`) } instance(D); instance(C); syncInstances() }
  // every fixed shadow caster in one draw call, drawn in shadow passes only
  { const P = [], I = [], v = new THREE.Vector3(), moving = new Set(); leaf.traverse(o => moving.add(o)); root.updateMatrixWorld(true); root.traverse(o => { if (!o.isMesh || !o.castShadow || moving.has(o)) return; o.castShadow = false; const p = o.geometry.attributes.position, b = P.length / 3; for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld); P.push(v.x, v.y, v.z) } const ix = o.geometry.index, two = o.material.side === THREE.DoubleSide; for (let i = 0; i < ix.count; i += 3) { const a = b + ix.getX(i), c = b + ix.getX(i + 1), d = b + ix.getX(i + 2); I.push(a, c, d); if (two) I.push(a, d, c) } });
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.setDrawRange(0, 0); const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false })); m.name = 'shadow_proxy'; m.castShadow = true; m.frustumCulled = false; m.renderOrder = -21; m.onBeforeShadow = () => g.setDrawRange(0, Infinity); m.onAfterShadow = () => g.setDrawRange(0, 0); school.add(m); if (refl) smalls.push(m) }
  const door = v => { leaf.rotation.y = THREE.MathUtils.degToRad(168) * THREE.MathUtils.clamp(v, 0, 1) }; door(0);

  // ---- digital board
  const canvas = document.createElement('canvas'); canvas.width = BOARD_W; canvas.height = BOARD_H; const ctx = canvas.getContext('2d');
  const btex = new THREE.CanvasTexture(canvas); btex.colorSpace = THREE.SRGBColorSpace; btex.anisotropy = maxAniso; btex.flipY = true;
  let boardMesh = null; nodes.board_screen.traverse(o => { if (o.isMesh) boardMesh = o });
  { const uv = boardMesh.geometry.attributes.uv, p = boardMesh.geometry.attributes.position, g = new THREE.BufferGeometry(); g.setAttribute('position', p); g.setIndex(boardMesh.geometry.index); if (boardMesh.geometry.attributes.normal) g.setAttribute('normal', boardMesh.geometry.attributes.normal); const b = new THREE.Box3().setFromBufferAttribute(p), a = []; for (let i = 0; i < uv.count; i++) a.push((p.getX(i) - b.min.x) / (b.max.x - b.min.x), (p.getY(i) - b.min.y) / (b.max.y - b.min.y)); g.setAttribute('uv', new THREE.Float32BufferAttribute(a, 2)); boardMesh.geometry = g } // clean 0..1 upright UV
  screenMat = new THREE.MeshStandardMaterial({ color: 0x050608, roughness: .22, metalness: 0, emissive: 0xffffff, emissiveMap: btex, emissiveIntensity: 1, envMap: envC }); boardMesh.material = screenMat; boardMesh.castShadow = false; envMats.push(screenMat);
  let boardKind = ''; const drawBoard = kind => { boardKind = kind; drawSlide(ctx, kind); btex.needsUpdate = true; screenMat.userData.k = kind === 'off' ? .5 : 2.1; apply() };

  // ---- exterior backdrop
  const dome = backdrop(sky, U.sky, 7.8, new THREE.Vector3(0, 1.55, 1)); dome.position.set(1.5, 1.55, 5); school.add(dome);

  // ---- direct sun. One fixed light-space box covers the whole building, so both rooms are always correct through the glass.
  let zone = 'corridor'; const LV = { gi: 1, env: 1.95, moon: .42, key: 165 };
  const sun = new THREE.DirectionalLight(SUN_COLOR, SUN); sun.castShadow = true; const target = new THREE.Vector3(1.6, 1.6, 7.5); sun.target.position.copy(target); sun.position.copy(target).addScaledVector(SUN_DIR, -22);
  sun.shadow.bias = -.0004; sun.shadow.normalBias = .012; sun.shadow.radius = 2; sun.shadow.autoUpdate = false; let dirty = true, frame = 0;
  // one tight light-space box per zone: [target, half width, bottom, top, near, far]. The classroom box still holds the part of the corridor that shows through the glass.
  const FIT = { corridor: [[1.6, 1.6, 7.5], 17, -4.3, 6.2, 6, 40], classroom: [[1.6, 1.6, 1], 9.8, -4.7, 5.6, 6, 38], terrace: [[OFFSET, .5, 0], 9.5, -4.2, 5.6, 4, 40] };
  const Q = { high: { sun: [4096, 2048], every: 2, spot: 1024, refl: [.5, .34], aniso: 8 }, medium: { sun: [3072, 1536], every: 3, spot: 768, refl: [.34, .25], aniso: 4 }, low: { sun: [2048, 1024], every: 4, spot: 512, refl: null, aniso: 2 } }; let quality = 'high', q = Q.high, wantRefl = true;
  const resize = (sh, w, h) => { w = Math.min(w, renderer.capabilities.maxTextureSize); if (sh.mapSize.x === w && sh.mapSize.y === h) return; sh.mapSize.set(w, h); sh.map?.dispose(); sh.map = null };
  function placeLights() {
    const night = zone === 'terrace', f = FIT[zone], sc = sun.shadow.camera, dir = night ? RIG.moonDir : SUN_DIR; sun.color.copy(night ? RIG.moonColor : SUN_COLOR); sun.target.position.set(...f[0]); sun.position.copy(sun.target.position).addScaledVector(dir, -22); sc.left = -f[1]; sc.right = f[1]; sc.bottom = f[2]; sc.top = f[3]; sc.near = f[4]; sc.far = f[5]; sc.updateProjectionMatrix(); sun.shadow.radius = night ? 4 : 2; resize(sun.shadow, ...(night ? [q.sun[0] / 2, q.sun[1] / 2] : q.sun));
    if (night) { const [a, b, c] = RIG.keyPos, [x, y, z] = RIG.keyAt; spot.position.set(OFFSET + a, b, c); spot.target.position.set(OFFSET + x, y, z); spot.color.copy(RIG.keyColor); spot.distance = 0; spot.angle = .92; spot.penumbra = 1; spot.shadow.camera.near = 1; spot.shadow.camera.far = 16; spot.shadow.radius = 6; resize(spot.shadow, q.spot * 2, q.spot * 2) }
    else { spot.position.set(.35, 3.2, 1.75); spot.target.position.set(0, .75, 1.6); spot.color.set(0xffd9a6); spot.distance = 7; spot.angle = .5; spot.penumbra = .75; spot.shadow.camera.near = .3; spot.shadow.camera.far = 5; spot.shadow.radius = 5; resize(spot.shadow, q.spot, q.spot) }
    spot.shadow.camera.updateProjectionMatrix(); sun.target.updateMatrixWorld(); spot.target.updateMatrixWorld(); dirty = true;
  }
  function setQuality(name) {
    if (!Q[name]) return; quality = name; q = Q[name]; for (const m of mats.values()) for (const t of [m.map, m.normalMap, m.roughnessMap]) if (t && t.magFilter !== THREE.NearestFilter && t.anisotropy !== Math.min(q.aniso, maxAniso)) { t.anisotropy = Math.min(q.aniso, maxAniso); t.needsUpdate = true }
    if (refl) refl.enabled = wantRefl && !!q.refl; for (const [i, a] of [...air.classroom, ...air.corridor].entries()) a.userData.off = name === 'low' && i % 2 === 0; placeLights();
  }
  group.add(sun, sun.target);

  // roof slab and lintels as shadow-only solids, so no sunlight slips in along the ceiling line
  { const slabs = [[-4.9, 3.34, -5.3, 4.72, 3.6, 5.3], [4.4, 3.24, -7.3, 8, 3.6, 22.3], [4.52, 0, -7.3, 4.68, 3.4, -5], [-4.74, 3.07, -5.3, -4.55, 3.4, 5.3], [4.5, 2.76, 5, 4.68, 3.4, 22.2]], P = []; for (const [a, b, c, d, e, f] of slabs) { const g = new THREE.BoxGeometry(d - a, e - b, f - c).toNonIndexed().translate((a + d) / 2, (b + e) / 2, (c + f) / 2); P.push(...g.attributes.position.array) }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false, side: THREE.DoubleSide })); m.name = 'sun_blockers'; m.castShadow = true; m.renderOrder = -20; school.add(m); if (refl) refl.hide.push(m) }

  // ---- arena lamp: warm pool above the centre desk
  const SPOT = 62, spot = new THREE.SpotLight(0xffd9a6, 0, 7, .50, .75, 2); spot.position.set(.35, 3.2, 1.75); spot.target.position.set(0, .75, 1.6); spot.castShadow = true; spot.shadow.mapSize.set(1024, 1024); spot.shadow.bias = -.0006; spot.shadow.normalBias = .01; spot.shadow.radius = 5; spot.shadow.camera.near = .3; spot.shadow.camera.far = 5; spot.shadow.autoUpdate = false; spot.shadow.needsUpdate = false; group.add(spot, spot.target);

  // ---- dust in the sunbeams: motes exist only inside the light volume of a window pane
  const rnd = (() => { let s = 9; return () => (s = s * 16807 % 2147483647) / 2147483647 })();
  function motes(zone, count) {
    const [wx, y0, y1, bays] = WINDOWS[zone], pos = [], seed = []; let g = 0;
    while (pos.length < count * 3 && g++ < count * 40) { const b = bays[rnd() * bays.length | 0], t = rnd() * (zone === 'classroom' ? 6 : 3.1), y = y0 + rnd() * (y1 - y0), z = b[0] + .05 + rnd() * (b[1] - b[0] - .1); const k = t / SUN_DIR.x, P = [wx + t, y + SUN_DIR.y * k, z + SUN_DIR.z * k]; if (P[1] < .05 || P[0] < wx + .25) continue; pos.push(...P); seed.push(rnd()) }
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setAttribute('seed', new THREE.Float32BufferAttribute(seed, 1));
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { t: U.time, k: U.dust, col: U.sunCol, px: { value: 1 } }, vertexShader: `attribute float seed; uniform float t,px; varying float vA; void main(){ vec3 p=position; float s=seed*6.283; p+=vec3(sin(t*.11+s*3.)*.09,sin(t*.07+s*5.)*.07,cos(t*.09+s*7.)*.10); vec4 v=viewMatrix*vec4(p,1.); gl_Position=projectionMatrix*v; float d=-v.z; gl_PointSize=clamp(px*(.003+.004*fract(seed*17.))/d,2.,7.); vA=min(1.,px*.0045/d/2.)*(.35+.65*pow(.5+.5*sin(t*(.6+seed)+s*9.),2.))*smoothstep(.25,.9,d)*smoothstep(9.,3.,d); }`, fragmentShader: `uniform float k; uniform vec3 col; varying float vA; void main(){ float r=length(gl_PointCoord-.5); gl_FragColor=vec4(col*k*.16*vA*smoothstep(.5,.05,r),1.); 
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
      }` });
    const p = new THREE.Points(geo, m); p.renderOrder = 8; p.frustumCulled = false; p.onBeforeRender = (r, s, c) => { r.getDrawingBufferSize(v2); m.uniforms.px.value = v2.y * c.projectionMatrix.elements[5] * .5 }; return p;
  }
  // ---- very soft light shafts: stacked sheets along the sun direction
  function shafts(zone) {
    const [wx, y0, y1, bays] = WINDOWS[zone], P = [], uv = [], N = 9, k = SUN_DIR, len = zone === 'classroom' ? 6.2 : 3.4;
    for (const [a, b] of bays) for (let i = 0; i < N; i++) { const y = y0 + .06 + (y1 - y0 - .12) * (i + .5) / N, L = Math.min(len / k.x, y / -k.y), A = [[a + .04, 0, 0], [b - .04, 0, 1], [b - .04, L, 1], [a + .04, L, 0]].map(([z, l, u]) => [[wx + .1 + k.x * l, y + k.y * l, z + k.z * l], [l / (len / k.x), u]]); for (const j of [0, 1, 2, 0, 2, 3]) { P.push(...A[j][0]); uv.push(...A[j][1]) } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { k: U.shaft, col: U.sunCol }, vertexShader: 'varying vec2 vU; varying vec3 vW; void main(){ vU=uv; vW=position; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }', fragmentShader: `uniform float k; uniform vec3 col; varying vec2 vU; varying vec3 vW; void main(){ float e=smoothstep(0.,.12,vU.y)*smoothstep(1.,.88,vU.y); float d=distance(cameraPosition,vW); gl_FragColor=vec4(col*k*.0042*e*smoothstep(1.,.1,vU.x)*smoothstep(.2,1.5,d),1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
      }` });
    const s = new THREE.Mesh(g, m); s.renderOrder = 7; s.frustumCulled = false; return s;
  }
  const v2 = new THREE.Vector2(), air = { classroom: [motes('classroom', 420), shafts('classroom')], corridor: [motes('corridor', 380), shafts('corridor')] }; school.add(...air.classroom, ...air.corridor); if (refl) refl.hide.push(...air.classroom, ...air.corridor);

  // ---- moods
  const nf = m => [m.gi, m.env, m.key, m.moon, m.bulb, m.sky]; let nc = nf(NIGHT.day), n0 = nc.slice(), n1 = nc.slice(); // the terrace has its own levels for the same mood names
  let cur = flat(MOODS.day), from = cur.slice(), to = cur.slice(), tt = 1, dur = 1, sceneRef = null, moodName = 'day';
  function apply() {
    if (zone === 'terrace') { const T = getTerrace(), [gi, en, key, moon, bulb, sk] = nc; T.uniforms.gi.value.setScalar(gi * LV.gi); T.uniforms.bulb.value = bulb; T.uniforms.sky.value.setScalar(sk); for (const m of T.envMats) m.envMapIntensity = en * LV.env; sun.intensity = LV.moon * moon; spot.intensity = LV.key * key; if (sceneRef) sceneRef.environmentIntensity = en * LV.env; return }
    const v = cur; U.gi.value.setRGB(v[0], v[1], v[2]).multiplyScalar(GAIN); sun.intensity = SUN * v[3]; for (const m of envMats) m.envMapIntensity = v[4] * GAIN; for (const m of leds) m.color.copy(m.userData.base).multiplyScalar(v[5]); U.sky.value.setRGB(v[6], v[7], v[8]);
    spot.intensity = SPOT * v[9]; U.dust.value = v[10]; U.shaft.value = v[11]; screenMat.emissiveIntensity = (screenMat.userData.k ?? 1) * v[12]; if (sceneRef) sceneRef.environmentIntensity = v[4] * GAIN;
  }
  function setMood(name, t = 1) { if (!MOODS[name]) return; moodName = name; from = cur.slice(); to = flat(MOODS[name]); n0 = nc.slice(); n1 = nf(NIGHT[name]); dur = Math.max(t, 1e-3); tt = 0; if (t <= 0) { cur = to.slice(); nc = n1.slice(); tt = 1; apply() } }
  function setZone(z) {
    const T = getTerrace(); if (z === 'terrace' && !T) { console.warn('setZone: call loadTerrace() first'); return } if (z !== 'terrace' && !env[z]) return;
    zone = z; const night = z === 'terrace'; if (T) { driveTerrace(); if (!T.group.parent) group.add(T.group); T.group.visible = night } school.visible = !night; bindScene(); if (sceneRef) sceneRef.environment = night ? T.env : env[z]; placeLights(); apply();
  }
  function bindScene() { let p = group; while (p.parent) p = p.parent; if (p.isScene && p !== sceneRef) { sceneRef = p; sceneRef.environment = zone === 'terrace' ? getTerrace().env : env[zone]; sceneRef.environmentIntensity = cur[4] * GAIN } }
  function update(dt = 0, camera) {
    bindScene(); U.time.value += dt; if (tt < 1) { tt = Math.min(1, tt + dt / dur); const k = tt * tt * (3 - 2 * tt); cur = to.map((b, i) => from[i] + (b - from[i]) * k); nc = n1.map((b, i) => n0[i] + (b - n0[i]) * k); apply() }
    frame++; if (syncInstances()) dirty = true; const due = dirty || frame % q.every === 0; if (due) { sun.shadow.needsUpdate = true; if (spot.intensity > .05) spot.shadow.needsUpdate = true; dirty = false }
    if (zone === 'terrace') { getTerrace().tick(dt); return }
    if (camera) { const x = camera.position.x, z = camera.position.z, inC = x < 4.6; for (const a of air.corridor) a.visible = !inC && z > 4; for (const a of air.classroom) a.visible = inC || z < 8; if (nodes.plants_classroom) nodes.plants_classroom.visible = inC || z < 9; if (nodes.class_props) nodes.class_props.visible = inC || z < 14; for (const a of [...air.corridor, ...air.classroom]) if (a.userData.off) a.visible = false; refl?.prepare(frame, q.refl?.[zone === 'classroom' ? 1 : 0] ?? .34, q.every) }
  }

  // ---- layout helpers. Positions are floor level (y = 0), rotationY is for characters that face +Z at rotation 0.
  const getSeat = (c, r, s = 'a') => ({ position: new THREE.Vector3(DESK_X[c] + (s === 'a' ? -.32 : .32), 0, DESK_Z[r] + .52), rotationY: Math.PI, seatY: .45, node: nodes[`chair_c${c}_r${r}_${s}`] });
  const desk = (c, r) => ({ position: new THREE.Vector3(DESK_X[c], 0, DESK_Z[r]), topY: TOP, halfX: .65, halfZ: .275, node: nodes[`desk_c${c}_r${r}`] });
  const B = (name, a, b) => ({ type: 'box', name, min: new THREE.Vector3(...a), max: new THREE.Vector3(...b) });
  const colliders = [B('wall_board', [-4.5, 0, -5.2], [4.7, 3.3, -4.94]), B('wall_rear', [-4.5, 0, 5], [4.7, 3.3, 5.2]), B('wall_window', [-4.75, 0, -5], [-4.36, 3.3, 5]), B('wall_glass', [4.5, 0, -3.2], [4.7, 3.2, 22]), B('wall_front_side', [4.5, 0, -7], [4.7, 3.2, -4.2]), B('lockers', [7.25, 0, -2.6], [7.7, 3.2, 22]), B('wall_feature', [7.66, 0, -7], [7.7, 3.2, -2.6]), B('corridor_end', [4.7, 0, -7.2], [7.7, 3.2, -7]), B('corridor_start', [4.7, 0, 22], [7.7, 3.2, 22.2]), B('window_seats', [4.7, 0, 10.78], [5.12, .46, 19.72]), B('bench', [4.7, 0, 5.7], [5.08, .44, 7.9]), B('rear_storage', [-4.32, 0, 4.58], [1.92, .89, 5]), B('shelf', [2.24, 0, 4.64], [4.36, 2.15, 5]), B('teacher_desk', [1.92, 0, -2.86], [3.32, .76, -2.18])];
  for (let c = 0; c < 3; c++) for (let r = 0; r < 4; r++) colliders.push(B(`desk_c${c}_r${r}`, [DESK_X[c] - .65, 0, DESK_Z[r] - .275], [DESK_X[c] + .65, TOP, DESK_Z[r] + .275]));

  drawBoard('physics'); placeLights(); apply();
  return { group, sun, spot, env, nodes, boardMesh, colliders, setMood, update, setZone, drawBoard, door, getSeat, desk, get mood() { return moodName }, get zone() { return zone }, get board() { return boardKind }, reflection: refl, setQuality, get quality() { return quality }, levels: LV, setReflections: on => { wantRefl = on; if (refl) refl.enabled = on && !!q.refl } };
}
