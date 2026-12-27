#!/bin/zsh
# forehead height, side width and temple coverage from rendered pixels: measure.sh ids   (NEW=1 builds and measures the unbuilt hair)
cd "${0:A:h}/../.."; source tools/blender-env.sh; [[ -n $NEW ]] && for i in ${(s:,:)1}; do blender_run $PWD/tools/hair/build.py -- $i --look 2>&1 | grep -E "TRIS hair|^Error|Error:"; done
node tools/shot.mjs "/tools/hair/look.html?f=$1&cell=200&views=front&measure=1${NEW:+&new=1}${USE:+&new=1}" tools/hair/out/measure.png --w 200 --h 200 --ready "window.__ready" --wait 50 --timeout 110000 --eval "JSON.stringify(window.__m)" | sed 's/\\//g; s/},/},\n/g'
