"""c-8_15: the БК Горна Баня warehouse yard at the foot of the slope - three
long single-storey halls on an asphalt/driveway loop, a small retail shop and a
shed at the east end, open field to the south.

What is missing from the modules: gravel aprons in front of the hall doors where
the trucks stop, a worn dirt path across the field to the shop, containers and
waste bags at the corners, work vans parked nose-in, a couple of park lights and
bollards in front of the shop.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as SBox
from ks import D, ground, rng
from ks import roads as R

GRAVEL = [                                       # (points, half-width) working strips
    ([(-3380.6, 1455.9), (-3294.2, 1426.1)], 2.0),   # along the road face of w175189183
    ([(-3388, 1442), (-3350, 1428), (-3322, 1418)], 2.2),  # w167324487 / w239560089 faces
    ([(-3262, 1428), (-3244, 1432)], 1.8),           # w239560283 yard
]
PATHS = [
    ([(-3394, 1459), (-3380, 1466), (-3362, 1472), (-3344, 1478)], 1.5),   # road bend -> field south
    ([(-3308, 1426), (-3300, 1434), (-3290, 1442), (-3280, 1450)], 1.4),   # loop -> between the halls
    ([(-3245, 1431), (-3236, 1428), (-3227, 1424), (-3222, 1418)], 1.5),   # loop -> shop door
]


def _hs(cell):
    bx = D.cells[cell]["bounds"]
    near = shapely.box(*bx).buffer(40)
    return [b.poly() for b in D.buildings if b.poly().intersects(near)]


def _free(x, y, hs, pad=.5):
    if R.in_lane(x, y, pad):
        return False
    p = Point(x, y)
    return not any(g.buffer(-.3).contains(p) for g in hs)


def build(cell, m, lod):
    if lod > 0:
        return
    bx = shapely.box(*D.cells[cell]["bounds"])
    for pts, w in GRAVEL:
        m.drape("gravel", LineString(pts).buffer(w, cap_style=2, join_style=2).intersection(bx), .07, 2, "#a89a83")
    for pts, w in PATHS:
        m.drape("soil", LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(bx), .07, 3, "#b6c8d8")
    # concrete apron in front of the shop (south-west face)
    m.drape("paving", LineString([(-3231.5, 1404.1), (-3222.4, 1398.5)]).buffer(2.0, cap_style=2).intersection(bx), .13, 2, "#c8c4ba")


def place(cell):
    out = []
    hs = _hs(cell)
    r = rng(cell, "place")
    # waste containers and bags at the hall corners
    for name, x, y, rot in [
        ("furniture/container", -3388, 1452, 15),
        ("furniture/container_green", -3382, 1452, 12),
        ("furniture/trashbag", -3378, 1453, 0),
        ("furniture/container", -3258, 1431, -8),
        ("furniture/trashbag", -3255, 1432, 0),
    ]:
        if _free(x, y, hs, .5):
            out.append((name, x, y, ground(x, y) + .07, rot, 1.0))
    # shop front: bollards, bin, bikes
    for name, x, y, rot in [
        ("furniture/bollard", -3228, 1404, 0),
        ("furniture/bollard", -3225, 1403, 0),
        ("furniture/bollard", -3222, 1402, 0),
        ("furniture/bin_steel", -3219, 1405, 0),
        ("furniture/bike_rack", -3218, 1409, 80),
    ]:
        if _free(x, y, hs, .4):
            out.append((name, x, y, ground(x, y) + .13, rot, 1.0))
    # yard lighting along the driveway loop
    for x, y in [(-3332, 1420), (-3300, 1424), (-3287, 1421), (-3262, 1418), (-3240, 1432), (-3390, 1455)]:
        if _free(x, y, hs, .6):
            out.append(("lights/lamp_park", x, y, ground(x, y), r.uniform(0, 360), 1.0))
    # work vans nose-in at the halls
    for name, x, y, rot in [
        ("vehicles/ducato", -3360, 1452, 200),
        ("vehicles/minivan", -3352, 1453, 202),
        ("vehicles/ducato", -3252, 1430, 190),
        ("vehicles/hatch", -3226, 1406, 110),
    ]:
        if _free(x, y, hs, .5):
            out.append((name, x, y, ground(x, y) + .02, rot, 1.0))
    return out