import numpy as np,sys
from PIL import Image
a=np.load(sys.argv[1]).astype('f4')*float(sys.argv[3]); a=a*(2.51*a+.03)/(a*(2.43*a+.59)+.14); a=np.clip(a,0,1)**(1/2.2); im=Image.fromarray((a*255).astype('uint8')); im=im.crop((0,int(im.height*.28),im.width,int(im.height*.72))) if len(sys.argv)>4 else im; im.thumbnail((2000,2000)); im.save(sys.argv[2])
