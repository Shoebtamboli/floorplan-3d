#!/bin/bash
#
# A whole building, from <project>/tower.py to one page.   FLAT=<project folder> bash build.sh
# The light is calculated again only when the shape has changed.

set -e
cd "$(dirname "$0")"
FLAT="$(cd "$FLAT" && pwd)"
PYTHON="$HOME/.blueprint/venv/bin/python"
export FLAT

$PYTHON make.py
now=$(shasum < "$FLAT/outside/mesh.json" | cut -d' ' -f1)
if [ "$now" != "$(cat "$FLAT/outside/light.sum" 2> /dev/null)" ]; then
  blender -b --factory-startup --python-exit-code 1 -P bake.py > "$FLAT/outside/bake.log" 2>&1 < /dev/null
fi
$PYTHON ../../web/pack_tower.py
