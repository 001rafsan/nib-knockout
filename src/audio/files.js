// Recorded audio: public/audio/manifest.json, lazy decoding, loudness matching.
import { useVisemes } from './lips.js';
let man = { music: {}, sfx: {}, voice: {} }, base = 'audio/';
const cache = new Map(), MUSIC_KEPT = 2, music = []; // file -> {p, buf}; decoded music is large, keep the last two
const list = v => (v == null ? [] : Array.isArray(v) ? v : [v]).map(e => (typeof e === 'string' ? { file: e } : e)).filter(e => e?.file);
export function useManifest(m, root = base) { man = { music: {}, sfx: {}, voice: {}, ...(m && typeof m === 'object' ? m : {}) }; base = root; }
export const manifest = () => man;
/** Resolves true when a manifest was found. A missing file (or an HTML fallback page) simply means "synth only". */
export const loaded = typeof fetch === 'undefined' || typeof window === 'undefined' ? Promise.resolve(false) : (async () => {
  const root = `${import.meta.env?.BASE_URL ?? '/'}audio/`; try { const r = await fetch(root + 'manifest.json', { cache: 'no-cache' }); if (!r.ok) return false; const j = JSON.parse(await r.text()); if (!window.__pfManifestSet) useManifest(j, root); try { const v = await fetch(root + 'visemes.json', { cache: 'no-cache' }); if (v.ok) useVisemes(JSON.parse(await v.text())); } catch {} return true; } catch { return false; } })();
export const entries = (kind, name) => list(man[kind]?.[name]);
const url = f => (/^(https?:|\/)/.test(f) ? f : base + f);
/** Decoded buffer for an entry, or a rejection. Works before the audio context is unlocked. */
export function fetchBuffer(e, kind) {
  let c = cache.get(e.file); if (!c) { c = {}; cache.set(e.file, c); c.p = (async () => { const r = await fetch(url(e.file)); if (!r.ok || /text\/html/.test(r.headers.get('content-type') || '')) throw new Error('no file ' + e.file); return c.buf = await new OfflineAudioContext(2, 1, 48000).decodeAudioData(await r.arrayBuffer()); })(); c.p.catch(() => {}); }
  if (kind === 'music') { const i = music.indexOf(e.file); if (i >= 0) music.splice(i, 1); music.push(e.file); while (music.length > MUSIC_KEPT) cache.delete(music.shift()); }
  return c.p;
}
export const now = e => cache.get(e.file)?.buf || null;
/** {start, end, len, gain}: the region to play and the gain that brings it to the house level. */
export function region(e, buf, kind) {
  const start = Math.max(0, Math.min(e.start || 0, buf.duration - .05)), end = Math.min(buf.duration, e.end > start ? e.end : buf.duration), id = `${kind}|${start}|${end}`, memo = buf._pf || (buf._pf = {});
  if (!(id in memo)) { const x = buf.getChannelData(0), y = buf.numberOfChannels > 1 ? buf.getChannelData(1) : x, a = Math.floor(start * buf.sampleRate), b = Math.floor(end * buf.sampleRate), B = Math.floor(buf.sampleRate * .05); let p = 0, en = 0, n = 0;
    for (let i = a; i < b; i += B) { let q = 0, k = 0; for (let j = i; j < Math.min(b, i + B); j += 3) { const v = x[j] ** 2 / 2 + y[j] ** 2 / 2; p = Math.max(p, Math.abs(x[j]), Math.abs(y[j])); q += v; k++; } q /= k || 1; if (q > 3e-5) { en += q; n++; } } // only blocks above -45 dB count
    const rms = Math.sqrt(en / (n || 1)) || 1, want = kind === 'music' ? .125 : kind === 'voice' ? .16 : 0; memo[id] = p < 1e-4 ? 1 : kind === 'sfx' ? Math.min(4, .8 / p) : Math.min(6, want / rms, (kind === 'voice' ? 1.6 : 1.3) / p); }
  return { start, end, len: end - start, gain: memo[id] * (e.gain ?? 1), rate: e.rate || 1 };
}
