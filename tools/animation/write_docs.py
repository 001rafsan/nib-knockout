"""meta.json -> public/models/anims.json + docs/animation.md. python3 tools/animation/write_docs.py"""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); W = os.environ.get('ANIM_WORK', H + '/work'); R = os.path.dirname(os.path.dirname(H)); M = json.load(open(W + '/meta.json')); size = os.path.getsize(R + '/public/models/anims.glb') / 1e6
N = {
 'walk_cool': 'relaxed swagger, two steps', 'walk_neutral': 'plain walk, two steps', 'walk_f': 'female walk, two steps', 'walk_stop': 'extra: last steps into a stand; moves forward 1.49 m, see below',
 'idle_stand': 'calm breathing', 'idle_stand_b': 'weight shift', 'idle_stand_f': 'female idle', 'look_around': 'looks left and right', 'touch_hair': 'left hand through hair',
 'sit_idle': 'hands on thighs', 'sit_idle_b': 'hands on thighs, small shifts', 'sit_idle_f': 'female, hands on thighs', 'sit_look': 'looks around the room', 'sit_hair': 'touches hair', 'sit_hair_f': 'female, touches hair', 'sit_think': 'hand at chin', 'sit_shrug': 'shoulders up, palms open',
 'sit_desk': 'forearms on the desk, hands together', 'sit_desk_f': 'female, forearms on the desk', 'sit_desk_think': 'elbow on desk, hand at chin', 'sit_desk_think_f': 'extra: female version, hand partly covers the face', 'sit_desk_yawn': 'yawns behind the hand', 'sit_desk_look': 'extra: looks around with forearms on the desk',
 'sit_down': 'starts standing in front of the seat', 'stand_up': 'ends standing in front of the seat',
 'cheer_a': 'fist pumps, then claps in front of the face', 'cheer_b': 'both arms up, starts and ends standing', 'cheer_c': 'small right fist pump, starts and ends standing', 'cheer_f': 'female, claps and opens her arms', 'cheer_f_b': 'female, hand at mouth, then arm up; starts and ends standing', 'cheer_wild': 'extra: long wild cheer, steps about 0.36 m around the origin, needs space', 'clap': 'applause', 'clap_f': 'female applause',
 'talk': 'neutral gestures', 'talk_excited': 'big gestures', 'talk_cool': 'laid-back gestures', 'talk_f': 'female, neutral', 'talk_f_excited': 'female, excited', 'present_f': 'female, presents to her side', 'laugh': 'loud laugh', 'laugh_f': 'quiet laugh', 'shrug': 'shoulders up, palms open', 'nod': 'nods yes', 'shake_head': 'shakes head no', 'sad': 'downcast', 'wave': 'right-hand wave',
 'sit_ready': 'waiting to play: forearms on the desk edge, eyes on the pens, fingers tap', 'sit_ready_f': 'female version', 'sit_watch': 'follows the pen, leans in, holds breath; ends leaning in', 'sit_flinch': 'recoil when hit; ends in sit_ready', 'sit_relief': 'breathes out, right hand to the chest; ends in sit_ready', 'sit_tense': 'elbows on the desk, clasped hands under the mouth, right leg bounces',
 'sit_win': 'tight fist pull, then sits back and points at the rival', 'sit_win_f': 'three small claps under the chin, hands stay together', 'sit_win_cool': 'sits back, open arms', 'sit_lose': 'head drops back, then forehead into the right hand', 'sit_lose_f': 'fingertips to the mouth, laughs it off, shakes head', 'sit_lose_desk': 'forehead onto folded arms, then looks up',
 'win_rise': 'gets up from the seat, two double fist pumps, turns to the class', 'win_stand': 'catches breath, laughs, hand through hair, nods to friends; left hand on the hip', 'lose_stand': 'hands on hips, looks down, shakes head, half smile', 'handshake_a': 'pair with handshake_b', 'handshake_b': 'pair with handshake_a', 'high_five_a': 'pair with high_five_b', 'high_five_b': 'pair with high_five_a',
 'tuck_hair_f': 'tucks hair behind her right ear, looks up again', 'shy_idle_f': 'hands folded low, looks down, one glance up', 'shy_glance_f': 'looks away to her left, then back up with a head tilt', 'lean_locker_f': 'leans back on a wall or locker, ankles close, looks to her left once', 'whisper': 'leans to a friend on his left, hand beside the mouth', 'nudge': 'two elbow jabs at a friend on his left', 'facepalm': 'right palm over the eyes, small head shake', 'rub_neck': 'right hand rubs the back of the neck', 'sit_rub_neck': 'seated version', 'sit_talk': 'lively hands at chest height', 'sit_laugh': 'laughs with hands on the thighs', 'sit_shy_f': 'rolls a pen between both hands, looks up once', 'lean_desk': 'standing, both hands on the desk edge', 'lean_desk_side': 'standing, left hand on the desk, right hand on the hip', 'phone_idle': 'reads and scrolls a phone in the right hand, looks up once', 'walk_f_b': 'confident walk, more hip, narrower steps', 'dance_boy': 'bhangra steps, arms up for 4 beats, wide for 4', 'dance_girl': 'softer side sway, hands take turns up', 'dance_shy': 'awkward two-step with small claps on beats 2, 4, 6 and 8',
 'adjust_glasses': 'right thumb and index at the right temple, small push up', 'pen_spin': 'right hand at chest height; pen from pen_spin_track.json', 'pen_flick': 'leaning over a 0.75 m desk, left hand supports', 'lean_watch': 'hands on knees, breathing', 'sit_turn_back': 'turns over the left shoulder and back'}
out, rows = {}, []
for n, m in M.items():
    d = dict(seconds=m['seconds'], loop=bool(m['loop']), source=m['src'] if m['kind'] != 'authored' else 'hand-authored on ' + m['src'], notes=N.get(n, '')); s = ''
    if m['kind'] == 'walk': d['speed'] = m['speed']; s = f"{m['speed']} m/s"
    if 'pelvis_seat_z' in m: d.update(seated=True, pelvisY=m['pelvis_seat_z'], seatY=.45); s = f"pelvis y {m['pelvis_seat_z']:.3f} m"
    if m['kind'] == 'desk': d.update(deskY=.75, deskEdgeZ=.25)
    if 'stand_offset' in m: d['standOffset'] = [round(m['stand_offset'][0], 3), 0, round(-m['stand_offset'][1], 3)]; s += f"; stands at z {-m['stand_offset'][1]:+.2f} m"
    if n == 'adjust_glasses': d.update(gripTime=round(m['grip_frames'][0] / 30, 3), nudgeTime=round(m['nudge_peak'] / 30, 3), releaseTime=round(m['grip_frames'][1] / 30, 3)); s = f"grip {d['gripTime']:.2f} s, nudge {d['nudgeTime']:.2f} s, release {d['releaseTime']:.2f} s"
    if n == 'pen_flick': t = m['contact_tip_blender']; d.update(contactTime=m['contact_seconds'], contactFrame=m['contact_frame'], contactTip=[t[0], t[2], round(-t[1], 3)], deskY=.75, deskEdgeZ=.25); s = f"contact {m['contact_seconds']:.3f} s (frame {m['contact_frame']})"
    if n == 'walk_stop': d['travel'] = 1.49; s = 'moves 1.49 m'
    if 'peak_seconds' in m: d['heldTime'] = m['peak_seconds']; s = (s + '; ' if s else '') + f"held {m['peak_seconds'][0]:.2f} to {m['peak_seconds'][1]:.2f} s"
    for a, b, t in (('touch_seconds', 'touchTime', 'touch'), ('hold_seconds', 'holdTime', 'hold'), ('contact_seconds', 'contactTimes', 'jabs' if n == 'nudge' else 'contact'), ('pull_seconds', 'pullTime', 'fist pull'), ('point_seconds', 'pointTime', 'point'), ('clap_seconds', 'clapTimes', 'claps'), ('open_seconds', 'openTime', 'arms open'), ('back_seconds', 'backTime', 'head back'), ('hand_seconds', 'handTime', 'hand on forehead'), ('cover_seconds', 'coverTime', 'covers mouth'), ('down_seconds', 'downTime', 'down'), ('up_seconds', 'upTime', 'up'), ('pump_seconds', 'pumpTimes', 'fists'), ('turn_seconds', 'turnTime', 'turns'), ('grip_seconds', 'gripTime', 'grip'), ('peak_seconds_react', 'peakTime', 'peak'), ('hair_seconds', 'hairTime', 'hair'), ('shake_seconds', 'shakeTime', 'shake'), ('smile_seconds', 'smileTime', 'smile'), ('hold_from', 'holdFrom', 'holds from')):
        if m.get('story') and a in m: d[b] = m[a]; v_ = m[a] if isinstance(m[a], list) else [m[a]]; v_ = v_[:1] if len(set(v_)) == 1 else v_; s = (s + '; ' if s else '') + t + ' ' + (', ' if t in ('jabs', 'claps', 'fists') else ' to ').join(f'{v:.2f}' for v in v_) + ' s'
    if 'look_back_seconds' in m: d['lookAwayTime'], d['lookBackTime'] = m['look_away_seconds'], m['look_back_seconds']; s = f"away 0.60 to 1.40 s, back at {m['look_back_seconds']:.2f} s"
    if 'wall_behind' in m: d['wallZ'] = -m['wall_behind']; s = f"wall at z {-m['wall_behind']:.2f} m"
    for a, b in (('chair_back', 'chairBack'), ('end_yaw', 'endYaw'), ('end_root', 'endRoot'), ('feet_end', 'feetEnd'), ('pair_distance', 'pairDistance'), ('meet_at', 'meetAt'), ('fixed', 'fixed')):
        if a in m: d[b] = m[a]
    if 'attach' in m: d['attach'] = m['attach']; s = (s + '; ' if s else '') + 'prop on hand_r, see `attach`'
    if 'bpm' in m: d['bpm'], d['beats'] = m['bpm'], m['beats']; s = f"{m['bpm']:.0f} bpm, {m['beats']} beats"
    if n.startswith('lean_desk'): d['deskEdgeZ'] = .345; s = 'desk edge 0.345 m ahead (root 0.62 m from the desk centre)'
    if n == 'pen_spin': d.update(penTrack='pen_spin_track.json', spinStart=round(m['spin'][0] / 30, 3), spinEnd=round(m['spin'][1] / 30, 3)); s = f"spin {d['spinStart']:.2f} to {d['spinEnd']:.2f} s"
    if n == 'sit_turn_back': d.update(heldTime=m['held_seconds']); s += f"; held {m['held_seconds'][0]:.2f} to {m['held_seconds'][1]:.2f} s (frames {m['held'][0]} to {m['held'][1]})"
    out[n] = d; rows.append(f"| {n} | {m['seconds']:.2f} | {'yes' if m['loop'] else 'no'} | {s or '-'} | {d['notes']} |")
json.dump(dict(fps=30, file='anims.glb', hipHeight=.9207, legLength=.8555, clips=out), open(R + '/public/models/anims.json', 'w'), indent=1)
tip = out['pen_flick']['contactTip']
open(R + '/docs/animation.md', 'w').write(f'''# Animations: `public/models/anims.glb`

{len(M)} clips, {size:.1f} MB, 30 fps, meshopt compressed (set `MeshoptDecoder` on the loader), no mesh. Armature: MPFB `game_engine`. Tracks: rotation on every bone except `Root`, translation on `pelvis` only, no scale. The same numbers are in `public/models/anims.json`. Coordinates here are runtime ones: Y up, character faces +Z, feet at y = 0.

| clip | seconds | loop? | speed or contact time | notes |
|---|---|---|---|---|
''' + '\n'.join(rows) + f'''

## Using the clips
- **Always go through `tools/animation/fitClip.js`.** The clips were made on a 1.73 m male body. The characters have other sizes, and the female skeletons have different rest axes (spine up to 17 degrees, toe bones up to 90), so raw clips twist their toes and leave hands floating over desks. `fitClip(clip, animsScene, characterScene, animsJson.clips[name])` returns a new clip fitted to one character: feet on the floor, seat on the 0.45 m chair, trunk leaned so hands reach the 0.75 m desk, face-touching hands at the face, the pen_flick hand at the contact point. Call it once per clip and character at load, while the character is still in its rest pose (15 to 70 ms each; fit only the clips a character uses). `tools/animation/test.html` shows how.
- **Walk speed.** Multiply by the hip-height ratio `k`: character `thigh_l` world height / 0.9207 (`hipHeight` in anims.json).
- **Seated clips.** The seat centre is the character origin and the seat top is 0.45 m, so put the character root at the seat (`z = desk.z + 0.52`, turned to face the desk). Desk clips expect a 0.75 m top with its near edge 0.25 m in front of the origin.
- **sit_down / stand_up.** The origin stays at the seat; `standOffset` is where the standing pose is. Place a standing character there before `sit_down`, and move the root there when you switch from `stand_up` to a standing clip.
- **walk_stop.** The only clip with root motion: the pelvis moves 1.49 m forward (times `k`). When it ends, move the character root forward by that much and switch to a standing clip.
- **pen_flick.** The fingertip meets the pen at {tip} m from the character root. Start the pen at `contactTime`.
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
''')
print(len(M), 'clips', round(size, 2), 'MB')
