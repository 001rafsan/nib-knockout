# PEN FIGHT: shared contract

Cinematic browser game. Premium private school in Bangladesh ("Dhanshiri International School"), Grade 12 classroom.
Look: photoreal, warm late-morning sun, shallow depth of field, clean modern interiors. No cartoon styling.
Stack: Vite, plain ES modules, three 0.187 (WebGLRenderer), postprocessing + n8ao, Rapier (`@dimforge/rapier3d-compat`).
Target: 60 fps at 1440x900 on an Apple M5 Pro in Chrome. Total runtime download under 120 MB.

Units metres. Runtime is Y up, students face -Z (towards the board). +X is their right.
In Blender (Z up) this is: blender (x, y, z) = (X, -Z, Y). Export glTF with `export_yup=True`.

## Ownership (never edit another owner's files)
| Owner | Files |
|---|---|
| characters | `tools/characters/**`, `public/models/characters/**`, `docs/characters.md` |
| animation | `tools/animation/**`, `public/models/anims.glb`, `docs/animation.md` |
| environment | `tools/environment/**`, `public/models/school*.glb`, `public/textures/env/**`, `public/hdri/**`, `src/world/**`, `docs/environment.md` |
| pens | `src/pens/**`, `docs/pens.md`, `tools/pens/**` |
| ui-audio | `src/ui/**`, `src/audio/**`, `index.html` style section goes in `src/ui/ui.css`, `docs/ui.md` |
| lead | `index.html`, `src/main.js`, `src/core/**`, `src/chars/**`, `src/story/**`, `package.json`, `vite.config.js` |

Need a new npm package? Do not install. Say so in your report.
Shared read-only inputs: `assets-src/**`. No new downloads except Poly Haven CC0 textures (max 2K) for environment.

## Blender
Always headless with the isolated profile (never the user's own):
`source tools/blender-env.sh && blender_run script.py -- args`
MPFB add-on module there: `bl_ext.user_default.mpfb`. Keep Blender processes to 1 at a time per agent.

## World layout (runtime coords)
Classroom: x -4.5..4.5, z -5..5, ceiling y 3.3. Board wall z=-5. Window wall x=-4.5 (sun enters here, travelling +X, down, slightly -Z).
Door: in wall x=4.5, opening z -4.2..-3.2, height 2.3, open inwards against the wall. Rear wall z=5: display boards, shelves.
Corridor: x 4.7..7.7, z -7..22, ceiling 3.2. Lockers along x=7.7, classroom glazing along x=4.7 (z -2.6..4.4), trophies and notice boards further down.
Hero path: starts (6.2, 0, 19), walks -Z to (6.2, 0, -3.7), turns, enters door towards -X, ends at (2.0,0,-3.7). Keep 0.8 m either side clear.
Desks: two-seaters. Column x = -2.7, 0, 2.7. Row z = -1.8, -0.1, 1.6, 3.3 (rows 0..3). Top 1.30 (x) by 0.55 (z), top surface y=0.75.
Seats: x = desk.x -/+ 0.32 (a / b), z = desk.z + 0.52, seat height 0.45, chairs separate, facing -Z.
Arena desk = column 1 row 2 (x 0, z 1.6). In a fight the player is on its +Z side facing -Z and the rival on its -Z side facing +Z.
Teacher desk around (2.4, 0, -3.0) rotated clear of the hero path end; teacher stands about (-1.6, 0, -3.9).

## Node names in school.glb
`desk_c{0-2}_r{0-3}`, `chair_c{c}_r{r}_{a|b}`, `board_screen` (flat plane, UV 0..1 upright, runtime puts a CanvasTexture on it),
`door_leaf` (origin at hinge). The arena desktop must be bare and flat.

## Characters
Rig: MPFB `game_engine` rig, bone names unchanged (Root, pelvis, spine_01.. , clavicle_l, upperarm_l, lowerarm_l, hand_l, thumb/index.. , thigh_l, calf_l, foot_l, ball_l, neck_01, head).
Files `public/models/characters/{id}.glb`, feet at y=0, facing +Z in runtime, scale 1.
Ids: `player`, `arjun`, `kabir`, `zoya`, `ishaan`, `rhea`, `ananya`, `dev`, `meher`, `vihaan`, `tara`, `teacher`.
Everyone except `teacher` (Ms. Nasrin, 40s) is an 18-year-old adult Grade 12 student. Decent, neat, premium clothes only.
Uniform: navy blazer with gold crest, white shirt, maroon tie with gold stripes, charcoal trousers (girls: trousers or a below-knee skirt), black leather shoes. Allow small variations (no blazer, V-neck sweater).
Mesh names inside each file: `body`, `eyes`, `brows`, `lashes`, `teeth`, `tongue`, `outfit_*`, `shoes`, `hair_{style}`, `glasses_{style}`.
Morph targets, same names on every mesh that needs them: `blink_l`, `blink_r`, `smile`, `mouth_open`, `mouth_o`, `mouth_wide`, `brow_up`, `brow_down`, `frown`, `squint`.
`player` carries all options, shown and hidden at runtime:
 hair styles `hair_textured_crop`, `hair_curtains`, `hair_side_part`, `hair_messy_fringe`, `hair_slick_back`, `hair_buzz`; hair texture must tint well when multiplied by a colour (neutral, fairly light, with strand detail).
 glasses `glasses_aviator`, `glasses_wayfarer`, `glasses_round`, `glasses_clear`. Lens material name `lens_*`.

## Animations: `public/models/anims.glb`
One `game_engine` armature, in-place clips (root motion removed), 30 fps, looping clips loop cleanly. Clip names:
walk_cool, walk_neutral, walk_f, idle_stand, idle_stand_b, idle_stand_f, look_around, touch_hair,
sit_idle, sit_idle_b, sit_idle_f, sit_look, sit_hair, sit_hair_f, sit_think, sit_shrug, sit_desk, sit_desk_f, sit_desk_think, sit_desk_yawn, sit_down, stand_up,
cheer_a, cheer_b, cheer_c, cheer_f, cheer_f_b, clap, clap_f, talk, talk_excited, talk_cool, talk_f, talk_f_excited, present_f, laugh, laugh_f, shrug, nod, shake_head, sad, wave,
and hand-authored: adjust_glasses, pen_spin (right hand, loop), pen_flick (right hand over a 0.75 m desk while standing or leaning), lean_watch (crowd leaning in), sit_turn_back (seated, twists to look behind).

## Pens module: `src/pens/index.js`
```js
export const PENS            // [{id,name,tagline,weight,power,control,grip, massKg, length, radius, friction, restitution, unlockLevel}]  8 pens, fictional brands
export function createPen(id) // THREE.Group, lying along local +X, centred at centre of mass, metres, casts shadows
export function createPenBox() // {group, slots:[Object3D], lid, open(t), setPens(ids)}  t 0..1; open box about 0.24 x 0.11 m
export class PenFight {
  static async create({ parent, center:{x,y,z}, halfX, halfZ, playerPen, rivalPen, skill /*0..1*/, seed })
  // center.y is the desk surface. Player sits at +Z, rival at -Z.
  on(event, cb)  // 'turn'{who} 'aim'{power,angle} 'flick'{who,power} 'hit'{impulse,point} 'edge'{who} 'fall'{who} 'settle' 'round'{winner} 
  setTurn(who); // 'player' | 'rival'
  aimStart(ray) -> bool; aimMove(ray); aimRelease(); aimCancel();   // THREE.Ray from the pointer
  rivalPlan()  // -> {point, dir, power} chosen by simulating candidate shots, difficulty from skill
  rivalFlick(plan)
  update(dt); reset(); dispose()
  playerObj; rivalObj; state   // state: 'idle'|'aiming'|'moving'|'over'
}
```
Rule: alternate flicks, a pen that falls off the desk loses the round. Both off: whoever flicked loses. Best of three rounds.

## UI: `src/ui/index.js`, audio: `src/audio/index.js`
```js
export const ui // all DOM, no three.js. Methods returning promises resolve on user choice.
ui.title({onStart}); ui.customize(state, {onChange, onDone}); ui.hideAll();
ui.letterbox(on, {ms}); ui.fade(to /*0..1*/, ms, color); ui.caption(speaker, text, {ms}) -> Promise; ui.choices([{id,label,hint}]) -> Promise<id>;
ui.chapter(title, subtitle) -> Promise; ui.penPicker(pens, {unlocked, onHover}) -> Promise<id>; ui.versus(a, b) -> Promise;
ui.hud({show, round, scores, turn, names}); ui.power(v, screenXY, angle); ui.shout(text, screenXY); ui.crowdMeter(-1..1);
ui.result({win, title, text, stats, actions}) -> Promise<id>; ui.toast(text); ui.loading(0..1, label); ui.settings()
export const audio // synthesised with WebAudio, no files
audio.unlock(); audio.play(name, {gain, pan, rate}); audio.ambience('corridor'|'classroom'|'dream'|'arena'|null); audio.music('title'|'tension'|'fight'|'win'|'lose'|null);
audio.crowd(level 0..1); audio.say(text, {who, lang:'en-IN'}); audio.setVolume(bus, v)
```
State passed to customise: `{name, hair, hairColor, glasses, outfit:'blazer'|'shirt'|'sweater', skin:0..3}`.
