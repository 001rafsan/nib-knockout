"""blender: build_char.py -- ids [save] [test outdir] : assembles a character and exports assets-src/build/glb/{id}.glb"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import bmesh
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
CL = ROOT + "/assets-src/build/cloth/"; GLB = ROOT + "/assets-src/build/glb"; HAIR = ROOT + "/assets-src/build/hair"
os.makedirs(GLB, exist_ok=True)
BASEV = np.array([[float(x) for x in l.split()[1:4]] for l in open(ROOT + "/assets-src/blender-profile/extensions/user_default/mpfb/data/3dobjs/base.obj") if l.startswith('v ')])
FU = DATA + "/targets/faceunits/"
MORPHS = {
    "blink_l": dict(eyeBlinkLeft=1.0), "blink_r": dict(eyeBlinkRight=1.0),
    "smile": dict(mouthSmileLeft=.66, mouthSmileRight=.66, cheekSquintLeft=.42, cheekSquintRight=.42, mouthDimpleLeft=.15, mouthDimpleRight=.15, mouthStretchLeft=.10, mouthStretchRight=.10),
    "mouth_open": dict(jawOpen=.75), "mouth_o": dict(mouthFunnel=.8, mouthPucker=.35, jawOpen=.22),
    "mouth_wide": dict(mouthStretchLeft=.75, mouthStretchRight=.75, mouthLowerDownLeft=.5, mouthLowerDownRight=.5, mouthUpperUpLeft=.35, mouthUpperUpRight=.35, jawOpen=.10),
    "brow_up": dict(browInnerUp=.85, browOuterUpLeft=.55, browOuterUpRight=.55), "brow_down": dict(browDownLeft=1.0, browDownRight=1.0),
    "frown": dict(mouthFrownLeft=.9, mouthFrownRight=.9, mouthShrugLower=.35, browInnerUp=.25), "squint": dict(eyeSquintLeft=.9, eyeSquintRight=.9, cheekSquintLeft=.4, cheekSquintRight=.4)}
VISEMES = {   # natural at 1.0, small enough to sit on top of a 0.4 smile
    "v_pp": dict(viseme_PP=.8, mouthPressLeft=.35, mouthPressRight=.35), "v_ff": dict(viseme_FF=1.0), "v_th": dict(viseme_TH=1.0, jawOpen=.10, mouthLowerDownLeft=.12, mouthLowerDownRight=.12),
    "v_dd": dict(viseme_DD=1.0, jawOpen=.07, mouthLowerDownLeft=.18, mouthLowerDownRight=.18, mouthUpperUpLeft=.08, mouthUpperUpRight=.08), "v_ss": dict(viseme_SS=1.0, mouthStretchLeft=.18, mouthStretchRight=.18, mouthLowerDownLeft=.28, mouthLowerDownRight=.28, mouthUpperUpLeft=.15, mouthUpperUpRight=.15),
    "v_ch": dict(viseme_CH=1.0, mouthFunnel=.25, jawOpen=.05), "v_aa": dict(viseme_aa=.80, mouthUpperUpLeft=.28, mouthUpperUpRight=.28), "v_ee": dict(viseme_E=.6, viseme_I=.55, mouthLowerDownLeft=.15, mouthLowerDownRight=.15), "v_oh": dict(viseme_O=1.0, jawOpen=.20, mouthFunnel=.30, mouthUpperUpLeft=.12, mouthUpperUpRight=.12), "v_ou": dict(viseme_U=1.0, mouthPucker=.35, jawOpen=.09, mouthFunnel=.12)}
FACES = {   # player's customiser, default is oval
    "face_square": {"chin/chin-bones-incr": .75, "chin/chin-width-incr": .85, "head/head-square": .60, "chin/chin-triangle": -.15}, "face_round": {"head/head-round": .75, "head/head-fat-incr": .45, "cheek/*-cheek-volume-incr": .55, "chin/chin-height-decr": .30, "chin/chin-bones-decr": .45},
    "face_long": {"chin/chin-height-incr": .60, "head/head-rectangular": .65, "cheek/*-cheek-volume-decr": .35}, "face_sharp": {"chin/chin-triangle": .80, "chin/chin-width-decr": .55, "cheek/*-cheek-volume-decr": .55, "cheek/*-cheek-inner-decr": .40, "chin/chin-prominent-incr": .30}}
_t = {}
def target(n):
    if n not in _t:
        import gzip
        d = np.zeros((len(BASEV), 3)); f = next((x for x in (FU + n + ".target", DATA + "/targets/visemes/" + n + ".target", ROOT + "/assets-src/blender-profile/extensions/user_default/mpfb/data/targets/" + n + ".target.gz") if os.path.exists(x)))
        for l in (gzip.open(f, "rt") if f.endswith("gz") else open(f)):
            p = l.split()
            if len(p) == 4 and p[0].isdigit(): d[int(p[0])] = (float(p[1]) * .1, -float(p[3]) * .1, float(p[2]) * .1)
        _t[n] = d
    return _t[n]

class Piece:
    def __init__(s, name, co, faces, uv, W=None, D=None, mat=None): s.name, s.co, s.faces, s.uv, s.W, s.D, s.mat = name, np.asarray(co, float), faces, uv, W, D or {}, mat
    def sub(s, name, keep, mat=None):
        """keep: bool per face"""
        fi = [i for i, k in enumerate(keep) if k]; used = sorted({v for i in fi for v in s.faces[i]}); m = {v: k for k, v in enumerate(used)}
        return Piece(name, s.co[used], [[m[v] for v in s.faces[i]] for i in fi], [s.uv[i] for i in fi], None if s.W is None else s.W[used], {k: d[used] for k, d in s.D.items()}, mat or s.mat)
    def fc(s): return np.array([s.co[f].mean(0) for f in s.faces])
    def fuv(s): return np.array([np.mean(u, 0) for u in s.uv])
    def comps(s):
        p = list(range(len(s.co)))
        def r(a):
            while p[a] != a: p[a] = p[p[a]]; a = p[a]
            return a
        for f in s.faces:
            for v in f[1:]: p[r(v)] = r(f[0])
        l = np.array([r(f[0]) for f in s.faces]); u, inv, c = np.unique(l, return_inverse=True, return_counts=True); o = np.argsort(-c); rk = np.empty_like(o); rk[o] = range(len(o)); return rk[inv], c[o]
    def islands(s):
        key, par = {}, list(range(len(s.faces)))
        def r(a):
            while par[a] != a: par[a] = par[par[a]]; a = par[a]
            return a
        for i, (f, uv) in enumerate(zip(s.faces, s.uv)):
            for v, t in zip(f, uv): j = key.setdefault((v, round(t[0], 4), round(t[1], 4)), i); par[r(i)] = r(j)
        return np.array([r(i) for i in range(len(par))])
    def bvh(s): return BVHTree.FromPolygons([Vector(c) for c in s.co], s.faces)
def join(name, ps, mat=None):
    co, F, U, W, o = [], [], [], [], 0
    for p in ps: co.append(p.co); F += [[v + o for v in f] for f in p.faces]; U += p.uv; W.append(p.W); o += len(p.co)
    return Piece(name, np.concatenate(co), F, U, np.concatenate(W), {}, mat or ps[0].mat)

class Ctx: pass
def ctx(id):
    c = Ctx(); clear(); c.id = id; c.s = SPEC[id]; c.b, c.rig = make_human(id, True); c.fit = make_human.fit; me = c.b.data
    c.V = np.array([v.co for v in me.vertices]); c.bones = [b.name for b in c.rig.data.bones]; bi = {n: i for i, n in enumerate(c.bones)}; gi = {g.index: bi[g.name] for g in c.b.vertex_groups if g.name in bi}
    c.W = np.zeros((len(c.V), len(c.bones)))
    for v in me.vertices:
        for g in v.groups:
            if g.group in gi: c.W[v.index, gi[g.group]] = g.weight
    c.head = bi["head"]; c.D = {}
    hs = .1 * 1.0
    for n, mix in MORPHS.items(): c.D[n] = sum(target(k) * w for k, w in mix.items())
    q = np.nonzero((BASEV[:, 1] > 7.02) & (BASEV[:, 2] > .5) & (np.arange(len(BASEV)) < 13380))[0]; X = c.V[q]; K = np.exp(-(((X[:, None] - X[None]) ** 2).sum(2)) / (2 * .007 ** 2)); K /= K.sum(1, keepdims=True)   # the pack's brow shapes kink at the outer end
    for n in ("brow_up", "brow_down"): c.D[n] = c.D[n].copy(); c.D[n][q] = K @ c.D[n][q] * 1.12
    if c.s.get("speak"):
        for n, mix in VISEMES.items(): c.D[n] = sum(target(k) * w for k, w in mix.items())
    if c.id == "player":   # jaw, chin and cheeks only: nothing moves from the temples up, nor on the neck, so hair, glasses and collars keep their fit
        y = BASEV[:, 1]; st = lambda a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((y - a) / (b - a), 0, 1)); m = (st(7.12, 6.72) * st(6.02, 6.30))[:, None]
        for n, mix in FACES.items(): c.D[n] = m * sum(target(k.replace("*", q)) * w for k, w in mix.items() for q in (("l", "r") if "*" in k else ("",)))
    if c.s.get("blush"):
        A = np.stack([np.abs(BASEV[:, 0]), BASEV[:, 1], BASEV[:, 2]], 1); g = lambda o, q: np.exp(-(((A - np.array(o)) / np.array(q)) ** 2).sum(1)); e = np.zeros(len(BASEV)); e[json.load(open(ROOT + "/assets-src/build/basegroups.json"))["ears"]] = .7
        b_ = np.maximum(np.maximum(g((.50, 6.93, 1.25), (.24, .20, .5)), .55 * g((0, 6.95, 1.68), (.16, .14, .25))), e); b_[b_ < .02] = 0; c.D["_blush"] = np.stack([b_, 0 * b_, 0 * b_], 1)
    fix_lids(c); c.H = lambda n: np.array(c.rig.data.bones[n].head_local); close_lips(c); return c

def fix_lids(c):
    """rest the upper lids a little lower (no stare); blink then covers the remaining distance"""
    k = c.s.get("lid", .08); off = (c.D["blink_l"] + c.D["blink_r"]) * k; c.V = c.V + off
    for v, d in zip(c.b.data.vertices, off): v.co += Vector(d)
    c.b.data.update()
    for n in ("blink_l", "blink_r"): c.D[n] = c.D[n] * (1 - k)

TEETH_BACK = .0018
def seal(c, V, tco, tf, tag):
    """close the lips of V: measure the open slit column by column from the front and bring both lips together over it"""
    F = [list(f.vertices) for f in c.b.data.polygons if max(f.vertices) < 13380 and BASEV[list(f.vertices)][:, 1].mean() > 6.0 and BASEV[list(f.vertices)][:, 2].mean() > .3]; tb = BVHTree.FromPolygons([Vector(v) for v in tco], tf); V = V.copy()
    lip = np.array(json.load(open(ROOT + "/assets-src/build/basegroups.json"))["lips"]); near = np.nonzero((BASEV[:, 1] > 6.35) & (BASEV[:, 1] < 6.95) & (np.abs(BASEV[:, 0]) < .5) & (BASEV[:, 2] > 1.0) & (np.arange(len(BASEV)) < 13380))[0]; worst = []
    for it in range(12):
        bv = BVHTree.FromPolygons([Vector(v) for v in V[:13380]], F); L = V[lip]; w = np.abs(L[:, 0]).max(); z0, z1 = L[:, 2].min(), L[:, 2].max(); xs = np.linspace(-w * .97, w * .97, 41); gap, mid = np.zeros(41), np.full(41, np.nan)
        for i, x in enumerate(xs):
            zs = np.arange(z0, z1, .0004); y = np.array([(lambda h: h.y if h else 9)(bv.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))[0]) for z in zs]); t = np.array([(lambda h: h.y if h else 9)(tb.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))[0]) for z in zs]); o = (t < y) | (y > y.min() + .0125)
            o[:len(o) // 5] = False; o[-len(o) // 5:] = False
            if o.any(): q = zs[o]; gap[i] = q.max() - q.min() + .0004; mid[i] = (q.max() + q.min()) / 2
        worst.append(gap.max())
        if gap.max() < 1e-5: break
        ok = ~np.isnan(mid); mid = np.interp(xs, xs[ok], mid[ok]); g = np.convolve(np.pad(np.maximum(gap, np.maximum(np.roll(gap, 1), np.roll(gap, -1))), 1, 'edge'), [.25, .5, .25], 'valid'); vx = V[near]; G = np.interp(vx[:, 0], xs, g, 0, 0); M = np.interp(vx[:, 0], xs, mid); dz = vx[:, 2] - M; V[near, 2] -= np.sign(dz) * np.minimum(G * .5 + (G > 0) * .0002, np.abs(dz) + .0002) * np.exp(-(dz / .0065) ** 2)
    print("SEAL", c.id, tag, "slit mm", round(worst[0] * 1000, 2), "->", round(worst[-1] * 1000, 2), "in", len(worst)); return V

def close_lips(c):
    t = asset_piece(c, "teeth", "teeth_base", True, 'head'); t.co[:, 1] += TEETH_BACK; V = seal(c, c.V, t.co, t.faces, "rest"); c.V = V
    for v, x in zip(c.b.data.vertices, V): v.co = Vector(x)
    c.b.data.update()
    for n in ("smile", "v_pp"):
        if n in c.D: c.D[n] = seal(c, V + c.D[n], t.co + t.D.get(n, 0), t.faces, n) - V

def asset_piece(c, kind, name, morph=False, W='mh', obj=None):
    o, mh = load_mhclo(asset(kind, name), c.b); me = o.data; co = np.array([v.co for v in me.vertices]); F = [list(p.vertices) for p in me.polygons]
    uvd = me.uv_layers[0].data; U = [[tuple(uvd[i].uv) for i in p.loop_indices] for p in me.polygons]
    ix = np.array([mh.verts[i]["verts"] for i in range(len(co))]); w = np.array([mh.verts[i]["weights"] for i in range(len(co))], float)
    if W == 'mh': X = np.clip(sum(c.W[ix[:, k]] * w[:, k:k + 1] for k in range(3)), 0, None); X /= np.maximum(X.sum(1, keepdims=True), 1e-6)
    else: X = np.zeros((len(co), len(c.bones))); X[:, c.head] = 1
    D = {}
    if morph:
        for k, d in c.D.items():
            x = sum(d[ix[:, j]] * w[:, j:j + 1] for j in range(3))
            if k != "_blush" and np.abs(x).max() > 2e-4: D[k] = x
    bpy.data.objects.remove(o); bpy.data.meshes.remove(me); p = Piece(name, co, F, U, X, D); p.ix = ix; return p

def body_piece(c):
    me = c.b.data; uvd = me.uv_layers[0].data; F, U = [], []; b = BASEV; tea = c.s["outfits"][0] in ("teacher", "papa"); fb = asset_piece(c, "clothes", "toigo_ballet_flats").bvh() if tea else None
    hand = np.zeros(len(c.V), bool)
    for sd in "lr":
        bones = [i for i, n in enumerate(c.bones) if n.endswith("_" + sd) and n.split("_")[0] in ("hand", "thumb", "index", "middle", "ring", "pinky")]; A, B = c.H("lowerarm_" + sd), c.H("hand_" + sd); t = (c.V - A) @ (B - A) / np.sum((B - A) ** 2)
        hand |= (c.W[:, bones].sum(1) > .5) | ((c.W[:, c.bones.index("lowerarm_" + sd)] > .3) & (t > .84))
    for p in me.polygons:
        vs = list(p.vertices)
        if max(vs) >= 13380: continue
        m = b[vs].mean(0); r = LY.find(*np.mean([uvd[i].uv for i in p.loop_indices], 0))
        foot = tea and m[1] < -7.45
        if not (m[1] > (5.95 if m[2] < .2 else 5.45 if c.s["sex"] == 'f' else 5.72) and (m[1] > 6.3 or abs(m[0]) < .62)) and not hand[vs].any() and not foot: continue
        if foot and fb.ray_cast(Vector(c.V[vs].mean(0)) - Vector(p.normal) * .004, p.normal, .03)[0] is not None: continue
        if foot: U.append([(.10 + .01 * k, .10 + .01 * (k // 2)) for k in range(len(vs))])
        else:
            if r is None: r = LY.REG[3]
            U.append([LY.remap(r, *uvd[i].uv) for i in p.loop_indices])
        F.append(vs)
    p = Piece("body", c.V, F, U, c.W.copy(), c.D, "skin"); used = sorted({v for f in F for v in f}); q = p.sub("body", [True] * len(F)); q.orig = np.array(used); q.D = {k: d for k, d in q.D.items() if np.abs(d).max() > 1e-5}; return q

def normals(p):
    n = np.zeros_like(p.co)
    for f in p.faces:
        a = p.co[f]; k = np.cross(a[1] - a[0], a[2] - a[0]) if len(f) == 3 else np.cross(a[2] - a[0], a[3] - a[1])
        n[f] += k
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

def brow_piece(c, body):
    r = json.load(open(SKINS + "/_browrect.json")); im = np.asarray(img(f"{SKINS}/{c.id}_brow.png").pixels[:]).reshape(256, 1024, 4)[..., 3]; keep, UU = [], []
    for u in body.uv:
        a = np.array([((x - r[0]) / (r[2] - r[0]), 1 - ((1 - y) - r[1]) / (r[3] - r[1])) for x, y in u]); UU.append([tuple(x) for x in a]); x0, y0 = a.min(0); x1, y1 = a.max(0)
        keep.append(x0 >= 0 and y0 >= 0 and x1 <= 1 and y1 <= 1 and im[int(y0 * 255):int(y1 * 255) + 2, int(x0 * 1023):int(x1 * 1023) + 2].max(initial=0) > .02)
    n = normals(body); p = Piece("brows", body.co + n * .0007, body.faces, UU, body.W, body.D, "brows"); return p.sub("brows", keep)

def raycast_front(bvh, x, z, y0=-1.0): h = bvh.ray_cast(Vector((x, y0, z)), Vector((0, 1, 0))); return h[0]

def patch(c, name, tgt, cx, cz, w, h, off, mat, nx=7, nz=8, tilt=0):
    bv = tgt.bvh(); co, U = [], []; kd = KDTree(len(tgt.co)); [kd.insert(Vector(v), i) for i, v in enumerate(tgt.co)]; kd.balance(); W = []
    for j in range(nz):
        for i in range(nx):
            u, v = i / (nx - 1), j / (nz - 1); x = cx + (u - .5) * w; z = cz + (v - .5) * h; p = raycast_front(bv, x, z); p = p if p else Vector((x, co[-1][1] if co else -.15, z)); co.append([x, p.y - off, z]); W.append(tgt.W[kd.find(Vector((x, p.y, z)))[1]])
    co = np.array(co); y = co[:, 1].reshape(nz, nx)
    for _ in range(3): y[1:-1, 1:-1] = np.minimum(y[1:-1, 1:-1], (y[:-2, 1:-1] + y[2:, 1:-1] + y[1:-1, :-2] + y[1:-1, 2:]) / 4)
    co[:, 1] = y.reshape(-1); F, UU = [], []
    for j in range(nz - 1):
        for i in range(nx - 1):
            q = [j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i]; F.append(q); UU.append([((k % nx) / (nx - 1), (k // nx) / (nz - 1)) for k in q])
    return Piece(name, co, F, UU, np.array(W), {}, mat)

def near_w(src, pts):
    kd = KDTree(len(src.co)); [kd.insert(Vector(v), i) for i, v in enumerate(src.co)]; kd.balance(); out = []
    for p in pts:
        r = kd.find_n(Vector(p), 4); w = np.array([1 / (d + 1e-4) for _, _, d in r]); out.append(sum(src.W[i] * k for (_, i, _), k in zip(r, w)) / w.sum())
    return np.array(out)

def hloop(p, z, n=64):
    """radial profile of a tube-like piece (torso) at height z: points per angle"""
    bv = p.bvh(); s = p.co[(np.abs(p.co[:, 2] - z) < .09) & (np.abs(p.co[:, 0]) < .3)]; ctr = np.array([0, (s[:, 1].min() + s[:, 1].max()) / 2, z]); out = []
    for k in range(n):
        a = 2 * math.pi * k / n; d = Vector((math.sin(a), -math.cos(a), 0)); h = bv.ray_cast(Vector(ctr) + d * .8, -d); out.append(np.array(h[0]) if h[0] else ctr + np.array(d) * .15)
    return ctr, np.array(out)

def slim(c, p, limb, f, f_end=None):
    """tailor a garment: pull it towards the limb axis (the body below is deleted, so nothing can poke through)"""
    a, b, e = dict(leg=("thigh", "calf", "foot"), arm=("upperarm", "lowerarm", "hand"))[limb]; f_end = f if f_end is None else f_end; bi = {n: i for i, n in enumerate(c.bones)}
    for s in "lr":
        A, B, E = (c.H(f"{n}_{s}") for n in (a, b, e)); l1, l2 = np.linalg.norm(B - A), np.linalg.norm(E - B); t1 = np.clip((p.co - A) @ (B - A) / l1 ** 2, 0, 1); t2 = np.clip((p.co - B) @ (E - B) / l2 ** 2, 0, 1.3)
        q1, q2 = A + t1[:, None] * (B - A), B + t2[:, None] * (E - B); d1, d2 = np.linalg.norm(p.co - q1, axis=1), np.linalg.norm(p.co - q2, axis=1); k = np.clip((d1 - d2) / .06 + .5, 0, 1)[:, None]; q = q1 * (1 - k) + q2 * k; t = (t1 * (1 - k[:, 0]) + (1 + t2) * k[:, 0]) / 2
        w = p.W[:, [bi[f"{a}_{s}"], bi[f"{b}_{s}"], bi[f"{e}_{s}"]]].sum(1); ramp = np.clip((t - .05) / .22, 0, 1) if limb == "leg" else np.clip((t + .07) / .13, 0, 1); ramp = ramp * ramp * (3 - 2 * ramp) * np.clip(w * 1.5 - .3, 0, 1); ff = f + (f_end - f) * np.clip((t - .55) / .4, 0, 1); p.co = q + (p.co - q) * (1 - ramp * (1 - ff))[:, None]
    return p

def hip_weights(c, p):
    """front of the hips stays with the pelvis, so the waistband does not swing out when the thighs come up"""
    ip = c.bones.index("pelvis")
    for sd in "lr":
        j = c.H("thigh_" + sd); it = c.bones.index("thigh_" + sd); up = np.clip((p.co[:, 2] - (j[2] - .075)) / .11, 0, 1); up = up * up * (3 - 2 * up); fr = np.clip((j[1] + .03 - p.co[:, 1]) / .07, 0, 1); m = p.W[:, it] * up * fr; p.W[:, it] -= m; p.W[:, ip] += m
    return weight_smooth(p, 3)

def drape(c, bz, tr, gap=.012):
    """bring the jacket skirt close to the hips so that it lies on the lap instead of standing off when seated"""
    zt = tr.co[:, 2].max(); arm = bz.W[:, [i for i, n in enumerate(c.bones) if n.split("_")[0] in ("hand", "lowerarm", "upperarm", "thumb", "index", "middle", "ring", "pinky")]].sum(1); hip = tr.co[np.abs(tr.co[:, 0]) < .3]
    for i in np.nonzero((bz.co[:, 2] < zt - .02) & (arm < .15))[0]:
        x = bz.co[i]; q = hip[np.abs(hip[:, 2] - x[2]) < .03][:, :2]
        if len(q) < 6: continue
        ctr = np.array([0, (q[:, 1].min() + q[:, 1].max()) / 2]); d = x[:2] - ctr; r = np.linalg.norm(d); R = hull_r(q, ctr, np.array([np.arctan2(d[0], -d[1])]))[0]; e = r - R
        if e > gap: k = np.clip((zt - .02 - x[2]) / .10, 0, 1); bz.co[i, :2] = ctr + d / r * (R + e * (1 - k) + (gap + (e - gap) * .18) * k)

def loosen(c, ps, src, fill=.62):
    """neutral uniform cut: the waist of the garment is filled towards the straight line from chest to hip and the chest front is smoothed. The same field moves every layer in ps"""
    arm = lambda p: p.W[:, [i for i, n in enumerate(c.bones) if n.split("_")[0] in ("hand", "lowerarm", "upperarm", "clavicle", "thumb", "index", "middle", "ring", "pinky")]].sum(1)
    ok = arm(src) < .25; P = src.co[ok]; zb = max(P[:, 2].min(), c.H("thigh_l")[2] - .14); zt = c.H("upperarm_l")[2] - .03; Q = P[(P[:, 2] > zb) & (P[:, 2] < zt)]; cy = (Q[:, 1].min() + Q[:, 1].max()) / 2; nz, na = 36, 48; zs = np.linspace(zb, zt, nz); an = np.linspace(-np.pi, np.pi, na, False); R = np.zeros((nz, na))
    for j, z in enumerate(zs): q = Q[np.abs(Q[:, 2] - z) < .022]; R[j] = hull_r(q[:, :2], np.array([0, cy]), an) if len(q) > 5 else np.nan
    for j in range(nz):
        if np.isnan(R[j]).any() or R[j].max() > 1: R[j] = R[j - 1] if j else np.nanmin(R)
    E = R.copy()
    for a in range(na):
        for j in range(nz):
            lo, hi = R[:j + 1, a], R[j:, a]; i0 = np.arange(j + 1); best = R[j, a]
            for i in range(0, j, 3):
                k = np.arange(j + 1, nz, 3)
                if len(k): best = max(best, (R[i, a] + (R[k, a] - R[i, a]) * (j - i) / (k - i)).max())
            E[j, a] = best
    T = R + fill * (E - R); Z = zs[:, None]; Sm = np.array([(np.exp(-((zs - z) / .075) ** 2)[:, None] * T).sum(0) / np.exp(-((zs - z) / .075) ** 2).sum() for z in zs]); fr = np.clip((np.cos(an) - .2) / .5, 0, 1); T = np.minimum(T, Sm * fr + T * (1 - fr) + .002); d = T - R; fade = np.clip((zt - zs) / .07, 0, 1)[:, None]; d = d * fade
    d = (np.roll(d, 1, 1) + 2 * d + np.roll(d, -1, 1)) / 4; d[1:-1] = (d[:-2] + 2 * d[1:-1] + d[2:]) / 4
    for p in ps:
        x, y = p.co[:, 0], p.co[:, 1] - cy; r = np.hypot(x, y); a = (np.arctan2(x, -y) + np.pi) / (2 * np.pi) * na; j = np.clip((p.co[:, 2] - zb) / (zt - zb) * (nz - 1), 0, nz - 1.001); j0 = j.astype(int); fj = j - j0; a0 = np.floor(a).astype(int); fa = a - a0; a0 %= na; a1 = (a0 + 1) % na
        v = (d[j0, a0] * (1 - fa) + d[j0, a1] * fa) * (1 - fj) + (d[j0 + 1, a0] * (1 - fa) + d[j0 + 1, a1] * fa) * fj; v = v * np.clip(1 - arm(p) / .5, 0, 1) * (p.co[:, 2] < zt); k = np.maximum(r + v, .01) / np.maximum(r, 1e-6); p.co[:, 0] = x * k; p.co[:, 1] = cy + y * k
    print("LOOSE", c.id, "waist +mm", round(d.max() * 1000), "chest", round(d.min() * 1000))

def hem_follow(c, p, tr, faces=None):
    """below the waist a jacket or sweater takes the trouser weights, so the layers stay in order when seated"""
    vs = np.arange(len(p.co)) if faces is None else np.array(sorted({v for i in np.nonzero(faces)[0] for v in p.faces[i]})); zw = tr.co[:, 2].max(); arm = p.W[:, [i for i, n in enumerate(c.bones) if n.split("_")[0] in ("hand", "lowerarm", "upperarm", "thumb", "index", "middle", "ring", "pinky")]].sum(1)
    vs = vs[(p.co[vs, 2] < zw + .06) & (arm[vs] < .15)]
    if len(vs): k = np.clip((zw + .06 - p.co[vs, 2]) / .10, 0, 1)[:, None]; k = k * k * (3 - 2 * k); p.W[vs] = p.W[vs] * (1 - k) + near_w(tr, p.co[vs]) * k
    return p

def clear_neck(c, p, gap=.0025):
    """the collar stays outside the neck skin; all its layers at one spot get the same push, so their order is kept"""
    sk = BVHTree.FromPolygons([Vector(v) for v in c.V[:13380]], [list(f.vertices) for f in c.b.data.polygons if max(f.vertices) < 13380]); N, H = c.H("neck_01"), c.H("head"); idx, need, dirs = [], [], []
    for i, x in enumerate(p.co):
        if x[2] < N[2] - .05 or abs(x[0]) > .11: continue
        o = N + (H - N) * (x[2] - N[2]) / (H[2] - N[2]); d = x - o; d[2] = 0; r = np.linalg.norm(d)
        if r < 1e-4: continue
        g = [np.linalg.norm((np.array(h) - o)[:2]) for k in (-.006, 0, .006) for h in [sk.ray_cast(Vector(o + np.array((0, 0, k))), Vector(d / r), .12)[0]] if h]
        idx.append(i); dirs.append(d / r); need.append(max(0, max(g) + gap - r) * np.clip((x[2] - N[2] + .05) / .03, 0, 1) if g else 0)
    idx, need, dirs = np.array(idx), np.array(need), np.array(dirs); q = np.stack([np.arctan2(dirs[:, 0], -dirs[:, 1]) * .055, p.co[idx, 2]], 1)
    D = np.linalg.norm(q[:, None] - q[None], axis=2); push = np.where(D < .010, need[None], 0).max(1); w = np.exp(-(D / .007) ** 2); push = np.maximum((w @ push) / w.sum(1), 0)
    p.co[idx] += dirs * push[:, None]; print("COLLAR", c.id, "max push mm", round(push.max() * 1000, 1)); return p

def suit_parts(c, name):
    p = asset_piece(c, "clothes", name); r, cnt = p.comps(); u = p.fuv(); iv = 1 - u[:, 1]
    hank = (r == 0) & (u[:, 0] > .82) & (u[:, 0] < .90) & (iv > .425) & (iv < .475)
    c.pocket = p.fc()[hank].mean(0) if hank.any() else None
    big = p.W; slim(c, p, "arm", c.s["sleeve"], 1); slim(c, p, "leg", .86, .84)
    if c.s["sex"] == "f" and "shirt" not in c.s["outfits"]:
        up = p.sub("up", r != 1); q = p.sub("jacket", r == 0); loosen(c, [up], q); ui = sorted({v for i in np.nonzero(r != 1)[0] for v in p.faces[i]}); p.co[ui] = up.co
    cuff = np.array([cnt[x] == 72 for x in r]); btn = (r > 3) & ~cuff
    tr = hip_weights(c, weight_smooth(p.sub("trousers", r == 1, "fabric_trousers"), 6)); hem_follow(c, p, tr, r <= 0);
    bz = p.sub("blazer", (r == 0) & ~hank, "fabric_blazer"); bt = p.sub("buttons", btn, "fabric_blazer"); br, _ = bt.comps()
    ctrs = {k: bt.fc()[br == k].mean(0) for k in set(br)}; front = [k for k in ctrs if abs(ctrs[k][0]) < .12 and ctrs[k][1] < 0]
    if len(front) > 2: low = min(front, key=lambda k: ctrs[k][2]); bt = bt.sub("buttons", br != low); br, _ = bt.comps()   # the lowest one is half buried in the cloth
    drape(c, bz, tr)
    for k in set(br):   # a button is rigid: one weight for all its vertices
        vs = sorted({v for i in np.nonzero(br == k)[0] for v in bt.faces[i]}); bt.W[vs] = near_w(bz, [bt.co[vs].mean(0)])[0]
    return dict(blazer=bz, buttons=bt, collar=clear_neck(c, p.sub("collar", r == 2, "fabric_collar")), cuffs=p.sub("cuffs", cuff, "fabric_collar"),
                tie=p.sub("tie", r == 3, "fabric_tie"), trousers=tr)

def cut_z(p, z, keep_below=True):
    """bisect a piece at height z"""
    o = to_obj(None, p, raw=True); bm = bmesh.new(); bm.from_mesh(o.data); g = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_outer=keep_below, clear_inner=not keep_below); bm.to_mesh(o.data); bm.free(); return from_obj(o, p)

def to_obj(c, p, raw=False):
    me = bpy.data.meshes.new(p.name); me.from_pydata([tuple(v) for v in p.co], [], p.faces); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set('uv', np.array([x for f in p.uv for u in f for x in u], np.float32))
    o = bpy.data.objects.new(p.name, me); bpy.context.collection.objects.link(o)
    for q in me.polygons: q.use_smooth = True
    for j in np.nonzero(p.W.max(0) > 1e-4)[0]:
        g = o.vertex_groups.new(name=c.bones[j] if c else str(j)); 
        for i in np.nonzero(p.W[:, j] > 1e-4)[0]: g.add([int(i)], float(p.W[i, j]), 'REPLACE')
    return o
def from_obj(o, p):
    me = o.data; co = np.array([v.co for v in me.vertices]); F = [list(q.vertices) for q in me.polygons]; ud = me.uv_layers[0].data; U = [[tuple(ud[i].uv) for i in q.loop_indices] for q in me.polygons]
    W = np.zeros((len(co), p.W.shape[1])); gi = {g.index: int(g.name) for g in o.vertex_groups}
    for v in me.vertices:
        for g in v.groups:
            if gi[g.group] < W.shape[1]: W[v.index, gi[g.group]] = g.weight
    W /= np.maximum(W.sum(1, keepdims=True), 1e-6); bpy.data.objects.remove(o); bpy.data.meshes.remove(me); return Piece(p.name, co, F, U, W, {}, p.mat)
def decimate(p, ratio, free=None):
    """free: per-vertex 0..1, only where it is above 0 may edges collapse"""
    if ratio >= .99: return p
    o = to_obj(None, p, raw=True); m = o.modifiers.new("d", 'DECIMATE'); m.ratio = ratio
    if free is not None:
        g = o.vertex_groups.new(name=str(p.W.shape[1])); [g.add([i], float(x), 'REPLACE') for i, x in enumerate(free) if x > 0]; m.vertex_group = g.name; m.vertex_group_factor = 1.0
    m.use_collapse_triangulate = False; m.delimit = {'UV'} if False else set()
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); old = o.data; o.modifiers.clear(); o.data = me; bpy.data.meshes.remove(old)
    q = from_obj(o, p)
    if p.D:
        kd = KDTree(len(p.co)); [kd.insert(Vector(v), i) for i, v in enumerate(p.co)]; kd.balance(); ix = [kd.find(Vector(v))[1] for v in q.co]; q.D = {k: d[ix] for k, d in p.D.items()}
    return q

# ------------------------------------------------------------------ garments
def make_trousers(c, S):
    """suit trousers cut at the belt line, plus a leather belt"""
    t = S["trousers"]; q = t.co; bc = t.bvh(); rim = [q[(np.abs(np.arctan2(q[:, 0], -(q[:, 1] - q[:, 1].mean())) - a) < .12) & (q[:, 2] > q[:, 2].max() - .12)][:, 2].max() for a in np.linspace(-3, 3, 25)]; zc = min(rim) - .002; c.zb = zc; t = cut_z(t, zc - .004)
    ctr, L = hloop(S["trousers"], zc - .018); n = len(L); d = L - ctr; r = np.linalg.norm(d[:, :2], axis=1); r = np.array([np.mean([r[(i + k) % n] for k in (-2, -1, 0, 1, 2)]) for i in range(n)]); r = np.maximum(r, np.linalg.norm(d[:, :2], axis=1)); u = d[:, :2] / np.linalg.norm(d[:, :2], axis=1, keepdims=True)
    prof = [(-.0010, -.034), (.0035, -.034), (.0045, -.017), (.0035, 0), (-.0030, 0)]; co = []
    for i in range(n):
        for o, z in prof: co.append([ctr[0] + u[i, 0] * (r[i] + o), ctr[1] + u[i, 1] * (r[i] + o), zc + z])
    m = len(prof); F, U = [], []
    for i in range(n):
        for k in range(m - 1):
            j = (i + 1) % n; F.append([i * m + k, j * m + k, j * m + k + 1, i * m + k + 1]); U.append([(i / n, k / 4), ((i + 1) / n, k / 4), ((i + 1) / n, (k + 1) / 4), (i / n, (k + 1) / 4)])
    co = np.array(co); belt = Piece("belt", co, F, U, near_w(S["trousers"], co), {}, "leather_belt")
    # buckle: thin brass frame at the front
    fy = belt.co[belt.co[:, 0] ** 2 < .02 ** 2][:, 1].min() - .0025; bc, BF, BU = [], [], []; w, h, t_ = .023, .0195, .0045; z0 = zc - .017
    for (x0, x1, a0, a1) in ((-w, w, h - t_, h), (-w, w, -h, -h + t_), (-w, -w + t_, -h, h), (w - t_, w, -h, h), (-w, 0, -.0014, .0014)):
        k = len(bc); bc += [[x, y, z0 + z] for y in (fy + .0035, fy) for x, z in ((x0, a0), (x1, a0), (x1, a1), (x0, a1))]
        for f in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): BF.append([k + i for i in f]); BU.append([(0, 0), (1, 0), (1, 1), (0, 1)])
    bc = np.array(bc); bk = Piece("buckle", bc, BF, BU, near_w(belt, bc), {}, "metal_brass"); return t, belt, bk

def make_shirt(c, S, trousers):
    p = asset_piece(c, "clothes", "male_casualsuit01"); u = p.fuv(); iv = 1 - u[:, 1]; fc = p.fc()
    isl = p.islands(); mu = {k: u[isl == k, 0].mean() for k in set(isl)}; jeans = np.array([.40 < mu[k] < .65 for k in isl]); collar = isl == isl[np.argmin((u[:, 0] - .76) ** 2 + (iv - .62) ** 2)]
    slim(c, p, "arm", .90, .97); sh = p.sub("shirt", ~jeans & ~collar & (fc[:, 2] > c.zb - .10), "fabric_shirt"); zc = c.zb
    lo = sh.co[(np.abs(sh.co[:, 0]) < .25), 2].min() + .02; k = np.clip((lo + .26 - sh.co[:, 2]) / .26, 0, 1); k = k * k * (3 - 2 * k) * (np.abs(sh.co[:, 0]) < .30); weight_smooth(sh, 4); sh.co[:, 2] -= k * max(0, lo - (zc - .034))
    if c.s["sex"] == "f": loosen(c, [sh], Piece("t", sh.co.copy(), sh.faces, sh.uv, sh.W), .5)
    hem_follow(c, sh, S["trousers"])
    # tuck: near the belt the shirt is drawn in to just inside the trouser line, then blouses out above it
    ctr, L = hloop(S["trousers"], zc - .014, 96); R = np.linalg.norm((L - ctr)[:, :2], axis=1); a = np.arctan2(sh.co[:, 0] - ctr[0], -(sh.co[:, 1] - ctr[1])) % (2 * math.pi); rt = np.interp(a, np.linspace(0, 2 * math.pi, 97), np.append(R, R[0]))
    r = np.hypot(sh.co[:, 0] - ctr[0], sh.co[:, 1] - ctr[1]); torso = np.abs(sh.co[:, 0]) < .30; k = np.clip((zc + .040 - sh.co[:, 2]) / .040, 0, 1); k = k * k * (3 - 2 * k)
    lim = np.minimum(r, rt - .003); tight = np.where(sh.co[:, 2] < zc + .055, r * (1 - k) + np.where(sh.co[:, 2] < zc + .002, lim, np.minimum(r, rt + .010)) * k, r); f = np.where(torso, tight / np.maximum(r, 1e-6), 1)
    sh.co[:, 0] = ctr[0] + (sh.co[:, 0] - ctr[0]) * f; sh.co[:, 1] = ctr[1] + (sh.co[:, 1] - ctr[1]) * f
    sh = sh.sub("shirt", sh.fc()[:, 2] > zc - .035); return settle(c, sh, yoke(c))

def yoke(c, off=.0035, mat="fabric_shirt", uv=(.16, .965)):
    """white layer around the neck base made from the body surface: whatever shows between shirt and collar is shirt"""
    me = c.b.data; F, U = [], []
    for p in me.polygons:
        vs = list(p.vertices); m = BASEV[vs].mean(0)
        if max(vs) < 13380 and 5.05 < m[1] < (5.98 if m[2] > .35 else 6.22) and abs(m[0]) < 1.25: F.append(vs); U.append([(uv[0] + BASEV[v][0] * .012, uv[1] + BASEV[v][2] * .008) for v in vs])
    q = Piece("yoke", c.V, F, U, c.W, {}, mat); q = q.sub("yoke", [True] * len(F)); q.co = q.co + normals(q) * off; return q

def settle(c, p, yk):
    """lay the open neckline of the shirt onto the yoke so that it reads as a seam, then merge"""
    from collections import Counter
    E = Counter()
    for f in p.faces:
        for i in range(len(f)): E[tuple(sorted((f[i], f[(i + 1) % len(f)])))] += 1
    nk = c.H("neck_01"); rim = {v for e, n in E.items() if n == 1 for v in e if abs(p.co[v][0]) < .16 and p.co[v][2] > nk[2] - .12}; ring = {v for f in p.faces if rim & set(f) for v in f} - rim; bv = yk.bvh()
    ng = {}
    for f in p.faces:
        for i in range(len(f)): ng.setdefault(f[i], set()).update((f[i - 1], f[(i + 1) % len(f)]))
    def put(v, off, lim=.05, only_in=False):
        h, n, _, d = bv.find_nearest(Vector(p.co[v]))
        if h and d < lim and not (only_in and (Vector(p.co[v]) - h).dot(n) > off): p.co[v] = np.array(h + n * off)
    reg, fr = set(), set(rim)
    for _ in range(6): fr = {w for v in fr for w in ng[v]} - rim - reg; reg |= fr
    for v in rim: put(v, .0006)
    for _ in range(25):
        new = {v: p.co[list(ng[v])].mean(0) for v in reg}
        for v, x in new.items(): p.co[v] = p.co[v] * .4 + x * .6
        r2 = {v: np.mean([p.co[w] for w in ng[v] if w in rim] or [p.co[v]], 0) for v in rim}
        for v, x in r2.items(): p.co[v] = p.co[v] * .5 + x * .5; put(v, .0006)
        for v in reg: put(v, .0022, .05, True)
    return join("shirt", [p, yk])

def tuck(p, garment, faces=None, gap=.004, zmax=9, reach=.045):
    """push the parts of p that lie under a garment behind its front surface"""
    bv = garment.bvh(); q = Piece(p.name, p.co.copy(), p.faces, p.uv, p.W, dict(p.D), p.mat); vs = range(len(p.co)) if faces is None else sorted({v for i in np.nonzero(faces)[0] for v in p.faces[i]})
    for v in vs:
        a = q.co[v]
        if a[2] > zmax: continue
        h = bv.ray_cast(Vector((a[0], -1, a[2])), Vector((0, 1, 0)))
        if h[0] and h[0].y - reach < a[1] < h[0].y + gap: q.co[v, 1] = h[0].y + gap
    return q
def tuck_cuffs(c, p, garment, f=.93, gap=.0035):
    """shirt cuffs always stay inside the sleeve"""
    bv = garment.bvh(); q = Piece(p.name, p.co.copy(), p.faces, p.uv, p.W, {}, p.mat); sk = BVHTree.FromPolygons([Vector(v) for v in c.V[:13380]], [list(f.vertices) for f in c.b.data.polygons if max(f.vertices) < 13380])
    for i, x in enumerate(p.co):
        sd = "l" if x[0] > 0 else "r"; A, B = c.H("lowerarm_" + sd), c.H("hand_" + sd); u = (B - A) / np.linalg.norm(B - A); o = A + u * ((x - A) @ u); d = x - o; r = np.linalg.norm(d); d = d / max(r, 1e-6); r0 = r; r *= f
        rad = lambda T: [np.linalg.norm(np.array(h) - A - u * ((np.array(h) - A) @ u)) for h in (T.ray_cast(Vector(o + u * k), Vector(d), .09)[0] for k in (0, -.012, -.024)) if h]
        g, hs = rad(sk), rad(bv)
        if g: r = min(max(r, max(g) + .002), r0)
        if hs: r = min(r, min(hs) - gap)
        q.co[i] = o + d * r
    return q
def dickey(p): u = p.fuv(); return (1 - u[:, 1] < .405) & (u[:, 0] < .79)

def long_tie(c, S, shirt):
    """the suit tie stretched down to the belt, draped on the shirt front"""
    t = S["tie"]; co = t.co.copy(); z0, z1 = co[:, 2].min(), co[:, 2].max(); neck = z1 - .24 * (z1 - z0); end = c.zb - .005
    low = co[:, 2] < neck; k = (neck - co[:, 2]) / (neck - z0); co[low, 2] = neck - k[low] * (neck - end); hw = np.interp(k, [0, .1, .55, .93, 1], [.013, .019, .034, .040, .040])
    wmax = np.array([np.abs(t.co[np.abs(t.co[:, 2] - z) < .012][:, 0]).max() for z in t.co[:, 2]]); co[low, 0] = (t.co[:, 0] / np.maximum(wmax, 1e-4) * hw)[low]
    co[low, 2] += (np.abs(co[:, 0]) * .9 * np.clip((k - .80) / .20, 0, 1))[low]
    src = join("x", [shirt, S["collar"]]); bv = src.bvh(); zs = np.linspace(end - .01, neck + .02, 40); fy = []
    for z in zs: h = [raycast_front(bv, x, z) for x in (-.03, -.015, 0, .015, .03)]; h = [q.y for q in h if q]; fy.append(min(h) if h else np.nan)
    fy = np.array(fy); fy = np.interp(zs, zs[~np.isnan(fy)], fy[~np.isnan(fy)]); 
    for _ in range(4): fy = np.minimum(fy, np.convolve(np.pad(fy, 2, 'edge'), np.ones(5) / 5, 'valid'))
    ymid = np.array([t.co[np.abs(t.co[:, 2] - z) < .012][:, 1].max() for z in t.co[:, 2]]); th = np.clip(t.co[:, 1] - ymid, -.006, 0); th *= .9
    tgt = np.interp(co[:, 2], zs, fy) - .0035 + th; b = np.clip((neck - co[:, 2]) / .05, 0, 1); co[:, 1] = np.where(low, co[:, 1] * (1 - b) + tgt * b, co[:, 1])
    p = Piece("tie", co, t.faces, t.uv, t.W, {}, "fabric_tie"); p.W = np.where(low[:, None], near_w(shirt, np.c_[co[:, 0], co[:, 1], co[:, 2]]), t.W); return p

def level_hem(c, s, S, drop=.070, out=.020):
    # level hem below the waistband, following the hips all the way round
    tor = np.abs(s.co[:, 0]) < .34; tor &= s.W[:, [i for i, n in enumerate(c.bones) if n.split("_")[0] in ("hand", "lowerarm", "upperarm", "thumb", "index", "middle", "ring", "pinky")]].sum(1) < .1; T = S["trousers"].co; zw = c.zb; hp = T[(T[:, 2] < zw + .01) & (T[:, 2] > zw - .095)]; cy = (hp[:, 1].min() + hp[:, 1].max()) / 2; bn = 40; an = np.linspace(-math.pi, math.pi, bn, False)
    R = hull_r(hp[:, :2], np.array([0, cy]), an); wr = lambda v: np.append(v, v[0]); A = np.append(an, math.pi); th = np.arctan2(s.co[:, 0], -(s.co[:, 1] - cy)); r = np.hypot(s.co[:, 0], s.co[:, 1] - cy); q = ((th + math.pi) / (2 * math.pi) * bn).round().astype(int) % bn
    H = np.array([min((s.co[tor & (np.abs((q - j + bn // 2) % bn - bn // 2) <= 1), 2]), default=np.nan) for j in range(bn)]); H = np.where(np.isnan(H), np.nanmedian(H), H); H = np.convolve(np.concatenate([H[-2:], H, H[:2]]), [.1, .2, .4, .2, .1], 'valid'); h = np.interp(th, A, wr(H)); span = max(.20, H.max() - zw + .22); k = np.clip((h + span - s.co[:, 2]) / span, 0, 1) * tor; dz = (zw - drop - h) * k; print("HEM", c.id, "mm", round(1000 * (zw - drop - H.mean())), "uneven", round(1000 * np.ptp(H))); s.co[:, 2] += dz
    k = np.clip((zw + .075 - s.co[:, 2]) / .085, 0, 1) * tor; k = k * k * (3 - 2 * k); med = np.array([np.median(r[tor & (k > .5) & (np.abs((q - j + bn // 2) % bn - bn // 2) <= 1)]) if (tor & (k > .5) & (np.abs((q - j + bn // 2) % bn - bn // 2) <= 1)).any() else R[j] + .012 for j in range(bn)]); r2 = np.interp(th, A, wr(R)) + out + np.clip(r - np.interp(th, A, wr(med)), -.004, .006); f = 1 + (r2 / np.maximum(r, 1e-6) - 1) * k; s.co[:, 0] *= f; s.co[:, 1] = cy + (s.co[:, 1] - cy) * f; hem_follow(c, s, S["trousers"])

def make_sweater(c, S):
    s = asset_piece(c, "clothes", "toigo_fisherman_sweater"); s.mat = "fabric_sweater"; slim(c, s, "arm", c.s["sleeve"] + .01, 1)
    if c.s["sex"] == "f": loosen(c, [s], Piece("t", s.co.copy(), s.faces, s.uv, s.W))
    hem_follow(c, s, S["trousers"]); n = normals(s); s.co += n * .004
    level_hem(c, s, S)
    tz = S["tie"].co[:, 2].max(); ap = tz - (.118 if c.s["sex"] == 'm' else .105); hw = .070 if c.s["sex"] == 'm' else .058; top = tz + .005; c.vz = ap + .012; ny = c.H("neck_01")[1]
    o = to_obj(None, s, raw=True); bm = bmesh.new(); bm.from_mesh(o.data); dv = Vector((hw, 0, top - ap)).normalized()
    for sg in (-1, 1):
        no = Vector((dv.z * sg, 0, -dv.x)); g = [f for f in bm.faces if f.calc_center_median().y < ny + .03 and f.calc_center_median().z > ap - .06 and abs(f.calc_center_median().x) < .16]
        gg = list({e for f in g for e in f.edges}) + list({v for f in g for v in f.verts}) + g; bmesh.ops.bisect_plane(bm, geom=gg, plane_co=(0, 0, ap), plane_no=no)
    def inside(p): return p.z > ap + abs(p.x) * (top - ap) / hw - 1e-6
    d = [f for f in bm.faces if f.calc_center_median().y < ny + .02 and abs(f.calc_center_median().x) < .12 and inside(f.calc_center_median())]; bmesh.ops.delete(bm, geom=d, context='FACES'); bm.to_mesh(o.data); bm.free(); q = from_obj(o, s)
    # ribbed V trim
    bv = s.bvh(); co, F, U = [], [], []; N = 15; sd = Vector((dv.z, 0, -dv.x))
    for sg in (-1, 1):
        base = len(co); rows = []
        for i in range(N):
            t = i / (N - 1); x = hw * t; z = ap + (top - ap) * t; row = []
            for a, off in ((-.002, -.010), (-.0025, .0015), (.0045, .0034), (.0115, .0034), (.0150, .0004)):
                X = x + sd.x * a; Z = z + sd.z * a
                if i == 0: X = 0; Z = ap - a / dv.x
                h = raycast_front(bv, sg * X, Z); y = h.y if h and h.y < ny else (rows[-1][len(row)][1] + (off * 0) if rows else -.12); row.append([sg * X, (y - off) if h and h.y < ny else y, Z])
            rows.append(row)
        for i, r in enumerate(rows): co += r
        for i in range(N - 1):
            for k in range(4):
                f = [base + i * 5 + k, base + i * 5 + k + 1, base + (i + 1) * 5 + k + 1, base + (i + 1) * 5 + k]; f = f if sg < 0 else f[::-1]
                u = {j: ((j - base) % 5 / 60 + .3, (j - base) // 5 / 40 + .3) for j in f}; F.append(f); U.append([u[j] for j in f])
    co = np.array(co); trim = Piece("trim", co, F, U, near_w(s, co), {}, "fabric_sweater"); return join("sweater", [q, trim])

def build(id, a):
    c = ctx(id); tier = c.s["tier"]; ot = c.s["outfits"]; P = []
    pl = id == "player"; f_ = 1 if pl else .46 if c.s["crowd"] else .58 if id in ("dev", "teacher", "rhea") else .68
    body = body_piece(c); P += [body if pl else light_body(c, body, 1900 if c.s["crowd"] else 2250 if id == "papa" else 3100), brow_piece(c, body)]
    e = eye_piece(c); P.append(e if pl else decimate(e, .4 if c.s["crowd"] else .6))
    l = asset_piece(c, "eyelashes", c.s.get("lashes", "eyelashes01" if c.s["sex"] == 'm' or id == "teacher" else "eyelashes04"), True, 'head'); l.name = "lashes"; l.mat = "lashes"; P.append(l)
    t = asset_piece(c, "teeth", "teeth_base", True, 'head'); t.name = "teeth"; t.mat = "teeth"; low = teeth_fit(t); P.append(t if pl else thin_teeth(t, low, .16 if c.s["crowd"] else .29 if id == "papa" else .40))
    t = asset_piece(c, "tongue", "tongue01", True, 'head'); t.name = "tongue"; t.mat = "tongue"; tongue_tip(t); P.append(t if pl else decimate(t, .6))
    S = suit_parts(c, "toigo_male_suit_3" if c.s["sex"] == 'm' else "toigo_female_suit_2"); dr = lambda p, k: decimate(p, 1 if pl else k * f_)
    if ot == ["teacher"]: P += teacher(c, S, dr)
    elif ot == ["papa"]: P += papa(c, S, dr)
    else:
        tr, belt, bk = make_trousers(c, S); belt = decimate(belt, 1 if pl else .5); T = [dr(tr, .55), belt, bk]
        P.append(named(T[0], "outfit_trousers"))
        if "blazer" in ot:
            bz = join("outfit_blazer", [dr(S["blazer"], .62), dr(S["buttons"], .6)]); cr = patch(c, "outfit_blazer_crest", S["blazer"], c.pocket[0], c.pocket[2] + .046, .056, .070, .0016, "fabric_crest")
            P += [bz, cr, named(join("x", [dr(S["collar"], .7), tuck_cuffs(c, S["cuffs"], S["blazer"], .96)]), "outfit_blazer_collar"), named(dr(S["tie"], .9 / f_ if not c.s["crowd"] else .9), "outfit_blazer_tie")]
        if "shirt" in ot:
            sh = make_shirt(c, S, tr); ti = long_tie(c, S, sh); cl = tuck(S["collar"], sh, dickey(S["collar"])); pk, bt = placket(c, cl, sh, ti); P += [named(belt, "outfit_shirt_belt"), named(bk, "outfit_shirt_buckle"), join("outfit_shirt", [dr(sh, .55), pk]), collar_of_shirt(named(dr(cl, .7), "outfit_shirt_collar")), named(ti, "outfit_shirt_tie"), bt]
        if "sweater" in ot:
            sw = make_sweater(c, S)
            if not pl:   # the ribs at wrists and neck keep all vertices, the shirt sits right under them
                free = np.ones(len(sw.co))
                for sd in "lr": A, B = c.H("lowerarm_" + sd), c.H("hand_" + sd); free[((sw.co - A) @ (B - A) / np.sum((B - A) ** 2) > .72) & (np.sign(sw.co[:, 0]) == (1 if sd == "l" else -1)) & (np.abs(sw.co[:, 0]) > .2)] = 0
                free[(sw.co[:, 2] > c.vz - .02) & (np.abs(sw.co[:, 0]) < .10)] = 0; sw = decimate(sw, .95 * f_, free)
            cl = tuck(S["collar"], sw, dickey(S["collar"]), .0095); cl = tuck(cl, sw, ~dickey(S["collar"]), .0055, 9, .03); ti = tuck(S["tie"], sw, None, .0030, 9, .09); cr = patch(c, "outfit_sweater_crest", sw, c.pocket[0], c.pocket[2] - .012, .054, .068, .0018, "fabric_crest")
            P += [named(sw, "outfit_sweater"), cr, named(join("x", [dr(cl, .7), tuck_cuffs(c, S["cuffs"], sw), yoke(c, .0025, "fabric_collar", (.95, .51))]), "outfit_sweater_collar"), named(dr(ti, .9) if c.s["crowd"] else ti, "outfit_sweater_tie")]
    if ot[0] not in ("teacher", "papa"): s = asset_piece(c, "clothes", "shoes03"); s.name = "shoes"; s.mat = "leather_shoes"; P.append(dr(s, .40))
    if not pl and id != "papa": P = merge(P)
    M = materials(c); O = []
    c.b.hide_render = True
    for p in P:
        if not p.faces: print("EMPTY", p.name); continue
        w = p.W; w[w < .004] = 0; ix = np.argsort(-w, 1)[:, 4:]; np.put_along_axis(w, ix, 0, 1); w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
        o = to_obj(c, p); o.data.materials.append(M[p.mat]); o.parent = c.rig; md = o.modifiers.new("Armature", 'ARMATURE'); md.object = c.rig; O.append(o)
        if "_blush" in p.D:
            v = p.D.pop("_blush")[:, 0]; ca = o.data.color_attributes.new("Color", 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set("color", np.stack([v, 0 * v, 0 * v, 0 * v + 1], 1).astype(np.float32).reshape(-1)); o.data.color_attributes.active_color = ca
        if p.D:
            o.shape_key_add(name="Basis")
            for k in c.D:
                if k in p.D: s = o.shape_key_add(name=k); s.value = 0; s.data.foreach_set('co', (p.co + p.D[k]).astype(np.float32).reshape(-1))
    O += add_hair(c); c.objs = O
    tri = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in O}; print("DBG", id, "sole z", {o.name: round(min(v.co.z for v in o.data.vertices), 4) for o in O if o.name in ("shoes", "outfit_trousers")}); print("TRIS", id, sum(tri.values()), tri, flush=True); return c
def light_body(c, b, rest):
    """the front of the face keeps every vertex; skull, ears, neck and hands are thinned to about `rest` triangles"""
    A = BASEV[b.orig]; face = (A[:, 2] > .72) & (A[:, 1] > 6.12) & (A[:, 1] < 7.85) & (np.abs(A[:, 0]) < .74); T = np.array([len(f) - 2 for f in b.faces]); pf = np.array([face[f].any() for f in b.faces]); n = T[pf].sum(); tot = T.sum()
    ear = np.zeros(len(BASEV), bool); ear[json.load(open(ROOT + "/assets-src/build/basegroups.json"))["ears"]] = True; free = np.where(face, 0, np.where(ear[b.orig], .35 if c.s["crowd"] else .06, 1)); q = decimate(b, (n + rest) / tot, free); print("BODY", c.id, "face", n, "of", tot, "->", sum(len(f) - 2 for f in q.faces)); return q

OPEN = dict(v_aa=1, v_oh=.75, v_dd=.35, v_ch=.35, v_ss=.25, v_ee=.3, v_ou=.4, v_th=.2, mouth_open=1, mouth_o=.7, mouth_wide=.4)
def teeth_fit(t):
    """slightly further back and narrower than the pack, so no tooth touches a lip or shows in the corner; lower row sinks a little more than the jaw"""
    r, _ = t.comps(); low = np.zeros(len(t.co), bool); C = {k: sorted({x for i in np.nonzero(r == k)[0] for x in t.faces[i]}) for k in set(r)}; m = {k: t.co[v, 2].mean() for k, v in C.items()}; big = max(C, key=lambda k: len(C[k])); mv = {k: np.abs(t.D["mouth_open"][v]).max() if "mouth_open" in t.D else 0 for k, v in C.items()}
    for k, v in C.items(): low[v] = mv[k] > .004 if k != big else np.abs(t.D["mouth_open"][v]).max(1) > .004   # gums are one shell for both rows
    t.co[:, 2] += np.where(low, -.0025, -.0040)
    t.co[:, 1] += TEETH_BACK; t.co[:, 0] *= .955
    for k, w in OPEN.items():
        if k in t.D: t.D[k] = t.D[k] + low[:, None] * np.array((0, .0008, -.0034)) * w
    return low

def thin_teeth(t, low, ratio):
    """each row on its own (they overlap when closed, so a joint decimation would mix their morphs); molars nobody sees are dropped"""
    fy = t.fc()[:, 1]; keep = fy < t.co[:, 1].min() + .043; out = []
    for want in (True, False): q = decimate(t.sub("teeth", [k and all(low[v] == want for v in f) for k, f in zip(keep, t.faces)]), ratio); out.append(q)
    a, b = out; j = join("teeth", out, "teeth"); j.D = {k: np.concatenate([a.D.get(k, np.zeros_like(a.co)), b.D.get(k, np.zeros_like(b.co))]) for k in {**a.D, **b.D}}; return j

def tongue_tip(t):
    """the visemes only carry the tongue with the jaw: low and back in open vowels, tip between the teeth for th, behind the upper ones for d t n l"""
    z0 = t.co[:, 2].min(); t.co[:, 2] = z0 + (t.co[:, 2] - z0) * .72; t.co[:, 1] += .004; h = (t.co[:, 2] - z0)[:, None]   # the pack's tongue fills the whole mouth
    y = t.co[:, 1]; w = np.clip((y.min() + .022 - y) / .022, 0, 1); w = (w * w * (3 - 2 * w))[:, None]
    for k, o in OPEN.items():
        if k in t.D and k not in ("v_th", "v_dd"): t.D[k] = t.D[k] + (np.array((0, .0045, -.0015)) - h * np.array((0, 0, .5))) * o
    for k, d in (("v_th", (0, -.0105, .0085)), ("v_dd", (0, -.006, .0105)), ("v_ss", (0, -.004, .004))):
        if "v_aa" in t.D: t.D[k] = t.D.get(k, np.zeros_like(t.co)) + w * np.array(d)

def collar_of_shirt(p): p.mat = "fabric_shirt_collar"; return p   # own material name, so that a recoloured shirt takes its collar along
def merge(P):
    """non-player: few draw calls, but the parts the game treats separately stay separate: jacket, tie (outfit_tie, fabric_tie), crest, shirt collar of shirt wearers; collar, cuffs and trousers of the others become outfit_uniform"""
    A = [p for p in P if p.mat in ("fabric_trousers", "fabric_collar")]; out = [named(p, "outfit_tie") if p.mat == "fabric_tie" else p for p in P if p not in A]; return out + ([join("outfit_uniform", A, "fabric_trousers")] if A else [])

def placket(c, col, sh, tie):
    """button placket from the collar to the belt, always behind the tie, so that the shirt is complete without it. Returns (strip, buttons)"""
    dk = dickey(col); sb, cb, tb = join("s", [sh, col.sub("d", dk)]).bvh(), col.sub("leaves", ~dk).bvh(), tie.bvh(); z1 = tie.co[:, 2].max() + .003; z0 = c.zb + .006; nz = 46; zs = np.linspace(z1, z0, nz); hit = lambda b, x, z: (lambda h: h.y if h else np.nan)(raycast_front(b, x, z)); prof = np.array([np.nanmin([hit(sb, x, z) for x in (-.016, -.008, 0, .008, .016)] + [9]) for z in zs]); prof[prof > 5] = np.nan; ok = ~np.isnan(prof); prof = np.interp(-zs, -zs[ok], prof[ok])
    top = zs > z1 - .10; T = np.nonzero(top)[0]; E = prof.copy()   # over the hollow of the throat the strip runs straight from the chest to the collar button
    front = np.nanmin([hit(cb, x, z1 - .012) for x in (-.03, -.02, .02, .03)] + [prof[0]]) + .004; prof[0] = min(prof[0], front)
    for i in T:
        for a_ in range(i):
            for b_ in range(i + 1, len(T) + 6): E[i] = min(E[i], prof[a_] + (prof[b_] - prof[a_]) * (i - a_) / (b_ - a_))
    E[0] = prof[0]; E = np.convolve(np.pad(E, 2, 'edge'), [.1, .2, .4, .2, .1], 'valid')
    def y_at(x, z, off):
        y = np.interp(-z, -zs, E) - off; t = [v for v in (hit(tb, x + d, z + e) for d in (-.006, 0, .006) for e in (-.006, 0, .006)) if v == v]; k = [v for v in (hit(cb, x + d, z) for d in (-.003, 0, .003)) if v == v]
        if t: y = max(y, max(t) + .0042)
        if k and z > z1 - .075: y = max(y, min(k) + .0012)
        return y
    xs = (-.0185, -.0165, -.006, .006, .0165, .0185); co = [[x, y_at(x, z, .0016 if abs(x) < .018 else -.004), z] for z in zs for x in xs]; n = len(xs); F = [[(j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1, j * n + i] for j in range(nz - 1) for i in range(n - 1)]; co = np.array(co)
    strip = Piece("placket", co, F, [[(.16 + .002 * (v % n), .965 - .0008 * (v // n)) for v in f] for f in F], near_w(sh, co), {}, "fabric_shirt"); co, F, W = [], [], []
    for z in [z1 - .020] + list(np.linspace(z1 - .088, z0 + .055, 5)):
        b0 = len(co); y = max(y_at(x, z, .0016) for x in (-.004, .004)) if z < z1 - .05 else y_at(0, z, .0016)
        for r, d in ((.0054, .0), (.0054, .0013), (.0040, .0019), (.0034, .0013)): co += [[r * math.cos(t), y - d, z + r * math.sin(t)] for t in np.linspace(0, 2 * math.pi, 10, False)]
        co.append([0, y - .0012, z]); F += [[b0 + q * 10 + t, b0 + q * 10 + (t + 1) % 10, b0 + (q + 1) * 10 + (t + 1) % 10, b0 + (q + 1) * 10 + t] for q in range(3) for t in range(10)] + [[b0 + 30 + t, b0 + 30 + (t + 1) % 10, b0 + 40] for t in range(10)]
    co = np.array(co); w = near_w(strip, co); w = np.array([w[(i // 41) * 41 + 40] for i in range(len(co))]); return strip, Piece("outfit_shirt_buttons", co, F, [[(.95, .51)] * len(f) for f in F], w, {}, "fabric_collar")

def weight_smooth(p, it=3, mask=None):
    """relax skin weights over the surface (and across coincident seam vertices) so that nothing tears when posed"""
    n = len(p.co); ng = [set() for _ in range(n)]; key = {}
    for f in p.faces:
        for i in range(len(f)): a, b = f[i], f[(i + 1) % len(f)]; ng[a].add(b); ng[b].add(a)
    for i, v in enumerate(p.co): key.setdefault(tuple(np.round(v, 4)), []).append(i)
    W = p.W.copy(); same = [g for g in key.values() if len(g) > 1]
    for _ in range(it):
        N = np.array([W[list(g)].mean(0) if g else W[i] for i, g in enumerate(ng)]); W = np.where((mask if mask is not None else np.ones(n, bool))[:, None], W * .5 + N * .5, W)
        for g in same: W[g] = W[g].mean(0)
    p.W = W; return p
def named(p, n): q = Piece(n, p.co.copy(), p.faces, p.uv, p.W.copy(), dict(p.D), p.mat); return q

def eye_piece(c):
    p = asset_piece(c, "eyes", "high-poly", True, 'head'); p.D = {}; r, cnt = p.comps(); fu = p.fuv(); cor = (fu[:, 0] > .85) & (fu[:, 1] < .12); print("EYE comps", cnt, cor.sum())
    q = p.sub("eyes", ~cor, "eyes"); return q

def materials(c):
    id = c.id; sfx = "suit_t" if id == "teacher" else "suit_" + c.s["sex"]; f = lambda n: (f"{CL}{n}_albedo.png", f"{CL}{n}_normal.png", f"{CL}{n}_orm.png")
    M = {"skin": pbr("skin", f"{SKINS}/{id}_albedo.png", f"{SKINS}/{id}_normal.png", f"{SKINS}/{id}_orm.png", nstr=.7), "brows": pbr("brows", f"{SKINS}/{id}_brow.png", alpha=True, rough=.8, spec=.2), "eyes": pbr("eyes", SKINS + "/eyes.png", rough=.06, spec=.6),
         "lashes": pbr("lashes", glob.glob(f"{DATA}/eyelashes/{c.s.get('lashes', 'eyelashes01' if c.s['sex'] == 'm' or id == 'teacher' else 'eyelashes04')}/*.png")[0], alpha=True, rough=.85, spec=.1),
         "teeth": pbr("teeth", SKINS + "/teeth.png", rough=.22), "tongue": pbr("tongue", color=(.20, .050, .046), rough=.5),
         "fabric_shirt": pbr("fabric_shirt", *f("shirt")), "fabric_sweater": pbr("fabric_sweater", *f("sweater")), "leather_shoes": pbr("leather_shoes", *f("shoes")), "leather_flats": pbr("leather_flats", color=(.035, .012, .016), rough=.38), "leather_belt": pbr("leather_belt", color=(.012, .010, .009), rough=.42),
         "metal_brass": pbr("metal_brass", color=(.62, .43, .17), rough=.28, metal=1), "fabric_crest": pbr("fabric_crest", *f("crest"), alpha="MASK")}
    for n in ("blazer", "trousers", "collar", "tie"): M["fabric_" + n] = pbr("fabric_" + n, *f(sfx))
    M["fabric_shirt_collar"] = pbr("fabric_shirt_collar", *f(sfx))
    for n in ("fabric_kurta",): M[n] = pbr(n, *f("kurta")) if os.path.exists(CL + "kurta_albedo.png") else pbr(n, color=(.6, .5, .4))
    if id == "papa": M["fabric_kurta"] = pbr("fabric_kurta", *f("kurta_m")); M["fabric_jacket"] = pbr("fabric_jacket", *f("jacket")); M["leather_flats"] = pbr("leather_flats", color=(.105, .043, .020), rough=.42)
    for k, m in M.items():
        if k in ("fabric_blazer", "fabric_trousers", "fabric_collar", "fabric_shirt_collar", "fabric_tie", "fabric_shirt", "fabric_crest") : add_metal(m)
    return M
def add_metal(m):
    nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); s = next((n for n in nt.nodes if n.type == 'SEPARATE_COLOR'), None)
    if s: nt.links.new(s.outputs['Blue'], bs.inputs['Metallic'])

def bind_hair(c, o):
    """delivered hair sits on the unfitted head: same offset as the head (strands on the shoulders follow the body). Long styles keep their head / neck_01 / spine_03 weights, normalised"""
    if c.hair == "delivered": P = np.array([v.co for v in o.data.vertices]); o.data.vertices.foreach_set("co", c.fit(P).astype(np.float32).reshape(-1)); o.data.update()
    nm = {g.index: g.name for g in o.vertex_groups}; W = [{nm[g.group]: g.weight for g in v.groups if nm[g.group] in c.bones and g.weight > .004} for v in o.data.vertices]; o.vertex_groups.clear(); G = {}
    for i, w in enumerate(W):
        w = w or {"head": 1.0}; t = sum(w.values())
        for n, x in w.items():
            if n not in G: G[n] = o.vertex_groups.new(name=n)
            G[n].add([i], x / t, 'REPLACE')
    if "beard" in o.name or "moustache" in o.name:   # follows mouth and jaw of the skin below it
        fv = np.nonzero((BASEV[:, 1] > 5.9) & (BASEV[:, 1] < 7.6) & (BASEV[:, 2] > .1) & (np.arange(len(BASEV)) < 13380))[0]; kd = KDTree(len(fv)); [kd.insert(Vector(c.V[i]), int(i)) for i in fv]; kd.balance(); co = np.array([v.co for v in o.data.vertices]); near = [kd.find_n(Vector(x), 5) for x in co]
        ix = np.array([[q[1] for q in r] for r in near]); w = np.array([[1 / (q[2] + .002) for q in r] for r in near]); w /= w.sum(1, keepdims=True); o.shape_key_clear() if o.data.shape_keys else None; o.shape_key_add(name="Basis")
        for k, d in c.D.items():
            m = (d[ix] * w[..., None]).sum(1)
            if k != "_blush" and np.abs(m).max() > 3e-4: y = o.shape_key_add(name=k); y.value = 0; y.data.foreach_set('co', (co + m).astype(np.float32).reshape(-1))

def thin(o, r):
    m = o.modifiers.new("d", 'DECIMATE'); m.ratio = r; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_move_to_index(modifier="d", index=0); bpy.ops.object.modifier_apply(modifier="d")

def add_hair(c):
    """delivered hair (assets-src/build/hair/{id}.blend: hair_*, glasses_*), else a placeholder from the pack"""
    f = f"{HAIR}/{c.id}.blend"; out = []
    if os.path.exists(f):
        with bpy.data.libraries.load(f, link=False) as (s, d): d.objects = [n for n in s.objects if n.startswith(("hair_", "glasses_"))]
        for o in d.objects:
            if o is None or o.type != 'MESH': continue
            bpy.context.collection.objects.link(o); o.data.name = o.name; w = o.matrix_world.copy(); o.parent = None; o.matrix_world = w; bpy.context.view_layer.update(); out.append(o)
        c.hair = "delivered"
    if not out and c.s.get("hair"):
        o, _ = load_mhclo(asset("hair", c.s["hair"]), c.b); o.name = o.data.name = "hair_placeholder"; o.data.materials.clear(); d = f"{DATA}/hair/{c.s['hair']}/"; p = sorted(glob.glob(d + "*diffuse*.png") or glob.glob(d + "*.png")); o.data.materials.append(pbr("hair_placeholder", p[0] if p else None, alpha=bool(p), rough=.55, color=(.02, .015, .012))); out = [o]; c.hair = "placeholder"
    for o in out:
        sh = [(k.name, None) for k in (o.data.shape_keys.key_blocks if o.data.shape_keys else [])]
        for m in list(o.modifiers): o.modifiers.remove(m)
        o.data.transform(o.matrix_world); o.matrix_world = Matrix(); bind_hair(c, o); o.parent = c.rig; md = o.modifiers.new("Armature", 'ARMATURE'); md.object = c.rig; o.hide_render = False; o.hide_viewport = False; o.hide_set(False)
        if c.id != 'player' and o.name.startswith('glasses_'):
            n = sum(len(p.vertices) - 2 for p in o.data.polygons); mx = 900 if c.s['crowd'] else 1250 if c.id == 'papa' else 1900
            if n > mx: thin(o, mx / n)
    print("HAIR", c.id, c.hair, [o.name for o in out]); return out

def hull_r(pts, ctr, ang):
    """radius of the convex hull of 2d points seen from ctr for every angle (0 = front, -y)"""
    d = np.stack([np.sin(ang), -np.cos(ang)], 1); q = pts - ctr; phi = np.linspace(0, 2 * np.pi, 180, False); n = np.stack([np.cos(phi), np.sin(phi)], 1); h = (q @ n.T).max(0); c = d @ n.T
    return np.where(c > 1e-3, h / np.maximum(c, 1e-3), 9).min(1)
def cut_sleeves(c, s):
    """clean armholes: one plane per side from the armpit (found on the mesh) to the shoulder point"""
    bv = s.bvh(); c.hole = {}; o = to_obj(None, s, raw=True); bm = bmesh.new(); bm.from_mesh(o.data)
    for sd, sg in (("l", 1), ("r", -1)):
        A = c.H("upperarm_" + sd); zp, xp = A[2] - .10, abs(A[0])
        for z in np.arange(A[2] - .28, A[2] - .03, .004):   # below the armpit a ray from the chest leaves the torso and then meets the inside of the sleeve
            xs, o_ = [], Vector((0, A[1], z))
            while len(xs) < 4:
                h = bv.ray_cast(o_, Vector((sg, 0, 0)), .5)[0]
                if h is None: break
                xs.append(abs(h.x)); o_ = h + Vector((sg * .0008, 0, 0))
            if len(xs) >= 2 and xs[0] < abs(A[0]) + .05: zp, xp = z, xs[0]
        P, T = np.array([sg * (xp + .002), 0, zp + .004]), np.array([sg * (abs(A[0]) - .006), 0, A[2] + .06]); d = (T - P) / np.linalg.norm(T - P); no = Vector((sg * d[2], 0, -sg * d[0])); no = no if no.x * sg > 0 else -no; c.hole[sg] = (P, np.array(no)); G = [f for f in bm.faces if f.calc_center_median().x * sg > .05 and f.calc_center_median().z > zp - .02]
        bmesh.ops.bisect_plane(bm, geom=G + list({e for f in G for e in f.edges}) + list({v for f in G for v in f.verts}), plane_co=Vector(P), plane_no=no); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().x * sg > .05 and f.calc_center_median().z > zp - .02 and (f.calc_center_median() - Vector(P)).dot(no) > 0], context='FACES'); print("ARMHOLE", sd, "armpit x z", round(xp, 3), round(zp, 3), "shoulder", A.round(3))
    bm.to_mesh(o.data); bm.free(); q = from_obj(o, s); r, _ = q.comps(); return q.sub(q.name, r == 0)

def papa(c, S, dr):
    """cream kurta to the knee, charcoal Nehru jacket with a band collar and small buttons, dark trousers, brown slip-ons"""
    tr, _, _ = make_trousers(c, S); N, HD = c.H("neck_01"), c.H("head")
    j = asset_piece(c, "clothes", "toigo_fisherman_sweater"); j.co += normals(j) * .003; loosen(c, [j], Piece("t", j.co.copy(), j.faces, j.uv, j.W), .85); level_hem(c, j, S, .112, .022); hem_follow(c, j, S["trousers"])
    ip = c.bones.index("pelvis"); cy = c.H("pelvis")[1]; f = np.clip(1 - (j.co[:, 1] - cy + .02) / .10, .35, 1)   # the jacket sits on the hips: only its back gives way a little when he sits
    for sd in "lr": it = c.bones.index("thigh_" + sd); m = j.W[:, it] * f; j.W[:, it] -= m; j.W[:, ip] += m
    full = Piece("f", j.co.copy(), j.faces, j.uv, j.W); j = cut_z(cut_sleeves(c, j), j.co[np.abs(j.co[:, 0]) < .3][:, 2].min() + .030, False)   # without the rolled knit hem
    # round neckline: everything of the knit collar goes, the band collar replaces it
    ax = lambda z: N + (HD - N) * (z - N[2]) / (HD[2] - N[2]); fc = j.fc(); rn = np.array([np.linalg.norm((p - ax(p[2]))[:2]) for p in fc]); sk = BVHTree.FromPolygons([Vector(v) for v in c.V[:13380]], [list(f.vertices) for f in c.b.data.polygons if max(f.vertices) < 13380])
    zb_ = np.array([N[2] - .012 + .020 * (1 + (p[1] - ax(p[2])[1]) / max(np.linalg.norm((p - ax(p[2]))[:2]), 1e-3)) / 2 for p in fc]); j = j.sub("jacket", ~(((rn < .076) & (fc[:, 2] > N[2] - .05)) | ((rn < .11) & (fc[:, 2] > zb_ + .016)))); na = 40; an = np.linspace(-math.pi, math.pi, na, False); jb = full.bvh()
    def neck(a, z): o = ax(z); h = sk.ray_cast(Vector(o), Vector((math.sin(a), -math.cos(a), 0)), .15)[0]; return np.linalg.norm((np.array(h) - o)[:2]) if h else .062
    base = np.array([N[2] - .012 + .020 * (1 - math.cos(a)) / 2 for a in an]); rr = np.array([max(neck(a, z + k) for k in (0, .012, .024, .036)) for a, z in zip(an, base)]); rr = np.convolve(np.concatenate([rr[-2:], rr, rr[:2]]), np.ones(5) / 5, 'valid')
    yk = yoke(c, .0075, "fabric_jacket", (.75, .70)); lay = join("lay", [j, yk]).bvh()
    def band(name, off, z0, z1, gap, mat, uvf):
        co, F, U = [], [], []; prof = [(.016, -.018), (.007, -.006), (.003, z0), (.0005, (z0 + z1) / 2), (0, z1), (-.0028, z1 - .0008), (-.0028, z0)]; m = len(prof)
        an_ = an + (math.pi / na if gap else 0); b_i, r_i = (np.interp(an_, np.append(an, math.pi), np.append(v, v[0])) for v in (base, rr))
        for k, aa in enumerate(an_):
            dip = .010 * math.exp(-((abs(aa) - math.pi / na) / .10) ** 2) if gap else 0
            for q, (o_, z) in enumerate(prof):
                r = r_i[k] + off + o_; zz = b_i[k] + z - (dip if 2 < q < 6 else 0); C = ax(zz); pt = Vector((C[0] + math.sin(aa) * r, C[1] - math.cos(aa) * r, zz))
                if q < 2 and gap:   # the foot of the collar lies on the jacket
                    h = lay.find_nearest(pt); nn = h[1] if h[1].dot(Vector((math.sin(aa), -math.cos(aa), .6))) > 0 else -h[1]; pt = h[0] + nn * (.0012 if q == 0 else .0022)
                elif q < 2: h = sk.find_nearest(Vector((C[0] + math.sin(aa) * (r_i[k] + .012), C[1] - math.cos(aa) * (r_i[k] + .012), b_i[k] - (.030 if q == 0 else .012)))); nn = h[1] if h[1].dot(Vector((math.sin(aa), -math.cos(aa), .3))) > 0 else -h[1]; pt = h[0] + nn * (.0035 if abs(aa) < .14 else -.004)
                co.append(list(pt))
        for k in range(na):
            k2 = (k + 1) % na
            if gap and an_[k] < 0 <= an_[k2]: continue
            for q in range(m - 1): f = [k * m + q, k2 * m + q, k2 * m + q + 1, k * m + q + 1]; F.append(f); U.append([uvf(k + (i // m != k), i % m) for i in f])
        co = np.array(co); return Piece(name, co, F, U, near_w(Piece("b", c.V[:13380], [], [], c.W[:13380]), co), {}, mat)
    jb_ = band("band", .0150, .000, .034, 1, "fabric_jacket", lambda k, q: (.52 + .011 * k, .62 + .008 * q)); kb = band("kband", .0075, .000, .041, 0, "fabric_kurta", lambda k, q: (.10 + .003 * k, .90 + .003 * q))
    zh = j.co[:, 2].min(); U = []
    for f in j.faces: n = np.cross(j.co[f[1]] - j.co[f[0]], j.co[f[2]] - j.co[f[0]]); bk = n[1] > 0; U.append([(np.clip((-j.co[v][0] if bk else j.co[v][0]) + .30, .004, .596) / .60 * .5 + (.5 if bk else 0), np.clip((j.co[v][2] - zh) / .80, .002, .998)) for v in f])
    j.uv = U; j.mat = "fabric_jacket"; bv = j.bvh(); co, F, UU = [], [], []; top = base[na // 2] - .030; W = []
    for i in range(5):   # small domed buttons on the front edge
        z = top - i * (top - zh - .115) / 4; h = raycast_front(bv, .006, z)
        if h is None: continue
        b0 = len(co)
        for r_, y_ in ((.0062, .0006), (.0062, -.0014), (.0044, -.0030)): co += [[h.x + r_ * math.cos(t), h.y + y_, z + r_ * math.sin(t)] for t in np.linspace(0, 2 * math.pi, 10, False)]
        co.append([h.x, h.y - .0034, z])
        for q in range(2): F += [[b0 + q * 10 + t, b0 + q * 10 + (t + 1) % 10, b0 + (q + 1) * 10 + (t + 1) % 10, b0 + (q + 1) * 10 + t] for t in range(10)]
        F += [[b0 + 20 + t, b0 + 20 + (t + 1) % 10, b0 + 30] for t in range(10)]
    co = np.array(co); UU = [[(.2, .5)] * len(f) for f in F]; W = near_w(j, co); btn = Piece("outfit_jacket_buttons", co, F, UU, np.array([W[(i // 31) * 31 + 30] for i in range(len(co))]), {}, "metal_brass")
    # sleeves of the kurta from the shirt mesh
    p = asset_piece(c, "clothes", "male_casualsuit01"); u = p.fuv(); iv = 1 - u[:, 1]; isl = p.islands(); mu = {k: u[isl == k, 0].mean() for k in set(isl)}; jeans = np.array([.40 < mu[k] < .65 for k in isl]); slim(c, p, "arm", 1.0, 1.0)
    ai = [i for i, n in enumerate(c.bones) if n.split("_")[0] in ("upperarm", "lowerarm", "hand")]; aw = p.W[:, ai].sum(1); sl = p.sub("sleeve", ~jeans & np.array([aw[f].max() > .04 for f in p.faces]), "fabric_kurta"); aw = sl.W[:, ai].sum(1); fb = full.bvh(); n = normals(sl)
    for i, x in enumerate(sl.co):   # inside the armhole the sleeve stays under the jacket
        P, no = c.hole[1 if x[0] > 0 else -1]; k = float(np.clip((.030 - (x - P) @ no) / .030, 0, 1))
        if k > 0: h = fb.find_nearest(Vector(x)); d = (Vector(x) - h[0]).dot(h[1]); sl.co[i] = x - np.array(h[1]) * max(0, d + .010) * k
    ins = np.array([(x - c.hole[1 if x[0] > 0 else -1][0]) @ c.hole[1 if x[0] > 0 else -1][1] for x in sl.co]); k = np.clip((.020 - ins) / .035, 0, 1)[:, None]; sl.W = sl.W * (1 - k) + near_w(full, sl.co) * k; weight_smooth(sl, 3); o = to_obj(None, sl, raw=True); bm = bmesh.new(); bm.from_mesh(o.data)
    for sg, (P, no) in c.hole.items():
        P = P - no * .016; G = [f for f in bm.faces if f.calc_center_median().x * sg > 0]; bmesh.ops.bisect_plane(bm, geom=G + list({e for f in G for e in f.edges}) + list({v for f in G for v in f.verts}), plane_co=Vector(P), plane_no=Vector(no)); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().x * sg > 0 and (f.calc_center_median() - Vector(P)).dot(Vector(no)) < 0], context='FACES')
    bm.to_mesh(o.data); bm.free(); sl = from_obj(o, sl); r_, _ = sl.comps(); sl = sl.sub("sleeve", np.isin(r_, (0, 1)))   # same movement as the jacket at the seam
    # skirt: front and back panel with side slits; they take the weights of the trousers, so they lie on the lap when he sits down
    t = tr; zt = zh + .05; zb = c.H("calf_l")[2] + .005; nz, nw = 16, 31; ps = []
    for side in (0, 1):
        ang = np.linspace(-1.60, 1.60, nw) + side * math.pi; co, prev = [], None; T = S["trousers"].co; T = T[np.abs(T[:, 0]) < .32]; q0 = T[np.abs(T[:, 2] - zh) < .04]; ctr = np.array([0, (q0[:, 1].min() + q0[:, 1].max()) / 2])
        for a_ in range(nz):
            k = a_ / (nz - 1); z = zt + (zb - zt) * k; r = hull_r(T[np.abs(T[:, 2] - z) < .03][:, :2], ctr, ang) + .017 + .004 * k; prev = r if prev is None else np.maximum(r, prev - .011); prev = np.convolve(np.pad(prev, 2, 'edge'), np.ones(5) / 5, 'valid'); r = prev + .005 * k * np.sin(ang * 8 + side * 2) + side * .003
            if z > zh - .01: r = np.minimum(r, prev - .012)
            co += [[ctr[0] + math.sin(b_) * r[i], ctr[1] - math.cos(b_) * r[i], z] for i, b_ in enumerate(ang)]
        F = [[a_ * nw + i, (a_ + 1) * nw + i, (a_ + 1) * nw + i + 1, a_ * nw + i + 1] for a_ in range(nz - 1) for i in range(nw - 1)]; co = np.array(co); q = Piece("skirt", co, F, [[(.375 + .325 * (v % nw) / (nw - 1), .95 - .88 * (v // nw) / (nz - 1)) for v in f] for f in F], near_w(S["trousers"], co), {}, "fabric_kurta"); ps.append(weight_smooth(q, 10))
    sh = asset_piece(c, "clothes", "toigo_ballet_flats"); sh.name = "shoes"; sh.mat = "leather_flats"
    return [named(dr(tr, .55), "outfit_trousers"), join("outfit_kurta", [dr(sl, .46), kb] + ps), join("outfit_jacket", [j, jb_, yk]), btn, named(dr(sh, .17), "shoes")]

def teacher(c, S, dr):
    """blazer over an ivory kurta with a zari hem, slim trousers and flats"""
    t = S["trousers"]; B = S["blazer"]; hem = B.co[np.abs(B.co[:, 0]) < .2][:, 2].min(); zt = hem + .06; zb = c.H("calf_l")[2] - .06; nz, na = 18, 33; ps = []; bl = {n: i for i, n in enumerate(c.bones)}
    for side in (0, 1):
        ang = np.linspace(-1.62, 1.62, na) + side * np.pi; co, W, prev = [], [], None
        for j in range(nz):
            k = j / (nz - 1); z = zt + (zb - zt) * k; q = t.co[np.abs(t.co[:, 2] - z) < .03]; q = q[np.abs(q[:, 0]) < .3][:, :2]; ctr = np.array([0, (q[:, 1].min() + q[:, 1].max()) / 2]) if j == 0 else ctr
            r = hull_r(q, ctr, ang) + .007 + .010 * k; 
            if z > hem - .012: g = B.co[(np.abs(B.co[:, 2] - max(z, hem + .015)) < .02) & (np.abs(B.co[:, 0]) < .27)][:, :2]; r = np.minimum(r, hull_r(g, ctr, ang) - .012)
            prev = r if prev is None else np.maximum(r, prev * (1 + .006)); prev = np.convolve(np.pad(prev, 2, 'edge'), np.ones(5) / 5, 'valid'); r = prev + .006 * k * np.sin(ang * 9 + side) + side * .002
            for i in range(na):
                x, y = ctr[0] + np.sin(ang[i]) * r[i], ctr[1] - np.cos(ang[i]) * r[i]; co.append([x, y, z]); w = np.zeros(len(c.bones)); l = np.clip(x / .16 + .5, 0, 1); l = l * l * (3 - 2 * l); pw = .85 * (1 - k) ** 1.6; w[bl["pelvis"]] = pw; w[bl["thigh_l"]] = (1 - pw) * l; w[bl["thigh_r"]] = (1 - pw) * (1 - l); W.append(w)
        F, U = [], []
        for j in range(nz - 1):
            for i in range(na - 1):
                f = [j * na + i, (j + 1) * na + i, (j + 1) * na + i + 1, j * na + i + 1]; F.append(f); U.append([((v % na) / (na - 1), 1 - (v // na) / (nz - 1)) for v in f])
        ps.append(Piece("kurta", np.array(co), F, U, np.array(W), {}, "fabric_kurta"))
    bz = join("outfit_blazer", [dr(S["blazer"], .62), dr(S["buttons"], .6)]); sh = asset_piece(c, "clothes", "toigo_ballet_flats"); sh.name = "shoes"; sh.mat = "leather_flats"; b = c.b; me = b.data; bv = sh.bvh(); F, U = [], []
    return [named(dr(t, .55), "outfit_trousers"), join("outfit_kurta", ps), bz, named(join("x", [dr(S["collar"], .7), tuck_cuffs(c, S["cuffs"], S["blazer"], .96)]), "outfit_blazer_collar"), named(dr(sh, .28), "shoes")]

# ------------------------------------------------------------------ poses, tests, export
def prot(rig, bone, axis, deg):
    b = rig.pose.bones[bone]; bpy.context.view_layer.update(); M = b.matrix.copy(); R = Matrix.Rotation(math.radians(deg), 4, axis); h = M.to_translation(); b.matrix = Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ M; bpy.context.view_layer.update()
def aim(rig, bone, d):
    b = rig.pose.bones[bone]; bpy.context.view_layer.update(); M = b.matrix.copy(); y = M.to_3x3() @ Vector((0, 1, 0)); q = y.rotation_difference(Vector(d).normalized()).to_matrix().to_4x4(); h = M.to_translation(); b.matrix = Matrix.Translation(h) @ q @ Matrix.Translation(-h) @ M; bpy.context.view_layer.update()
def reset(rig):
    for b in rig.pose.bones: b.matrix_basis = Matrix()
    bpy.context.view_layer.update()
def pose(rig, k):
    reset(rig)
    if k == "sit":
        for s, g in (("l", 1), ("r", -1)): aim(rig, "thigh_" + s, (.10 * g, -1, .02)); aim(rig, "calf_" + s, (.02 * g, .05, -1)); aim(rig, "foot_" + s, (.05 * g, -1, -.35)); aim(rig, "upperarm_" + s, (.28 * g, -.55, -1)); aim(rig, "lowerarm_" + s, (-.25 * g, -1, -.02)); aim(rig, "hand_" + s, (-.1 * g, -1, -.05))
    if k == "up":
        for s, g in (("l", 1), ("r", -1)): aim(rig, "clavicle_" + s, (1 * g, 0, .35)); aim(rig, "upperarm_" + s, (.55 * g, -.1, 1)); aim(rig, "lowerarm_" + s, (.1 * g, -.2, 1)); aim(rig, "hand_" + s, (.1 * g, -.1, 1))
    if k == "stand":
        for s, g in (("l", 1), ("r", -1)): aim(rig, "upperarm_" + s, (.16 * g, .02, -1)); aim(rig, "lowerarm_" + s, (.10 * g, -.22, -1)); aim(rig, "hand_" + s, (.0 * g, -.18, -1)); aim(rig, "thigh_" + s, (.05 * g, 0, -1)); aim(rig, "calf_" + s, (.02 * g, .05, -1))
def show(c, outfit=None, hair=None, glasses=False):
    hs = [o for o in c.objs if o.name.startswith("hair_")]
    for o in c.objs:
        n = o.name; v = True
        if n.startswith("outfit_") and not n.startswith("outfit_trousers") and len(c.s["outfits"]) > 1: v = n.startswith("outfit_" + (outfit or c.s["outfits"][0]))
        if n.startswith("hair_") and len(c.s["outfits"]) > 1: v = n == (hair or hs[0].name)
        if n.startswith("glasses_") and len(c.s["outfits"]) > 1: v = glasses
        o.hide_render = not v
def morph(c, **k):
    for o in c.objs:
        if o.data.shape_keys:
            for b in o.data.shape_keys.key_blocks[1:]: b.value = k.get(b.name, 0)

def align_rolls(rig):
    """same bone rolls as the player on every rig, because all share the clips of anims.glb (automatic rolls flip the toes of the female bodies)"""
    with bpy.data.libraries.load(f"{ROOT}/assets-src/build/heads/player.blend", link=False) as (s, d): d.armatures = list(s.armatures)
    ref = {b.name: b.matrix_local.to_3x3() for b in d.armatures[0].bones}
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    for b in rig.data.edit_bones:
        if b.name in ref: m = ref[b.name]; b.align_roll(m.col[1].rotation_difference(b.y_axis) @ m.col[2])
    bpy.ops.object.mode_set(mode='OBJECT')
    for a in d.armatures: bpy.data.armatures.remove(a)

def stature(c):
    """optional whole-person scale (spec headscale), then report the finished height, soles to crown"""
    k = c.s["headscale"]; M = Matrix.Scale(k, 4)
    if k != 1:
        for o in c.objs: o.data.transform(M, shape_keys=True); o.data.update()
        c.rig.data.transform(M)
    lo = min(v.co.z for o in c.objs if o.name == 'shoes' for v in o.data.vertices); hi = max(v.co.z for o in c.objs if o.name == 'body' for v in o.data.vertices); print("STATURE", c.id, round(hi - lo, 3), "target", c.s["stature"], "shoulder", round((c.H("upperarm_l") - c.H("upperarm_r"))[0], 3), flush=True)

def export(c):
    reset(c.rig); morph(c); align_rolls(c.rig); stature(c)
    for o in list(bpy.data.objects):
        if o not in c.objs and o is not c.rig: bpy.data.objects.remove(o)
    for o in bpy.data.objects: o.hide_render = False
    MATS["skin"]["double"] = MATS["eyes"]["double"] = MATS["leather_belt"]["double"] = False
    if c.hair == "placeholder": MATS.pop("hair_placeholder", None)
    json.dump(MATS, open(f"{GLB}/{c.id}.mats.json", "w"))
    for n in MATS:   # images are attached by optimize.mjs
        m = bpy.data.materials.get(n)
        if m: m.node_tree.nodes.clear(); nt = m.node_tree; nt.links.new(nt.nodes.new('ShaderNodeBsdfPrincipled').outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    c.rig.location.z = -min(v.co.z for o in c.objs if o.name == 'shoes' for v in o.data.vertices); bpy.context.view_layer.update()   # soles on the floor
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=f"{GLB}/{c.id}.glb", export_format='GLB', use_selection=True, export_yup=True, export_animations=False, export_skins=True, export_influence_nb=4, export_morph=True, export_morph_normal=True, export_tangents=False, export_image_format='AUTO', export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_materials='EXPORT')
    print("EXPORTED", c.id, os.path.getsize(f"{GLB}/{c.id}.glb") // 1024, "KB", flush=True)

def tests(c, d, a):
    studio((420, 560), samples=16); os.makedirs(d, exist_ok=True); H = c.H("head"); top = H[2] + .2; Z = top / 2; id = c.id; f = lambda n: f"{d}/{id}_{n}.png"; hd = (0, H[1] - .05, H[2] + .045)
    for of in c.s["outfits"]:
        show(c, of); tg = "" if len(c.s["outfits"]) == 1 else "_" + of
        pose(c.rig, "stand"); shoot(f("body" + tg), (0, 0, Z), 18, 5.6); shoot(f("bust" + tg), (0, 0, H[2] - .13), 14, 1.75)
        if 'full' in a:
            shoot(f("back" + tg), (0, 0, Z), 200, 5.6); pose(c.rig, "sit"); shoot(f("sit" + tg), (0, -.2, Z * .98), 48, 4.6); shoot(f("sitf" + tg), (0, -.2, H[2] - .25), 10, 2.8); pose(c.rig, "up"); shoot(f("up" + tg), (0, 0, Z * 1.45), 14, 4.2)
    if 'face' in a:
        pose(c.rig, "stand"); show(c)
        for n, m in (("neutral", {}), ("blink", dict(blink_l=1, blink_r=1)), ("smile", dict(smile=1)), ("open", dict(mouth_open=1)), ("o", dict(mouth_o=1)), ("wide", dict(mouth_wide=1)), ("browup", dict(brow_up=1)), ("browdn", dict(brow_down=1)), ("frown", dict(frown=1)), ("squint", dict(squint=1)), ("half", dict(blink_l=.5, blink_r=.5, smile=.6))): morph(c, **m); shoot(f("m_" + n), hd, 12, .72)
        morph(c)

if __name__ == "__main__":
    a = argv(); ids = list(SPEC) if a[0] == 'all' else a[0].split(',')
    for i in ids:
        c = build(i, a)
        if 'test' in a: tests(c, a[a.index('test') + 1], a)
        if 'save' in a: export(c)
