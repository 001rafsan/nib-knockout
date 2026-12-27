# OIDN over filled lightmaps through the compositor. blender_run denoise.py -- A B ...
import bpy,sys,os,numpy as np; OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'out')
for K in sys.argv[sys.argv.index('--')+1:]:
    a=np.load(f'{OUT}/lmf_{K}.npy').astype('f4'); N=a.shape[0]; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
    im=bpy.data.images.new('i',N,N,float_buffer=True,alpha=False); im.colorspace_settings.name='Non-Color' if 0 else im.colorspace_settings.name; b=np.ones((N,N,4),'f4'); b[...,:3]=a[::-1]; im.pixels.foreach_set(b.ravel()); im.update(); im.filepath_raw=f'{OUT}/_t.exr'; im.file_format='OPEN_EXR'; im.save()
    sc.render.resolution_x=sc.render.resolution_y=N; sc.render.resolution_percentage=100
    nt=bpy.data.node_groups.new('c','CompositorNodeTree'); sc.compositing_node_group=nt; nt.interface.new_socket('Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    i=nt.nodes.new('CompositorNodeImage'); i.image=bpy.data.images.load(f'{OUT}/_t.exr'); d=nt.nodes.new('CompositorNodeDenoise'); d2=nt.nodes.new('CompositorNodeDenoise'); o=nt.nodes.new('NodeGroupOutput'); nt.links.new(i.outputs[0],d.inputs[0]); nt.links.new(d.outputs[0],d2.inputs[0]); nt.links.new(d2.outputs[0],o.inputs[0])  # twice: the first pass leaves grain next to high contrast
    c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera=c; sc.render.use_compositing=True; sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_depth='16'; sc.render.filepath=f'{OUT}/lmd_{K}.exr'; sc.render.engine='BLENDER_WORKBENCH'; bpy.ops.render.render(write_still=True)
    r=bpy.data.images.load(f'{OUT}/lmd_{K}.exr'); A=np.empty(N*N*4,'f4'); r.pixels.foreach_get(A); A=A.reshape(N,N,4)[::-1,:,:3]; np.save(f'{OUT}/lmd_{K}.npy',A); print('DENOISE',K,a.mean(),A.mean())
