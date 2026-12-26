"""Toilet, basin, shower and lit mirror."""

import bkit as K

from flat.boxes import plan_box, point3d_at, soft_edge, wall_box
from flat.lighting import add_light, glow
from flat.materials import MATERIALS
from flat.project import CEILING
from flat.shapes import lathe


def toilet_seat(at, face):
    wall_box("wc", at, face, 0.0, 0.17, -0.18, 0.18, 0.40, 0.80, "ceramic", **soft_edge(0.03))
    wall_box("wc", at, face, 0.05, 0.60, -0.18, 0.18, 0.12, 0.40, "ceramic", **soft_edge(0.08))
    wall_box("wc", at, face, 0.15, 0.62, -0.185, 0.185, 0.40, 0.435, "ceramic", **soft_edge(0.015))
    wall_box("flush", at, face, 0.17, 0.176, -0.05, 0.05, 0.72, 0.77, "steel")


def bath(room, at, face, sh, shf, wcat, wcf, acc):
    plan_box("wallpanel", *acc, 0, CEILING, "zellige", bevel=0)
    toilet_seat(wcat, wcf)
    w = 0.64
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
    for z0, z1, f0, f1, s0, s1 in (
        (1.0, 2.16, 0.0, 0.02, -0.011, 0.011),
        (2.14, 2.16, 0.0, 0.34, -0.011, 0.011),
        (1.02, 1.07, 0, 0.05, -0.10, 0.10),
    ):
        wall_box("shower", sh, shf, f0, f1, s0, s1, z0, z1, "brass")
    q = point3d_at(sh, shf, 0.34, 0)
    K.cyl("shower", q.x, q.y, 0.13, 2.115, 2.132, MATERIALS["brass"], bevel=0.003)
