import { emit } from './dom.js';
const KEY = 'penfight.settings', store = (() => { try { return window.localStorage; } catch { return null; } })();
const mq = window.matchMedia?.('(prefers-reduced-motion: reduce)');
// phones and tablets start on low and computers with 8 GB or less (as far as the browser tells) on medium: the full class needs a lot of memory
const PHONE = !!window.matchMedia?.('(pointer: coarse)').matches;
/** voiceVol is the loudness of the voices. subs turns the subtitles on or off. */
export const DEFAULTS = { subs: 'on', master: .8, music: .7, sfx: .9, voiceVol: .9, ambience: .7, crowd: .7, cameraShake: .7, grain: .25, captionSpeed: 'normal', autoAdvance: false, browserVoice: false, quality: PHONE ? 'low' : navigator.deviceMemory <= 8 ? 'medium' : 'high', reducedMotion: !!mq?.matches };
const ONE_OF = { subs: ['on', 'off'], captionSpeed: ['slow', 'normal', 'fast'], quality: ['low', 'medium', 'high'] };
const ok = (k, v) => typeof v === typeof DEFAULTS[k] && (!ONE_OF[k] || ONE_OF[k].includes(v));
let saved = {}; try { saved = JSON.parse(store?.getItem(KEY) || '{}') || {}; } catch {}
export const settings = { ...DEFAULTS };
for (const k in DEFAULTS) if (ok(k, saved[k])) settings[k] = saved[k];
/** Reduced motion follows the system until the player sets it by hand. */
mq?.addEventListener?.('change', e => { if (!('reducedMotion' in saved)) set('reducedMotion', e.matches, false); });
export function set(key, value, persist = true) {
  if (!(key in DEFAULTS) || !ok(key, value)) return;
  if (persist && saved[key] !== value) { saved[key] = value; try { store?.setItem(KEY, JSON.stringify(saved)); } catch {} }
  if (settings[key] === value) return; settings[key] = value;
  emit('ui:settings', { key, value, all: { ...settings } });
}
