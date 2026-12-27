"""Retarget core (pure numpy): Rocketbox biped -> MPFB game_engine rig. See docs/animation.md."""
import numpy as np, os
from scipy.spatial import cKDTree
import scipy.sparse as sp
np.seterr(all='ignore')
WORK = os.environ.get('ANIM_WORK', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work'))
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
dot = lambda a, b: (a * b).sum(-1, keepdims=True)
T = lambda m: np.swapaxes(m, -1, -2)
def frame_xy(x, y):  # orthonormal frame, X exact, Y towards y
    x = nrm(x); y = nrm(y - dot(y, x) * x); return np.stack([x, y, np.cross(x, y)], -1)
def frame_xz(x, z):
    x = nrm(x); z = nrm(z - dot(z, x) * x); return np.stack([x, np.cross(z, x), z], -1)
def axang(axis, a):  # batch axis (..,3), angle (..)
    axis = nrm(np.asarray(axis, float)); a = np.asarray(a, float)[..., None, None]
    x, y, z = axis[..., 0], axis[..., 1], axis[..., 2]; o = np.zeros_like(x)
    K = np.stack([np.stack([o, -z, y], -1), np.stack([z, o, -x], -1), np.stack([-y, x, o], -1)], -2)
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * (K @ K)
def rx(d): return axang([1., 0, 0], np.radians(d))
def ry(d): return axang([0, 1., 0], np.radians(d))
def rz(d): return axang([0, 0, 1.], np.radians(d))
def m2q(m):
    m = np.asarray(m); q = np.empty(m.shape[:-2] + (4,))
    t = np.stack([1 + m[..., 0, 0] + m[..., 1, 1] + m[..., 2, 2], 1 + m[..., 0, 0] - m[..., 1, 1] - m[..., 2, 2],
                  1 - m[..., 0, 0] + m[..., 1, 1] - m[..., 2, 2], 1 - m[..., 0, 0] - m[..., 1, 1] + m[..., 2, 2]], -1)
    k = t.argmax(-1); a = m[..., 2, 1] - m[..., 1, 2]; b = m[..., 0, 2] - m[..., 2, 0]; c = m[..., 1, 0] - m[..., 0, 1]
    d = m[..., 1, 0] + m[..., 0, 1]; e = m[..., 0, 2] + m[..., 2, 0]; f = m[..., 2, 1] + m[..., 1, 2]
    opts = np.stack([np.stack([t[..., 0], a, b, c], -1), np.stack([a, t[..., 1], d, e], -1),
                     np.stack([b, d, t[..., 2], f], -1), np.stack([c, e, f, t[..., 3]], -1)], -2)
    return nrm(np.take_along_axis(opts, k[..., None, None].repeat(4, -1), -2)[..., 0, :])
def q2m(q):
    w, x, y, z = np.moveaxis(nrm(q), -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1),
                     np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
                     np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)
def slerp(a, b, w):  # quats, w broadcast (..)
    d = (a * b).sum(-1); b = np.where(d[..., None] < 0, -b, b); d = np.clip(np.abs(d), 0, 1); th = np.arccos(d); s = np.sin(th)
    w = np.broadcast_to(w, d.shape); ok = s > 1e-5
    wa = np.where(ok, np.sin((1 - w) * th) / np.where(ok, s, 1), 1 - w); wb = np.where(ok, np.sin(w * th) / np.where(ok, s, 1), w)
    return nrm(wa[..., None] * a + wb[..., None] * b)
def mslerp(A, B, w): return q2m(slerp(m2q(A), m2q(B), w))
def smooth(x, sig):  # gaussian along axis 0, edge padded
    if sig <= 0: return x
    r = int(np.ceil(3 * sig)); k = np.exp(-.5 * (np.arange(-r, r + 1) / sig) ** 2); k /= k.sum()
    p = np.concatenate([x[:1].repeat(r, 0), x, x[-1:].repeat(r, 0)]); return sum(k[i] * p[i:i + len(x)] for i in range(2 * r + 1))
ease = lambda t: (lambda t: t * t * t * (t * (6 * t - 15) + 10))(np.clip(t, 0, 1))

# ---------------------------------------------------------------- target rig
class Rig:
    def __init__(s):
        d = np.load(WORK + '/ref_rig.npz'); s.names = [str(x) for x in d['bones']]; s.i = {n: k for k, n in enumerate(s.names)}
        s.rest = d['rest'].astype(float); s.R0 = s.rest[:, :3, :3]; s.p0 = s.rest[:, :3, 3]; s.par = d['parent']; s.tail = d['tail'].astype(float)
        s.V, s.W = d['V'].astype(float), d['W'].astype(float); s.n = len(s.names)
        s.F = d['F']; nf, nv = len(s.F), len(s.V)
        s.F2V = sp.csr_matrix((np.ones(nf * 3), (s.F.T.ravel(), np.tile(np.arange(nf), 3))), shape=(nv, nf))
        dom = s.W.argmax(1); nm = np.array(s.names)[dom]; has = lambda *k: np.array([any(q in n for q in k) for n in nm])
        s.vs = {'torso': has('spine', 'pelvis', 'neck', 'clavicle'), 'head': has('head'), 'thigh': has('thigh', 'calf_')}
        for sd in ('_l', '_r'):
            e = np.array([n.endswith(sd) for n in nm]); s.vs['hand' + sd] = e & has('hand', 'thumb', 'index', 'middle', 'ring', 'pinky')
            s.vs['fore' + sd] = e & has('lowerarm'); al = (s.V - s.p0[s.i['lowerarm' + sd]]) @ nrm(s.p0[s.i['hand' + sd]] - s.p0[s.i['lowerarm' + sd]]); s.vs['farm' + sd] = s.vs['hand' + sd] | (s.vs['fore' + sd] & (al > .14)); s.vs['elb' + sd] = (s.vs['fore' + sd] & (al < .16)) | (e & has('upperarm') & (al > -.06)); s.vs['foot' + sd] = e & has('foot', 'ball')
        s.order = sorted(range(s.n), key=lambda b: s.depth(b)); i = s.i; p = lambda n: s.p0[i[n]]
        s.off = np.array([np.zeros(3) if q < 0 else s.R0[q].T @ (s.p0[b] - s.p0[q]) for b, q in enumerate(s.par)])
        A = s.A = np.tile(np.eye(3), (s.n, 1, 1)); up, fr = np.array([0, 0, 1.]), np.array([0, -1., 0])
        for n in ('Root', 'pelvis', 'spine_01', 'spine_02', 'spine_03', 'head'): A[i[n]] = frame_xy(up, fr)
        A[i['neck_01']] = frame_xy(p('head') - p('neck_01'), fr)
        for sd, sg in (('_l', 1), ('_r', -1)):
            a, b, c = p('upperarm' + sd), p('lowerarm' + sd), p('hand' + sd); u, f = nrm(b - a), nrm(c - b)
            A[i['upperarm' + sd]] = frame_xy(u, -(f - dot(f, u) * u)); z = A[i['upperarm' + sd]][:, 2]
            A[i['lowerarm' + sd]] = frame_xz(f, z)
            K = {k: p(k + '_01' + sd) for k in ('index', 'middle', 'ring', 'pinky')}
            H = A[i['hand' + sd]] = frame_xz(K['middle'] - c, sg * (K['pinky'] - K['index']))
            for k in K:
                for q in ('01', '02', '03'):
                    b_ = i[f'{k}_{q}{sd}']; A[b_] = frame_xz(s.tail[b_] - s.p0[b_], H[:, 2])
            t = [i[f'thumb_0{q}{sd}'] for q in (1, 2, 3)]; dr = [nrm(s.tail[b_] - s.p0[b_]) for b_ in t]; z = np.cross(dr[0], dr[2])
            for b_, d_ in zip(t, dr): A[b_] = frame_xz(d_, z)
            a, b, c = p('thigh' + sd), p('calf' + sd), p('foot' + sd); u, f = nrm(b - a), nrm(c - b)
            A[i['thigh' + sd]] = frame_xy(u, -(f - dot(f, u) * u)); A[i['calf' + sd]] = frame_xz(f, A[i['thigh' + sd]][:, 2])
            toe = p('ball' + sd) - c; toe[2] = 0; A[i['foot' + sd]] = frame_xy(-up, toe); A[i['ball' + sd]] = frame_xy(toe, up)
        s.K = T(s.A) @ s.R0       # world = anat(t) @ K
        L = lambda a, b: np.linalg.norm(p(a) - p(b))
        s.leg = L('thigh_l', 'calf_l') + L('calf_l', 'foot_l'); s.arm = L('upperarm_l', 'lowerarm_l') + L('lowerarm_l', 'hand_l')
        s.ank = p('foot_l')[2]
    def depth(s, b): return 0 if s.par[b] < 0 else 1 + s.depth(s.par[b])
    def fk(s, R, root):   # R (t,b,3,3) world, root = pelvis pos (t,3) -> joint pos
        P = np.zeros(R.shape[:2] + (3,)); pel = s.i['pelvis']
        for b in s.order:
            q = s.par[b]
            if b == pel: P[:, b] = root
            elif q >= 0: P[:, b] = P[:, q] + np.einsum('tij,j->ti', R[:, q], s.off[b])
        return P
    def skin(s, R, P, idx=None):  # -> (t, v, 3)
        V, W = (s.V, s.W) if idx is None else (s.V[idx], s.W[idx]); out = np.zeros((len(R), len(V), 3)); D = R @ T(s.R0)
        for b in range(s.n):
            w = W[:, b]; k = w > 1e-4
            if k.any(): out[:, k] += w[k, None] * ((V[k] - s.p0[b]) @ T(D[:, b]) + P[:, b, None])
        return out
rig = Rig(); I = rig.i

# ---------------------------------------------------------------- pose container
class Clip:
    """A (t,b,3,3): anatomical world frames (X along bone); root: pelvis position; Z up, facing -Y."""
    def __init__(s, A, root, meta=None): s.A, s.root, s.meta = A, root, meta or {}
    @property
    def n(s): return len(s.A)
    @property
    def R(s): return s.A @ rig.K
    def pos(s): return rig.fk(s.R, s.root)
    def copy(s): return Clip(s.A.copy(), s.root.copy(), dict(s.meta))
    def cut(s, a, b): return Clip(s.A[a:b].copy(), s.root[a:b].copy(), dict(s.meta))
    def rot_sub(s, name, M):  # rotate a bone and all its children by world rotation(s) M
        M = np.broadcast_to(M, (s.n, 3, 3)); b0 = I[name]; keep = {b0}
        for b in rig.order:
            if rig.par[b] in keep: keep.add(b)
        k = sorted(keep); s.A[:, k] = M[:, None] @ s.A[:, k]; return s
    def set_children(s, name, old):  # after changing A[name] from old, carry descendants rigidly
        pass

BIP = {'pelvis': 'Pelvis', 'spine_01': 'Spine', 'spine_02': 'Spine1', 'spine_03': 'Spine2', 'neck_01': 'Neck', 'head': 'Head'}
for sd, S in (('_l', 'L '), ('_r', 'R ')):
    BIP.update({'clavicle' + sd: S + 'Clavicle', 'upperarm' + sd: S + 'UpperArm', 'lowerarm' + sd: S + 'Forearm', 'hand' + sd: S + 'Hand',
                'thigh' + sd: S + 'Thigh', 'calf' + sd: S + 'Calf', 'foot' + sd: S + 'Foot', 'ball' + sd: S + 'Toe0'})
    for k, f in zip(('thumb', 'index', 'middle', 'ring', 'pinky'), '01234'):
        for q, e in (('01', ''), ('02', '1'), ('03', '2')): BIP[f'{k}_{q}{sd}'] = f'{S}Finger{f}{e}'

class Src:
    def __init__(s, name):
        d = np.load(f'{WORK}/moc/{name}.npz'); M = d['M'].astype(float); b = [str(x)[6:].replace('REye', 'R Eye').replace('LEye', 'L Eye') for x in d['bones']]
        s.R = {n: M[:, k, :3, :3] / np.linalg.norm(M[:, k, :3, :3], axis=1, keepdims=True) for k, n in enumerate(b)}
        s.P = {n: M[:, k, :3, 3] for k, n in enumerate(b)}; s.n = len(M); ln = lambda a, c: np.linalg.norm(s.P[a] - s.P[c], axis=-1).mean()
        s.leg = ln('L Thigh', 'L Calf') + ln('L Calf', 'L Foot'); s.arm = ln('L UpperArm', 'L Forearm') + ln('L Forearm', 'L Hand')
_CL = {}
def clav_ref():
    if not _CL:
        for g, c in (('m', 'm_idle_breathe_01'), ('f', 'f_idle_neutral_01')):
            s = Src(c); _CL[g] = {sd: (T(s.R['Spine2']) @ s.R[S + 'Clavicle'])[0] for sd, S in (('_l', 'L '), ('_r', 'R '))}
    return _CL
HEAD_PITCH = -10.0   # biped head axis leans forward relative to a level face

def retarget(name, a=0, b=None, twist=.5, arms_out=0., seat=None, clav=.85, ankle_x=.012):
    """returns Clip with legs solved by IK so that planted feet stay planted."""
    s = Src(name); sl = slice(a, b); g = name[0]; n = len(range(s.n)[sl]); A = np.tile(np.eye(3), (n, rig.n, 1, 1))
    A[:, I['Root']] = rig.A[I['Root']]
    for t, bp in BIP.items(): A[:, I[t]] = s.R[bp][sl]
    A[:, I['head']] = A[:, I['head']] @ rz(HEAD_PITCH)
    for sd, S, sg in (('_l', 'L ', 1), ('_r', 'R ', -1)):
        # clavicle: delta from the idle pose applied to the target rest
        dl = T(clav_ref()[g][sd])[None]; loc = T(s.R['Spine2'][sl]) @ s.R[S + 'Clavicle'][sl]
        d = loc @ dl; d = mslerp(np.tile(np.eye(3), (n, 1, 1)), d, clav)
        up = T(rig.A[I['spine_03']]) @ rig.A[I['clavicle' + sd]]
        A[:, I['clavicle' + sd]] = A[:, I['spine_03']] @ d @ up
        # hand frame from knuckles
        hl = lambda q: np.einsum('tji,tj->ti', s.R[S + 'Hand'], s.P[S + q] - s.P[S + 'Hand']).mean(0)
        C = frame_xz(hl('Finger2'), sg * (hl('Finger4') - hl('Finger1'))); A[:, I['hand' + sd]] = s.R[S + 'Hand'][sl] @ C
        if arms_out:
            out = np.array([0, -1., 0]) if sg > 0 else np.array([0, 1., 0]); M = axang(out, np.radians(arms_out))
            for b_ in rig.order:
                if rig.names[b_].endswith(sd) and not any(k in rig.names[b_] for k in ('clav', 'thigh', 'calf', 'foot', 'ball')): A[:, b_] = M @ A[:, b_]
    sc = rig.leg / s.leg; fa = min(np.percentile(s.P['L Foot'][:, 2], 5), np.percentile(s.P['R Foot'][:, 2], 5))
    def conv(p): q = p * sc; q[..., 2] = (p[..., 2] - fa) * sc + rig.ank; return q
    root = conv(s.P['Pelvis'][sl].copy()); root[:, 2] += rig.p0[I['pelvis']][2] - rig.p0[I['thigh_l']][2]
    c = Clip(A, root, dict(src=name, scale=sc))
    c.ank = {sd: conv(s.P[S + 'Foot'][sl].copy()) + np.array([sg * ankle_x, 0, 0]) for sd, S, sg in (('_l', 'L ', 1), ('_r', 'R ', -1))}
    c.wrist = {sd: s.P[S + 'Hand'][sl].copy() for sd, S in (('_l', 'L '), ('_r', 'R '))}
    ey = (s.P['L Eye'] + s.P['R Eye'])[sl] / 2; Hs = A[:, I['head']]
    c.weye = {sd: np.einsum('tji,tj->ti', Hs, c.wrist[sd] - ey) for sd in ('_l', '_r')}   # wrist relative to the eyes, head frame
    c.src = s; c.sl = sl
    split_twist(c, twist)
    return c

def split_twist(c, k=.5):
    """share hand pronation (relative to rest) with the forearm so the wrist never candy-wraps"""
    for sd in ('_l', '_r'):
        f, h = I['lowerarm' + sd], I['hand' + sd]
        def tw(F, H): m = T(F) @ H; return np.arctan2(m[..., 2, 1] - m[..., 1, 2], m[..., 1, 1] + m[..., 2, 2])
        r = tw(rig.A[f], rig.A[h]); t = np.unwrap(tw(c.A[:, f], c.A[:, h])); d = (t - r + np.pi) % (2 * np.pi) - np.pi; d = np.unwrap(d)
        c.A[:, f] = c.A[:, f] @ axang([1., 0, 0], d * k); c.meta['twist' + sd] = (float(np.degrees(d.min())), float(np.degrees(d.max())))
    return c

def ik(c, kind, sd, target, pole=None, soft=.997):
    """two-bone IK. kind 'leg' or 'arm'. target (t,3) for ankle / wrist. End bone keeps its world rotation."""
    u, l, e = [I[n + sd] for n in (('thigh', 'calf', 'foot') if kind == 'leg' else ('upperarm', 'lowerarm', 'hand'))]
    P = c.pos(); a = P[:, u]; L1 = np.linalg.norm(rig.off[l]); L2 = np.linalg.norm(rig.off[e]); target = np.broadcast_to(target, a.shape)
    v = target - a; d = np.linalg.norm(v, axis=-1, keepdims=True); d2 = np.clip(d, abs(L1 - L2) * 1.05, (L1 + L2) * soft); x = v / d
    # knee points to +Y (front) of thigh, elbow to +Y (back) of the upper arm
    if pole is None: pl = P[:, l] - a; w = np.linalg.norm(pl - dot(pl, x) * x, axis=-1, keepdims=True); k = np.clip(w / .05, 0, 1); pl = nrm(pl - dot(pl, x) * x) * k + c.A[:, u, :, 1] * (1 - k * .999)
    else: pl = np.broadcast_to(pole, a.shape)
    y = nrm(pl - dot(pl, x) * x); ca = np.clip((L1 ** 2 + d2 ** 2 - L2 ** 2) / (2 * L1 * d2), -1, 1); sa = np.sqrt(1 - ca ** 2)
    mid = a + L1 * (ca * x + sa * y); end = a + x * d2
    # anatomical X directions differ slightly from joint offsets (zero by construction here)
    fu, fl = nrm(mid - a), nrm(end - mid); z0 = np.cross(x, y)
    tw_old = c.A[:, u].copy(), c.A[:, l].copy()
    c.A[:, u] = frame_xz(fu, z0) if kind == 'leg' or pole is not None else frame_xz(fu, z0)
    # forearm keeps its share of twist relative to the hinge
    m = T(frame_xz(tw_old[1][..., 0], tw_old[0][..., 2])) @ tw_old[1]; t = np.arctan2(m[..., 2, 1], m[..., 2, 2])
    c.A[:, l] = frame_xz(fl, z0) @ axang([1., 0, 0], t)
    return c

def legs(c):
    for sd in ('_l', '_r'): ik(c, 'leg', sd, c.ank[sd])
    return c

def loop(c, a, b, x=10):
    """take [a,b) and blend the last x frames into the frames before a (or first into those after b); returns b-a+1 frames, last == first"""
    par = rig.par; toL = lambda A: np.stack([A[:, k] if par[k] < 0 or rig.names[k][:-2] in ('foot', 'ball', 'thigh', 'calf') else T(A[:, par[k]]) @ A[:, k] for k in range(rig.n)], 1)
    def toW(L):
        A = L.copy()
        for k in rig.order:
            if par[k] >= 0 and rig.names[k][:-2] not in ('foot', 'ball', 'thigh', 'calf'): A[:, k] = A[:, par[k]] @ L[:, k]
        return A
    n = b - a; q = m2q(toL(c.A)); o = q[a:b].copy(); r = c.root[a:b].copy(); an = {k: v[a:b].copy() for k, v in c.ank.items()}
    if a >= x:
        w = ease((np.arange(x) + 1) / (x + 1)); sl, al = slice(n - x, n), slice(a - x, a)
        o[sl] = slerp(o[sl], q[al], w[:, None]); B = lambda y, z: y + (z - y) * w[:, None]
    elif b + x <= c.n:
        w = 1 - ease((np.arange(x) + .5) / x); sl, al = slice(0, x), slice(b, b + x)
        o[sl] = slerp(o[sl], q[al], w[:, None]); B = lambda y, z: y + (z - y) * w[:, None]
    else: sl = None
    if sl is not None:
        r[sl] = B(r[sl], c.root[al])
        for k in an: an[k][sl] = B(an[k][sl], c.ank[k][al])
    cl = lambda y: np.concatenate([y, y[:1]]); d = Clip(toW(q2m(cl(o))), cl(r), c.meta); d.ank = {k: cl(v) for k, v in an.items()}; return d

def deglitch(loc, loop_, lim=16.):
    """smooth only the frames where a joint accelerates implausibly (IK or blend pops), leave everything else untouched"""
    q = m2q(loc)
    for t in range(1, len(q)): f = (q[t] * q[t - 1]).sum(-1) < 0; q[t][f] *= -1
    acc = np.zeros(q.shape[:2]); e = q[2:] - 2 * q[1:-1] + q[:-2]; acc[1:-1] = np.degrees(2 * np.linalg.norm(e, axis=-1)); w = np.clip((acc - lim * .6) / (lim * .6), 0, 1); n = 0
    w = np.max([np.roll(w, k, 0) for k in range(-3, 4)], 0); w = smooth(w, 1.2); w[0] = w[-1] = 0
    return q2m(slerp(q, nrm(smooth(q, 2.)), w)), int((w.max(1) > .1).sum())
def save(c, name, glitch=True, **meta):
    R = c.R; par = rig.par; loc = R.copy()
    for b in range(rig.n):
        if par[b] >= 0: loc[:, b] = T(R[:, par[b]]) @ R[:, b]
    L0 = np.array([rig.R0[b] if par[b] < 0 else rig.R0[par[b]].T @ rig.R0[b] for b in range(rig.n)])
    if glitch: arm_ = [b for b in range(rig.n) if rig.names[b][:-2] not in ('foot', 'ball', 'thigh', 'calf')]; loc[:, arm_], c.meta['deglitched_frames'] = deglitch(loc[:, arm_], False)
    q = m2q(T(L0)[None] @ loc)
    for t in range(1, len(q)): f = (q[t] * q[t - 1]).sum(-1) < 0; q[t][f] *= -1
    pl = (c.root - rig.p0[I['pelvis']]) @ rig.R0[I['pelvis']]
    os.makedirs(WORK + '/clips', exist_ok=True); np.savez(f'{WORK}/clips/{name}.npz', q=q, pl=pl, names=np.array(rig.names))
    c.meta.update(meta); return c

# ---------------------------------------------------------------- contact helpers (use the skinned reference body)
def body_normals(V):
    f = V[rig.F]; n = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]); return nrm(rig.F2V @ n)
def sample(c, step): return c.R[::step], c.pos()[::step]
def up(x, step, n):  # interpolate samples back to n frames
    t = np.arange(0, n, step); x = np.asarray(x); f = np.arange(n)
    return np.stack([np.interp(f, t, x[:, k]) for k in range(x.shape[1])], 1)
def push_out(c, sd, sets, margin, step=2, part='hand', attract=0., sig=1.5):
    """per frame vector that moves the hand (or forearm) of side sd out of the body; optional attraction to the surface"""
    R, P = sample(c, step); V = rig.skin(R, P); hv = rig.vs[part + sd]
    B = np.zeros(len(rig.V), bool); mg = np.zeros(len(rig.V))
    for k in sets: B |= rig.vs[k]; mg[rig.vs[k]] = margin[k] if isinstance(margin, dict) else margin
    out = np.zeros((len(V), 3)); dep = np.zeros(len(V)); bi_ = np.flatnonzero(B)
    for t in range(len(V)):
        N = body_normals(V[t]); tr = cKDTree(V[t][B]); d, j = tr.query(V[t][hv], distance_upper_bound=.12); ok = np.isfinite(d)
        if not ok.any(): dep[t] = .12; continue
        bi = bi_[j[ok]]; h = V[t][hv][ok]; sd_ = ((h - V[t][bi]) * N[bi]).sum(1); lat = d[ok]
        g = np.where(sd_ > 0, lat, -lat) - mg[bi]; k = g.argmin(); dep[t] = g[k]
        if g[k] < 0 or g[k] < attract: out[t] = -g[k] * nrm(N[bi[g <= g[k] + .006]].mean(0))
    return smooth(up(out, step, c.n), sig), dep
def swivel(c, sd, phi):
    """turn the elbow about the shoulder-wrist axis; phi (t,) radians, + is out / up"""
    P = c.pos(); u, l, h = [I[n + sd] for n in ('upperarm', 'lowerarm', 'hand')]; ax = nrm(P[:, h] - P[:, u]) * (-1 if sd == '_r' else 1)
    M = axang(ax, phi); c.A[:, u] = M @ c.A[:, u]; c.A[:, l] = M @ c.A[:, l]; return c
def shift_wrist(c, sd, d):
    P = c.pos(); return ik(c, 'arm', sd, P[:, I['hand' + sd]] + d)
def depen(c, sets=('torso', 'thigh', 'head'), margin=None, it=4, sides=('_l', '_r'), attract=0., elbow=True):
    margin = margin or {'torso': .015, 'thigh': .008, 'head': .003}
    for sd in sides:
        u, l, h = [I[n + sd] for n in ('upperarm', 'lowerarm', 'hand')]; first = []
        for q in range(it):
            d, dep = push_out(c, sd, sets, margin, attract=attract, part='farm'); first.append(dep.min())
            n_ = np.linalg.norm(d, axis=1, keepdims=True); d *= np.minimum(1, .05 / np.maximum(n_, 1e-6))
            if n_.max() > .002: shift_wrist(c, sd, d)
            e, dep2 = push_out(c, sd, ['torso'], -.004, part='elb'); first.append(dep2.min())
            if elbow and np.abs(e).max() > .002:   # forearm: move it by turning the elbow
                P = c.pos(); ax = nrm(P[:, h] - P[:, u]); r = P[:, l] - P[:, u]; r = r - dot(r, ax) * ax; rl = np.linalg.norm(r, axis=1)
                tan = np.cross(ax * (-1 if sd == '_r' else 1), nrm(r)); swivel(c, sd, np.clip((e * tan).sum(1) * 1.4 / np.maximum(rl, .04), -.35, .35))
        c.meta['depen' + sd] = [round(float(x), 3) for x in (min(first[:2]), push_out(c, sd, sets, margin, step=3, part='farm')[1].min(), push_out(c, sd, ['torso'], margin, step=3, part='elb')[1].min())]
    return c
def floor_feet(c):
    """no sole vertex below the floor"""
    R, P = sample(c, 1)
    for sd in ('_l', '_r'):
        z = rig.skin(R, P, np.flatnonzero(rig.vs['foot' + sd]))[..., 2].min(1); c.ank[sd][:, 2] += np.maximum(0, -z)
    return legs(c)

EYE = rig.A[I['head']].T @ (np.array([0, -.150, 1.608]) - rig.p0[I['head']])   # point between the eyes, head frame
def near_head(c, r0=.24, r1=.42):
    """hands that touch the face or hair keep their position relative to the eyes, not to the head joint"""
    for sd in ('_l', '_r'):
        w = smooth(1 - ease((np.linalg.norm(c.weye[sd], axis=1) - r0) / (r1 - r0)), 2)[:, None]
        if w.max() < .05: continue
        P = c.pos(); H = c.A[:, I['head']]; g = P[:, I['head']] + H @ EYE + np.einsum('tij,tj->ti', H, c.weye[sd]); p = P[:, I['hand' + sd]]
        ik(c, 'arm', sd, p + (g - p) * w); c.meta['head' + sd] = round(float(w.max()), 2)
    return c

def lap_gap(c, sd, step=2):
    """per frame clearance of the hand above the thighs, measured straight down"""
    R, P = sample(c, step); V = rig.skin(R, P); T_ = np.flatnonzero(rig.vs['thigh']); hv = np.flatnonzero(rig.vs['farm' + sd]); out = np.full(len(V), 1.)
    for t in range(len(V)):
        n = body_normals(V[t])[T_]; k = T_[(n[:, 2] > .25) & (V[t][T_][:, 1] < -.08)]; d, j = cKDTree(V[t][k][:, :2]).query(V[t][hv][:, :2], k=3, distance_upper_bound=.03)
        z = np.where(np.isfinite(d), V[t][np.append(k, 0)][np.minimum(j, len(k))][..., 2], -9).max(1); out[t] = (V[t][hv][:, 2] - z).min()
    return out
def lap_fix(c, margin=.008, it=3, sides=('_l', '_r'), fwd=.045):
    for sd in sides:
        wz = c.wrist[sd][:, 2]; w = smooth(1 - ease((wz - wz.min() - .03) / .08), 2) if wz.min() < .72 else np.zeros(c.n); first = None
        d = np.zeros((c.n, 3)); d[:, 1] = -fwd * w; shift_wrist(c, sd, d)
        for q in range(it):
            g = lap_gap(c, sd); first = g if first is None else first; g = np.minimum(g, .5); f = up(np.where(g < margin, margin - g, 0)[:, None], 2, c.n)[:, 0]; a = up(np.where((g > margin) & (g < .12), margin - g, 0)[:, None], 2, c.n)[:, 0] * w
            d = np.zeros((c.n, 3)); d[:, 2] = np.clip(smooth(f + a, 2), -.08, .08); shift_wrist(c, sd, d)
        c.meta['lap' + sd] = [round(float(first.min()), 3), round(float(lap_gap(c, sd).min()), 3)]
    return c
