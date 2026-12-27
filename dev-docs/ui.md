# UI and audio

`src/ui/index.js` exports `ui`, `src/audio/index.js` exports `audio`. CSS is imported by the UI module. Neither needs wiring to the other: they talk through window events.

## Events (on `window`, or `ui.on(name, fn)`, which returns an off function)

| Event | Detail | When |
|---|---|---|
| `ui:pause`, `ui:resume` | | Pause sheet opens or closes. Freeze the game on these. UI timers and typing freeze by themselves. |
| `ui:quit` | | "Leave to title" chosen on the pause sheet. |
| `ui:settings` | `{key, value, all}` | Any setting changes. |
| `ui:sound` | `{name, gain}` | A UI sound is wanted. Audio listens. |

`ui.on` takes the short name: `ui.on('pause', fn)`.

Settings (localStorage `penfight.settings`): `subs` on/off, `master .8, music .7, sfx .9, voiceVol .9, crowd .7, ambience .7, cameraShake .7, grain .25` (0..1; `ambience` is "Background noise", `grain` is film grain, which the renderer applies), `captionSpeed` slow/normal/fast, `autoAdvance`, `quality` low/medium/high, `reducedMotion`, `browserVoice` (off). `voice` used to be the volume; that is now `voiceVol`, and old saves are converted. Read with `ui.getSettings()`, write with `ui.setSetting(key, value)`.

## ui

Everything that waits returns a promise. `ui.hideAll()` clears the screen and resolves whatever was waiting with `null`, so check for it.

| Call | Notes |
|---|---|
| `title({onStart, onSettings, tagline, startLabel, actions})` | Turns pausing off. |
| `customize(state, {onChange, onDone, title, doneLabel})` | `onChange(state, key, value)` on every change. The state includes `face`: oval, square, round, long, sharp (default oval). Style ids work with or without prefix (`curtains` or `hair_curtains`) and come back in the form given. |
| `letterbox(on, {ms})`, `fade(to, ms, color)` | |
| `caption(speaker, text, {ms, instant})` | Two lines at most up to about 190 characters: long lines are set smaller. Click or Space finishes the typing, then advances. `ms` advances by itself. Empty speaker means narrator. With `subs` off, a caption that has `ms` stays invisible but still waits and resolves. |
| `choices([{id, label, sub}], {prompt})` | Resolves with the id. Keys 1 to 3, arrows, Enter. One row at the foot of the window, on the letterbox bar when it is shown. `hint` works like `sub`. |
| `chapter(title, sub, {ms})` | |
| `versus(a, b, {ms})` | Names, or `{name, sub}`. |
| `penPicker(pens, {unlocked, onHover, start, lockText, chooseLabel, title})` | `unlocked` is an array or Set of ids, or a level. `onHover(id, pen, available)`. Resolves with the id. Stats 0..1. |
| `hud({show, round, scores, turn, names, best})` | Send only what changed. `scores` and `names` are arrays or `{player, rival}`. |
| `power(v, {x, y}, angle)` | `v` 0..1, screen pixels, radians. `null` hides. |
| `shout(text, {x, y}, {ms, tone})` | `tone` `'boo'` or `'gold'`. |
| `view({show, stances, active, onStance, onReset, hint})` | Seat control, lower left. Works at any moment, also under a caption, where it moves up. A slip confirms each change (`stance.note` or built-in). `stances` is `[{id, label}]`, default sit, lean, side (these ids have drawings). Keys 1 2 3, and R for reset. `onStance(id)` also fires when the active one is pressed again. Send only what changed. Hides itself under choices and cards. The how-to hint shows once per browser; `hint: true` forces it. `hideAll()` removes the control. |
| `crowdMeter(v)` | -1..1, positive is the player's side. `null` hides. |
| `result({win, title, text, stats, actions, score})` | Resolves with the action id. |
| `toast(text, {ms})`, `loading(p, label, {stay})` | `loading` at 1 lifts away. For an error use `{stay: true}` or the message disappears. |
| `settings()`, `pause()`, `resume()`, `paused` | |
| `pausable` | Set `true` once play begins: enables Esc and the corner button. |

Names are inserted as text, never HTML, and cut to 14 characters.

## audio

Recordings first. `public/audio/manifest.json` is read at start; anything it lacks falls back to the built-in synth, except voices, which stay silent.

```json
{
  "music": { "title": "music/title.mp3", "tension": { "file": "music/title.mp3", "start": 40, "end": 88, "gain": 0.8 } },
  "sfx":   { "cheer": ["sfx/cheer_1.mp3", "sfx/cheer_2.mp3"] },
  "voice": { "arjun:94e3f02ee7": "voice/arjun_01.mp3" }
}
```

- An entry is a path (relative to `public/audio/`), an object `{file, start, end, gain, rate, loop}` or an array of either. Arrays are variants, never the same one twice running. Several names may share a file.
- Files are levelled automatically (music and voice by loudness, effects by peak). `gain` is a trim on top.
- Music loops from `start` to `end` with a crossfade of up to 1.6 s. `"loop": false` plays once (win, lose).
- Ambience beds can be replaced under `sfx`: `loop_murmur`, `loop_buzz`, `loop_roar`, `loop_air`, `loop_birds`, `loop_dream`.

Voice key: `who + ':' +` first 10 hex digits of SHA-1 of the exact text. In a node build script:

```js
import { voiceKey } from './src/audio/key.js'; // no browser needed; also exported by index.js
voiceKey('arjun', 'Oye.'); // arjun:94e3f02ee7
```

The text must match to the character. Lines containing the player's name can never match a pre-made file.

| Call | Notes |
|---|---|
| `unlock()` | Call inside a click or key press. |
| `play(name, {gain, pan, rate})` | Returns `{stop(fade), gain(v)}` or `null`. `gain` up to 1.6: pass the impulse. |
| `music(name, {gain, fade})` | `null` stops. Crossfades over 1.2 s by default. The same name again only moves its gain. Names: title, corridor, class, tension, fight, fight2, final, dream, romance, party, win, lose. Without a recording: corridor plays title, fight2 and final play fight, romance and party play dream, class is silent. |
| `ambience(name)` | corridor, classroom, arena, party, dream. `null` stops. |
| `crowd(0..1)` | Crowd beds, and the layers of the synth fight music. The beds rest at 42% and only rise for a moment on shouts, hard hits, falls and jumps of this value. |
| `react(amount, sec)` | Causes such a rise by hand. |
| `voiceTrack(text, {who})` | Mouth shapes, see below. `null` if there is no data. |
| `voiceTime()` | Seconds into the line now heard, output delay removed. Stands still while paused. `null` when nobody speaks. |
| `intensity(0..1)` | Sets the music layers separately. |
| `await say(text, {who, gain, pan})` | Resolves when the line starts, with its length in seconds; 0 means silence. The mix ducks, a new line cuts the last one, pausing holds it. |
| `sayLength(text, {who})` | Length without playing. |
| `await preload(keys)` | `'music/fight'`, `'sfx/cheer'`, a voice key, or `{who, text}`. Works before `unlock()`. Never rejects. |
| `hasFile(kind, name)`, `manifestReady` | |
| `hush()`, `setVolume(bus, v)` | |

### Lip sync

`node tools/ui/visemes.mjs` writes `public/audio/visemes.json` from the recordings in the manifest and the texts of `tools/voice_lines.mjs --json`. **Run it again whenever voice files or texts change.** Needs ffmpeg, takes a few seconds.

```js
const lips = audio.voiceTrack(text, { who });          // after audio.manifestReady
await audio.say(text, { who });
// every frame
const t = audio.voiceTime();
if (lips && t !== null) { const m = lips.sample(t); setMorph('viseme_aa', m.aa); /* ... */ }
```

`sample(t)` returns all eleven weights (`sil pp ff th dd ss ch aa ee oh ou`, 0..1, already blended) in one reused object. `lips.loudness(t)` is 0..1, useful for the head and brows. `lips.length` is in seconds. Do not smooth much more than 30 ms on top, or the lip closures get lost.

### Mix

Order at the default settings: voice, music, pens, crowd, ambience. Under a voice line music drops 4.4 dB, crowd and ambience 8 dB.


Only `music/title` loads by itself. Call `preload` with the next scene's lines and music. Decoded music is large, so the last two tracks are kept.

Browser speech runs only if the player turns on "Computer voice" in settings.

Sound names: ui_tick, ui_confirm, ui_back, whoosh, subhit, pen_click, pen_slide, pen_hit, pen_hit_metal, pen_drop, pen_roll, flick, box_open, box_close, page, chair, step, door, bell, gasp, ooh, cheer, clap_burst, laugh_burst, heartbeat, dream_in, dream_out, ink.

## Tools

- `/tools/ui/test.html?screen=NAME`: every screen on a stand-in background (`&calm=1`, `&bg=dark`, `&lang=hi`, `&font=1`, `&name=`, `&rival=`).
- `/tools/ui/audio.html`: buttons for every sound, track and ambience.
- `tools/ui/shots.sh 1440x900 title hud`: screenshots into `tools/ui/out`, plus an overflow report.
- `tools/ui/interact.sh`: keyboard, pause, escaping and pass-through checks.
- `tools/ui/visemes.mjs --report`: alignment statistics. `--plot KEY` with `visemes-plot.py` draws a line. `visemes-test.mjs`: accuracy on macOS voices with known word times.
- `tools/ui/lips-live.sh`, `mix-live.sh`: lip data, music names, ducking and crowd rise in Chrome. `balance()` in `audio-mix.sh`: loudness of each bus.
- `tools/ui/files.sh`: manifest path with stand-in files. `tools/ui/audio-check.mjs`, `audio-mix.sh`, `live.sh`, `tuning.mjs`: synth measurements.
