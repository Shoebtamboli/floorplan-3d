"""Dining room: a table in the middle, with chairs that can be pulled out."""

import math

import bkit as K

from flat.boxes import footprint, plan_box, point_at
from flat.furniture.arranged import corner_plant, drapes
from flat.furniture.decor import globe, picture, reading_lamp, stems, vase
from flat.furniture.extras import sideboard
from flat.furniture.seating import dining_chair
from flat.materials import MATERIALS
from flat.pieces import piece
from flat.placing import (
    FOCUS,
    find_place,
    is_free,
    leaves_a_way,
    note,
    panel,
    reserve,
    wall_runs,
)
from flat.project import CEILING, MAIN_RECT
from flat.shapes import disc, lathe

TABLES = [  # length, width, chairs on each side
    (1.86, 0.90, 3),
    (1.40, 0.86, 2),
    (1.05, 1.05, 1),
]
CHAIR_SPACE = 0.42


def dining(room):
    table = find_table(room)
    if not table:
        note(room, "no table fits; lay this room out by hand")
        return
    reserve(room, table["rect"])
    place_table(table)
    lay_the_table(table)
    hang_the_lamp(room, table)
    sideboard_face = place_sideboard(room, table)
    dress_the_walls(room, sideboard_face)
    corner_plant(room, "potted_plant_01", 1.35, 0.24)
    drapes(room)
    FOCUS[room] = (table["x"], table["y"])


def find_table(room):
    """The largest table with a way past it, as close to the middle as the doors allow."""
    x0, y0, x1, y1 = MAIN_RECT[room]
    middle_x, middle_y = (x0 + x1) / 2, (y0 + y1) / 2
    best = None
    for length, width, chairs in TABLES:
        for along_x in (True, False):
            half_x, half_y = (length / 2, width / 2 + CHAIR_SPACE)
            if chairs == 1:
                half_x = half_y = length / 2 + CHAIR_SPACE
            elif not along_x:
                half_x, half_y = half_y, half_x
            if x1 - x0 < 2 * half_x or y1 - y0 < 2 * half_y:
                continue
            for i in range(int((x1 - x0 - 2 * half_x) / 0.1) + 1):
                for j in range(int((y1 - y0 - 2 * half_y) / 0.1) + 1):
                    x, y = x0 + half_x + i * 0.1, y0 + half_y + j * 0.1
                    rect = (x - half_x, y - half_y, x + half_x, y + half_y)
                    if not is_free(room, rect) or not leaves_a_way(room, rect):
                        continue
                    way_past = max(rect[0] - x0, x1 - rect[2], rect[1] - y0, y1 - rect[3])
                    score = 2 * min(way_past, 0.75) - 0.35 * math.hypot(x - middle_x, y - middle_y)
                    if best is None or score > best["score"]:
                        best = dict(
                            score=score,
                            x=x,
                            y=y,
                            length=length,
                            width=width,
                            chairs=chairs,
                            along_x=along_x,
                            rect=rect,
                        )
        if best and best["score"] > 0.9:
            break
    return best


def table_point(table, along, across):
    x, y = table["x"], table["y"]
    return (x + along, y + across) if table["along_x"] else (x + across, y + along)


def table_box(name, table, half_length, half_width, z0, z1, material):
    dx, dy = (half_length, half_width) if table["along_x"] else (half_width, half_length)
    x, y = table["x"], table["y"]
    plan_box(name, x - dx, y - dy, x + dx, y + dy, z0, z1, material, bevel=0)


@piece("Dining table")
def place_table(table):
    size = (table["length"], table["width"])
    disc(
        "table",
        table["x"],
        table["y"],
        0.5,
        0.725,
        0.76,
        "walnut",
        0.012,
        size if table["along_x"] else size[::-1],
        72,
    )
    legs = (-0.21 * table["length"], 0.21 * table["length"]) if table["chairs"] > 1 else (0,)
    for along in legs:
        x, y = table_point(table, along, 0)
        lathe("table", x, y, [(0.20, 0), (0.17, 0.10), (0.17, 0.60), (0.22, 0.725)], "flute")


def seats(table):
    """[(chair position, the way it faces)]"""
    chairs, length, width = table["chairs"], table["length"], table["width"]
    first, second = ("S", "N") if table["along_x"] else ("E", "W")
    if chairs == 1:
        spread = [0]
    else:
        spread = [length * 0.61 * (i / (chairs - 1) - 0.5) for i in range(chairs)]
    places = [(table_point(table, s, -width / 2 - 0.19), first) for s in spread]
    places += [(table_point(table, s, width / 2 + 0.19), second) for s in spread]
    if chairs == 1:
        places += [
            (table_point(table, -length / 2 - 0.19, 0), "E"),
            (table_point(table, length / 2 + 0.19, 0), "W"),
        ]
    return places


def lay_the_table(table):
    plate = [(0.05, 0.76), (0.125, 0.772), (0.13, 0.776), (0.08, 0.768), (0.02, 0.767)]
    bowl_on_it = [(0.03, 0.768), (0.055, 0.785), (0.075, 0.815), (0.071, 0.815), (0.05, 0.788), (0.01, 0.778)]
    for at, face in seats(table):
        dining_chair(*at, face)
        x, y = point_at(at, face, 0.40, 0)
        lathe("plate", x, y, plate, "chalk")
        lathe("plate", x, y, bowl_on_it, "clayp", 28)
    if table["chairs"] > 1:
        table_box("runner", table, table["length"] * 0.43, 0.08, 0.7605, 0.763, "linen")
    vase(table["x"], table["y"], 0.763, 0.24, "clayp", 0)
    stems(table["x"], table["y"], 0.96, 9, 0.36, "olive", 0.2)


def hang_the_lamp(room, table):
    """A brass bar with three or five glass globes."""
    globes = 5 if table["chairs"] == 3 else 3
    bar = 0.32 * (globes - 1) + 0.12
    table_box("pend", table, bar / 2, 0.01, 1.90, 1.92, "brass")
    for side in (-1, 1):
        x, y = table_point(table, side * bar * 0.32, 0)
        K.cyl("cord", x, -y, 0.004, 1.92, CEILING, MATERIALS["brass"], bevel=0)
    for i in range(globes):
        x, y = table_point(table, 0.32 * (i - (globes - 1) / 2), 0)
        globe(room, x, y, 1.80, 0.075, 27.5 / globes, False)


def place_sideboard(room, table):
    """Near the table; returns the way it faces, or None."""

    def nearness(at, face, run, t):
        piece = footprint(at, face, 0, 0.41, -width / 2, width / 2)
        if not leaves_a_way(room, piece):
            return -math.inf
        return -math.hypot(at[0] - table["x"], at[1] - table["y"])

    for width in (1.5, 1.2, 0.9):
        place = find_place(
            room,
            0.40,
            width,
            front=0.45,
            score=nearness,
        )
        if place and place[0] > -math.inf:
            break
    else:
        return None
    _, at, face, _ = place
    reserve(room, footprint(at, face, 0, 0.41, -width / 2, width / 2))
    sideboard(at, face, width)
    picture(at, face, min(1.10, width - 0.2), 0.80, 1.58, "pic3", "walnut", 0.05)
    reading_lamp(room, *point_at(at, face, 0.19, -width / 2 + 0.18), 0.825, "clayp", 7)
    vase(*point_at(at, face, 0.19, width / 2 - 0.18), 0.825, 0.22, "chalk", 0)
    return face


def dress_the_walls(room, taken_face):
    """Terracotta on the longest free wall, a picture on the next."""
    runs = [
        run for run in wall_runs(room) if run[4] == "solid" and run[0] != taken_face and run[3] - run[2] > 1.4
    ]
    runs.sort(key=lambda run: run[2] - run[3])
    for (face, wall_point, start, end, _), dress in zip(runs, ("panel", "picture")):
        middle = wall_point((start + end) / 2)
        if dress == "panel":
            panel(room, middle, face, "clay")
        else:
            picture(middle, face, 1.15, 0.78, 1.52, "pic9", "oakl", 0.04)
