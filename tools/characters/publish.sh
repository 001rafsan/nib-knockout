#!/bin/bash
# publish.sh [ids...] : checked swap of assets-src/build/stage/*.glb into the live game (copy to a temp name, then rename)
# stage a build first with  CHAR_OUT=assets-src/build/stage tools/characters/build_all.sh [ids...]
cd "$(dirname "$0")/../.." || exit 1; IDS=("$@"); [ ${#IDS[@]} -eq 0 ] && IDS=($(cd assets-src/build/stage && ls *.glb | sed 's/.glb//'))
for i in "${IDS[@]}"; do cp "assets-src/build/stage/$i.glb" "public/models/characters/$i.glb.tmp" && mv "public/models/characters/$i.glb.tmp" "public/models/characters/$i.glb" && echo "published $i"; done
