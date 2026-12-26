#!/bin/bash
#
# A whole house, from its plans to one page. FLAT is the folder of the lowest floor.
#
#   FLAT=<folder> bash build.sh            everything; light that still fits is kept
#   FLAT=<folder> bash build.sh --look     no light: checks every floor and stops

set -e
cd "$(dirname "$0")"
FLAT="$(cd "$FLAT" && pwd)"
PYTHON="$HOME/.blueprint/venv/bin/python"
export FLAT

$PYTHON mesh.py
floors=$($PYTHON -c "from solids import House; import os; print('\n'.join(f['folder'] for f in House(os.environ['FLAT']).floors))")

light=(--spp 64 --dayspp 192)
[ "$1" = "--look" ] && light=(--nobake 1)
while read -r floor; do
  FLAT="$floor" $PYTHON ../check_plan.py
  echo "building $floor"
  FLAT="$floor" blender -b --factory-startup --python-exit-code 1 -P ../export.py -- "${light[@]}" > "$floor/bake.log" 2>&1 < /dev/null
  grep -E "^(NOTE|CUT OFF|UNREACHABLE|CHANGED)" "$floor/bake.log" || true
done <<< "$floors"
[ "$1" = "--look" ] && exit

# the light outside is kept while the house keeps its shape
now=$(shasum < "$FLAT/outside/mesh.json")
if [ "$now" != "$(cat "$FLAT/outside/light.sum" 2> /dev/null)" ]; then
  blender -b --factory-startup --python-exit-code 1 -P bake.py > "$FLAT/outside/bake.log" 2>&1 < /dev/null
  echo "$now" > "$FLAT/outside/light.sum"
fi
$PYTHON pack.py
$PYTHON ../../web/pack.py
