"""What a tower is described with. The project's own tower.py makes one: see references/tower.md.

x runs along the front from the middle of the tower, y away from the road, z up from the street, in metres.
Later solids win over earlier ones; `cut` takes away. Everything is made twice, left and right, unless both=False.
"""

import os
import sys
from contextlib import contextmanager

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "house"))
from mesh import block  # noqa: E402
from solids import House  # noqa: E402

FRAME = 0.06


class Tower:
    stairs = None  # mesh.faces() asks for them
    floors = ()
    paint = House.paint

    def __init__(self, title):
        self.title = title
        self.solids, self.parts, self.panes, self.rails, self.lamps = [], [], [], [], []
        self.palms, self.trees, self.cars, self.ground, self.levels = [], [], [], [], []
        self.row = [dict(x=0, name="")]  # where the tower stands, and stands again
        self.views = {}  # name -> [[x, y, z] of the camera, [x, y, z] it looks at]; the first one opens the page
        self.turn = None

    @contextmanager
    def turned(self, middle):
        """All that is made in here faces the back: y is thrown over at `middle`."""
        self.turn = middle
        yield
        self.turn = None

    def over(self, y):
        return y if self.turn is None else round(2 * self.turn - y, 4)

    def sides(self, start, end, both):
        """The line itself and the one on the other half, always with the outside on the right hand."""
        start, end = (start[0], self.over(start[1])), (end[0], self.over(end[1]))
        if self.turn is not None:
            start, end = end, start
        return [(start, end)] + ([((-end[0], end[1]), (-start[0], start[1]))] if both else [])

    def solid(self, material, x0, x1, y0, y1, z0, z1, both=True):
        assert x0 < x1 and y0 < y1 and z0 < z1, (material, x0, x1, y0, y1, z0, z1)
        y0, y1 = sorted((self.over(y0), self.over(y1)))
        self.solids.append((material, x0, x1, y0, y1, z0, z1))
        if both and (x0, x1) != (-x1, -x0):
            self.solids.append((material, -x1, -x0, y0, y1, z0, z1))

    def cut(self, *edges, both=True):
        self.solid(None, *edges, both=both)

    def piece(self, material, x0, x1, y0, y1, z0, z1, both=True):
        """A small thing on its own, such as a bar of a screen."""
        y0, y1 = sorted((self.over(y0), self.over(y1)))
        self.parts += block(material, x0, x1, y0, y1, z0, z1)
        if both:
            self.parts += block(material, -x1, -x0, y0, y1, z0, z1)

    def pane(self, start, end, z0, z1, floor, kind="home", deep=4.0, bars=1, rows=1, both=True, frame="frame"):
        """Glass from start to end, (x, y) each, with the outside on the right hand. A room is painted behind it.

        bars, rows: into how many fields the frame divides it.
        """
        for (ax, ay), (bx, by) in self.sides(start, end, both):
            self.panes.append([ax, ay, bx, by, z0, z1, floor, kind, deep, bars])
            if not frame:
                continue
            alongside = abs(bx - ax) > abs(by - ay)
            wide = abs(bx - ax) + abs(by - ay)
            way = 1 if (bx - ax) + (by - ay) > 0 else -1

            def bar(a, b, c, d, at_x=ax, at_y=ay, alongside=alongside, way=way):
                low, high = sorted((way * a, way * b))
                box = (at_x + low, at_x + high, at_y - 0.05, at_y + 0.05) if alongside else (at_x - 0.05, at_x + 0.05, at_y + low, at_y + high)
                self.parts += block(frame, *box, c, d)

            for i in range(bars + 1):
                middle = min(max(wide * i / bars, FRAME / 2), wide - FRAME / 2)
                bar(middle - FRAME / 2, middle + FRAME / 2, z0, z1)
            for i in range(rows + 1):
                middle = min(max(z0 + (z1 - z0) * i / rows, z0 + FRAME / 2), z1 - FRAME / 2)
                bar(0, wide, middle - FRAME / 2, middle + FRAME / 2)

    def rail(self, start, end, z, high=1.1, both=True):
        """A railing of glass with a bar on top."""
        for (ax, ay), (bx, by) in self.sides(start, end, both):
            self.rails.append([ax, ay, bx, by, z, z + high])
            x0, x1, y0, y1 = min(ax, bx), max(ax, bx), min(ay, by), max(ay, by)
            self.parts += block("rail", x0 - 0.025, x1 + 0.025, y0 - 0.025, y1 + 0.025, z + high, z + high + 0.04)

    def lamp(self, x, y, z, watts, both=True, size=0.15):
        y = self.over(y)
        self.lamps += [[x, y, z, watts, size]] + ([[-x, y, z, watts, size]] if both and x else [])

    def level(self, number, z0, z1, boxes, words, flat=None, at=None):
        """A floor to point at: its boxes [x0, x1, y0, y1] (both sides), and what the card says about it.

        flat: the page of a flat to walk into, from this folder; at: [x, y] of its balcony, where you fly to.
        """
        self.levels.append(dict(number=number, z=[z0, z1], boxes=boxes, words=words, flat=flat, at=at))
