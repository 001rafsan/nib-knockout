"""Reactions while playing, winning and losing. python3 tools/animation/build_react.py [clip ...]
Every seated clip starts from the sit_ready pose, so they cut together. Desk: top 0.75 m, near edge 0.25 m ahead of the hips."""
from build_story import *
one = lambda n: np.ones(n)
EDGE_Y = -.25
def wrist(c, sd):   # flexion (+ to the palm) and deviation (+ to the thumb) in degrees, seen from the hand
    v = c.A[:, I['lowerarm' + sd], :, 0]; H = c.A[:, I['hand' + sd]]; f = np.einsum('tij,ti->tj', H, v); r = f[:, 2] * (1 if sd == '_r' else -1); return np.degrees(np.arctan2(-f[:, 1], f[:, 0])), np.degrees(np.arcsin(np.clip(-r, -1, 1)))
def wristfix(c, sd, lim=(-48, 57, -28, 19)):   # turn the hand back inside human limits
    for _ in range(3):
        f, d = wrist(c, sd); ef = np.clip(f, lim[0], lim[1]) - f; ed = np.clip(d, lim[2], lim[3]) - d
        if max(abs(ef).max(), abs(ed).max()) < .3: break
        ef, ed = smooth(ef, 1.2), smooth(ed, 1.2); H = c.A[:, I['hand' + sd]]; s = 1 if sd == '_r' else -1; M = axang_t(H[..., 2], ef) @ axang_t(H[..., 1], -s * ed)
        for b in range(rig.n):
            if rig.names[b].endswith(sd) and any(k in rig.names[b] for k in ('hand', 'thumb') + FN): c.A[:, b] = M @ c.A[:, b]
    return c
def desk_pen(c, sets=('hand', 'fore'), step=2, r=.0015):   # how far skin sits inside the desk top, per side and frame
    R, P = sample(c, step); out = {}
    for sd in ('_l', '_r'):
        k = np.flatnonzero(np.any([rig.vs[s + sd] for s in sets], 0)); V_ = rig.skin(R, P, k); inn = (V_[..., 1] < EDGE_Y) & (V_[..., 1] > -.80) & (V_[..., 2] > DESK - .13); out[sd] = np.where(inn, DESK + r - V_[..., 2], 0).max(1).clip(0)
    return out
def elbowclear(c, sd):   # swing the elbow out, no more than needed, so that the forearm lies on the desk or passes over its edge
    P = c.pos(); a, e, h = P[:, I['upperarm' + sd]], P[:, I['lowerarm' + sd]], P[:, I['hand' + sd]]; ax = nrm(h - a) * (-1 if sd == '_r' else 1); G = np.radians(np.concatenate([np.arange(0, 124, 4), -np.arange(4, 60, 4)])); need = np.zeros((len(G), c.n))
    for q, g in enumerate(G):
        E_ = a + np.einsum('tij,tj->ti', axang(ax, np.full(c.n, g)), e - a)
        for t in (0., .12, .25, .4, .55, .7, .85):
            p = lerp(E_, h, np.full(c.n, t)); r = .046 - .014 * t; need[q] = np.maximum(need[q], np.where((p[:, 1] < EDGE_Y + r * .7) & (p[:, 2] > DESK - .22), DESK + r - p[:, 2], 0))
        need[q] = np.maximum(need[q], 0) + abs(g) * .006 + np.maximum(0, E_[:, 2] - a[:, 2] + .05) * .6
    g = G[need.argmin(0)]; g = np.where(np.abs(g) < .01, 0, g); swivel(c, sd, smooth(g, 2.2)); return c
def deskclear(c, sides=('_l', '_r'), it=3):
    for _ in range(it):
        for sd in sides: elbowclear(c, sd)
        d = desk_pen(c, ('hand',))
        for sd in sides:
            z = up(d[sd][:, None], 2, c.n)[:, 0]
            if z.max() > .0015: z = np.max([np.roll(z, q) for q in (-1, 0, 1)], 0); shift_wrist(c, sd, O(smooth(z, 1.), 0, 0, 1.1))
    return c
READY = {}
def ready(n, fem=False):
    """forearms on the desk edge, a little weight on the elbows, right hand free for the pen"""
    if fem not in READY:
        c = rep('sit_desk_f' if fem else 'sit_desk', 5); bones_rot(c, {'spine_01': V(3, 0, 0), 'spine_02': V(3, 0, 0), 'spine_03': V(2, 0, 0) if fem else V(0, 0, 0), 'neck_01': V(2, 0, 0), 'head': V(4, 0, 0), 'clavicle_l': V(0, 0, -2), 'clavicle_r': V(0, 0, 2)}); legs(c); z = DESK + .032
        if fem: arm(c, '_l', V(.090, -.360, z), (-.80, -.60, 0), (0, -.05, -1.), (.75, .45, -.30), RELAX); arm(c, '_r', V(-.135, -.385, z), (.42, -.90, 0), (.28, 0, -.95), (-.75, .45, -.30), RELAX)
        else: arm(c, '_l', V(.095, -.400, z), (-.88, -.46, 0), (0, -.05, -1.), (.80, .35, -.35), RELAX); arm(c, '_r', V(-.150, -.455, z), (.30, -.95, 0), (.25, 0, -.96), (-.85, .35, -.35), RELAX)
        deskclear(c); READY[fem] = Clip(c.A[:1], c.root[:1], {'pelvis_seat_z': round(float(c.root[0, 2]), 4)})
    q = READY[fem]; return pin(Clip(q.A.repeat(n, 0), q.root.repeat(n, 0), dict(q.meta)))
class Act:
    """a pose track whose hands stay planted where the ready pose has them until arm() takes them away"""
    def __init__(s, n, fem=False, base=None): s.c = ready(n, fem) if base is None else base; s.n = n; P = s.c.pos(); s.p = {k: P[:, I['hand' + k]].copy() for k in ('_l', '_r')}; s.H = {k: s.c.A[:, I['hand' + k]].copy() for k in s.p}; s.e = {k: P[:, I['lowerarm' + k]].copy() for k in s.p}
    def body(s, spec, root=None, plant=('_l', '_r')):
        if root is not None: s.c.root = s.c.root + root
        bones_rot(s.c, spec); legs(s.c)
        for k in plant: P = s.c.pos(); a = P[:, I['upperarm' + k]]; e = s.e[k] - a; g = s.p[k].copy(); hz = g - a; dz = hz[:, 2].copy(); hz[:, 2] = 0; r = np.linalg.norm(hz, axis=1); lim = np.sqrt(np.maximum((.965 * rig.arm) ** 2 - dz ** 2, .01)); g[:, :2] = (a + hz * smooth(np.minimum(1, lim / r), 1.)[:, None])[:, :2]; hand_to(s.c, k, s.H[k], g, None, pole=nrm(e)); retwist(s.c, k)   # the hand slides back rather than stretch
        return s
    def done(s, loop=False, clear=True, **meta):
        c = s.c
        if clear: deskclear(c)
        for k in ('_l', '_r'): wristfix(c, k)
        legs(c); c.meta.update(meta); return (close(c) if loop else c), loop
def chest_pt(c, up, fwd, right): A = c.A[:, I['spine_03']]; return c.pos()[:, I['spine_03']] + np.einsum('tij,tj->ti', A, np.stack([bc([u], c.n)[:, 0] if np.ndim(u) == 0 else u for u in (up, fwd, -np.asarray(right, float))], 1))
LU, LF = rig.arm - np.linalg.norm(rig.off[I['hand_l']]), np.linalg.norm(rig.off[I['hand_l']])
def prop(c, sd, ex, wx, wy):   # elbow planted on the desk at x = ex, wrist above it at (wx, wy): returns the wrist and the elbow direction
    S_ = c.pos()[:, I['upperarm' + sd]]; ez = DESK + .049; dx, dz = ex - S_[:, 0], ez - S_[:, 2]; ey = np.minimum(S_[:, 1] - np.sqrt(np.maximum(LU ** 2 - dx ** 2 - dz ** 2, .0004)), EDGE_Y - .045); E_ = np.stack([ex + 0 * ey, ey, ez + 0 * ey], 1); hx, hy = wx - ex, wy - ey; W = np.stack([wx + 0 * ey, wy + 0 * ey, ez + np.sqrt(np.maximum(LF ** 2 - hx ** 2 - hy ** 2, .0025))], 1); return W, nrm(E_ - S_)
K = lambda n, *ks, sig=1.4: key(n, list(ks), sig)
FACE = ('neck_01', 'head')
def osc(n, period, a, b, ramp=5): return np.sin(2 * np.pi * (np.arange(n) - a) / period) * key(n, [(a - 1, 0), (a + ramp, 1), (b - ramp, 1), (b, 0)], 1.)

# ---------------------------------------------------------------- in play
def sit_ready(fem=False):
    n = 165 if fem else 180; m = n + 1; a = Act(m, fem); t = 2 * np.pi * np.arange(m) / n; br = np.sin(3 * t); sw = np.sin(t + .4); lk = pkey(n, [(0, 0), (n * .28, 0), (n * .36, 1), (n * .58, 1), (n * .68, 0)], 2.4)     # own pen, then the other one
    a.body({'pelvis': O(sw, 0, .6, .5), 'spine_01': -O(br, .3, 0, 0), 'spine_02': O(sw, 0, .8, -.6) - O(br, .6, 0, 0), 'spine_03': O(sw, 0, .8, -.4) - O(br, .8, 0, 0) + O(lk, .8, 0, 0), 'neck_01': O(lk, -2, 1, 0) + O(br, .5, 0, 0), 'head': O(lk, -5, 3, 0) + O(sw, .5, 2.2, 1.2) + O(br, .4, 0, 0), 'clavicle_l': -O(br, 0, 0, .7), 'clavicle_r': O(br, 0, 0, .7)}, O(sw, .005, 0, 0)); f = np.arange(m)
    tap = sum(np.exp(-.5 * ((f - x) / 2.0) ** 2) for x in ((26, 35, 118, 126, 134) if not fem else (40, 47, 54, 130))); dr = lambda q: sum(np.exp(-.5 * ((f - x - q * 2.6) / 2.4) ** 2) for x in ((84,) if not fem else (100,)))
    fingers(a.c, '_r', {'index': np.outer(one(m), [14, 20, 12, 2]) - O(tap, 11, 3, 0, 0), 'middle': np.outer(one(m), [18, 24, 14, 0]) - O(tap, 2, 0, 0, 0)}); fingers(a.c, '_l', {k: np.outer(one(m), np.array(RELAX[k][0])) - O(dr(q), 10, 3, 0, 0) for q, k in enumerate(('pinky', 'ring', 'middle', 'index'))}); return a.done(True)
def sit_ready_f(): return sit_ready(True)
def sit_watch():
    n = 49; a = Act(n); w = K(n, (1, 0), (14, 1), (48, 1.06), sig=2.); tr = K(n, (4, 0), (20, 1), (30, .75), (48, .8), sig=1.8); hold = K(n, (3, 0), (11, 1), (42, 1), (48, .85))
    a.body({'pelvis': O(w, 3, 0, 0), 'spine_01': O(w, 4, 0, 0), 'spine_02': O(w, 4, 1, 0), 'spine_03': O(w, 3, 1, 0) - O(hold, 1.5, 0, 0), 'neck_01': O(w, 1, 0, 0) + O(tr, -3, 4, 0), 'head': O(w, -5, 0, 0) + O(tr, -5, 9, -2), 'clavicle_l': O(hold, 0, 0, -6), 'clavicle_r': O(hold, 0, 0, 7)}, O(w, 0, -.012, .002)); fl = K(n, (6, 0), (15, 1), (48, .9))
    fingers(a.c, '_l', {k: np.array(RELAX[k]) + O(fl, 14, 16, 8, 0) for k in FN}); fingers(a.c, '_r', {k: np.array(RELAX[k]) + O(fl, 8, 10, 6, 0) for k in FN}); return a.done(hold_seconds=[.47, 1.6])
def sit_flinch():
    n = 28; a = Act(n); k = K(n, (0, 0), (4, 1.), (7, .82), (13, .35), (20, -.08), (27, 0), sig=.7); h = K(n, (1, 0), (5, 1.), (9, .8), (16, .25), (23, 0), sig=.7); s = K(n, (0, 0), (4, 1), (10, .75), (19, .12), (27, 0), sig=.7)
    a.body({'pelvis': O(k, -2, 0, 0), 'spine_01': O(k, -3, -1, 0), 'spine_02': O(k, -4, -2, 1), 'spine_03': O(k, -4, -3, 1), 'neck_01': O(h, -2, -4, 2), 'head': O(h, 5, -9, 5), 'clavicle_l': O(s, 0, 0, -11), 'clavicle_r': O(s, 0, 0, 14)}, O(k, 0, .010, 0)); u = np.clip(K(n, (1, 0), (5, 1), (9, .85), (20, 0), sig=.7), 0, 1.1)
    arm(a.c, '_r', V(-.185, -.375, DESK + .115), (.22, -.90, .36), (.40, -.30, -.86), (-.80, .45, -.40), {'index': [[-4, 8, 6, 9]], 'middle': [[0, 10, 6, 0]], 'ring': [[4, 14, 8, 5]], 'pinky': [[2, 14, 8, 10]], 'thumb': [[-14, -14, -8, 0, 0]]}, u, arc=(0, 0, .01)); return a.done(peak_seconds_react=.15)
def sit_relief():
    n = 55; a = Act(n); inh = K(n, (0, 0), (8, 1), (14, 1), (24, -.35), (40, 0), sig=1.2); ex = K(n, (9, 0), (24, 1), (38, .8), (54, 0), sig=1.8); hd = K(n, (4, 0), (12, -.4), (25, 1), (36, .8), (50, 0), sig=1.6)
    a.body({'pelvis': O(ex, -2, 0, 0), 'spine_01': O(ex, -3, 0, 0), 'spine_02': O(ex, 1, 0, 1) - O(inh, 2, 0, 0), 'spine_03': O(ex, 3, 0, 1) - O(inh, 3, 0, 0), 'neck_01': O(hd, 4, 0, 1), 'head': O(hd, 7, -4, 4), 'clavicle_l': -O(inh, 0, 0, 9), 'clavicle_r': O(inh, 0, 0, 9)}, O(ex, 0, .012, 0)); w = K(n, (3, 0), (17, 1), (35, 1), (53, 0), sig=1.6); pat = K(n, (17, 0), (21, 1), (25, 0), (29, 1), (33, 0), sig=.8)
    arm(a.c, '_r', chest_pt(a.c, .150, .198 + .016 * pat, .010), (.90, -.10, .34), (.10, .97, -.12), (-1., -.30, -.55), FLAT, w, local=V(.085, .012, 0), arc=(-.05, -.09, .03), mid=((.55, -.72, .30), (.60, .35, -.6))); return a.done(hold_seconds=[.57, 1.17])
def sit_tense():
    n = 147; m = n + 1; a = Act(m); t = 2 * np.pi * np.arange(m) / n; br = np.sin(4 * t); sw = np.sin(t); f = np.arange(m); gl = pkey(n, [(0, 0), (55, 0), (66, 1), (92, 1), (106, 0)], 2.)
    a.body({'pelvis': O(one(m), 3, 0, 0), 'spine_01': O(one(m), 3, 0, 0), 'spine_02': O(one(m), 3, 0, 0) - O(br, .5, 0, 0) + O(sw, 0, 1, 0), 'spine_03': O(one(m), 3, 0, 0) - O(br, .7, 0, 0), 'neck_01': O(gl, -2, 3, 0), 'head': O(one(m), -3, 0, 0) + O(gl, -3, 7, -2) + O(sw, .5, 1.5, 1), 'clavicle_l': O(one(m), 0, 0, -7) - O(br, 0, 0, .8), 'clavicle_r': O(one(m), 0, 0, 7) + O(br, 0, 0, .8)}, V(0, -.012, 0) + O(sw, .004, 0, 0))
    hy = head_pt(a.c, -.10, .01, 0)[:, 1]; pr = pkey(n, [(0, 0), (20, 1), (34, .2), (80, .1), (100, 1), (118, 0)], 2.)
    mz = head_pt(a.c, -.075, 0, 0)[:, 2].mean() - .128; ex = min(np.arange(.14, .36, .005), key=lambda x: abs(prop(a.c, '_r', -x, -.042, hy - .012)[0][:, 2].mean() - mz)); WR, eR = prop(a.c, '_r', -ex, -.042, hy - .012); WL, eL = prop(a.c, '_l', ex + .012, .050, hy - .028); a.c.meta['bend_k'] = round(float(ex), 3); arm(a.c, '_r', WR, (.38, .22, .90), (.90, -.10, -.34), eR, {k: np.outer(one(m), [58, 62, 30, 0]) + O(pr, 5, 6, 3, 0) for k in FN} | {'thumb': [[20, 6, 6, 8, 14]]}); arm(a.c, '_l', WL, (-.34, .18, .92), (-.92, -.12, -.28), eL, {k: np.outer(one(m), [50, 56, 28, 0]) + O(pr, 6, 6, 3, 0) for k in FN} | {'thumb': [[16, 4, 4, 8, 12]]})
    h = .5 - .5 * np.cos(2 * np.pi * f / 7.); feet(a.c, (0, 0, 0), O(h, 0, -.006, .030) + V(.0, .030, .012), pr=6 + 13 * h); return a.done(True, clear=False)

# ---------------------------------------------------------------- results, seated
def sit_win():
    n = 91; a = Act(n); up_ = K(n, (0, 0), (3, -.12), (11, 1), (15, 1), sig=.9); pull = K(n, (13, 0), (19, 1), (36, .92), (50, 0), sig=.8); sh = osc(n, 5.5, 19, 33, 3) * .6; bk = K(n, (36, 0), (56, 1), (90, 1), sig=2.4); pt = K(n, (40, 0), (54, 1.04), (59, 1), (90, 1), sig=1.2); bob = K(n, (54, 0), (58, 1), (63, 0), (68, .7), (73, 0), sig=.8)
    a.body({'pelvis': O(pull, 1, 0, 0) + O(bk, -4, 2, 0), 'spine_01': O(up_ * (1 - pull) * (1 - bk), -3, 0, 0) + O(pull, 1, -2, -1) + O(bk, -5, 1, 0), 'spine_02': O(pull, 3, -4, -2) + O(bk, -4, 2, 1), 'spine_03': O(pull, 3, -5, -2) + O(sh, .7, 0, 0) + O(bk, -3, 3, 1), 'neck_01': O(pull, -3, 4, 0) + O(bk, -1, -1, 2), 'head': O(pull, -5, 5, 4) + O(sh, .8, 0, 0) + O(bk, -1, -3, 6) + O(bob, 3, 0, 0), 'clavicle_r': O(pull, 0, 0, 8), 'clavicle_l': O(pull, 0, 0, -6)}, O(pull, 0, 0, -.002) + O(bk, 0, .020, 0))
    c = a.c; P = c.pos()[:, I['upperarm_r']]; p1 = V(-.150, -.455, 1.060) + 0 * P; p2 = P + V(-.040, -.200, -.050) + O(sh, 0, 0, .006); w1 = np.clip(up_, -.1, 1); g = lerp(p1, p2, np.clip(pull, 0, 1)); tk = np.clip(1 - K(n, (36, 0), (48, 1), sig=1.), 0, 1)
    F1 = nrm(V(.10, -.55, .83) + 0 * P); F2 = nrm(V(.34, -.80, .50) + 0 * P); arm(c, '_r', g, nrm(lerp(F1, F2, np.clip(pull, 0, 1))), nrm(V(.80, .50, .15) + 0 * P), nrm(lerp(np.tile(nrm(V(-.55, .2, -.9)), (n, 1)), np.tile(nrm(V(-.45, .95, -.35)), (n, 1)), np.clip(pull, 0, 1))), FIST, w1, wf=K(n, (2, 0), (9, 1)), arc=(-.02, 0, 0))
    q = c.pos()[:, I['upperarm_r']]; arm(c, '_r', q + V(.060, -.385, .035) + O(bob, 0, -.012, -.022), nrm(V(.16, -.98, -.02) + O(bob, 0, 0, -.16)), (.55, .0, -.84), (-.70, .30, -.75), {'index': [[2, 4, 2, 0]], 'middle': [[58, 66, 34, 0]], 'ring': [[66, 72, 38, 0]], 'pinky': [[70, 74, 38, 0]], 'thumb': [[34, 2, 8, 10, 24]]}, np.clip(pt, 0, 1.04), arc=(-.04, .02, -.02))
    L = K(n, (12, 0), (18, 1), (34, 1), (50, 0)); fingers(c, '_l', {k: np.array(RELAX[k]) + O(L, 42, 50, 26, 0) for k in FN}); return a.done(pull_seconds=.63, point_seconds=1.85, hold_from=2.5)
def sit_win_f():
    n = 85; a = Act(n, True); g = K(n, (0, 0), (9, 1), (84, 1), sig=1.2); ck = [16, 24, 32]; f = np.arange(n); gap = .062 * np.clip(1 - sum(np.exp(-.5 * ((f - x) / 1.5) ** 2) for x in ck), 0, 1) * K(n, (8, .6), (13, 1), (34, 1), (42, 0)); b = sum(np.exp(-.5 * ((f - x - 1) / 2.2) ** 2) for x in ck); end = K(n, (38, 0), (56, 1), (84, 1), sig=2.); lg = osc(n, 9, 44, 76, 8) * .8
    a.body({'pelvis': O(g, -2, 0, 0) + O(end, 0, 2, 1), 'spine_01': O(g, -3, 0, 0), 'spine_02': O(g, -2, 0, 0) + O(b, 1.5, 0, 0) + O(end, 1, 2, 2), 'spine_03': O(g, -1, 0, 0) + O(b, 2, 0, 0) + O(lg, .8, 0, 0) + O(end, 2, 1, 2), 'neck_01': O(end, 2, 3, 4), 'head': O(g, -4, 0, 0) + O(b, 3, 0, 0) + O(lg, 1.2, 0, 0) + O(end, 4, 4, 9), 'clavicle_l': O(g * .7 + end * .6 + b * .3, 0, 0, -9), 'clavicle_r': O(g * .7 + end * .6 + b * .3, 0, 0, 9)}, O(b, 0, 0, .012) + O(g, 0, .012, 0))
    c = a.c; ch = head_pt(c, -.165, .035, .0); ph = O(end, 0, 0, 1)
    for sd, s in (('_r', -1), ('_l', 1)): arm(c, sd, ch + V(s * .014, -.050, -.045 + .006 * s) + O(gap, s, 0, 0) + ph * .012, nrm(V(-s * .02, -.34, .94) + O(end, -s * .05, .14, 0) + O(gap, -s * 1.2, 0, 0)), nrm(V(-s, .04, .02) + 0 * ch), (s * .62, .20, -1.), {'index': [[10, 12, 6, 2]], 'middle': [[10, 12, 6, 0]], 'ring': [[14, 16, 8, 0]], 'pinky': [[18, 18, 9, 1]], 'thumb': [[-2, 0, 0, 2, 4]]}, g, local=V(.062, .014, 0), arc=(s * .02, -.03, 0))
    return a.done(clap_seconds=[round(x / 30, 2) for x in ck], hold_from=1.9)
def sit_win_cool():
    n = 91; a = Act(n); w = K(n, (0, 0), (4, -.05), (26, 1.05), (34, 1), (90, 1), sig=2.); op = K(n, (6, 0), (26, 1.08), (32, 1), (50, 1), (70, .55), (90, .5), sig=1.8); sg = K(n, (18, 0), (29, 1), (40, .9), (54, 0), sig=1.6); hd = K(n, (20, 0), (36, 1), (90, .8), sig=2.); nod = osc(n, 15, 56, 82, 6)
    a.body({'pelvis': O(w, -7, 0, 0), 'spine_01': O(w, -6, 0, 1), 'spine_02': O(w, -4, 0, 1), 'spine_03': O(w, -2, 0, 1), 'neck_01': O(w, 4, 0, 0) + O(hd, 0, -3, 4), 'head': O(w, 6, 0, 0) + O(hd, -3, -6, 8) + O(nod, 2.2, 0, 0), 'clavicle_l': O(sg, 0, 0, -11), 'clavicle_r': O(sg, 0, 0, 13)}, O(w, 0, .035, 0)); c = a.c
    for sd, s, d in (('_r', -1, 0), ('_l', 1, 3)):
        o = np.roll(op, d); o[:d] = 0; P = c.pos()[:, I['upperarm' + sd]]; q = np.clip((o - .5) / .5, 0, 1); g = lerp(P + V(.150 * s, -.300, -.150), P + V(.235 * s, -.285, -.095), q); arm(c, sd, g, nrm(V(.52 * s, -.82, .14) + O(q, .12 * s, 0, .08)), nrm(V(-.22 * s, -.10, .95) + 0 * P), (.42 * s, .60, -.85), {'index': [[6, 12, 8, 3]], 'middle': [[12, 18, 10, 0]], 'ring': [[18, 22, 12, 0]], 'pinky': [[20, 24, 12, -2]], 'thumb': [[-8, 2, -4, 4, 6]]}, np.clip(o * 2, 0, 1), arc=(.02 * s, -.02, .03), mid=((.10 * s, -.95, .05), (-1. * s, 0, 0)))
    return a.done(open_seconds=.9, hold_from=2.4)
def sit_lose():
    n = 97; b = K(n, (0, 0), (4, .1), (17, 1), (32, 1), (46, 0), sig=1.6); s = K(n, (34, 0), (58, 1), (96, 1.05), sig=2.6); h = K(n, (6, 0), (20, 1), (33, 1.04), (46, 0), sig=1.6); r = osc(n, 21, 62, 90, 6); k = .7; F, N = (.72, -.12, -.52), (-.16, -.98, -.14)
    for _ in range(9):
        a = Act(n); q = s * k; a.body({'pelvis': O(b, -4, 0, 0) + O(q, 3, 0, 0), 'spine_01': O(b, -5, 0, 0) + O(q, 7, 0, 1), 'spine_02': O(b, -5, 0, 0) + O(q, 9, -2, 1), 'spine_03': O(b, -4, 0, 0) + O(q, 9, -2, 1), 'neck_01': O(h, -14, 2, 0) + O(s, 9, -2, 1), 'head': O(h, -27, 3, 4) + O(s, 12, -4, 4) + O(r, 0, 2.5, 0), 'clavicle_l': O(b, 0, 0, 3) + O(s, 0, 0, -3), 'clavicle_r': O(b, 0, 0, -3) + O(s, 0, 0, 5)}, O(b, 0, .022, 0) + O(s, 0, -.004, 0)); c = a.c
        H1 = frame_xy(headdir(c, F), headdir(c, N)); want = head_pt(c, .052, .010, .022) - np.einsum('tij,j->ti', H1, V(.098, .018, 0)); W, e = prop(c, '_r', -.215, want[:, 0], want[:, 1]); er = float((want - W)[70, 2])
        if abs(er) < .004: break
        k = np.clip(k + er / .28, .0, 1.8)
    w = K(n, (38, 0), (59, 1), (96, 1), sig=2.); arm(c, '_r', want, H1[..., 0], H1[..., 1], e, {'index': [[18, 22, 12, 4]], 'middle': [[18, 22, 12, 0]], 'ring': [[22, 26, 14, 1]], 'pinky': [[26, 30, 16, 4]], 'thumb': [[-6, -14, 4, 4, 8]]}, w, arc=(-.03, -.04, .0), mid=((.10, -.62, .75), (.7, .5, -.3))); c.meta['bend_k'] = round(float(k), 2); return a.done(back_seconds=.6, hand_seconds=1.95, hold_from=2.1)
def sit_lose_f():
    n = 100; a = Act(n, True); gsp = K(n, (0, 0), (7, 1), (26, .85), (42, 0), sig=1.1); lf = K(n, (32, 0), (44, 1), (72, .8), (90, .2), (99, .15), sig=1.8); bb = osc(n, 7.5, 38, 74, 5) * lf; sk = osc(n, 16, 52, 86, 6); tl = K(n, (40, 0), (58, 1), (99, .8), sig=2.4)
    a.body({'pelvis': O(gsp, -2, 0, 0), 'spine_01': O(gsp, -4, 0, 0) + O(lf, 2, 0, 0), 'spine_02': O(gsp, -3, 0, 0) + O(lf, 3, 0, 1) + O(bb, 1.3, 0, 0), 'spine_03': O(gsp, -2, 0, 0) + O(lf, 3, 1, 2) + O(bb, 1.6, 0, 0), 'neck_01': O(gsp, -1, 0, 0) + O(lf, 2, 2, 2) + O(sk, 0, 3, 0), 'head': O(gsp, -5, 0, 0) + O(lf, 1, 0, 0) + O(tl, -1, 3, 8) + O(sk, 0, 8, 0) + O(bb, 1.2, 0, 0), 'clavicle_l': O(gsp + .4 * bb, 0, 0, -8), 'clavicle_r': O(gsp + .4 * bb, 0, 0, 9)}, O(gsp, 0, .012, 0)); c = a.c
    w = K(n, (1, 0), (11, 1), (54, 1), (84, 0), sig=1.6); lo = K(n, (34, 0), (50, 1), sig=1.8); g = head_pt(c, -.056 - .070 * lo, .026 + .014 * lo, -.018 + .035 * lo); tp = tip('_r', 'middle', [[16, 20, 12, 0]])[0][0]
    arm(c, '_r', g, nrm(headdir(c, (.62, .22, -.75))), nrm(headdir(c, (.10, -.97, -.22))), (-.62, .10, -1.), {'index': [[14, 18, 10, 2]], 'middle': [[16, 20, 12, 0]], 'ring': [[20, 24, 14, 0]], 'pinky': [[26, 28, 16, 0]], 'thumb': [[14, 6, 4, 8, 12]]}, w, local=tp + V(-.012, .004, 0), arc=(-.02, -.05, 0), mid=((.30, -.70, .62), (.7, .5, -.4))); return a.done(cover_seconds=[.37, 1.2], shake_seconds=[1.75, 2.85], hold_from=2.9)
def sit_lose_desk():
    n = 106; m = n; w = K(n, (0, 0), (5, -.06), (30, 1.03), (36, 1), (64, 1), (84, .60), (105, .60), sig=2.2); lk = K(n, (62, 0), (86, 1), (105, 1), sig=2.4); br = osc(n, 30, 34, 66, 6); k = 1.
    for it in range(7):
        a = Act(n); L = w * k; a.body({'pelvis': O(L, 17, 0, 0), 'spine_01': O(L, 13, 0, 0) - O(br, .4, 0, 0), 'spine_02': O(L, 14, 0, 0) - O(br, .8, 0, 0), 'spine_03': O(L, 11, 0, 1) - O(br, .8, 0, 0), 'neck_01': O(w - lk * .6, 7, 0, 0) + O(lk, -14, 2, 0), 'head': O(w - lk * .6, 9, 5, 5) + O(lk, -24, -4, 4), 'clavicle_l': O(w, 0, 0, -9), 'clavicle_r': O(w, 0, 0, 9)}, O(L, 0, .035, -.004)); H = rig.skin(a.c.R[48:49], a.c.pos()[48:49], np.flatnonzero(rig.vs['head']))[0]; z = H[:, 2].min(); e = z - (DESK + .075)
        if abs(e) < .004: break
        k = np.clip(k + e / .55, .5, 1.6)
    c = a.c; q = K(n, (2, 0), (24, 1), (105, 1), sig=2.); z = DESK + .034       # forearms fold, left under right
    arm(c, '_l', V(-.075, -.455, z), (-.95, .25, 0), (0, 0, -1.), (.95, .15, .05), RELAX, q, arc=(0, 0, .02)); arm(c, '_r', V(.055, -.400, z + .030), (.95, -.22, -.10), (-.05, 0, -1.), (-.95, .15, .10), RELAX, q, arc=(0, 0, .03)); c.meta['bend_k'] = round(float(k), 2); return a.done(down_seconds=1.1, up_seconds=2.7, hold_from=2.9)

# ---------------------------------------------------------------- standing
def hip(c, sd, w=None):   # hand on the hip, thumb behind
    s = 1 if sd == '_l' else -1; P = c.pos(); hp = P[:, I['thigh' + sd]]; A = c.A[:, I['pelvis']]; g = hp + np.einsum('tij,j->ti', A, V(.050, .015, .088 * s)); arm(c, sd, g, nrm(np.einsum('tij,j->ti', A, V(-.70, .62, -.35 * s))), nrm(np.einsum('tij,j->ti', A, V(.33, -.20, -.92 * s))), (.85 * s, .50, -.25), {'index': [[20, 26, 14, 3]], 'middle': [[22, 28, 16, 0]], 'ring': [[26, 32, 18, 0]], 'pinky': [[30, 34, 18, 2]], 'thumb': [[-10, -20, -10, 0, 0]]}, w, local=V(.050, .020, 0))
    depen(c, sets=('thigh', 'torso'), sides=(sd,), margin={'torso': .006, 'thigh': .006, 'head': .003}, it=3, elbow=False); return c
def turned(c, yaw, about=None):   # turn the whole body (feet included) by yaw degrees over time
    M = rz(yaw); c.A = M[:, None] @ c.A; ce = np.zeros((c.n, 3)) if about is None else about; c.root = ce + np.einsum('tij,tj->ti', M, c.root - ce)
    for k in ('_l', '_r'): c.ank[k] = ce + np.einsum('tij,tj->ti', M, c.ank[k] - ce)
    return c
def step(n, a, b, p0, p1, h=.06):   # one foot from p0 to p1 between frames a and b
    u = ease(np.clip((np.arange(n) - a) / (b - a), 0, 1)); return p0 + u[:, None] * (np.asarray(p1) - p0) + O(np.sin(np.pi * u), 0, 0, h)
def win_rise():
    n = 106; seat = ready(n); st = rep('idle_stand_b', n, 60); f = np.arange(n); u = K(n, (12, 0), (36, 1), sig=2.); c = seat.copy(); c.A = np.stack([mslerp(seat.A[:, b], st.A[:, b], ease(u)) for b in range(rig.n)], 1); c.ank = {k: v.copy() for k, v in seat.ank.items()}
    ytop = .080; hold = 1 - K(n, (0, 0), (10, 1), sig=1.5); back = K(n, (4, 0), (18, 1), sig=1.6)       # the chair rolls back with him, then he comes up over his feet
    z0, z1 = seat.root[0, 2], st.root[0, 2] - .004; c.root = O(np.ones(n), 0, 0, 0) + O(back, 0, .150, 0) + O(K(n, (16, 0), (38, 1), sig=2.), 0, ytop - .150, 0); c.root[:, 2] = z0 + (z1 - z0) * K(n, (13, 0), (20, .16), (34, .97), (40, 1.0), sig=1.6)
    lean = K(n, (3, 0), (16, 1), (24, .85), (37, 0), sig=1.8); pmp = [48, 60]; an = sum(np.exp(-.5 * ((f - (x - 5)) / 2.4) ** 2) for x in pmp); hit = sum(np.where(f < x, np.exp(-.5 * ((f - x) / 1.7) ** 2), np.exp(-.5 * ((f - x) / 5.) ** 2)) for x in pmp); c.root[:, 2] += -.045 * hit + .012 * an; yaw = 118 * K(n, (66, 0), (92, 1.02), (97, 1), sig=2.2); lead = 118 * K(n, (62, 0), (85, 1), sig=2.) - yaw
    bones_rot(c, {'pelvis': O(lean, 24, 0, 0) + O(hit, 6, 0, 0) + O(yaw, 0, 1, 0), 'spine_01': O(lean, 5, 0, 0) + O(hit, 3, 0, 0) - O(an, 2, 0, 0) + O(lead, 0, .2, 0), 'spine_02': O(lean, 5, 0, 0) + O(hit, 4, 0, 0) - O(an, 3, 0, 0) + O(lead, 0, .2, 0), 'spine_03': O(lean, 3, 0, 0) + O(hit, 4, 0, 0) - O(an, 4, 0, 0) + O(lead, 0, .2, 0), 'neck_01': O(lean, -8, 0, 0) + O(hit, 3, 0, 0) + O(lead, 0, .3, 0), 'head': O(lean, -14, 0, 0) - O(hit, 2, 0, 0) - O(an, 5, 0, 0) + O(lead, 0, .3, 0), 'clavicle_l': O(an, 0, 0, -9), 'clavicle_r': O(an, 0, 0, 9)})
    a0 = {k: v[0].copy() for k, v in seat.ank.items()}; az = rig.ank; aL, aR = V(.100, .115, az), V(-.115, .060, az); ce = V(0, ytop, 0); rot2 = lambda p, d: ce * [1, 1, 0] + rz(np.array([d]))[0] @ (p - ce * [1, 1, 0]) * [1, 1, 0] + V(0, 0, az)
    # feet tuck under him one after the other, then three small steps turn him to the class
    L = step(n, 9, 19, a0['_l'], aL, .035); R_ = step(n, 3, 13, a0['_r'], aR, .035); L = np.where((f < 66)[:, None], L, step(n, 66, 77, aL, rot2(aL, 62), .05)); R_ = np.where((f < 74)[:, None], R_, step(n, 74, 87, aR, rot2(aR, 118), .06)); L = np.where((f < 85)[:, None], L, step(n, 85, 96, rot2(aL, 62), rot2(aL, 118), .045))
    yl = 62 * ease(np.clip((f - 66) / 11, 0, 1)) + 56 * ease(np.clip((f - 85) / 11, 0, 1)); yr = 118 * ease(np.clip((f - 74) / 13, 0, 1))
    for sd in ('_l', '_r'):
        for b in ('foot', 'ball'): i = I[b + sd]; c.A[:, i] = mslerp(seat.A[:, i], st.A[:, i], np.clip((f - (9 if sd == '_l' else 3)) / 10, 0, 1))
    c.ank = {'_l': 0 * L + [0, 0, 0], '_r': 0 * R_}; feet(c, L, R_, yl=yl, yr=yr, pl=14 * np.exp(-.5 * ((f - 13) / 3.) ** 2), pr=14 * np.exp(-.5 * ((f - 7) / 3.) ** 2))
    P0 = seat.pos(); w = K(n, (22, 0), (36, 1), (105, 1), sig=1.8); Y = rz(yaw + lead * .6); loc = lambda v: np.einsum('tij,tj->ti', Y, v)
    for sd, s in (('_l', 1), ('_r', -1)):
        g0 = P0[0, I['hand' + sd]] + V(.05 * s, .075, .012); hand_to(c, sd, frame_xy(V(-.12 * s, -.95, -.10) + 0 * P0[:, 0], V(0, -.1, -1.) + 0 * P0[:, 0]), g0 + 0 * P0[:, 0], None, pole=(.6 * s, .8, .1)); retwist(c, sd)      # both palms press on the edge
        P = c.pos()[:, I['upperarm' + sd]]; hi = P + loc(V(.050 * s, -.250, .140) + 0 * P); lo = P + loc(V(.045 * s, -.215, -.135) + 0 * P); q = np.clip(hit, 0, 1); en = K(n, (68, 0), (90, 1), sig=2.); g = lerp(lerp(P + loc(V(.055 * s, -.235, -.075) + 0 * P), hi, np.clip(an, 0, 1)), lo, q); g = lerp(g, P + loc(V(.085 * s, -.150, -.385) + 0 * P), en)
        F = lerp(lerp(np.tile(nrm(V(-.10 * s, -.45, .88)), (n, 1)), np.tile(nrm(V(-.18 * s, -.82, .50)), (n, 1)), q), np.tile(nrm(V(-.10 * s, -.60, -.78)), (n, 1)), en); arm(c, sd, g, loc(nrm(F)), loc(nrm(V(-1. * s, .10, .05) + 0 * P)), loc(nrm(lerp(np.tile(nrm(V(.45 * s, .55, -.8)), (n, 1)), np.tile(nrm(V(.40 * s, .95, -.3)), (n, 1)), q))), {k: lerp(np.tile(np.array(FIST[k][0], float), (n, 1)), np.tile(np.array(RELAX[k][0], float), (n, 1)), en * .75) for k in FIST}, w, arc=(.02 * s, .0, .05))
    for k in ('_l', '_r'): wristfix(c, k)
    deskclear(c); floor_feet(c)
    for k in ('_l', '_r'): wristfix(c, k)
    fl, fr = c.pos()[-1, I['foot_l']], c.pos()[-1, I['foot_r']]; c.meta.update(chair_back=[.13, .6, .30], up_seconds=1.3, pump_seconds=[1.6, 2.0], turn_seconds=[2.2, 3.2], end_yaw=118, end_root=[round(float(c.root[-1, 0]), 3), round(float(-c.root[-1, 1]), 3)], feet_end=[[round(float(v[0]), 3), round(float(-v[1]), 3)] for v in (fl, fr)]); return c, False
def win_stand():
    n = 210; m = n + 1; c = rep('idle_stand_b', m, 60); t = 2 * np.pi * np.arange(m) / n; br = np.sin(6 * t); sw = np.sin(t); sw2 = np.sin(2 * t + .7); lg = pkey(n, [(0, .2), (24, 1), (52, .3), (120, .1), (150, .9), (182, .3)], 2.) ; bb = np.maximum(0, np.sin(28 * t)) * lg; h = pkey(n, [(0, 0), (60, 0), (82, 1), (106, 1), (128, 0)], 2.4); nl = pkey(n, [(0, 0), (134, 0), (146, 1), (164, 1), (178, 0)], 2.); nr = pkey(n, [(0, 0), (14, 1), (34, 1), (50, 0)], 2.); nd = np.sin(2 * np.pi * (np.arange(m) - 146) / 9) * nl + np.sin(2 * np.pi * (np.arange(m) - 14) / 10) * nr
    c.root = c.root + O(sw, .022, 0, 0) + O(br, 0, 0, .002); bones_rot(c, {'pelvis': O(sw, 0, 2, 2.4) + O(sw2, 0, 1, 0), 'spine_01': O(sw, 0, -1, -2), 'spine_02': O(sw, 0, -1, -1.6) - O(br, 1.2, 0, 0) + O(bb, 2, 0, 0), 'spine_03': -O(br, 1.8, 0, 0) + O(bb, 2.4, 0, 0) + O(nl, 0, 5, 0) - O(nr, 0, 5, 0), 'neck_01': O(br, .8, 0, 0) + O(nl, 0, 9, 0) - O(nr, 0, 9, 0) + O(h, 4, 0, 0), 'head': O(lg, -5, 0, 0) - O(bb, 2, 0, 0) + O(nl, 0, 15, 2) - O(nr, 0, 14, 3) + O(nd, 3.5, 0, 0) + O(h, 8, 5, -4), 'clavicle_l': O(br, 0, 0, -2.4) - O(bb, 0, 0, 3), 'clavicle_r': O(br, 0, 0, 2.4) + O(bb, 0, 0, 3) + O(h, 0, 0, 7)}); feet(c)
    hip(c, '_l'); s = pkey(n, [(76, 0), (82, 0), (106, 1), (120, 1), (150, 0)], 1.8); g = head_pt(c, .122 + .012 * np.sin(np.pi * np.clip(s, 0, 1)) - .014 * s, -.040 - .120 * s, .030 + .012 * s)
    arm(c, '_r', g, nrm(headdir(c, (.20, -.82, -.54)) * (1 - .6 * s[:, None]) + headdir(c, (-.10, -.88, -.46)) * .6 * s[:, None]), headdir(c, (-.94, -.28, -.18)), (-.80, -.50, .10), {'index': [[26, 30, 16, 6]], 'middle': [[26, 32, 18, 0]], 'ring': [[30, 34, 18, 3]], 'pinky': [[34, 36, 18, 6]], 'thumb': [[-4, -10, 0, 6, 10]]}, h, local=V(.125, .020, 0), mid=((.10, -.62, .75), (.75, .4, -.3)), arc=(-.10, -.16, .04), pm=(-.6, -.1, -.9))
    wristfix(c, '_r'); wristfix(c, '_l', (-60, 60, -32, 24)); c.meta['hair_seconds'] = [2.7, 3.6]; return close(c), True
def lose_stand():
    n = 210; m = n + 1; c = rep('idle_stand', m, 60); t = 2 * np.pi * np.arange(m) / n; br = np.sin(3 * t); sw = np.sin(t); dn = pkey(n, [(0, 1), (96, 1), (118, .15), (150, .15), (176, 1)], 3.); sk = np.sin(2 * np.pi * (np.arange(m) - 40) / 22) * pkey(n, [(38, 0), (46, 1), (76, 1), (88, 0), (150, 0)], 1.5); sm = pkey(n, [(100, 0), (122, 1), (148, 1), (172, 0)], 2.4); sg = pkey(n, [(10, 0), (22, 1), (36, -.3), (52, 0)], 2.)       # a sigh, a shake of the head, then half a smile
    c.root = c.root + O(sw, .018, 0, 0) + V(.016, 0, -.004); bones_rot(c, {'pelvis': O(sw, 0, 1.5, 2) + V(-1, 0, 2.5), 'spine_01': O(sw, 0, -1, -1.6) + V(1, 0, -1.6), 'spine_02': O(sw, 0, -1, -1.2) + O(dn, 3, 0, 0) - O(sg, 3, 0, 0) - O(br, .5, 0, 0), 'spine_03': O(dn, 5, 0, 0) - O(sg, 4, 0, 0) - O(br, .7, 0, 0), 'neck_01': O(dn, 9, 0, 0) + O(sk, 0, 4, 0) + O(sm, 0, -4, 0), 'head': O(dn, 15, 3, 2) + O(sk, 0, 8, 0) + O(sm, -2, -9, 7), 'clavicle_l': O(sg, 0, 0, -8) + O(dn, 0, 0, 3), 'clavicle_r': O(sg, 0, 0, 8) - O(dn, 0, 0, 3)}); feet(c, (.020, -.02, 0), (-.045, .03, 0), yl=5, yr=-12)
    for k in ('_l', '_r'): hip(c, k); wristfix(c, k, (-60, 60, -32, 24))
    c.meta['shake_seconds'] = [1.4, 2.8]; c.meta['smile_seconds'] = [3.8, 5.1]; return close(c), True
def handshake(b=False):
    n = 97; d = 2 if b else 0; c = cut('idle_stand' if b else 'idle_stand_b', n, 60 if not b else 30); w = K(n, (2 + d, 0), (24, 1), (66, 1), (90 - d, 0), sig=2.2); g_ = K(n, (20, 0), (27, 1), (64, 1), (70, 0), sig=1.); sh = np.sin(2 * np.pi * (np.arange(n) - 29) / 15) * K(n, (28, 0), (32, 1), (56, .9), (62, 0), sig=1.); nod = osc(n, 15, 30 + d, 62, 5)
    c.root = c.root + O(w, .010, .030 if b else .022, -.010); bones_rot(c, {'pelvis': O(w, 15, 4, 0), 'spine_01': O(w, 4, 4, 0), 'spine_02': O(w, 4, 5, 0) + O(sh, .5, 0, 0), 'spine_03': O(w, 3, 7, 0) + O(sh, .5, 0, 0), 'neck_01': O(w, -6, -5, 0), 'head': O(w, -13, -8, 4 if b else -3) + O(nod, 2.4 if b else 1.6, 0, 0), 'clavicle_r': O(w, 0, 9, 0)}); feet(c, (0, -.05, 0), (0, .04, 0)); M = V(0, -.62, 1.02)
    arm(c, '_r', M + O(sh, 0, 0, .020) + 0 * c.root, (.13, -.985, -.05), (.99, .13, .03), (-.45, .55, -.80), {'index': lerp(np.tile([6., 8, 4, 2], (n, 1)), np.tile([16., 24, 12, 2], (n, 1)), g_), 'middle': lerp(np.tile([6., 8, 4, 0], (n, 1)), np.tile([20., 30, 16, 0], (n, 1)), g_), 'ring': lerp(np.tile([8., 10, 5, 0], (n, 1)), np.tile([24., 34, 18, 0], (n, 1)), g_), 'pinky': lerp(np.tile([10., 12, 6, 0], (n, 1)), np.tile([28., 36, 18, 0], (n, 1)), g_), 'thumb': lerp(np.tile([-14., 10, -10, -4, -4], (n, 1)), np.tile([16., 6, 0, 8, 12], (n, 1)), g_)}, w, local=V(.092, .023, .004), arc=(-.02, 0, -.02)); wristfix(c, '_r'); c.meta.update(grip_seconds=[.9, 2.13], shake_seconds=[1.07, 1.57], pair_distance=1.24, meet_at=[0, 1.02, .62], fixed=[[.55, .85, 2.15, 2.5]]); return c, False
def handshake_a(): return handshake()
def handshake_b(): return handshake(True)
def high_five(b=False):
    n = 67; d = 2 if b else 0; c = cut('idle_stand' if b else 'idle_stand_b', n, 90 if not b else 40); w = K(n, (0, 0), (13 + d, .74), (19, 1), (23, 1), (48, 0), sig=1.1); wind = K(n, (2, 0), (12 + d, 1), (18, 0), sig=1.2); hit = np.exp(-.5 * ((np.arange(n) - 19.5) / 2.) ** 2); aft = K(n, (18, 0), (28, 1), (52, 0), sig=2.)
    c.root = c.root + O(w, .012, -.045, 0) + O(hit, 0, 0, .010) - O(wind, 0, -.02, .012); bones_rot(c, {'pelvis': O(w, 3, 6, 0) - O(wind, 2, 9, 0), 'spine_01': O(w, 2, 4, 0) - O(wind, 1, 4, 0), 'spine_02': O(w, 2, 5, 0) - O(wind, 2, 5, 0), 'spine_03': O(w, 1, 6, 0) - O(wind, 2, 6, 0) + O(aft, 2, 0, 0), 'neck_01': O(wind, 0, 6, 0) - O(w, 2, 5, 0), 'head': O(wind, 0, 10, 0) - O(w, 5, 7, 0) + O(aft, 5, 0, 4 if b else -4), 'clavicle_r': O(w, 0, 6, 11)}); feet(c, (0, -.06, 0), (0, .05, 0)); M = V(0, -.45, 1.60)
    g = lerp(np.tile(M, (n, 1)) + O(aft, -.05, .10, -.16), np.tile(V(-.300, -.120, 1.545), (n, 1)), np.clip(wind, 0, 1)); arm(c, '_r', g, nrm(V(.10, -.06, .99) + O(wind, -.05, .42, 0) + O(aft, 0, -.25, -.1)), nrm(V(.04, -.98, -.18) + 0 * g), (-.70, .30, -.80), FLAT, w, wh=np.clip(w * 1.25, 0, 1), local=V(.095, .006, 0), mid=((-.05, -.62, .78), (.85, -.2, .1)), arc=(-.05, -.02, 0)); wristfix(c, '_r'); c.meta.update(contact_seconds=[.65, .65], pair_distance=.9, meet_at=[0, 1.60, .45], fixed=[[.45, .60, .72, .95]]); return c, False
def high_five_a(): return high_five()
def high_five_b(): return high_five(True)

REACT = {f.__name__: f for f in (sit_ready, sit_ready_f, sit_watch, sit_flinch, sit_relief, sit_tense, sit_win, sit_win_f, sit_win_cool, sit_lose, sit_lose_f, sit_lose_desk, win_rise, win_stand, lose_stand, handshake_a, handshake_b, high_five_a, high_five_b)}
def report(c, name):
    f = {s: wrist(c, s) for s in ('_l', '_r')}; d = desk_pen(c, ('hand', 'fore', 'elb'), 1, 0.); mg = {'torso': 0., 'thigh': 0., 'head': 0.}; b = {s: round(float(push_out(c, s, ('torso', 'head', 'thigh'), mg, step=3, part='farm')[1].min()) * 1000) for s in f}
    R, P = sample(c, 3); T_ = rig.skin(R, P, np.flatnonzero(rig.vs['torso'] | rig.vs['head'])); bod = ((T_[..., 1] < EDGE_Y) & (T_[..., 2] < DESK) & (T_[..., 2] > DESK - .03)); bd = np.where(bod, EDGE_Y - T_[..., 1], 0).max()
    print(f"{name:15s} flex {min(v[0].min() for v in f.values()):4.0f} {max(v[0].max() for v in f.values()):4.0f}  dev {min(v[1].min() for v in f.values()):4.0f} {max(v[1].max() for v in f.values()):4.0f}  desk mm l{d['_l'].max() * 1000:3.0f}@{d['_l'].argmax()} r{d['_r'].max() * 1000:3.0f}@{d['_r'].argmax()}  body gap mm {b}  belly in desk {bd * 1000:.0f}  elbows {[round(float(v), 2) for v in c.pos()[-1, I['lowerarm_r']]]}", {k: v for k, v in c.meta.items() if k in ('bend_k',)}, flush=True)
if __name__ == '__main__':
    f = WORK + '/meta.json'; M = json.load(open(f))
    for name in sys.argv[1:] or REACT:
        c, lp = REACT[name](); report(c, name); save(c, name, glitch=False); m = dict(c.meta); m.update(name=name, kind='desk' if name.startswith('sit') else 'authored', story=True, react=True, src='keyed on a mocap base', loop=lp, frames=c.n - 1, seconds=round((c.n - 1) / FPS, 3)); M[name] = m
    json.dump(M, open(f, 'w'), indent=1, default=float)
