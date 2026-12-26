"""Sofa, lounge chair and dining chair."""

import math

import bkit as K

from flat.boxes import DIRECTION, point3d_at, wall_box
from flat.materials import MATERIALS
from flat.shapes import curved_back, cushion, disc, lathe


def sofa(at, face, length, depth, body, throws, seats=3):
    wall_box(
        "sofa",
        at,
        face,
        0.08,
        depth - 0.06,
        -length / 2 + 0.06,
        length / 2 - 0.06,
        0.05,
        0.12,
        "walnut",
        bevel=0.004,
    )
    cushion("sofa", at, face, depth / 2, 0, 0.235, (length, depth, 0.25), body, 0.06, 0.0, wob=0.003)
    cushion("sofa", at, face, 0.13, 0, 0.50, (length - 0.06, 0.24, 0.56), body, 0.10, 0.0, tilt=0.04)
    for s in (-1, 1):
        cushion(
            "sofa",
            at,
            face,
            depth / 2,
            s * (length / 2 - 0.11),
            0.41,
            (0.22, depth, 0.42),
            body,
            0.10,
            0.01,
        )
    w = (length - 0.46) / seats
    for i in range(seats):
        s = -length / 2 + 0.23 + w * (i + 0.5)
        cushion(
            "sofa",
            at,
            face,
            depth / 2 + 0.12,
            s,
            0.415,
            (w - 0.008, depth - 0.27, 0.17),
            body,
            0.055,
            0.022,
        )
        cushion(
            "cushion",
            at,
            face,
            0.33,
            s,
            0.665,
            (w - 0.03, 0.20, 0.44),
            body,
            0.085,
            0.03,
            tilt=0.20,
        )
    for s, sz, m, t in throws:
        cushion(
            "cushion",
            at,
            face,
            0.50,
            s,
            0.50 + sz / 2,
            (sz, 0.14, sz),
            m,
            0.06,
            0.045,
            tilt=0.33,
            turn=t,
            ears=0.07,
        )


def lounge_chair(x, y, deg, mat, pil="terra"):
    """A round lounge chair, turned deg (0 faces plan south)."""
    a = math.radians(deg)
    DIRECTION["_"] = (math.sin(a), math.cos(a))
    at = (x, y)
    disc("chair", x, y, 0.25, 0.0, 0.07, "walnut")
    lathe("chair", x, y, [(0.27, 0.07), (0.355, 0.12), (0.37, 0.28), (0.36, 0.33)], mat)
    curved_back("chair", at, "_", 0.29, 0.11, 235, 0.20, 0.74, mat, dip=0.17)
    lathe(
        "cushion",
        x,
        y,
        [(0.24, 0.32), (0.292, 0.34), (0.30, 0.40), (0.27, 0.45), (0.15, 0.472), (0.02, 0.476)],
        mat,
    )
    cushion(
        "cushion",
        at,
        "_",
        -0.15,
        0,
        0.60,
        (0.42, 0.13, 0.30),
        pil,
        0.06,
        0.04,
        tilt=0.22,
        ears=0.06,
    )


def dining_chair(x, y, face, mat="olive"):
    for f in (-0.17, 0.17):
        for s in (-0.17, 0.17):
            K.tube(
                "leg",
                point3d_at((x, y), face, f * 1.12, s * 1.12, 0),
                point3d_at((x, y), face, f * 0.92, s * 0.92, 0.42),
                0.014,
                MATERIALS["walnut"],
                verts=12,
            )
    lathe(
        "seat",
        x,
        y,
        [(0.20, 0.41), (0.225, 0.43), (0.23, 0.465), (0.205, 0.492), (0.10, 0.505), (0.02, 0.507)],
        mat,
        32,
    )
    curved_back("back", (x, y), face, 0.205, 0.034, 205, 0.57, 0.80, mat, dip=0.10, seg=22)
    for s in (-1, 1):
        K.tube(
            "leg",
            point3d_at((x, y), face, -0.17, s * 0.13, 0.42),
            point3d_at((x, y), face, -0.185, s * 0.125, 0.60),
            0.011,
            MATERIALS["walnut"],
            verts=10,
        )
