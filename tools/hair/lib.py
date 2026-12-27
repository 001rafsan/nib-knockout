"""Hair card generator core: head maps, guide growth, clumping, collision, card + scalp-cap meshes. Runs inside Blender."""
import bpy, os, sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import atlas
TILES = atlas.tiles(); S = atlas.S
sm = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((np.asarray(x, float)-a)/(b-a), 0, 1))
nrm = lambda v: v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
mix = lambda a, b, t: a+(b-a)*t
# hairline on the left (+x) half of the hm08 base mesh, forehead -> temple -> sideburn -> over the ear -> nape
HAIRLINE = [251, 7021, 7020, 7011, 7010, 7012, 11839, 7042, 11993, 11997, 7575, 12010, 7564, 12161, 12004, 12003, 12002, 7577, 7570, 7578, 11973, 7579, 11983, 7581, 7680, 12007, 12162, 11882, 11881, 11891, 11885, 7590, 7552, 7558]
LM = dict(top=882, brow=237, back=7739, chin=5211, nose_bridge=221, ear_top=12012, tragus=12347, nape=7558, forehead=251)

# head_skin meshes carry the character atlas UV layout; same regions as tools/characters/layout.py (kept here so this tool stands alone)
REG = [((0.636, 0.172, 1.000, 0.862), True, (0.000, 0.000, 1.000, 0.5275)), ((0.190, 0.018, 0.572, 0.200), False, (0.000, 0.830, 0.330, 0.987))]
def ref_uv(): return np.load(HERE+'/ref_uv.npy')
def atlas_uv(uv):
    u, v = uv; y = 1-v
    for s, rot, t in REG:
        if s[0]-.002 <= u <= s[2]+.002 and s[1]-.002 <= y <= s[3]+.002:
            a = (u-s[0])/(s[2]-s[0]); b = (y-s[1])/(s[3]-s[1]); a, b = (1-b, a) if rot else (a, b); return np.array([t[0]+a*(t[2]-t[0]), 1-(t[1]+b*(t[3]-t[1]))])
    return np.array(uv)

class Head:
    def __init__(s, objs):
        dg = bpy.context.evaluated_depsgraph_get(); V = []; T = []; o0 = 0
        for k, ob in enumerate(objs):
            e = ob.evaluated_get(dg); m = e.to_mesh(); n = len(m.vertices)
            v = np.empty(n*3); m.vertices.foreach_get('co', v); M = np.array(ob.matrix_world); v = v.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]
            m.calc_loop_triangles(); t = np.empty(len(m.loop_triangles)*3, np.int64); m.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3)
            if k == 0:
                uv = np.empty(len(m.loops)*2); m.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
                lv = np.empty(len(m.loops), np.int64); m.loops.foreach_get('vertex_index', lv)
                vuv = np.zeros((n, 2)); vuv[lv] = uv; s.luv, s.lv = uv, lv; s.body_v = v
            V.append(v); T.append(t+o0); o0 += n; e.to_mesh_clear()
        s.v = np.vstack(V); s.t = np.vstack(T)
        s.bvh = BVHTree.FromPolygons([Vector(p) for p in s.v], [tuple(map(int, x)) for x in s.t], all_triangles=True)
        s.ref = ref_uv(); g = s.idx
        hl = np.array([s.body_v[g(i)] for i in HAIRLINE]); s.hl_left = hl
        s.lm = {k: s.body_v[g(i)] for k, i in LM.items()}
        L = s.lm; s.C = np.array([0, (L['brow'][1]+L['back'][1])/2+.004, L['ear_top'][2]+.012])
        s.size = (L['top'][2]-L['chin'][2])/.216
        s.maps()
    def idx(s, i):
        if len(s.body_v) >= 13380 and np.linalg.norm(s.ref[i]-s.luv[np.argmax(s.lv == i)]) < 1e-3: return i
        d = np.linalg.norm(s.luv-atlas_uv(s.ref[i]), axis=1); j = int(np.argmin(d)); assert d[j] < 6e-3, (i, d[j]); return int(s.lv[j])
    # -- spherical maps ---------------------------------------------------------------------------------
    NA, NE = 288, 160; E0, E1 = -1.35, math.pi/2
    def dirs(s, az, el): return np.stack([np.sin(az)*np.cos(el), -np.cos(az)*np.cos(el), np.sin(el)], -1)
    def sph(s, P):
        d = P-s.C; r = np.linalg.norm(d, axis=-1); return np.arctan2(d[..., 0], -d[..., 1]), np.arcsin(np.clip(d[..., 2]/np.maximum(r, 1e-9), -1, 1)), r
    def maps(s):
        az = (np.arange(s.NA))/s.NA*2*np.pi-np.pi; el = np.linspace(s.E0, s.E1, s.NE); s.az, s.el = az, el
        AZ, EL = np.meshgrid(az, el, indexing='ij'); D = s.dirs(AZ, EL); R = np.zeros(AZ.shape); C = Vector(s.C)
        for i in range(s.NA):
            for j in range(s.NE):
                h = s.bvh.ray_cast(C, Vector(D[i, j]), .4); R[i, j] = h[3] if h[0] is not None else .11
        for _ in range(3):  # light smoothing
            R = (R*2+np.roll(R, 1, 0)+np.roll(R, -1, 0)+np.pad(R, ((0, 0), (1, 0)), 'edge')[:, :-1]+np.pad(R, ((0, 0), (0, 1)), 'edge')[:, 1:])/6
        s.Rm = R; E = np.zeros(R.shape)                    # ear overhang: skull hidden behind another surface
        for i in range(s.NA):
            if abs(math.sin(az[i])) < .6: continue
            for j in range(s.NE):
                if el[j] > .5: continue
                h = s.bvh.ray_cast(C+Vector(D[i, j])*.16, Vector(-D[i, j]), .16); E[i, j] = (.16-h[3]-R[i, j]) if h[0] is not None else 0
        s.Em = E; B = np.maximum(E, 0)
        for _ in range(10): B = (np.roll(B, 1, 0)+np.roll(B, -1, 0)+np.roll(B, 1, 1)+np.roll(B, -1, 1)+B)/5
        s.Eb = B; s.hairline()
    def hairline(s, front=0., corner=0., burn=0., nape=0., fem=None, mid=.0):
        """front>0 raises the forehead line, corner>0 deepens the temple recess, burn>0 shortens sideburns, nape>0 raises the nape (metres)."""
        P = s.hl_left.copy(); a, e, r = s.sph(P); e = e.copy(); n = len(a); i = np.arange(n)
        e += front/r*np.interp(i, [0, 3, 6, 8], [1, 1, .6, 0])+corner/r*np.exp(-((i-4.5)/1.6)**2)+burn/r*np.interp(i, [9, 10, 12, 13, 14], [0, .5, 1, .6, 0])+nape/r*np.interp(i, [26, 30, 33], [0, 1, 1])
        if fem is not None:                                # rounded female line: gently domed forehead, full temples, soft point in front of the ear; fem = how far it is lowered (metres)
            a = a.copy(); a[:13] = np.radians([0, 6, 12, 19, 26, 33, 40, 46, 51, 55, 59, 64, 71]); z = np.array([.0510, .0506, .0494, .0468, .0425, .0365, .0285, .0190, .0100, .0010, -.0090, -.0165, -.0170])*s.size-fem*np.interp(np.arange(13), [0, 5, 8, 11], [1, 1, .55, 0])+mid*np.interp(np.arange(13), [0, 2, 4, 6], [1, .85, .35, 0])+np.array([0, .0007, -.0008, .0006, -.0006, .0008, -.0004, 0, 0, 0, 0, 0, 0])
            for _ in range(10): e[:13] = np.arcsin(np.clip(z/s.samp(s.Rm, a[:13], e[:13]), -.9, .9))
        a = np.maximum.accumulate(a); a[-1] = np.pi; a = a+np.arange(n)*1e-6; a[0] = 0
        q = np.linspace(0, np.pi, 400); eq = np.interp(q, a, e); k = np.ones(7)/7; eq = np.convolve(np.pad(eq, 3, 'edge'), k, 'valid')
        s.hq, s.he = q, eq; AZ, EL = np.meshgrid(s.az, s.el, indexing='ij'); H = np.interp(np.abs(AZ), q, eq)
        full = np.r_[-q[::-1], q]; fe = np.r_[eq[::-1], eq]
        # add the vertical steps so distances are right beside the ear
        pa, pe = [], []
        for k in range(len(full)-1):
            m = max(1, int(abs(fe[k+1]-fe[k])/.02)); t = np.arange(m)/m; pa += list(mix(full[k], full[k+1], t)); pe += list(mix(fe[k], fe[k+1], t))
        pa, pe = np.array(pa), np.array(pe); D = s.dirs(pa, pe); B = s.C+D*s.samp(s.Rm, pa, pe)[:, None]
        X = s.C+s.dirs(AZ, EL)*s.Rm[..., None]; Xf = X.reshape(-1, 3); best = np.full(len(Xf), 9.)
        for k in range(0, len(B), 40): best = np.minimum(best, np.min(np.linalg.norm(Xf[:, None]-B[None, k:k+40], axis=2), 1))
        s.hd = best.reshape(AZ.shape)*np.where(EL > H, 1, -1); s.hd = np.where((s.Em > .0045) & (s.hd > -.004), -.004, s.hd)
    def samp(s, M, az, el):
        x = ((az+np.pi)/(2*np.pi)*s.NA) % s.NA; y = np.clip((el-s.E0)/(s.E1-s.E0)*(s.NE-1), 0, s.NE-1.001)
        i = x.astype(int) % s.NA; j = y.astype(int); f = x-np.floor(x); g = y-j; i2 = (i+1) % s.NA
        return (M[i, j]*(1-f)+M[i2, j]*f)*(1-g)+(M[i, j+1]*(1-f)+M[i2, j+1]*f)*g
    def R(s, P): a, e, r = s.sph(P); return s.samp(s.Rm, a, e)
    def H(s, P): a, e, r = s.sph(P); return s.samp(s.hd, a, e)
    def height(s, P): a, e, r = s.sph(P); return r-s.samp(s.Rm, a, e)
    def at(s, d, h=0.): a, e, r = s.sph(s.C+d); return s.C+nrm(d)*(s.samp(s.Rm, a, e)+h)[..., None]
    def pt(s, az, el, h=0.): return s.at(s.dirs(np.asarray(az, float), np.asarray(el, float)), h)
    def sdf(s, P):
        d = np.empty(len(P)); N = np.empty((len(P), 3)); f = s.bvh.find_nearest
        for i, p in enumerate(P):
            q, n, _, dist = f(Vector(p)); v = Vector(p)-q; sg = 1 if v.dot(n) >= 0 else -1; d[i] = dist*sg; N[i] = (v*sg/dist) if dist > 1e-4 else n
        return d, N

class Rng:
    def __init__(s, seed): s.r = np.random.default_rng(seed)

def roots(H, rng, n, dens, warp=None, jitter=5):
    """blue-noise scalp directions with probability ~ dens(P) (0..1), P on the skull"""
    m = n*10; el = np.arcsin(rng.uniform(np.sin(H.E0), 1, m*3)); az = rng.uniform(-np.pi, np.pi, m*3); D = H.dirs(az, el); P = H.at(D)
    w = np.clip(dens(P), 0, 1); k = rng.random(len(w)) < w*.999; P, D, w = P[k], D[k], w[k]
    if len(P) > m: P, D, w = P[:m], D[:m], w[:m]
    if len(P) <= n: return P
    sel = [int(rng.integers(len(P)))]; d = np.linalg.norm(P-P[sel[0]], axis=1); sc = np.sqrt(np.maximum(w, .05))
    for _ in range(n-1):
        i = int(np.argmax(d*sc)); sel.append(i); d = np.minimum(d, np.linalg.norm(P-P[i], axis=1))
    return P[sel]

def grow(H, P0, L, flow, ht, K=7, track=None, inertia=.35, margin=.0024, body_margin=None, root_in=.0015, lift0=0., prog=0.):
    """P0 roots on skull, L lengths, flow(P,s,i)->(N,3) desired direction, ht(P,s)->target height above skull,
    track(P,s)->0..1 how firmly height is followed (off = only pushed out). Returns (N,K+1,3)."""
    N = len(P0); G = np.empty((N, K+1, 3)); n0 = nrm(P0-H.C); P = P0-n0*root_in; G[:, 0] = P; wt = 1+prog*np.linspace(-1, 1, K); wt /= wt.sum(); prev = None
    for k in range(1, K+1):
        s = float(wt[:k].sum()); ds = (L*wt[k-1])[:, None]; d = flow(P, s, k)
        if k == 1 and lift0: d = nrm(d)+n0*lift0
        d = nrm(d); d = d if prev is None else nrm(prev*inertia+d*(1-inertia)); Q = P+d*ds
        az, el, r = H.sph(Q); R = H.samp(H.Rm, az, el); h = r-R; tgt = ht(Q, s); tr = np.ones(N) if track is None else track(Q, s)
        nd = nrm(Q-H.C); on = np.clip((el+1.1)/.2, 0, 1); hh = mix(h, tgt, tr*on); hh = np.where(on > .5, np.maximum(hh, np.minimum(margin+.0*s, tgt+1)), hh)
        Q = H.C+nd*(R+hh)[:, None]
        for it in range(2):
            sd, sn = H.sdf(Q); m = margin if body_margin is None else np.maximum(margin, body_margin(Q, s)); push = np.maximum(0, m-sd); Q = Q+sn*push[:, None]
        # keep the segment length
        e = Q-P; Q = P+nrm(e)*ds; sd, sn = H.sdf(Q); m = margin if body_margin is None else np.maximum(margin, body_margin(Q, s)); Q = Q+sn*np.maximum(0, m-sd)[:, None]
        prev = nrm(Q-P); P = Q; G[:, k] = P
    return G

def collide(H, G, margin=.0024, start=1):
    for k in range(start, G.shape[1]):
        sd, sn = H.sdf(G[:, k]); G[:, k] += sn*np.maximum(0, margin-sd)[:, None]
    return G

def clump(G, rng, nlead, amt=.7, pw=1.2, spread=.0):
    """pull every guide towards the nearest of nlead leaders, more at the tips"""
    N, K1, _ = G.shape
    if nlead < 1 or N < 3: return G
    A = G[:, 0]; sel = [int(rng.integers(N))]; d = np.linalg.norm(A-A[sel[0]], axis=1)
    for _ in range(min(nlead, N)-1): i = int(np.argmax(d+rng.random(N)*.002)); sel.append(i); d = np.minimum(d, np.linalg.norm(A-A[i], axis=1))
    near = np.argmin(np.linalg.norm(A[:, None]-A[sel][None], axis=2), 1); Ld = G[np.array(sel)][near]
    s = (arc(G)[0]**pw)[..., None]; am = (amt*rng.uniform(.6, 1.15, N)).clip(0, .97)[:, None, None]; return G+(Ld-G)*s*am

def frames(H, G):
    T = np.gradient(G, axis=1); T = nrm(T); c = np.broadcast_to(H.C, G.shape).copy(); zlo = H.C[2]
    c[..., 2] = np.minimum(H.C[2], G[..., 2]+.0); N = nrm(G-c); N = nrm(N-T*np.sum(N*T, -1, keepdims=True)); W = np.cross(T, N); return T, N, W

def waves(H, G, L, rng, amp, wl, curl=0., grow_from=.15, phase_seed=None):
    """amp metres, wl wavelength metres; curl 0 planar wave .. 1 helix"""
    N, K1, _ = G.shape; T, Nn, W = frames(H, G); s = arc(G)[0]; ph = rng.uniform(0, 6.283, N)[:, None] if phase_seed is None else phase_seed[:, None]
    L = np.broadcast_to(L, (N,)); th = 6.283*s*(L/np.broadcast_to(wl, (N,)))[:, None]+ph; e = sm(grow_from-.15, grow_from+.25, s); a = (np.broadcast_to(amp, (N,)))[:, None]*e
    return G+W*(a*(np.sin(th)-np.sin(ph)*(1-s)*0))[..., None]+Nn*(a*curl*(np.cos(th)*.9+.5))[..., None]

def off_ear(H, G):
    """mask of guides that do not lie over the ear opening or the front of the ear (short, tight sides)"""
    P = np.concatenate([G[:, 1:], (G[:, 1:]+G[:, :-1])/2], 1); az, el, r = H.sph(P); bad = (H.samp(H.Em, az, el) > .0015) & (H.samp(H.hd, az, el) < .004)
    g = H.idx; v = H.body_v; e = (v[g(12002)]+v[g(7577)])/2; b = v[g(7579)]; lo = v[g(7581)]; bad |= (P[..., 1] > e[1]-.016) & (P[..., 1] < b[1]) & (P[..., 2] < e[2]+.001) & (P[..., 2] > lo[2]-.01) & (np.abs(P[..., 0]) > .04); return ~bad.any(1)
def off_face(H, G, wd=.62):
    """mask of guides that stay clear of the face (used by long styles)"""
    P = G[:, 1:]; az, el, r = H.sph(P); bad = (np.abs(az) < wd) & (H.samp(H.hd, az, el) < -.006) & (el > -.75); low = P[..., 2] < H.C[2]-.095*H.size; bad |= low & (P[..., 1] < H.C[1]+.01) & (np.abs(P[..., 0]) < .046*H.size); bad |= low & (np.abs(P[..., 0]) > .128*H.size); return ~bad.any(1)
def smooth(G, it=2):
    for _ in range(it): G = np.concatenate([G[:, :1], G[:, 1:-1]*.5+(G[:, :-2]+G[:, 2:])*.25, G[:, -1:]], 1)
    return G
def resample(G, K2):
    N, K1, _ = G.shape; t = np.linspace(0, K1-1, K2+1); i = np.minimum(t.astype(int), K1-2); f = (t-i)[None, :, None]
    p0 = G[:, np.maximum(i-1, 0)]; p1 = G[:, i]; p2 = G[:, i+1]; p3 = G[:, np.minimum(i+2, K1-1)]
    return .5*((2*p1)+(p2-p0)*f+(2*p0-5*p1+4*p2-p3)*f**2+(3*p1-p0-3*p2+p3)*f**3)

def arc(G):
    d = np.concatenate([np.zeros((len(G), 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2), 1)], 1); return d/np.maximum(d[:, -1:], 1e-9), d[:, -1]
class Mesh:
    """accumulates geometry; layers are appended inner to outer so blended drawing is also in the right order"""
    def __init__(s): s.V = []; s.F = []; s.UV = []; s.N = []; s.C = []; s.n = 0; s.mat = []; s.along = []
    def add(s, V, F, UV, N, C, mat=0, T=None):
        if T is not None:                                  # strand direction (glTF axes, octahedral) travels in the g and b channels
            t = nrm(np.stack([T[:, 0], T[:, 2], -T[:, 1]], -1)); t = t/np.abs(t).sum(1, keepdims=True); f = t[:, :2]; f = np.where(t[:, 2:] < 0, (1-np.abs(f[:, ::-1]))*np.where(f >= 0, 1, -1), f); C = np.concatenate([C[:, :1], f*.5+.5, C[:, 3:]], 1); same = np.abs(C[:, 1]-C[:, 0])+np.abs(C[:, 2]-C[:, 0]) < .006; C[same, 1] += .008
        s.V.append(V); s.F.append(F+s.n); s.UV.append(UV); s.N.append(N); s.C.append(C); s.mat.append(np.full(len(F), mat)); s.n += len(V)
    def cards(s, H, G, rng, width, kind='long', roll=12, ao=(.45, 1.), tone=.1, taper=(.8, .55), Ncenter=None, spread=.30, vrange=None, wmul=None, cardn=.30, face=None, lit=None, mat=0, alpha=None):
        N, K1, _ = G.shape
        if N == 0: return
        T, Nn, W = frames(H, G)
        if face is not None: Nn = nrm(face-T*np.sum(face*T, -1, keepdims=True)); W = np.cross(T, Nn)
        a = np.radians(rng.normal(0, roll, N))[:, None, None]; W2 = W*np.cos(a)+Nn*np.sin(a); t, ln = arc(G)
        wp = np.interp(t, [0, .3, .7, 1], [taper[0], 1, .95, taper[1]]); w = np.broadcast_to(width, (N,))*rng.uniform(.52, 1.42, N); w = (w[:, None]*wp/2)
        if wmul is not None: w = w*wmul
        A = G-W2*w[..., None]; B = G+W2*w[..., None]; V = np.stack([A, B], 2).reshape(-1, 3)
        c = H.C if Ncenter is None else Ncenter; Nr = Nn*cardn+nrm(G-np.stack([np.full(G.shape[:2], c[0]), np.full(G.shape[:2], c[1]), np.minimum(c[2], G[..., 2])], -1))*(1-cardn)
        Nr = nrm(Nr); NA = nrm(Nr-W2*spread); NB = nrm(Nr+W2*spread); Nv = np.stack([NA, NB], 2).reshape(-1, 3)
        kinds = [kind] if isinstance(kind, str) else kind; rects = np.array([r for k in kinds for r in TILES[k]], float); R = rects[rng.integers(len(rects), size=N)]
        fl = rng.random(N) < .5; u0 = np.where(fl, R[:, 2], R[:, 0])/S; u1 = np.where(fl, R[:, 0], R[:, 2])/S
        va, vb = (0, 1) if vrange is None else vrange; vv = mix(va, vb, t); vy = 1-(R[:, 1:2]+(R[:, 3:4]-R[:, 1:2])*vv)/S
        U = np.stack([np.stack([np.broadcast_to(u0[:, None], vy.shape), vy], -1), np.stack([np.broadcast_to(u1[:, None], vy.shape), vy], -1)], 2).reshape(-1, 2)
        li = 1-sm(.001, .014, H.H(G[:, 0])); li = li if lit is None else np.maximum(li, lit)
        r0 = mix(ao[0], max(ao[0], .68), li)[:, None]; sh = mix(r0, ao[1], sm(0, 1, t/np.clip(.026/ln, .15, .6)[:, None]))*(rng.normal(1, tone, N).clip(.65, 1.3))[:, None]; sh = np.repeat(sh.reshape(-1), 2).clip(0, 1)
        Cc = np.stack([sh, sh, sh, np.repeat(np.interp(t, [0, .14, .66, 1], [.55, 1, 1, .32]).reshape(-1), 2) if alpha is None else np.repeat(np.broadcast_to(alpha, (N, K1)).reshape(-1), 2)], -1); b = np.arange(N)[:, None]*K1*2+np.arange(K1-1)[None]*2; b = b.reshape(-1)
        F = np.stack([b, b+1, b+3, b+2], -1); s.add(V, F, U, Nv, Cc, mat, np.repeat(T.reshape(-1, 3), 2, 0))
    def shell(s, H, D, rng, h=.0022, tone=.5, v0=0., v1=.6, live=None):
        """opaque under-hair skin of strands: D (nu, nv, 3) directions, strands run along axis 1 from the roots (v0) to v1; hides the scalp completely"""
        nu, nv = D.shape[:2]; P = H.at(D.reshape(-1, 3))+nrm(D.reshape(-1, 3))*h
        for _ in range(2): sd, sn = H.sdf(P); P = P+sn*np.maximum(0, h*.85-sd)[:, None]
        P = P.reshape(nu, nv, 3); r = np.array(TILES['long'], float); e = .10; Vs, U, C, Nr, F = [], [], [], [], []; b = 0
        for i in range(nu-1):                              # one tile interior per strip, own vertices so tiles can change from strip to strip
            if live is not None and not (live[i] and live[i+1]): continue
            R = r[rng.integers(len(r))]; a, c = R[0]+(R[2]-R[0])*e, R[2]-(R[2]-R[0])*e; (a, c) = (a, c) if rng.random() < .5 else (c, a); L = np.linalg.norm(np.diff(P[i], axis=0), axis=1).sum(); vv = v0+(v1-v0)*np.linspace(0, 1, nv)*min(1, L/.16); y = 1-(R[1]+(R[3]-R[1])*vv)/S; t = tone*rng.normal(1, .10)
            for k, x in ((i, a), (i+1, c)): Vs.append(P[k]); U.append(np.stack([np.full(nv, x/S), y], -1)); Nr.append(nrm(P[k]-H.C)); C.append(np.tile([t, t, t, 1.], (nv, 1)))
            q = b+np.arange(nv-1); F.append(np.stack([q, q+1, q+nv+1, q+nv], -1)); b += 2*nv
        Vs = np.vstack(Vs); s.add(Vs, np.vstack(F), np.vstack(U), np.vstack(Nr), np.vstack(C).clip(0, 1), 0, nrm(np.gradient(Vs.reshape(-1, nv, 3), axis=1)).reshape(-1, 3))
    def tris(s): return sum(int(np.where(f[:, 3] == f[:, 2], 1, 2).sum()) for f in s.F)
    def clear_body(s, H, sh=.022, neck=.003):
        """final guarantee for long styles: every card vertex keeps its distance from neck and shoulders (card edges are wider than the guides)"""
        zn = H.bones['neck_01'][2]; zc = H.C[2]-.085*H.size
        for i, V in enumerate(s.V):
            m = np.nonzero(V[:, 2] < zc)[0]
            if not len(m) or s.mat[i][0] in (1, 3, 4, 5): continue
            V = V.copy()
            for _ in range(3):
                P = V[m]; sd, n = H.sdf(P); g = neck+(sh-neck)*(1-sm(zn-.005, zn+.055, P[:, 2]-.35*np.maximum(0, np.abs(P[:, 0])-.055))); V[m] = P+n*np.maximum(0, g-sd)[:, None]
            s.V[i] = V
    def build(s, name, mats, groups=None):
        V, F, U, N, C, M = map(np.concatenate, (s.V, s.F, s.UV, s.N, s.C, s.mat)); me = bpy.data.meshes.new(name)
        lens = np.where(F[:, 3] == F[:, 2], 3, 4); fl = F.ravel()[(np.arange(4)[None] < lens[:, None]).ravel()]; st = np.concatenate([[0], np.cumsum(lens)[:-1]])
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(len(fl)); me.loops.foreach_set('vertex_index', fl.astype(np.int32))
        me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', st.astype(np.int32))
        used = sorted(set(M.tolist())); rem = {m: i for i, m in enumerate(used)}
        for m in used: me.materials.append(mats[m])
        me.polygons.foreach_set('material_index', np.array([rem[m] for m in M], np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
        uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', U[fl].astype(np.float32).ravel())
        ca = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', C.astype(np.float32).ravel()); me.color_attributes.active_color = ca
        me.update(); me.normals_split_custom_set_from_vertices(N.astype(np.float32).tolist()); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
        if groups is not None:
            W = groups(V)
            for g, w in W.items():
                vg = ob.vertex_groups.new(name=g); q = np.round(w*50).astype(int)
                for lv in range(1, 51):
                    ix = np.nonzero(q == lv)[0]
                    if len(ix): vg.add(ix.tolist(), lv/50, 'REPLACE')
        else:
            vg = ob.vertex_groups.new(name='head'); vg.add(list(range(len(V))), 1., 'REPLACE')
        return ob

CARDQ = 1.                                              # card count factor for the lighter characters (cards get a little wider in return)
CAPQ = 1.                                               # cap resolution, lowered for the 14k budget people
def cap(H, M, rng, pole=(0, .062, .09), rings=14, seg=88, h=.0007, dens=None, tone=.6, mat=1, rep=.05, tmin=0., lean=(0, 0), noise=.0025, out=.004, fadein=0.):
    """scalp layer that conforms to the hairline. dens(P,hd)->0..1 vertex alpha. pole = offset from the head centre of the crown whorl"""
    seg, rings = int(round(seg*CAPQ)), (max(5, int(round(rings*CAPQ))) if tmin > 0 else rings); ez = nrm(np.array(pole, float)); ex = nrm(np.cross([0, -1, 0], ez)*1.); ex = nrm(np.cross(ez, np.cross(ex, ez))); fy = np.cross(ez, ex)
    q = np.linspace(.02, 2.9, 260); dirs = lambda f: np.cos(q)[None, :, None]*ez+np.sin(q)[None, :, None]*(np.cos(f)[:, None, None]*ex+np.sin(f)[:, None, None]*fy)
    def reach(f):                                          # how far each spoke runs: to the last hairline crossing, but never across an ear
        P = H.at(dirs(f).reshape(-1, 3)); az, el, _ = H.sph(P); e = ((H.samp(H.Eb, az, el) > .0045) & (el < .05) & (np.abs(np.sin(az)) > .7)).reshape(len(f), -1); m = (H.H(P).reshape(e.shape) > -out) & ~np.logical_or.accumulate(e, 1); return np.array([np.nonzero(r)[0].max() if r.any() else 0 for r in m])
    ff = np.linspace(0, 2*np.pi, 361); r0 = reach(ff)[:-1].astype(float)
    for k in range(1, 12): r0 = np.minimum(r0, np.minimum(np.roll(r0, 1), np.roll(r0, -1))+9)   # neighbouring spokes may not differ much, else slivers show
    r0 = np.r_[r0, r0[0]]; rq = q[r0.astype(int)]; wd = 1+np.clip(np.abs(np.gradient(rq))*14, 0, 3.); wd = np.convolve(np.r_[wd[-9:-1], wd, wd[1:9]], np.ones(9)/9, 'same')[8:-8]; cw = np.r_[0, np.cumsum((wd[1:]+wd[:-1])/2)]; ph = np.interp(np.linspace(0, cw[-1], seg+1), cw, ff); Dm = np.cos(q)[None, :, None]*ez+np.sin(q)[None, :, None]*(np.cos(ph)[:, None, None]*ex+np.sin(ph)[:, None, None]*fy)
    hdm = H.H(H.at(Dm.reshape(-1, 3))).reshape(Dm.shape[:2]); last = np.interp(ph, ff, r0).astype(int)
    last[-1] = last[0]; qe = q[last]; t = np.linspace(tmin, 1, rings+1)**.9
    Q = np.clip(qe[:, None]*t[None], .0, None); D = np.cos(Q)[..., None]*ez+np.sin(Q)[..., None]*(np.cos(ph)[:, None, None]*ex+np.sin(ph)[:, None, None]*fy)
    P0 = H.at(D.reshape(-1, 3)); az, el, _ = H.sph(P0); hd = np.minimum(H.H(P0), (lambda b: np.maximum(-.004, (.0042-b)*2.2)+np.clip(.0005-b, 0, 1)*200)(H.samp(H.Eb, az, el))); hh = h(P0, hd) if callable(h) else np.full(len(P0), h); P = P0+nrm(P0-H.C)*hh[:, None]; sd, sn = H.sdf(P); P += sn*np.maximum(0, np.minimum(np.maximum(hh, .0015), .0024)-sd)[:, None]
    X = P.reshape(seg+1, rings+1, 3); arc = np.concatenate([np.zeros((seg+1, 1)), np.cumsum(np.linalg.norm(np.diff(X, axis=1), axis=2), 1)], 1)
    nr = max(1, round(2*np.pi*.085/rep)); U = np.stack([ph[:, None]/(2*np.pi)*nr+arc/rep*lean[0]+hh.reshape(arc.shape)*lean[1]/rep, -arc/rep], -1).reshape(-1, 2)
    a = dens(P0, hd)*1. if dens else np.ones(len(P0)); a = np.clip(a, 0, 1)*(np.tile(sm(tmin, tmin+fadein, np.linspace(tmin, 1, rings+1)), seg+1) if fadein else 1); C = np.stack([np.full(len(a), tone)]*3+[a], -1); Nn = nrm(P-H.C)
    i, j = np.meshgrid(np.arange(seg), np.arange(rings), indexing='ij'); b = (i*(rings+1)+j).ravel(); F = np.stack([b, b+1, b+rings+2, b+rings+1], -1)
    keep = a[F].max(1) > .02; F = F[keep]; used = np.unique(F); mp = np.zeros(len(P), int); mp[used] = np.arange(len(used)); M.add(P[used], mp[F], U[used], Nn[used], C[used], mat)

# salt and pepper variants, material slots 6.. : the number is the share of white hairs, see hairMaterial.js
SALT = (('hair_card_salt30', 'hair_atlas_albedo.png'), ('hair_card_salt50', 'hair_atlas_albedo.png'), ('hair_cap_salt35', 'hair_cap.png'), ('hair_cap_soft_salt35', 'hair_atlas_albedo.png'), ('hair_cap_salt12', 'hair_cap.png'), ('hair_cap_soft_salt18', 'hair_atlas_albedo.png'))
def materials(texdir, color=(.05, .036, .028)):
    """hair_card and hair_cap. Texture is neutral light; base colour factor carries the hair colour so runtime can just set material.color."""
    im = lambda f, cs: (lambda i: (setattr(i.colorspace_settings, 'name', cs), i)[1])(bpy.data.images.load(os.path.join(texdir, f), check_existing=True))
    out = []
    for nm, tex in (('hair_card', 'hair_atlas_albedo.png'), ('hair_cap', 'hair_cap.png'), ('hair_cap_soft', 'hair_atlas_albedo.png'))+SALT:
        m = bpy.data.materials.new(nm); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; t = nt.nodes.new('ShaderNodeTexImage'); t.image = im(tex, 'sRGB')
        vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Color'
        m1 = nt.nodes.new('ShaderNodeMix'); m1.data_type = 'RGBA'; m1.blend_type = 'MULTIPLY'; m1.inputs[0].default_value = 1; nt.links.new(t.outputs[0], m1.inputs[6]); m1.inputs[7].default_value = (*color, 1)
        m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MULTIPLY'; m2.inputs[0].default_value = 1; nt.links.new(m1.outputs[2], m2.inputs[6]); nt.links.new(vc.outputs[0], m2.inputs[7]); nt.links.new(m2.outputs[2], b.inputs['Base Color'])
        ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'MULTIPLY'; nt.links.new(t.outputs[1], ma.inputs[0]); nt.links.new(vc.outputs[1], ma.inputs[1]); nt.links.new(ma.outputs[0], b.inputs['Alpha'])
        if not (nm.startswith('hair_cap') and 'soft' not in nm):
            n = nt.nodes.new('ShaderNodeTexImage'); n.image = im('hair_atlas_normal.png', 'Non-Color'); nn = nt.nodes.new('ShaderNodeNormalMap'); nn.inputs[0].default_value = .8; nt.links.new(n.outputs[0], nn.inputs[1]); nt.links.new(nn.outputs[0], b.inputs['Normal'])
            o = nt.nodes.new('ShaderNodeTexImage'); o.image = im('hair_atlas_orm.png', 'Non-Color'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(o.outputs[0], sp.inputs[0]); nt.links.new(sp.outputs[1], b.inputs['Roughness'])
        else: b.inputs['Roughness'].default_value = .75
        m.use_backface_culling = False; m.surface_render_method = 'DITHERED'; out.append(m)
    for nm, col, met, ro in (('metal_stud', (.86, .62, .28), 1., .22), ('cloth_turban', (.0105, .0165, .040), 0., .82), ('cloth_fifty', (.13, .014, .020), 0., .85)):
        m = bpy.data.materials.new(nm); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = met; b.inputs['Roughness'].default_value = ro; out.append(m)
    return out[:3]+out[3+len(SALT):]+out[3:3+len(SALT)]
