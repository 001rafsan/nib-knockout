"""Loose, blow-dried long hair. One guide surface per side of the part: strands leave an irregular part line upwards, carry crown lift
and side body over the skull, then fall past cheek and shoulder. Every card is a sample of that surface, so nothing crosses or splays."""
from styles import *
from styles_long import groups_long
def cat(P, n):                                             # (N, m, 3) control points -> (N, n, 3) Catmull-Rom, roughly even in arc length
    m = P.shape[1]; Q = np.concatenate([2*P[:, :1]-P[:, 1:2], P, 2*P[:, -1:]-P[:, -2:-1]], 1); t = np.linspace(0, m-1-1e-6, n); i = t.astype(int); f = (t-i)[None, :, None]; a, b, c, d = Q[:, i], Q[:, i+1], Q[:, i+2], Q[:, i+3]
    return .5*(2*b+(c-a)*f+(2*a-5*b+4*c-d)*f**2+(3*b-a-3*c+d)*f**3)
def along(P, s0, s1, K, pw=1.):                            # resample polylines between arc fractions s0..s1 (per strand)
    s, L = arc(P); N, m, _ = P.shape; t = np.asarray(s0)[:, None]+(np.asarray(s1)-np.asarray(s0))[:, None]*np.linspace(0, 1, K+1)[None]**pw; out = np.empty((N, K+1, 3))
    for i in range(N):
        for c in range(3): out[i, :, c] = np.interp(t[i], s[i], P[i, :, c])
    return out, L*(np.asarray(s1)-np.asarray(s0))
FEM = dict(rhea=.0125, zoya=.0112, meher=.0135, naina=.0110, ishita=.0155, ananya=.0140, tara=.0150, pihu=.0120, teacher=.0130)   # hairline lowered by (m), on top of the denser edge
MID = dict(rhea=.0015, zoya=.0020, meher=.0010, ishita=.0070, tara=.0010, teacher=.0035, ananya=.0035)                                   # and raised again in the middle: softly curved, highest at the centre
class Blow:
    """p: px part offset (+ = her left), lift crown height, side body, len front/back below the neck base, phi0 azimuth where the first strand drops, tuck side"""
    def __init__(s, H, px=.028, lift=.030, side=.022, zf=-.17, zb=-.20, phi0=(66, 66), tuck=0, curl=0., back=.050, shoulder=.030, front=.085, zig=.0022, hug=1., front_lift=.7, rise=.17, low=.0):
        s.rise = rise; s.low = low; s.cross = 0.; s.H, s.px, s.lift, s.side, s.zf, s.zb, s.phi0, s.tuck, s.curl, s.back, s.sh, s.front, s.zig, s.hug, s.fl = H, px, lift, side, zf, zb, phi0, tuck, curl, back, shoulder, front, zig, hug, front_lift
        k = H.size; y = np.linspace(-.115, back, 200); s.az = np.linspace(0, np.pi, 90); el = np.linspace(1.35, -.35, 200); A, E = np.meshgrid(s.az, el, indexing='ij'); m = H.samp(H.hd, A, E) > .003; m &= np.cumsum(~m, 1) == 0; s.eh = np.array([el[r.sum()-1] if r.any() else el[0] for r in m]); s.eh = np.convolve(np.r_[[s.eh[0]]*4, s.eh, [s.eh[-1]]*4], np.ones(9)/9, 'valid')   # hairline elevation by azimuth
        P = s.on(np.stack([np.full(200, px), y], 1)); hd = H.H(P); i = np.nonzero(hd > .0085)[0]; s.y0 = y[i[0]] if len(i) else -.08; s.zn = H.bones['neck_01'][2]; s.gap = lambda P: .012+(.024-.012)*(1-sm(s.zn-.01, s.zn+.05, P[..., 2]-.35*np.maximum(0, np.abs(P[..., 0])-.055)))
    def on(s, xy):                                         # skull point above head-relative (x, y)
        k = s.H.size; r = np.full(len(xy), .1*k); x, y = xy[:, 0]*k, xy[:, 1]*k
        for _ in range(8): z = np.sqrt(np.maximum(r**2-x**2-y**2, 1e-6)); D = np.stack([x, y, z], -1); P = s.H.at(D); r = np.linalg.norm(P-s.H.C, axis=-1)
        return P
    def part(s, u):                                        # root line: front hairline -> crown, then the crown point fans out
        v = np.clip(u/.60, 0, 1); y = mix(s.y0, s.back, v); x = s.px*(1-.55*sm(.45, 1, v)); w = s.zig*(np.sin(y*430+1)+.7*np.sin(y*910+2.1))*(1-.3*v); return np.stack([x+w, y], -1), v
    def lines(s, u, g, o, n=60):
        """u 0 front .. 1 back, g side, o 0 skull .. 1 outer surface"""
        H, k = s.H, s.H.size; N = len(u); gi = (g < 0)*1; xy, v = s.part(u); xy[:, 0] -= g*s.cross; xy[:, 0] -= g*.026*sm(.56, .70, u); xy[:, 1] += .010*sm(.56, .70, u)*np.sin(u*57); R = s.on(xy); dR = nrm(R-H.C); tk = (g == s.tuck) if s.tuck else np.zeros(N, bool); f0 = np.radians(np.where(tk, 108, np.where(g > 0, s.phi0[0], s.phi0[1])))
        ph = mix(f0, np.pi*1.03, np.clip(u, 0, 1)**.92); el = np.where(tk, -.10, -.02)-.10*u; D = np.stack([g*np.sin(ph)*np.cos(el), -np.cos(ph)*np.cos(el), np.sin(el)], -1)
        bk = sm(.38, .72, u); pm = np.where(tk, mix(np.radians(82), ph, bk), ph*mix(.80, 1, sm(.35, .75, u))); em = np.where(tk, mix(.52, .74-.20*sm(.3, 1, u), bk), .74-.20*sm(.3, 1, u)); Mx = np.stack([g*np.sin(pm)*np.cos(em), -np.cos(pm)*np.cos(em), np.sin(em)], -1)
        def sl(a, b, t): c = np.clip((a*b).sum(-1, keepdims=True), -1, 1); th = np.arccos(c); q = np.maximum(np.sin(th), 1e-5); return (a*np.sin((1-t)*th)+b*np.sin(t*th))/q
        aR, eR, _ = H.sph(R); aR = np.arctan2((R[:, 0]-H.C[0])*g, -(R[:, 1]-H.C[1])); wf = np.where(tk, .0, 1)*(1-sm(.0, .34, u)); 
        T = np.array([0, .035, .08, .14, .22, .32, .44, .57, .71, .86, 1]); sd = np.where(tk, .30, 1)*s.side*k; skull, body = [], []
        for t in T:
            d = sl(sl(dR, Mx, t), sl(Mx, D, t), t)
            a1 = mix(aR, ph, t**.9); e1 = np.interp(np.abs(a1), s.az, s.eh)+.045+.055*np.exp(-(a1/.75)**2)+s.rise*np.sin(np.pi*np.clip(t/.62, 0, 1))**.8*(1-sm(.75, 1.25, np.abs(a1))); e1 = mix(eR, e1, sm(0, .22, t)); dh = np.stack([g*np.sin(a1)*np.cos(e1), -np.cos(a1)*np.cos(e1), np.sin(e1)], -1); d = nrm(mix(d, dh, (wf*(1-sm(.86, 1, t)*.6))[:, None]))   # front strands follow the hairline
            P = H.at(d); kk = q(H, P); xp = s.px*(1-.55*sm(s.y0*.55+s.back*.45, s.back, kk[:, 1])); dp = np.hypot(kk[:, 0]-xp, np.maximum(0, kk[:, 1]-s.back)); val = .62*(1-sm(s.back-.045, s.back-.002, kk[:, 1]))
            top = s.lift*k*mix(s.fl, 1, sm(-.075, .005, kk[:, 1])); wz = 1-sm(-.030, .046, kk[:, 2]); h = mix(top, np.where(kk[:, 1] > .045, mix(sd, s.side*k, sm(.045, .085, kk[:, 1])), sd), wz)*(1-val*(1-np.sin(np.minimum(1, dp/.017)*1.5708)))   # lift is a field over the skull, so both sides agree at the crown
            ed = sm(-.002, .026, H.H(P)); h = h*mix(1, .16+.84*ed, sm(-.030, -.055, kk[:, 1]))+.0040*sm(.040, .070, kk[:, 2])*sm(.004, .022, H.H(P))/np.maximum(o, .5); skull.append(P); body.append(P+nrm(d)*(h*o)[:, None])
        A = body[-1]; r = np.linalg.norm(A[:, :2]-H.C[:2], axis=1); zn = s.zn; zA = A[:, 2]; fr = 1-sm(np.radians(116), np.radians(125), ph); cy = H.C[1]+.030*k; thick = .016*k*(o-1)
        # chin level: hugs the neck a little; shoulder level: forward of the shoulder or down the back; then the ends
        ang = ph; rad = mix(.084, .098, fr)*k*s.hug+thick; z1 = mix(zA, zn, .52); P1 = np.stack([H.C[0]+g*np.sin(ang)*rad, cy*0+H.C[1]+mix(.022, .004, fr)*k-np.cos(ang)*rad*mix(.95, .80, fr), z1], -1)
        x2 = mix(np.abs(np.sin(ang))*.092, .056+s.low+.050*np.where(tk, sm(.0, .16, u), sm(.0, .46, u)), fr)*k; y2 = mix(H.C[1]+(.100+.014*np.abs(np.cos(ang)))*k, H.C[1]-s.front*k*mix(.45, .85, 1-u), fr); P2 = np.stack([H.C[0]+g*x2, y2+thick*np.where(fr > .5, -1, 1), np.full(N, zn+.004)], -1)
        ze = zn+mix(s.zb, s.zf, fr); x3 = x2*mix(.86, .92, fr)*(1-.35*s.curl); y3 = y2+mix(.018, -.028, fr)*k; P3 = np.stack([H.C[0]+g*x3, y3+thick*np.where(fr > .5, -1, 1), mix(P2[:, 2], ze, .55)], -1); P4 = np.stack([H.C[0]+g*x3*mix(.95, .90, fr)*(1-.25*s.curl), y3+mix(-.006, .004, fr)*k, ze], -1)
        if s.zf > -.07: P3 = mix(P2, P4, .5)                # lobs stop at the shoulder
        C = np.stack(body+[P1, P2, P3, P4], 1); G = cat(C, n)
        for _ in range(2):
            sh = G.shape; Q = G.reshape(-1, 3); sdv, sn = H.sdf(Q); low = Q[:, 2] < H.C[2]-.03*k; need = np.where(low, s.gap(Q)*np.tile(.55+.45*np.minimum(1, np.repeat(o, n)), 1), .0022); G = (Q+sn*np.maximum(0, need-sdv)[:, None]).reshape(sh); G[:, 20:-1] = G[:, 20:-1]*.5+(G[:, 19:-2]+G[:, 21:])*.25
        return G
    def free(s, u, g):                                     # no card hangs exactly on top of the shoulder: it goes in front or behind
        f0 = np.where((g == s.tuck) & (s.tuck != 0), 108., np.where(g > 0, s.phi0[0], s.phi0[1])); f = lambda x: mix(f0, 180*1.03, np.clip(x, 0, 1)**.92); a = f(u); hit = (a > 113) & (a < 128) & (f0 < 113); inv = lambda a: ((a-f0)/(185.4-f0))**(1/.92)
        return np.where(hit, np.where(a < 120, inv(np.maximum(f0+1, a-14.)), inv(a+11.)), u)
    def waves(s, G, L, u, g, wv, grow, rng, jitter=.45):
        amp, wl, cu = wv; amp = np.where((g == s.tuck) & (s.tuck != 0), amp*.62, amp); ph = 2.4*np.sin(u*8.+g)+5.*u+g*1.1+rng.normal(0, jitter, len(u)); return waves(s.H, G, np.maximum(L, .05), rng, amp, wl*rng.uniform(.9, 1.12, len(u)), curl=cu, grow_from=grow, phase_seed=ph)
def root_in(H, G, s, run=.034, depth=.0012):               # strands emerge from the skull instead of hovering
    d = G-H.C; base = H.at(d.reshape(-1, 3)).reshape(G.shape)-nrm(d)*depth; a, L = arc(G); m = np.clip(a*L[:, None]/run, 0, 1); m = np.sin(m*1.5708)**.9; on = np.asarray(s)[:, None, None]; return np.where(on, mix(base, G, m[..., None]), G)
def push(H, G, m=.0022):
    sh = G.shape; Q = G[:, 1:].reshape(-1, 3); sd, sn = H.sdf(Q); G[:, 1:] = (Q+sn*np.maximum(0, m-sd)[:, None]).reshape(sh[0], sh[1]-1, 3); return G
def noise(P, f=1.): return (np.sin(P[:, 0]*610*f+1.7*np.sin(P[:, 2]*390*f))+np.sin(P[:, 2]*820*f+P[:, 0]*230*f+2)+np.sin(P[:, 1]*700*f+P[:, 2]*300*f))/3
def soft_cap(H, M, rng, tone=.10, band=.0165, seg=80, rings=16, pole=None):
    """scalp tint: solid under the hair, fades out over 1.5 to 2 cm at the hairline, edge broken by noise"""
    cap(H, M, rng, h=.0010, dens=lambda P, hd: np.clip(sm(-.002, band, hd+.0060*noise(P)), 0, 1)**1.35, tone=tone, rings=rings, seg=seg, pole=WH if pole is None else pole)
def baby(H, M, rng, n, grow_dir, L=(.010, .028), width=.0065, lo=-.0050, hi=.010, down=.30, zmin=-.02, a=.9, lift=.0035):
    """fine blended hairs that break the hairline; grow_dir(P) is the way the hair above them is combed"""
    P0 = roots(H, rng, n, lambda P: ((H.H(P) > lo) & (H.H(P) < hi) & (q(H, P)[:, 2] > zmin) & (q(H, P)[:, 1] < .0))*np.clip(1-np.abs(H.H(P)-.002)/.012, .15, 1)); N = len(P0); Ln = rng.uniform(*L, N)*mix(.55, 1, rng.random(N)); g = nrm(grow_dir(P0)); fall = (rng.random(N) < down)[:, None]
    d0 = nrm(np.where(fall, nrm(g*-.25+DOWN*.9+X*rng.normal(0, .5, N)[:, None]), g)); bend = np.radians(rng.normal(0, 26, N))
    G = grow(H, P0, Ln, lambda P, s, k: rot(H, P, nrm(tan(H, P, d0*(1-.5*s)+g*.5*s+DOWN*.10*s)), bend*(1-.4*s)), lambda P, s: .0006+lift*s*s, K=3, margin=.0005, root_in=.0004)
    M.cards(H, G, rng, width, 'baby', roll=12, ao=(.8, 1), tone=.12, taper=(.7, .9), spread=.1, mat=2, alpha=np.full((N, 1), a)*rng.uniform(.55, 1, (N, 1)))
def temple(H, M, rng, n, L=(.018, .036), width=.009, back=.55):
    """soft wisps in front of the ear"""
    P0 = roots(H, rng, n, lambda P: (lambda k, h: ((h > -.002) & (h < .012) & (k[:, 2] < .030) & (k[:, 2] > -.022) & (k[:, 1] < -.018))*1.)(q(H, P), H.H(P))); N = len(P0); b = rng.normal(0, .25, N)[:, None]
    G = grow(H, P0, rng.uniform(*L, N), lambda P, s, k: tan(H, P, DOWN+Y*(back*(1-s)+b)), lambda P, s: .0008+.004*s, K=4, margin=.0006, root_in=.0004); M.cards(H, G, rng, width, ('baby', 'swisp'), roll=14, ao=(.75, 1), taper=(.6, .8), spread=.1, mat=2, alpha=rng.uniform(.45, .9, (N, 1)))
def lock(H, M, rng, B, u, g, wv, grow, R=.021, s0=.30, K=14, o=.80, tone=.86, s1=.84):
    """one solid, soft mass of hair (3 to 5 cm wide) inside the strands: nothing shows through it"""
    un = np.array([u]); gn = np.array([g]); G = B.lines(un, gn, np.array([o])); G, L = along(G, np.array([s0]), np.array([s1]), K, 1.); G = B.waves(G, L+.12, un, gn, (wv[0]*.5, wv[1], wv[2]*.4), grow*.4, rng, 0.)[0]; t = np.linspace(0, 1, K+1); ax = H.C+np.array([0, .02, 0]); up = G-ax; up[:, 2] = 0; r = R*np.interp(t, [0, .14, .55, .85, 1], [.45, 1, 1.05, .80, .30]); tube(M, G, r, sides=7, tile=int(rng.integers(4)), tone=tone, vper=.40, flat=.42, up=nrm(up))
def temples(H, M, rng, sides=(1., -1.), nu=10, nv=8, n=34, tone=.78, lift=.0045):
    """temple and sideburn hair combed back over the top of the ear: a closed layer with strands on it, rooted on the hairline"""
    def on(y, z, g):
        r = np.full(y.shape, .085*H.size)
        for _ in range(6): x = np.sqrt(np.maximum(r**2-(y*H.size)**2-(z*H.size)**2, 1e-5)); D = np.stack([g*x, y*H.size, z*H.size], -1); r = np.linalg.norm(H.at(D)-H.C, axis=-1)
        return D
    ys = np.linspace(-.100, -.012, 120)
    def rows(u, g, nv, e0):
        z0 = mix(-.0155, .050, u); z1 = mix(-.0010, .066, u); yf = np.array([(lambda h: ys[np.nonzero(h > e0)[0][0]] if (h > e0).any() else -.03)(H.H(H.at(on(ys, np.full(120, z), g)))) for z in z0])
        t = np.linspace(0, 1, nv)[None]; y = yf[:, None]*(1-t)+.038*t; z = mix(z0[:, None], z1[:, None], sm(0, 1, np.clip((y-yf[:, None])/np.maximum(.006, -.011-yf[:, None]), 0, 1))); return on(y, z, g), t
    for g in sides:
        D, t = rows(np.linspace(0, 1, nu), g, nv, .0022); P = H.at(D.reshape(-1, 3)).reshape(D.shape); h = .0022+lift*np.sin(np.minimum(1, t*2.2)*1.57); G = P+nrm(D)*h[..., None]; G = push(H, G, .0022); sheet(M, H, G, rng, tone, fade=.12)
        D, t = rows(rng.random(n), g, 7, .0002); o = rng.uniform(.9, 1.7, (n, 1)); P = H.at(D.reshape(-1, 3)).reshape(D.shape); G = P+nrm(D)*(.0004+(.0026+lift*o)*np.sin(np.minimum(1, t*2.4)*1.57))[..., None]; G = push(H, G, .0012); M.cards(H, G, rng, .0115, ('edge', 'mid', 'mid'), roll=6, ao=(.88, 1), tone=.10, taper=(.6, .8), spread=.25, lit=np.ones(n), alpha=np.array([[.55, 1, 1, 1, 1, .9, .3]]))
def off_brow(H, G):                                       # False for strands that would lie across the forehead
    P = G[:, 1:]; return ~((H.H(P.reshape(-1, 3)).reshape(P.shape[:2]) < -.0015) & (q(H, P)[..., 1] < -.066) & (q(H, P)[..., 2] > .02)).any(1)
def tendrils(H, M, rng, L=(.095, .125), wv=(.0050, .075, 1.), n=2, width=.0062, at=((-.060, .034), (-.046, .020))):
    """one or two thin loose strands at each temple, softly waved, falling to the cheekbone"""
    for g in (1., -1.):
        for j in range(n):
            y, z = at[j]; ys = np.linspace(y-.03, y+.05, 80)*H.size; r = np.full(80, .085*H.size)
            for _ in range(6): x = np.sqrt(np.maximum(r**2-ys**2-(z*H.size)**2, 1e-5)); D = np.stack([g*x, ys, np.full(80, z*H.size)], -1); r = np.linalg.norm(H.at(D)-H.C, axis=-1)
            P = H.at(D); hd = H.H(P); i = np.nonzero(hd > .009)[0]; p = P[i[0] if len(i) else 40]; m = 5; P0 = H.at(p+rng.normal(0, .0018, (m, 3))-H.C); Ln = rng.uniform(*L)*(1-.22*j)*rng.uniform(.70, 1, m)
            G = grow(H, P0, Ln, lambda P, s, k: nrm(DOWN+X*g*.42*(1-s*1.9)+FWD*.30*(1-s*2.2)), lambda P, s: .003+.013*np.sin(min(1, s*1.6)*1.57), K=14, track=lambda P, s: np.where(H.H(P) > 0, .7, 0.), inertia=.55); G = clump(G, rng, 1, .35, 1.); G = waves(H, G, Ln, rng, *wv, grow_from=.15, phase_seed=np.full(m, rng.uniform(0, 6.28))+rng.normal(0, .32, m)); M.cards(H, push(H, G), rng, width, ('wisp', 'swisp', 'fine'), roll=16, ao=(.9, 1), taper=(.5, .35), mat=2, lit=np.ones(m), alpha=np.interp(np.linspace(0, 1, 15), [0, .16, .6, 1], [0, 1, 1, .08])[None]*rng.uniform(.85, 1, (m, 1)))
def loose(H, M, rng, B, cards, wv, grow=.32, K=14, shell=(26, 13, .60), hairline=150, hw=.0085, nbaby=150, ntemple=26, fly=36, frame=8, wjit=.45, ends=(.74, 1.), kinds=None, tone=.80, edge=26, locks_=((.045, .020), (.125, .022), (.215, .022))):
    """cards: rows of (n, o range, width, kinds, ao, start range)"""
    soft_cap(H, M, rng); nu, nk, so = shell
    if B.tuck: temples(H, M, rng, (B.tuck,))
    for g in (1., -1.):
        for u, R in locks_: lock(H, M, rng, B, u*.30 if g == B.tuck else u, g, wv, grow, R*(1.05 if g == B.tuck else 1), s0=.42 if g == B.tuck else .26, o=.86)
    for g in (1., -1.):                                    # body of the hair: an opaque sheet of strands under the cards
        u = np.linspace(.004, 1, nu); B.cross = .0032; G = B.lines(u, np.full(nu, g), np.full(nu, so)); B.cross = 0.; G, L = along(G, np.zeros(nu), np.full(nu, .955), nk, 1.); G = B.waves(G, L, u, np.full(nu, g), (wv[0]*(.7 if wv[1] > .09 else .35), wv[1], wv[2]), grow, rng, 0.); G = push(H, G, .0030); G[:, 0] = np.where((u < .55)[:, None], H.at(G[:, 0]-H.C, .0012), G[:, 0]); sheet(M, H, G, rng, tone, fade=-.055)
    for (n, o, w, kd, ao, st) in cards:
        u = (np.arange(n)+rng.random(n))/n; g = np.where(rng.random(n) < .5, 1., -1.); oo = rng.uniform(*o, n); u = B.free(u, g); G = B.lines(u, g, oo); s0 = np.where(rng.random(n) < .5, 0, rng.uniform(*st, n)); s1 = rng.uniform(*ends, n); G, L = along(G, s0, s1, K, 1.22); G = root_in(H, G, (u < .56) & (s0 == 0), .022); G = clump(G, rng, n//4, .30, 1.4); G = smooth(G, 2); G = B.waves(G, L, u, g, wv, grow, rng, wjit); G = push(H, G)
        M.cards(H, G, rng, w, kd, roll=8, ao=ao, tone=.10, taper=(.55, .95), spread=.28, lit=np.zeros(n), alpha=np.interp(np.linspace(0, 1, K+1), [0, .10, .90, 1], [0, 1, 1, .45])[None])
    # hairline: rooted on the line itself, lifted back into the nearest guide
    ug = np.linspace(0, .75, 34); S = [B.lines(ug, np.full(34, g), np.full(34, .9)) for g in (1., -1.)]; Sg = np.concatenate(S); base = H.at((Sg[:, :18]-H.C).reshape(-1, 3)).reshape(-1, 18, 3)
    P0 = roots(H, rng, hairline, lambda P: ((H.H(P) > -.0005) & (H.H(P) < .016) & (q(H, P)[:, 2] > -.008) & (q(H, P)[:, 1] < .004))*np.clip(1.15-H.H(P)/.018, .2, 1)); N = len(P0); gi = np.empty(N, int); si = np.empty(N, int)
    sidep = np.where((P0[:, 0]-H.C[0])/H.size > B.px, 0, 1)
    for i in range(N): d = np.linalg.norm(base[sidep[i]*34:(sidep[i]+1)*34, 1:16]-P0[i], axis=2); a, b = np.unravel_index(np.argmin(d), d.shape); gi[i], si[i] = sidep[i]*34+a, b+1
    ok = np.linalg.norm(base[gi, si]-P0, axis=1) < .034; P0, gi, si = P0[ok], gi[ok], si[ok]; N = len(P0); G = Sg[gi]; s, L = arc(G); s0 = s[np.arange(N), si]; G2, L2 = along(G, s0, np.minimum(1, s0+rng.uniform(.42, .80, N)), 8, 1.15); a, l = arc(G2); D = (P0-nrm(P0-H.C)*.0008)-G2[:, 0]; dec = np.exp(-(a*l[:, None]/.034)**1.25)[..., None]; G2 = G2+D[:, None]*dec; G2 += nrm(G2-H.C)*(.005*np.sin(np.clip(a*l[:, None]/.05, 0, 1)*np.pi))[..., None]
    uu = ug[gi % 34]; tuckd = (np.where(gi < 34, 1., -1.) == B.tuck) & (B.tuck != 0); kq = q(H, P0); keep = tuckd | (kq[:, 2] > .036) | (kq[:, 1] < -.078)   # at the covered temple these would stick out sideways
    gg = np.where(gi < 34, 1., -1.); G2 = push(H, G2, .0014); G2, L2, uu, gg = G2[keep], L2[keep], uu[keep], gg[keep]; N = len(G2); G2 = B.waves(G2, L2, uu, gg, (min(wv[0]*.9, .0055), wv[1], wv[2]*.5), grow+.15, rng, .3); G2 = push(H, G2, .0014); ok = off_brow(H, G2); G2 = G2[ok]; N = len(G2); M.cards(H, G2, rng, hw, ('edge', 'edge', 'mid'), roll=8, ao=(.78, 1), tone=.10, taper=(.55, .8), spread=.25, lit=np.ones(N), alpha=np.interp(np.linspace(0, 1, G2.shape[1]), [0, .16, .85, 1], [.05, .85, 1, .5])[None]*rng.uniform(.75, 1, (N, 1)))
    near = lambda P: (lambda i: nrm(np.where((P[:, 0]-H.C[0] > B.px*H.size)[:, None], X, -X)*.75+BACK*.55+UP*.35))(0)
    baby(H, M, rng, nbaby, near); temple(H, M, rng, ntemple)
    ne = edge; u = rng.uniform(0, .07, ne); g = np.where(np.arange(ne) % 2, 1., -1.); G = B.lines(u, g, rng.uniform(.72, 1.08, ne)); G, L = along(G, rng.uniform(.0, .22, ne), rng.uniform(.6, .98, ne), K, 1.15); a = arc(G)[0]; G = G+(FWD*.8+X*g[:, None]*-.35)[:, None]*(rng.uniform(-.004, .005, ne)[:, None]*sm(.05, .45, a))[..., None]; G = root_in(H, G, np.ones(ne, bool)); G = B.waves(G, L, u, g, (wv[0]*.6, wv[1], wv[2]*.4), grow+.18, rng, .5); M.cards(H, push(H, G), rng, .0085, ('long', 'mid'), roll=14, ao=(.9, 1), taper=(.5, .7), spread=.25, lit=np.zeros(ne), alpha=np.interp(np.linspace(0, 1, K+1), [0, .1, .7, 1], [0, 1, .9, .2])[None])   # breaks the line beside the cheek
    if frame:                                              # a few loose pieces at the cheek
        u = rng.uniform(.0, .05, frame); g = np.where(np.arange(frame) % 2, 1., -1.); g = np.where(g == B.tuck, -g, g) if B.tuck else g; G = B.lines(u, g, rng.uniform(.94, 1.03, frame)); G, L = along(G, rng.uniform(0, .05, frame), rng.uniform(.55, .85, frame), K, .95); G = root_in(H, G, np.ones(frame, bool)); G = B.waves(G, L, u, g, (wv[0]*.95, wv[1]*.95, wv[2]*.6), grow+.22, rng, .5); M.cards(H, push(H, G), rng, .011, ('wisp', 'mid'), roll=12, ao=(.8, 1), taper=(.6, .6))
    if fly:                                                # soft halo
        u = rng.random(fly); g = np.where(rng.random(fly) < .5, 1., -1.); G = B.lines(u, g, rng.uniform(1.01, 1.09, fly)); s0 = rng.uniform(0, .45, fly); G, L = along(G, s0, s0+rng.uniform(.2, .5, fly), 14); G = smooth(G, 8); G = root_in(H, G, np.ones(fly, bool), .03); G = B.waves(G, L, u, g, (wv[0]*.8+.002, .10, .6), 0, rng, 2.); M.cards(H, push(H, G), rng, .012, ('fine', 'wisp'), roll=30, ao=(.9, 1), mat=2, alpha=rng.uniform(.5, .95, (fly, 1)))
def stud(H, M, g, r=.0024):
    """small gold ear stud on the lobe (material metal_stud)"""
    V = H.body_v; e = (V[H.idx(12002)]+V[H.idx(7577)])/2; D0 = V-H.C; a, l, rr = H.sph(V); out = (rr-H.samp(H.Rm, a, l) > .004) & (V[:, 0]*1. > .05) & (np.abs(V[:, 1]-e[1]) < .032) & (V[:, 2] < e[2]+.02) & (V[:, 2] > e[2]-.075); L = V[out]; z0 = L[:, 2].min(); c = L[L[:, 2] < z0+.008]; p = c[np.argmax(c[:, 0]-.3*np.abs(c[:, 2]-z0-.005))]*np.array([g, 1, 1]); ax = nrm(np.array([g*1., -.35, 0]))
    a = np.linspace(0, np.pi*.55, 5); b = np.linspace(0, 2*np.pi, 11); ex = nrm(np.cross(ax, Z)); ey = np.cross(ax, ex); D = np.cos(a)[:, None, None]*ax+np.sin(a)[:, None, None]*(np.cos(b)[None, :, None]*ex+np.sin(b)[None, :, None]*ey); P = p+D*r+ax*.0004; i, j = np.meshgrid(np.arange(4), np.arange(10), indexing='ij'); k = (i*11+j).ravel(); n = P.size//3
    M.add(P.reshape(-1, 3), np.stack([k, k+11, k+12, k+1], -1), np.zeros((n, 2)), D.reshape(-1, 3), np.ones((n, 4)), 3)
def sheet(M, H, G, rng, tone=.5, e=.10, fade=0., root=.62):
    """neighbouring guides joined into an opaque strip of strands"""
    nu, nv = G.shape[:2]; r = np.array(TILES['long'], float); T = nrm(np.gradient(G, axis=1)); W = np.gradient(G, axis=0); Nn = nrm(np.cross(T, W)); out = nrm(G-(H.C+np.stack([np.zeros(G.shape[:2]), np.zeros(G.shape[:2]), np.minimum(0, G[..., 2]-H.C[2])], -1))); Nn = Nn*np.sign((Nn*out).sum(-1, keepdims=True)+1e-9); Nn = nrm(Nn*.5+out*.5); L = arc(G)[1]
    wd = np.linalg.norm(np.diff(G, axis=0), axis=2); al = np.minimum.accumulate(1-sm(.034, .050, wd)*(G[:-1, :, 2] < H.C[2]-.06), axis=1)   # strips that spread over the shoulder dissolve instead of showing slits
    for i in range(nu-1):
        R = r[rng.integers(4)]; a, c = R[0]+(R[2]-R[0])*e, R[2]-(R[2]-R[0])*e; (a, c) = (a, c) if rng.random() < .5 else (c, a); a = (R[0] if a < c else R[2]) if i == 0 else a; vv = .02+.74*np.linspace(0, 1, nv); y = 1-(R[1]+(R[3]-R[1])*vv)/S; t = tone*rng.normal(1, .06)*mix(root, 1, sm(0, .08, np.linspace(0, 1, nv))); V = np.concatenate([G[i], G[i+1]]); U = np.concatenate([np.stack([np.full(nv, x/S), y], -1) for x in (a, c)]); b = np.arange(nv-1)
        C = np.tile(np.stack([t, t, t, al[i]*mix(1, .35, sm(.86, 1, np.linspace(0, 1, nv)))*(np.clip(np.linspace(0, 1, nv)/abs(fade), 0, 1) if fade > 0 or (fade < 0 and G[i, 0, 1] < H.C[1]-.045*H.size) else 1)], -1), (2, 1)); M.add(V, np.stack([b, b+1, b+nv+1, b+nv], -1), U, np.concatenate([Nn[i], Nn[i+1]]), C, 0, np.concatenate([T[i], T[i+1]]))

# ------------------------------------------------------------------------------------------------ the people
def soft_waves(H, M, rng):
    """rhea: deep side part, long soft waves to mid chest, one side tucked behind the ear"""
    H.hairline(fem=FEM[H.cid], mid=MID.get(H.cid, .005)); B = Blow(H, px=.032, lift=.023, side=.040, zf=-.235, zb=-.26, phi0=(62, 57), tuck=1., front=.092, hug=1.24, low=.012)
    loose(H, M, rng, B, ((64, (.86, .94), .022, 'long', (.80, .88), (.02, .30)), (86, (.92, 1.), .019, ('long', 'long', 'mid'), (.86, .94), (.02, .40)), (90, (.96, 1.06), .0150, ('long', 'mid'), (.95, 1), (.02, .45))), (.0190, .165, .60), grow=.24, K=17, shell=(29, 18, .88), hairline=230, nbaby=300, fly=26, frame=0, edge=12, locks_=((.035, .021), (.095, .022), (.165, .022), (.24, .022)), ends=(.88, 1.)); tendrils(H, M, rng)
    stud(H, M, 1.); return groups_long(H)
def sleek_side(H, M, rng):
    """zoya: sleek and full, side part, ends turn in"""
    H.hairline(fem=FEM[H.cid], mid=MID.get(H.cid, .005)); B = Blow(H, px=-.026, lift=.020, side=.040, zf=-.17, zb=-.20, phi0=(58, 60), curl=.8, front=.080, hug=1.12, low=.008)
    loose(H, M, rng, B, ((72, (.86, .94), .022, 'long', (.80, .88), (.02, .3)), (104, (.92, 1.), .015, ('long', 'long', 'mid'), (.86, .94), (.02, .4)), (96, (.96, 1.04), .013, ('long', 'mid'), (.95, 1), (.02, .4))), (.0030, .26, .4), grow=.4, K=12, shell=(24, 14, .88), hairline=180, nbaby=220, fly=18, frame=0, edge=14, ends=(.88, 1.)); tendrils(H, M, rng, (.085, .11), (.0025, .10, .6), n=1)
    return groups_long(H)
def full_lob(H, M, rng):
    """meher: full wavy lob"""
    H.hairline(fem=FEM[H.cid], mid=MID.get(H.cid, .005)); B = Blow(H, px=.024, lift=.023, side=.038, zf=-.038, zb=-.036, phi0=(58, 60), front=.055, hug=1.26)
    loose(H, M, rng, B, ((68, (.86, .94), .022, 'long', (.80, .88), (.02, .3)), (92, (.92, 1.), .015, ('long', 'mid'), (.86, .94), (.02, .4)), (84, (.96, 1.06), .013, ('long', 'mid'), (.95, 1), (.02, .4))), (.0115, .110, .7), grow=.34, K=15, shell=(24, 14, .88), hairline=180, nbaby=220, fly=18, frame=0, edge=12, ends=(.84, 1.), wjit=.6); tendrils(H, M, rng, (.08, .10), n=1)
    return groups_long(H)

# ------------------------------------------------------------------------------------------------ gathered hair
from styles_long import braid, coil, tail, wrap, slerp, body_gap, fall_path, tube
class Gather:
    """hair combed from the hairline to a tie with lift over the crown; g/px: only the hair on side g of a part at px"""
    def __init__(s, H, tie, lift=.018, side=.006, g=0, px=0., over=.10, sag=0.): s.H, s.tie, s.lift, s.side, s.g, s.px, s.over, s.sag = H, tie, lift, side, g, px, over, sag
    def mine(s, P): return np.ones(len(P), bool) if not s.g else (q(s.H, P)[:, 0]-s.px-.0022*np.sin(P[:, 1]*430+1)-.0014*np.sin(P[:, 1]*910))*s.g > 0
    def path(s, P0, o, n=30, rad=.010, rng=None):
        H = s.H; a = P0-H.C; td = np.broadcast_to(s.tie-H.C, a.shape); N = len(P0); k = q(H, P0); o = np.broadcast_to(o, N); up = nrm(a)+Z*(s.over*sm(.045, .0, k[:, 2])*sm(.02, -.05, k[:, 1]))[:, None]; mid = slerp(up, td, .42)+Z*(s.over*.55*sm(.04, -.02, k[:, 2])*sm(.03, -.05, k[:, 1]))[:, None]; G = np.empty((N, n, 3)); mid = mid if not s.g else mid+Z*(.42*sm(-.02, -.07, k[:, 1])*sm(.0, .05, k[:, 2]))[:, None]
        th = rng.uniform(0, 6.28, N) if rng is not None else np.linspace(0, 6.28, N); ez = nrm(s.tie-H.C); ex = nrm(np.cross(ez, Z)); ey = np.cross(ex, ez); tip = s.tie+(ex*np.cos(th)[:, None]+ey*np.sin(th)[:, None])*(rad*np.sqrt(np.clip(o, 0, 1)))[:, None]; front = np.abs(np.arctan2(a[:, 0], -a[:, 1])) < 1.9
        for i in range(n):
            t = (i/(n-1))**1.12; d = slerp(slerp(a, mid, t), slerp(mid, td, t), t); az, el, _ = H.sph(H.C+d); b = np.exp(-((np.abs(az)-1.72)/.42)**4)*front*sm(0, .12, t); lo = .14+.03*np.sin(th*3); el = mix(el, lo+np.logaddexp(0, (el-lo)/.05)*.05, b); d = H.dirs(az, el); P = H.at(d); kk = q(H, P)
            h = mix(s.side, s.lift*mix(.62, 1, sm(-.085, -.02, kk[:, 1])), sm(.012, .075, kk[:, 2]))*H.size*np.sin(min(1, t*5+.06)*1.5708)
            if s.g: h = h*mix(.35, 1, sm(.001, .017, np.abs(kk[:, 0]-s.px)))
            G[:, i] = mix(P+nrm(d)*(h*o+(.0056 if s.g else .0012+.0042*sm(-.030, -.062, kk[:, 1])*sm(.044, .024, np.abs(kk[:, 0]))))[:, None], tip, sm(.80, 1, t))
        return G
    def ring(s, nu):                                       # hairline (or part) points around the tie
        H = s.H; ez = nrm(s.tie-H.C); ex = nrm(np.cross(ez, X)); ey = np.cross(ez, ex); ph = np.linspace(0, 2*np.pi, nu); qa = np.linspace(.05, 3.05, 320); fg, ag = np.meshgrid(ph, qa, indexing='ij'); D = np.cos(ag)[..., None]*ez+np.sin(ag)[..., None]*(np.cos(fg)[..., None]*ex+np.sin(fg)[..., None]*ey); P = H.at(D.reshape(-1, 3)); az, el, _ = H.sph(P); m = ((H.H(P) > .0050+.0014*np.sin(P[:, 0]*900)) & (H.samp(H.Em, az, el) < .0035) & s.mine(P)).reshape(fg.shape)
        e = np.array([max(1, np.nonzero(~r)[0][0]-1) if (~r).any() else 319 for r in m]); e[-1] = e[0]; return P.reshape(*fg.shape, 3)[np.arange(nu), e]
def on_head(H, Q):                                         # strands that would cut across the forehead or cheek are left out
    P = Q[:, 1:]; bad = (H.H(P.reshape(-1, 3)).reshape(P.shape[:2]) < -.0010) & (q(H, P)[..., 1] < -.014); return ~bad.any(1)
def gathered(H, M, rng, G, cards, shell=(40, 11, .82), hairline=130, rad=.012, fly=26, nbaby=0, temple_n=0, loose_=0., K=11, tone=.74):
    R = G.ring(shell[0]); S = G.path(R, shell[2], 34, rad*.8); S = along(S, np.zeros(len(R)), np.full(len(R), 1.), shell[1], .9)[0]; sheet(M, H, S, rng, tone, fade=.07, root=.95 if G.g else .88)
    if G.g:                                                # hair that starts along the part itself
        y = np.linspace(-.105, .085, 90); k = H.size; X0 = np.stack([np.full(90, (G.px-G.g*.0025)*k), y*k], 1); rr = np.full(90, .1)
        for _ in range(8): D = np.column_stack([X0, np.sqrt(np.maximum(rr**2-(X0**2).sum(1), 1e-6))]); Pp = H.at(D); rr = np.linalg.norm(Pp-H.C, axis=1)
        ok = np.nonzero(H.H(Pp) > .0035)[0]; Pp = Pp[np.linspace(ok[0], ok[-1], 17).astype(int)]; S = G.path(Pp, np.full(17, shell[2]+.03), 34, rad*.8); S = along(S, np.zeros(17), np.ones(17), shell[1]+1, .9)[0]; S = push(H, S, .0026); sheet(M, H, S, rng, tone, root=.95)
        P0 = Pp[rng.integers(0, 17, 46)]+np.array([G.g*.003, 0, 0])*k+rng.normal(0, .004, (46, 3))*np.array([.2, 1, 0]); P0 = H.at(P0-H.C); Q = G.path(P0, rng.uniform(.98, 1.12, 46), 34, rad, rng); Q = along(Q, np.zeros(46), np.ones(46), K, .95)[0]; Q = push(H, Q, .0034); M.cards(H, Q, rng, .0115, ('long', 'mid'), roll=6, ao=(.93, 1), tone=.09, taper=(.6, .6), spread=.28, lit=np.zeros(46), alpha=np.interp(np.linspace(0, 1, K+1), [0, .10, .95, 1], [.5, 1, 1, .8])[None])
    for (n, o, w, kd, ao) in cards:
        P0 = roots(H, rng, n, lambda P: G.mine(P)*(H.H(P) > .004)*mix(1, .5, sm(.02, .07, H.H(P)))*(1-(np.abs(q(H, P)[:, 1]+.012) < .040)*sm(-.004, -.012, q(H, P)[:, 2]))); N = len(P0); Q = G.path(P0, rng.uniform(*o, N)+loose_*rng.random(N)**3, 34, rad, rng); Q, L = along(Q, np.zeros(N), np.ones(N), K, .95); Q = root_in(H, Q, H.H(P0) < .012, .02); Q = clump(Q, rng, max(2, N//4), .25, 1.); Q = push(H, Q, .0024); Q = Q[on_head(H, Q)]; N = len(Q); M.cards(H, Q, rng, w, kd, roll=6, ao=ao, tone=.09, taper=(.5, .6), spread=.28, lit=np.zeros(N), alpha=np.interp(np.linspace(0, 1, K+1), [0, .14, .95, 1], [.3 if G.g else 0, 1, 1, .8])[None])
    P0 = roots(H, rng, hairline, lambda P: G.mine(P)*((H.H(P) > -.0005) & (H.H(P) < .014))*np.clip(1.15-H.H(P)/.016, .2, 1)*(1-(np.abs(q(H, P)[:, 1]+.012) < .034)*sm(-.004, -.012, q(H, P)[:, 2]))); N = len(P0); Q = G.path(P0, rng.uniform(.96, 1.10, N), 34, rad, rng); Q, L = along(Q, np.zeros(N), rng.uniform(.45, .85, N), 8, 1.1); Q = root_in(H, Q, np.ones(N, bool), .026, .0006); Q = push(H, Q, .0014); Q = Q[on_head(H, Q)]; N = len(Q); M.cards(H, Q, rng, .0085, ('edge', 'edge', 'mid'), roll=8, ao=(.84, 1), tone=.10, taper=(.5, .7), spread=.25, lit=np.ones(N), alpha=np.interp(np.linspace(0, 1, Q.shape[1]), [0, .16, .85, 1], [.05, .85, 1, .5])[None]*rng.uniform(.75, 1, (N, 1)))
    if fly: P0 = roots(H, rng, fly, lambda P: G.mine(P)*(H.H(P) > .004)*1.); N = len(P0); Q = G.path(P0, rng.uniform(1.1, 1.7, N), 34, rad, rng); a = rng.uniform(0, .3, N); Q, L = along(Q, a, a+rng.uniform(.25, .5, N), 6); Q = root_in(H, Q, np.ones(N, bool), .03); Q = Q[on_head(H, Q)]; N = len(Q); M.cards(H, push(H, Q), rng, .011, ('fine', 'wisp'), roll=30, ao=(.9, 1), mat=2, alpha=rng.uniform(.45, .9, (N, 1)))
def edges(H, M, rng, tie, nb=130, nt=26, L=(.010, .026)):
    temples(H, M, rng); baby(H, M, rng, nb, lambda P: tan(H, P, nrm(tie-P)+Z*.6*(q(H, P)[:, 1:2] < 0)), L=L); baby(H, M, rng, nb//2, lambda P: tan(H, P, nrm(tie-P)+Z*1.2), L=(.006, .014), lo=-.004, hi=.004, down=.12); temple(H, M, rng, nt)
def locks(H, M, rng, n, L, width=.010, wv=(.006, .062, 1.), g=None, K=16, zr=(-.005, .035)):
    """loose curled pieces at the temples"""
    P0 = roots(H, rng, n, lambda P: (lambda k, h: ((h > .001) & (h < .010) & (k[:, 1] < -.018) & (k[:, 1] > -.058) & (k[:, 2] > zr[0]) & (k[:, 2] < zr[1]))*1.)(q(H, P), H.H(P))); N = len(P0); sg = np.sign(P0[:, :1]); Ln = rng.uniform(*L, N); G = grow(H, P0, Ln, lambda P, s, k: nrm(DOWN+sg*X*.55*(1-s*1.5)+BACK*.16), lambda P, s: .004+.012*np.sin(min(1, s*2)*1.57), K=K, track=lambda P, s: np.where(H.H(P) > 0, .8, 0.), body_margin=body_gap(H), inertia=.5); G = clump(G, rng, max(2, N//4), .5); G = waves(H, G, Ln, rng, *wv, grow_from=.2); M.cards(H, push(H, G), rng, width, ('mid', 'mid', 'swisp'), roll=16, ao=(.85, 1), taper=(.5, .6), alpha=np.interp(np.linspace(0, 1, K+1), [0, .1, .7, 1], [0, 1, .9, .3])[None])

def crown_braid(H, M, rng):
    """ananya: long braid, soft lifted crown"""
    H.hairline(fem=FEM[H.cid], mid=MID.get(H.cid, .005)); soft_cap(H, M, rng, rings=12, seg=72); tie = H.at(nrm(np.array([0, .86, -.30])), .012); G = Gather(H, tie, lift=.024, side=.007)
    gathered(H, M, rng, G, ((75, (.84, .96), .021, 'long', (.80, .90)), (95, (.95, 1.08), .0135, ('long', 'mid'), (.92, 1))), hairline=140, rad=.015, loose_=.18, fly=26); edges(H, M, rng, tie, 120, 26); locks(H, M, rng, 6, (.06, .10), .0050, (.004, .08, .8))
    c, r = braid(H, M, rng, tie+np.array([0, -.004, .004]), (0, .35, -.95), .36*H.size, r0=.0185, gap=.026, K=56, sides=6, stray=50); wrap(H, M, rng, c[-3], c[-1]-c[-6], r[-1]*1.15, .013, 2); tail(H, M, rng, 26, c[-2], c[-1]-c[-5], .065, .007, .8, .012, grav=.1, K=5, gap=.026, kind=('chop', 'mid'), ao=(.8, 1)); return groups_long(H)
def loose_bun(H, M, rng):
    """tara: full loose bun high at the back, curled pieces around the face"""
    H.hairline(fem=FEM[H.cid], mid=MID.get(H.cid, .005)); soft_cap(H, M, rng, rings=12, seg=72); d = nrm(np.array([0, .72, .69])); tie = H.at(d, .014); G = Gather(H, tie, lift=.022, side=.009, over=.12)
    gathered(H, M, rng, G, ((70, (.84, .96), .021, 'long', (.80, .90)), (90, (.95, 1.10), .0135, ('long', 'mid'), (.92, 1))), hairline=150, rad=.022, loose_=.45, fly=24); edges(H, M, rng, tie, 120, 24)
    coil(H, M, rng, tie+d*.012, d, .030*H.size, .0200*H.size, 1.8, .024, sides=7, m=70, seg=20); b = tie+d*.024; m = 20; th = rng.uniform(0, 6.28, m); ex = nrm(np.cross(d, X)); ey = np.cross(d, ex); o = ex*np.cos(th)[:, None]+ey*np.sin(th)[:, None]; Q = np.stack([b+o*(.034+.012*np.sin(j/6*2.6))+d*(-.018+.030*np.sin(j/6*2.2))+np.cross(d, o)*(.012*j) for j in range(7)], 1); M.cards(H, Q, rng, .011, ('swisp', 'mid', 'wisp'), roll=30, face=nrm(Q-b), ao=(.85, 1), alpha=np.array([[0, 1, 1, 1, 1, .7, .2]]))
    locks(H, M, rng, 8, (.09, .14), .0075, (.0050, .064, 1.)); return groups_long(H)
def soft_low_bun(H, M, rng):
    """teacher: soft low bun"""
    H.hairline(fem=FEM[H.cid], mid=MID.get(H.cid, .005)); soft_cap(H, M, rng, rings=12, seg=72); d = nrm(np.array([0, .90, -.40])); tie = H.at(d, .014); ax = nrm(np.array([0, .95, -.20])); G = Gather(H, tie, lift=.017, side=.007)
    gathered(H, M, rng, G, ((75, (.84, .96), .021, 'long', (.80, .90)), (95, (.95, 1.05), .0135, ('long', 'mid'), (.92, 1))), hairline=140, rad=.020, loose_=.10, fly=20); edges(H, M, rng, tie, 130, 26)
    coil(H, M, rng, tie+ax*.007, ax, .027*H.size, .0165*H.size, 1.9, .015, sides=7, m=70, seg=20); locks(H, M, rng, 5, (.05, .08), .0045, (.003, .08, .8)); return groups_long(H)

# ------------------------------------------------------------------------------------------------ the new students (8k triangles each)
def long_bangs(H, M, rng):
    """naina: long, thick, straight, soft see-through bangs"""
    H.hairline(fem=FEM[H.cid], mid=MID.get(H.cid, .005)); B = Blow(H, px=.004, lift=.020, side=.040, zf=-.20, zb=-.24, phi0=(60, 60), front=.082, back=.030)
    loose(H, M, rng, B, ((70, (.88, .97), .024, 'long', (.80, .90), (.02, .3)), (110, (.95, 1.04), .017, ('long', 'mid'), (.93, 1), (.02, .4))), (.0022, .30, .4), grow=.45, K=10, shell=(24, 14, .88), hairline=110, nbaby=90, ntemple=16, fly=20, frame=2, ends=(.92, 1.))
    bangs(H, M, rng, 110, Ln=.066); return groups_long(H)
def bangs(H, M, rng, n, Ln=.082, px=.004, width=.0115):
    P0 = roots(H, rng, n, lambda P: (lambda k, h: ((h > .004) & (h < .036) & (np.abs(k[:, 0]) < .050) & (k[:, 1] < -.030))*1.)(q(H, P), H.H(P))); N = len(P0); x = (P0[:, 0]-H.C[0])/H.size; h0 = H.H(P0); L = (Ln+h0*.9)*(1+.16*np.abs(x)/.05)*rng.uniform(.84, 1.04, N); d = np.sign(x-px)*np.clip(np.abs(x-px)/.045, 0, 1)
    G = grow(H, P0, L, lambda P, s, k: nrm(FWD*np.clip(1.1-s*2.2, 0, 1)+DOWN*(.35+1.2*s)+X*(d*.34)[:, None]), lambda P, s: .010+.014*np.sin(min(1, s*2.4)*1.57), K=8, track=lambda P, s: np.where(H.H(P) > -.004, .85, .25), inertia=.35, margin=.0045); G = clump(G, rng, N//3, .30, 1.6); G = push(H, G, .004)
    M.cards(H, G, rng, width, ('mid', 'long', 'swisp'), roll=7, ao=(.86, 1), tone=.09, taper=(.6, .6), lit=np.zeros(N), alpha=np.interp(np.linspace(0, 1, 9), [0, .12, .62, 1], [0, 1, .95, .22])[None])
def curls(H, M, rng):
    """ishita: shoulder-length natural curls"""
    H.hairline(fem=FEM[H.cid], mid=MID.get(H.cid, .005)); B = Blow(H, px=-.020, lift=.026, side=.044, zf=-.020, zb=-.022, phi0=(57, 59), front=.050, hug=1.30)
    loose(H, M, rng, B, ((56, (.84, .99), .0195, ('mid', 'long'), (.80, .92), (.0, .5)), (84, (.95, 1.05), .0150, 'mid', (.93, 1), (.0, .5))), (.0080, .074, .65), grow=.14, K=23, shell=(22, 14, .90), hairline=100, nbaby=100, ntemple=12, fly=8, frame=2, edge=8, ends=(.90, 1.), wjit=.45, tone=.6)
    return groups_long(H)
def two_braids(H, M, rng):
    """pihu: soft centre part, two neat braids"""
    H.hairline(fem=FEM[H.cid], mid=MID.get(H.cid, .005)); soft_cap(H, M, rng, rings=11, seg=64)
    for g in (1., -1.):
        tie = H.at(nrm(np.array([g*.78, .42, -.50])), .010); G = Gather(H, tie, lift=.014, side=.008, g=g, px=.002, over=.06)
        gathered(H, M, rng, G, ((33, (.88, .97), .018, 'long', (.84, .92)), (48, (.96, 1.05), .0115, ('long', 'mid'), (.93, 1))), shell=(26, 9, .86), hairline=66, rad=.012, fly=8, K=10); baby(H, M, rng, 24, lambda P: tan(H, P, X*g*.8+BACK*.6+UP*.4), L=(.006, .014), lo=-.004, hi=.004, down=.12)
        d = np.array([g*.10, -.95, -.8]); c, r = braid(H, M, rng, tie+np.array([g*.003, 0, -.006]), d, .27*H.size, r0=.0145, r1=.0085, period=.044, gap=.024, K=46, sides=6, stray=22); wrap(H, M, rng, c[-3], c[-1]-c[-6], r[-1]*1.15, .012, 1); tail(H, M, rng, 9, c[-2], c[-1]-c[-5], .045, .005, .7, .012, grav=.1, K=4, gap=.022, kind=('chop', 'mid'), ao=(.85, 1))
    temples(H, M, rng)
    baby(H, M, rng, 80, lambda P: tan(H, P, X*np.sign(P[:, :1])*.8+BACK*.5+UP*.25), L=(.010, .024)); temple(H, M, rng, 16); return groups_long(H)
def short_waves(H, M, rng):
    """rohan: short wavy top, soft taper"""
    H.hairline(corner=.003); base_cap(H, M, rng, .0, .035, tone=.20); fade(H, M, rng, -.055, .030, hmax=.006, shells=3); sides_short(H, M, rng, 60, .006, .050, .020, lambda P: DOWN+BACK*.6, h=.005, width=.0085, K=3)
    T = lambda P: topw(H, P, .036, .010)*(H.H(P) > .002); fl = lambda P, s, P0: drop(H, P, nrm(away(H, P, WH)+FWD*.55*sm(.05, -.02, q(H, P0)[:, 1])[:, None]+X*.35*sm(.03, -.04, q(H, P0)[:, 1])[:, None]))
    for u, n, w, ao in ((.5, 95, .0135, (.62, .85)), (1., 135, .0098, (.8, 1))): layer(H, M, rng, n, T, lambda P: mix(.044, .062, sm(.03, -.06, q(H, P)[:, 1])), fl, lambda P, s, P0, u=u: .004+u*mix(.012, .024, sm(.03, .08, ridge(H, P0)))*np.sin(min(1., s*1.5+.2)*1.66), w, ('chop', 'mid', 'tuft'), K=8, ang=16, clumps=n//4, camt=.5, ao=ao, roll=10, lift0=.6*u, track=lambda P, s, P0: np.where(H.H(P) > -.004, .8, .2), wave=dict(amp=.0040, wl=.046, curl=.9, grow_from=.12), taper=(.7, .7), spread=.3)
    flyaways(H, M, rng, 14, T, .045, fl, h=.028, K=5, ang=25, wave=dict(amp=.003, wl=.045, curl=.8)); hairline_fuzz(H, M, rng, 40, fl, L=.018, zmin=.03, lift=.006)
def fluffy_fringe(H, M, rng):
    """aarav: airy fringe that falls to the brows"""
    messy_fringe(H, M, rng, Lm=.98, nmul=.215, wv=1.15)
def turban(H, M, rng, nl=9, na=54):
    """harman: neatly tied dastar. Layers climb diagonally from behind the ears to the centre of the forehead and overlap there; under it the small triangle of the fifty"""
    k = H.size; a = np.linspace(-np.pi, np.pi, na+1); aa = np.abs(a); dg = np.degrees(aa); zb = np.interp(dg, [0, 18, 40, 62, 85, 105, 130, 155, 180], [.047, .043, .029, .005, -.013, -.021, -.033, -.044, -.048])*k
    rr = np.full(na+1, .1); eb = np.zeros(na+1)
    for _ in range(12): eb = np.arcsin(np.clip(zb/rr, -.9, .9)); rr = H.sph(H.at(H.dirs(-a*0+a, eb)))[2]
    shift = .46*(1-np.cos(aa))/2+(.5/nl*1.3)*sm(-.13, .13, a)*(1-sm(2.0, 2.9, aa)); fr = np.array([0, .10, .30, .62, .95]); lip = np.array([.0002, .0046, .0044, .0030, .0012]); occ = np.array([.30, .78, 1., .98, .80]); cs = ((np.arange(nl)[:, None]+fr)/nl*1.52-.03).ravel(); nr = len(cs); V = np.empty((nr, na+1, 3)); C = np.ones((nr, na+1, 4)); vv = np.empty((nr, na+1))
    for r, c in enumerate(cs):
        v = np.clip(c-shift+.004*np.sin(a*5+r//5*1.7), 0, 1); vv[r] = v; el = eb+(np.pi/2-eb)*v; D = H.dirs(a, el); base = H.at(D); th = (.0035+.0145*sm(0, .10, v)+.018*sm(.05, .55, v)+.004*sm(.4, .8, v))*k+.008*k*np.exp(-(a/.62)**2)*sm(.25, .60, v)*(1-sm(.80, 1, v))+.006*k*np.exp(-((aa-1.45)/.6)**2)*sm(.1, .5, v)*(1-sm(.75, 1, v)); w = (1-sm(.90, 1, v)); p = lip[r % 5]*k*w; wr = .0007*np.sin(a*17+r//5*2.3+3*v)*w; V[r] = base+nrm(D)*(th+p+wr)[:, None]; o = mix(1, occ[r % 5], w)*mix(.45, 1, sm(0, .035, v))*(1-.30*np.exp(-(a/.05)**2)*w); C[r, :, :3] = o[:, None]
    i, j = np.meshgrid(np.arange(nr-1), np.arange(na), indexing='ij'); live = (np.abs(vv[1:, :-1]-vv[:-1, :-1])+np.abs(vv[1:, 1:]-vv[:-1, 1:])) > 1e-6; b = (i*(na+1)+j)[live]; F = np.stack([b, b+1, b+na+2, b+na+1], -1)
    P = V.reshape(-1, 3); N = np.zeros_like(P); f = np.cross(P[F[:, 1]]-P[F[:, 0]], P[F[:, 3]]-P[F[:, 0]])+np.cross(P[F[:, 3]]-P[F[:, 2]], P[F[:, 1]]-P[F[:, 2]])
    for c in range(4): np.add.at(N, F[:, c], f)
    N[::na+1] += N[na::na+1]; N[na::na+1] = N[::na+1]; N = nrm(N); s = np.sign((N*(P-H.C)).sum(1).mean()); F = F if s > 0 else F[:, ::-1]; U = np.stack([np.tile(a/np.pi*3, (nr, 1)), np.repeat(cs[:, None]*3, na+1, 1)], -1).reshape(-1, 2); us = np.unique(F); mp = np.zeros(len(P), int); mp[us] = np.arange(len(us)); M.add(P[us], mp[F], U[us], (N*s)[us], C.reshape(-1, 4)[us], 4)
    a2 = np.linspace(-.62, .62, 15); z0 = mix(.034, .052, np.abs(a2)/.62)*k; rows = []
    for t in (0., .12, .5, 1.): z = mix(z0, np.interp(np.degrees(np.abs(a2)), [0, 18, 40], [.055, .051, .046])*k, t); el = np.arcsin(z/np.linalg.norm(H.at(H.dirs(a2, np.arcsin(z/.1)))-H.C, axis=1)); rows.append(H.at(H.dirs(a2, el), 0)+nrm(H.dirs(a2, el))*(.0006+.0028*sm(0, .12, np.array(t))))
    R = np.stack(rows); i, j = np.meshgrid(np.arange(3), np.arange(14), indexing='ij'); b = (i*15+j).ravel(); M.add(R.reshape(-1, 3), np.stack([b, b+1, b+16, b+15], -1), np.zeros((60, 2)), nrm(R.reshape(-1, 3)-H.C), np.concatenate([np.repeat(np.array([.55, 1, .9, .4]), 15)[:, None].repeat(3, 1), np.ones((60, 1))], 1), 5)
def beard(H, M, rng):
    """harman: short trimmed beard and moustache joined to the sideburns; follows the skin of the jaw"""
    cap(H, M, rng, h=.0010, dens=lambda P, hd: np.clip(sm(-.001, .010, hd+.003*noise(P)), 0, 1)*.80*(1-sm(.03, .045, q(H, P)[:, 2])), tone=.12, rings=14, seg=110, pole=WH, tmin=.62)
    k = H.size; V, T = H.v, H.t; nv = np.zeros_like(V); f = np.cross(V[T[:, 1]]-V[T[:, 0]], V[T[:, 2]]-V[T[:, 0]]); [np.add.at(nv, T[:, c], f) for c in range(3)]; nv = nrm(nv)
    def field(P):                                          # > 0 inside the beard, metres
        p = (P-H.C)/k; x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; top = np.interp(y, [-.118, -.092, -.080, -.062, -.046, -.037, -.031], [-.0715, -.0728, -.0765, -.0735, -.058, -.028, .030]); lo = np.interp(y, [-.10, -.06, -.025, .0], [-.150, -.146, -.118, -.085]); d = np.minimum(np.minimum(top-z, z-lo), -.010-y); lips = np.sqrt((x/.0290)**2+((z+.0885+.10*x*x/.03)/.0092)**2)-1; d = np.where(y < -.070, np.minimum(d, lips*.0088), d); return d+.0016*noise(P, .8)
    from mathutils import Vector
    fv = field(V); cand = np.nonzero(fv > -.004)[0]; vis = np.zeros(len(V), bool)
    for i in cand:
        c = np.array([H.C[0], H.C[1]+.012, V[i, 2]+.012]); d = nrm(V[i]-c); h = H.bvh.ray_cast(Vector(c+d*.30), Vector(-d), .30); vis[i] = h[0] is not None and (np.array(h[0])-V[i]).dot(d) < .0025
    m = (fv[T].max(1) > .0006) & vis[T].all(1); T = T[m]; us = np.unique(T); mp = np.zeros(len(V), int); mp[us] = np.arange(len(us)); Vb, Nb, fb = V[us], nv[us], fv[us]; Tq = np.column_stack([mp[T], mp[T][:, 2]]); az = np.arctan2(Vb[:, 0]-H.C[0], -(Vb[:, 1]-H.C[1])); U = np.stack([az*.075/.045, (Vb[:, 2]-H.C[2])/.045], -1)
    for u, al, tn in ((.0, .775, .08), (1., .62, .17)): a = np.clip(sm(-.0008, .0030+.0022*u, fb), 0, 1)*al; M.add(Vb+Nb*(.0009+.0030*u*sm(0, .006, fb))[:, None], Tq, U+u*.37, Nb, np.column_stack([np.full((len(Vb), 3), tn), a]), 1)
    A = np.linalg.norm(np.cross(Vb[mp[T][:, 1]]-Vb[mp[T][:, 0]], Vb[mp[T][:, 2]]-Vb[mp[T][:, 0]]), axis=1); n = 590; t = rng.choice(len(T), n, p=A/A.sum()); w = rng.dirichlet((1, 1, 1), n); ix = mp[T][t]; P0 = (Vb[ix]*w[..., None]).sum(1); N0 = nrm((Nb[ix]*w[..., None]).sum(1)); d0 = (fb[ix]*w).sum(1); ok = d0 > .0004; P0, N0, d0 = P0[ok], N0[ok], d0[ok]; n = len(P0); front = (P0[:, 1:2]-H.C[1] < -.075*k)*1.; up = (P0[:, 2:]-H.C[2] > -.0835*k)*front; dr = DOWN+BACK*.25*(1-front)+up*np.sign(P0[:, :1])*X*1.3+rng.normal(0, .22, (n, 3)); L = rng.uniform(.006, .0115, n)*np.clip(.55+d0/.012, .55, 1); G = [P0-N0*.0004]
    for j in range(2): t1 = nrm(dr-N0*(dr*N0).sum(1, keepdims=True)*(.75-.35*j)); G.append(G[-1]+t1*(L/2)[:, None]+N0*(.0016+.0006*j))
    G = np.stack(G, 1); M.cards(H, G, rng, .0062, 'baby', roll=16, ao=(.9, 1), tone=.16, taper=(.8, .9), spread=.15, face=np.repeat(N0[:, None], 3, 1), mat=2, alpha=rng.uniform(.6, 1, (n, 1)))

def papa(H, M, rng):
    """Mr. Kapoor, 48: short, neatly combed to the side, slightly receded temples, salt and pepper, almost white at the sides"""
    side_part(H, M, rng, vol=.52, Lm=.70, fz=(-.060, .004), nmul=.385, tidy=1.7)
    for i, (V, F) in enumerate(zip(M.V, M.F)):
        o = F.min(); c = V[F-o].mean(1); k = q(H, c); m = M.mat[i]; low = sm(.030, .055, ridge(H, c)+.006*noise(c, .5)); M.mat[i] = np.where(m == 0, np.where(low < .5, 7, 6), np.where(m == 1, 8, np.where(m == 2, 9, m)))
        kp = ~((m == 0) & (H.H(c) < .007) & (k[:, 1] > -.070)); M.F[i] = F[kp]; M.mat[i] = M.mat[i][kp]
def moustache(H, M, rng, n=350):
    """full, neat, combed outwards; stays above the edge of the upper lip"""
    from mathutils import Vector
    k = H.size; bot = lambda x: np.interp(np.abs(x), [0, .012, .022, .030, .037], [-.0819, -.0814, -.0862, -.0922, -.0950]); top = lambda x: np.interp(np.abs(x), [0, .007, .016, .026, .037], [-.0744, -.0738, -.0752, -.0806, -.0916])
    def face(x, z):
        P, N = np.empty((len(x), 3)), np.empty((len(x), 3))
        for i in range(len(x)): h = H.bvh.ray_cast(Vector((x[i]*k, H.C[1]-.4, H.C[2]+z[i]*k)), Vector((0, 1, 0)), .8); P[i] = h[0]; N[i] = h[1]
        N *= np.where(N[:, 1:2] > 0, -1, 1); return P, N
    nx, nz = 27, 5; xs = np.linspace(-.036, .036, nx); X0, T0 = np.meshgrid(xs, np.linspace(0, 1, nz), indexing='ij'); Z0 = mix(bot(X0), top(X0), T0); P, N = face(X0.ravel(), Z0.ravel()); N = nrm(N+np.array([0, -.6, 0])); e = np.minimum(np.minimum(T0, 1-T0)*3.2, (1-np.abs(X0)/.036)*6).clip(0, 1).ravel(); i, j = np.meshgrid(np.arange(nx-1), np.arange(nz-1), indexing='ij'); b = (i*nz+j).ravel(); F = np.stack([b, b+nz, b+nz+1, b+1], -1)
    for u, al, tn in ((0, .775, .07), (1, .70, .10)): M.add(P+N*(.0010+.0020*u*e)[:, None], F, np.stack([X0.ravel()*20, Z0.ravel()*20+u*.3], -1), N, np.column_stack([np.full((len(P), 3), tn), e*al]), 10)
    x = rng.uniform(-.034, .034, n); t = rng.random(n)**.8; z = mix(bot(x), top(x), mix(.22, 1., t)); P, N = face(x, z); N = nrm(N+np.array([0, -.5, 0])); s = np.sign(x+rng.normal(0, .002, n)); L = rng.uniform(.0075, .0125, n); d = nrm(np.stack([s*(.55+.9*np.abs(x)/.034), np.full(n, .25), -np.ones(n)*rng.uniform(.55, 1.0, n)], -1)); G = [P-N*.0004]
    for j in range(3): G.append(G[-1]+nrm(d-N*(d*N).sum(1, keepdims=True)*.8)*(L/3)[:, None]+N*(.0018-.0005*j))
    G = np.stack(G, 1); lim = H.C[2]+(bot((G[..., 0]-H.C[0])/k)-.0004)*k; over = np.maximum(0, lim-G[..., 2]); G[..., 2] += over; M.cards(H, G, rng, .0052, 'baby', roll=14, ao=(.85, 1), tone=.14, taper=(.8, .8), spread=.15, face=np.repeat(N[:, None], 4, 1), mat=11, alpha=rng.uniform(.8, 1, (n, 1)))
SALON = dict(soft_waves=soft_waves, long_layers=sleek_side, wavy_lob=full_lob, long_braid=crown_braid, half_up=loose_bun, low_bun=soft_low_bun, long_bangs=long_bangs, curls=curls, two_braids=two_braids, short_waves=short_waves, fluffy_fringe=fluffy_fringe, turban=turban, beard=beard, papa=papa, moustache=moustache)
