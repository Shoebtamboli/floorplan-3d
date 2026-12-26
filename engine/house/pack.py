"""The house from outside for the page: outside/mesh.json, its light, views, sizes and the ground -> house.json

FLAT=<folder of the lowest floor> python pack.py            (after bake.py; then web/pack.py makes the page)
"""

import base64
import json
import os

import cv2
import numpy as np
from mesh import inset
from solids import WALL, House, joined, line_of

Z = 0.12  # sizes are drawn just above the ground


def light(folder, name):
    """0 to 1 of the open sky, as square roots, smoothed a little."""
    raw = np.load(f"{folder}/outside/light-{name}.npy").astype(np.float32)
    coded = cv2.bilateralFilter(np.sqrt(np.clip(raw, 0, 1)), 5, 0.06, 1.6)
    ok, file = cv2.imencode(".webp", (coded * 255 + 0.5).astype(np.uint8)[::-1], [cv2.IMWRITE_WEBP_QUALITY, 88])
    assert ok
    return "data:image/webp;base64," + base64.b64encode(file).decode()


def packed(numbers, kind, scale=1):
    values = np.array(numbers, np.float64) * scale
    return base64.b64encode((values.round() if scale != 1 else values).astype(kind).tobytes()).decode()


def views(box, high):
    """name -> (eye, looking at), far enough for the size of the house"""
    x0, x1, y0, y1 = box
    x, y, z = (x0 + x1) / 2, (y0 + y1) / 2, high * 0.42
    far = 1.15 * max(x1 - x0, y1 - y0, high) + 10
    return dict(
        corner=[[x0 - far * 0.7, y0 - far * 0.75, high * 0.45], [x, y, high * 0.35]],
        front=[[x, y0 - far, z], [x, y0, z]],
        left=[[x0 - far, y, z], [x0, y, z]],
        back=[[x1 + far * 0.3, y1 + far * 0.95, high * 0.6], [x, y, z]],
        right=[[x1 + far * 0.95, y0 - far * 0.3, high * 0.5], [x, y, z]],
        above=[[x, y - 0.6, high + far * 1.6], [x, y, 0]],
        street=[[x0 - 9, y0 - 8, 1.65], [x, y0 + 3, high * 0.4]],
    )


def sizes(box):
    x0, x1, y0, y1 = box
    return [
        [f"{x1 - x0:.2f} m", [x0, y0 - 0.9, Z], [x1, y0 - 0.9, Z]],
        [f"{y1 - y0:.2f} m", [x1 + 0.9, y0, Z], [x1 + 0.9, y1, Z]],
    ]


def ground(house):
    """Where you can walk below the house. y points down the page here, heights count from the lowest floor."""
    site = house.site
    parking = site.get("parking") or dict(rect=[0, 0, 0, 0], level=site["ground"])
    cells, lines, _ = house.paint()
    layer = max(i for i, v in enumerate(lines[2][:-1]) if v <= parking["level"] + house.up + 1.0)
    blocks = [[lines[0][i], -lines[1][b], lines[0][a], -lines[1][j]] for (i, a), (j, b), _ in joined(cells[:, :, layer : layer + 1] > 0)]
    edge = inset([(x, -y) for x, y in site["plot"]], WALL / 2)
    walls = [[ax, -ay, bx, -by] for (ax, ay), (bx, by) in zip(edge, edge[1:] + edge[:1])]
    return dict(level=site["ground"], floor=parking, blocks=blocks, walls=walls, start=site.get("start") or in_front_of_the_door(house))


def in_front_of_the_door(house):
    """[x, y, look at x, look at y]: 1.6 m away from the front door, on the side without a room."""
    door = next(o["rect"] for o in house.floors[0]["plan"]["openings"] if o["name"] == "Entrance")
    axis, at, a0, a1 = line_of(door)
    x0, y0, x1, y1 = house.stairs_room()["rects"][0]
    middle = (a0 + a1) / 2
    if axis == "x":
        side = 1 if -at > (y0 + y1) / 2 else -1
        return [middle, -at + side * 1.6, middle, -at]
    side = 1 if at > (x0 + x1) / 2 else -1
    return [at + side * 1.6, -middle, at, -middle]


def main():
    house = House(os.environ["FLAT"])
    with open(f"{house.folder}/outside/mesh.json") as file:
        mesh = json.load(file)
    rects = [rect for floor in house.floors for room in floor["plan"]["rooms"].values() for rect in room["rects"]]
    box = [min(r[0] for r in rects) - WALL, max(r[2] for r in rects) + WALL, -max(r[3] for r in rects) - WALL, -min(r[1] for r in rects) + WALL]
    high = max(solid[6] for solid in house.solids)
    site = house.site
    data = dict(
        groups={n: dict(p=packed(g["p"], np.float32), l=packed(g["l"], np.uint16, 65535)) for n, g in mesh["groups"].items()},
        glass=mesh["glass"],
        groundShapes=mesh["ground"],
        groundSquare=mesh["square"],
        light=dict(house=light(house.folder, "house"), ground=light(house.folder, "ground")),
        views={**views(box, high), **site.get("views", {})},
        viewNames=site.get("viewNames", {}),
        lines=sizes(box) + site.get("sizes", []),
        levels=[[0, "Ground"], *[[floor["z"], f"{floor['name']} +{floor['z']:.2f}"] for floor in house.floors]],
        levelsAt=[box[1] + 1.6, box[2] - 0.6],
        areas=[],
        middle=[(box[0] + box[1]) / 2, (box[2] + box[3]) / 2, high * 0.4],
        trees=[[x, -y, tall, wide] for x, y, tall, wide in site.get("trees", [])],
        ground=ground(house),
    )
    with open(f"{house.folder}/house.json", "w") as file:
        json.dump(data, file)
    print("house.json", os.path.getsize(f"{house.folder}/house.json") // 1024, "kB")


main()
