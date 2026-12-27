#!/bin/zsh
# in-game look: look.sh ids "query" cols rows cell out   (NEW=1: build hair for the ids first and show it unbuilt)
cd "${0:A:h}/../.."; source tools/blender-env.sh; C=${5:-900}; o=tools/hair/out/${6:-look}.png
[[ -n $NEW ]] && for i in ${(s:,:)1}; do blender_run $PWD/tools/hair/build.py -- $i ${ONLY:+--only} $ONLY --look 2>&1 | grep -E "TRIS|^Error|Traceback|File .*hair|Error:|DEV"; done
node tools/shot.mjs "/tools/hair/look.html?f=$1&cell=$C${NEW:+&new=1}${USE:+&new=1}&$2" $o --w $(( C*$3 )) --h $(( C*$4 )) --ready "window.__ready" --wait 100 --timeout 90000
