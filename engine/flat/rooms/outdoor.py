"""Terraces, balconies and the utility: green along the railing, a chair where it is out of the way."""

import math

from flat.boxes import footprint, plan_box, point_at, wall_box
from flat.furniture.arranged import corner_plant
from flat.furniture.decor import globe, plant, vase
from flat.furniture.extras import washing_machine
from flat.furniture.outdoor import lantern
from flat.furniture.seating import lounge_chair
from flat.lighting import SPOTS
from flat.pieces import piece
from flat.placing import FOCUS, KEEP_CLEAR, door_dist, find_place, fits, inset_in_room, is_free, reserve
from flat.project import MAIN_RECT, RAILS, nearest_room
from flat.shapes import disc, lathe

PLANTS = [
    ("potted_plant_02", 0.54),
    ("potted_plant_01", 0.76),
    ("potted_plant_02", 0.50),
    ("potted_plant_01", 0.68),
]


def terrace(room):
    """A lantern and a plant in the corners of the largest part. The furniture is a matter of taste: see interior.py."""
    x0, y0, x1, y1 = MAIN_RECT[room]
    for i, (x, y) in enumerate(((x0 + 0.35, y0 + 0.35), (x1 - 0.35, y0 + 0.35), (x1 - 0.35, y1 - 0.35), (x0 + 0.35, y1 - 0.35))):
        if i % 2:
            plant("potted_plant_01", x, y, 1.1)
        else:
            lantern(room, x, y)
    FOCUS[room] = ((x0 + x1) / 2, y1 - 0.5)
    SPOTS[room] = ([], 0)  # no ceiling


def balcony(room):
    x0, y0, x1, y1 = MAIN_RECT[room]
    place_planter(room)
    chair = find_chair_place(room)
    if chair:
        place_chair(room, chair)
        FOCUS[room] = chair
    elif x1 - x0 > y1 - y0:
        FOCUS[room] = (x0 + (x1 - x0) * 0.12, (y0 + y1) / 2)
    else:
        FOCUS[room] = ((x0 + x1) / 2, y0 + (y1 - y0) * 0.12)

    for x, y in (
        (x0 + 0.16, y0 + 0.16),
        (x1 - 0.16, y0 + 0.16),
        (x0 + 0.16, y1 - 0.16),
        (x1 - 0.16, y1 - 0.16),
    ):
        rect = (x - 0.1, y - 0.1, x + 0.1, y + 0.1)
        if is_free(room, rect):  # a glass globe on the floor
            globe(room, x, y, 0.08, 0.10, 3, False)
            reserve(room, rect)
            break
    if chair and min(x1 - x0, y1 - y0) > 1.2:
        x, y = chair
        rug = inset_in_room(room, (x - 0.8, y - 0.6, x + 0.8, y + 0.6), 0.1)
        with piece("Rug"):
            plan_box("rug", *rug, -0.018, -0.008, "jute")


def longest_rail(room):
    rails = [r for r in RAILS if nearest_room((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)[1] == room]
    return max(rails, key=lambda r: max(r[2] - r[0], r[3] - r[1]), default=None)


def place_planter(room):
    rail = longest_rail(room)
    if not rail:
        return
    x0, y0, x1, y1 = MAIN_RECT[room]
    along_x = rail[2] - rail[0] > rail[3] - rail[1]
    if along_x:
        face = "N" if rail[1] > (y0 + y1) / 2 else "S"
        at = ((x0 + x1) / 2, y1 if face == "N" else y0)
        run, depth = x1 - x0, y1 - y0
    else:
        face = "W" if rail[0] > (x0 + x1) / 2 else "E"
        at = (x1 if face == "W" else x0, (y0 + y1) / 2)
        run, depth = y1 - y0, x1 - x0
    if depth <= 0.95:
        return
    length = min(run - 0.3, 3.0)
    with piece("Planter"):
        wall_box("planter", at, face, 0.05, 0.33, -length / 2, length / 2, -0.02, 0.32, "chalk", bevel=0.01)
    reserve(room, footprint(at, face, 0, 0.36, -length / 2, length / 2))
    count = max(2, int(length / 0.55))
    for i in range(count):
        name, height = PLANTS[i % len(PLANTS)]
        x, y = point_at(at, face, 0.19, -length / 2 + length * (i + 0.5) / count)
        plant(name, x, y, height, 0.32)


def find_chair_place(room, half=0.42):
    """As far from the door as possible."""
    x0, y0, x1, y1 = MAIN_RECT[room]
    doors = [((r[0] + r[2]) / 2, (r[1] + r[3]) / 2) for r in KEEP_CLEAR[room]]
    doors = doors or [((x0 + x1) / 2, (y0 + y1) / 2)]
    best = None
    for i in range(int((x1 - x0 - 0.90) / 0.05) + 1):
        for j in range(int((y1 - y0 - 0.90) / 0.05) + 1):
            x, y = x0 + 0.45 + i * 0.05, y0 + 0.45 + j * 0.05
            if not is_free(room, (x - half, y - half, x + half, y + half)):
                continue
            distance = min(math.hypot(x - a, y - b) for a, b in doors)
            best = max(best or (0,), (distance, (x, y)))
    if not best:
        return None
    x, y = best[1]
    reserve(room, (x - half, y - half, x + half, y + half))
    return x, y


def place_chair(room, chair):
    """A round chair turned to the middle, with a small table at arm's length."""
    x0, y0, x1, y1 = MAIN_RECT[room]
    x, y = chair
    lounge_chair(x, y, math.degrees(math.atan2((x0 + x1) / 2 - x, (y0 + y1) / 2 - y)), "mush")
    for i in range(16):
        angle = i * math.pi / 8
        table = (x + 0.70 * math.cos(angle), y + 0.70 * math.sin(angle))
        rect = (table[0] - 0.2, table[1] - 0.2, table[0] + 0.2, table[1] + 0.2)
        if fits(room, rect):
            reserve(room, rect)
            with piece("Side table"):
                disc("side", *table, 0.19, 0.38, 0.405, "trav")
                lathe("side", *table, [(0.10, -0.02), (0.03, 0.06), (0.03, 0.38)], "brass")
            vase(*table, 0.405, 0.14, "clayp", 2)
            return


def utility(room):
    place = find_place(
        room,
        0.62,
        0.62,
        ("solid", "window", "high"),
        0.4,
        lambda at, face, run, t: door_dist(room, at),
    )
    if place:
        _, at, face, _ = place
        washing_machine(at, face)
        reserve(room, footprint(at, face, 0, 0.64, -0.32, 0.32))
        FOCUS[room] = point_at(at, face, 0.3, 0)
    corner_plant(room, "potted_plant_02", 0.75, 0.20)
