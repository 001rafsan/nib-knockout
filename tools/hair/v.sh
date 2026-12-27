#!/bin/zsh
# dev loop: v.sh id styles [query] [w h] -> build only those styles on the head + three.js contact shot
cd "${0:A:h}/../.."; source tools/blender-env.sh; id=$1; st=$2; q=$3
[[ -z $NOBUILD ]] && { blender_run $PWD/tools/hair/build.py -- $id ${st:+--only} $st --glb ${=DEV} 2>&1 | grep -E "TRIS|Error|error|Traceback|File|HEAD" }
node tools/shot.mjs "/tools/hair/test.html?f=$id&$q" tools/hair/out/${OUTN:-v}.png --w ${4:-1600} --h ${5:-560} --ready "window.__ready" --wait 300
