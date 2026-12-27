# System python3. Textures for the rooftop terrace: deck, palette, night skyline panorama.
import numpy as np, json, os, sys
from PIL import Image, ImageDraw
from scipy import ndimage as nd
H_=os.path.dirname(os.path.abspath(__file__)); O=f'{H_}/out'; PUB=f'{H_}/../../public'; what=sys.argv[1:] or['deck','pal','sky']
def hexc(h): return np.array([int(h[i:i+2],16)/255 for i in(1,3,5)])
if 'pal' in what:
    P=json.load(open(f'{H_}/palette.json')); P.update(json.load(open(f'{H_}/terrace_palette.json'))); assert len(P)<=128; W,H,C=16,8,32; al=np.zeros((H*C,W*C,3)); om=np.zeros((H*C,W*C,3)); om[...,0]=1
    for i,(k,(hx,ro,me)) in enumerate(P.items()): y,x=divmod(i,W); al[y*C:y*C+C,x*C:x*C+C]=hexc(hx); om[y*C:y*C+C,x*C:x*C+C]=(1,ro,me)
    Image.fromarray((al*255+.5).astype('uint8')).save(f'{O}/t_pal.png'); Image.fromarray((om*255+.5).astype('uint8')).save(f'{O}/t_pal_orm.png')
if 'deck' in what:
    N=1536; r=np.random.default_rng(4); s=np.asarray(Image.open(f'{O}/oak.png').convert('L')).astype('f4')/255; s=s/s.mean(); s=s.T if s.shape[0]!=s.shape[1] else s; M=s.shape[0]; o=np.zeros((N,N,3),'f4'); ro=np.full((N,N),.5,'f4'); n=16; h=N//n; teak=hexc('#8a6a4c')
    var=0
    # the scan's grain runs along its longer correlation axis: make it run along x
    g=np.gradient(s); 
    if np.abs(g[1]).mean()>np.abs(g[0]).mean(): s=s.T
    for i in range(n):
        j=int(r.integers(0,N)); 
        for a,b in((0,N//2),(N//2,N)):
            y0=int(r.integers(0,M-h)); x0=int(r.integers(0,max(1,M-(b-a)))); t=np.resize(s[y0:y0+h],(h,M))[:,x0:x0+(b-a)]; c=teak*(1+r.uniform(-.17,.17))*(1+r.uniform(-.03,.03,3)); L=np.clip(1+(t-1)*2.0,.5,1.5)[...,None]*c; L=np.broadcast_to(L,(h,b-a,3)).copy(); L[:,:2]*=.35; q=np.minimum(np.arange(h),np.arange(h)[::-1]); L*=np.clip((q-1)/5,.10,1)[:,None,None]; o[i*h:i*h+h,a:b]=L; ro[i*h:i*h+h,a:b]=.46+r.uniform(-.04,.05)+(1-t)*.5
        o[i*h:i*h+h]=np.roll(o[i*h:i*h+h],j,1)
    Image.fromarray((np.clip(o,0,1)*255).astype('uint8')).save(f'{O}/deck.png'); Image.fromarray((np.stack([np.ones_like(ro),np.clip(ro,.25,.9),np.zeros_like(ro)],-1)*255).astype('uint8')).resize((512,512)).save(f'{O}/deck_orm.png')
if 'sky' in what:
    # equirect strip, elevations +52..-38 deg like the school backdrop. u = atan2(z,x)/2pi+.5, linear radiance
    W,H=4096,1024; S=2; w,h=W*S,H*S; ppd=w/360; R=np.random.default_rng(21); el=52-(np.arange(h)+.5)/h*90; E=el[:,None]
    hz=np.exp(-np.maximum(E,0)/9.); hz2=np.exp(-np.maximum(E,0)/3.2); img=(np.array([.014,.018,.062])*(1-hz[...,None]*.2)+hz[...,None]*np.array([.085,.060,.135])+hz2[...,None]*np.array([.15,.075,.055]))*np.ones((h,w,1)); img=img.astype('f4')
    x=np.arange(w); cl=nd.zoom(nd.gaussian_filter(R.standard_normal((h//8,w//8)),(3,22),mode=('nearest','wrap')),8,order=1); cl=np.clip(cl/cl.std()*.5+.35,0,1); img*=(1+.45*cl*hz[:, :])[...,None]
    # moon: matches the runtime moonlight direction
    az,me=np.arctan2(-.80,.52),33.; mx=(az/(2*np.pi)+.5)*w; my=(52-me)*ppd; yy,xx=np.mgrid[0:h,0:w]; d=np.hypot((xx-mx)*np.cos(np.radians(me)),yy-my)/ppd; img+=(np.exp(-d/1.6)*.35+np.exp(-d/6)*.07)[...,None]*np.array([.75,.85,1.15]); img+=(np.clip((.62-d)*ppd/2+.5,0,1)*3.0)[...,None]*np.array([1,.98,.92])
    haze=np.array([.17,.105,.150]); gy=lambda dist,z:(52-np.degrees(np.arctan2(z,dist)))*ppd
    G=-36.  # street level below the terrace
    img[E[:,0]<0]=haze*.24
    def tower(a0,dist,wid,ht,seed,kind):
        r=np.random.default_rng(seed); wa=np.degrees(wid/dist); x0=int(a0*ppd); x1=x0+max(4,int(wa*ppd)); y0=int(gy(dist,G+ht)); y1=min(h,int(gy(dist,G))); f=1-np.exp(-dist/900.); base=np.array([.030,.030,.046])*r.uniform(.6,1.5)*(1-f)+haze*f*.50; ys=np.arange(max(0,y0),y1); 
        if len(ys)<3: return
        X=np.arange(x0,x1)%w; gl=np.exp(-(y1-ys)/ (ppd*3))[:,None,None]*np.array([.10,.055,.030])*(1-f*.5); blk=np.ones((len(ys),len(X),3))*base+gl; blk[:, :max(1,len(X)//5)]*=.75
        fl=3.4/dist*57.3*ppd; cw=max(2.6 if kind else 3.6,1)*57.3/dist*ppd; nf=int(len(ys)/fl); nc=max(1,int(len(X)/cw)); p=r.uniform(.22,.55); warm=r.random()<.78
        for i in range(1,nf):
            row=r.random()<.05
            for c in range(nc):
                if r.random()<p or row:
                    a=int(i*fl+fl*.22); b=max(a+1,int(i*fl+fl*.82)); u=int(c*cw+cw*.16); v=max(u+1,int(c*cw+cw*.84)); q=(np.array([1,.60,.25]) if (warm and r.random()<.85) else np.array([.72,.86,1.0]))*r.choice([.35,.7,1.2,2.4],p=[.30,.35,.22,.13])*1.35*(1-f*.5); blk[a:b,u:v]=blk[a:b,u:v]*.3+q
        if kind and r.random()<.5: t=max(1,int(fl*.5)); blk[:t]=np.array([[1.2,.8,.45],[.5,.7,1.4],[1.3,.45,.8]][r.integers(0,3)])*(1-f*.4)
        img[ys[:,None],X[None,:]]=blk
        if ht>95: # aviation light
            c=X[len(X)//2]; img[max(0,y0-7):max(1,y0-1),max(0,c-3):c+3]=np.array([2.6,.22,.12])
    for lay,(n,d0,d1,h0,h1,w0,w1) in enumerate(((130,1500,2300,45,150,24,60),(95,650,1100,40,140,20,46),(52,230,420,16,42,18,40))):
        for i in range(n):
            a=(i+R.uniform(-.3,.3))*360/n; dist=R.uniform(d0,d1); ht=R.uniform(h0,h1)*(R.uniform(1,1.5) if R.random()<.15 else 1)
            tower(a%360,dist,R.uniform(w0,w1),ht,int(R.integers(1e9)),lay<2)
    # a few landmark towers on the -Z side, off centre so that they frame the sign and the table
    for a,dist,wid,ht in((233,520,34,170),(243,560,30,205),(252,600,40,150),(297,540,38,190),(306,600,30,160),(150,520,36,180),(30,560,34,170)): tower(a,dist,wid,ht,int(a*7),1)
    # trees and streets
    for i in range(330):
        a=R.uniform(0,w); dd=R.uniform(60,220); yb=gy(dd,G+R.uniform(4,9)); r_=R.uniform(2.,5.)*57.3/dd*ppd; y0,y1=int(max(0,yb-r_)),int(min(h,yb+r_*2)); 
        if y1<=y0: continue
        X=np.arange(int(a-r_),int(a+r_)); Y=np.arange(y0,y1); m=((X[None]-a)/r_)**2+((Y[:,None]-yb)/r_/1.5)**2<1; sub=img[Y[:,None],X[None]%w]; sub[m]=np.array([.016,.014,.022])*R.uniform(.7,1.5); img[Y[:,None],X[None]%w]=sub
    for k in range(1500):  # street lights and traffic
        dd=R.choice([95,130,180,260,420,700]); a=R.uniform(0,w); y=gy(dd,G+R.choice([1,7])); c=[np.array([1,.62,.28]),np.array([1,.95,.85]),np.array([1,.10,.05])][R.integers(0,3)]*R.uniform(1.5,7); q=int(max(1,110/dd*1.6)); y=int(y); 
        if y+q<h: img[y:y+q,(np.arange(int(a),int(a)+q))%w]=c
    img=img.reshape(H,S,W,S,3).mean((1,3))
    # lens bokeh: disc blur, energy stays, highlights become soft discs
    rad=3.4; k=int(rad)+1; yy,xx=np.mgrid[-k:k+1,-k:k+1]; D=np.clip(rad+.5-np.hypot(yy,xx),0,1); D/=D.sum(); hi=np.maximum(img-.6,0); lo=img-hi; ex=lambda q,ke:np.stack([nd.convolve(np.pad(q[...,i],((k,k),(0,0)),mode='edge'),ke,mode='wrap')[k:-k] for i in range(3)],-1)
    img=ex(lo,D)+ex(hi,D)*1.7; 
    for _ in range(260): yy=int(R.integers(4,int(34*W/360))); xx=int(R.integers(2,W-2)); a_=R.uniform(.04,.30)*np.array([.9,.95,1.1]); img[yy,xx]+=a_; img[yy,xx+1]+=a_*.45; img[yy+1,xx]+=a_*.45
    np.save(f'{O}/skyline.npy',img.astype('f4')); RNG=4.; e=np.clip(img/RNG,0,1); e=np.where(e<.0031308,e*12.92,1.055*e**(1/2.4)-.055)*255+np.random.default_rng(1).random(img.shape); Image.fromarray(np.clip(e,0,255).astype('uint8')).save(f'{PUB}/textures/env/skyline.webp',quality=94,method=6); print('sky',img.mean((0,1)),os.path.getsize(f'{PUB}/textures/env/skyline.webp')//1024,'KB')
