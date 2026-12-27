# Build the reference human (young adult male, game_engine rig). Writes ref_rig.blend and ref_rig.npz.
# blender_run tools/animation/make_ref_rig.py -- <out_dir>
import bpy, sys, os, numpy as np
out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService
d = TargetService.get_default_macro_info_dict()
d.update(gender=1.0, age=0.5, muscle=0.55, weight=0.45, height=0.5, proportions=0.6)
bm = HumanService.create_human(macro_detail_dict=d, feet_on_ground=True)
arm = HumanService.add_builtin_rig(bm, 'game_engine')
print('ARM', arm.location, arm.scale, 'MESH', bm.location, bm.dimensions)
arm.name = 'Armature'; arm.data.name = 'Armature'; bm.name = 'preview_body'
# apply shape keys and drop helper geometry
dg = bpy.context.evaluated_depsgraph_get()
for m in list(bm.modifiers):
    if m.type == 'ARMATURE': m.show_viewport = False
dg.update(); me = bpy.data.meshes.new_from_object(bm.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
names = [g.name for g in bm.vertex_groups]
bm.shape_key_clear() if bm.data.shape_keys else None
bm.data = me
for m in list(bm.modifiers):
    if m.type != 'ARMATURE': bm.modifiers.remove(m)
    else: m.show_viewport = True
bn = [b.name for b in arm.data.bones]
R = np.array([np.array(b.matrix_local) for b in arm.data.bones]); T = np.array([b.tail_local[:] for b in arm.data.bones])
P = np.array([bn.index(b.parent.name) if b.parent else -1 for b in arm.data.bones])
V = np.array([v.co[:] for v in me.vertices]); W = np.zeros((len(V), len(bn)), np.float32)
for v in me.vertices:
    for g in v.groups:
        n = names[g.group]
        if n in bn: W[v.index, bn.index(n)] = g.weight
W /= np.maximum(W.sum(1, keepdims=True), 1e-6)
me.calc_loop_triangles(); F = np.array([t.vertices[:] for t in me.loop_triangles])
np.savez(out + '/ref_rig.npz', F=F, bones=np.array(bn), rest=R, tail=T, parent=P, V=V, W=W)
print('H', V.min(0), V.max(0), len(V))
for n, r, t in zip(bn, R, T): print('B', n, np.round(r[:3, 3], 3), np.round(t, 3), 'x', np.round(r[:3, 0], 2))
bpy.ops.wm.save_as_mainfile(filepath=out + '/ref_rig.blend')
