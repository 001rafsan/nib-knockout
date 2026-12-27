# blender_run terrace_bake.py -- bake|probe|look [size|cam] [samples]
import bpy,sys,os,json,math,time,numpy as np; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from mathutils import Vector as V
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'out'); a=sys.argv[sys.argv.index('--')+1:]; mode=a[0]
B=lambda q:V((q[0],-q[2],q[1]))
EMIT={'bulb':(60,(1,.58,.26)),'fairy':(30,(1,.62,.30)),'neon':(7,(1,.60,.36)),'warmglow':(1.6,(1,.66,.38)),'flame':(60,(1,.50,.16))}
def scene(warm,sky,bake):
    bpy.ops.wm.open_mainfile(filepath=f'{OUT}/terrace.blend'); sc=bpy.context.scene; sc.render.engine='CYCLES'; p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='METAL'; p.get_devices()
    for d in p.devices: d.use=d.type=='METAL'
    sc.cycles.device='GPU'; sc.cycles.max_bounces=6; sc.cycles.diffuse_bounces=4; sc.cycles.sample_clamp_indirect=6; sc.cycles.caustics_reflective=sc.cycles.caustics_refractive=False
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']; bg.inputs[1].default_value=1 if sky else 0
    s=np.load(f'{OUT}/skyline.npy')[::4,::4]; h,W=s.shape[:2]; H=512; full=np.zeros((H,W,4),'f4'); full[...,3]=1; y0=int(H*38/180); full[:,:,:3]=s[0].mean(0); y1=min(H,y0+h); full[y0:y1,:,:3]=s[:y1-y0]; full[y1:,:,:3]=s[-1].mean(0)
    im=bpy.data.images.new('sky',W,H,float_buffer=True); im.pixels.foreach_set(full[::-1].ravel()); im.pack(); e=nt.nodes.new('ShaderNodeTexEnvironment'); e.image=im; nt.links.new(e.outputs[0],bg.inputs[0])
    for o in sc.objects:
        if o.name.startswith(('terrace_glass','terrace_bulbs','terrace_fairy','terrace_flames','terrace_sign')) : o.visible_shadow=False; o.visible_diffuse=False; o.hide_render=bake
    for m in bpy.data.materials:
        n=m.node_tree.nodes.get('Principled BSDF')
        if m.name in EMIT and n: k,c=EMIT[m.name]; n.inputs['Emission Color'].default_value=(*c,1); n.inputs['Emission Strength'].default_value=k if warm else 0; n.inputs['Base Color'].default_value=(0,0,0,1)
    if warm:
        for i,(k,p,pw,c,r) in enumerate(json.loads(sc['lights'])):
            l=bpy.data.lights.new(f'L{i}','POINT' if k=='point' else 'AREA'); l.energy=pw; l.color=c; o=bpy.data.objects.new(l.name,l); sc.collection.objects.link(o); o.location=B(p); o.visible_glossy=False
            if k=='point': l.shadow_soft_size=r
            else: l.shape='RECTANGLE'; l.size=r[0]; l.size_y=r[1]; o.rotation_euler=B((0,0,r[2])).to_track_quat('-Z','Z').to_euler()
    return sc
if mode=='bake':
    N=int(a[1]); S=int(a[2]); R={}
    for nm,warm,sky in(('sun',True,False),('sky',False,True)):
        sc=scene(warm,sky,True); im=bpy.data.images.new('lm',N,N,alpha=True,float_buffer=True); im.generated_color=(0,0,0,0)
        for m in bpy.data.materials:
            nt=m.node_tree; b=nt.nodes.get('Principled BSDF'); o=nt.nodes.get('Material Output')
            if b and m.name not in EMIT:
                d=nt.nodes.new('ShaderNodeBsdfDiffuse'); s=b.inputs['Base Color']
                if s.is_linked: nt.links.new(s.links[0].from_socket,d.inputs[0])
                else: d.inputs[0].default_value=s.default_value
                nt.links.new(d.outputs[0],o.inputs[0])
            m.use_backface_culling=False; t=nt.nodes.new('ShaderNodeTexImage'); t.image=im; nt.nodes.active=t
        obs=[o for o in sc.objects if o.get('lm')=='T']; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active=obs[0]; bpy.ops.object.join(); o=bpy.context.view_layer.objects.active; o.data.uv_layers.active=o.data.uv_layers['LM']
        sc.cycles.samples=S; sc.cycles.use_adaptive_sampling=False; sc.render.bake.margin=0; sc.render.bake.use_pass_color=False; t=time.time(); bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},margin=0,use_clear=True); A=np.empty(N*N*4,'f4'); im.pixels.foreach_get(A); A=A.reshape(N,N,4)[::-1]; R[nm]=A[...,:3].copy(); cov=A[...,3]>0; print('BAKE T',nm,'%.1fs'%(time.time()-t),A[cov][:,:3].mean(0),flush=True)
    np.savez(f'{OUT}/lm_T.npz',sun=R['sun'],sky=R['sky'],cov=cov)
else:
    sc=scene(True,True,False); c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); sc.camera=o; sc.cycles.use_denoising=True; sc.render.image_settings.file_format='OPEN_EXR'; sc.cycles.samples=int(a[2]) if len(a)>2 else 384
    if mode=='probe':
        c.type='PANO'
        try: c.panorama_type='EQUIRECTANGULAR'
        except Exception: c.cycles.panorama_type='EQUIRECTANGULAR'
        o.location=B((.4,1.5,.4)); o.rotation_euler=(math.pi/2,0,-math.pi/2); w,h=512,256
    sc.render.resolution_x,sc.render.resolution_y=w,h; sc.render.filepath=f'{OUT}/probe_terrace.exr'; bpy.ops.render.render(write_still=True); im=bpy.data.images.load(sc.render.filepath); A=np.empty(w*h*4,'f4'); im.pixels.foreach_get(A); A=A.reshape(h,w,4)[::-1,:,:3]; np.save(f'{OUT}/probe_terrace.npy',A); print('PROBE',A.mean((0,1)),A.max())
