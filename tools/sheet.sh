#!/bin/zsh
# tools/sheet.sh <out.jpg> <at> <ms,ms,...> [extra shot.mjs args]  -> contact sheet of one scene
cd "$(dirname "$0")/.."; for f in src/*/*.js src/main.js; do node --check $f || exit 9; done; o=$1 at=$2 sh=$3; shift 3; d=$(mktemp -d)
node tools/shot.mjs "/?at=$at" $d/s.jpg --timeout 90000 --ready "window.__ready" --shots "$sh" "$@" 2>&1 | cut -c1-400 | sort | uniq -c | head -14
ffmpeg -v error -y -pattern_type glob -i "$d/s_*.jpg" -vf "scale=820:-1,tile=2x$(( ($(echo $sh | tr ',' '\n' | wc -l) + 1) / 2 )):padding=4" -frames:v 1 -update 1 $o; rm -r $d
