"""Blender side helpers: human construction from spec.json, materials, preview lighting."""
import bpy, sys, os, json, glob, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(HERE + "/../..")
sys.path.insert(0, HERE)
import layout as LY
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService
from bl_ext.user_default.mpfb.services.clothesservice import ClothesService
from bl_ext.user_default.mpfb.entities.clothes.mhclo import Mhclo
DATA = ROOT + "/assets-src/blender-profile/extensions/.user/user_default/mpfb/data"
SKINS = ROOT + "/assets-src/build/skins"
SPEC = json.load(open(HERE + "/spec.json"))["characters"]

def argv(): return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def clear():
    bpy.ops.wm.read_factory_settings
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for c in (bpy.data.meshes, bpy.data.materials, bpy.data.armatures, bpy.data.lights, bpy.data.cameras):
        for x in list(c): c.remove(x)

def _joint(b, name):
    g = b.vertex_groups[name].index; return np.mean([v.co for v in b.data.vertices if any(x.group == g for x in v.groups)], 0)

class Fit:
    """head block rigid, body below scaled by k, smooth change of scale inside the neck. Works on any points (body, helpers, hair)."""
    def __init__(f, k, z0, z1, cy): f.k, f.z0, f.z1, f.cy = k, z0, z1, cy; f.dz = f.zmap(np.array([z1]))[0] - z1
    def scale(f, z): t = np.clip((z - f.z0) / (f.z1 - f.z0), 0, 1); return f.k + (1 - f.k) * t * t * (3 - 2 * t)
    def zmap(f, z):
        h = f.z1 - f.z0; t = np.clip((z - f.z0) / h, 0, 1); return f.k * np.minimum(z, f.z0) + h * (f.k * t + (1 - f.k) * (t ** 3 - t ** 4 / 2)) + np.maximum(z - f.z1, 0)
    def __call__(f, P):
        P = np.asarray(P, float); s = f.scale(P[:, 2]); return np.stack([P[:, 0] * s, f.cy + (P[:, 1] - f.cy) * s, f.zmap(P[:, 2])], 1)

def fit_body(b, s):
    """target stature and shoulder width, head untouched"""
    V = np.array([v.co for v in b.data.vertices]); body = V[:13380]; head = b.vertex_groups["head"].index if "head" in b.vertex_groups else None
    top = body[:, 2].max(); neck = _joint(b, "joint-neck"); hd = _joint(b, "joint-head"); fr = body[(np.abs(body[:, 0]) < .02) & (body[:, 1] < hd[1] - .055) & (body[:, 2] > hd[2] - .10)]; chin = fr[:, 2].min()
    z1 = chin - .012; z0 = z1 - .085; H = s["stature"] / s["headscale"]
    lo, hi = .5, 1.5
    for _ in range(50):
        k = (lo + hi) / 2; f = Fit(k, z0, z1, neck[1]); h = f.zmap(np.array([top]))[0] + s["sole"] * k
        lo, hi = (k, hi) if h < H else (lo, k)
    P = f(V); b.data.vertices.foreach_set("co", P.astype(np.float32).reshape(-1)); b.data.update()
    # shoulders: move the arms sideways as a whole, the chest follows gradually, nothing above the collar moves
    d = np.abs(_joint(b, "joint-l-shoulder")[0] - _joint(b, "joint-r-shoulder")[0]); sh = (s["shoulder"] / s["headscale"] - d) / 2; xj = d / 2; zc = f.zmap(np.array([z0]))[0]
    w = np.clip((np.abs(P[:, 0]) - .02) / (xj - .02), 0, 1); w = w * w * (3 - 2 * w); zs = _joint(b, "joint-l-shoulder")[2]; lowr = np.clip((P[:, 2] - (zs - .42)) / .30, 0, 1); arm = np.clip((np.abs(P[:, 0]) - xj) / .03, 0, 1); w = w * np.maximum(lowr, arm) * np.clip((zc + .02 - P[:, 2]) / .05, 0, 1)
    P[:, 0] += np.sign(P[:, 0]) * sh * w; b.data.vertices.foreach_set("co", P.astype(np.float32).reshape(-1)); b.data.update()
    print("FIT", b.name, "k", round(k, 3), "chin", round(chin, 3), "drop", round(f.dz, 3), "shoulder", round(d, 3), "->", round(d + 2 * sh, 3), flush=True); return f

def make_human(id, fit=False):
    """returns basemesh (helpers kept, all targets baked) and game_engine rig"""
    s = SPEC[id]
    b = HumanService.create_human(mask_helpers=False, detailed_helpers=True, extra_vertex_groups=True, feet_on_ground=False, scale=.1, macro_detail_dict=s["phenotype"])
    TargetService.bulk_load_targets(b, [dict(target=k, value=v) for k, v in s["targets"].items()])
    TargetService.bake_targets(b)
    if s.get("body"):
        import gzip; D = np.zeros((len(b.data.vertices), 3)); T = ROOT + "/assets-src/blender-profile/extensions/user_default/mpfb/data/targets/"
        for n, w in s["body"].items():
            for l in gzip.open(T + n + ".target.gz", "rt"):
                q = l.split()
                if len(q) == 4 and q[0].isdigit(): D[int(q[0])] += w * np.array((float(q[1]) * .1, -float(q[3]) * .1, float(q[2]) * .1))
        for v, d in zip(b.data.vertices, D): v.co += Vector(d)
    lo = min(v.co.z for v in b.data.vertices[:13380])
    for v in b.data.vertices: v.co.z -= lo
    b.data.update(); b.name = b.data.name = id + "_base"
    make_human.fit = fit_body(b, s) if fit else None
    rig = HumanService.add_builtin_rig(b, "game_engine"); rig.name = rig.data.name = "rig"
    return b, rig

def img(path, nonc=False):
    i = bpy.data.images.load(path, check_existing=True)
    i.colorspace_settings.name = 'Non-Color' if nonc else 'sRGB'; return i

MATS = {}
def pbr(name, albedo=None, normal=None, orm=None, color=(.8, .8, .8), rough=.6, nstr=1.0, alpha=False, metal=0, spec=.5, uvmap=None):
    MATS[name] = dict(albedo=albedo, normal=normal, orm=orm, color=list(color), rough=rough, metal=metal, nstr=nstr, alpha={True: 'BLEND', False: None}.get(alpha, alpha), double=True) if not isinstance(albedo, bpy.types.Image) else None
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bs.inputs['Roughness'].default_value = rough; bs.inputs['Metallic'].default_value = metal; bs.inputs['Specular IOR Level'].default_value = spec
    bs.inputs['Base Color'].default_value = (*color, 1)
    def tex(p, nc):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(p, nc) if isinstance(p, str) else p; return t
    if albedo:
        t = tex(albedo, False); nt.links.new(t.outputs['Color'], bs.inputs['Base Color'])
        if alpha: nt.links.new(t.outputs['Alpha'], bs.inputs['Alpha'])
    if normal:
        t = tex(normal, True); n = nt.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value = nstr
        nt.links.new(t.outputs['Color'], n.inputs['Color']); nt.links.new(n.outputs['Normal'], bs.inputs['Normal'])
    if orm:
        t = tex(orm, True); s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(t.outputs['Color'], s.inputs['Color'])
        nt.links.new(s.outputs['Green'], bs.inputs['Roughness'])
    if alpha: m.surface_render_method = 'DITHERED'
    m.use_backface_culling = False
    return m

def load_mhclo(path, base):
    """import an asset and fit it to the (baked) base mesh; no materials, no rig"""
    mh = Mhclo(); mh.load(path); o = mh.load_mesh(bpy.context); o.location = (0, 0, 0)
    ClothesService.fit_clothes_to_human(o, base, mhclo=mh, set_parent=False)
    for p in o.data.polygons: p.use_smooth = True
    return o, mh

def asset(kind, name): return glob.glob(f"{DATA}/{kind}/{name}/*.mhclo")[0]

def keep_faces(o, fn):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    d = [f for f in bm.faces if not fn(f)]; bmesh.ops.delete(bm, geom=d, context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.update()

def remap_skin_uv(me):
    uv = me.uv_layers[0]
    n = len(me.loops); a = np.empty(n * 2, np.float32); uv.data.foreach_get('uv', a); a = a.reshape(-1, 2)
    for p in me.polygons:
        ii = list(p.loop_indices); c = a[ii].mean(0); r = LY.find(*c)
        if r is None: r = LY.REG[3]
        for i in ii: a[i] = LY.remap(r, *a[i])
    uv.data.foreach_set('uv', a.reshape(-1))

# ---------------------------------------------------------------- preview
def studio(res=(700, 800), engine='BLENDER_EEVEE', samples=32, strength=1.0):
    sc = bpy.context.scene; sc.render.engine = engine
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    if engine == 'CYCLES':
        sc.cycles.samples = samples; sc.cycles.use_denoising = True
        pr = bpy.context.preferences.addons['cycles'].preferences
        try: pr.compute_device_type = 'METAL'; pr.get_devices(); [setattr(d, 'use', True) for d in pr.devices]; sc.cycles.device = 'GPU'
        except Exception as e: print(e)
    else: sc.eevee.taa_render_samples = samples; sc.eevee.use_raytracing = True
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = -.1
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree
    e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(ROOT + "/assets-src/hdri/school_hall_2k.hdr")
    mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value = (0, 0, 1.2)
    nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], e.inputs[0])
    bg = next(n for n in nt.nodes if n.type == 'BACKGROUND'); bg.inputs[1].default_value = .8 * strength; sc.render.film_transparent = False
    lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader'); b2 = nt.nodes.new('ShaderNodeBackground'); b2.inputs[0].default_value = (.17, .18, .19, 1)
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_WORLD'); nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(bg.outputs[0], mx.inputs[1]); nt.links.new(b2.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0]); hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .25; nt.links.new(e.outputs[0], hs.inputs['Color']); nt.links.new(hs.outputs[0], bg.inputs[0])
    for loc, en, sz, col in (((-1.6, -2.0, 2.6), 34, 1.0, (1, .985, .96)), ((1.9, -1.4, 1.9), 14, 1.6, (.86, .92, 1)), ((.8, 1.8, 2.4), 45, .6, (1, .95, .88))):
        l = bpy.data.lights.new("a", 'AREA'); l.energy = en * strength; l.size = sz; l.color = col; o = bpy.data.objects.new("a", l); bpy.context.collection.objects.link(o)
        o.location = loc; o["lt"] = 1; o.rotation_euler = (Vector((0, 0, 1.55)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

def shoot(path, target, yaw=0, dist=1.0, lens=85, pitch=0):
    sc = bpy.context.scene
    cam = bpy.data.objects.get("cam")
    if not cam: cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam)
    cam.data.lens = lens; cam.data.sensor_width = 36; cam.data.clip_start = .01; sc.camera = cam
    t = Vector(target); a = math.radians(yaw); p = math.radians(pitch)
    cam.location = t + Vector((math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p), math.sin(p))) * dist
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
