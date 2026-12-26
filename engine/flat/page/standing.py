"""Where you can stand, where you land in each room, how doors swing, where the switches go."""

import math

import bpy
import numpy as np

from flat.boxes import DIRECTION, footprint, wall_box
from flat.joinery import OPEN_LEAF
from flat.page.parts import mesh_copy
from flat.placing import FOCUS, cell_at, within
from flat.project import (
    ENTRANCES,
    MAIN_RECT,
    MAX_X,
    MAX_Y,
    MIN_X,
    MIN_Y,
    OPENINGS,
    ORIGIN_X,
    ORIGIN_Y,
    PLAN,
    ROOM_BOTTOM,
    ROOMS,
    nearest_room,
    opening_heights,
    sides,
)

BODY = 0.17  # radius
GRID = 0.05
SWITCH_HEIGHT = 1.22

# The fan you look along from a standing point: 15 directions, a step every 4 cm up to 4 m.
FAN = np.radians(np.arange(-35, 36, 5))
FAN_WEIGHT = np.where(np.abs(np.arange(15) - 7) < 3, 1.6, 1.0)
VIEW_STEPS = np.cumsum([0.1] + [0.04] * 98)


# ---------------------------------------------------------------- doors


def door_swings():
    """For the page: hinge point, direction of the leaf when open and closed, the rooms on each side."""
    swings = []
    for name, leaf in OPEN_LEAF.items():
        opening = next(rect for kind, n, rect in OPENINGS if n == name and kind == "door")
        sill = opening_heights("door", name)[0]
        door_x, door_y = (opening[0] + opening[2]) / 2, (opening[1] + opening[3]) / 2
        leaf_x, leaf_y = (leaf[0] + leaf[2]) / 2, (leaf[1] + leaf[3]) / 2
        if leaf[2] - leaf[0] > leaf[3] - leaf[1]:
            ends = [(leaf[0], leaf_y), (leaf[2], leaf_y)]
        else:
            ends = [(leaf_x, leaf[1]), (leaf_x, leaf[3])]
        # the hinge is the end that touches the opening
        hinge, tip = sorted(ends, key=lambda p: (p[0] - door_x) ** 2 + (p[1] - door_y) ** 2)
        width = math.hypot(tip[0] - hinge[0], tip[1] - hinge[1])
        along_x = opening[2] - opening[0] > opening[3] - opening[1]
        if along_x:
            closed = (1 if door_x > hinge[0] else -1, 0)
            beside = [nearest_room(door_x, door_y + s) for s in (-0.25, 0.25)]
        else:
            closed = (0, 1 if door_y > hinge[1] else -1)
            beside = [nearest_room(door_x + s, door_y) for s in (-0.25, 0.25)]
        swings.append(
            dict(
                id=name,
                hinge=hinge,
                open=[(tip[0] - hinge[0]) / width, (tip[1] - hinge[1]) / width],
                closed=closed,
                w=width,
                rooms=[room if distance < 0.01 and ROOM_BOTTOM[room] <= sill else None for distance, room in beside],
                z=sill,
                alongX=along_x,
            )
        )
    return swings


# ---------------------------------------------------------------- the floor as a grid


class Floor:
    """A 5 cm grid over the flat, walked from the front door with every door standing open."""

    def __init__(self, parts):
        self.x, self.y = np.meshgrid(
            np.arange(MIN_X - 0.2, MAX_X + 0.2, GRID),
            np.arange(MIN_Y - 0.2, MAX_Y + 0.2, GRID),
            indexing="ij",
        )
        self.clearance = np.full(self.x.shape, 9.0)
        for x0, y0, x1, y1 in parts.colliders + [list(leaf) for leaf in OPEN_LEAF.values()]:
            dx = np.maximum(np.maximum(x0 - self.x, 0), self.x - x1)
            dy = np.maximum(np.maximum(y0 - self.y, 0), self.y - y1)
            self.clearance = np.minimum(self.clearance, np.hypot(dx, dy))
        self.blocks_view = np.zeros(self.x.shape, bool)
        for x0, y0, x1, y1 in parts.tall + parts.colliders[: parts.wall_count]:
            self.blocks_view |= (
                (self.x >= x0 - 0.02) & (self.x <= x1 + 0.02) & (self.y >= y0 - 0.02) & (self.y <= y1 + 0.02)
            )

        entrance = next(rect for _, name, rect in OPENINGS if name == "Entrance")
        ways_in = [side for side in sides(entrance) if side[0]]
        into = next((o.get("into") for o in PLAN["openings"] if o["name"] == "Entrance"), None)
        self.entry_room, (dx, dy) = next((side for side in ways_in if side[0] == into), ways_in[0])
        self.entry = (
            (entrance[0] + entrance[2]) / 2 + dx * 0.5,
            (entrance[1] + entrance[3]) / 2 + dy * 0.5,
        )
        self.ahead = (self.entry[0] + dx * 3, self.entry[1] + dy * 3)
        self.reachable = self.walk_from(self.entry)
        for _, name, (x0, y0, x1, y1) in OPENINGS:
            if name in ENTRANCES and name != "Entrance":  # a second home on this floor
                dx, dy = next(way for room, way in sides((x0, y0, x1, y1)) if room)
                self.reachable |= self.walk_from(((x0 + x1) / 2 + dx * 0.5, (y0 + y1) / 2 + dy * 0.5))
        self.reachable_points = np.argwhere(self.reachable)

    def walk_from(self, point):
        standable = self.clearance >= BODY
        distance = np.hypot(self.x - point[0], self.y - point[1]) + 9 * ~standable
        start = tuple(np.unravel_index(np.argmin(distance), distance.shape))
        reached = np.zeros(standable.shape, bool)
        reached[start] = True
        queue = [start]
        while queue:
            i, j = queue.pop()
            for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                inside = 0 <= a < standable.shape[0] and 0 <= b < standable.shape[1]
                if inside and standable[a, b] and not reached[a, b]:
                    reached[a, b] = True
                    queue.append((a, b))
        return reached

    def clearance_at(self, point):
        distance = np.hypot(self.x - point[0], self.y - point[1])
        return self.clearance[np.unravel_index(np.argmin(distance), distance.shape)]

    def distance_to_reachable(self, x, y):
        i, j = self.reachable_points.T
        return float(np.hypot(self.x[i, j] - x, self.y[i, j] - y).min())

    def is_behind_door(self, x, y, room):
        """Does an open door hide this wall point from most places in the room within 1.5 m?"""
        i, j = self.reachable_points.T
        from_x, from_y = self.x[i, j], self.y[i, j]
        near = np.hypot(from_x - x, from_y - y) < 1.5
        in_room = np.zeros(len(near), bool)
        for x0, y0, x1, y1 in ROOMS[room]:
            in_room |= (from_x > x0) & (from_x < x1) & (from_y > y0) & (from_y < y1)
        from_x, from_y = from_x[near & in_room, None], from_y[near & in_room, None]
        if not len(from_x):
            return True
        steps = np.linspace(0, 1, 60)
        line_x, line_y = x + (from_x - x) * steps, y + (from_y - y) * steps
        hidden = np.zeros(len(from_x), bool)
        for x0, y0, x1, y1 in OPEN_LEAF.values():
            inside = (line_x > x0 - 0.02) & (line_x < x1 + 0.02) & (line_y > y0 - 0.02) & (line_y < y1 + 0.02)
            hidden |= inside.any(axis=1)
        return hidden.mean() > 0.5

    def view(self, x, y, target):
        """How much of a room you see: mean clear depth over a 70 degree fan, up to 4 m.

        Anything right in front of your face counts against the place.
        """
        ahead = math.atan2(target[1] - y, target[0] - x)
        angles = ahead + FAN[:, None]
        i = np.rint((x + VIEW_STEPS * np.cos(angles) - self.x[0, 0]) / GRID).astype(int)
        j = np.rint((y + VIEW_STEPS * np.sin(angles) - self.y[0, 0]) / GRID).astype(int)
        rows, columns = self.blocks_view.shape
        outside = (i < 0) | (i >= rows) | (j < 0) | (j >= columns)
        blocked = outside | self.blocks_view[i.clip(0, rows - 1), j.clip(0, columns - 1)]
        blocked[:, -1] = True  # the last step is as far as we look
        depth = VIEW_STEPS[blocked.argmax(axis=1)]
        penalty = np.where(depth < 0.75, 4, np.where(depth < 1.1, 1.5, 0))
        return float((depth * FAN_WEIGHT - penalty).sum() / 18)


# ---------------------------------------------------------------- landing spots


def landing_spots(floor):
    """room -> [x, y, look x, look y]"""
    spots = {}
    for room in ROOMS:
        x0, y0, x1, y1 = MAIN_RECT[room]
        target = FOCUS.get(room) or ((x0 + x1) / 2, (y0 + y1) / 2)
        spot = best_view(floor, room, target)
        if spot:
            spots[room] = [round(v, 2) for v in (*spot, *target)]
        else:
            print("UNREACHABLE", room, "- move the furniture or widen the way in")
    if "Entrance" in OPEN_LEAF and floor.clearance_at(floor.entry) >= 0.2:
        spots[floor.entry_room] = [round(v, 2) for v in (*floor.entry, *floor.ahead)]
    for room, (x, y, look_x, look_y) in PLAN.get("start", {}).items():
        spots[room] = [x - ORIGIN_X, y - ORIGIN_Y, look_x - ORIGIN_X, look_y - ORIGIN_Y]
    return spots


def best_view(floor, room, target):
    best = None
    for i, j in zip(*np.nonzero(floor.reachable & (floor.clearance >= 0.21))):
        x, y = float(floor.x[i, j]), float(floor.y[i, j])
        well_inside = all(
            within(room, (x + dx, y + dy, x + dx, y + dy)) for dx in (-0.15, 0.15) for dy in (-0.15, 0.15)
        )
        if (i + j) % 2 or not well_inside:
            continue
        distance = math.hypot(x - target[0], y - target[1])
        score = floor.view(x, y, target) + 0.22 * min(distance, 3.4) + min(float(floor.clearance[i, j]), 0.5)
        if distance < 0.9:
            score -= 4
        if best is None or score > best[0]:
            best = (score, x, y)
    return best[1:] if best else None


def warn_about_cut_off_rooms(floor):
    for room, rects in ROOMS.items():
        free = np.zeros(floor.x.shape, bool)
        for x0, y0, x1, y1 in rects:
            free |= (floor.x > x0) & (floor.x < x1) & (floor.y > y0) & (floor.y < y1)
        free &= floor.clearance >= BODY + 0.03
        total, reached = int(free.sum()), int((free & floor.reachable).sum())
        if total and reached / total < 0.75:
            print(
                f"CUT OFF {room}: only {100 * reached // total}% of its free floor "
                "can be reached with the doors open"
            )


# ---------------------------------------------------------------- light switches


def switch_places(parts, floor):
    """room -> (point on the wall, face): beside a way in, on solid wall, nothing in front of it."""
    places = {}
    for room in ROOMS:
        place = find_switch_place(room, parts, floor)
        if place:
            places[room] = place
        else:
            print("NO WALL FOR A SWITCH", room)
    for room, (x, y, face) in PLAN.get("switches", {}).items():
        places[room] = ((x - ORIGIN_X, y - ORIGIN_Y), face)
    return places


def find_switch_place(room, parts, floor):
    ways_in = [
        rect
        for kind, _, rect in OPENINGS
        if kind in ("door", "open", "slider") and any(name == room for name, _ in sides(rect))
    ]
    best = None
    for face, x, y in points_along_walls(room):
        if not switch_fits(room, face, x, y, parts, floor):
            continue
        # 20 cm from the nearest way in is just right
        score = min((abs(distance_to_rect(x, y, rect) - 0.2) for rect in ways_in), default=0)
        if best is None or score < best[0]:
            best = (score, (round(x, 3), round(y, 3)), face)
    return best[1:] if best else None


def points_along_walls(room):
    for x0, y0, x1, y1 in ROOMS[room]:
        for face, along_x, line, low, high in (
            ("S", True, y0, x0, x1),
            ("N", True, y1, x0, x1),
            ("E", False, x0, y0, y1),
            ("W", False, x1, y0, y1),
        ):
            for i in range(int((high - low - 0.2) / 0.05) + 1):
                t = low + 0.1 + 0.05 * i
                yield (face, t, line) if along_x else (face, line, t)


def switch_fits(room, face, x, y, parts, floor):
    dx, dy = DIRECTION[face]
    along_x = dx == 0
    for shift in (-0.08, 0, 0.08):
        behind = (x - dx * 0.07 + shift * along_x, y - dy * 0.07 + shift * (not along_x))
        if cell_at(*behind, SWITCH_HEIGHT) != "#":
            return False
    if cell_at(x + dx * 0.02, y + dy * 0.02, SWITCH_HEIGHT) == "#":
        return False  # a column stands in front
    plate = footprint((x, y), face, 0, 0.08, -0.06, 0.06)
    if any(
        a[0] < plate[2] and a[2] > plate[0] and a[1] < plate[3] and a[3] > plate[1]
        for a in parts.beside_walls
    ):
        return False
    if floor.distance_to_reachable(x + dx * 0.45, y + dy * 0.45) > 0.6:
        return False
    return not floor.is_behind_door(x + dx * 0.03, y + dy * 0.03, room)


def distance_to_rect(x, y, rect):
    return math.hypot(max(rect[0] - x, 0, x - rect[2]), max(rect[1] - y, 0, y - rect[3]))


def add_switches(parts, places):
    """Builds the switches; returns room -> [x, y, height] for the page."""
    positions = {}
    for room, (at, face) in places.items():
        plate = wall_box("switch", at, face, 0, 0.012, -0.045, 0.045, 1.15, 1.29, "white", bevel=0.003)
        rocker = wall_box("switch", at, face, 0.012, 0.018, -0.018, 0.018, 1.185, 1.255, "black", bevel=0.002)
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        for piece in (plate, rocker):
            parts.add("switch|" + room, mesh_copy(piece, piece.matrix_world, "switch", depsgraph))
        for piece in (plate, rocker):
            bpy.data.objects.remove(piece)
        dx, dy = DIRECTION[face]
        positions[room] = [at[0] + dx * 0.02, at[1] + dy * 0.02, SWITCH_HEIGHT]
    return positions
