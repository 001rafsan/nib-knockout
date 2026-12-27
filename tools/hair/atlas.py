"""Paints the shared strand atlas (2K) and the tileable scalp/stubble texture (1K). Plain python3 + numpy + Pillow.
Atlas rows (px from top, strand roots at the top of every tile): see TILES, also imported by the Blender side."""
import sys, os, json
S = 2048
def tiles():
    T = {}
    def row(y0, y1, n, names):
        w = S // n
        for i, k in enumerate(names): T.setdefault(k, []).append((i*w+3, y0+3, (i+1)*w-3, y1-3))
    row(0, 1216, 9, ['long']*4 + ['mid']*2 + ['wisp']*2 + ['fine'])
    row(1216, 1856, 12, ['chop']*4 + ['tuft']*3 + ['short']*1 + ['edge']*2 + ['swisp']*2)
    row(1856, 2048, 16, ['baby']*16)
    return T
#            strands, sub-clumps, strand px, tip convergence, tip dropout start, wave px, edge fill
# chop/tuft/short: fewer, thicker strands gathered in clear locks because those cards are small on screen
KIND = {
 'long': (300, 30, 1.5, .16, .60, 5, .99), 'mid': (175, 21, 1.45, .16, .48, 7, .97),
 'wisp': (38, 11, 1.4, .25, .40, 12, .9),  'fine': (13, 7, 1.4, .15, .4, 14, .9),
 'chop': (250, 14, 1.6, .13, .46, 5, .98), 'tuft': (170, 11, 1.6, .24, .40, 7, .93),
 'edge': (74, 17, 1.4, .10, .30, 6, .95),
 'short': (140, 14, 1.6, .15, .38, 5, .96), 'swisp': (26, 8, 1.5, .28, .35, 8, .88),
 'baby': (14, 8, 1.25, .12, .22, 9, .92)}
def main(out):
    import numpy as np
    from PIL import Image
    rng = np.random.default_rng(7)
    col = np.zeros((S, S)); A = np.zeros((S, S)); nx = np.zeros((S, S)); rough = np.full((S, S), .55); ao = np.ones((S, S))
    for kind, rects in tiles().items():
        M, sub, wpx, conv, drop, wave, fill = KIND[kind]
        for (x0, y0, x1, y1) in rects:
            W, Hh = x1-x0, y1-y0; v = (np.arange(Hh)+.5)/Hh
            c = np.zeros((Hh, W)); a = np.zeros((Hh, W)); n = np.zeros((Hh, W)); r = np.full((Hh, W), .55); o = np.ones((Hh, W))
            sc = np.sort(rng.uniform(.08, .92, sub)); sph = rng.uniform(0, 6.28, (sub, 3)); send = -rng.uniform(0, 1, sub)**1.6*(.42 if kind in ('chop', 'tuft', 'short') else .30)
            swt = rng.uniform(.4, 1, sub); stone = rng.normal(0, .095, sub)
            order = np.sort(rng.random(M))                       # depth: 0 back .. 1 front
            for z in order:
                u0 = .5+(rng.random()-.5)*fill
                g = int(np.argmin(np.abs(sc-u0)+rng.normal(0, .035, sub)))
                e = sub and send[g]
                # path: root position, pulled to its sub-clump and to the tile centre at the tip
                pull = (.74 if kind in ('chop', 'tuft') else .60)*v**.8*swt[g]; gx = sc[g]+(.5-sc[g])*conv*v**1.5
                x = u0*(1-pull)+(gx+(u0-sc[g])*.25)*pull
                lf = (np.sin(v*3.1+sph[g, 0])*.6+np.sin(v*6.7+sph[g, 1])*.4)*wave
                own = np.sin(v*rng.uniform(2, 9)+rng.uniform(0, 6.28))*wave*rng.uniform(.05, .35)
                stray = (rng.random() < .07)*rng.normal(0, .1)*v**2*W
                px = x*W+lf*np.minimum(1, v*2)+own*v+stray
                px = np.clip(px, 2, W-3)
                end = min(1, (drop+(1-drop)*rng.random()**.6)+e*.6)*(.995); start = rng.uniform(0, .16)**1.0 if kind in ('chop', 'tuft', 'short', 'swisp') else rng.uniform(0, .34) if kind == 'edge' else rng.uniform(0, .12) if kind == 'baby' else rng.uniform(0, .05)
                w = wpx*rng.uniform(.75, 1.3)*np.clip((end-v)/.30, 0, 1)**.7*(.8+.2*np.minimum(1, v*8))*(np.clip((v-start)/.16, .25, 1) if kind in ('edge', 'baby') else 1)
                tone = .70+.20*z+stone[g]+rng.normal(0, .11)
                lk = 1/max(sub, 1)*.62; q = np.clip((px/W-(sc[g]*(1-.0)+(gx-sc[g])*np.clip(v, 0, 1)))/lk, -1, 1); tone = tone*(1-.34*q**2*np.clip(.35+v, 0, 1)); tone = tone*(.72+.28*np.minimum(1, v*3.2))*(1+.10*v)          # darker roots, slightly lighter tips
                rr = .5+rng.normal(0, .07)
                base = np.floor(px).astype(int)
                on = (v < end) & (v >= start)
                for k in range(-4, 5):
                    xi = base+k; d = (xi+.5-px); hw = w*.5+.35
                    cov = np.clip(hw-np.abs(d)+.5, 0, 1)*on*np.clip(w*1.3, 0, 1)
                    ok = (xi >= 0) & (xi < W) & (cov > 0)
                    yy = np.nonzero(ok)[0]; xx = xi[ok]; cv = cov[ok]
                    prof = 1-.22*np.clip(np.abs(d[ok])/np.maximum(hw[ok], .4), 0, 1)
                    c[yy, xx] = c[yy, xx]*(1-cv)+tone[ok]*prof*cv
                    n[yy, xx] = n[yy, xx]*(1-cv)+np.clip(d[ok]/np.maximum(hw[ok], .5), -1, 1)*.5*cv+q[ok]*.15*cv
                    r[yy, xx] = r[yy, xx]*(1-cv)+rr*cv
                    o[yy, xx] = o[yy, xx]*(1-cv)+(.55+.45*z)*cv
                    a[yy, xx] = a[yy, xx]+(1-a[yy, xx])*cv
            # colour bleed so mips never pick up black
            cc = c.copy(); aa = a.copy()
            for _ in range(24):
                m = aa < .02
                sm = lambda q: (np.roll(q, 1, 1)+np.roll(q, -1, 1)+np.roll(q, 1, 0)+np.roll(q, -1, 0))
                den = sm((aa >= .02)*1.); num = sm(np.where(aa >= .02, cc/np.maximum(aa, .02)*np.where(a >= .02, 1, 1), 0))
                fillv = np.where(den > 0, num/np.maximum(den, 1), 0)
                upd = m & (den > 0); cc = np.where(upd, fillv, cc); aa = np.where(upd, 1., aa)
            un = np.where(a >= .02, c/np.maximum(a, .02), cc); un = np.where(un <= 0.01, .7, un)
            col[y0:y1, x0:x1] = np.clip(un, 0, 1); A[y0:y1, x0:x1] = a; nx[y0:y1, x0:x1] = n; rough[y0:y1, x0:x1] = r; ao[y0:y1, x0:x1] = o
    col[col == 0] = .7
    tint = np.stack([col*1.0, col*.985, col*.965], -1)
    to8 = lambda q: (np.clip(q, 0, 1)*255+.5).astype(np.uint8)
    Image.fromarray(np.dstack([to8(tint), to8(A)]), 'RGBA').save(out+'/hair_atlas_albedo.png')
    nx = np.clip(nx, -.9, .9); nz = np.sqrt(np.maximum(1-nx**2, .1)); Image.fromarray(to8(np.dstack([nx*.5+.5, np.full_like(nx, .5), nz*.5+.5]))).save(out+'/hair_atlas_normal.png')
    Image.fromarray(to8(np.dstack([ao, rough, np.zeros_like(ao)]))).save(out+'/hair_atlas_orm.png')
    # ---- scalp / stubble tile: alpha is a rank-like height (0.5..1) so vertex alpha acts as a density threshold
    N = 1024; h = np.zeros((N, N)); t = np.zeros((N, N)); K = 11000
    cx, cy = rng.random(K)*N, rng.random(K)*N; ln = rng.uniform(26, 78, K); sl = rng.normal(0, .16, K); wd = rng.uniform(1.0, 1.7, K); z = np.sort(rng.random(K)); tn = rng.normal(.74, .1, K)
    for i in range(K):
        L = int(ln[i]); yy = np.arange(L); s = yy/L
        xx = cx[i]+sl[i]*yy+3*np.sin(s*2+i)*s
        for k in (-1, 0, 1, 2):
            xi = np.floor(xx).astype(int)+k; cov = np.clip(wd[i]*(1-s**2*.8)-np.abs(xi+.5-xx)+.3, 0, 1)
            Y = (cy[i]+yy).astype(int) % N; X = xi % N
            h[Y, X] = np.maximum(h[Y, X]*(1-cov*.6), cov*(.45+.55*z[i])*(1-.35*s)); t[Y, X] = t[Y, X]*(1-cov)+(tn[i]*(.8+.2*s))*cov
    g = lambda q: sum(np.roll(q, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1))/9
    hs = h*.75+g(h)*.25; rank = np.empty(N*N); rank[np.argsort(hs.ravel())] = np.linspace(0, 1, N*N); rank = rank.reshape(N, N)
    base = np.where(t > .05, t, .5)*(.55+.45*rank)
    Image.fromarray(np.dstack([to8(np.stack([base, base*.985, base*.965], -1)), to8(.42+.58*rank)]), 'RGBA').save(out+'/hair_cap.png')
    bg = np.full((S, S, 3), (60, 90, 120), float); Image.fromarray(to8((tint*A[..., None]*255+bg*(1-A[..., None]))/255)).resize((1024, 1024), Image.LANCZOS).save(sys.argv[2] if len(sys.argv) > 2 else out+'/../../../../tools/hair/out/atlas_preview.png')
if __name__ == '__main__': main(sys.argv[1])
