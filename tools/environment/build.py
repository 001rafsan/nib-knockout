import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,math,random
bpy.ops.wm.read_factory_settings(use_empty=True)
from kit import *
UP=(0,1,0)
# ============================ CLASSROOM SHELL (atlas A)
A=dict(lm='A',zone='classroom')
fl=obj('floor_classroom',**A); S=obj('class_shell',**A); D=obj('class_decal',**A)
wall(fl,'terrazzo','y',0,1,-4.5,4.5,-5,5)
LED_C=[(-1.35,-3.4,4.3),(1.35,-3.4,4.3)]; LW=.045
wall(S,'ceiling','y',3.3,-1,-4.5,4.5,-5,5,[(x-LW,x+LW,a,b) for x,a,b in LED_C],reveal=-.03 if 0 else .03,rmat='paint')
Lc=obj('led_classroom',zone='classroom')
for x,a,b in LED_C:
    quad(Lc,'led',(x,3.32,(a+b)/2),(1,0,0),(0,0,1),2*LW,b-a)
    for s in(-1,1): box(S,'white',x+s*LW,3.292,a-.012,x+s*(LW+.012),3.302,b+.012,0)
    for z in(a-.006,b+.006): box(S,'white',x-LW,3.292,z-.006,x+LW,3.302,z+.006,0)
wall(S,'paint','z',-5,1,-4.5,4.5,0,3.3)
wall(S,'paint','z',5,-1,-4.5,4.5,0,3.3)
# window wall: two groups split by a pier
WIN=[(-4.55,-.62),(-.18,4.55)]; SILL,HEAD=.85,3.05
wall(S,'paint','x',-4.5,1,-5,5,0,3.3,[(a,b,SILL,HEAD) for a,b in WIN],reveal=.24)
G=obj('glass_classroom',zone='classroom')
for a,b in WIN:
    n=4; w=(b-a)/n if b-a>4.2 else (b-a)/3; k=round((b-a)/w); window(S,'x',-4.66,a,b,SILL,HEAD,[a+w*i for i in range(1,k)],[2.42],fr=.05,dep=.07,glass=G)
    box(S,'oak',-4.74,SILL-.03,a-.03 if a>-4.5 else a,-4.36,SILL+.002,b+.0,.004,2,grain=Z)      # sill board
    box(S,'white',-4.61,2.95,a+.01,-4.52,HEAD-.002,b-.01,.004)                                   # blind cassette
    for i in range(k): box(S,'linen',-4.575,2.80+[0,.03,-.05,.02][i],a+w*i+.03,-4.572,2.952,a+w*(i+1)-.03,0); cyl(S,'white',(-4.5735,2.795+[0,.03,-.05,.02][i],a+w*i+.03),(-4.5735,2.795+[0,.03,-.05,.02][i],a+w*(i+1)-.03),.008,8)
# corridor side wall with door and glazing
DOOR=(-4.2,-3.2,0,2.3); GLZ=(-2.6,4.4,.12,2.6)
wall(S,'paint','x',4.5,-1,-5,5,0,3.3,[DOOR,GLZ],reveal=.1)
# skirting
sk='skirting'
for a,b in((-5,-4.27),(-3.13,5)): box(S,sk,4.488,0,a,4.5,.09,b,.002)
box(S,sk,-4.5,0,-5,-4.488,.09,5,.002); box(S,sk,-4.5,0,-5,4.5,.09,-4.988,.002); box(S,sk,2.0,0,4.988,4.5,.09,5,.002)
box(S,'steel',4.5,-.001,-4.2,4.7,.004,-3.2,.001)
# board wall: oak veneer panelling with shadow gaps
PX=[-3.24+i*1.08 for i in range(7)]
for a,b in zip(PX,PX[1:]):
    box(S,'oak',a+.004,.10,-4.998,b-.004,2.92,-4.965,.0025,grain=Y)
box(S,'black',-3.24,.09,-4.9995,3.24,2.93,-4.985,0)
for i in range(12):                                                                       # slatted ends
    for s in(-1,1): x=s*(3.30+i*.032); box(S,'oak',x-.011,.10,-4.998,x+.011,2.92,-4.958,.002,grain=Y)
decal=lambda o,key,c,r,h,m='decal': quad(o,m,c,r,UP,h*LAY['decal'][key][2]/LAY['decal'][key][3],h,LAY['decal'][key],'decal',1)
decal(D,'motto',(0,2.70,-4.9635),(1,0,0),.27)
# ceiling kit: cassette AC, smoke detectors, speakers, sprinklers
def cassette(o,x,z):
    box(o,'acwhite',x-.475,3.272,z-.475,x+.475,3.30,z+.475,.012,3)
    for i in range(9): box(o,'midgrey',x-.24,3.268,z-.22+i*.055,x+.24,3.2725,z-.205+i*.055,0)
    for s in(-1,1):
        box(o,'graphite',x-.27,3.2705,z+s*.36-.035,x+.27,3.2725,z+s*.36+.035,0); box(o,'graphite',x+s*.36-.035,3.2705,z-.27,x+s*.36+.035,3.2725,z+.27,0)
        box(o,'acwhite',x-.27,3.266,z+s*.36-.012,x+.27,3.272,z+s*.36+.03*s+.012,.002); box(o,'acwhite',x+s*.36-.012,3.266,z-.27,x+s*.36+.03*s+.012,3.272,z+.27,.002)
def detector(o,x,y,z): lathe(o,'acwhite',(x,y,z),[(0,-.042),(.022,-.042),(.026,-.03),(.048,-.024),(.05,0)],20)
def speaker(o,x,y,z): lathe(o,'acwhite',(x,y,z),[(0,-.006),(.085,-.006),(.1,-.008),(.105,0)],24); lathe(o,'warmgrey',(x,y,z),[(0,-.0085),(.08,-.0085),(.08,-.004),(0,-.004)],24)
def sprink(o,x,y,z): lathe(o,'chrome',(x,y,z),[(0,-.035),(.014,-.034),(.005,-.03),(.006,-.008),(.028,-.006),(.03,0)],12)
for z in(-1.0,2.6): cassette(S,0,z)
for x,z in((-3.0,-2.6),(3.0,2.4)): detector(S,x,3.3,z)
for x,z in((-3.3,.6),(3.3,.6),(-3.3,-3.6),(3.3,-3.6)): speaker(S,x,3.3,z)
for x in(-2.4,2.4):
    for z in(-1.8,1.8,4.2): sprink(S,x,3.3,z)
# ============================ CLASS FURNITURE (atlas B)
B=dict(lm='B',zone='classroom')
def make_desk(c,r):
    x0,z0=(-2.7,0,2.7)[c],(-1.8,-.1,1.6,3.3)[r]; n=f'desk_c{c}_r{r}'; o=obj(n,(x0,0,z0),lm=n,**{'zone':'classroom'})
    T=M.Translation((x0,0,z0)); k=dict(xf=T)
    prism(o,'oak',rrect(-.65,-.275,.65,.275,.035,4),.7265,.75,.0035,2,grain=X,**k)
    prism(o,'woodedge',rrect(-.6505,-.2755,.6505,.2755,.035,4),.7285,.7455,0,**k)
    for s in(-1,1):
        x=s*.565
        box(o,'graphite',x-.02,.014,-.25,x+.02,.044,.25,.008,2,**k); box(o,'graphite',x-.016,.04,-.10,x+.016,.712,-.04,.007,2,**k); box(o,'graphite',x-.016,.698,-.235,x+.016,.727,.235,.005,**k)
        for z in(-.225,.225): cyl(o,'black',(x,0,z),(x,.016,z),.017,10,**k)
        tube(o,'graphite',[(x+s*.014,.60,-.07),(x+s*.055,.59,-.07),(x+s*.062,.62,-.07)],.004,6,rb=.015,**k)
    box(o,'graphite',-.55,.655,-.085,.55,.695,-.055,.005,**k)
    box(o,'graphite',-.53,.632,-.245,.53,.636,-.02,0,**k); box(o,'graphite',-.53,.636,-.248,.53,.665,-.244,0,**k); 
    for x in(-.53,.53): box(o,'graphite',x-.002,.632,-.245,x+.002,.726,-.02,0,**k)
def shell_surface(u,v):
    """u -1..1 across, v 0..1 from the front lip of the seat to the top of the back (chair local: sitter faces -Z)"""
    P=[(-.215,.428),(-.20,.444),(-.12,.447),(0,.440),(.10,.442),(.165,.462),(.205,.53),(.222,.62),(.236,.72),(.250,.80),(.256,.835)]
    t=v*(len(P)-1); i=min(int(t),len(P)-2); f=t-i; g=lambda j:P[max(0,min(len(P)-1,j))]
    cr=lambda a,b,c,d:.5*(2*b+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3)
    z=cr(*[g(i+j)[0] for j in(-1,0,1,2)]); y=cr(*[g(i+j)[1] for j in(-1,0,1,2)])
    w=.215-.007*math.exp(-((v-.56)/.13)**2)
    if v>.80: w*=(1-(.985*(v-.80)/.20)**3.0)**(1/3.0)
    if v<.10: w*=(1-(.93*(.10-v)/.10)**3.2)**(1/3.2)
    b=min(1,max(0,(v-.42)/.2)); c=(abs(u)*w/.215)**2.4
    return V((u*w, y+(1-b)*c*.018, z-b*c*.045))
def make_chair(c,r,s):
    x0,z0=(-2.7,0,2.7)[c]+(-.32 if s=='a' else .32),(-1.8,-.1,1.6,3.3)[r]+.52; n=f'chair_c{c}_r{r}_{s}'; o=obj(n,(x0,0,z0),lm=n,zone='classroom'); T=M.Translation((x0,0,z0))
    chair_geo(o,T)
def chair_geo(o,T,col='chair',pad='chairpad'):
    nu,nv=12,26; k=dict(xf=T); VV=[.0,.012,.035,.07,.11,.16,.215,.27,.325,.375,.42,.46,.50,.54,.58,.63,.68,.73,.78,.82,.86,.895,.925,.95,.97,.987,1.0]
    def sheet(u0,u1,v0,v1,nu,nv,t0,t1,mat):
        g=[[shell_surface(u0+(u1-u0)*i/nu,VV[j] if nv==26 else v0+(v1-v0)*j/nv) for i in range(nu+1)] for j in range(nv+1)]; bm=bmesh.new()
        N=[[None]*(nu+1) for _ in range(nv+1)]
        for j in range(nv+1):
            for i in range(nu+1):
                a=g[j][min(i+1,nu)]-g[j][max(i-1,0)]; b=g[min(j+1,nv)][i]-g[max(j-1,0)][i]; N[j][i]=b.cross(a).normalized()
        top=[[bm.verts.new(g[j][i]+N[j][i]*t1) for i in range(nu+1)] for j in range(nv+1)]; bot=[[bm.verts.new(g[j][i]+N[j][i]*t0) for i in range(nu+1)] for j in range(nv+1)]
        for j in range(nv):
            for i in range(nu): bm.faces.new((top[j][i],top[j][i+1],top[j+1][i+1],top[j+1][i])); bm.faces.new((bot[j][i],bot[j+1][i],bot[j+1][i+1],bot[j][i+1]))
        rim=[(0,i) for i in range(nu)]+[(j,nu) for j in range(nv)]+[(nv,i) for i in range(nu,0,-1)]+[(j,0) for j in range(nv,0,-1)]
        for a,b in zip(rim,rim[1:]+rim[:1]): bm.faces.new((top[a[0]][a[1]],bot[a[0]][a[1]],bot[b[0]][b[1]],top[b[0]][b[1]]))
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); add(o,bm,mat,**k)
    sheet(-1,1,0,1,nu,nv,-.0045,.0045,col); sheet(-.80,.80,.035,.43,8,8,.002,.0125,pad)
    for s in(-1,1): tube(o,'graphite',[(s*.205,.006,-.205),(s*.165,.425,-.135),(s*.16,.428,.085),(s*.205,.006,.235)],.0105,8,rb=.05,**k); 
    for s in(-1,1):
        for z in(-.205,.235): cyl(o,'black',(s*.205,0,z),(s*.2045,.022,z-.003*(1 if z>0 else -1)),.0135,8,**k)
    for z in(-.115,.075): tube(o,'graphite',[(-.163,.428,z),(.163,.428,z)],.008,6,**k)
for c in range(3):
    for r in range(4):
        make_desk(c,r)
        for s in'ab': make_chair(c,r,s)
F=obj('class_furn',**B); P=obj('class_props',**B); BD=obj('class_wallart',**B)
# interactive board, soundbar, camera, side writing boards
bw,bh=2.2,1.2375; by=1.62
box(F,'black',-bw/2-.022,by-bh/2-.035,-4.965,bw/2+.022,by+bh/2+.022,-4.885,.008,3)
scr=obj('board_screen',(0,by,-4.884),zone='classroom'); quad(scr,'screen',(0,by,-4.884),(1,0,0),UP,bw,bh)
box(F,'graphite',-.55,by-bh/2-.125,-4.965,.55,by-bh/2-.052,-4.875,.012,3); box(F,'black',-.53,by-bh/2-.12,-4.876,.53,by-bh/2-.057,-4.873,0)
box(F,'black',-.10,by+bh/2+.028,-4.965,.10,by+bh/2+.075,-4.89,.014,3); cyl(F,'screenglass',(0,by+bh/2+.052,-4.892),(0,by+bh/2+.052,-4.884),.017,20); cyl(F,'chrome',(0,by+bh/2+.052,-4.892),(0,by+bh/2+.052,-4.888),.02,20)
for s in(-1,1):
    x=s*1.87; box(F,'steel',x-.65,by-bh/2-.03,-4.965,x+.65,by+bh/2+.02,-4.945,.003); box(F,'acwhite',x-.638,by-bh/2-.018,-4.95,x+.638,by+bh/2+.008,-4.9425,.001); box(F,'steel',x-.6,by-bh/2-.045,-4.965,x+.6,by-bh/2-.028,-4.88,.003)
    for i,m in enumerate(['red','bottleblue','black']): cyl(P,m,(x-.4+i*.16,by-bh/2-.0195,-4.905),(x-.28+i*.16,by-bh/2-.0195,-4.905),.0075,10)
    box(P,'navy',x+.2,by-bh/2-.028,-4.925,x+.33,by-bh/2+.005,-4.885,.006,2)
# clock and timetable by the board
def clock(o,c,r,rad):
    r=V(r); n=r.cross(V(UP)); c=V(c); seg=40; bm=bmesh.new(); L=bm.loops.layers.uv.new('t'); x,y,w,h=LAY['art2']['clock']; vs=[]; 
    for i in range(seg): a=2*math.pi*i/seg; vs.append((bm.verts.new(c+n*.022+(r*math.cos(a)+V(UP)*math.sin(a))*rad*.97),a))
    f=bm.faces.new([v for v,_ in vs]); 
    for l,(v,a) in zip(f.loops,vs): l[L].uv=((x+w/2+math.cos(a)*w*.485)/2048,1-(y+h/2-math.sin(a)*h*.485)/2048)
    add(o,bm,'art2'); tube(o,'graphite',[c+n*.015+(r*math.cos(2*math.pi*i/40)+V(UP)*math.sin(2*math.pi*i/40))*rad for i in range(40)],.012,8,closed=True); cyl(o,'graphite',c,c+n*.02,rad*.98,40)
clock(BD,(3.98,2.55,-5),(1,0,0),.17); framed(BD,'art2','timetable',(3.98,1.62,-5),(1,0,0),.50); 
framed(BD,'art1','tall',(-3.98,1.75,-5),(1,0,0),.42)
# switches
box(F,'acwhite',4.488,1.18,-3.02,4.5,1.27,-2.86,.004); 
for i in range(3): box(F,'offwhite',4.485,1.195,-3.005+i*.046,4.49,1.255,-2.968+i*.046,.002)
# teacher desk
tx,tz=2.62,-2.52; TR=roty(math.radians(-4),(tx,0,tz)); k=dict(xf=TR)
prism(F,'oak',rrect(tx-.68,tz-.29,tx+.68,tz+.29,.02,3),.735,.76,.003,2,grain=X,**k)
for s in(-1,1): box(F,'graphite',tx+s*.655-.012,0,tz-.27,tx+s*.655+.012,.735,tz+.27,.004,**k)
box(F,'oak',tx-.643,.30,tz+.225,tx+.643,.72,tz+.243,.002,grain=X,**k); box(F,'white',tx+.23,.12,tz-.25,tx+.643,.735,tz+.22,.003,**k)
for i in range(3): box(F,'offwhite',tx+.235,.13+i*.2,tz-.268,tx+.638,.322+i*.2,tz-.25,.003,**k); box(F,'graphite',tx+.38,.30+i*.2,tz-.274,tx+.5,.31+i*.2,tz-.266,.002,**k)
decal(D,'crest',TR@V((tx-.1,.52,tz+.245)),(math.cos(math.radians(4)),0,math.sin(math.radians(4))),.24)
chair_geo(F,M.Translation((tx-.12,0,tz-.13))@M.Rotation(math.pi+.12,4,'Y'),'graphite','baggrey')
def laptop(o,c,a):
    R=M.Translation(V(c))@M.Rotation(a,4,'Y'); k=dict(xf=R); prism(o,'steel',rrect(-.158,-.11,.158,.11,.01,3),.002,.013,.002,**k)
    q=lambda key,w,h,m:(lambda bm:add(o,bm,'art2',xf=m))(qbm(key,w,h)); q('keys',.27,.10,R@M.Translation((0,.0142,-.025))@M.Rotation(-math.pi/2,4,'X')); box(o,'midgrey',-.05,.0132,.045,.05,.0138,.10,0,**k)
    H=R@M.Translation((0,.012,-.108))@M.Rotation(math.radians(-18),4,'X'); prism(o,'steel',rrect(-.158,0,.158,.215,.01,3),-.006,0,.002,axis='z',xf=H); prism(o,'black',rrect(-.155,.003,.155,.212,.008,3),0,.0006,0,axis='z',xf=H); q('laptop',.298,.19,H@M.Translation((0,.109,.0018)))
def qbm(key,w,h,at='art2'):
    bm=bmesh.new(); L=bm.loops.layers.uv.new('t'); x,y,ww,hh=LAY[at][key]; vs=[bm.verts.new((sx*w/2,sy*h/2,0)) for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))]; f=bm.faces.new(vs); W=2048
    for l,(a,b) in zip(f.loops,((0,1),(1,1),(1,0),(0,0))): l[L].uv=((x+1+a*(ww-2))/W,1-(y+1+b*(hh-2))/W)
    return bm
laptop(P,TR@V((tx-.1,.76,tz-.03)),math.pi-.10)
def flat(o,at,key,w,h,c,a): add(o,qbm(key,w,h,at),at,xf=M.Translation(V(c))@M.Rotation(a,4,'Y')@M.Rotation(-math.pi/2,4,'X'))
def notebook(o,c,a,i,t=.012,w=.165,h=.236):
    R=M.Translation(V(c))@M.Rotation(a,4,'Y'); box(o,'paper',-w/2+.003,.0015,-h/2+.003,w/2-.002,t-.0012,h/2-.003,0,xf=R); cv=['bottleblue','red','green','mustard'][i]
    for y in(0,t-.0014): box(o,cv,-w/2,y,-h/2,w/2,y+.0014,h/2,0,xf=R)
    box(o,cv,-w/2-.001,0,-h/2,-w/2+.002,t,h/2,0,xf=R); flat(o,'art2',f'book{i}',w-.0005,h-.0005,V(c)+V((0,t+.0012,0)),a); return t+.0014
def opened(o,c,a):
    R=M.Translation(V(c))@M.Rotation(a,4,'Y')
    for s in(-1,1): box(o,'paper',s*.003,0,-.118,s*.165,.007,.118,.002,xf=R); 
    flat(o,'art2','page',.156,.225,R@V((-.084,.0083,0)),a); flat(o,'art2','page',.156,.225,R@V((.084,.0083,0)),a)
def geobox(o,c,a,m): R=M.Translation(V(c))@M.Rotation(a,4,'Y'); prism(o,m,rrect(-.092,-.036,.092,.036,.008,3),0,.018,.002,xf=R); box(o,'steel',-.093,.0085,-.0372,.093,.0098,.0372,0,xf=R)
def pen(o,c,a,m): d=V((math.cos(a),0,-math.sin(a))); c=V(c)+V((0,.0046,0)); cyl(o,m,c-d*.07,c+d*.045,.0045,8); cyl(o,'steel',c+d*.045,c+d*.066,.0042,8,.0012); 
def bottle(o,c,m,s=1): lathe(o,m,c,[(0,0),(.031*s,0),(.034*s,.004),(.034*s,.15),(.031*s,.165),(.022*s,.178),(.022*s,.183)],20); lathe(o,'graphite',c,[(.024*s,.181),(.025*s,.184),(.025*s,.212),(.022*s,.217),(0,.217)],20); tube(o,'graphite',[(c[0]-.018,c[1]+.215,c[2]),(c[0]-.014,c[1]+.236,c[2]),(c[0]+.014,c[1]+.236,c[2]),(c[0]+.018,c[1]+.215,c[2])],.003,6)
def mug(o,c,m): lathe(o,m,c,[(0,0),(.036,0),(.038,.003),(.039,.09),(.0365,.0905),(.0355,.08),(.034,.01),(0,.008)],20); tube(o,m,[(c[0]+.037,c[1]+.074,c[2]),(c[0]+.062,c[1]+.07,c[2]),(c[0]+.06,c[1]+.026,c[2]),(c[0]+.036,c[1]+.02,c[2])],.0045,6,rb=.02)
def penpot(o,c,m='ceramicdark'):
    lathe(o,m,c,[(0,0),(.034,0),(.036,.003),(.036,.098),(.0335,.098),(.033,.006),(0,.006)],18)
    for i,mm in enumerate(['red','bottleblue','mustard','black','green']): a=i*1.26+.3; cyl(o,mm,(c[0]+.012*math.cos(a),c[1]+.01,c[2]+.012*math.sin(a)),(c[0]+.03*math.cos(a),c[1]+.15+.012*(i%3),c[2]+.03*math.sin(a)),.004,8)
y=.76
for i,j in enumerate((0,1,2)): y+=notebook(P,TR@V((tx+.44,y,tz+.05)),.2+i*.11,j)
penpot(P,TR@V((tx+.44,.76,tz-.16))); mug(P,TR@V((tx-.5,.76,tz-.12)),'ceramic'); flat(P,'art2','page',.16,.22,TR@V((tx-.47,.7612,tz+.10)),.25); bottle(P,TR@V((tx+.24,.76,tz+.17)),'steel')
# student desks: near the far edge so forearms stay clear; arena desk (c1 r2) stays bare
R2=random.Random(4)
DX=(-2.7,0,2.7); DZ=(-1.8,-.1,1.6,3.3)
for c in range(3):
    for r in range(4):
        if (c,r)==(1,2): continue
        for s in(-1,1):
            x=DX[c]+s*.33; z=DZ[r]; t=R2.random(); y=.75
            kind=(c*5+r*3+(s>0)*2)%6
            if kind in(0,3): 
                y+=notebook(P,(x+.10*s,y,z-.11),R2.uniform(-.12,.12),R2.randrange(4)); 
                if kind==3: y+=notebook(P,(x+.10*s,y,z-.112),R2.uniform(-.2,.2),R2.randrange(4),.010)
                pen(P,(x-.10*s,.75,z-.14),R2.uniform(-.3,.3),R2.choice(['bottleblue','black','red']))
            elif kind==1: opened(P,(x,.75,z-.09),R2.uniform(-.06,.06)); pen(P,(x+.02,.7585,z-.07),.6,'bottleblue')
            elif kind==2: geobox(P,(x+.04*s,.75,z-.18),R2.uniform(-.15,.15),R2.choice(['navy','teal','bagmaroon']))
            elif kind==4: geobox(P,(x-.05*s,.75,z-.19),R2.uniform(-.1,.1),'mustard'); notebook(P,(x+.17*s,.75,z-.12),R2.uniform(-.1,.1),R2.randrange(4))
            if kind in(1,2,5): bottle(P,(DX[c]+s*.585,.75,z-.20),['bottleblue','bottlemint','steel','bagmaroon'][(c+r+s)%4],.95)
def bag(o,x,z,m,a=0,badge=True):
    R=M.Translation((x,0,z))@M.Rotation(a,4,'Y')@M.Rotation(math.radians(-7),4,'X'); bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=5,use_grid_fill=True)
    for v in bm.verts:
        p=v.co*2; q=V((p.x*math.sqrt(max(0,1-p.y**2/2-p.z**2/2+p.y**2*p.z**2/3)),p.y*math.sqrt(max(0,1-p.z**2/2-p.x**2/2+p.z**2*p.x**2/3)),p.z*math.sqrt(max(0,1-p.x**2/2-p.y**2/2+p.x**2*p.y**2/3)))); e=p*.62+q*.38
        t=(p.y+1)/2; v.co=V((e.x*.155*(1-.18*t**2),.215+e.y*.215,e.z*.085*(1-.35*t)))
    lo=min(v.co.y for v in bm.verts)
    for v in bm.verts: v.co.y-=lo-.004
    add(o,bm,m,xf=R)
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.bevel(bm,geom=bm.edges[:],offset=.18,segments=4,profile=.6,affect='EDGES')
    for v in bm.verts: v.co=V((v.co.x*.225,.125+v.co.y*.17,.083+v.co.z*.05))
    add(o,bm,m,xf=R); tube(o,'zip',[(-.09,.206,.099),(0,.213,.103),(.09,.206,.099)],.0025,5,xf=R); tube(o,'zip',[(-.125,.26,.066),(-.10,.375,.052),(0,.408,.045),(.10,.375,.052),(.125,.26,.066)],.003,5,rb=.04,xf=R)
    tube(o,m,[(-.035,.405,-.02),(-.03,.445,-.025),(.03,.445,-.025),(.035,.405,-.02)],.007,6,rb=.02,xf=R)
    for s in(-1,1): tube(o,'bagblack',[(s*.06,.40,-.05),(s*.075,.36,-.105),(s*.085,.18,-.112),(s*.10,.05,-.075)],.011,6,rb=.05,xf=R)
    if badge: add(o,qbm('bagcrest',.062,.053),'art2',xf=R@M.Translation((0,.14,.1092)))
BAGS=[(0,0,-1,'bagnavy'),(0,1,-1,'baggrey'),(0,2,-1,'bagnavy'),(0,3,-1,'bagolive'),(2,0,1,'bagblack'),(2,1,1,'bagmaroon'),(2,2,1,'bagnavy'),(2,3,1,'baggrey'),(1,0,-1,'bagnavy'),(1,0,1,'bagolive')]
for c,r,s,m in BAGS: bag(P,DX[c]+s*.80,DZ[r]+.02,m,s*math.pi/2+R2.uniform(-.12,.12),m!='bagmaroon')
# rear wall: low storage, pin boards, book shelf
zb=4.6
box(F,'graphite',-4.3,0,zb+.05,1.9,.07,4.99,0)
for i in range(7):
    a=-4.3+i*6.2/7; b=a+6.2/7; box(F,'white',a,.07,zb+.018,b,.86,4.99,.001); 
    for q in(0,1): m=(a+b)/2; aa,bb=(a+.002,m-.0015) if q==0 else(m+.0015,b-.002); box(F,'white',aa,.074,zb,bb,.856,zb+.018,.002); xx=m-.03 if q==0 else m+.03; box(F,'graphite',xx-.004,.60,zb-.022,xx+.004,.76,zb-.012,.002); [box(F,'graphite',xx-.004,yy,zb-.016,xx+.004,yy+.008,zb+.002,0) for yy in(.615,.737)]
box(F,'oak',-4.32,.86,zb-.012,1.92,.89,4.995,.003,2,grain=X)
box(BD,'linen',-4.2,1.10,4.972,1.80,2.62,4.995,.002); 
for q in((-4.225,1.075,1.825,1.10),(-4.225,2.62,1.825,2.645),(-4.225,1.10,-4.2,2.62),(1.80,1.10,1.825,2.62)): box(BD,'oak',q[0],q[1],4.965,q[2],q[3],4.999,.002,grain=X if q[2]-q[0]>1 else Y)
Rr=(-1,0,0); pz=4.972
pinned(BD,'map',(-3.62,1.86,pz),Rr,.92,.004); pinned(BD,'diwali',(-2.62,2.28,pz),Rr,.78,-.012); pinned(BD,'republic',(-2.62,1.52,pz),Rr,.78,.01); pinned(BD,'laws',(-1.66,1.86,pz),Rr,.80); pinned(BD,'warli',(-.72,2.28,pz),Rr,.74,.014); pinned(BD,'hills',(-.72,1.54,pz),Rr,.74,-.008); pinned(BD,'moon',(.22,1.86,pz),Rr,.80,.006); pinned(BD,'peacock',(1.10,2.19,pz),Rr,.50,-.01); 
for i,q in enumerate(('n0','n4','n7')): pinned(BD,q,(.90+i*.235,1.52,pz),Rr,.2,(-.02,.015,-.01)[i])
pinned(BD,'lotus',(1.56,2.32,pz),Rr,.30,.02)
decal(D,'tag',(-1.2,2.93,4.9985),(-1,0,0),.34,'decald')
# tops of the cabinet
def books(o,x0,x1,y0,zf,h=.24,d=.17,seed=1,axis='x',face=-1,gap=0):
    """row of books along x (or z) with spines facing `face` on the other axis"""
    Q=random.Random(seed); u=x0; i=Q.randrange(32); sx,sy,sw,sh=LAY['art2']['spines']
    while u<x1-.05:
        w=Q.uniform(.022,.046); hh=h*Q.uniform(.8,1.0); dd=d*Q.uniform(.85,1); i=(i+Q.choice((1,3,5)))%32; key=(sx+i*64+1,sy,62,512)
        cl=['bottleblue','red','green','mustard','offwhite','graphite','bagmaroon','terracotta','teal','warmgrey'][(i*7+(i//5))%10]
        if axis=='x': box(o,cl,u,y0,zf-face*.001,u+w-.001,y0+hh,zf-face*dd,.001); quad(o,'art2',(u+w/2,y0+hh/2,zf),(-face*-1,0,0) if face>0 else(-1,0,0),UP,w-.002,hh-.002,key,'art2'); box(o,'paper',u+.003,y0+hh-.0005,zf-face*.006,u+w-.004,y0+hh+.0005,zf-face*(dd-.004),0)
        else: box(o,cl,zf-face*.001,y0,u,zf-face*dd,y0+hh,u+w-.001,.001); quad(o,'art2',(zf,y0+hh/2,u+w/2),(0,0,-face),UP,w-.002,hh-.002,key,'art2')
        u+=w+gap
books(P,-1.5,-.75,.89,4.70,.23,.17,3); box(P,'graphite',-.752,.89,4.70,-.748,1.05,4.84,0); 
def globe(o,c,r=.12):
    lathe(o,'graphite',c,[(0,0),(.075,0),(.078,.008),(.02,.02),(.009,.05),(.009,.075),(0,.075)],24); cc=(c[0],c[1]+.09+r,c[2]); lathe(o,'teal',cc,[(r*math.sin(math.pi*i/14),-r*math.cos(math.pi*i/14)) for i in range(15)],24); tube(o,'brass',[(cc[0]+(r+.012)*math.sin(a),cc[1]-(r+.012)*math.cos(a),cc[2]) for a in [math.radians(q) for q in range(-20,181,20)]],.004,6)
globe(P,(-.25,.89,4.80))
def trophy(o,c,s=1,m='gold',kind=0):
    box(o,'black',c[0]-.045*s,c[1],c[2]-.045*s,c[0]+.045*s,c[1]+.05*s,c[2]+.045*s,.004*s); b=(c[0],c[1]+.05*s,c[2])
    if kind==0:
        lathe(o,m,b,[(0,0),(.034*s,0),(.03*s,.008*s),(.009*s,.02*s),(.008*s,.06*s),(.014*s,.068*s),(.009*s,.076*s),(.03*s,.095*s),(.052*s,.13*s),(.06*s,.18*s),(.063*s,.215*s),(.06*s,.215*s),(.055*s,.18*s),(.04*s,.13*s),(0,.105*s)],28)
        for q in(-1,1): tube(o,m,[(b[0]+q*.058*s,b[1]+.195*s,b[2]),(b[0]+q*.1*s,b[1]+.20*s,b[2]),(b[0]+q*.095*s,b[1]+.135*s,b[2]),(b[0]+q*.045*s,b[1]+.12*s,b[2])],.0045*s,6,rb=.03*s)
    elif kind==1:
        lathe(o,m,b,[(0,0),(.03*s,0),(.028*s,.01*s),(.007*s,.03*s),(.012*s,.12*s),(.022*s,.15*s),(0,.155*s)],20); lathe(o,m,(b[0],b[1]+.2*s,b[2]),[(.05*s*math.sin(math.pi*i/10),-.05*s*math.cos(math.pi*i/10)) for i in range(11)],20)
    else:
        prism(o,m,[(b[0]+.055*s*(1 if i%2 else .45)*math.sin(i*math.pi/5+math.pi),b[1]+.17*s-.055*s*(1 if i%2 else .45)*math.cos(i*math.pi/5+math.pi)) for i in range(10)],b[2]-.008*s,b[2]+.008*s,.002,axis='z'); lathe(o,m,b,[(0,0),(.028*s,0),(.008*s,.02*s),(.006*s,.13*s),(0,.13*s)],16)
trophy(P,(1.35,.89,4.80),1.0,'gold'); trophy(P,(1.14,.89,4.83),.8,'silver',2)
for i in range(3): box(P,['navy','teal','warmgrey'][i],-3.0+i*.33,.89,4.66,-2.70+i*.33,1.07,4.93,.006,2); box(P,'paper',-2.93+i*.33,.96,4.658,-2.78+i*.33,1.01,4.661,0)
# open shelf
sx0,sx1=2.25,4.35
for x in(sx0,sx0+.7,sx0+1.4,sx1): box(F,'oak',x-.011,0,4.64,x+.011,2.15,4.99,.002,grain=Y)
for y in(.06,.48,.90,1.32,1.74,2.14): box(F,'oak',sx0-.011,y-.011,4.64,sx1+.011,y+.011,4.99,.002,grain=X)
box(F,'white',sx0,0,4.975,sx1,2.15,4.99,0)
sh=[.071,.491,.911,1.331,1.751]
for i,(col,row,a,b) in enumerate([(0,0,.02,.66),(1,0,.02,.5),(2,0,.05,.66),(0,1,.02,.42),(1,1,.02,.66),(2,1,.02,.6),(0,2,.02,.66),(1,2,.25,.66),(2,2,.02,.36),(0,3,.02,.45),(1,3,.02,.62),(2,3,.2,.66)]): books(P,sx0+col*.7+a,sx0+col*.7+b,sh[row],4.70,.27 if row<2 else .25,.19,10+i)
trophy(P,(sx0+.86,sh[2],4.80),.9,'gold',1); trophy(P,(sx0+1.95,sh[2],4.80),.95,'silver'); trophy(P,(sx0+.35,sh[4],4.80),1.05,'gold'); trophy(P,(sx0+.58,sh[4],4.82),.8,'bronze',2)
for i in range(2): box(P,['navy','linen'][i],sx0+.78+i*.3,sh[4],4.68,sx0+1.05+i*.3,sh[4]+.2,4.92,.006,2)
globe(P,(sx0+.58,sh[3],4.80),.08) if 0 else None
# window ledge props
opened(P,(-4.52,.852,-3.4),1.4); 
# waste bins by the door-side rear corner
for i,(m,x) in enumerate((('green',3.95),('bottleblue',3.6))): lathe(P,m,(x,0,4.42),[(0,0),(.10,0),(.105,.01),(.125,.36),(.13,.365),(.13,.375),(.118,.375),(.1,.02),(0,.015)],24)
# door leaf: origin on the hinge, closed pose
dl=obj('door_leaf',(4.5,0,-3.2),lm='B',zone='classroom')
def leaf(o,mat='oak',xa=4.502,xb=4.546,z0=-4.196,z1=-3.204,h=2.29):
    vz0,vz1,vy0,vy1=z0+.14,z0+.36,.95,2.05
    for a,b,c,d in((z0,vz0,.006,h),(vz1,z1,.006,h),(vz0,vz1,.006,vy0),(vz0,vz1,vy1,h)): box(o,mat,xa,c,a,xb,d,b,0 if 0 else .001,grain=Y,off=(.31,.12))
    for q in((vz0,vz0+.012,vy0,vy1),(vz1-.012,vz1,vy0,vy1),(vz0,vz1,vy0,vy0+.012),(vz0,vz1,vy1-.012,vy1)): box(o,'graphite',xa-.004,q[2],q[0],xb+.004,q[3],q[1],.001)
    for s,x in((-1,xa),(1,xb)):
        zz=z0+.065; cyl(o,'graphite',(x,1.02,zz),(x+s*.008,1.02,zz),.026,20); tube(o,'graphite',[(x,1.02,zz),(x+s*.045,1.02,zz),(x+s*.045,1.02,zz+.13)],.0095,10,rb=.02); cyl(o,'graphite',(x,.93,zz),(x+s*.006,.93,zz),.024,20)
        box(o,'steel',x,.01,z0+.02,x+s*.0015,.22,z1-.02,0)
    return (xa+xb)/2,(vz0+vz1)/2,(vy0+vy1)/2,vz1-vz0,vy1-vy0
gx,gz,gy,gw,gh=leaf(dl); dg=obj('door_glass',(4.5,0,-3.2),zone='classroom'); quad(dg,'glass',(gx,gy,gz),(0,0,1),UP,gw,gh)
for y in(.25,1.15,2.05): cyl(S,'steel',(4.497,y-.05,-3.197),(4.497,y+.05,-3.197),.006,10)
# ============================ CORRIDOR SHELL (atlas C)
C=dict(lm='C',zone='corridor')
fc=obj('floor_corridor',**C); K=obj('corr_shell',**C); KD=obj('corr_decal',**C); GC=obj('glass_corridor',zone='corridor'); Lk=obj('led_corridor',zone='corridor')
CW=[(10.8,12.8),(13.1,15.1),(15.4,17.4),(17.7,19.7)]; Csill,Chead=.46,2.70
wall(fc,'terrazzo','y',0,1,4.7,7.7,-7,22)
wall(K,'paint','y',3.2,-1,4.7,7.7,-7,22,[(6.16,6.24,-6.4,21.4)],reveal=.03)
quad(Lk,'led',(6.2,3.225,7.5),(1,0,0),(0,0,1),.08,27.8)
for s in(-1,1): box(K,'white',6.2+s*.04,3.192,-6.41,6.2+s*.052,3.202,21.41,0)
wall(K,'paint','x',4.7,1,-7,22,0,3.2,[DOOR,GLZ,(9.0,10.0,0,2.3)]+[(a,b,Csill,Chead) for a,b in CW],reveal=.1,rholes=[DOOR,GLZ,(9.0,10.0,0,2.3)])
for a,b in CW: # deep reveals to the courtyard
    bm=None; wall(K,'paint','x',4.7,1,a,b,Csill,Chead,[(a,b,Csill,Chead)],reveal=.3); window(K,'x',4.47,a,b,Csill,Chead,[(a+b)/2],[2.2],fr=.05,glass=GC)
wall(K,'paint','x',7.7,-1,-7,22,0,3.2)
wall(K,'paint','z',-7,1,4.7,7.7,0,3.2,[(4.95,7.45,0,2.5)],reveal=.2); window(K,'z',-7.15,4.95,7.45,0,2.5,[4.95+2.5/3,4.95+5/3],[2.05],fr=.05,glass=GC)
wall(K,'paint','z',22,-1,4.7,7.7,0,3.2,[(5.2,7.2,0,2.4)],reveal=.2); window(K,'z',22.1,5.2,7.2,0,2.4,[6.2],[],fr=.08,glass=GC)
for s in(-1,1): tube(K,'steel',[(6.2+s*.1,.85,22.06),(6.2+s*.1,.85,22.0),(6.2+s*.1,1.35,22.0),(6.2+s*.1,1.35,22.06)],.012,8,rb=.03)
# glazing between classroom and corridor
n=6; w=7.0/n; window(K,'x',4.6,GLZ[0],GLZ[1],GLZ[2],GLZ[3],[GLZ[0]+w*i for i in range(1,n)],[],fr=.05,dep=.09,glass=GC)
fr=obj('glass_frost',zone='corridor')
for i in range(n): quad(fr,'decalw',(4.606,1.16,GLZ[0]+w*(i+.5)),(0,0,-1),UP,w-.05,.44,LAY['decal']['frost'],'decal',2)
# classroom block seen from the courtyard
fa=obj('facade',**C)
wall(fa,'warmgrey','z',5.26,1,-4.78,4.42,-5,4.1)
def jali(o,x0,x1,y0,y1,zf,p=.23,m='sandstone'):
    for q in((x0,x1,y0,y0+.07),(x0,x1,y1-.07,y1),(x0,x0+.07,y0+.07,y1-.07),(x1-.07,x1,y0+.07,y1-.07)): box(o,m,q[0],q[2],zf-.05,q[1],q[3],zf+.03,.004)
    X0,X1,Y0,Y1=x0+.06,x1-.06,y0+.06,y1-.06; H=Y1-Y0
    for s in(1,-1):
        k=0
        while X0-H+k*p<X1:
            a=X0-H+k*p; k+=1; ta=max(0,X0-a); tb=min(H,X1-a)
            if tb-ta<.05: continue
            A=V((a+ta,Y0+ta if s>0 else Y1-ta,zf)); B2=V((a+tb,Y0+tb if s>0 else Y1-tb,zf)); d=(B2-A); L_=d.length; mid=(A+B2)/2; box(o,m,-L_/2,-.016,-.022,L_/2,.016,.012,0,xf=M.Translation(mid)@M.Rotation(math.atan2(d.y,d.x),4,'Z'))
for i in range(4):
    for j in range(4): jali(fa,-4.78+i*2.3+.03,-4.78+(i+1)*2.3-.03,-4.4+j*2.125+.03,-4.4+(j+1)*2.125-.03,5.42)
wall(fa,'offwhite','y',4.1,1,-4.78,4.42,-5,5.45)
# door frames
def doorframe(o,z0,z1,h,xa=4.49,xb=4.712):
    box(o,'blackframe',xa,0,z0-.05,xb,h+.05,z0,.003); box(o,'blackframe',xa,0,z1,xb,h+.05,z1+.05,.003); box(o,'blackframe',xa,h,z0,xb,h+.05,z1,.003)
doorframe(K,-4.2,-3.2,2.3); doorframe(K,9.0,10.0,2.3,4.6); leaf(K,'oak',4.62,4.664,9.004,9.996); quad(K,'graphite',(4.642,1.5,9.25),(0,0,-1),UP,.2,1.08)
for a,b in((-7,-4.25),(-3.15,9-.05),(10.05,22)): box(K,sk,4.7,0,a,4.712,.09,b,.002)
box(K,sk,4.7,0,-7,4.95,.09,-6.988,.002); box(K,sk,7.45,0,-7,7.7,.09,-6.988,.002); box(K,sk,4.7,0,21.988,5.15,.09,22,.002); box(K,sk,7.25,0,21.988,7.7,.09,22,.002)
# header sign over the garden window
box(K,'oak',4.72,2.56,-6.995,7.68,3.14,-6.965,.003,grain=X); decal(KD,'school',(6.45,2.84,-6.9635),(1,0,0),.245); decal(KD,'crest',(5.08,2.85,-6.9635),(1,0,0),.40)
# oak baffles in the courtyard bay
for i in range(33): z=10.45+i*.3; box(K,'oak',4.72,3.04,z-.018,6.13,3.165,z+.018,.002,grain=X); box(K,'oak',6.27,3.04,z-.018,7.23,3.165,z+.018,.002,grain=X)
for z in(-5.6,1.2,7.6): detector(K,5.4,3.2,z)
for z in(-3.7,3.4,9.3,): speaker(K,5.4,3.2,z)
for z in(-1.6,2.6,6.2): sprink(K,7.0,3.2,z)
# lockers wall: built in, with bulkhead and three niches
LF=7.25; NICH=[(3.4,5.0),(8.6,11.0),(15.0,17.0)]; LK=[(-2.6,3.4),(5.0,8.6),(11.0,15.0),(17.0,21.4)]
wall(K,'paint','x',LF,-1,-2.6,22,2.14,3.2); wall(K,'paint','x',LF,-1,21.4,22,0,2.14)
for a,b in NICH: # niche lining
    for z,s in((a,1),(b,-1)): box(K,'oak',LF-.004,0,z-(.0 if s>0 else .022),7.7,2.16,z+(.022 if s>0 else 0),.002,grain=Y)
    box(K,'oak',LF-.004,2.138,a,7.7,2.16,b,.002,grain=Z)
wall(K,'paint','z',-2.6,-1,LF,7.7,0,3.2)
decal(KD,'tag',(LF-.002,2.66,13.0),(0,0,1),.42,'decald'); decal(KD,'school',(LF-.002,2.66,6.8),(0,0,1),.36,'decald'); decal(KD,'motto',(LF-.002,2.66,.4),(0,0,1),.46,'decald'); decal(KD,'big12',(LF-.002,2.66,19.2),(0,0,1),.42,'decald')
# feature wall by the classroom door
for i in range(4): a=-6.9+i*1.05; box(K,'oak',7.668,.10,a+.004,7.698,3.1,a+1.046,.0025,grain=Y)
box(K,sk,7.688,0,-7,7.7,.09,-2.6,.002)
decal(KD,'crest',(7.6665,1.86,-4.8),(0,0,1),.80); decal(KD,'motto',(7.6665,1.22,-4.8),(0,0,1),.24)
# ============================ CORRIDOR FURNITURE (atlas D)
E=dict(lm='D',zone='corridor'); N=obj('corr_furn',**E); Q=obj('corr_props',**E)
num=0
for a,b in LK[::-1]:
    k=round((b-a)/.4); wd=(b-a)/k; box(N,'lockerdark',LF+.022,.08,a,LF+.03,2.14,b,0); box(N,'graphite',LF+.03,0,a,LF+.04,.08,b,0); box(N,'lockerdark',LF+.001,.078,a,LF+.022,.084,b,0)
    for i in range(k):
        z1=b-i*wd; z0=z1-wd; g=.003; x=LF
        box(N,'locker',x,.088,z0+g,x+.02,2.132,z1-g,.0035,2)
        for j in range(5): box(N,'lockerdark',x-.0006,1.86+j*.026,z0+.11,x+.002,1.868+j*.026,z1-.11,0); box(N,'lockerdark',x-.0006,.20+j*.026,z0+.11,x+.002,.208+j*.026,z1-.11,0)
        px,py,pw,ph=LAY['art2']['plates']; c,r=num%6,num//6; quad(N,'art2',(x-.0045,1.70,(z0+z1)/2),(0,0,1),UP,.092,.055,(px+c*85.33+1,py+r*51.2+1,83,49),'art2'); box(N,'steel',x-.0022,1.67,(z0+z1)/2-.049,x,1.73,(z0+z1)/2+.049,.0008)
        zz=z0+.05; box(N,'graphite',x-.006,.98,zz-.016,x+.001,1.13,zz+.016,.003,2); cyl(N,'steel',(x-.006,1.10,zz),(x-.012,1.10,zz),.0095,14); box(N,'black',x-.0125,1.094,zz-.0015,x-.0115,1.106,zz+.0015,0); box(N,'steel',x-.016,1.0,zz-.006,x-.005,1.06,zz+.006,.003); num+=1
# water station
a,b=NICH[0]; m=(a+b)/2
box(N,'white',LF+.12,.0,a+.022,7.69,.80,b-.022,.003); box(N,'steel',LF+.06,.80,a+.022,7.69,.835,b-.022,.004,2); box(N,'midgrey',LF+.12,.8352,a+.2,7.60,.8362,b-.2,0)
box(N,'offwhite',7.66,.835,a+.022,7.69,2.138,b-.022,0); box(N,'graphite',7.45,1.25,m-.42,7.66,1.72,m+.42,.012,3); box(N,'steel',7.447,1.30,m-.38,7.451,1.67,m+.38,.001)
for q in(-.24,0,.24): tube(N,'chrome',[(7.45,1.30,m+q),(7.37,1.30,m+q),(7.37,1.20,m+q)],.011,10,rb=.03); cyl(N,['bottleblue','white','red'][int(q*4+1.1)],(7.45,1.40,m+q),(7.442,1.40,m+q),.018,16)
art(N,'art2','water',(7.657,1.93,m),(0,0,1),.72); bottle(Q,(7.42,.8362,m-.05),'bottlemint',1.0); bottle(Q,(7.40,.8362,m+.52),'steel',1.0)
# trophy cabinet
a,b=NICH[1]; box(N,'oak',LF+.03,0,a+.022,7.69,.55,b-.022,.002,grain=Z)
for i in range(4): w4=(b-a-.044)/4; z=a+.022+i*w4; box(N,'oak',LF+.012,.04,z+.002,LF+.03,.546,z+w4-.002,.002,grain=Y); box(N,'graphite',LF+.004,.49,z+w4/2-.06,LF+.012,.50,z+w4/2+.06,.001)
box(N,'graphite',LF+.012,.55,a+.022,7.69,.565,b-.022,0); box(N,'linen',7.675,.565,a+.022,7.69,2.138,b-.022,0)
for y in(.98,1.36,1.74): box(N,'glassgreen',LF+.06,y-.004,a+.03,7.67,y+.004,b-.03,.001)
quad(Lk,'led',(LF+.10,2.136,(a+b)/2),(1,0,0),(0,0,1),.03,b-a-.1)
window(N,'x',LF+.025,a+.022,b-.022,.565,2.138,[(a+b)/2],[],fr=.022,dep=.02); quad(GC,'glass',(LF+.025,1.35,(a+b)/2),(0,0,1),UP,b-a-.05,1.55)
Q3=random.Random(8)
for j,y in enumerate((.565,.984,1.364,1.744)):
    zz=a+.17
    while zz<b-.15:
        k=Q3.randrange(3); s=Q3.uniform(.95,1.18) if y<1.7 else Q3.uniform(.9,1.15); trophy(Q,(7.47+Q3.uniform(-.03,.05),y,zz),s,Q3.choice(['gold','gold','silver','bronze']),k); zz+=Q3.uniform(.21,.30)
# bench niche
a,b=NICH[2]; box(N,'oak',7.655,.0,a+.022,7.69,2.138,b-.022,.001,grain=Y); box(N,'oak',LF+.04,.40,a+.022,7.655,.43,b-.022,.003,grain=Z); box(N,'white',LF+.06,.05,a+.022,7.655,.40,b-.022,.002); prism(N,'seatfabric',rrect(LF+.045,a+.03,7.65,b-.03,.02,3),.43,.485,.014,3)
framed(N,'art1','insp1',(7.655,1.42,(a+b)/2-.42),(0,0,1),.5); framed(N,'art1','insp2',(7.655,1.42,(a+b)/2+.42),(0,0,1),.5)
box(Q,'chairpad',7.44,.488,a+.10,7.64,.80,a+.42,.05,4,xf=M.Translation((7.54,.49,a+.26))@M.Rotation(-.28,4,'Z')@M.Translation((-7.50,-.488,-a-.26)))
# window seats under the courtyard windows
for z0,z1 in CW: box(N,'oak',4.712,.43,z0-.02,5.12,.46,z1+.02,.004,2,grain=Z); box(N,'white',4.712,.06,z0,5.06,.43,z1,.002); box(N,'graphite',4.712,0,z0+.02,5.02,.06,z1-.02,0)
for i,(z,m) in enumerate(((11.6,'seatfabric'),(14.3,'chairpad'),(16.2,'seatfabric'),(18.9,'chairpad'))): prism(Q,m,rrect(4.74,z-.21,5.10,z+.21,.03,3),.46,.505,.014,3)
notebook(Q,(4.93,.46,12.25),.5,0); notebook(Q,(4.93,.4728,12.25),.75,3); bag(Q,4.86,17.98,'bagnavy',math.pi/2+.15) if 0 else None
# notice board, art and signs on the classroom side
box(N,'linen',4.702,1.02,5.6,4.725,2.22,8.0,.002)
for q in((5.575,8.025,.995,1.02),(5.575,8.025,2.22,2.245),(5.575,5.6,1.02,2.22),(8.0,8.025,1.02,2.22)): box(N,'blackframe',4.701,q[2],q[0],4.735,q[3],q[1],.002)
rr=(0,0,-1); art(N,'art2','notehead',(4.7275,2.09,6.8),rr,.30)
for i,(q,z,y,wd) in enumerate((('n0',7.75,1.70,.29),('n1',7.40,1.72,.27),('n2',7.05,1.62,.29),('n3',6.68,1.62,.28),('n6',6.32,1.74,.27),('n5',5.95,1.70,.30),('n8',7.74,1.23,.22),('n9',7.42,1.22,.22),('n7',6.34,1.24,.22),('n4',5.98,1.22,.22))): pinned(N,q,(4.725,y,z),rr,wd,(-.02,.012,0,.018,-.01)[i%5])
box(N,'oak',4.712,.40,5.7,5.08,.44,7.9,.004,2,grain=Z); 
for z in(6.0,7.6): box(N,'graphite',4.74,0,z-.02,5.05,.40,z+.02,.004)
framed(N,'art1','peacock',(4.7,1.55,8.52),rr,.42); framed(N,'art1','lotus',(4.7,1.55,-5.35),rr,.5); framed(N,'art1','hills',(4.7,1.55,20.9),rr,.95)
framed(N,'art1','laws',(4.7,1.6,-6.3),rr,.55)
def blade(o,key,c,w,rect=None):
    x,y,ww,hh=LAY['art2'][key]; h=w*hh/ww; X0=c[0]; box(o,'blackframe',X0-w/2-.004,c[1]-h/2-.004,c[2]-.014,X0+w/2+.004,c[1]+h/2+.004,c[2]+.014,.002); quad(o,'art2',(X0,c[1],c[2]+.0148),(1,0,0),UP,w,h,LAY['art2'][key],'art2',1); quad(o,'art2',(X0,c[1],c[2]-.0148),(-1,0,0),UP,w,h,LAY['art2'][key],'art2',1); return h
def plate_x(o,key,z,y,w): art(o,'art2',key,(4.7125,y,z),rr,w); x,yy,ww,hh=LAY['art2'][key]; h=w*hh/ww; box(o,'blackframe',4.7,y-h/2-.003,z-w/2-.003,4.7115,y+h/2+.003,z+w/2+.003,.001)
plate_x(N,'door12a',-2.88,1.55,.27); plate_x(N,'doorlab',10.4,1.55,.27)
blade(N,'door12b',(4.86,2.42,-4.5),.0001) if 0 else None
h=blade(N,'door12a',(4.87,2.72,-3.0),.26); box(N,'blackframe',4.7,2.62,-3.014,4.74,2.84,-2.986,.002)
for z,key in((9.6,'way1'),(4.75,'way2')):
    h=blade(N,key,(6.2,2.78,z),1.5)
    for s in(-1,1): cyl(N,'steel',(6.2+s*.6,2.78+h/2,z),(6.2+s*.6,3.2,z),.004,8)
EX=obj('exit_signs',zone='corridor')
for z in(21.93,-2.0):
    x,y,ww,hh=LAY['art2']['exit']; wd=.42; hh=wd*hh/ww; cy=2.62 if z>0 else 2.90; box(N,'white',6.2-wd/2-.008,cy-hh/2-.008,z-.02,6.2+wd/2+.008,cy+hh/2+.008,z+.02,.003)
    for s in((-1,) if z>0 else(1,-1)): quad(EX,'glow',(6.2,cy,z+s*.0212),(s,0,0),UP,wd,hh,LAY['art2']['exit'],'art2',2)
    if z<0:
        for s in(-1,1): cyl(N,'steel',(6.2+s*.15,cy+hh/2,z),(6.2+s*.15,3.2,z),.004,8)
# fire extinguisher
lathe(N,'red',(4.80,.42,10.45),[(0,0),(.055,0),(.062,.01),(.062,.32),(.045,.37),(.018,.385),(.018,.40),(0,.40)],20); box(N,'black',4.78,.82,10.44,4.83,.85,10.52,.004); tube(N,'black',[(4.82,.82,10.45),(4.87,.80,10.45),(4.87,.55,10.46)],.007,6,rb=.03); box(N,'steel',4.7,.6,10.42,4.745,.63,10.48,.002)
# ============================ PLANTS (runtime lit)
def leafmesh(o,base,d,up,L,W,side=0,curl=.35):
    bm=bmesh.new(); uvl=bm.loops.layers.uv.new('t'); d=V(d).normalized(); s=d.cross(V(up)).normalized(); nrm=s.cross(d).normalized(); prof=[0,.62,.97,.94,.62,.22,0]; n=len(prof)-1; rows=[]
    for i,w in enumerate(prof):
        t=i/n; c=V(base)+d*L*t+nrm*(-curl*L*t*t); rows.append([(c+s*W*w*q/2+nrm*abs(q)*W*w*.10,(q*w*.5+.5,t)) for q in(-1,0,1)])
    vv=[[bm.verts.new(p) for p,_ in r] for r in rows]
    for i in range(n):
        for q in(0,1):
            f=bm.faces.new((vv[i][q],vv[i][q+1],vv[i+1][q+1],vv[i+1][q])); uv=(rows[i][q][1],rows[i][q+1][1],rows[i+1][q+1][1],rows[i+1][q][1])
            for l,u in zip(f.loops,uv): l[uvl].uv=((u[0]*.46+.02+.5*side),u[1]*.96+.02)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-5)
    for f in bm.faces:
        f.normal_update()
    add(o,bm,'leaf')
def pot(o,c,r,h,m='ceramic'): lathe(o,m,c,[(0,0),(r*.74,0),(r*.78,.006),(r*.98,h*.96),(r,h),(r*.93,h),(r*.9,h*.88)],28); lathe(o,'soil',c,[(r*.91,h*.88),(0,h*.90)],20)
def bush(lo,po,c,r,h,n,seed,H,leafL=.17,side=0,m='ceramic',mh=None):
    Q=random.Random(seed); pot(po,c,r,h,m); base=V((c[0],c[1]+h*.88,c[2])); ns=max(4,n//9)
    for i in range(ns):
        a=i*2.4+Q.uniform(-.2,.2); lean=Q.uniform(.08,.42); top=base+V((math.cos(a)*lean*H*.8,H*Q.uniform(.62,1),math.sin(a)*lean*H*.8)); st=base+V((math.cos(a),0,math.sin(a)))*r*.4; mid=(st+top)/2+V((0,H*.08,0)); tube(lo if 0 else po,'stem',[st,mid,top],.0032+.002*H,5,rb=.2,caps=False)
        for j in range(n//ns):
            t=.32+.68*(j+.7)/(n//ns); p=st*(1-t)**2+mid*2*t*(1-t)+top*t*t; b=a+j*2.4+Q.uniform(-.4,.4); d=V((math.cos(b),Q.uniform(.15,.75),math.sin(b))); l=leafL*Q.uniform(.7,1.15); leafmesh(lo,p,d,(0,1,0),l,l*(.62 if side==0 else .42),side,Q.uniform(.25,.6))
PLc=obj('plants_classroom',zone='classroom'); PLk=obj('plants_corridor',zone='corridor')
bush(PLc,P,(-4.05,0,-4.5),.17,.34,120,1,1.25,.25,0,'ceramicdark'); bush(PLc,P,(-3.9,.89,4.80),.075,.12,40,2,.24,.085); bush(PLc,P,(.55,.89,4.80),.085,.13,44,3,.26,.09,0,'terracotta'); bush(PLc,P,(-4.55,.852,3.9),.07,.11,90,4,.24,.05,1,'terracotta'); bush(PLc,P,(-4.55,.852,-.9),.065,.10,40,5,.2,.075); bush(PLc,P,(sx0+1.72,sh[3]-.0,4.79),.05,.075,26,6,.14,.06)
bush(PLk,Q,(5.12,0,-6.62),.17,.38,120,7,1.15,.25,0,'ceramicdark'); bush(PLk,Q,(7.32,0,-6.62),.17,.38,130,9,1.3,.25,0,'ceramicdark'); bush(PLk,Q,(4.95,0,8.55),.15,.33,100,10,.9,.21,0,'ceramic'); bush(PLk,Q,(7.45,.488,16.78),.075,.12,38,12,.24,.085,0,'terracotta'); bush(PLk,Q,(5.0,0,20.25),.17,.36,110,13,1.05,.23,0,'terracotta'); bush(PLk,Q,(4.9,.46,13.45),.07,.11,36,14,.22,.08)
finish()
if __name__=='__main__':
    tri=0
    for o in bpy.data.objects:
        me=o.data; t=sum(len(p.vertices)-2 for p in me.polygons); tri+=t
        if not o.name.startswith(('desk_','chair_')) or o.name in('desk_c0_r0','chair_c0_r0_a'): print(o.name,t,[m.name for m in me.materials])
    print('TOTAL tris',tri)
    bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/school_raw.blend')
