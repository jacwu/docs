#!/usr/bin/env bash
# Optional offline asset rebuild from the companion Blender project.
# The web app itself can always be rebuilt with npm ci && npm run build.
set -euo pipefail
cd "$(dirname "$0")/.."
export MASTER="${MASTER:-../../blender-python-courtyard-walk/project}"
scene="$MASTER/Limonaia_rebuilt_master.blend"
if [ ! -f "$scene" ] && [ -f "$MASTER/Limonaia.blend" ]; then
  scene="$MASTER/Limonaia.blend"
fi
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
PY="${PY:-python3}"
LIB="${EMBREE_LIB:-$(dirname "$BLENDER")/../Resources/lib}"
CXX="${CXX:-clang++}"
if [ ! -f "$scene" ] || [ ! -d "$MASTER/assets" ] || [ ! -f "$MASTER/src/walk.py" ]; then
  echo "Blender 输入不完整。请先按上一篇文章的工程说明重建 master 场景，或将 MASTER 指向含有 .blend、assets/ 和 src/walk.py 的工程目录。" >&2
  echo "当前场景路径为 $scene" >&2
  exit 1
fi
echo "Blender 输入文件为 $scene"
"$PY" -c 'import cv2,numpy,scipy'
mkdir -p build
"$CXX" -std=c++17 -O3 -ffast-math "-Wl,-rpath,$LIB" "-L$LIB" -lembree4 pipeline/light.cpp -o build/light
read_master(){
  "$BLENDER" -b --factory-startup --disable-autoexec "$scene" --python-exit-code 1 -P "$1"
}
read_master pipeline/export.py
node pipeline/optimize.mjs
"$PY" pipeline/textures.py
read_master pipeline/actor.py
"$PY" pipeline/world.py
"$PY" pipeline/navigation.py
nice -n 10 build/light "${SPP:-196}" "${VERTEX_SPP:-158}" "${BOUNCES:-5}"
"$PY" pipeline/prepare.py
node pipeline/glb.mjs
"$PY" pipeline/site-assets.py
node build.mjs
