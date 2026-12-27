# python3 tools/pens/sheet.py out.png cols a.png b.png ...   contact sheet for quick review
import sys; from PIL import Image
o, c, f = sys.argv[1], int(sys.argv[2]), sys.argv[3:]; im = [Image.open(x).convert('RGB') for x in f]; w, h = im[0].size; r = -(-len(im) // c); s = Image.new('RGB', (w * c, h * r))
for i, x in enumerate(im): s.paste(x, (i % c * w, i // c * h))
s.thumbnail((2000, 2000)); s.save(o)
