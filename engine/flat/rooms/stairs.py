"""The staircase of a house: a lamp over every landing and a globe on the wall of every flight."""

import bkit as K

from flat.boxes import DIRECTION, point_at, wall_box
from flat.furniture.decor import globe
from flat.lighting import SPOTS, add_light, glow
from flat.materials import MATERIALS
from flat.pieces import built_in
from flat.placing import FOCUS
from flat.stairs import STAIRS, WAIST


@built_in()
def stairs(room):
    x0, x1, x2, x3 = STAIRS.x
    landing, back = (STAIRS.y[0] + STAIRS.y[1]) / 2, STAIRS.y[3]
    middle = (x1 + x2) / 2
    face = "S" if STAIRS.y[0] > back else "N"
    for flight in STAIRS.flights:
        z = flight["base"] + flight["rise"] / 2 + 1.75
        globe(room, *point_at((middle, back), face, 0.14, 0), z, 0.11, 34, False)
        wall_box("pend_cap", (middle, back), face, 0, 0.04, -0.04, 0.04, z - 0.04, z + 0.04, "brass", bevel=0)
    for level in sorted(STAIRS.landings)[1:]:
        under = level - WAIST
        K.cyl("trim", middle, -landing, 0.11, under - 0.03, under + 0.001, MATERIALS["white"], bevel=0.002)
        K.cyl("disc", middle, -landing, 0.095, under - 0.033, under - 0.029, glow(room, "shade"), bevel=0)
        add_light(room, "SPOT", (middle, landing, under - 0.05), 45, size=0.15, spot=(150, 0.9))
    SPOTS[room] = ([(middle, landing - 0.10 * DIRECTION[face][1])], 45)
    FOCUS[room] = ((x0 + x1) / 2, STAIRS.y[2])
