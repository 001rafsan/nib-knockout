"""crop.py in.png x y w h scale out.png"""
import sys; from PIL import Image; a=sys.argv; x,y,w,h=map(int,a[2:6]); Image.open(a[1]).convert('RGB').crop((x,y,x+w,y+h)).resize((int(w*float(a[6])),int(h*float(a[6]))),Image.LANCZOS).save(a[7])
