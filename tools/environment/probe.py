# interior light probes (equirect) for PMREM. Characters and unbaked objects use these.
import bpy,os,sys,math,numpy as np; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import lights; OUT=lights.OUT
for n,p in(('classroom',(0.3,1.45,.75)),('corridor',(6.1,1.5,11.6)),('door',(5.6,1.5,-2.0))):
    bpy.ops.wm.open_mainfile(filepath=f'{OUT}/school.blend'); lights.setup(False,True,True); sc=bpy.context.scene
    c=bpy.data.cameras.new('c'); c.type='PANO'
    try: c.panorama_type='EQUIRECTANGULAR'
    except Exception: c.cycles.panorama_type='EQUIRECTANGULAR'
    o=bpy.data.objects.new('c',c); o.location=lights.B(p); o.rotation_euler=(math.pi/2,0,-math.pi/2); sc.collection.objects.link(o); sc.camera=o; c.clip_start=.02
    sc.render.resolution_x,sc.render.resolution_y=512,256; sc.cycles.samples=384; sc.cycles.use_denoising=True; sc.render.image_settings.file_format='OPEN_EXR'; sc.render.filepath=f'{OUT}/probe_{n}.exr'; bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(f'{OUT}/probe_{n}.exr'); a=np.empty(512*256*4,'f4'); im.pixels.foreach_get(a); a=a.reshape(256,512,4)[::-1,:,:3]; np.save(f'{OUT}/probe_{n}.npy',a); print('PROBE',n,a.mean((0,1)))
