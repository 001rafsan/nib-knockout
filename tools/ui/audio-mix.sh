#!/bin/bash
# tools/ui/audio-mix.sh "check('title',10,{track:'title'})" ... : full signal path through OfflineAudioContext. Uses a page without the Vite client, so other edits cannot reload it.
cd "$(dirname "$0")/../.."; a=(--eval "window.__pfNoWarm=1, import('/tools/ui/audio-lib.js').then(()=>'loaded')"); for x in "$@"; do a+=(--eval "$x"); done
node tools/shot.mjs /package.json tools/ui/out/x.png --wait 100 --timeout ${T:-280000} "${a[@]}"
