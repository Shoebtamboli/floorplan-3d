"""Stairs that wind around an open well: up on the left, across the back, down to the landing on the right.

plan.json: "stairs": {"room", "x": [4 lines], "y": [4 lines, from the landing to the back], "steps": 5,
"flights": [{"base", "rise", "winders"}], "landings": [levels], "lift": {"names": [one for every landing]}}. A flight has `steps` treads on each of its
three straight parts and `winders` in each of the two corners.
"""

import math

import bkit as K
import bmesh

from flat.boxes import plan_box
from flat.materials import MATERIALS
from flat.project import ORIGIN_X, ORIGIN_Y, PLAN, ROOM_TOP

WAIST = 0.15  # slab under the steps
RAIL_HEIGHT = 0.95
POST_GAP = 0.15
# the lift in the well: a glass shaft beside the handrail, door to the landing in two leaves that slide behind each other
SHAFT_INSET, POST, DOOR_WIDE, DOOR_HIGH = 0.06, 0.05, 0.80, 2.10


class Stairs:
    def __init__(self, spec):
        self.room = spec["room"]
        self.x = [v - ORIGIN_X for v in spec["x"]]
        self.y = [v - ORIGIN_Y for v in spec["y"]]
        self.steps = spec["steps"]
        self.flights = spec["flights"]
        self.landings = spec["landings"]
        self.lift = spec.get("lift")
        self.well = (self.x[1], min(self.y[1], self.y[2]), self.x[2], max(self.y[1], self.y[2]))

    def for_page(self):
        return dict(room=self.room, x=self.x, y=self.y, steps=self.steps, flights=self.flights, landings=self.landings, lift=self.lift and {**self.lift, **self.shaft()})

    def shaft(self):
        """The glass around the lift and its door [from x, to x, height]."""
        x0, y0, x1, y1 = self.well
        rect = [x0 + SHAFT_INSET, y0 + SHAFT_INSET, x1 - SHAFT_INSET, y1 - SHAFT_INSET]
        first = rect[0] + POST + 0.02
        return dict(rect=rect, door=[first, first + DOOR_WIDE, DOOR_HIGH])

    def treads(self, winders):
        """[(corners, how far up the flight each corner is, in treads)]"""
        x0, x1, x2, x3 = self.x
        _, near, far, back = self.y
        n, w = self.steps, winders
        cut = lambda a, b, i: a + (b - a) * i / n
        found = []
        for i in range(n):
            a, b = cut(near, far, i), cut(near, far, i + 1)
            found.append(([(x0, a), (x1, a), (x1, b), (x0, b)], (i, i, i + 1, i + 1)))
        found += self.corner(w, n, (x1, far), (x0, far), (x0, back), (x1, back))
        for i in range(n):
            a, b = cut(x1, x2, i), cut(x1, x2, i + 1)
            t = n + w + i
            found.append(([(a, far), (a, back), (b, back), (b, far)], (t, t, t + 1, t + 1)))
        found += self.corner(w, 2 * n + w, (x2, far), (x2, back), (x3, back), (x3, far))
        for i in range(n):
            a, b = cut(far, near, i), cut(far, near, i + 1)
            t = 2 * n + 2 * w + i
            found.append(([(x2, a), (x3, a), (x3, b), (x2, b)], (t, t, t + 1, t + 1)))
        return found

    @staticmethod
    def corner(winders, first, pivot, start, corner, end):
        """The square corner cut into winders, as drawn: equal lengths along its two outer sides."""

        def edge(share):  # 0 at start, 1 at the outer corner, 2 at the end
            a, b, s = (start, corner, share) if share <= 1 else (corner, end, share - 1)
            return (a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s)

        pieces = []
        stops = [0, 0.5, 1.5, 2] if winders == 3 else [2 * i / winders for i in range(winders + 1)]
        for i, (low, high) in enumerate(zip(stops, stops[1:])):
            points, heights = [pivot, edge(low)], [first + i + 0.5, first + i]
            if low < 1 < high:
                points.append(corner)
                heights.append(first + i + 0.5)
            pieces.append((points + [edge(high)], (*heights, first + i + 1)))
        return pieces


STAIRS = Stairs(PLAN["stairs"]) if "stairs" in PLAN else None


def step_block(corners, heights, top, base, riser, material):
    """One tread: flat on top, its underside follows the slope of the flight."""
    mesh = bmesh.new()
    upper = [mesh.verts.new((x, -y, top)) for x, y in corners]
    lower = [mesh.verts.new((x, -y, max(base + t * riser - WAIST, base - WAIST))) for (x, y), t in zip(corners, heights)]
    mesh.faces.new(upper)
    if len(lower) == 4:  # a sloped underside may not be flat: two triangles
        mesh.faces.new((lower[2], lower[1], lower[0]))
        mesh.faces.new((lower[3], lower[2], lower[0]))
    else:
        mesh.faces.new(lower[::-1])
    for i in range(len(corners)):
        j = (i + 1) % len(corners)
        mesh.faces.new((upper[i], lower[i], lower[j], upper[j]))
    bmesh.ops.recalc_face_normals(mesh, faces=mesh.faces)
    K._obj("stair", mesh, [MATERIALS[material]])


def build_stairs():
    if not STAIRS:
        return
    K.STAGE[0] = "stairs"
    for flight in STAIRS.flights:
        treads = STAIRS.treads(flight["winders"])
        riser = flight["rise"] / (len(treads) + 1)
        for i, (corners, heights) in enumerate(treads):
            step_block(corners, heights, flight["base"] + (i + 1) * riser, flight["base"], riser, "trav")
        rail_along(flight, len(treads), riser)
    x0, x1, x2, x3 = STAIRS.x
    front, near = STAIRS.y[0], STAIRS.y[1]
    into = 1 if front > near else -1  # from the flights towards the landing
    for level in STAIRS.landings:
        if level == min(STAIRS.landings):
            continue
        plan_box("stair", x0, min(front, near), x3, max(front, near), level - WAIST, level, "trav", bevel=0)
        edge = sorted((near, near + into * 0.20))
        plan_box("stair", x0, edge[0], x3, edge[1], level - 0.60, level - WAIST, "paint", bevel=0)
        if not STAIRS.lift:
            guard((x1, near), (x2, near), level, level)
        if level == max(STAIRS.landings):  # nothing goes further up: a railing over the flight below
            guard((x0, near), (x1, near), level, level)
    if STAIRS.lift:
        build_shaft(into)


def build_shaft(into):
    """Black posts and glass from the lowest landing to the ceiling. The car and its doors move: the page draws them."""
    x0, y0, x1, y1 = STAIRS.shaft()["rect"]
    a, b, high = STAIRS.shaft()["door"]
    low, top = min(STAIRS.landings), ROOM_TOP[STAIRS.room]
    black = lambda *rect_and_heights: plan_box("stair_lift", *rect_and_heights, "black", bevel=0)
    glass = lambda *rect_and_heights: plan_box("stair_glass", *rect_and_heights, "glass", bevel=0)
    for x in (x0, x1 - POST):
        for y in (y0, y1 - POST):
            black(x, y, x + POST, y + POST, low, top)
    front = (y1 - POST, y1) if into > 0 else (y0, y0 + POST)
    back = (y0, y0 + POST) if into > 0 else (y1 - POST, y1)
    pane = lambda span: ((span[0] + span[1]) / 2 - 0.004, (span[0] + span[1]) / 2 + 0.004)
    left, right = pane((x0, x0 + POST)), pane((x1 - POST, x1))
    for level in STAIRS.landings:
        for bottom in (level - 0.05, level + high):
            if bottom < low:
                continue
            for span in (front, back):
                black(x0 + POST, span[0], x1 - POST, span[1], bottom, bottom + 0.05)
            for x in (x0, x1 - POST):
                black(x, y0 + POST, x + POST, y1 - POST, bottom, bottom + 0.05)
        black(b + 0.02, front[0], b + 0.05, front[1], level, level + high)
        if level > low:  # the sill between the landing and the car
            near, far = sorted((STAIRS.y[1], y1 if into > 0 else y0))
            plan_box("stair_lift", a, near, b, far, level - 0.05, level, "steel", bevel=0)
    # glass between the bars: all around, and in front beside and above the doors
    bars = sorted({bottom for level in STAIRS.landings for bottom in (level - 0.05, level + high) if bottom >= low} | {low - 0.05, top})
    for bottom, end in zip(bars, bars[1:]):
        z = (bottom + 0.05, end)
        glass(left[0], y0 + POST, left[1], y1 - POST, *z)
        glass(right[0], y0 + POST, right[1], y1 - POST, *z)
        glass(x0 + POST, pane(back)[0], x1 - POST, pane(back)[1], *z)
        is_door = any(abs(bottom + 0.05 - level) < 0.01 for level in STAIRS.landings)
        glass(b + 0.05 if is_door else x0 + POST, pane(front)[0], x1 - POST, pane(front)[1], *z)


def rail_along(flight, treads, riser):
    """Black posts and a walnut handrail on the side of the well."""
    x1, x2 = STAIRS.x[1:3]
    near, far = STAIRS.y[1:3]
    n, w = STAIRS.steps, flight["winders"]
    at = lambda t: flight["base"] + (t + 0.5) * riser
    guard((x1, near), (x1, far), at(0), at(n))
    guard((x1, far), (x2, far), at(n + w), at(2 * n + w))
    guard((x2, far), (x2, near), at(2 * n + 2 * w), at(treads))


def guard(start, end, z0, z1):
    middle = [(STAIRS.well[0] + STAIRS.well[2]) / 2, (STAIRS.well[1] + STAIRS.well[3]) / 2]
    inwards = lambda p: tuple(v + math.copysign(0.03, m - v) for v, m in zip(p, middle))
    (ax, ay), (bx, by) = inwards(start), inwards(end)
    count = max(2, round(math.hypot(bx - ax, by - ay) / POST_GAP))
    for i in range(count + 1):
        s = i / count
        x, y, z = ax + (bx - ax) * s, ay + (by - ay) * s, z0 + (z1 - z0) * s
        K.cyl("stair_post", x, -y, 0.007, z - 0.16, z + RAIL_HEIGHT, MATERIALS["black"], verts=8, bevel=0)
    K.tube("stair_rail", (ax, -ay, z0 + RAIL_HEIGHT), (bx, -by, z1 + RAIL_HEIGHT), 0.024, MATERIALS["walnut"], verts=12)
