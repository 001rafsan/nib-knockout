// The score, in sargam. One token per step: "S" plays, "-" holds, "." rests. Lower case r g d n and M are the altered
// notes, ' and , shift the octave, ^m before a note slides in from ma, (GmP) splits the step. Sa = D.
const SEMI = { S: 0, r: 1, R: 2, g: 3, G: 4, m: 5, M: 6, P: 7, d: 8, D: 9, n: 10, N: 11 };
export const SA = 62;
const one = t => { let from = null; if (t[0] === '^') { from = SEMI[t[1]]; t = t.slice(2); } const o = (t.match(/'/g) || []).length - (t.match(/,/g) || []).length, m = SEMI[t[0]] + 12 * o; return { m, from }; };
/** -> [{at, len, m, from}] in steps */
export function sargam(str) {
  const out = []; let at = 0; for (const t of str.replace(/\|/g, ' ').trim().split(/\s+/)) {
    if (t === '-') { if (out.length) out[out.length - 1].len++; } else if (t !== '.') { const p = t[0] === '(' ? t.slice(1, -1).match(/[SrRgGmMPdDnN][',]*/g) : [t]; p.forEach((x, i) => out.push({ at: at + i / p.length, len: 1 / p.length, ...one(x) })); } at++; }
  return { notes: out, steps: at };
}
const beats = s => s.replace(/\|/g, ' ').trim().split(/\s+/); // drums: one token per step, "." rest, "dha" = na + ge
const V = { I: [-12, 4, 7, 12], i: [-12, 3, 7, 12], IV: [-7, 5, 9, 12], iv: [-7, 5, 8, 12], bVII: [-14, 2, 5, 10], v: [-5, 2, 7, 10], V: [-5, 2, 7, 11], VI: [-16, 3, 8, 12] };
export const chord = c => V[c];

/* Each track: bpm, steps per beat, bars of 16 or 8 steps, parts. A part plays from bar `in` of the track and, if it has
   `min`, only while the music intensity (0..1) is at least that high. `every` picks bars of the loop. */
export const TRACKS = {
  title: { trim: 1.35, bpm: 84, sub: 2, bar: 8, loop: 16, drone: .3, chords: ['I', 'IV', 'v', 'IV', 'I', 'bVII', 'IV', 'I', 'I', 'IV', 'v', 'IV', 'I', 'bVII', 'IV', 'I'], parts: [
    { inst: 'pad', gain: .17, chord: true }, { inst: 'bass', gain: .3, bass: 'x . . x . . x .', in: 4 },
    { inst: 'santoor', gain: .5, oct: 12, pan: -.12, tune: `S - G m P - D - | n D P - ^PmG - - . | G m P D n - D P | m - G - R - S - |
      G m D N S' - - - | N S' R' S' n - D - | P - D m ^mG - P m | G - R - S - - .` },
    { inst: 'flute', gain: .09, oct: 12, pan: .25, in: 8, tune: `. . . . . . . . | . . . . G - m - | . . . . . . . . | P - - m G - - - | . . . . S' - - - | . . . . n - - - | . . . . . . . . | G - - R S - - -` },
    { inst: 'santoor', gain: .1, oct: 0, pan: .35, in: 4, arp: '0 1 2 3 2 1 2 1' },
    { drums: true, gain: .34, in: 4, pat: 'dha . na tin . na ge na | dha . na tin . te ge ge' }, { drums: true, gain: .1, in: 8, pat: 'shaker shaker shaker shaker shaker shaker shaker shaker' }] },
  tension: { trim: 1.05, bpm: 76, sub: 4, bar: 16, loop: 8, drone: .34, chords: ['i', 'i', 'VI', 'i', 'i', 'iv', 'VI', 'V'], parts: [
    { inst: 'pad', gain: .2, chord: true, dark: 700 }, { inst: 'bass', gain: .38, bass: 'x . . . . . . . . . . . . . x .' },
    { drums: true, gain: .42, pat: 'ge . ge . . . . . . . . . . . . .' }, { drums: true, gain: .1, pat: 'tap . . . tap . . . tap . . . tap . . .' },
    { inst: 'santoor', gain: .3, oct: 12, pan: -.2, tune: `S - - - - - N, - S - - - . . . . | . . . . g - R - S - - - . . . . | d, - - - - - P, - d, - N, - - - . . | S - - - . . . . . . . . . . . . |
      S - - - g - - - R - S - - - . . | m - - - - - g - R - - - . . . . | d - - - P - m - g - - - . . . . | N, - - - - - R - ^gR - - - . . . .` },
    { drums: true, gain: .16, in: 4, pat: '. . . . . . te . . . . . . . te te | . . . . . . te . . . te . te . te te' }] },
  fight: { bpm: 128, sub: 4, bar: 16, loop: 16, from: 4, drone: .2, chords: ['i', 'i', 'VI', 'V', 'i', 'iv', 'VI', 'V'], parts: [
    { drums: true, gain: .46, pat: 'dha . te te na . te . dha . ge . na . te te | dha . te te na . ge ge dha . te na te na ge ge' },
    { inst: 'bass', gain: .44, bass: 'x . . x . . x . x . . x . . o .' },
    { inst: 'pad', gain: .13, chord: true, in: 2, dark: 1500 },
    { drums: true, gain: .42, in: 2, min: .15, pat: 'kick . . . . . kick . . . kick . . . . . | kick . . . . . kick . . . kick . . kick . .' },
    { drums: true, gain: .13, in: 2, min: .25, pat: 'shaker . shaker shaker shaker . shaker shaker shaker . shaker shaker shaker . shaker shaker' },
    { inst: 'sitar', gain: .3, oct: 0, pan: .18, in: 4, min: .2, tune: `S - S g R - S - N, - S - R - - - | S - g m P - m - g - R - S - - - | ^Pd - P m g - m - g - R - S - - - | N, - R - g R S N, S - - - . . . . |
      P - P d P - m - g - m - P - - - | m - P d N - d - P - m - g - - - | d - P m ^mg - R - S - g - m - P - | N - d P m g R S N, - R - S - - -` },
    { drums: true, gain: .2, in: 4, min: .45, pat: '. . . . clap . . . . . . . clap . . . | . . . . clap . . . . . . . clap . . clap' },
    { inst: 'santoor', gain: .13, oct: 12, pan: -.35, in: 4, min: .55, arp: '3 2 1 2 3 2 1 2 3 2 1 2 3 1 2 1' },
    { inst: 'santoor', gain: .22, oct: 12, pan: -.1, in: 8, min: .75, tune: `. . . . . . . . S' - N - d - P - | . . . . . . . . m - g - R - S - | . . . . . . . . g' - R' - S' - N - | S' - - - . . . . (S'N) (dP) (mg) (RS) S - - -` },
    { drums: true, gain: .3, in: 8, min: .8, pat: 'na na ge na te na ge na na na ge na te te ge ge' }] },
  win: { trim: 1.15, bpm: 112, sub: 4, bar: 16, loop: 8, from: 1, drone: .16, chords: ['I', 'I', 'IV', 'bVII', 'I', 'v', 'IV', 'I', 'I'], parts: [
    { inst: 'santoor', gain: .5, oct: 12, tune: `S G m P D n S' - G' - R' - S' - - - | S' - n D P - D - m - P - G - - - | m - P D n - D - P - m - G - - - | m - G m P - m - G - R - R - - - | S - G m P - D - n - D - P - - - |
      P - D n S' - n - D - P - D - - - | S' - n D P - m - G - m - P - D - | n - D P m G R - S - - - . . . . | G - m P D - P - S' - n - D - - -`, wrap: 1 },
    { drums: true, gain: .46, in: 1, pat: 'dha . na na tin . na . ge . na na tin . ge ge' }, { drums: true, gain: .36, in: 1, pat: 'kick . . . . . . . kick . . kick . . . .' }, { drums: true, gain: .2, in: 1, pat: '. . . . clap . . . . . . . clap . . .' }, { drums: true, gain: .12, in: 1, pat: 'shaker . shaker shaker' },
    { inst: 'bass', gain: .42, in: 1, bass: 'x . . x . . x . x . . x . . o .' }, { inst: 'pad', gain: .16, chord: true, in: 1 }, { inst: 'sitar', gain: .12, oct: 0, pan: .3, in: 3, arp: '1 . 2 1 3 . 2 1 1 . 2 1 3 2 1 2' }] },
  lose: { trim: 1.3, bpm: 60, sub: 2, bar: 8, loop: 8, drone: .3, chords: ['i', 'i', 'VI', 'V', 'iv', 'i', 'VI', 'i'], parts: [
    { inst: 'pad', gain: .22, chord: true, dark: 900 }, { inst: 'bass', gain: .26, bass: 'x . . . . . . .' },
    { inst: 'flute', gain: .15, oct: 12, tune: `P - - ^Pd P - - . | m - g - - - . . | g - m g R - - . | R - S N, S - - - | P - - - d - P - | m - - g R - - . | d - P m g - R - | ^gR - S - - - . .` },
    { inst: 'santoor', gain: .14, oct: 0, pan: -.3, in: 2, arp: '0 . 1 . 2 . 3 .' }] },
  dream: { trim: 2.2, bpm: 66, sub: 2, bar: 8, loop: 8, drone: 0, loopKey: 'loop_dream', loopGain: .5, chords: ['I'], parts: [
    { inst: 'santoor', gain: .22, oct: 12, pan: -.25, tune: `S - . P - . N - | . . . M - . . . | R' - . N - . D - | . . P - - - . . | G - . M - . D - | . . . N - . . . | S' - . D - . M - | . . G - - - . .` },
    { inst: 'flute', gain: .08, oct: 12, pan: .3, in: 2, tune: `. . . . . . . . | . . . . N - - - | . . . . . . . . | ^MP - - - - - . .` }] },
};
