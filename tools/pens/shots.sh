#!/bin/zsh
# tools/pens/shots.sh "name|query" ...   renders bench views into tools/pens/out, three at a time
cd "$(dirname $0)/../.." ; n=0
for a in "$@"; do node tools/shot.mjs "/tools/pens/test.html?${a#*|}" "tools/pens/out/${a%%|*}.png" --ready window.__ready --wait 400 & n=$((n+1)); [ $((n%3)) = 0 ] && wait; done; wait
