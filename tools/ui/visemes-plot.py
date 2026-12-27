# python3 tools/ui/visemes-plot.py align_x.json out.png : waveform, hiss, phonemes and mouth shapes on one time line
import json, sys
from PIL import Image, ImageDraw, ImageFont
d = json.load(open(sys.argv[1])); T = len(d['F']) / 100; W, H = 1900, 620; k = (W - 90) / T; X = lambda t: 80 + t * k
im = Image.new('RGB', (W, H), 'white'); g = ImageDraw.Draw(im); f = ImageFont.truetype('/System/Library/Fonts/Kohinoor.ttc', 15); s = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 12)
g.text((80, 6), d['text'], fill='black', font=f); m = max(d['x'])
for i, v in enumerate(d['x']): x = X(i * .005); g.line([x, 100 - 60 * v / m, x, 100 + 60 * v / m], fill='#334')
for i, v in enumerate(d['F']): x = X(i * .01); h = max(0, min(1, (v[1] + 10) / 50)); g.line([x, 215, x, 215 - 45 * h], fill='#c43'); e = max(0, 1 + v[0] / 45); g.line([x, 270, x, 270 - 45 * e], fill='#48a')
g.text((4, 190), 'hiss', fill='#c43', font=s); g.text((4, 245), 'loud', fill='#48a', font=s)
for a, b, p, w, first in d['segs']:
    g.line([X(a), 40, X(a), 320], fill='#c22' if first else '#ddd'); g.text((X(a) + 1, 278 + (int(a * 100) % 2) * 14), p if p != 'sil' else '-', fill='#000', font=s)
    if first: g.text((X(a) + 2, 306), d['words'][w], fill='#c22', font=f)
col = ['#bbb', '#d33', '#e80', '#a80', '#786', '#2a9', '#07a', '#e3a', '#83d', '#46f', '#125']
for i, (t, v, w) in enumerate(d['keys']):
    e = d['keys'][i + 1][0] if i + 1 < len(d['keys']) else T; y = 345 + v * 24; g.rectangle([X(t), y + 20 - 20 * w, X(e) - 1, y + 20], fill=col[v])
for i, n in enumerate(d['names']): g.text((40, 348 + i * 24), n, fill='#333', font=s)
im.save(sys.argv[2])
