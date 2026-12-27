// Runtime material for assets-src/build/hair meshes. hairMaterial(gltfMaterial, 0x1d1512) -> MeshPhysicalMaterial.
// hair_card: strand cards, soft alpha through dithered alpha-to-coverage (needs an MSAA target), two-lobe strand highlight (white + warm) instead of GGX.
// hair_cap*: blended layers without depth: scalp shadow and fades (hair_cap), fine baby hairs and flyaways on the strand atlas (hair_cap_soft).
// Keep COLOR_0 (RGBA) through any mesh optimiser: rgb = occlusion, a = density / softness.
import * as THREE from 'three';
const LIGHT = /* glsl */`
#include <lights_physical_pars_fragment>
vec3 hT; float hO, hId, hN; // strand direction, occlusion, strand tone, tone of the lock it belongs to
float hLobe(vec3 T, vec3 H, float e){ float d = dot(T, H), s = sqrt(max(0., 1. - d*d)); return smoothstep(-1., 0., d) * pow(s, e); }
void RE_Direct_Hair(const in IncidentLight L, const in vec3 P, const in vec3 N, const in vec3 V, const in vec3 Nc, const in PhysicalMaterial m, inout ReflectedLight o){
  float nl = dot(N, L.direction), w = saturate((nl + .35) / 1.35); w *= w; vec3 H = normalize(L.direction + V); float sh = (hId - .5) * .16 + (hN - .5) * .30;
  vec3 a = normalize(hT + N * (.10 + sh)), b = normalize(hT + N * (-.13 + sh * 1.6));
  float k = saturate(nl * 1.6 + .25) * hO; vec3 warm = m.diffuseColor * 5. + vec3(.030, .017, .009);
  o.directSpecular += L.color * k * (hLobe(a, H, 110.) * .042 * (.55 + .9 * hId) + hLobe(b, H, 22.) * warm * .22 * (.7 + .6 * hId));
  o.directDiffuse += L.color * w * m.diffuseColor * .42 * mix(.45, 1., hO);
}
#undef RE_Direct
#define RE_Direct RE_Direct_Hair
void RE_IndirectSpecular_Hair(const in vec3 radiance, const in vec3 irradiance, const in vec3 cc, const in vec3 P, const in vec3 N, const in vec3 V, const in vec3 Nc, const in PhysicalMaterial m, inout ReflectedLight o){
  float lu = dot(radiance, vec3(.3, .5, .2)); vec3 rad = mix(radiance, vec3(lu), .6) / (1. + .35 * lu); float f = .018 + .045 * pow(1. - saturate(dot(N, V)), 4.); o.indirectSpecular += rad * f * hO * (.6 + .8 * hId) * vec3(1., .95, .88);
  // a soft hair light from above the camera, fed by the room's own light: the glossy band across crown and lengths
  vec3 K = normalize(vec3(.22, .95, .30)), Hk = normalize(K + V); float sh = (hId - .5) * .22 + (hN - .5) * .42, li = dot(irradiance, vec3(.3, .5, .2)) * RECIPROCAL_PI, kn = saturate(dot(N, K) * .8 + .45) * hO; vec3 Tk = normalize(hT + N * (.06 + sh)), Tw = normalize(hT + N * (-.16 + sh));
  o.indirectSpecular += li * kn * (hLobe(Tk, Hk, 60.) * .085 * vec3(1., .94, .86) * (.45 + 1.1 * hId) * (.18 + .95 * hN * hN) + hLobe(Tw, Hk, 11.) * (.30 + .75 * hN) * (m.diffuseColor * 2.2 + vec3(.010, .006, .0035)));
  o.indirectDiffuse += irradiance * RECIPROCAL_PI * m.diffuseColor * 1.5 * mix(.35, 1., hO);
}
#undef RE_IndirectSpecular
#define RE_IndirectSpecular RE_IndirectSpecular_Hair
`;
// scalp layers are drawn a few millimetres nearer to the camera, so the skin never cuts through them
const lift = (v, d) => v.replace('#include <project_vertex>', `#include <project_vertex>\n gl_Position = projectionMatrix * vec4(mvPosition.xyz * (1. - ${d} / max(.05, length(mvPosition.xyz))), 1.);`);
// salt and pepper: a material called ..._salt35 has 35% white hairs, mixed in after the tint so no hair colour can hide them
const salt = (name, id, occ) => { const k = /_salt(\d+)/.exec(name); return k ? `diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.150, .147, .142) * ${occ}, .85 * smoothstep(${(1 - k[1] / 100 - .22).toFixed(3)}, ${(1 - k[1] / 100 + .22).toFixed(3)}, ${id}));` : '' };
const patch = (m, soft, a2c) => {
  const ms = { value: 1 }; m.onBeforeRender = r => { ms.value = r.getRenderTarget()?.samples > 0 ? 1 : 0 }; // Medium and Low quality have no multisampling: dithered cut-out instead
  m.onBeforeCompile = s => { s.uniforms.uMS = ms;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec4 vHT;').replace('#include <defaultnormal_vertex>', `#include <defaultnormal_vertex>
      { vec2 f = color.gb * 2. - 1.; vec3 t = vec3(f, 1. - abs(f.x) - abs(f.y)); float k = max(-t.z, 0.); t.x += t.x >= 0. ? -k : k; t.y += t.y >= 0. ? -k : k; t = normalize(t); // strand direction, octahedral in COLOR_0.gb
        #ifdef USE_SKINNING
          t = (skinMatrix * vec4(t, 0.)).xyz;
        #endif
        vHT = vec4(normalMatrix * t, abs(color.g - color.r) + abs(color.b - color.r) > .003 ? 1. : 0.); }`);
    if (soft) s.vertexShader = lift(s.vertexShader, .002);
    s.fragmentShader = s.fragmentShader.replace('varying vec3 vViewPosition;', 'varying vec3 vViewPosition; varying vec4 vHT; uniform float uMS;').replace('#include <color_fragment>', 'diffuseColor.rgb *= vColor.r; diffuseColor.a *= vColor.a;' + salt(m.name, 'mix(fract(sin(floor(vMapUv.x * 190.) * 12.9898) * 43758.5453), fract(sin((floor(vMapUv.x * 190.) + 1.) * 12.9898) * 43758.5453), smoothstep(.2, .8, fract(vMapUv.x * 190.))) * .8 + .2 * strandTex', 'mix(.5, 1., vColor.r)'))
    .replace('#include <map_fragment>', `#include <map_fragment>
      float strandTex = texture2D(map, vMapUv).r; { vec2 tx = vMapUv * vec2(textureSize(map, 0)); vec2 a = dFdx(tx), b = dFdy(tx); float lod = max(0., .5 * log2(max(min(dot(a, a), dot(b, b)), 1e-6))); diffuseColor.a *= 1. + lod * ${soft ? '.05' : '.14'}; }`) // keeps thin strands alive in the distance
    .replace('#include <alphatest_fragment>', soft ? 'if (diffuseColor.a < .004) discard;' : a2c ? `
      { float n = fract(sin(dot(gl_FragCoord.xy + floor(vMapUv.x * 61.) * 7., vec2(12.9898, 78.233))) * 43758.5453); diffuseColor.a = clamp(diffuseColor.a * 1.12 + (n - .5) * .24 - .04, 0., 1.); if (diffuseColor.a < (uMS > .5 ? .06 : .16 + .62 * n)) discard; }` : '#include <alphatest_fragment>') // soft coverage: 4 samples plus dither
    .replace('#include <normal_fragment_begin>', THREE.ShaderChunk.normal_fragment_begin.replace('gl_FrontFacing ? 1.0 : - 1.0', '1.0'))          // card normals already point away from the head
    .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      { vec3 V = normalize(vViewPosition); float nv = dot(normal, V); if (nv < .2) normal = normalize(normal + V * (.2 - nv)); }`)              // never let a card face away from the camera (Fresnel glare)
    .replace('#include <lights_physical_pars_fragment>', LIGHT)
    .replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>
      hT = vHT.w > .5 ? normalize(vHT.xyz) : normalize(tbn[1]); material.anisotropyB = hT; material.anisotropyT = normalize(cross(hT, normal)); hO = clamp(vColor.r, 0., 1.); hO *= hO; hId = smoothstep(.45, .98, strandTex); { float c = vMapUv.x * 74. + .7 * sin(vMapUv.y * 9.), i = floor(c), f = smoothstep(0., 1., c - i); vec2 h = fract(sin(vec2(i, i + 1.) * 78.233) * 43758.5453); hN = mix(h.x, h.y, f); hN = clamp(hN + .22 * sin(vMapUv.y * 23. + i * 1.7), 0., 1.); }`) };
  m.customProgramCacheKey = () => 'pf-hair16' + soft + a2c + (/_salt\d+/.exec(m.name) ?? ''); return m;
};
export function hairMaterial(src, color = 0x1d1512, { a2c = true, alphaTest = .34 } = {}) {
  if (/^(cloth_|metal_)/.test(src.name)) { const o = src.clone(); if (/^cloth_/.test(src.name)) o.color.multiplyScalar(.42); /* the game lifts reflections on everything called hair */ o.color.copy = function () { return this }; Object.defineProperty(o, 'anisotropy', { get: () => 0, set() {} }); if (/^metal_/.test(src.name)) o.vertexColors = false; o.userData.fixed = true; return o } // turban cloth, ear studs: never tinted with the hair
  const cap = src.name.startsWith('hair_cap'), soft = src.name.startsWith('hair_cap_soft'), strands = !cap || soft, m = new THREE.MeshPhysicalMaterial({ name: src.name, map: src.map, normalMap: strands ? src.normalMap : null, roughnessMap: strands ? src.roughnessMap : null, color, vertexColors: true, metalness: 0, side: strands ? THREE.DoubleSide : THREE.FrontSide, ior: 1.55 });
  for (const t of [m.map, m.normalMap, m.roughnessMap]) if (t) t.anisotropy = 8;
  if (cap) Object.assign(m, { transparent: true, depthWrite: false, roughness: .85, specularIntensity: .12, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 });
  if (cap && !soft) { m.onBeforeCompile = s => { s.vertexShader = lift(s.vertexShader, .0045); s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n diffuseColor.a = mix(diffuseColor.a, 1., smoothstep(.78, .98, vColor.a));' + salt(m.name, 'fract(texture2D(map, vMapUv).r * 4.1)', '.55')) }; m.customProgramCacheKey = () => 'pf-cap6' + (/_salt\d+/.exec(m.name) ?? ''); return m } // solid where the scalp is fully covered
  Object.assign(m, { roughness: .8, anisotropy: .6, forceSinglePass: true }); m.normalScale.set(.5, .5);
  if (!soft) Object.assign(m, { alphaTest, alphaToCoverage: a2c, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor /* coverage must not leak into canvas alpha */ });
  return patch(m, soft, a2c);
}
export const hairDepthMaterial = m => new THREE.MeshDepthMaterial({ map: m.map, alphaTest: .45, side: THREE.DoubleSide });
