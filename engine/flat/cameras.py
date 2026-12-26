"""Where the pictures are taken from: the spots you land on in the page, and one from above."""

import json
import os

import bpy
from mathutils import Vector

from flat.project import CENTER_X, CENTER_Y, MAX_X, MAX_Y, MIN_X, MIN_Y, PROJECT, scene


def views():
    """name -> (eye, look at, lens)"""
    size = max(1, (MAX_Y - MIN_Y) / 11, (MAX_X - MIN_X) / 16)
    found = {"top": ((CENTER_X, CENTER_Y + 5.1, 27 * size), (CENTER_X, CENTER_Y, 0), 40)}
    path = f"{PROJECT}/scene.json"  # written by export.py
    if os.path.exists(path):
        for room, (x, y, look_x, look_y) in json.load(open(path))["start"].items():
            found[room] = ((x, y, 1.5), (look_x, look_y, 0.95), 17)
    return found


def new_camera():
    camera = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(camera)
    camera.data.clip_start = 0.03
    camera.data.clip_end = 1000
    scene.camera = camera
    return camera


def aim(camera, eye, target, lens):
    camera.data.lens = lens
    camera.location = (eye[0], -eye[1], eye[2])
    direction = Vector((target[0], -target[1], target[2])) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
