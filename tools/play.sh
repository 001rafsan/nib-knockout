#!/bin/zsh
# tools/play.sh <query> <seconds> : headless self-play at speed, prints the bot log
cd "$(dirname "$0")/.."; for f in src/*/*.js src/main.js; do node --check $f || exit 9; done; node tools/shot.mjs "/?$1" ${SCRATCH:-/tmp}/play_$$.jpg --timeout 85000 --w 640 --h 400 --snap --ready "window.__ready" --wait $(( $2 * 1000 )) --eval "(window.__log||[]).join('\n')" 2>&1 | sed 's/\\n/\n/g' | cut -c1-170
