"""The house from outside, from the plans of its floors and site.json. See SKILL.md, "A house".

FLAT=<folder of the lowest floor> python mesh.py
Writes the "mass" of every plan.json (what stands around a floor and keeps the light out) and outside/mesh.json.
"""

import json
import os
from collections import defaultdict

import numpy as np
from solids import WALL, House, joined

MAP = 4096  # pixels of the light map
PAD = 2
IN_STAIRS, WELL = 100, 99  # marks in the grid of cells
FRAME, FRAME_DEEP = 0.05, 0.07


def named(material, mark):
    """ "@1": a floor brings its own, "@s": the staircase does, "@t": the terrace does; the page then hides these."""
    return f"{material}@{mark}" if mark else material


# ---------------------------------------------------------------- the surface of the solids


def faces(house):
    """The surface of the painted cells, in rectangles as large as possible."""
    cells, lines, names = house.paint()
    if house.stairs:  # the walls around the stairs get "@s"
        room = house.stairs_room()
        middles = [(np.array(row[1:]) + row[:-1]) / 2 for row in lines]
        for x0, y0, x1, y1 in room["rects"]:
            edges = (x0, x1, -y1, -y0, house.up + room["bottom"], house.up + room["top"])
            inside = np.ix_(*[(m > edges[2 * k]) & (m < edges[2 * k + 1]) for k, m in enumerate(middles)])
            cells[inside] = np.where(cells[inside], cells[inside], WELL)
    open_floors = [(f["z"], f["z"] + f["plan"]["height"]) for f in house.floors if any(r["type"] == "terrace" for r in f["plan"]["rooms"].values())]

    quads = []
    for axis in range(3):
        u, v = [k for k in range(3) if k != axis]
        padded = np.pad(np.moveaxis(cells, axis, 0), ((1, 1), (0, 0), (0, 0)))
        for side in (1, -1):
            here = padded[1:-1]
            beyond = padded[2:] if side == 1 else padded[:-2]
            shown = np.where(beyond == 0, here, 0)
            shown = np.where((beyond == WELL) & (here > 0), here + IN_STAIRS, shown)
            shown[here == WELL] = 0
            for layer in range(shown.shape[0]):
                at = lines[axis][layer + (side == 1)]
                for (a0, a1), (b0, b1), material in rectangles(shown[layer]):
                    low, high = [0, 0, 0], [0, 0, 0]
                    low[axis] = high[axis] = at
                    low[u], high[u] = lines[u][a0], lines[u][a1]
                    low[v], high[v] = lines[v][b0], lines[v][b1]
                    name = names[material % IN_STAIRS]
                    mark = "s" if material > IN_STAIRS else ""
                    if name == "plaster" and not mark and any(low[2] >= z0 - 1e-6 and high[2] <= z1 + 1e-6 for z0, z1 in open_floors):
                        mark = "t"  # floor and parapet of a terrace
                    quads.append((named(name, mark), corners_of(low, high, axis, u, v, side)))
    return quads


def rectangles(shown):
    for material in np.unique(shown[shown > 0]):
        for (a0, a1), (b0, b1), _ in joined((shown == material)[:, :, None]):
            yield (a0, a1), (b0, b1), material


def corners_of(low, high, axis, u, v, side):
    corners = []
    for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
        corner = list(low)
        corner[u] = (low, high)[a][u]
        corner[v] = (low, high)[b][v]
        corners.append(corner)
    faces_forward = (axis != 1) == (side == 1)  # x and z: u to v turns the right way round
    return corners if faces_forward else corners[::-1]


def block(material, x0, x1, y0, y1, z0, z1):
    low, high = [x0, y0, z0], [x1, y1, z1]
    quads = []
    for axis in range(3):
        u, v = [k for k in range(3) if k != axis]
        for side in (1, -1):
            a, b = list(low), list(high)
            a[axis] = b[axis] = (low, high)[side == 1][axis]
            quads.append((material, corners_of(a, b, axis, u, v, side)))
    return quads


def upright(material, corners, z0, z1):
    """Walls around a flat shape given counterclockwise, and its top."""
    quads = [(material, [[ax, ay, z0], [bx, by, z0], [bx, by, z1], [ax, ay, z1]]) for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1])]
    return quads + [(material, [[x, y, z1] for x, y in corners])]


# ---------------------------------------------------------------- windows, doors, railings


def along(axis, at, a0, a1, thick):
    span, across = (a0, a1), (at - thick / 2, at + thick / 2)
    return (*span, *across) if axis == "x" else (*across, *span)


def window_parts(house):
    parts, glass = [], []
    for w in house.windows:
        axis, at, a0, a1, z0, z1, mark = (w[k] for k in ("axis", "at", "a0", "a1", "z0", "z1", "mark"))
        bar = lambda b0, b1, c0, c1: parts.extend(block(named("frame", mark), *along(axis, at, b0, b1, FRAME_DEEP), c0, c1))
        bar(a0, a1, z0, z0 + FRAME)
        bar(a0, a1, z1 - FRAME, z1)
        bar(a0, a0 + FRAME, z0 + FRAME, z1 - FRAME)
        bar(a1 - FRAME, a1, z0 + FRAME, z1 - FRAME)
        low = z0 + FRAME
        if w["transom"]:
            low = z0 + w["transom"] + FRAME
            bar(a0 + FRAME, a1 - FRAME, low - FRAME, low)
        if w["split"]:
            middle = (a0 + a1) / 2
            bar(middle - FRAME / 2, middle + FRAME / 2, low, z1 - FRAME)
        glass.append(("window", mark, *along(axis, at, a0 + FRAME, a1 - FRAME, 0.012), z0 + FRAME, z1 - FRAME))
    for axis, at, a0, a1, z0, z1, mark in house.doors:
        parts += block(named("door", mark), *along(axis, at, a0, a1, 0.05), z0, z1)
    return parts, glass


def railing_parts(house):
    parts, glass = [], []
    post = 0.04
    for axis, at, a0, a1, level, kerb, top, posts, mark in house.railings:
        frame = named("frame", mark)
        parts += block(frame, *along(axis, at, a0, a1, post), level + top - 0.025, level + top)
        count = max(1, round((a1 - a0) / posts))
        step = (a1 - a0) / count
        for i in range(count + 1):
            middle = min(max(a0 + i * step, a0 + post / 2), a1 - post / 2)
            parts += block(frame, *along(axis, at, middle - post / 2, middle + post / 2, post), level + kerb, level + top - 0.025)
        glass.append(("railing", mark, *along(axis, at, a0, a1, 0.012), level + kerb, level + top - 0.025))
    return parts, glass


# ---------------------------------------------------------------- the plot


def inset(outline, by):
    """A line inside a convex plot. outline: counterclockwise, y away from the road."""
    n = len(outline)
    moved = []
    for i in range(n):
        (ax, ay), (bx, by_) = outline[i], outline[(i + 1) % n]
        length = np.hypot(bx - ax, by_ - ay)
        nx, ny = -(by_ - ay) / length, (bx - ax) / length  # to the left: inwards
        moved.append(((ax + nx * by, ay + ny * by), (bx - ax, by_ - ay)))
    found = []
    for i in range(n):
        (p, d), (q, e) = moved[i - 1], moved[i]
        t = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / (d[0] * e[1] - d[1] * e[0])
        found.append((p[0] + d[0] * t, p[1] + d[1] * t))
    return found


def site_parts(site):
    parts = []
    outline = [(x, -y) for x, y in site["plot"]]
    inner, high = inset(outline, WALL), site.get("wall", 1.5)
    gates = defaultdict(list)
    for edge, start, end, leaves in site.get("gates", []):
        gates[edge].append((start, end, leaves))
    for i, (a, b) in enumerate(zip(outline, outline[1:] + outline[:1])):
        length = np.hypot(b[0] - a[0], b[1] - a[1])
        at = lambda distance: (a[0] + (b[0] - a[0]) * distance / length, a[1] + (b[1] - a[1]) * distance / length)
        inwards = (-(b[1] - a[1]) / length * WALL, (b[0] - a[0]) / length * WALL)
        beside = lambda p: (p[0] + inwards[0], p[1] + inwards[1])
        begin, begin_inner = a, inner[i]
        for start, end, leaves in sorted(gates[i]):
            parts += upright("wall", [list(p) for p in (begin, at(start), beside(at(start)), begin_inner)], -0.03, high)
            parts += gate(at(start), at(end), leaves, high)
            begin, begin_inner = at(end), beside(at(end))
        parts += upright("wall", [list(p) for p in (begin, b, inner[(i + 1) % len(inner)], begin_inner)], -0.03, high)
    return parts


def gate(start, end, leaves, high):
    """Slatted leaves between two points of the plot line."""
    parts = []
    (ax, ay), (bx, by) = start, end
    length = np.hypot(bx - ax, by - ay)
    ex, ey = (bx - ax) / length, (by - ay) / length

    def piece(material, a, b, near, deep, z0, z1):
        shape = [(ax + ex * d - ey * o, ay + ey * d + ex * o) for d, o in ((a, near), (b, near), (b, deep), (a, deep))]
        parts.extend(upright(material, shape, z0, z1))

    for i in range(leaves):
        a, b = length * i / leaves + 0.01, length * (i + 1) / leaves - 0.01
        for post in (a, b - 0.05):
            piece("frame", post, post + 0.05, 0.05, 0.10, 0.05, high)
        z = 0.08
        while z + 0.09 <= high:
            piece("gate", a + 0.05, b - 0.05, 0.06, 0.09, z, z + 0.09)
            z += 0.12
    return parts


def ground(site):
    """(material, height, corners), later ones on top. The heights only keep the layers apart."""
    far = 230
    shape = lambda points: [[round(x, 4), round(-y, 4)] for x, y in points]
    found = [("land", -0.06, [[-far, -far], [far, -far], [far, far], [-far, far]])]
    found += [("road", -0.03, shape(road)) for road in site.get("roads", [])]
    found.append(("paving", 0.0, shape(site["plot"])))
    return found + [("garden", 0.02, shape(bed)) for bed in site.get("garden", [])]


def square(site):
    """[left, front, side] of the part of the ground that gets a light map: the plot and what lies around it."""
    xs, ys = [x for x, _ in site["plot"]], [-y for _, y in site["plot"]]
    side = max(max(xs) - min(xs), max(ys) - min(ys)) + 40
    return [(min(xs) + max(xs) - side) / 2, (min(ys) + max(ys) - side) / 2, side]


# ---------------------------------------------------------------- places in the light map


def size(corners):
    p = np.array(corners)
    return np.linalg.norm(p[1] - p[0]), np.linalg.norm(p[3] - p[0])


def lay_out(quads):
    """Give every piece a rectangle in the light map, all at one scale, in rows by height."""
    sizes = [size(corners) for _, corners in quads]
    scale = 60.0
    while not (spots := try_scale(sizes, scale)):
        scale *= 0.96
    return spots, scale


def try_scale(sizes, scale):
    wanted = []
    for i, (w, h) in enumerate(sizes):
        a, b = max(2, int(np.ceil(w * scale))) + 1, max(2, int(np.ceil(h * scale))) + 1
        wanted.append((min(a, b), max(a, b), i, b > a))
    x = y = row = 0
    spots = [None] * len(sizes)
    for low, long, i, turned in sorted(wanted, reverse=True):
        if long + PAD > MAP:
            return None
        if x + long + PAD > MAP:
            x, y, row = 0, y + row, 0
        row = max(row, low + PAD)
        if y + row > MAP:
            return None
        spots[i] = (x, y, long, low, turned)
        x += long + PAD
    return spots


def light_places(spot):
    """The four corners of a piece in the light map, half a pixel inside its rectangle."""
    x, y, long, low, turned = spot
    a, b = (low, long) if turned else (long, low)
    places = [(0.5, 0.5), (a - 0.5, 0.5), (a - 0.5, b - 0.5), (0.5, b - 0.5)]
    if turned:
        places = [(q, p) for p, q in places]
    return [((x + p) / MAP, (y + q) / MAP) for p, q in places]


def main():
    house = House(os.environ["FLAT"])
    for floor in house.floors:
        floor["plan"]["mass"] = house.around(floor)
        with open(f"{floor['folder']}/plan.json", "w") as file:
            json.dump(floor["plan"], file, indent=1)

    parts, glass = window_parts(house)
    rails, rail_glass = railing_parts(house)
    quads = faces(house) + parts + rails + site_parts(house.site)
    spots, scale = lay_out(quads)
    groups = defaultdict(lambda: dict(p=[], l=[]))
    for (material, corners), spot in zip(quads, spots):
        groups[material]["p"].append([[round(float(c), 4) for c in corner] for corner in corners])
        groups[material]["l"].append(light_places(spot))
    data = dict(
        groups=groups,
        glass=[(kind, mark, *[round(float(v), 4) for v in edges]) for kind, mark, *edges in glass + rail_glass],
        ground=ground(house.site),
        square=square(house.site),
    )
    os.makedirs(f"{house.folder}/outside", exist_ok=True)
    with open(f"{house.folder}/outside/mesh.json", "w") as file:
        json.dump(data, file)
    print(len(quads), "pieces outside,", f"{scale:.0f} pixels of light to the metre")


if __name__ == "__main__":
    main()
