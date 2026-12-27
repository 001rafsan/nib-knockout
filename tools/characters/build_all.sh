#!/bin/bash
# build_all.sh [ids...] : Blender build + export, then WebP/meshopt. Picks up assets-src/build/hair/{id}.blend when present (else the pack's placeholder hair).
# Textures are only baked when missing; force with  python3 tools/characters/bake_skin.py id   /   python3 tools/characters/bake_cloth.py [name]
cd "$(dirname "$0")/../.." || exit 1; source tools/blender-env.sh
IDS=("$@"); [ ${#IDS[@]} -eq 0 ] && IDS=(player arjun kabir zoya ishaan rhea ananya dev meher vihaan tara teacher papa harman rohan aarav naina ishita pihu)
for i in "${IDS[@]}"; do [ -f assets-src/build/skins/${i}_albedo.png ] || (cd tools/characters && python3 bake_skin.py $i); done
[ -f assets-src/build/cloth/ao_suit_m.npy ] || blender_run tools/characters/bake_ao.py > /dev/null 2>&1
[ -f assets-src/build/cloth/kurta_albedo.png ] || (cd tools/characters && python3 bake_cloth.py)
L=$(IFS=,; echo "${IDS[*]}"); blender_run tools/characters/build_char.py -- "$L" save 2>&1 | grep -E "^(TRIS|HAIR|ARMHOLE|COLLAR|SEAL|LOOSE|BODY|HEM|FIT|STATURE|EXPORTED|Error|Traceback|.*Error:)"
node tools/characters/optimize.mjs "${IDS[@]}"
