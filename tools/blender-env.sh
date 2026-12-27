# Isolated Blender profile for this project. Usage: source tools/blender-env.sh; blender_run script.py -- args
_here="$(cd "$(dirname "${BASH_SOURCE[0]:-${(%):-%x}}")" && pwd)"
export BLENDER_USER_RESOURCES="$_here/../assets-src/blender-profile"
mkdir -p "$BLENDER_USER_RESOURCES"
blender_run(){ local s="$1"; shift; /Applications/Blender.app/Contents/MacOS/Blender --background --python-exit-code 1 --python "$s" "$@"; }
