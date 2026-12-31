"""Living room: a sofa and a television face to face, then coffee tables, chairs and a lamp."""

import math

from flat.boxes import DIRECTION, footprint, plan_box, point_at, wall_box
from flat.furniture.arranged import console, corner_plant, drapes
from flat.furniture.decor import books, picture, plant, stems, vase
from flat.furniture.extras import bowl, floor_lamp, tray
from flat.furniture.media import television
from flat.furniture.seating import blanket, lounge_chair, sofa
from flat.lighting import add_light, glow, soffit
from flat.pieces import piece
from flat.placing import (
    FOCUS,
    OPPOSITE,
    away_from_wall,
    door_dist,
    find_place,
    fits,
    inset_in_room,
    is_free,
    note,
    reserve,
    solid_reach,
    wall_runs,
)
from flat.project import CEILING, MAIN_RECT
from flat.shapes import disc, lathe

SOFA_DEPTH = 0.96
CONSOLE_DEPTH = 0.40


def living(room):
    seat = find_facing_walls(room) or find_free_standing(room)
    if not seat:
        note(room, "no pair of facing walls takes a sofa and a television; lay this room out by hand")
        return
    at, face, length = seat["at"], seat["face"], seat["length"]
    reserve(
        room,
        sofa_rect(at, face, length),
        console_rect(seat["tv_at"], OPPOSITE[face], seat["console"]),
    )
    place_television_wall(room, seat["tv_at"], OPPOSITE[face], seat["console"])
    place_sofa(room, at, face, length)
    middle = place_coffee_tables(room, seat)
    place_lounge_chairs(room, at, face, length, middle)
    place_floor_lamp(room, at, face, length)
    place_plant(room, at, face, length)
    corner_plant(room)
    place = find_place(room, 0.34, 1.20, front=0.8, score=lambda p, f, run, t: -abs(door_dist(room, p) - 1.5))
    if place:
        console(room, place[1], place[2], 1.20, "pic2")
    drapes(room, 2.60)
    soffit(room, MAIN_RECT[room])
    FOCUS[room] = point_at(at, face, middle * 0.8, 0)


def sofa_rect(at, face, length):
    return footprint(at, face, 0, SOFA_DEPTH, -length / 2 - 0.02, length / 2 + 0.02)


def console_rect(at, face, length):
    return footprint(at, face, 0, CONSOLE_DEPTH, -length / 2, length / 2)


def longest_free_console(room, at, face, length):
    """Shorten the television console until nothing is in its way; None below 1.3 m."""
    while length > 1.3 and not is_free(room, console_rect(at, face, length)):
        length -= 0.1
    return length


# ---------------------------------------------------------------- finding the places


def find_facing_walls(room):
    """The longest sofa on a solid wall with wall for a television straight opposite."""
    x0, y0, x1, y1 = MAIN_RECT[room]
    best = None
    for length in (2.30, 2.10, 1.90, 1.70, 1.50):
        for face, wall_point, start, end, kind in wall_runs(room):
            distance = (x1 - x0) if DIRECTION[face][0] else (y1 - y0)
            if kind != "solid" or end - start < length or distance < 2.5:
                continue
            for step in range(int((end - start - length) / 0.1) + 1):
                middle = start + length / 2 + step * 0.1
                at = wall_point(middle)
                if not fits(room, sofa_rect(at, face, length)):
                    continue
                tv_at, tv_face = away_from_wall(at, face, distance), OPPOSITE[face]
                left, right = solid_reach(room, tv_at, tv_face)
                console_length = min(2.6, 2 * min(-left, right))
                if console_length < 1.3 or not is_free(room, console_rect(tv_at, tv_face, 1.3)):
                    continue
                console_length = longest_free_console(room, tv_at, tv_face, console_length)
                score = (
                    length
                    + 0.35 * console_length
                    - 0.25 * abs(middle - (start + end) / 2)
                    - 0.5 * max(0, distance - 4.2)
                    + 0.1 * min(door_dist(room, at), 3)
                )
                if best is None or score > best["score"]:
                    best = dict(
                        score=score,
                        at=at,
                        face=face,
                        length=length,
                        tv_at=tv_at,
                        console=console_length,
                        distance=distance,
                    )
        if best and best["length"] == length:
            break
    return best


def find_free_standing(room):
    """No two facing walls: the sofa stands free, its back to the open side."""
    best = None
    for length in (2.30, 2.10, 1.90, 1.70):
        for tv_face, wall_point, start, end, kind in wall_runs(room):
            if kind != "solid" or end - start < 1.35:
                continue
            for step in range(int((end - start - 1.35) / 0.1) + 1):
                middle = start + 0.675 + step * 0.1
                tv_at, face = wall_point(middle), OPPOSITE[tv_face]
                widest = min(2.6, 2 * min(middle - start, end - middle) + 0.001)
                console_length = longest_free_console(room, tv_at, tv_face, widest)
                if console_length < 1.3 or not is_free(room, console_rect(tv_at, tv_face, console_length)):
                    continue
                for distance in (3.5, 3.3, 3.1, 2.9, 2.7):
                    at = away_from_wall(tv_at, tv_face, distance)
                    if not fits(room, sofa_rect(at, face, length)):
                        continue
                    score = (
                        length
                        + 0.35 * console_length
                        - 0.4 * abs(distance - 3.2)
                        - 0.2 * abs(middle - (start + end) / 2)
                    )
                    if best is None or score > best["score"]:
                        best = dict(
                            score=score,
                            at=at,
                            face=face,
                            length=length,
                            tv_at=tv_at,
                            console=console_length,
                            distance=distance,
                        )
        if best:
            break
    return best


# ---------------------------------------------------------------- putting things there


def place_television_wall(room, at, face, length):
    """Fluted walnut, a marble slab with light behind its edges, the television and its console."""
    left, right = solid_reach(room, at, face)
    slab_width = min(length - 0.55, 2.0)
    wall_box(
        "wallpanel",
        at,
        face,
        0,
        0.025,
        max(left, -length / 2 - 0.15),
        min(right, length / 2 + 0.15),
        0,
        CEILING - 0.20,
        "flute",
        bevel=0,
    )
    wall_box(
        "wallpanel", at, face, 0, 0.038, -slab_width / 2, slab_width / 2, 0.485, 1.98, "slab", bevel=0.002
    )
    television(away_from_wall(at, face, 0.035), face, length, 1.42 if length > 1.9 else 1.10)
    for side in (-1, 1):
        edge = side * (slab_width / 2 + 0.018)
        wall_box(
            "strip",
            at,
            face,
            0.022,
            0.032,
            edge - 0.006,
            edge + 0.006,
            0.49,
            1.98,
            glow(room, "halo"),
            bevel=0,
        )
        x, y = point_at(at, face, 0.11, side * (slab_width / 2 + 0.06))
        add_light(room, "POINT", (x, y, 1.3), 3, size=0.05)
    x, y = point_at(at, face, 0.22, -length / 2 + 0.17)
    vase(x, y, 0.485, 0.30, "clayp", 0)
    stems(x, y, 0.74, 6, 0.36, "olive")
    x, y = point_at(at, face, 0.22, length / 2 - 0.20)
    books(x, y, 0.485, ("ochre", "char"))
    if length > 1.9:
        plant("potted_plant_04", *point_at(at, face, 0.20, length / 2 - 0.50), 0.30, 0.485)


def place_sofa(room, at, face, length):
    cushions = [  # along the sofa, size, fabric, turn
        (-length * 0.35, 0.46, "olive", 0.10),
        (-length * 0.20, 0.40, "flax", -0.12),
        (length * 0.35, 0.46, "terra", -0.10),
    ]
    sofa(away_from_wall(at, face, 0.03), face, length, 0.92, "cream", cushions)
    blanket(away_from_wall(at, face, 0.03), face, length, 1)
    left, right = solid_reach(room, at, face)
    if right - left > 1.7:
        picture(at, face, 1.50, 0.95, 1.62, "pic1")


def place_coffee_tables(room, seat):
    """One or two tables on a rug between sofa and television; returns how far out they stand."""
    at, face, length, distance = seat["at"], seat["face"], seat["length"], seat["distance"]
    gap = distance - SOFA_DEPTH - CONSOLE_DEPTH
    middle = SOFA_DEPTH + gap * 0.44

    radius = min(0.40, gap * 0.24)
    x, y = point_at(at, face, middle, -0.12)
    with piece("Coffee table"):
        disc("coffee", x, y, radius, 0.29, 0.335, "trav", 0.014)
        lathe("coffee", x, y, [(radius * 0.42, 0.0), (radius * 0.42, 0.29)], "trav")
    if radius > 0.34:
        books(x - 0.15, y - 0.12, 0.335, ("terra", "linen", "olive"))
        tray(x + 0.03, y + 0.20, 0.335)
        vase(x + 0.20, y - 0.09, 0.335, 0.17, "chalk", 1)
        stems(x + 0.20, y - 0.09, 0.47, 8, 0.20, "ochre", 0.10)
    else:
        books(x - 0.06, y - 0.06, 0.335, ("terra", "linen", "olive"))
        vase(x + radius * 0.45, y + radius * 0.3, 0.335, 0.15, "chalk", 2)
    reserve(room, (x - radius, y - radius, x + radius, y + radius))

    if gap > 1.5:
        x, y = point_at(at, face, middle - 0.10, 0.62)
        with piece("Small table"):
            disc("coffee", x, y, 0.25, 0.40, 0.425, "walnut", 0.010)
            lathe("coffee", x, y, [(0.13, 0.0), (0.045, 0.10), (0.045, 0.40)], "walnut")
        bowl(x, y, 0.425)
        reserve(room, (x - 0.25, y - 0.25, x + 0.25, y + 0.25))

    rug = footprint(at, face, 0.36, distance - 0.62, -length / 2 - 0.05, length / 2 + 0.05)
    with piece("Rug"):
        plan_box("rug", *inset_in_room(room, rug, 0.05), 0.004, 0.020, "rugc")
    return middle


def place_lounge_chairs(room, at, face, length, middle):
    """Up to two round chairs at the ends of the sofa, turned to the coffee table."""
    target = point_at(at, face, middle, 0)
    placed = 0
    for along in (
        length / 2 + 0.10,
        -length / 2 - 0.10,
        length / 2 - 0.25,
        -length / 2 + 0.25,
        length / 2 + 0.45,
        -length / 2 - 0.45,
    ):
        for out in (middle, middle - 0.25, middle + 0.25):
            x, y = point_at(at, face, out, along)
            rect = (x - 0.44, y - 0.44, x + 0.44, y + 0.44)
            if placed < 2 and fits(room, rect):
                turn = math.degrees(math.atan2(target[0] - x, target[1] - y))
                lounge_chair(x, y, turn, "mush")
                reserve(room, rect)
                placed += 1
                break


def place_plant(room, at, face, length):
    """A tall plant at the free end of the sofa."""
    for along in (-length / 2 - 0.29, length / 2 + 0.29):
        x, y = point_at(at, face, 0.25, along)
        rect = (x - 0.19, y - 0.19, x + 0.19, y + 0.19)
        if fits(room, rect):
            with piece("Plant"):
                plant("potted_plant_01", x, y, 1.45)
            reserve(room, rect)
            return


def place_floor_lamp(room, at, face, length):
    for along in (-length / 2 - 0.24, length / 2 + 0.24):
        x, y = point_at(at, face, 0.28, along)
        rect = (x - 0.20, y - 0.20, x + 0.20, y + 0.20)
        if fits(room, rect):
            floor_lamp(room, x, y)
            reserve(room, rect)
            return
