# blender_run bake.py -- <atlas A|B|C|D|E> [size] [samples]
import bpy,sys,os,math,time,numpy as np; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import lights
a=sys.argv[sys.argv.index('--')+1:]; K=a[0]; N=int(a[1]) if len(a)>1 else 2048; S=int(a[2]) if len(a)>2 else 256; OUT=lights.OUT
def load(sun,sky):
    bpy.ops.wm.open_mainfile(filepath=f'{OUT}/school.blend'); lights.setup(True,sun,sky); sc=bpy.context.scene
    bpy.data.objects['door_leaf'].rotation_euler=(0,0,math.radians(100)); bpy.data.objects['door_leaf'].hide_render=bpy.data.objects['door_glass'].hide_render=(K!='B');  # it moves: leave no print of it on floor or walls
    bpy.data.objects['board_screen'].hide_render=False
    im=bpy.data.images.new('lm',N,N,alpha=True,float_buffer=True); im.generated_color=(0,0,0,0)
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        nt=m.node_tree; b=nt.nodes.get('Principled BSDF'); o=nt.nodes['Material Output'] if 'Material Output' in nt.nodes else None
        if b and m.name not in('led',):
            d=nt.nodes.new('ShaderNodeBsdfDiffuse'); s=b.inputs['Base Color']
            if s.is_linked: nt.links.new(s.links[0].from_socket,d.inputs[0])
            else: d.inputs[0].default_value=s.default_value
            nt.links.new(d.outputs[0],o.inputs[0])
            for l in list(o.inputs[0].links):
                if l.from_node!=d: nt.links.remove(l)
        m.use_backface_culling=False
        t=nt.nodes.new('ShaderNodeTexImage'); t.image=im; nt.nodes.active=t; t.select=True
    bpy.ops.object.select_all(action='DESELECT'); obs=[o for o in sc.objects if o.get('lm')==K]
    for o in obs: o.select_set(True)
    act=next((o for o in obs if 'decal' not in o.name)); bpy.context.view_layer.objects.active=act
    dec=[o for o in obs if 'decal' in o.name]
    for o in dec: o.select_set(False)
    if len(obs)-len(dec)>1: bpy.ops.object.join()
    act=bpy.context.view_layer.objects.active; act.data.uv_layers.active=act.data.uv_layers['LM']
    for o in dec: o.select_set(True); o.data.uv_layers.active=o.data.uv_layers['LM']
    return sc,im
def bake(sun,sky,filt,smp):
    sc,im=load(sun,sky); sc.cycles.samples=smp; sc.cycles.use_adaptive_sampling=False; sc.render.bake.margin=0; sc.render.bake.use_clear=True; sc.render.bake.use_pass_color=False
    t=time.time(); bpy.ops.object.bake(type='DIFFUSE',pass_filter=filt,margin=0,use_clear=True); A=np.empty(N*N*4,'f4'); im.pixels.foreach_get(A); A=A.reshape(N,N,4)[::-1]; print('BAKE',K,filt,'%.1fs'%(time.time()-t),'mean',A[A[...,3]>0][:,:3].mean(0)); return A
s=bake(True,False,{'INDIRECT'},S); k=bake(False,True,{'DIRECT','INDIRECT'},int(S*1.5)); np.savez(f'{OUT}/lm_{K}.npz',sun=s[...,:3].astype('f4'),sky=k[...,:3].astype('f4'),cov=(k[...,3]>0))
