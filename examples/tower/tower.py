"""An invented building: three towers of nine floors with planted balconies, a garden and a pool. See references/tower.md.

    cp -r examples/tower my-tower && FLAT=my-tower bash engine/tower/build.sh
"""

TITLE = "Three towers, nine floors"
GROUND, HIGH, FLOORS = 3.6, 3.1, 9
ROOF = GROUND + FLOORS * HIGH
APART = 31.0  # from one tower to the next
PLACES = [-APART, 0, APART]
ONCE = dict(both=False)


def z(floor):
    return GROUND + (floor - 1) * HIGH


def rect(x0, x1, y0, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def build(t):
    t.row = [dict(x=x, name=name) for x, name in zip(PLACES, ("Neem", "Banyan", "Mango"))]
    t.solid("cream", 0, 11, -8, 8, GROUND, ROOF)
    front(t)
    with t.turned(0):  # the back is the same
        front(t)
    for n in range(1, FLOORS + 1):
        for y in (-4.6, 2.8):  # the narrow side
            t.cut(10.85, 11, y, y + 1.8, z(n) + 0.8, z(n) + 2.3)
            t.pane((10.93, y), (10.93, y + 1.8), z(n) + 0.8, z(n) + 2.3, n, deep=3.5, bars=2)
        t.level(n, z(n), z(n) + HIGH, [[0, 11.4, -10, 10]], ["Four homes", "An invented building"])
    ground_floor(t)
    roof(t)


def front(t):
    # the stairs in the middle, behind upright fins
    t.solid("dark", 0, 1.7, -8.02, -7.9, GROUND, ROOF)
    for i in range(4):
        x = 0.2 + i * 0.44
        t.piece("pergola", x, x + 0.1, -8.7, -8.1, GROUND + 0.1, ROOF + 1.6)
    for n in range(1, FLOORS + 1):
        low = z(n)
        t.pane((-1.0, -8.04), (1.0, -8.04), low + 0.9, low + 2.4, n, kind="stairs", deep=2, bars=2, **ONCE)
        # the living room and its balcony
        t.cut(2.4, 5.8, -8, -7.85, low, low + 2.5)
        t.pane((2.4, -7.93), (5.8, -7.93), low, low + 2.5, n, kind="living", deep=5.5, bars=3)
        # the balconies are long on one floor and short on the next, with a planter where they end
        end = 10.9 if n % 2 else 6.6
        t.solid("white", 1.9, end, -9.9, -8, low - 0.22, low)
        t.solid("wood", 2.0, end - 0.1, -9.8, -8, low - 0.26, low - 0.22)
        planter = (8.3, 10.9) if n % 2 else (4.6, 6.6)
        t.solid("white", *planter, -9.9, -9.3, low, low + 0.62)
        t.solid("hedge", planter[0] + 0.08, planter[1] - 0.08, -9.82, -9.38, low + 0.62, low + 1.0)
        t.rail((1.95, -9.85), (planter[0], -9.85), low, 1.05)
        t.lamp(4.1, -8.9, low + 2.6, 18)
        # the bedroom: a door to the long balcony, a window in a frame above the short one
        foot = 0 if n % 2 else 0.7
        t.cut(7.4, 9.8, -8, -7.85, low + foot, low + 2.4)
        t.pane((7.4, -7.93), (9.8, -7.93), low + foot, low + 2.4, n, deep=3.6, bars=2)
        if not n % 2:
            for x0, x1, z0, z1 in ((7.2, 7.4, 0.5, 2.6), (9.8, 10.0, 0.5, 2.6), (7.4, 9.8, 0.5, 0.7), (7.4, 9.8, 2.4, 2.6)):
                t.solid("pergola", x0, x1, -8.45, -8, low + z0, low + z1)


def ground_floor(t):
    t.solid("stone", 0, 9.6, -6.6, 6.6, 0, GROUND)
    t.solid("white", 0, 11.2, -8.2, 8.2, GROUND - 0.4, GROUND)
    for y in (-7.8, 7.4):
        for x in (3.4, 6.9, 10.4):
            t.solid("white", x, x + 0.4, y, y + 0.4, 0, GROUND - 0.4)
    for side in (1, -1):
        t.cut(-2.6, 2.6, *sorted((side * 6.6, side * 6.4)), 0.05, 2.9, **ONCE)
        ends = ((-2.6, -6.5), (2.6, -6.5)) if side == 1 else ((2.6, 6.5), (-2.6, 6.5))
        t.pane(*ends, 0.05, 2.9, 0, kind="hall", deep=5, bars=4, **ONCE)
    t.cut(4.2, 8.8, -6.6, -6.4, 0.4, 2.9)
    t.pane((4.2, -6.5), (8.8, -6.5), 0.4, 2.9, 0, kind="hall", deep=4, bars=4)
    t.solid("wood", 0, 3.0, -11.6, -8.2, 3.0, 3.06)
    t.solid("white", 0, 3.0, -11.6, -8.2, 3.06, 3.4)
    t.solid("pergola", 2.7, 3.0, -11.5, -11.2, 0, 3.0)
    t.lamp(1.4, -9.8, 2.7, 45)
    for x in (5.2, 8.8):
        t.lamp(x, -7.3, 2.9, 26)


def roof(t):
    t.solid("white", 0, 11.3, -8.3, 8.3, ROOF, ROOF + 1.1)
    t.cut(0, 11.0, -8.0, 8.0, ROOF + 0.2, ROOF + 1.1)
    t.solid("floor", 0, 11.0, -8.0, 8.0, ROOF + 0.1, ROOF + 0.2)
    t.solid("cream", 0, 2.6, -4, 4, ROOF + 0.2, ROOF + 3.4)
    t.solid("white", 0, 2.9, -4.3, 4.3, ROOF + 3.4, ROOF + 3.65)
    # a pergola to sit under
    for x in (4.4, 9.8):
        for y in (-6.6, -2.4):
            t.solid("pergola", x, x + 0.2, y, y + 0.2, ROOF + 0.2, ROOF + 2.9)
    for i in range(12):
        t.piece("pergola", 4.2 + i * 0.52, 4.32 + i * 0.52, -7.0, -1.8, ROOF + 2.9, ROOF + 3.1)
    t.solid("hedge", 10.3, 10.95, -7.9, 7.9, ROOF + 0.2, ROOF + 1.5)
    t.lamp(7.1, -4.4, ROOF + 2.5, 40)


def site(t):
    left, right, near, far = -50, 84, -24, 20
    t.square = [left - 5, near - 8, right - left + 10, far - near + 16]
    t.ground += [
        ("lawn", 0, rect(left, right, near, far)),
        ("paving", 0.02, rect(left + 2, 50, -17, -10.5)),
        *[("mosaic", 0.04, rect(x - 3.4, x + 3.4, -17, -6.6)) for x in PLACES],
        ("paving", 0.02, rect(44, 50, near - 6, 12)),
        ("tiles", 0.05, rect(54, 74, -9, 11)),
        ("rubber", 0.06, rect(56, 66, -20, -12)),
    ]
    for x0, x1 in ((left, 43.6), (50.4, right)):
        t.solid("white", x0, x1, near, near + 0.25, 0, 0.8, **ONCE)
        t.solid("hedge", x0 + 0.4, x1 - 0.4, near + 0.4, near + 1.1, 0, 1.1, **ONCE)
    t.solid("white", left, right, far - 0.25, far, 0, 1.5, **ONCE)
    # the pool, with a long roof on posts beside it
    t.solid("kerb", 57, 71, -5, 3, 0, 0.4, **ONCE)
    t.cut(57.3, 70.7, -4.7, 2.7, 0.05, 0.4, **ONCE)
    t.water = [[57.3, 70.7, -4.7, 2.7, 0.33]]
    t.solid("white", 55, 73, 5.6, 10.6, 3.0, 3.3, **ONCE)
    t.solid("wood", 55.1, 72.9, 5.7, 10.5, 2.95, 3.0, **ONCE)
    t.solid("stone", 55, 73, 10.2, 10.5, 0, 2.95, **ONCE)
    for x in (55.3, 61, 66.8, 72.5):
        t.solid("pergola", x, x + 0.2, 5.8, 6.0, 0, 2.95, **ONCE)
    for x in (58, 64, 70):
        t.lamp(x, 8, 2.6, 40, **ONCE)
    for i in range(5):  # loungers
        x = 57.6 + i * 2.7
        t.piece("lime", x, x + 0.65, 3.6, 5.0, 0.3, 0.4, **ONCE)
        t.piece("lime", x, x + 0.65, 4.95, 5.05, 0.4, 0.85, **ONCE)
    for x in range(left + 6, right - 4, 10):
        t.lamp(x, -18.4, 0.7, 12, **ONCE)
    green, red, pink = 0, 1, 2
    kinds = [green, green, pink, green, red]
    t.trees += [[x, near + 2.6, 1.9 + 0.2 * (i % 3), kinds[i % 5]] for i, x in enumerate(range(left + 5, 42, 7))]
    t.trees += [[x, far - 2.4, 2.1 + 0.2 * (i % 3), kinds[(i + 2) % 5]] for i, x in enumerate(range(left + 4, right - 2, 8))]
    t.trees += [[79, y, 2.3, green] for y in (-17, -9, -1, 7)] + [[54, -14, 1.8, pink], [70, -15, 2.0, green]]
    t.palms += [[x + side * 5.2, -13.6, 0, 6.2] for x in PLACES for side in (-1, 1)] + [[55.6, -7, 0, 5], [72.6, -7, 0, 5.4]]
    t.cars += [[x, 6, i] for i, x in enumerate((-15.5, 15.5))]
    t.views = {
        "From the street": [[-88, -84, 10], [2, -2, 14]],
        "Front": [[8, -150, 15], [8, 0, 15]],
        "Pool": [[64, -14, 7.5], [64, 3, 2]],
        "Above": [[70, -92, 88], [14, 0, 4]],
        "Back": [[-66, 78, 26], [4, 0, 13]],
    }
