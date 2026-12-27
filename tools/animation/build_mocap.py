"""Retarget every mocap clip. python3 tools/animation/build_mocap.py [clip ...]"""
import sys, os, json; os.environ.setdefault('VECLIB_MAXIMUM_THREADS', '1'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rt import *
SEAT, DESK, EDGE = .45, .75, -.25
# name: (source, start, end, blend, kind, one_shot)
C = {
 'walk_cool': ('m_walk_cool_01', 0, None, 0, 'walk'), 'walk_neutral': ('m_walk_neutral_01', 0, None, 0, 'walk'), 'walk_f': ('f_walk_neutral_01', 0, None, 0, 'walk'),
 'idle_stand': ('m_idle_neutral_01', 102, 331, 14, 'stand'), 'idle_stand_b': ('m_idle_neutral_02', 24, 323, 14, 'stand'), 'idle_stand_f': ('f_idle_neutral_01', 214, 429, 14, 'stand'),
 'look_around': ('m_idle_look_around_01', 0, None, 0, 'stand', 1), 'touch_hair': ('m_idle_touch_hair_01', 0, None, 0, 'stand', 1),
 'sit_idle': ('m_sit_chair_breathe_01', 22, 258, 12, 'sit'), 'sit_idle_b': ('m_sit_chair_idle_neutral_01', 127, 341, 14, 'sit'), 'sit_idle_f': ('f_sit_chair_breathe_01', 81, 280, 12, 'sit'),
 'sit_look': ('m_sit_chair_idle_look_around', 0, None, 0, 'sit', 1), 'sit_hair': ('m_sit_chair_idle_touch_hair', 0, None, 0, 'sit', 1), 'sit_hair_f': ('f_sit_chair_idle_touch_hair', 0, None, 0, 'sit', 1),
 'sit_think': ('m_sit_chair_gestic_thoughtful', 141, 300, 14, 'sit'),
 'sit_desk': ('m_sit_table_breathe_01', 22, 259, 12, 'desk'), 'sit_desk_f': ('f_sit_table_breathe_01', 71, 277, 12, 'desk'),
 'sit_desk_think': ('m_sit_table_gestic_thoughtful', 163, 320, 14, 'desk'), 'sit_desk_yawn': ('m_sit_table_idle_yawn', 0, None, 0, 'desk', 1),
 'sit_down': ('m_sit_down_chair_01', 0, None, 0, 'down', 1), 'stand_up': ('m_sit_stand_up_chair_01', 0, None, 0, 'upc', 1),
 'cheer_a': ('m_cheer_01', 281, 497, 12, 'stand'), 'cheer_b': ('m_cheer_04', 0, None, 0, 'stand'), 'cheer_c': ('m_cheer_03', 0, None, 0, 'stand'),
 'cheer_f': ('f_cheer_01', 211, 381, 12, 'stand'), 'cheer_f_b': ('f_cheer_04', 0, None, 0, 'stand'),
 'clap': ('m_claphands_01', 45, 133, 8, 'stand'), 'clap_f': ('f_claphands_01', 66, 298, 10, 'stand'),
 'talk': ('m_gestic_talk_neutral_01', 338, 558, 12, 'stand'), 'talk_excited': ('m_gestic_talk_excited_01', 43, 289, 12, 'stand'), 'talk_cool': ('m_gestic_talk_cool', 951, 1163, 12, 'stand'),
 'talk_f': ('f_gestic_talk_neutral_01', 566, 793, 12, 'stand'), 'talk_f_excited': ('f_gestic_talk_excited_01', 226, 445, 12, 'stand'),
 'present_f': ('f_gestic_presentation_left_01', 13, 217, 12, 'stand'), 'laugh': ('m_gestic_laugh_loud', 14, 309, 12, 'stand'), 'laugh_f': ('f_gestic_laugh_low', 48, 201, 12, 'stand'),
   # shrug and sit_shrug are in build_authored.py: the captured ones are too faint to read
 'nod': ('m_gestic_listen_accept_01', 0, None, 0, 'stand', 1), 'shake_head': ('m_gestic_listen_deny_01', 0, None, 0, 'stand', 1),
 'sad': ('m_gestic_listen_sad_01', 215, 514, 14, 'stand'), 'wave': ('m_wave_01', 0, None, 0, 'stand', 1),
 # extras beyond the contract
 'sit_desk_look': ('m_sit_table_idle_look_around', 0, None, 0, 'desk', 1), 'sit_desk_think_f': ('f_sit_table_gestic_thoughtful', 160, 300, 14, 'desk'),
 'cheer_wild': ('m_cheer_02', 0, None, 0, 'stand'), 'walk_stop': ('m_walk_stop', 0, None, 0, 'stop', 1),
}
def seat_fix(c, w=None):
    """lower the pelvis so that the skin of the seat touches a 0.45 m chair; feet stay on the floor"""
    k = np.flatnonzero((rig.vs['torso'] | rig.vs['thigh'])); i = c.root[:, 2].argmin(); q = c.cut(i, i + 1); V = rig.skin(q.R, q.pos(), k)[0] - [*q.root[0][:2], 0]
    b = (V[:, 1] > -.12) & (V[:, 1] < .2) & (abs(V[:, 0]) < .22); dz = SEAT + .002 - V[b][:, 2].min(); w = 1. if w is None else w
    c.root[:, 2] += dz * w; c.meta['pelvis_seat_z'] = round(float(c.root[i, 2]), 4); return c, dz
def hands_near(c):
    """keep the real wrist separation when the hands work together (clap, folded hands)"""
    s, sl = c.src, c.sl; ws = c.wrist; d = ws['_l'] - ws['_r']; D = np.linalg.norm(d, axis=1); w = smooth(1 - ease((D - .22) / .16), 2)[:, None]
    if w.max() < .02: return c
    P = c.pos(); sh = lambda a, b: (a + b) / 2; sm = sh(s.P['L UpperArm'][sl], s.P['R UpperArm'][sl]); tm = sh(P[:, I['upperarm_l']], P[:, I['upperarm_r']])
    mid = tm + (sh(ws['_l'], ws['_r']) - sm) * rig.arm / s.arm
    for sd, sg in (('_l', .5), ('_r', -.5)): p = P[:, I['hand' + sd]]; ik(c, 'arm', sd, p + (mid + sg * d - p) * w)
    return c
def desk_low(c, sd, step=2, part='hand'):
    k = np.flatnonzero(rig.vs[part + sd]); R, P = sample(c, step); V = rig.skin(R, P, k); z = np.where(V[..., 1] < EDGE + .01, V[..., 2], 9.)
    return z.min(1)
def fore_clear(c, sd):
    """smallest outward elbow swing that keeps the forearm above the desk"""
    st = max(2, c.n // 40); z0 = desk_low(c, sd, st, 'fore')
    if z0.min() > DESK - .004: return
    G = np.radians(np.arange(0, 100, 6)); Z = []
    for g in G: q = c.copy(); swivel(q, sd, np.full(c.n, g)); Z.append(desk_low(q, sd, st, 'fore'))
    Z = np.array(Z); ok = Z > DESK - .004; best = np.where(ok.any(0), ok.argmax(0), Z.argmax(0)); ph = up(G[best][:, None], st, c.n)[:, 0]
    swivel(c, sd, smooth(ph, 5))
def desk_fix(c, final=True):
    """hands that rest in the source rest on the 0.75 m top; nothing goes through it"""
    for sd in ('_l', '_r'):
        wz = c.wrist[sd][:, 2]; w = smooth(1 - ease((wz - .84) / .08), 2)
        for q in range(4):
            z = up(desk_low(c, sd)[:, None], 2, c.n)[:, 0]; tgt = DESK + .003
            lift = np.maximum(0, tgt - z); drop = np.where(z < 5, np.minimum(0, tgt - z), 0) * w
            if q == 0: c.meta['desk0' + sd] = (round(float(z.min() - DESK), 3), round(float(np.median(z) - DESK), 3))
            d = np.zeros((c.n, 3)); d[:, 2] = smooth(np.clip(lift + drop, -.12, .15), 2); shift_wrist(c, sd, d)
            if q < 3 and not ('think' in c.name and sd == '_r'): fore_clear(c, sd)
        c.meta['desk' + sd] = [round(float(desk_low(c, sd, 2, p).min() - DESK), 4) for p in ('hand', 'fore')]
    return c
def unlean(c, sd):
    """elbow-on-desk poses: straighten the back until the elbow sits on the desk instead of in it"""
    tot = 0
    for q in range(6):
        k = np.flatnonzero(rig.vs['fore' + sd] | (rig.W[:, I['upperarm' + sd]] > .5)); R, P = sample(c, 8); V = rig.skin(R, P, k); z = np.where(V[..., 1] < EDGE + .03, V[..., 2], 9.).min(1); g = DESK - np.median(z)
        if g > 8 or abs(g) < .002 or z.min() > 5: break
        d = np.clip(g / .30, -.15, .15); tot += d
        for b in ('spine_01', 'spine_02'): c.rot_sub(b, rx(-np.degrees(d) / 2))
        c.rot_sub('head', rx(np.degrees(d) * .5))
    c.meta['unlean_deg'] = round(float(np.degrees(tot)), 1); return c
def build(name):
    src, a, b, x, kind = C[name][:5]; stand = kind in ('stand', 'walk', 'stop'); clp = name.startswith('clap')
    c = retarget(src, arms_out=3.5 if stand and not clp else 0); fps = 30
    if kind in ('sit', 'desk'): c, _ = seat_fix(legs(c))
    if kind in ('down', 'upc'):
        z = c.root[:, 2]; w = ease((z.max() - z) / (z.max() - z.min())); c, dz = seat_fix(legs(c), w); e = -1 if kind == 'down' else 0; o = c.root[e] * [1, 1, 0]
        c.root -= o; c.ank = {k: v - o for k, v in c.ank.items()}; c.wrist = {k: v for k, v in c.wrist.items()}
        c.meta['stand_offset'] = [round(float(v), 3) for v in c.root[0 if e else -1][:2]]
    if kind == 'walk':
        T_ = (c.n - 1); v = (c.root[-1] - c.root[0]) / T_; v[2] = 0; ramp = np.arange(c.n)[:, None] * v; c.root -= ramp; c.ank = {k: q - ramp for k, q in c.ank.items()}
        o = (c.root[:-1].mean(0) + 0) * [1, 1, 0]; c.root -= o; c.ank = {k: q - o for k, q in c.ank.items()}; c.meta['speed'] = round(float(np.linalg.norm(v) * fps), 3)
        for y in (c.A, c.root, c.ank['_l'], c.ank['_r']): y[-1] = y[0]
    legs(c); floor_feet(c)
    lo = (max(0, a - x - 2), min(c.n, b + x + 2)) if b else (0, c.n)
    if b:  # work only on the needed window
        an, wr, we = c.ank, c.wrist, c.weye; m = c.meta; s, sl = c.src, slice(*lo); c = c.cut(*lo); c.ank = {k: v[sl] for k, v in an.items()}; c.wrist = {k: v[sl] for k, v in wr.items()}; c.weye = {k: v[sl] for k, v in we.items()}; c.src, c.sl = s, sl; a -= lo[0]; b -= lo[0]
    near_head(c); hands_near(c)
    c.name = name
    if kind == 'desk':
        if 'think' in name: unlean(c, '_r')
        desk_fix(c); depen(c, sets=('torso', 'head'), it=2); desk_fix(c)
    elif kind in ('sit', 'down', 'upc'): 
        side = name in ('sit_idle_f', 'sit_hair_f')   # her left hand hangs beside the thigh, not on it
        depen(c, sets=('torso', 'head'), sides=('_r',) if side else ('_l', '_r')); lap_fix(c, sides=('_r',) if side else ('_l', '_r'))
        if side: shift_wrist(c, '_l', np.array([.03, 0, 0])); depen(c, sets=('thigh',), sides=('_l',), elbow=False)
    else: depen(c, sets=('torso', 'thigh') if clp else ('torso', 'thigh', 'head'))
    if b: c = loop(c, a, b, x); legs(c)
    elif len(C[name]) == 5 and kind != 'walk': c.A[-1] = c.A[0]; c.root[-1] = c.root[0]
    save(c, name); m = dict(c.meta); m.update(name=name, kind=kind, loop=len(C[name]) == 5, frames=c.n - 1, seconds=round((c.n - 1) / fps, 3)); return m
if __name__ == '__main__':
    todo = sys.argv[1:] or list(C); f = WORK + '/meta.json'; M = json.load(open(f)) if os.path.exists(f) else {}
    from multiprocessing import get_context
    with get_context('spawn').Pool(min(6, len(todo))) as p:
        for n, m in zip(todo, p.imap(build, todo)): M[n] = m; print(n, 'ok', flush=True)
    json.dump(M, open(f, 'w'), indent=1, default=float)
