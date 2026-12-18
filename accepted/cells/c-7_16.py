"""c-7_16: the student dormitory (1996, five floors) at the top of the slope,
with its football pitches to the east and the tree row of the college campus to
the west.  One building, so this cell is mostly ground: paved walks from the
service road to the two stair entrances and along the back, a worn dirt shortcut
to the pitches, benches / bins / bike racks / park lights for the students,
and a few cars parked out of the lanes where dorm students leave them.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as SBox
from ks import D, ground, rng
from ks import roads as R

DORM = "w167324905"

# paved walks: road -> south end, along the back (SW) face, branch to the pitches
PAVED = [
    ([(-3144, 1690), (-3146, 1700), (-3145, 1708)], 2.0),       # road to the south end
    ([(-3145, 1709), (-3152, 1712), (-3160, 1716), (-3166, 1720)], 2.0),  # south end -> back face
    ([(-3166, 1720), (-3168, 1730), (-3169, 1742), (-3168, 1754)], 1.8),  # along the back face
    ([(-3145, 1709), (-3138, 1712), (-3131, 1716)], 1.6),       # south end -> pitch gate
]
DIRT = [
    ([(-3160, 1716), (-3170, 1718), (-3182, 1722), (-3194, 1726)], 1.4),  # worn shortcut to the campus trees
    ([(-3168, 1754), (-3176, 1758), (-3186, 1762)], 1.2),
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
    for pts, w in PAVED:
        m.drape("paving", LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(bx), .13, 2, "#c8c4ba")
    for pts, w in DIRT:
        m.drape("soil", LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(bx), .06, 3, "#b6c8d8")
    # small paved apron at the south-end entrance
    m.drape("paving", SBox(-3149, 1705, -3140, 1712).intersection(bx), .13, 2, "#c8c4ba")


def place(cell):
    out = []
    hs = _hs(cell)
    r = rng(cell, "place")
    # benches and bins along the back face and at the south end
    for name, x, y, rot in [
        ("furniture/bench", -3166, 1724, 250),
        ("furniture/bench", -3168, 1736, 255),
        ("furniture/bench", -3167, 1750, 260),
        ("furniture/bin_steel", -3165, 1718, 0),
        ("furniture/bin_steel", -3147, 1706, 0),
        ("furniture/bike_rack", -3143, 1707, 15),
        ("furniture/bike_rack", -3141, 1704, 20),
    ]:
        if _free(x, y, hs, .4):
            out.append((name, x, y, ground(x, y) + .13, rot, 1.0))
    # park lights: along the road in front and down the back side
    for x, y in [(-3146, 1697), (-3150, 1710), (-3164, 1722), (-3169, 1740), (-3168, 1752), (-3136, 1712)]:
        if _free(x, y, hs, .6):
            out.append(("lights/lamp_park", x, y, ground(x, y), r.uniform(0, 360), 1.0))
    # students' cars, parked on the dirt side of the road, noses out
    for name, x, y, rot in [
        ("vehicles/hatch", -3148, 1694, 200),
        ("vehicles/logan", -3152, 1692, 205),
        ("vehicles/merc", -3156, 1690, 210),
        ("vehicles/wagon", -3163, 1714, 240),
    ]:
        if _free(x, y, hs, .5):
            out.append((name, x, y, ground(x, y) + .02, rot, 1.0))
    return out