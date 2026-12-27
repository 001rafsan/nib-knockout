#!/bin/zsh
# tools/environment/terrace.sh [tex|geo|bake|enc|probe|glb]...
set -e; cd "$(dirname "$0")/../.."; source tools/blender-env.sh; T=tools/environment; O=$T/out
for s in "$@"; do case $s in
tex) node tools/shot.mjs "/tools/environment/art/terrace.html" $O/tart.png --w 1024 --h 1024 --ready "window.__ready"; python3 $T/terrace_tex.py;;
geo) blender_run $T/terrace.py 2>&1 | grep -E "Error|TOTAL|PACK" | grep -v mpfb || true;;
bake) blender_run $T/terrace_bake.py -- bake ${SZ:-2048} ${SMP:-128} 2>&1 | grep -E "Error|BAKE" || true;;
enc) python3 $T/lm_post.py fill T; blender_run $T/denoise.py -- T 2>&1 | grep -E "Error|DENOISE" || true; python3 $T/lm_post.py encode T;;
probe) blender_run $T/terrace_bake.py -- probe 0 ${SMP:-256} 2>&1 | grep -E "Error|PROBE" || true; python3 $T/probe_post.py terrace;;
glb) blender_run $T/export.py -- terrace 2>&1 | grep -E "Error|EXPORTED" || true; npx gltf-transform webp $O/terrace_raw.glb $O/t1.glb --quality 84 >/dev/null; npx gltf-transform meshopt $O/t1.glb public/models/terrace.glb --level medium --quantize-position 16 --quantize-texcoord 14 --quantize-normal 10 >/dev/null; ls -la public/models/terrace.glb;;
esac; done
