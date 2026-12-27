import sys
from PIL import Image, ImageDraw
# sheet.py out cols WxH files...
out, cols, wh = sys.argv[1], int(sys.argv[2]), sys.argv[3]; w, h = map(int, wh.split('x')); fs = sys.argv[4:]
im = Image.new('RGB', (cols * w, -(-len(fs) // cols) * h)); d = ImageDraw.Draw(im)
for i, f in enumerate(fs):
    try: a = Image.open(f).convert('RGB').resize((w, h), Image.LANCZOS)
    except Exception as e: print(e); continue
    im.paste(a, (i % cols * w, i // cols * h)); d.text((i % cols * w + 4, i // cols * h + 4), f.split('/')[-1][:-4], fill=(255, 255, 0))
im.save(out, quality=92)
