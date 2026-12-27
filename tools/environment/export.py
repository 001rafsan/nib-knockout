import bpy,os,sys; N=(sys.argv[sys.argv.index('--')+1:] or ['school'])[0] if '--' in sys.argv else 'school'; OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'out'); bpy.ops.wm.open_mainfile(filepath=f'{OUT}/{N}.blend')
for o in bpy.data.objects:
    if o.type=='MESH' and 'LM' in o.data.uv_layers: o.data.uv_layers['UVMap'].active_render=True; o.data.uv_layers.active_index=0
bpy.ops.export_scene.gltf(filepath=f'{OUT}/{N}_raw.glb',export_format='GLB',export_yup=True,export_extras=True,export_apply=False,export_texcoords=True,export_normals=True,export_tangents=False,export_materials='EXPORT',export_image_format='AUTO',export_animations=False,export_cameras=False,export_lights=False)
print('EXPORTED',os.path.getsize(f'{OUT}/{N}_raw.glb')//1024,'KB')
