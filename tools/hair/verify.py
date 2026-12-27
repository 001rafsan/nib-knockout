"""blender_run tools/hair/verify.py -- file.blend...  : object names, materials, triangles, images, weights, colour attribute"""
import bpy, sys, os, numpy as np
for p in sys.argv[sys.argv.index('--')+1:]:
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(p)); print('FILE', os.path.basename(p), 'others', [o.name for o in bpy.data.objects if not o.name.startswith(('hair_', 'glasses_'))], 'images', [(i.name, i.has_data or os.path.exists(bpy.path.abspath(i.filepath)), i.size[0]) for i in bpy.data.images])
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        m = o.data; w = np.array([sum(g.weight for g in v.groups) for v in m.vertices]); V = np.array([v.co for v in m.vertices]); print('OBJ', o.name, 'tris', sum(len(q.vertices)-2 for q in m.polygons), 'mats', [x.name for x in m.materials], 'groups', [g.name for g in o.vertex_groups], 'wsum %.3f-%.3f' % (w.min(), w.max()), 'attr', [(a.name, a.domain, a.data_type) for a in m.color_attributes], 'uv', len(m.uv_layers), 'nan', bool(np.isnan(V).any()), 'z %.3f..%.3f' % (V[:, 2].min(), V[:, 2].max()), 'loc', tuple(o.location))
