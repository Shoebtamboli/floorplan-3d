"""Pieces that look for their own place, or come with everything that belongs to them."""

from flat.boxes import footprint, point_at, wall_box
from flat.furniture.decor import books, picture, plant, reading_lamp, rod, vase
from flat.furniture.seating import dining_chair
from flat.pieces import piece
from flat.placing import OPPOSITE, cell_at, door_dist, is_free, reserve, within
from flat.project import OPENINGS, ROOMS, is_open_air, opening_heights, sides
from flat.shapes import drape


def drapes(room, h=2.66, both=True):
    """Curtains on every window and balcony door of a room, from the room's side."""
    for k, n, q in OPENINGS:
        if k not in ("window", "slider") or opening_heights(k, n)[0] > 2:
            continue
        for (rm, d), (o2, _) in (sides(q), sides(q)[::-1]):
            if rm != room or not (o2 is None or is_open_air(o2)):
                continue
            ax = q[2] - q[0] > q[3] - q[1]
            i = 0 if ax else 1
            j = 1 - i
            wall = q[j + 2] if d[j] > 0 else q[j]
            behind = [  # the parts of the room along this opening: in an L-shaped room it can span two
                t
                for t in ROOMS[room]
                if t[i] < q[i + 2] and t[i + 2] > q[i] and abs((t[j] if d[j] > 0 else t[j + 2]) - wall) < 0.02
            ]
            a = max(min(t[i] for t in behind) + 0.02, q[i] - 0.22)
            b = min(max(t[i + 2] for t in behind) - 0.02, q[i + 2] + 0.22)
            c = wall + d[j] * 0.085
            w = min(0.34, (b - a) * 0.17)
            A = "x" if ax else "y"

            def own(a0, a1):
                return (
                    (a0, min(wall, wall + d[j] * 0.16), a1, max(wall, wall + d[j] * 0.16))
                    if ax
                    else (min(wall, wall + d[j] * 0.16), a0, max(wall, wall + d[j] * 0.16), a1)
                )

            for a0, a1 in ((a, a + w), (b - w, b)):
                if is_free(room, own(a0, a1), False):
                    drape(a0, a1, c, z1=h, ax=A, inn=d)
                    reserve(room, own(a0, a1))
            if b - a > 1.5:
                drape(a + w + 0.02, a + w + 0.34, c - d[j] * 0.045, "sheer", z1=h, ax=A, inn=d)
            rod(a - 0.01, b + 0.01, c, h, ax=A)


def corner_plant(room, m="potted_plant_01", h=1.5, r=0.27):
    best = None
    for t in ROOMS[room]:
        for x, sx in ((t[0], 1), (t[2], -1)):
            for y, sy in ((t[1], 1), (t[3], -1)):
                p = (x + sx * (r + 0.06), y + sy * (r + 0.06))
                q = (p[0] - r, p[1] - r, p[0] + r, p[1] + r)
                if (
                    within(room, q)
                    and is_free(room, q)
                    and all(
                        "#" == cell_at(*c, 1.0)
                        for c in ((x - sx * 0.07, y + sy * 0.1), (x + sx * 0.1, y - sy * 0.07))
                    )
                    and (best is None or door_dist(room, p) > best[0])
                ):
                    best = (door_dist(room, p), p, q)
    if best:
        with piece("Plant"):
            plant(m, *best[1], h)
        reserve(room, best[2])
    return best


def console(room, at, face, w, pic_, pw=0.74, ph=1.0):
    with piece("Console table"):
        wall_box("console", at, face, 0.02, 0.32, -w / 2, w / 2, 0.70, 0.74, "walnut", bevel=0.004)
        for s in (-w / 2 + 0.04, w / 2 - 0.04):
            wall_box("console", at, face, 0.04, 0.30, s - 0.02, s + 0.02, 0, 0.70, "walnut", bevel=0.003)
    picture(at, face, min(pw, w - 0.1), ph, 1.55, pic_, "walnut")
    vase(*point_at(at, face, 0.17, w * 0.3), 0.74, 0.26, "chalk", 1)
    books(*point_at(at, face, 0.17, -w * 0.27), 0.74, ("olive", "flax", "terra"))
    reserve(room, footprint(at, face, 0, 0.34, -w / 2, w / 2))


def desk(room, at, face, w=1.1, pic_="pic8"):
    with piece("Desk"):
        wall_box("desk", at, face, 0, 0.50, -w / 2, w / 2, 0.72, 0.755, "walnut")
        for s in (-w / 2, w / 2 - 0.03):
            wall_box("desk_side", at, face, 0, 0.48, s, s + 0.03, 0, 0.72, "walnut")
        wall_box("laptop", at, face, 0.16, 0.38, -0.16, 0.16, 0.755, 0.768, "steel", bevel=0.003)
        wall_box("laptop", at, face, 0.155, 0.165, -0.16, 0.16, 0.765, 0.975, "black", bevel=0.003)
    reading_lamp(room, *point_at(at, face, 0.20, w / 2 - 0.16), 0.755, "clayp", 5, 0.16, 0.10)
    dining_chair(*point_at(at, face, 0.62, 0), OPPOSITE[face], "mush")
    picture(at, face, 0.70, 0.50, 1.55, pic_, "walnut", 0.03)
    reserve(room, footprint(at, face, 0, 0.90, -w / 2, w / 2))
