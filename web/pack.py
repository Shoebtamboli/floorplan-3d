"""Pack the light maps, textures, model and code into one self-contained <project>/flat.html.

FLAT=<project folder> ~/.blueprint/venv/bin/python pack.py
"""

import base64
import hashlib
import io
import json
import os

import cv2
import numpy as np
from PIL import Image
from write_page import WEB, write_page

PROJECT = os.path.abspath(os.environ["FLAT"])
ASSETS = os.environ.get("BLUEPRINT_ASSETS") or os.path.expanduser("~/.blueprint/polyhaven")
SURFACES = f"{WEB}/../engine/tex"
MAP_SIZE = 1024
LAMP_COLOUR_AVERAGE = 0.8333  # of (1, 0.84, 0.66), which the page multiplies in again

random = np.random.default_rng(1)


def main():
    with open(f"{PROJECT}/scene.json") as file:
        scene = json.load(file)
    refuse_mismatched_light(scene)

    maps, peaks, averages = {}, {}, {}
    for room, neighbours in scene["nb"].items():
        maps[room], peaks[room], averages[room] = pack_room(room, neighbours)

    with open(f"{PROJECT}/flat.glb", "rb") as file:
        model = base64.b64encode(file.read()).decode()
    data = dict(scene=scene, maps=maps, max=peaks, avg=averages, tex=pack_surfaces(), glb=model)
    write_page(PROJECT, json.dumps(data))


# ---------------------------------------------------------------- the baked light


def refuse_mismatched_light(scene):
    """Blender lays the surfaces out anew in every run: light baked for another layout shows as black patches."""
    wrong = [room for room in scene["nb"] if not light_belongs_to_model(scene, room)]
    if wrong:
        raise SystemExit(
            f"The light does not belong to the model in: {', '.join(wrong)}. "
            "Run engine/export.py without --nobake first."
        )


def light_belongs_to_model(scene, room):
    layout = f"{PROJECT}/raw/{room}.uv.npz"
    if not os.path.exists(layout):
        return False
    corners = np.round(np.load(layout)["uv"], 5)
    if hashlib.md5(corners.tobytes()).hexdigest() != scene["uv"][room]:
        return False
    lights = ["night", "day", room, *scene["nb"][room]]
    return all(os.path.exists(f"{PROJECT}/raw/{room}__{light}.npy") for light in lights)


def read_light(room, light):
    """The light in a room from "night", "day" or the lamps of a room, as baked."""
    return np.load(f"{PROJECT}/raw/{room}__{light}.npy").astype(np.float32)[..., :3]


def pack_room(room, neighbours):
    """-> (pictures, the brightest value in each, the average light of the room)

    The pictures: night, own lamps, neighbours three to a picture (red, green, blue), daylight.
    """
    night = read_light(room, "night")
    own = read_light(room, room)
    day = read_light(room, "day")
    from_neighbours = [read_light(room, neighbour).mean(axis=2) for neighbour in neighbours]

    night_code, night_peak = encode(night, 2)
    own_code, own_peak = encode(own, 4)
    pictures = [clean(night_code), clean(own_code)]

    neighbour_peaks = []
    for first in range(0, len(neighbours), 3):
        channels = np.zeros((MAP_SIZE, MAP_SIZE, 3), np.float32)
        for channel, light in enumerate(from_neighbours[first : first + 3]):
            channels[..., channel], peak = encode(light / LAMP_COLOUR_AVERAGE, 3)
            neighbour_peaks.append(peak)
        pictures.append(clean(channels))

    day_code, day_peak = encode(smooth_daylight(day), 1.5)
    pictures.append(clean(day_code))

    used = own.sum(axis=2) > 1e-4  # the rest of the map lies between the surfaces
    step = used.shape[0] // MAP_SIZE, used.shape[1] // MAP_SIZE
    used_small = used[:: step[0], :: step[1]]

    def average(light):
        return [float(np.clip(light[..., channel][used], 0, 3).mean()) for channel in range(3)]

    return (
        [as_data_link(Image.fromarray(picture)) for picture in pictures],
        dict(day=day_peak, night=night_peak, own=own_peak, nb=neighbour_peaks),
        dict(
            day=average(day),
            night=average(night),
            own=average(own),
            nb=[float(light[used_small].mean()) for light in from_neighbours],
        ),
    )


def encode(light, limit):
    """Cube root coding keeps the dark end smooth; the page cubes it back. -> (0..1, peak)"""
    brightest = light.max(axis=2) if light.ndim == 3 else light
    peak = float(min(limit, max(np.percentile(brightest, 99.8), 1e-3)))
    return np.cbrt(np.clip(light / peak, 0, 1)), peak


def fill_gaps(picture, is_lit):
    """Unlit pixels take the nearest lit one, so that no filter can pull black into a surface."""
    _, nearest = cv2.distanceTransformWithLabels(
        (~is_lit).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL
    )
    pixel_of = np.zeros(nearest.max() + 1, np.int64)
    pixel_of[nearest[is_lit]] = np.flatnonzero(is_lit)
    return picture.reshape(-1, 3)[pixel_of[nearest]].reshape(picture.shape)


def median(picture, size):
    return np.dstack([cv2.medianBlur(picture[..., channel].copy(), size) for channel in range(3)])


def smooth_daylight(light):
    """Soft indoor daylight: pull stray bright or dark dots to their surroundings, then even out the grain."""
    filled = fill_gaps(light, light.sum(axis=2) > 1e-5)
    stops = np.log2(filled + 3e-3).astype(np.float32)
    low, high = stops.min(), stops.max()

    def as_bytes(values):
        return ((values - low) / (high - low) * 255).clip(0, 255).astype(np.uint8)

    for size in (15, 9):
        around = median(as_bytes(stops), size).astype(np.float32) / 255 * (high - low) + low
        is_stray = np.abs(stops - around).max(axis=2, keepdims=True) > 0.38
        stops = np.where(is_stray, around, stops)
    stops = cv2.bilateralFilter(stops.astype(np.float32), 13, 0.6, 6)
    stops = cv2.bilateralFilter(stops, 9, 0.4, 4)
    return (np.exp2(stops) - 3e-3).clip(0)


def clean(code):
    """Remove the grain of the bake. A little noise at the end hides the steps of 8 bits."""
    filled = fill_gaps(code, code.max(axis=2) > 0.02).astype(np.float32)
    picture = (median(filled, 5) * 255).clip(0, 255).astype(np.uint8)
    picture = cv2.fastNlMeansDenoisingColored(picture, None, 9, 9, 5, 17).astype(np.float32)
    picture = cv2.bilateralFilter(picture, 9, 14, 4)
    noise = random.random(picture.shape) - 0.5
    return (picture + noise).clip(0, 255).round().astype(np.uint8)


# ---------------------------------------------------------------- pictures


def as_data_link(picture, quality=88):
    file = io.BytesIO()
    picture.save(file, "WEBP", quality=quality, method=4)
    return "data:image/webp;base64," + base64.b64encode(file.getvalue()).decode()


def pack_surfaces():
    """The tiling surfaces and the bumps of the cloths, with their size in metres."""
    with open(f"{SURFACES}/sizes.json") as file:
        sizes = json.load(file)
    surfaces = {
        name: dict(src=as_data_link(Image.open(f"{SURFACES}/{name}.jpg").convert("RGB"), 84), size=size)
        for name, size in sizes.items()
    }
    surfaces["linen_n"] = pack_bumps("rough_linen", 0.35)
    surfaces["boucle_n"] = pack_bumps("wool_boucle", 0.3)
    return surfaces


def pack_bumps(asset, size):
    picture = Image.open(f"{ASSETS}/{asset}/nor.jpg").convert("RGB").resize((512, 512))
    return dict(src=as_data_link(picture, 85), size=(size, size), normal=True)


main()
