"""Bed, nightstands and wardrobe."""

from contextlib import nullcontext

from flat.boxes import DIRECTION, point_at, soft_edge, wall_box
from flat.furniture.decor import reading_lamp
from flat.furniture.openers import OPENERS, mark_part
from flat.pieces import piece
from flat.shapes import cloth, cushion, disc, lathe

GAP = 0.10  # between the wall and the mattress, for the headboard
CLOTHES = ["blue", "cream", "burg", "grey", "mustard", "taupe", "linen", "brown"]


def nightstand(room, at, face, along, with_lamp):
    x, y = point_at(at, face, 0.24, along)
    profile = [(0.185, 0.0), (0.185, 0.03), (0.205, 0.035), (0.205, 0.44), (0.185, 0.445)]
    with piece("Bedside table"):
        lathe("nightstand", x, y, profile, "flute")
        disc("nightstand", x, y, 0.215, 0.445, 0.468, "trav")
    if with_lamp:
        reading_lamp(room, x, y, 0.468)


def bed(
    room,
    at,
    face,
    width,
    length,
    cover,
    throw,
    pillows,
    head="flax",
    kind="channel",
    lamps=True,
    standoff=0.33,
):
    """`at` is the wall behind the headboard. kind: channel, cane or wide. pillows: two fabrics."""
    half, middle = width / 2, (GAP + length) / 2
    with piece("Bed", without=("duvet", "throw")):
        wall_box(
            "bed", at, face, GAP + 0.02, length - 0.04, -half + 0.05, half - 0.05, 0.0, 0.07, "black", bevel=0
        )
        base, mattress = (width + 0.06, length - GAP, 0.26), (width - 0.02, length - GAP - 0.04, 0.24)
        cushion("bed", at, face, middle, 0, 0.20, base, head, 0.05, 0.0, wob=0.002)
        cushion("mattress", at, face, middle, 0, 0.44, mattress, "linen", 0.06, 0.01)
        with piece("Headboard") if kind == "wide" else nullcontext():  # it reaches behind the nightstands
            headboard(at, face, width, head, kind)

        seed = len(room)
        cloth("duvet", at, face, 0.78, length - 0.02, half - 0.02, 0.585, 0.27, cover, seed=seed)
        cushion("duvet", at, face, 0.82, 0, 0.605, (width + 0.05, 0.30, 0.055), "linen", 0.026, 0.004)
        cloth("throw", at, face, length - 0.66, length, half, 0.585, 0.19, throw, lift=0.018, seed=seed, nv=22)
        for side in (-1, 1):
            size, along = (width * 0.44, 0.17, 0.44), side * width * 0.245
            cushion("pillow", at, face, GAP + 0.20, along, 0.72, size, "linen", 0.075, 0.03, tilt=0.42, ears=0.05)
            size, along = (width * 0.40, 0.15, 0.40), side * width * 0.235
            cushion(
                "pillow", at, face, GAP + 0.36, along, 0.70, size, pillows[0], 0.07, 0.03, tilt=0.52, ears=0.06
            )
        size = (0.52, 0.12, 0.27)
        cushion("pillow", at, face, GAP + 0.50, 0, 0.66, size, pillows[1], 0.055, 0.03, tilt=0.55, ears=0.06)
    for side in (-1, 1):
        nightstand(room, at, face, side * (half + standoff), lamps)


def headboard(at, face, width, fabric_, kind):
    if kind == "channel":  # upright padded strips
        total = width + 0.16
        count = round(total / 0.17)
        strip = total / count
        for i in range(count):
            along, size = -total / 2 + strip * (i + 0.5), (strip + 0.004, 0.10, 0.94)
            cushion(
                "headboard",
                at,
                face,
                GAP - 0.025,
                along,
                0.70,
                size,
                fabric_,
                0.042,
                0.012,
                cuts=6,
                wob=0.001,
            )
    if kind == "cane":  # two cane panels in a walnut frame
        half = width / 2
        frame = (0.03, GAP - 0.015, -half - 0.10, half + 0.10, 0.12, 1.18)
        wall_box("headboard", at, face, *frame, "walnut", bevel=0.012)
        for left, right in ((-half - 0.03, -0.03), (0.03, half + 0.03)):
            wall_box("headboard", at, face, GAP - 0.02, GAP - 0.008, left, right, 0.62, 1.10, "cane", bevel=0)
    if kind == "wide":  # two rows of six pads, reaching behind the nightstands
        total = width + 1.25
        pad = total / 6
        for i in range(6):
            for row in range(2):
                along, z = -total / 2 + pad * (i + 0.5), 0.44 + 0.42 * row
                size = (pad - 0.006, 0.09, 0.414)
                cushion(
                    "headboard", at, face, GAP - 0.03, along, z, size, fabric_, 0.03, 0.012, cuts=6, wob=0.001
                )


@piece("Wardrobe")
def wardrobe(at, face, length, depth, n, h=2.4, room="", slide=False, mat="oak", pull="steel"):
    """n doors that open on a click, with clothes and shelves behind them."""
    half, inner = length / 2, depth - 0.10
    for left, right in ((-half, -half + 0.02), (half - 0.02, half)):
        wall_box("wardrobe", at, face, 0, depth - 0.024, left, right, 0.06, h, mat, bevel=0)
    left, right = -half + 0.02, half - 0.02
    wall_box("wardrobe", at, face, 0, depth - 0.024, left, right, h - 0.02, h, "oak", bevel=0)
    wall_box("plinth", at, face, 0, depth - 0.04, -half, half, 0, 0.06, "black", bevel=0)
    wall_box("inside", at, face, 0.005, 0.015, left, right, 0.06, h - 0.02, "linen", bevel=0)
    wall_box("inside", at, face, 0.015, inner, left, right, 0.06, 0.08, "oak", bevel=0)

    door = length / n
    for i in range(n):
        left = -half + door * i
        right = left + door
        if i:
            wall_box(
                "inside", at, face, 0.015, inner, left - 0.009, left + 0.009, 0.08, h - 0.02, "oak", bevel=0
            )
        fill_compartment(at, face, depth, left, right, i)
        wardrobe_door(at, face, depth, left, right, i, h, room, slide, mat, pull)


def fill_compartment(at, face, depth, left, right, number):
    """A box on the top shelf, then folded clothes on every third, hanging clothes in the others."""
    inner = depth - 0.10
    wall_box("inside", at, face, 0.015, inner, left + 0.01, right - 0.01, 1.95, 1.97, "oak", bevel=0)
    box = (0.10, depth - 0.16, left + 0.08, right - 0.10, 1.97, 2.16)
    wall_box("inside", at, face, *box, CLOTHES[(number + 3) % 8], **soft_edge(0.03))
    if number % 3 == 2:
        for i, z in enumerate((0.45, 0.82, 1.19, 1.56)):
            wall_box(
                "inside", at, face, 0.015, inner, left + 0.01, right - 0.01, z, z + 0.018, "oak", bevel=0
            )
            pile = (0.10, depth - 0.18, left + 0.07, right - 0.09, z + 0.018, z + 0.17)
            wall_box("inside", at, face, *pile, CLOTHES[(number + i) % 8], **soft_edge(0.025))
        return
    rail = depth * 0.42
    wall_box("inside", at, face, rail, rail + 0.025, left + 0.01, right - 0.01, 1.84, 1.865, "steel", bevel=0)
    for i in range(int((right - left - 0.16) / 0.075)):
        along, hem = left + 0.08 + i * 0.075, 0.80 + 0.13 * ((i * 5 + number) % 3)
        garment = (rail - 0.19, rail + 0.17, along, along + 0.045, hem, 1.80)
        wall_box("inside", at, face, *garment, CLOTHES[(i * 3 + number) % 8], **soft_edge(0.015))


def wardrobe_door(at, face, depth, left, right, number, height, room, slide, material, pull_material):
    """Doors open in pairs: even ones are hinged on the left, odd ones on the right."""
    name = f"{room} wardrobe {number + 1}"
    front = depth + (0.022 if slide and number % 2 else 0)
    hinged_left = number % 2 == 0
    leaf = (front - 0.022, front, left + 0.0015, right - 0.0015, 0.07, height - 0.005)
    mark_part(wall_box("leaf", at, face, *leaf, material, bevel=0), name)
    pull = right - 0.035 if hinged_left else left + 0.035
    mark_part(
        wall_box(
            "pull", at, face, front, front + 0.025, pull - 0.006, pull + 0.006, 0.95, 1.35, pull_material
        ),
        name,
    )

    dx, dy = DIRECTION[face]
    towards_pull = 1 if hinged_left else -1
    OPENERS.append(
        dict(
            id=name,
            room=room,
            kind="slide" if slide else "hinge",
            hinge=list(point_at(at, face, front - 0.011, left if hinged_left else right)),
            out=[dx, dy],
            along=[-dy * towards_pull, dx * towards_pull],
            w=right - left,
        )
    )
