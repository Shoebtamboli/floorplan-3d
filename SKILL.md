---
name: floorplan-3d
description: Turn the floor plan of a flat (2, 3 or 4 BHK) or of a whole house (several floors, stairs, lift, terrace, seen from outside too) into an interactive 3D walkthrough in the browser, a single HTML file you can walk through room by room, with a designer interior, working light switches, doors, wardrobes and TVs, a clock with the real sun for its city and direction, and a view from above. Use when someone gives a floor plan (picture, PDF, brochure page or room sizes) and wants to walk inside it, see it furnished in 3D, try the lights, or says "make a 3D walkthrough of my flat", "3D floor plan", "2BHK in 3D", "walk through my house", "bungalow in 3D". Not for films (use blueprint or blender-short-film) and not for sloped ceilings or curved walls.
---

# floorplan-3d

A floor plan goes in, one `flat.html` comes out. Blender builds the flat from `plan.json`, furnishes it by rule, and
calculates the light of every switch separately; the page adds them up live, so any mix of switches is right.

`SKILL` below is the folder this file is in; set it once per command (`SKILL=/path/to/floorplan-3d`). Work in a new project folder of the owner's, called `FLAT`; never write into `SKILL`.
Everything runs on this computer. A floor plan is private: upload nothing, and do not put the building's name or
address into `plan.json` (the city is enough).

Before the first run: `bash $SKILL/setup.sh`. It prints what is missing. Ask before any download; after a yes,
`bash $SKILL/setup.sh --install` fetches everything except Blender, Node and Chrome.

## 1. Read the plan into plan.json

Copy `examples/2bhk/plan.json` as a start. Look at the plan at full size; crop and enlarge until every printed number
is readable. Then write, in metres, x to the right and y down the page:

| Field | Meaning |
|---|---|
| `rooms.<name>` | `type`, `rects` ([x0,y0,x1,y1] inner faces, one or more), optional `printed` ([width, depth] as printed, which the checker compares), optional `floor` |
| `type` | living, dining, kitchen, bedroom, master, study, pooja, toilet, passage, lobby, utility, balcony, store; in a house also stairs, terrace |
| `openings[]` | `kind` door, open, slider (glass door), window or vent; `name`; `rect` through the wall from face to face. Optional `sill`, `head`, `hinge` ("low"/"high"), `into` (room the door opens into), `park: "one"` |
| `rails[]` | the open edges of balconies and utilities, as rects in the wall line |
| `faces` | `{"room","side","bearing"}`: the side (N E S W on the page) one balcony or window looks to, and its compass bearing. Leave `bearing` out when unknown |
| `place` | name, lat, lon, tz, zone of the city |

- Walls are 0.15 m unless the drawing shows otherwise. Rooms with no wall between them must touch exactly.
- A combined living and dining hall is two rooms that touch. An L-shaped room is one room with two rects.
- The front door must be called `Entrance`. Doors and windows get the name of the room they serve.
- Feet and inches: 10'6" is 10.5 ft, times 0.3048.
- No printed sizes? Say so, estimate from door widths (0.75 to 0.9 m) and tiles, and call every size an estimate.

```bash
FLAT=<folder> ~/.blueprint/venv/bin/python $SKILL/engine/check_plan.py
```

Fix every `WRONG:` line. Then **show `plan_check.png` to the owner next to their plan and wait for a yes.** Ask the
direction in the same message when the plan has no north arrow: never guess it, the sun depends on it. A size
misread here spoils everything after it, and the light takes the longest to redo.

## 2. Furnish and look

```bash
FLAT=<folder> blender -b --factory-startup --python-exit-code 1 -P $SKILL/engine/export.py -- --nobake 1
FLAT=<folder> node $SKILL/web/reach.mjs
FLAT=<folder> blender -b --factory-startup --python-exit-code 1 -P $SKILL/engine/build.py -- all --state on --res 800x450 --samples 10
~/.blueprint/venv/bin/python $SKILL/engine/sheet.py <folder>/stills/sheet.png 3 640 <folder>/stills/*_on.png
```

Read the first command's `NOTE`, `CUT OFF`, `UNREACHABLE` and `NO WALL FOR A SWITCH` lines; none may be left. Then look
at the sheet, room by room: can you walk past the bed, is a cupboard in front of a window, does a picture hang behind a
door, is the counter whole, is anything floating or inside something else? The rules give a sound layout, not a finished
design. To change a room, write `interior.py` in the project folder:

```python
for n in ROOMS:
    if n != "Living": furnish(n)          # the rules, room by room
sofa((0, 3.2), "E", 2.10, .92, "cream", [(-.7, .46, "olive", .1)])      # at a wall point, facing plan east
```

Furniture is in `engine/flat/furniture/`, one rule per type of room in `engine/flat/rooms/`, the helpers they share
(`find_place`, `reserve`, `panel`) in `engine/flat/placing.py`; everything an own layout can use is listed in `engine/flat/api.py`.
`examples/3bhk/interior.py` is a whole flat placed by hand. Positions are plan metres minus `origin` (by default
the top left inner corner). Set `FOCUS[room] = (x, y)` for what you look at on landing and `SPOTS[room] = (points, watts)`
for ceiling spots. Colours are in `engine/flat/materials.py`, with the same names in `LOOK` in
`web/src/materials.js`: change both.

The ready-made furniture has names and sizes for "Measurements" on the page. Give your own pieces a name too, or the page
does not count them:

```python
with piece("Bookshelf"):
    wall_box("shelf", (0, 1.2), "E", 0, .30, -.45, .45, 0, 2.0, "walnut")
```

**Show the owner the sheet and ask what to change before the light is calculated.**

## 3. Calculate the light

```bash
FLAT=<folder> blender -b --factory-startup --python-exit-code 1 -P $SKILL/engine/export.py -- --spp 64 --dayspp 192 > <folder>/bake.log 2>&1
```

Run it in the background: about 15 to 20 minutes on an Apple M3, also for a 4 BHK (17 rooms, 83 maps: 17 minutes); older machines take longer. It writes one map per room and switch into `raw/` and skips maps that exist, so it can
be stopped and continued. After moving furniture, just run it again: rooms whose shape changed are set aside and
redone (`CHANGED` lines), the rest is kept; when walls, doors or windows change, start with an empty `raw/`. Render nothing else on the graphics chip
meanwhile, both get several times slower. The computer must stay awake (on a Mac, put `caffeinate -i` before `blender`
and leave the lid open).

## 4. Pack, test, open

```bash
FLAT=<folder> ~/.blueprint/venv/bin/python $SKILL/web/pack.py
FLAT=<folder> bash $SKILL/web/check.sh
```

`check.sh` must say `pass:true` on every line and `page errors: none`. It clicks every switch, door, cupboard and TV,
tries keyboard, mouse and joystick, lets the walkthrough button walk to every room, plays "Watch it build" to the end, measures every room and clicks its furniture, watches the traffic outside, plays the opening and skips it, tries every finish and empties the rooms,
pushes against every wall, and checks dusk, sun direction, the view from above and a phone-sized window, in a hidden
Chrome, never in the owner's own tab. Then look at `shots/night.png`, `day.png` and `top.png` yourself. After a change
to the page only, `web/rebuild.py` replaces `pack.py`. Open `flat.html` for the owner and say what was tested and what
was not.

## A house

A house is one project folder per floor. The lowest floor holds two more files, and the page is made there. Copy
`examples/house` as a start: two floors, a staircase with a lift, a terrace, a plot with gates.

- **Every floor** has its own `plan.json` with `"origin": [0, 0]`, all in the same x and y, heights counted from its own
  floor. `height` is the ceiling: floor to floor minus 0.15.
- **`floors.json`** (lowest floor): its name and the floors above, each with `folder`, `name`, `level` (metres above the
  lowest floor) and `prefix` ("2nd ", so that two rooms called Kitchen stay apart; "" for a terrace).
- **The staircase** is a room of the lowest floor, `type: "stairs"`, with `bottom` and `top` (the ceiling of the tower).
  `stairs` gives its lines: `x` [4], `y` [4, from the landing to the back], `steps` on each straight part, `flights`
  (`base`, `rise`, `winders` in each corner), `landings`, and `lift: {"names": [one for every landing]}` if there is one
  (then the well must be 1.50 m wide). Only this kind of stairs is built: up on one side, across the back, down to the landing.
- **Doors from the staircase**: on the upper floor `from_stairs: true` (the first is called `Entrance`), and at the same
  place in the lowest floor an `open` with `sill` 0.02 below that floor. The front door of the house has a negative `sill`.
- **A terrace** is a floor with one room of type `terrace`. `height` is its parapet, a `slider` called `Entrance` its door,
  `outside` the rect of the stair tower, `switches` a place for its switch on the tower.
- **`site.json`** (lowest floor): `ground` (its height, negative), `parking` (`rect`, `level`), `plot` (corners, starting
  at the road), `wall`, `gates` ([edge, from, to, leaves]), `roads`, `garden`, `trees` ([x, y, height, crown]) and `extra`, solids that no room explains:
  columns, bands, a parking floor ([material, x0, y0, x1, y1, from, to], heights from the ground). Materials: plaster, wood, charcoal, brick, floor.
- The house from outside is worked out from the plans (`engine/house/solids.py`). What is only on an elevation goes into `extra`.

```bash
FLAT=<lowest floor> bash $SKILL/engine/house/build.sh --look    # checks every floor, about a minute
FLAT=<lowest floor> bash $SKILL/engine/house/build.sh           # all light, then flat.html
```

Go floor by floor: draw it back, show it, wait for a yes, furnish, show, then the light. Keep a list of questions: drawings of a
house disagree with each other. Written sizes win over drawn lines; say which sheet you followed. A house is somebody's
home: names, addresses and the architect's sheets stay out of the page and out of anything public.
Ask for the sizes of a real lift: it needs a pit and headroom, and the plan does not show whether they are there.

## A whole building

A tower seen from outside, whose floors light up when you point at them: `references/tower.md`. Read it before you start one.

## What went wrong before

- **Doors and furniture.** A door that stands open is an obstacle. The first 2 BHK had 26 cm between the open bedroom
  door and the wardrobe; a test that ignores doors says it is fine. That is what `CUT OFF` checks.
- **One-sided cloth** must face the room, or the curtain vanishes and its shadow stays as a dark patch.
- **Metal bakes black.** Steel and brass take the room's average light in the page, not the baked map.
- **Light on the wrong surface.** Blender unwraps differently on every run; once, new model and old maps were mixed and a
  sideboard turned black. The layout is now kept in `raw/<room>.uv.npz` and `pack.py` refuses a mismatch. No number showed
  this, only looking at the pictures did: look at every room after every calculation.
- **Good maps thrown away on resume.** Blender's own sphere numbers its points differently on every run, so rooms with
  globe lamps always looked changed. `bkit.sphere` builds them by hand; give any new shape a fixed point order too.
- **Switches behind open doors** cannot be clicked. `is_behind_door` in `standing.py` rules those places out.
- **Bright line along the walls by day.** The floor ran on under the walls, where daylight got at it. Indoors it now stops
  at the wall and continues only in the doorways (`doorways_in` in `shell.py`).
  Ceilings do the same: they stop at the wall, at a beam and at the next rect of the room (`without` in `shell.py`).
- **A pale strip on the beams at night** came from the faint night light hanging between them; it now hangs below them.
- **A switch inside a column.** A column that stands out of the wall covers it; `switch_fits` looks in front as well.
- **Landing in the swing of a door**: the door then will not open. Set `start` for that room in `plan.json`.
- **Patches on bed covers.** The unwrapping cut the cloth along the bend and every piece was smoothed on its own.
  `keep_cloth_whole` in `lightmaps.py` lays each cover out in one piece.
- **A dining table across the way.** In a compact flat you walk through the dining room to the bedrooms. A table or
  sideboard is only placed if you can still reach every door of the open hall (`leaves_a_way` in `placing.py`).
- **A balcony door along two parts of an L-shaped room** crashed the curtains; test new rules on a hall of two rects.
- **A dark dashed line at the top of a wall** was the edge of the balcony slab above, in the same plane as the wall. The page now
  draws `ext` a hair further away. Do not guess at such a line: cast a ray through the pixel and list what it hits.
- **A kitchen of plain boxes looks fake** however good the light is. Seals, feet, knobs, grates, a drain and a few things
  left lying about make it real; they are in `engine/flat/furniture/kitchen.py`. Small or shiny pieces are called `detail`:
  they take the average light of the room, because tiny pieces in the light map come out as patches.
- **Steel needs a room to reflect.** `web/src/probe.js` photographs the kitchen from its middle for its metal.
- **"Measurements" come from the finished shapes**, not from the plan: `engine/flat/pieces.py` measures what was made inside
  `piece(...)` and `scene.json` keeps it as `pieces`; without it the button stays away. A flat from before: run
  `export.py -- --nobake 1` in a copy of its folder. If only `pieces` is new in that `scene.json`, the light still belongs to the
  model: copy the file over and pack. Curtains, lamps on tables and pictures are not counted. Say that these are the sizes of
  the furniture shown, not of a product.
- **A new finish needs no new light.** The maps hold light without colour: add a look to `LOOK` in `web/src/materials.js` and an
  entry to `CHOICES` in `finishes.js`. A shiny floor also needs a line in `POLISHED`.
- **An empty room does need its own light**: hide the sofa and its shadow stays, and the wall behind a panel is black. All that
  `furnish` makes is loose and goes; what is built in is made under `built_in()` (`engine/flat/pieces.py`): kitchen platform, hob,
  chimney, wall cupboards, bathroom, lowered ceilings. In an own layout: `with built_in(): wall_box(...)`. `export.py` calculates
  the empty flat after the full one, as `<room>__empty-<lamp>` in `raw/`; `--empty 0` leaves it out, then the button stays away.
  For a 2 BHK it took 8 minutes on an M-series Mac and added 2 to 4 MB. A bare wall shows every blotch: `pack.py` smooths these
  maps more and stores them finer.
- **The opening** (`web/src/opening.js`) needs no extra data. It ends well back in the living or dining room before the widest
  window; a kitchen that is open to them does not count, there you would look past a wall. From far above the plan is seen with
  a lens of 8 degrees, so it lies flat, and the camera's near plane moves with it, or far surfaces flicker. You go straight down
  over the spot, so no wall is in the way; the ceiling comes back only when you are below its border. Look at a new flat's
  opening in steps of a tenth of a second between 5 and 7 seconds.
- **The view outside is made by the page** (`web/src/town.js`), from numbers, for every flat; a house keeps its own street. It
  lies below the side `faces` is about. Nobody lives there: say that it is an invented town, not the real surroundings.
  Everything moves in the shaders from one clock, which only runs while a window is in sight. Two streets on one level must not
  cross where you see it, or cars drive through each other: that is why the big road is a flyover.
- **Flat boxes with a window grid look like a toy.** What helped, most first: shadows of the town on itself (a map of heights,
  searched towards the sun), glass that mirrors the sky, balconies, haze, water tanks, different paints, trunks under the trees.
- **A sheer curtain drawn as solid cloth is a white board.** It is see-through, more so where you look straight through a fold.
- **"Watch it build" needs no extra data.** `pieces.js` takes the model apart by what hangs together, `plan-drawing.js` cuts
  the walls at a height. Walls are known by their material (`paint`, `ext`, `btile`; their ends at openings are `upvc`).
- **Black crumbs at edges**: fill the gaps between map islands before any filter.
- **Hundreds of shaders.** Room figures go into uniforms, never into shader code; otherwise the first visit takes a minute.
- **Sun lamp stays visible at intensity 0.** Switching it off rebuilds every shader at sunset.
- **A sky light in a group that moves down shines upwards.** three takes the direction of a hemisphere light from where it
  stands in the world; in a house whose ground lies below the floor, floors went black and ceilings blue. Keep it out of the group.
- **Two homes on one floor**: every front door needs its own `open` in the staircase of the lowest floor, or a wall stands behind it.
- **A lift** takes the well: no lamps in there. Blender builds the glass shaft (`stairs.py`), the page the car and its doors
  (`lift.js`), because they move.
- **A staircase that rises above the floor you look at** fills the view from above; the page cuts it off there (`cutOff`).
- **A terrace lit like a room was far too bright** beside the house. Out there the page draws the house around you and halves the
  daylight on the terrace (`OUTSIDE` in `daylight.js`).
- **Lamps that light nothing**: the light of a globe sits below it. On a floor or a table that is inside the wood; use `lantern`.
- **Two models of one wall** (the house from outside, the rooms from inside) flicker or show the wrong light. Mark the
  outside model's copy with `@s` or `@1` in `house.json`, and the page hides it while you walk.
- **Greens** come out more saturated in the page than in Blender; keep them muted.

## Limits

Right-angled walls, flat ceilings, one kind of stairs. The view outside is invented. Rules cover the usual Indian flat; they know
one style (warm contemporary: lime plaster, walnut, cane, travertine, brass, olive and terracotta). Rooms under about
2.4 m across may not take a bed by rule: place it by hand. Cities with summer time: set `tz` for the season you show.
The bed throws show faint square seams up close.
