# blender_run tools/animation/export.py -- <work> : one glTF animation per work/clips/*.npz (listed in meta.json) on the bare rig
import bpy, sys, os, json, numpy as np
W = sys.argv[-1]; bpy.ops.wm.open_mainfile(filepath=W + '/ref_rig.blend'); M = json.load(open(W + '/meta.json'))
arm = bpy.data.objects['Armature']; body = bpy.data.objects['preview_body']; sc = bpy.context.scene; sc.render.fps = 30
arm.animation_data_create()
for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
def curve(cb, path, i, y, grp):
    f = cb.fcurves.new(path, index=i, group_name=grp); n = len(y); f.keyframe_points.add(n); f.keyframe_points.foreach_set('co', np.stack([np.arange(n), y], 1).ravel().astype(np.float32))
    f.keyframe_points.foreach_set('interpolation', [1] * n); f.update()
for name in M:
    d = np.load(f'{W}/clips/{name}.npz'); q, pl = d['q'], d['pl']; a = bpy.data.actions.new(name); a.use_fake_user = True
    slot = a.slots.new('OBJECT', arm.name); st = a.layers.new('L').strips.new(type='KEYFRAME'); cb = st.channelbag(slot, ensure=True)
    for b, bn in enumerate([str(x) for x in d['names']]):
        if bn == 'Root': continue
        for i in range(4): curve(cb, f'pose.bones["{bn}"].rotation_quaternion', i, q[:, b, i], bn)
    for i in range(3): curve(cb, 'pose.bones["pelvis"].location', i, pl[:, i], 'pelvis')
    a.frame_start, a.frame_end = 0, len(q) - 1; a.use_frame_range = True
    t = arm.animation_data.nla_tracks.new(); t.name = name; s = t.strips.new(name, 0, a); s.action_slot = slot; t.mute = True
arm.animation_data.action = None
def exp(path, **k): bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, use_selection=True, **k)
bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True)
exp(W + '/anims_raw.glb', export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True, export_optimize_animation_size=False, export_skins=True, export_frame_range=False)
# tiny preview body for the test page
body.select_set(True); m = body.modifiers.new('dec', 'DECIMATE'); m.ratio = .22; bpy.context.view_layer.objects.active = body
bpy.ops.object.modifier_move_to_index(modifier='dec', index=0); bpy.ops.object.modifier_apply(modifier='dec')
exp(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'preview_body.glb'), export_animations=False, export_skins=True, export_morph=False)
print('EXPORTED', len(M))
