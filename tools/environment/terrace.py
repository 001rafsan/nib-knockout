# Rhea's rooftop party. Local coordinates: Y up, table at the origin side, city towards -Z. blender_run terrace.py  -> out/terrace.blend (+ LM uv, atlas T)
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,math,random,json
bpy.ops.wm.read_factory_settings(use_empty=True)
import kit; from kit import *
EX=json.load(open(f'{HERE}/terrace_palette.json')); PAL+=list(EX); kit.LAY['tart']=json.load(open(f'{HERE}/art/terrace.json')); kit.SCALE.update(deck=2.24)
_img=kit.img; kit.img=lambda n,cs='sRGB': _img({'pal':'t_pal','pal_orm':'t_pal_orm'}.get(n,n),cs)
_mk=kit.make_mat
def mk(name):
    if name not in('deck','tart','bulb','fairy','neon','flame','warmglow'): return _mk(name)
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; L=nt.links.new; m.use_backface_culling=True
    if name in('deck','tart'):
        t=nt.nodes.new('ShaderNodeTexImage'); t.image=kit.img(name); L(t.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.6
        if name=='deck': r=nt.nodes.new('ShaderNodeTexImage'); r.image=kit.img('deck_orm','Non-Color'); s=nt.nodes.new('ShaderNodeSeparateColor'); L(r.outputs[0],s.inputs[0]); L(s.outputs[1],b.inputs['Roughness']); L(s.outputs[2],b.inputs['Metallic'])
    return m
kit.make_mat=mk
UP=(0,1,0); K=dict(lm='T',zone='terrace'); Q=random.Random(5)
W0,W1,D0,D1=-7.0,7.0,-6.0,6.0
fl=obj('terrace_floor',**K); S=obj('terrace_shell',**K); F=obj('terrace_props',**K)
bulbs=obj('terrace_bulbs',zone='terrace'); fairy=obj('terrace_fairy',zone='terrace'); neon=obj('terrace_sign',zone='terrace'); flame=obj('terrace_flames',zone='terrace'); GL=obj('terrace_glass',zone='terrace'); PL=obj('terrace_plants',zone='terrace'); FL=obj('terrace_flowers',zone='terrace')
LIGHTS=[]  # (kind,pos,power,colour,radius) for the bake
# ---------------- floor, dance floor, parapet
DX,DZ=3.9,-1.9   # dance floor centre
wall(fl,'deck','y',0,1,W0,W1,D0,D1)
for i in range(6):
    for j in range(6): box(fl,'danceA' if (i+j)%2 else 'danceB',DX-1.5+i*.5+.002,0,DZ-1.5+j*.5+.002,DX-1.0+i*.5-.002,.03,DZ-1.0+j*.5-.002,.002)
for a in(-1,1): box(fl,'brass',DX+a*1.5+(0 if a>0 else -.03),0,DZ-1.53,DX+a*1.5+(.03 if a>0 else 0),.031,DZ+1.53,.004); box(fl,'brass',DX-1.5,0,DZ+a*1.5+(0 if a>0 else -.03),DX+1.5,.031,DZ+a*1.5+(.03 if a>0 else 0),.004)
def parapet(ax,at,a,b,sg):
    """low masonry, glass above, brushed rail. sg: outward sign"""
    bx=(lambda m,u0,y0,w0,u1,y1,w1,bv=.004: box(S,m,u0,y0,at+sg*w0,u1,y1,at+sg*w1,bv,grain=X)) if ax=='z' else (lambda m,u0,y0,w0,u1,y1,w1,bv=.004: box(S,m,at+sg*w0,y0,u0,at+sg*w1,y1,u1,bv,grain=Z))
    bx('offwhite',a,0,0,b,.34,.18,.004); bx('coping',a,.34,-.02,b,.375,.20,.006); n=round((b-a)/1.4); 
    for i in range(n+1): u=a+(b-a)*i/n; u=min(max(u,a+.03),b-.03); bx('iron',u-.02,.375,.075,u+.02,1.09,.105)
    bx('teak',a,1.09,.045,b,1.13,.135,.008)
    for i in range(n):
        u=a+(b-a)*(i+.5)/n; w=(b-a)/n-.07; quad(GL,'glass',(u,.72,at+sg*.09) if ax=='z' else (at+sg*.09,.72,u),(1,0,0) if ax=='z' else (0,0,1),UP,w,.68)
parapet('z',D0,W0,W1,-1); parapet('x',W0,D0,D1,-1); parapet('x',W1,D0,D1,1)
# ---------------- stair house along +Z with the entrance
H=3.05; DR=(1.45,2.55,0,2.25); wall(S,'paint','z',D1,-1,W0,W1,0,H,[DR,(-5.6,-4.4,1.0,2.1)],reveal=.22); box(S,'coping',W0-.1,H,D1-.06,W1+.1,H+.06,D1+.4,.008); box(S,'skirting',W0,0,D1-.012,1.45,.10,D1,.002); box(S,'skirting',2.55,0,D1-.012,W1,.10,D1,.002)
box(S,'teak',1.40,0,D1-.03,1.45,2.30,D1+.05,.004,grain=Y); box(S,'teak',2.55,0,D1-.03,2.60,2.30,D1+.05,.004,grain=Y); box(S,'teak',1.40,2.25,D1-.03,2.60,2.30,D1+.05,.004,grain=X)
wall(S,'paint','z',D1+1.3,-1,.9,3.1,0,2.6); wall(S,'paint','x',.9,1,D1+.2,D1+1.3,0,2.6); wall(S,'paint','x',3.1,-1,D1+.2,D1+1.3,0,2.6); wall(S,'teak','y',0.001,1,.9,3.1,D1,D1+1.3); wall(S,'paint','y',2.6,-1,.9,3.1,D1+.2,D1+1.3)
R=roty(1.75,(1.47,0,D1+.02)); box(S,'teak',1.47,.01,D1+.0,2.53,2.24,D1+.045,.004,grain=Y,xf=R); LIGHTS.append(('point',(2.0,2.2,D1+.75),60,(1,.70,.42),.12))
window(S,'z',D1+.12,-5.6,-4.4,1.0,2.1,[-5.0],[],glass=None); quad(neon,'warmglow',(-5.0,1.55,D1+.17),(-1,0,0),UP,1.2,1.1); LIGHTS.append(('area',(-5.0,1.55,D1-.02),14,(1,.72,.45),(1.1,1.0,-1)))
for x in(.75,3.25,-2.4,-6.4,5.9): # wall lamps
    cyl(S,'iron',(x,2.02,D1),(x,2.02,D1-.10),.012,8); lathe(S,'iron',(x,1.90,D1-.12),[(0,.16),(.03,.155),(.075,.07),(.078,.066),(.028,.14),(0,.14)],16); lathe(bulbs,'bulb',(x,1.955,D1-.12),[(0,-.03),(.02,-.022),(.027,0),(.018,.03),(.01,.045)],10); LIGHTS.append(('point',(x,1.90,D1-.13),16,(1,.60,.28),.035))
# polaroids on a cord beside the door
tube(S,'iron',[(3.7,1.72,D1-.015),(4.6,1.64,D1-.015),(5.5,1.72,D1-.015)],.0025,5)
for i in range(7): x=3.82+i*.26; y=1.72-.08*(1-((x-4.6)/.9)**2)-.005; pinned(F,f'p{i%4}',(x,y-.085,D1-.012),(-1,0,0),.13,Q.uniform(-.07,.07),atlas='tart')
# welcome board on an easel
ez=5.15; ex=.65; 
for s in(-1,1): tube(F,'teak',[(ex+s*.30,0,ez-.16),(ex+s*.10,1.45,ez+.10)],.014,6)
tube(F,'teak',[(ex,0,ez+.42),(ex,1.35,ez+.10)],.012,6); XE=M.Translation(V((ex,.98,ez-.005)))@M.Rotation(math.radians(9),4,'X'); box(F,'teak',-.40,-.235,-.012,.40,.235,.012,.004,xf=XE)
bm=bmesh.new(); uvl=bm.loops.layers.uv.new('t'); x,y,w,h=kit.LAY['tart']['chalk']; f=bm.faces.new([bm.verts.new(p) for p in((.375,-.208,-.0135),(-.375,-.208,-.0135),(-.375,.208,-.0135),(.375,.208,-.0135))]); [setattr(l[uvl],'uv',u) for l,u in zip(f.loops,((x/1024,1-(y+h)/1024),((x+w)/1024,1-(y+h)/1024),((x+w)/1024,1-y/1024),(x/1024,1-y/1024)))]; add(F,bm,'tart',xf=XE)
# ---------------- pergola with the sign, garlands and bunting
PX0,PX1,PZ=-2.15,2.15,-5.35; PH=2.75
for x in(PX0,PX1):
    for z in(PZ,PZ+.95): box(S,'teak',x-.05,0,z-.05,x+.05,PH,z+.05,.006,grain=Y); box(S,'iron',x-.07,0,z-.07,x+.07,.05,z+.07,.004)
    box(S,'teak',x-.045,PH,PZ-.25,x+.045,PH+.13,PZ+1.2,.006,grain=Z)
for i in range(9): z=PZ-.12+i*.15; box(S,'teak',PX0-.3,PH+.13,z-.022,PX1+.3,PH+.21,z+.022,.004,grain=X)
box(S,'teak',PX0,PH-.14,PZ-.03,PX1,PH-.02,PZ+.03,.005,grain=X); box(S,'teak',PX0,.95,PZ-.02,PX1,1.0,PZ+.02,.005,grain=X)
for i in range(26): x=PX0+.09+i*(PX1-PX0-.18)/25; box(S,'teak',x-.011,1.0,PZ-.011,x+.011,PH-.14,PZ+.011,.002,grain=Y)
def flower(o,c,r,m,s):
    """marigold head: three rings of ruffled petals above and below"""
    bm=bmesh.new(); q=random.Random(s); bmesh.ops.create_icosphere(bm,subdivisions=1,radius=r*.80)
    for v in bm.verts: v.co.y*=.72
    for h in(1,-1):
        for k,(rr,y0,y1,n) in enumerate(((1.0,.05,.26,8),(.74,.24,.56,7),(.42,.44,.72,5))):
            for i in range(n):
                a=(i+k*.5+q.uniform(-.12,.12))*6.283/n; w=1.0*6.283/n; e=rr*q.uniform(.92,1.08); P=[(rr*.30,a-w*.35,y0*.9+.05),(e,a-w*.62,y1*.82),(e*1.03,a,y1*.66),(e,a+w*.62,y1*.82),(rr*.30,a+w*.35,y0*.9+.05)]; v=[bm.verts.new((r*d*math.cos(t),r*h*y,r*d*math.sin(t))) for d,t,y in P]; f=bm.faces.new(v if h<0 else v[::-1]); f.normal_update()
                if f.normal.dot(f.calc_center_median())<0: f.normal_flip()
    add(o,bm,m,xf=M.Translation(V(c))@M.Rotation(q.uniform(0,6),4,'Y')@M.Rotation(q.uniform(-.7,.7),4,'X'),smooth=False)
nf=0
def garland(p,step=.052,r=.034,mix=6):
    global nf; pts=[V(a) for a in p]; L=0; acc=0
    for a,b in zip(pts,pts[1:]):
        d=(b-a).length; t=-acc
        while t+step<=d: t+=step; flower(FL,a+(b-a)*t/d,r*Q.uniform(.9,1.1),'marigoldy' if (nf//mix)%2 else 'marigold',nf); nf+=1
        acc=d-t
def sag(a,b,s,n=14): a,b=V(a),V(b); return [a+(b-a)*i/n-V((0,s*4*(i/n)*(1-i/n),0)) for i in range(n+1)]
for i in range(9): x=PX0+.02+i*(PX1-PX0-.04)/8; L=[1.55,1.05,.62,.40,.34,.40,.62,1.05,1.55][i]; garland([(x,PH-.13,PZ+.07),(x,PH-.13-L,PZ+.07)])
for i in range(4): a=PX0+(PX1-PX0)*i/4; garland(sag((a,PH+.02,PZ+1.0),(a+(PX1-PX0)/4,PH+.02,PZ+1.0),.20))
for i in range(6): a=W0+.1+i*(W1-W0-.2)/6; 
for a,b in((-6.9,-4.6),(-4.6,-2.3),(2.3,4.6),(4.6,6.9)): garland(sag((a,1.07,D0-.02),(b,1.07,D0-.02),.24,16),.07,.034)
# sign
def text(o,mat,s,font,size,c,ext=.012,edge=None,rot=0):
    cu=bpy.data.curves.new('t','FONT'); cu.body=s; cu.font=bpy.data.fonts.load(font); cu.size=size; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.extrude=ext; cu.resolution_u=5; ob=bpy.data.objects.new('t',cu); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.update(); me=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(ob); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-5); add(o,bm,mat,xf=M.Translation(V(c)),smooth=False); return me
SC='/System/Library/Fonts/Supplemental/'
text(neon,'neon','Happy Birthday',SC+'Brush Script.ttf',.60,(0,2.12,PZ+.10),.010); text(neon,'neon','Rhea',SC+'Brush Script.ttf',.92,(0,1.50,PZ+.10),.010)
LIGHTS.append(('area',(0,1.8,PZ+.16),26,(1,.66,.40),(2.2,.8,1)))
# ---------------- poles, festoon lines, fairy lights, bunting
POL=[(-6.75,D0+.25),(-2.3,D0+.25),(2.3,D0+.25),(6.75,D0+.25)]
for x,z in POL: tube(S,'iron',[(x,0,z),(x,3.45,z)],.024,8); lathe(S,'iron',(x,0,z),[(.10,0),(.10,.02),(.03,.035)],12); lathe(S,'iron',(x,3.45,z),[(.03,0),(.034,.02),(0,.045)],10)
ANC=[(-6.8,H-.06,D1-.04),(-3.9,H-.06,D1-.04),(-1.0,H-.06,D1-.04),(1.0,H-.06,D1-.04),(3.9,H-.06,D1-.04),(6.8,H-.06,D1-.04)]
ENDS=[(-6.75,0),(-2.3,1),(-2.3,1),(2.3,1),(2.3,1),(6.75,1)]
nb=0
for i,(a,(ex_,_)) in enumerate(zip(ANC,ENDS)):
    pts=sag(a,(ex_,3.42,D0+.25),.42,40); tube(S,'black',pts,.005,5,caps=False); L=sum((q-p).length for p,q in zip(pts,pts[1:])); n=int(L/.46); 
    for j in range(1,n):
        t=j/n*40; k=min(int(t),39); p=pts[k].lerp(pts[k+1],t-k); cyl(S,'black',p,p-V((0,.055,0)),.013,8,.015); lathe(bulbs,'bulb',p-V((0,.10,0)),[(0,-.035),(.017,-.030),(.029,-.012),(.030,.004),(.021,.028),(.013,.047)],8); nb+=1
        if j%3==1: LIGHTS.append(('point',tuple(p-V((0,.105,0))),7.5,(1,.60,.28),.03))
def star(p,r=.0085):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=1,radius=r) if 0 else bmesh.ops.create_cone(bm,segments=4,radius1=r,radius2=0,depth=r*2.4); add(fairy,bm,'fairy',xf=M.Translation(V(p)),smooth=True)
def fairyline(p,step=.085,j=.012):
    for a,b in zip(p,p[1:]):
        a,b=V(a),V(b); n=max(1,int((b-a).length/step))
        for i in range(n): star(a+(b-a)*(i+.5)/n+V((Q.uniform(-j,j),Q.uniform(-j,j),Q.uniform(-j,j))))
fairyline(sag((W0+.05,1.14,D0-.09),(W1-.05,1.14,D0-.09),0,30),.13); fairyline([(W0-.09,1.14,D0),(W0-.09,1.14,D1)],.13); fairyline([(W1+.09,1.14,D0),(W1+.09,1.14,D1)],.13)
for i in range(13): x=PX0+.12+i*(PX1-PX0-.24)/12; fairyline([(x,PH-.13,PZ-.05),(x+Q.uniform(-.03,.03),1.0+Q.uniform(0,.2),PZ-.05)],.10,.016)
for x in(PX0,PX1): fairyline([(x+.06*math.cos(t*.9),.1+t*.09,PZ+.95+.06*math.sin(t*.9)) for t in range(29)],.08)
def bunting(a,b,s,sz=.17):
    p=sag(a,b,s,24); tube(S,'cream',p,.003,4,caps=False); L=(V(b)-V(a)).length; n=int(L/(sz*1.25))
    for i in range(n):
        t=(i+.5)/n*24; k=min(int(t),23); q=p[k].lerp(p[k+1],t-k); d=(p[k+1]-p[k]).normalized(); bm=bmesh.new(); tw=V((0,0,0)); z=d.cross(V(UP)).normalized()*Q.uniform(-.035,.035); vs=[bm.verts.new(v) for v in(q-d*sz/2,q+d*sz/2,q+V((0,-sz*1.15,0))+z)]; bm.faces.new(vs); bm.faces.new([bm.verts.new(v.co-d.cross(V(UP)).normalized()*.0012) for v in reversed(vs)]); add(F,bm,'flag'+'ABCDE'[i%5],smooth=False)
bunting((-6.75,3.2,D0+.25),(-2.3,3.2,D0+.25),.32); bunting((2.3,3.2,D0+.25),(6.75,3.2,D0+.25),.32); bunting((-6.8,2.7,D1-.05),(-2.2,2.7,D1-.05),.22); bunting((2.75,2.75,D1-.05),(6.8,2.7,D1-.05),.22)
# ---------------- table and chairs
TX,TZ=0,1.0
tb=obj('terrace_table',(TX,0,TZ),**K); k=dict(xf=M.Translation((TX,0,TZ)))
prism(tb,'oak',rrect(-.65,-.275,.65,.275,.03,4),.722,.75,.004,2,grain=X,**k); box(tb,'iron',-.52,.70,-.17,.52,.722,.17,.003,**k)
for s in(-1,1):
    x=s*.42; cyl(tb,'iron',(x,.06,0),(x,.70,0),.024,12,.020,**k); lathe(tb,'iron',(x,0,0),[(0,.075),(.04,.07),(.05,.045),(.05,.03)],14,**k)
    for z in(-1,1): tube(tb,'iron',[(x,.05,0),(x,.045,z*.13),(x,.012,z*.235)],.015,8,rb=.06,**k); cyl(tb,'black',(x,0,z*.232),(x,.014,z*.232),.018,10,**k)
tube(tb,'iron',[(-.42,.36,0),(.42,.36,0)],.012,8,**k)
def cafe(name,z,rot):
    o=obj(name,(TX,0,z),**K); k=dict(xf=M.Translation((TX,0,z))@M.Rotation(rot,4,'Y'))   # sitter faces -Z before rot
    prism(o,'oak',rrect(-.205,-.205,.205,.185,.05,5),.428,.448,.005,2,grain=Z,**k)
    for s in(-1,1):
        tube(o,'iron',[(s*.20,.006,-.20),(s*.172,.424,-.16)],.0105,8,**k); tube(o,'iron',[(s*.20,.006,.245),(s*.178,.42,.170),(s*.186,.62,.222),(s*.180,.835,.262)],.0105,8,rb=.06,**k); tube(o,'iron',[(s*.188,.20,-.18),(s*.19,.20,.21)],.007,6,**k)
        for q in(-.20,.245): cyl(o,'black',(s*.20,0,q),(s*.20,.016,q),.0135,8,**k)
    tube(o,'iron',[(-.172,.42,-.158),(.172,.42,-.158)],.009,6,**k); tube(o,'iron',[(-.178,.42,.168),(.178,.42,.168)],.009,6,**k)
    for y0,y1,zz in((.655,.715,.236),(.755,.825,.256)):
        n=8; pt=[(-.19+.38*i/n,zz+.022*(1-(2*i/n-1)**2)) for i in range(n+1)]; out=[(a,b-.007) for a,b in pt]+[(a,b+.007) for a,b in reversed(pt)]; prism(o,'oak',out,y0,y1,.003,1,grain=X,**k)
cafe('terrace_chair_a',TZ+.52,0); cafe('terrace_chair_b',TZ-.52,math.pi)
# ---------------- food table along -X
fx,fz=-5.55,-1.0; hw,hl=.42,1.5
prism(F,'cloth',rrect(fx-hw,fz-hl,fx+hw,fz+hl,.03,3),.74,.76,.006,2)
def drape():
    bm=bmesh.new(); P=[]; n=150; per=[(hw,-hl),(hw,hl),(-hw,hl),(-hw,-hl)]; L=[2*hl,2*hw,2*hl,2*hw]; T_=sum(L)
    for i in range(n):
        s=i/n*T_; j=0
        while s>L[j]: s-=L[j]; j+=1
        a,b=V((*per[j],)),V((*per[(j+1)%4],)); p=a.lerp(b,s/L[j]); nrm=V(((1,0),(0,1),(-1,0),(0,-1))[j]); P.append((p,nrm,i))
    rows=[]
    for y,am in((.755,0),(.62,.004),(.40,.011),(.10,.018)): rows.append([bm.verts.new((fx+p.x+nr.x*(.004+am*(1.4+math.sin(i*1.25)+.4*math.sin(i*.53))),y,fz+p.y+nr.y*(.004+am*(1.4+math.sin(i*1.25)+.4*math.sin(i*.53))))) for p,nr,i in P])
    for a,b in zip(rows,rows[1:]):
        for i in range(n): bm.faces.new((a[i],a[(i+1)%n],b[(i+1)%n],b[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); add(F,bm,'cloth')
drape(); ty=.76
for i in range(4): a=fz-hl+i*.75; garland(sag((fx+hw+.03,.735,a),(fx+hw+.03,.735,a+.75),.16,10),.058,.028)
def dish(c,r,m='plate',h=.018): lathe(F,m,c,[(0,0),(r*.6,0),(r*.68,.004),(r,h),(r*.985,h+.002),(r*.66,.008),(0,.007)],28)
def card(k_,x,z): X_=M.Translation(V((x,ty,z)))@M.Rotation(math.pi/2,4,'Y')@M.Rotation(-.32,4,'X'); box(F,'paper',-.062,0,-.001,.062,.066,.001,0,xf=X_); bm=bmesh.new(); u=bm.loops.layers.uv.new('t'); a,b,w,h=kit.LAY['tart'][k_]; f=bm.faces.new([bm.verts.new(p) for p in((-.06,.002,.0022),(.06,.002,.0022),(.06,.064,.0022),(-.06,.064,.0022))]); [setattr(l[u],'uv',t) for l,t in zip(f.loops,((a/1024,1-(b+h)/1024),((a+w)/1024,1-(b+h)/1024),((a+w)/1024,1-b/1024),(a/1024,1-b/1024)))]; add(F,bm,'tart',xf=X_)
def samosa(c,a,s=1,tip=0):
    bm=bmesh.new(); r=.042*s; vs=[bm.verts.new((r*math.cos(2.094*i+.3),0,r*math.sin(2.094*i+.3))) for i in range(3)]+[bm.verts.new((0,.058*s,0))]
    for t in((0,1,2),(0,3,1),(1,3,2),(2,3,0)): bm.faces.new([vs[i] for i in t])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=2,use_grid_fill=True); cen=V((0,.018*s,0))
    for v in bm.verts: d=v.co-cen; v.co=cen+d*(1+.30*max(0,(.036*s-d.length)/(.036*s)))
    add(F,bm,'samosa',xf=M.Translation(V(c))@M.Rotation(a,4,'Y')@M.Rotation(tip,4,'X'))
# samosa platter
z0=fz-1.12; dish((fx,ty,z0),.20,'brass')
for ring,(n,r,y) in enumerate(((9,.125,.012),(5,.062,.016),(4,.055,.056))):
    for i in range(n): a=i*6.283/n+ring*.4; samosa((fx+r*math.cos(a),ty+y,z0+r*math.sin(a)),-a+Q.uniform(-.2,.2),1,Q.uniform(-.12,.12))
card('l_samosa',fx+.30,z0)
for i,(m,dz) in enumerate((('chutney',.0),('tamarind',.13))): c=(fx+.13,ty,z0+.27+dz); lathe(F,'ceramic',c,[(0,0),(.028,0),(.045,.03),(.048,.034),(.043,.033),(.036,.022)],18); lathe(F,m,c,[(.040,.026),(0,.027)],18)
# paneer tikka
z0=fz-.42; box(F,'ceramicdark',fx-.17,ty,z0-.18,fx+.15,ty+.014,z0+.18,.005); 
for i in range(3): prism(F,'banana',[(fx-.15+q*.28,z0-.10+i*.10+(.035 if j else -.035)*math.sin(q*math.pi)) for j,qs in((0,[t/8 for t in range(9)]),(1,[1-t/8 for t in range(1,8)])) for q in qs],ty+.014,ty+.016,0)
for i in range(7):
    zz=z0-.145+i*.048; y=ty+.034; tube(F,'teak',[(fx-.19,y,zz),(fx+.19,y,zz+.006)],.0022,5)
    for j in range(7):
        x=fx-.125+j*.041; m=('paneer','pepper','paneer','tomato','paneer','pepper','paneer')[j]; sz=.0165 if m=='paneer' else .015; w=.016 if m=='paneer' else .005; X_=M.Translation(V((x,y,zz)))@M.Rotation(Q.uniform(-.25,.25),4,'X'); box(F,m,-w,-sz,-sz,w,sz,sz,.004,2,xf=X_)
        if m=='paneer': box(F,'char',-w*.7,sz-.0008,-sz*.6,w*.5,sz+.0006,sz*.2,.0004,xf=X_)
card('l_paneer',fx+.30,z0)
# cake on a stand
z0=fz+.28; cx_=fx-.02; lathe(F,'ceramic',(cx_,ty,z0),[(0,0),(.09,0),(.085,.012),(.022,.03),(.02,.085),(.06,.10),(.205,.108),(.21,.118),(0,.118)],32); cy=ty+.118
def tier(r,h,y,m): lathe(F,m,(cx_,y,z0),[(r,0),(r+.001,.004),(r,h-.016),(r-.005,h-.004),(r-.016,h),(0,h)],40)
tier(.165,.105,cy,'cream'); tier(.105,.09,cy+.105,'cakepink'); 
for r,y,n in((.168,cy+.008,30),(.108,cy+.113,20),(.150,cy+.107,26)):
    for i in range(n): a=i*6.283/n; bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=1,radius=.0115); add(F,bm,'cream' if r<.12 else 'cakepink',xf=M.Translation(V((cx_+r*math.cos(a),y,z0+r*math.sin(a)))))
for i in range(9): a=i*6.283/9+.2; flower(F,(cx_+.137*math.cos(a)*1.02,cy+.112,z0+.137*math.sin(a)*1.02),.016,'marigold' if i%2 else 'marigoldy',i+900)
for i in range(8): a=i*6.283/8; c=V((cx_+.072*math.cos(a),cy+.195,z0+.072*math.sin(a))); cyl(F,('giftC','giftB','giftA','white')[i%4],c-V((0,.004,0)),c+V((0,.055,0)),.0035,8); lathe(flame,'flame',tuple(c+V((0,.058,0))),[(0,0),(.0045,.006),(.0038,.013),(0,.026)],8)
LIGHTS.append(('point',(cx_,cy+.30,z0),5,(1,.58,.25),.05))
LIGHTS.append(('point',(-4.9,2.45,-1.6),15,(1,.62,.32),.06)); LIGHTS.append(('point',(-4.9,2.45,.1),12,(1,.62,.32),.06))
# laddoos
z0=fz+.68; dish((fx-.12,ty,z0),.13,'brass')
for n,r,y in((8,.085,.034),(4,.040,.040),(4,.045,.082),(1,0,.122)):
    for i in range(n): a=i*6.283/n+y*9; bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=2,radius=.025); add(F,bm,'laddoo',xf=M.Translation(V((fx-.12+r*math.cos(a),ty+y,z0+r*math.sin(a)))))
# juice
def glass(c,m,fill=.085,straw=True):
    lathe(F,m,c,[(0,.006),(.0255,.006),(.0305,fill),(0,fill)],14); lathe(GL,'glass',c,[(0,0),(.028,0),(.034,.115)],14)
    if straw: tube(F,Q.choice(['cakepink','white','giftC']),[(c[0]-.012,c[1]+.01,c[2]),(c[0]+.022,c[1]+.150,c[2]+.01)],.003,6)
for i in range(4):
    for j in range(3): glass((fx-.27+j*.092,ty,fz+.96+i*.095),'mango' if i<2 else 'rose')
for z_,m in((fz+1.36,'rose'),(fz+.90,'mango')): c=(fx+.16,ty,z_); lathe(F,m,c,[(0,.008),(.050,.008),(.054,.15),(0,.15)],20); lathe(GL,'glass',c,[(0,0),(.055,0),(.060,.10),(.052,.19),(.056,.215)],20); tube(GL,'glass',[(c[0]+.055,.76+.18,z_),(c[0]+.105,.76+.17,z_),(c[0]+.10,.76+.07,z_),(c[0]+.06,.76+.05,z_)],.006,8,rb=.03)
card('l_mango',fx+.30,fz+.95); card('l_rose',fx+.30,fz+1.24)
for i in range(10): lathe(F,'plate',(fx-.24,ty+i*.006,fz-.02),[(0,0),(.055,0),(.095,.012),(.094,.014),(.055,.004),(0,.004)],24)
# ---------------- sound
for x,z,a in((5.95,-4.35,-.62),(6.1,.55,-1.9)):
    X_=M.Translation(V((x,0,z)))@M.Rotation(a,4,'Y'); 
    for i in range(3): t=i*2.094+.5; tube(F,'iron',[(0,.62,0),(.34*math.cos(t),.02,.34*math.sin(t))],.011,6,xf=X_)
    cyl(F,'iron',(0,.45,0),(0,1.22,0),.018,10,xf=X_); prism(F,'spk',[(-.18,.17),(.18,.17),(.15,-.16),(-.15,-.16)],1.2,1.80,.012,2,xf=X_); box(F,'cone',-.155,1.225,.170,.155,1.775,.176,.004,xf=X_)
    for y,r in((1.40,.125),(1.665,.055)): tube(F,'black',[(r*math.cos(t*.3927),y+r*math.sin(t*.3927),.178) for t in range(16)],.007,5,closed=True,xf=X_); RR=X_@M.Translation(V((0,y,.176)))@M.Rotation(math.pi/2,4,'X'); lathe(F,'spk',(0,0,0),[(r*.95,.002),(r*.5,-.004),(r*.38,.006),(0,.012)],20,xf=RR)
# ---------------- lounge: rug, cushions, low table, lanterns
def rug(cx,cz,w,a=0):
    bm=bmesh.new(); u=bm.loops.layers.uv.new('t'); h=w*680/1024; f=bm.faces.new([bm.verts.new(p) for p in((-w/2,.0105,h/2),(w/2,.0105,h/2),(w/2,.0105,-h/2),(-w/2,.0105,-h/2))]); [setattr(l[u],'uv',t) for l,t in zip(f.loops,((.001,1-679/1024),(.999,1-679/1024),(.999,.999),(.001,.999)))]; X_=M.Translation(V((cx,0,cz)))@M.Rotation(a,4,'Y'); add(F,bm,'tart',xf=X_); box(F,'cushA',-w/2,.0,-h/2,w/2,.0098,h/2,.002,xf=X_)
    for s in(-1,1):
        for i in range(44): z=-h/2+(i+.5)*h/44; box(F,'cream',s*w/2 if s>0 else -w/2-.05,.001,z-.004,w/2+.05 if s>0 else -w/2,.005,z+.004,0,xf=X_)
def cushion(c,w,h,m,a=0,tilt=0,d=None):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=2); bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=7,use_grid_fill=True); d=d or w
    for v in bm.verts:
        x,y,z=v.co; k_=(1-abs(x)**3.2)**.5*(1-abs(z)**3.2)**.5; pin=1-.07*(1-abs(abs(x)-abs(z)))*(max(abs(x),abs(z))**6); v.co=V((x*w/2*pin,y*(h/2*(.16+.84*k_)),z*d/2*pin))
    add(F,bm,m,xf=M.Translation(V(c))@M.Rotation(a,4,'Y')@M.Rotation(tilt,4,'X')@M.Translation(V((0,h/2,0))))
rug(-4.35,3.75,2.6); rug(4.75,3.95,2.3,.12)
for c,w,h,m,a in(((-5.35,.012,3.2),.56,.17,'cushA',.1),((-5.3,.012,4.2),.58,.17,'cushC',-.2),((-4.5,.012,4.52),.56,.16,'cushB',.3),((-3.55,.012,4.35),.56,.17,'cushD',-.25),((4.1,.012,4.65),.58,.17,'cushB',.15),((5.05,.012,4.75),.56,.17,'cushA',-.15),((5.65,.012,3.9),.58,.17,'cushC',.35),((-5.36,.182,3.2),.42,.13,'cushB',.5),((5.66,.182,3.9),.42,.13,'cushD',.1)): cushion(c,w,h,m,a)
lt=(-4.35,0,3.6); lathe(F,'teak',lt,[(0,.27),(.36,.27),(.375,.285),(.375,.297),(.365,.305),(0,.305)],36)
for i in range(3): a=i*2.094; tube(F,'teak',[(lt[0]+.24*math.cos(a),.275,lt[2]+.24*math.sin(a)),(lt[0]+.30*math.cos(a),.0,lt[2]+.30*math.sin(a))],.016,8)
glass((lt[0]+.12,.305,lt[2]+.10),'rose'); glass((lt[0]-.16,.305,lt[2]+.05),'mango'); dish((lt[0]+.02,.305,lt[2]-.13),.09); [samosa((lt[0]+.02+.035*math.cos(i*2.1),.314,lt[2]-.13+.035*math.sin(i*2.1)),i,.95) for i in range(3)]
def lantern(c,s=1,p=6):
    x,y,z=c; a=.075*s; h=.24*s; box(F,'iron',x-a,y,z-a,x+a,y+.015*s,z+a,.003); box(F,'iron',x-a,y+h,z-a,x+a,y+h+.012*s,z+a,.003); lathe(F,'iron',(x,y+h+.01*s,z),[(a*1.05,0),(a*.35,.06*s),(a*.2,.075*s),(0,.078*s)],4)
    for i in(-1,1):
        for j in(-1,1): box(F,'iron',x+i*a-.004,y,z+j*a-.004,x+i*a+.004,y+h,z+j*a+.004,0)
    tube(F,'iron',[(x-.025*s,y+h+.075*s,z),(x-.02*s,y+h+.12*s,z),(x+.02*s,y+h+.12*s,z),(x+.025*s,y+h+.075*s,z)],.003*s,5,rb=.02); lathe(F,'cream',(x,y+.015*s,z),[(.026*s,0),(.026*s,.085*s),(0,.083*s)],14); lathe(flame,'flame',(x,y+.10*s,z),[(0,0),(.007*s,.009*s),(.006*s,.02*s),(0,.042*s)],8); LIGHTS.append(('point',(x,y+.125*s,z),p,(1,.55,.22),.02))
lantern((-3.05,0,3.3),1.35,5); lantern((-3.05-.28,0,3.0),1,3); lantern((3.35,0,4.35),1.35,5); lantern((3.0,0,5.4),1,3); lantern((1.0,0,5.6),1.2,3.5); lantern((-2.55,0,-4.15),1.35,5); lantern((2.55,0,-4.2),1.35,5); lantern((-6.6,.375,-5.99),.0001 or 1,3) if 0 else None
# marigold rangoli with four diyas beside the welcome board
RX,RZ=-1.25,4.85
for rad,n,m in((.05,6,'marigoldy'),(.12,12,'marigold'),(.19,18,'cream'),(.26,24,'marigold'),(.33,30,'giftA'),(.40,38,'marigoldy'),(.47,44,'marigold')):
    for i in range(n): a=i*6.283/n+rad*3; q=rad*(1+.07*math.cos(a*8)); lathe(F,m,(RX+q*math.cos(a),0,RZ+q*math.sin(a)),[(.024,0),(.021,.007),(0,.011)],7)
for i in range(4):
    a=i*1.5708+.785; c=(RX+.60*math.cos(a),0,RZ+.60*math.sin(a)); lathe(F,'terracotta',c,[(0,0),(.022,0),(.042,.018),(.044,.022),(.038,.021),(.02,.010),(0,.009)],16); lathe(flame,'flame',(c[0],.022,c[2]),[(0,0),(.006,.008),(.005,.018),(0,.034)],8); LIGHTS.append(('point',(c[0],.07,c[2]),1.6,(1,.52,.2),.015))
# gifts by the pergola
def gift(c,w,h,d,m,r,a):
    X_=M.Translation(V(c))@M.Rotation(a,4,'Y'); box(F,m,-w/2,0,-d/2,w/2,h,d/2,.003,xf=X_); box(F,r,-w/2-.001,-.0,-.014,w/2+.001,h+.0015,.014,.0005,xf=X_); box(F,r,-.014,0,-d/2-.001,.014,h+.0018,d/2+.001,.0005,xf=X_)
    for s in(-1,1): tube(F,r,[(0,h+.003,0),(s*.05,h+.05,.01),(s*.075,h+.02,0),(0,h+.004,0)],.006,5,rb=.03,xf=X_)
gift((-1.55,0,-4.75),.42,.28,.34,'giftA','giftB',.2); gift((-1.52,.28,-4.74),.27,.18,.24,'giftC','cream',.5); gift((-1.08,0,-4.62),.26,.20,.26,'giftB','giftA',-.3); gift((1.45,0,-4.8),.36,.36,.32,'giftC','giftB',-.2); gift((1.0,0,-4.66),.24,.15,.30,'cakepink','giftA',.35)
# ---------------- plants
def leafmesh(o,base,d,up,L,W,side=0,curl=.35):
    bm=bmesh.new(); uvl=bm.loops.layers.uv.new('t'); d=V(d).normalized(); s=d.cross(V(up)).normalized(); nrm=s.cross(d).normalized(); prof=[0,.72,.97,.62,0]; n=len(prof)-1; rows=[]
    for i,w in enumerate(prof): t=i/n; c=V(base)+d*L*t+nrm*(-curl*L*t*t); rows.append([(c+s*W*w*q/2+nrm*abs(q)*W*w*.10,(q*w*.5+.5,t)) for q in(-1,0,1)])
    vv=[[bm.verts.new(p) for p,_ in r] for r in rows]
    for i in range(n):
        for q in(0,1):
            f=bm.faces.new((vv[i][q],vv[i][q+1],vv[i+1][q+1],vv[i+1][q])); uv=(rows[i][q][1],rows[i][q+1][1],rows[i+1][q+1][1],rows[i+1][q][1])
            for l,u in zip(f.loops,uv): l[uvl].uv=((u[0]*.46+.02+.5*side),u[1]*.96+.02)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-5); add(o,bm,'leaf')
def bush(c,r,h,n,seed,H,leafL=.17,side=0,m='ceramic',fairy_=True,wide=.42):
    q=random.Random(seed); lathe(F,m,c,[(0,0),(r*.74,0),(r*.78,.006),(r*.98,h*.96),(r,h),(r*.93,h),(r*.9,h*.88)],24); lathe(F,'soil',c,[(r*.91,h*.88),(0,h*.90)],16); base=V((c[0],c[1]+h*.88,c[2])); ns=max(4,n//9)
    for i in range(ns):
        a=i*2.4+q.uniform(-.2,.2); lean=q.uniform(.08,wide); top=base+V((math.cos(a)*lean*H*.8,H*q.uniform(.62,1),math.sin(a)*lean*H*.8)); st=base+V((math.cos(a),0,math.sin(a)))*r*.4; mid=(st+top)/2+V((0,H*.08,0)); tube(PL,'stem',[st,mid,top],.0032+.002*H,5,rb=.2,caps=False)
        for j in range(n//ns):
            t=.32+.68*(j+.7)/(n//ns); p=st*(1-t)**2+mid*2*t*(1-t)+top*t*t; b=a+j*2.4+q.uniform(-.4,.4); d=V((math.cos(b),q.uniform(.15,.75),math.sin(b))); l=leafL*q.uniform(.7,1.15); leafmesh(PL,p,d,UP,l,l*(.62 if side==0 else .42),side,q.uniform(.25,.6))
            if fairy_ and q.random()<.42: star(p+V((q.uniform(-.05,.05),q.uniform(-.02,.05),q.uniform(-.05,.05))))
for a in(((-6.6,0,-5.55),.22,.46,130,1,1.45,.27,0,'ceramicdark'),((-3.3,0,-5.55),.19,.40,110,2,1.15,.24,0,'terracotta'),((3.35,0,-5.55),.19,.40,110,3,1.2,.24,0,'terracotta'),((6.6,0,-5.55),.22,.46,130,4,1.5,.27,0,'ceramicdark'),((-6.62,0,1.7),.19,.40,100,5,1.1,.24,0,'ceramic'),((-6.6,0,5.55),.22,.46,120,6,1.5,.27,0,'terracotta'),((6.6,0,2.0),.19,.40,100,7,1.1,.24,0,'ceramic'),((6.6,0,5.55),.22,.46,120,8,1.5,.27,0,'ceramicdark'),((3.05,0,5.55-.0),.0001,.0001,0,9,.1)): 
    if a[3]: bush(*a)
for i,x in enumerate((-5.9,-5.0,-4.2,4.2,5.0,5.9)): bush((x,.375,D0-.09),.085,.13,54,20+i,.27,.075,i%2,'terracotta' if i%2 else 'ceramic',False,.6)
finish()
# ---------------- bake lights are stored on the scene
bpy.context.scene['lights']=json.dumps(LIGHTS)
import pack as P_
P_.FAC.update(terrace_props=1.0)
A_=[o for o in bpy.data.objects if o.get('lm')=='T']; P_.unwrap(A_,.00075,72)
tri=0
for o in bpy.data.objects: t=sum(len(p.vertices)-2 for p in o.data.polygons); tri+=t; print('OBJ',o.name,t,[m.name for m in o.data.materials])
print('TOTAL',tri,'bulbs',nb,'flowers',nf,'lights',len(LIGHTS)); bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/terrace.blend')
