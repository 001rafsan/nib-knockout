"""system python: fabric atlases for the uniform. bake_cloth.py [suit_m suit_f suit_t shirt sweater shoes crest]"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from bake_skin import load_obj, raster, rgb2lab, lab2rgb, DATA, ROOT, ss
OUT = ROOT + "/assets-src/build/cloth"; C = DATA + "/clothes/"
def save(n, alb, H, rough, metal, ao, st=1.0, base_n=None):
    gx, gy = nd.sobel(H, 1) / 8, nd.sobel(H, 0) / 8
    nx, ny = -gx * st, gy * st
    if base_n is not None: nx = nx + base_n[..., 0]; ny = ny + base_n[..., 1]
    l = np.sqrt(nx ** 2 + ny ** 2 + 1); nr = np.stack([nx / l, ny / l, 1 / l], -1)
    Image.fromarray(np.clip(alb, 0, 255).astype(np.uint8)).save(f"{OUT}/{n}_albedo.png")
    Image.fromarray(((nr * .5 + .5) * 255).round().astype(np.uint8)).save(f"{OUT}/{n}_normal.png")
    Image.fromarray((np.clip(np.stack([ao, rough, metal], -1), 0, 1) * 255).astype(np.uint8)).save(f"{OUT}/{n}_orm.png")
def load(f, N, mode='RGB'): return np.asarray(Image.open(f).convert(mode).resize((N, N), Image.LANCZOS)).astype(np.float32)
def nslope(f, N): n = load(f, N) / 127.5 - 1; return np.stack([n[..., 0], n[..., 1]], -1) / np.maximum(n[..., 2:3], .3)
RG = np.random.default_rng(11); G3 = nd.gaussian_filter(RG.standard_normal((48, 48, 48)), .8, mode='wrap'); G3 /= G3.std()
def n3(p):
    s = p.shape[:-1]; return nd.map_coordinates(G3, (p.reshape(-1, 3).T) % 47, order=1, mode='grid-wrap').reshape(s)
def ridged(x): return 1 - np.abs(np.tanh(x * 1.2))
def twill(N, per=4, amp=1.0):
    y, x = np.mgrid[:N, :N]; return amp * np.sin((x + y) * 2 * np.pi / per) * .5
def wnoise(N, s): a = nd.gaussian_filter(RG.standard_normal((N, N)), s); return a / a.std()

def suit(tag, fabric, trous, shirt, tie, stripes=True, N=2048):
    sex = 'f' if tag != 'suit_m' else 'm'
    fn = C + ("toigo_male_suit_3/suit3.obj" if sex == 'm' else "toigo_female_suit_2/fem_suit2.obj")
    v, vt, f = load_obj(fn); E = np.array([[q[i][0], q[(i + 1) % len(q)][0]] for _, q in f for i in range(len(q))])
    _, lab = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(len(v),) * 2), False)
    fl = np.array([lab[q[0][0]] for _, q in f]); cnt = np.bincount(fl); order = np.argsort(-cnt)
    cls = {order[0]: 1, order[1]: 2, order[2]: 3, order[3]: 4}  # blazer trousers shirt tie; 72-face parts are cuffs, rest buttons
    M = 1024; T, A = [], []
    for (g, q), l in zip(f, fl):
        c = cls.get(l, 3 if cnt[l] == 72 else 5); uv = np.array([vt[t] for _, t in q]); px = np.stack([uv[:, 0] * M, (1 - uv[:, 1]) * M], 1); p = v[[i for i, _ in q]]
        for k in range(1, len(q) - 1): s = [0, k, k + 1]; T.append(px[s]); A.append(np.concatenate([p[s], np.full((3, 1), c)], 1))
    im, ok = raster(np.array(T), np.array(A), (M, M)); ix = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True); im = im[ix[0], ix[1]]
    P = np.stack([nd.zoom(im[..., i], N / M, order=1) for i in range(3)], -1); K = np.round(nd.zoom(im[..., 3], N / M, order=0))
    ao = np.load(f"{OUT}/ao_suit_{sex}.npy"); a0 = nd.zoom(ao[0], N / M, order=1); a1 = nd.zoom(ao[1], N / M, order=1)
    ok2 = nd.zoom(ok.astype(np.float32), N / M, order=0) > .5; AO = np.where(K == 2, a1, a0); AO = np.where(ok2, AO, 1)
    AO = .30 + .70 * np.clip(AO, 0, 1); wool = wnoise(N, .8); slub = nd.gaussian_filter(RG.standard_normal((N, N)), (.6, 6)); slub /= slub.std(); broad = wnoise(N, 40)
    AO = np.where(K == 3, 1 - (1 - AO) * .22, AO)   # the baked shadow of the tie must not stay on the shirt when the tie is taken off
    alb = np.zeros((N, N, 3)); rough = np.full((N, N), .86); metal = np.zeros((N, N)); H = np.zeros((N, N))
    def put(m, col, var): alb[m] = (np.array(col, float) * (1 + var[..., None]))[m]
    b, t, s, ti, bt = [K == i for i in (1, 2, 3, 4, 5)]
    put(b, fabric, wool * .055 + broad * .02 + twill(N, 4, .05)); put(t, trous, (wool * .07 + slub * .03) * (.3 if trous[0] > 150 else 1) + broad * .02 + twill(N, 4, .05)); put(s, shirt, slub * .008 + wool * .006)
    # tie: maroon with gold regimental stripes
    y, x = np.mgrid[:N, :N] / N; d = (x * .80 + y) * 46 % 1; fine_ = (y - x) * N / 2.2
    if stripes: w1 = ss(.0, .03, d) * ss(.17, .14, d); w2 = ss(.22, .24, d) * ss(.285, .265, d); gold = np.clip(w1 + w2, 0, 1)
    else: gold = np.zeros((N, N))
    tc = np.array(tie, float) * (1 - gold[..., None]) + np.array([188, 146, 66.]) * gold[..., None]; tc = tc * (1 + .05 * np.sin(fine_ * 2 * np.pi / 2)[..., None] + .03 * wool[..., None]); alb[ti] = tc[ti]; rough[ti] = .52 - .05 * gold[ti]
    put(bt, [196, 152, 78], broad * .02); rough[bt] = .30; metal[bt] = 1; rough[s] = .78
    H += np.where(b | t, twill(N, 4, .55) + wool * .05, 0) + np.where(s, slub * .10, 0) + np.where(ti, np.sin(fine_ * np.pi) * .35 + gold * .5, 0)
    # wrinkles in 3D so that they cross the seams
    ax = np.abs(P[..., 0]); py = P[..., 1]; pz = P[..., 2]
    Q = np.stack([ax * .9, py, pz * .9], -1); warp = n3(Q * 1.1 + 7) * .55
    # sleeves: along-arm coordinate
    arm = b & (ax > 2.0); s_ = (ax * .67 - py * .74); elbow = np.exp(-((ax - 3.35) / .75) ** 2); wrist = ss(4.0, 5.0, ax); sh = np.exp(-((ax - 2.0) / .5) ** 2)
    wr = ridged(n3(np.stack([s_ * 2.6 + warp * 2, (ax * .74 + py * .67) * .55, pz * .75], -1)))
    H += np.where(arm, (wr - .5) * (2.2 + 6.5 * elbow + 3.0 * wrist + 2.5 * sh), 0) * 1.0
    body = b & ~arm; wb = ridged(n3(np.stack([ax * 1.1, py * 1.0 + warp, pz], -1) + 3)); H += np.where(body, (wb - .5) * (1.6 + 2.2 * np.exp(-((ax - 1.55) / .5) ** 2)), 0)
    knee = np.exp(-((py + 3.6) / .9) ** 2); hem = ss(-6.4, -7.9, py); crotch = np.exp(-(((py - .1) / 1.0) ** 2 + ((ax - .5) / .8) ** 2))
    wt = ridged(n3(np.stack([ax * .8 + warp, py * 2.1 + warp * 2.2, pz * .8], -1) + 5)); H += np.where(t, (wt - .5) * (1.4 + 4.0 * knee + 5.5 * hem + 4.5 * crotch), 0)
    ws = ridged(n3(np.stack([ax * 1.2, py * 1.3 + warp, pz], -1) + 9)); H += np.where(s, (ws - .5) * 2.0, 0)
    base = nslope(C + ("toigo_female_suit_2/Fsuit2-norm.png"), N) * 1.0
    if stripes:   # button placket down the shirt front, seen when the tie is off
        fr = s & (pz > 0) & (ax < .5); yt = np.percentile(py[fr], 97); on = fr & (py < yt - .30); X = P[..., 0]; ln = sum(np.exp(-((X - o) / .012) ** 2) for o in (-.15, .15)) * on; H -= ln * 2.2; AO = AO * (1 - .16 * ln); r = np.hypot(X, (py - (yt - .62)) % .80 - .40); d_ = ss(.062, .050, r) * on; hole = sum(np.exp(-(((X - a) ** 2 + ((py - (yt - .62)) % .80 - .40 - b_) ** 2) / .010 ** 2)) for a in (-.016, .016) for b_ in (-.016, .016)) * on
        ring = np.exp(-((r - .062) / .010) ** 2) * on; H += d_ * 2.4; AO = AO * (1 - .42 * ring) * (1 - .45 * np.clip(hole, 0, 1)); alb = np.where((d_ > .5)[..., None], [214, 215, 214.], alb); rough = np.where(d_ > .5, .35, rough); base = base * (1 - .85 * fr[..., None])
    # light wear: brighter ridges, darker valleys
    sm = nd.gaussian_filter(H, 6); alb *= (1 + np.clip(sm, -3, 3) * .018)[..., None]; AO = np.clip(AO * (1 + np.clip(sm, -3, 0) * .05), 0, 1)
    alb *= (.55 + .45 * AO)[..., None] ** .8
    save(tag, alb, nd.gaussian_filter(H, .6), rough, metal, AO, .55, base)

def shirt(N=2048, name="shirt", tint=None):
    f = C + "male_casualsuit01/male_casualsuit01_"; d = load(f + "diffuse.png", N); ao = load(f + "ao.png", N, 'L') / 255; lab = rgb2lab(d); L = lab[..., 0]
    y, x = np.mgrid[:N, :N] / N; jeans = (x > .358) & (x < .715)
    low = nd.gaussian_filter(L, 60); det = L - low; col = np.zeros_like(lab); col[..., 0] = 91 + np.clip(det * .75, -26, 5) - .10 * np.clip(24 - low, -5, 5); col[..., 1] = -.2; col[..., 2] = -1.6
    alb = lab2rgb(col)
    # belt: keep the photographed leather, neutral black, brass buckle stays
    bl_ = d.copy(); g = d.mean(-1, keepdims=True); sat = d.max(-1) - d.min(-1); warm = (d[..., 0] - d[..., 2]) > 34; bl_ = np.where(warm[..., None], d * [1.15, 1.0, .75], g * .62); alb = np.where(jeans[..., None], bl_, alb)
    wool = wnoise(N, .7); alb *= (1 + wool * .008)[..., None]; alb *= (.62 + .38 * ao)[..., None]
    rough = np.where(jeans, .48, .80); metal = np.where(jeans & warm, .8, 0.); H = np.where(jeans, det * .05, wool * .12)
    if tint is not None: alb = np.where(jeans[..., None], 235, alb) / 235 * np.array(tint, float); sl = nd.gaussian_filter(RG.standard_normal((N, N)), (4, .6)); sl /= sl.std(); alb *= (1 + .012 * sl)[..., None]; rough = np.full((N, N), .74); metal = metal * 0; H = wool * .12 + sl * .12
    bn = nslope(f + "normal.png", N) * .85
    if tint is not None:   # the unused trousers area becomes the plain skirt: soft hanging folds, a stitched hem at v = .05
        fold = nd.gaussian_filter1d(nd.gaussian_filter1d(RG.standard_normal((N, N)), 260, axis=0), 16, axis=1); fold /= fold.std(); v_ = 1 - y; bn[jeans] = 0; ao = np.where(jeans, 1 - .10 * np.clip(-fold, 0, 1.5) * (1 - .5 * v_), ao); H = H + jeans * (fold * 5.0 * (1.1 - .7 * v_) - 2.5 * np.exp(-((v_ - .085) / .0014) ** 2)); alb = np.where(jeans[..., None], np.array(tint, float) * (.90 + .10 * ao[..., None]) * (1 + .012 * sl)[..., None], alb)
    save(name, alb, H, rough, metal, .25 + .75 * ao, .5, bn)

def sweater(N=1024):
    f = C + "toigo_fisherman_sweater/shirt-knit"; d = load(f + ".png", N); L = rgb2lab(d)[..., 0]; L = np.where(L < 4, np.median(L[L > 4]), L); det = L - nd.gaussian_filter(L, 12)
    y, x = np.mgrid[:N, :N]; per = 5.0; row = np.floor(y / per); kn = np.abs(((x + 0) / per % 1) - .5) * 2; v = np.sin((y / per + kn * .9) * 2 * np.pi)   # small stocking stitch V pattern
    c = np.array([20, 26, 46.]); wool = wnoise(N, .7); alb = c[None, None] * (1 + .10 * v + .10 * wool + .16 * kn - .08 + .012 * det)[..., None]
    H = v * .9 + (1 - kn) * -1.2 + wool * .3; save("sweater", alb, H, np.full((N, N), .93), np.zeros((N, N)), np.clip(.92 + .06 * v, 0, 1), .30)

def shoes(N=1024):
    d = load(C + "shoes03/shoes03_diffuse.png", N); L = rgb2lab(d)[..., 0]; y, x = np.mgrid[:N, :N] / N; sock = y < .205
    det = np.clip(L - nd.gaussian_filter(L, 14), -6, 10); g = np.clip(24 + det * 3.0, 10, 90)[..., None]; w = wnoise(N, 2.5)
    alb = np.where(sock[..., None], np.array([44, 45, 50.]) * (1 + (L - np.median(L[:200]))[..., None] * .06), g * np.array([1.0, .94, .90]) * (1 + .03 * w[..., None]))
    cre = wnoise(N, 5); rough = np.where(sock, .9, .42 + .05 * w + .02 * cre); H = np.where(sock, (L - nd.gaussian_filter(L, 6)) * .6, det * .30 + wnoise(N, 1.2) * .10)
    save("shoes", alb, H, rough, np.zeros((N, N)), np.ones((N, N)), .8)

def crest(N=512, S=4):
    n = N * S; im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im); g = (206, 164, 82, 255); dk = (92, 18, 30, 255); u = lambda *p: [(a * n, b * n) for a, b in p]
    def shield(k):
        o = [(.5 - .33 * k, .17 + .03 * (1 - k) * 4), (.5 + .33 * k, .17 + .03 * (1 - k) * 4)]; pts = [(.5 - .33 * k, .5 - .34 * k), (.5, .5 - .39 * k), (.5 + .33 * k, .5 - .34 * k)]
        for i in range(21): t = i / 20; pts.append((.5 + .33 * k * np.cos(t * np.pi / 2) ** .75, .5 + .02 * k + .42 * k * np.sin(t * np.pi / 2)))
        for i in range(21): t = 1 - i / 20; pts.append((.5 - .33 * k * np.cos(t * np.pi / 2) ** .75, .5 + .02 * k + .42 * k * np.sin(t * np.pi / 2)))
        return u(*pts)
    d.polygon(shield(1.0), fill=g); d.polygon(shield(.92), fill=dk); 
    # hills (Aravalli), sun, open book
    d.pieslice([.40 * n, .235 * n, .60 * n, .435 * n], 180, 360, fill=g)
    for a in range(0, 181, 22): r = np.radians(a); d.line(u((.5 + .115 * np.cos(r), .335 - .115 * np.sin(r)), (.5 + .165 * np.cos(r), .335 - .165 * np.sin(r))), fill=g, width=int(.012 * n))
    d.polygon(u((.21, .52), (.34, .385), (.42, .45), (.53, .355), (.66, .46), (.72, .41), (.79, .52)), fill=g)
    for s in (-1, 1): d.polygon(u((.5, .60), (.5 + s * .10, .565), (.5 + s * .21, .585), (.5 + s * .19, .725), (.5 + s * .09, .71), (.5, .745)), fill=g)
    for i in range(3):
        for s in (-1, 1): d.line(u((.5 + s * .03, .625 + i * .032), (.5 + s * .17, .612 + i * .032)), fill=dk, width=int(.008 * n))
    im = im.resize((N, N), Image.LANCZOS); a = np.asarray(im).astype(np.float32); y, x = np.mgrid[:N, :N]
    th = np.sin((x * .5 + y) * 2 * np.pi / 5) * .5 + .5; L = a[..., :3].mean(-1); a[..., :3] *= (.80 + .24 * th)[..., None]
    H = (L > 90) * 2.0 + th * .9; al = a[..., 3] / 255; H = nd.gaussian_filter(H, 1.0); alb = np.where(al[..., None] < .02, [120, 90, 50], a[..., :3])
    save("crest", alb, H, np.where(L > 90, .42, .7), np.where(L > 90, .55, 0.), np.ones((N, N)), .6)
    Image.fromarray(np.clip(np.concatenate([alb, a[..., 3:]], -1), 0, 255).astype(np.uint8)).save(f"{OUT}/crest_albedo.png")

def kurta(N=1024):
    """ivory silk with small gold motifs and a maroon and gold zari border at the hem (v = 0 is the hem)"""
    y, x = np.mgrid[:N, :N]; v = 1 - y / N; u = x / N; w = wnoise(N, .8); sl = nd.gaussian_filter(RG.standard_normal((N, N)), (5, .6)); sl /= sl.std()
    a = np.tile(np.array([224, 212, 190.]), (N, N, 1)) * (1 + .012 * w + .016 * sl)[..., None]; gold, mar = np.array([190, 146, 70.]), np.array([96, 24, 42.])
    cx, cy = (u * 16 + .5 * (np.floor(v * 14) % 2)) % 1 - .5, (v * 14) % 1 - .5; r, t = np.hypot(cx, cy), np.arctan2(cy, cx); m = ss(.02, -.02, r - (.12 + .05 * np.cos(4 * t))) * (v > .16)
    b = (v < .13); a = np.where(b[..., None], mar * (1 + .04 * w[..., None]), a); px = (u * 40) % 1 - .5
    z = ss(.006, .003, np.abs(v - .13)) + ss(.006, .003, np.abs(v - .115)) + ss(.007, .004, np.abs(v - .012)) + ss(.02, -.02, np.hypot(px, (v - .065) * 40 * 1.0) - (.34 + .10 * np.cos(4 * np.arctan2((v - .065) * 40, px)))) * b
    m = np.clip(m + z, 0, 1); a = a * (1 - m[..., None]) + gold * m[..., None]; H = m * 1.2 + sl * .15; save("kurta", a, H, .62 - .22 * m, m * .5, np.ones((N, N)), .5)

def jacket(N=1024):
    """Nehru jacket, charcoal raw silk. Planar atlas: left half front (x -.30..+.30 m), right half back; v follows the height in metres (0 = hem, 1 = .80 m)"""
    y, x = np.mgrid[:N, :N]; v = (1 - y / N) * .80; f = x < N / 2; X = (x % (N // 2)) / (N / 2) * .60 - .30; w = wnoise(N, .8); s1 = nd.gaussian_filter(RG.standard_normal((N, N)), (.5, 7)); s1 /= s1.std(); s2 = nd.gaussian_filter(RG.standard_normal((N, N)), (7, .5)); s2 /= s2.std(); br = wnoise(N, 40)
    a = np.array([43, 44, 49.])[None, None] * (1 + .06 * w + .055 * s1 + .035 * s2 + .02 * br)[..., None]; H = s1 * .28 + s2 * .18 + w * .06; ao = np.ones((N, N)); ln = lambda d, t: np.exp(-(d / t) ** 2)
    def groove(m, k=1): nonlocal H, ao; H = H - 3.2 * m * k; ao = ao * (1 - .5 * np.clip(m, 0, 1) * k)
    groove(ln(X - .017, .0012) * f); groove(ln(X - .013, .0006) * f, .35)                                   # overlapping front edge with a row of stitches
    for sx in (-1, 1): groove(ln(v - (.150 + .10 * (np.abs(X) - .13)), .0012) * (np.abs(X * sx - .135) < .062) * f * (X * sx > 0)); groove(ln(v - (.166 + .10 * (np.abs(X) - .13)), .0010) * (np.abs(X * sx - .135) < .062) * f * (X * sx > 0), .8)
    groove(ln(v - .435 - .06 * (X - .1), .0012) * (np.abs(X - .105) < .045) * f); groove(ln(v - .455 - .06 * (X - .1), .0010) * (np.abs(X - .105) < .045) * f, .8)   # welted pockets
    groove(ln(X, .0009) * ~f, .7); groove(ln(v - .012, .0008), .5)
    big = nd.gaussian_filter(RG.standard_normal((N, N)), (10, 30)); big /= big.std(); H = H + big * 1.1 * np.exp(-((v - .26) / .10) ** 2)
    a = a * ao[..., None]; save("jacket", a, H, .80 - .05 * np.clip(s1, -1, 1), np.zeros((N, N)), ao, .5)

NAVY, CHAR, WHITE, MAROON = [25, 31, 52], [56, 57, 62], [228, 231, 235], [84, 15, 29]
JOB = dict(suit_m=lambda: suit("suit_m", NAVY, CHAR, WHITE, MAROON), suit_f=lambda: suit("suit_f", NAVY, CHAR, WHITE, MAROON),
           suit_t=lambda: suit("suit_t", [60, 24, 37], [222, 212, 194], [222, 212, 194], [222, 212, 194], False), shirt=shirt, sweater=sweater, kurta=kurta, shoes=shoes, crest=crest, kurta_m=lambda: shirt(name="kurta_m", tint=[238, 229, 208]), jacket=jacket)
if __name__ == "__main__":
    for j in sys.argv[1:] or JOB: JOB[j](); print("cloth", j, flush=True)
