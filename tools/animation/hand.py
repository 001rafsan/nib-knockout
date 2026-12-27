"""Finger / hand posing helpers for the hand-authored clips. Hand frame: X wrist->middle knuckle, Y out of the palm,
Z towards the pinky (left hand) or the index finger (right hand)."""
from rt import *
from scipy.interpolate import PchipInterpolator
from scipy.optimize import least_squares
FN = ('index', 'middle', 'ring', 'pinky')
def key(n, ks, sig=0.):  # ks: [(frame, value or vector)...] monotone cubic, constant outside
    t = np.array([k[0] for k in ks], float); v = np.array([np.atleast_1d(k[1]) for k in ks], float); f = np.clip(np.arange(n), t[0], t[-1])
    y = PchipInterpolator(t, v)(f) if len(t) > 1 else v.repeat(n, 0); y = smooth(y, sig); return y[:, 0] if y.shape[1] == 1 else y
def rel0(sd):
    H = rig.A[I['hand' + sd]]; o = {}
    for k in FN + ('thumb',):
        m = [H.T @ rig.A[I[f'{k}_01{sd}']]] + [rig.A[I[f'{k}_0{q}{sd}']].T @ rig.A[I[f'{k}_0{q + 1}{sd}']] for q in (1, 2)]; o[k] = m
    return o
REL = {sd: rel0(sd) for sd in ('_l', '_r')}
def ang(m): return np.degrees(np.arctan2(m[1, 0], m[0, 0]))
SPL = {sd: {k: np.degrees(np.arctan2(-REL[sd][k][0][2, 0], REL[sd][k][0][0, 0])) for k in FN} for sd in REL}
def finger_local(sd, k, th):
    """th (n,4): curls of the three joints in degrees (absolute, 0 = straight), extra splay (+ = spread away from the middle finger)"""
    th = np.atleast_2d(np.asarray(th, float)); sg = {'index': 1, 'middle': 0, 'ring': -1, 'pinky': -1}[k] * (1 if sd == '_r' else -1)
    return [ry(SPL[sd][k] - sg * th[:, 3]) @ rz(th[:, 0]), rz(th[:, 1]), rz(th[:, 2])]
def thumb_local(sd, th):
    """th (n,5): oppose (about hand X), abduct (away from the palm, about hand Z), swing (about hand Y), flex of joints 2 and 3 added to rest"""
    th = np.atleast_2d(np.asarray(th, float)); s = 1 if sd == '_r' else -1; m = REL[sd]['thumb']
    return [rx(-s * th[:, 0]) @ rz(th[:, 1]) @ ry(s * th[:, 2]) @ m[0], m[1] @ rz(th[:, 3]), m[2] @ rz(th[:, 4])]
LEN3 = {(k, sd): np.linalg.norm(rig.tail[I[f'{k}_03{sd}']] - rig.p0[I[f'{k}_03{sd}']]) for k in FN + ('thumb',) for sd in ('_l', '_r')}
def chain(sd, k, loc):  # positions in the hand frame: joints 1,2,3 and tip
    H = rig.A[I['hand' + sd]]; p = H.T @ (rig.p0[I[f'{k}_01{sd}']] - rig.p0[I['hand' + sd]]); M = np.eye(3)[None]; out = []; F = []
    for q in range(3):
        M = M @ loc[q]; out.append(np.broadcast_to(p, (len(M), 3)).copy()); F.append(M)
        L = np.linalg.norm(rig.off[I[f'{k}_0{q + 2}{sd}']]) if q < 2 else LEN3[k, sd]; p = p + M[..., 0] * L
    out.append(p); return np.stack(out, 1), np.stack(F, 1)
def tip(sd, k, th): P, F = chain(sd, k, thumb_local(sd, th) if k == 'thumb' else finger_local(sd, k, th)); return P[:, 3], F[:, 2]
def pad(sd, k, th, r=.007): p, F = tip(sd, k, th); return p + F[..., 1] * r - F[..., 0] * .006   # centre of the finger pad surface
def fingers(c, sd, spec):
    """spec: finger -> (n,4) / thumb -> (n,5) arrays"""
    H = c.A[:, I['hand' + sd]]
    for k, th in spec.items():
        th = np.asarray(th, float); th = np.broadcast_to(th, (c.n, th.shape[-1])); loc = thumb_local(sd, th) if k == 'thumb' else finger_local(sd, k, th); M = H
        for q in range(3): M = M @ loc[q]; c.A[:, I[f'{k}_0{q + 1}{sd}']] = M
    return c
def solve_thumb(sd, target, x0=(20, 0, 0, 5, 10), reg=.0006, dirn=None):
    lo, hi = [-10, -40, -35, -25, -25], [75, 50, 45, 45, 60]
    def f(x):
        e = (pad(sd, 'thumb', [x])[0] - target) * 100; r = list(e) + list(reg * (np.array(x) - x0) * 10)
        if dirn is not None: r.append((1 - tip(sd, 'thumb', [x])[1][0, :, 1] @ dirn) * .4)
        return r
    return least_squares(f, np.clip(x0, np.array(lo) + .1, np.array(hi) - .1), bounds=(lo, hi)).x
def solve_finger(sd, k, target, x0=(35, 40, 25, 0), reg=.0006):
    lo, hi = [-15, 0, 0, -10], [90, 105, 75, 14]
    return least_squares(lambda x: list((pad(sd, k, [x])[0] - target) * 100) + list(reg * (np.array(x) - x0) * 10) + [.004 * (x[2] - .65 * x[1])], x0, bounds=(lo, hi)).x
def hand_to(c, sd, H, target, local=None, pole=None):
    """orient the hand to H (t,3,3) anatomical and place a point given in the hand frame (local) at target; elbow pole optional"""
    H = np.broadcast_to(H, (c.n, 3, 3)); old = c.A[:, I['hand' + sd]].copy(); D = H @ T(old)
    for b in range(rig.n):
        if rig.names[b].endswith(sd) and any(k in rig.names[b] for k in ('hand', 'thumb') + FN): c.A[:, b] = D @ c.A[:, b]
    w = np.broadcast_to(target, (c.n, 3)) - (0 if local is None else np.einsum('tij,tj->ti', H, np.broadcast_to(local, (c.n, 3))))
    ik(c, 'arm', sd, w, pole); return c
def retwist(c, sd, k=.5):
    """recompute the forearm share of the pronation after hand_to: forearm frame back to hinge, then split"""
    f, h, u = I['lowerarm' + sd], I['hand' + sd], I['upperarm' + sd]
    c.A[:, f] = frame_xz(c.A[:, f, :, 0], c.A[:, u, :, 2])
    m = T(rig.A[f]) @ rig.A[h]; r = np.arctan2(m[2, 1] - m[1, 2], m[1, 1] + m[2, 2]); m = T(c.A[:, f]) @ c.A[:, h]
    t = np.arctan2(m[..., 2, 1] - m[..., 1, 2], m[..., 1, 1] + m[..., 2, 2]); d = np.unwrap((t - r + np.pi) % (2 * np.pi) - np.pi)
    c.A[:, f] = c.A[:, f] @ axang([1., 0, 0], d * k); c.meta['pron' + sd] = [round(float(np.degrees(x))) for x in (d.min(), d.max())]; return c
def Hf(x, palm): return frame_xy(np.array(x, float), np.array(palm, float))
def bones_rot(c, spec):
    """spec: bone -> (n,3) degrees (pitch forward, yaw to the left, roll to the left) applied in world axes, parents first"""
    for b in ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'head', 'clavicle_l', 'clavicle_r'):
        if b in spec:
            v = np.broadcast_to(np.asarray(spec[b], float), (c.n, 3)); lg = [i for i, n in enumerate(rig.names) if n[:-2] in ('foot', 'ball', 'thigh', 'calf')]; keep = c.A[:, lg].copy(); c.rot_sub(b, rz(v[:, 1]) @ rx(v[:, 0]) @ ry(v[:, 2])); c.A[:, lg] = keep   # legs are solved again by legs()
    return c
def still(src, frame, n, amp=1.):  # n frames that keep the natural sway of a mocap idle, starting at frame
    c = retarget(src, arms_out=0 if 'sit' in src else 3.5); s = np.arange(n) + frame; s = np.minimum(s, c.n - 1)
    d = Clip(c.A[s].copy(), c.root[s].copy(), c.meta); d.ank = {k: v[s] for k, v in c.ank.items()}; d.wrist = {k: v[s] for k, v in c.wrist.items()}; d.weye = {k: v[s] for k, v in c.weye.items()}; return d
