"""c19_-4 hand-made details: furniture at the kiosk, the supermarket front and the parking.

Todor Kabiletkov's south side here is a retail strip: the old kiosk, the supermarket with
its ATM and parcel locker, and the parking behind. Benches, bins and bike racks go on the
pavement where people wait; worn soil links cross the grass to the parking rows.
"""
import math
from shapely.geometry import Point, LineString
from ks import Mesh, D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c19_-4"
BOX = (2000, -2400, 2200, -2200)

SOIL_DZ, GRAVEL_DZ = .025, .03


def _poly(pts, w):
    return LineString(pts).buffer(w / 2, cap_style=2, join_style=2)


def _ok(x, y, margin=.4):
    if not (BOX[0] + 1 < x < BOX[2] - 1 and BOX[1] + 1 < y < BOX[3] - 1): return False
    if R.in_lane(x, y): return False
    for b in D.in_cell("buildings", CELL):
        if b.poly().buffer(margin).contains(Point(x, y)): return False
    return True


def _path(m, pts, w, mat, dz, color=None):
    m.drape(mat, _poly(pts, w), dz, step=3.0, color=color)


def build(cell, m, lod):
    # worn soil links from the residential street to the parking rows and the kiosk
    _path(m, [(2040, -2352), (2046, -2344), (2052, -2336)], 1.2, "soil", SOIL_DZ, "#8a7355")
    _path(m, [(2090, -2362), (2084, -2352), (2078, -2342)], 1.2, "soil", SOIL_DZ, "#8a7355")
    # gravel pad in front of the kiosk
    if not lod:
        _path(m, [(2024, -2322), (2027, -2321)], 2.0, "gravel", GRAVEL_DZ, "#d8cfb4")


def place(cell):
    g = lambda x, y: ground(x, y) + .13
    # kiosk corner: bench and bin
    for name, x, y, rot in [("furniture/bench", 2027, -2320, -90), ("furniture/bin_steel", 2029, -2321, 0)]:
        x, y = R.push_out(x, y) or (None, None)
        if x and _ok(x, y):
            yield name, x, y, ground(x, y) + .06, rot, 1.0
    # supermarket front: bins, bike rack, a bench for the parcel-locker queue
    for name, x, y, rot in [("furniture/bin_steel", 2136, -2310, 0), ("furniture/bin_steel", 2148, -2310, 0),
                            ("furniture/bike_rack", 2142, -2311, 0), ("furniture/bench", 2155, -2310, -90),
                            ("furniture/bench", 2060, -2312, -90), ("furniture/bin_steel", 2066, -2312, 0)]:
        x, y = R.push_out(x, y) or (None, None)
        if x and _ok(x, y):
            yield name, x, y, g(x, y), rot, 1.0