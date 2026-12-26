#!/bin/bash
#
# What does this computer still need?
#
#   bash setup.sh             says what is missing, changes nothing
#   bash setup.sh --install   also fetches what can be fetched (about 180 MB)

cd "$(dirname "$0")" || exit 1

HOME_FOLDER="$HOME/.blueprint"
PYTHON="$HOME_FOLDER/venv/bin/python"
ASSETS=(
  mid_century_lounge_chair
  potted_plant_01
  potted_plant_02
  potted_plant_04
  marble_01
  wood_floor_deck
  oak_veneer_01
  wool_boucle
  rough_linen
  curly_teddy_natural
)

install=no
[ "$1" = "--install" ] && install=yes
ready=yes

missing() { # what, how to get it
  ready=no
  echo "MISSING $1  ->  $2"
}

fetch() { # what, the command that fetches it
  if [ "$install" = no ]; then
    missing "$1" "$2"
    return
  fi
  echo "fetching $1"
  bash -c "$2" || missing "$1" "$2"
}

has_node() {
  command -v node >/dev/null || return 1
  local version
  version=$(node -p 'process.versions.node.split(".")[0]')
  [ "$version" -ge 22 ]
}

has_page_tools() {
  [ -d web/node_modules/three ] && [ -x web/node_modules/.bin/esbuild ]
}

has_python_packages() {
  "$PYTHON" -c "import cv2, numpy, PIL" 2>/dev/null
}

has_assets() {
  local asset
  for asset in "${ASSETS[@]}"; do
    [ -d "$HOME_FOLDER/polyhaven/$asset" ] || return 1
  done
}

has_chrome() {
  [ -n "$CHROME" ] && return 0
  [ -d "/Applications/Google Chrome.app" ] && return 0
  ls /usr/bin/google-chrome* >/dev/null 2>&1 && return 0
  ls /usr/bin/chromium* >/dev/null 2>&1
}

# Things you install yourself.
command -v blender >/dev/null ||
  missing "Blender 5 or newer" \
    "blender.org, then put 'blender' on your PATH (Mac: /Applications/Blender.app/Contents/MacOS)"
has_node || missing "Node 22 or newer" "nodejs.org"
command -v python3 >/dev/null || missing "Python 3" "python.org"
has_chrome || missing "Google Chrome (for the tests)" "google.com/chrome, or set CHROME to its path"

# Things this script can fetch.
has_page_tools || fetch "three.js and esbuild" "cd web && npm ci"
has_python_packages ||
  fetch "Python packages" \
    "python3 -m venv '$HOME_FOLDER/venv' && '$HOME_FOLDER/venv/bin/pip' install -q pillow numpy opencv-python-headless"
has_assets ||
  fetch "models and surfaces from Poly Haven (about 80 MB, CC0)" "'$PYTHON' engine/fetch_assets.py"

[ "$ready" = yes ] || exit 1
echo "ready"
