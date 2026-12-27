// node tools/animation/pack.mjs <work>/anims_raw.glb public/models/anims.glb : strip scale / unused translation, resample, meshopt
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions'; import { resample, prune, dedup, reorder, meshopt } from '@gltf-transform/functions'; import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
await MeshoptEncoder.ready; await MeshoptDecoder.ready; const [inp, out] = process.argv.slice(2);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder }); const doc = await io.read(inp); const root = doc.getRoot();
for (const m of root.listMeshes()) m.dispose(); for (const s of root.listSkins()) s.dispose(); for (const m of root.listMaterials()) m.dispose();
let drop = 0; for (const a of root.listAnimations()) for (const c of a.listChannels()) { const n = c.getTargetNode()?.getName(), p = c.getTargetPath(); if (p === 'scale' || (p === 'translation' && n !== 'pelvis') || n === 'Root' || n === 'Armature') { c.getSampler()?.dispose(); c.dispose(); drop++ } }
await doc.transform(resample({ tolerance: 5e-5 }), dedup(), prune({ keepLeaves: true, keepAttributes: true }), meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
await io.write(out, doc); console.log('anims', root.listAnimations().length, 'nodes', root.listNodes().length, 'dropped', drop); console.log(root.listAnimations().map(a => a.getName()).join(' '));
