# Dump world matrices of the body bones of every Rocketbox FBX to one .npz per clip.
# source tools/blender-env.sh; blender_run tools/animation/extract_mocap.py -- <out_dir>
import bpy, sys, glob, os, numpy as np
out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
src = os.path.join(os.path.dirname(__file__), '../../assets-src/mocap')
KEEP = ('Pelvis', 'Spine', 'Neck', 'Head', 'Clavicle', 'UpperArm', 'Forearm', 'Hand', 'Finger', 'Thigh', 'Calf', 'Foot', 'Toe')
for f in sorted(glob.glob(src + '/*.fbx')):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    bpy.ops.import_scene.fbx(filepath=f)
    arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
    sc = bpy.context.scene; act = arm.animation_data.action
    f0, f1 = [int(round(x)) for x in act.frame_range]
    bones = [b.name for b in arm.pose.bones if b.name in ('Bip01 REye', 'Bip01 LEye') or any(k in b.name for k in KEEP)]
    M = np.zeros((f1 - f0 + 1, len(bones), 4, 4), np.float32)
    for i, fr in enumerate(range(f0, f1 + 1)):
        sc.frame_set(fr); w = arm.matrix_world
        for j, n in enumerate(bones): M[i, j] = np.array(w @ arm.pose.bones[n].matrix)
    name = os.path.splitext(os.path.basename(f))[0]
    np.savez(os.path.join(out, name + '.npz'), M=M, bones=np.array(bones), fps=sc.render.fps)
    print('CLIP', name, 'fps', sc.render.fps, 'frames', M.shape[0], 'bones', len(bones), 'armscale', tuple(round(x, 4) for x in arm.scale))
