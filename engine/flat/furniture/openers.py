"""Doors of cupboards and fridges, which open with a click in the page."""

OPENERS = []  # one entry per door leaf, read by the page


def mark_part(piece, name):
    """Say which door a piece belongs to."""
    piece["part"] = name
    return piece
