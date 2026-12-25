#!/bin/bash
# Test <project>/flat.html in a hidden Chrome: FLAT=<project folder> bash check.sh   (writes shots/night.png day.png top.png phone.png)
cd "$(dirname "$0")"; export FLAT="$(cd "$FLAT" && pwd)"; O="$FLAT/shots"; mkdir -p "$O"; n=$(node -p "Math.ceil(Object.keys(JSON.parse(require('fs').readFileSync(process.env.FLAT+'/scene.json')).rooms).length/4)*380")
t(){ echo "$1: $(node hidden.mjs "$2" "$3" $4 $5 2>&1 | tr '\n' ' ')"; }
node reach.mjs | grep -vE "^reach"; node sun.test.mjs | tail -1
t switches tests/switches.js "" 1280 760 & t walls tests/walls.js "" 1280 760 & wait
t openers tests/openers.js "" 1280 760; t top tests/top.js "$O/top.png" 1280 760 & t phone tests/phone.js "$O/phone.png" 390 844 & wait
for x in "night 20 1" "day 11 0"; do set -- $x; { cat tests/lib.js; sed "s/HOUR/$2/;s/LAMPS/$3/;1d" tests/rooms.js; } > "$O/$1.js"; t "$1" "$O/$1.js" "$O/$1.png" 2560 $n; done
