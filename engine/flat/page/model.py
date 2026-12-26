"""Write the finished model for the page: flat.glb."""

import os

import bmesh
import bpy

from flat.page.lightmaps import select
from flat.project import scene


def cut_leaves_free(objects, rooms):
    """Cupboard doors were unwrapped and lit with their room; now each becomes a mesh of its own."""
    for room in rooms:
        thing = objects["room|" + room]
        attribute = thing.data.attributes.get("part")
        if not attribute:
            continue
        numbers = [item.value for item in attribute.data]
        for number in sorted(set(numbers) - {0}):
            leaf = thing.copy()
            leaf.data = thing.data.copy()
            scene.collection.objects.link(leaf)
            keep_faces(leaf.data, [n == number for n in numbers])
            leaf.name = f"part|{room}|{number - 1}"
            objects[leaf.name] = leaf
        keep_faces(thing.data, [n == 0 for n in numbers])


def keep_faces(mesh, keep):
    work = bmesh.new()
    work.from_mesh(mesh)
    work.faces.ensure_lookup_table()
    unwanted = [work.faces[i] for i, wanted in enumerate(keep) if not wanted]
    bmesh.ops.delete(work, geom=unwanted, context="FACES")
    work.to_mesh(mesh)
    work.free()


def write_glb(objects, path):
    """Plain named materials, which the page dresses itself, and small textures on the models."""
    plain_materials = {}
    for name, thing in objects.items():
        if name.startswith("model"):
            continue
        for slot in thing.material_slots:
            base = slot.material.name.split(".")[0]
            if base not in plain_materials:
                plain_materials[base] = bpy.data.materials.new("m:" + base)
                plain_materials[base].use_nodes = True
            slot.material = plain_materials[base]
    for image in bpy.data.images:
        if image.size[0] > 512:
            image.scale(512, int(512 * image.size[1] / image.size[0]))
    select(list(objects.values()))
    bpy.ops.export_scene.gltf(
        filepath=path,
        use_selection=True,
        export_format="GLB",
        export_image_format="JPEG",
        export_jpeg_quality=80,
        export_yup=True,
        export_apply=False,
        export_animations=False,
        export_tangents=False,
    )
    print("GLB", os.path.getsize(path) // 1024, "KB")
