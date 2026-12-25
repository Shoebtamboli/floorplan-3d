#!/bin/bash
# What is missing on this computer?   bash setup.sh            prints it, changes nothing
#                                     bash setup.sh --install  also fetches the parts that can be fetched (about 180 MB)
cd "$(dirname "$0")"; H=~/.blueprint; ok=1; go=0; [ "$1" = "--install" ] && go=1
need(){ ok=0; echo "MISSING $1  ->  $2"; }                       # you install these yourself
part(){ if [ $go = 1 ]; then echo "fetching $1"; eval "$2" || need "$1" "$2"; else need "$1" "$2"; fi; }
command -v blender >/dev/null || need "Blender 5 or newer" "blender.org, then put 'blender' on your PATH (Mac: /Applications/Blender.app/Contents/MacOS)"
command -v node >/dev/null && [ "$(node -p 'process.versions.node.split(".")[0]')" -ge 22 ] || need "Node 22 or newer" "nodejs.org"
command -v python3 >/dev/null || need "Python 3" "python.org"
[ -d web/node_modules/three ] && [ -x web/node_modules/.bin/esbuild ] || part "three.js and esbuild" "(cd web && npm ci)"
$H/venv/bin/python -c "import cv2,numpy,PIL" 2>/dev/null || part "Python packages" "python3 -m venv $H/venv && $H/venv/bin/pip install -q pillow numpy opencv-python-headless"
for a in mid_century_lounge_chair potted_plant_01 potted_plant_02 potted_plant_04 marble_01 wood_floor_deck oak_veneer_01 wool_boucle rough_linen curly_teddy_natural; do [ -d $H/polyhaven/$a ] || { part "models and surfaces from Poly Haven (about 80 MB, CC0)" "$H/venv/bin/python engine/fetch_assets.py"; break; }; done
[ -n "$CHROME" ] || [ -d "/Applications/Google Chrome.app" ] || ls /usr/bin/google-chrome* /usr/bin/chromium* >/dev/null 2>&1 || need "Google Chrome (for the tests)" "google.com/chrome, or set CHROME to its path"
if [ $ok = 1 ]; then echo ready; else exit 1; fi
