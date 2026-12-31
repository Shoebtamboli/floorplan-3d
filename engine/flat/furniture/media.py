"""Television and its console."""

from flat.boxes import wall_box
from flat.pieces import piece


def television(at, face, length, w):
    with piece("TV unit"):
        wall_box("console", at, face, 0.0, 0.36, -length / 2, length / 2, 0.20, 0.46, "walnut", bevel=0.005)
        wall_box(
            "console",
            at,
            face,
            0.0,
            0.37,
            -length / 2 - 0.005,
            length / 2 + 0.005,
            0.46,
            0.485,
            "trav",
            bevel=0.004,
        )
        n = max(2, round(length / 0.6))
        for i in range(n):
            a = -length / 2 + length * i / n
            wall_box(
                "console",
                at,
                face,
                0.36,
                0.366,
                a + 0.012,
                a + length / n - 0.012,
                0.215,
                0.445,
                "cane" if i in (0, n - 1) else "flute",
                bevel=0,
            )
    with piece("Television"):
        wall_box("tv", at, face, 0.05, 0.085, -w / 2, w / 2, 0.80, 0.80 + w * 0.5625, "tv")
