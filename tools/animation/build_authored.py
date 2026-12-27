"""Hand-authored clips: IK keyed, eased, with drag on the followers. python3 tools/animation/build_authored.py [clip ...]"""
import sys, os, json; os.environ.setdefault('VECLIB_MAXIMUM_THREADS', '1'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hand import *
from build_mocap import seat_fix, SEAT, DESK, EDGE
FPS = 30
lerp = lambda a, b, w: a + (b - a) * np.asarray(w)[:, None]
def wrists(c): P = c.pos(); return {sd: P[:, I['hand' + sd]].copy() for sd in ('_l', '_r')}
def finger_now(c, sd): return {k: np.stack([m2q(T(c.A[:, I[('hand' if q == 1 else f'{k}_0{q - 1}') + sd]]) @ c.A[:, I[f'{k}_0{q}{sd}']]) for q in (1, 2, 3)], 1) for k in FN + ('thumb',)}
def mix_fingers(c, sd, base, w):
    """blend the current finger pose towards base (from finger_now) by 1-w"""
    cur = finger_now(c, sd); H = c.A[:, I['hand' + sd]]
    for k in cur:
        M = H
        for q in range(3): M = M @ q2m(slerp(base[k][:, q], cur[k][:, q], w)); c.A[:, I[f'{k}_0{q + 1}{sd}']] = M
def mix_arm(c, base, sd, w):
    """blend hand position/orientation from base clip to c by w (t,), re-solving the arm"""
    P0, P1 = base.pos()[:, I['hand' + sd]], c.pos()[:, I['hand' + sd]]; H = mslerp(base.A[:, I['hand' + sd]], c.A[:, I['hand' + sd]], w); return H, lerp(P0, P1, w)

def adjust_glasses():
    n = 64; c = still('m_idle_neutral_02', 40, n); legs(c); base = c.copy(); base.ank = c.ank
    # the body settles, head dips to meet the hand, tiny lift on the nudge
    d = key(n, [(4, 0), (20, 1), (38, 1), (54, 0)], 1.5); nud = key(n, [(25, 0), (30, 1), (34, 1), (40, .35), (46, 0)], .8)
    bones_rot(c, {'spine_02': np.outer(d, [2, -1.5, 0]), 'spine_03': np.outer(d, [2, -2, 0]), 'neck_01': np.outer(d, [3, -2, 0]), 'head': np.outer(d, [6, -4, 2]) + np.outer(nud, [-3.5, 0, 0]), 'clavicle_r': np.outer(key(n, [(3, 0), (19, 1), (40, 1), (58, 0)], 1.5), [0, 0, 7])})
    P = c.pos(); Hd = c.A[:, I['head']]; E = P[:, I['head']] + Hd @ EYE
    # head frame: X up, Y forward, Z to his left
    pin = np.array([.110, .066, .020]); th_i = solve_finger('_r', 'index', pin + [0, 0, .008], (38, 45, 25, 0)); th_t = solve_thumb('_r', pin - [0, .004, .010], (25, 0, 10, 10, 20))
    tgt = E + np.einsum('tij,tj->ti', Hd, np.array([-.004, .008, -.073]) + np.outer(nud, [.007, -.003, 0]))
    H = Hd @ frame_xy(np.array([.80, -.42, .42]), np.array([.30, -.35, .90]))    # fingers up and in, palm to the cheek
    fingers(c, '_r', {'index': th_i[None], 'thumb': th_t[None], 'middle': [[34, 38, 22, 0]], 'ring': [[44, 46, 28, 0]], 'pinky': [[50, 46, 28, 0]]})
    hand_to(c, '_r', H, tgt, pin, pole=np.array([-.30, -.05, -1.]))
    w = key(n, [(2, 0), (21, 1), (37, 1), (59, 0)], 1.8); wh = key(n, [(3, 0), (23, 1), (37, 1), (58, 0)], 1.8)
    p1 = c.pos()[:, I['hand_r']]; p0 = base.pos()[:, I['hand_r']]; arc = np.sin(np.pi * w) [:, None] * np.array([-.03, -.10, 0]); p = lerp(p0, p1, w) + arc
    grip = c.copy(); Hv = np.broadcast_to(frame_xy(np.array([.15, -.85, .35]), np.array([1., .1, -.25])), (n, 3, 3))   # half way: fingers forward, palm in
    Hm = mslerp(mslerp(base.A[:, I['hand_r']], Hv, wh), mslerp(Hv, grip.A[:, I['hand_r']], wh), wh)
    BP = base.pos(); a_ = BP[:, I['upperarm_r']]; x_ = nrm(BP[:, I['hand_r']] - a_); e_ = BP[:, I['lowerarm_r']] - a_; e_ = nrm(e_ - dot(e_, x_) * x_)
    k_ = np.clip((w - .2) / .65, 0, 1); k_ = k_ * k_ * (3 - 2 * k_); pole = lerp(nrm(e_ * [1, 1, .3] + [-.25, .25, 0]), np.tile([-.30, -.05, -1.], (n, 1)), k_)   # elbow leaves the side of the body only once the hand is up
    fb = finger_now(base, '_r'); hand_to(c, '_r', Hm, p, None, pole); mix_fingers(c, '_r', fb, key(n, [(6, 0), (23, 1), (37, 1), (46, 0)], 1.))
    retwist(c, '_r'); legs(c); c.meta.update(grip_frames=[23, 38], nudge_peak=32); return c, False

def pen_spin():
    n = 45; c = still('m_idle_neutral_02', 60, n + 1); f = np.arange(n + 1); ph = 2 * np.pi * f / n
    c.A[:] = c.A[:1]; c.root[:] = c.root[:1]; c.ank = {k: v[:1].repeat(n + 1, 0) for k, v in c.ank.items()}; legs(c)
    br = np.sin(ph) * .5
    # spin timing: wind up, 360 degrees round the thumb, catch, settle
    s0, s1 = 12, 23; a = key(n + 1, [(0, 0), (6, 0), (11, -16), (s0 + 1, 0), (17, 185), (21, 338), (s1 + 1, 372), (28, 358), (32, 360), (n, 360)], .5)
    kick = key(n + 1, [(0, 0), (8, 0), (11, .5), (14, 1), (18, .85), (23, .25), (27, 0), (n, 0)], .7)
    bones_rot(c, {'spine_03': np.outer(br, [.8, 0, 0]), 'neck_01': np.tile([5, -4, 0], (n + 1, 1)), 'head': np.tile([10, -9, 0], (n + 1, 1)) + np.outer(br, [.6, 0, .5]), 'clavicle_r': np.tile([0, 0, 2], (n + 1, 1))})
    # grip point in the hand frame: thumb pad against index + middle pads
    pin = np.array([.118, .058, .018]); gap = .0052; pr = .0050
    ti = solve_finger('_r', 'index', pin + [.004, -.006, .014], (40, 38, 22, 0)); tm = solve_finger('_r', 'middle', pin + [.008, -.006, -.010], (44, 36, 22, 0)); tt = solve_thumb('_r', pin + [-.004, .008, .002], (30, 0, 10, 5, 10))
    ex = lambda x, d: np.asarray(x)[None] + np.outer(kick, d); drag = np.roll(kick, 1)
    fingers(c, '_r', {'index': ex(ti, [-24, -20, -12, 3]), 'middle': ex(tm, [-30, -10, -8, 0]), 'thumb': ex(tt, [0, 0, 3, -7, -8]),
        'ring': np.array([[46, 42, 24, 0]]) + np.outer(drag, [-14, -6, -3, 0]), 'pinky': np.array([[48, 40, 24, 2]]) + np.outer(drag, [-10, -6, -3, 0])})
    flick = np.outer(kick, [0, .006, .010]); W0 = np.array([-.150, -.265, 1.20]) + flick + np.outer(br, [0, 0, .003])
    H0 = frame_xy(np.array([.50, -.74, .42]), np.array([.80, .42, -.30])); H = H0[None] @ rz(-5 * kick) @ rx(7 * kick)
    hand_to(c, '_r', H, W0, None, pole=np.array([-.45, .55, -1.])); retwist(c, '_r')
    # pen: held between the pads, then rolling round the thumb (tangent to it), so contact never breaks
    P = c.pos(); R = c.R; h = I['hand_r']; b2, b3 = I['thumb_02_r'], I['thumb_03_r']; Ft = c.A[:, b3]
    tp = P[:, b3] + Ft[..., 0] * (LEN3['thumb', '_r'] - .013); u = Ft[..., 0]      # axis of the spin = thumb
    P_ = {k: P[:, I[f'{k}_03_r']] + c.A[:, I[f'{k}_03_r'], :, 0] * LEN3[k, '_r'] for k in ('index', 'middle')}
    e1 = nrm(Ft[..., 1]); e2 = np.cross(u, e1); an = np.radians(a); r = .0085 + pr
    rad = np.cos(an)[:, None] * e1 + np.sin(an)[:, None] * e2; tan = -np.sin(an)[:, None] * e1 + np.cos(an)[:, None] * e2
    out = key(n + 1, [(0, 0), (s0, 0), (17, 1), (22, .4), (26, 0), (n, 0)], .6); cen = tp + rad * (r + .003 * out)[:, None] - tan * .012
    D = frame_xy(tan, rad) ; D[-1] = D[0]; cen[-1] = cen[0]
    np.savez(WORK + '/pen_pen_spin.npz', p=cen, q=m2q(D))
    L = T(R[:, h]) @ D; lp = np.einsum('tji,tj->ti', R[:, h], cen - P[:, h]); q = m2q(L)
    for t in range(1, len(q)):
        if q[t] @ q[t - 1] < 0: q[t] *= -1
    tr = dict(clip='pen_spin', fps=FPS, frames=n + 1, duration=n / FPS, loop=True, parent='hand_r', space='local space of the hand_r bone node (glTF/three.js axes), metres', penAxis='+X is the pen length (tip end), origin at the pen centre', order='position [x,y,z], quaternion [x,y,z,w]', times=[round(t / FPS, 4) for t in range(n + 1)],
              position=[[round(float(v), 5) for v in x] for x in lp], quaternion=[[round(float(v), 5) for v in (x[1], x[2], x[3], x[0])] for x in q], spinFrames=[s0, s1])
    os.makedirs('public/models', exist_ok=True); json.dump(tr, open('public/models/pen_spin_track.json', 'w'))
    legs(c); c.meta.update(spin=[s0, s1]); 
    for y in (c.A, c.root): y[-1] = y[0]
    return c, True

def lean_base(n, src, fr, pitch, back, drop, spread=.0):
    c = still(src, fr, n); c.root = c.root + np.array([0, back, -drop]); return c

def pen_flick(dth=0., lift=None, lz=.032, depth=0, swing=None):
    n = 37; hit = 20; lift = np.zeros(37) if lift is None else lift; c = still('m_idle_neutral_02', 60, n); c.root += np.array([.0, .045, -.045]); c.ank = {'_l': c.ank['_l'] + [.03, -.05, 0], '_r': c.ank['_r'] + [-.02, .07, 0]}
    go = key(n, [(0, .72), (9, 1), (hit, 1.04), (28, .98), (n - 1, .80)], 1.); sn = key(n, [(14, 0), (18, -.4), (hit + 1, 1), (26, .35), (n - 1, 0)], .6)
    bones_rot(c, {'pelvis': np.outer(go, [16, 4, 0]), 'spine_01': np.outer(go, [9, 2, 0]), 'spine_02': np.outer(go, [9, 2, 0]), 'spine_03': np.outer(go, [8, 2, 0]) + np.outer(sn, [2, 3, 0]), 'neck_01': np.outer(go, [2, -2, 0]), 'head': np.outer(go, [-9, -6, 0]) + np.outer(sn, [-3, 0, 0]), 'clavicle_r': np.outer(go, [0, 0, -3])})
    legs(c)
    # left hand carries weight on the desk
    fingers(c, '_l', {'index': [[4, 6, 4, 5]], 'middle': [[2, 6, 4, 0]], 'ring': [[4, 6, 4, 4]], 'pinky': [[8, 8, 4, 8]], 'thumb': [[-12, 6, -8, -8, -8]]})
    HL = frame_xy(np.array([-.30, -.95, .0]), np.array([0, 0, -1.])); hand_to(c, '_l', HL, np.array([.265, -.330, DESK + lz]), None, pole=np.array([.8, .7, -.2])); retwist(c, '_l')
    # right hand: ready above the pen -> cock -> flick -> follow through
    tp = np.array([-.050, -.400, DESK + .016])       # where the index nail meets the pen
    cock = np.array([54, 88, 46, 0.]); ext = np.array([8, 9, 5, 0.]); rest = np.array([32, 30, 16, 0.]); post = np.array([18, 20, 10, 0.])
    fi = key(n, [(0, rest), (4, rest), (11, cock), (hit - 3, cock + [5, 4, 2, 0]), (hit, ext + [14 + dth, 16, 6, 0]), (hit + 2, ext), (29, post), (n - 1, rest)], .25)
    nail = pad('_r', 'index', [cock], r=-.010)[0]; tt = solve_thumb('_r', nail + [.006, .001, 0], (45, 0, 20, 20, 30)); tr = np.array([12, 0, 5, 5, 8.]); topen = np.array([14, 6, -6, -4, 0.])
    ft = key(n, [(0, tr), (4, tr), (11, tt), (hit - 2, tt), (hit + 1, topen), (29, tr), (n - 1, tr)], .4)
    curl = key(n, [(0, .6), (11, 1), (hit - 2, 1.05), (hit + 2, .75), (n - 1, .6)], .8)
    fl = fi.copy()
    if swing is not None: fl[:, 0] += swing
    fingers(c, '_r', {'index': fl, 'thumb': ft, 'middle': np.outer(curl, [74, 88, 48, 0]), 'ring': np.outer(np.roll(curl, 1), [78, 90, 48, 0]), 'pinky': np.outer(curl, [78, 86, 46, 0])})
    # palm down, rolled a little so the thumb side is lower and visible
    pit = key(n, [(0, -4), (11, 8), (hit - 2, 11), (hit + 2, -7), (29, -4), (n - 1, -4)], .6)
    H = frame_xy(np.array([.16, -.98, 0]), np.array([.34, .05, -.94]))[None] @ rz(pit)
    ex_tip = pad('_r', 'index', [fi[hit]], r=-.008)[0]; W = tp - H[hit] @ ex_tip
    off = key(n, [(0, [-.035, .075, .070]), (5, [-.02, .05, .050]), (13, [0, .012, .004]), (hit - 2, [0, .016, .001]), (hit, [0, 0, 0]), (hit + 3, [.004, -.030, .018]), (30, [-.01, .015, .045]), (n - 1, [-.03, .065, .065])], .5)
    off -= off[hit]; hand_to(c, '_r', H, W + off + lift[:, None] * [0, 0, 1.], None, pole=np.array([-.75, .55, -.35])); retwist(c, '_r')
    R, P = c.R, c.pos(); V = rig.skin(R, P); lo = {}
    for sd in ('_l', '_r'): k = rig.vs['hand' + sd] | rig.vs['fore' + sd]; lo[sd] = np.where(V[:, k, 1] < EDGE + .01, V[:, k, 2], 9).min(1) - DESK
    tips = P[:, I['index_03_r']] + c.A[:, I['index_03_r'], :, 0] * LEN3['index', '_r']
    if depth < 12:   # 1: flex the index until the other knuckles clear the desk with its tip on the pen; 2: lift the hand elsewhere; 3: keep the tip off the desk mid swing
        lz2 = lz + .003 - float(np.median(lo['_l'])); short = .002 - lo['_r'][hit]
        if depth < 6 and abs(short) > .0015 and dth + short * 500 > -10: return pen_flick(dth + float(np.clip(short / .085 * 57, -15, 15)), None, lz2, depth + 1)
        need = np.maximum(0, .003 - lo['_r']); need[hit - 3:hit + 1] = 0; sw = np.zeros(n) if swing is None else swing.copy()
        low = np.maximum(0, DESK + .008 - tips[:, 2]); low[:hit - 3] = 0; low[hit] = 0; low[hit + 4:] = 0; sw -= low / .085 * 50
        if need.max() > .001 or low.max() > .001:
            need = np.max([np.roll(need, q) for q in (-1, 0, 1)], 0); lf = lift + smooth(need, 1.); lf[hit] = 0; return pen_flick(dth, lf, lz2, max(depth, 6) + 1, sw)
    for sd in lo: c.meta['desk' + sd] = [round(float(lo[sd].min()), 4), int(lo[sd].argmin())]
    ti = tips[hit]; print('flick tip', np.round(ti, 3), 'index flex', round(dth, 1), 'lift', lift.round(3).max()); print('tip y,z', [(round(float(v[1]), 3), round(float(v[2] - DESK), 3)) for v in tips[8:28]])
    c.meta.update(contact_frame=hit, contact_seconds=round(hit / FPS, 3), contact_tip_blender=[round(float(v), 3) for v in ti]); legs(c); return c, False

def lean_watch():
    n = 135; c = still('m_idle_neutral_02', 60, 1); m = n + 1; c = Clip(c.A[:1].repeat(m, 0), c.root[:1].repeat(m, 0), c.meta) ; p0 = still('m_idle_neutral_02', 60, 1); f = np.arange(m); t = 2 * np.pi * f / n
    br = np.sin(2 * t); sway = np.sin(t + .6); look = np.sin(t) ** 3
    c.ank = {'_l': p0.ank['_l'].repeat(m, 0) + [.075, -.02, 0], '_r': p0.ank['_r'].repeat(m, 0) + [-.075, .03, 0]}
    c.root = c.root + np.array([0, .185, -.085]) + np.outer(sway, [.012, .002, 0]) + np.outer(br, [0, 0, .0015])
    one = np.ones(m)
    bones_rot(c, {'pelvis': np.outer(one, [30, 0, 0]) + np.outer(sway, [0, 1, .8]), 'spine_01': np.outer(one, [8, 0, 0]) - np.outer(br, [.5, 0, 0]), 'spine_02': np.outer(one, [7, 0, 0]) - np.outer(br, [.7, 0, 0]), 'spine_03': np.outer(one, [4, 0, 0]) - np.outer(br, [1.0, 0, 0]) + np.outer(look, [0, 2, 0]),
                  'neck_01': np.outer(one, [-12, 0, 0]) + np.outer(look, [0, 3, 0]), 'head': np.outer(one, [-20, 0, 0]) + np.outer(np.roll(look, 0), [1.5, 6, -1.5]), 'clavicle_l': np.outer(br, [0, 0, -.8]) + [0, 0, -5], 'clavicle_r': np.outer(br, [0, 0, .8]) + [0, 0, 5]})
    # knees point a little outwards
    for sd, s in (('_l', 1), ('_r', -1)):
        for b in ('foot', 'ball'): c.A[:, I[b + sd]] = rz(9 * s) @ c.A[:, I[b + sd]]
        ik(c, 'leg', sd, c.ank[sd], pole=np.array([.22 * s, -1, .1]))
    P = c.pos()
    for sd, s in (('_l', 1), ('_r', -1)):
        kn, hp = P[:, I['calf' + sd]], P[:, I['thigh' + sd]]; ax = nrm(kn - hp); fr = nrm(np.cross(np.cross(ax, [0, -1., 0.3]), ax))   # front of the thigh
        H = frame_xy(nrm(ax + np.array([-.55 * s, 0, 0])), -fr)
        fingers(c, sd, {'index': [[24, 22, 10, 3]], 'middle': [[24, 24, 12, 0]], 'ring': [[26, 26, 12, 1]], 'pinky': [[28, 26, 12, 3]], 'thumb': [[-4, -8, -14, 0, 5]]})
        hand_to(c, sd, H, kn - ax * .055 + fr * .085, np.array([.075, 0, 0]), pole=np.array([1.0 * s, .30, .1])); retwist(c, sd)
    depen(c, sets=('thigh', 'torso'), margin=.006, it=4, attract=.04)
    for y in (c.A, c.root): y[-1] = y[0]
    return c, True

def sit_turn_back():
    n = 105; c = still('m_sit_chair_breathe_01', 22, n + 1); seat_fix(legs(c)); legs(c); lap_fix(c); base = c.copy(); wr = wrists(c)
    k = lambda d=0, o=0.: key(n + 1, [(6 + d, 0), (12 + d, -o), (38 + d, 1.03), (46 + d, 1), (64 + d, .985), (92 + min(d, 6), 0)], 1.6)
    hd, nk, up_, lo, pv = k(0, .02), k(2), k(5), k(8), k(9)
    Y = lambda w, y, p=0, r=0: np.outer(w, [p, y, r])
    bones_rot(c, {'pelvis': Y(pv, 7), 'spine_01': Y(lo, 10, 1), 'spine_02': Y(lo, 12, 1), 'spine_03': Y(up_, 14, 0, 2), 'neck_01': Y(nk, 20), 'head': Y(hd, 38, 3, -5), 'clavicle_l': Y(up_, 7), 'clavicle_r': Y(up_, 7)})
    legs(c)
    # right hand travels across to the left thigh, left hand plants beside the hip
    w = key(n + 1, [(8, 0), (36, 1), (66, 1), (94, 0)], 1.5); lift = np.sin(np.pi * np.clip(w, 0, 1))[:, None]
    H0, H1 = {}, {}
    goal_r = np.array([.085, -.300, .665]); Hr = frame_xy(np.array([.62, -.76, -.12]), np.array([-.05, -.12, -1.])); goal_l = np.array([.205, -.150, .655]); Hl = frame_xy(np.array([-.05, -.98, -.10]), np.array([-.30, .0, -.95]))
    for sd, g, Hg, po in (('_r', goal_r, Hr, np.array([-.7, .7, -.3])), ('_l', goal_l, Hl, np.array([.6, .9, -.2]))):
        p = lerp(wr[sd], np.tile(g, (n + 1, 1)), w) + lift * [0, 0, .035]; H = mslerp(base.A[:, I['hand' + sd]], np.tile(Hg, (n + 1, 1, 1)), w)
        P = base.pos(); a = P[:, I['upperarm' + sd]]; x = nrm(P[:, I['hand' + sd]] - a); e = P[:, I['lowerarm' + sd]] - a; e = nrm(e - dot(e, x) * x)
        hand_to(c, sd, H, p, None, pole=nrm(lerp(e, np.tile(nrm(po), (n + 1, 1)), w))); retwist(c, sd)
    c.wrist = {k_: np.tile([0, 0, .9], (n + 1, 1)) for k_ in ('_l', '_r')}; depen(c, sets=('torso',), it=3); lap_fix(c, fwd=0); legs(c); c.A[-1] = c.A[0]; c.root[-1] = c.root[0]; c.meta.update(held=[44, 68], held_seconds=[round(44 / 30, 2), round(68 / 30, 2)]); return c, False
def shrug_arms(c, w, wh, goal, palm, fing, pole):
    """both hands to mirrored goals (character's right given) with weight w, orientation with wh"""
    base = c.copy(); base.ank = c.ank; n = c.n
    for sd, m in (('_r', 1.), ('_l', -1.)):
        mx = np.array([m, 1, 1]); a = c.pos()[:, I['upperarm' + sd]]; p0 = c.pos()[:, I['hand' + sd]]; H1 = np.tile(frame_xy(np.array(fing) * mx, np.array(palm) * mx), (n, 1, 1)); g = a + np.array(goal) * mx
        e = c.pos()[:, I['lowerarm' + sd]] - a; x = nrm(p0 - a); e = nrm(e - dot(e, x) * x); fb = finger_now(c, sd)
        fingers(c, sd, {'index': [[8, 14, 8, 2]], 'middle': [[14, 18, 10, 0]], 'ring': [[18, 22, 12, 0]], 'pinky': [[20, 24, 12, -3]], 'thumb': [[-6, 4, -4, 4, 6]]})
        hand_to(c, sd, mslerp(base.A[:, I['hand' + sd]], H1, wh), lerp(p0, g, w) + np.sin(np.pi * w)[:, None] * [0, -.03, 0], None, pole=nrm(lerp(e, np.tile(nrm(np.array(pole) * mx), (n, 1)), w))); mix_fingers(c, sd, fb, wh); retwist(c, sd)

def shrug():
    n = 61; c = still('m_idle_neutral_02', 40, n); legs(c); w = key(n, [(4, 0), (17, 1.04), (22, 1), (33, 1), (52, 0)], 1.3); wh = np.clip(key(n, [(6, 0), (20, 1), (34, 1), (54, 0)], 1.3), 0, 1); u = key(n, [(2, 0), (13, 1.05), (18, 1), (30, .95), (44, 0)], 1.2)
    bones_rot(c, {'spine_03': np.outer(u, [-2, 0, 0]), 'neck_01': np.outer(u, [4, 0, 3]), 'head': np.outer(wh, [-3, 5, 7]), 'clavicle_r': np.outer(u, [0, 0, 17]), 'clavicle_l': np.outer(u, [0, 0, -17])})
    shrug_arms(c, w, wh, [-.13, -.25, -.235], [.10, -.25, 1.], [-.62, -.75, .10], [-.12, .55, -.8]); legs(c); c.meta['peak_seconds'] = [.6, 1.1]; return c, False

def sit_shrug():
    n = 73; c = still('m_sit_chair_breathe_01', 22, n); seat_fix(legs(c)); legs(c); lap_fix(c); w = key(n, [(4, 0), (19, 1.04), (24, 1), (40, 1), (62, 0)], 1.4); wh = np.clip(key(n, [(6, 0), (22, 1), (41, 1), (62, 0)], 1.4), 0, 1); u = key(n, [(2, 0), (14, 1.05), (19, 1), (36, .95), (52, 0)], 1.2)
    bones_rot(c, {'spine_03': np.outer(u, [-2, 0, 0]), 'neck_01': np.outer(u, [4, 0, -3]), 'head': np.outer(wh, [-3, -5, -7]), 'clavicle_r': np.outer(u, [0, 0, 16]), 'clavicle_l': np.outer(u, [0, 0, -16])})
    shrug_arms(c, w, wh, [-.11, -.29, -.22], [.10, -.25, 1.], [-.55, -.80, .10], [-.2, .5, -.8]); legs(c); c.A[-1] = c.A[0]; c.root[-1] = c.root[0]; c.meta['peak_seconds'] = [.67, 1.33]; return c, False

ALL = dict(shrug=shrug, sit_shrug=sit_shrug, adjust_glasses=adjust_glasses, pen_spin=pen_spin, pen_flick=pen_flick, lean_watch=lean_watch, sit_turn_back=sit_turn_back)
if __name__ == '__main__':
    f = WORK + '/meta.json'; M = json.load(open(f))
    for name in sys.argv[1:] or ALL:
        c, lp = ALL[name](); save(c, name, glitch=False); m = dict(c.meta); m.update(name=name, kind='authored', loop=lp, frames=c.n - 1, seconds=round((c.n - 1) / FPS, 3)); M[name] = m; print(name, {k: v for k, v in m.items() if not k.startswith('twist')})
    json.dump(M, open(f, 'w'), indent=1, default=float)
