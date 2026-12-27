// Voice line keys. No imports and no browser needed, so a node build script can use it:
//   import { voiceKey } from './src/audio/key.js'
/** SHA-1 of the UTF-8 bytes, hex. */
export function sha1(text) {
  const b = new TextEncoder().encode(text), n = (((b.length + 8) >> 6) + 1) * 16, w = new Uint32Array(n), r = (x, k) => (x << k) | (x >>> (32 - k)); b.forEach((v, i) => { w[i >> 2] |= v << (24 - (i % 4) * 8); }); w[b.length >> 2] |= 0x80 << (24 - (b.length % 4) * 8); w[n - 1] = b.length * 8;
  let H = [0x67452301, 0xefcdab89, 0x98badcfe, 0x10325476, 0xc3d2e1f0]; const x = new Uint32Array(80);
  for (let o = 0; o < n; o += 16) { let [a, c, d, e, f] = H; for (let i = 0; i < 80; i++) { x[i] = i < 16 ? w[o + i] : r(x[i - 3] ^ x[i - 8] ^ x[i - 14] ^ x[i - 16], 1); const [k, q] = i < 20 ? [(c & d) | (~c & e), 0x5a827999] : i < 40 ? [c ^ d ^ e, 0x6ed9eba1] : i < 60 ? [(c & d) | (c & e) | (d & e), 0x8f1bbcdc] : [c ^ d ^ e, 0xca62c1d6], t = (r(a, 5) + k + f + q + x[i]) | 0; f = e; e = d; d = r(c, 30); c = a; a = t; } H = [H[0] + a, H[1] + c, H[2] + d, H[3] + e, H[4] + f].map(v => v >>> 0); }
  return H.map(v => v.toString(16).padStart(8, '0')).join('');
}
/** who + ':' + first 10 hex digits of SHA-1 of the exact text. */
export const voiceKey = (who, text) => `${who}:${sha1(String(text)).slice(0, 10)}`;
