"""Toilet, basin, shower and lit mirror."""

import bkit as K

from flat.boxes import plan_box, point3d_at, soft_edge, wall_box
from flat.lighting import add_light, glow
from flat.materials import MATERIALS
from flat.pieces import built_in, piece
from flat.project import CEILING
from flat.shapes import lathe


@built_in()
@piece("Toilet")
def toilet_seat(at, face):
    wall_box("wc", at, face, 0.0, 0.17, -0.18, 0.18, 0.40, 0.80, "ceramic", **soft_edge(0.03))
    wall_box("wc", at, face, 0.05, 0.60, -0.18, 0.18, 0.12, 0.40, "ceramic", **soft_edge(0.08))
    wall_box("wc", at, face, 0.15, 0.62, -0.185, 0.185, 0.40, 0.435, "ceramic", **soft_edge(0.015))
    wall_box("flush", at, face, 0.17, 0.176, -0.05, 0.05, 0.72, 0.77, "steel")


@built_in()
def bath(room, at, face, sh, shf, wcat, wcf, acc):
    plan_box("wallpanel", *acc, 0, CEILING, "zellige", bevel=0)
    toilet_seat(wcat, wcf)
    vanity(room, at, face)
    shower(sh, shf)


@built_in()
def vanity(room, at, face, w=0.64):
    with piece("Washbasin"):
        wall_box("vanity", at, face, 0, 0.45, -w / 2, w / 2, 0.40, 0.78, "flute", bevel=0.003)
        wall_box("top", at, face, 0, 0.47, -w / 2 - 0.005, w / 2 + 0.005, 0.78, 0.82, "slab")
        p = point3d_at(at, face, 0.255, 0)
        lathe(
            "basin",
            p.x,
            -p.y,
            [(0.10, 0.82), (0.17, 0.84), (0.195, 0.93), (0.187, 0.935), (0.16, 0.855), (0.04, 0.835)],
            "chalk",
            40,
        )
    wall_box("tap", at, face, 0.035, 0.055, -0.01, 0.01, 0.82, 1.10, "brass")
    wall_box("tap", at, face, 0.035, 0.17, -0.01, 0.01, 1.085, 1.105, "brass")
    wall_box(
        "mirror_light",
        at,
        face,
        0.0,
        0.012,
        -w / 2 + 0.03,
        w / 2 - 0.03,
        1.13,
        1.97,
        glow(room, "halo"),
        bevel=0,
    )
    wall_box("mirror", at, face, 0.012, 0.03, -w / 2 + 0.055, w / 2 - 0.055, 1.155, 1.945, "mirror")
    q = point3d_at(at, face, 0.20, 0)
    add_light(room, "POINT", (q.x, -q.y, 1.6), 9, size=0.12).visible_glossy = False


@built_in()
def shower(sh, shf):
    for z0, z1, f0, f1, s0, s1 in (
        (1.0, 2.16, 0.0, 0.02, -0.011, 0.011),
        (2.14, 2.16, 0.0, 0.34, -0.011, 0.011),
        (1.02, 1.07, 0, 0.05, -0.10, 0.10),
    ):
        wall_box("shower", sh, shf, f0, f1, s0, s1, z0, z1, "brass")
    q = point3d_at(sh, shf, 0.34, 0)
    K.cyl("shower", q.x, q.y, 0.13, 2.115, 2.132, MATERIALS["brass"], bevel=0.003)


@built_in()
@piece("Jacuzzi")
def jacuzzi(room, x0, y0, x1, y1):
    """A square tub in a stone surround, filled, with a step in front (towards the lower x)."""
    rim, high = 0.20, 0.56
    plan_box("tub", x0, y0, x1, y0 + rim, 0, high, "trav", bevel=0.006)
    plan_box("tub", x0, y1 - rim, x1, y1, 0, high, "trav", bevel=0.006)
    plan_box("tub", x0, y0 + rim, x0 + rim, y1 - rim, 0, high, "trav", bevel=0.006)
    plan_box("tub", x1 - rim, y0 + rim, x1, y1 - rim, 0, high, "trav", bevel=0.006)
    ix0, iy0, ix1, iy1 = x0 + rim, y0 + rim, x1 - rim, y1 - rim
    for piece in ((ix0, iy0, ix1, iy0 + 0.02), (ix0, iy1 - 0.02, ix1, iy1), (ix0, iy0, ix0 + 0.02, iy1), (ix1 - 0.02, iy0, ix1, iy1)):
        plan_box("tub", *piece, 0.02, high - 0.02, "ceramic", bevel=0)
    plan_box("tub", ix0, iy0, ix1, iy1, 0, 0.05, "ceramic", bevel=0)
    plan_box("tub", ix0 + 0.02, iy0 + 0.02, ix1 - 0.02, iy1 - 0.02, 0.05, high - 0.10, "water", bevel=0)
    middle = (y0 + y1) / 2
    for y in (middle - 0.09, middle + 0.09):
        K.cyl("tap", x1 - 0.10, -y, 0.018, high, high + 0.07, MATERIALS["brass"], bevel=0.003)
    K.cyl("tap", x1 - 0.10, -middle, 0.012, high, high + 0.20, MATERIALS["brass"], bevel=0.003)
    plan_box("tap", x1 - 0.30, middle - 0.012, x1 - 0.09, middle + 0.012, high + 0.18, high + 0.20, "brass")
    plan_box("step", x0 - 0.32, y0 + 0.25, x0, y1 - 0.25, 0, 0.24, "trav", bevel=0.006)
