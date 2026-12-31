"""Build the flat in Blender and take pictures of it.

FLAT=<project folder> blender -b --factory-startup -P build.py -- [room ...|all|top]
    [--state on|off|both] [--res 960x540] [--samples 48] [--out DIR] [--blend 1]
"""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
from flat import api
from flat.cameras import aim, new_camera, views
from flat.joinery import build_joinery
from flat.lighting import SPOTS, auto_spots, downlights, lamps_below, night_fill, switch
from flat.outside import build_outside
from flat.pieces import loose
from flat.placing import report
from flat.project import CEILING_PARTS, OPTIONS, PROJECT, ROOMS, SHOTS, scene
from flat.rooms import furnish
from flat.shell import build_shell
from flat.stairs import build_stairs


def furnish_flat():
    """By interior.py in the project folder if there is one, else every room by rule."""
    own_layout = f"{PROJECT}/interior.py"
    if os.path.exists(own_layout):
        with open(own_layout) as file:
            exec(compile(file.read(), own_layout, "exec"), {**vars(api), "furnish": furnish})
    else:
        for room in ROOMS:
            furnish(room)
    report()


def build_flat():
    build_shell()
    build_joinery()
    build_stairs()
    with loose():
        furnish_flat()
    for room in ROOMS:
        points, watts = SPOTS.get(room) or auto_spots(room)
        downlights(room, points, watts)
    night_fill()
    lamps_below()
    build_outside()


def take_pictures():
    folder = OPTIONS.get("out", f"{PROJECT}/stills")
    os.makedirs(folder, exist_ok=True)
    camera, places = new_camera(), views()
    states = ("on", "off") if OPTIONS["state"] == "both" else (OPTIONS["state"],)
    for name in places if SHOTS == ["all"] else SHOTS:
        aim(camera, *places[name])
        CEILING_PARTS.hide_render = name == "top"
        for state in states:
            for room in ROOMS:
                switch(room, 1.0 if state == "on" else 0.0)
            scene.view_settings.exposure = float(OPTIONS.get("exposure", 0.55))
            scene.render.filepath = f"{folder}/{name}_{state}.png"
            started = time.time()
            bpy.ops.render.render(write_still=True)
            print(f"SHOT {name} {state} {time.time() - started:.1f}s", flush=True)


if __name__ == "__main__":
    build_flat()
    if OPTIONS.get("blend"):
        bpy.ops.wm.save_as_mainfile(filepath=f"{PROJECT}/flat.blend")
    take_pictures()
