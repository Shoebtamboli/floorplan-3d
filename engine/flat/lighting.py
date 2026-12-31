"""Lamps. Every room is one circuit, so the light of each switch can be calculated by itself.

LIGHTS[room] holds (light, watts) and GLOWS[room] the glowing surfaces; `switch` sets them all."""

import math

import bkit as K

from flat.boxes import plan_box
from flat.materials import MATERIALS, plain
from flat.pieces import built_in
from flat.project import BEAMS, CEILING, CEILING_PARTS, MAIN_RECT, PLAN, ROOM_TOP, ROOMS, has_roof, scene

BELOW = PLAN.get("lamps_below", {})  # {room of the floor below: {"rooms": [...], "lamps": [[kind, x, y, z, watts]]}}
LIGHTS = {n: [] for n in [*ROOMS, *BELOW]}
GLOWS = {n: [] for n in [*ROOMS, *BELOW]}
_glow_materials = {}
WARM = (1.0, 0.84, 0.66)
GLOW_STRENGTH = {"disc": 14.0, "shade": 2.6, "strip": 9.0, "globe": 3.4, "cove": 5.0, "halo": 5.0}


def glow(room, kind):
    if (room, kind) not in _glow_materials:
        m = plain(f"glow {kind} {room}", (0.85, 0.80, 0.72), 0.6, emission=WARM, estr=GLOW_STRENGTH[kind])
        _glow_materials[room, kind] = m
        GLOWS[room].append(
            (m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"], GLOW_STRENGTH[kind])
        )
    return _glow_materials[room, kind]


def add_light(room, kind, p, w, size=0.1, spot=None, coll=None):
    o = K.light(f"{room} {kind}", kind, (p[0], -p[1], p[2]), w, color=WARM, size=size, spot=spot)
    o.visible_camera = False
    LIGHTS[room].append((o.data, w))
    return o


def hide_from_above(o):
    scene.collection.objects.unlink(o)
    CEILING_PARTS.objects.link(o)


def downlights(room, pts, w=26):
    for x, y in pts:
        q = (
            CEILING - 0.20
            if any(r[0] <= x <= r[2] and r[1] <= y <= r[3] for r in SOFFITS.get(room, ()))
            else ROOM_TOP[room]
        )
        for (x0, y0, x1, y1), underside, hangs_from in BEAMS:
            if hangs_from == q and x0 < x < x1 and y0 < y < y1:
                q = underside
                break
        hide_from_above(K.cyl("trim", x, -y, 0.050, q - 0.010, q + 0.001, MATERIALS["white"], bevel=0.002))
        hide_from_above(K.cyl("disc", x, -y, 0.036, q - 0.012, q - 0.009, glow(room, "disc"), bevel=0))
        add_light(room, "SPOT", (x, y, q - 0.03), w, size=0.05, spot=(125, 0.85))


SPOTS = {}


@built_in()
def soffit(room, r, band=0.42, dz=0.20, w=9, sides="NESW"):
    """A dropped border with light hidden on its shelf, washing the ceiling."""
    SOFFITS.setdefault(room, []).append(r)
    x0, y0, x1, y1 = r
    z0, z1 = CEILING - dz, CEILING - dz + 0.06
    b = band
    n0 = y0 + (b if "N" in sides else 0)
    s1 = y1 - (b if "S" in sides else 0)
    S = {
        "N": (x0, y0, x1, y0 + b),
        "S": (x0, y1 - b, x1, y1),
        "W": (x0, n0, x0 + b, s1),
        "E": (x1 - b, n0, x1, s1),
    }
    E_ = {
        "N": (0, b / 2 - 0.07),
        "S": (0, -b / 2 + 0.07),
        "W": (b / 2 - 0.07, 0),
        "E": (-b / 2 + 0.07, 0),
    }
    for k in sides:
        q = S[k]
        plan_box("soffit", *q, z0, z1, "ceil", bevel=0, coll=CEILING_PARTS)
        ax = k in "NS"
        length = q[2] - q[0] - 2 * b if ax else q[3] - q[1]
        cx, cy = (q[0] + q[2]) / 2 + E_[k][0], (q[1] + q[3]) / 2 + E_[k][1]
        hide_from_above(
            plan_box(
                "covestrip",
                *(
                    (cx - length / 2, cy - 0.012, cx + length / 2, cy + 0.012)
                    if ax
                    else (cx - 0.012, cy - length / 2, cx + 0.012, cy + length / 2)
                ),
                z1,
                z1 + 0.012,
                glow(room, "cove"),
                bevel=0,
            )
        )
        o = K.light(
            f"{room} cove",
            "AREA",
            (cx, -cy, z1 + 0.02),
            w * length,
            color=WARM,
            size=length if ax else 0.03,
            size_y=0.03 if ax else length,
            rot=(math.pi, 0, 0),
        )
        o.visible_camera = False
        LIGHTS[room].append((o.data, w * length))


SOFFITS = {}


def switch(room, v, frame=None):
    """Set a room's circuit to v (0..1), keyed when a frame is given."""
    for d, w in LIGHTS[room]:
        d.energy = w * v
        if frame is not None:
            d.keyframe_insert("energy", frame=frame)
    for s, w in GLOWS[room]:
        s.default_value = w * v
        if frame is not None:
            s.keyframe_insert("default_value", frame=frame)


def auto_spots(room):
    """Ceiling spots: round a lowered border where there is one, else down the middle; (points, watts)."""
    pts = []
    if room in SOFFITS:
        r = SOFFITS[room][0]
        i = 0.18
        for x0, y0, x1, y1 in (
            (r[0] + i, r[1] + i, r[2] - i, r[1] + i),
            (r[0] + i, r[3] - i, r[2] - i, r[3] - i),
        ):
            n = max(1, round((x1 - x0) / 1.6))
            pts += [(x0 + (x1 - x0) * (k + 0.5) / n, y0) for k in range(n)]
        for x in (r[0] + i, r[2] - i):
            n = max(1, round((r[3] - r[1]) / 1.8))
            pts += [(x, r[1] + (r[3] - r[1]) * (k + 0.5) / n) for k in range(n)]
        for t in ROOMS[room]:
            if t != MAIN_RECT[room]:
                pts.append(((t[0] + t[2]) / 2, (t[1] + t[3]) / 2))
        return pts, max(8, min(15, 100 / len(pts)))
    for t in ROOMS[room]:
        w, h = t[2] - t[0], t[3] - t[1]
        n = max(1, round(max(w, h) / 1.35))
        m = 2 if min(w, h) > 2.2 else 1
        for k in range(n):
            for q in range(m):
                a, b = (k + 0.5) / n, (q + 0.5) / m
                pts.append((t[0] + w * a, t[1] + h * b) if w >= h else (t[0] + w * b, t[1] + h * a))
    ar = sum((t[2] - t[0]) * (t[3] - t[1]) for t in ROOMS[room])
    return pts, max(12, min(24, (16 + ar * 7) / len(pts)))


def lamps_below():
    """In a house you look down into a high room: its lamps light the edge of this floor too."""
    for room, below in BELOW.items():
        for kind, x, y, z, watts in below["lamps"]:
            spot = (125, 0.85) if kind == "SPOT" else None
            add_light(room, kind, (x, y, z), watts, size=0.06, spot=spot)


def night_fill():
    for n, rs in ROOMS.items():  # always on: a faint blue fill so a dark room still reads
        if not has_roof(n):
            continue
        for r in rs:
            w, h = r[2] - r[0], r[3] - r[1]
            beams = [z for b, z, top in BEAMS if top == CEILING and b[0] < r[2] and b[2] > r[0] and b[1] < r[3] and b[3] > r[1]]
            height = min([CEILING - 0.24, *(z - 0.05 for z in beams)])
            o = K.light(
                "night " + n,
                "AREA",
                ((r[0] + r[2]) / 2, -(r[1] + r[3]) / 2, height),
                0.75 * w * h,
                color=(0.36, 0.52, 1.0),
                size=w * 0.6,
                size_y=h * 0.6,
            )
            o.visible_camera = False
            o.visible_glossy = False
