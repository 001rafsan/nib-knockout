#!/bin/zsh
# tools/run.sh <name> <query> <ms,...> [cols] : self-playing capture -> <scratch>/<name>.jpg plus the bot's log
cd "$(dirname "$0")/.."; for f in src/*/*.js src/main.js; do node --check $f || exit 9; done; S=${SCRATCH:-/tmp}; n=$1; d=$(mktemp -d); c=${4:-2}; k=$(echo $3 | tr ',' '\n' | wc -l)
node tools/shot.mjs "/?$2" $d/s.jpg --timeout 114000 --snap --ready "window.__ready" --shots "$3" --eval "0" 2>&1 | cut -c1-260 | grep -v 'eval>' | sort | uniq -c | head -8
ffmpeg -v error -y -pattern_type glob -i "$d/s_?.jpg" -vf "scale=$((1640/c)):-1,tile=${c}x$(( (k + c - 1) / c )):padding=4" -frames:v 1 -update 1 $S/$n.jpg; rm -r $d
