"""Which rooms share light: through doors, across open borders, and from the sun."""

from flat.project import (
    CEILING,
    ENTRANCES,
    OPENINGS,
    PLAN,
    RAILS,
    ROOMS,
    is_open_air,
    nearest_room,
    opening_heights,
    passes_overhead,
    sides,
)


def joined_rooms():
    """Pairs of rooms with no wall between them."""

    def touch(a, b):
        shared_x = min(a[2], b[2]) - max(a[0], b[0])
        shared_y = min(a[3], b[3]) - max(a[1], b[1])
        return min(shared_x, shared_y) > -0.02 and max(shared_x, shared_y) > 0.5

    names = list(ROOMS)
    return [
        (a, b)
        for i, a in enumerate(names)
        for b in names[i + 1 :]
        if any(touch(p, q) for p in ROOMS[a] for q in ROOMS[b])
    ]


def neighbours(rooms):
    """room -> up to six rooms whose lamps reach it."""
    near = {room: [] for room in rooms}

    def link(a, b):
        if a != b and b not in near[a]:
            near[a].append(b)
            near[b].append(a)

    for a, b in joined_rooms():
        link(a, b)
    for kind, name, (x0, y0, x1, y1) in OPENINGS:
        if kind == "vent" or name in ENTRANCES or passes_overhead(kind, name):
            continue
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        dx, dy = (0, 0.2) if x1 - x0 > y1 - y0 else (0.2, 0)
        (gap_a, a), (gap_b, b) = nearest_room(x - dx, y - dy), nearest_room(x + dx, y + dy)
        if gap_a < 0.01 and gap_b < 0.01:
            link(a, b)
    for below, lamps in PLAN.get("lamps_below", {}).items():  # seen over a railing: a room of the floor below
        for room in lamps["rooms"]:
            near[room].append(below)
    return {room: names[:6] for room, names in near.items()}


def open_plan_groups():
    """Rooms that share one bounce of sunlight, so no seam shows on the floor."""
    groups = [{room} for room in ROOMS]
    pairs = joined_rooms()
    pairs += [tuple(room for room, _ in sides(rect)) for kind, name, rect in OPENINGS if kind == "open" and not passes_overhead(kind, name)]
    for a, b in pairs:
        if a and b:
            group_a = next(group for group in groups if a in group)
            group_b = next(group for group in groups if b in group)
            if group_a is not group_b:
                group_a.update(group_b)
                groups.remove(group_b)
    return [sorted(group) for group in groups if len(group) > 1]


def sunlit_openings():
    """[room, clear width, depth of the slab outside, head, sill, plan direction it looks to]"""
    found = []
    for kind, name, rect in OPENINGS:
        if kind not in ("slider", "window"):
            continue
        here, there = sides(rect)
        for (room, _), (outside, direction) in ((here, there), (there, here)):
            if room is None or is_open_air(room) or not (outside is None or is_open_air(outside)):
                continue
            sill, head = opening_heights(kind, name)
            slab = 0
            if outside:
                axis = 1 if direction[0] == 0 else 0
                slab = 0.15 + max(r[axis + 2] - r[axis] for r in ROOMS[outside])
            width = max(rect[2] - rect[0], rect[3] - rect[1])
            found.append([room, round(width, 2), round(slab, 2), head, sill, *direction])
    for rail in RAILS:
        room, outwards = rail_direction(rail)
        width = max(rail[2] - rail[0], rail[3] - rail[1]) - 0.15
        found.append([room, round(width, 2), 0, CEILING, 1, *outwards])
    return found


def rail_direction(rail):
    """The room a railing belongs to, and the plan direction out over it."""
    x, y = (rail[0] + rail[2]) / 2, (rail[1] + rail[3]) / 2
    room = nearest_room(x, y)[1]
    x0, y0, x1, y1 = ROOMS[room][0]
    if rail[2] - rail[0] > rail[3] - rail[1]:
        return room, (0, 1 if y > (y0 + y1) / 2 else -1)
    return room, (1 if x > (x0 + x1) / 2 else -1, 0)
