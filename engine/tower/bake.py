"""Blender: two kinds of soft light on every piece: the open sky, and all the lamps and lit windows of an evening.

FLAT=<project folder> blender -b --factory-startup --python-exit-code 1 -P bake.py
-> outside/light-{tower,site,ground}-{sky,lamps}.npy; SAMPLES=16 for a first look

All towers of a row stand in the scene, one of them in the middle takes the light for all.
"""

import hashlib
import json
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "house"))
import bake as house  # noqa: E402

HERE = os.path.join(os.environ["FLAT"], "outside")
SIZES = dict(tower=(4096, 4096), site=(2048, 2048))
GROUND = 4096  # pixels along the longer side
house.BRIGHT.update(taupe=0.3, white=0.75, cream=0.62, dark=0.13, stone=0.27, wood=0.22, grey=0.3, panel=0.35, planter=0.4, screen=0.5,
                    mullion=0.12, rail=0.4, kerb=0.5, hedge=0.06, lawn=0.1, mosaic=0.4, tiles=0.5, play=0.2, rubber=0.25, deck=0.25,
                    pergola=0.2, lime=0.3, red=0.2, sun=0.5, glow=0.8)  # fmt: skip


def linked(thing):
    bpy.context.collection.objects.link(thing)
    return thing


def mesh_of(name, groups):
    points, polygons, places, names = [], [], [], []
    for material, group in groups.items():
        for corners, spots in zip(group["p"], group["l"]):
            polygons.append(list(range(len(points), len(points) + 4)))
            points += corners
            places += spots
            names.append(material)
    return house.new_mesh(name, points, polygons, places, names)


def lit_windows(name, panes):
    if not panes:
        return None
    points, polygons = [], []
    for ax, ay, bx, by, z0, z1, *_ in panes:
        out = np.array([by - ay, ax - bx]) / np.hypot(bx - ax, by - ay) * 0.04
        a, b = np.array([ax, ay]) + out, np.array([bx, by]) + out
        polygons.append(list(range(len(points), len(points) + 4)))
        points += [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], polygons)
    m = bpy.data.materials.new("glow")
    m.use_nodes = True
    nodes = m.node_tree.nodes
    glow = nodes.new("ShaderNodeEmission")
    glow.inputs["Strength"].default_value = 1.1
    m.node_tree.links.new(glow.outputs[0], next(n for n in nodes if n.type == "OUTPUT_MATERIAL").inputs[0])
    mesh.materials.append(m)
    return linked(bpy.data.objects.new(name, mesh))


def bake(thing, size, path):
    image = bpy.data.images.new(thing.name, *size, float_buffer=True)
    for m in thing.data.materials:
        node = m.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        m.node_tree.nodes.active = node
    bpy.ops.object.select_all(action="DESELECT")
    thing.select_set(True)
    bpy.context.view_layer.objects.active = thing
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=3, use_clear=True)
    pixels = np.empty(size[0] * size[1] * 4, np.float32)
    image.pixels.foreach_get(pixels)
    np.save(path, pixels.reshape(size[1], size[0], 4)[..., :3].mean(2).astype(np.float16))
    print("LIGHT", path, flush=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with open(f"{HERE}/mesh.json") as file:
        data = json.load(file)
    row = sorted(data["row"], key=abs)  # the one in the middle first
    targets = {name: mesh_of(name, data[name]["groups"]) for name in SIZES if data[name]["groups"]}
    glass = lit_windows("windows", data["tower"]["panes"])
    lit_windows("windows of the site", data["site"]["panes"])
    targets["tower"].location.x = glass.location.x = row[0]
    for x in row[1:]:
        for thing in (targets["tower"], glass):
            twin = linked(thing.copy())  # the same mesh, somewhere else
            twin.location.x = x

    left, front, wide, deep = data["square"]
    square = lambda z, x, y, w, d: [(x, y, z), (x + w, y, z), (x + w, y + d, z), (x, y + d, z)]
    corners = [(0, 0), (1, 0), (1, 1), (0, 1)]
    house.new_mesh("town", square(-0.05, -900, -900, 1800, 1800), [(0, 1, 2, 3)], corners, ["land"])
    targets["ground"] = house.new_mesh("ground", square(0.0, left, front, wide, deep), [(0, 1, 2, 3)], corners, ["paving"])
    longer = max(wide, deep)
    SIZES["ground"] = tuple(max(512, 2 ** round(np.log2(GROUND * side / longer))) for side in (wide, deep))

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = int(os.environ.get("SAMPLES", 64))
    scene.cycles.max_bounces = scene.cycles.diffuse_bounces = 4
    settings = bpy.context.preferences.addons["cycles"].preferences
    settings.compute_device_type = "METAL"
    settings.get_devices()
    for device in settings.devices:
        device.use = device.type == "METAL"
    scene.cycles.device = "GPU"
    scene.world = bpy.data.worlds.new("sky")
    scene.world.use_nodes = True
    sky = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")

    def bake_all(kind):
        for name, thing in targets.items():
            bake(thing, SIZES[name], f"{HERE}/light-{name}-{kind}.npy")

    sky.inputs["Color"].default_value = (1, 1, 1, 1)
    bake_all("sky")
    sky.inputs["Color"].default_value = (0, 0, 0, 1)
    lamps = [(x + shift, *rest) for shift in row for x, *rest in data["tower"]["lamps"]] + data["site"]["lamps"]
    for i, (x, y, z, watts, size) in enumerate(lamps):
        light = bpy.data.lights.new(f"lamp{i}", "POINT")
        light.energy, light.shadow_soft_size = watts, size
        linked(bpy.data.objects.new(f"lamp{i}", light)).location = (x, y, z)
    bake_all("lamps")
    with open(f"{HERE}/mesh.json", "rb") as file, open(f"{HERE}/light.sum", "w") as sum_:
        sum_.write(hashlib.sha1(file.read()).hexdigest())


main()
