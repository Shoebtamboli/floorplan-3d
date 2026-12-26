"""Bathrooms: the shower far from the door, then the toilet, the basin nearest to it."""

import math

from flat.boxes import DIRECTION, footprint, point_at
from flat.furniture.arranged import corner_plant
from flat.furniture.bath import bath
from flat.furniture.extras import towels
from flat.placing import FOCUS, away_from_wall, door_dist, find_place, note, reserve, solid_reach


def toilet(room):
    def far_from_door(at, face, run, t):
        return door_dist(room, at)

    def on_a_short_wall(at, face, run, t):
        return door_dist(room, at) + 0.3 * (run[3] - run[2] < 1.8)

    def near_the_door(at, face, run, t):
        return -door_dist(room, at)

    shower = find_place(room, 0.32, 0.80, front=0.4, score=on_a_short_wall)
    if shower:
        reserve(room, footprint(shower[1], shower[2], 0, 0.75, -0.38, 0.38))

    seat = find_place(room, 0.64, 0.72, ("solid", "high"), 0.40, far_from_door)
    seat = seat or find_place(room, 0.64, 0.60, ("solid", "high"), 0.30, far_from_door)
    if seat:
        reserve(room, footprint(seat[1], seat[2], 0, 0.64, -0.30, 0.30))

    basin = find_place(room, 0.47, 0.66, front=0.45, score=near_the_door)
    basin = basin or find_place(room, 0.47, 0.66, front=0.35, mind_doors=False, score=far_from_door)

    missing = [name for name, place in (("shower", shower), ("wc", seat), ("basin", basin)) if not place]
    if missing:
        note(room, f"does not fit: {', '.join(missing)}; lay it out by hand")
        return
    reserve(room, footprint(basin[1], basin[2], 0, 0.48, -0.33, 0.33))

    _, shower_at, shower_face, _ = shower
    left, right = solid_reach(room, shower_at, shower_face)
    tiles = footprint(shower_at, shower_face, 0, 0.008, left, right)

    def on_the_tiles(place):
        """Pieces on the tiled shower wall stand 8 mm further out."""
        _, at, face, _ = place
        dx, dy = DIRECTION[face]
        apart = abs((at[0] - shower_at[0]) * dx + (at[1] - shower_at[1]) * dy)
        same_wall = face == shower_face and apart < 0.01
        return away_from_wall(at, face, 0.008) if same_wall else at

    bath(
        room,
        on_the_tiles(basin),
        basin[2],
        on_the_tiles(shower),
        shower_face,
        on_the_tiles(seat),
        seat[2],
        tiles,
    )

    rail = find_place(
        room,
        0.08,
        0.60,
        front=0.4,
        score=lambda at, face, run, t: -math.hypot(at[0] - shower_at[0], at[1] - shower_at[1]),
    )
    if rail:
        towels(rail[1], rail[2])
        reserve(room, footprint(rail[1], rail[2], 0, 0.08, -0.3, 0.3))
    corner_plant(room, "potted_plant_04", 0.42, 0.13)
    FOCUS[room] = point_at(basin[1], basin[2], 0.2, 0)
