# Modelling helpers. All input is in runtime coordinates (Y up); converted to Blender (Z up) when objects are created.
import bpy, bmesh, json, os, math, random
from mathutils import Vector as V, Matrix as M
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(HERE,'out')
PAL=list(json.load(open(f'{HERE}/palette.json'))); LAY=json.load(open(f'{HERE}/art/layout.json'))
W2B=M(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
rnd=random.Random(11)
SCALE={'oak':1.0,'terrazzo':2.4,'ceiling':1.2,'linen':.27,'paint':1.0}
OBJ={}
class Obj:
    def __init__(s,name,origin=(0,0,0),**extra): s.name=name; s.o=V(origin); s.bm=bmesh.new(); s.uv=s.bm.loops.layers.uv.new('UVMap'); s.mats=[]; s.extra=extra; OBJ[name]=s
    def mi(s,m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
def obj(name,origin=(0,0,0),**e): return OBJ.get(name) or Obj(name,origin,**e)
def palmat(m): return ('pal',m) if m in PAL else (m,None)
def paluv(c): i=PAL.index(c); return ((i%16+.5)/16, 1-(i//16+.5)/8)
def add(o,bm,mat,grain=None,xf=None,uvrect=None,smooth=True,off=None):
    """append temp bmesh bm (runtime coords) to object o with material mat and generated uv0"""
    o=obj(o) if isinstance(o,str) else o
    mn,cell=palmat(mat); mi=o.mi(mn); src=bm.loops.layers.uv.active; bm.normal_update()
    if off is None: off=(rnd.random(),rnd.random()) if mn=='oak' else (0,0)
    vm={}
    for v in bm.verts:
        c=v.co if xf is None else xf@v.co; vm[v]=o.bm.verts.new(c-o.o)
    for f in bm.faces:
        try: nf=o.bm.faces.new([vm[v] for v in f.verts])
        except ValueError: continue
        nf.material_index=mi; nf.smooth=smooth
        n=f.normal; ax=max(range(3),key=lambda i:abs(n[i]))
        for l,nl in zip(f.loops,nf.loops):
            c=l.vert.co
            if cell: uv=paluv(cell)
            elif src is not None: uv=l[src].uv[:]
            else:
                k=1/SCALE.get(mn,1); t=[i for i in range(3) if i!=ax]
                if grain is not None and grain in t: u,w=grain,[i for i in t if i!=grain][0]
                else: u,w=(0,2) if ax==1 else ((2,1) if ax==0 else (0,1))
                uv=(c[u]*k+off[0],c[w]*k+off[1])
            nl[o.uv].uv=uv
    bm.free()
X,Y,Z=0,1,2
def roty(a,p=(0,0,0)): return M.Translation(V(p))@M.Rotation(a,4,'Y')@M.Translation(-V(p))
def box(o,mat,x0,y0,z0,x1,y1,z1,b=.003,seg=1,**k):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
    s=V((abs(x1-x0),abs(y1-y0),abs(z1-z0))); c=V(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2))
    for v in bm.verts: v.co=V((v.co.x*s.x,v.co.y*s.y,v.co.z*s.z))+c
    b=min(b,min(s)*.45)
    if b>0: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=b,segments=seg,profile=.5,affect='EDGES')
    add(o,bm,mat,**k)
def prism(o,mat,pts,y0,y1,b=.003,seg=1,axis='y',**k):
    """extrude 2D outline (a,b) along axis. axis y: (x,z)"""
    bm=bmesh.new()
    P=(lambda a,c,h:V((a,h,c))) if axis=='y' else ((lambda a,c,h:V((h,c,a))) if axis=='x' else (lambda a,c,h:V((a,c,h))))
    lo=[bm.verts.new(P(a,c,y0)) for a,c in pts]; hi=[bm.verts.new(P(a,c,y1)) for a,c in pts]; n=len(pts)
    f1=bm.faces.new(lo); f2=bm.faces.new(hi); 
    for i in range(n): bm.faces.new((lo[i],lo[(i+1)%n],hi[(i+1)%n],hi[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    if b>0: bmesh.ops.bevel(bm,geom=list(set(f1.edges[:]+f2.edges[:])),offset=b,segments=seg,profile=.5,affect='EDGES')
    add(o,bm,mat,**k)
def rrect(x0,z0,x1,z1,r,n=5):
    p=[]
    for cx,cz,a0 in ((x1-r,z1-r,0),(x0+r,z1-r,90),(x0+r,z0+r,180),(x1-r,z0+r,270)):
        for i in range(n+1): a=math.radians(a0+90*i/n); p.append((cx+r*math.cos(a),cz+r*math.sin(a)))
    return p
def tube(o,mat,pts,r,seg=8,rb=0,caps=True,closed=False,**k):
    pts=[V(p) for p in pts]
    if rb: # round bends
        q=[pts[0]]
        for a,p,c in zip(pts,pts[1:],pts[2:]):
            d1=(a-p); d2=(c-p); t=min(rb,d1.length*.49,d2.length*.49); s=p+d1.normalized()*t; e=p+d2.normalized()*t
            for i in range(5): u=i/4; q.append(s*(1-u)**2+p*2*u*(1-u)+e*u*u)
        pts=q+[pts[-1]]
    bm=bmesh.new(); rings=[]; n=len(pts); up=None
    rr=r if callable(r) else (lambda t:r)
    for i,p in enumerate(pts):
        d=(pts[(i+1)%n]-pts[i-1]) if closed else (pts[min(i+1,n-1)]-pts[max(i-1,0)]); d.normalize()
        if up is None: up=V((0,1,0)) if abs(d.y)<.9 else V((1,0,0))
        s=d.cross(up).normalized(); up=s.cross(d).normalized(); R=rr(i/max(n-1,1))
        rings.append([bm.verts.new(p+(s*math.cos(2*math.pi*j/seg)+up*math.sin(2*math.pi*j/seg))*R) for j in range(seg)])
    m=n if closed else n-1
    for i in range(m):
        a,b=rings[i],rings[(i+1)%n]
        for j in range(seg): bm.faces.new((a[j],a[(j+1)%seg],b[(j+1)%seg],b[j]))
    if caps and not closed: bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); add(o,bm,mat,**k)
def cyl(o,mat,a,b,r,seg=16,r2=None,**k): r2=r if r2 is None else r2; tube(o,mat,[a,b],(lambda t:r+(r2-r)*t),seg,**k)
def lathe(o,mat,c,prof,seg=24,**k):
    bm=bmesh.new(); R=[]
    for r,y in prof:
        if r<1e-5: R.append([bm.verts.new((c[0],c[1]+y,c[2]))])
        else: R.append([bm.verts.new((c[0]+r*math.cos(2*math.pi*j/seg),c[1]+y,c[2]+r*math.sin(2*math.pi*j/seg))) for j in range(seg)])
    for a,b in zip(R,R[1:]):
        for j in range(seg):
            q=[a[j%len(a)],a[(j+1)%len(a)],b[(j+1)%len(b)],b[j%len(b)]]; u=[]
            for v in q:
                if v not in u: u.append(v)
            if len(u)>2: bm.faces.new(u)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); add(o,bm,mat,**k)
def quad(o,mat,c,right,up,w,h,rect=None,atlas=None,inset=0):
    """flat plane facing right x up. rect = pixel rect in atlas"""
    c=V(c); r=V(right).normalized()*w/2; u=V(up).normalized()*h/2; bm=bmesh.new(); L=bm.loops.layers.uv.new('t')
    vs=[bm.verts.new(p) for p in (c-r-u,c+r-u,c+r+u,c-r+u)]; f=bm.faces.new(vs)
    if rect is None: uv=[(0,0),(1,0),(1,1),(0,1)]
    else:
        W,H=LAY[atlas or mat]['size']; x,y,ww,hh=rect; x+=inset;y+=inset;ww-=2*inset;hh-=2*inset
        uv=[(x/W,1-(y+hh)/H),((x+ww)/W,1-(y+hh)/H),((x+ww)/W,1-y/H),(x/W,1-y/H)]
    for l,t in zip(f.loops,uv): l[L].uv=t
    add(o,bm,mat)
def art(o,atlas,key,c,right,w,h=None,inset=1):
    x,y,ww,hh=LAY[atlas][key]; quad(o,atlas,c,right,(0,1,0),w,h or w*hh/ww,(x,y,ww,hh),atlas,inset)
def framed(o,atlas,key,c,right,w,frame='blackframe',mount=.035,depth=.028,fw=.018):
    """framed picture on a wall: c on the wall surface"""
    x,y,ww,hh=LAY[atlas][key]; h=w*hh/ww; r=V(right).normalized(); n=r.cross(V((0,1,0))); c=V(c); W=w/2+mount; H=h/2+mount
    def bx(m,a0,a1,b0,b1,d0,d1,b=.002):
        p=c+r*a0+V((0,b0,0))+n*d0; q=c+r*a1+V((0,b1,0))+n*d1; box(o,m,p.x,p.y,p.z,q.x,q.y,q.z,b,grain=1 if b1-b0>abs(a1-a0) else (0 if abs(r.x)>.5 else 2))
    bx(frame,-W-fw,W+fw,H,H+fw,0,depth); bx(frame,-W-fw,W+fw,-H-fw,-H,0,depth); bx(frame,-W-fw,-W,-H,H,0,depth); bx(frame,W,W+fw,-H,H,0,depth)
    bx('paper',-W,W,-H,H,0,depth*.55,0); quad(o,atlas,c+n*(depth*.55+.0015),r,(0,1,0),w,h,(x,y,ww,hh),atlas,1)
def pinned(o,key,c,right,w,tilt=0,atlas='art1'):
    x,y,ww,hh=LAY[atlas][key]; h=w*hh/ww; r=V(right).normalized(); n=r.cross(V((0,1,0))); R=M.Rotation(tilt,3,n); rr=R@r; u=R@V((0,1,0)); c=V(c)+n*.003
    quad(o,atlas,c,rr,u,w,h,(x,y,ww,hh),atlas,1)
    for s in (-1,1): p=c+rr*s*w*.44+u*h*.46; cyl(o,rnd.choice(['red','mustard','bottleblue','white']),p,p+n*.009,.005,8,.0035)
def wall(o,mat,axis,at,face,u0,u1,v0,v1,holes=(),reveal=0,rmat=None,rholes=None):
    """axis-aligned wall with rectangular holes. axis 'x': plane x=at, u=z; 'z': plane z=at, u=x; 'y': plane y=at, u=x, v=z.
    face +1/-1 normal along axis; reveal: depth of hole sides away from the room"""
    def P(u,v,d=0):
        a=at-face*d
        return (a,v,u) if axis=='x' else ((u,v,a) if axis=='z' else (u,a,v))
    N=V((1,0,0)) if axis=='x' else (V((0,0,1)) if axis=='z' else V((0,1,0))); N=N*face
    us=sorted({u0,u1,*[h[i] for h in holes for i in (0,1)]}); vs=sorted({v0,v1,*[h[i] for h in holes for i in (2,3)]}); bm=bmesh.new()
    def q(pts,n):
        f=bm.faces.new([bm.verts.new(p) for p in pts]); f.normal_update()
        if f.normal.dot(n)<0: f.normal_flip()
    for a,b in zip(us,us[1:]):
        for c,d in zip(vs,vs[1:]):
            m=((a+b)/2,(c+d)/2)
            if any(h[0]<m[0]<h[1] and h[2]<m[1]<h[3] for h in holes): continue
            q([P(a,c),P(b,c),P(b,d),P(a,d)],N)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-5); add(o,bm,mat,smooth=False)
    if reveal:
        for h in (holes if rholes is None else rholes):
            bm=bmesh.new(); a,b,c,d=h[:4]; mid=V(P((a+b)/2,(c+d)/2,reveal/2))
            for p in ([(a,c),(b,c)],[(b,c),(b,d)],[(b,d),(a,d)],[(a,d),(a,c)]):
                if axis!='y' and p[0][1]==p[1][1]==0 : continue
                pts=[V(P(*p[0])),V(P(*p[1])),V(P(*p[1],reveal)),V(P(*p[0],reveal))]; ce=sum(pts,V())/4; q(pts,mid-ce)
            add(o,bm,rmat or mat,smooth=False)
def window(o,axis,at,u0,u1,v0,v1,cols,rows=(),fr=.045,dep=.07,mat='blackframe',glass=None,sash=()):
    """slim frame centred at plane `at`. cols = mullion positions, rows = transom heights"""
    def bx(a0,a1,b0,b1,d=dep):
        if axis=='x': box(o,mat,at-d/2,b0,a0,at+d/2,b1,a1,.003)
        else: box(o,mat,a0,b0,at-d/2,a1,b1,at+d/2,.003)
    bx(u0,u1,v1-fr,v1); bx(u0,u1,v0,v0+fr); bx(u0,u0+fr,v0+fr,v1-fr); bx(u1-fr,u1,v0+fr,v1-fr)
    for c in cols: bx(c-fr*.42,c+fr*.42,v0+fr,v1-fr,dep*.9)
    e=[u0+fr]+[c for c in cols]+[u1-fr]
    for r in rows:
        for a,b in zip(e,e[1:]): bx(a+(0 if a==e[0] else fr*.42),b-(0 if b==e[-1] else fr*.42),r-fr*.42,r+fr*.42,dep*.8)
    if glass:
        c=((u0+u1)/2,(v0+v1)/2); r=(0,0,-1) if axis=='x' else (1,0,0)
        quad(glass,'glass',(at,c[1],c[0]) if axis=='x' else (c[0],c[1],at),r,(0,1,0),u1-u0-.02,v1-v0-.02)
# ---------- finalize
def img(n,cs='sRGB'):
    i=bpy.data.images.load(f'{OUT}/{n}.png',check_existing=True); i.colorspace_settings.name=cs; return i
def make_mat(name):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; L=nt.links.new
    def tex(n,cs='sRGB',near=False):
        t=nt.nodes.new('ShaderNodeTexImage'); t.image=img(n,cs); t.interpolation='Closest' if near else 'Linear'; return t
    def orm(n,near=False):
        t=tex(n,'Non-Color',near); s=nt.nodes.new('ShaderNodeSeparateColor'); L(t.outputs[0],s.inputs[0]); L(s.outputs[1],b.inputs['Roughness']); L(s.outputs[2],b.inputs['Metallic'])
    def nrm(n,st=1):
        t=tex(n,'Non-Color'); k=nt.nodes.new('ShaderNodeNormalMap'); k.inputs[0].default_value=st; L(t.outputs[0],k.inputs[1]); L(k.outputs[0],b.inputs['Normal'])
    def col(n,**k): t=tex(n,**k); L(t.outputs[0],b.inputs['Base Color']); return t
    m.use_backface_culling=True
    if name=='pal': col('pal',near=True); orm('pal_orm',True)
    elif name in('terrazzo','oak'): col(name); orm(name+'_orm'); name=='oak' and nrm('oak_n',.5)
    elif name=='linen': col('linen'); nrm('linen_n',.6); b.inputs['Roughness'].default_value=.95
    elif name=='ceiling': col('ceiling'); b.inputs['Roughness'].default_value=.95
    elif name=='paint': b.inputs['Base Color'].default_value=(.83,.81,.765,1); b.inputs['Roughness'].default_value=.72; nrm('plaster_n',.35)
    elif name in('art1','art2'): col(name); b.inputs['Roughness'].default_value=.5
    elif name in('decal','decald','decalw'): t=tex('decal'); b.inputs['Base Color'].default_value={'decal':(.62,.36,.10,1),'decald':(.03,.05,.10,1),'decalw':(.85,.88,.88,1)}[name]; L(t.outputs[1],b.inputs['Alpha']); b.inputs['Roughness'].default_value=.3; b.inputs['Metallic'].default_value=.0; m.surface_render_method='BLENDED'
    elif name=='leaf': col('leaf'); b.inputs['Roughness'].default_value=.42; m.use_backface_culling=False
    elif name=='glass': b.inputs['Base Color'].default_value=(.9,.95,.95,1); b.inputs['Alpha'].default_value=.1; b.inputs['Roughness'].default_value=.03; m.surface_render_method='BLENDED'; m.use_backface_culling=False
    elif name=='led': b.inputs['Base Color'].default_value=(1,1,1,1); b.inputs['Emission Color'].default_value=(1,.93,.82,1); b.inputs['Emission Strength'].default_value=1
    elif name=='glow': t=col('art2'); L(t.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=1
    elif name=='screen': b.inputs['Base Color'].default_value=(.02,.02,.025,1); b.inputs['Roughness'].default_value=.18
    return m
def finish():
    sc=bpy.context.scene; mats={}
    for o in OBJ.values():
        me=bpy.data.meshes.new(o.name)
        for n in o.mats:
            if n not in mats: mats[n]=make_mat(n)
            me.materials.append(mats[n])
        bmesh.ops.transform(o.bm,matrix=W2B,verts=o.bm.verts[:])
        for e in o.bm.edges:
            if len(e.link_faces)==2 and e.calc_face_angle(0)>math.radians(52): e.smooth=False
        o.bm.to_mesh(me); o.bm.free(); ob=bpy.data.objects.new(o.name,me); ob.location=W2B@o.o; sc.collection.objects.link(ob)
        for k,v in o.extra.items(): ob[k]=v
        w=ob.modifiers.new('wn','WEIGHTED_NORMAL'); w.keep_sharp=True; w.weight=80
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
    for ob in list(sc.collection.objects):
        if ob.type!='MESH' or 'wn' not in ob.modifiers: continue
        me=bpy.data.meshes.new_from_object(ob.evaluated_get(dg),depsgraph=dg); old=ob.data; ob.modifiers.clear(); ob.data=me; me.name=ob.name
        bpy.data.meshes.remove(old)
