"""Boxes and points, given in plan metres or seen from a wall.

Seen from a wall: `at` is a point on it, `face` the way you look into the room (N E S W on the
plan), `out` the distance from the wall and `along` the distance along it.
"""

import math

import bkit as K
from mathutils import Vector

from flat.materials import MATERIALS

DIRECTION = {"E": (1, 0), "W": (-1, 0), "S": (0, 1), "N": (0, -1)}


def point_at(at, face, out, along):
    dx, dy = DIRECTION[face]
    return (at[0] + dx * out - dy * along, at[1] + dy * out + dx * along)


def point3d_at(at, face, out, along, z=0):
    """The same in Blender's coordinates."""
    x, y = point_at(at, face, out, along)
    return Vector((x, -y, z))


def yaw_of(face):
    dx, dy = DIRECTION[face]
    return math.atan2(-dx, -dy)


def footprint(at, face, out0, out1, along0, along1):
    """The plan rect of a piece that stands at a wall."""
    corners = [point_at(at, face, out, along) for out in (out0, out1) for along in (along0, along1)]
    across, down = zip(*corners)
    return (min(across), min(down), max(across), max(down))


def plan_box(name, x0, y0, x1, y1, z0, z1, material, **options):
    if isinstance(material, str):
        material = MATERIALS[material]
    return K.box(name, x0, x1, -y1, -y0, z0, z1, material, **options)


def wall_box(name, at, face, out0, out1, along0, along1, z0, z1, material, **options):
    rect = footprint(at, face, out0, out1, along0, along1)
    return plan_box(name, *rect, z0, z1, material, **options)


def soft_edge(radius):
    return dict(bevel=radius, seg=5)
