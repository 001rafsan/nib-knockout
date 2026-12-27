# Pens module (`src/pens`)

| File | Role |
|---|---|
| `data.js` | `PENS` catalogue, collider layout, inertia. Pure data |
| `physics.js` | Rapier world, rules, events, AI. No DOM, no three.js, runs in node |
| `models.js`, `shapes.js`, `materials.js` | Procedural pens: turned profiles with bevels, swept clips, canvas prints |
| `box.js` | `createPenBox()` |
| `aimGuide.js` | In-world aim guide |
| `index.js` | Public API (`PenFight`, `createPen`, `createPenBox`, `PENS`, `PEN_BY_ID`, `initPhysics`, `TUNE`, `INPUT`) |

Bench: `/tools/pens/test.html?view=fight|line|macro|end|tail|box|boxtop|boxzoom|boxshut&pen=<id>&env=school_hall_2k|studio`. Tests: `node tools/pens/test.mjs [energy tunnel rounds rules opening plan ai balance]`, on at most 3 worker processes (`N` = rounds per pairing in `balance`, default 8; `SEED`; `NOSLICE=1` is a control run that must make `tunnel` fail). Balance: `node tools/pens/tune.mjs [iterations] [rounds]`.

## PENS
`{id, sound:'plastic'|'metal', name, tagline, blurb, color, unlockLevel, massKg, length, radius, friction, restitution, maxSpeed, weight, power, control, grip, com, segs, clip}`. `weight/power/control/grip` are 0..1 for stat bars. Order = box slot order.
`createPen(id, {low:false})` returns a group along +X (tip or cap end at +X, clip on +Y), origin at the centre of mass. Copies share geometry and materials: do not dispose or mutate them; clone a material first if you must tint one.
A pen is 4 to 12 draw calls and 18k to 33k triangles; `low: true` cuts that to about 2k to 6k for pens in bulk or far away (it looks the same beyond half a metre).
Pens rely on `scene.environment`; without one the metals are black.

## PenFight
```js
const f = await PenFight.create({ parent, center:{x,y,z}, halfX:.65, halfZ:.275, playerPen, rivalPen, skill, seed,
                                  floorY:0, obstacles:[{pos:{x,y,z}, half:{x,y,z}}], guide:true })
```
`center`, `obstacles` are in the space of `parent`. Obstacles are optional static boxes (chairs, desk legs) for fallen pens to bounce off.

- Turns are **not automatic**: call `f.setTurn(who)` for every flick. `f.nextTurn` and the `settle` payload tell you who is next. Calling it twice with the same name is harmless.
- `aimStart(ray)` true if the press is within 45 mm of the player's pen on the player's turn. The nearest point on the barrel is the strike point. `aimMove`, `aimRelease() -> bool` (false = pull too small, nothing happened), `aimCancel`. `pick(ray) -> {strike, dist, point}` for hover hints.
- `rivalPlan()` runs at once (search stops at `AI.budgetMs` = 28 ms, about 35 ms in all, so it looks at fewer shots). `await rivalPlanAsync({ms:4})` spreads the full search over frames (0.15 to 0.35 s in total): prefer this one. Resolves `null` if the fight was disposed or re-made meanwhile.
- Plan: `{who, strike, power, angle, dir:Vector3, point:Vector3 (world strike point), score, expected:'knockout'|'push'|'position'}`. `showPlan(plan, k)` draws the guide for the rival, `showPlan(null)` hides it. `rivalFlick(plan)`.
- `timeScale` (1) multiplies physics time. Use either this or a scaled `dt`, not both. `update(dt)` interpolates between 240 Hz steps, so 0.05 stays smooth.
- `isCritical()` true just before a fast contact, 0.12 s after a heavy one, and while a pen is about to go over.
- `getCinematicFocus(out?)` a world `Vector3` with `.kind` (`hit edge approach moving fall rest`) and `.who`.
- `reset({playerPen, rivalPen, skill})` new round; listeners stay. `playerObj`/`rivalObj` are replaced if a pen changes. `dispose()`.
- `state` idle, aiming, moving, over. `turn`, `nextTurn`, `winner`. No simulation cost while idle. Keep calling `update` after `over` so that the fallen pen rattles out.

### Events (`on` returns an unsubscribe function; points are world Vector3)
| Event | Payload | Fires |
|---|---|---|
| `turn` | `who` | once per `setTurn` change |
| `aim` | `power, angle, strike, dir, point` | every `aimMove` |
| `flick` | `who, power, strike, dir` | once per flick |
| `hit` | `strength` 0..1, `speed` m/s given to the struck pen, `impulse` N s, `point, first` | per separate pen to pen contact |
| `bounce` | `who, surface:'desk'|'floor'|'furniture', speed, impulse, point` | hard landings |
| `edge` | `who, margin, point` | at most once per pen per flick, centre of mass within 22 mm of the rim |
| `fall` | `who, point` | once per pen per round, 10 mm below the desk top |
| `settle` | `who, next` | once per flick, `next` null if the round is over |
| `round` | `winner, both, by` | once per round, right after `settle` |

Use `hit.strength` for volume and shake. Real impulses are tiny (0.001 to 0.02 N s). Use `PEN_BY_ID[id].sound` to pick metal or plastic sounds.

## createPenBox
`{group, slots, lid, size, open(t), setPens(ids), slotOf(id), cells, pens}`. Origin under the base, front towards +Z, about 0.231 x 0.026 x 0.115 m closed. `slots[i]` belongs to `PENS[i]`; the pen is `slots[i].children[0]`. Every cradle is cut from the measured bounds of its own pen, so `setPens` fills each pen's own cradle and leaves the others empty. Close the lid only when the pens are down.

## Tuning
`TUNE` in `physics.js`: friction, restitution, `rollingDecel`, `spinDrag`, `startZ` (starting gap), `strikeReach`, settle limits, `edgeMargin`, `fallDepth`. `INPUT` in `index.js`: pick radius, dead zone, pull length for full power (0.115 m + 0.055 x control), `sway` (tremble of low-control pens at high power; the guide shows it, the shot follows the guide). `AI` in `physics.js`: number of candidates, refinement, error sizes by skill, `heatFrom`/`heatSpan` (from the third flick on the AI takes more risks, so rallies end).

**Round length.** `TUNE.ramp` = launch speed by flick number in a round (0.60, 0.80, 1.05, then 1.15), for both players: opening flicks shove, later ones can knock out. This is a hidden rule; the aim guide and the AI use the same value, so the predicted path stays true. `startZ` (starting gap) and `startX` (sideways offset) also keep the first flick from ending a round. To lengthen rounds lower the later ramp values, to allow opening knockouts raise the first.

**Aim guide.** Ink blue below 40% power, amber to about 60%, correction red near full. The solid arrow ends where the pens would meet, the dots show where your own pen goes next, and the broken ring marks the contact point. Colours are in `heat()` in `aimGuide.js`; they are deep on purpose because AgX washes out light ones.
A flick carries the same finger energy wherever it lands, so an off-centre strike trades distance for spin. The simulation runs in centimetres and grams; the API is metres and kilograms.
`maxSpeed` is the balancing knob: heavy pens launch slowly and have slick bodies, light pens are fast and easier to overshoot with.
