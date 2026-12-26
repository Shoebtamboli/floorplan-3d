"""Small things: plants, pictures, lamps, books, vases, curtain rods."""

import math

import bkit as K

from flat.boxes import plan_box, wall_box
from flat.lighting import add_light, glow
from flat.materials import MATERIALS
from flat.project import CEILING
from flat.shapes import DICE, cushion, lathe


def plant(m, x, y, h, z=0):
    K.place(m, x, -y, z=z, yaw=(x * 37 + y * 53) % 360, height=h)


def rod(a0, a1, c, z=2.68, ax="x"):
    plan_box(
        "cord",
        *((a0, c - 0.01, a1, c + 0.01) if ax == "x" else (c - 0.01, a0, c + 0.01, a1)),
        z,
        z + 0.02,
        "brass",
        bevel=0,
    )


def picture(at, face, w, h, zc, name, frame_="oakl", mount=0.0):
    wall_box(
        "art_frame",
        at,
        face,
        0.0,
        0.032,
        -w / 2,
        w / 2,
        zc - h / 2,
        zc + h / 2,
        frame_,
        bevel=0.002,
    )
    if mount:
        wall_box(
            "art",
            at,
            face,
            0.030,
            0.0335,
            -w / 2 + 0.018,
            w / 2 - 0.018,
            zc - h / 2 + 0.018,
            zc + h / 2 - 0.018,
            "chalk",
            bevel=0,
        )
    i = 0.018 + mount
    wall_box(
        "art",
        at,
        face,
        0.031,
        0.035,
        -w / 2 + i,
        w / 2 - i,
        zc - h / 2 + i,
        zc + h / 2 - i,
        name,
        bevel=0,
    )


def reading_lamp(room, x, y, z, mat="chalk", power=9, h=0.20, r=0.13):
    lathe(
        "lamp_base",
        x,
        y,
        [
            (0.05, z),
            (0.075, z + 0.02),
            (0.085, z + h * 0.42),
            (0.05, z + h * 0.82),
            (0.018, z + h),
            (0.012, z + h + 0.05),
        ],
        mat,
        32,
    )
    K.cyl(
        "lamp_shade",
        x,
        -y,
        r,
        z + h + 0.03,
        z + h + 0.23,
        glow(room, "shade"),
        r2=r * 0.82,
        bevel=0.002,
    )
    add_light(room, "POINT", (x, y, z + h + 0.30), power, size=0.05)


def globe(room, x, y, z, r, power, cord=True, top=None):
    K.sphere("pend", x, -y, z, r, glow(room, "globe"))
    add_light(room, "POINT", (x, y, z - r - 0.03), power, size=0.06)
    if cord:
        K.cyl("pend_cap", x, -y, 0.022, z + r - 0.008, z + r + 0.05, MATERIALS["brass"], bevel=0.002)
        K.cyl("cord", x, -y, 0.003, z + r + 0.05, top or CEILING, MATERIALS["black"], bevel=0)


def books(x, y, z, ms, w=0.24, d=0.17):
    for i, m in enumerate(ms):
        o = plan_box(
            "book",
            x - w / 2 + 0.006 * i,
            y - d / 2,
            x + w / 2 - 0.012 * i,
            y + d / 2,
            z + 0.028 * i,
            z + 0.028 * i + 0.026,
            m,
            bevel=0.002,
        )
        o.rotation_euler.z = 0.12 * i


def vase(x, y, z, h, mat, kind=0):
    p = [
        [(0.30, 0), (0.42, 0.10), (0.50, 0.38), (0.36, 0.70), (0.16, 0.86), (0.20, 1)],
        [(0.28, 0), (0.34, 0.06), (0.34, 0.60), (0.14, 0.80), (0.13, 0.94), (0.18, 1)],
        [(0.34, 0), (0.50, 0.25), (0.52, 0.5), (0.40, 0.80), (0.36, 1)],
    ][kind]
    lathe("vase", x, y, [(r * h * 0.62, z + q * h) for r, q in p], mat, 36)


def stems(x, y, z, n, h, mat="ochre", spread=0.16):
    for i in range(n):
        a = 6.28 * i / n + DICE.random()
        q = (
            x + math.cos(a) * spread * DICE.uniform(0.3, 1),
            y + math.sin(a) * spread * DICE.uniform(0.3, 1),
        )
        t = z + h * DICE.uniform(0.72, 1)
        K.tube("stem", (x, -y, z), (q[0], -q[1], t), 0.0022, MATERIALS["flax"], verts=5)
        cushion("stem", q, "S", 0, 0, t + 0.05, (0.022, 0.022, 0.13), mat, 0.010, 0, cuts=2, wob=0.002)
