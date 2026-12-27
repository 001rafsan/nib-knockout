"""blender: ambient occlusion for the suit UVs (male, female), written to assets-src/build/cloth/ao_suit_{m,f}.png"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
OUT = ROOT + "/assets-src/build/cloth"
def split(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.mesh.separate(type='LOOSE'); return list(bpy.context.selected_objects)
for sex, id, suit in (("m", "player", "toigo_male_suit_3"), ("f", "zoya", "toigo_female_suit_2")):
    clear(); b, rig = make_human(id); keep_faces(b, lambda f: all(v.index < 13380 for v in f.verts))
    o, mh = load_mhclo(asset("clothes", suit), b); parts = split(o); bpy.context.view_layer.update()
    big = sorted(parts, key=lambda p: -len(p.data.polygons)); trousers = big[1]
    b.hide_render = True
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = False
    if not sc.world: sc.world = bpy.data.worlds.new("w")
    sc.world.light_settings.distance = .12
    im = bpy.data.images.new("ao", 1024, 1024); im.generated_color = (1, 1, 1, 1)
    m = bpy.data.materials.new("ao"); m.use_nodes = True; t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; m.node_tree.nodes.active = t
    for p in parts: p.data.materials.clear(); p.data.materials.append(m)
    def bake(objs, first):
        bpy.ops.object.select_all(action='DESELECT')
        for p in objs: p.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.bake(type='AO', margin=12, use_clear=first)
    for p in parts: p.hide_render = p is trousers
    bake([p for p in parts if p is not trousers], True)
    a = np.array(im.pixels[:]).reshape(1024, 1024, 4)[..., 0]
    for p in parts: p.hide_render = p is not trousers
    bake([trousers], True); b_ = np.array(im.pixels[:]).reshape(1024, 1024, 4)[..., 0]
    np.save(f"{OUT}/ao_suit_{sex}.npy", np.stack([a[::-1], b_[::-1]]).astype(np.float32)); print("AO", sex, a.mean(), b_.mean(), flush=True)
