"""Walls, floors and ceilings.

The plan is cut on every line of every room and opening into a grid of cells. Each cell is a room
(its name), solid wall ("#"), an opening ("=") or outside (None). Wall faces appear wherever a
solid cell meets anything else, so rooms and openings of any arrangement fit together exactly.
"""

import bkit as K
import bmesh

from flat.boxes import plan_box
from flat.materials import FLOOR_FINISH, MATERIALS
from flat.project import (
    CEILING,
    CEILING_PARTS,
    OPENINGS,
    RAILS,
    ROOM_TYPE,
    ROOMS,
    is_open_air,
    opening_heights,
)

WALL = 0.15
SHELL_MATERIALS = ["paint", "btile", "ext", "upvc"]
ABOVE = "above"

ROOM_RECTS = [(name, rect) for name, rects in ROOMS.items() for rect in rects]
HOLES = [(rect, *opening_heights(kind, name)) for kind, name, rect in OPENINGS]
HOLES += [(rect, 0, 9) for rect in RAILS]


def cut_lines(axis):
    lines = set()
    for _, rect in ROOM_RECTS:
        low, high = rect[axis], rect[axis + 2]
        lines |= {round(v, 4) for v in (low - WALL, low, high, high + WALL)}
    for rect, _, _ in HOLES:
        lines |= {round(rect[axis], 4), round(rect[axis + 2], 4)}
    return sorted(lines)


xs, ys = cut_lines(0), cut_lines(1)
zs = sorted({0, CEILING} | {z for _, sill, head in HOLES for z in (sill, head) if z < CEILING})


def inside(rect, x, y, margin=0):
    return rect[0] - margin < x < rect[2] + margin and rect[1] - margin < y < rect[3] + margin


def what_is_at(i, j, k):
    if not (0 <= i < len(xs) - 1 and 0 <= j < len(ys) - 1):
        return None
    if not 0 <= k < len(zs) - 1:
        return ABOVE
    x, y, z = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2, (zs[k] + zs[k + 1]) / 2
    for name, rect in ROOM_RECTS:
        if inside(rect, x, y):
            return name
    for rect, sill, head in HOLES:
        if inside(rect, x, y):
            return "=" if sill < z < head else "#"
    return "#" if any(inside(rect, x, y, WALL) for _, rect in ROOM_RECTS) else None


CELLS = {
    (i, j, k): what_is_at(i, j, k)
    for i in range(-1, len(xs))
    for j in range(-1, len(ys))
    for k in range(-1, len(zs))
}


def finish_towards(cell):
    """The wall finish on the side that looks at a cell."""
    if cell == ABOVE:
        name = "paint"
    elif cell is None or is_open_air(cell):
        name = "ext"
    elif ROOM_TYPE.get(cell) == "toilet":
        name = "btile"
    else:
        name = "upvc" if cell == "=" else "paint"
    return SHELL_MATERIALS.index(name)


def build_walls():
    mesh = bmesh.new()
    for (i, j, k), cell in CELLS.items():
        if cell != "#":
            continue
        x0, x1, y0, y1, z0, z1 = xs[i], xs[i + 1], -ys[j + 1], -ys[j], zs[k], zs[k + 1]
        for step, corners in (
            ((1, 0, 0), [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]),
            ((-1, 0, 0), [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)]),
            ((0, -1, 0), [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)]),
            ((0, 1, 0), [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]),
            ((0, 0, 1), [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]),
            ((0, 0, -1), [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)]),
        ):
            neighbour = CELLS.get((i + step[0], j + step[1], k + step[2]))
            if neighbour != "#":
                face = mesh.faces.new([mesh.verts.new(corner) for corner in corners])
                face.material_index = finish_towards(neighbour)
    bmesh.ops.remove_doubles(mesh, verts=mesh.verts, dist=1e-5)
    K._obj("walls", mesh, [MATERIALS[name] for name in SHELL_MATERIALS])


def doorways_in(slab):
    """The parts of a slab that lie in an opening down to the floor."""
    for rect, sill, _ in HOLES:
        x0, y0 = max(slab[0], rect[0]), max(slab[1], rect[1])
        x1, y1 = min(slab[2], rect[2]), min(slab[3], rect[3])
        if sill == 0 and x1 - x0 > 1e-4 and y1 - y0 > 1e-4:
            yield x0, y0, x1, y1


def build_floors_and_ceilings():
    for room, rects in ROOMS.items():
        drop = 0.02 if is_open_air(room) else 0  # balconies lie 2 cm lower
        for x0, y0, x1, y1 in rects:
            slab = (x0 - 0.075, y0 - 0.075, x1 + 0.075, y1 + 0.075)
            # Indoors the floor stops at the walls: a strip hidden under them catches daylight, which
            # then shows as a bright line along the wall.
            pieces = [slab] if is_open_air(room) else [(x0, y0, x1, y1), *doorways_in(slab)]
            for piece in pieces:
                plan_box("floor " + room, *piece, -0.2 - drop, -drop, FLOOR_FINISH[room], bevel=0)
        for x0, y0, x1, y1 in rects:
            slab = (x0 - 0.149, y0 - 0.149, x1 + 0.149, y1 + 0.149)
            plan_box("ceil " + room, *slab, CEILING, CEILING + 0.15, "ceil", bevel=0, coll=CEILING_PARTS)


def build_shell():
    K.STAGE[0] = "shell"
    build_walls()
    build_floors_and_ceilings()
