#!/bin/bash
# tools/ui/shots.sh WxH screen... : screenshots plus an overflow report. T=ms wait, Q="&bg=dark" extra query, X=suffix
cd "$(dirname "$0")/../.."; export SZ=$1 T Q X; shift; mkdir -p tools/ui/out
printf '%s\n' "$@" | xargs -P 3 -I{} bash -c 'r=$(node tools/shot.mjs "/tools/ui/test.html?screen={}$Q" "tools/ui/out/{}_$SZ$X.png" --w ${SZ%x*} --h ${SZ#*x} --ready "window.ready" --wait ${T:-4200} --eval "overflow()"); echo "{}: $r"'
f=(); for s in "$@"; do f+=("tools/ui/out/${s}_$SZ$X.png"); done; [ -n "$SHEET" ] && python3 tools/ui/sheet.py "tools/ui/out/sheet_$SZ$X.png" ${COLS:-2} "${f[@]}"; true
