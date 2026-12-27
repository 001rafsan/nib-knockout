# Animations: `public/models/anims.glb`

89 clips, 5.9 MB, 30 fps, meshopt compressed (set `MeshoptDecoder` on the loader), no mesh. Armature: MPFB `game_engine`. Tracks: rotation on every bone except `Root`, translation on `pelvis` only, no scale. The same numbers are in `public/models/anims.json`. Coordinates here are runtime ones: Y up, character faces +Z, feet at y = 0.

| clip | seconds | loop? | speed or contact time | notes |
|---|---|---|---|---|
| walk_cool | 1.27 | yes | 1.127 m/s | relaxed swagger, two steps |
| walk_neutral | 1.20 | yes | 1.088 m/s | plain walk, two steps |
| walk_f | 1.20 | yes | 1.256 m/s | female walk, two steps |
| idle_stand | 7.63 | yes | - | calm breathing |
| idle_stand_b | 9.97 | yes | - | weight shift |
| idle_stand_f | 7.17 | yes | - | female idle |
| look_around | 4.63 | no | - | looks left and right |
| touch_hair | 5.00 | no | - | left hand through hair |
| sit_idle | 7.87 | yes | pelvis y 0.554 m | hands on thighs |
| sit_idle_b | 7.13 | yes | pelvis y 0.552 m | hands on thighs, small shifts |
| sit_idle_f | 6.63 | yes | pelvis y 0.554 m | female, hands on thighs |
| sit_look | 8.67 | no | pelvis y 0.554 m | looks around the room |
| sit_hair | 7.33 | no | pelvis y 0.554 m | touches hair |
| sit_hair_f | 5.50 | no | pelvis y 0.555 m | female, touches hair |
| sit_think | 5.30 | yes | pelvis y 0.553 m | hand at chin |
| sit_shrug | 2.40 | no | pelvis y 0.554 m; held 0.67 to 1.33 s | shoulders up, palms open |
| sit_desk | 7.90 | yes | pelvis y 0.549 m | forearms on the desk, hands together |
| sit_desk_f | 6.87 | yes | pelvis y 0.554 m | female, forearms on the desk |
| sit_desk_think | 5.23 | yes | pelvis y 0.549 m | elbow on desk, hand at chin |
| sit_desk_yawn | 6.40 | no | pelvis y 0.548 m | yawns behind the hand |
| sit_down | 2.90 | no | pelvis y 0.550 m; stands at z +0.49 m | starts standing in front of the seat |
| stand_up | 2.50 | no | pelvis y 0.545 m; stands at z +0.46 m | ends standing in front of the seat |
| cheer_a | 7.20 | yes | - | fist pumps, then claps in front of the face |
| cheer_b | 6.73 | yes | - | both arms up, starts and ends standing |
| cheer_c | 4.20 | yes | - | small right fist pump, starts and ends standing |
| cheer_f | 5.67 | yes | - | female, claps and opens her arms |
| cheer_f_b | 6.67 | yes | - | female, hand at mouth, then arm up; starts and ends standing |
| clap | 2.93 | yes | - | applause |
| clap_f | 7.73 | yes | - | female applause |
| talk | 7.33 | yes | - | neutral gestures |
| talk_excited | 8.20 | yes | - | big gestures |
| talk_cool | 7.07 | yes | - | laid-back gestures |
| talk_f | 7.57 | yes | - | female, neutral |
| talk_f_excited | 7.30 | yes | - | female, excited |
| present_f | 6.80 | yes | - | female, presents to her side |
| laugh | 9.83 | yes | - | loud laugh |
| laugh_f | 5.10 | yes | - | quiet laugh |
| shrug | 2.00 | no | held 0.60 to 1.10 s | shoulders up, palms open |
| nod | 3.70 | no | - | nods yes |
| shake_head | 3.00 | no | - | shakes head no |
| sad | 9.97 | yes | - | downcast |
| wave | 2.83 | no | - | right-hand wave |
| sit_desk_look | 8.67 | no | pelvis y 0.553 m | extra: looks around with forearms on the desk |
| sit_desk_think_f | 4.67 | yes | pelvis y 0.555 m | extra: female version, hand partly covers the face |
| cheer_wild | 22.83 | yes | - | extra: long wild cheer, steps about 0.36 m around the origin, needs space |
| walk_stop | 2.00 | no | moves 1.49 m | extra: last steps into a stand; moves forward 1.49 m, see below |
| adjust_glasses | 2.10 | no | grip 0.77 s, nudge 1.07 s, release 1.27 s | right thumb and index at the right temple, small push up |
| pen_spin | 1.50 | yes | spin 0.40 to 0.77 s | right hand at chest height; pen from pen_spin_track.json |
| pen_flick | 1.20 | no | contact 0.667 s (frame 20) | leaning over a 0.75 m desk, left hand supports |
| lean_watch | 4.50 | yes | - | hands on knees, breathing |
| sit_turn_back | 3.50 | no | pelvis y 0.554 m; held 1.47 to 2.27 s (frames 44 to 68) | turns over the left shoulder and back |
| tuck_hair_f | 3.20 | no | touch 0.80 to 2.00 s | tucks hair behind her right ear, looks up again |
| shy_idle_f | 7.17 | yes | - | hands folded low, looks down, one glance up |
| shy_glance_f | 3.00 | no | away 0.60 to 1.40 s, back at 2.00 s | looks away to her left, then back up with a head tilt |
| lean_locker_f | 7.00 | yes | wall at z -0.16 m | leans back on a wall or locker, ankles close, looks to her left once |
| whisper | 3.60 | no | hold 0.87 to 2.60 s | leans to a friend on his left, hand beside the mouth |
| nudge | 2.20 | no | jabs 0.70, 1.13 s | two elbow jabs at a friend on his left |
| facepalm | 3.20 | no | hold 0.75 to 2.20 s | right palm over the eyes, small head shake |
| rub_neck | 3.60 | no | hold 1.00 to 2.50 s | right hand rubs the back of the neck |
| sit_rub_neck | 3.60 | no | pelvis y 0.555 m; hold 1.00 to 2.50 s | seated version |
| sit_talk | 7.30 | yes | pelvis y 0.555 m | lively hands at chest height |
| sit_laugh | 9.83 | yes | pelvis y 0.555 m | laughs with hands on the thighs |
| sit_shy_f | 6.63 | yes | pelvis y 0.554 m; prop on hand_r, see `attach` | rolls a pen between both hands, looks up once |
| lean_desk | 6.00 | yes | desk edge 0.345 m ahead (root 0.62 m from the desk centre) | standing, both hands on the desk edge |
| lean_desk_side | 6.00 | yes | desk edge 0.345 m ahead (root 0.62 m from the desk centre) | standing, left hand on the desk, right hand on the hip |
| phone_idle | 7.63 | yes | prop on hand_r, see `attach` | reads and scrolls a phone in the right hand, looks up once |
| walk_f_b | 1.20 | yes | 1.256 m/s | confident walk, more hip, narrower steps |
| dance_boy | 4.07 | yes | 118 bpm, 8 beats | bhangra steps, arms up for 4 beats, wide for 4 |
| dance_girl | 4.07 | yes | 118 bpm, 8 beats | softer side sway, hands take turns up |
| dance_shy | 4.07 | yes | 118 bpm, 8 beats | awkward two-step with small claps on beats 2, 4, 6 and 8 |
| sit_ready | 6.00 | yes | pelvis y 0.550 m | waiting to play: forearms on the desk edge, eyes on the pens, fingers tap |
| sit_ready_f | 5.50 | yes | pelvis y 0.555 m | female version |
| sit_watch | 1.60 | no | pelvis y 0.550 m; hold 0.47 to 1.60 s | follows the pen, leans in, holds breath; ends leaning in |
| sit_flinch | 0.90 | no | pelvis y 0.550 m; peak 0.15 s | recoil when hit; ends in sit_ready |
| sit_relief | 1.80 | no | pelvis y 0.550 m; hold 0.57 to 1.17 s | breathes out, right hand to the chest; ends in sit_ready |
| sit_tense | 4.90 | yes | pelvis y 0.550 m | elbows on the desk, clasped hands under the mouth, right leg bounces |
| sit_win | 3.00 | no | pelvis y 0.550 m; fist pull 0.63 s; point 1.85 s; holds from 2.50 s | tight fist pull, then sits back and points at the rival |
| sit_win_f | 2.80 | no | pelvis y 0.555 m; claps 0.53, 0.80, 1.07 s; holds from 1.90 s | three small claps under the chin, hands stay together |
| sit_win_cool | 3.00 | no | pelvis y 0.550 m; arms open 0.90 s; holds from 2.40 s | sits back, open arms |
| sit_lose | 3.20 | no | pelvis y 0.550 m; head back 0.60 s; hand on forehead 1.95 s; holds from 2.10 s | head drops back, then forehead into the right hand |
| sit_lose_f | 3.30 | no | pelvis y 0.555 m; covers mouth 0.37 to 1.20 s; shake 1.75 to 2.85 s; holds from 2.90 s | fingertips to the mouth, laughs it off, shakes head |
| sit_lose_desk | 3.50 | no | pelvis y 0.550 m; down 1.10 s; up 2.70 s; holds from 2.90 s | forehead onto folded arms, then looks up |
| win_rise | 3.50 | no | pelvis y 0.550 m; up 1.30 s; fists 1.60, 2.00 s; turns 2.20 to 3.20 s | gets up from the seat, two double fist pumps, turns to the class |
| win_stand | 7.00 | yes | hair 2.70 to 3.60 s | catches breath, laughs, hand through hair, nods to friends; left hand on the hip |
| lose_stand | 7.00 | yes | shake 1.40 to 2.80 s; smile 3.80 to 5.10 s | hands on hips, looks down, shakes head, half smile |
| handshake_a | 3.20 | no | grip 0.90 to 2.13 s; shake 1.07 to 1.57 s | pair with handshake_b |
| handshake_b | 3.20 | no | grip 0.90 to 2.13 s; shake 1.07 to 1.57 s | pair with handshake_a |
| high_five_a | 2.20 | no | contact 0.65 s | pair with high_five_b |
| high_five_b | 2.20 | no | contact 0.65 s | pair with high_five_a |

## Using the clips
- **Always go through `tools/animation/fitClip.js`.** The clips were made on a 1.73 m male body. The characters have other sizes, and the female skeletons have different rest axes (spine up to 17 degrees, toe bones up to 90), so raw clips twist their toes and leave hands floating over desks. `fitClip(clip, animsScene, characterScene, animsJson.clips[name])` returns a new clip fitted to one character: feet on the floor, seat on the 0.45 m chair, trunk leaned so hands reach the 0.75 m desk, face-touching hands at the face, the pen_flick hand at the contact point. Call it once per clip and character at load, while the character is still in its rest pose (15 to 70 ms each; fit only the clips a character uses). `tools/animation/test.html` shows how.
- **Walk speed.** Multiply by the hip-height ratio `k`: character `thigh_l` world height / 0.9207 (`hipHeight` in anims.json).
- **Seated clips.** The seat centre is the character origin and the seat top is 0.45 m, so put the character root at the seat (`z = desk.z + 0.52`, turned to face the desk). Desk clips expect a 0.75 m top with its near edge 0.25 m in front of the origin.
- **sit_down / stand_up.** The origin stays at the seat; `standOffset` is where the standing pose is. Place a standing character there before `sit_down`, and move the root there when you switch from `stand_up` to a standing clip.
- **walk_stop.** The only clip with root motion: the pelvis moves 1.49 m forward (times `k`). When it ends, move the character root forward by that much and switch to a standing clip.
- **pen_flick.** The fingertip meets the pen at [-0.049, 0.758, 0.394] m from the character root. Start the pen at `contactTime`.
- **pen_spin.** Parent a pen to the `hand_r` bone and set its local position and quaternion from `public/models/pen_spin_track.json` at the clip time (46 frames, last = first). The pen's length is along its own +X, origin at the centre. The track was made for a pen about 0.14 m long. `fitClip` does not change it; on much bigger or smaller hands the pen sits a few millimetres off.
- **Props.** `sit_shy_f` and `phone_idle` carry `attach` in anims.json: parent the pen or phone to that bone with that position and quaternion `[x, y, z, w]`. The pen's length is its +X; the phone's long side is +X and its screen faces +Y.
- **lean_locker_f.** Put the wall `wallZ` behind the character root.
- **Reactions.** All seated ones start from the `sit_ready` pose, so use `sit_ready` / `sit_ready_f` as the idle during play and fade 0.12 to 0.2 s into a reaction. `holdFrom` is the time after which the last pose can be held; the clip can simply clamp at its end. `sit_flinch` and `sit_relief` end back in `sit_ready`.
- **win_rise.** Starts seated at the seat origin. Move the chair 0.30 m back between 0.13 and 0.60 s (`chairBack`). He ends turned 118 degrees to his left (`endYaw`), hips at `endRoot`, ankles at `feetEnd` (x, z from the character root, metres). To go on with a standing clip, put the root at `endRoot`, add `endYaw` to its rotation and cut or fade in 0.2 s.
- **Paired clips.** Start `_a` and `_b` at the same moment with the two roots facing each other `pairDistance` apart: 1.24 m for the handshake (0.62 m from the desk centre on each side), 0.90 m for the high five. `fitClip` puts the right hand at the same meeting point for every body size.
- **Dances.** Beat 1 is frame 0 and falls on the low point of the bounce. Start the clip on a bar, or set its time to `(music time * bpm / 60 mod 8) / 8 * seconds`.
- **Reaching for pens and glasses.** Not clips: see `src/chars/armIK.js`. It is tested by `/tools/animation/arm_test.html` (`grid(id, stance)` in the console gives the joint ranges).
- **Crossfades.** 0.2 to 0.35 s works between standing clips and between seated clips. Do not blend standing with seated clips; use sit_down or stand_up.

## Rebuilding
Sources: Microsoft Rocketbox motion capture (MIT) in `assets-src/mocap`. Set `ANIM_WORK` to any scratch folder (default `tools/animation/work`), then from the project root:
```
source tools/blender-env.sh; export ANIM_WORK=/path/to/scratch
blender_run tools/animation/extract_mocap.py -- $ANIM_WORK/moc
blender_run tools/animation/make_ref_rig.py -- $ANIM_WORK
python3 tools/animation/build_mocap.py && python3 tools/animation/build_authored.py && python3 tools/animation/build_story.py && python3 tools/animation/build_react.py && python3 tools/animation/qa.py
blender_run tools/animation/export.py -- $ANIM_WORK
node tools/animation/pack.mjs $ANIM_WORK/anims_raw.glb public/models/anims.glb && python3 tools/animation/write_docs.py
```
`tools/animation/sheet.sh out.png "clip:frames:views:zoom"` renders contact sheets. In the browser: `/tools/animation/test.html?clip=walk_cool` (add `&grid=8&view=qs` for a still sheet).
