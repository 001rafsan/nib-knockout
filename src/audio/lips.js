// Lip sync tracks made by tools/ui/visemes.mjs: public/audio/visemes.json.
export const VISEMES = ['sil', 'pp', 'ff', 'th', 'dd', 'ss', 'ch', 'aa', 'ee', 'oh', 'ou'];
const HALF = .045; // half the blend window: each mouth shape melts into the next over 90 ms
let data = {}; const cache = new Map();
export function useVisemes(j) { data = j && typeof j === 'object' ? j : {}; cache.clear(); }
/** Track for a voice key, or null. sample(t) takes seconds into the recording (audio.voiceTime()) and returns {name: weight 0..1}
    for all eleven shapes. It reuses one object per track, so copy it if you keep it. loudness(t) is 0..1. */
export function track(key) {
  if (cache.has(key)) return cache.get(key); const d = data[key]; if (!d?.t?.length) return null;
  const T = d.t, n = T.length, env = Uint8Array.from(atob(d.env || ''), c => c.charCodeAt(0)), fps = d.fps || 60, length = d.length ?? env.length / fps, out = Object.fromEntries(VISEMES.map(v => [v, 0]));
  const loudness = t => { const x = t * fps, i = Math.floor(x); return i < 0 || i >= env.length ? 0 : (env[i] + ((env[i + 1] ?? 0) - env[i]) * (x - i)) / 255; };
  const cdf = x => x <= -1 ? 0 : x >= 1 ? 1 : .5 + x / 2 + Math.sin(Math.PI * x) / (2 * Math.PI); // integral of a raised cosine
  const sample = t => {
    for (const v of VISEMES) out[v] = 0; if (!(t >= 0) || t > length + HALF) { out.sil = 1; return out; }
    let a = 0, b = n - 1; while (a < b) { const m = (a + b + 1) >> 1; if (T[m][0] <= t - HALF) a = m; else b = m - 1; }
    for (let i = a; i < n; i++) { const s = T[i][0]; if (s > t + HALF) break; const e = i + 1 < n ? T[i + 1][0] : length + 1, w = cdf((e - t) / HALF) - (i ? cdf((s - t) / HALF) : 0); if (w > 0) out[VISEMES[T[i][1]]] += w * T[i][2]; }
    // Lips really have to close on m, b, p and touch on f, v, however short the sound is.
    const shut = Math.min(1, out.pp * 1.35), bite = Math.min(1, out.ff * 1.25), keep = 1 - Math.max(shut, bite * .8); out.pp = shut; out.ff = bite;
    const lift = .72 + .4 * loudness(t); for (const v of ['aa', 'ee', 'oh', 'ou']) out[v] = Math.min(1, out[v] * lift) * keep; for (const v of ['th', 'dd', 'ss', 'ch']) out[v] *= keep; return out;
  };
  const o = { length, sample, loudness, keys: T }; cache.set(key, o); return o;
}
