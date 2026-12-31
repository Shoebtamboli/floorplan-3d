#!/bin/bash
#
# Test <project>/flat.html in a hidden Chrome.
#
#   FLAT=<project folder> bash check.sh
#
# Every line must say pass:true and "page errors: none". Pictures land in <project>/shots:
# night.png, day.png, top.png and phone.png.

cd "$(dirname "$0")" || exit 1
FLAT="$(cd "$FLAT" && pwd)" || exit 1
export FLAT
SHOTS="$FLAT/shots"
mkdir -p "$SHOTS"

DESKTOP="1280 760"
PHONE="390 844"

run_test() { # name, script, picture or "", width, height
  local answer
  answer=$(node hidden.mjs "$2" "$3" "$4" "$5" 2>&1 | tr '\n' ' ')
  echo "$1: $answer"
}

if [ -f "$FLAT/tower.json" ]; then # a whole building
  run_test tower tests/tower.js "$SHOTS/tower.png" $DESKTOP &
  run_test tower-phone tests/tower.js "$SHOTS/tower-phone.png" $PHONE &
  wait
  # into a flat: over http, a page from a file may not look into its frame
  python3 -m http.server 4398 --bind 127.0.0.1 --directory "$FLAT" > /dev/null 2>&1 &
  server=$!
  trap 'kill $server' EXIT
  sleep 1
  export PAGE=http://127.0.0.1:4398/flat.html
  run_test visit tests/visit.js "" $DESKTOP
  run_test visit-phone tests/visit.js "" $PHONE
  exit
fi

# Four pictures of 380 pixels next to each other, as many rows as the rooms need.
sheet_height=$(node -p "
  const { existsSync, readFileSync } = require('fs')
  const read = (path) => JSON.parse(readFileSync(path))
  const above = existsSync('$FLAT/floors.json') ? read('$FLAT/floors.json').above : []
  const folders = ['$FLAT', ...above.map(({ folder }) => '$FLAT/' + folder)]
  Math.ceil(folders.flatMap((folder) => Object.keys(read(folder + '/scene.json').rooms)).length / 4) * 380
")

node reach.mjs | grep -v "^reach"
node sun.test.mjs | tail -1

# Two at a time: more would slow each other down.
# shellcheck disable=SC2086
{
  run_test switches tests/switches.js "" $DESKTOP &
  run_test walls tests/walls.js "" $DESKTOP &
  wait
  run_test controls tests/controls.js "" $DESKTOP
  run_test openers tests/openers.js "" $DESKTOP # alone: it measures the speed
  run_test opening tests/opening.js "" $DESKTOP &
  run_test opening-phone tests/opening.js "" $PHONE &
  wait
  run_test top tests/top.js "$SHOTS/top.png" $DESKTOP &
  run_test phone tests/phone.js "$SHOTS/phone.png" $PHONE &
  wait
  run_test house tests/house.js "" $DESKTOP &
  run_test tour tests/tour.js "" $DESKTOP &
  wait
  run_test build tests/build.js "" $DESKTOP &
  run_test measure tests/measure.js "" $DESKTOP &
  wait
  run_test finishes tests/finishes.js "" $DESKTOP &
  run_test finishes-phone tests/finishes.js "" $PHONE &
  wait
  run_test town tests/town.js "" $DESKTOP # alone: it measures the speed
}
run_test night tests/night.js "$SHOTS/night.png" 2560 "$sheet_height"
run_test day tests/day.js "$SHOTS/day.png" 2560 "$sheet_height"
