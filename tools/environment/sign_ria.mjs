// The neon sign on the terrace is real geometry. Turns "Rhea" into "Ria": drops h and e, and copies the i of "Birthday" at the larger size.
// node tools/environment/sign_ria.mjs in.glb out.glb
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions'; import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
const [,, src, dst] = process.argv; await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder }), d = await io.read(src);
const node = d.getRoot().listNodes().find(n => n.getName() === 'terrace_sign'), prim = node.getMesh().listPrimitives().find(p => p.getMaterial().getName() === 'neon'), S = node.getScale(), T = node.getTranslation();
const P = prim.getAttribute('POSITION'), I = prim.getIndices(), n = P.getCount(), par = [...Array(n).keys()], find = a => { while (par[a] !== a) a = par[a] = par[par[a]]; return a; }, seen = new Map(), e = [];
for (let i = 0; i < n; i++) { const k = P.getElement(i, e).map(v => v.toFixed(5)).join(); seen.has(k) ? par[find(i)] = find(seen.get(k)) : seen.set(k, i); }
for (let i = 0; i < I.getCount(); i += 3) for (const k of [1, 2]) par[find(I.getScalar(i))] = find(I.getScalar(i + k));
const world = i => P.getElement(i, []).map((v, k) => v * S[k] + T[k]), box = new Map(); for (let i = 0; i < n; i++) { const r = find(i), w = world(i), b = box.get(r) ?? box.set(r, [9, -9, 9]).get(r); b[0] = Math.min(b[0], w[0]); b[1] = Math.max(b[1], w[0]); b[2] = Math.min(b[2], w[1]); }
const L = [...box].sort((a, b) => a[1][0] - b[1][0]), low = L.filter(x => x[1][2] < 1.8); if (low.length !== 4 || L.length !== 18) throw Error('unexpected sign: ' + L.length + ' parts');
const [R, , , A] = low, is = L.filter(x => x[1][2] > 1.8 && x[1][0] > .16 && x[1][1] < .3), K = .92 / .60, base = is[0][1], y0 = [1.991, 1.297], x0 = R[1][1] - .03, xa = x0 + (base[1] - base[0]) * K; if (is.length !== 2) throw Error('no i');
const mid = (R[1][0] + xa + A[1][1] - A[1][0]) / 2, move = new Map([[R[0], w => [w[0] - mid, w[1], w[2]]], [A[0], w => [w[0] - A[1][0] + xa - mid, w[1], w[2]]]]);
const letterI = w => [(w[0] - base[0]) * K + x0 - mid, (w[1] - y0[0]) * K + y0[1], w[2]], drop = new Set(low.map(x => x[0])), names = prim.listSemantics(), arr = Object.fromEntries(names.map(s => [s, []])), idx = [];
const emit = (keep, f) => { const at = new Map(); for (let i = 0; i < I.getCount(); i++) { const v = I.getScalar(i); if (!keep(find(v))) continue; if (!at.has(v)) { at.set(v, arr.POSITION.length); for (const s of names) arr[s].push(s === 'POSITION' ? f(world(v)).map((x, k) => (x - T[k]) / S[k]) : prim.getAttribute(s).getElement(v, [])); } idx.push(at.get(v)); } };
emit(r => !drop.has(r), w => w); for (const [r, f] of move) emit(x => x === r, f); const iset = new Set(is.map(x => x[0])); emit(r => iset.has(r), letterI);
for (const s of names) { const a = prim.getAttribute(s), c = d.createAccessor().setType(a.getType()).setNormalized(a.getNormalized()).setBuffer(a.getBuffer()).setArray(new (a.getArray().constructor)(arr[s].length * a.getElementSize())); arr[s].forEach((v, i) => c.setElement(i, v)); prim.setAttribute(s, c); a.dispose(); }
const ni = d.createAccessor().setType('SCALAR').setBuffer(I.getBuffer()).setArray(new Uint32Array(idx)); prim.setIndices(ni); I.dispose(); await io.write(dst, d); console.log('vertices', n, '->', arr.POSITION.length);
