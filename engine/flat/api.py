"""Everything an own layout (interior.py in the project folder) may use."""
# ruff: noqa: F401

import math

import bkit as K

from flat.boxes import DIRECTION, footprint, plan_box, point3d_at, point_at, soft_edge, wall_box, yaw_of
from flat.furniture.arranged import console, corner_plant, desk, drapes
from flat.furniture.bath import bath, jacuzzi, shower, toilet_seat, vanity
from flat.furniture.bedroom import (
    CLOTHES,
    GAP,
    bed,
    fill_compartment,
    headboard,
    nightstand,
    wardrobe,
    wardrobe_door,
)
from flat.furniture.decor import books, globe, picture, plant, reading_lamp, rod, stems, vase
from flat.furniture.extras import (
    bench,
    bowl,
    brass_bowl,
    floor_lamp,
    fruit_bowl,
    shoe_cabinet,
    sideboard,
    towels,
    tray,
    wall_unit,
    washing_machine,
)
from flat.furniture.kitchen import (
    burners,
    chimney,
    clay_pot,
    counter,
    cutting_board,
    dish_cloth,
    fridge,
    hob,
    jars,
    kettle,
    pressure_cooker,
    sink,
    soap,
    socket,
)
from flat.furniture.media import television
from flat.furniture.openers import OPENERS, mark_part
from flat.furniture.outdoor import lamp_string, lantern, lounger, planter, sunshade, swing
from flat.furniture.seating import blanket, dining_chair, lounge_chair, sofa
from flat.lighting import (
    GLOW_STRENGTH,
    GLOWS,
    LIGHTS,
    SOFFITS,
    SPOTS,
    WARM,
    add_light,
    auto_spots,
    downlights,
    glow,
    hide_from_above,
    night_fill,
    soffit,
    switch,
)
from flat.materials import (
    FLOOR_FINISH,
    MATERIALS,
    SHEER,
    TEXTURE_SIZE,
    boucle,
    fabric,
    pic,
    plain,
    surface,
    weave,
)
from flat.pieces import built_in, piece
from flat.placing import (
    BALCONY_CLEARANCE,
    DOOR_CLEARANCE,
    FOCUS,
    GLASS_DOOR_CLEARANCE,
    KEEP_CLEAR,
    OPPOSITE,
    OVERLAPS,
    TAKEN,
    TOILET_DOOR_CLEARANCE,
    away_from_wall,
    cell_at,
    clearance,
    contains,
    cut_away,
    door_dist,
    doorways,
    find_place,
    fits,
    floor_to_keep_clear,
    in_front_of,
    inset_in_room,
    is_free,
    note,
    overlaps,
    panel,
    places_along,
    report,
    reserve,
    solid_reach,
    stands_free,
    wall_kind,
    wall_runs,
    within,
)
from flat.project import (
    CEILING,
    CEILING_PARTS,
    CENTER_X,
    CENTER_Y,
    ENGINE,
    MAIN_RECT,
    MAX_X,
    MAX_Y,
    MIN_X,
    MIN_Y,
    OPENING,
    OPENINGS,
    OPTIONS,
    ORIGIN_X,
    ORIGIN_Y,
    PACKAGE,
    PLAN,
    PROJECT,
    RAILS,
    ROOM_TYPE,
    ROOMS,
    SHOTS,
    is_open_air,
    nearest_room,
    opening_heights,
    read_command_line,
    scene,
    set_up_scene,
    sides,
    to_local,
)
from flat.shapes import DICE, cloth, curved_back, cushion, disc, drape, lathe, place_mesh
