# blender_run tools/animation/sheet_render.py -- <work> "clip[:frames][:views][:zoom]" ...   views f(ront) s(ide right) l(eft) q(uarter) t(op) b(ack)
import bpy, sys, os, numpy as np
from mathutils import Matrix, Vector, Quaternion
A = sys.argv[sys.argv.index('--') + 1:]; W = A[0]
bpy.ops.wm.open_mainfile(filepath=W + '/ref_rig.blend')
arm = bpy.data.objects['Armature']; body = bpy.data.objects['preview_body']; arm.hide_render = True
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'OBJECT'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = True; sc.display.render_aa = '8'
sc.view_settings.view_transform = 'Standard'
if not sc.world: sc.world = bpy.data.worlds.new('w')
sc.world.color = (.32, .34, .37); body.color = (.80, .62, .52, 1)
for p in body.data.polygons: p.use_smooth = True
def box(n, x0, x1, y0, y1, z0, z1, col):
    m = bpy.data.meshes.new(n); v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    m.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); o = bpy.data.objects.new(n, m); sc.collection.objects.link(o); o.color = col; return o
fl = box('floor', -1.5, 1.5, -1.5, 1.5, -.02, 0, (.45, .47, .5, 1))
chair = [box('seat', -.21, .21, -.22, .20, .42, .45, (.25, .35, .5, 1)), box('back', -.2, .2, .23, .25, .55, .85, (.25, .35, .5, 1))]
import json; META = json.load(open(W + '/meta.json'))
desk = [box('top', -.65, .65, -.80, -.25, .725, .75, (.6, .5, .35, 1))]
pen = box('pen', -.07, .07, -.005, .005, -.005, .005, (.9, .15, .1, 1)); pen.rotation_mode = 'QUATERNION'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
D = {'f': (0, -1, 0), 'b': (0, 1, 0), 's': (-1, 0, 0), 'l': (1, 0, 0), 'q': (-.7, -.8, .35), 'p': (.7, -.8, .35), 't': (0, -.001, 1), 'd': (-.35,.5,.8)}
os.makedirs(W + '/fr', exist_ok=True)
for spec in A[1:]:
    p = spec.split(':'); name = p[0]; views = p[2] if len(p) > 2 and p[2] else 'fs'; zoom = p[3] if len(p) > 3 else ''
    d = np.load(f'{W}/clips/{name}.npz'); q, pl, nm = d['q'], d['pl'], [str(x) for x in d['names']]; N = len(q)
    fr = [int(x) for x in p[1].split(',')] if len(p) > 1 and ',' in p[1] else list(np.linspace(0, N - 1, int(p[1]) if len(p) > 1 and p[1] else 8).round().astype(int))
    sit = ('sit' in name or name.startswith('stand_up')); dk = 'desk' in name or 'table' in name or name == 'pen_flick' or META.get(name, {}).get('kind') == 'desk'
    for o in chair: o.hide_render = not sit
    for o in desk: o.hide_render = not dk
    pt = np.load(f'{W}/pen_{name}.npz') if os.path.exists(f'{W}/pen_{name}.npz') else None; pen.hide_render = pt is None
    H, WW = (420, 300); sc.render.resolution_x, sc.render.resolution_y = WW, H
    for f in fr:
        for b in range(len(nm)):
            pb = arm.pose.bones[nm[b]]; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = q[f, b]
        arm.pose.bones['pelvis'].location = pl[f]; bpy.context.view_layer.update()
        if pt is not None: pen.location = pt['p'][f]; pen.rotation_quaternion = pt['q'][f]
        for v in views:
            dv = Vector(D[v]).normalized()
            if zoom.startswith('hand'): c = arm.pose.bones[zoom].head.copy(); c += (arm.pose.bones['middle_02' + zoom[4:]].head - c) * .6; s = .32
            elif zoom.startswith('head'): c = arm.pose.bones['head'].head + Vector((0, 0, .08)); s = .55
            elif zoom.startswith('up'): c = Vector((0, -.15, 1.05)) if sit else Vector((0, -.1, 1.3)); s = 1.05
            else: c = Vector((0, -.1, .95)) if not sit else Vector((0, -.1, .72)); s = 2.05 if not sit else 1.55
            cam.data.ortho_scale = s; cam.location = c + dv * 4; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = dv.to_track_quat('Z', 'Y'); 
            if zoom.startswith('hand') : cam.data.clip_start = 3.7 if len(zoom)>6 else .1
            sc.render.filepath = f'{W}/fr/{name}_{v}{zoom}_{f:04d}.png'; bpy.ops.render.render(write_still=True)
    print('SHEET', name, views, zoom, fr)
