"""c18_-4 hand-made details: street furniture for the Silver City front and the sports hall.

The new tower on Тодор Каблешков gets its entrance apron and the benches, bins and bike
rack that belong on its pavement; the sports hall behind gets a picnic table in the grass.
Nothing goes into the carriageway or inside a footprint.
"""
import math
from shapely.geometry import Point, LineString
from ks import Mesh, D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c18_-4"
BOX = (1800, -2400, 2000, -2200)

GRAVEL_DZ = .03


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
    # gravel apron in front of the tower entrance, worn link to the sports-hall gate
    if not lod:
        _path(m, [(1958, -2320), (1962, -2322), (1966, -2320)], 2.4, "gravel", GRAVEL_DZ, "#d8cfb4")
    _path(m, [(1962, -2330), (1960, -2345), (1962, -2360), (1966, -2372)], 1.2, "soil", .025, "#8a7355")


def place(cell):
    g = lambda x, y: ground(x, y) + .13
    # benches, bins and bike rack on the pavement in front of the tower
    for name, x, y, rot in [("furniture/bench", 1936, -2311, -90), ("furniture/bench", 1968, -2311, -90),
                            ("furniture/bench", 1992, -2311, -90), ("furniture/bin_steel", 1952, -2312, 0),
                            ("furniture/bin_steel", 1980, -2312, 0), ("furniture/bike_rack", 1926, -2311, 0),
                            ("furniture/bike_rack", 2000, -2311, 0)]:
        x, y = R.push_out(x, y) or (None, None)
        if x and _ok(x, y):
            yield name, x, y, g(x, y), rot, 1.0
    # picnic table and a bench in the grass by the sports hall
    for name, x, y, rot in [("furniture/picnic_table", 1978, -2372, 15), ("furniture/bench", 1976, -2368, 120),
                            ("furniture/bin_steel", 1982, -2368, 0)]:
        x, y = R.push_out(x, y) or (None, None)
        if x and _ok(x, y, .8):
            yield name, x, y, ground(x, y) + .06, rot, 1.0