/* One GLTF loader for the whole game. Every character file carries its own copy of the hair, eye, shoe and
   uniform textures; here a picture with the same bytes is decoded and uploaded once and then shared.
   On low and medium quality each picture is also halved, which needs a quarter of the memory. */
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

const shared = new Map(); let half = false;
/** Set before anything loads; pictures that are already loaded keep their size. */
export const halfTextures = on => { half = !!on; };

/** 2 x 32 bit FNV style hash. crypto.subtle is missing on plain http, so it is not used here. */
function key(bytes) { let a = 0x811c9dc5, b = 0x1b873593; for (let i = 0; i < bytes.length; i++) { const v = bytes[i]; a = Math.imul(a ^ v, 0x01000193); b = Math.imul(b + v, 0x85ebca6b) ^ (b >>> 13); } return `${bytes.length}:${a >>> 0}:${b >>> 0}`; }

async function shrink(tex) {
  const im = tex.image; if (!(im instanceof ImageBitmap) || Math.max(im.width, im.height) < 512) return tex;
  const s = await createImageBitmap(im, { resizeWidth: im.width >> 1, resizeHeight: im.height >> 1, resizeQuality: 'high', premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
  im.close(); tex.image = s; return tex;
}
/** A second user of the same picture: own sampler settings, same Source, and no second upload. */
function twin(tex) { const v = tex.source.version, t = tex.clone(); tex.source.version = v; return t; }

function sharedImages(parser) {
  const load = parser.loadImageSource.bind(parser);
  parser.loadImageSource = async (i, loader) => {
    const d = parser.json.images[i]; if (d.bufferView === undefined) return load(i, loader);
    const k = key(new Uint8Array(await parser.getDependency('bufferView', d.bufferView))); let p = shared.get(k);
    if (p) return twin(await p);
    p = load(i, loader).then(t => half ? shrink(t) : t); shared.set(k, p); p.catch(() => shared.delete(k)); return p;
  };
  return { name: 'pf_shared_images' };
}
export const gltfLoader = () => new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).register(sharedImages);
