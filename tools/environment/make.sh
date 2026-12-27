#!/bin/zsh
# tools/environment/make.sh [geo|bake|probe|glb]...   run from the project root
set -e; cd "$(dirname "$0")/../.."; source tools/blender-env.sh; T=tools/environment; O=$T/out
f(){ grep -vE "mpfb|Deprecation|use_nodes|^$|Blender quit|Read blend|Saved:|Fra:|INFO" || true }
for s in "$@"; do case $s in
geo) blender_run $T/build.py 2>&1 | f | grep -E "Error|TOTAL|line" || true; blender_run $T/uv.py 2>&1 | f | grep -E "Error|ATLAS|line " || true;;
bake) for k in ${=ATL:-A E B C D}; do blender_run $T/bake.py -- $k ${SZ:-2048} ${SMP:-192} 2>&1 | grep -E "Error|BAKE" | grep -v pip || true; done; python3 $T/lm_post.py fill ${=ATL:-A E B C D}; blender_run $T/denoise.py -- ${=ATL:-A E B C D} 2>&1 | grep -E "Error|DENOISE" || true; python3 $T/lm_post.py encode ${=ATL:-A E B C D};;
enc) python3 $T/lm_post.py fill ${=ATL:-A E B C D}; blender_run $T/denoise.py -- ${=ATL:-A E B C D} 2>&1 | grep -E "Error|DENOISE" || true; python3 $T/lm_post.py encode ${=ATL:-A E B C D};;
probe) blender_run $T/probe.py 2>&1 | grep -E "Error|PROBE" || true; python3 $T/probe_post.py;;
glb) blender_run $T/export.py 2>&1 | grep -E "Error|EXPORTED" || true; npx gltf-transform webp $O/school_raw.glb $O/s1.glb --quality 86 >/dev/null; npx gltf-transform meshopt $O/s1.glb public/models/school.glb --level medium --quantize-position 16 --quantize-texcoord 14 --quantize-normal 10 >/dev/null; ls -la public/models/school.glb;;
esac; done
