# python3 lm_post.py fill|encode A B C ...   irradiance = bake * pi, stored as sRGB(E/range)
import numpy as np,sys,json,os,subprocess
from scipy import ndimage as nd
from PIL import Image
H=os.path.dirname(os.path.abspath(__file__)); O=f'{H}/out'; P=f'{H}/../../public/textures/env'; J=f'{H}/../../src/world/lightmaps.json'
KS=float(os.environ.get('KSUN','1')); KK=float(os.environ.get('KSKY','1'))
def degrain(a,c):
    # OIDN leaves low-contrast grain beside window openings: flatten it where the smoothed light barely changes, keep every real edge and contact shadow
    ins=nd.distance_transform_edt(c); w=c.astype('f4')
    for sg in(3.0,5.0,7.0):
        b=np.maximum(nd.gaussian_filter(w,sg),1e-4); g=np.stack([nd.gaussian_filter(a[...,q]*w,sg)/b for q in range(3)],-1); L=g.mean(-1); l=a.mean(-1)
        gy,gx=np.gradient(L); gr=np.hypot(gx,gy)/(L+.03); df=nd.gaussian_filter(np.abs(l-L)*w,sg)/b/(L+.03)
        k=np.clip((.016-gr)/.008,0,1)*np.clip((.11-df)/.05,0,1)*np.clip((ins-1.5)/(sg*.8),0,1); a=a*(1-k[...,None])+g*k[...,None]
    return a.astype('f4')
for K in sys.argv[2:]:
    if sys.argv[1]=='fill':
        z=np.load(f'{O}/lm_{K}.npz'); a=(z['sun']*KS+z['sky']*KK)*np.pi; c=z['cov']; a=np.minimum(a,40); med=np.stack([nd.median_filter(a[...,q],3) for q in range(3)],-1); hot=(a.max(-1)>med.max(-1)*2.2+.05)&c&(nd.uniform_filter(c.astype('f4'),3)>.99); a[hot]=med[hot]
        w=c.astype('f4'); f=a*w[...,None]; out=a.copy(); done=c.copy()
        for sg in (1.5,4,12,40,120):
            b=nd.gaussian_filter(w,sg,mode='nearest'); m=(~done)&(b>.02); g=np.stack([nd.gaussian_filter(f[...,q],sg,mode='nearest') for q in range(3)],-1); out[m]=(g/np.maximum(b,1e-6)[...,None])[m]; done|=m
        out[~done]=a[c].mean(0); np.save(f'{O}/lmf_{K}.npy',out.astype('f4'))
    else:
        a=np.load(f'{O}/lmd_{K}.npy'); a=np.nan_to_num(np.clip(a,0,None)).copy(); c=np.load(f'{O}/lm_{K}.npz')['cov']; dst,i=nd.distance_transform_edt(~c,return_indices=True); n=(dst>0)&(dst<7); a[n]=a[i[0][n],i[1][n]]; a=degrain(a,c); r=min(float(np.percentile(a.max(-1),99.95)),9.); x=np.clip(a/r,0,1); e=np.where(x<.0031308,x*12.92,1.055*x**(1/2.4)-.055)
        rng=np.random.default_rng(0); im=Image.fromarray(np.clip(e*255+rng.random(e.shape[:2]+(1,)),0,255).astype('uint8')); im.save(f'{O}/lm_{K}.png'); subprocess.run(['cwebp','-quiet','-q','92','-sharp_yuv','-m','6',f'{O}/lm_{K}.png','-o',f'{P}/lm_{K}.webp'],check=True)
        d=json.load(open(J)) if os.path.exists(J) else {}; d[K]=round(r,4); json.dump(d,open(J,'w'),indent=1); print(K,'range',r,'mean',a.mean(),os.path.getsize(f'{P}/lm_{K}.webp')//1024,'KB')
