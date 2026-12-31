"""For a terrace: lanterns, a string of lamps, a sunshade, a swing, planters, loungers."""

import bkit as K

from flat.boxes import footprint, plan_box, point3d_at, wall_box
from flat.furniture.decor import globe, plant
from flat.lighting import add_light, glow
from flat.materials import MATERIALS
from flat.pieces import piece
from flat.shapes import cushion, disc, lathe


def lantern(room, x, y, z=0.0, radius=0.13, watts=22):
    """A glowing ball on a small foot. Its light comes from above it: inside the floor it would light nothing."""
    disc("lantern", x, y, radius * 0.85, z, z + 0.03, "black")
    K.sphere("pend", x, -y, z + 0.03 + radius, radius, glow(room, "globe"))
    add_light(room, "POINT", (x, y, z + 0.15 + 2 * radius), watts, size=0.12)


def lamp_string(room, x0, x1, y, high=2.50, sag=0.35, watts=13):
    """Seven small globes on a cord between two poles."""
    for x in (x0, x1):
        K.cyl("pole", x, -y, 0.025, 0, high, MATERIALS["black"], bevel=0)
        disc("pole", x, y, 0.17, 0, 0.05, "black")
    cord = [(x0 + (x1 - x0) * i / 16, high - 0.05 - sag * (1 - (i / 8 - 1) ** 2)) for i in range(17)]
    for (ax, az), (bx, bz) in zip(cord, cord[1:]):
        K.tube("cord", (ax, -y, az), (bx, -y, bz), 0.004, MATERIALS["black"], verts=6)
    for x, z in cord[2:-1:2]:
        globe(room, x, y, z - 0.07, 0.05, watts, False)


def sunshade(x, y, radius=1.40, foot=0.0):
    """foot: the height it stands on, for example the top of a table."""
    K.cyl("shade_pole", x, -y, 0.022, foot, 2.62, MATERIALS["walnut"], bevel=0)
    slope = [(0.03, 2.14), (radius - 0.02, 2.10), (radius, 2.115), (radius / 2, 2.38), (0.03, 2.56)]
    lathe("shade_cloth", x, y, slope, "linen", 8)


@piece("Swing")
def swing(at, face, fabric="olive", length=1.36):
    """A bench on rods under a frame. at: the middle of its back edge, face: the way you look."""
    half = length / 2
    point = lambda out, along, z: point3d_at(at, face, out, along, z)
    for side in (-1, 1):
        for out in (-0.22, 0.82):
            K.tube("swing_leg", point(out, side * (half + 0.15), 0), point(0.30, side * (half + 0.15), 2.05), 0.028, MATERIALS["black"], verts=12)
        for out in (0.10, 0.50):
            K.tube("swing_rod", point(out, side * (half - 0.07), 0.46), point(0.30, side * (half - 0.07), 2.05), 0.007, MATERIALS["black"], verts=8)
    K.tube("swing_bar", point(0.30, -half - 0.19, 2.05), point(0.30, half + 0.19, 2.05), 0.028, MATERIALS["black"], verts=12)
    wall_box("swing", at, face, 0.03, 0.55, -half, half, 0.42, 0.46, "walnut", bevel=0.006)
    wall_box("swing", at, face, 0, 0.04, -half, half, 0.46, 0.92, "walnut", bevel=0.006)
    cushion("swing", at, face, 0.29, 0, 0.50, (length - 0.06, 0.48, 0.09), fabric, 0.035, 0.01)


@piece("Planter")
def planter(x0, y0, x1, y1, high=0.46):
    """A wooden box with two plants. Their pots stand inside: it must be 0.45 wide."""
    plan_box("planter", x0, y0, x1, y1, 0, high, "walnut", bevel=0.006)
    plan_box("soil", x0 + 0.04, y0 + 0.04, x1 - 0.04, y1 - 0.04, high - 0.06, high + 0.003, "char", bevel=0)
    for share, tall in ((0.25, 0.90), (0.72, 1.05)):
        along_x = x1 - x0 > y1 - y0
        x = x0 + (x1 - x0) * share if along_x else (x0 + x1) / 2
        y = (y0 + y1) / 2 if along_x else y0 + (y1 - y0) * share
        plant("potted_plant_01", x, y, tall)


@piece("Sun lounger")
def lounger(at, face, pillow="terra"):
    """at: the middle of its head end, face: the way your feet point."""
    wall_box("lounger", at, face, 0, 1.90, -0.33, 0.33, 0.24, 0.30, "walnut", bevel=0.006)
    for out in (0.15, 1.75):
        for side in (-0.27, 0.27):
            plan_box("lounger", *footprint(at, face, out - 0.025, out + 0.025, side - 0.025, side + 0.025), 0, 0.24, "walnut", bevel=0)
    cushion("lounger", at, face, 0.95, 0, 0.36, (0.64, 1.86, 0.12), "linen", 0.05, 0.008)
    cushion("lounger", at, face, 0.24, 0, 0.46, (0.52, 0.32, 0.14), pillow, 0.06, 0.02)
