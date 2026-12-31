"""Counter, sink, hob, chimney, fridge and the small things of a kitchen.

Things called `detail` take the average light of the room: too small, or too shiny, for a place in the light map.
"""

import math

import bkit as K
import bmesh
import bpy
from mathutils import Vector

from flat.boxes import DIRECTION, point3d_at, point_at, soft_edge, wall_box, yaw_of
from flat.furniture.openers import OPENERS, mark_part
from flat.lighting import add_light, glow
from flat.materials import MATERIALS
from flat.pieces import built_in, piece
from flat.project import CEILING
from flat.shapes import lathe

TOP = 0.90  # the counter


@built_in()
def counter(room, at, face, a, b, seam=0.52, skip=()):
    """Base units from s=a to s=b with stone top and splash; skip = [(s0,s1)] without a splash above the sill (windows).

    Returns what a sink has to be cut into."""
    with piece("Counter"):
        base = wall_box("base", at, face, 0, 0.60, a, b, 0.10, 0.86, "lacq", bevel=0.002)
        wall_box("plinth", at, face, 0, 0.55, a, b, 0, 0.10, "black", bevel=0)
        top = wall_box("top", at, face, 0, 0.63, a, b, 0.86, 0.90, "slab")
        n = max(1, round((b - a) / seam))
        w = (b - a) / n
        for i in range(n):
            if i:
                wall_box(
                    "seam",
                    at,
                    face,
                    0.598,
                    0.602,
                    a + w * i - 0.002,
                    a + w * i + 0.002,
                    0.12,
                    0.85,
                    "black",
                    bevel=0,
                )
            wall_box(
                "pull",
                at,
                face,
                0.60,
                0.62,
                a + w * (i + 0.5) - 0.13,
                a + w * (i + 0.5) + 0.13,
                0.795,
                0.805,
                "brass",
                bevel=0,
            )
    e = [a] + [v for q in sorted(skip) for v in (max(a, q[0]), min(b, q[1]))] + [b]
    for s0, s1 in zip(e[::2], e[1::2]):
        if s1 - s0 > 0.05:
            wall_box("splash", at, face, 0, 0.015, s0, s1, 0.90, 1.50, "slab", bevel=0)
    return base, top


# ---------------------------------------------------------------- shapes seen from the wall


def rounded(along0, along1, out0, out1, z, radius, steps=5):
    """The corner points of a flat rectangle with round corners: [(along, out, z)]"""
    points = []
    for along, out, start in (
        (along1 - radius, out1 - radius, 0),
        (along0 + radius, out1 - radius, 90),
        (along0 + radius, out0 + radius, 180),
        (along1 - radius, out0 + radius, 270),
    ):
        for i in range(steps + 1):
            angle = math.radians(start + 90 * i / steps)
            points.append((along + radius * math.cos(angle), out + radius * math.sin(angle), z))
    return points


def loft(name, at, face, rings, material, first=True, last=True):
    """A skin over rings of points; first and last: close the ends."""
    mesh = bmesh.new()
    rows = [[mesh.verts.new(point) for point in ring] for ring in rings]
    for a, b in zip(rows, rows[1:]):
        for i in range(len(a)):
            mesh.faces.new((a[i], a[(i + 1) % len(a)], b[(i + 1) % len(b)], b[i]))
    if first:
        mesh.faces.new(rows[0])
    if last:
        mesh.faces.new(rows[-1])
    if first and last:
        bmesh.ops.recalc_face_normals(mesh, faces=mesh.faces[:])
    thing = K._obj(name, mesh, [MATERIALS[material] if isinstance(material, str) else material])
    thing.location = point3d_at(at, face, 0, 0)
    thing.rotation_euler = (0, 0, yaw_of(face))
    for polygon in thing.data.polygons:
        polygon.use_smooth = True
    thing.modifiers.new("e", "EDGE_SPLIT").split_angle = math.radians(35)
    return thing


def pipe(name, at, face, points, radius, material, sides=14):
    """A round bar along points (out, along, z) that all lie in one upright plane."""
    path = [Vector((along, out, z)) for out, along, z in points]
    across = next(c for c in ((path[0] - path[1]).cross(p - path[1]) for p in path[2:]) if c.length > 1e-9).normalized() if len(path) > 2 else (path[1] - path[0]).orthogonal().normalized()
    rings = []
    for i, point in enumerate(path):
        way = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        up = way.cross(across)
        rings.append([tuple(point + (across * math.cos(t) + up * math.sin(t)) * radius) for t in (2 * math.pi * k / sides for k in range(sides))])
    return loft(name, at, face, rings, material)


def softened(points, steps=5):
    """The same way with round bends (Catmull-Rom)."""
    path = [Vector(p) for p in points]
    path = [2 * path[0] - path[1], *path, 2 * path[-1] - path[-2]]
    found = []
    for a, b, c, d in zip(path, path[1:], path[2:], path[3:]):
        for i in range(steps):
            t = i / steps
            found.append(((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3) / 2)
    return found + [path[-2]]


def cut_out(things, at, face, out0, out1, along0, along1, z0, z1):
    """Take a box out of finished pieces."""
    cutter = wall_box("cutter", at, face, out0, out1, along0, along1, z0, z1, "steel", bevel=0)
    for thing in things:
        hole = thing.modifiers.new("hole", "BOOLEAN")
        hole.object, hole.operation, hole.solver = cutter, "DIFFERENCE", "EXACT"
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        mesh = bpy.data.meshes.new_from_object(thing.evaluated_get(graph), depsgraph=graph)
        thing.modifiers.clear()
        thing.data = mesh
    bpy.data.objects.remove(cutter)


# ---------------------------------------------------------------- sink


@built_in()
def sink(at, face, middle, cut):
    """A steel bowl in the counter with a drain, and a curved tap. cut: what counter() gave back."""
    a, b = middle - 0.27, middle + 0.27
    cut_out(cut, at, face, 0.14, 0.50, a, b, 0.70, 1.0)
    rim = [
        rounded(a - 0.035, b + 0.035, 0.105, 0.535, TOP, 0.05),
        rounded(a - 0.033, b + 0.033, 0.107, 0.533, TOP + 0.004, 0.05),
        rounded(a + 0.006, b - 0.006, 0.146, 0.494, TOP + 0.003, 0.045),
        rounded(a + 0.012, b - 0.012, 0.152, 0.488, TOP - 0.006, 0.045),
    ]
    loft("detail", at, face, rim, "inox", False, False)
    bowl = [
        rim[-1],
        rounded(a + 0.022, b - 0.022, 0.162, 0.478, TOP - 0.145, 0.045),
        rounded(a + 0.030, b - 0.030, 0.170, 0.470, TOP - 0.163, 0.045),
        rounded(a + 0.050, b - 0.050, 0.190, 0.450, TOP - 0.170, 0.040),
        rounded(middle - 0.05, middle + 0.05, 0.27, 0.37, TOP - 0.173, 0.045),
    ]
    loft("bowl", at, face, bowl, "basin", False, True)
    x, y = point_at(at, face, 0.32, middle)
    lathe("detail", x, y, [(0.020, 0.728), (0.043, 0.728), (0.043, 0.731), (0.034, 0.732), (0.030, 0.7295)], "inox", 28)
    lathe("detail", x, y, [(0.004, 0.7295), (0.026, 0.7298), (0.024, 0.7335), (0.004, 0.7345)], "black", 20)

    x, y = point_at(at, face, 0.07, middle)
    lathe("tap", x, y, [(0.026, TOP), (0.026, TOP + 0.006), (0.019, TOP + 0.012), (0.017, TOP + 0.09), (0.013, TOP + 0.10)], "brass", 24)
    bend = [(0.155 - 0.085 * math.cos(t), middle, 1.19 + 0.085 * math.sin(t)) for t in (math.pi * i / 14 for i in range(15))]
    pipe("tap", at, face, [(0.07, middle, TOP + 0.08), (0.07, middle, 1.10), *bend, (0.24, middle, 1.15)], 0.0105, "brass")
    x, y = point_at(at, face, 0.24, middle)
    lathe("tap", x, y, [(0.009, 1.128), (0.0135, 1.130), (0.0135, 1.155), (0.0105, 1.158)], "brass", 18)
    pipe("tap", at, face, [(0.07, middle, TOP + 0.055), (0.07, middle + 0.035, TOP + 0.055)], 0.011, "brass")
    pipe("tap", at, face, [(0.07, middle + 0.033, TOP + 0.055), (0.085, middle + 0.045, TOP + 0.13)], 0.0045, "brass", 10)


# ---------------------------------------------------------------- hob and chimney


@built_in()
def hob(at, face, middle):
    """A gas hob: black glass, four brass burners under iron grates, a knob for each."""
    glass = [
        rounded(middle - 0.30, middle + 0.30, 0.06, 0.56, TOP, 0.018),
        rounded(middle - 0.30, middle + 0.30, 0.06, 0.56, TOP + 0.007, 0.018),
        rounded(middle - 0.298, middle + 0.298, 0.062, 0.558, TOP + 0.009, 0.017),
    ]
    loft("hob", at, face, glass, "tv")
    z = TOP + 0.009
    for i, (out, along) in enumerate(burners(middle)):
        x, y = point_at(at, face, out, along)
        size = 1.15 if i in (0, 3) else 0.9
        lathe("detail", x, y, [(0.066 * size, z), (0.066 * size, z + 0.002), (0.058 * size, z + 0.004), (0.046 * size, z + 0.0025)], "inox", 32)
        lathe("detail", x, y, [(0.040 * size, z + 0.002), (0.040 * size, z + 0.012), (0.035 * size, z + 0.016), (0.02, z + 0.016)], "brass", 28)
        lathe("detail", x, y, [(0.033 * size, z + 0.015), (0.034 * size, z + 0.019), (0.030 * size, z + 0.022), (0.006, z + 0.023)], "iron", 28)
        for k in range(4):  # the grate
            turn = math.pi / 4 + math.pi / 2 * k
            near, far = [
                point3d_at(at, face, out + r * math.sin(turn), along + r * math.cos(turn), z + 0.029) for r in (0.026, 0.118)
            ]
            K.beam("detail", near, far, 0.008, 0.012, MATERIALS["iron"], bevel=0.002)
            K.tube("detail", far - Vector((0, 0, 0.029)), far, 0.006, MATERIALS["iron"], 10)
        edge = [point3d_at(at, face, out + a * 0.083, along + b * 0.083, z + 0.028) for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
        for p, q in zip(edge, edge[1:] + edge[:1]):
            K.beam("detail", p, q, 0.007, 0.009, MATERIALS["iron"], bevel=0.0015)
        x, y = point_at(at, face, 0.525, middle + (i - 1.5) * 0.075)
        lathe("detail", x, y, [(0.021, z), (0.021, z + 0.003), (0.0165, z + 0.004), (0.015, z + 0.024), (0.012, z + 0.026)], "iron", 24)
        across = middle + (i - 1.5) * 0.075
        wall_box("detail", at, face, 0.526, 0.540, across - 0.0012, across + 0.0012, z + 0.0255, z + 0.027, "ceramic", bevel=0)


def burners(middle):
    """[(out, along)]: two at the back, two in front."""
    return [(out, middle + along) for out in (0.18, 0.385) for along in (-0.155, 0.155)]


POT_STANDS = TOP + 0.044  # on the grate


def clay_pot(at, face, out, along):
    x, y = point_at(at, face, out, along)
    z = POT_STANDS
    lathe("detail", x, y, [(0.07, z), (0.095, z + 0.012), (0.11, z + 0.05), (0.108, z + 0.095), (0.10, z + 0.105), (0.106, z + 0.112)], "clayp")
    lathe("detail", x, y, [(0.104, z + 0.112), (0.107, z + 0.118), (0.08, z + 0.135), (0.03, z + 0.147), (0.012, z + 0.148)], "clayp")
    lathe("detail", x, y, [(0.010, z + 0.147), (0.019, z + 0.160), (0.017, z + 0.170), (0.006, z + 0.173)], "clayp", 20)


def pressure_cooker(at, face, out, along):
    x, y = point_at(at, face, out, along)
    z = POT_STANDS
    body = [(0.085, z), (0.100, z + 0.010), (0.102, z + 0.115), (0.107, z + 0.120), (0.107, z + 0.127), (0.101, z + 0.130)]
    lathe("detail", x, y, body, "inox", 36)
    lathe("detail", x, y, [(0.099, z + 0.130), (0.092, z + 0.142), (0.060, z + 0.153), (0.018, z + 0.157)], "inox", 36)
    lathe("detail", x, y, [(0.007, z + 0.156), (0.007, z + 0.170), (0.013, z + 0.171), (0.013, z + 0.190), (0.008, z + 0.194)], "iron", 18)
    for z0, z1 in ((0.098, 0.116), (0.122, 0.142)):  # the handles of pot and lid, one over the other
        wall_box("detail", at, face, out + 0.095, out + 0.245, along - 0.013, along + 0.013, z + z0, z + z1, "iron", bevel=0.006, seg=3)


@built_in()
@piece("Chimney")
def chimney(room, at, face, middle):
    """A steel hood with filters, buttons and two small lamps; its pipe goes up to the ceiling."""
    a, b, low = middle - 0.30, middle + 0.30, 1.60
    skirt = [rounded(a, b, 0, 0.48, z, 0.004, 1) for z in (low, low + 0.055)]
    slope = [rounded(middle - 0.13 - 0.17 * t, middle + 0.13 + 0.17 * t, 0, 0.25 + 0.23 * t, low + 0.055 + 0.21 * (1 - t) , 0.004, 1) for t in (1, 0.42, 0.12, 0)]
    # a little hollow, as if pressed from one sheet
    slope[1] = rounded(middle - 0.185, middle + 0.185, 0, 0.325, low + 0.145, 0.004, 1)
    slope[2] = rounded(middle - 0.142, middle + 0.142, 0, 0.268, low + 0.215, 0.004, 1)
    loft("hood", at, face, [*skirt, *slope[1:], rounded(middle - 0.13, middle + 0.13, 0, 0.25, CEILING, 0.004, 1)], "inox", False, False)
    wall_box("detail", at, face, 0.0, 0.478, a + 0.002, b - 0.002, low + 0.012, low + 0.016, "iron", bevel=0)
    for side in (-1, 1):  # two filters of folded steel
        near, far = sorted((middle + side * 0.012, middle + side * 0.255))
        for i in range(7):
            step = (far - near) / 7
            wall_box("detail", at, face, 0.05, 0.36, near + step * (i + 0.12), near + step * (i + 0.80), low + 0.004, low + 0.012, "inox", bevel=0)
        x, y = point_at(at, face, 0.42, middle + side * 0.20)
        lathe("detail", x, y, [(0.032, low + 0.012), (0.032, low + 0.004), (0.026, low + 0.003), (0.024, low + 0.006)], "inox", 24)
        lathe("lamp", x, y, [(0.024, low + 0.011), (0.024, low + 0.006), (0.004, low + 0.005)], glow(room, "disc"), 20)
        add_light(room, "POINT", (x, y, low - 0.03), 2.2, size=0.03)
    wall_box("detail", at, face, 0.476, 0.4815, middle - 0.11, middle + 0.11, low + 0.013, low + 0.043, "tv", bevel=0.001)
    for i in range(5):
        along = middle + (i - 2) * 0.036
        wall_box("detail", at, face, 0.4815, 0.4825, along - 0.0045, along + 0.0045, low + 0.0235, low + 0.0325, "ceramic", bevel=0)


# ---------------------------------------------------------------- fridge


@piece("Fridge")
def fridge(room, at, face):
    """0.64 wide, doors open on a click."""
    w = 0.32
    for q in ((0.02, 0.585, -w + 0.004, -w + 0.02), (0.02, 0.585, w - 0.02, w - 0.004), (0, 0.02, -w + 0.004, w - 0.004)):
        wall_box("fridge", at, face, *q, 0.03, 1.795, "shade", bevel=0)
    wall_box("fridge", at, face, 0.02, 0.585, -w + 0.02, w - 0.02, 1.78, 1.795, "shade", bevel=0)
    wall_box("fridge", at, face, 0.02, 0.585, -w + 0.02, w - 0.02, 0.03, 0.06, "shade", bevel=0)
    wall_box("fridge", at, face, 0.05, 0.57, -w + 0.02, w - 0.02, 0.012, 0.03, "black", bevel=0)
    for along in (-w + 0.05, w - 0.05):
        x, y = point_at(at, face, 0.54, along)
        lathe("fridge", x, y, [(0.016, 0), (0.018, 0.004), (0.010, 0.008), (0.010, 0.03)], "black", 14)
    for q in (
        (0.02, 0.03, -0.30, 0.30, 0.06, 1.78),
        (0.03, 0.585, -0.30, -0.29, 0.06, 1.78),
        (0.03, 0.585, 0.29, 0.30, 0.06, 1.78),
        (0.03, 0.585, -0.29, 0.29, 1.12, 1.16),
    ):
        wall_box("inside", at, face, *q, "ceramic", bevel=0)
    for z0, z1 in ((0.06, 0.065), (1.775, 1.78)):
        wall_box("inside", at, face, 0.03, 0.585, -0.29, 0.29, z0, z1, "ceramic", bevel=0)
    for z in (0.34, 0.62, 0.88, 1.45):
        wall_box("inside", at, face, 0.03, 0.50, -0.288, 0.288, z, z + 0.006, "glass", bevel=0)
        wall_box("inside", at, face, 0.50, 0.512, -0.288, 0.288, z - 0.006, z + 0.012, "ceramic", bevel=0.002)
    fill_fridge(at, face)
    d = DIRECTION[face]
    for k, z0, z1, p0, p1 in (
        (room + " fridge", 0.045, 1.132, 0.66, 1.05),
        (room + " freezer", 1.142, 1.80, 1.22, 1.50),
    ):

        def part(name, *place, **options):
            return mark_part(wall_box(name, at, face, *place, **options), k)

        part("leaf", 0.560, 0.588, -0.28, 0.28, z0 + 0.03, z1 - 0.03, "ceramic", bevel=0.004)
        part("leaf", 0.587, 0.601, -w + 0.012, w - 0.012, z0 + 0.010, z1 - 0.010, "black", bevel=0)  # the seal
        part("leaf", 0.600, 0.650, -w, w, z0, z1, "inox", bevel=0.013, seg=4)
        along = -w + 0.052
        mark_part(pipe("pull", at, face, [(0.690, along, p0), (0.690, along, p1)], 0.0085, "inox"), k)
        for z in (p0 + 0.03, p1 - 0.03):
            mark_part(pipe("pull", at, face, [(0.648, along, z), (0.688, along, z)], 0.006, "inox", 10), k)
        if z1 > 1.5:
            part("leaf", 0.650, 0.6515, -0.055, 0.055, 1.655, 1.687, "tv", bevel=0)  # temperature
            for i in range(3):
                part("leaf", 0.6515, 0.652, -0.030 + 0.026 * i, -0.022 + 0.026 * i, 1.667, 1.675, "ceramic", bevel=0)
        else:
            part("leaf", 0.650, 0.6512, 0.03, 0.15, 0.86, 1.02, "chalk", bevel=0)  # a note and its magnet
            for i in range(4):
                part("leaf", 0.6512, 0.6515, 0.045, 0.125 - 0.015 * (i % 2), 0.965 - 0.022 * i, 0.968 - 0.022 * i, "char", bevel=0)
            part("leaf", 0.650, 0.657, 0.080, 0.100, 1.004, 1.024, "terra", bevel=0.003)
        OPENERS.append(
            dict(
                id=k,
                room=room,
                kind="hinge",
                hinge=list(point_at(at, face, 0.621, w)),
                out=list(d),
                along=[d[1], -d[0]],
                w=0.64,
            )
        )


def fill_fridge(at, face):
    """Milk, bottles, boxes, eggs and vegetables: [(out, along)] from the wall, on shelves at 0.065, 0.346, 0.626, 0.886."""

    def turned(out, along, z, profile, material):
        lathe("inside", *point_at(at, face, out, along), [(r, z + up) for r, up in profile], material, 24)

    def bottle(out, along, z, high, wide, material, cap):
        neck = high * 0.72
        turned(out, along, z, [(wide * 0.9, 0), (wide, 0.006), (wide, high * 0.5), (wide * 0.42, neck), (wide * 0.38, high)], material)
        turned(out, along, z, [(wide * 0.46, high - 0.004), (wide * 0.46, high + 0.016), (wide * 0.4, high + 0.018)], cap)

    def box(out, along, z, deep, wide, high, material, lid):
        place = (out - deep / 2, out + deep / 2, along - wide / 2, along + wide / 2)
        wall_box("inside", at, face, *place, z, z + high, material, bevel=0.012, seg=3)
        place = (place[0] - 0.004, place[1] + 0.004, place[2] - 0.004, place[3] + 0.004)
        wall_box("inside", at, face, *place, z + high - 0.004, z + high + 0.012, lid, bevel=0.004)

    # vegetables in the drawer
    wall_box("inside", at, face, 0.505, 0.515, -0.28, 0.28, 0.07, 0.26, "frost", bevel=0.003)
    ball = [(0.001, 0), (0.03, 0.006), (0.055, 0.03), (0.062, 0.06), (0.052, 0.092), (0.028, 0.112), (0.001, 0.118)]
    for out, along, material in ((0.30, -0.16, "sage"), (0.34, 0.02, "apple"), (0.26, 0.16, "orange")):
        turned(out, along, 0.066, ball, material)
    # a steel pot, boxes with leftovers
    turned(0.26, -0.13, 0.346, [(0.085, 0), (0.095, 0.01), (0.095, 0.10), (0.100, 0.104), (0.097, 0.112), (0.02, 0.128)], "inox")
    box(0.28, 0.12, 0.346, 0.20, 0.24, 0.07, "ceramic", "sage")
    box(0.28, 0.12, 0.430, 0.17, 0.20, 0.06, "ceramic", "terra")
    # eggs, a bowl of oranges
    wall_box("inside", at, face, 0.20, 0.36, -0.26, -0.02, 0.626, 0.655, "chalk", bevel=0.004)
    for i in range(8):
        turned(0.245 + 0.07 * (i % 2), -0.23 + 0.06 * (i // 2), 0.640, [(0.001, 0), (0.017, 0.010), (0.021, 0.024), (0.014, 0.044), (0.001, 0.052)], "shell")
    box(0.27, 0.13, 0.626, 0.18, 0.20, 0.09, "shell", "ochre")
    # tall things on the top shelf
    wall_box("inside", at, face, 0.20, 0.275, -0.25, -0.175, 0.886, 1.065, "ceramic", bevel=0.003)
    wall_box("inside", at, face, 0.199, 0.276, -0.251, -0.174, 0.93, 0.98, "blue", bevel=0)
    bottle(0.26, -0.09, 0.886, 0.20, 0.032, "apple", "ceramic")
    bottle(0.30, 0.00, 0.886, 0.18, 0.028, "orange", "iron")
    bottle(0.24, 0.10, 0.886, 0.21, 0.036, "sage", "brass")
    turned(0.32, 0.20, 0.886, [(0.036, 0), (0.038, 0.004), (0.038, 0.08), (0.034, 0.09)], "terra")
    turned(0.32, 0.20, 0.886, [(0.037, 0.088), (0.037, 0.106), (0.033, 0.108)], "brass")
    # the freezer
    box(0.26, -0.12, 1.161, 0.22, 0.26, 0.10, "blue", "ceramic")
    box(0.26, 0.14, 1.161, 0.20, 0.18, 0.14, "ceramic", "terra")
    box(0.26, 0.02, 1.456, 0.22, 0.32, 0.07, "ceramic", "shade")


# ---------------------------------------------------------------- small things on the counter


def kettle(at, face, along):
    x, y = point_at(at, face, 0.22, along)
    z = TOP
    lathe("detail", x, y, [(0.078, z), (0.080, z + 0.012), (0.072, z + 0.018)], "iron", 32)
    lathe("detail", x, y, [(0.072, z + 0.018), (0.076, z + 0.030), (0.070, z + 0.120), (0.058, z + 0.190), (0.055, z + 0.196)], "inox", 36)
    lathe("detail", x, y, [(0.054, z + 0.196), (0.050, z + 0.204), (0.012, z + 0.208), (0.010, z + 0.222), (0.003, z + 0.224)], "iron", 28)
    grip = [(0.22, along - 0.056, z + 0.185), (0.22, along - 0.095, z + 0.188), (0.22, along - 0.112, z + 0.170), (0.22, along - 0.112, z + 0.09), (0.22, along - 0.100, z + 0.065), (0.22, along - 0.070, z + 0.055)]
    pipe("detail", at, face, softened(grip), 0.0095, "iron", 12)
    pipe("detail", at, face, [(0.22, along + 0.055, z + 0.158), (0.22, along + 0.082, z + 0.178), (0.22, along + 0.094, z + 0.186)], 0.012, "inox", 12)


def jars(at, face, along):
    """Three spice jars with wooden lids."""
    for i, (high, material) in enumerate(((0.15, "ochre"), (0.12, "terra"), (0.10, "chalk"))):
        x, y = point_at(at, face, 0.10, along + (i - 1) * 0.095)
        z = TOP
        lathe("detail", x, y, [(0.034, z), (0.036, z + 0.004), (0.036, z + high * 0.72), (0.033, z + high * 0.74)], material, 28)
        lathe("detail", x, y, [(0.0375, z + high * 0.72), (0.0375, z + high - 0.02), (0.034, z + high - 0.012), (0.02, z + high - 0.010)], "chalk", 28)
        lathe("detail", x, y, [(0.034, z + high - 0.014), (0.036, z + high - 0.010), (0.036, z + high + 0.008), (0.032, z + high + 0.012)], "oakl", 28)


def cutting_board(at, face, along):
    """Leaning on the wall."""
    outline = rounded(along - 0.11, along + 0.11, 0, 0.34, 0, 0.03)
    lean = lambda up, thick: (0.075 - up * 0.17 + thick, TOP + 0.001 + up * 0.985)
    rings = [[(a, *lean(up, thick)) for a, up, _ in outline] for thick in (0, 0.018)]
    loft("board", at, face, rings, "walnut")


def soap(at, face, along):
    x, y = point_at(at, face, 0.075, along)
    z = TOP
    lathe("detail", x, y, [(0.028, z), (0.031, z + 0.005), (0.031, z + 0.105), (0.022, z + 0.122), (0.012, z + 0.126)], "sage", 28)
    lathe("detail", x, y, [(0.012, z + 0.126), (0.012, z + 0.138), (0.005, z + 0.139), (0.005, z + 0.160)], "iron", 16)
    pipe("detail", at, face, [(0.070, along, z + 0.161), (0.115, along, z + 0.157)], 0.005, "iron", 10)


def dish_cloth(at, face, along):
    """Over a handle of the counter."""
    wall_box("towel", at, face, 0.606, 0.632, along - 0.085, along + 0.085, 0.52, 0.812, "linen", **soft_edge(0.010))
    for z in (0.555, 0.575):
        wall_box("towel", at, face, 0.6055, 0.6328, along - 0.0855, along + 0.0855, z, z + 0.008, "terra", bevel=0)


@built_in()
def socket(at, face, along):
    """A double socket on the splash."""
    wall_box("socket", at, face, 0.015, 0.024, along - 0.075, along + 0.075, 1.10, 1.185, "white", bevel=0.003)
    for side in (-0.036, 0.036):
        wall_box("socket", at, face, 0.024, 0.0265, along + side - 0.030, along + side + 0.030, 1.112, 1.173, "white", bevel=0.002)
        for da, z in ((-0.009, 1.132), (0.009, 1.132), (0, 1.152)):
            wall_box("detail", at, face, 0.0262, 0.0268, along + side + da - 0.003, along + side + da + 0.003, z, z + 0.006, "black", bevel=0)
