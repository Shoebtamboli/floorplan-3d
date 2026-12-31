"""Calculate the light that falls on every room, one map per switch.

Light adds up: the page takes the night map, the daylight map and one map per lamp circuit, and
mixes them for any combination of switches. Maps are kept in <project>/raw and never redone
unless the room's shape changes.
"""

import hashlib
import math
import os
import shutil
import time

import bkit as K
import bpy
import numpy as np
from mathutils import Vector

from flat.lighting import LIGHTS, switch
from flat.outside import SKY
from flat.page.links import rail_direction
from flat.pieces import LOOSE
from flat.project import (
    CEILING,
    OPENINGS,
    OPTIONS,
    PROJECT,
    RAILS,
    ROOM_TYPE,
    ROOMS,
    has_roof,
    is_open_air,
    opening_heights,
    scene,
    sides,
)

RAW = f"{PROJECT}/raw"
MARGIN_ANGLE = math.radians(66)


# ---------------------------------------------------------------- one mesh per room, unwrapped


def join_groups(parts):
    """name -> one object per group, textured in metres."""
    for thing in list(scene.objects):  # the originals have been copied
        kept = any(thing is mesh for meshes in parts.groups.values() for mesh in meshes)
        if thing.type in ("MESH", "EMPTY") and not kept:
            bpy.data.objects.remove(thing)
    joined = {}
    for name, meshes in parts.groups.items():
        if not name.startswith("model"):
            for mesh in meshes:
                unwrap_in_metres(mesh.data)
        select(meshes)
        if len(meshes) > 1:
            bpy.ops.object.join()
        joined[name] = bpy.context.view_layer.objects.active
        joined[name].name = name
    return joined


def select(things):
    bpy.ops.object.select_all(action="DESELECT")
    for thing in things:
        thing.select_set(True)
    bpy.context.view_layer.objects.active = things[0]


def unwrap_in_metres(mesh):
    """Lay textures flat on each face, one unit per metre."""
    while mesh.uv_layers:
        mesh.uv_layers.remove(mesh.uv_layers[0])
    layer = mesh.uv_layers.new(name="uv").data
    for face in mesh.polygons:
        slope = [abs(v) for v in face.normal]
        main_axis = slope.index(max(slope))
        for loop in face.loop_indices:
            point = mesh.vertices[mesh.loops[loop].vertex_index].co
            layer[loop].uv = [(point.y, point.z), (point.x, point.z), (point.x, point.y)][main_axis]


def unwrap_for_light(objects, rooms, keep):
    """Give every face its own place in the light map; returns room -> fingerprint of the layout.

    Blender unwraps a little differently on every run, so the layout is kept beside the maps and
    used again. If a room has changed shape, its old maps are set aside.
    """
    os.makedirs(RAW, exist_ok=True)
    fingerprints = {}
    for room in rooms:
        thing = objects["room|" + room]
        mesh = thing.data
        mesh.uv_layers.new(name="lm")
        mesh.uv_layers.active = mesh.uv_layers["lm"]
        corners = corner_points(mesh)
        layout = saved_layout(room, corners)
        if layout is not None:
            mesh.uv_layers["lm"].data.foreach_set("uv", layout)
        else:
            select([thing])
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(
                angle_limit=MARGIN_ANGLE,
                island_margin=0.0015,
                area_weight=0,
                correct_aspect=True,
                scale_to_bounds=False,
            )
            bpy.ops.object.mode_set(mode="OBJECT")
            keep_cloth_whole(mesh)
            layout = np.empty(len(mesh.loops) * 2, np.float32)
            mesh.uv_layers["lm"].data.foreach_get("uv", layout)
            if keep:
                set_old_maps_aside(room)
                np.savez(f"{RAW}/{room}.uv.npz", at=corners, uv=layout)
        fingerprints[room] = hashlib.md5(np.round(layout, 5).tobytes()).hexdigest()
    return fingerprints


def keep_cloth_whole(mesh):
    """Lay every bed cover out as the one flat cloth it is.

    The unwrapping above cuts it along the bend, and as every piece is smoothed on its own the cuts
    show as patches.
    """
    spread = mesh.attributes.get("spread")
    if not spread:
        return
    flat = np.empty(len(mesh.vertices) * 3, np.float32)
    spread.data.foreach_get("vector", flat)
    corners = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", corners)
    flat = flat.reshape(-1, 3)[corners]
    is_cloth = flat[:, 2] > 0.5

    layer = mesh.uv_layers["lm"].data
    layout = np.empty(len(mesh.loops) * 2, np.float32)
    layer.foreach_get("uv", layout)
    layout = layout.reshape(-1, 2)
    points = corner_points(mesh)
    # as many pixels per metre as the rest of the room: measured on the first edge of every face
    first = np.array([face.loop_start for face in mesh.polygons])
    metres = np.linalg.norm(points[first + 1] - points[first], axis=1).sum()
    layout[is_cloth] = flat[is_cloth, :2] * (
        np.linalg.norm(layout[first + 1] - layout[first], axis=1).sum() / metres
    )
    layer.foreach_set("uv", layout.ravel())

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(margin=0.0015, rotate_method="CARDINAL")
    bpy.ops.object.mode_set(mode="OBJECT")


def corner_points(mesh):
    points = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", points)
    corners = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", corners)
    return points.reshape(-1, 3)[corners]


def saved_layout(room, corners):
    path = f"{RAW}/{room}.uv.npz"
    if not os.path.exists(path):
        return None
    saved = np.load(path)
    same = saved["at"].shape == corners.shape and np.allclose(saved["at"], corners, atol=1e-4)
    return saved["uv"] if same else None


def set_old_maps_aside(room):
    maps = [name for name in os.listdir(RAW) if name.startswith(room + "__")]
    if maps:
        aside = f"{RAW}/old-{time.strftime('%Y%m%d-%H%M%S')}"
        os.makedirs(aside, exist_ok=True)
        for name in maps:
            shutil.move(f"{RAW}/{name}", aside)
        print(f"CHANGED {room}: its {len(maps)} maps are set aside in {aside} and calculated again")


# ---------------------------------------------------------------- the light


def bake(objects, rooms, near, gone=None):
    """gone: tells by its name what is not there in the empty flat, which has maps of its own."""
    set_up_baking()
    mark = "empty-" if gone else ""
    loose_lamps = [o.data for o in scene.objects if gone and o.type == "LIGHT" and o.name in LOOSE]
    night_lights = [o for o in scene.objects if o.type == "LIGHT" and o.name.startswith("night")]
    dusk, day = scene.world, daylight_sky()
    portals = [o for o in scene.objects if o.name.startswith("portal")] or sky_portals()

    def switch_to(circuit):
        """circuit: None for the night outside, "day", or the room whose lamps are on."""
        is_day = circuit == "day"
        scene.world = day if is_day else dusk
        for room in LIGHTS:
            switch(room, 1.0 if room == circuit else 0.0)
        for lamp in loose_lamps:
            lamp.energy = 0
        for light in night_lights:
            light.hide_render = circuit is not None
        SKY.default_value = 0 if circuit else 0.38
        for name, thing in objects.items():
            # doors move: no shadow in the maps
            thing.hide_render = name.startswith("door|") or bool(gone and gone(name))
        objects["city|"].hide_render = circuit is not None
        objects["mass|"].hide_render = not is_day
        for portal in portals:
            portal.hide_render = not is_day
        scene.cycles.samples = int(OPTIONS.get("dayspp", 320) if is_day else OPTIONS.get("spp", 64))
        scene.cycles.sample_clamp_indirect = 0 if is_day else 3

    wanted = OPTIONS["rooms"].split(",") if "rooms" in OPTIONS else rooms
    for circuit in [None, "day", *LIGHTS]:
        switch_to(circuit)
        for room in wanted:
            path = f"{RAW}/{room}__{mark}{circuit or 'night'}.npy"
            reaches = circuit in (None, "day", room) or circuit in near[room]
            if reaches and not os.path.exists(path):
                large = ROOM_TYPE[room] in ("living", "stairs", "terrace") and circuit in (None, room, "day")
                bake_one(objects["room|" + room], path, 2048 if large and not gone else 1024)


def bake_one(thing, path, size):
    started = time.time()
    image = bpy.data.images.new("bk", size, size, float_buffer=True, alpha=True)
    for slot in thing.material_slots:
        nodes = slot.material.node_tree.nodes
        node = nodes.get("BAKE") or nodes.new("ShaderNodeTexImage")
        node.name, node.image = "BAKE", image
        nodes.active = node
    select([thing])
    bpy.ops.object.bake(type="DIFFUSE", uv_layer="lm")
    pixels = np.empty(size * size * 4, np.float32)
    image.pixels.foreach_get(pixels)
    np.save(path, pixels.reshape(size, size, 4)[::-1].astype(np.float16))
    bpy.data.images.remove(image)
    room, circuit = os.path.basename(path)[:-4].split("__")
    peak = pixels.reshape(-1, 4)[:, :3].max()
    print(f"BAKE {room} <- {circuit} {time.time() - started:.1f}s max {peak:.2f}", flush=True)


def set_up_baking():
    scene.render.use_persistent_data = False
    cycles = scene.cycles
    cycles.use_adaptive_sampling = False
    cycles.max_bounces = 5
    cycles.diffuse_bounces = 4
    settings = scene.render.bake
    settings.use_pass_direct = settings.use_pass_indirect = True
    settings.use_pass_color = False
    settings.margin = 6
    settings.use_clear = True


def daylight_sky():
    """An even, slightly blue sky; the page adds the sun itself."""
    world = bpy.data.worlds.new("day")
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    background = next(node for node in nodes if node.type == "BACKGROUND")
    direction = nodes.new("ShaderNodeTexCoord")
    split = nodes.new("ShaderNodeSeparateXYZ")
    links.new(direction.outputs["Generated"], split.inputs[0])
    colours = [(0, (0.26, 0.25, 0.22)), (0.001, (0.85, 0.90, 1.0)), (1, (0.55, 0.72, 1.0))]
    sky = K.ramp(nodes, links, split.outputs[2], colours, "LINEAR")
    links.new(sky, background.inputs["Color"])
    return world


def sky_portals():
    """Tell the sampler where the sky comes in, or deep rooms stay grainy."""
    portals = []
    for (x0, y0, x1, y1), bottom, top, (dx, dy) in openings_to_the_sky():
        at = ((x0 + x1) / 2 + dx * 0.09, -((y0 + y1) / 2 + dy * 0.09), (bottom + top) / 2)
        portal = K.light("portal", "AREA", at, 1, size=max(x1 - x0, y1 - y0), size_y=top - bottom)
        portal.rotation_euler = Vector((dx, -dy, 0)).to_track_quat("-Z", "Y").to_euler()
        portal.data.cycles.is_portal = True
        portal.hide_render = True
        portals.append(portal)
    return portals


def openings_to_the_sky():
    """[(rect, bottom, top, plan direction into the flat)]"""
    found = []
    for kind, name, rect in OPENINGS:
        if kind not in ("slider", "window", "vent"):
            continue
        here, there = sides(rect)
        for (room, inwards), (outside, _) in ((here, there), (there, here)):
            if room and not is_open_air(room) and (outside is None or is_open_air(outside)):
                found.append((rect, *opening_heights(kind, name), inwards))
    for rail in RAILS:
        room, (dx, dy) = rail_direction(rail)
        if not has_roof(room):
            continue  # the sky comes in from everywhere
        found.append((rail, 0.1, CEILING, (-dx, -dy)))
    return found
