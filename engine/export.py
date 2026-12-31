"""Turn the flat into what the page needs: flat.glb, scene.json and the light maps in raw/.

FLAT=<project folder> blender -b --factory-startup -P export.py --
    [--nobake 1] [--rooms A,B] [--spp 64] [--dayspp 192] [--empty 0]
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build import build_flat
from flat.furniture.openers import OPENERS
from flat.page.lightmaps import bake, join_groups, unwrap_for_light
from flat.page.links import neighbours, open_plan_groups, sunlit_openings
from flat.page.model import cut_leaves_free, cut_loose_free, goes, write_glb
from flat.page.parts import add_surroundings, collect
from flat.page.standing import (
    Floor,
    add_switches,
    door_swings,
    landing_spots,
    switch_places,
    warn_about_cut_off_rooms,
)
from flat.pieces import measure
from flat.project import (
    CEILING,
    MAX_X,
    MAX_Y,
    MIN_X,
    MIN_Y,
    OPTIONS,
    PLAN,
    PROJECT,
    ROOM_BOTTOM,
    ROOM_TOP,
    ROOM_TYPE,
    ROOMS,
    STAIR_DOORS,
)
from flat.stairs import STAIRS

# Turn from the side one balcony looks to, to the lower edge of the plan.
TURN = {"S": 0, "W": -90, "N": 180, "E": 90}


def scene_data(parts, floor, switches, near, fingerprints):
    """Everything the page has to know besides the shapes."""
    faces = PLAN.get("faces") or {}
    return {
        "title": PLAN.get("title", "Flat"),
        "place": PLAN.get("place"),
        "faces": {
            "room": faces.get("room"),
            "bearing": faces.get("bearing"),
            "off": TURN[faces.get("side", "S")],
        },
        "rooms": ROOMS,
        "types": ROOM_TYPE,
        "H": CEILING,
        "box": [round(v, 3) for v in (MIN_X, MIN_Y, MAX_X, MAX_Y)],
        "entry": floor.entry_room,
        "start": landing_spots(floor),
        "switch": switches,
        "doors": door_swings(),
        "openers": OPENERS,
        "col": [[round(v, 3) for v in rect] for rect in parts.colliders if not is_open(rect)],
        "loose": [i for i, rect in enumerate(r for r in parts.colliders if not is_open(r)) if rect in parts.loose],
        "nb": near,
        "one": open_plan_groups(),
        "glass": sunlit_openings(),
        "uv": fingerprints,
        "looks": PLAN.get("looks", {}),
        "stairs": STAIRS and STAIRS.for_page(),
    }


def is_open(rect):
    """The front door of a flat is the edge of the world; on an upper floor of a house it leads to the stairs.
    A lift in their well is open when it is there: the page looks after that."""
    return tuple(rect) in STAIR_DOORS or bool(STAIRS and STAIRS.lift and tuple(rect) == STAIRS.well)


def main():
    build_flat()
    pieces = measure()
    parts = collect()
    add_surroundings(parts)
    floor = Floor(parts)
    warn_about_cut_off_rooms(floor)
    switches = add_switches(parts, switch_places(parts, floor))

    calculate_light = "nobake" not in OPTIONS
    objects = join_groups(parts)
    rooms = [room for room in ROOMS if "room|" + room in objects]
    fingerprints = unwrap_for_light(objects, rooms, keep=calculate_light)
    near = neighbours(rooms)
    with open(f"{PROJECT}/scene.json", "w") as file:
        json.dump(scene_data(parts, floor, switches, near, fingerprints) | {"pieces": pieces}, file)
    if calculate_light:
        bake(objects, rooms, near)
    cut_leaves_free(objects, rooms)
    cut_loose_free(objects)
    if calculate_light and OPTIONS.get("empty", "1") == "1":
        bake(objects, rooms, near, gone=goes)
    write_glb(objects, f"{PROJECT}/flat.glb")


main()
