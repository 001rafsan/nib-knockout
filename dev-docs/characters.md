# Characters: `public/models/characters/{id}.glb`

19 people, meshopt + WebP, about 45 MB together. Feet at y = 0, facing +Z, scale 1. Skeleton: MPFB `game_engine`, bone names unchanged. Bone rolls are aligned to the player's rig, so all clips of `anims.glb` fit everyone.

## Sizes (measured in the exported files, rest pose, crown to sole, no hair volume)
| id | height m | upperarm_l to upperarm_r | thigh_l y | pelvis y | outfit | hair, glasses | triangles | MB |
|---|---|---|---|---|---|---|---|---|
| player | 1.810 | 0.369 | 0.991 | 0.998 | blazer, shirt, sweater | glasses_aviator, glasses_clear, glasses_round, glasses_wayfarer, hair_buzz, hair_curtains, hair_messy_fringe, hair_side_part, hair_slick_back, hair_textured_crop | 225777 | 8.03 |
| arjun | 1.800 | 0.367 | 0.977 | 0.985 | blazer | hair_long_fringe | 32808 | 2.32 |
| kabir | 1.830 | 0.372 | 1.000 | 1.006 | sweater | hair_slick_undercut | 32549 | 2.46 |
| zoya | 1.670 | 0.330 | 0.876 | 0.889 | blazer | hair_long_layers | 35267 | 2.35 |
| ishaan | 1.730 | 0.357 | 0.925 | 0.931 | sweater | hair_curly_top | 32944 | 2.40 |
| rhea | 1.640 | 0.327 | 0.857 | 0.869 | shirt | hair_soft_waves | 39035 | 2.40 |
| ananya | 1.600 | 0.321 | 0.820 | 0.833 | sweater | hair_long_braid | 34165 | 2.22 |
| dev | 1.750 | 0.357 | 0.941 | 0.948 | shirt | glasses_rect, hair_neat_side_part | 33547 | 2.24 |
| meher | 1.630 | 0.326 | 0.856 | 0.869 | blazer | hair_wavy_lob | 35704 | 2.31 |
| vihaan | 1.760 | 0.362 | 0.973 | 0.979 | blazer | hair_textured_quiff | 32687 | 2.27 |
| tara | 1.660 | 0.326 | 0.867 | 0.880 | sweater | hair_half_up | 33240 | 2.20 |
| teacher | 1.639 | 0.332 | 0.854 | 0.869 | blazer over kurta | glasses_thin, hair_low_bun | 35829 | 2.24 |
| harman | 1.777 | 0.369 | 0.969 | 0.975 | blazer | hair_beard, hair_slick_back | 23769 | 1.81 |
| rohan | 1.799 | 0.373 | 0.986 | 0.992 | shirt | hair_short_waves | 23135 | 1.57 |
| aarav | 1.719 | 0.356 | 0.919 | 0.926 | sweater | glasses_round, hair_fluffy_fringe | 23505 | 1.61 |
| naina | 1.650 | 0.328 | 0.868 | 0.881 | sweater | hair_long_bangs | 26989 | 1.68 |
| ishita | 1.609 | 0.322 | 0.844 | 0.857 | blazer | hair_curls | 27455 | 1.64 |
| pihu | 1.580 | 0.320 | 0.817 | 0.830 | shirt | hair_two_braids | 31613 | 1.71 |
| papa | 1.753 | 0.371 | 0.943 | 0.959 | kurta, Nehru jacket | glasses_up, hair_moustache, hair_papa | 33605 | 2.55 |

Clips were made on a 1.73 m body: run each through `tools/animation/fitClip.js`, otherwise feet float or sink. Re-run it if these files change size.

## Nodes
All: `body, eyes, brows, lashes, teeth, tongue, shoes`, hair and glasses.
- **player** keeps separate parts: `outfit_trousers`; `outfit_blazer, _crest, _collar, _tie`; `outfit_shirt, _collar, _tie, _belt, _buckle`; `outfit_sweater, _crest, _collar, _tie`. Show one prefix plus `outfit_trousers`. All load visible, so hide the other outfits, hair styles and glasses at once.
- **Everyone else** has few meshes: the garment (`outfit_blazer`, `outfit_sweater` or `outfit_shirt`), its crest, `outfit_tie`, and `outfit_uniform` (shirt front, collar, cuffs and trousers). Shirt wearers also have `outfit_shirt_collar`, belt and buckle. Teacher: `outfit_blazer`, `outfit_kurta`, `outfit_uniform`. papa (Mr. Rahman): `outfit_kurta`, `outfit_jacket`, `outfit_jacket_buttons`, `outfit_trousers`, `hair_papa`, `hair_moustache`, `glasses_up`.
- **Taking the tie off:** hide everything with material `fabric_tie` (and `fabric_crest`). The shirt below is complete, with an open collar, placket and buttons. The player has one tie per outfit: `outfit_blazer_tie, outfit_shirt_tie, outfit_sweater_tie`.
- **Recolouring:** `fabric_blazer`, `fabric_sweater`, `fabric_shirt` and `fabric_shirt_collar` cover only that garment; shirt fronts and trousers under a blazer are `fabric_trousers` or `fabric_collar` and keep their colour.

Meshes with two materials (hair: `hair_card` + `hair_cap`; glasses; turban) load in three.js as a Group with the node name and children `name_1`, `name_2`: toggle the Group.

## Morph targets
Look names up in `morphTargetDictionary` per mesh and skip missing ones: `brows`, `lashes`, `teeth`, `tongue` `hair_beard` and `hair_moustache` carry only the shapes that move them.
- Everyone: `blink_l, blink_r, smile, mouth_open, mouth_o, mouth_wide, brow_up, brow_down, frown, squint`. Lips are fully closed at rest.
- Speaking characters (player, vihaan, arjun, kabir, zoya, rhea, ishaan, dev, harman, meher, teacher, papa): `v_pp` (m b p), `v_ff`, `v_th`, `v_dd` (t d n l), `v_ss`, `v_ch`, `v_aa`, `v_ee`, `v_oh`, `v_ou`. Made for 0 to 1; combine with `smile` up to about 0.4. Keep the sum of all `v_*` at or below 1, and do not add `mouth_open` on top.
- player: `face_square, face_round, face_long, face_sharp` (none = oval). They only move jaw, chin and cheeks below the temples. Use one at a time.

## Blush
`body` of rhea, zoya, meher and player has COLOR_0 (RGBA, alpha 1). Red is a soft mask of cheeks, nose tip and ears, 0 elsewhere. It is data, not colour: keep `material.vertexColors = false` and read it in the shader, otherwise the skin turns black.

## Materials
`skin, eyes, brows, lashes, teeth, tongue, fabric_blazer, fabric_trousers, fabric_collar, fabric_shirt_collar, fabric_tie, fabric_shirt, fabric_sweater, fabric_kurta, fabric_jacket, fabric_crest, leather_shoes, leather_flats, leather_belt, metal_brass, hair_card, hair_cap, frame_*, lens_*`.
- papa's hair materials end in `_salt{n}` (n = percent of white hairs). `hairMaterial.js` mixes the white in after the tint, so keep these names.
- Hair needs `tools/hair/hairMaterial.js` and its vertex colours (COLOR_0; alpha holds hairline and fades).
- `eyes` uses KHR_materials_specular 0.3 and roughness 0.11, so that sky reflections do not turn the dark brown irises grey. Raising `envMapIntensity` above 1 on it works against that.

## Budget
Aims: main characters 35k triangles and 2.6 MB, crowd 24k and 1.8 MB, player about 68k visible (all options are in the file). The girls' fuller hair (11k to 18k triangles) puts rhea, zoya, meher, the teacher, naina, ishita and pihu above the triangle aim; the table has the real numbers. The front of every face keeps full detail; skull, neck, hands and clothes are thinned. 2K skin colour for player, rhea, arjun, zoya, kabir, papa; 1K for the rest.

## Rebuilding
Safe while the game runs: `CHAR_OUT=assets-src/build/stage tools/characters/build_all.sh [ids...]`, `CHAR_OUT=assets-src/build/stage node tools/characters/check.mjs [ids...]`, look at it in the viewer with `&stage=1`, then `tools/characters/publish.sh [ids...]`. Without CHAR_OUT the build writes straight to the live folder. Heights, shoulder widths, skin colours and head scale are set at the end of `make_spec.py` (run it after a change). Skin and cloth textures are baked only if missing; force with `bake_skin.py id` or `bake_cloth.py name`. Files are checked first, then swapped in with a rename.
`assets-src/build/heads/{id}.blend` keeps the original head position that the hair is modelled on. The build moves head and hair down together (`Fit` in `lib.py`), then scales vihaan 0.85, ananya 1.09 and tara 1.07 as a whole.
Viewer: `/tools/characters/test.html?id=player&view=face|bust|body|back|side&outfit=sweater&hair=hair_curtains&glasses=glasses_round&clip=sit_desk&t=1&m=smile:0.5`.

## Known limits
- Seated in a blazer, the front hem can stand slightly off the lap. A desk mostly hides it.
- The teacher's kurta has no cloth simulation; avoid seating her in view. papa's kurta follows his thighs and is made for sitting; seen from straight in front and low, without a table, the space under it is visible.
- Arms fully raised: the blazer creases hard at the armpit.
- Shirt outfit (player, dev, rhea, rohan, pihu): a faint grey fold shadow beside the left collar tip.
- Sweater: small dark notches where the V-neck trim meets the shoulder, visible only close up.
- No wrinkle maps: strong expressions look smooth.
