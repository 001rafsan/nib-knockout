# System python3 (numpy, scipy, PIL). Procedural textures into tools/environment/out.
import numpy as np, json, os
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree
O=os.path.join(os.path.dirname(os.path.abspath(__file__)),'out'); T=os.path.join(O,'../../../assets-src/textures')
rng=np.random.default_rng(5); N=2048
def save(a,n): Image.fromarray(np.clip(a*255+rng.random(a.shape[:2]+(1,))*.99 if a.ndim==3 else a*255,0,255).astype('uint8')).save(f'{O}/{n}')
def noise(n,s,seed): 
    r=np.random.default_rng(seed).standard_normal((n,n)); r=nd.gaussian_filter(r,s,mode='wrap'); return (r-r.mean())/r.std()
def hexc(h): return np.array([int(h[i:i+2],16)/255 for i in (1,3,5)])
# terrazzo: 2.4 m tile, four 1.2 m slabs
yy,xx=np.mgrid[0:N,0:N].astype('f4'); jx=noise(N,7,1)*3.2+noise(N,2.2,8)*1.1; jy=noise(N,7,2)*3.2+noise(N,2.2,9)*1.1
base=hexc('#d3cbbf')*(1+noise(N,60,3)[...,None]*.012+noise(N,1.2,4)[...,None]*.014)
img=base.copy(); q=np.stack([(yy+jy)%N,(xx+jx)%N],-1).reshape(-1,2)
chips=[('#efe9de',.30),('#b7a894',.18),('#8f8579',.13),('#a98767',.10),('#5d5751',.08),('#c9b59b',.16),('#7d6a5a',.05)]
cw=np.array([c[1] for c in chips]);cw/=cw.sum(); cc=np.array([hexc(c[0]) for c in chips])
for cnt,rmin,rmax in ((2600,5,13),(16000,2.2,5.5),(60000,.9,2.2)):
    p=rng.random((cnt,2))*N; r=rmin+(rmax-rmin)*rng.random(cnt)**2; t=cKDTree(p,boxsize=N); d,i=t.query(q%N,k=1,workers=-1)
    col=cc[rng.choice(len(chips),cnt,p=cw)]*(1+rng.standard_normal((cnt,1))*.05); a=np.clip((r[i]-d)*1.1+.5,0,1).reshape(N,N,1)*.92
    img=img*(1-a)+col[i].reshape(N,N,3)*a
slab=np.array([[1,.985],[.975,1.01]])[(yy//1024).astype(int),(xx//1024).astype(int)][...,None]; img=img*slab
dj=np.minimum(np.minimum(xx%1024,1024-xx%1024),np.minimum(yy%1024,1024-yy%1024)); j=np.clip(2.0-dj,0,1)[...,None]
img=img*(1-j)+hexc('#8d8171')*j
save(np.clip(img,0,1),'terrazzo.png')
rough=.27+noise(N,40,6)*.022+noise(N,9,7)*.012; rough=rough*(1-j[...,0])+.6*j[...,0]
orm=np.stack([np.ones((N,N)),np.clip(rough,.12,1),np.zeros((N,N))],-1); Image.fromarray((orm*255).astype('uint8')).resize((1024,1024)).save(f'{O}/terrazzo_orm.png')
# acoustic ceiling 1.2 m, 0.6 tiles
M=1024; h=noise(M,1.1,11)*.012+noise(M,14,12)*.004; c=np.ones((M,M,3))*hexc('#eceae4'); c=c*(1+h[...,None]); p=rng.random((9000,2))*M
y,x=np.mgrid[0:M,0:M]; d,_=cKDTree(p,boxsize=M).query(np.stack([y,x],-1).reshape(-1,2),workers=-1); a=np.clip(1.5-d.reshape(M,M),0,1)[...,None]*.16; c*=1-a
e=np.minimum(np.minimum(x%512,512-x%512),np.minimum(y%512,512-y%512)); g=np.clip(4-e,0,1)[...,None]; c=c*(1-g*.38); save(np.clip(c,0,1),'ceiling.png')
# plaster normal (roller texture), 1.0 m
M=512; h=noise(M,1.6,21)*.5+noise(M,4,22)*.7; dy,dx=np.gradient(h); s=.05; n=np.stack([-dx*s,dy*s,np.ones_like(h)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); save(n*.5+.5,'plaster_n.png')
# palette 16x8 cells (albedo, ORM)
PAL=json.load(open(os.path.join(O,'../palette.json'))); W,H,C=16,8,32; al=np.zeros((H*C,W*C,3)); om=np.zeros((H*C,W*C,3)); om[...,0]=1
for i,(k,(hx,ro,me)) in enumerate(PAL.items()):
    yi,xi=divmod(i,W); al[yi*C:yi*C+C,xi*C:xi*C+C]=hexc(hx); om[yi*C:yi*C+C,xi*C:xi*C+C]=(1,ro,me)
Image.fromarray((al*255+.5).astype('uint8')).save(f'{O}/pal.png'); Image.fromarray((om*255+.5).astype('uint8')).save(f'{O}/pal_orm.png')
# decals RGBA
m=np.asarray(Image.open(f'{O}/decal_mask.png').convert('L')); rgb=np.zeros(m.shape+(4,),'uint8'); rgb[...,:3]=255; rgb[...,3]=m; Image.fromarray(rgb).save(f'{O}/decal.png')
# oak: lighter, warmer, calmer version of the scan (1 m)
o=np.asarray(Image.open(f'{T}/oak_veneer_04_diff_2k.jpg').convert('RGB')).astype('f4')/255; mean=o.mean((0,1)); g=(o@np.array([.3,.59,.11]))[...,None]; g=g/g.mean(); o=hexc('#c0a47c')*(1+(g-1)*1.35)+(o-mean)*.35; Image.fromarray((np.clip(o,0,1)*255).astype('uint8')).save(f'{O}/oak.png')
r=np.asarray(Image.open(f'{T}/oak_veneer_04_rough_2k.jpg').convert('L')).astype('f4')/255; r=np.clip(.46+(r-r.mean())*.8,.2,.9); orm=np.stack([np.ones_like(r),r,np.zeros_like(r)],-1); Image.fromarray((orm*255).astype('uint8')).resize((1024,1024)).save(f'{O}/oak_orm.png')
Image.open(f'{T}/oak_veneer_04_nor_gl_2k.jpg').resize((1024,1024)).save(f'{O}/oak_n.png')
l=np.asarray(Image.open(f'{T}/rough_linen_diff_1k.jpg').convert('L')).astype('f4')/255; l=l/l.mean(); Image.fromarray((np.clip(l[...,None]*hexc('#b9b1a4'),0,1)*255).astype('uint8')).save(f'{O}/linen.png'); Image.open(f'{T}/rough_linen_nor_gl_1k.jpg').save(f'{O}/linen_n.png')
# leaf atlas: left money-plant gradient, right neem/tulsi tone
M=256; v=np.linspace(-1,1,M); X,Y=np.meshgrid(v,np.linspace(0,1,M)); vein=np.clip(1-abs(X)*26,0,1)*.5+np.clip(1-abs(((Y*7-abs(X)*2.2)%1)-.5)*9,0,1)*.16
def leaf(a,b): return hexc(a)*(1-Y[...,None])+hexc(b)*Y[...,None]
L=leaf('#2f5a2a','#5b8a3a'); L=L*(1-vein[...,None]*.6)+hexc('#a9c37a')*vein[...,None]*.6; var=np.clip(noise(M,9,31)-.9,0,1)[...,None]; L=L*(1-var*.6)+hexc('#c9d48a')*var*.6
R=leaf('#24481f','#3f6e2c'); R=R*(1-vein[...,None]*.4)+hexc('#7a9a55')*vein[...,None]*.4; save(np.concatenate([L,R],1),'leaf.png')
print('ok')
