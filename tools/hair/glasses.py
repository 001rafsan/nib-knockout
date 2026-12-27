"""Procedural eyewear fitted to a head: lens plane solved against brow, cheeks, nose and lashes; temples run to the ear roots and hook behind them."""
import bpy, os
import numpy as np
from lib import nrm, mix, sm
MM = .001
def loop(pts, n=56):
    P = np.array(pts, float); k = len(P); t = np.linspace(0, k, n, endpoint=False); i = t.astype(int); f = (t-i)[:, None]; p0, p1, p2, p3 = (P[(i+d) % k] for d in (-1, 0, 1, 2)); return .5*(2*p1+(p2-p0)*f+(2*p0-5*p1+4*p2-p3)*f**2+(3*p1-p0-3*p2+p3)*f**3)
def ell(w, h, e, n=56, drop=0.): a = np.linspace(0, 2*np.pi, n, endpoint=False); c, s = np.cos(a), np.sin(a); return np.stack([w/2*np.sign(c)*np.abs(c)**(2/e)*(1-drop*(1-s)/2), h/2*np.sign(s)*np.abs(s)**(2/e)], 1)
# lens outlines in mm, +x = outer side, +y = up
SHAPE = {'wayfarer': loop([(-20.5, 11.5), (-10, 15.5), (6, 16.5), (21, 16.5), (26, 11.5), (24, 0), (18.5, -11), (6, -16.5), (-8, -16), (-17, -10), (-21, 1)]),
         'aviator': loop([(-24, 14), (-10, 19), (8, 20), (22, 15), (28, 4), (25, -11), (14, -23), (0, -27), (-13, -23), (-22, -11), (-26, 3)]),
         'round': ell(46, 45, 2.05), 'clear': loop([(-20.5, 9), (-10, 16.5), (4, 18), (17, 15.5), (23.5, 8), (22.5, -5), (14.5, -15.5), (1, -19), (-12, -16), (-19.5, -6)]),
         'rect': ell(50, 33, 3.6, drop=.10), 'thin': ell(51, 36, 2.9, drop=.12)}
STYLE = {'wayfarer': dict(kind='acetate', rim=3.7, top=1.6, depth=4.2, frame='frame_black', lens='lens_dark', zc=-1.5, cx=2.6), 'aviator': dict(kind='metal', r=.85, frame='frame_gold', lens='lens_gradient', zc=-5., cx=2.8, bar=True),
         'round': dict(kind='metal', r=.80, frame='frame_gunmetal', lens='lens_clear', zc=-1., cx=.5), 'clear': dict(kind='acetate', rim=3.0, top=.6, depth=3.8, frame='frame_crystal', lens='lens_clear', zc=-1., cx=2.0),
         'rect': dict(kind='acetate', rim=2.7, top=.8, depth=3.6, frame='frame_black', lens='lens_clear', zc=-1.5, cx=1.5), 'thin': dict(kind='metal', r=.72, frame='frame_rosegold', lens='lens_clear', zc=-1.5, cx=1.)}
def mats(tex):
    def mk(n, col, metal, rough, alpha=1., img=None):
        m = bpy.data.materials.get(n) or bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough; b.inputs['Alpha'].default_value = alpha; m.use_backface_culling = False
        if img: t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(tex, img), check_existing=True); m.node_tree.links.new(t.outputs[0], b.inputs['Base Color']); m.node_tree.links.new(t.outputs[1], b.inputs['Alpha'])
        m.surface_render_method = 'BLENDED' if alpha < 1 or img else 'DITHERED'; return m
    return {'frame_black': lambda: mk('frame_black', (.008, .008, .009), 0, .16), 'frame_gold': lambda: mk('frame_gold', (.86, .60, .24), 1, .20), 'frame_rosegold': lambda: mk('frame_rosegold', (.80, .48, .33), 1, .24), 'frame_gunmetal': lambda: mk('frame_gunmetal', (.16, .16, .17), 1, .28),
            'frame_crystal': lambda: mk('frame_crystal', (.52, .50, .48), 0, .04, .34), 'frame_tip': lambda: mk('frame_tip', (.012, .010, .010), 0, .25), 'frame_pad': lambda: mk('frame_pad', (.85, .85, .82), 0, .2, .55),
            'lens_dark': lambda: mk('lens_dark', (.010, .011, .012), 0, .04, .93), 'lens_gradient': lambda: mk('lens_gradient', (1, 1, 1), 0, .04, 1., 'lens_gradient.png'), 'lens_clear': lambda: mk('lens_clear', (.92, .96, 1.), 0, .02, .10)}
class B:
    def __init__(s): s.v = []; s.f = []; s.m = []; s.uv = []; s.n = 0
    def grid(s, G, mat, wrapu=False, wrapv=False, uv=None):
        a, b = G.shape[:2]; idx = np.arange(a*b).reshape(a, b)+s.n; i = np.arange(a if wrapu else a-1); j = np.arange(b if wrapv else b-1); I, J = np.meshgrid(i, j, indexing='ij'); q = np.stack([idx[I, J], idx[(I+1) % a, J], idx[(I+1) % a, (J+1) % b], idx[I, (J+1) % b]], -1).reshape(-1, 4)
        s.v.append(G.reshape(-1, 3)); s.f += q.tolist(); s.m += [mat]*len(q); s.uv.append(np.zeros((a*b, 2)) if uv is None else uv.reshape(-1, 2)); s.n += a*b
    def fan(s, ring, c, mat, flip=False):
        n = len(ring); s.v.append(np.vstack([ring, c[None]])); s.uv.append(np.zeros((n+1, 2))); s.f += [([s.n+i, s.n+(i+1) % n, s.n+n] if not flip else [s.n+(i+1) % n, s.n+i, s.n+n]) for i in range(n)]; s.m += [mat]*n; s.n += n+1
def sweep(b, path, mat, ru, rv=None, up=(0, 0, 1), sides=8, e=2., cap=True):
    """tube with superellipse section ru (sideways) x rv (along up)"""
    P = np.array(path); T = nrm(np.gradient(P, axis=0)); U = np.broadcast_to(np.array(up, float), T.shape); U = nrm(U-T*np.sum(U*T, -1, keepdims=True)); W = np.cross(T, U); ru = np.broadcast_to(ru, (len(P),)); rv = ru if rv is None else np.broadcast_to(rv, (len(P),))
    a = np.linspace(0, 2*np.pi, sides, endpoint=False)+np.pi/sides; c, d = np.cos(a), np.sin(a); c, d = np.sign(c)*np.abs(c)**(2/e), np.sign(d)*np.abs(d)**(2/e); G = P[:, None]+W[:, None]*(c[None]*ru[:, None])[..., None]+U[:, None]*(d[None]*rv[:, None])[..., None]; b.grid(G, mat, wrapv=True)
    if cap: b.fan(G[0], P[0], mat, True); b.fan(G[-1], P[-1], mat)
def spline(pts, n):
    P = np.array(pts, float); P = np.vstack([2*P[0]-P[1], P, 2*P[-1]-P[-2]]); k = len(P)-3; t = np.linspace(0, k-1e-6, n); i = t.astype(int); f = (t-i)[:, None]; p0, p1, p2, p3 = (P[i+d] for d in range(4)); return .5*(2*p1+(p2-p0)*f+(2*p0-5*p1+4*p2-p3)*f**2+(3*p1-p0-3*p2+p3)*f**3)

def fsd(H, P):
    """signed distance for points in front of the face; the sign comes from a frontal ray, so the open eye sockets cannot flip it"""
    from mathutils import Vector
    P = np.atleast_2d(P); d, n = H.sdf(P); d = np.abs(d)
    for i, p in enumerate(P):
        h = H.bvh.ray_cast(Vector((p[0], -1., p[2])), Vector((0, 1., 0)), 2.)
        if h[0] is not None and h[0].y < p[1] and n[i] is not None: d[i] = -d[i]
    return d, n
def make(H, style, body, lite=False):
    up = style == 'up'; name = style; style = 'thin' if up else style; S = dict(STYLE[style], frame='frame_gunmetal') if up else STYLE[style]; O = SHAPE[style][::2 if lite else 1]*MM; nr, ns, nt = (3, 5, 18) if lite else (6, 8, 34); k = H.size; tex = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../assets-src/build/hair/tex')
    if not os.path.exists(tex+'/lens_gradient.png'):
        im = bpy.data.images.new('lens_gradient', 8, 128, alpha=True); v = np.linspace(0, 1, 128); px = np.zeros((128, 8, 4)); t = sm(.0, .95, v)[:, None]; px[..., 0] = mix(.20, .030, t); px[..., 1] = mix(.15, .026, t); px[..., 2] = mix(.11, .024, t); px[..., 3] = mix(.52, .95, t); im.pixels = px.ravel().tolist(); im.filepath_raw = tex+'/lens_gradient.png'; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
    def pts(n): o = bpy.data.objects.get(n); return None if o is None else np.array([o.matrix_world@v.co for v in o.data.vertices])
    E = pts('eyes'); L = pts('lashes')
    if E is None: ex, ey, ez = .031, H.lm['brow'][1]+.008, H.lm['brow'][2]-.022
    else: q = E[E[:, 0] > 0]; ex, ez = q[:, 0].min()*.5+q[:, 0].max()*.5, q[:, 2].min()*.5+q[:, 2].max()*.5; ey = q[:, 1].min()
    cx = ex+S['cx']*MM; cz = ez+S['zc']*MM; O = O*np.array([1, 1])*(.5+.5*k); wrap = 1/.17; tilt = np.tan(np.radians(7))
    y0 = [ey-.010]
    def F(u, v, d=0.):                                        # u = |x| from the face centre, v = height, d = towards the viewer
        u, v, d = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float), np.asarray(d, float)); return np.stack([u, y0[0]+u**2*wrap*.5+(v-cz)*-tilt*-1*-1-d, v], -1)
    rim = S.get('rim', S.get('r', 1)*1.)*MM; T = nrm(np.roll(O, -1, 0)-np.roll(O, 1, 0)); Nn = np.stack([T[:, 1], -T[:, 0]], 1); Nn *= np.sign(np.sum(Nn*O, 1).mean()); topw = 1+S.get('top', 0)*np.clip(O[:, 1]/O[:, 1].max(), 0, 1)**2/S.get('rim', 1) if S['kind'] == 'acetate' else np.ones(len(O))
    if S['kind'] == 'acetate':                               # slimmer rim next to the nose so the bridge can sit
        topw = topw*(1-.35*np.clip(-O[:, 0]/np.abs(O[:, 0]).max(), 0, 1)**2*(O[:, 1] < .008))
    Oo = O+Nn*(rim*topw)[:, None]; dep = S.get('depth', S.get('r', 1)*2)*MM
    for it in range(60):                                     # slide forward until nothing touches skin or lashes
        Q = np.vstack([F(cx+Oo[:, 0], cz+Oo[:, 1], -dep/2), F(cx+O[:, 0], cz+O[:, 1], -dep/2), F(cx+O[:, 0]*.55, cz+O[:, 1]*.55, -dep/2), F(cx+O[:, 0]*.2, cz+O[:, 1]*.2, -dep/2)]); sd, _ = fsd(H, Q); bad = sd.min() < .0014
        if L is not None: l = L[(np.abs(L[:, 0]-cx) < .022)]; bad |= bool((l[:, 1]-F(l[:, 0], l[:, 2], -dep/2)[:, 1]).min() < .0008)
        if os.environ.get('GDBG') and it % 10 == 0: i = int(np.argmin(sd)); print('GDBG', style, it, 'y0 %.4f sd %.4f at' % (y0[0], sd[i]), Q[i].round(3), 'eye', round(ex, 4), round(ey, 4), round(ez, 4), 'lash', None if L is None else round(float((l[:, 1]-F(l[:, 0], l[:, 2], -dep/2)[:, 1]).min()), 4))
        if not bad: break
        y0[0] -= .0005
    if os.environ.get('GDBG'): e = (H.body_v[H.idx(12002)]+H.body_v[H.idx(7577)])/2; print('GDBG ear k', ((e-H.C)/H.size).round(4), 'el', H.sph(e[None])[1].round(3), 'az', H.sph(e[None])[0].round(3), 'eyes', E.min(0).round(4), E.max(0).round(4))
    b = B(); m = mats(tex); names = []; mi = lambda n: names.index(n) if n in names else (names.append(n), len(names)-1)[1]; fr = mi(S['frame']); le = mi(S['lens'])
    out_i = int(np.argmax(Oo[:, 0]+Oo[:, 1]*.55)); hv = cz+Oo[out_i, 1]*(.86 if S['kind'] == 'acetate' else 1.); right = lambda G: G*np.array([-1, 1, 1])
    parts = []
    def both(fn):
        for s in (1, -1): fn(lambda P, s=s: P*np.array([s, 1, 1]), s)
    # lens: shallow dome made of rings
    def lens(M, s):
        rr = np.linspace(0, 1, nr)[1:]; G = np.stack([M(F(cx+O[:, 0]*r, cz+O[:, 1]*r, .0002+.0016*(1-r*r))) for r in rr]); lo, hi = O[:, 1].min(), O[:, 1].max(); U = np.stack([np.stack([np.full(len(O), .5), (O[:, 1]*r-lo)/(hi-lo)], -1) for r in rr]); U = np.clip(U, .02, .98)
        if s > 0: G, U = G[:, ::-1], U[:, ::-1]
        b.grid(G, le, wrapv=True, uv=U); c = M(F(cx, cz, .0018)); r0 = G[0]; n0 = b.n; b.fan(r0, c, le, True); b.uv[-1] = np.vstack([U[0], [[.5, (0-lo)/(hi-lo)]]])
    both(lens)
    if S['kind'] == 'acetate':
        a = np.linspace(0, 2*np.pi, 12, endpoint=False); ca, sa = np.cos(a), np.sin(a); e = 2/3.4; ca, sa = np.sign(ca)*np.abs(ca)**e, np.sign(sa)*np.abs(sa)**e
        def ring(M, s):
            mid = (O*1.0-Nn*.0006+Oo)/2; hw = (np.linalg.norm(Oo-O, axis=1)+.0006)/2; G = np.stack([M(F(cx+mid[:, 0]+Nn[:, 0]*hw*c, cz+mid[:, 1]+Nn[:, 1]*hw*c, d*dep/2+.0004)) for c, d in zip(ca, sa)], 1); G = G[::-1] if s < 0 else G; b.grid(G, fr, wrapu=True, wrapv=True)
        both(ring)
        # keyhole bridge
        j = [i for i in range(len(Oo)) if Oo[i, 0] < 0]; v1 = cz+.0085; ii = min(j, key=lambda i: abs(cz+Oo[i, 1]-v1)); xi = cx+Oo[ii, 0]+.0012; t = np.linspace(-1, 1, 13); path = F(np.abs(t)*xi, v1+.0022*(1-t**2), .0006+.0010*(1-t**2)); path[:, 0] = t*xi
        for _ in range(12):
            sd, _ = fsd(H, path); g = .0038-sd.min()
            if g <= 0: break
            path[:, 1] -= g*(1-t**2)**.5; 
        sweep(b, path, fr, .0019, mix(.0052, .0040, 1-t**2), sides=10, e=3.)
    else:
        def wire(M, s):
            ring = F(cx+O[:, 0], cz+O[:, 1]); c = np.vstack([ring, ring[:1]]); a = np.linspace(0, 2*np.pi, ns, endpoint=False); Tn = nrm(np.roll(ring, -1, 0)-np.roll(ring, 1, 0)); U = np.array([0, -1., 0]); U = nrm(U-Tn*(Tn@U)[:, None]); W = np.cross(Tn, U); r = S['r']*MM; G = M(ring[:, None]+W[:, None]*(np.cos(a)*r)[None, :, None]+U[:, None]*(np.sin(a)*r*1.15)[None, :, None]); b.grid(G[::-1] if s < 0 else G, fr, wrapu=True, wrapv=True)
        both(wire); t = np.linspace(-1, 1, 13)
        def bar(v, arch, r, fwd):
            j = [i for i in range(len(O)) if O[i, 0] < 0]; ii = min(j, key=lambda i: abs(cz+O[i, 1]-v)); xi = cx+O[ii, 0]; P = F(np.abs(t)*xi, v+arch*(1-t**2), fwd*(1-t**4)); P[:, 0] = t*xi
            for _ in range(12):
                sd, _ = fsd(H, P); g = r+.0012-sd.min()
                if g <= 0: break
                P[:, 1] -= g*(1-t**4)
            sweep(b, P[::2] if lite else P, fr, r, sides=ns)
        if S.get('bar'): bar(cz+O[:, 1].max()*.93, .0008, .00095, .0018); bar(cz+O[:, 1].max()*.42, .0012, .00095, .0012)
        else: bar(cz+O[:, 1].max()*.40, .0030, .00095, .0012)
        pad = mi('frame_pad')
        def pads(M, s):                                      # nose pads touch the skin, wire arms join them to the rim
            j = [i for i in range(len(O)) if O[i, 0] < 0]; ii = min(j, key=lambda i: abs(O[i, 1]+.004)); r = F(cx+O[ii, 0], cz+O[ii, 1]); c = np.array([r[0]-.0022, r[1]+.006, cz-.007]); 
            for _ in range(20):
                sd, n = fsd(H, c[None]); 
                if abs(sd[0]-.0016) < 2e-4: break
                c[0] = np.clip(c[0]+(.0016-sd[0])*.8, .0045, r[0]+.001)
            sd, n = fsd(H, c[None]); n = n[0]; up = nrm(np.array([0, .25, 1.])-n*(n@np.array([0, .25, 1.]))); w = np.cross(n, up); a = np.linspace(0, 2*np.pi, 12, endpoint=False); G = np.stack([M(c+up*(np.cos(a)*.0058*q)[:, None]+w*(np.sin(a)*.0033*q)[:, None]+n*z) for q, z in ((.02, -.0011), (.8, -.0010), (1, 0), (.8, .0010), (.02, .0011))]); b.grid(G if s < 0 else G[:, ::-1], pad, wrapv=True); sweep(b, M(spline([r, r+np.array([-.0005, .0035, .001]), c+n*.0012], 7)), fr, .00045, sides=6)
        both(pads)
    # temples
    g = H.idx; bv = H.body_v; ear = (bv[g(12002)]+bv[g(7577)])/2; beh = bv[g(7579)]; low = bv[g(7581)]
    def temple(M, s):
        ac = S['kind'] == 'acetate'; uo = cx+(Oo if ac else O)[:, 0].max(); hz = hv; hp = F(uo-.0015, hz, -.0005); J = ear+np.array([.0030, 0, .0022]); J1 = beh+np.array([.0032, .001, .0]); J2 = low+np.array([.0022, .002, -.006]); xw = uo+.0022
        A = [hp, np.array([xw-.0006, hp[1]+.0035, hz]), np.array([xw, hp[1]+.011, hz])]; mid = mix(A[-1], J, .55)+np.array([.0022, 0, .0005]); P = spline(A+[mid, J, J1, J2], nt)
        for _ in range(4):
            sd, n = H.sdf(P); r = .0022 if ac else .0013; P[4:] += (n*np.maximum(0, r-sd)[:, None])[4:]
            P[5:-1] = P[5:-1]*.6+(P[4:-2]+P[6:])*.2
        P = M(P); u = np.linspace(0, 1, len(P))
        if ac: sweep(b, P, fr, np.interp(u, [0, .1, 1], [.0020, .0017, .0015]), np.interp(u, [0, .12, .6, .9, 1], [.0042, .0036, .0024, .0030, .0022]), sides=10, e=3.2)
        else: i = int(nt*.62); sweep(b, P[:i+1], fr, .0008, .0011, sides=ns); sweep(b, P[i:], mi('frame_tip'), np.interp(np.linspace(0, 1, len(P)-i), [0, .15, .8, 1], [.0010, .0016, .0018, .0010]), sides=ns)
    both(temple)
    V = np.vstack(b.v); me = bpy.data.meshes.new('glasses_'+style); me.from_pydata(V.tolist(), [], b.f); [me.materials.append(m[n]()) for n in names]; me.polygons.foreach_set('material_index', b.m); uv = me.uv_layers.new(name='UVMap'); UV = np.vstack(b.uv); lv = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lv); uv.data.foreach_set('uv', UV[lv].astype(np.float32).ravel())
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); lay = bm.faces.layers.int.new('x'); bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f.material_index != 1]); bm.to_mesh(me); bm.free(); me.attributes.remove(me.attributes['x'])
    ln = [p for p in me.polygons if p.material_index == 1]; flip = sum(p.normal.y*p.area for p in ln) > 0
    if flip: [p.flip() for p in ln]
    me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.set_sharp_from_angle(angle=np.radians(50)); me.update()
    if up:                                                 # pushed up onto the head: turned about the ears until the lenses rest on the front of the hair
        V = np.array([v.co for v in me.vertices]); piv = np.array([0, ear[1], ear[2]]); hair = next((o for o in bpy.data.objects if o.name.startswith('hair_') and 'moust' not in o.name), None); from mathutils.bvhtree import BVHTree; hv = np.array([v.co for v in hair.data.vertices]); hb = BVHTree.FromPolygons(hv.tolist(), [list(p.vertices) for p in hair.data.polygons]); fr = V[:, 1] < y0[0]+.012
        def turn(a): a = a*sm(piv[1]+.006, piv[1]-.016, V[:, 1]); c, s = np.cos(a), np.sin(a); W = V-piv; return piv+np.stack([W[:, 0], W[:, 1]*c+W[:, 2]*s, -W[:, 1]*s+W[:, 2]*c], 1)
        W = turn(np.radians(52)); C0 = H.C; gap = lambda Q: min((np.linalg.norm(p-C0)-(lambda h: np.linalg.norm(np.array(h[0])-C0) if h[0] is not None else 0.)(hb.ray_cast((C0+(p-C0)/np.linalg.norm(p-C0)*.25).tolist(), (-(p-C0)/np.linalg.norm(p-C0)).tolist(), .25))) for p in Q[fr][::5]); d = nrm(W[fr].mean(0)-C0)
        for _ in range(60):
            if gap(W) > -.0015: break
            f = np.clip((piv[1]-V[:, 1])/(piv[1]-y0[0]), 0, 1)[:, None]; W = W+d*.001*f
        me.vertices.foreach_set('co', W.astype(np.float32).ravel()); me.update(); style = name
    ob = bpy.data.objects.new('glasses_'+style, me); bpy.context.scene.collection.objects.link(ob); vg = ob.vertex_groups.new(name='head'); vg.add(list(range(len(V))), 1., 'REPLACE'); sd, _ = H.sdf(V[::3]); print('glasses', style, 'plane y %.4f eye %.4f' % (y0[0], ey), 'in front of the eye by mm %.1f, closest to skin mm %.2f' % ((ey-y0[0])*1000, fsd(H, V[V[:, 1] < y0[0]+.02])[0].min()*1000)); return ob
