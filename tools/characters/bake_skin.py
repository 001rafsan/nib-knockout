"""Bakes the skin atlas (albedo, normal, roughness) and the brow card texture for one character.
system python: bake_skin.py id [size]"""
import sys, os, json, glob, re
import numpy as np
np.seterr(all="ignore"); import warnings; warnings.filterwarnings("ignore")
from PIL import Image, ImageDraw
from scipy import ndimage as nd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout as LY
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))
DATA = ROOT + "/assets-src/blender-profile/extensions/.user/user_default/mpfb/data"
BASE = ROOT + "/assets-src/blender-profile/extensions/user_default/mpfb/data/3dobjs/base.obj"
OUT = ROOT + "/assets-src/build/skins"
os.makedirs(OUT, exist_ok=True)

# ---------- colour ----------
def s2l(c): c = c / 255.0; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def l2s(c): c = np.clip(c, 0, 1); return 255 * np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
MX = np.array([[.4124564, .3575761, .1804375], [.2126729, .7151522, .0721750], [.0193339, .1191920, .9503041]])
WP = np.array([.95047, 1, 1.08883])
def rgb2lab(c):
    x = s2l(c.astype(np.float32)) @ MX.T / WP
    f = np.where(x > .008856, np.cbrt(np.maximum(x, 0)), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1).astype(np.float32)
def lab2rgb(l):
    fy = (l[..., 0] + 16) / 116; f = np.stack([fy + l[..., 1] / 500, fy, fy - l[..., 2] / 200], -1)
    x = np.where(f ** 3 > .008856, f ** 3, (f - 16 / 116) / 7.787) * WP
    return l2s(x @ np.linalg.inv(MX).T)

# ---------- base mesh ----------
def load_obj(fn):
    v, vt, f, g = [], [], [], ''
    for l in open(fn):
        p = l.split()
        if not p: continue
        if p[0] == 'v': v.append([float(x) for x in p[1:4]])
        elif p[0] == 'vt': vt.append([float(x) for x in p[1:3]])
        elif p[0] == 'g': g = p[1]
        elif p[0] == 'f': f.append((g, [(int(q.split('/')[0]) - 1, int(q.split('/')[1]) - 1 if '/' in q and q.split('/')[1] else -1) for q in p[1:]]))
    return np.array(v), np.array(vt), f

def raster(tris_uv, vals, N, out=None):
    """gouraud raster; tris_uv (T,3,2) in pixels, vals (T,3,C)"""
    C = vals.shape[2]
    img = np.zeros((N[1], N[0], C), np.float32); ok = np.zeros((N[1], N[0]), bool)
    for t, a in zip(tris_uv, vals):
        x0, y0 = np.floor(t.min(0)).astype(int) - 1; x1, y1 = np.ceil(t.max(0)).astype(int) + 2
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, N[0]), min(y1, N[1])
        if x1 <= x0 or y1 <= y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        d = (t[1, 1] - t[2, 1]) * (t[0, 0] - t[2, 0]) + (t[2, 0] - t[1, 0]) * (t[0, 1] - t[2, 1])
        if abs(d) < 1e-9: continue
        w0 = ((t[1, 1] - t[2, 1]) * (X - t[2, 0]) + (t[2, 0] - t[1, 0]) * (Y - t[2, 1])) / d
        w1 = ((t[2, 1] - t[0, 1]) * (X - t[2, 0]) + (t[0, 0] - t[2, 0]) * (Y - t[2, 1])) / d
        w2 = 1 - w0 - w1; m = (w0 >= -.02) & (w1 >= -.02) & (w2 >= -.02)
        img[y0:y1, x0:x1][m] = w0[m][:, None] * a[0] + w1[m][:, None] * a[1] + w2[m][:, None] * a[2]
        ok[y0:y1, x0:x1] |= m
    return img, ok

def posmap(N=1024):
    c = f"{OUT}/_pos{N}.npz"
    if os.path.exists(c): z = np.load(c); return z['p'], z['r'], z['uvv'], z['u2']
    v, vt, f = load_obj(BASE); T, A, R = [], [], []
    uvv = np.full((len(v), 2), np.nan, np.float32)   # atlas uv per vertex (head region preferred)
    grp = json.load(open(ROOT + "/assets-src/build/basegroups.json"))
    gm = np.zeros((len(v), 3), np.float32)
    for i, n in enumerate(("lips", "scalp", "ears")): gm[grp[n], i] = 1
    for g, q in f:
        if g != 'body': continue
        uv = np.array([vt[t] for _, t in q]); r = LY.find(*uv.mean(0))
        if not r: continue
        a = np.array([LY.remap(r, *x) for x in uv]); vi = [i for i, _ in q]
        if r[0] == 'head': uvv[vi] = a
        px = np.stack([a[:, 0] * N, (1 - a[:, 1]) * N], 1); ri = [x[0] for x in LY.REG].index(r[0])
        for k in range(1, len(q) - 1):
            s = [0, k, k + 1]; T.append(px[s]); A.append(np.concatenate([v[[vi[j] for j in s]], gm[[vi[j] for j in s]], np.full((3, 1), ri + 1)], 1))
    img, ok = raster(np.array(T), np.array(A), (N, N))
    img[~ok] = 0
    # fill gutters from the nearest texel
    idx = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True)
    img = img[idx[0], idx[1]]
    np.savez(c, p=img[..., :3], r=img[..., 3:], uvv=uvv, u2=ok); return img[..., :3], img[..., 3:], uvv, ok

def atlas_from(path, N, mode='RGB'):
    im = Image.open(path).convert(mode); W = im.size[0]; out = Image.new(mode, (N, N), im.getpixel((W // 2, W // 3)) if mode == 'RGB' else 0)
    for n, s, rot, t in LY.REG:
        a = im.crop([int(round(x * W)) for x in s])
        if rot: a = a.transpose(Image.ROTATE_270)
        box = [int(round(x * N)) for x in t]
        out.paste(a.resize((box[2] - box[0], box[3] - box[1]), Image.LANCZOS), box[:2])
    return np.asarray(out).astype(np.float32)

def gauss(p, c, s): d = (p - np.array(c)) / np.array(s); return np.exp(-(d ** 2).sum(-1))
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def bl(x, s): return nd.gaussian_filter(x, s)

def skin_png(name):
    d = f"{DATA}/skins/{name}"
    return [f"{d}/{f}" for f in sorted(os.listdir(d)) if f.endswith('.png') and not re.search('NRM|SPEC', f)][0]

def bake(id, N=2048, out=None):
    sp = json.load(open(ROOT + "/tools/characters/spec.json"))["characters"][id]
    rng = np.random.default_rng(abs(hash(id)) % 1 + sum(map(ord, id)))
    male = sp["sex"] == "m"
    P0, R0, uvv, _ = posmap(1024); z = N / 1024
    P = np.stack([nd.zoom(P0[..., i], z, order=1) for i in range(3)], -1) if z != 1 else P0
    R = np.stack([nd.zoom(R0[..., i], z, order=1 if i < 3 else 0) for i in range(4)], -1) if z != 1 else R0
    lips, scalp, ears, reg = R[..., 0], R[..., 1], R[..., 2], np.round(R[..., 3])
    ax = np.abs(P[..., 0]); y = P[..., 1]; zz = P[..., 2]; A = np.stack([ax, y, zz], -1)
    head = reg == 1; hands = (reg == 2) | (reg == 3); px = N / 2048
    face = head & (zz > .7) & (y > 6.1) & (y < 8.0) & (scalp < .2)
    lab = rgb2lab(atlas_from(skin_png(sp["skin_base"]), N))
    # source scalp stubble has to go: hair covers it, but the hairline must not show brown fuzz on the forehead
    s1, s2, s3 = 2.0 * px, 9 * px, 60 * px
    blur = lambda s: np.stack([bl(lab[..., i], s) for i in range(3)], -1)
    b1, b2, b3 = blur(s1), blur(s2), blur(s3)
    ref = np.median(lab[face], 0)
    tgt = rgb2lab(np.array(sp["skin"], np.float32)[None, None])[0, 0]
    tgt[1] *= .94; tgt[2] *= .97
    k = tgt[0] / ref[0]
    # broad tone variation reduced, medium kept, pores kept in full
    out_lab = np.zeros_like(lab)
    hair_src = ss(.05, .6, bl(scalp, 10 * px)) * head
    wl = .50 * (1 - hair_src * .9)
    out_lab[..., 0] = tgt[0] + wl * np.clip(b3[..., 0] - ref[0], -9, 7) * k + (1 - hair_src * .8) * ((b2 - b3)[..., 0] * .85 * k + (b1 - b2)[..., 0] * 1.0 * k + (lab - b1)[..., 0] * 1.25 * k)
    for i, w in ((1, .55), (2, .45)):
        out_lab[..., i] = tgt[i] + (1 - hair_src) * (w * np.clip(b3[..., i] - ref[i], -5, 5) + .8 * (b2 - b3)[..., i] + .9 * (lab - b2)[..., i])
    L, a, b = out_lab[..., 0], out_lab[..., 1], out_lab[..., 2]
    dark = 1 - np.clip((tgt[0] - 35) / 35, 0, 1)
    # regional colour of Indian skin: warmer darker lids, forehead and jaw slightly deeper, cheeks and nose tip warmer
    eye = gauss(A, (.32, 7.26, 1.33), (.27, .19, .5)) * head
    under = gauss(A, (.29, 7.06, 1.40), (.21, .10, .5)) * head
    L -= eye * (6.5 + 2 * dark) + under * sp.get("undereye", 2.2); a += eye * 2.2; b -= eye * 1.0
    fore = gauss(A, (0, 7.95, 1.2), (.7, .32, .8)) * head; L -= fore * 1.8
    L -= gauss(A, (.22, 6.62, 1.42), (.16, .22, .4)) * head * 1.4
    cheek = gauss(A, (.48, 6.95, 1.25), (.22, .22, .5)) * head; a += cheek * (2.6 if not male else 1.6); L += cheek * .6
    nose = gauss(A, (0, 6.95, 1.68), (.18, .16, .25)) * head; a += nose * 1.8; L -= nose * .5
    L -= ss(6.35, 5.9, y) * head * 1.5
    # slow blotchiness so it never looks airbrushed
    n1 = bl(rng.standard_normal((N, N)), 14 * px); n1 /= n1.std(); n2 = bl(rng.standard_normal((N, N)), 34 * px); n2 /= n2.std()
    L += n1 * .55 + n2 * .6; a += n2 * .45 + np.roll(n1, 97, 0) * .35; b += np.roll(n2, 211, 1) * .4
    # pores and fine grain (source has only ~0.35 mm per texel)
    g1 = rng.standard_normal((N, N)); fine = bl(g1, .8 * px) - bl(g1, 2.2 * px); fine /= fine.std()
    g2 = rng.standard_normal((N, N)); mid = bl(g2, 1.8 * px) - bl(g2, 4.5 * px); mid /= mid.std()
    pores = -np.clip(-(fine * .6 + mid * .7) - .75, 0, 2.2)
    pz = (.35 + .9 * gauss(A, (.12, 6.98, 1.6), (.24, .25, .5)) + .6 * cheek + .3 * fore) * (head | (reg == 4)) + .35 * hands
    pz = pz * (1 - ss(.1, .7, bl(lips, 2 * px))) * (1 - .6 * eye) * (1 if male else .7) * sp.get("pores", 1)
    L += (pores * 1.5 + fine * .35) * pz
    # a few moles / marks
    fy, fx = np.nonzero(face & (lips < .05) & (eye < .15))
    yy, xx = np.mgrid[-9:10, -9:10] * 1.0
    for _ in range(sp.get("moles", 5)):
        j = rng.integers(len(fy)); r = rng.uniform(1.1, 2.6) * px; m = np.exp(-(yy ** 2 + xx ** 2) / (2 * r * r)) * rng.uniform(.4, 1)
        cy, cx = fy[j], fx[j]
        if 10 < cy < N - 10 and 10 < cx < N - 10: L[cy - 9:cy + 10, cx - 9:cx + 10] -= m * 13; a[cy - 9:cy + 10, cx - 9:cx + 10] += m * 2
    # age lines: forehead, crow's feet, nose to mouth, between the brows; darkened a little here, carved in the normal map below
    crease = np.zeros((N, N), np.float32)
    if sp.get("age", 0) > 40:
        w1 = bl(rng.standard_normal((N, N)), 40 * px); w1 /= w1.std(); br = .55 + .45 * np.clip(bl(rng.standard_normal((N, N)), 26 * px) / .008, -1, 1)
        for yy0, wd, k_ in ((7.72, .50, .9), (7.84, .56, 1), (7.965, .50, .75)): crease = np.maximum(crease, k_ * np.exp(-((y - yy0 - .03 * np.cos(ax * 5) - .012 * w1) / .0085) ** 2) * ss(wd + .12, wd - .10, ax) * (zz > .9))
        for sl, o_ in ((.42, .055), (.08, .0), (-.30, -.045)): d_ = (y - 7.20 - o_) - sl * (ax - .60); crease = np.maximum(crease, .7 * np.exp(-(d_ / .0075) ** 2) * ss(.555, .60, ax) * ss(.74, .67, ax) * ss(.72, .84, zz))
        nl_x = np.interp(y, [6.52, 6.66, 6.80, 6.93, 7.02], [.345, .345, .315, .245, .19]); crease = np.maximum(crease, 1.1 * np.exp(-((ax - nl_x) / .013) ** 2) * ss(6.50, 6.62, y) * ss(7.03, 6.95, y) * (zz > .9))
        crease = np.maximum(crease, .6 * np.exp(-((ax - .065 - .02 * (y - 7.45)) / .0085) ** 2) * ss(7.33, 7.40, y) * ss(7.60, 7.50, y)); crease = bl(crease * br * head, .9 * px); L -= crease * 5.5; a += crease * 1.0
    # lips
    lm = np.clip(bl(lips, 2.2 * px) * 1.15 - .08, 0, 1)
    lt = tgt + (np.array([-10.5, 5.0, -4.0]) if male else np.array([-11, 9.5, -4.5]))
    det = (lab - b2)[..., 0] * 1.1 + (b2 - b3)[..., 0] * .25
    wm = lm * (.72 if male else .82)
    L[:] = L * (1 - wm) + (lt[0] + det - 3 * ss(.0, .05, np.abs(y - 6.62) < .012)) * wm; a[:] = a * (1 - wm) + lt[1] * wm; b[:] = b * (1 - wm) + lt[2] * wm
    # mouth interior / eye sockets dark
    inner = (reg == 5) | (reg == 6)
    # beard shadow
    if male and sp.get("stubble", 0) > 0:
        by = 6.70 + .55 * ss(.42, .80, ax)              # upper edge rises to the sideburn
        beard = ss(.05, -.10, y - by) * ss(6.05, 6.32, y + .18 * ss(.9, 1.3, zz)) * head * ss(.05, .35, zz)
        must = gauss(A, (.0, 6.795, 1.55), (.27, .055, .3)) * 1.0
        philtrum = 1 - .55 * gauss(A, (0, 6.80, 1.57), (.035, .09, .3))
        beard = np.clip(np.maximum(beard * (1 - gauss(A, (.12, 6.55, 1.45), (.10, .05, .4)) * .5), must * philtrum), 0, 1) * (1 - np.clip(lm * 1.6, 0, 1))
        beard = bl(beard, 5 * px); st = sp["stubble"]
        dn = rng.standard_normal((N, N)); dots = nd.gaussian_filter(dn, (1.15 * px, .6 * px)); dots /= dots.std(); dots = np.clip(dots - .7, 0, 1.6)
        L -= beard * st * (5.0 + dots * 9); a -= beard * st * 2.0; b -= beard * st * 4.5
    # scalp: short dark roots, follicle texture
    # only a faint tint with a 2-3 cm soft edge: the hair meshes bring their own soft scalp layer (hair_cap)
    hm = ss(.15, .95, bl(scalp * head, 42 * px)) * head
    hn = rng.standard_normal((N, N)); hn = nd.gaussian_filter(hn, (3 * px, .8 * px)); hn /= hn.std()
    cover = np.clip(hm * (1 + hn * .15), 0, 1) * sp.get("scalp", .25)
    hc = np.array([13, 1.5, 2.5]); 
    for i, ch_ in enumerate((L, a, b)): ch_[:] = ch_ * (1 - cover * .93) + (hc[i] + (hn * 2.2 if i == 0 else 0)) * cover * .93
    # soft shadow under the brows
    brow = brow_mask(sp, uvv, N)
    bs = bl(brow, 5 * px); L -= bs * 7; b -= bs * 2
    # hands: darker knuckles, lighter palms (source tone kept)
    if hands.any(): L[hands] -= 1.0
    L[inner] = np.minimum(L[inner], 34); 
    rgb = lab2rgb(np.stack([np.clip(L, 3, 96), a, b], -1))
    sk = reg == 5; rgb[sk] = rgb[sk] * [.75, .42, .40]
    rgb[inner] *= .20   # no light reaches the mouth cavity
    rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    # ---- normal: from skin luminance detail plus pores
    hf = (lab - blur(5 * px))[..., 0]
    H = np.clip(hf, -8, 8) * .10 + (pores * .55 + fine * .10 + mid * .08) * pz
    H -= bl(crease, 2.2 * px) * 2.6
    lines = nd.gaussian_filter(rng.standard_normal((N, N)), (5 * px, .8 * px)); lines /= lines.std()
    H += lm * lines * .32
    H = H * (1 - cover * .7) + hn * .35 * cover
    H *= 1 - inner
    gx = nd.sobel(H, 1) / 8 / px; gy = nd.sobel(H, 0) / 8 / px; st = .55
    nx, ny = -gx * st, gy * st; nl = np.sqrt(nx * nx + ny * ny + 1)
    nrm = np.stack([nx / nl, ny / nl, 1 / nl], -1); nrm = ((nrm * .5 + .5) * 255).round().astype(np.uint8)
    # ---- roughness
    tz = gauss(A, (0, 7.0, 1.6), (.2, .3, .4)) + .75 * gauss(A, (0, 7.8, 1.35), (.45, .28, .5)) + .5 * cheek
    rgh = .60 - .13 * np.clip(tz, 0, 1) * head - .17 * lm + .03 * pores * pz * -1 + .05 * n1 * .4 + .12 * cover
    rgh = np.where(inner, 1.0, np.clip(rgh, .3, .9))
    orm = np.stack([np.where(inner, .15, 1.0), rgh, np.zeros_like(rgh)], -1); orm = (orm * 255).round().astype(np.uint8)
    Image.fromarray(rgb).save(f"{OUT}/{id}_albedo.png"); Image.fromarray(nrm).save(f"{OUT}/{id}_normal.png"); Image.fromarray(orm).save(f"{OUT}/{id}_orm.png")
    brow_card(sp, uvv, id)

# ---------- brows: MindFront's strand models projected through their mhclo mapping into the face UV ----------
BROW = (-.80, 7.30, .80, 7.86)   # informative only
def strands(sp, uvv):
    d = f"{DATA}/eyebrows/{sp['brow']}"; mh = glob.glob(d + "/*.mhclo")[0]
    uv, on = [], False
    for l in open(mh):
        p = l.split()
        if p and p[0] == 'verts': on = True; continue
        if on and len(p) == 1 and p[0].isdigit(): uv.append(uvv[int(p[0])])
        elif on and len(p) >= 6 and p[0].isdigit():
            i = [int(x) for x in p[:3]]; w = np.array([float(x) for x in p[3:6]]); uv.append((uvv[i] * w[:, None]).sum(0) / w.sum())
        elif on and p and not p[0].isdigit(): break
    _, _, f = load_obj(glob.glob(d + "/*.obj")[0])
    return np.array(uv), [[i for i, _ in q] for _, q in f]
def draw_strands(sp, uvv, rect, W, H, ssf=3):
    uv, f = strands(sp, uvv); im = Image.new('L', (W * ssf, H * ssf), 0); d = ImageDraw.Draw(im)
    q = np.stack([(uv[:, 0] - rect[0]) / (rect[2] - rect[0]) * W * ssf, ((1 - uv[:, 1]) - rect[1]) / (rect[3] - rect[1]) * H * ssf], 1)
    for k in f:
        pts = q[k]
        if np.isfinite(pts).all(): d.polygon([tuple(x) for x in pts], fill=255)
    return np.asarray(im.resize((W, H), Image.BOX)).astype(np.float32) / 255
def eye_tex():
    a = np.asarray(Image.open(DATA + "/eyes/materials/brown_eye.png").convert('RGBA')).astype(np.float32); lab = rgb2lab(a[..., :3]); N = a.shape[0]
    yy, xx = np.mgrid[:N, :N]; out = lab.copy()
    for cx, cy in ((.7065, .297), (.291, .7098)):
        r = np.hypot(xx / N - cx, yy / N - cy); ir = ss(.121, .108, r); w = r < .30
        L = lab[..., 0]; fib = (L - nd.gaussian_filter(L, 9)); lim = ss(.085, .115, r)
        iL = 7.5 + 4.5 * ss(.035, .075, r) - 8 * lim + fib * 1.3; pup = ss(.040, .034, r); iL = iL * (1 - pup) + 1.5 * pup
        for i, (v, s_) in enumerate(((iL, None), (np.where(pup > .5, 0, 9.0), None), (np.where(pup > .5, 0, 12.0), None))):
            out[..., i] = np.where(w, out[..., i] * (1 - ir) + v * ir, out[..., i])
        sc = w * (1 - ir); out[..., 0] = np.where(w, out[..., 0] * (1 - .12 * sc) - sc * ss(.10, .22, r) * 6, out[..., 0]); out[..., 1] = np.where(w, out[..., 1] * (1 - .35 * sc), out[..., 1])
    a[..., :3] = lab2rgb(out); Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(OUT + "/eyes.png")
def brow_mask(sp, uvv, N): return draw_strands(sp, uvv, (0, 0, 1, 1), N, N, 1)
def brow_rect(uvv):
    v, _, _ = load_obj(BASE); z = posmap(1024)[2]
    m = (np.abs(v[:, 0]) < .82) & (v[:, 1] > 7.30) & (v[:, 1] < 7.90) & (v[:, 2] > .8) & np.isfinite(z[:, 0]); u = z[m]
    return float(u[:, 0].min()), float(1 - u[:, 1].max()), float(u[:, 0].max()), float(1 - u[:, 1].min())
def brow_card(sp, uvv, id):
    r = brow_rect(uvv); W, H = 1024, 256
    a = np.clip(draw_strands(sp, uvv, r, W, H, 4) * sp.get("brow_density", .92), 0, 1)
    rng = np.random.default_rng(3); n = nd.gaussian_filter(rng.standard_normal((H, W)), (1, 5)); n /= n.std()
    c = np.array(sp.get("brow_color", [34, 25, 20]), np.float32)[None, None] * (1 + .22 * n[..., None])
    im = np.concatenate([np.clip(c, 0, 255), a[..., None] * 255], -1).astype(np.uint8)
    Image.fromarray(im, 'RGBA').save(f"{OUT}/{id}_brow.png")
    json.dump(r, open(f"{OUT}/_browrect.json", "w"))

if __name__ == "__main__":
    ids = sys.argv[1].split(',')
    if ids == ['all']: ids = list(json.load(open(ROOT + "/tools/characters/spec.json"))["characters"])
    if not os.path.exists(OUT + "/eyes.png"): eye_tex()
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 2048
    for i in ids: bake(i, n); print("baked", i, flush=True)
