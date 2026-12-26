"""Doors, windows, sliding doors and railings."""

import bkit as K

from flat.boxes import plan_box
from flat.project import OPENING, OPENINGS, PLAN, RAILS, ROOM_TYPE, ROOMS, opening_heights, sides, to_local
from flat.shell import inside

# Doors open into the more private of the two rooms.
PRIVACY = dict(
    passage=0,
    lobby=1,
    stairs=1,
    living=1,
    dining=1,
    kitchen=2,
    master=3,
    bedroom=3,
    study=3,
    pooja=3,
    store=3,
    utility=4,
    balcony=4,
    terrace=4,
    toilet=5,
)


class Frame:
    """An opening seen along its wall: `start` to `end`, whichever way the wall runs."""

    def __init__(self, rect, bottom, top):
        x0, y0, x1, y1 = rect
        self.along_x = x1 - x0 > y1 - y0
        self.start, self.end = (x0, x1) if self.along_x else (y0, y1)
        self.middle_line = (y0 + y1) / 2 if self.along_x else (x0 + x1) / 2
        self.bottom, self.top = bottom, top

    def bar(self, start, end, bottom, top, material, half_depth):
        line = self.middle_line
        if self.along_x:
            rect = (start, line - half_depth, end, line + half_depth)
        else:
            rect = (line - half_depth, start, line + half_depth, end)
        bevel = 0 if material in ("glass", "frost") else 0.003
        plan_box("frame", *rect, bottom, top, material, bevel=bevel)

    def surround(self, material, thickness, half_depth):
        self.bar(self.start, self.start + thickness, self.bottom, self.top, material, half_depth)
        self.bar(self.end - thickness, self.end, self.bottom, self.top, material, half_depth)
        self.bar(self.start, self.end, self.top - thickness, self.top, material, half_depth)


def build_openings():
    for kind, name, rect in OPENINGS:
        frame = Frame(rect, *opening_heights(kind, name))
        if kind == "door":
            frame.surround("walnut", 0.035, 0.085)
        elif kind == "slider":
            sliding_door(frame, one_side=OPENING[name].get("park") == "one")
        elif kind in ("window", "vent"):
            pane = "frost" if kind == "vent" else "glass"
            window(frame, pane, OPENING[name].get("split", kind == "window"), OPENING[name].get("transom"))


def window_surround(frame):
    frame.surround("upvc", 0.05, 0.035)
    sill = 0.05 if frame.bottom > 0 else 0.02
    frame.bar(frame.start, frame.end, frame.bottom, frame.bottom + sill, "upvc", 0.035)


def window(frame, pane, split, transom=None):
    """split: a bar down the middle, above the transom only if there is one, `transom` above the sill."""
    window_surround(frame)
    low = frame.bottom
    if transom:
        low += transom
        frame.bar(frame.start, frame.end, low, low + 0.05, "upvc", 0.035)
    if split:
        middle = (frame.start + frame.end) / 2
        frame.bar(middle - 0.025, middle + 0.025, low, frame.top, "upvc", 0.035)
    frame.bar(frame.start + 0.05, frame.end - 0.05, frame.bottom + 0.05, frame.top - 0.05, pane, 0.004)


def sliding_door(frame, one_side):
    """Panels parked at both ends, or stacked at one: the way through stays open."""
    window_surround(frame)
    width = (frame.end - frame.start) * 0.27
    panels = [(frame.start + 0.05, frame.start + width), (frame.end - width, frame.end - 0.05)]
    for left, right in panels[:1] if one_side else panels:
        top = frame.top
        frame.bar(left, left + 0.05, 0.02, top - 0.05, "upvc", 0.02)
        frame.bar(right - 0.05, right, 0.02, top - 0.05, "upvc", 0.02)
        frame.bar(left, right, 0.02, 0.09, "upvc", 0.02)
        frame.bar(left, right, top - 0.12, top - 0.05, "upvc", 0.02)
        frame.bar(left + 0.05, right - 0.05, 0.09, top - 0.12, "glass", 0.004)


# ---------------------------------------------------------------- door leaves


def open_leaf(name, rect):
    """Where a leaf rests when open: square to its wall, hinged at the end nearest a side wall."""
    opening = OPENING[name]
    if "leaf" in opening:
        return to_local(opening["leaf"])
    both = [side for side in sides(rect) if side[0]]
    if "into" in opening:
        room, direction = next(side for side in both if side[0] == opening["into"])
    else:
        room, direction = max(both, key=lambda side: PRIVACY[ROOM_TYPE[side[0]]])

    x, y = (rect[0] + rect[2]) / 2 + direction[0] * 0.2, (rect[1] + rect[3]) / 2 + direction[1] * 0.2
    part = next(part for part in ROOMS[room] if inside(part, x, y, 0.01))
    axis = 0 if rect[2] - rect[0] > rect[3] - rect[1] else 1  # the wall runs along this axis
    width = rect[axis + 2] - rect[axis] - 0.05

    def resting(end):
        across = 1 - axis
        hinge = rect[axis] + 0.01 if end == "low" else rect[axis + 2] - 0.05
        begin = rect[across + 2] if direction[across] > 0 else rect[across] - width
        leaf = [0, 0, 0, 0]
        leaf[axis], leaf[axis + 2] = hinge, hinge + 0.04
        leaf[across], leaf[across + 2] = begin, begin + width
        return tuple(leaf)

    def rating(end):
        to_side_wall = rect[axis] - part[axis] if end == "low" else part[axis + 2] - rect[axis + 2]
        return (blocks_another_way(resting(end), rect), to_side_wall)

    return resting(opening.get("hinge") or min(("low", "high"), key=rating))


def blocks_another_way(leaf, own_opening):
    return any(
        rect != own_opening
        and kind in ("door", "open", "slider")
        and rect[0] - 0.25 < leaf[2]
        and leaf[0] < rect[2] + 0.25
        and rect[1] - 0.25 < leaf[3]
        and leaf[1] < rect[3] + 0.25
        for kind, _, rect in OPENINGS
    )


OPEN_LEAF = {name: open_leaf(name, rect) for kind, name, rect in OPENINGS if kind == "door"}


def build_leaves():
    for name, leaf in OPEN_LEAF.items():
        sill, head = opening_heights("door", name)
        plan_box("door " + name, *leaf, sill + 0.01, head - 0.04, "walnut", bevel=0.003)
        opening = next(rect for kind, n, rect in OPENINGS if n == name and kind == "door")
        axis = 0 if leaf[2] - leaf[0] > leaf[3] - leaf[1] else 1
        door_middle = (opening[axis] + opening[axis + 2]) / 2
        low, high = leaf[axis], leaf[axis + 2]
        handle = high - 0.07 if abs(high - door_middle) > abs(low - door_middle) else low + 0.07
        if axis == 0:
            y = (leaf[1] + leaf[3]) / 2
            rect = (handle - 0.055, y - 0.05, handle + 0.055, y + 0.05)
        else:
            x = (leaf[0] + leaf[2]) / 2
            rect = (x - 0.05, handle - 0.055, x + 0.05, handle + 0.055)
        plan_box("door " + name, *rect, sill + 0.99, sill + 1.01, "steel", bevel=0.004)


def build_rails():
    """A low curb, a glass panel and a steel handrail.

    plan.json may ask for dark posts too: "railing": {"curb": 0.15, "top": 1.20, "posts": metres between them}
    """
    look = PLAN.get("railing", {})
    curb, top, spacing = look.get("curb", 0.10), look.get("top", 1.09), look.get("posts")
    metal = "black" if spacing else "steel"
    for x0, y0, x1, y1 in RAILS:
        plan_box("curb", x0, y0, x1, y1, -0.2, curb, "ext", bevel=0)

        def along_the_middle(half):
            if x1 - x0 > y1 - y0:
                return (x0, (y0 + y1) / 2 - half, x1, (y0 + y1) / 2 + half)
            return ((x0 + x1) / 2 - half, y0, (x0 + x1) / 2 + half, y1)

        plan_box("rail", *along_the_middle(0.006), curb, top - 0.04, "rail", bevel=0)
        plan_box("handrail", *along_the_middle(0.025), top - 0.04, top, metal, bevel=0.004)
        if spacing:
            rx0, ry0, rx1, ry1 = along_the_middle(0.02)
            length = max(rx1 - rx0, ry1 - ry0) - 0.04
            count = max(1, round(length / spacing))
            for i in range(count + 1):
                at = i * length / count
                post = (rx0 + at, ry0, rx0 + at + 0.04, ry1) if rx1 - rx0 > ry1 - ry0 else (rx0, ry0 + at, rx1, ry0 + at + 0.04)
                plan_box("handrail", *post, curb, top - 0.04, metal, bevel=0)


def build_joinery():
    K.STAGE[0] = "joinery"
    build_openings()
    build_leaves()
    build_rails()
