"""Single source for all phenotype parameters. Writes spec.json."""
import json, os
def both(d):
    out = {}
    for k, v in d.items():
        if k.startswith("*"): out["l-" + k[1:]] = v; out["r-" + k[1:]] = v
        else: out[k] = v
    return out
def P(g, age, mus, wei, hei, prop, race, cup=.45, firm=.7):
    a, c, f = race
    return dict(gender=g, age=age, muscle=mus, weight=wei, height=hei, proportions=prop, cupsize=cup, firmness=firm,
                race=dict(asian=a, caucasian=c, african=f))
C = {}
def ch(id, name, sex, ph, targets, brow, skin, skin_base, **kw):
    C[id] = dict(name=name, sex=sex, phenotype=ph, targets=both(targets), brow=brow, skin=skin, skin_base=skin_base, **kw)

# skin = target sRGB of the cheek (albedo, so darker than it looks on screen)
ch("player", "Player", "m", P(1, .50, .66, .42, .60, .95, (.10, .78, .12)),
   {"chin-width-incr": .18, "chin-bones-incr": .55, "chin-prominent-incr": .25, "chin-height-incr": .12, "head-square": .18, "head-fat-decr": .40,
    "*cheek-bones-incr": .45, "*cheek-volume-decr": .35, "nose-scale-horiz-decr": .22, "nose-width1-decr": .2, "nose-greek-incr": .12, "nose-point-width-decr": .22,
    "*eye-scale-incr": .30, "*eye-corner2-up": .20, "eyebrows-trans-down": .12, "eyebrows-angle-up": .2, "mouth-scale-horiz-incr": .10, "mouth-upperlip-volume-decr": .22, "mouth-lowerlip-volume-decr": .05,
    "neck-scale-horiz-incr": .10, "*ear-wing-decr": .3, "eyebrows-trans-forward": .2, "*eye-height2-decr": .08}, "mindfront_eyebrows_14", [172, 119, 87], "young_caucasian_male2", hair="short04", stubble=.55, moles=3)
ch("arjun", "Arjun", "m", P(1, .52, .80, .46, .70, .92, (.05, .85, .10)),
   {"chin-width-incr": .40, "chin-bones-incr": .75, "chin-cleft-incr": .35, "chin-prominent-incr": .35, "head-rectangular": .35, "*cheek-bones-incr": .55, "*cheek-inner-decr": .35,
    "nose-hump-incr": .38, "nose-scale-vert-incr": .15, "*eye-height2-decr": .22, "eyebrows-trans-down": .55, "eyebrows-trans-forward": .35, "*eye-corner2-up": .28, "mouth-scale-horiz-incr": .22,
    "mouth-upperlip-volume-decr": .15, "neck-scale-horiz-incr": .25, "forehead-scale-vert-incr": .12}, "mindfront_eyebrows_12", [150, 100, 71], "young_asian_male", hair="short02", stubble=.75, moles=4)
ch("kabir", "Kabir", "m", P(1, .50, .46, .70, .46, .72, (.12, .70, .18)),
   {"head-round": .45, "head-fat-incr": .30, "*cheek-volume-incr": .40, "chin-height-decr": .15, "nose-volume-incr": .22, "nose-point-width-incr": .25, "*eye-scale-incr": .25, "eyebrows-trans-up": .25,
    "mouth-angles-up": .30, "mouth-scale-horiz-incr": .20, "mouth-lowerlip-volume-incr": .20, "*ear-wing-incr": .25, "eyebrows-angle-up": .35, "chin-width-incr": .15, "mouth-upperlip-volume-decr": .15}, "mindfront_eyebrows_08", [160, 109, 79], "young_caucasian_male", hair="short01", stubble=.25, moles=6)
ch("zoya", "Zoya", "f", P(0, .50, .48, .40, .55, .92, (.12, .80, .08)),
   {"head-oval": .35, "chin-triangle": .25, "chin-width-decr": .20, "*cheek-bones-incr": .40, "*eye-scale-incr": .42, "*eye-corner2-up": .45, "nose-scale-horiz-decr": .25, "nose-width3-decr": .15, "nose-greek-incr": .10,
    "mouth-upperlip-volume-incr": .30, "mouth-lowerlip-volume-incr": .30, "mouth-cupidsbow-incr": .30, "neck-scale-vert-incr": .15}, "mindfront_eyebrows_04", [181, 131, 101], "young_caucasian_female2", hair="long01", moles=2)
ch("ishaan", "Ishaan", "m", P(1, .50, .30, .28, .52, .70, (.22, .60, .18)),
   {"head-oval": .40, "head-scale-horiz-decr": .22, "chin-width-decr": .25, "chin-triangle": .20, "*cheek-volume-decr": .35, "nose-scale-vert-incr": .30, "nose-hump-incr": .20, "*eye-scale-incr": .15, "mouth-scale-horiz-decr": .10,
    "*ear-wing-incr": .45, "*ear-scale-incr": .2, "forehead-scale-vert-incr": .25, "neck-scale-horiz-decr": .2, "mouth-upperlip-volume-decr": .1}, "mindfront_eyebrows_10", [138, 91, 65], "young_asian_male", hair="short02", stubble=.12, moles=5)
ch("rhea", "Rhea", "f", P(0, .50, .50, .42, .62, .95, (.10, .80, .10)),
   {"head-oval": .45, "*cheek-bones-incr": .28, "*cheek-volume-incr": .12, "chin-triangle": .18, "chin-width-decr": .22, "chin-bones-decr": .15, "*eye-scale-incr": .55, "*eye-corner2-up": .22, "*eye-height2-incr": .08, "eyebrows-trans-up": .04,
    "nose-scale-horiz-decr": .30, "nose-point-width-decr": .20, "nose-volume-decr": .20, "nose-point-up": .14, "mouth-upperlip-volume-incr": .24, "mouth-lowerlip-volume-incr": .32, "mouth-cupidsbow-incr": .30, "mouth-angles-up": .18, "neck-scale-vert-incr": .15}, "mindfront_eyebrows_04", [172, 122, 90], "young_caucasian_female2", hair="ponytail01", moles=1, pores=.7)
ch("ananya", "Ananya", "f", P(0, .50, .42, .55, .36, .80, (.18, .55, .27)),
   {"head-round": .35, "*cheek-volume-incr": .35, "chin-height-decr": .20, "*eye-scale-incr": .55, "eyebrows-trans-up": .20, "nose-scale-vert-decr": .20, "nose-volume-incr": .12, "nose-scale-depth-decr": .15,
    "mouth-lowerlip-volume-incr": .35, "mouth-angles-up": .30, "*mouth": 0}, "mindfront_eyebrows_03", [134, 87, 62], "young_caucasian_female", hair="braid01", moles=3)
ch("dev", "Dev", "m", P(1, .52, .72, .78, .66, .60, (.15, .45, .40)),
   {"head-square": .45, "head-fat-incr": .20, "chin-width-incr": .40, "nose-scale-horiz-incr": .30, "nose-volume-incr": .20, "*cheek-volume-incr": .20, "eyebrows-trans-down": .25, "mouth-lowerlip-volume-incr": .20, "mouth-scale-horiz-incr": .25,
    "neck-scale-horiz-incr": .40, "*eye-height2-decr": .15}, "mindfront_eyebrows_06", [111, 72, 51], "young_caucasian_male", hair="short01", stubble=.60, moles=3)
ch("meher", "Meher", "f", P(0, .50, .50, .47, .66, .90, (.05, .90, .05)),
   {"head-rectangular": .25, "chin-width-incr": .10, "*cheek-bones-incr": .30, "nose-greek-incr": .30, "nose-hump-incr": .18, "nose-scale-vert-incr": .12, "nose-point-width-decr": .2, "*eye-scale-incr": .35, "*eye-corner2-up": .15,
    "eyebrows-trans-down": .15, "mouth-scale-horiz-incr": .15, "mouth-lowerlip-volume-incr": .22, "mouth-upperlip-volume-incr": .12}, "mindfront_eyebrows_11", [187, 138, 109], "young_asian_female", hair="toigo_blunt_bob", moles=6)
ch("vihaan", "Vihaan", "m", P(1, .50, .50, .36, .82, .75, (.15, .75, .10)),
   {"head-rectangular": .40, "head-scale-vert-incr": .20, "chin-height-incr": .30, "chin-prognathism-incr": .15, "nose-scale-vert-incr": .20, "nose-curve-concave": .2, "*eye-corner2-down": .25, "*eye-scale-incr": .22, "mouth-scale-horiz-incr": .30,
    "mouth-upperlip-volume-decr": .2, "*cheek-inner-decr": .3, "*ear-lobe-incr": .3}, "mindfront_eyebrows_13", [177, 126, 95], "middleage_asian_male", hair="short04", stubble=.30, moles=6)
ch("tara", "Tara", "f", P(0, .50, .46, .40, .40, .85, (.55, .40, .05)),
   {"head-invertedtriangular": .30, "chin-triangle": .30, "chin-width-decr": .15, "*cheek-bones-incr": .35, "*eye-scale-incr": .38, "*eye-epicanthus-in": .2, "*eye-corner2-up": .30, "nose-scale-horiz-decr": .10, "nose-point-up": .25,
    "mouth-scale-horiz-decr": .10, "mouth-lowerlip-volume-incr": .30, "mouth-upperlip-volume-incr": .30}, "mindfront_eyebrows_02", [178, 130, 99], "young_asian_female", hair="bob01", moles=3)
ch("teacher", "Ms. Iyer", "f", P(0, .74, .48, .55, .52, .85, (.10, .68, .22)),
   {"head-oval": .30, "head-age-incr": .30, "*cheek-bones-incr": .40, "chin-prominent-incr": .10, "nose-greek-incr": .20, "nose-width3-incr": .10, "*eye-scale-incr": .30, "*eye-corner2-up": .15, "mouth-lowerlip-volume-incr": .20, "mouth-upperlip-volume-incr": .12,
    "neck-scale-vert-incr": .10}, "mindfront_eyebrows_01", [152, 102, 74], "middleage_asian_female", hair="rehmanpolanski_hair_bun_brown", moles=5, undereye=4)
# crowd students (18-year-old adults as well)
ch("harman", "Harman", "m", P(1, .50, .56, .62, .52, .78, (.05, .87, .08)),
   {"head-square": .15, "head-fat-incr": .10, "*cheek-volume-incr": .18, "chin-width-incr": .25, "nose-greek-incr": .20, "nose-hump-incr": .15, "nose-scale-vert-incr": .12, "*eye-scale-incr": .32, "eyebrows-trans-down": .10, "mouth-angles-up": .35, "mouth-scale-horiz-incr": .18},
   "mindfront_eyebrows_05", [160, 112, 80], "young_caucasian_male2", hair="short01", stubble=.35, moles=3)
ch("rohan", "Rohan", "m", P(1, .50, .76, .44, .535, .90, (.08, .62, .30)),
   {"head-rectangular": .22, "head-square": .18, "chin-width-incr": .35, "chin-bones-incr": .40, "*cheek-bones-incr": .50, "*cheek-inner-decr": .20, "nose-width3-incr": .20, "nose-scale-horiz-incr": .15, "*eye-scale-incr": .12, "*eye-corner2-up": .20, "eyebrows-trans-down": .25, "mouth-lowerlip-volume-incr": .25, "mouth-upperlip-volume-incr": .10, "neck-scale-horiz-incr": .25},
   "mindfront_eyebrows_07", [118, 77, 52], "young_asian_male", hair="short02", stubble=.45, moles=3)
ch("aarav", "Aarav", "m", P(1, .50, .34, .84, .49, .55, (.20, .70, .10)),
   {"head-round": .55, "head-fat-incr": .45, "*cheek-volume-incr": .55, "neck-double-incr": .25, "chin-height-decr": .18, "nose-point-width-incr": .30, "nose-volume-incr": .15, "nose-scale-vert-decr": .10, "*eye-scale-incr": .28, "eyebrows-trans-up": .20, "mouth-angles-up": .30, "mouth-lowerlip-volume-incr": .15},
   "mindfront_eyebrows_09", [152, 104, 73], "young_caucasian_male", hair="short04", stubble=.08, moles=4)
ch("naina", "Naina", "f", P(0, .50, .50, .42, .50, .92, (.05, .85, .10)),
   {"head-oval": .25, "head-rectangular": .12, "*cheek-bones-incr": .50, "chin-prominent-incr": .15, "nose-greek-incr": .28, "nose-hump-incr": .12, "nose-point-width-decr": .15, "*eye-scale-incr": .40, "*eye-corner2-up": .38, "mouth-scale-horiz-incr": .15, "mouth-lowerlip-volume-incr": .30, "mouth-upperlip-volume-incr": .22},
   "mindfront_eyebrows_05", [142, 94, 65], "young_caucasian_female", hair="long01", moles=3)
ch("ishita", "Ishita", "f", P(0, .50, .44, .50, .46, .82, (.38, .50, .12)),
   {"head-round": .22, "head-invertedtriangular": .20, "*cheek-volume-incr": .28, "chin-width-decr": .12, "nose-scale-horiz-incr": .10, "nose-point-up": .20, "nose-scale-vert-decr": .12, "*eye-scale-incr": .48, "*eye-corner2-up": .15, "eyebrows-trans-up": .15, "mouth-scale-horiz-decr": .10, "mouth-upperlip-volume-incr": .28, "mouth-lowerlip-volume-incr": .30, "mouth-angles-up": .25},
   "mindfront_eyebrows_03", [178, 130, 97], "young_asian_female", hair="bob01", moles=2)
ch("pihu", "Pihu", "f", P(0, .50, .42, .36, .42, .85, (.20, .48, .32)),
   {"head-oval": .30, "chin-triangle": .32, "*cheek-bones-incr": .35, "nose-volume-incr": .10, "nose-width3-incr": .15, "*eye-scale-incr": .52, "eyebrows-trans-up": .10, "mouth-scale-horiz-incr": .22, "mouth-lowerlip-volume-incr": .38, "mouth-upperlip-volume-incr": .30, "mouth-angles-up": .20, "neck-scale-vert-incr": .10},
   "mindfront_eyebrows_02", [116, 76, 52], "young_caucasian_female", hair="braid01", moles=2)
# Rhea's father, Mr. Kapoor, 48: her eye shape, everything else heavier
ch("papa", "Mr. Kapoor", "m", P(1, .69, .52, .68, .50, .66, (.10, .80, .10)),
   {"head-square": .20, "head-fat-incr": .24, "head-age-incr": .30, "chin-width-incr": .22, "chin-prominent-incr": .12, "neck-double-incr": .30, "*cheek-volume-incr": .12, "*cheek-bones-incr": .20, "nose-greek-incr": .18, "nose-hump-incr": .14, "nose-volume-incr": .18, "nose-point-width-incr": .12,
    "*eye-scale-incr": .42, "*eye-corner2-up": .20, "*eye-height2-incr": .04, "*eye-bag-incr": .35, "eyebrows-trans-forward": .15, "eyebrows-trans-down": .08, "mouth-laugh-lines-in": .35, "mouth-scale-horiz-incr": .15, "mouth-angles-up": .12, "mouth-upperlip-volume-decr": .10, "neck-scale-horiz-incr": .20},
   "mindfront_eyebrows_06", [146, 99, 69], "middleage_caucasian_male", hair="short01", stubble=.30, moles=4, undereye=4.5, age=48, brow_color=[62, 55, 50], brow_density=.9)
for c in C.values(): c["targets"].pop("l-mouth", None); c["targets"].pop("r-mouth", None)
OUTFIT = dict(player="blazer,shirt,sweater", arjun="blazer", kabir="sweater", zoya="blazer", ishaan="sweater", rhea="shirt", ananya="sweater", dev="shirt", meher="blazer", vihaan="blazer", tara="sweater", teacher="teacher", harman="blazer", rohan="shirt", aarav="sweater", naina="sweater", ishita="blazer", pihu="shirt", papa="papa")
TIER = dict(player=2, arjun=2, kabir=1, zoya=1, ishaan=1)   # 2: ~60k tris, 2K maps. 1: 2K face. 0: 1K
for k in C: C[k]["outfits"] = OUTFIT[k].split(","); C[k]["tier"] = TIER.get(k, 0)
# body-only targets (never move a head vertex, so hair stays valid): narrower shoulders and slimmer upper arms
def slim(a, b, c): return {"torso/measure-shoulder-dist-decr": a, "torso/torso-vshape-decr": b, **{f"arms/{x}-upperarm-{k}": c for x in "lr" for k in ("shoulder-muscle-decr", "scale-horiz-decr")}}
BODY = dict(player=slim(1, .45, .45), arjun=slim(.8, .30, .35), kabir=slim(.8, .3, .4), ishaan=slim(.8, .2, .3), dev=slim(.8, .35, .5), vihaan=slim(.8, .3, .35), zoya=slim(.7, .1, .2), rhea=slim(.7, .1, .25), meher=slim(.9, .15, .25), tara=slim(.4, 0, .1), ananya=slim(.4, 0, .15), teacher=slim(.6, .1, .2), papa=slim(.5, .1, .3))
for k in C: C[k]["body"] = BODY.get(k, slim(.8, .3, .4) if C[k]["sex"] == "m" else slim(.6, .1, .2))
for k in ("rhea", "ananya", "tara", "teacher", "naina", "ishita", "pihu"): C[k]["lashes"] = "eyelashes01"
LID = dict(teacher=.17, zoya=.10, rhea=.08, ananya=.08, meher=.10, tara=.05, papa=.12)
for k in C: C[k]["lid"] = LID.get(k, .05)
ROOT = os.path.dirname(os.path.abspath(__file__))
# final pass: warm medium-brown complexions (sRGB targets), only a faint scalp tint
SKIN = dict(player=[147, 99, 67], arjun=[136, 90, 61], kabir=[141, 94, 64], zoya=[168, 119, 87], ishaan=[126, 82, 56], rhea=[170, 120, 88], ananya=[128, 83, 57], dev=[106, 69, 47], meher=[174, 126, 94], vihaan=[153, 105, 73], tara=[165, 117, 84], teacher=[144, 96, 67], harman=[160, 112, 80], rohan=[118, 77, 52], aarav=[152, 104, 73], naina=[142, 94, 65], ishita=[178, 130, 97], pihu=[116, 76, 52], papa=[146, 99, 69])
# standing height in metres (crown, with shoes). The head block keeps its size and only moves; everything below the neck is scaled to fit (lib.fit_body)
STATURE = dict(player=1.81, arjun=1.80, kabir=1.83, vihaan=1.76, dev=1.75, ishaan=1.73, zoya=1.67, tara=1.66, meher=1.63, rhea=1.64, ananya=1.60, teacher=1.64, harman=1.78, rohan=1.80, aarav=1.72, naina=1.65, ishita=1.61, pihu=1.58, papa=1.75)
SHOULDER = dict(player=.368, arjun=.368, kabir=.370, vihaan=.362, dev=.360, ishaan=.358, zoya=.330, tara=.328, meher=.326, rhea=.327, ananya=.322, teacher=.332, harman=.368, rohan=.372, aarav=.364, naina=.328, ishita=.324, pihu=.320, papa=.372)   # upperarm_l to upperarm_r
SOLE = dict(player=.027, arjun=.029, kabir=.024, zoya=.019, ishaan=.025, rhea=.021, ananya=.018, dev=.029, meher=.022, vihaan=.031, tara=.017, teacher=.007, harman=.027, rohan=.027, aarav=.025, naina=.019, ishita=.019, pihu=.018, papa=.008)   # sole below the bare foot before scaling
HEADSCALE = dict(vihaan=.85, ananya=1.09, tara=1.07)   # scales the finished person as a whole after fitting the body for it, so hair and face keep their fit
SLEEVE = dict(player=.76, arjun=.78, kabir=.78, vihaan=.80, dev=.82, ishaan=.82, papa=.95)
for k in C: C[k].update(skin=SKIN[k], scalp=.12, stature=STATURE[k], shoulder=SHOULDER[k], sole=SOLE[k], headscale=HEADSCALE.get(k, 1), sleeve=SLEEVE.get(k, .87))
# modest, neutral uniform fit for all girls and the teacher (body only, the head never moves)
for k in C:
    if C[k]["sex"] == "f":
        C[k]["phenotype"]["cupsize"] = .08; C[k]["phenotype"]["firmness"] = .6
        C[k]["body"].update({"hip/hip-scale-horiz-decr": .45, "buttocks/buttocks-volume-decr": .60, "torso/measure-hips-circ-decr": .35, "torso/measure-waist-circ-incr": .30, "torso/measure-bust-circ-decr": .35})
SPEAK = "player vihaan arjun kabir zoya rhea ishaan dev harman meher teacher papa".split(); FACE2K = "player rhea arjun zoya kabir papa".split(); CROWD = "harman rohan aarav naina ishita pihu".split(); BLUSH = "rhea zoya meher player".split()
for k in C: C[k].update(tier=2 if k == "player" else 0, speak=k in SPEAK, face2k=k in FACE2K, crowd=k in CROWD, blush=k in BLUSH, lashes="eyelashes01")
C["papa"]["body"]["stomach/stomach-pregnant-incr"] = .28
json.dump(dict(note="Generated by make_spec.py. Heads in assets-src/build/heads are built from this and must not change shape.", characters=C), open(ROOT + "/spec.json", "w"), indent=1)
