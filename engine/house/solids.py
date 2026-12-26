"""The solid parts of a house, worked out from the plans of its floors. All numbers are metres.

The plans have y down the page, as everywhere in this skill. In here y points away from the road (minus the plan's y)
and z counts from the ground. Solids are painted one after the other into a grid: a later one cuts an earlier one.
"""

import json
import os

import numpy as np

WALL = SLAB = 0.15
HEADS = dict(open=(0, 2.35), door=(0, 2.12), vent=(1.65, 2.25), window=(0.45, 2.35), slider=(0, 2.35))  # as in flat/project.py
SMALL = 1e-6


class House:
    """folder: the lowest floor, with plan.json, floors.json and site.json."""

    def __init__(self, folder):
        read = lambda *path: json.load(open(os.path.join(folder, *path)))
        self.folder, self.site = os.path.abspath(folder), read("site.json")
        self.floors = [dict(folder=self.folder, level=0, name="")]
        if os.path.exists(f"{folder}/floors.json"):
            names = read("floors.json")
            self.floors[0]["name"] = names["name"]
            self.floors += [
                dict(folder=os.path.normpath(f"{folder}/{f['folder']}"), level=f["level"], name=f["name"]) for f in names["above"]
            ]
        self.up = -self.site["ground"]  # from the ground to the lowest floor
        for floor in self.floors:
            floor["plan"] = json.load(open(f"{floor['folder']}/plan.json"))
            floor["z"] = round(self.up + floor["level"], 4)
        self.stairs = self.floors[0]["plan"].get("stairs")
        self.solids, self.windows, self.railings, self.doors = [], [], [], []
        self.build()

    # ---------------------------------------------------------------- painting

    def box(self, rect, z0, z1, material="plaster"):
        x0, y0, x1, y1 = rect
        self.solids.append((material, x0, x1, -y1, -y0, z0, z1))

    def cut(self, rect, z0, z1):
        self.box(rect, z0, z1, None)

    def build(self):
        for floor in self.floors:
            self.slab(floor)
        for floor in self.floors:
            self.walls(floor)
        for material, *rect, z0, z1 in self.site.get("extra", []):
            self.box(rect, z0, z1, material)
        if self.stairs:
            room = self.stairs_room()
            low, high = self.up + room["bottom"], self.up + room["top"]
            around = [grown(rect, WALL) for rect in room["rects"]]
            for rect in around:
                self.box(rect, low - SLAB, high + SLAB)
        for floor in self.floors:
            self.openings(floor)
        if self.stairs:
            for rect in room["rects"]:
                self.cut(rect, low, high)
            self.openings(self.floors[0], in_stairs=True)

    def stairs_room(self):
        return self.floors[0]["plan"]["rooms"][self.stairs["room"]]

    def rooms(self, floor):
        """The rooms of a floor without the staircase, which runs through all of them."""
        name = self.stairs["room"] if self.stairs else None
        return {n: room for n, room in floor["plan"]["rooms"].items() if n != name}

    def slab(self, floor):
        rects = [rect for room in self.rooms(floor).values() for rect in room["rects"]]
        self.footprint = [f(r[i] for r in rects) + d for i, f, d in ((0, min, -WALL), (1, min, -WALL), (2, max, WALL), (3, max, WALL))]
        self.box(self.footprint, floor["z"] - SLAB, floor["z"])

    def walls(self, floor):
        z, height = floor["z"], floor["plan"]["height"]
        rooms = self.rooms(floor).values()
        for room in rooms:
            for rect in room["rects"]:
                self.box(grown(rect, WALL), z, z + height)
        for room in rooms:
            for rect in room["rects"]:
                self.cut(rect, z, z + room.get("top", height))

    def openings(self, floor, in_stairs=False):
        plan, z = floor["plan"], floor["z"]
        for o in plan["openings"]:
            sill, head = (o.get(key, usual) for key, usual in zip(("sill", "head"), HEADS[o["kind"]]))
            rect = o["rect"]
            of_stairs = bool(self.stairs) and floor["level"] == 0 and any(overlap(grown(r, WALL + 0.01), rect) for r in self.stairs_room()["rects"])
            if of_stairs != in_stairs:
                continue
            self.cut(rect, z + sill, z + head)
            along, at, a0, a1 = line_of(rect)
            mark = "s" if of_stairs else "t" if is_terrace(plan) else "1"
            if o["kind"] in ("window", "vent", "slider"):
                self.windows.append(dict(axis=along, at=at, a0=a0, a1=a1, z0=z + sill, z1=z + head, transom=o.get("transom"), mark=mark, split=o.get("split", o["kind"] == "window")))
            elif o["kind"] == "door" and not o.get("from_stairs") and (sill < 0 or is_outer_door(plan, rect)):
                self.doors.append((along, at, a0, a1, z + sill, z + head, mark))
        if in_stairs:
            return
        look = plan.get("railing", {})
        kerb, top, posts = look.get("curb", 0.10), look.get("top", 1.09), look.get("posts", 1.3)
        for rect in plan.get("rails", []):
            self.cut(rect, z + kerb, z + plan["height"])
            self.box(rect, z, z + kerb)
            self.railings.append((*line_of(rect), z, kerb, top, posts, "t" if is_terrace(plan) else "1"))

    # ---------------------------------------------------------------- the grid

    def paint(self):
        """All solids in one grid of cells -> (cell materials, the three rows of grid lines, names)"""
        names = [None]
        lines = [sorted({round(v, 4) for s in self.solids for v in s[1 + 2 * k : 3 + 2 * k]}) for k in range(3)]
        index = [{v: i for i, v in enumerate(row)} for row in lines]
        cells = np.zeros([len(row) - 1 for row in lines], np.uint8)
        for material, *edges in self.solids:
            if material not in names:
                names.append(material)
            spans = [slice(index[k][round(edges[2 * k], 4)], index[k][round(edges[2 * k + 1], 4)]) for k in range(3)]
            cells[tuple(spans)] = names.index(material)
        return cells, lines, names

    def around(self, floor):
        """Everything solid that is not this floor, as few boxes: it keeps sun and daylight out ("mass" of its plan)."""
        cells, lines, _ = self.paint()
        solid = cells > 0
        x, y, z = np.meshgrid(*[np.array([(a + b) / 2 for a, b in zip(row, row[1:])]) for row in lines], indexing="ij")
        plan, base, tops = floor["plan"], floor["z"], {floor["plan"]["height"]}
        keep = np.zeros(solid.shape, bool)
        if self.stairs and floor["level"]:  # the walls of the staircase belong to the lowest floor
            for x0, y0, x1, y1 in (grown(rect, WALL) for rect in self.stairs_room()["rects"]):
                keep |= (x > x0) & (x < x1) & (y > -y1) & (y < -y0)
        for room in plan["rooms"].values():
            low, high = base + room.get("bottom", 0) - 0.21, base + room.get("top", plan["height"])
            tops.add(room.get("top", plan["height"]))
            for x0, y0, x1, y1 in (grown(rect, WALL + 0.01) for rect in room["rects"]):
                hole = (x > x0) & (x < x1) & (y > -y1) & (y < -y0) & (z > low) & (z < high)
                solid &= ~(hole & ~keep if is_terrace(plan) else hole)
        boxes = []
        for (i, a), (j, b), (k, c) in joined(solid):
            bottom = lines[2][k] - base
            if min(abs(bottom - top) for top in tops) < 0.01:
                bottom += 0.02  # not in the same plane as the ceiling
            boxes.append([lines[0][i], -lines[1][b], lines[0][a], -lines[1][j], bottom, lines[2][c] - base])
        boxes.append([-60, -60, 60, 60, -base - 1, -base])  # the ground
        return [[round(float(v), 4) for v in box] for box in boxes]


def joined(solid):
    """The filled cells of a grid as few blocks: [((i, end), (j, end), (k, end))]"""
    solid = solid.copy()
    for i, j, k in zip(*np.nonzero(solid)):
        if not solid[i, j, k]:
            continue
        a, b, c = i + 1, j + 1, k + 1
        while c < solid.shape[2] and solid[i, j, c]:
            c += 1
        while b < solid.shape[1] and solid[i, b, k:c].all():
            b += 1
        while a < solid.shape[0] and solid[a, j:b, k:c].all():
            a += 1
        solid[i:a, j:b, k:c] = False
        yield (i, a), (j, b), (k, c)


def grown(rect, by):
    return [rect[0] - by, rect[1] - by, rect[2] + by, rect[3] + by]


def overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > SMALL and min(a[3], b[3]) - max(a[1], b[1]) > SMALL


def line_of(rect):
    """An opening as (axis it runs along, where it stands, from, to), with y away from the road."""
    x0, y0, x1, y1 = rect
    return ("x", -(y0 + y1) / 2, x0, x1) if x1 - x0 > y1 - y0 else ("y", (x0 + x1) / 2, -y1, -y0)


def is_terrace(plan):
    return any(room["type"] == "terrace" for room in plan["rooms"].values())


def is_outer_door(plan, rect):
    """Is this door seen from outside: on one side there is no room, or an open one?"""
    x0, y0, x1, y1 = rect
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = (0, 0.3) if x1 - x0 > y1 - y0 else (0.3, 0)
    rooms = [(room["type"], q) for room in plan["rooms"].values() for q in room["rects"]]
    for px, py in ((x - dx, y - dy), (x + dx, y + dy)):
        side = next((kind for kind, q in rooms if q[0] < px < q[2] and q[1] < py < q[3]), None)
        if side in (None, "balcony", "utility", "terrace"):
            return True
    return False
