"""Where furniture may stand.

Rectangles are (x0, y0, x1, y1) in plan metres. A wall place is `at` (a point on the wall) and
`face` (N E S W, the way the piece looks into the room). `find_place` tries every such place and
keeps the best one; `reserve` marks its floor as taken.
"""

import math

from flat.boxes import DIRECTION, footprint, point_at, wall_box
from flat.joinery import OPEN_LEAF
from flat.project import CEILING, MAIN_RECT, OPENINGS, ROOM_TYPE, ROOMS, nearest_room, sides
from flat.shell import CELLS, xs, ys, zs

OPPOSITE = {"N": "S", "S": "N", "E": "W", "W": "E"}
TAKEN = {name: [] for name in ROOMS}
FOCUS = {}  # what you look at when you land in a room
OVERLAPS = []

# Free floor in front of a way through, by its kind and the room it leads to.
DOOR_CLEARANCE = 0.75
TOILET_DOOR_CLEARANCE = 0.45
GLASS_DOOR_CLEARANCE = 0.50
BALCONY_CLEARANCE = 0.28


def note(room, text):
    print(f"NOTE {room}: {text}")


# ---------------------------------------------------------------- rectangles


def overlaps(a, b):
    return a[0] < b[2] - 1e-6 and b[0] < a[2] - 1e-6 and a[1] < b[3] - 1e-6 and b[1] < a[3] - 1e-6


def contains(outer, inner, slack=1e-3):
    return (
        outer[0] - slack <= inner[0]
        and outer[1] - slack <= inner[1]
        and outer[2] + slack >= inner[2]
        and outer[3] + slack >= inner[3]
    )


def within(room, rect):
    return any(contains(part, rect) for part in ROOMS[room])


def inset_in_room(room, rect, margin):
    x0, y0, x1, y1 = MAIN_RECT[room]
    return [
        max(rect[0], x0 + margin),
        max(rect[1], y0 + margin),
        min(rect[2], x1 - margin),
        min(rect[3], y1 - margin),
    ]


def cut_away(rect, other):
    """The largest part of rect left beside other."""
    x0, y0, x1, y1 = rect
    parts = [
        [other[2], y0, x1, y1],
        [x0, other[3], x1, y1],
        [x0, y0, other[0], y1],
        [x0, y0, x1, other[1]],
    ]
    return max(parts, key=lambda r: (r[2] - r[0]) * (r[3] - r[1]))


# ---------------------------------------------------------------- floor that must stay free


def clearance(kind, room):
    if kind == "slider":
        return BALCONY_CLEARANCE if ROOM_TYPE[room] == "balcony" else GLASS_DOOR_CLEARANCE
    return TOILET_DOOR_CLEARANCE if ROOM_TYPE[room] == "toilet" else DOOR_CLEARANCE


def stands_free(leaf, room):
    """Does an open door leaf stick out into the room, rather than rest against a wall?"""
    part = next((part for part in ROOMS[room] if contains(part, leaf, 0.02)), None)
    if not part:
        return False
    lies_along_x = leaf[2] - leaf[0] > leaf[3] - leaf[1]
    if lies_along_x:
        return min(leaf[1] - part[1], part[3] - leaf[3]) > 0.45
    return min(leaf[0] - part[0], part[2] - leaf[2]) > 0.45


def in_front_of(rect, direction, depth):
    """The floor before an opening, on the side `direction` points to."""
    x0, y0, x1, y1 = rect
    return {
        (0, 1): (x0, y1, x1, y1 + depth),
        (0, -1): (x0, y0 - depth, x1, y0),
        (1, 0): (x1, y0, x1 + depth, y1),
        (-1, 0): (x0 - depth, y0, x0, y1),
    }[direction]


def floor_to_keep_clear():
    keep = {name: [] for name in ROOMS}
    for kind, name, rect in OPENINGS:
        if kind not in ("door", "open", "slider"):
            continue
        for room, direction in sides(rect):
            if not room:
                continue
            depth = clearance(kind, room)
            leaf = OPEN_LEAF.get(name)
            if leaf and ROOM_TYPE[room] != "toilet" and stands_free(leaf, room):
                depth = max(leaf[2] - leaf[0], leaf[3] - leaf[1]) + 0.50  # a way round its end
            keep[room].append(in_front_of(rect, direction, depth))
    for x0, y0, x1, y1 in OPEN_LEAF.values():
        room = nearest_room((x0 + x1) / 2, (y0 + y1) / 2)[1]
        keep[room].append((x0 - 0.02, y0 - 0.02, x1 + 0.02, y1 + 0.02))
    return keep


KEEP_CLEAR = floor_to_keep_clear()


# ---------------------------------------------------------------- walking past the furniture

LANE = 0.22  # half the width of the way kept free: tight, but compact flats have no more
STEP = 0.1


def touch(a, b):
    """Do two floor rects share an edge, with no wall between them?"""
    along_x, along_y = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return min(along_x, along_y) > -0.01 and max(along_x, along_y) > 0.6


def hall_around(room):
    """The room and every room that opens into it without a wall."""
    hall = [room]
    for name in hall:
        for other in ROOMS:
            if other not in hall and any(touch(a, b) for a in ROOMS[name] for b in ROOMS[other]):
                hall.append(other)
    return hall


def reachable_ways(room, *pieces):
    """The doors and openings of the hall you can walk between, with these pieces added."""
    hall = hall_around(room)
    ways = {}
    for kind, name, rect in OPENINGS:
        for side, direction in sides(rect):
            if side in hall and kind in ("door", "open", "slider"):
                ways[name] = in_front_of(rect, direction, 0.6)
    in_the_way = [
        (x0 - LANE, y0 - LANE, x1 + LANE, y1 + LANE)
        for x0, y0, x1, y1 in [*pieces, *(rect for name in hall for rect in TAKEN[name])]
    ]
    spots = {}  # free spot -> the ways in it belongs to
    for x0, y0, x1, y1 in (rect for name in hall for rect in ROOMS[name]):
        for i in range(math.ceil(x0 / STEP), int(x1 / STEP) + 1):
            for j in range(math.ceil(y0 / STEP), int(y1 / STEP) + 1):
                x, y = i * STEP, j * STEP
                beside = ((x - LANE, y), (x + LANE, y), (x, y - LANE), (x, y + LANE))
                if any(cell_at(*point, 1.0) == "#" for point in beside):
                    continue
                if not any(a < x < c and b < y < d for a, b, c, d in in_the_way):
                    spots[i, j] = {n for n, (a, b, c, d) in ways.items() if a <= x <= c and b <= y <= d}
    best, left = set(), set(spots)
    while left:
        queue, reached = [left.pop()], set()
        for i, j in queue:
            reached |= spots[i, j]
            for near in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if near in left:
                    left.remove(near)
                    queue.append(near)
        best = max(best, reached, key=len)
    return best


def leaves_a_way(room, *pieces):
    """Can you still reach every door of the hall that you could reach before?"""
    return len(reachable_ways(room, *pieces)) >= len(reachable_ways(room))


def is_free(room, rect, mind_doors=True):
    if any(overlaps(rect, other) for other in TAKEN[room]):
        return False
    return not (mind_doors and any(overlaps(rect, other) for other in KEEP_CLEAR[room]))


def fits(room, rect):
    return within(room, rect) and is_free(room, rect)


def reserve(room, *rects):
    """Mark floor as taken. Rects given in one call belong together, like a bed and its nightstands."""
    before = list(TAKEN[room])
    for a in rects:
        for b in before:
            overlap_x = min(a[2], b[2]) - max(a[0], b[0])
            overlap_y = min(a[3], b[3]) - max(a[1], b[1])
            if overlap_x > 0.06 and overlap_y > 0.06 and a != b:
                OVERLAPS.append((room, [round(v, 2) for v in a], [round(v, 2) for v in b]))
        TAKEN[room].append(a)


def report():
    """Pieces standing in each other are a mistake in a rule or in interior.py."""
    for room, a, b in OVERLAPS:
        note(room, f"two pieces overlap: {a} and {b}")


# ---------------------------------------------------------------- walls


def cell_at(x, y, z):
    def index(value, cuts):
        return next((i for i in range(len(cuts) - 1) if cuts[i] <= value < cuts[i + 1]), -1)

    return CELLS.get((index(x, xs), index(y, ys), index(z, zs)))


def wall_kind(x, y):
    """solid: wall all the way up; window: a low sill; high: a high sill; gap: a way through."""
    low, waist, eye, top = (cell_at(x, y, z) == "#" for z in (0.2, 1.0, 1.7, 2.3))
    if low and waist and eye and top:
        return "solid"
    if low and waist:
        return "high"
    if low and not eye:
        return "window"
    return "gap"


def wall_runs(room):
    """Stretches of wall of one kind: [face, wall_point(t), start, end, kind]; t runs along x or y."""
    runs = []
    for x0, y0, x1, y1 in ROOMS[room]:
        for face, along_x, line, low, high in (
            ("S", True, y0, x0, x1),
            ("N", True, y1, x0, x1),
            ("E", False, x0, y0, y1),
            ("W", False, x1, y0, y1),
        ):

            def wall_point(t, line=line, along_x=along_x):
                return (t, line) if along_x else (line, t)

            dx, dy = DIRECTION[face]
            count = max(1, round((high - low) / 0.05))
            size = (high - low) / count
            run = None
            for i in range(count):
                x, y = wall_point(low + size * (i + 0.5))
                kind = wall_kind(x - dx * 0.07, y - dy * 0.07)
                if run is None or run[4] != kind:
                    run = [face, wall_point, low + size * i, low + size * (i + 1), kind]
                    runs.append(run)
                else:
                    run[3] = low + size * (i + 1)
    return [run for run in runs if run[4] != "gap"]


def solid_reach(room, at, face):
    """How far the solid wall runs to the left (negative) and right of a point."""
    dx, dy = DIRECTION[face]

    def is_solid(along):
        x, y = point_at(at, face, 0, along)
        x_in, y_in = x + dx * 0.02, y + dy * 0.02
        return within(room, (x_in, y_in, x_in, y_in)) and wall_kind(x - dx * 0.09, y - dy * 0.09) == "solid"

    left = right = 0
    while is_solid(right + 0.03):
        right += 0.02
    while is_solid(left - 0.03):
        left -= 0.02
    return left, right


def find_place(
    room, depth, width, kinds=("solid",), front=0.6, score=None, faces="NESW", mind_doors=True, step=0.05
):
    """The best wall place for a piece, with `front` metres free before it.

    score(at, face, run, t) rates a place; by default the middle of the wall wins.
    Returns (score, at, face, run) or None.
    """
    best = None
    for run in wall_runs(room):
        face, wall_point, start, end, kind = run
        if kind not in kinds or face not in faces or end - start < width - 0.011:
            continue
        for t in places_along(start, end, width, step):
            at = wall_point(t)
            piece = footprint(at, face, 0, depth, -width / 2, width / 2)
            if not within(room, piece) or not is_free(room, piece, mind_doors):
                continue
            before = footprint(at, face, depth, depth + front, -width / 2 + 0.02, width / 2 - 0.02)
            if front and not (within(room, before) and is_free(room, before, mind_doors=False)):
                continue
            value = score(at, face, run, t) if score else -abs(t - (start + end) / 2)
            if best is None or value > best[0] + 1e-9:
                best = (value, at, face, run)
    return best


def places_along(start, end, width, step):
    """Middles of a piece slid along a wall, from both ends."""
    count = max(0, int((end - start - width) / step + 0.01))
    if not count:
        return [(start + end) / 2]
    places = []
    for i in range(count + 1):
        places += [start + width / 2 + i * step, end - width / 2 - i * step]
    return places


# ---------------------------------------------------------------- doors


def doorways(room):
    """The middles of the doors and openings of a room."""
    return [
        ((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2)
        for kind, _, rect in OPENINGS
        if kind in ("door", "open") and any(name == room for name, _ in sides(rect))
    ]


def door_dist(room, point):
    return min((math.hypot(point[0] - x, point[1] - y) for x, y in doorways(room)), default=3)


# ---------------------------------------------------------------- wall finishes


def away_from_wall(at, face, distance):
    return point_at(at, face, distance, 0)


def panel(room, at, face, material, depth=0.008, bottom=0, top=None):
    """A finish over the whole solid wall around a point."""
    left, right = solid_reach(room, at, face)
    wall_box("wallpanel", at, face, 0, depth, left, right, bottom, top or CEILING, material, bevel=0)
