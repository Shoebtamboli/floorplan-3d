"""The small rooms: lobby, passage, study and pooja room."""

from flat.boxes import footprint, point_at, wall_box
from flat.furniture.arranged import console, corner_plant, desk, drapes
from flat.furniture.decor import globe, picture, stems, vase
from flat.furniture.extras import brass_bowl, shoe_cabinet
from flat.lighting import soffit
from flat.pieces import piece
from flat.placing import FOCUS, door_dist, find_place, is_free, panel, reserve, solid_reach, wall_runs
from flat.project import MAIN_RECT


def lobby(room):
    """A shoe cabinet with a picture above it, and a hanging globe."""
    for width in (1.5, 1.2, 0.9):
        place = find_place(room, 0.36, width, front=0.75)
        if place:
            _, at, face, _ = place
            left, right = solid_reach(room, at, face)
            widest = min(1.5, 2 * min(-left, right)) + 0.02
            width = next(w for w in (1.5, 1.2, 0.9) if w <= widest)
            shoe_cabinet(at, face, width)
            picture(at, face, min(0.8, width - 0.2), 0.95, 1.62, "pic2", "walnut", 0.04)
            x, y = point_at(at, face, 0.18, width / 2 - 0.25)
            vase(x, y, 0.925, 0.30, "clayp", 1)
            stems(x, y, 1.18, 7, 0.34)
            reserve(room, footprint(at, face, 0, 0.36, -width / 2, width / 2))
            FOCUS[room] = point_at(at, face, 0.2, 0)
            break
    x0, y0, x1, y1 = MAIN_RECT[room]
    globe(room, (x0 + x1) / 2, (y0 + y1) / 2, 2.22, 0.10, 10)


def passage(room):
    """A picture on each of the two longest walls."""
    runs = [run for run in wall_runs(room) if run[4] == "solid" and run[3] - run[2] > 0.7]
    runs.sort(key=lambda run: run[2] - run[3])
    for (face, wall_point, start, end, _), name in zip(runs, ("pic9", "pic5")):
        at = wall_point((start + end) / 2)
        if is_free(room, footprint(at, face, 0, 0.05, -0.3, 0.3)):
            picture(at, face, 0.55 if end - start < 1.2 else 0.80, 0.70, 1.55, name, "oakl", 0.04)


def study(room):
    place = find_place(room, 0.92, 1.40, front=0, score=lambda at, face, run, t: door_dist(room, at))
    place = place or find_place(room, 0.92, 1.10, front=0)
    if place:
        _, at, face, run = place
        desk(room, at, face, 1.40 if run[3] - run[2] >= 1.4 else 1.10)
        FOCUS[room] = point_at(at, face, 0.4, 0)
    place = find_place(room, 0.34, 1.20, front=0.6)
    if place:
        console(room, place[1], place[2], 1.20, "pic9", 0.9, 0.7)
    corner_plant(room)
    drapes(room)
    soffit(room, MAIN_RECT[room], band=0.34, w=6)


def pooja(room):
    """A low cabinet with a brass bowl and two vases, on a terracotta wall."""
    place = find_place(room, 0.36, 0.9, front=0.3) or find_place(room, 0.36, 0.6, front=0.3)
    if place:
        _, at, face, _ = place
        panel(room, at, face, "clay")
        with piece("Pooja cabinet"):
            wall_box("shoe", at, face, 0, 0.34, -0.44, 0.44, 0.0, 0.80, "walnut", bevel=0.004)
            wall_box("shoe", at, face, 0, 0.35, -0.44, 0.44, 0.80, 0.825, "trav", bevel=0.004)
        brass_bowl(*point_at(at, face, 0.18, 0), 0.825)
        for along in (-0.28, 0.28):
            vase(*point_at(at, face, 0.17, along), 0.825, 0.22, "clayp", 2)
        FOCUS[room] = point_at(at, face, 0.2, 0)
    x0, y0, x1, y1 = MAIN_RECT[room]
    globe(room, (x0 + x1) / 2, (y0 + y1) / 2, 2.1, 0.09, 8)
