import numpy as np,os
from PIL import Image
from scipy import ndimage as nd
H=os.path.dirname(os.path.abspath(__file__)); O=f'{H}/out'; P=f'{H}/../../public'
def hdr(a,p):
    a=np.maximum(a,1e-9); m=a.max(-1); e=np.ceil(np.log2(m)); s=(256/2.0**e)[...,None]; b=np.zeros(a.shape[:2]+(4,),'uint8'); b[...,:3]=np.clip(a*s,0,255); b[...,3]=np.clip(e+128,0,255); h,w=m.shape
    with open(p,'wb') as f:
        f.write(f'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {h} +X {w}\n'.encode())
        for r in b: # new-style RLE header with literal runs
            f.write(bytes((2,2,w>>8,w&255)))
            for c in range(4):
                for i in range(0,w,128): q=r[i:i+128,c].tobytes(); f.write(bytes((len(q),))+q)
import sys
if 'terrace' in sys.argv: a=np.minimum(np.load(f'{O}/probe_terrace.npy'),40); a=np.stack([nd.zoom(a[...,i],.5,order=1) for i in range(3)],-1); hdr(a,f'{P}/hdri/env_terrace.hdr'); sys.exit()
for n in('classroom','corridor','door'):
    a=np.load(f'{O}/probe_{n}.npy'); a=np.minimum(a,60); hdr(a,f'{P}/hdri/env_{n}.hdr')
# backdrop: crop the panorama to elevations -38..+52 deg, softened, stored as sRGB(L/6)
a=np.load(f'{O}/exterior.npy').astype('f4'); h=a.shape[0]; y0=int(h*(90-52)/180); y1=int(h*(90+38)/180); a=a[y0:y1]; a=np.stack([nd.gaussian_filter1d(nd.gaussian_filter1d(a[...,i],1.1,axis=0),1.1,axis=1,mode='wrap') for i in range(3)],-1)
x=np.clip(a/6,0,1); e=np.where(x<.0031308,x*12.92,1.055*x**(1/2.4)-.055); e=e*255+np.random.default_rng(1).random(e.shape); Image.fromarray(np.clip(e,0,255).astype('uint8')).save(f'{P}/textures/env/exterior.webp',quality=88,method=6); print('backdrop',a.shape,y0/h,y1/h,os.path.getsize(f'{P}/textures/env/exterior.webp')//1024,'KB')
