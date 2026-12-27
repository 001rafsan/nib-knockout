#!/bin/zsh
# close-ups as the story shoots them (26 degrees, 0.9 m): close.sh id out   front and three quarters, plain dark, bright and room background, last row from slightly above
cd "${0:A:h}/../.."; O=tools/hair/out; [[ -n $NEW ]] && NEW=1 tools/hair/look.sh $1 "views=front" 1 1 80 _x; for b in "bg=6b7078" "bg=eef1f4" "el=20"; do NEW= USE=1 tools/hair/look.sh $1 "views=front,q,ql&d=.9&fov=26&dy=-.03&$b" 3 1 ${3:-640} _c${b[1,5]//=/} ; done
python3 - $O $2 <<'P'
import sys; from PIL import Image
I=[Image.open(f'{sys.argv[1]}/_c{n}.png').convert('RGB') for n in ('bg6b','bgee','el20')]; S=Image.new('RGB',(I[0].width,sum(i.height for i in I))); y=0
for i in I: S.paste(i,(0,y)); y+=i.height
S.save(f'{sys.argv[1]}/{sys.argv[2]}.png')
P
