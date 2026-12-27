#!/bin/zsh
# Hair + eyewear: tools/hair/build.sh [id...]   (default: everyone; GLB=1 also writes tools/hair/out/{id}.glb for test.html, ATLAS=1 repaints the strand atlas)
# in:  assets-src/build/heads/{id}.blend   out: assets-src/build/hair/{id}.blend + assets-src/build/hair/tex/*.png
setopt pipefail; cd "${0:A:h}/../.."; source tools/blender-env.sh; T=assets-src/build/hair/tex; L=tools/hair/out; mkdir -p $T $L; fail=0
[[ -n $ATLAS || ! -f $T/hair_atlas_albedo.png || ! -f $T/hair_cap.png ]] && { python3 -W ignore tools/hair/atlas.py $T $L/atlas_preview.png || exit 1 }
ids=($@); (( $#ids )) || ids=(player arjun kabir ishaan dev vihaan zoya rhea ananya meher tara teacher)
for i in $ids; do
  rm -f $L/$i.ok; blender_run $PWD/tools/hair/build.py -- $i ${GLB:+--glb} > $L/$i.log 2>&1
  grep -E "^TRIS|^glasses|DEV HEAD|Error" $L/$i.log | sed "s/^/$i: /"; grep -q "^SAVED" $L/$i.log || { echo "$i: FAILED, see $L/$i.log"; fail=1 }
done; exit $fail
