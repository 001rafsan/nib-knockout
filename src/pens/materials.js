// Materials and small procedural textures shared by all pens and the box.
import * as THREE from 'three';

const cache = new Map();
export const once = (key, make) => { if (!cache.has(key)) cache.set(key, make()); return cache.get(key); };

export function canvasTexture(w, h, draw, { srgb = true, repeat = null, aniso = 8 } = {}) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = aniso; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter;
  if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...repeat); } return t;
}
const rand = s => () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) + 0x9e3779b9 | 0) >>> 0) / 4294967296;

/** Tileable noise: fine grain plus soft clouds, base..base+amp in all channels. */
const noiseTex = (key, size, base, amp, { cloud = 0.5, seed = 7, repeat = [1, 1], streak = 1 } = {}) => once('n:' + key, () => canvasTexture(size, size, (g) => {
  const r = rand(seed), img = g.createImageData(size, size), n = 16, grid = Array.from({ length: n * n }, r), sm = t => t * t * (3 - 2 * t);
  const cl = (x, y) => { const X = Math.floor(x), Y = Math.floor(y), u = sm(x - X), v = sm(y - Y), q = (a, b) => grid[((b % n + n) % n) * n + (a % n + n) % n]; return (q(X, Y) * (1 - u) + q(X + 1, Y) * u) * (1 - v) + (q(X, Y + 1) * (1 - u) + q(X + 1, Y + 1) * u) * v; };
  for (let y = 0; y < size; y++) { let line = r(); for (let x = 0; x < size; x++) { if (streak > 1 && x % streak === 0) line = line * 0.4 + r() * 0.6; const c = cl(x / size * n, y / size * n) * 0.6 + cl(x / size * n * 4, y / size * n * 4) * 0.4, f = streak > 1 ? line : r(), v = 255 * (base + amp * (c * cloud + f * (1 - cloud))), i = (y * size + x) * 4; img.data[i] = img.data[i + 1] = img.data[i + 2] = v; img.data[i + 3] = 255; } }
  g.putImageData(img, 0, 0);
}, { srgb: false, repeat }));

const phys = o => new THREE.MeshPhysicalMaterial(o);
const C = c => new THREE.Color(c);

export const M = {
  // smudge: a roughness map with faint clouds, so highlights break up like handled plastic
  plastic: (color, rough = 0.24) => once(`pl:${color}:${rough}`, () => phys({ color, roughness: rough * 1.35, roughnessMap: noiseTex('smudge', 256, 0.55, 0.45, { cloud: 0.85, repeat: [2, 0.35] }), clearcoat: 0.55, clearcoatRoughness: 0.12, ior: 1.5, sheen: 0, specularIntensity: 1 })),
  matte: (color, rough = 0.5) => once(`mt:${color}:${rough}`, () => phys({ color, roughness: rough, bumpMap: noiseTex('grain', 256, 0.3, 0.7, { cloud: 0, seed: 3, repeat: [6, 2.4] }), bumpScale: 0.18, clearcoat: 0.12, clearcoatRoughness: 0.45 })),
  rubber: color => once('rb:' + color, () => phys({ color, roughness: 0.78, bumpMap: noiseTex('grain2', 256, 0.3, 0.7, { cloud: 0, seed: 5, repeat: [8, 3] }), bumpScale: 0.3, sheen: 0.18, sheenRoughness: 0.6, sheenColor: C('#8f959c') })),
  metal: (color, rough = 0.12) => once(`me:${color}:${rough}`, () => phys({ color, metalness: 1, roughness: rough * 1.4, roughnessMap: noiseTex('smudge', 256, 0.55, 0.45, { cloud: 0.85, repeat: [2, 0.35] }) })),
  brushed: (color, rough = 0.34, amount = 0.75) => once(`br:${color}:${rough}`, () => phys({ color, metalness: 1, roughness: rough, roughnessMap: noiseTex('turn', 512, 0.62, 0.38, { cloud: 0.15, seed: 9, streak: 64, repeat: [1, 0.9] }), bumpMap: noiseTex('turn', 512, 0.62, 0.38, { cloud: 0.15, seed: 9, streak: 64, repeat: [1, 0.9] }), bumpScale: 0.22, anisotropy: amount, anisotropyRotation: 0 })),
  lacquer: (color, rough = 0.2) => once('lq:' + color, () => phys({ color, roughness: rough, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.04 })),
  // Parts seen through a clear barrel: the shell casts the pen's shadow, but must not darken what it contains.
  ink: (color, rough = 0.18) => once(`ik:${color}:${rough}`, () => { const m = phys({ color, roughness: rough, clearcoat: 0.5, clearcoatRoughness: 0.1 }); m.userData.inner = true; return m; }),
  gold: (rough = 0.13) => M.metal('#f0c878', rough),
  chrome: (rough = 0.09) => M.metal('#dde1e6', rough),
  steel: () => M.brushed('#a3a9b0', 0.27, 0.6),

  /**
   * Clear plastic without the transmission pass: a premultiplied shell whose reflections stay at full strength while its body is
   * nearly invisible face-on and gathers tint towards the rim, where a real wall is optically thicker.
   */
  clear: (tint = '#dfeaf5', { face = 0.05, rim = 0.62, pow = 2.4, rough = 0.05 } = {}) => once(`cl:${tint}:${face}:${rim}`, () => {
    const make = side => {
      const m = phys({ color: tint, roughness: rough, ior: 1.55, transparent: true, depthWrite: false, side, envMapIntensity: side === THREE.BackSide ? 0.3 : 0.9 }); m.premultipliedAlpha = true;
      m.onBeforeCompile = s => {
        s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', /* glsl */`
          float cRim = pow( 1.0 - saturate( abs( dot( normalize( normal ), normalize( vViewPosition ) ) ) ), ${pow.toFixed(2)} );
          float cA = mix( ${face.toFixed(3)}, ${rim.toFixed(3)}, cRim );
          vec3 cSpec = outgoingLight - totalDiffuse;
          gl_FragColor = vec4( totalDiffuse * cA * mix( vec3( 1.0 ), diffuseColor.rgb, cRim ) + cSpec, clamp( cA + dot( cSpec, vec3( 0.25 ) ), 0.0, 1.0 ) );`).replace('#include <premultiplied_alpha_fragment>', '');
      };
      m.customProgramCacheKey = () => `pfclear${pow}${face}${rim}`; return m;
    };
    const f = make(THREE.FrontSide); f.userData.back = make(THREE.BackSide); return f;
  }),

  /** Printed ink or foil from a canvas alpha. draw(ctx, w, h) paints white on transparent; `color` tints it. */
  print: (key, w, h, draw, { color = '#ffffff', metal = false, rough = 0.35, full = false, multi = false } = {}) => once('pr:' + key, () => {
    // one-colour prints use coverage on black, so mip levels never pick up a dark fringe
    const t = canvasTexture(w, h, multi ? draw : (g, W, H) => { draw(g, W, H); g.globalCompositeOperation = 'destination-over'; g.fillStyle = '#000'; g.fillRect(0, 0, W, H); }, { srgb: multi, aniso: 16 });
    const m = phys({ color, [multi ? 'map' : 'alphaMap']: t, transparent: true, roughness: metal ? 0.4 : rough, metalness: metal ? 0.7 : 0, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, clearcoat: metal || full ? 0 : 0.15, clearcoatRoughness: 0.15 });
    m.userData.decal = true; return m;
  }),
};
export { noiseTex };
