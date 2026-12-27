"""blender_run tools/hair/clearance.py -- id... : distance of the saved hair from the skin (mm): shoulders (below the neck base) and worst depth inside the head"""
import bpy, sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(HERE+'/../..'); sys.path.insert(0, HERE); import numpy as np, lib
for cid in sys.argv[sys.argv.index('--')+1:]:
    bpy.ops.wm.open_mainfile(filepath=f'{ROOT}/assets-src/build/heads/{cid}.blend')
    for o in bpy.data.objects:
        if o.type == 'ARMATURE': o.data.pose_position = 'REST'; zn = (o.matrix_world@o.data.bones['neck_01'].head_local).z
    bpy.context.view_layer.update(); ms = [o for o in bpy.data.objects if o.type == 'MESH']; b = next((o for o in ms if o.name in ('body', 'head_skin')), None) or max(ms, key=lambda o: len(o.data.vertices)); H = lib.Head([b])
    with bpy.data.libraries.load(f'{ROOT}/assets-src/build/hair/{cid}.blend') as (s, d): d.objects = [n for n in s.objects if n.startswith('hair_')]
    for o in d.objects:
        V = np.array([v.co for v in o.data.vertices]); m = np.zeros(len(V), bool)
        for p in o.data.polygons:
            if o.data.materials[p.material_index].name.startswith('hair_card'): m[list(p.vertices)] = True
        V = V[m][::2]
        if not len(V): continue
        sd, _ = H.sdf(V); lo = V[:, 2] < zn-.01; print('CLEAR', cid, o.name, 'deepest %.1f' % (sd.min()*1000), 'share deeper than 2 mm %.2f%%' % ((sd < -.002).mean()*100), ('shoulders min %.1f p5 %.1f median %.1f n %d' % (*(np.percentile(sd[lo], [0, 5, 50])*1000), lo.sum())) if lo.any() else 'none below neck')
