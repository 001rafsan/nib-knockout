// node optimize.mjs ids... : assets-src/build/glb/{id}.glb + {id}.mats.json -> public/models/characters/{id}.glb (WebP, meshopt)
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS, EXTTextureWebP, KHRMaterialsSpecular } from '@gltf-transform/extensions'; import { meshopt, unpartition } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer'; import sharp from 'sharp'; import { readFileSync, mkdirSync, statSync, writeFileSync, renameSync } from 'node:fs'; import { resolve, dirname, basename } from 'node:path'; import { fileURLToPath } from 'node:url';
const R = resolve(dirname(fileURLToPath(import.meta.url)), '../..'); mkdirSync(R + '/public/models/characters', { recursive: true }); await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const spec = JSON.parse(readFileSync(R + '/tools/characters/spec.json')).characters;
for (const id of process.argv.slice(2)) {
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
  const doc = await io.read(`${R}/assets-src/build/glb/${id}.glb`), mats = JSON.parse(readFileSync(`${R}/assets-src/build/glb/${id}.mats.json`)), tier = spec[id].tier, cache = {};
  doc.createExtension(EXTTextureWebP).setRequired(true);
  const sp = spec[id], pl = id === 'player', crowd = sp.crowd;
  const size = (f, kind) => { const n = basename(f), sk = n.startsWith(id + '_'); if (/teeth|brow|crest/.test(n)) return crowd ? 256 : 512; if (/eyes/.test(n)) return crowd ? 512 : 1024; if (/shoes/.test(n)) return pl ? 1024 : 512; if (id === 'papa' && /suit_/.test(n)) return 512; if (/sweater|kurta|jacket/.test(n)) return crowd ? 512 : pl ? 1024 : 768; if (/suit_/.test(n) && !pl && sp.outfits[0] !== 'blazer' && sp.outfits[0] !== 'teacher') return crowd ? 512 : 768; if (sk) return pl ? 2048 : sp.face2k && kind === 'albedo' ? 2048 : 1024; return pl ? 2048 : crowd ? 768 : 1024 };
  const tex = async (f, kind) => { if (!f) return null; const s = size(f, kind), k = f + s; if (cache[k]) return cache[k]; const q = kind === 'normal' ? 86 : kind === 'orm' ? 80 : pl ? 88 : 83, brow = /_brow\.png$/.test(f);
    let im = sharp(f).resize(brow ? { width: 1024, height: 256 } : { width: s, height: s, fit: 'fill', withoutEnlargement: true, kernel: 'lanczos3' }); const b = await im.webp({ quality: q, alphaQuality: 90, smartSubsample: true, effort: 5 }).toBuffer();
    return cache[k] = doc.createTexture(basename(f, '.png')).setImage(new Uint8Array(b)).setMimeType('image/webp').setURI(basename(f, '.png') + '.webp') };
  for (const m of doc.getRoot().listMaterials()) { const s = mats[m.getName()]; if (!s) continue;
    m.setBaseColorTexture(await tex(s.albedo, 'albedo')).setNormalTexture(await tex(s.normal, 'normal')).setMetallicRoughnessTexture(await tex(s.orm, 'orm')).setOcclusionTexture(await tex(s.orm, 'orm'));
    m.setBaseColorFactor(s.albedo ? [1, 1, 1, 1] : [...s.color, 1]).setRoughnessFactor(s.orm ? 1 : s.rough).setMetallicFactor(s.orm ? 1 : s.metal).setNormalScale(s.nstr).setDoubleSided(s.double).setAlphaMode(s.alpha || 'OPAQUE'); if (s.alpha === 'MASK') m.setAlphaCutoff(.5);
    if (/^(teeth|tongue)$/.test(m.getName())) { const [ao, ro] = m.getName() === 'teeth' ? [.5, .3] : [.22, .5], b = await sharp({ create: { width: 4, height: 4, channels: 3, background: { r: ao * 255 | 0, g: ro * 255 | 0, b: 0 } } }).webp({ lossless: true }).toBuffer(), t = doc.createTexture(m.getName() + '_orm').setImage(new Uint8Array(b)).setMimeType('image/webp'); m.setOcclusionTexture(t).setMetallicRoughnessTexture(t).setRoughnessFactor(1).setMetallicFactor(1) }   // little light gets into a mouth
    // a full-strength reflection of the sky over a near-black iris reads as grey-blue eyes
    if (m.getName() === 'eyes') m.setRoughnessFactor(.11).setExtension('KHR_materials_specular', doc.createExtension(KHRMaterialsSpecular).createSpecular().setSpecularFactor(.3)) }
  for (const t of doc.getRoot().listTextures()) { if (!t.listParents().some(p => p.propertyType === 'Material')) { t.dispose(); continue } if (t.getMimeType() === 'image/webp') continue; const nrm = /norm/i.test(t.getName()), mx = /hair_cap/.test(t.getName()) ? (pl ? 768 : 512) : id === 'harman' ? 512 : crowd ? 768 : 1024; t.setImage(new Uint8Array(await sharp(t.getImage()).resize({ width: mx, height: mx, fit: 'inside', withoutEnlargement: true }).webp({ quality: nrm ? 86 : 84, alphaQuality: 92, smartSubsample: true, effort: 5 }).toBuffer())).setMimeType('image/webp') }
  for (const m of doc.getRoot().listMeshes()) if (/beard|moustache|lashes|brows|tongue/.test(m.getName())) for (const p of m.listPrimitives()) for (const t of p.listTargets()) t.setAttribute('NORMAL', null);   // cards and tiny parts do not need morph normals
  await doc.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16, quantizeNormal: 10, quantizeTexcoord: 14, quantizeColor: 8, quantizeWeight: 8, quantizationVolume: 'scene' }), unpartition());
  const out = `${R}/${process.env.CHAR_OUT || 'public/models/characters'}/${id}.glb`; const tmp = `${out}.tmp`; writeFileSync(tmp, await io.writeBinary(doc));
  // check that nothing the game relies on was lost
  const d2 = await io.readBinary(new Uint8Array(readFileSync(tmp))), root = d2.getRoot(), names = root.listNodes().filter(n => n.getMesh()).map(n => n.getName()); let tris = 0; const bad = [];
  for (const m of root.listMeshes()) { let hasC = false; for (const p of m.listPrimitives()) { tris += p.getIndices().getCount() / 3; hasC ||= !!p.getAttribute('COLOR_0'); if (p.listTargets().length !== (m.getExtras().targetNames || []).length) bad.push(m.getName() + ' targets') } if (m.getName().startsWith('hair_') && m.getName() !== 'hair_placeholder' && !hasC) bad.push(m.getName() + ' COLOR_0 lost') }
  if (bad.length) { console.log(id, 'NOT PUBLISHED: PROBLEM', bad.join(', ')); process.exitCode = 1; continue }
  renameSync(tmp, out);   // atomic: the running game never sees half a file
  console.log(id, (statSync(out).size / 1048576).toFixed(2) + ' MB', Math.round(tris) + ' tris', names.join(' '), bad.length ? 'PROBLEM ' + bad.join(', ') : 'ok');
}
