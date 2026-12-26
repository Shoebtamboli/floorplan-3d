"""A 3 BHK with every position chosen by hand, room by room.

build.py runs this file instead of the furnishing rules. Everything in engine/flat/api.py can be used.
Positions are plan metres from the inner corner of the living room (see `origin` in plan.json).
"""

K.STAGE[0] = "furniture"
# ================================================ lobby: a walnut and cane shoe cabinet under a carved jaali
SH_ = (-0.91, 0)
wall_box("shoe", SH_, "S", 0, 0.34, -0.76, 0.76, 0.08, 0.90, "walnut", bevel=0.004)
wall_box("shoe", SH_, "S", 0, 0.35, -0.76, 0.76, 0.90, 0.925, "trav", bevel=0.004)
wall_box("plinth", SH_, "S", 0, 0.28, -0.72, 0.72, 0, 0.08, "black", bevel=0)
for i in range(4):
    a = -0.76 + 0.38 * i
    wall_box("shoe", SH_, "S", 0.34, 0.345, a + 0.03, a + 0.35, 0.13, 0.85, "cane", bevel=0)
jz, jw, jh = 1.16, 1.12, 0.92
wall_box("jaali", SH_, "S", 0.0, 0.012, -jw / 2, jw / 2, jz, jz + jh, "clay", bevel=0)
for i in range(6):  # a basket weave
    for j in range(5):
        s0, s1, z0, z1 = (
            -jw / 2 + jw * i / 6,
            -jw / 2 + jw * (i + 1) / 6,
            jz + jh * j / 5,
            jz + jh * (j + 1) / 5,
        )
        for k in range(4):
            if (i + j) % 2 == 0:
                q = s0 + (s1 - s0) * k / 3
                wall_box("jaali", SH_, "S", 0.012, 0.04, q - 0.007, q + 0.007, z0, z1, "walnut", bevel=0)
            else:
                q = z0 + (z1 - z0) * k / 3
                wall_box("jaali", SH_, "S", 0.012, 0.04, s0, s1, q - 0.007, q + 0.007, "walnut", bevel=0)
for a in (
    (-jw / 2 - 0.02, -jw / 2, jz - 0.02, jz + jh + 0.02),
    (jw / 2, jw / 2 + 0.02, jz - 0.02, jz + jh + 0.02),
    (-jw / 2, jw / 2, jz - 0.02, jz),
    (-jw / 2, jw / 2, jz + jh, jz + jh + 0.02),
):
    wall_box("jaali", SH_, "S", 0, 0.045, *a, "walnut", bevel=0)
vase(-0.42, 0.18, 0.925, 0.30, "clayp", 1)
stems(-0.42, 0.18, 1.18, 7, 0.34)
lathe(
    "bowl",
    -1.28,
    0.17,
    [(0.05, 0.925), (0.12, 0.95), (0.145, 0.985), (0.14, 0.985), (0.11, 0.955), (0.03, 0.94)],
    "brass",
)
globe("Lobby", -0.91, 0.86, 2.22, 0.10, 10)
# ================================================ living
LV = "Living"
plan_box("rug", 0.35, 2.72, 2.72, 5.12, 0.004, 0.020, "rugc")
sofa(
    (0.04, 3.92),
    "E",
    2.30,
    0.94,
    "cream",
    [(-0.80, 0.46, "olive", 0.10), (-0.46, 0.40, "flax", -0.12), (0.82, 0.46, "terra", -0.10)],
)
disc("coffee", 1.78, 3.70, 0.40, 0.29, 0.335, "trav", 0.014)
lathe("coffee", 1.78, 3.70, [(0.17, 0.0), (0.17, 0.29)], "trav")
disc("coffee", 1.66, 4.44, 0.27, 0.40, 0.425, "walnut", 0.010)
lathe("coffee", 1.66, 4.44, [(0.13, 0.0), (0.045, 0.10), (0.045, 0.40)], "walnut")
books(1.70, 3.60, 0.335, ("terra", "linen", "olive"))
vase(1.95, 3.80, 0.335, 0.15, "chalk", 2)
lathe(
    "bowl",
    1.66,
    4.42,
    [(0.04, 0.425), (0.09, 0.44), (0.11, 0.475), (0.105, 0.475), (0.08, 0.448), (0.02, 0.435)],
    "clayp",
)
lounge_chair(1.50, 2.33, 8, "mush")
lounge_chair(0.62, 5.36, 148, "mush")
plan_box("wallpanel", 3.325, 2.76, 3.35, 5.66, 0, CEILING - 0.20, "flute", bevel=0)
plan_box("wallpanel", 3.312, 3.20, 3.352, 5.20, 0.485, 1.98, "slab", bevel=0.002)
television((3.315, 4.20), "W", 2.60, 1.42)
for y0, k in ((3.175, -1), (5.215, 1)):
    plan_box("strip", 3.318, y0 - 0.006, 3.328, y0 + 0.006, 0.49, 1.98, glow(LV, "halo"), bevel=0)
    add_light(LV, "POINT", (3.24, y0 + 0.04 * k, 1.3), 3, size=0.05)
vase(3.13, 3.10, 0.485, 0.30, "clayp", 0)
stems(3.13, 3.10, 0.74, 6, 0.36, "olive")
books(3.13, 5.28, 0.485, ("ochre", "char"))
vase(3.13, 5.28, 0.541, 0.13, "chalk", 2)
picture((0, 3.92), "E", 1.50, 0.95, 1.62, "pic1")
disc("lamp", 0.30, 2.52, 0.14, 0, 0.025, "brass", 0.006)
K.cyl("lamp", 0.30, -2.52, 0.011, 0.02, 1.42, MATERIALS["brass"], bevel=0)
K.cyl("lamp_shade", 0.30, -2.52, 0.21, 1.36, 1.62, glow(LV, "shade"), r2=0.17, bevel=0.002)
add_light(LV, "POINT", (0.30, 2.52, 1.70), 12, size=0.06)
plant("potted_plant_01", 0.42, 0.42, 1.55)
CN = (1.78, 0)
wall_box("console", CN, "S", 0.02, 0.32, -0.60, 0.60, 0.70, 0.74, "walnut", bevel=0.004)
for s in (-0.56, 0.56):
    wall_box("console", CN, "S", 0.04, 0.30, s - 0.02, s + 0.02, 0, 0.70, "walnut", bevel=0.003)
picture(CN, "S", 0.74, 1.0, 1.55, "pic2", "walnut")
vase(1.40, 0.17, 0.74, 0.26, "chalk", 1)
books(2.10, 0.17, 0.74, ("olive", "flax", "terra"))
cushion("pouf", (1.78, 0.18), "S", 0, 0, 0.20, (0.42, 0.30, 0.38), "terra", 0.10, 0.02)
soffit(LV, (0, 0, 3.35, 5.80))
rod(0.04, 3.31, 5.64, 2.60)
drape(0.06, 0.44, 5.66, z1=2.60)
drape(2.90, 3.29, 5.66, z1=2.60)
drape(0.46, 0.95, 5.725, "sheer", z1=2.60)
# ================================================ dining
DN = "Dining"
plan_box("wallpanel", 4.50, 0, 6.55, 0.008, 0, CEILING, "clay", bevel=0)
disc("table", 5.05, 1.20, 0.5, 0.725, 0.76, "walnut", 0.012, (1.86, 0.90), 72)
for x in (4.66, 5.44):
    lathe("table", x, 1.20, [(0.20, 0), (0.17, 0.10), (0.17, 0.60), (0.22, 0.725)], "flute")
for x in (4.48, 5.05, 5.62):
    dining_chair(x, 0.56, "S")
    dining_chair(x, 1.84, "N")
for x in (4.50, 5.05, 5.60):
    for y in (0.96, 1.44):
        lathe(
            "plate",
            x,
            y,
            [(0.05, 0.76), (0.125, 0.772), (0.13, 0.776), (0.08, 0.768), (0.02, 0.767)],
            "chalk",
        )
        lathe(
            "plate",
            x,
            y,
            [
                (0.03, 0.768),
                (0.055, 0.785),
                (0.075, 0.815),
                (0.071, 0.815),
                (0.05, 0.788),
                (0.01, 0.778),
            ],
            "clayp",
            28,
        )
plan_box("runner", 4.25, 1.12, 5.85, 1.28, 0.7605, 0.763, "linen", bevel=0)
vase(5.05, 1.20, 0.763, 0.24, "clayp", 0)
stems(5.05, 1.20, 0.96, 9, 0.36, "olive", 0.2)
SB = (6.55, 0.95)
wall_box("sideboard", SB, "W", 0.0, 0.38, -0.75, 0.75, 0.16, 0.80, "walnut", bevel=0.005)
wall_box("sideboard", SB, "W", 0.0, 0.39, -0.755, 0.755, 0.80, 0.825, "trav", bevel=0.004)
for i in range(3):
    wall_box(
        "sideboard",
        SB,
        "W",
        0.38,
        0.386,
        -0.75 + 0.5 * i + 0.03,
        -0.75 + 0.5 * (i + 1) - 0.03,
        0.20,
        0.76,
        "cane",
        bevel=0,
    )
for s in (-0.68, 0.68):
    wall_box("leg", SB, "W", 0.05, 0.09, s - 0.02, s + 0.02, 0, 0.16, "brass", bevel=0)
picture(SB, "W", 1.10, 0.80, 1.58, "pic3", "walnut", 0.05)
reading_lamp(DN, 6.36, 0.38, 0.825, "clayp", 7)
vase(6.36, 1.50, 0.825, 0.22, "chalk", 0)
plan_box("pend", 4.35, 1.19, 5.75, 1.21, 1.90, 1.92, "brass", bevel=0)
for x in (4.6, 5.5):
    K.cyl("cord", x, -1.20, 0.004, 1.92, CEILING, MATERIALS["brass"], bevel=0)
for i in range(5):
    globe(DN, 4.41 + 0.32 * i, 1.20, 1.80, 0.075, 5.5, False)
picture((4.55, 2.75), "N", 1.15, 0.78, 1.52, "pic9", "oakl", 0.04)
# ================================================ kitchen: olive below, marble slab, open walnut shelves
KT = "Kitchen"
for r in ((1.95, -2.90, 5.15, -2.30), (1.95, -2.30, 2.55, -0.88)):
    plan_box("base", *r, 0.10, 0.86, "lacq", bevel=0.002)
    plan_box("plinth", *r, 0, 0.10, "black", bevel=0)
plan_box("top", 1.95, -2.90, 5.15, -2.27, 0.86, 0.90, "slab")
plan_box("top", 1.95, -2.27, 2.58, -0.88, 0.86, 0.90, "slab")
plan_box("splash", 1.95, -2.90, 5.15, -2.885, 0.90, 1.50, "slab", bevel=0)
plan_box("splash", 1.95, -2.885, 1.965, -0.88, 0.90, 2.30, "slab", bevel=0)
plan_box("upper", 2.62, -2.90, 5.15, -2.55, 1.50, 2.28, "shell", bevel=0.002)
for x in (3.125, 3.63, 4.135, 4.64):
    plan_box("seam", x - 0.002, -2.551, x + 0.002, -2.548, 1.51, 2.27, "black", bevel=0)
for x in (3.08, 3.17, 4.09, 4.18, 5.10):
    plan_box("pull", x - 0.004, -2.55, x + 0.004, -2.53, 1.54, 1.74, "brass", bevel=0)
for x in (3.05, 3.57, 4.09, 4.61):
    plan_box("seam", x - 0.002, -2.301, x + 0.002, -2.298, 0.12, 0.85, "black", bevel=0)
for a in (2.70, 3.18, 3.70, 4.22, 4.75):
    plan_box("pull", a, -2.30, a + 0.26, -2.28, 0.795, 0.805, "brass", bevel=0)
for y in (-1.82, -1.35):
    plan_box("seam", 2.549, y - 0.002, 2.552, y + 0.002, 0.12, 0.85, "black", bevel=0)
for a in (-2.18, -1.71, -1.24):
    plan_box("pull", 2.55, a, 2.57, a + 0.24, 0.795, 0.805, "brass", bevel=0)
plan_box("hood", 1.965, -2.10, 2.40, -1.44, 1.62, 2.30, "chalk", bevel=0.03)
plan_box("hood", 1.97, -2.06, 2.39, -1.48, 1.60, 1.625, "steel", bevel=0)
for z in (1.50, 1.86):
    plan_box("shelf", 1.965, -2.89, 2.24, -2.14, z, z + 0.035, "walnut", bevel=0.002)
    plan_box("shelf", 1.965, -1.40, 2.24, -0.90, z, z + 0.035, "walnut", bevel=0.002)
for x, y, z, h, m, k in (
    (2.10, -2.36, 1.535, 0.20, "chalk", 2),
    (2.10, -2.62, 1.535, 0.14, "clayp", 2),
    (2.10, -2.40, 1.895, 0.24, "clayp", 0),
    (2.10, -2.66, 1.895, 0.16, "chalk", 2),
    (2.10, -1.05, 1.535, 0.16, "chalk", 2),
    (2.10, -1.27, 1.535, 0.22, "lacq", 1),
    (2.10, -1.12, 1.895, 0.20, "clayp", 2),
):
    vase(x, y, z, h, m, k)
plan_box("strip", 2.66, -2.62, 5.12, -2.605, 1.485, 1.498, glow(KT, "strip"), bevel=0)
for x in (3.0, 3.8, 4.6):
    add_light(KT, "POINT", (x, -2.66, 1.44), 3.5, size=0.04)
for y in (-2.5, -1.14):
    add_light(KT, "POINT", (2.12, y, 1.47), 1.6, size=0.04)
plan_box("hob", 2.02, -2.07, 2.50, -1.47, 0.90, 0.906, "tv")
for x, y in ((2.15, -1.92), (2.37, -1.92), (2.15, -1.62), (2.37, -1.62)):
    K.cyl("burner", x, -y, 0.065, 0.906, 0.922, MATERIALS["black"])
lathe(
    "pot",
    2.15,
    -1.62,
    [(0.09, 0.925), (0.11, 0.94), (0.112, 1.04), (0.105, 1.045), (0.10, 1.06), (0.02, 1.075)],
    "clayp",
)
plan_box("sink", 4.15, -2.78, 4.80, -2.38, 0.892, 0.903, "steel")
plan_box("bowl", 4.19, -2.74, 4.76, -2.42, 0.898, 0.9045, "char", bevel=0)
K.cyl("tap", 4.47, 2.83, 0.013, 0.90, 1.20, MATERIALS["brass"])
plan_box("tap", 4.459, -2.83, 4.481, -2.60, 1.185, 1.205, "brass")
plan_box("tap", 4.462, -2.612, 4.478, -2.596, 1.12, 1.19, "brass")
plan_box("board", 3.25, -2.876, 3.55, -2.855, 0.90, 1.30, "oakl", bevel=0.006)
lathe(
    "bowl",
    3.05,
    -2.60,
    [(0.06, 0.90), (0.13, 0.93), (0.16, 0.985), (0.155, 0.985), (0.12, 0.938), (0.03, 0.915)],
    "trav",
)
for dx, dy, m in ((-0.05, 0, "ochre"), (0.04, 0.04, "terra"), (0.03, -0.05, "ochre")):
    cushion("fruit", (3.05 + dx, -2.60 + dy), "S", 0, 0, 0.985, (0.07, 0.07, 0.07), m, 0.034, 0, cuts=5)
K.place("potted_plant_04", 3.78, 2.62, z=0.90, height=0.27)
plan_box("rug", 2.95, -2.10, 4.75, -1.45, 0.004, 0.016, "jute")
for a in ((1.97, -0.84, 2.56, -0.82), (1.97, -0.22, 2.56, -0.20), (1.97, -0.82, 1.99, -0.22)):
    plan_box("fridge", *a, 0.02, 1.80, "steel", bevel=0)
plan_box("fridge", 1.99, -0.82, 2.56, -0.22, 1.78, 1.80, "steel", bevel=0)
plan_box("fridge", 1.99, -0.82, 2.56, -0.22, 0.02, 0.06, "steel", bevel=0)
plan_box("inside", 1.991, -0.819, 2.0, -0.221, 0.06, 1.78, "ceramic", bevel=0)
plan_box("inside", 1.991, -0.82, 2.55, -0.81, 0.06, 1.78, "ceramic", bevel=0)
plan_box("inside", 1.991, -0.23, 2.55, -0.22, 0.06, 1.78, "ceramic", bevel=0)
plan_box("inside", 1.991, -0.82, 2.55, -0.22, 1.12, 1.16, "ceramic", bevel=0)
for z in (0.10, 0.42, 0.74, 1.45):
    plan_box("inside", 2.0, -0.81, 2.48, -0.23, z, z + 0.012, "glass", bevel=0)
for x, y, z, w, h, m in (
    (2.1, -0.72, 0.112, 0.16, 0.20, "ochre"),
    (2.3, -0.45, 0.112, 0.14, 0.16, "burg"),
    (2.12, -0.68, 0.432, 0.10, 0.24, "linen"),
    (2.27, -0.52, 0.432, 0.09, 0.26, "olive"),
    (2.2, -0.36, 0.432, 0.12, 0.12, "cream"),
    (2.15, -0.62, 0.752, 0.22, 0.10, "terra"),
    (2.3, -0.38, 0.752, 0.12, 0.18, "ochre"),
    (2.15, -0.6, 1.17, 0.22, 0.16, "flax"),
    (2.2, -0.4, 1.462, 0.18, 0.14, "cream"),
):
    plan_box("inside", x, y, x + w, y + w * 0.8, z, z + h, m, bevel=0.015, seg=3)
for k, z0, z1, p0, p1 in (
    ("Fridge", 0.02, 1.135, 0.75, 1.08),
    ("Freezer", 1.145, 1.80, 1.20, 1.45),
):
    mark_part(plan_box("leaf", 2.562, -0.84, 2.60, -0.20, z0, z1, "steel", bevel=0.006), k)
    mark_part(plan_box("pull", 2.60, -0.80, 2.63, -0.78, p0, p1, "black"), k)
    OPENERS.append(
        dict(
            id=k,
            room="Kitchen",
            kind="hinge",
            hinge=[2.581, -0.20],
            out=[1, 0],
            along=[0, -1],
            w=0.64,
        )
    )
soffit(KT, (1.95, -2.90, 5.15, -0.15), band=0.36, sides="ESW", w=6)
# ================================================ dry balcony
plan_box("washer", 5.33, -2.05, 5.93, -1.45, -0.02, 0.85, "ceramic", bevel=0.02)
o = K.cyl("washer_door", 5.93, 1.75, 0.20, -0.012, 0.012, MATERIALS["tv"])
o.rotation_euler = (0, math.pi / 2, 0)
o.location.z = 0.45
plant("potted_plant_02", 6.25, -2.55, 0.75, -0.02)
# ================================================ toilets: stone-look tile, one zellige wall, brass, a lit mirror
bath("Toilet 1", (8.20, 1.22), "W", (8.20, 0.05), "W", (7.45, -0.85), "S", (8.192, -0.85, 8.20, 0.72))
bath(
    "Master toilet",
    (8.35, 1.22),
    "E",
    (8.35, 0.05),
    "E",
    (9.10, -0.85),
    "S",
    (8.35, -0.85, 8.358, 0.72),
)
bath(
    "Toilet 2",
    (11.70, 3.35),
    "W",
    (11.70, 4.45),
    "W",
    (10.95, 5.35),
    "N",
    (11.692, 3.85, 11.70, 5.35),
)
for x, y, f in ((6.70, 0.15, "E"), (9.85, 0.15, "W"), (10.20, 4.45, "E")):
    wall_box("towel", (x, y), f, 0.045, 0.06, -0.28, 0.28, 1.20, 1.215, "brass", bevel=0)
    wall_box("towel", (x, y), f, 0.035, 0.07, -0.20, 0.12, 0.78, 1.22, "linen", **soft_edge(0.012))
    wall_box("towel", (x, y), f, 0.03, 0.075, 0.14, 0.24, 0.90, 1.22, "terra", **soft_edge(0.012))
for x, y in ((7.05, -0.62), (9.62, -0.62), (10.42, 5.10)):
    K.place("potted_plant_04", x, -y, z=0, height=0.42)
# ================================================ bedroom 1: terracotta wainscot, cane, a writing desk
B1 = "Bedroom 1"
wardrobe((4.56, 2.90), "S", 2.12, 0.56, 4, room=B1, mat="flutel", pull="brass")
plan_box("wallpanel", 3.50, 3.47, 3.508, 6.55, 0, 1.30, "clay", bevel=0)
plan_box("wallpanel", 3.50, 3.47, 3.515, 6.55, 1.30, 1.32, "walnut", bevel=0)
bed(B1, (3.51, 5.05), "E", 1.50, 2.0, "linen", "terra", ("terra", "ochre"), "mush", "cane")
picture((3.50, 4.78), "E", 0.44, 0.58, 1.72, "pic4", "walnut", 0.04)
picture((3.50, 5.32), "E", 0.44, 0.58, 1.72, "pic5", "walnut", 0.04)
plan_box("rug", 4.25, 3.95, 6.0, 6.1, 0.004, 0.020, "rugc")
television((6.55, 5.05), "W", 1.30, 1.0)
plan_box("desk", 5.12, 6.52, 6.55, 7.03, 0.72, 0.755, "walnut")
plan_box("desk_side", 5.12, 6.55, 5.15, 7.03, 0, 0.72, "walnut")
dining_chair(5.66, 6.40, "S", "mush")
plan_box("laptop", 5.52, 6.68, 5.84, 6.90, 0.755, 0.768, "steel", bevel=0.003)
plan_box("laptop", 5.52, 6.895, 5.84, 6.905, 0.765, 0.975, "black", bevel=0.003)
reading_lamp(B1, 6.32, 6.82, 0.755, "clayp", 5, 0.16, 0.10)
picture((5.95, 7.03), "N", 0.70, 0.50, 1.55, "pic8", "walnut", 0.03)
rod(3.52, 5.02, 6.46)
drape(3.54, 3.84, 6.47, "flax", 0.02)
drape(4.72, 5.00, 6.47, "flax", 0.02)
drape(3.86, 4.18, 6.515, "sheer", 0.02)
soffit(B1, (3.50, 3.47, 6.55, 6.55), band=0.34, w=6)
# ================================================ bedroom 2: sage limewash, channelled headboard
B2 = "Bedroom 2"
wardrobe((7.555, 7.03), "N", 1.70, 0.55, 3, room=B2, mat="flutel", pull="brass")
plan_box("wallpanel", 10.042, 3.72, 10.05, 6.55, 0, CEILING, "sage", bevel=0)
bed(B2, (10.04, 5.15), "W", 1.50, 2.0, "linen", "olive", ("olive", "flax"), "flax", "channel")
picture((10.04, 5.15), "W", 1.10, 0.70, 1.66, "pic6", "oakl", 0.03)
plan_box("rug", 7.35, 4.10, 9.15, 6.2, 0.004, 0.020, "rugc")
television((6.70, 5.05), "E", 1.30, 1.0)
BN = (8.55, 2.90)
wall_box("bench", BN, "S", 0.03, 0.36, -0.50, 0.50, 0.40, 0.45, "walnut")
cushion("bench", BN, "S", 0.20, 0, 0.475, (0.98, 0.32, 0.07), "olive", 0.03, 0.01)
for s in (-0.46, 0.46):
    wall_box("bench", BN, "S", 0.06, 0.33, s - 0.02, s + 0.02, 0, 0.40, "walnut")
rod(8.55, 10.03, 6.46)
drape(8.57, 8.86, 6.47, "flax", 0.02)
drape(9.74, 10.02, 6.47, "flax", 0.02)
drape(9.40, 9.72, 6.515, "sheer", 0.02)
soffit(B2, (6.70, 2.90, 10.05, 6.46), band=0.36, w=6)
# ================================================ master: fluted walnut head wall, wide panels, hanging globes
MB = "Master bedroom"
wardrobe((11.975, -0.85), "S", 3.94, 0.60, 4, room=MB, slide=True, mat="flutel", pull="brass")
plan_box("wallpanel", 13.92, -0.24, 13.95, 2.75, 0, CEILING - 0.20, "flute", bevel=0)
bed(
    MB,
    (13.915, 1.22),
    "W",
    1.70,
    2.02,
    "linen",
    "char",
    ("mush", "terra"),
    "flax",
    "wide",
    lamps=False,
    standoff=0.30,
)
for y, q in ((0.07, 0.04), (2.37, -0.04)):
    globe(MB, 13.67, y, 1.12, 0.085, 9, top=CEILING - 0.20)
    vase(13.60, y + q, 0.468, 0.12, "clayp", 2)
picture((13.92, 1.22), "W", 1.55, 0.72, 1.86, "pic7", "walnut")
plan_box("rug", 11.35, -0.10, 13.10, 2.55, 0.004, 0.020, "rugc")
cushion("bench", (11.62, 1.22), "W", 0, 0, 0.40, (1.30, 0.40, 0.16), "cream", 0.06, 0.015)
for y in (0.75, 1.69):
    plan_box("leg", 11.62 - 0.14, y - 0.02, 11.62 + 0.14, y + 0.02, 0, 0.32, "walnut")
plan_box("wallpanel", 10.0, -0.24, 10.008, 1.72, 0, CEILING, "sand", bevel=0)
television((10.01, 0.72), "E", 1.70, 1.25)
vase(10.20, 0.10, 0.485, 0.28, "clayp", 1)
stems(10.20, 0.10, 0.72, 6, 0.34)
rod(11.86, 13.93, 2.62, 2.60)
drape(11.88, 12.10, 2.63, z1=2.60)
drape(13.66, 13.91, 2.63, z1=2.60)
soffit(MB, (10.0, -0.25, 13.95, 2.75), band=0.38, w=6)


# ================================================ balconies: teak, stone, green
def planter(x0, y0, x1, y1, z, h):
    plan_box("planter", x0, y0, x1, y1, z, z + h, "chalk", bevel=0.01)


planter(0.10, 7.42, 2.95, 7.72, -0.02, 0.34)
for i, (m, h) in enumerate(
    (
        ("potted_plant_02", 0.62),
        ("potted_plant_01", 0.95),
        ("potted_plant_02", 0.55),
        ("potted_plant_01", 0.80),
        ("potted_plant_02", 0.66),
    )
):
    plant(m, 0.40 + 0.58 * i, 7.57, h * 0.86, 0.32)
K.place("mid_century_lounge_chair", 0.78, -6.72, z=-0.02, yaw=48)
disc("side", 1.48, 6.62, 0.22, 0.38, 0.405, "trav")
lathe("side", 1.48, 6.62, [(0.10, -0.02), (0.03, 0.06), (0.03, 0.38)], "brass")
vase(1.48, 6.62, 0.405, 0.14, "clayp", 2)
for x, y, r in ((0.22, 7.18, 0.09), (3.05, 6.22, 0.10)):
    globe("Living balcony", x, y, r - 0.02, r, 3, False)
plan_box("rug", 0.25, 6.10, 1.85, 7.30, -0.018, -0.008, "jute")
planter(12.0, 4.38, 13.75, 4.66, -0.02, 0.34)
for i, (m, h) in enumerate(
    (
        ("potted_plant_02", 0.55),
        ("potted_plant_01", 0.85),
        ("potted_plant_02", 0.62),
        ("potted_plant_01", 0.75),
    )
):
    plant(m, 12.25 + 0.42 * i, 4.52, h * 0.8, 0.32)
lounge_chair(12.32, 3.55, 150, "mush")
globe("Master balcony", 13.72, 3.15, 0.08, 0.10, 3, False)

SPOTS.update(
    {
        n: (p, w)
        for n, p, w in (
            ("Lobby", [(-1.35, 0.95), (-0.45, 0.95)], 16),
            (
                "Living",
                [
                    (0.21, 1.2),
                    (0.21, 3.3),
                    (0.21, 4.6),
                    (3.14, 1.2),
                    (3.14, 3.4),
                    (3.14, 5.0),
                    (1.0, 0.21),
                    (2.4, 0.21),
                ],
                15,
            ),
            ("Dining", [(3.9, 2.2), (6.2, 2.2), (6.2, 0.35)], 13),
            ("Kitchen", [(3.0, -0.33), (4.2, -0.33), (4.97, -1.5), (2.13, -1.75)], 17),
            ("Dry balcony", [(5.95, -1.0)], 20),
            ("Passage", [(7.45, 2.25)], 20),
            ("Toilet 1", [(7.45, -0.2), (7.45, 1.0)], 24),
            ("Master toilet", [(9.1, -0.2), (9.1, 1.0)], 24),
            ("Toilet 2", [(10.95, 3.5), (10.95, 4.7)], 24),
            ("Bedroom 1", [(3.67, 4.0), (6.38, 4.4), (6.38, 5.8), (5.0, 6.38)], 13),
            ("Bedroom 2", [(6.88, 3.7), (6.88, 5.6), (9.87, 4.0), (8.3, 3.08)], 13),
            (
                "Master bedroom",
                [(9.2, 2.25), (10.19, 0.3), (10.19, 2.0), (12.0, 2.56), (12.0, -0.06)],
                14,
            ),
            ("Living balcony", [(1.0, 6.9), (2.4, 6.9)], 24),
            ("Master balcony", [(12.4, 3.8), (13.4, 3.8)], 24),
        )
    }
)
