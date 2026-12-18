"""c19_-5 hand-made details: worn village paths, the childcare yard apron, a small playground.

The old neighbourhood between Емилиян Станев and Ген. Иван Колев is still half village:
grass yards, no pavements in places, people cut their own lines from the road to the door.
This file lays a few worn soil links, a gravel apron behind the childcare house and puts
the playground and a bin where the village actually uses them.
"""
import math
from shapely.geometry import Point, LineString
from ks import Mesh, D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c19_-5"
BOX = (2000, -2600, 2200, -2400)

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
    # worn line from the Станев street down to the old houses on the west side
    _path(m, [(2024, -2497), (2018, -2506), (2012, -2516), (2008, -2526)], 1.2, "soil", SOIL_DZ, "#8a7355")
    # worn line from the Колев street to the yards on the east
    _path(m, [(2122, -2492), (2128, -2496), (2134, -2500)], 1.2, "soil", SOIL_DZ, "#8a7355")
    # worn link between the two village streets, past the garages
    _path(m, [(2109, -2560), (2104, -2548), (2100, -2536)], 1.1, "soil", SOIL_DZ, "#8a7355")
    # gravel apron on the open yard east of the childcare house
    if not lod:
        _path(m, [(2144, -2494), (2150, -2497), (2155, -2500)], 2.2, "gravel", GRAVEL_DZ, "#d8cfb4")


def place(cell):
    g = lambda x, y: ground(x, y) + .06
    # playground in the open yard east of the childcare house
    for name, x, y, rot in [("furniture/swing", 2147, -2497, 20), ("furniture/slide", 2151, -2500, -35)]:
        x, y = R.push_out(x, y) or (None, None)
        if x and _ok(x, y, .8):
            yield name, x, y, g(x, y), rot, 1.0
    for name, x, y, rot in [("furniture/bench", 2143, -2494, 60), ("furniture/bin_steel", 2141, -2499, 0),
                            ("furniture/bin_steel", 2126, -2479, 0), ("furniture/postbox", 2106, -2562, 90),
                            ("furniture/bench", 2104, -2544, -80)]:
        x, y = R.push_out(x, y) or (None, None)
        if x and _ok(x, y):
            yield name, x, y, g(x, y), rot, 1.0