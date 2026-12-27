#!/bin/zsh
# tools/animation/sheet.sh out.png "clip:frames:views:zoom" ...   one row per clip+view
cd "$(dirname "$0")/../.."; out="$1"; shift; W="${ANIM_WORK:-$PWD/tools/animation/work}"; source tools/blender-env.sh; rm -rf "$W/fr"
blender_run tools/animation/sheet_render.py -- "$W" "$@" 2>&1 | grep -E "SHEET|Error|error|line" > "$W/sheet.log"; grep -E "rror|line" "$W/sheet.log"
python3 - "$W" "$out" <<'P'
import sys,ast,re
from PIL import Image,ImageDraw
W,out=sys.argv[1:3]; rows=[]
for l in open(W+'/sheet.log'):
    m=re.match(r"SHEET (\S+) (\S+) (\S*) ?\[(.*)\]",l)
    if m:
        for v in m[2]: rows.append((m[1],v,m[3],[int(re.sub(r'\D','',x.replace('int64',''))) for x in m[4].split(',')]))
w,h=300,420; n=max(len(r[3]) for r in rows); k=min(1,1900/(n*w)); S=Image.new('RGB',(n*w,len(rows)*h))
for j,(c,v,z,fr) in enumerate(rows):
    for i,f in enumerate(fr):
        im=Image.open(f'{W}/fr/{c}_{v}{z}_{f:04d}.png').convert('RGB'); ImageDraw.Draw(im).text((6,4),f'{c} {v} {f}',fill=(255,255,0)); S.paste(im,(i*w,j*h))
S.resize((int(S.width*k),int(S.height*k)),Image.LANCZOS).save(out)
P
