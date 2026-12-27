# Environment (corridor + Grade 12-A)

Runtime: `src/world/index.js` (`loadWorld`), `board.js` (lesson slides), `reflection.js` (floor mirror), `lightmaps.json` (range per atlas).
Assets: `public/models/school.glb`, `public/textures/env/lm_{A..E}.webp`, `public/textures/env/exterior.webp`, `public/hdri/env_{classroom,corridor,door}.hdr`.

## Use
```js
const world = await loadWorld(renderer, { onProgress, reflections: true });
scene.add(world.group);            // add before the first setZone: scene.environment is set from the group's root scene
world.setZone('corridor');         // or 'classroom': switches scene.environment (light on characters)
world.setMood('arena', 1.2);       // 'day' | 'arena' | 'dream', seconds
world.door(0..1);  world.drawBoard('physics' | 'physics2' | 'penfight' | 'off');
world.update(dt, camera);          // every frame: moods, dust, culling
world.getSeat(c, r, 'a'|'b')       // { position (floor level), rotationY: PI, seatY: .45, node }
world.desk(c, r)                   // { position (floor level), topY: .75, halfX, halfZ, node }
```
Extras: `world.spot` (arena lamp), `world.env`, `world.colliders` (`{type:'box',name,min,max}`), `world.setReflections(false)` for slow machines.
Renderer: `shadowMap.type = PCFShadowMap`, AgX (or ACES), exposure 1. Desk, chair and door nodes are groups whose origin is the contract position, so they can be moved or rotated directly.

## Lighting
- Lightmaps hold sky + LED light (direct and bounced) plus the *bounce only* of the sun. The direct sun is a runtime DirectionalLight, so characters receive and cast correct sun shadows with nothing counted twice.
- Lightmap = irradiance, stored as sRGB(E / range); `lightMapIntensity = range`, `lightMap.channel = 1`.
- Lightmapped materials take no diffuse image-based light. Their specular IBL is attenuated by the local lightmap brightness.
- Desks and chairs keep their baked light and the baked contact shadow on the floor if they are moved.
- The sun shadow map is fitted per zone (4096 x 2048 at high quality) and redrawn every second frame; `setZone` moves it. `shadow_proxy` merges every fixed caster into one draw call. `sun_blockers` is an invisible shadow-only roof.
- Sun direction, colour and strength in `src/world/index.js` must match `tools/environment/lights.py`.

## Rebuild
From the project root (Blender 5.2, isolated profile):
```
python3 tools/environment/textures.py                         # procedural and recoloured textures
node tools/shot.mjs "/tools/environment/art/art.html?p=art1" tools/environment/out/art1.png --w 2048 --h 2048   # also art2, decal
tools/environment/make.sh geo                                 # build.py + uv.py
SMP=224 tools/environment/make.sh bake probe glb              # lightmaps, probes, school.glb
```
`ATL="A B"` limits the bake to some atlases. A = classroom shell, B = classroom furniture, props and door, C = corridor shell, D = corridor furniture and props, E = desks and chairs. `exterior.py` followed by `probe_post.py` renders the view outside.

Test page: `/tools/environment/test.html?cam=1..15&mood=&board=&door=&dummy=x,z&refl=0`, or a free camera with `?p=x,y,z&l=x,y,z&f=fov`.

## Sources
Poly Haven, CC0: oak_veneer_04, rough_linen, leafy_grass. Everything else (geometry, terrazzo, ceiling, signs, posters, Bangladesh map, crest) is made by the scripts in `tools/environment`.

## Quality and performance
`world.setQuality('high'|'medium'|'low')` sets shadow map size (4096x2048, 3072x1536, 2048x1024), how often shadows are redrawn (every 2nd, 3rd, 4th frame), mirror resolution (corridor .5 / classroom .34, then .34 / .25, then off), anisotropy, arena lamp shadow and half of the dust and shafts. `setReflections(on)` still works; low quality keeps the mirror off either way.
Desks and chairs are drawn as instances. Their named groups are still in `world.nodes`: change position, rotation or `visible` and the instance follows on the next `world.update`. The mirror is skipped when no floor is on screen, runs every second frame, and refreshes at once after a camera cut.

## Terrace (Rhea's rooftop party)
```js
import { loadTerrace } from './world/terrace.js';   // or from './world/index.js'
const terrace = await loadTerrace(renderer, { onProgress });   // call it early, during the scene before
world.setZone('terrace');      // adds terrace.group to world.group if needed, hides the school, swaps environment and lights
world.setZone('classroom');    // and back
```
`terrace`: `{ group, nodes, env, spots, colliders, desk() -> {position, topY, halfX, halfZ, node}, getSeat('a'|'b'), update(dt) }`. All positions are world coordinates (the set stands at x = +60). `world.update` already drives it, so `terrace.update` does nothing while a world is in use. `setMood('day'|'arena'|'dream')` works here too.
Spots: `entrance, rhea, player, friends_1..6, dance_a, dance_b, food`. The dance floor is .03 m high and its spots include that. Seat a is on +Z (faces the skyline and the sign), seat b on -Z. The sign is at (60, 1.8, -5.3).
Lights: the school sun becomes the moon and the arena lamp becomes the warm key, so the number of lights never changes. `world.levels` holds `{gi, env, moon, key}` for the terrace.
Rebuild: `tools/environment/terrace.sh tex geo; KSUN=1.5 KSKY=.8 SMP=192 tools/environment/terrace.sh bake enc probe glb` (`terrace.py`, `terrace_tex.py`, `terrace_bake.py`, `art/terrace.html`). Test page: `&terrace&people`.
