"""The page of a whole building: <project>/flat.html, from tower.json and the light in outside/. See references/tower.md.

FLAT=<project folder> ~/.blueprint/venv/bin/python pack_tower.py
"""

import base64
import hashlib
import json
import os

import cv2
import numpy as np
from write_page import as_text, write_page

PROJECT = os.path.abspath(os.environ["FLAT"])


def light(name):
    """Two kinds of light in one picture, as square roots: red the open sky, green the lamps. -> picture, brightest lamp"""
    raw = [np.load(f"{PROJECT}/outside/light-{name}-{kind}.npy").astype(np.float32) for kind in ("sky", "lamps")]
    raw = [cv2.medianBlur(cv2.medianBlur(part, 5), 5) for part in raw]  # no bright dots
    peak = float(max(np.percentile(raw[1][raw[1] > 0], 99.5), 1e-3))
    sky, lamps = [cv2.bilateralFilter(np.sqrt(np.clip(part, 0, 1)), 7, 0.07, 2.2) for part in (raw[0], raw[1] / peak)]
    picture = np.dstack([np.zeros_like(sky), lamps, sky])  # cv2 counts blue, green, red
    ok, file = cv2.imencode(".webp", (picture * 255 + 0.5).astype(np.uint8)[::-1], [cv2.IMWRITE_WEBP_QUALITY, 90])
    assert ok
    return "data:image/webp;base64," + base64.b64encode(file).decode(), peak


def main():
    with open(f"{PROJECT}/tower.json") as file:
        tower = json.load(file)
    with open(f"{PROJECT}/outside/mesh.json", "rb") as file, open(f"{PROJECT}/outside/light.sum") as sum_:
        text = file.read()
        if hashlib.sha1(text).hexdigest() != sum_.read():
            raise SystemExit("The tower has changed since its light was calculated: run engine/tower/build.sh")
    mesh = json.loads(text)
    as_groups = lambda groups: {name: dict(p=as_text(g["p"], np.float32), l=as_text(g["l"], np.uint16, 65535)) for name, g in groups.items()}
    tower["groups"], tower["site"]["groups"] = as_groups(mesh["tower"]["groups"]), as_groups(mesh["site"]["groups"])
    tower["light"] = {name: light(name) for name in ("tower", "site", "ground") if name == "ground" or mesh[name]["groups"]}
    # the least that the shared parts (sky, sun, town) want to know of a flat
    scene = dict(
        title=tower["title"], rooms={"Home": [[-5, -5, 5, 5]]}, types={"Home": "living"}, nb={"Home": []}, one=[], entry="Home",
        glass=[["Home", 3, 0, 2.4, 0, 0, 1]], box=[-1, -1, 1, 1], H=2.9, col=[], switch={}, doors=[], openers=[],
        place=dict(name="Pune", lat=18.52, lon=73.86, tz=5.5, zone="Asia/Kolkata"), faces=dict(room="Home", off=0, bearing=180),
    )  # fmt: skip
    write_page(PROJECT, dict(scene=scene, tower=tower), "tower/index.html", "tower/main.js")


main()
