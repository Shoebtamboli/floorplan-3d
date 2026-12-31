"""Lamps, benches, cabinets, towels and other complete pieces."""

import math

import bkit as K

from flat.boxes import DIRECTION, point_at, soft_edge, wall_box
from flat.lighting import add_light, glow
from flat.materials import MATERIALS
from flat.pieces import built_in, piece
from flat.shapes import cushion, disc, lathe


def tray(x, y, z):
    """A round brass tray with a candle and a cup."""
    lathe("tray", x, y, [(0.13, z), (0.148, z + 0.004), (0.152, z + 0.018), (0.147, z + 0.018), (0.142, z + 0.007), (0.02, z + 0.006)], "brass", 48)
    lathe("candle", x - 0.055, y - 0.03, [(0.036, z + 0.006), (0.038, z + 0.01), (0.038, z + 0.085), (0.034, z + 0.085), (0.033, z + 0.07), (0.004, z + 0.07)], "chalk", 32)
    K.cyl("candle", x - 0.055, -(y - 0.03), 0.0015, z + 0.068, z + 0.082, MATERIALS["iron"], verts=6, bevel=0)
    lathe("cup", x + 0.05, y + 0.04, [(0.022, z + 0.006), (0.034, z + 0.02), (0.038, z + 0.06), (0.035, z + 0.06), (0.031, z + 0.022), (0.004, z + 0.016)], "clayp", 32)


def bowl(x, y, z, material="clayp"):
    profile = [(0.04, 0), (0.09, 0.015), (0.11, 0.05), (0.105, 0.05), (0.08, 0.023), (0.02, 0.01)]
    lathe("bowl", x, y, [(r, z + dz) for r, dz in profile], material)


def fruit_bowl(x, y, z):
    profile = [(0.055, 0), (0.09, 0.008), (0.13, 0.032), (0.158, 0.075), (0.160, 0.085), (0.155, 0.085), (0.125, 0.041), (0.085, 0.018), (0.03, 0.014)]
    lathe("detail", x, y, [(r, z + dz) for r, dz in profile], "trav", 48)
    for dx, dy, high, material in (
        (-0.052, -0.012, 0.022, "orange"),
        (0.040, 0.044, 0.024, "apple"),
        (0.036, -0.044, 0.023, "orange"),
        (-0.030, 0.058, 0.026, "apple"),
        (0.002, 0.002, 0.066, "apple"),
    ):
        fruit(x + dx, y + dy, z + high, material)


def fruit(x, y, z, material):
    """An apple with its two hollows and a stalk, or an orange."""
    r = 0.036
    hollow = 0.011 if material == "apple" else 0.002
    profile = []
    for i in range(13):
        down = math.pi * (12 - i) / 12
        dent = hollow * (max(0, abs(math.cos(down)) - 0.72) / 0.28) ** 2
        profile.append((max(0.001, r * math.sin(down) * 1.04), z + r + (r - dent) * math.cos(down) * 0.94))
    lathe("detail", x, y, profile, material, 24)
    if material == "apple":
        K.cyl("detail", x, -y, 0.0014, z + 2 * r - 0.016, z + 2 * r + 0.005, MATERIALS["iron"], verts=8, bevel=0)


def brass_bowl(x, y, z):
    profile = [(0.05, 0), (0.12, 0.025), (0.145, 0.06), (0.14, 0.06), (0.11, 0.03), (0.03, 0.015)]
    lathe("bowl", x, y, [(r, z + dz) for r, dz in profile], "brass")


@piece("Floor lamp")
def floor_lamp(room, x, y):
    disc("lamp", x, y, 0.14, 0, 0.025, "brass", 0.006)
    K.cyl("lamp", x, -y, 0.011, 0.02, 1.42, MATERIALS["brass"], bevel=0)
    K.cyl("lamp_shade", x, -y, 0.21, 1.36, 1.62, glow(room, "shade"), r2=0.17, bevel=0.002)
    add_light(room, "POINT", (x, y, 1.70), 12, size=0.06)


@piece("Bench")
def bench(at, face, fabric):
    wall_box("bench", at, face, 0.03, 0.36, -0.46, 0.46, 0.40, 0.45, "walnut")
    cushion("bench", at, face, 0.20, 0, 0.475, (0.90, 0.32, 0.07), fabric, 0.03, 0.01)
    for along in (-0.42, 0.42):
        wall_box("bench", at, face, 0.06, 0.33, along - 0.02, along + 0.02, 0, 0.40, "walnut")


@piece("Sideboard")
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


@piece("Shoe cabinet")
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


@piece("Washing machine")
def washing_machine(at, face):
    wall_box("washer", at, face, 0.02, 0.60, -0.30, 0.30, -0.02, 0.85, "ceramic", bevel=0.02)
    x, y = point_at(at, face, 0.60, 0)
    dx, dy = DIRECTION[face]
    door = K.cyl("washer_door", x, -y, 0.20, -0.012, 0.012, MATERIALS["tv"])
    door.rotation_euler = (0, math.pi / 2, math.atan2(-dy, dx))
    door.location.z = 0.45


@built_in()
@piece("Wall cupboard")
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
