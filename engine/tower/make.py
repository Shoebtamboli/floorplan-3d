"""The tower that <project>/tower.py describes -> outside/mesh.json (for bake.py) and tower.json (for the page).

FLAT=<project folder> python make.py
"""

import importlib.util
import json
import os
from collections import defaultdict

from kit import Tower
from mesh import faces, lay_out, light_places

KINDS = ["home", "living", "wide", "small", "stairs", "hall"]


def described(folder):
    """-> (the tower, what stands once: the plot around it)"""
    spec = importlib.util.spec_from_file_location("description", f"{folder}/tower.py")
    description = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(description)
    tower = Tower(getattr(description, "TITLE", "Tower"))
    description.build(tower)
    site = Tower("site")
    if hasattr(description, "site"):
        description.site(site)
    else:  # one tower with its plot in one piece
        site.ground, site.square, site.views = tower.ground, tower.square, tower.views
    return tower, site


def groups_of(part):
    """material -> its pieces, and their places in the light map"""
    quads = (faces(part) if part.solids else []) + part.parts
    groups = defaultdict(lambda: dict(p=[], l=[]))
    if not quads:
        return groups, 0
    spots, scale = lay_out(quads)
    for (material, corners), spot in zip(quads, spots):
        groups[material]["p"].append([[round(float(c), 4) for c in corner] for corner in corners])
        groups[material]["l"].append(light_places(spot))
    print(len(quads), "pieces,", len(part.panes), "windows,", f"{scale:.0f} pixels of light to the metre")
    return groups, scale


def main():
    folder = os.environ["FLAT"]
    tower, site = described(folder)
    square = site.square if len(site.square) == 4 else [*site.square, site.square[2]]
    kinds = lambda panes: [[*[round(v, 3) for v in pane[:6]], pane[6], KINDS.index(pane[7]), pane[8], pane[9]] for pane in panes]
    os.makedirs(f"{folder}/outside", exist_ok=True)
    with open(f"{folder}/outside/mesh.json", "w") as file:
        json.dump(
            dict(
                tower=dict(groups=groups_of(tower)[0], lamps=tower.lamps, panes=tower.panes),
                site=dict(groups=groups_of(site)[0], lamps=site.lamps, panes=site.panes),
                row=[place["x"] for place in tower.row], ground=site.ground, square=square,
            ),
            file,
        )  # fmt: skip
    with open(f"{folder}/tower.json", "w") as file:
        json.dump(
            dict(
                title=tower.title, row=tower.row, levels=tower.levels, views=site.views, ground=site.ground, square=square,
                **{key: getattr(tower, key) for key in ("rails", "palms", "trees", "cars")}, panes=kinds(tower.panes),
                site=dict(**{key: getattr(site, key) for key in ("rails", "palms", "trees", "cars")}, panes=kinds(site.panes), water=getattr(site, "water", [])),
            ),
            file,
        )  # fmt: skip


main()
