"""The flat to build: command line, plan.json, and simple questions about rooms.

Plan metres: x to the right, y down the page. Blender is the same with y turned round. A rect is
(x0, y0, x1, y1). An opening is (kind, name, rect); kinds are door, open, slider, window, vent.
"""

import json
import math
import os
import sys

import bkit as K
import bpy

PACKAGE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.dirname(PACKAGE)
PROJECT = os.path.abspath(os.environ["FLAT"])


def read_command_line():
    """What follows `--`: plain words are rooms to picture, `--name value` are options."""
    words = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    options, shots = {"state": "both", "res": "960x540", "samples": "48"}, []
    words = iter(words)
    for word in words:
        if word.startswith("--"):
            options[word[2:]] = next(words)
        else:
            shots.append(word)
    return options, shots


def set_up_scene():
    scene_ = K.setup(OPTIONS)
    scene_.render.use_persistent_data = True
    cycles = scene_.cycles
    cycles.denoising_use_gpu = True
    cycles.max_bounces = 6
    cycles.diffuse_bounces = 3
    cycles.glossy_bounces = 3
    cycles.adaptive_threshold = 0.04
    cycles.sample_clamp_indirect = 4
    return scene_


OPTIONS, SHOTS = read_command_line()
scene = set_up_scene()
CEILING_PARTS = bpy.data.collections.new("CEILING")  # hidden in the view from above
scene.collection.children.link(CEILING_PARTS)

PLAN = json.load(open(f"{PROJECT}/plan.json"))
CEILING = PLAN["height"]

_plan_rects = [rect for room in PLAN["rooms"].values() for rect in room["rects"]]
ORIGIN_X, ORIGIN_Y = PLAN.get("origin") or (
    min(rect[0] for rect in _plan_rects),
    min(rect[1] for rect in _plan_rects),
)


def to_local(rect):
    x0, y0, x1, y1 = rect
    return (x0 - ORIGIN_X, y0 - ORIGIN_Y, x1 - ORIGIN_X, y1 - ORIGIN_Y)


ROOMS = {name: [to_local(rect) for rect in room["rects"]] for name, room in PLAN["rooms"].items()}
MAIN_RECT = {  # the largest part of each room
    name: max(rects, key=lambda r: (r[2] - r[0]) * (r[3] - r[1])) for name, rects in ROOMS.items()
}
ROOM_TYPE = {name: room["type"] for name, room in PLAN["rooms"].items()}
OPENINGS = [(o["kind"], o["name"], to_local(o["rect"])) for o in PLAN["openings"]]
OPENING = {o["name"]: o for o in PLAN["openings"]}  # with everything plan.json says about it
RAILS = [to_local(rect) for rect in PLAN.get("rails", [])]
# For houses. A room can reach higher than the others, or start lower: heights from this floor.
ROOM_TOP = {name: room.get("top", CEILING) for name, room in PLAN["rooms"].items()}
ROOM_BOTTOM = {name: room.get("bottom", 0) for name, room in PLAN["rooms"].items()}
COLUMNS = [to_local(rect) for rect in PLAN.get("columns", [])]
# rect, underside, and in a room that is higher than the others the ceiling it hangs from
BEAMS = [(to_local(beam[:4]), beam[4], beam[5] if len(beam) > 5 else CEILING) for beam in PLAN.get("beams", [])]
STAIR_DOORS = [to_local(o["rect"]) for o in PLAN["openings"] if o.get("from_stairs")]  # to an upper floor
# the ways in: an upper floor with two homes has two
ENTRANCES = [name for _, name, _ in OPENINGS if name == "Entrance" or OPENING[name].get("from_stairs")]
OPEN_GROUND = [to_local(rect) for rect in PLAN.get("outside", [])]  # no wall here, whatever is next to it

_rects = [rect for rects in ROOMS.values() for rect in rects]
MIN_X, MIN_Y = min(rect[0] for rect in _rects), min(rect[1] for rect in _rects)
MAX_X, MAX_Y = max(rect[2] for rect in _rects), max(rect[3] for rect in _rects)
CENTER_X, CENTER_Y = (MIN_X + MAX_X) / 2, (MIN_Y + MAX_Y) / 2


def is_open_air(room):
    return ROOM_TYPE.get(room) in ("balcony", "utility", "terrace")


def has_roof(room):
    return ROOM_TYPE.get(room) != "terrace"


def nearest_room(x, y):
    """(distance, room); distance is 0 inside a room."""
    return min(
        (math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1)), name)
        for name, rects in ROOMS.items()
        for x0, y0, x1, y1 in rects
    )


def sides(rect):
    """The two sides of an opening: [(room or None, plan direction pointing into it)]"""
    x0, y0, x1, y1 = rect
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    along_x = x1 - x0 > y1 - y0
    reach = (y1 - y0 if along_x else x1 - x0) / 2 + 0.12
    found = []
    for step in (-1, 1):
        dx, dy = (0, step) if along_x else (step, 0)
        distance, room = nearest_room(x + dx * reach, y + dy * reach)
        found.append((room if distance < 0.01 else None, (dx, dy)))
    return found


def opening_heights(kind, name):
    """(sill, head) in metres; plan.json may say otherwise for one opening."""
    sill, head = {
        "open": (0, 2.35),
        "door": (0, 2.12),
        "vent": (1.65, 2.25),
        "window": (0.45, 2.35),
        "slider": (0, 2.35),
    }[kind]
    return OPENING[name].get("sill", sill), OPENING[name].get("head", head)


def passes_overhead(kind, name):
    """An opening of a high room or a staircase that belongs to the floor above."""
    return opening_heights(kind, name)[0] >= CEILING
