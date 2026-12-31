"""Sort everything Blender built into one mesh per room and kind, and note what blocks your way.

Group names are `kind|room`: room (light is baked onto it), in (inside cupboards), fx (glass and
sheer cloth), model (plants, chairs), door, mirror, switch, city, mass (blocks light, never seen).
"""

import bmesh
import bpy
from mathutils import Vector

from flat.boxes import plan_box
from flat.furniture.openers import OPENERS
from flat.materials import MATERIALS, plain
from flat.pieces import LOOSE
from flat.placing import contains
from flat.project import (
    CENTER_X,
    CENTER_Y,
    ENTRANCES,
    MAX_X,
    MAX_Y,
    MIN_X,
    MIN_Y,
    OPENINGS,
    PLAN,
    RAILS,
    ROOM_BOTTOM,
    ROOM_TOP,
    ROOM_TYPE,
    ROOMS,
    nearest_room,
    scene,
    sides,
    to_local,
)
from flat.shell import CELLS, xs, ys, zs
from flat.stairs import STAIRS

GLASSY = {"glass", "rail", "sheer", "frost"}
SEE_PAST = (  # not in the way of your eyes
    "walls",
    "city",
    "ground",
    "glass",
    "rail",
    "curtain",
    "cord",
    "frame",
    "lamp",
    "art",
    "wallpanel",
    "strip",
    "mirror",
    "stair",
)
WALK_PAST = (  # not in the way of your feet, or given a footprint of its own
    "rug",
    "plate",
    "floor",
    "ceil",
    "walls",
    "city",
    "ground",
    "book",
    "lamp",
    "pend",
    "cord",
    "disc",
    "trim",
    "strip",
    "art",
    "pillow",
    "mirror_light",
    "door ",
    "leaf",
    "pull",
    "inside",
    "wardrobe",
    "fridge",
    "plinth",
    "cushion",
    "duvet",
    "throw",
    "stem",
    "vase",
    "bowl",
    "towel",
    "jaali",
    "tap",
    "runner",
    "mattress",
    "fruit",
    "pot",
    "board",
    "wallpanel",
    "stair",
    "detail",
)
MAX_MODEL_FACES = 6000


class Parts:
    def __init__(self):
        self.groups = {}  # name -> meshes
        self.colliders = solid_walls()  # plan rects you cannot walk through
        self.wall_count = len(self.colliders)
        self.loose = []  # those of the colliders that go with the furniture
        self.colliders += [list(rail) for rail in RAILS]
        # the front door is the edge of the world
        self.colliders += [list(rect) for _, name, rect in OPENINGS if name in ENTRANCES]
        if STAIRS:
            self.colliders.append(list(STAIRS.well))
        self.tall = []  # rects that block the view at eye height
        self.beside_walls = []  # rects at switch height
        self.cupboards = {}  # one footprint per cupboard: you cannot step inside

    def add(self, group, mesh):
        self.groups.setdefault(group, []).append(mesh)


def solid_walls():
    """Wall cells at chest height, joined along y."""
    level = next(k for k in range(len(zs) - 1) if zs[k] <= 1.0 < zs[k + 1])
    rects = []
    for i in range(len(xs) - 1):
        start = None
        for j in range(len(ys)):
            solid = j < len(ys) - 1 and CELLS[i, j, level] == "#"
            if solid and start is None:
                start = j
            if not solid and start is not None:
                rects.append([xs[i], ys[start], xs[i + 1], ys[j]])
                start = None
    return rects


def collect():
    # thin cloth: one side is enough for the page
    for thing in scene.objects:
        if "t" in thing.modifiers:
            thing.modifiers.remove(thing.modifiers["t"])

    depsgraph = bpy.context.evaluated_depsgraph_get()
    things = [
        (instance.object.original, instance.matrix_world.copy(), instance.is_instance)
        for instance in depsgraph.object_instances
        if instance.object.type == "MESH"
    ]
    parts = Parts()
    for thing, matrix, is_model in things:
        sort_one(parts, thing, matrix, is_model, depsgraph)
    cupboards = [[round(v, 3) for v in rect] for rect in parts.cupboards.values()]
    parts.colliders += cupboards
    parts.loose += cupboards
    return parts


def sort_one(parts, thing, matrix, is_model, depsgraph):
    kind = thing.name.split(".")[0]
    low, high = bounds(thing, matrix)
    rect = (low[0], -high[1], high[0], -low[1])
    room = nearest_room((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2)[1]
    width, depth = high[0] - low[0], high[1] - low[1]

    if low[2] < 1.32 and high[2] > 1.12 and width < 8 and kind not in ("walls", "city", "ground"):
        parts.beside_walls.append(rect)
    if low[2] < 1.45 and high[2] > 1.55 and max(width, depth) < 8 and not kind.startswith(SEE_PAST):
        parts.tall.append(rect)
    in_the_way = high[2] > 0.15 and low[2] < 1.3 and not kind.startswith(WALK_PAST)

    if is_model:
        parts.add("model|" + room, simplified(mesh_copy(thing, matrix, kind, depsgraph)))
        if in_the_way:
            slack = 0.28 if width > 1.1 else 0.05  # a turned lounge chair fills far less than its box
            parts.colliders.append([rect[0] + slack, rect[1] + slack, rect[2] - slack, rect[3] - slack])
            parts.loose.append(parts.colliders[-1])
        return
    is_loose = thing.name in LOOSE
    if in_the_way:
        parts.colliders.append(list(rect))
        if is_loose:
            parts.loose.append(parts.colliders[-1])
    if kind in ("wardrobe", "fridge", "leaf"):
        is_fridge = kind == "fridge" or (kind == "leaf" and ROOM_TYPE[room] == "kitchen")
        grow(parts.cupboards.setdefault((room, is_fridge), [9e9, 9e9, -9e9, -9e9]), rect)

    mesh = mesh_copy(thing, matrix, kind, depsgraph)
    if is_loose:
        attribute = mesh.data.attributes.new("loose", "INT", "FACE")
        attribute.data.foreach_set("value", [1] * len(mesh.data.polygons))
    slot = thing.material_slots[0].material if thing.material_slots else None
    glassy = bool(slot) and slot.name.split(".")[0] in GLASSY
    if kind.startswith("door "):
        parts.add("door|" + kind[5:], mesh)
    elif kind in ("inside", "detail"):
        parts.add(("fx|" if glassy else "in|") + room, mesh)
    elif kind in ("city", "ground"):
        parts.add("city|", mesh)
    elif kind == "walls":
        for owner, piece in walls_by_room(mesh):
            parts.add("room|" + owner if owner else "ext|", piece)
    elif kind == "mirror":
        mesh["room"] = room
        parts.add("mirror|" + room, mesh)
    else:
        if kind.startswith(("floor ", "ceil ")):
            room = kind.split(" ", 1)[1]
            keep_visible_side(mesh, 1 if kind.startswith("floor") else -1)
        if kind == "curtain":
            face_the_room(mesh, thing["inn"])
        if kind == "trim":
            mesh.data.materials.clear()
            mesh.data.materials.append(ceiling_trim())
        if "part" in thing:
            number = 1 + next(i for i, o in enumerate(OPENERS) if o["id"] == thing["part"])
            attribute = mesh.data.attributes.new("part", "INT", "FACE")
            attribute.data.foreach_set("value", [number] * len(mesh.data.polygons))
        parts.add(("fx|" if glassy else "room|") + room, mesh)


# ---------------------------------------------------------------- meshes


def bounds(thing, matrix):
    corners = [matrix @ Vector(corner) for corner in thing.bound_box]
    return (
        [min(c[i] for c in corners) for i in range(3)],
        [max(c[i] for c in corners) for i in range(3)],
    )


def grow(rect, other):
    rect[0], rect[1] = min(rect[0], other[0]), min(rect[1], other[1])
    rect[2], rect[3] = max(rect[2], other[2]), max(rect[3], other[3])


def mesh_copy(thing, matrix, name, depsgraph):
    """The finished shape as an object of its own, in world coordinates."""
    mesh = bpy.data.meshes.new_from_object(
        thing.evaluated_get(depsgraph), preserve_all_data_layers=True, depsgraph=depsgraph
    )
    mesh.transform(matrix)
    if matrix.determinant() < 0:
        mesh.flip_normals()
    copy = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(copy)
    return copy


def simplified(thing):
    faces = len(thing.data.polygons)
    if faces > MAX_MODEL_FACES:
        thing.modifiers.new("d", "DECIMATE").ratio = MAX_MODEL_FACES / faces
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        mesh = bpy.data.meshes.new_from_object(thing.evaluated_get(depsgraph))
        thing.modifiers.clear()
        thing.data = mesh
    return thing


def face_the_room(cloth, into_room):
    """One-sided cloth seen from behind would vanish."""
    dx, dy = into_room
    towards = sum((f.normal.x * dx - f.normal.y * dy) * f.area for f in cloth.data.polygons)
    if towards < 0:
        cloth.data.flip_normals()


def keep_visible_side(slab, up):
    """Of a floor only the top is seen, of a ceiling only the underside."""
    mesh = bmesh.new()
    mesh.from_mesh(slab.data)
    hidden = [face for face in mesh.faces if face.normal.z * up < 0.5]
    bmesh.ops.delete(mesh, geom=hidden, context="FACES")
    mesh.to_mesh(slab.data)
    mesh.free()


def ceiling_trim():
    if "ceiltrim" not in MATERIALS:
        MATERIALS["ceiltrim"] = plain("ceiltrim", (0.82, 0.81, 0.79), 0.3)
    return MATERIALS["ceiltrim"]


def walls_by_room(walls):
    """Hand every wall face to the room it looks into: [(room or None, mesh)]"""
    mesh = walls.data
    owners = []
    for face in mesh.polygons:
        point = face.center + face.normal * 0.02
        x, y = point.x, -point.y
        room = next(
            (
                name
                for name, rects in ROOMS.items()
                for rect in rects
                if contains(rect, (x, y, x, y)) and ROOM_BOTTOM[name] - 0.01 < point.z < ROOM_TOP[name] + 0.01
            ),
            None,
        )
        if room is None and mesh.materials[face.material_index].name.startswith("upvc"):
            room = nearest_room(x, y)[1]
        owners.append(room)

    pieces = []
    for room in dict.fromkeys(owners):
        part = bmesh.new()
        part.from_mesh(mesh)
        part.faces.ensure_lookup_table()
        others = [part.faces[i] for i, owner in enumerate(owners) if owner != room]
        bmesh.ops.delete(part, geom=others, context="FACES")
        piece = bpy.data.objects.new("walls of a room", bpy.data.meshes.new("walls of a room"))
        part.to_mesh(piece.data)
        part.free()
        for material in mesh.materials:
            piece.data.materials.append(material)
        scene.collection.objects.link(piece)
        pieces.append((room, piece))
    bpy.data.objects.remove(walls)
    return pieces


# ---------------------------------------------------------------- the rest of the building


def add_surroundings(parts):
    """Seen only by the light: the floors above, and a block against every side without windows."""
    if "mass" in PLAN:
        blocks = [to_local(block[:4]) + tuple(block[4:]) for block in PLAN["mass"]]
    else:
        blocks = blocks_around(open_sides())
    for block in blocks:
        parts.add("mass|", plan_box("mass", *block, "ext", bevel=0))


def open_sides():
    sides_ = {
        direction
        for kind, _, rect in OPENINGS
        if kind in ("slider", "window", "vent")
        for room, direction in sides(rect)
        if room is None
    }
    for x0, y0, x1, y1 in RAILS:
        if x1 - x0 > y1 - y0:
            sides_.add((0, 1) if (y0 + y1) / 2 > CENTER_Y else (0, -1))
        else:
            sides_.add((1, 0) if (x0 + x1) / 2 > CENTER_X else (-1, 0))
    return sides_


def blocks_around(open_sides_):
    x0, y0, x1, y1 = MIN_X, MIN_Y, MAX_X, MAX_Y
    above = (
        x0 - 6,
        y0 - (0.15 if (0, -1) in open_sides_ else 6),
        x1 + (0.15 if (1, 0) in open_sides_ else 6),
        y1 + (0.15 if (0, 1) in open_sides_ else 6),
        3.2,
        6,
    )
    beside = {
        (0, -1): (x0 - 6, y0 - 9, x1 + 6, y0 - 0.17, -3, 6),
        (0, 1): (x0 - 6, y1 + 0.17, x1 + 6, y1 + 9, -3, 6),
        (-1, 0): (x0 - 9, y0 - 6, x0 - 0.17, y1 + 6, -3, 6),
        (1, 0): (x1 + 0.17, y0 - 6, x1 + 9, y1 + 6, -3, 6),
    }
    return [above] + [block for side, block in beside.items() if side not in open_sides_]
