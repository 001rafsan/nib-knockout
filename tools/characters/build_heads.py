"""blender: build_heads.py -- ids|all [preview_dir] [save]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
a = argv(); ids = list(SPEC) if a[0] == 'all' else a[0].split(','); prev = a[1] if len(a) > 1 else None; save = 'save' in a

def brow_object(body, id):
    r = json.load(open(SKINS + "/_browrect.json")); o = body.copy(); o.data = body.data.copy(); o.name = o.data.name = "brows"; bpy.context.collection.objects.link(o)
    uv = o.data.uv_layers[0]; im = np.asarray(img(f"{SKINS}/{id}_brow.png").pixels[:]).reshape(256, 1024, 4)[..., 3]
    for l in uv.data: l.uv = ((l.uv[0] - r[0]) / (r[2] - r[0]), 1 - ((1 - l.uv[1]) - r[1]) / (r[3] - r[1]))
    keep = set()
    for p in o.data.polygons:
        u = np.array([uv.data[i].uv for i in p.loop_indices]); x0, y0 = u.min(0); x1, y1 = u.max(0)
        if x0 < 0 or y0 < 0 or x1 > 1 or y1 > 1: continue
        if im[int(y0 * 255):int(y1 * 255) + 2, int(x0 * 1023):int(x1 * 1023) + 2].max(initial=0) > .02: keep.add(p.index)
    n = [v.normal.copy() for v in o.data.vertices]
    for v in o.data.vertices: v.co += n[v.index] * .0006
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context='FACES'); bm.to_mesh(o.data); bm.free()
    o.data.materials.clear(); o.data.materials.append(pbr("brows", f"{SKINS}/{id}_brow.png", alpha=True, rough=.75, spec=.25)); return o

def build(id):
    clear(); b, rig = make_human(id)
    body = b.copy(); body.data = b.data.copy(); body.name = body.data.name = "head_skin"; bpy.context.collection.objects.link(body)
    zc = rig.data.bones['spine_03'].tail_local.z - .10
    import bmesh
    bm = bmesh.new(); bm.from_mesh(body.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index >= 13380 or v.co.z < zc or abs(v.co.x) > .24], context='VERTS'); bm.to_mesh(body.data); bm.free()
    for p in body.data.polygons: p.use_smooth = True
    remap_skin_uv(body.data); body.data.materials.clear()
    m = pbr("skin", f"{SKINS}/{id}_albedo.png", f"{SKINS}/{id}_normal.png", f"{SKINS}/{id}_orm.png")
    bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); bs.inputs['Subsurface Weight'].default_value = .12; bs.inputs['Subsurface Radius'].default_value = (.012, .005, .003); bs.inputs['Subsurface Scale'].default_value = 1
    body.data.materials.append(m)
    br = brow_object(body, id)
    e, _ = load_mhclo(asset("eyes", "high-poly"), b); e.name = "eyes"; e.data.materials.clear(); e.data.materials.append(pbr("eyes", SKINS + "/eyes.png", rough=.08, alpha=True))
    l, _ = load_mhclo(asset("eyelashes", SPEC[id].get("lashes", "eyelashes01")), b); l.name = "lashes"; l.data.materials.clear()
    lp = [f for f in glob.glob(f"{DATA}/eyelashes/{SPEC[id].get('lashes', 'eyelashes01')}/*.png")][0]; l.data.materials.append(pbr("lashes", lp, alpha=True, rough=.8))
    for o in (e, l):
        o.parent = rig; g = o.vertex_groups.new(name="head"); g.add(range(len(o.data.vertices)), 1, 'REPLACE'); md = o.modifiers.new("Armature", 'ARMATURE'); md.object = rig
    b.hide_render = True
    if prev:
        if 'hair' in a and SPEC[id].get("hair"):
            h, _ = load_mhclo(asset("hair", SPEC[id]["hair"]), b); h.name = "hair"; h.data.materials.clear()
            p = sorted(glob.glob(f"{DATA}/hair/{SPEC[id]['hair']}/*diffuse*.png") or glob.glob(f"{DATA}/hair/{SPEC[id]['hair']}/*.png"))[0]
            m = pbr('hair', p, alpha=True, rough=.55); h.data.materials.append(m); nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); t = bs.inputs['Base Color'].links[0].from_node; mx = nt.nodes.new('ShaderNodeHueSaturation'); mx.inputs['Saturation'].default_value = .5; mx.inputs['Value'].default_value = .35; nt.links.new(t.outputs[0], mx.inputs['Color']); nt.links.new(mx.outputs[0], bs.inputs['Base Color'])
        studio((420, 500), samples=24)
        t = rig.data.bones['head'].head_local + Vector((0, -.05, .045))
        shoot(f"{prev}/{id}_f.png", t, 0, .88); shoot(f"{prev}/{id}_q.png", t, 38, .88)
        if 'side' in a: shoot(f"{prev}/{id}_s.png", t, 88, .88)
    if save:
        for o in list(bpy.data.objects):
            if o.name not in ("rig", "head_skin", "brows", "eyes", "lashes"): bpy.data.objects.remove(o)
        bpy.context.scene.world = None
        bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=f"{ROOT}/assets-src/build/heads/{id}.blend", compress=True)
for i in ids: build(i); print("HEAD", i, flush=True)
