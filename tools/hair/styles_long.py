"""Long styles: loose lengths that fall over the shoulders, plus gathered ones (ponytail, braid, buns)."""
from styles import *
PR = .45
def slerp(a, b, t):
    a, b = nrm(a), nrm(b); c = np.clip(np.sum(a*b, -1, keepdims=True), -1, 1); th = np.arccos(c); st = np.maximum(np.sin(th), 1e-6); return (a*np.sin((1-t)*th)+b*np.sin(t*th))/st
def groups_long(H, stiff=0.):
    """smooth head -> neck_01 -> spine_03 weights by height; stiff keeps more on the head"""
    zh = H.bones['head'][2]-.012; zn = H.bones['neck_01'][2]; zs = zn-.10
    def g(V):
        z = V[:, 2]; h = sm(zn-.02, zh+.015, z); s = 1-sm(zs, zn+.02, z); n = np.clip(1-h-s, 0, 1); h = np.maximum(h, .18*(1-s)); t = h+s+n; return {'head': h/t, 'neck_01': n/t, 'spine_03': s/t}
    return g
def body_gap(H, sh=.026, neck=.007):
    zn = H.bones['neck_01'][2]; return lambda P, s: mix(sh, neck, sm(zn-.015, zn+.045, P[:, 2]-.35*np.maximum(0, np.abs(P[:, 0])-.055)))

def part_shell(H, M, rng, px, gap=.0019, back=.080, nu=24, nv=9, tone=.42):
    """two half shells that meet at the part: strands start gap metres beside the line and fall round the head; behind the crown the halves close"""
    th = np.linspace(.25, np.pi-.12, 90); ph = np.linspace(0, np.pi, 240)
    for g in (1., -1.):
        D0 = np.stack([np.sin(th)[:, None]*np.sin(ph)[None]*g, -np.cos(th)[:, None]*np.ones_like(ph)[None], np.sin(th)[:, None]*np.cos(ph)[None]], -1); sh = D0.reshape(-1, 3)
        def at(t, f): return np.stack([np.sin(t)*np.sin(f), -np.cos(t), np.sin(t)*np.cos(f)], -1)
        s0, s1, ok = [], [], []
        for t in th:
            f = np.concatenate([np.linspace(-.6, .6, 241)*g, np.linspace(.6, np.pi, 200)*g]); f = np.unique(f)[::(1 if g > 0 else -1)]; P = H.at(at(np.full(len(f), t), f)); k = q(H, P); hd = H.H(P); gp = gap*(1-sm(back-.02, back, k[:, 1])*1.4)+.0005*np.sin(P[:, 1]*330)
            m = ((P[:, 0]-H.C[0]-px*H.size)*g > gp) & (hd > .0025) & (np.abs(f) < np.pi-.02); i = np.nonzero(m)[0]; ok.append(len(i) > 8); s0.append(f[i[0]] if len(i) else 0); s1.append(f[i[-1]] if len(i) else 0)
        ok = np.array(ok); a, b = np.nonzero(ok)[0][[0, -1]]; w = np.linspace(a, b, nu).round().astype(int); s0, s1 = np.array(s0)[w], np.array(s1)[w]; u = np.linspace(0, 1, nv)**1.15
        F = s0[:, None]+(s1-s0)[:, None]*u; M.shell(H, at(np.broadcast_to(th[w][:, None], F.shape), F), rng, tone=tone, v1=.62)
def tie_shell(H, M, rng, tie, nu=43, nv=12, tone=.42):
    """one shell of strands combed from the hairline to the tie"""
    ez = nrm(tie-H.C); ex = nrm(np.cross(ez, X)); ey = np.cross(ez, ex); ph = np.linspace(0, 2*np.pi, nu); qa = np.linspace(.03, 3.0, 320); d = lambda f, a: np.cos(a)[..., None]*ez+np.sin(a)[..., None]*(np.cos(f)[..., None]*ex+np.sin(f)[..., None]*ey)
    fg, ag = np.meshgrid(ph, qa, indexing='ij'); P = H.at(d(fg, ag).reshape(-1, 3)); az, el, _ = H.sph(P); m = ((H.H(P) > .0022) & (H.samp(H.Em, az, el) < .0035)).reshape(fg.shape)
    e = np.array([qa[max(1, np.nonzero(~r)[0][0]-1)] if (~r).any() else qa[-1] for r in m]); e = np.minimum(e, np.minimum(np.roll(e[:-1], 1)[np.r_[0:nu-1, 0]], np.roll(e[:-1], -1)[np.r_[0:nu-1, 0]])+.16); e[-1] = e[0]
    u = np.linspace(0, 1, nv); A = e[:, None]*(1-u)+.03*u; M.shell(H, d(np.broadcast_to(ph[:, None], A.shape), A), rng, h=.0027, tone=tone, v1=.6)
def temple_shell(H, M, rng, nu=9, nv=7, tone=.42):
    """sideburn and temple hair combed back over the top of the ear, under the gathered hair"""
    def on(y, z, g):                                       # skull direction through head-relative (y, z) on side g
        r = np.full(y.shape, .085*H.size)
        for _ in range(6): x = np.sqrt(np.maximum(r**2-(y*H.size)**2-(z*H.size)**2, 1e-5)); D = np.stack([g*x, y*H.size, z*H.size], -1); r = np.linalg.norm(H.at(D)-H.C, axis=-1)
        return D
    for g in (1., -1.):
        u = np.linspace(0, 1, nu); z0 = mix(-.014, .050, u); z1 = mix(.0005, .058, u); yf = -.037-.46*(z0+.014)+.0022*np.sin(z0*500)
        t = np.linspace(0, 1, nv); y = np.array(yf)[:, None]*(1-t)+.030*t; z = mix(z0[:, None], z1[:, None], sm(0, 1, np.clip((y-np.array(yf)[:, None])/(-.017-np.array(yf)[:, None]), 0, 1))); M.shell(H, on(y, z, g), rng, h=.0026, tone=tone, v1=.6)
def long_loose(H, M, rng, px, zend, counts, wave, front_z, wid=1., K=12, curl_ends=0., vol=1., ears=True):
    """px part offset, zend(P0)-> height above ground where a strand ends, front_z how far the face framing pieces come forward"""
    H.hairline(front=-.004, corner=-.007, burn=.004)
    base_cap(H, M, rng, tone=.16, rings=9, seg=72, amax=.72); part_shell(H, M, rng, px); k0 = lambda P0: q(H, P0); zc = H.C[2]; pg = lambda P: 1.*((np.abs(k0(P)[:, 0]-px) > .0020) | (k0(P)[:, 1] > .075) | (k0(P)[:, 2] < 0))
    sg = lambda P0: np.where(k0(P0)[:, 0]-px+.0015*np.sin(P0[:, 1]*260) >= 0, 1., -1.)[:, None]
    lit = lambda P0: 1-sm(.001, .018, np.abs(k0(P0)[:, 0]-px))*np.ones(len(P0))
    def L(P): return np.maximum(.05, (P[:, 2]-zend(P))*1.06+.05*sm(.02, .10, q(H, P)[:, 2]))
    def flow(P, s, P0):
        k = q(H, P); g = sg(P0); f = sm(.085, .045, k0(P0)[:, 1])[:, None]; w = sm(.030, .080, np.abs(k[:, 0]-0*px))[:, None]; low = sm(-.02, -.10, k[:, 2])[:, None]
        top = X*g+BACK*.22+FWD*.20*f*(1-s); side = DOWN+BACK*mix(.55, .22, f)*(1-low)+X*g*.06
        d = mix(top, side, w); bk = nrm(away(H, P, WH)*.6+DOWN+BACK*.1+X*g*.15); d = mix(bk, d, f)
        fr = sm(-.012, -.040, k0(P0)[:, 1])[:, None]*sm(-.01, .03, k0(P0)[:, 2])[:, None]                       # face framing: past the cheek and to the front of the shoulder
        tgtx = g*(.086*H.size+.024*(np.abs(np.sin(P0[:, 1:2]*977+P0[:, 2:]*613)))); inwards = np.concatenate([(tgtx-P[:, :1]+H.C[0])*9, (H.C[1]-front_z-P[:, 1:2])*11, np.full((len(P), 1), -1.)], 1); d = mix(d, nrm(inwards), low*fr)
        rest = (1-fr); bx = np.concatenate([(np.clip(P[:, :1], -.066, .066)-P[:, :1])*16, (H.C[1]+.115-P[:, 1:2])*10*np.ones((len(P), 1)), np.full((len(P), 1), -1.)], 1); d = mix(d, nrm(bx), low*rest); return drop(H, P, d)
    def ht(u):
        def h(P, s, P0): f = sm(.04, -.05, k0(P0)[:, 1]); return .0042+u*vol*(.009+.006*f)*mix(.32, 1, sm(.080, .035, q(H, P)[:, 2]))*np.sin(min(1, s*3.2+.12)*1.57)
        return h
    tr = lambda P, s, P0: np.where(H.H(P) > .002, .85, .1); D = lambda P: pg(P)*(H.H(P) > .002)*mix(.55, 1, sm(-.02, .05, q(H, P)[:, 2])); gap = body_gap(H)
    for (u, n, w, ang, ao, kd, camt) in counts:
        layer(H, M, rng, n, D, L, flow, ht(u), w*wid, kd, K=K, ang=ang, clumps=n//5, camt=camt, ao=ao, roll=9, lift0=.25*u, track=tr, inertia=.5, margin=.0036, body=gap, lit=lit, wave=dict(wave, amp=wave['amp']*(.5+.5*u)), var=(.9, 1.05), taper=(.42, .7), spread=.5, clear=True, prog=PR)
    pl = lambda P: pg(P)*(np.abs(k0(P)[:, 0]-px) < .0045)*(H.H(P) > .0005)*(k0(P)[:, 1] < .085)*(k0(P)[:, 2] > 0); w = counts[-1][2]*wid
    layer(H, M, rng, 64, pl, L, flow, ht(.85), w*.95, ('long', 'mid'), K=K, ang=3, clumps=22, camt=.5, ao=(.6, 1), roll=5, lift0=.05, track=tr, inertia=.5, margin=.0036, body=gap, lit=lit, wave=wave, var=(.9, 1.05), taper=(.42, .7), clear=True, prog=PR)
    layer(H, M, rng, 46, lambda P: (np.abs(H.H(P)-.004) < .0035)*(k0(P)[:, 2] > -.01)*(k0(P)[:, 1] < -.01), L, flow, ht(.8), w*.8, ('mid', 'long'), K=K, ang=3, clumps=16, camt=.5, ao=(.7, 1), roll=5, track=tr, inertia=.5, body=gap, wave=wave, var=(.85, 1.05), clear=True, prog=PR)
    flyaways(H, M, rng, 34, lambda P: (H.H(P) > .002)*1., lambda P: np.minimum(L(P)*.7, .16), flow, h=.017, kind=('wisp', 'fine'), width=.016, ang=12, K=9, clear=True)
    hairline_fuzz(H, M, rng, 90, flow, L=.026, zmin=-.01, lift=.004, ang=12); return groups_long(H)

def long_layers(H, M, rng):
    zn = H.bones['neck_01'][2]
    def zend(P): k = q(H, P); f = sm(-.02, -.07, k[:, 1]); r = np.modf(np.abs(np.sin(P[:, 0]*811+P[:, 2]*477))*43)[0]; return zn-mix(.225, .125, f)+.10*r**2.2
    return long_loose(H, M, rng, .010, zend, ((.3, 80, .025, 4, (.35, .62), 'long', .35), (.65, 120, .0175, 5, (.42, .88), 'long', .5), (1., 200, .0118, 7, (.5, 1), ('long', 'long', 'mid'), .6)), dict(amp=.0045, wl=.21, curl=.5), .052, K=12)

def wavy_lob(H, M, rng):
    zn = H.bones['neck_01'][2]
    def zend(P): r = np.modf(np.abs(np.sin(P[:, 0]*811+P[:, 2]*477))*43)[0]; return zn-.050+.040*r
    return long_loose(H, M, rng, -.026, zend, ((.3, 66, .024, 6, (.32, .6), 'long', .35), (.65, 86, .0175, 8, (.38, .86), ('long', 'mid'), .5), (1., 112, .0125, 9, (.46, 1), ('long', 'mid'), .62)), dict(amp=.0085, wl=.105, curl=.8, grow_from=.38), .045, K=16, vol=1.15)

# ---------------------------------------------------------------- gathered hair
def gather(H, M, rng, n, tie, rad, width, h=.004, u=1., kind='long', ao=(.6, .95), K=10, over=.10, ang=0, clumps=0, dens=None, loose=0.):
    """strands combed tightly from the hairline to a tie point (world), passing above the ears"""
    d0 = dens or (lambda P: (H.H(P) > .0040)*mix(1, .55, sm(.02, .06, H.H(P)))); P0 = roots(H, rng, n, lambda P: d0(P)*(1-(np.abs(q(H, P)[:, 1]+.012) < .040)*sm(-.004, -.012, q(H, P)[:, 2]))); a = P0-H.C; td = tie-H.C; N = len(P0); k = q(H, P0)
    up = nrm(a)+Z*(over*sm(.045, .0, k[:, 2])*sm(.02, -.05, k[:, 1]))[:, None]; mid = slerp(up, np.broadcast_to(td, a.shape), .42)+Z*(over*.55*sm(.04, -.02, k[:, 2])*sm(.03, -.05, k[:, 1]))[:, None]; G = np.empty((N, K+1, 3)); ph = rng.uniform(0, 6.28, N); r = rad*np.sqrt(rng.random(N))
    ez = nrm(td); ex = nrm(np.cross(ez, Z)); ey = np.cross(ex, ez); tip = tie+(ex*np.cos(ph)[:, None]+ey*np.sin(ph)[:, None])*r[:, None]
    for i in range(K+1):
        t = (i/K)**1.25; d = slerp(slerp(a, mid, t), slerp(mid, np.broadcast_to(td, a.shape), t), t); az, el, _ = H.sph(H.C+d)
        if i: b = np.exp(-((np.abs(az)-1.72)/.42)**4)*(np.abs(np.arctan2(a[:, 0], -a[:, 1])) < 1.9); lo = .13+.05*rng.random(N); el = mix(el, lo+np.logaddexp(0, (el-lo)/.05)*.05, b); d = H.dirs(az, el)
        hh = np.minimum(.0026, -.001+t*.03)+(u*h+loose*np.sin(t*3.14)*rng.uniform(.3, 1, N))*np.sin(min(1, t*3.8)*1.57); G[:, i] = H.at(d, hh)
        e = sm(.78, 1, t); G[:, i] = mix(G[:, i], tip, e)
    if clumps: G = clump(G, rng, clumps, .35*u, 1.)
    G = collide(H, smooth(G, 1), .0026); M.cards(H, G, rng, width, kind, roll=5, ao=ao, tone=.08, taper=(.38, .55), vrange=(0, .62), spread=.45); return G

def tube(M, path, rad, sides=8, tile=0, tone=1., vper=.16, flat=1., up=None, ao=None, shift=0.):
    """closed tube along path (K,3) with radius per point; hair texture runs along it. flat squashes along the local normal"""
    path = smooth(path[None], 1)[0]; K = len(path); T = nrm(np.gradient(path, axis=0)); u0 = np.array([0, 1., 0]) if up is None else up; U = np.broadcast_to(u0, T.shape); U = nrm(U-T*np.sum(U*T, -1, keepdims=True)); B = np.cross(T, U); rad = np.broadcast_to(rad, (K,))
    th = np.linspace(0, 2*np.pi, sides+1); O = (np.cos(th)[None, :, None]*U[:, None]*flat+np.sin(th)[None, :, None]*B[:, None]); V = path[:, None]+O*rad[:, None, None]; N = nrm(np.cos(th)[None, :, None]*U[:, None]/flat+np.sin(th)[None, :, None]*B[:, None])
    r = np.array(TILES['long'][tile % 4], float); w = r[2]-r[0]; pp = np.abs((np.arange(sides+1)/sides*2) % 2-1); x = (r[0]+w*(.10+.80*pp))/S
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])/vper+shift; v = np.abs((d % 2)-1); y = 1-(r[1]+(r[3]-r[1])*(.08+.40*v))/S
    UV = np.stack([np.broadcast_to(x[None], (K, sides+1)), np.broadcast_to(y[:, None], (K, sides+1))], -1).reshape(-1, 2); a = np.ones(K) if ao is None else ao; edge = .62+.38*np.cos(th)*np.sign(1)
    c = (tone*a[:, None]*np.clip(edge[None], .35, 1)).reshape(-1); C = np.stack([c, c, c, np.ones_like(c)], -1).clip(0, 1); i, j = np.meshgrid(np.arange(K-1), np.arange(sides), indexing='ij'); b = (i*(sides+1)+j).ravel(); F = np.stack([b, b+1, b+sides+2, b+sides+1], -1); M.add(V.reshape(-1, 3), F, UV, N.reshape(-1, 3), C, 0, np.repeat(T, sides+1, 0))

def fall_path(H, start, d0, length, K, gap, grav=.35, body=True):
    P = np.array(start, float)[None]; d = nrm(np.array(d0, float))[None]; out = [P[0]]; ds = length/K
    for k in range(K):
        d = nrm(d+DOWN*grav); P = P+d*ds
        for _ in range(2):
            sd, sn = H.sdf(P); P = P+sn*np.maximum(0, gap-sd)[:, None]
        d = nrm(P-out[-1]); out.append(P[0].copy())
    return np.array(out)

def tail(H, M, rng, n, tie, dirn, length, rad, spread, width, grav=.30, K=11, wave=None, ao=(.5, 1), gap=.020, kind=('long', 'long', 'mid'), clumps=0):
    """free hanging lock bundle from the tie"""
    dirn = nrm(np.array(dirn, float)); ex = nrm(np.cross(dirn, X)); ey = np.cross(dirn, ex); ph = rng.uniform(0, 6.28, n); r = np.sqrt(rng.random(n)); off = ex*(np.cos(ph)*r)[:, None]+ey*(np.sin(ph)*r)[:, None]
    P = tie+off*rad; d = nrm(dirn+off*spread*.4); G = [P]; L = length*rng.uniform(.80, 1.05, n); ds = (L/K)[:, None]; bg = body_gap(H, gap, gap*.6)
    for k in range(K):
        d = nrm(d+DOWN*grav+off*spread*.10); Q = P+d*ds
        for _ in range(2): sd, sn = H.sdf(Q); Q = Q+sn*np.maximum(0, bg(Q, 0)+.008*r*(off@Y > 0)-sd)[:, None]
        d = nrm(Q-P); P = Q; G.append(P)
    G = np.stack(G, 1); G = smooth(G, 1)
    if clumps: G = clump(G, rng, clumps, .5, 1.3)
    if wave: G = waves(H, G, L, rng, **wave)
    c = G.mean(0); Nc = nrm(G-c[None]+Y*.012); M.cards(H, G, rng, width, kind, roll=18, ao=ao, tone=.1, taper=(.7, .7), face=Nc, spread=.4, lit=r**2); return G

def wrap(H, M, rng, c, axis, rad, w=.012, turns=3):
    """a lock of hair wound round the tie, hides the elastic"""
    axis = nrm(np.array(axis, float)); ex = nrm(np.cross(axis, X)); ey = np.cross(axis, ex); t = np.linspace(0, 1, 15*turns); a = t*turns*6.283
    G = (c+ex*(np.cos(a)*rad)[:, None]+ey*(np.sin(a)*rad)[:, None]+axis*((t-.5)*w*1.4)[:, None])[None]; M.cards(H, G, rng, w*.8, 'long', roll=0, ao=(.6, .8), tone=.02, taper=(1, .8), face=nrm(G-c), vrange=(.05, .5))

def face_wisps(H, M, rng, n, L, width=.010, px=0., zmin=.0, zmax=.055, out=.35, wave=None):
    """a few loose strands in front of the ears and at the temples"""
    g = lambda P: np.sign(P[:, :1]-px); d = lambda P: (lambda k, h: ((h > .0005) & (h < .010) & (k[:, 1] < -.015) & (k[:, 2] > zmin) & (k[:, 2] < zmax) & (np.abs(k[:, 0]) > .046))*1.)(q(H, P), H.H(P))
    layer(H, M, rng, n, d, L, lambda P, s, P0: nrm(DOWN+g(P0)*X*out*(1-s*1.3)+BACK*.10), lambda P, s, P0: .004+.012*np.sin(min(1, s*2)*1.57), width, ('wisp', 'fine', 'wisp'), K=14, ang=5, clumps=max(2, n//4), camt=.6, ao=(.7, 1), roll=20, track=lambda P, s, P0: np.where(H.H(P) > 0, .8, .0), body=body_gap(H), wave=wave or dict(amp=.004, wl=.09, curl=.7), var=(.7, 1.1), inertia=.5, clear=True, prog=PR)

def pulled(H, M, rng, tie, rad, n=(170, 190), h=.004, loose=0., cap_tone=.09):
    H.hairline(front=-.003, corner=-.005, burn=.002); base_cap(H, M, rng, tone=cap_tone*1.6, rings=5, seg=80, soft=.010, pole=tuple(tie-H.C), tmin=.68, inner=.006); tie_shell(H, M, rng, tie); temple_shell(H, M, rng)
    gather(H, M, rng, n[0], tie, rad, .021, h=h*.5, u=.6, ao=(.5, .7)); gather(H, M, rng, n[1], tie, rad*1.05, .0155, h=h, kind=('long', 'mid'), ao=(.62, 1), clumps=n[1]//7, loose=loose)
    e = lambda P: ((H.H(P) > -.0005) & (H.H(P) < .0055))*1.; gather(H, M, rng, 98, tie, rad*1.05, .0078, h=h*1.1, kind=('mid', 'mid', 'long'), dens=e, ao=(.8, 1), loose=loose)
    tp = lambda P: (lambda k, h: ((h > .0003) & (k[:, 1] > -.075) & (k[:, 1] < .012) & (k[:, 2] > -.012) & (k[:, 2] < .040) & (np.abs(k[:, 0]) > .040))*1.)(q(H, P), H.H(P)); layer(H, M, rng, 100, tp, .062, lambda P, s, P0: tan(H, P, BACK+Z*(.30+3.*np.clip(.034-q(H, P)[:, 2:3], 0, .05)/.05*sm(-.055, -.012, q(H, P)[:, 1])[:, None])), lambda P, s, P0: .0022+.0030*s, .0115, ('mid', 'long', 'tuft'), K=5, ang=5, ao=(.75, 1), roll=6, taper=(.45, .7), clumps=26, camt=.35, noear=True, inertia=.35)
    td = nrm(tie-H.C); hairline_fuzz(H, M, rng, 110, lambda P, s, P0: tan(H, P, nrm(tie-P)+Z*.5*(q(H, P)[:, 1:2] < 0)), L=.020, lift=.0035, ang=20)
    flyaways(H, M, rng, 22, lambda P: (H.H(P) > .004)*1., .07, lambda P, s, P0: tan(H, P, nrm(tie-P)), h=.010, ang=12, noear=True)

def high_ponytail(H, M, rng):
    s = H.size; tie = H.at(nrm(np.array([0, .80, .62])), .013); ax = nrm(np.array([0, .86, .50])); pulled(H, M, rng, tie, .013, n=(108, 150), h=.005)
    wrap(H, M, rng, tie+ax*.004, ax, .0165, .014)
    b = tie+ax*.010
    for n, sp, w, ao in ((60, .22, .024, (.4, .7)), (80, .42, .019, (.45, 1))): tail(H, M, rng, n, b, ax*.9+Z*.35, .36*s, .012, sp, w, grav=.42, wave=dict(amp=.006, wl=.19, curl=.6), ao=ao, clumps=n//5, K=11)
    face_wisps(H, M, rng, 14, .085, width=.007); return groups_long(H, 0)

def braid(H, M, rng, tie, dirn, length, r0=.0165, r1=.0095, period=.052, gap=.030, side=0., K=70, sides=6, stray=70):
    base = fall_path(H, tie, dirn, length, 26, gap); t = np.linspace(0, 26, K); i = np.minimum(t.astype(int), 25); f = (t-i)[:, None]; c = smooth((base[i]*(1-f)+base[i+1]*f)[None], 9)[0]
    T = nrm(np.gradient(c, axis=0)); out = nrm(Y-T*(T@Y)[:, None]); W = np.cross(T, out); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); u = d/d[-1]; r = mix(r0, r1, u**1.2)*np.where(u < .06, mix(.75, 1, u/.06), 1)
    for s in range(3):
        ph = d/period*6.283/1.+s*2*np.pi/3; x = np.sin(ph)*.92; z = np.sin(2*ph)*.42; p = c+W*(x*r)[:, None]+out*(z*r)[:, None]; tube(M, p, r*.72, sides=sides, tile=s, tone=1., up=None, ao=mix(.62, 1, (z/.42+1)/2), flat=.85, vper=.09, shift=s*.37)
        P = p[None]+out*(r*.62)[None, :, None]; 
    # stray hairs all along the braid
    n = stray; k = rng.integers(3, K-8, n); G = np.stack([c[np.minimum(k+j*2, K-1)]+(W[k]*(rng.uniform(-1, 1, n)*r[k])[:, None]*1.15)*(1+.12*j)+out[k]*(r[k]*(.75+.10*j)*rng.uniform(.6, 1.1, n))[:, None] for j in range(5)], 1); M.cards(H, G, rng, .012, ('swisp', 'fine'), roll=20, ao=(.8, 1), face=np.broadcast_to(out[k][:, None], G.shape))
    return c, r

def long_braid(H, M, rng):
    tie = H.at(nrm(np.array([0, .86, -.30])), .012); pulled(H, M, rng, tie, .015, n=(92, 142), h=.0055, loose=.002)
    c, r = braid(H, M, rng, tie+np.array([0, -.004, .004]), (0, .55, -.9), .36*H.size); e = c[-1]; wrap(H, M, rng, c[-3], c[-1]-c[-6], r[-1]*1.15, .013, 3)
    tail(H, M, rng, 34, c[-2], c[-1]-c[-5], .065, .007, .8, .012, grav=.1, K=5, gap=.026, kind=('chop', 'mid'), ao=(.6, 1)); face_wisps(H, M, rng, 16, .080, width=.007); return groups_long(H)

def coil(H, M, rng, c, ax, R, r, turns, lift, sides=8, m=90, seg=26, tone=1., tilt=0.):
    """bun: a rope of hair coiled flat against the head"""
    ax = nrm(np.array(ax, float)); ex = nrm(np.cross(ax, Z)); ey = np.cross(ex, ax); n = int(seg*turns); t = np.linspace(0, 1, n); a = t*turns*6.283+1.2; rr = mix(R, R*.18, t**.9); hh = lift*(t**1.3)
    p = c+ex*(np.cos(a)*rr)[:, None]+ey*(np.sin(a)*rr)[:, None]+ax*hh[:, None]; rad = r*mix(1, .85, t)*np.minimum(1, .35+t*9)
    for s in range(2):                                       # two strands twisted into the rope
        tw = a*3.1+s*np.pi; T = nrm(np.gradient(p, axis=0)); B = np.cross(T, ax); q2 = p+(ax*np.cos(tw)[:, None]+B*np.sin(tw)[:, None])*(rad*.42)[:, None]; tube(M, q2, rad*.80, sides=sides, tile=s+1, up=ax, vper=.11, tone=tone, ao=mix(.6, 1, (np.cos(tw)+1)/2), shift=s*.4)
    # combed over strands
    k = rng.integers(0, n-9, m); G = np.stack([p[k+2*j]+(ax*np.cos(b0)[:, None]+nrm(p[k+2*j]-c-ax*hh[k+2*j][:, None])*np.sin(b0)[:, None])*(rad[k+2*j]*1.17)[:, None] for b0 in [rng.uniform(-.5, 1.5, m)] for j in range(5)], 1); Nf = nrm(G-(c+ax*lift*.2)); M.cards(H, G, rng, .012, ('mid', 'long', 'fine'), roll=8, ao=(.8, 1), face=Nf, vrange=(.05, .8))

def low_bun(H, M, rng):
    d = nrm(np.array([0, .90, -.42])); tie = H.at(d, .014); ax = nrm(np.array([0, .95, -.22])); pulled(H, M, rng, tie, .022, n=(126, 170), h=.0055, loose=.0015); coil(H, M, rng, tie+ax*.006, ax, .024*H.size, .0145*H.size, 1.9, .013); face_wisps(H, M, rng, 8, .055, width=.006); return groups_long(H)

def half_up(H, M, rng):
    """tara: soft high bun with loose curled strands around the face and nape"""
    d = nrm(np.array([0, .62, .78])); tie = H.at(d, .012); ax = d; pulled(H, M, rng, tie, .022, n=(108, 150), h=.008, loose=.005); coil(H, M, rng, tie+ax*.010, ax, .026*H.size, .0165*H.size, 2.0, .022)
    b = tie+ax*.02; m = 26; th = rng.uniform(0, 6.28, m); ex = nrm(np.cross(ax, X)); ey = np.cross(ax, ex); o = ex*np.cos(th)[:, None]+ey*np.sin(th)[:, None]; G = np.stack([b+o*(.026+.014*np.sin(j/6*2.6))+ax*(-.014+.030*np.sin(j/6*1.9))+np.cross(ax, o)*(.010*j) for j in range(7)], 1); M.cards(H, G, rng, .012, ('swisp', 'mid', 'fine'), roll=30, face=nrm(G-b), ao=(.7, 1))
    face_wisps(H, M, rng, 26, .150, width=.0120, wave=dict(amp=.0060, wl=.062, curl=1.), out=.45); nk = lambda P: ((H.H(P) > .0005) & (H.H(P) < .010) & (q(H, P)[:, 2] < -.045))*1.
    layer(H, M, rng, 16, nk, .055, lambda P, s, P0: DOWN+BACK*.2, lambda P, s, P0: .005, .007, ('swisp', 'fine'), K=6, body=body_gap(H), wave=dict(amp=.004, wl=.04, curl=1.)); return groups_long(H)
STYLES = dict(long_layers=long_layers, wavy_lob=wavy_lob, high_ponytail=high_ponytail, long_braid=long_braid, low_bun=low_bun, half_up=half_up)
