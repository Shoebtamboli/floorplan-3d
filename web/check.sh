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
  run_test top tests/top.js "$SHOTS/top.png" $DESKTOP &
  run_test phone tests/phone.js "$SHOTS/phone.png" $PHONE &
  wait
  run_test house tests/house.js "" $DESKTOP &
  run_test tour tests/tour.js "" $DESKTOP &
  wait
  run_test build tests/build.js "" $DESKTOP
}
run_test night tests/night.js "$SHOTS/night.png" 2560 "$sheet_height"
run_test day tests/day.js "$SHOTS/day.png" 2560 "$sheet_height"
