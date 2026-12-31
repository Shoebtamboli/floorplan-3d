"""Kitchen: one counter under the window and, where it fits, a second one round the corner."""

import math

import bkit as K

from flat.boxes import DIRECTION, footprint, plan_box, point_at, wall_box
from flat.furniture.decor import vase
from flat.furniture.extras import fruit_bowl, wall_unit
from flat.furniture.kitchen import (
    burners,
    chimney,
    clay_pot,
    counter,
    cutting_board,
    dish_cloth,
    fridge,
    hob,
    jars,
    kettle,
    pressure_cooker,
    sink,
    soap,
    socket,
)
from flat.pieces import built_in, piece
from flat.placing import FOCUS, OPPOSITE, TAKEN, door_dist, find_place, fits, note, reserve, wall_runs
from flat.project import MAIN_RECT

COUNTER_DEPTH = 0.64
MIN_COUNTER = 1.2
FRIDGE_SPACE = 0.70  # along the wall
HOB_HALF = 0.36  # half the width kept free above the hob, for the hood


class WallLine:
    """One wall from corner to corner, windows included. Positions t run along the plan's x or y."""

    def __init__(self, face, wall_point, start, end, kind):
        self.face, self.wall_point, self.start, self.end = face, wall_point, start, end
        self.stretches = [(start, end, kind)]

    def continues_with(self, face, wall_point, start):
        same_line = self.face == face and self.wall_point(0) == wall_point(0)
        return same_line and abs(self.end - start) < 0.03

    def extend(self, start, end, kind):
        self.end = end
        self.stretches.append((start, end, kind))

    def openings(self, start, end):
        """Windows between two positions: [(start, end)]"""
        cut = [(max(a, start), min(b, end)) for a, b, kind in self.stretches if kind != "solid"]
        return [(a, b) for a, b in cut if b - a > 0.05]


class Side:
    """A stretch of counter seen from the room: `at` is its middle, left and right run along it."""

    def __init__(self, line, start, end):
        middle = (start + end) / 2
        dx, dy = DIRECTION[line.face]
        sign = 1 if dx - dy > 0 else -1
        self.at, self.face = line.wall_point(middle), line.face
        self.left, self.right = -(end - start) / 2, (end - start) / 2
        self.windows = sorted(
            tuple(sorted(((a - middle) * sign, (b - middle) * sign))) for a, b in line.openings(start, end)
        )

    @property
    def length(self):
        return self.right - self.left

    def has_window_at(self, along, half_width):
        half_width -= 0.01  # a hood may touch the window frame
        return any(a < along + half_width and b > along - half_width for a, b in self.windows)

    def rect(self):
        return footprint(self.at, self.face, 0, COUNTER_DEPTH, self.left, self.right)

    def solid_parts(self, margin=0.0):
        """The stretches between the windows."""
        edges = [self.left]
        for a, b in self.windows:
            edges += [a - margin, b + margin]
        edges.append(self.right)
        return list(zip(edges[::2], edges[1::2]))


def kitchen(room):
    lines = [(line, *longest_free_stretch(room, line)) for line in wall_lines(room)]
    lines = [entry for entry in lines if entry[2] - entry[1] >= MIN_COUNTER]
    if not lines:
        note(room, "no wall takes a counter; lay this room out by hand")
        return

    def worth(entry):  # long, and better still with a window over the sink
        line, start, end = entry
        has_window = any(kind != "solid" for _, _, kind in line.stretches)
        return min(end - start, 3.2) + (1.5 if has_window else 0)

    line, start, end = max(lines, key=worth)
    end = min(end, start + 3.6)
    corner = find_second_counter(room, lines, line, start, end)
    start, end = place_fridge(room, line, start, end, corner)

    main = Side(line, start, end)
    reserve(room, main.rect())
    cut = counter(room, main.at, main.face, main.left, main.right, skip=main.windows)
    sink_at = place_sink(main, corner, cut)

    second = Side(corner["line"], *corner["counter"]) if corner else None
    if second:
        counter(room, second.at, second.face, second.left, second.right, skip=second.windows)
        reserve(room, second.rect())
        hob_side, hob_at = second, 0
        if second.length / 2 > 0.72 and not second.windows:
            place_shelves(second)
    else:
        hob_side, hob_at = main, beside_the_sink(main, sink_at)
    place_hob(room, hob_side, hob_at)

    hob_on_main = hob_at if hob_side is main else None
    place_wall_units(room, main, hob_on_main)
    place_decoration(main, sink_at, hob_on_main)
    place_mat(room, main, sink_at, bool(corner))
    FOCUS[room] = point_at(main.at, main.face, 0.4, 0)


# ---------------------------------------------------------------- finding the places


def wall_lines(room):
    lines = []
    for face, wall_point, start, end, kind in wall_runs(room):
        if lines and lines[-1].continues_with(face, wall_point, start):
            lines[-1].extend(start, end, kind)  # a counter may run on under a window
        else:
            lines.append(WallLine(face, wall_point, start, end, kind))
    return lines


def longest_free_stretch(room, line, step=0.05):
    """The longest part of a wall whose counter-deep strip is clear of doors."""
    count = int(round((line.end - line.start) / step))
    best, begin = (0, 0), None
    for i in range(count + 1):
        middle = line.wall_point(line.start + step * (i + 0.5))
        free = i < count and fits(room, footprint(middle, line.face, 0, COUNTER_DEPTH, -0.025, 0.025))
        if free and begin is None:
            begin = i
        if not free and begin is not None:
            best, begin = max(best, (i - begin, begin)), None
    length, first = best
    return line.start + step * first, line.start + step * (first + length)


def find_second_counter(room, lines, main, start, end):
    """A counter round the corner of the main one, if an aisle and a place for the fridge are left.

    Returns {"line", "counter": (start, end), "fridge": position} or None.
    """
    x0, y0, x1, y1 = MAIN_RECT[room]
    runs_along_x = DIRECTION[main.face][1] != 0
    if ((x1 - x0) if runs_along_x else (y1 - y0)) < 1.62:
        return None
    main_wall = main.wall_point(0)[1 if runs_along_x else 0]
    for line, low, high in lines:
        if line.face in (main.face, OPPOSITE[main.face]):
            continue
        side_wall = line.wall_point(0)[0 if DIRECTION[line.face][0] else 1]
        if min(abs(side_wall - start), abs(side_wall - end)) > 0.03:
            continue
        if min(abs(low - main_wall), abs(high - main_wall)) > 0.05:
            continue
        length = min(high - low, 2.6)
        if length < 1.25:
            continue

        from_low = abs(low - main_wall) < 0.05  # which end touches the main counter
        low, high = (low, low + length) if from_low else (high - length, high)
        fridge_part = (high - 0.68, high) if from_low else (low, low + 0.68)
        blocked = any(
            kind != "solid" and b > fridge_part[0] + 0.01 and a < fridge_part[1] - 0.01
            for a, b, kind in line.stretches
        )
        if blocked or length - 1.30 < 0.75:  # nothing sensible would be left for the hob
            return None
        if from_low:
            return dict(line=line, counter=(low + 0.60, high - FRIDGE_SPACE), fridge=high - 0.34)
        return dict(line=line, counter=(low + FRIDGE_SPACE, high - 0.60), fridge=low + 0.34)
    return None


def place_fridge(room, line, start, end, corner):
    """At the free end of the second counter, on another wall, or at the end of the only counter.

    Returns the main counter's (start, end), shorter if the fridge took a part of it.
    """
    place = None
    if corner:
        place = (corner["line"].wall_point(corner["fridge"]), corner["line"].face)
    else:
        main = Side(line, start, end)
        TAKEN[room].append(main.rect())  # only while the fridge looks for a place
        found = find_place(
            room,
            0.66,
            0.68,
            front=0.6,
            faces=[face for face in "NESW" if face != line.face],
            score=lambda at, face, run, t: -math.hypot(at[0] - main.at[0], at[1] - main.at[1]),
        )
        TAKEN[room].pop()
        if found:
            place = (found[1], found[2])
        elif end - start > 2.6:
            at_start = door_dist(room, line.wall_point(start)) <= door_dist(room, line.wall_point(end))
            place = (line.wall_point(start + 0.34 if at_start else end - 0.34), line.face)
            start, end = (start + FRIDGE_SPACE, end) if at_start else (start, end - FRIDGE_SPACE)
    if place:
        reserve(room, footprint(*place, 0, 0.66, -0.33, 0.33))
        fridge(room, *place)
    else:
        note(room, "no place for a fridge")
    return start, end


def beside_the_sink(side, sink):
    left, right = side.left + 0.45, side.right - 0.45
    return left if sink - left > 0.70 or side.right - sink < sink - side.left else right


# ---------------------------------------------------------------- putting things there


def place_sink(side, corner, cut):
    """Under the widest window, else three quarters along. Returns its position."""
    if side.windows:
        middle = sum(max(side.windows, key=lambda window: window[1] - window[0])) / 2
    else:
        middle = side.left + side.length * (0.72 if corner else 0.75)
    middle = min(max(middle, side.left + 0.42), side.right - 0.42)
    sink(side.at, side.face, middle, cut)
    return middle


@built_in()
def place_shelves(side):
    """Two open shelves on either side of the hood, with vases."""
    for left, right in ((side.left + 0.02, -HOB_HALF), (HOB_HALF, side.right - 0.02)):
        for z in (1.50, 1.86):
            wall_box("shelf", side.at, side.face, 0, 0.27, left, right, z, z + 0.035, "walnut", bevel=0.002)
        x, y = point_at(side.at, side.face, 0.14, (left + right) / 2)
        vase(x, y, 1.535, 0.20, "chalk", 2)
        vase(x, y, 1.895, 0.22, "clayp", 0)


def place_hob(room, side, middle):
    at, face = side.at, side.face
    hob(at, face, middle)
    back_left, back_right, *_ = burners(middle)
    clay_pot(at, face, *back_left)
    pressure_cooker(at, face, *back_right)
    if not side.has_window_at(middle, 0.30):
        chimney(room, at, face, middle)


def place_wall_units(room, side, hob):
    """Cupboards on the solid wall above the counter, leaving out the windows and the hood."""
    for left, right in side.solid_parts(margin=0.03):
        if hob is None or hob + HOB_HALF < left or hob - HOB_HALF > right:
            parts = [(left, right)]
        else:
            parts = [(left, hob - HOB_HALF), (hob + HOB_HALF, right)]
        for left_, right_ in parts:
            if right_ - left_ >= 0.45:
                wall_unit(room, side.at, side.face, left_, right_)


def place_decoration(side, sink_at, hob_at):
    """Everyday things where the counter is free, from the far end towards the sink and on."""
    at, face = side.at, side.face
    busy = sorted([(sink_at - 0.32, sink_at + 0.32)] + ([] if hob_at is None else [(hob_at - 0.33, hob_at + 0.33)]))
    edges = [side.left + 0.06, *(edge for part in busy for edge in part), side.right - 0.06]
    free = [[a, b] for a, b in zip(edges[::2], edges[1::2])]

    def plant(along):
        x, y = point_at(at, face, 0.24, along)
        K.place("potted_plant_04", x, -y, z=0.90, height=0.27)

    soap(at, face, sink_at + (0.36 if any(a <= sink_at + 0.32 and b > sink_at + 0.42 for a, b in free) else -0.36))
    for gap in free:  # the soap stands there
        gap[0], gap[1] = gap[0] + 0.09 * (abs(gap[0] - sink_at - 0.32) < 0.01), gap[1] - 0.09 * (abs(gap[1] - sink_at + 0.32) < 0.01)
    things = [
        (0.36, lambda s: fruit_bowl(*point_at(at, face, 0.34, s), 0.90)),
        (0.24, lambda s: kettle(at, face, s)),
        (0.30, lambda s: jars(at, face, s)),
        (0.22, plant),
        (0.25, lambda s: cutting_board(at, face, s)),
    ]
    for width, put in things:
        gap = max(free, key=lambda gap: gap[1] - gap[0])
        if gap[1] - gap[0] >= width:
            put(gap[0] + width / 2)
            gap[0] += width
    dish_cloth(at, face, sink_at)
    for a, b in side.solid_parts(margin=0.05):
        spot = a + 0.30
        if b - a > 0.45 and (hob_at is None or abs(spot - hob_at) > 0.45):
            socket(at, face, spot)
            break


def place_mat(room, side, sink, has_corner):
    x0, y0, x1, y1 = MAIN_RECT[room]
    faces_y = DIRECTION[side.face][1] != 0
    if ((y1 - y0) if faces_y else (x1 - x0)) <= 1.7:
        return
    mat = list(footprint(side.at, side.face, 0.78, 1.35, sink - 0.6, sink + 0.6))
    mat[0] = max(mat[0], x0 + (0.7 if faces_y and has_corner else 0))
    with piece("Mat"):
        plan_box("rug", *mat, 0.004, 0.016, "jute")
