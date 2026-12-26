"""Furnishing by rule: one function per type of room."""

from flat.project import ROOM_TYPE
from flat.rooms.bedroom import bedroom
from flat.rooms.dining import dining
from flat.rooms.kitchen import kitchen
from flat.rooms.living import living
from flat.rooms.outdoor import balcony, terrace, utility
from flat.rooms.small import lobby, passage, pooja, study
from flat.rooms.stairs import stairs
from flat.rooms.toilet import toilet

RULES = {
    "balcony": balcony,
    "bedroom": bedroom,
    "dining": dining,
    "kitchen": kitchen,
    "living": living,
    "lobby": lobby,
    "master": bedroom,
    "passage": passage,
    "pooja": pooja,
    "stairs": stairs,
    "study": study,
    "terrace": terrace,
    "toilet": toilet,
    "utility": utility,
}


def furnish(room):
    """Lay out one room by its type. A store stays empty."""
    rule = RULES.get(ROOM_TYPE[room])
    if rule:
        rule(room)
