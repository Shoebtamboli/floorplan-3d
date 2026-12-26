"""Soft and turned shapes: cushions, lathe work, bed covers, curtains.

Everything here takes a wall place: see boxes.py for `at`, `face`, `out` and `along`."""

import math
import random

import bkit as K
import bmesh
from mathutils import Euler, Vector, noise

from flat.boxes import point3d_at, yaw_of
from flat.materials import MATERIALS, SHEER

DICE = random.Random(5)


def place_mesh(name, bm, mat, loc, rot=(0, 0, 0)):
    o = K._obj(name, bm, [MATERIALS[mat] if isinstance(mat, str) else mat])
    o.location = loc
    o.rotation_euler = rot
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def cushion(
    name,
    at,
    face,
    f,
    s,
    z,
    size,
    mat,
    r=0.05,
    crown=0.02,
    tilt=0,
    turn=0,
    ears=0,
    cuts=9,
    wob=0.004,
):
    """A cushion: size (across, deep, high), centre at (f, s, z) in the frame of face; tilt leans it back."""
    hx, hy, hz = [v / 2 for v in size]
    r = min(r, hx * 0.95, hy * 0.95, hz * 0.98)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    sd = DICE.random() * 90
    upright = hy < min(hx, hz)
    for v in bm.verts:
        p = Vector((v.co.x * hx, v.co.y * hy, v.co.z * hz))
        q = Vector([max(-(h - r), min(h - r, c)) for c, h in zip(p, (hx, hy, hz))])
        d = p - q
        w = q + (d.normalized() * r if d.length > 1e-6 else d)
        x, y, zz = w.x / hx, w.y / hy, w.z / hz
        if upright:
            w.y += (1 if w.y > 0 else -1) * crown * (1 - x * x) * (1 - zz * zz)
            w.x *= 1 - ears * (1 - zz * zz)
            w.z *= 1 - ears * (1 - x * x)
        else:
            w.z += (1 if w.z > 0 else -0.3) * crown * (1 - x * x) * (1 - y * y)
        v.co = (
            w
            + Vector(
                (
                    noise.noise(w * 7 + Vector((sd, 0, 0))),
                    noise.noise(w * 7 + Vector((0, sd, 0))),
                    noise.noise(w * 7 + Vector((0, 0, sd))),
                )
            )
            * wob
        )
    return place_mesh(name, bm, mat, point3d_at(at, face, f, s, z), Euler((tilt, 0, yaw_of(face) + turn)))


def lathe(name, x, y, prof, mat, seg=40, scale=(1, 1)):
    bm = bmesh.new()
    rings = [
        [
            bm.verts.new(
                (
                    r * math.cos(2 * math.pi * i / seg) * scale[0],
                    r * math.sin(2 * math.pi * i / seg) * scale[1],
                    z,
                )
            )
            for i in range(seg)
        ]
        for r, z in prof
    ]
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = place_mesh(name, bm, mat, (x, -y, 0))
    m = o.modifiers.new("e", "EDGE_SPLIT")
    m.split_angle = math.radians(38)
    return o


def disc(name, x, y, r, z0, z1, mat, e=0.012, scale=(1, 1), seg=48):
    return lathe(
        name,
        x,
        y,
        [
            (r - e, z0),
            (r, z0 + e * 0.7),
            (r, z1 - e * 0.7),
            (r - e * 0.3, z1 - e * 0.2),
            (r - e, z1),
        ],
        mat,
        seg,
        scale,
    )


def curved_back(name, at, face, rad, th, deg, z0, z1, mat, dip=0, seg=26):
    """A curved back: an upright arc open to the front, its top dipping towards the arms."""
    bm = bmesh.new()
    rows = []
    for i in range(seg + 1):
        t = 2 * i / seg - 1
        a = math.radians(-90 + t * deg / 2)
        top = z1 - dip * abs(t) ** 2.2
        rows.append(
            [
                bm.verts.new((rr * math.cos(a), rr * math.sin(a), zz))
                for rr, zz in (
                    (rad, z0),
                    (rad + th * 0.5, z0),
                    (rad + th, z0 + th * 0.4),
                    (rad + th, top - th * 0.5),
                    (rad + th * 0.75, top - th * 0.1),
                    (rad + th * 0.5, top),
                    (rad + th * 0.25, top - th * 0.1),
                    (rad, top - th * 0.5),
                )
            ]
        )
    for a, b in zip(rows, rows[1:]):
        for j in range(8):
            bm.faces.new((a[j], b[j], b[(j + 1) % 8], a[(j + 1) % 8]))
    bm.faces.new(rows[0])
    bm.faces.new(list(reversed(rows[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return place_mesh(name, bm, mat, point3d_at(at, face, 0, 0, 0), (0, 0, yaw_of(face)))


def cloth(name, at, face, f0, f1, hw, z, drop, mat, lift=0, seed=1, nu=46, nv=34):
    """A bed cover: flat on top, falling over the sides and the foot in soft folds."""
    bm = bmesh.new()
    spread = bm.verts.layers.float_vector.new("spread")  # see keep_cloth_whole in page/lightmaps.py
    R_ = 0.07
    side = hw + drop
    Lf = f1 + drop
    grid = []

    def fall(a, edge):
        o = a - edge
        if o <= 0:
            return a, 0
        if o < R_ * 1.57:
            t = o / R_
            return edge + R_ * math.sin(t), R_ * (1 - math.cos(t))
        return edge + R_, R_ + (o - R_ * 1.57)

    for j in range(nv + 1):
        v = f0 + (Lf - f0) * j / nv
        row = []
        for i in range(nu + 1):
            u = -side + 2 * side * i / nu
            a, du = fall(abs(u), hw)
            b, dv = fall(v, f1)
            d = max(du, dv)
            hang = min(1, d / 0.12)
            p = Vector((u * 2.3, v * 2.3, seed * 7.1))
            wr = noise.noise(p) * 0.016 + noise.noise(p * 2.7) * 0.007
            fold = (math.sin((v if du > dv else u) * 17 + seed + 2 * noise.noise(p)) * 0.016 + 0.012) * hang
            row.append(
                bm.verts.new(
                    (
                        (a + (fold if du >= dv else 0)) * (1 if u > 0 else -1),
                        b + (fold if dv > du else 0),
                        z + lift - d + wr * (1 - hang),
                    )
                )
            )
            row[-1][spread] = (u, v, 1)
        grid.append(row)
    for a, b in zip(grid, grid[1:]):
        for i in range(nu):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    bm.normal_update()
    if bm.faces[:][nu * 2 + nu // 2].normal.z < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    o = place_mesh(name, bm, mat, point3d_at(at, face, 0, 0, 0), (0, 0, yaw_of(face)))
    m = o.modifiers.new("t", "SOLIDIFY")
    m.thickness = 0.014
    m.offset = -1
    return o


def drape(a0, a1, c, mat="flax", z0=0.015, z1=2.66, per=0.115, amp=0.042, ax="x", inn=(0, -1)):
    """A gathered curtain from a0 to a1 along ax, at depth c. inn = plan direction into the room (the side people see)."""
    bm = bmesh.new()
    n = int((a1 - a0) / 0.0125)
    w = a1 - a0

    def P_(i, z):
        t = a0 + w * i / n
        q = c + amp * (
            math.sin(2 * math.pi * w * i / n / per) + 0.25 * math.sin(2 * math.pi * w * i / n / per * 2.3 + z)
        ) * (1 if z < z1 else 0.7)
        return (t, -q, z) if ax == "x" else (q, -t, z)

    rows = [[bm.verts.new(P_(i, z)) for i in range(n + 1)] for z in (z0, (z0 + z1) / 2, z1)]
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    o = K._obj("curtain", bm, [SHEER if mat == "sheer" else MATERIALS[mat]])
    o["inn"] = list(inn)
    for p in o.data.polygons:
        p.use_smooth = True
    if mat != "sheer":
        m = o.modifiers.new("t", "SOLIDIFY")
        m.thickness = 0.004
    return o
