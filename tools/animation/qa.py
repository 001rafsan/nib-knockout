"""Numeric checks on the baked clips: joint jitter, loop seams, foot slide and floor penetration. python3 tools/animation/qa.py"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rt import *
M = json.load(open(WORK + '/meta.json')); L0 = np.array([rig.R0[b] if rig.par[b] < 0 else rig.R0[rig.par[b]].T @ rig.R0[b] for b in range(rig.n)])
print('clip              jerk(bone,frame deg/f2)      seam pos/vel cm  foot slide cm/s  sole min mm  wrist bend max')
for n, m in M.items():
    d = np.load(f'{WORK}/clips/{n}.npz'); q = d['q'].astype(float); R = np.zeros(q.shape[:2] + (3, 3)); loc = L0[None] @ q2m(q)
    for b in rig.order: R[:, b] = loc[:, b] if rig.par[b] < 0 else R[:, rig.par[b]] @ loc[:, b]
    P = rig.fk(R, d['pl'] @ rig.R0[I['pelvis']].T + rig.p0[I['pelvis']])
    a = np.degrees(2 * np.arccos(np.clip(np.abs((q[1:] * q[:-1]).sum(-1)), 0, 1))); D = T(loc[:-1]) @ loc[1:]; w = np.stack([D[..., 2, 1] - D[..., 1, 2], D[..., 0, 2] - D[..., 2, 0], D[..., 1, 0] - D[..., 0, 1]], -1) / 2; j = np.degrees(np.linalg.norm(np.diff(w, axis=0), axis=-1)); k = np.unravel_index(j.argmax(), j.shape)
    dt = np.diff(P, axis=0); seam = (np.linalg.norm(P[0] - P[-1], axis=1).max() * 100, np.linalg.norm(dt[-1] - dt[0], axis=1).max() * 100) if m['loop'] else (0, 0)
    sp = m.get('speed', 0) / 30; sl = []; zs = []
    for sd in ('_l', '_r'):
        v = rig.skin(R, P, np.flatnonzero(rig.vs['foot' + sd])); zs.append(v[..., 2].min() * 1000); b_ = P[:, I['ball' + sd]]; pl_ = (b_[1:, 2] < rig.p0[I['ball_l']][2] + .012) & (b_[:-1, 2] < rig.p0[I['ball_l']][2] + .012)
        if pl_.any(): s = np.linalg.norm(np.diff(b_, axis=0)[:, :2] - [0, sp], axis=1)[pl_] * 3000; sl.append(np.percentile(s, 95))
    wb = max(np.degrees(np.arccos(np.clip((R[:, I['hand' + s]] @ rig.K[I['hand' + s]].T)[:, :, 0].__mul__((R[:, I['lowerarm' + s]] @ rig.K[I['lowerarm' + s]].T)[:, :, 0]).sum(-1), -1, 1))).max() for s in ('_l', '_r'))
    acc = np.linalg.norm(np.diff(dt, axis=0), axis=-1).max() * 100
    print(f"{n:17s} {j.max():5.1f} {rig.names[k[1]]:14s}@{k[0]:<4d}   {seam[0]:.2f}/{seam[1]:.2f} (inner {acc:.2f})   {max(sl or [0]):5.1f}   {min(zs):6.1f}   {wb:4.0f}")
