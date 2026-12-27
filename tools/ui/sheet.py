# python3 tools/ui/sheet.py out.png cols file... : contact sheet for reviewing screenshots
import sys
from PIL import Image
o,c,*f=sys.argv[1:];c=int(c);im=[Image.open(x).convert('RGB') for x in f];w=1900//c;h=max(int(i.height*w/i.width) for i in im)
s=Image.new('RGB',(w*c+4*(c-1),(h+4)*-(-len(im)//c)))
for n,i in enumerate(im): s.paste(i.resize((w,int(i.height*w/i.width)),Image.LANCZOS),((n%c)*(w+4),(n//c)*(h+4)))
s.save(o)
