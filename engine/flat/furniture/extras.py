"""Lamps, benches, cabinets, towels and other complete pieces."""

import math

import bkit as K

from flat.boxes import DIRECTION, point_at, soft_edge, wall_box
from flat.lighting import add_light, glow
from flat.materials import MATERIALS
from flat.shapes import cushion, disc, lathe


def bowl(x, y, z, material="clayp"):
    profile = [(0.04, 0), (0.09, 0.015), (0.11, 0.05), (0.105, 0.05), (0.08, 0.023), (0.02, 0.01)]
    lathe("bowl", x, y, [(r, z + dz) for r, dz in profile], material)


def fruit_bowl(x, y, z):
    profile = [(0.06, 0), (0.13, 0.03), (0.16, 0.085), (0.155, 0.085), (0.12, 0.038), (0.03, 0.015)]
    lathe("bowl", x, y, [(r, z + dz) for r, dz in profile], "trav")
    for dx, dy, material in ((-0.05, 0, "ochre"), (0.04, 0.04, "terra"), (0.03, -0.05, "ochre")):
        cushion(
            "fruit", (x + dx, y + dy), "S", 0, 0, z + 0.085, (0.07, 0.07, 0.07), material, 0.034, 0, cuts=5
        )


def brass_bowl(x, y, z):
    profile = [(0.05, 0), (0.12, 0.025), (0.145, 0.06), (0.14, 0.06), (0.11, 0.03), (0.03, 0.015)]
    lathe("bowl", x, y, [(r, z + dz) for r, dz in profile], "brass")


def floor_lamp(room, x, y):
    disc("lamp", x, y, 0.14, 0, 0.025, "brass", 0.006)
    K.cyl("lamp", x, -y, 0.011, 0.02, 1.42, MATERIALS["brass"], bevel=0)
    K.cyl("lamp_shade", x, -y, 0.21, 1.36, 1.62, glow(room, "shade"), r2=0.17, bevel=0.002)
    add_light(room, "POINT", (x, y, 1.70), 12, size=0.06)


def bench(at, face, fabric):
    wall_box("bench", at, face, 0.03, 0.36, -0.46, 0.46, 0.40, 0.45, "walnut")
    cushion("bench", at, face, 0.20, 0, 0.475, (0.90, 0.32, 0.07), fabric, 0.03, 0.01)
    for along in (-0.42, 0.42):
        wall_box("bench", at, face, 0.06, 0.33, along - 0.02, along + 0.02, 0, 0.40, "walnut")


def sideboard(at, face, width):
    doors = 3 if width > 1.3 else 2
    half, door = width / 2, width / doors
    wall_box("sideboard", at, face, 0, 0.38, -half, half, 0.16, 0.80, "walnut", bevel=0.005)
    wall_box("sideboard", at, face, 0, 0.39, -half - 0.005, half + 0.005, 0.80, 0.825, "trav", bevel=0.004)
    for i in range(doors):
        left = -half + door * i
        wall_box(
            "sideboard", at, face, 0.38, 0.386, left + 0.03, left + door - 0.03, 0.20, 0.76, "cane", bevel=0
        )
    for along in (-half + 0.07, half - 0.07):
        wall_box("leg", at, face, 0.05, 0.09, along - 0.02, along + 0.02, 0, 0.16, "brass", bevel=0)


def shoe_cabinet(at, face, width):
    doors, half = round(width / 0.38), width / 2
    wall_box("shoe", at, face, 0, 0.34, -half, half, 0.08, 0.90, "walnut", bevel=0.004)
    wall_box("shoe", at, face, 0, 0.35, -half, half, 0.90, 0.925, "trav", bevel=0.004)
    wall_box("plinth", at, face, 0, 0.28, -half + 0.04, half - 0.04, 0, 0.08, "black", bevel=0)
    for i in range(doors):
        left = -half + width / doors * i
        wall_box(
            "shoe",
            at,
            face,
            0.34,
            0.345,
            left + 0.03,
            left + width / doors - 0.03,
            0.13,
            0.85,
            "cane",
            bevel=0,
        )


def towels(at, face):
    wall_box("towel", at, face, 0.045, 0.06, -0.28, 0.28, 1.20, 1.215, "brass", bevel=0)
    wall_box("towel", at, face, 0.035, 0.07, -0.20, 0.12, 0.78, 1.22, "linen", **soft_edge(0.012))
    wall_box("towel", at, face, 0.03, 0.075, 0.14, 0.24, 0.90, 1.22, "terra", **soft_edge(0.012))


def washing_machine(at, face):
    wall_box("washer", at, face, 0.02, 0.60, -0.30, 0.30, -0.02, 0.85, "ceramic", bevel=0.02)
    x, y = point_at(at, face, 0.60, 0)
    dx, dy = DIRECTION[face]
    door = K.cyl("washer_door", x, -y, 0.20, -0.012, 0.012, MATERIALS["tv"])
    door.rotation_euler = (0, math.pi / 2, math.atan2(-dy, dx))
    door.location.z = 0.45


def wall_unit(room, at, face, left, right):
    """A kitchen wall cupboard with a strip of light underneath."""
    length = right - left
    wall_box("upper", at, face, 0, 0.35, left, right, 1.50, 2.28, "shell", bevel=0.002)
    doors = max(1, round(length / 0.5))
    door = length / doors
    for i in range(doors):
        edge = left + door * i
        if i:
            wall_box("seam", at, face, 0.349, 0.352, edge - 0.002, edge + 0.002, 1.51, 2.27, "black", bevel=0)
        pull = edge + door - 0.045 if i % 2 == 0 else edge + 0.045
        wall_box("pull", at, face, 0.35, 0.37, pull - 0.004, pull + 0.004, 1.54, 1.74, "brass", bevel=0)
    wall_box(
        "strip", at, face, 0.28, 0.295, left + 0.03, right - 0.03, 1.485, 1.498, glow(room, "strip"), bevel=0
    )
    lamps = max(1, round(length / 0.8))
    for i in range(lamps):
        x, y = point_at(at, face, 0.24, left + length * (i + 0.5) / lamps)
        add_light(room, "POINT", (x, y, 1.44), 3.5, size=0.04)
