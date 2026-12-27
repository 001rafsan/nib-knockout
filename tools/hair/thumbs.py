import glob,sys,os
from PIL import Image,ImageDraw
D='assets-src/blender-profile/extensions/.user/user_default/mpfb/data/hair'
fs=sorted(glob.glob(D+'/*/*.thumb')); W=200
im=Image.new('RGB',(W*8,(W+16)*((len(fs)+7)//8)),'white'); d=ImageDraw.Draw(im)
for i,f in enumerate(fs):
    t=Image.open(f).convert('RGB').resize((W,W)); x,y=i%8*W,i//8*(W+16); im.paste(t,(x,y)); d.text((x+2,y+W+2),os.path.basename(f)[:32],fill='black')
im.save('tools/hair/out/thumbs.png')
