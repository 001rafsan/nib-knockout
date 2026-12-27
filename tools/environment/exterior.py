import bpy,bmesh,math,random,os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector as V, Matrix as M, noise
bpy.ops.wm.read_factory_settings(use_empty=True); import lights
OUT=lights.OUT; T=os.path.join(OUT,'../../../assets-src/textures'); sc=bpy.context.scene; R=random.Random(3)
def mat(n,c,ro=.8,tex=None,sc_=1,sss=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=ro
    return m
def mesh(n,vs,fs,m,loc=(0,0,0)):
    me=bpy.data.meshes.new(n); me.from_pydata(vs,[],fs); me.materials.append(m); o=bpy.data.objects.new(n,me); o.location=loc; sc.collection.objects.link(o); return o
def box(n,m,a,b): x0,y0,z0=a; x1,y1,z1=b; return mesh(n,[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
G=-4.0  # ground level: the classroom is on the first floor. Blender coords, eye at z=1.55
# grass: scan tinted by large noise and mowing stripes
g=mat('grass',(.1,.2,.05)); nt=g.node_tree; b=nt.nodes['Principled BSDF']; L=nt.links.new
ti=nt.nodes.new('ShaderNodeTexImage'); ti.image=bpy.data.images.load(f'{T}/leafy_grass_diff_2k.jpg'); tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.45,.45,.45); L(tc.outputs['Object'],mp.inputs[0]); L(mp.outputs[0],ti.inputs[0])
w=nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value=.055; w.inputs['Distortion'].default_value=.6; w.bands_direction='Y'; L(tc.outputs['Object'],w.inputs[0]); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=.12; L(tc.outputs['Object'],n.inputs['Vector'])
r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color=(.04,.085,.016,1); r.color_ramp.elements[1].color=(.10,.155,.03,1); L(n.outputs[0],r.inputs[0])
x=nt.nodes.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=.35; L(r.outputs[0],x.inputs[6]); L(w.outputs[0],x.inputs[7]); y=nt.nodes.new('ShaderNodeMix'); y.data_type='RGBA'; y.inputs[0].default_value=.35; L(x.outputs[2],y.inputs[6]); L(ti.outputs[0],y.inputs[7]); L(y.outputs[2],b.inputs['Base Color']); b.inputs['Roughness'].default_value=1; b.inputs['Specular IOR Level'].default_value=.08
mesh('ground',[(-900,-900,G),(900,-900,G),(900,900,G),(-900,900,G)],[(0,1,2,3)],g)
track=mat('track',(.36,.11,.055)); white=mat('white',(.8,.8,.78)); sand=mat('sand',(.45,.34,.2)); wallm=mat('wall',(.72,.62,.48)); fac=mat('fac',(.78,.74,.66)); glz=mat('glz',(.03,.05,.06),.08); dark=mat('dark',(.05,.05,.05)); path=mat('path',(.42,.38,.33))
def oval(cx,cy,hx,r0,r1,m,z):
    n=48; P=[]
    for i in range(n): a=2*math.pi*i/n; s=hx if math.sin(a)>=0 else -hx; P.append((math.cos(a),math.sin(a),s))
    vs=[(cx+c*r0,cy+s*r0+h,z) for c,s,h in P]+[(cx+c*r1,cy+s*r1+h,z) for c,s,h in P]; mesh('oval',vs,[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],m)
cx,cy=-52,-6; oval(cx,cy,30,24,32,track,G+.02)
for i in range(9): oval(cx,cy,30,24+i-.04,24+i+.05,white,G+.03)
mesh('pitch',[(cx-1.6,cy-11,G+.02),(cx+1.6,cy-11,G+.02),(cx+1.6,cy+11,G+.02),(cx-1.6,cy+11,G+.02)],[(0,1,2,3)],sand)
def rod(a,b,r,m):
    a,b=V(a),V(b); d=(b-a).normalized(); s=d.orthogonal().normalized(); t=d.cross(s); vs=[p+(s*math.cos(k*1.0472)+t*math.sin(k*1.0472))*r for p in(a,b) for k in range(6)]; mesh('rod',[tuple(v) for v in vs],[(k,(k+1)%6,6+(k+1)%6,6+k) for k in range(6)],m)
for yy in(cy-40,cy+40):
    for s in(-3.66,3.66): rod((cx+s,yy,G),(cx+s,yy,G+2.44),.07,white)
    rod((cx-3.66,yy,G+2.44),(cx+3.66,yy,G+2.44),.07,white)
# boundary wall, pavilion, far school wing
box('bw',wallm,(-112,-170,G),(-111.5,170,G+2.2)); box('pav',fac,(-104,14,G),(-97,44,G+4.2)); box('pavr',track,(-105,12,G+4.2),(-94.5,46,G+4.6))
for i in range(7): box('col',dark,(-95.2,15+i*4.6,G),(-94.95,15.25+i*4.6,G+4.2))
box('wing',fac,(-46,-92,G),(-12,-74,G+11.5))
for f in range(3):
    for i in range(9): box('wg',glz,(-44.6+i*3.6,-74.05,G+.9+f*3.7),(-41.8+i*3.6,-73.95,G+3.1+f*3.7))
box('path',path,(-13.5,-60,G),(-10.5,70,G+.03))
for i in range(6): rod((-14,-30+i*14,G),(-14,-30+i*14,G+4.5),.05,dark); box('lamp',white,(-14.2,-30.2+i*14,G+4.5),(-13.8,-29.8+i*14,G+4.62))
# hills
for k,(d,h,c) in enumerate(((420,34,(.30,.33,.30)),(640,62,(.42,.47,.52)))):
    m=mat(f'hill{k}',c,1); vs=[];n=220
    for i in range(n+1): a=2*math.pi*i/n; hh=h*(.35+.9*abs(noise.fractal(V((math.cos(a)*2.6,math.sin(a)*2.6,k*7)),1,2,5))); vs+= [(d*math.cos(a),d*math.sin(a),G-2),(d*math.cos(a),d*math.sin(a),G+hh)]
    mesh('hill',vs,[(2*i,2*i+2,2*i+3,2*i+1) for i in range(n)],m)
# neem trees: branching trunk + leaflet cards in clumps
bark=mat('bark',(.13,.085,.055),.95); leaves=[]
for c in((.030,.066,.014),(.045,.090,.018),(.070,.115,.026)):
    m=mat('leaf',c,.5); b=m.node_tree.nodes['Principled BSDF']; nt=m.node_tree; t=nt.nodes.new('ShaderNodeBsdfTranslucent'); t.inputs[0].default_value=(c[0]*1.1,c[1]*1.0,c[2]*.6,1); a=nt.nodes.new('ShaderNodeAddShader'); o=nt.nodes['Material Output']; nt.links.new(b.outputs[0],a.inputs[0]); nt.links.new(t.outputs[0],a.inputs[1]); nt.links.new(a.outputs[0],o.inputs[0]); leaves.append(m)
def tree(seed,H=9,W=4.2,nl=26000,ls=.13):
    Q=random.Random(seed); vs=[];fs=[];mi=[]
    def limb(a,b,ra,rb):
        d=(b-a).normalized(); s=d.orthogonal().normalized(); t=d.cross(s); k0=len(vs)
        for p,r in((a,ra),(b,rb)): vs.extend(p+(s*math.cos(k*.8976)+t*math.sin(k*.8976))*r for k in range(7))
        fs.extend((k0+k,k0+(k+1)%7,k0+7+(k+1)%7,k0+7+k) for k in range(7)); mi.extend([0]*7)
    tips=[]
    def grow(p,d,l,r,lev):
        q=p+d*l*.5+V((Q.uniform(-.1,.1),Q.uniform(-.1,.1),0))*l; e=q+(d+V((Q.uniform(-.25,.25),Q.uniform(-.25,.25),.1))).normalized()*l*.5; limb(p,q,r,r*.85); limb(q,e,r*.85,r*.66)
        tips.extend([e]+([q] if lev>1 else []))
        if lev>=3: return
        for i in range(3 if lev else 5):
            a=i*2.4+Q.uniform(-.4,.4); sp=Q.uniform(.45,.95); nd=(d+V((math.cos(a)*sp,math.sin(a)*sp,Q.uniform(-.1,.3)))).normalized(); grow(e,nd,l*Q.uniform(.6,.85),r*.62,lev+1)
    grow(V((0,0,0)),V((0,0,1)),H*.27,.2,0)
    for i in range(nl):
        c=Q.choice(tips); rr=W*.34; u=V((Q.gauss(0,1),Q.gauss(0,1),Q.gauss(0,1))).normalized()*Q.random()**.4*rr*.72; u.z=u.z*.8-rr*.1; p=c+u; a=Q.uniform(0,6.28); d=V((math.cos(a),math.sin(a),Q.uniform(-.7,.1))).normalized(); s=d.cross(V((Q.uniform(-.5,.5),Q.uniform(-.5,.5),1))).normalized(); L_=ls*Q.uniform(.8,1.6); k=len(vs)
        vs.extend((p,p+d*L_*.5+s*L_*.24,p+d*L_,p+d*L_*.5-s*L_*.24)); fs.append((k,k+1,k+2,k+3)); mi.append(1+(0 if u.length<rr*.4 else Q.choice((1,1,2,0))))
    me=bpy.data.meshes.new('tree'); me.from_pydata([tuple(v) for v in vs],[],fs); [me.materials.append(m) for m in [bark]+leaves]; me.polygons.foreach_set('material_index',mi); return me
TM=[tree(1,9.5,5.4,150000,.12),tree(2,8.0,5.6,130000,.12),tree(3,11,5.0,140000,.12)]
def put(k,x,y,s=1): o=bpy.data.objects.new('t',TM[k]); o.location=(x,y,G); o.rotation_euler=(0,0,R.uniform(0,6.28)); o.scale=(s,s,s*R.uniform(.92,1.08)); sc.collection.objects.link(o)
for y in range(-160,170,6): put(R.randrange(3),-117+R.uniform(-3,3),y+R.uniform(-3,3),R.uniform(1.3,2.0))
for y in range(-66,84,9): 
    if abs(y+6)>8 or 1: put(R.randrange(3),-88+R.uniform(-3,3),y+R.uniform(-3,3),R.uniform(.9,1.25))
for x_,y_,k,s in((-17,-13.5,0,.92),(-19,9,1,.80),(-24,-31,2,1),(-22,27,0,1.),(-16,44,1,1)): put(k,x_,y_,s)   # near neems, blender y = -runtime z
for i in range(70):  # gardens beyond both corridor ends
    a=math.radians(R.uniform(30,150)); d=R.uniform(25,85); sgn=1 if i%2 else -1
    if abs(d*math.cos(a)+4-6)<9 and d<60: d+=45
    put(R.randrange(3),d*math.cos(a)+4,sgn*d*math.sin(a),R.uniform(.7,1.1))
for i in range(50): a=R.uniform(-1.2,1.2); d=R.uniform(26,90); put(R.randrange(3),d*math.cos(a)+10,d*math.sin(a),R.uniform(.9,1.3))
hedge=TM[1]
for sgn in(-1,1):
    for i in range(14): o=bpy.data.objects.new('h',hedge); o.location=(-6+i*2.0,sgn*15.5,G-1.9); o.scale=(.36,.36,.34); o.rotation_euler=(0,0,i*1.7); sc.collection.objects.link(o)
# light
lights.setup(bake=False,sun=True,sky=False); wd=sc.world; nt=wd.node_tree
for n in list(nt.nodes):
    if n.type not in('BACKGROUND','OUTPUT_WORLD'): nt.nodes.remove(n)
s=nt.nodes.new('ShaderNodeTexSky')
try: s.sky_type='MULTIPLE_SCATTERING'
except Exception: s.sky_type='NISHITA'
s.sun_disc=False; s.sun_elevation=lights.ELEV; d=-lights.B(lights.SUN_DIR); s.sun_rotation=math.atan2(d.x,d.y); s.altitude=200
for k,v in(('aerosol_density',2.2),('dust_density',2.2),('air_density',1.0)):
    if hasattr(s,k): setattr(s,k,v)
bg=nt.nodes['Background']; nt.links.new(s.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=float(os.environ.get('SKYK','.35'))
c=bpy.data.cameras.new('c'); c.type='PANO'
try: c.panorama_type='EQUIRECTANGULAR'
except Exception: c.cycles.panorama_type='EQUIRECTANGULAR'
c.clip_end=5000; o=bpy.data.objects.new('c',c); o.location=(0,0,1.55); o.rotation_euler=(math.pi/2,0,-math.pi/2); sc.collection.objects.link(o); sc.camera=o
W=int(os.environ.get('PW','4096')); sc.render.resolution_x=W; sc.render.resolution_y=W//2; sc.cycles.samples=int(os.environ.get('PS','96')); sc.cycles.use_denoising=True; sc.view_settings.view_transform='Raw' if 0 else 'Standard'
sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_depth='16'; sc.render.filepath=f'{OUT}/exterior.exr'; bpy.ops.render.render(write_still=True)
import numpy as np
im=bpy.data.images.load(f'{OUT}/exterior.exr',check_existing=True); a=np.empty(W*W//2*4,'f4'); im.pixels.foreach_get(a); a=a.reshape(W//2,W,4)[::-1,:,:3]; np.save(f'{OUT}/exterior.npy',a.astype('f2'))
up=a[:W//4]; wgt=np.cos(np.linspace(np.pi/2,0,W//4))[:,None,None]; print('SKYMEAN',(up*wgt).sum((0,1))/(wgt.sum()*W),'GROUND',a[W//4:W*3//8].mean((0,1)))
