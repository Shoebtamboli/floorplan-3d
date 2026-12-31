"""Blender: calculates the soft light of the whole sky on every piece, with the light thrown back between them.

FLAT=<folder of the lowest floor> blender -b -P bake.py
-> outside/light-house.npy, outside/light-ground.npy (0 to 1: how much of the open sky arrives)
"""

import json
import os

import bpy
import numpy as np

HERE = os.path.join(os.environ["FLAT"], "outside")
SAMPLES = int(os.environ.get("SAMPLES", 256))
MAP, GROUND_MAP = 4096, 2048
BRIGHT = dict(plaster=0.8, wood=0.12, charcoal=0.05, brick=0.25, frame=0.03, door=0.25, floor=0.4, wall=0.55, gate=0.05,
              line=0.8, land=0.25, road=0.1, paving=0.4, garden=0.12)  # fmt: skip


def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    shader = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    g = BRIGHT[name]
    shader.inputs["Base Color"].default_value = (g, g, g, 1)
    shader.inputs["Roughness"].default_value = 1
    return m


def new_mesh(name, points, polygons, places, names):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], polygons)
    mesh.uv_layers.new(name="light").data.foreach_set("uv", np.array(places, np.float32).ravel())
    slots = sorted(set(names))
    for slot in slots:
        mesh.materials.append(material(slot))
    mesh.polygons.foreach_set("material_index", [slots.index(n) for n in names])
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(thing)
    return thing


def bake(thing, side, path):
    image = bpy.data.images.new(thing.name, side, side, float_buffer=True)
    for m in thing.data.materials:
        node = m.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        m.node_tree.nodes.active = node
    bpy.ops.object.select_all(action="DESELECT")
    thing.select_set(True)
    bpy.context.view_layer.objects.active = thing
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=3, use_clear=True)
    pixels = np.empty(side * side * 4, np.float32)
    image.pixels.foreach_get(pixels)
    np.save(path, pixels.reshape(side, side, 4)[..., :3].mean(2).astype(np.float16))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with open(f"{HERE}/mesh.json") as file:
        data = json.load(file)

    points, polygons, places, names = [], [], [], []
    for name, group in data["groups"].items():
        for corners, spots in zip(group["p"], group["l"]):
            polygons.append(list(range(len(points), len(points) + 4)))
            points += corners
            places += spots
            names.append(name.split("@")[0])
    house = new_mesh("house", points, polygons, places, names)

    left, front, side = data["square"]
    points, polygons, places, names = [], [], [], []
    for name, height, shape in data["ground"]:
        polygons.append(list(range(len(points), len(points) + len(shape))))
        points += [(x, y, height) for x, y in shape]
        places += [((x - left) / side, (y - front) / side) for x, y in shape]
        names.append(name)
    ground = new_mesh("ground", points, polygons, places, names)
    # one plain sheet takes the light of the ground, just above all its layers
    x, y = left, front
    sheet = new_mesh("sheet", [(x, y, 0.03), (x + side, y, 0.03), (x + side, y + side, 0.03), (x, y + side, 0.03)],
                     [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], ["paving"])  # fmt: skip

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = SAMPLES
    scene.cycles.max_bounces = scene.cycles.diffuse_bounces = 4
    scene.world = bpy.data.worlds.new("sky")
    scene.world.use_nodes = True
    next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (1, 1, 1, 1)
    settings = bpy.context.preferences.addons["cycles"].preferences
    settings.compute_device_type = "METAL"
    settings.get_devices()
    for device in settings.devices:
        device.use = device.type == "METAL"
    scene.cycles.device = "GPU"

    sheet.hide_render = True
    bake(house, MAP, f"{HERE}/light-house.npy")
    sheet.hide_render, ground.hide_render = False, True
    bake(sheet, GROUND_MAP, f"{HERE}/light-ground.npy")


if __name__ == "__main__":
    main()
