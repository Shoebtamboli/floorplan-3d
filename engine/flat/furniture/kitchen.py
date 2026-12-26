"""Counter and fridge."""

from flat.boxes import DIRECTION, point_at, wall_box
from flat.furniture.openers import OPENERS, mark_part


def counter(room, at, face, a, b, seam=0.52, skip=()):
    """Base units from s=a to s=b with stone top and splash; skip = [(s0,s1)] without a splash above the sill (windows)."""
    wall_box("base", at, face, 0, 0.60, a, b, 0.10, 0.86, "lacq", bevel=0.002)
    wall_box("plinth", at, face, 0, 0.55, a, b, 0, 0.10, "black", bevel=0)
    wall_box("top", at, face, 0, 0.63, a, b, 0.86, 0.90, "slab")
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


def fridge(room, at, face):
    """0.64 wide, doors open on a click."""
    w = 0.32
    for q in ((0, 0.60, -w, -w + 0.02), (0, 0.60, w - 0.02, w), (0, 0.02, -w + 0.02, w - 0.02)):
        wall_box("fridge", at, face, *q, 0.02, 1.80, "steel", bevel=0)
    wall_box("fridge", at, face, 0.02, 0.60, -w + 0.02, w - 0.02, 1.78, 1.80, "steel", bevel=0)
    wall_box("fridge", at, face, 0.02, 0.60, -w + 0.02, w - 0.02, 0.02, 0.06, "steel", bevel=0)
    for q in (
        (0.02, 0.03, -0.30, 0.30, 0.06, 1.78),
        (0.03, 0.59, -0.30, -0.29, 0.06, 1.78),
        (0.03, 0.59, 0.29, 0.30, 0.06, 1.78),
        (0.03, 0.59, -0.29, 0.29, 1.12, 1.16),
    ):
        wall_box("inside", at, face, *q, "ceramic", bevel=0)
    for z in (0.10, 0.42, 0.74, 1.45):
        wall_box("inside", at, face, 0.03, 0.52, -0.29, 0.29, z, z + 0.012, "glass", bevel=0)
    for f, s, z, q, h, m in (
        (0.12, -0.15, 0.112, 0.16, 0.20, "ochre"),
        (0.33, 0.10, 0.112, 0.14, 0.16, "burg"),
        (0.16, -0.17, 0.432, 0.10, 0.24, "linen"),
        (0.31, -0.02, 0.432, 0.09, 0.26, "olive"),
        (0.22, 0.14, 0.432, 0.12, 0.12, "cream"),
        (0.18, -0.12, 0.752, 0.22, 0.10, "terra"),
        (0.32, 0.12, 0.752, 0.12, 0.18, "ochre"),
        (0.18, -0.08, 1.17, 0.22, 0.16, "flax"),
        (0.22, 0.05, 1.462, 0.18, 0.14, "cream"),
    ):
        wall_box("inside", at, face, f, f + q, s, s + q * 0.8, z, z + h, m, bevel=0.015, seg=3)
    d = DIRECTION[face]
    for k, z0, z1, p0, p1 in (
        (room + " fridge", 0.02, 1.135, 0.75, 1.08),
        (room + " freezer", 1.145, 1.80, 1.20, 1.45),
    ):
        mark_part(wall_box("leaf", at, face, 0.602, 0.64, -w, w, z0, z1, "steel", bevel=0.006), k)
        mark_part(wall_box("pull", at, face, 0.64, 0.67, -w + 0.04, -w + 0.06, p0, p1, "black"), k)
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
