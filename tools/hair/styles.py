"""Every hair style as a recipe: scalp cap/shells + several card layers grown along a direction field."""
from lib import *
X, Y, Z = np.array([1., 0, 0]), np.array([0, 1., 0]), np.array([0, 0, 1.])
UP, DOWN, FWD, BACK = Z, -Z, -Y, Y
def q(H, P): return (P-H.C)/H.size
def tan(H, P, d):
    n = nrm(P-H.C); d = np.broadcast_to(d, P.shape); return d-n*np.sum(d*n, -1, keepdims=True)
def ridge(H, P, back=.45, front=.12):                     # height measure whose level sets are taper lines: lower at the back and in front of the ear
    k = q(H, P); return k[..., 2]+back*np.maximum(k[..., 1]-.02, 0)+front*np.maximum(-k[..., 1]-.03, 0)
def topw(H, P, z=.05, soft=.014): return sm(-soft, soft, ridge(H, P)-z)   # 1 on top of the parietal ridge, 0 on the sides/back
def away(H, P, w):                                       # tangent direction leading away from the whorl
    d = H.at(w[None])-0; v = P-d; return nrm(tan(H, P, v))
def jit(rng, n, deg, H, P0):
    a = np.radians(rng.normal(0, deg, n)); return a
def rot(H, P, d, a):
    n = nrm(P-H.C); c, s = np.cos(a)[:, None], np.sin(a)[:, None]; return d*c+np.cross(n, d)*s+n*np.sum(n*d, -1, keepdims=True)*(1-c)
WH = np.array([.012, .062, .085])                        # crown whorl (offset from the head centre)

def base_cap(H, M, rng, z0=None, z1=None, soft=.009, tone=.42, amax=1., rings=12, seg=72, lean=(0, 0), pole=None, tmin=0., inner=None):
    def dens(P, hd):
        a = sm(-.001, soft, hd+.0016*np.sin(P[:, 0]*900+P[:, 2]*700))
        if z0 is not None: k = q(H, P); a = a*sm(z0, z1, ridge(H, P))
        if inner: a = a*(1-sm(inner, inner+.007, hd))
        return a*amax
    cap(H, M, rng, h=.0012, dens=dens, tone=tone, rings=rings, seg=seg, lean=lean, pole=WH if pole is None else pole, tmin=tmin, fadein=.1 if tmin else 0.)

def fade(H, M, rng, z0, z1, hmax=.004, shells=4, low=.0, seg=72, rings=9, tone=.62, ztop=.075, soft=.007, stub=.32):
    """clipper fade: stacked fuzz shells whose length and density grow from z0 (skin) to z1 (full)"""
    def f(P): return sm(z0, z1, ridge(H, P))
    # stubble that never quite disappears down to the hairline
    cap(H, M, rng, h=.0008, dens=lambda P, hd: sm(-.001, soft*1.4, hd)*np.maximum(stub*sm(z0-.05, z0+.01, ridge(H, P)), f(P)*.95), tone=tone*.8, rings=rings+4, seg=80, pole=WH, lean=(.5, 0))
    for k in range(1, shells):
        u = k/(shells-1); cap(H, M, rng, h=lambda P, hd, u=u: np.maximum(.0009, hmax*u*f(P)), dens=lambda P, hd, u=u: sm(.0005, soft, hd)*f(P)*(1-.32*u), tone=tone*(.8+.25*u), rings=rings, seg=seg, pole=WH, lean=(.5, .8), tmin=.4, fadein=.2)

def layer(H, M, rng, n, dens, L, flow, ht, width, kind, K=6, ang=12, clumps=0, camt=.6, cpw=1.2, track=None, inertia=.3, ao=(.45, 1), roll=12, wave=None, tone=.1, taper=(.8, .55), margin=.0024, body=None, lift0=0., post=None, spread=.45, Kc=None, wmul=None, Ncenter=None, vrange=None, lit=None, sm_it=2, var=(.62, 1.20), clear=False, prog=0., noear=False, mat=0):
    import lib; cq = lib.CARDQ; n = int(n*cq); wmul = cq**-.6 if wmul is None else wmul*cq**-.6
    P0 = roots(H, rng, n, dens); N = len(P0); Ln = L(P0)*rng.uniform(*var, N) if callable(L) else np.full(N, L)*rng.uniform(*var, N); a = np.radians(rng.normal(0, ang, N))
    def fl(P, s, k): return rot(H, P, nrm(flow(P, s, P0)), a*(1-.3*s))
    h = (lambda P, s: ht(P, s, P0)) ; G = grow(H, P0, Ln, fl, h, K=K, track=(None if track is None else (lambda P, s: track(P, s, P0))), inertia=inertia, margin=margin, body_margin=body, lift0=lift0, prog=prog)
    if clumps: G = clump(G, rng, int(clumps*1.5), camt*.72, cpw)
    if sm_it: G = smooth(G, sm_it)
    if wave:                                             # neighbouring locks wave together
        c = (P0-H.C)*34; ph = 2.6*(np.sin(c[:, 0]+1.3*np.sin(c[:, 1]))+np.sin(c[:, 1]*.8+c[:, 2]*1.1))+rng.normal(0, .5, N); G = waves(H, G, Ln, rng, phase_seed=ph, **wave)
    if post: G = post(G, P0, Ln)
    if sm_it or clumps or wave or post: G = collide(H, G, margin)
    if clear or noear: m = (off_face(H, G, .62 if clear is True else clear) if clear else True) & (off_ear(H, G) if noear else True); G, P0, Ln = G[m], P0[m], Ln[m]; N = len(P0)
    if Kc: G = resample(G, Kc)
    w = width(P0) if callable(width) else width
    M.cards(H, G, rng, w, kind, roll=roll, ao=ao, tone=tone, taper=taper, spread=spread, wmul=wmul, Ncenter=Ncenter, vrange=vrange, lit=None if lit is None else lit(P0), mat=mat, alpha=None if mat == 0 else rng.uniform(.55, .95, (N, 1))); return G

def hairline_fuzz(H, M, rng, n, flow, L=.016, zmin=-1, zmax=9, lift=.002, front=True, width=.009, depth=.007, ang=22, kind='baby', noear=True):
    d = lambda P: (lambda hd, k: ((hd > -.001) & (hd < depth) & (k[:, 2] > zmin) & (k[:, 2] < zmax))*1.)(H.H(P), q(H, P))
    layer(H, M, rng, n, d, L, lambda P, s, P0: flow(P, .6, P0), lambda P, s, P0: .0016+lift*s, width, kind, K=3, ang=ang, ao=(.7, 1), roll=8, taper=(.7, .9), noear=noear, mat=2)

# ------------------------------------------------------------------------------------------------ player styles
def sides_short(H, M, rng, n, zlo, zhi, L, dirn, h=.004, width=.010, ang=14, lo_soft=.02, kind=('short', 'chop'), K=4, ao=(.45, .95), Lfn=None):
    """short lying hair on sides and back between the fade and the ridge"""
    dens = lambda P: sm(zlo-lo_soft, zlo+lo_soft, ridge(H, P))*(1-sm(zhi, zhi+.015, ridge(H, P)))*(H.H(P) > .003)*((q(H, P)[:, 1] > -.062) | (np.abs(q(H, P)[:, 0]) > .058))   # never on the forehead line
    Lf = Lfn or (lambda P: L*mix(.45, 1, sm(zlo-lo_soft, zhi, ridge(H, P))))
    layer(H, M, rng, n, dens, Lf, lambda P, s, P0: tan(H, P, dirn(P)), lambda P, s, P0: .0012+h*mix(.45, 1, sm(zlo, zhi, ridge(H, P0)))*np.sin(min(1, s*1.6)*1.57), width, kind, K=K, ang=ang, ao=ao, roll=9, taper=(.9, .7), noear=True)

def textured_crop(H, M, rng, f=1.):
    H.hairline(corner=.004)
    base_cap(H, M, rng, .030, .060, tone=.4); fade(H, M, rng, .000, .055, hmax=.006, shells=5)
    side = lambda P: DOWN*1.+BACK*.55
    sides_short(H, M, rng, int(330*f), .044, .070, .024, side, h=.005, width=.006)
    T = lambda P: topw(H, P, .056, .010)
    def flow(P, s, P0):
        a = away(H, P, WH); k = q(H, P0); fr = sm(.075, .02, k[:, 1])[:, None]; return tan(H, P, mix(a, nrm(FWD+a*.35+X*.10), fr*.9))+nrm(P-H.C)*(.22*(1-s))
    for u, n, L, w, ang, ao, kd in ((.3, 330, .046, .010, 12, (.3, .55), 'chop'), (.62, 450, .052, .0085, 18, (.35, .8), 'chop'), (1., 520, .052, .0075, 25, (.4, 1.), ('tuft', 'chop'))):
        ht = lambda P, s, P0, u=u: (.003+u*.017*np.sin(min(1., s*1.25+.1)*1.75)*mix(.7, 1.1, sm(-.09, -.03, -np.abs(q(H, P)[:, 1]+.03))))*mix(.55, 1, T(P0))
        layer(H, M, rng, int(n*f), lambda P: T(P)*(H.H(P) > .002), lambda P, L=L: L*mix(.8, 1.08, sm(.03, -.07, q(H, P)[:, 1])), flow, ht, w, kd, K=5, ang=ang, clumps=int(n*f/4.5), camt=.55*u+.1, cpw=1.3, ao=ao, roll=16, lift0=.35*u,
              track=lambda P, s, P0: np.where(H.H(P) > -.004, .85, .25), wave=dict(amp=.0022*u, wl=.075, curl=.3))
    hairline_fuzz(H, M, rng, int(150*f), flow, L=.018, zmin=.03, lift=.004)

def drop(H, P, d):                                       # direction d hugging the scalp while on it, free once past the hairline
    on = sm(-.012, .004, H.H(P))[:, None]; return tan(H, P, d)*on+np.broadcast_to(d, P.shape)*(1-on)
def flyaways(H, M, rng, n, dens, L, flow, h=.012, width=.012, kind=('swisp', 'fine'), K=6, ang=22, ao=(.8, 1), wave=None, clear=False, prog=0., noear=False):
    n = int(n*1.8); hv = rng.uniform(.5, 1.5, 4096)       # uneven heights: loose hairs at the silhouette
    layer(H, M, rng, n, dens, L, flow, lambda P, s, P0: .003+h*hv[:len(P)]*np.sin(min(1, s*1.3)*1.6), width, kind, K=max(4, K-1), ang=ang, ao=ao, roll=25, track=lambda P, s, P0: np.where(H.H(P) > -.004, .7, .1), wave=wave or dict(amp=.002, wl=.06, curl=.5), clear=clear, prog=prog, noear=noear)
def scalp(H): return lambda P: (H.H(P) > .002)*1.

def curtains(H, M, rng):
    """middle part, front pieces lift off the forehead, swing round the temples and sweep back over the ear tops; tapered nape"""
    H.hairline(corner=-.002, front=-.001)
    base_cap(H, M, rng, -.045, -.015, tone=.4); fade(H, M, rng, -.075, -.018, hmax=.006, shells=4)
    sg = lambda P0: np.where(P0[:, 0]+.0022*np.sin(P0[:, 1]*300) >= 0, 1., -1.)[:, None]; k0 = lambda P0: q(H, P0)
    def L(P): k = q(H, P); f = sm(.03, -.05, k[:, 1]); t = sm(-.01, .06, ridge(H, P)); return mix(mix(.030, .078, t), .150, f*sm(.025, .055, k[:, 2]))
    def flow(P, s, P0):
        k = q(H, P); f = sm(.075, .035, k0(P0)[:, 1])[:, None]; w = sm(.022, .078, np.abs(k[:, 0]))[:, None]; g = sg(P0)
        front = mix(X*g*1.1+FWD*.30*(1-s)-BACK*0, DOWN*1.+BACK*mix(.18, .80, s)+X*g*mix(.30, -.12, sm(.5, 1, s)), w)
        back = mix(nrm(away(H, P, WH)+DOWN*.25), DOWN+BACK*.25+X*g*.05, sm(.05, .09, np.abs(k[:, 0]))[:, None])
        return drop(H, P, nrm(mix(back, front, f)))
    def ht(u):
        def h(P, s, P0): k = k0(P0); f = sm(.03, -.05, k[:, 1]); return .003+u*(.012+.013*f)*np.sin(min(1, s*3.0+.16)*1.57)*mix(1, .55, sm(.5, 1, s))*mix(.6, 1, sm(-.03, .05, ridge(H, P0)))
        return h
    tr = lambda P, s, P0: np.where(H.H(P) > 0, .85, .15); lit = lambda P0: 1-sm(.002, .020, np.abs(k0(P0)[:, 0]))*1.
    D = lambda P: (ridge(H, P) > -.03)*(H.H(P) > .002)*mix(.5, 1, sm(0, .05, q(H, P)[:, 2]))
    for u, n, w, ang, ao, kd in ((.35, 245, .0130, 6, (.35, .65), 'long'), (.7, 330, .0092, 8, (.4, .88), ('long', 'mid')), (1., 380, .0068, 11, (.5, 1), ('long', 'mid', 'mid'))):
        layer(H, M, rng, n, D, L, flow, ht(u), w, kd, K=7, ang=ang, clumps=n//5, camt=.75*u, ao=ao, roll=9, lift0=.75*u, track=tr, inertia=.45, wave=dict(amp=.0042*u, wl=.12, curl=.5), lit=lit, clear=.40)
    layer(H, M, rng, 110, lambda P: (np.abs(q(H, P)[:, 0]) < .006)*(H.H(P) > .0005)*(q(H, P)[:, 1] < .07)*(q(H, P)[:, 2] > 0), L, flow, ht(.8), .011, ('long', 'mid'), K=8, ang=5, clumps=22, camt=.4, ao=(.6, 1), roll=6, lift0=.5, track=tr, inertia=.45, wave=dict(amp=.004, wl=.12, curl=.5), lit=lit, clear=.40)
    sides_short(H, M, rng, 130, -.045, .005, .022, lambda P: DOWN+BACK*.7, h=.004, width=.007)
    flyaways(H, M, rng, 50, scalp(H), lambda P: L(P)*.9, flow, h=.026, kind=('wisp', 'fine'), width=.014, ang=16)
    hairline_fuzz(H, M, rng, 100, flow, L=.022, zmin=.02, lift=.006, ang=14)

def side_part(H, M, rng, vol=1., Lm=1., fz=(-.055, .010), nmul=1., tidy=1., px=.034):
    """classic side part: volume in front swept across from the part, low taper"""
    H.hairline(corner=.006)
    base_cap(H, M, rng, fz[1]-.030, fz[1]+.005, tone=.38); fade(H, M, rng, fz[0], fz[1]+.012, hmax=.008, shells=5)
    side = lambda P: DOWN*.8+BACK*1.
    sides_short(H, M, rng, int(300*nmul), fz[1]-.012, .058, .026*Lm, side, h=.007, width=.0075, ang=9, K=4)
    TT = lambda P: topw(H, P, .050, .006)
    part = lambda P: sm(px-.0015, px+.0015, q(H, P)[:, 0]+.10*np.minimum(0, q(H, P)[:, 1]+.02)*0)   # 1 on the short side
    def flow(P, s, P0):
        k = q(H, P0); p = part(P0)[:, None]; fr = sm(.0, -.065, k[:, 1])[:, None]
        main = nrm(-X*mix(.75, .9, fr)+BACK*mix(.85, .55, fr)+FWD*fr*.55*(1-s)*(s < .4)); bk = nrm(away(H, P, WH)+DOWN*.2+X*-.4); cr = sm(.03, .065, k[:, 1])[:, None]
        d = mix(main, bk, cr); d = d+DOWN*.9*sm(-.055, -.080, q(H, P)[:, 0])[:, None]; return tan(H, P, mix(d, DOWN*.55+BACK*1.+X*.1, p))
    def ht(u):
        def h(P, s, P0): k = q(H, P0); fr = sm(-.01, -.075, k[:, 1]); a = np.clip((px-q(H, P)[:, 0])/.03, 0, 1); return .003+u*vol*(.010+.020*fr)*np.sin(min(1., s*1.35+.14)*mix(1.57, 2.1, fr))*mix(.45, 1, a)*(1-.6*part(P0))
        return h
    L = lambda P: Lm*mix(.062, .088, sm(.02, -.06, q(H, P)[:, 1]))*mix(1, .5, part(P))
    for u, n, w, ang, ao, kd in ((.35, 260, .013, 5, (.32, .62), 'long'), (.7, 330, .0105, 6, (.38, .85), ('long', 'chop')), (1., 380, .0085, 8, (.45, 1), ('mid', 'long', 'chop'))):
        layer(H, M, rng, int(n*nmul), lambda P: TT(P)*(H.H(P) > .002), L, flow, ht(u), w, kd, K=6, ang=ang/tidy, clumps=int(n*nmul/5), camt=.55*u, ao=ao, roll=9, lift0=.55*u*vol, inertia=.4, track=lambda P, s, P0: np.full(len(P), .85), wave=dict(amp=.0015*u, wl=.11, curl=.3), lit=lambda P0: 1-sm(.001, .016, np.abs(q(H, P0)[:, 0]-px)))
    layer(H, M, rng, int(70*nmul), lambda P: (np.abs(q(H, P)[:, 0]-px+.005) < .004)*(H.H(P) > .001)*(q(H, P)[:, 1] < .06)*(q(H, P)[:, 2] > 0), L, flow, ht(.9), .009, ('long', 'mid'), K=6, ang=4, ao=(.6, 1), roll=6, lift0=.7*vol, inertia=.4, track=lambda P, s, P0: np.full(len(P), .85), lit=lambda P0: np.ones(len(P0)))
    flyaways(H, M, rng, 40, TT, .06*Lm, flow, h=.018*vol, ang=14); hairline_fuzz(H, M, rng, 110, flow, L=.022*Lm, zmin=.03, lift=.006, ang=10)

def messy_fringe(H, M, rng, Lm=1., nmul=1., ear=0., wv=1.):
    """long loose top pushed forward over the forehead, piecey and slightly wavy"""
    H.hairline(front=-.002)
    base_cap(H, M, rng, -.05, -.02, tone=.4); fade(H, M, rng, -.080, -.022, hmax=.006, shells=4)
    def L(P): k = q(H, P); t = sm(-.02, .055, ridge(H, P)); return Lm*mix(.030, mix(.066, .064, sm(.05, -.05, k[:, 1])), t)*(1+ear*(1-t)*.5)
    def flow(P, s, P0):
        k = q(H, P0); a = away(H, P, WH); f = sm(.060, .0, k[:, 1])[:, None]*sm(.02, .05, k[:, 2])[:, None]; sd = np.sign(P0[:, :1]+.012)
        d = mix(nrm(a+DOWN*.3), nrm(FWD+a*.45-X*.42), f); d = mix(d, DOWN+BACK*.18+FWD*.2*f-X*.45*f, sm(.055, .02, q(H, P)[:, 2])[:, None]*.9); return drop(H, P, d)
    def ht(u): return lambda P, s, P0: .0025+u*mix(.007, .020, sm(-.01, .06, ridge(H, P0)))*np.sin(min(1., s*1.5+.12)*1.75)
    D = lambda P: (ridge(H, P) > -.035)*(H.H(P) > .002)*mix(.55, 1, sm(0, .05, q(H, P)[:, 2]))
    tr = lambda P, s, P0: np.where(H.H(P) > -.002, .8, .12)
    for u, n, w, ang, ao, kd in ((.35, 310, .0112, 9, (.32, .62), ('long', 'chop')), (.7, 400, .0076, 12, (.38, .85), 'chop'), (1., 480, .0058, 18, (.42, 1), ('tuft', 'chop', 'mid'))):
        layer(H, M, rng, int(n*nmul), D, L, flow, ht(u), w, kd, K=6, ang=ang, clumps=int(n*nmul/4), camt=.72*u+.1, ao=ao, roll=13, lift0=.5*u, inertia=.4, track=tr, wave=dict(amp=.0045*u*wv, wl=.085, curl=.6))
    sides_short(H, M, rng, int(150*nmul), -.05, .0, .020, lambda P: DOWN+BACK*.5, h=.004, width=.007)
    flyaways(H, M, rng, 55, scalp(H), lambda P: L(P)*.95, flow, h=.024, ang=30); hairline_fuzz(H, M, rng, 90, flow, L=.022, zmin=.02, lift=.004)
def long_fringe(H, M, rng): messy_fringe(H, M, rng, Lm=1.09, nmul=.55, ear=.5, wv=1.05)

def slick_back(H, M, rng):
    H.hairline(corner=.007)
    base_cap(H, M, rng, -.05, -.02, tone=.36); fade(H, M, rng, -.080, -.020, hmax=.006, shells=4)
    def L(P): k = q(H, P); return mix(.040, .115, sm(-.02, .05, ridge(H, P)))*mix(.75, 1, sm(.05, -.05, k[:, 1]))
    def flow(P, s, P0):
        k = q(H, P); z = sm(.055, .0, k[:, 2])[:, None]; bk = sm(.045, .085, k[:, 1])[:, None]; return tan(H, P, BACK+Z*.25*(1-s)*(1-z)+DOWN*(.45*z+1.3*bk)+X*np.sign(P[:, :1])*.10*(1-z))
    def ht(u): return lambda P, s, P0: .002+u*mix(.005, .013, sm(.0, .06, ridge(H, P0)))*np.sin(min(1., s*2.+.15)*1.57)*mix(1, .75, s)
    D = lambda P: (ridge(H, P) > -.035)*(H.H(P) > .002)*mix(.6, 1, sm(0, .05, q(H, P)[:, 2]))*mix(1, .75, sm(0, .06, q(H, P)[:, 1]))
    for u, n, w, ang, ao, kd in ((.35, 280, .0145, 3, (.38, .68), 'long'), (.7, 300, .0115, 4, (.45, .9), 'long'), (1., 328, .0093, 5, (.5, 1), ('long', 'mid'))):
        layer(H, M, rng, n, D, L, flow, ht(u), w, kd, K=8, ang=ang, clumps=n//6, camt=.45*u, ao=ao, roll=6, lift0=.45*u, inertia=.45, track=lambda P, s, P0: np.full(len(P), .9), wave=dict(amp=.0012*u, wl=.14, curl=.2), noear=True)
    sides_short(H, M, rng, 140, -.05, .0, .020, lambda P: BACK+DOWN*.6, h=.003, width=.007, ang=7)
    flyaways(H, M, rng, 26, D, .07, flow, h=.008, ang=9); hairline_fuzz(H, M, rng, 130, flow, L=.022, lift=.003, zmin=.01, ang=8, depth=.006)

def buzz(H, M, rng):
    """number-3 buzz: fur shells over the scalp, slightly shorter on sides and nape"""
    H.hairline(corner=.005); N = 10
    f = lambda P: mix(.30, 1, sm(-.045, .035, ridge(H, P)))
    for k in range(N):
        u = k/(N-1); cap(H, M, rng, h=lambda P, hd, u=u: .0009+.0040*u*f(P)*sm(0, .010, hd), dens=lambda P, hd, u=u: sm(-.0005, .010+.005*u, hd+.0014*np.sin(P[:, 0]*900+P[:, 2]*700))*mix(.17, .36, f(P))*(1-.35*u), tone=.42+.62*u, rings=16, seg=72, pole=WH, lean=(.45, 1.1), rep=.045+.02*u)

def slick_undercut(H, M, rng):
    """kabir: long top slicked back with height, hard-faded sides"""
    H.hairline(corner=.006); base_cap(H, M, rng, .034, .056, tone=.36); fade(H, M, rng, -.030, .050, hmax=.006, shells=4, stub=.45)
    T = lambda P: topw(H, P, .052, .005)*(H.H(P) > .002)
    def flow(P, s, P0):
        k = q(H, P); bk = sm(.05, .095, k[:, 1])[:, None]; fr = sm(-.03, -.08, q(H, P0)[:, 1])[:, None]; return tan(H, P, BACK+X*np.sign(P0[:, :1]+.02)*.14-X*.18+DOWN*1.2*bk)+nrm(P-H.C)*(.5*fr*(1-s*1.6)*(s < .6))
    def ht(u): return lambda P, s, P0: .003+u*(.011+.019*sm(.0, -.075, q(H, P0)[:, 1]))*np.sin(min(1., s*1.8+.12)*mix(1.57, 1.9, s))
    L = lambda P: mix(.075, .125, sm(.05, -.06, q(H, P)[:, 1]))
    for u, n, w, ang, ao, kd in ((.35, 195, .0125, 4, (.32, .62), 'long'), (.7, 265, .0085, 5, (.4, .88), 'long'), (1., 310, .0062, 7, (.48, 1), ('long', 'mid'))):
        layer(H, M, rng, n, T, L, flow, ht(u), w, kd, K=6, ang=ang, clumps=n//5, camt=.55*u, ao=ao, roll=8, lift0=.6*u, inertia=.4, track=lambda P, s, P0: np.full(len(P), .9), wave=dict(amp=.0015*u, wl=.13, curl=.3))
    flyaways(H, M, rng, 24, T, .08, flow, h=.026, ang=10); hairline_fuzz(H, M, rng, 80, flow, L=.022, zmin=.03, lift=.007, ang=8)

def curly_top(H, M, rng):
    H.hairline(); base_cap(H, M, rng, .0, .035, tone=.34); fade(H, M, rng, -.050, .030, hmax=.007, shells=4, rings=8, seg=64)
    T = lambda P: topw(H, P, .030, .010)*(H.H(P) > .002)
    fl = lambda P, s, P0: drop(H, P, nrm(away(H, P, WH)+FWD*.45*sm(.05, -.02, q(H, P0)[:, 1])[:, None]+DOWN*.15))
    for u, n, w, r, ao in ((.35, 150, .013, .004, (.25, .5)), (.7, 165, .0095, .0062, (.3, .85)), (1., 121, .0090, .0072, (.4, 1))):
        ht = lambda P, s, P0, u=u: .004+u*mix(.013, .030, sm(.03, .08, ridge(H, P0)))*np.sin(min(1., s*1.4+.2)*1.7)
        layer(H, M, rng, n, T, lambda P: mix(.045, .065, topw(H, P, .06)), fl, ht, w, ('tuft', 'chop'), K=11, ang=35, clumps=n//4, camt=.45, sm_it=0, ao=ao, roll=10, lift0=.9*u, track=lambda P, s, P0: np.where(H.H(P) > -.004, .8, .15), wave=dict(amp=r, wl=.026, curl=1., grow_from=.05), taper=(.9, .7), spread=.6)
    flyaways(H, M, rng, 30, T, .05, fl, h=.036, kind='swisp', K=8, ang=40, wave=dict(amp=.006, wl=.028, curl=1.))
def neat_side_part(H, M, rng): side_part(H, M, rng, vol=.62, Lm=.80, fz=(-.060, .004), nmul=.565, tidy=1.5)

def textured_quiff(H, M, rng):
    H.hairline(corner=.005); base_cap(H, M, rng, .025, .052, tone=.38); fade(H, M, rng, -.040, .045, hmax=.006, shells=4, stub=.4)
    sides_short(H, M, rng, 140, .036, .062, .018, lambda P: DOWN+BACK*.6, h=.005, width=.006, K=3)
    T = lambda P: topw(H, P, .053, .008)*(H.H(P) > .002)
    def flow(P, s, P0):
        k = q(H, P0); fr = sm(.0, -.075, k[:, 1])[:, None]; a = away(H, P, WH); return tan(H, P, mix(BACK*.7+a*.2+X*.15, BACK*1.+X*.28, fr))+nrm(P-H.C)*(mix(.25, .95, fr)*(1-s*1.15))
    def ht(u): return lambda P, s, P0: .003+u*(.013+.027*sm(.01, -.075, q(H, P0)[:, 1]))*np.sin(min(1., s*1.25+.12)*1.65)
    for u, n, w, ang, ao, kd in ((.4, 200, .012, 10, (.3, .6), 'chop'), (.7, 270, .0095, 15, (.36, .86), 'chop'), (1., 232, .0088, 22, (.42, 1), ('tuft', 'chop'))):
        layer(H, M, rng, n, T, lambda P: mix(.046, .070, sm(.04, -.06, q(H, P)[:, 1])), flow, ht(u), w, kd, K=6, ang=ang, clumps=n//5, camt=.75*u, ao=ao, roll=14, lift0=.9*u, inertia=.35, track=lambda P, s, P0: np.full(len(P), .8), wave=dict(amp=.003*u, wl=.07, curl=.5))
    flyaways(H, M, rng, 30, T, .05, flow, h=.034, kind='swisp', ang=28); hairline_fuzz(H, M, rng, 70, flow, L=.020, zmin=.03, lift=.007)

STYLES = {'textured_crop': textured_crop, 'curtains': curtains, 'side_part': side_part, 'messy_fringe': messy_fringe, 'slick_back': slick_back, 'buzz': buzz, 'long_fringe': long_fringe, 'slick_undercut': slick_undercut, 'curly_top': curly_top, 'neat_side_part': neat_side_part, 'textured_quiff': textured_quiff}
try:
    import styles_long; STYLES.update(styles_long.STYLES)
except ModuleNotFoundError as e: print("no long styles", e)
