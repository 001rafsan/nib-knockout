"""Story clips: shy, friendly, desk and dance motion, keyed with IK on top of mocap bases. python3 tools/animation/build_story.py [clip ...]"""
import sys, os, json; os.environ.setdefault('VECLIB_MAXIMUM_THREADS', '1'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_authored import *
V = lambda *a: np.array(a, float)
def load(name):   # an exported clip as an editable pose track
    d = np.load(f'{WORK}/clips/{name}.npz'); q = d['q'].astype(float); L0 = np.array([rig.R0[b] if rig.par[b] < 0 else rig.R0[rig.par[b]].T @ rig.R0[b] for b in range(rig.n)]); loc = L0[None] @ q2m(q); R = np.zeros_like(loc)
    for b in rig.order: R[:, b] = loc[:, b] if rig.par[b] < 0 else R[:, rig.par[b]] @ loc[:, b]
    c = Clip(R @ T(rig.K), d['pl'] @ rig.R0[I['pelvis']].T + rig.p0[I['pelvis']], {}); return pin(c)
def pin(c): P = c.pos(); c.ank = {s: P[:, I['foot' + s]].copy() for s in ('_l', '_r')}; c.wrist = {s: P[:, I['hand' + s]].copy() for s in ('_l', '_r')}; c.weye = {s: v.copy() for s, v in c.wrist.items()}; return c
def rep(name, n, f=0): c = load(name); return pin(Clip(c.A[f:f + 1].repeat(n, 0), c.root[f:f + 1].repeat(n, 0), {}))
def cut(name, n, f=0): c = load(name); s = np.minimum(np.arange(n) + f, c.n - 1); return pin(Clip(c.A[s].copy(), c.root[s].copy(), {}))
def pkey(n, ks, sig=0.):   # periodic keys over n frames, returns n+1 samples with last = first
    ks = [(k, np.atleast_1d(np.asarray(v, float))) for k, v in ks]; al = [(k + d * n, v) for d in (-1, 0, 1) for k, v in ks]; al.sort(key=lambda x: x[0]); t = np.array([k for k, _ in al]); v = np.array([v for _, v in al]); f = np.arange(-n // 2, n + n // 2 + 1); y = smooth(PchipInterpolator(t, v)(f), sig)[n // 2 if n % 2 == 0 else n // 2 + 1:][:n + 1]; y[-1] = y[0]; return y[:, 0] if y.shape[1] == 1 else y
def bc(x, n): x = np.asarray(x, float); return np.broadcast_to(x, (n,) + x.shape[-1:]).copy() if x.ndim == 1 or len(x) == 1 else x
def head_pt(c, up, fwd, right): Hd = c.A[:, I['head']]; return c.pos()[:, I['head']] + Hd @ EYE + np.einsum('tij,tj->ti', Hd, np.stack([bc([u], c.n)[:, 0] if np.ndim(u) == 0 else np.asarray(u, float) for u in (up, fwd, -np.asarray(right, float))], 1))
def headdir(c, v): return np.einsum('tij,tj->ti', c.A[:, I['head']], bc(np.array(v, float) * [1, 1, -1], c.n))   # (up, forward, right)
RELAX = {'index': [[14, 20, 12, 2]], 'middle': [[18, 24, 14, 0]], 'ring': [[22, 28, 16, 0]], 'pinky': [[24, 30, 16, -2]], 'thumb': [[8, 2, 0, 4, 10]]}
FLAT = {'index': [[6, 8, 4, 2]], 'middle': [[6, 8, 4, 0]], 'ring': [[8, 10, 5, 1]], 'pinky': [[10, 12, 6, 2]], 'thumb': [[-4, 0, 0, 0, 2]]}
FIST = {'index': [[62, 82, 44, 0]], 'middle': [[68, 86, 46, 0]], 'ring': [[72, 88, 46, 0]], 'pinky': [[74, 86, 46, 0]], 'thumb': [[48, 4, 18, 18, 34]]}
def arm(c, sd, g, F, N, pole, fing=None, w=None, wh=None, wf=None, local=None, mid=None, arc=(0, -.03, 0), pm=None):
    """hand to point g (fingers along F, palm along N), eased in by w; pole = elbow direction"""
    n = c.n; w = np.ones(n) if w is None else np.asarray(w, float); wh = np.clip(w, 0, 1) if wh is None else np.clip(wh, 0, 1); base = c.copy(); P = c.pos(); a = P[:, I['upperarm' + sd]]; p0 = P[:, I['hand' + sd]]; H1 = frame_xy(bc(F, n), bc(N, n)); g = bc(g, n)
    if local is not None: g = g - np.einsum('tij,j->ti', H1, np.asarray(local, float))
    x = nrm(p0 - a); e = P[:, I['lowerarm' + sd]] - a; e = nrm(e - dot(e, x) * x); fb = finger_now(c, sd); H0 = base.A[:, I['hand' + sd]]; full = w.min() > .999
    if fing: fingers(c, sd, fing)
    if mid is not None: M = np.tile(frame_xy(V(*mid[0]), V(*mid[1])), (n, 1, 1)); H = mslerp(mslerp(H0, M, wh), mslerp(M, H1, wh), wh)
    else: H = H1 if full else mslerp(H0, H1, wh)
    hand_to(c, sd, H, lerp(p0, g, w) + np.sin(np.pi * np.clip(w, 0, 1))[:, None] * V(*arc), None, pole=nrm(lerp(e, nrm(bc(pole, n)), wh) if pm is None else lerp(lerp(e, nrm(bc(pm, n)), wh), lerp(nrm(bc(pm, n)), nrm(bc(pole, n)), wh), wh)))
    if fing and not full: mix_fingers(c, sd, fb, np.clip(wh if wf is None else wf, 0, 1))
    retwist(c, sd); return c
def feet(c, dl=(0, 0, 0), dr=(0, 0, 0), yl=0, yr=0, pl=None, pr=None):   # move ankles, turn feet (yaw, degrees, + to his left); pl / pr pitch the foot, + lifts the heel
    for sd, d, y, p in (('_l', dl, yl, pl), ('_r', dr, yr, pr)):
        c.ank[sd] = c.ank[sd] + bc(d, c.n); M = rz(bc([y], c.n)[:, 0] if np.ndim(y) == 0 else y)
        for b in ('foot', 'ball'):
            c.A[:, I[b + sd]] = M @ c.A[:, I[b + sd]]
            if p is not None and b == 'foot': h = np.asarray(p, float); fw = c.A[:, I['ball' + sd], :, 0]; ax = nrm(np.cross(np.tile([0, 0, 1.], (c.n, 1)), fw)); q = axang_t(ax, h); c.A[:, I['foot' + sd]] = q @ c.A[:, I['foot' + sd]]
        ik(c, 'leg', sd, c.ank[sd], pole=rz(np.degrees(0) + (y if np.ndim(y) else y)) @ V(0, -1., .12))
    return c
def axang_t(ax, deg): a = np.radians(deg) / 2; return q2m(np.concatenate([np.cos(a)[:, None], ax * np.sin(a)[:, None]], 1))
def close(c): c.A[-1] = c.A[0]; c.root[-1] = c.root[0]; return c
O = lambda w, *v: np.outer(w, v)
SPINE = ('spine_01', 'spine_02', 'spine_03')

# ---------------------------------------------------------------- shy and friendly
def tuck_hair_f():
    n = 97; c = cut('idle_stand_f', n, 20); hd = key(n, [(3, 0), (24, 1), (58, 1), (84, 0)], 2.); lk = key(n, [(50, 0), (66, 1), (80, 1), (94, 0)], 2.)
    bones_rot(c, {'pelvis': O(hd, 0, 0, -1.5), 'spine_02': O(hd, 2, 1, 1), 'spine_03': O(hd, 2, 2, 1), 'neck_01': O(hd, 6, 5, 4), 'head': O(hd, 9, 8, 7) + O(lk, -9, -10, -3), 'clavicle_r': O(hd, 0, 0, 4)}); legs(c)
    s = key(n, [(24, 0), (46, 1), (60, 1.25)], 1.5); up = .022 - .055 * s; fw = -.012 - .098 * np.minimum(s, 1.1); rt = .082 + .012 * np.sin(np.pi * np.clip(s, 0, 1)) + .010 * np.maximum(s - 1, 0)
    g = head_pt(c, up, fw, rt); F = nrm(headdir(c, (.62, -.30, -.42)) * (1 - s[:, None] * .5) + headdir(c, (.30, -.85, -.20)) * s[:, None] * .5); N = headdir(c, (-.10, -.15, -1.))
    ho = {'index': np.outer(np.ones(n), [24, 34, 18, 3]) + O(s, 6, 8, 4, 0), 'middle': np.outer(np.ones(n), [32, 40, 20, 0]) + O(s, 6, 6, 3, 0), 'ring': [[42, 46, 24, 0]], 'pinky': [[48, 48, 26, 0]], 'thumb': [[10, 6, 4, 6, 10]]}
    w = key(n, [(2, 0), (23, 1), (60, 1), (86, 0)], 1.8); arm(c, '_r', g, F, N, (-.42, -.18, -1.), ho, w, key(n, [(4, 0), (24, 1), (60, 1), (84, 0)], 1.8), local=tip('_r', 'index', [[27, 38, 20, 3]])[0][0] - [0.0, .0, 0], mid=((.10, -.85, .40), (1, .1, -.2)), arc=(-.02, -.10, 0)); legs(c); c.meta['touch_seconds'] = [.8, 2.0]; return c, False
def hold_arm(c, w=None):   # hands folded low in front, left over right: a shy, closed stance that follows the body
    A = c.pos(); ce = (A[:, I['upperarm_l']] + A[:, I['upperarm_r']]) / 2 * [1, 1, 0] + (A[:, I['pelvis']] * [0, 0, 1.]) + V(0, -.232, .105)
    arm(c, '_r', ce + V(-.082, .020, .004), (.86, -.22, -.40), (-.05, .93, -.30), (-.80, .45, -.70), {'index': [[30, 34, 18, 1]], 'middle': [[34, 36, 20, 0]], 'ring': [[38, 40, 22, 0]], 'pinky': [[42, 42, 22, 0]], 'thumb': [[10, 4, 0, 6, 10]]}, w, arc=(-.02, -.08, 0))
    arm(c, '_l', ce + V(.088, -.022, .020), (-.86, -.16, -.42), (.05, .93, -.25), (.80, .45, -.70), {'index': [[36, 38, 20, 1]], 'middle': [[40, 42, 22, 0]], 'ring': [[44, 44, 24, 0]], 'pinky': [[48, 46, 24, 0]], 'thumb': [[8, 2, 0, 6, 10]]}, w, arc=(.02, -.10, 0)); return c
def shy_idle_f():
    c = load('idle_stand_f'); m = c.n; n = m - 1; t = 2 * np.pi * np.arange(m) / n; sw = np.sin(t); br = np.sin(3 * t); gl = pkey(n, [(0, 0), (n * .40, 0), (n * .50, 1), (n * .66, 1), (n * .78, 0)], 2.)
    c.root = c.root + O(sw, .020, 0, 0) + V(0, 0, -.004); pin2 = c.ank; bones_rot(c, {'pelvis': O(sw, 0, 2, 2.2), 'spine_01': O(sw, 0, -1, -1.8), 'spine_02': V(2, 0, 0) + O(sw, 0, -1, -1.2), 'spine_03': V(3, 0, 0) + O(sw, 0, 2, -.5) - O(br, .4, 0, 0), 'neck_01': V(5, 0, 0) + O(gl, -3, -3, 0), 'head': V(8, 4, 4) + O(gl, -9, -12, -5) + O(sw, 0, 2, 1.5), 'clavicle_l': V(0, 0, -3) - O(br, 0, 0, .5), 'clavicle_r': V(0, 0, 3) + O(br, 0, 0, .5)})
    toe = pkey(n, [(0, 0), (n * .22, 1), (n * .30, 1), (n * .45, 0)], 2.); feet(c, (-.012, 0, 0), V(.012, 0, 0) + O(toe, 0, -.012, 0), yl=0, yr=6 + 7 * toe); hold_arm(c); return close(c), True
def shy_glance_f():
    n = 91; c = cut('idle_stand_f', n, 40); a = key(n, [(4, 0), (18, 1), (42, 1), (58, 0)], 1.6); b = key(n, [(46, 0), (60, 1), (74, 1), (89, 0)], 1.6); w = key(n, [(2, 0), (26, 1), (62, 1), (86, 0)], 2.)
    bones_rot(c, {'pelvis': O(w, 0, 3, 1.5), 'spine_02': O(w, 1.5, 2, -1), 'spine_03': O(a, 3, 5, -1) + O(b, -1, -2, 1), 'neck_01': O(a, 6, 13, 0) + O(b, 2, -3, 3), 'head': O(a, 11, 20, 4) + O(b, 3, -5, 8), 'clavicle_l': O(w, 0, 0, -5), 'clavicle_r': O(w, 0, 0, 5)}); legs(c); hold_arm(c, w); c.meta['look_away_seconds'] = [.6, 1.4]; c.meta['look_back_seconds'] = 2.0; return c, False
def lean_locker_f():
    n = 210; m = n + 1; c = rep('idle_stand_f', m, 60); t = 2 * np.pi * np.arange(m) / n; br = np.sin(3 * t); sw = np.sin(t); lk = pkey(n, [(0, 0), (60, 0), (84, 1), (128, 1), (152, 0)], 2.); o = np.ones(m)
    c.root = c.root + V(.010, .060, -.022) + O(sw, .004, 0, 0); bones_rot(c, {'pelvis': O(o, -5, 0, 1.5), 'spine_01': O(o, 1, 0, -1), 'spine_02': O(o, 3, 0, -1) + O(lk, 0, 2, 0), 'spine_03': O(o, 5, 0, 0) + O(lk, 0, 4, 0) - O(br, .7, 0, 0), 'neck_01': O(o, 3, 0, 0) + O(lk, -1, 12, 0), 'head': O(o, 4, 0, 4) + O(lk, -4, 20, -3) + O(sw, 1, 2, 0), 'clavicle_l': -O(br, 0, 0, .6), 'clavicle_r': O(br, 0, 0, .6)})
    feet(c, V(-.030, -.120, 0) + 0 * o[:, None], V(.020, -.185, .0) + 0 * o[:, None], yl=5, yr=-9); hold_arm(c); c.meta['wall_behind'] = round(float(rig.skin(c.R[:1], c.pos()[:1])[..., 1].max()), 3); print('wall', c.meta['wall_behind']); return close(c), True
def whisper():
    n = 109; c = cut('idle_stand_b', n, 60); w = key(n, [(3, 0), (26, 1), (78, 1), (103, 0)], 2.2); nod = np.sin(2 * np.pi * np.arange(n) / 17) * key(n, [(28, 0), (36, 1), (70, 1), (78, 0)], 1.)
    c.root = c.root + O(w, .045, -.010, -.012); bones_rot(c, {'pelvis': O(w, 2, 6, -4), 'spine_01': O(w, 2, 5, -4), 'spine_02': O(w, 3, 5, -4), 'spine_03': O(w, 3, 6, -4), 'neck_01': O(w, 2, 10, -4), 'head': O(w, 3, 16, -6) + O(nod, 1.2, 0, 0)}); legs(c)
    g = head_pt(c, -.085, .045, .115); arm(c, '_r', g, headdir(c, (.90, .38, -.05)), headdir(c, (.02, -.30, -.95)), (-.55, .10, -1.), FLAT, w, local=V(.095, 0, 0), mid=((.10, -.85, .40), (1, .1, -.2)), arc=(-.03, -.09, 0)); legs(c); c.meta['hold_seconds'] = [.87, 2.6]; return c, False
def nudge():
    n = 67; c = cut('idle_stand_b', n, 100); pr = key(n, [(2, 0), (13, 1), (40, 1), (62, 0)], 1.4); j = key(n, [(12, 0), (16, -.45), (21, 1), (25, .35), (29, .25), (34, 1), (38, .3), (46, 0)], .7)
    c.root = c.root + O(j, .030, 0, 0) + O(pr, .010, 0, -.006); bones_rot(c, {'pelvis': O(j, 0, -2, -2), 'spine_02': O(j, 0, -3, -3) + O(pr, 2, 3, 0), 'spine_03': O(j, 0, -4, -3) + O(pr, 1, 4, 0), 'neck_01': O(pr, 2, 14, 0), 'head': O(pr, 4, 24, -5) + O(j, 2, 0, 0), 'clavicle_l': O(j, 0, 0, -7)}); legs(c)
    P = c.pos()[:, I['upperarm_l']]; g = P + V(-.030, -.215, -.255) + O(j, .075, .05, .035); arm(c, '_l', g, (-.70, -.70, .10), (-.25, .35, -.9), nrm(V(.75, .35, -.55) + O(np.clip(j, 0, 1), .8, 0, .45)), FIST, pr, mid=((.05, -.7, -.7), (-1, 0, 0))); c.meta['contact_seconds'] = [.70, 1.13]; return c, False
def facepalm():
    n = 97; c = cut('idle_stand_b', n, 60); w = key(n, [(2, 0), (22, 1), (66, 1), (92, 0)], 1.8); h = key(n, [(12, 0), (28, 1), (62, 1), (86, 0)], 2.); sh = np.sin(2 * np.pi * (np.arange(n) - 34) / 15) * key(n, [(32, 0), (38, 1), (54, 1), (62, 0)], 1.)
    bones_rot(c, {'spine_02': O(h, 4, 0, 0), 'spine_03': O(h, 5, 0, 0), 'neck_01': O(h, 9, 0, 0), 'head': O(h, 15, -3, 3) + O(sh, 0, 4, 0), 'clavicle_r': O(w, 0, 0, 4)}); legs(c)
    g = head_pt(c, .012, .020, .004); arm(c, '_r', g, headdir(c, (.80, -.10, -.55)), headdir(c, (-.10, -1., -.05)), (-.45, -.35, -1.), {'index': [[14, 16, 8, 3]], 'middle': [[14, 16, 8, 0]], 'ring': [[16, 18, 9, 1]], 'pinky': [[18, 20, 10, 3]], 'thumb': [[0, -10, 6, 4, 8]]}, w, local=V(.095, .016, 0), mid=((.10, -.80, .55), (.75, .5, -.2)), arc=(-.02, -.10, 0)); legs(c); c.meta['hold_seconds'] = [.75, 2.2]; return c, False
def rub(c, n, a, b, e1, e2):   # right hand on the back of the neck, a..b strokes, then away
    w = key(n, [(3, 0), (a, 1), (b, 1), (b + 24, 0)], 2.); st = np.sin(2 * np.pi * (np.arange(n) - a) / 20) * key(n, [(a - 2, 0), (a + 6, 1), (b - 6, 1), (b + 2, 0)], 1.2); P = c.pos(); Hn = P[:, I['neck_01']]; X = nrm(P[:, I['head']] - Hn)
    g = Hn + X * .062 + V(-.012, .072, 0) + X * (st * .016)[:, None] + O(st, .010, 0, 0); arm(c, '_r', g, nrm(V(.93, .20, .22) + 0 * X), nrm(V(.10, -1., .12) + 0 * X), e1, {'index': [[22, 28, 16, 2]], 'middle': [[24, 30, 16, 0]], 'ring': [[26, 32, 18, 0]], 'pinky': [[28, 34, 18, 1]], 'thumb': [[-6, -12, 0, 4, 6]]}, w, local=V(.130, .022, 0), mid=((-.10, -.35, .93), (.95, .10, .1)), arc=(-.15, -.24, .06), pm=(-.45, -.20, -.95)); return w
def rub_neck():
    n = 109; c = cut('idle_stand', n, 40); h = key(n, [(6, 0), (30, 1), (74, 1), (102, 0)], 2.2); u = key(n, [(48, 0), (60, 1), (74, 1), (86, 0)], 2.); c.root = c.root + O(h, .012, 0, -.004)
    bones_rot(c, {'pelvis': O(h, 0, -2, 1.5), 'spine_02': O(h, 2, -2, 1), 'spine_03': O(h, 3, -3, 1), 'neck_01': O(h, 8, 3, 2), 'head': O(h, 12, 8, 6) + O(u, -9, -8, -2), 'clavicle_r': O(h, 0, 0, 12)}); legs(c); rub(c, n, 30, 76, (-.88, -.62, -.10), None); legs(c); c.meta['hold_seconds'] = [1.0, 2.5]; return c, False
def sit_rub_neck():
    n = 109; c = cut('sit_idle', n, 10); h = key(n, [(6, 0), (30, 1), (74, 1), (102, 0)], 2.2); u = key(n, [(48, 0), (60, 1), (74, 1), (86, 0)], 2.); wl = c.wrist['_l'].copy(); HL = c.A[:, I['hand_l']].copy(); el = c.pos()[:, I['lowerarm_l']] - c.pos()[:, I['upperarm_l']]
    bones_rot(c, {'spine_01': O(h, 2, 0, 0), 'spine_02': O(h, 3, -2, 1), 'spine_03': O(h, 3, -3, 1), 'neck_01': O(h, 7, 3, 2), 'head': O(h, 10, 8, 6) + O(u, -9, -8, -2), 'clavicle_r': O(h, 0, 0, 12)}); legs(c); hand_to(c, '_l', HL, wl, None, pole=el); retwist(c, '_l'); rub(c, n, 30, 76, (-.88, -.62, -.10), None); legs(c); c.meta.update(hold_seconds=[1.0, 2.5], pelvis_seat_z=round(float(c.root[0, 2]), 4)); return c, False

# ---------------------------------------------------------------- seated
def upper(c, name, k=1., arms=True, sp=1.):   # trunk (and arms) of a standing mocap loop on a seated lower body
    u = load(name); n = min(u.n, c.n); c = Clip(c.A[:n], c.root[:n], c.meta); mean = lambda A: q2m(nrm(m2q(A).mean(0)))
    for b in SPINE + ('neck_01', 'head'):
        i = I[b]; ref = mean(u.A[:, i])
        d = u.A[:n, i] @ ref.T; q = m2q(d); q = np.where(q[:, :1] < 0, -q, q); q = slerp(np.tile([1., 0, 0, 0], (n, 1)), q, np.full(n, sp)); c.A[:, i] = q2m(q) @ c.A[:, i]
    if arms:
        for b in range(rig.n):
            if any(x in rig.names[b] for x in ('clavicle', 'upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')): c.A[:, b] = u.A[:n, b]
    return pin(c)
def sit_talk():
    u = load('talk_f_excited'); c = rep('sit_idle', u.n, 0); c = upper(c, 'talk_f_excited', sp=.8); legs(c)
    for sd, s in (('_l', 1), ('_r', -1)): shift_wrist(c, sd, np.tile(V(.012 * s, -.035, -.02), (c.n, 1)))
    c.wrist = {k: np.tile([0, 0, .9], (c.n, 1)) for k in ('_l', '_r')}; depen(c, sets=('torso', 'thigh'), it=3); legs(c); c.meta['pelvis_seat_z'] = round(float(c.root[0, 2]), 4); return close(c), True
def sit_laugh():
    u = load('laugh'); m = u.n; n = m - 1; c = rep('sit_idle', m, 0); wr = {k: v.copy() for k, v in c.wrist.items()}; HH = {s: c.A[:, I['hand' + s]].copy() for s in ('_l', '_r')}; P = c.pos(); pol = {s: P[:, I['lowerarm' + s]] - P[:, I['upperarm' + s]] for s in ('_l', '_r')}
    c = upper(c, 'laugh', arms=False, sp=1.35); f = np.arange(m); env = pkey(n, [(0, .25), (30, 1), (95, .9), (130, .35), (170, 1), (235, .7), (270, .25)], 4.); ph = 2 * np.pi * np.round(n / 7.4) * f / n; b = np.maximum(0, np.sin(ph)) * env
    bones_rot(c, {'spine_01': O(env, 3, 0, 0), 'spine_02': O(env, 3, 0, 0) + O(b, 1.2, 0, 0), 'spine_03': O(env, 3, 0, 0) + O(b, 1.8, 0, 0), 'neck_01': O(b, -1., 0, 0), 'head': O(env, -5, 0, 0) - O(b, 1.8, 0, 0), 'clavicle_l': O(b, 0, 0, -3), 'clavicle_r': O(b, 0, 0, 3)}); legs(c)
    for s in ('_l', '_r'): hand_to(c, s, HH[s], wr[s], None, pole=pol[s]); retwist(c, s)
    c.meta['pelvis_seat_z'] = round(float(c.root[0, 2]), 4); return close(c), True
def pen_at(c, a, b, name):   # pen between two points, stored relative to hand_r (glTF axes)
    ce = (a + b) / 2; x = nrm(b - a); D = frame_xy(x, np.tile([0, 0, 1.], (c.n, 1))); R = c.R[:, I['hand_r']]; P = c.pos()[:, I['hand_r']]; np.savez(f'{WORK}/pen_{name}.npz', p=ce, q=m2q(D)); return np.einsum('tji,tj->ti', R, ce - P), m2q(T(R) @ D)
def attach(p, q): k = 0; return dict(bone='hand_r', position=[round(float(v), 4) for v in p[k]], quaternion=[round(float(v), 4) for v in np.roll(q[k], -1)])
def sit_shy_f():
    c = load('sit_idle_f'); m = c.n; n = m - 1; t = 2 * np.pi * np.arange(m) / n; o = np.ones(m); gl = pkey(n, [(0, 0), (90, 0), (106, 1), (138, 1), (156, 0)], 2.); r = .5 + .5 * np.sin(4 * t); br = np.sin(3 * t)
    bones_rot(c, {'spine_02': O(o, 3, 0, 0), 'spine_03': O(o, 4, 0, 0) - O(br, .5, 0, 0) + O(gl, -1, -3, 0), 'neck_01': O(o, 7, 0, 0) + O(gl, -4, -6, 0), 'head': O(o, 12, 3, 4) + O(gl, -12, -14, -6), 'clavicle_l': O(o, 0, 0, -3), 'clavicle_r': O(o, 0, 0, 3)}); legs(c)
    mid = V(.0, -.300, .795) + O(np.sin(t), .006, 0, .004); half = .050; fp = lambda k: {'index': np.outer(o, [46, 44, 22, 0]) + O(k, 8, 10, 4, 0), 'middle': np.outer(o, [54, 50, 26, 0]) + O(k, 4, 5, 2, 0), 'ring': [[62, 56, 30, 0]], 'pinky': [[66, 58, 30, 0]], 'thumb': [[34, 14, 10, 10, 14]]}
    for sd, s, k in (('_r', -1, r), ('_l', 1, 1 - r)): arm(c, sd, mid + V(s * half, 0, 0), (-.62 * s, -.78, -.02), (-.50 * s, .12, -.85), (s * .30, .55, -1.), fp(k), local=(tip(sd, 'index', [[50, 49, 24, 0]])[0][0] + V(-.012, .010, 0)))
    c.wrist = {k: np.tile([0, 0, .9], (m, 1)) for k in ('_l', '_r')}; depen(c, sets=('torso',), it=2); P = c.pos(); tp = {s: P[:, I['index_03' + s]] + c.A[:, I['index_03' + s], :, 0] * LEN3['index', s] for s in ('_l', '_r')}; ax = nrm(tp['_l'] - tp['_r']); ce = (tp['_l'] + tp['_r']) / 2 + V(0, .004, -.004); p, q = pen_at(c, ce - ax * .072, ce + ax * .072, 'sit_shy_f'); c.meta.update(attach=attach(p, q), pelvis_seat_z=round(float(c.root[0, 2]), 4)); return close(c), True

# ---------------------------------------------------------------- at the desk, phone, walk
def lean_desk(side=False):
    n = 180; m = n + 1; c = rep('idle_stand_b', m, 60); t = 2 * np.pi * np.arange(m) / n; br = np.sin(3 * t); sw = np.sin(t); o = np.ones(m); lk = pkey(n, [(0, 0), (55, 0), (74, 1), (112, 1), (134, 0)], 2.); y = -10. if side else 0.
    c.root = c.root + V(.03 if side else 0, .020, -.050) + O(sw, .010, .002, 0) + O(br, 0, 0, .0012)
    bones_rot(c, {'pelvis': O(o, 21, y * .3, 0) + O(sw, 0, 1, .8), 'spine_01': O(o, 5, y * .2, 0) - O(br, .3, 0, 0), 'spine_02': O(o, 4, y * .2, 0) - O(br, .5, 0, 0), 'spine_03': O(o, 3, y * .3, 0) - O(br, .7, 0, 0) + O(lk, 0, 2, 0), 'neck_01': O(o, -8, 0, 0) + O(lk, 0, 5, 0), 'head': O(o, -13, 0, 0) + O(lk, -3, 10, -2) + O(sw, .8, 1.5, 0), 'clavicle_l': O(o, 0, 0, -5) - O(br, 0, 0, .5), 'clavicle_r': O(o, 0, 0, 0 if side else 5) + O(br, 0, 0, .5)})
    feet(c, V(.03, -.01, 0) + 0 * o[:, None], V(-.03, .15 if side else .05, 0) + 0 * o[:, None], yl=4, yr=-6); GRIP = {'index': [[4, 10, 8, 7]], 'middle': [[2, 12, 9, 0]], 'ring': [[4, 11, 8, 5]], 'pinky': [[8, 10, 8, 10]], 'thumb': [[8, -6, -14, 6, 8]]}
    for sd, s in (('_l', 1), ('_r', -1)):
        if side and s < 0: continue
        z = .075      # fingertips tented on the desk just inside the edge, 0.345 m ahead (root 0.62 m from the desk centre)
        for _ in range(4):
            d = c.copy(); d.ank = c.ank; arm(d, sd, V((.17 if side else .225) * s, -.345, DESK + z) + 0 * o[:, None], (-.06 * s, -.76, -.64), (0, -.64, -.76), (s * .8, .7, -.1), GRIP); R, P = d.R[:1], d.pos()[:1]; k = np.flatnonzero(rig.vs['hand' + sd]); z += .002 - (float(rig.skin(R, P, k)[..., 2].min()) - DESK)
        c = d
    if side:   # right hand rests on the hip
        P = c.pos(); hp = P[:, I['thigh_r']]; arm(c, '_r', hp + V(-.088, .000, .055) + 0 * o[:, None], (.35, -.55, -.75), (.92, .15, .33), (-.85, .60, -.2), {'index': [[20, 26, 14, 3]], 'middle': [[22, 28, 16, 0]], 'ring': [[26, 32, 18, 0]], 'pinky': [[30, 34, 18, 2]], 'thumb': [[-10, -20, -10, 0, 0]]}, local=V(.050, .020, 0)); depen(c, sets=('thigh', 'torso'), sides=('_r',), margin=.006 and {'torso': .006, 'thigh': .006, 'head': .003}, it=3, elbow=False)
    legs(c); return close(c), True
def lean_desk_side(): return lean_desk(True)
def phone_idle():
    c = load('idle_stand'); m = c.n; n = m - 1; o = np.ones(m); t = 2 * np.pi * np.arange(m) / n; tap = np.zeros(m)
    for f0 in (18, 34, 47, 92, 104, 118, 131, 178, 192): tap += np.exp(-.5 * ((np.arange(m) - f0) / 2.6) ** 2)
    gl = pkey(n, [(0, 0), (136, 0), (150, 1), (170, 1), (184, 0)], 2.); bones_rot(c, {'spine_02': O(o, 2, 0, 0), 'spine_03': O(o, 4, 0, 0), 'neck_01': O(o, 9, -1, 0) - O(gl, 6, 0, 0), 'head': O(o, 15, -4, 0) + O(gl, -15, 12, 0)}); legs(c)
    g = V(-.075, -.300, 1.205) + O(np.sin(t), .003, 0, .003); arm(c, '_r', g, (.52, -.55, .66), (.10, .72, .60), (-.55, .35, -1.), {'index': [[30, 34, 18, 4]], 'middle': [[34, 38, 20, 0]], 'ring': [[36, 40, 22, 0]], 'pinky': [[40, 44, 24, 0]], 'thumb': np.outer(o, [16, -6, 4, 6, 8]) + O(tap, 8, -3, 6, 6, 10)}); R = c.R[:, I['hand_r']]; P = c.pos()[:, I['hand_r']]; H = c.A[:, I['hand_r']]
    ce = P + np.einsum('tij,j->ti', H, V(.088, .034, .004)); D = frame_xy(H[..., 0], H[..., 1]); c.meta['attach'] = attach(np.einsum('tji,tj->ti', R, ce - P), m2q(T(R) @ D)); c.meta['attach']['note'] = 'phone centre: local +X is its long side, +Y the screen normal'; return close(c), True
def walk_f_b():
    c = load('walk_f'); m = c.n; mean = lambda A: q2m(nrm(m2q(A).mean(0))); src = json.load(open(WORK + '/meta.json'))['walk_f']
    for sd in ('_l', '_r'): c.ank[sd][:, 0] *= .62
    d = c.root - c.root.mean(0); c.root = c.root + d * V(.35, 0, .15) + V(0, 0, -.004)
    for b, k in (('pelvis', .55), ('spine_03', .25)):
        i = I[b]; r = mean(c.A[:-1, i]); q = m2q(c.A[:, i] @ r.T); q = np.where(q[:, :1] < 0, -q, q); e = q2m(slerp(np.tile([1., 0, 0, 0], (m, 1)), q, np.full(m, k))); keep = c.A.copy(); c.A[:, i] = e @ c.A[:, i]
    o = np.ones(m); bones_rot(c, {'spine_02': O(o, -2, 0, 0), 'spine_03': O(o, -3, 0, 0), 'neck_01': O(o, 1, 0, 0), 'head': O(o, -2, 0, 0), 'clavicle_l': O(o, 0, 0, 2), 'clavicle_r': O(o, 0, 0, -2)}); legs(c); floor_feet(c); c.meta['speed'] = src['speed']; c.meta['walk'] = True; return close(c), True

# ---------------------------------------------------------------- dance, 118 bpm: 8 beats = 122 frames
BEATS, NB = 8, 122
B = lambda *k: [(x * NB / BEATS, v) for x, v in k]
def dance_base(): c = rep('idle_stand_b', NB + 1, 60); c.root[:, :2] = c.root[0, :2]; f = np.arange(NB + 1) / NB * BEATS; return c, f
def bounce(f, depth=.035, sharp=1.): return -depth * (.5 + .5 * np.cos(2 * np.pi * f)) ** sharp      # lowest on the beat
TWIST = {'index': [[12, 14, 8, 6]], 'middle': [[16, 18, 10, 0]], 'ring': [[22, 24, 12, 3]], 'pinky': [[18, 20, 10, 8]], 'thumb': [[10, 0, 0, 4, 6]]}
def dance_boy():
    c, f = dance_base(); m = c.n; o = np.ones(m); bz = bounce(f, .045); s8 = np.cos(2 * np.pi * f); side = np.sin(np.pi * f / 2 + np.pi / 4) * 1.; A = pkey(NB, B((0, 1), (3.4, 1), (4.1, 0), (7.4, 0)), 2.)     # A: arms up for four beats, then low and wide
    lift = lambda k: pkey(NB, [(((b + .5) * NB / BEATS), 1.) for b in k] + [((b * NB / BEATS), 0.) for b in range(BEATS)] + [(((b + .5) * NB / BEATS), 0.) for b in range(BEATS) if b not in k], .8); kr, kl = lift((0, 2, 4, 6)), lift((1, 3, 5, 7))
    hop = .030 * np.abs(np.sin(np.pi * f)) ** 1.5; c.root = c.root + O(bz + hop - .012, 0, 0, 1) + O(kl - kr, -.030, 0, 0)
    bones_rot(c, {'pelvis': O(kl - kr, 0, 5, 3) + O(o, 3, 0, 0), 'spine_01': O(kl - kr, 0, -3, -4), 'spine_02': O(kl - kr, 0, -4, -4) + O(s8, 2, 0, 0), 'spine_03': O(o, -2, 0, 0) + O(s8, 2.5, 0, 0) + O(kl - kr, 0, -2, -2), 'neck_01': -O(s8, 2, 0, 0), 'head': O(o, -5, 0, 0) - O(s8, 3, 0, 0) + O(kl - kr, 0, 4, 5), 'clavicle_l': O(.5 - .5 * s8, 0, 0, -13) - O(A, 0, 0, 10), 'clavicle_r': O(.5 - .5 * s8, 0, 0, 13) + O(A, 0, 0, 10)})
    feet(c, V(.035, 0, 0) + O(kl, -.02, -.13, .17) + O(hop, 0, 0, .8), V(-.035, 0, 0) + O(kr, .02, -.13, .17) + O(hop, 0, 0, .8), yl=10, yr=-10, pl=24 * kl, pr=24 * kr)
    tw = np.sin(2 * np.pi * f)      # wrists turn once a beat, as if screwing in light bulbs
    for sd, s in (('_l', 1), ('_r', -1)):
        P = c.pos()[:, I['upperarm' + sd]]; up = P + V(.150 * s, -.120, .420) + O(tw, .012 * s, 0, .022); lo = P + V(.330 * s, -.270, -.020) + O(s8, 0, 0, .045); g = lerp(lo, up, A); an = (np.radians(38) * tw)[:, None]
        F = nrm(lerp(np.tile(nrm(V(.75 * s, -.60, .25)), (m, 1)), np.tile(nrm(V(.18 * s, -.10, .98)), (m, 1)), A)); N0 = nrm(lerp(np.tile(V(-.10 * s, -.35, .92), (m, 1)), np.tile(V(-.45 * s, -.88, .0), (m, 1)), A)); N0 = nrm(N0 - dot(N0, F) * F); N = N0 * np.cos(an) + np.cross(F, N0) * np.sin(an); arm(c, sd, g, F, N, nrm(lerp(np.tile(nrm(V(.35 * s, .35, -.9)), (m, 1)), np.tile(nrm(V(.95 * s, -.20, -.15)), (m, 1)), A)), TWIST)
    c.meta.update(bpm=118.03, beats=8); return close(c), True
def dance_girl():
    c, f = dance_base(); m = c.n; o = np.ones(m); bz = bounce(f, .022); s8 = np.cos(2 * np.pi * f); st = np.sin(np.pi * f / 2 * 1.); A = pkey(NB, B((0, 1), (3.3, 1), (4.2, 0), (7.3, 0)), 2.5)      # which arm is up
    sx = pkey(NB, B((0, 1), (1.4, 1), (2, -1), (3.4, -1), (4, 1), (5.4, 1), (6, -1), (7.4, -1)), 3.2); tl = pkey(NB, B((0, 0), (.9, 0), (1.5, 1), (2.1, 0), (4.9, 0), (5.5, 1), (6.1, 0)), 1.2); tr = pkey(NB, B((2.9, 0), (3.5, 1), (4.1, 0), (6.9, 0), (7.5, 1), (8.05, 0)), 1.2)
    c.root = c.root + O(bz - .012, 0, 0, 1) + O(sx, .055, 0, 0); bones_rot(c, {'pelvis': O(sx, 0, 6, -6), 'spine_01': O(sx, 0, -3, 5), 'spine_02': O(sx, 0, -4, 5) + O(s8, 1, 0, 0), 'spine_03': O(o, -2, 0, 0) + O(sx, 0, 4, 2) + O(s8, 1.2, 0, 0), 'neck_01': O(sx, 0, 3, -2), 'head': O(o, 0, 0, 0) + O(sx, 2, 7, -6), 'clavicle_l': O(.5 - .5 * s8, 0, 0, -6) - O(A, 0, 0, 9), 'clavicle_r': O(.5 - .5 * s8, 0, 0, 6) + O(1 - A, 0, 0, 9)})
    feet(c, V(.030, 0, 0) + O(np.clip(tl, 0, 1) ** 2, -.07, .02, 0) + O(np.clip(tl, 0, 1) ** .6, 0, 0, .045), V(-.030, 0, 0) + O(np.clip(tr, 0, 1) ** 2, .07, .02, 0) + O(np.clip(tr, 0, 1) ** .6, 0, 0, .045), yl=8, yr=-8, pl=26 * tl, pr=26 * tr); tw = np.sin(2 * np.pi * f)
    for sd, s, U in (('_l', 1, A), ('_r', -1, 1 - A)):
        P = c.pos()[:, I['upperarm' + sd]]; up = P + V(.075 * s, -.200, .345) + O(tw, .008 * s, 0, .012); lo = P + V(.120 * s, -.300, -.130) + O(tw, .02 * s, 0, .010); g = lerp(lo, up, U) + O(np.sin(np.pi * U), .10 * s, -.03, 0); an = (np.radians(34) * tw)[:, None]
        F = nrm(lerp(np.tile(nrm(V(.35 * s, -.75, .50)), (m, 1)), np.tile(nrm(V(.10 * s, -.15, .98)), (m, 1)), U)); N0 = nrm(lerp(np.tile(V(-.55 * s, -.45, .1), (m, 1)), np.tile(V(-.35 * s, -.92, 0), (m, 1)), U)); N0 = nrm(N0 - dot(N0, F) * F); N = N0 * np.cos(an) + np.cross(F, N0) * np.sin(an); arm(c, sd, g, F, N, nrm(lerp(np.tile(nrm(V(.55 * s, .30, -.9)), (m, 1)), np.tile(nrm(V(.92 * s, -.25, -.35)), (m, 1)), U)), TWIST)
    c.meta.update(bpm=118.03, beats=8); return close(c), True
def dance_shy():
    c, f = dance_base(); m = c.n; o = np.ones(m); bz = bounce(f, .020, .8); s8 = np.cos(2 * np.pi * f); sx = pkey(NB, B((0, 1), (1.5, 1), (2, -1), (3.5, -1), (4, 1), (5.5, 1), (6.15, -1), (7.5, -1)), 1.8); tl = pkey(NB, B((0.9, 0), (1.5, 1), (2.05, 0), (4.9, 0), (5.5, 1), (6.05, 0)), .9); tr = pkey(NB, B((2.9, 0), (3.5, 1), (4.05, 0), (6.9, 0), (7.5, 1), (8.05, 0)), .9); pk = pkey(NB, B((0, 0), (4.6, 0), (5.4, 1), (6.6, 1), (7.4, 0)), 2.)     # peeks up to see who is watching
    c.root = c.root + O(bz - .010, 0, 0, 1) + O(sx, .050, 0, 0); bones_rot(c, {'pelvis': O(sx, 0, 2, -2), 'spine_02': O(o, 3, 0, 0) + O(sx, 0, 0, 2), 'spine_03': O(o, 5, 0, 0) + O(sx, 0, -2, 1) + O(s8, 1.5, 0, 0), 'neck_01': O(o, 6, 0, 0) - O(pk, 6, 0, 0), 'head': O(o, 8, 0, 0) + O(pk, -12, 14, 5) + O(s8, 3, 0, 0), 'clavicle_l': O(o, 0, 0, -7) + O(s8, 0, 0, 3), 'clavicle_r': O(o, 0, 0, 7) - O(s8, 0, 0, 3)})
    feet(c, V(.010, 0, 0) + O(np.clip(tl, 0, 1) ** 2, -.09, .015, 0) + O(np.clip(tl, 0, 1) ** .6, 0, 0, .03), V(-.010, 0, 0) + O(np.clip(tr, 0, 1) ** 2, .09, .015, 0) + O(np.clip(tr, 0, 1) ** .6, 0, 0, .03), yl=2, yr=-2, pl=16 * tl, pr=16 * tr); cl = pkey(NB, B(*[(b + d, v) for b in (0, 2, 4, 6) for d, v in ((.0, 1.), (.62, 1.), (1., 0.), (1.35, .85))]), .5)
    mid = V(.0, -.270, 1.120) + O(sx, .045, 0, 0) + O(s8, 0, 0, .010)
    for sd, s in (('_l', 1), ('_r', -1)): arm(c, sd, mid + O(.006 + .075 * cl, s, 0, 0) + V(0, 0, .012 * s), nrm(V(-.10 * s, -.80, .55) + O(cl, .22 * s, 0, 0)), nrm(V(-1. * s, .0, .10) + O(cl, 0, 0, .1)), (s * .35, .40, -1.), FLAT, local=V(.085, .014, 0))
    c.meta.update(bpm=118.03, beats=8, clap_beats=[1, 3, 5, 7]); return close(c), True

STORY = {f.__name__: f for f in (tuck_hair_f, shy_idle_f, shy_glance_f, lean_locker_f, whisper, nudge, facepalm, rub_neck, sit_rub_neck, sit_talk, sit_laugh, sit_shy_f, lean_desk, lean_desk_side, phone_idle, walk_f_b, dance_boy, dance_girl, dance_shy)}
if __name__ == '__main__':
    f = WORK + '/meta.json'; M = json.load(open(f))
    for name in sys.argv[1:] or STORY:
        c, lp = STORY[name](); kind = 'walk' if c.meta.pop('walk', 0) else 'desk' if name.startswith('lean_desk') else 'authored'; save(c, name, glitch=name == 'sit_talk'); m = dict(c.meta); m.update(name=name, kind=kind, story=True, src=m.get('src', 'mocap base'), loop=lp, frames=c.n - 1, seconds=round((c.n - 1) / FPS, 3)); M[name] = m; print(name, {k: v for k, v in m.items() if k in ('pron_l', 'pron_r', 'frames', 'attach', 'speed')}, flush=True)
    json.dump(M, open(f, 'w'), indent=1, default=float)
