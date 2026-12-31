"""Pack the light maps, textures, model and code into one self-contained <project>/flat.html.

FLAT=<project folder> ~/.blueprint/venv/bin/python pack.py

For a house, floors.json in the folder of the lowest floor names the others, each a project folder of its own:
{"name": "1st floor", "above": [{"folder": "../2nd", "name": "2nd floor", "prefix": "2nd ", "level": 3.0}]}
"""

import base64
import hashlib
import io
import json
import os

import cv2
import numpy as np
from PIL import Image
from write_page import WEB, as_text, read_page, write_page

PROJECT = os.path.abspath(os.environ["FLAT"])
ASSETS = os.environ.get("BLUEPRINT_ASSETS") or os.path.expanduser("~/.blueprint/polyhaven")
SURFACES = f"{WEB}/../engine/tex"
MAP_SIZE = 1024
LAMP_COLOUR_AVERAGE = 0.8333  # of (1, 0.84, 0.66), which the page multiplies in again

random = np.random.default_rng(1)


def main():
    data = pack_floor(PROJECT)
    if os.path.exists(f"{PROJECT}/floors.json"):
        with open(f"{PROJECT}/floors.json") as file:
            floors = json.load(file)
        start_house(data, floors["name"])
        for floor in floors["above"]:
            add_floor(data, floor)
    data["tex"] = pack_surfaces()
    if os.path.exists(f"{PROJECT}/house.json"):  # the whole house around this floor
        with open(f"{PROJECT}/house.json") as file:
            data["house"] = json.load(file)
    add_tower(data)
    write_page(PROJECT, data)


def add_tower(data):
    """A flat in a tower: plan.json says `"tower": {"folder": "..", "middle": [x, y]}`, the middle of its front on the plan."""
    with open(f"{PROJECT}/plan.json") as file:
        plan = json.load(file)
    if "tower" not in plan:
        return
    folder = os.path.normpath(f"{PROJECT}/{plan['tower']['folder']}")
    tower = read_page(folder)["tower"]
    origin = plan.get("origin", [0, 0])
    with open(f"{folder}/outside/mesh.json") as file:
        groups = json.load(file)["tower"]["groups"]
    front = min(y for level in tower["levels"] for box in level["boxes"] for y in box[2:]) - 0.1
    low = {}
    for name, group in groups.items():  # what stands before the building, not higher than a porch
        near = [i for i, corners in enumerate(group["p"]) if all(y < front and z < 6.6 for _, y, z in corners)]
        if near:
            low[name] = dict(p=as_text([group["p"][i] for i in near], np.float32), l=as_text([group["l"][i] for i in near], np.uint16, 65535))
    data["around"] = dict(
        middle=[a - b for a, b in zip(plan["tower"]["middle"], origin)],
        levels=tower["levels"], groups=low, light={name: tower["light"][name] for name in ("site", "ground") if name in tower["light"]},
        palms=[palm for palm in tower["palms"] if palm[2] < 1], site={**tower["site"], "panes": [], "rails": []},
        **{key: tower[key] for key in ("trees", "cars", "ground", "square", "row")},
    )  # fmt: skip


LIGHT = ("maps", "max", "avg")


def pack_floor(project):
    with open(f"{project}/scene.json") as file:
        scene = json.load(file)
    refuse_mismatched_light(project, scene)
    light = pack_light(project, scene)
    # the flat without furniture has light of its own, if engine/export.py was asked for it
    if all(os.path.exists(f"{project}/raw/{room}__empty-day.npy") for room in scene["nb"]) and scene.get("loose"):
        light["empty"] = pack_light(project, scene, "empty-")
    with open(f"{project}/flat.glb", "rb") as file:
        model = base64.b64encode(file.read()).decode()
    return dict(scene=scene, **light, glb=model)


def pack_light(project, scene, mark=""):
    rooms = {room: pack_room(project, room, neighbours, mark) for room, neighbours in scene["nb"].items()}
    return {key: {room: packed[i] for room, packed in rooms.items()} for i, key in enumerate(LIGHT)}


# ---------------------------------------------------------------- several floors


def start_house(data, name):
    scene = data["scene"]
    with open(f"{PROJECT}/plan.json") as file:
        plan = json.load(file)
    # what this floor has above its own ceiling is the wall of a room upstairs
    above = [-99, plan["height"] - 0.1, -99, 99, 99, 99]
    scene["floors"] = [dict(name=name, level=0, prefix="", rooms=list(scene["rooms"]), col=scene["col"], loose=scene.get("loose", []), shared=[above])]
    data["models"] = [dict(glb=data.pop("glb"), floor=0, prefix="", openers=0)]
    data["high"] = [rect for room in plan["rooms"].values() if room.get("top", 0) > plan["height"] for rect in room["rects"]]


def add_floor(data, floor):
    """Put an upper floor into the plan of the house: its rooms get a prefix, its heights count from the lowest floor."""
    folder = os.path.normpath(f"{PROJECT}/{floor['folder']}")
    prefix, level = floor["prefix"], floor["level"]
    other, scene = pack_floor(folder), data["scene"]
    new = other["scene"]

    def named(room):  # a lamp of the floor below keeps its name
        return prefix + room if room in new["rooms"] else room

    for key in ("rooms", "types", "start"):
        scene[key].update({named(room): value for room, value in new[key].items()})
    scene["switch"].update({named(room): [x, y, z + level] for room, (x, y, z) in new["switch"].items()})
    for room, sizes in new.get("pieces", {}).items():  # an older scene.json has none
        for thing in sizes["things"]:
            thing["at"][2] += level
        scene.setdefault("pieces", {})[named(room)] = sizes
    scene["nb"].update({named(room): [named(n) for n in near] for room, near in new["nb"].items()})
    scene["one"] += [[named(room) for room in rooms] for rooms in new["one"]]
    scene["glass"] += [[named(room), *rest] for room, *rest in new["glass"]]
    for door in new["doors"]:
        rooms = [named(room) if room else scene["stairs"]["room"] for room in door["rooms"]]
        scene["doors"].append({**door, "id": prefix + door["id"], "rooms": rooms, "z": door["z"] + level})
    openers = len(scene["openers"])
    scene["openers"] += [{**one, "id": prefix + one["id"], "room": named(one["room"])} for one in new["openers"]]
    for i in (0, 1):
        scene["box"][i] = min(scene["box"][i], new["box"][i])
        scene["box"][i + 2] = max(scene["box"][i + 2], new["box"][i + 2])
    scene["floors"].append(
        dict(
            name=floor["name"],
            level=level,
            prefix=prefix,
            rooms=[named(room) for room in new["rooms"]],
            ways=ways_from_the_stairs(folder),
            col=new["col"] + around_the_stairs(folder, scene["stairs"]),
            loose=new.get("loose", []),
            shared=[[x0, -99, y0, x1, 99, y1] for x0, y0, x1, y1 in data["high"]],
        )
    )
    if not ("empty" in data and "empty" in other):  # all floors or none
        data.pop("empty", None)
        other.pop("empty", None)
    for to, new_light in [(data, other)] + ([(data["empty"], other["empty"])] if "empty" in data else []):
        for key in LIGHT:
            to[key].update({named(room): value for room, value in new_light[key].items()})
    data["models"].append(dict(glb=other["glb"], floor=len(scene["floors"]) - 1, prefix=prefix, openers=openers))


def ways_from_the_stairs(folder):
    with open(f"{folder}/plan.json") as file:
        return [o["rect"] for o in json.load(file)["openings"] if o.get("from_stairs")]


def around_the_stairs(folder, stairs, wall=0.15):
    """The walls of the staircase with a gap for every door of this floor, and the open well."""
    doors = ways_from_the_stairs(folder)
    x0, x1, x2, x3 = stairs["x"]
    front, near, far, back = stairs["y"]
    top, bottom = min(front, back), max(front, back)
    walls = [
        (x0 - wall, top - wall, x0, bottom + wall),
        (x3, top - wall, x3 + wall, bottom + wall),
        (x0, top - wall, x3, top),
        (x0, bottom, x3, bottom + wall),
    ]
    for door in doors:
        walls = [piece for wall in walls for piece in beside(wall, door)]
    # a lift stands in the well: lift.js knows when you can get in
    well = [] if stairs.get("lift") else [(x1, min(near, far), x2, max(near, far))]
    return [list(rect) for rect in well + walls]


def beside(wall, door):
    """What is left of a wall when a door is cut into it."""
    a, b, c, d = wall
    ha, hb, hc, hd = max(a, door[0]), max(b, door[1]), min(c, door[2]), min(d, door[3])
    if hc <= ha or hd <= hb:
        return [wall]
    rest = [(a, b, c, hb), (a, hd, c, d), (a, hb, ha, hd), (hc, hb, c, hd)]
    return [r for r in rest if r[2] - r[0] > 1e-3 and r[3] - r[1] > 1e-3]


# ---------------------------------------------------------------- the baked light


def refuse_mismatched_light(project, scene):
    """Blender lays the surfaces out anew in every run: light baked for another layout shows as black patches."""
    wrong = [room for room in scene["nb"] if not light_belongs_to_model(project, scene, room)]
    if wrong:
        raise SystemExit(
            f"The light does not belong to the model in: {', '.join(wrong)}. "
            "Run engine/export.py without --nobake first."
        )


def light_belongs_to_model(project, scene, room):
    layout = f"{project}/raw/{room}.uv.npz"
    if not os.path.exists(layout):
        return False
    corners = np.round(np.load(layout)["uv"], 5)
    if hashlib.md5(corners.tobytes()).hexdigest() != scene["uv"][room]:
        return False
    lights = ["night", "day", room, *scene["nb"][room]]
    return all(os.path.exists(f"{project}/raw/{room}__{light}.npy") for light in lights)


def read_light(project, room, light):
    """The light in a room from "night", "day" or the lamps of a room, as baked."""
    return np.load(f"{project}/raw/{room}__{light}.npy").astype(np.float32)[..., :3]


def pack_room(project, room, neighbours, mark=""):
    """-> (pictures, the brightest value in each, the average light of the room)

    The pictures: night, own lamps, neighbours three to a picture (red, green, blue), daylight.
    """
    night = read_light(project, room, mark + "night")
    own = read_light(project, room, mark + room)
    day = read_light(project, room, mark + "day")
    if mark:  # on a bare wall you see every blotch
        night, own = even_out(night), even_out(own)
    from_neighbours = [read_light(project, room, mark + neighbour).mean(axis=2) for neighbour in neighbours]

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

    day_code, day_peak = encode(even_out(day), 1.5)
    pictures.append(clean(day_code))

    used = own.sum(axis=2) > 1e-4  # the rest of the map lies between the surfaces
    if not used.any():  # an empty room whose lamps went out with the furniture
        used = (night + day).sum(axis=2) > 1e-4
    step = used.shape[0] // MAP_SIZE, used.shape[1] // MAP_SIZE
    used_small = used[:: step[0], :: step[1]]

    def average(light):
        return [float(np.clip(light[..., channel][used], 0, 3).mean()) for channel in range(3)]

    return (
        [as_data_link(Image.fromarray(picture), 95 if mark else 88) for picture in pictures],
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


def even_out(light):
    """Soft light: pull stray bright or dark dots to their surroundings, then even out the grain."""
    filled = fill_gaps(light, light.sum(axis=2) > 1e-5)
    stops = np.log2(filled + 3e-3).astype(np.float32)
    low, high = stops.min(), stops.max()
    if high == low:
        return filled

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


if __name__ == "__main__":
    main()
