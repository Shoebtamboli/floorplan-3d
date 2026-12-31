# A whole building, from a brochure to a page

You get one page: the building in its town, three times of day, four views, and floors that answer the mouse, a finger,
the keyboard and a row of numbers. A floor can lead into a flat, with the view from its own height.

## Before you draw

- **Look at every picture of the brochure, enlarged.** One view from the front gives the proportions, one from the
  corner the depths. Write down what is on which page.
- **Take the widths from a floor plan.** Divide the front of the plan by its width in the picture: if balcony, window and
  wall come out at the same scale, the flat and the facade belong together. The scale then gives all other widths.
- **The site plan tells what no other picture does:** how deep the towers are, how far apart, how large the garden is. Take a
  length you know (the distance of two towers from the facade) and measure the rest with it. A tower twice as deep as the
  flat has homes at the back too.
- **Say what is a guess.** Brochures do not show heights, the back, or which floors have which flats. Put it on the page
  (`#note` in `web/src/tower/index.html`) and never invent prices, areas or what is for sale.
- **Read the small print.** Some towers of a brochure may belong to somebody else or never be built.
- **The design belongs to its makers.** Pictures, name and logo of a brochure, and the `tower.py` made from it, stay in the
  project folder: not in this skill, not in anything public without their yes.

## tower.py

`examples/tower` is a whole one, invented: three towers with a garden and a pool. Below is the smallest.

One project folder with a `tower.py`. x runs along the front from the middle, y away from the road (the front is
negative), z up from the street. Everything is made twice, left and right, unless `both=False`.

```python
TITLE = "Our tower"

def build(t):
    t.solid("taupe", 0, 8, -10, 0, 0, 24)                      # x, x, y, y, z, z; later ones win
    for n in range(1, 8):
        z = 3 * n
        t.cut(4, 6, -10, -9.85, z + 0.5, z + 2.6)              # a hole for the window...
        t.pane((4, -9.92), (6, -9.92), z + 0.5, z + 2.6, n)    # ...and its glass, the outside on the right hand
        t.solid("white", 0, 8.3, -10.4, -10, z - 0.4, z + 0.1)
        t.level(n, z, z + 3, [[0, 8.3, -10.4, 0]], ["Two homes"])  # what glows, and what the card says
    t.lamp(3, -11, 2.5, 40)                                    # watts, for the evening
    t.ground += [("lawn", 0, [[-20, -25], [20, -25], [20, 8], [-20, 8]])]
    t.square = [-30, -40, 60]                                  # left, front, side: the ground that gets its own light
```

- Also: `t.rail(start, end, z)` (glass), `t.piece` (a loose bar, for screens), `t.palms` ([x, y, z, height]), `t.trees`
  ([x, y, half the crown, 0 green / 1 red / 2 pink]), `t.cars` ([x, y, colour]).
- `pane(kind=...)`: home, living, wide (glass front), small (frosted), stairs, hall. `deep` is the depth of the room behind
  it, `bars` and `rows` divide the frame.
- Materials are in `LOOK` in `web/src/tower/model.js`; a new one also needs its brightness in `engine/tower/bake.py`.
- A plan.json can be read in `tower.py`: walls, windows and balconies then come from the real flat, mirrored for its neighbour.

```bash
FLAT=<project folder> bash $SKILL/engine/tower/build.sh     # light only if the shape has changed, then flat.html
FLAT=<project folder> bash $SKILL/web/check.sh              # every floor by mouse, finger and key, desktop and phone
```

A tower of 9,000 pieces took 7 minutes of light with `SAMPLES=64` on an M3; the page is 5 MB. After a change to the
page only: `web/rebuild.py`.

## A row of towers and its garden

```python
def build(t):                  # one tower; it is made once and stands everywhere in the row
    t.row = [dict(x=(i - 3) * 34.8, name=name) for i, name in enumerate("ABCDEFG")]   # words=[...] adds lines to its card
    ...
    with t.turned(-2.5):       # the same again for the back: y is thrown over at this line
        ...

def site(t):                   # what stands once: plot, garden, clubhouse, the ends of the row
    t.square = [-130, -36, 330, 62]    # left, front, wide, deep
    t.water = [[150, 162, 3, 8, 0.3]]  # x, x, y, y, height
    t.views = {"Whole row": [[-100, -240, 54], [0, -5, 9]], "Front": [...]}   # camera, looking at; the first opens the page
```

- The tower must end exactly half-way to the next one, or two walls lie in one plane and flicker.
- The one in the middle takes the light for all. The outer wall of the last tower would be black: give it a skin in `site`.
- The page gets a button for every tower. Upright windows open with the second view: a long row does not fit into them.
- No street crosses a long plot, and the blocks across the road stay open (`web/src/town.js`).
- Seven towers of 13,500 pieces: 11 minutes of light with `SAMPLES=48`, 4 MB, 6 ms for a picture on an M3.

## Into a flat

The flat is a project of its own in a folder inside the tower's, made with the steps for a flat. Two lines connect them:

- its `plan.json`: `"tower": {"folder": "..", "middle": [x, y]}`, the middle of the tower's front in the metres of the plan
  (before `origin` is taken off). `web/pack.py` then brings the plot, its trees and the heights of the floors: build the
  tower first, and pack the flat again after the plot has changed.
- `t.level(..., flat="3bhk/flat.html", at=[x, y])`: its page, and the balcony you fly to. In a row the address also says which
  tower, so the garden lies on the right side.

The page of the flat opens in a frame behind the building while you fly, `?floor=6&tower=2&hour=17.5` tells it where and when, and the
building fades. Only one of the two pages draws at a time. Both folders go to the host together. One flat serves all
floors: only the height of the town below changes. A mirrored flat next door has no page of its own yet; say so.

## What made it look real, most first

1. **Two kinds of soft light, calculated once:** the open sky, and all lamps with the lit windows. The page mixes them.
2. **Lit windows at sunset**, before it is dark. The shader follows the look through the glass to a painted room with a
   lamp, curtains and a bed; some rooms stay dark.
3. **Depth of the front:** bands, shelves and balconies that stand out throw long shadows in a low sun.
4. **Lamps under balconies and roof**, on wood.
5. Leaves on the trees near the building, palms, parked cars.

## What went wrong before

- **A glow that is added** turns white bands paler, not golden: mix the colour in.
- **A dark facade at night:** a town lights its own sky. A little more sky light after dark.
- **The camera of a phone stood on the flyover:** a narrow window needs a wider lens, not only more distance. Look at every
  view in a phone-sized window.
- **A building without railings or palms broke the page:** build the small example above after a change to the page.
- **Shadows of a long row were coarse:** `fitShadows` lays their picture closely around the plot, however the sun stands.
- **The town must be the same from both pages**: one list of trees and houses (`web/src/town.js`), one middle, another height.
- **Hover does not exist on a phone:** the first tap shows a floor, the second goes there.
