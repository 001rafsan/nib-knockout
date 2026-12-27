"""blender_run tools/hair/build.py -- id [--only style,style] [--glb]   -> assets-src/build/hair/{id}.blend (+ tools/hair/out/{id}.glb for the test page)"""
import bpy, sys, os, time, zlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(HERE+'/../..'); sys.path.insert(0, HERE)
import numpy as np, lib, styles, salon; styles.STYLES.update(salon.SALON)
A = sys.argv[sys.argv.index('--')+1:]; cid = A[0]; only = A[A.index('--only')+1].split(',') if '--only' in A else None
HAIR = {'player': ['textured_crop', 'curtains', 'side_part', 'messy_fringe', 'slick_back', 'buzz'], 'arjun': ['long_fringe'], 'kabir': ['slick_undercut'], 'ishaan': ['curly_top'], 'dev': ['neat_side_part'], 'vihaan': ['textured_quiff'],
        'zoya': ['long_layers'], 'rhea': ['soft_waves'], 'ananya': ['long_braid'], 'meher': ['wavy_lob'], 'tara': ['half_up'], 'teacher': ['low_bun'],
        'harman': ['turban', 'beard'], 'rohan': ['short_waves'], 'aarav': ['fluffy_fringe'], 'naina': ['long_bangs'], 'ishita': ['curls'], 'pihu': ['two_braids'], 'papa': ['papa', 'moustache']}
GLASS = {'player': ['aviator', 'wayfarer', 'round', 'clear'], 'dev': ['rect'], 'teacher': ['thin'], 'aarav': ['round'], 'papa': ['up']}
NEW = {'harman', 'rohan', 'aarav', 'naina', 'ishita', 'pihu', 'papa'}
FEM = {'zoya', 'rhea', 'ananya', 'meher', 'tara', 'teacher', 'naina', 'ishita', 'pihu'}
OUT = ROOT+'/assets-src/build/hair'; src = f'{ROOT}/assets-src/build/heads/{cid}.blend'
if '--dev' in A or not os.path.exists(src): src = f"{HERE}/out/dev_{'f' if cid in FEM else 'm'}.blend"; print('DEV HEAD for', cid)
bpy.ops.wm.open_mainfile(filepath=src)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']; body = next((o for o in meshes if o.name in ('body', 'head_skin')), None) or max(meshes, key=lambda o: len(o.data.vertices))
for o in bpy.data.objects:
    if o.type == 'ARMATURE': o.data.pose_position = 'REST'
bpy.context.view_layer.update(); print('HEAD', src, body.name, len(body.data.vertices), [o.name for o in bpy.data.objects])
t0 = time.time(); H = lib.Head([body]); arm = next((o for o in bpy.data.objects if o.type == 'ARMATURE'), None); H.bones = {b.name: np.array(arm.matrix_world@b.head_local) for b in arm.data.bones}; H.cid = cid; print('maps %.1fs size %.3f' % (time.time()-t0, H.size), {k: v.round(3).tolist() for k, v in H.lm.items()})
lib.CAPQ = 1. if cid == 'player' else .50 if cid not in NEW else .42; lib.CARDQ = 1. if cid == 'player' or cid in FEM else .88 if cid not in NEW else 1.
mats = lib.materials(OUT+'/tex'); made = []
for st in HAIR[cid]:
    if only and st not in only: continue
    t0 = time.time(); H.hairline(); M = lib.Mesh(); rng = np.random.default_rng(zlib.crc32((cid+st).encode())); g = styles.STYLES[st](H, M, rng); g and M.clear_body(H); ob = M.build('hair_'+st, mats, g); made.append(ob); print('TRIS hair_%s %d  %.1fs' % (st, M.tris(), time.time()-t0))
if os.path.exists(HERE+'/glasses.py'):
    import glasses
    for st in GLASS.get(cid, []):
        if only and 'g_'+st not in only and '--glasses' not in A: continue
        ob = glasses.make(H, st, body, lite=cid in NEW); made.append(ob); print('TRIS glasses_%s %d' % (st, sum(len(p.vertices)-2 for p in ob.data.polygons)))
keep = set(made)
if '--look' in A:                                        # hair + eyes only, for look.html (placed on the real character by the eyes)
    bpy.ops.object.select_all(action='DESELECT')
    for o in made+[o for o in meshes if cid in NEW or o.name.startswith('eyes')]: o.hide_set(False); o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=f'{HERE}/out/look_{cid}.glb', use_selection=True, export_yup=True, export_skins=False, export_animations=False, export_morph=False, export_apply=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True, export_tangents=False)
if '--glb' in A:
    for o in made: o.hide_set(False)
    keepb = [o for o in meshes]
    bpy.ops.object.select_all(action='DESELECT')
    for o in made+keepb: o.select_set(True)
    for o in keepb: o.hide_set(False); o.hide_render = False
    bpy.ops.export_scene.gltf(filepath=f'{HERE}/out/{cid}.glb', use_selection=True, export_yup=True, export_skins=False, export_animations=False, export_morph=False, export_apply=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True, export_tangents=False)
if not only:
    for o in list(bpy.data.objects):
        if o not in keep: bpy.data.objects.remove(o)
    for o in made: o['person'] = cid
    bpy.ops.outliner.orphans_purge(do_recursive=True) if False else None
    bpy.data.orphans_purge(do_recursive=True)
    for i in bpy.data.images: i.filepath = '//tex/'+os.path.basename(i.filepath)
    bpy.context.preferences.filepaths.save_version = 0; os.makedirs(OUT, exist_ok=True); p = f'{OUT}/{cid}.blend'
    if '--look' in A: print('not saved (look only)')          # trying things out must never touch the files the character build reads
    else: bpy.ops.wm.save_as_mainfile(filepath=p, compress=True, relative_remap=False); print('SAVED', p)
