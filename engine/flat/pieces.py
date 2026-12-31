"""The names and sizes of the furniture, for "Measurements" on the page.

What is made inside `with piece("Sofa"):` is one piece; `@piece("Sofa")` does the same for a function. A piece inside
another one (the chair of a desk) counts for itself. Sizes come from the finished shapes, not from the plan.

What `furnish` makes is loose: it goes when the page empties the rooms. What is built in is made under `built_in()`.
"""

import math
from contextlib import contextmanager

import bpy
import numpy as np

from flat.project import ROOM_BOTTOM, ROOM_TOP, ROOMS, has_roof, nearest_room, scene

FLAT = 0.03  # metres: a rug, you walk over it
ON_THE_WALL = 0.7  # what starts higher takes no floor
CELL = 0.02

PIECES = []  # [(name, names of its objects)]
BUILT_IN = set()  # names of objects
LOOSE = set()


@contextmanager
def built_in():
    """Stays in an empty flat: the kitchen platform, a basin, a lowered ceiling. Also for a whole function."""
    before = {thing.name for thing in scene.objects}
    yield
    BUILT_IN.update({thing.name for thing in scene.objects} - before)


@contextmanager
def loose():
    """All that is made here, except what is built in."""
    before = {thing.name for thing in scene.objects}
    yield
    LOOSE.update({thing.name for thing in scene.objects} - before - BUILT_IN)


@contextmanager
def piece(name, without=()):
    """without: beginnings of object names that do not count, like the blanket that hangs over a bed."""
    before, count = {thing.name for thing in scene.objects}, len(PIECES)
    yield
    own = {thing.name for thing in scene.objects if thing.type != "LIGHT" and not thing.name.startswith(tuple(without))} - before
    for _, others in PIECES[count:]:
        own -= others
    PIECES.append((name, own))


def corners_of(names):
    """Every corner of these shapes in plan metres: [[x, y, height]]"""
    found, shapes = [], []
    for thing in filter(None, map(scene.objects.get, names)):  # a shape that only cut a hole is gone
        if thing.instance_collection:  # a plant: one model, placed many times
            shapes += [(thing.matrix_world @ one.matrix_world, one) for one in thing.instance_collection.objects]
        else:
            shapes.append((thing.matrix_world, thing))
    for turn, thing in shapes:
        if thing.type != "MESH" or not thing.data.vertices:
            continue
        points = np.empty(len(thing.data.vertices) * 3)
        thing.data.vertices.foreach_get("co", points)
        turn = np.array(turn)
        found.append(points.reshape(-1, 3) @ turn[:3, :3].T + turn[:3, 3])
    return np.concatenate(found) * (1, -1, 1) if found else np.empty((0, 3))


def hull(points):
    """The outline round points on the floor."""
    points = sorted(set(map(tuple, np.round(points, 4).tolist())))

    def half(points):
        line = []
        for x, y in points:
            while len(line) > 1 and (line[-1][0] - line[-2][0]) * (y - line[-2][1]) <= (line[-1][1] - line[-2][1]) * (x - line[-2][0]):
                line.pop()
            line.append((x, y))
        return line[:-1]

    return np.array(half(points) + half(points[::-1]))


def tightest_box(outline):
    """(middle, width, depth, turn) of the smallest box round it. Straight, unless a turned one is clearly smaller."""
    best = None
    for degrees in range(0, 90, 3):
        turn = math.radians(degrees)
        across = np.array([[math.cos(turn), math.sin(turn)], [-math.sin(turn), math.cos(turn)]])
        seen = outline @ across.T
        low, high = seen.min(axis=0), seen.max(axis=0)
        width, depth = high - low
        if best is None or width * depth < best[0]:
            best = (width * depth * (0.93 if degrees == 0 else 1), ((low + high) / 2) @ across, width, depth, turn)
    return best[1:]


def covered(outline, x, y):
    """Which of these points lie inside the outline?"""
    inside = np.ones(x.shape, bool)
    for (ax, ay), (bx, by) in zip(outline, np.roll(outline, -1, axis=0)):
        inside &= (bx - ax) * (y - ay) - (by - ay) * (x - ax) >= 0
    return inside


def measure():
    """-> {room: {"area", "taken", "built", "high", "things": [{"name", "at", "box", "turn", "takes", "stays"}]}}, in metres.

    at: the middle on the plan and the underside, the floor for what stands on it; box: width, depth, height; takes: its floor in square metres.
    taken: the floor under all furniture together, a chair under a table counted once; built: under what is built in.
    high: floor to ceiling, or false.
    """
    bpy.context.view_layer.update()
    rooms = {
        room: {"area": 0, "taken": 0, "built": 0, "high": has_roof(room) and round(ROOM_TOP[room] - ROOM_BOTTOM[room], 3), "things": []}
        for room in ROOMS
    }
    outlines, fixed = [], []
    for name, objects in PIECES:
        corners = corners_of(objects)
        if not len(corners):
            continue
        low, high = float(corners[:, 2].min()), float(corners[:, 2].max())
        outline = hull(corners[:, :2])
        (x, y), width, depth, turn = tightest_box(outline)
        stands = low < ON_THE_WALL and high - low > FLAT
        if stands:
            outlines.append(outline)
            if not objects & LOOSE:
                fixed.append(outline)
            low = min(low, 0)  # legs or not, its height counts from the floor
        ring = np.roll(outline, -1, axis=0)
        takes = abs((outline[:, 0] * ring[:, 1] - ring[:, 0] * outline[:, 1]).sum()) / 2 if stands else 0
        rooms[nearest_room(x, y)[1]]["things"].append(
            {
                "name": name,
                "at": [round(float(v), 3) for v in (x, y, low)],
                "box": [round(float(v), 3) for v in (width, depth, high - low)],
                "turn": round(turn, 4),
                "takes": round(float(takes), 3),
                "stays": not objects & LOOSE,
            }
        )
    for room, rects in ROOMS.items():
        for x0, y0, x1, y1 in rects:
            x, y = np.meshgrid(np.arange(x0 + CELL / 2, x1, CELL), np.arange(y0 + CELL / 2, y1, CELL))
            size = (x1 - x0) * (y1 - y0)
            rooms[room]["area"] += size
            for key, shapes in (("taken", outlines), ("built", fixed)):
                under = np.zeros(x.shape, bool)
                for outline in shapes:
                    under |= covered(outline, x, y)
                rooms[room][key] += size * float(under.mean())
        for key in ("area", "taken", "built"):
            rooms[room][key] = round(rooms[room][key], 3)
    return rooms
