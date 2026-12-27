# lightmap UVs (UVMap -> texture, LM -> lightmap). blender_run uv.py
import bpy,math,os,sys,numpy as np; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'out'); bpy.ops.wm.open_mainfile(filepath=f'{OUT}/school_raw.blend')
O=bpy.data.objects
from pack import unwrap,pack
def place(o,x,y,w):  # block in pixels of a 2048 atlas
    uv=o.data.uv_layers['LM'].data; n=len(uv); import numpy as np; a=np.empty(n*2,'f4'); uv.foreach_get('uv',a); a=a.reshape(-1,2); a=(a*(w-8)+[x+4,y+4])/2048; uv.foreach_set('uv',a.ravel())
grp={}
for o in O:
    if o.type=='MESH' and o.get('lm'): grp.setdefault(o['lm'],[]).append(o)
for k in('A','B','C','D'):
    unwrap(grp[k],.00075,66 if k in'AC' else 80)
def copyuv(src,dst):
    import numpy as np; n=len(src.data.loops); a=np.empty(n*2,'f4'); src.data.uv_layers['LM'].data.foreach_get('uv',a); 
    if 'LM' not in dst.data.uv_layers: dst.data.uv_layers.new(name='LM')
    dst.data.uv_layers['LM'].data.foreach_set('uv',a); dst.data.uv_layers.active=dst.data.uv_layers['LM']; dst.data.uv_layers['UVMap'].active_render=True
ch=sorted(k for k in grp if k.startswith('chair_')); dk=sorted(k for k in grp if k.startswith('desk_'))
unwrap(grp[ch[0]],.0095); unwrap(grp[dk[0]],.005)
for k in ch[1:]: copyuv(grp[ch[0]][0],grp[k][0])
for k in dk[1:]: copyuv(grp[dk[0]][0],grp[k][0])
for i,k in enumerate(ch): place(grp[k][0],(i%6)*256,(i//6)*256,256); grp[k][0]['lm']='E'
for i,k in enumerate(dk): x,y=((i%5)*408,1024+(i//5)*408) if i<10 else (1540,(i-10)*408); place(grp[k][0],x,y,400); grp[k][0]['lm']='E'
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/school.blend')
import numpy as np
for k,v in grp.items():
    if len(k)==1:
        A=0;T=0
        for o in v:
            me=o.data; me.calc_loop_triangles(); uv=np.empty(len(me.loops)*2,'f4'); me.uv_layers['LM'].data.foreach_get('uv',uv); uv=uv.reshape(-1,2); t=np.array([l.loops[:] for l in me.loop_triangles]); a,b,c=uv[t[:,0]],uv[t[:,1]],uv[t[:,2]]; A+=np.abs((b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0])).sum()/2; T+=sum(l.area for l in me.loop_triangles)
        print('ATLAS',k,'fill %.2f'%A,'area %.0f m2'%T,'texels/m %.0f'%(2048*math.sqrt(A/T)))
