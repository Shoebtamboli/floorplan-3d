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
    BEAMS,
    CEILING,
    CEILING_PARTS,
    COLUMNS,
    OPEN_GROUND,
    OPENINGS,
    RAILS,
    ROOM_BOTTOM,
    ROOM_TOP,
    ROOM_TYPE,
    STAIR_DOORS,
    ROOMS,
    has_roof,
    is_open_air,
    opening_heights,
)

WALL = 0.15
SHELL_MATERIALS = ["paint", "btile", "ext", "upvc"]
ABOVE = "above"

ROOM_RECTS = [(name, rect) for name, rects in ROOMS.items() for rect in rects]
HOLES = [(rect, *opening_heights(kind, name)) for kind, name, rect in OPENINGS]
HOLES += [(rect, 0, CEILING) for rect in RAILS]


def cut_lines(axis):
    lines = set()
    for _, rect in ROOM_RECTS:
        low, high = rect[axis], rect[axis + 2]
        lines |= {round(v, 4) for v in (low - WALL, low, high, high + WALL)}
    for rect in [rect for rect, _, _ in HOLES] + COLUMNS + OPEN_GROUND:
        lines |= {round(rect[axis], 4), round(rect[axis + 2], 4)}
    return sorted(lines)


xs, ys = cut_lines(0), cut_lines(1)
LOWEST, HIGHEST = min(ROOM_BOTTOM.values()), max(ROOM_TOP.values())
zs = sorted(
    {0, CEILING, *ROOM_TOP.values(), *ROOM_BOTTOM.values()}
    | {z for _, sill, head in HOLES for z in (sill, head) if LOWEST < z < HIGHEST}
)


def inside(rect, x, y, margin=0):
    return rect[0] - margin < x < rect[2] + margin and rect[1] - margin < y < rect[3] + margin


def what_is_at(i, j, k):
    if not (0 <= i < len(xs) - 1 and 0 <= j < len(ys) - 1):
        return None
    if not 0 <= k < len(zs) - 1:
        return ABOVE
    x, y, z = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2, (zs[k] + zs[k + 1]) / 2
    on_this_floor = 0 < z < CEILING
    in_column = any(inside(rect, x, y) for rect in COLUMNS)
    if on_this_floor and in_column:
        return "#"
    for name, rect in ROOM_RECTS:
        if inside(rect, x, y):
            if in_column and ROOM_BOTTOM[name] < z < ROOM_TOP[name]:
                return "#"  # columns go on up and down in the taller rooms
            return name if ROOM_BOTTOM[name] < z < ROOM_TOP[name] else ABOVE
    here = [(sill, head) for rect, sill, head in HOLES if inside(rect, x, y)]
    if any(sill < z < head for sill, head in here):
        return "="
    if here and on_this_floor:
        return "#"
    if any(inside(rect, x, y) for rect in OPEN_GROUND):
        return None
    has_wall = any(
        inside(rect, x, y, WALL) and ROOM_BOTTOM[name] < z < ROOM_TOP[name] for name, rect in ROOM_RECTS
    )
    return "#" if has_wall else None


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
            # each room brings half the threshold; the staircase belongs to another floor and brings none
            yield rect if tuple(rect) in STAIR_DOORS else (x0, y0, x1, y1)


def beside_taller_rooms(room, slab):
    """A ceiling stops at a room that is open further up."""
    x0, y0, x1, y1 = slab
    for other, rect in ROOM_RECTS:
        if ROOM_TOP[other] <= ROOM_TOP[room]:
            continue
        ox0, oy0, ox1, oy1 = rect
        if min(x1, ox1) - max(x0, ox0) <= 0 or min(y1, oy1) - max(y0, oy0) <= 0:
            continue
        overlap = {"x1": x1 - ox0, "x0": ox1 - x0, "y1": y1 - oy0, "y0": oy1 - y0}
        side = min(overlap, key=overlap.get)
        x1, x0 = (ox0 if side == "x1" else x1), (ox1 if side == "x0" else x0)
        y1, y0 = (oy0 if side == "y1" else y1), (oy1 if side == "y0" else y0)
    return x0, y0, x1, y1


def without(piece, hole):
    """What is left of a rectangle when another one is cut out of it: up to four rectangles."""
    x0, y0, x1, y1 = piece
    hx0, hy0, hx1, hy1 = max(x0, hole[0]), max(y0, hole[1]), min(x1, hole[2]), min(y1, hole[3])
    if hx1 - hx0 < 1e-4 or hy1 - hy0 < 1e-4:
        return [piece]
    around = [(x0, y0, x1, hy0), (x0, hy1, x1, y1), (x0, hy0, hx0, hy1), (hx1, hy0, x1, hy1)]
    return [(a, b, c, d) for a, b, c, d in around if c - a > 1e-4 and d - b > 1e-4]


def build_floors_and_ceilings():
    for room, rects in ROOMS.items():
        drop = 0.02 if is_open_air(room) and has_roof(room) else 0  # balconies lie 2 cm lower
        laid = []  # a terrace can be made of several rects: no floor twice
        level = ROOM_BOTTOM[room]
        for x0, y0, x1, y1 in rects:
            slab = (x0 - 0.075, y0 - 0.075, x1 + 0.075, y1 + 0.075)
            # Indoors the floor stops at the walls: a strip hidden under them catches daylight, which
            # then shows as a bright line along the wall.
            doorways = doorways_in(slab) if level == 0 else []
            pieces = [slab] if is_open_air(room) else [(x0, y0, x1, y1), *doorways]
            if not has_roof(room):
                for hole in laid:
                    pieces = [rest for piece in pieces for rest in without(piece, hole)]
                laid.append(slab)
            for piece in pieces:
                plan_box("floor " + room, *piece, level - 0.2 - drop, level - drop, FLOOR_FINISH[room], bevel=0)
        # No piece may lie over another, over a wall or a beam: what is hidden there would show as a bright line beside it.
        if not has_roof(room):
            continue
        top = ROOM_TOP[room]
        taken = [rect for rect, _, hangs_from in BEAMS if hangs_from == top]
        for x0, y0, x1, y1 in rects:
            over = 0.149 if is_open_air(room) else 0.003
            slab = beside_taller_rooms(room, (x0 - over, y0 - over, x1 + over, y1 + over))
            pieces = [slab]
            for hole in taken:
                pieces = [rest for piece in pieces for rest in without(piece, hole)]
            taken.append(slab)
            for piece in pieces:
                plan_box("ceil " + room, *piece, top, top + 0.15, "ceil", bevel=0, coll=CEILING_PARTS)
    for rect, underside, top in BEAMS:
        plan_box("soffit", *rect, underside, top, "ceil", bevel=0, coll=CEILING_PARTS)


def build_shell():
    K.STAGE[0] = "shell"
    build_walls()
    build_floors_and_ceilings()
