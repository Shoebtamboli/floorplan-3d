"""Bedrooms: the bed first, then the wardrobe, then whatever still fits."""

from flat.boxes import DIRECTION, footprint, plan_box, point_at
from flat.furniture.arranged import desk, drapes
from flat.furniture.bedroom import bed, wardrobe
from flat.furniture.decor import globe, picture
from flat.furniture.extras import bench
from flat.furniture.media import television
from flat.lighting import soffit
from flat.pieces import piece
from flat.placing import (
    FOCUS,
    OPPOSITE,
    TAKEN,
    away_from_wall,
    cut_away,
    door_dist,
    find_place,
    inset_in_room,
    is_free,
    note,
    overlaps,
    panel,
    reserve,
    wall_runs,
    within,
)
from flat.project import CEILING, MAIN_RECT, ROOM_TYPE

BED_LENGTH = 2.02
BED_WIDTHS = {"master": (1.80, 1.70, 1.50, 1.35, 1.20), "bedroom": (1.50, 1.35, 1.20, 1.0)}
BEDSIDE = 0.50  # floor kept on each side of the bed, for a nightstand and for walking

MASTER_LOOK = dict(
    wall="flute",
    wall_top=CEILING - 0.20,
    headboard="wide",
    fabric="flax",
    throw="char",
    pillows=("mush", "terra"),
    pictures=("pic7",),
)
BEDROOM_LOOKS = [
    dict(
        wall="clay",
        wall_top=1.30,
        headboard="cane",
        fabric="mush",
        throw="terra",
        pillows=("terra", "ochre"),
        pictures=("pic4", "pic5"),
    ),
    dict(
        wall="sage",
        wall_top=None,
        headboard="channel",
        fabric="flax",
        throw="olive",
        pillows=("olive", "flax"),
        pictures=("pic6",),
    ),
    dict(
        wall="sand",
        wall_top=None,
        headboard="channel",
        fabric="mush",
        throw="ochre",
        pillows=("ochre", "terra"),
        pictures=("pic8",),
    ),
]


def bedroom(room):
    is_master = ROOM_TYPE[room] == "master"
    look = MASTER_LOOK if is_master else next_look(room)
    found = find_bed_and_wardrobe(room, BED_WIDTHS[ROOM_TYPE[room]])
    if not found:
        note(room, "no wall takes a bed with a way round it; lay this room out by hand")
        return
    width, at, face, closet = found
    reserve(room, bed_rect(at, face, width), nightstands_rect(at, face, width))

    closet_rect = place_wardrobe(room, closet)
    place_bed(room, at, face, width, look, is_master)
    place_rug(room, at, face, width, closet_rect)
    place_television(room, at, face)
    place_desk_or_bench(room, look["throw"])
    drapes(room)
    soffit(room, MAIN_RECT[room], band=0.36, w=6)
    FOCUS[room] = point_at(at, face, 1.0, 0)


def next_look(room):
    """Each further bedroom gets the next colour scheme."""
    bedrooms = [name for name, kind in ROOM_TYPE.items() if kind == "bedroom"]
    return BEDROOM_LOOKS[bedrooms.index(room) % len(BEDROOM_LOOKS)]


def bed_rect(at, face, width):
    return footprint(at, face, 0, BED_LENGTH + 0.06, -width / 2 - 0.06, width / 2 + 0.06)


def nightstands_rect(at, face, width):
    return footprint(at, face, 0, 0.52, -width / 2 - BEDSIDE, width / 2 + BEDSIDE)


# ---------------------------------------------------------------- finding the places


def find_bed_and_wardrobe(room, widths):
    """The widest bed that still leaves room for a decent wardrobe: (width, at, face, closet)."""
    found = None
    for width in widths:
        options = [option for run in wall_runs(room) for option in bed_options(room, run, width)]
        if not options:
            continue
        _, at, face, closet = max(options, key=lambda option: option[0])
        if closet or width <= 1.35 or not found:
            found = (width, at, face, closet)
        if closet and closet["length"] >= 1.5:
            break
    return found


def bed_options(room, run, width):
    """Every place along one wall where the bed fits: (score, at, face, closet)."""
    face, wall_point, start, end, kind = run
    needed = width + 2 * BEDSIDE
    if kind != "solid" or end - start < needed:
        return
    for step in range(int((end - start - needed) / 0.1) + 1):
        middle = start + needed / 2 + step * 0.1
        at = wall_point(middle)
        furniture = [bed_rect(at, face, width), nightstands_rect(at, face, width)]
        past_the_foot = footprint(at, face, BED_LENGTH + 0.06, BED_LENGTH + 0.60, -width / 2, width / 2)
        beside = [
            footprint(at, face, 0.5, BED_LENGTH, -width / 2 - 0.50, -width / 2 - 0.06),
            footprint(at, face, 0.5, BED_LENGTH, width / 2 + 0.06, width / 2 + 0.50),
        ]
        if not all(within(room, rect) and is_free(room, rect) for rect in furniture):
            continue
        if not all(within(room, rect) for rect in [past_the_foot, *beside]):
            continue

        TAKEN[room] += [*furniture, *beside]  # only while the wardrobe looks for a place
        closet = find_wardrobe(room, face)
        del TAKEN[room][-4:]

        score = -0.25 * abs(middle - (start + end) / 2) + 0.25 * min(door_dist(room, at), 3)
        if closet:
            score += 1.2 * min(closet["length"], 2.4)
        if end - start > needed + 0.6:
            score += 0.4
        yield score, at, face, closet


def find_wardrobe(room, bed_face):
    """The longest wardrobe that fits, hugging a corner, hinged where its doors can open."""

    def in_a_corner(at, face, run, t):
        return -min(t - run[2], run[3] - t) + 0.2 * (face == OPPOSITE[bed_face])

    for doors in (6, 5, 4, 3, 2):
        best = None
        for door_width, sliding, front in ((0.53, False, 0.58), (0.60, True, 0.45)):
            if sliding and doors % 2:
                continue
            length = doors * door_width
            place = find_place(room, 0.60, length, front=front, step=0.1, score=in_a_corner)
            if place and (best is None or length > best["length"] + 0.05):
                best = dict(at=place[1], face=place[2], length=length, doors=doors, sliding=sliding)
        if best:
            return best
    return None


# ---------------------------------------------------------------- putting things there


def place_wardrobe(room, closet):
    """Returns the floor the wardrobe takes, with a little air, or None."""
    if not closet:
        note(room, "no wardrobe fits beside the bed")
        return None
    at, face, length = closet["at"], closet["face"], closet["length"]
    wardrobe(
        at,
        face,
        length,
        0.60 if closet["sliding"] else 0.56,
        closet["doors"],
        room=room,
        slide=closet["sliding"],
        mat="flutel",
        pull="brass",
    )
    reserve(room, footprint(at, face, 0, 0.62, -length / 2, length / 2))
    return footprint(at, face, 0, 0.66, -length / 2, length / 2)


def place_bed(room, at, face, width, look, is_master):
    """The wall behind the bed, the bed itself, its lamps and the pictures above it."""
    panel_depth = 0.03 if is_master else 0.008
    panel(room, at, face, look["wall"], panel_depth, 0, look["wall_top"])
    if look["wall"] == "clay":
        panel(room, at, face, "walnut", 0.015, 1.30, 1.32)

    bed_at = away_from_wall(at, face, panel_depth + 0.002)
    standoff = BEDSIDE - 0.22
    bed(
        room,
        bed_at,
        face,
        width,
        BED_LENGTH,
        "linen",
        look["throw"],
        look["pillows"],
        look["fabric"],
        look["headboard"],
        lamps=not is_master,
        standoff=standoff,
    )
    if is_master:  # hanging globes instead of table lamps
        for side in (-1, 1):
            x, y = point_at(bed_at, face, 0.24, side * (width / 2 + standoff))
            globe(room, x, y, 1.12, 0.085, 9, top=CEILING - 0.20)

    pictures = look["pictures"]
    if len(pictures) == 2:
        for side, name in zip((-1, 1), pictures):
            picture(point_at(bed_at, face, 0, side * 0.27), face, 0.44, 0.58, 1.72, name, "walnut", 0.04)
    elif is_master:
        picture(away_from_wall(at, face, panel_depth), face, 1.45, 0.70, 1.86, pictures[0], "walnut", 0.03)
    else:
        picture(away_from_wall(at, face, panel_depth), face, 1.10, 0.70, 1.66, pictures[0], "oakl", 0.03)


def place_rug(room, at, face, width, closet_rect):
    """Under the foot of the bed, cut back from the walls and the wardrobe."""
    rug = inset_in_room(
        room, footprint(at, face, 0.95, BED_LENGTH + 0.42, -width / 2 - 0.42, width / 2 + 0.42), 0.03
    )
    if closet_rect and overlaps(rug, closet_rect):
        rug = cut_away(rug, closet_rect)
    if min(rug[2] - rug[0], rug[3] - rug[1]) > 1:
        with piece("Rug"):
            plan_box("rug", *rug, 0.004, 0.020, "rugc")


def place_television(room, bed_at, bed_face):
    """Opposite the bed, if there is wall and still a way past."""
    dx, dy = DIRECTION[bed_face]

    def off_axis(at):
        return abs((at[0] - bed_at[0]) * dy + (at[1] - bed_at[1]) * dx)

    place = find_place(
        room,
        0.37,
        1.30,
        front=0.5,
        faces=OPPOSITE[bed_face],
        score=lambda at, face, run, t: -off_axis(at),
    )
    if not place:
        return
    _, at, face, _ = place
    if abs((at[0] - bed_at[0]) * dy) + abs((at[1] - bed_at[1]) * dx) >= 0.9:
        return
    x0, y0, x1, y1 = MAIN_RECT[room]
    is_small = x1 - x0 < 3.6 and y1 - y0 < 3.6
    television(at, face, 1.30, 1.0 if is_small else 1.25)
    reserve(room, footprint(at, face, 0, 0.38, -0.66, 0.66))


def place_desk_or_bench(room, fabric):
    """A desk with its chair where there is room for both, else a small bench."""

    def far_from_door(at, face, run, t):
        return door_dist(room, at)

    place = find_place(room, 0.92, 1.10, front=0, score=far_from_door)
    if place:
        desk(room, place[1], place[2])
        return
    place = find_place(room, 0.38, 0.96, front=0.55, score=far_from_door)
    if place:
        bench(place[1], place[2], fabric)
        reserve(room, footprint(place[1], place[2], 0, 0.38, -0.48, 0.48))
