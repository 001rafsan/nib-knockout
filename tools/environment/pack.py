# Lightmap unwrap and shelf packer shared by uv.py and terrace.py
import bpy,math,numpy as np
def unwrap(objs,margin,angle=66):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        me=o.data
        if 'LM' not in me.uv_layers: me.uv_layers.new(name='LM')
        me.uv_layers.active=me.uv_layers['LM']; me.uv_layers['UVMap'].active_render=True; o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle),island_margin=0,area_weight=0,correct_aspect=True,scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT'); pack(objs,margin)
FAC={'facade':.2,'class_props':.8,'corr_props':.8}
def pack(objs,margin):
    # shelf packer over island bounding boxes; margin is a fraction of the atlas
    isl=[]; data=[]
    for oi,o in enumerate(objs):
        me=o.data; n=len(me.loops); uv=np.empty(n*2,'f8'); me.uv_layers['LM'].data.foreach_get('uv',uv) if 0 else None
        t=np.empty(n*2,'f4'); me.uv_layers['LM'].data.foreach_get('uv',t); uv=t.reshape(-1,2).astype('f8'); vi=np.empty(n,'i4'); me.loops.foreach_get('vertex_index',vi); co=np.empty(len(me.vertices)*3,'f4'); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
        q=np.round(uv*2e5).astype('i8'); key={}; par=list(range(n))
        def find(x):
            while par[x]!=x: par[x]=par[par[x]]; x=par[x]
            return x
        for l in range(n):
            k=(vi[l],q[l,0],q[l,1]); j=key.setdefault(k,l)
            if j!=l: par[find(l)]=find(j)
        for p in me.polygons:
            r=find(p.loop_start)
            for l in range(p.loop_start+1,p.loop_start+p.loop_total): par[find(l)]=r=find(r)
        g={}; [g.setdefault(find(l),[]).append(l) for l in range(n)]; ar={}; au={}
        for p in me.polygons:
            r=find(p.loop_start); L=np.arange(p.loop_start,p.loop_start+p.loop_total); x,y=uv[L,0],uv[L,1]; ar[r]=ar.get(r,0)+p.area; au[r]=au.get(r,0)+abs((x*np.roll(y,-1)-y*np.roll(x,-1)).sum())/2
        f=FAC.get(o.name,1); el={}
        for p in me.polygons:
            r=find(p.loop_start); L=np.arange(p.loop_start,p.loop_start+p.loop_total); d=uv[np.roll(L,-1)]-uv[L]; m=(d**2).sum(1); i=int(m.argmax())
            if m[i]>el.get(r,(0,))[0]: el[r]=(m[i],math.atan2(d[i,1],d[i,0]))
        data.append((me,uv))
        S0=np.array([math.sqrt(ar[r]/au[r]) for r in g if au[r]>1e-12 and ar[r]>1e-9]); W0=np.array([ar[r] for r in g if au[r]>1e-12 and ar[r]>1e-9]); od=np.argsort(S0); med=float(S0[od][np.searchsorted(np.cumsum(W0[od]),W0.sum()/2)])
        for r,ls in g.items():
            ls=np.array(ls); s=min(max(math.sqrt(ar[r]/max(au[r],1e-14)),med*.5),med*2)*f; A=-el.get(r,(0,0))[1]; c,sn=math.cos(A),math.sin(A); u=uv[ls]@np.array([[c,sn],[-sn,c]])*s; u-=u.min(0); w,h=u.max(0)
            if h>w: u=u[:,::-1].copy(); w,h=h,w
            cap=4 if h<.25 else 24   # long thin edge bands and the 29 m corridor planes: squeeze the long axis instead of the whole atlas
            if w>cap: u=u*[cap/w,1]; w=cap
            isl.append([oi,ls,u,w,h])
    isl.sort(key=lambda i:-i[4])
    def fit(S,write=False):
        x=y=sh=0
        for i in isl:
            w,h=i[3]*S+margin*2,i[4]*S+margin*2
            if w>1: return False
            if x+w>1: y+=sh; x=0; sh=0
            sh=max(sh,h)
            if y+h>1: return False
            if write: data[i[0]][1][i[1]]=i[2]*S+[x+margin,y+margin]
            x+=w
        return True
    lo,hi=1e-5,10
    for _ in range(40):
        m=math.sqrt(lo*hi); lo,hi=(m,hi) if fit(m) else (lo,m)
    top=sorted(isl,key=lambda i:-i[3])[:4]; print('PACK',len(isl),'S',round(lo,4),'longest',[(objs[i[0]].name,round(float(i[3]),2),round(float(i[4]),2)) for i in top],'boxfill',round(sum(i[3]*i[4] for i in isl)*lo*lo,2),'marginfill',round(sum((i[3]*lo+2*margin)*(i[4]*lo+2*margin) for i in isl),2),flush=True)
    fit(lo,True)
    for me,uv in data: me.uv_layers['LM'].data.foreach_set('uv',uv.astype('f4').ravel())
