"""c10_05 hand-made details: worn paths in the panel-block courtyards and the wood.

Sofia courtyards grow their own paths where people actually walk: bare soil between
the stairs and the bins, a worn line through the wood to the memorial, short links
from the pavement to the two playgrounds. Nothing new is invented on the streets.
"""
import math
import numpy as np
from shapely.geometry import Point, LineString
from ks import Mesh, D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c10_05"
BOX = (200, -600, 400, -400)

SOIL_DZ = .025          # worn earth a hair above the grass
LEAF_DZ = .03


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
    # ---- courtyard: from the paved walk past the bins to the playground and the grass
    _path(m, [(312, -486), (296, -497), (283, -506), (272, -492), (268, -478), (269, -468)], 1.4, "soil", SOIL_DZ, "#8a7355")
    # ---- short spur from the walk to the rubbish pens by бл. 20
    _path(m, [(305, -482), (318, -476), (326, -470)], 1.2, "soil", SOIL_DZ, "#8a7355")
    # ---- worn line through the west wood: pavement -> clearing -> memorial
    _path(m, [(243, -524), (248, -540), (250, -554), (244, -566), (238, -574)], 1.5, "leaves_ground", LEAF_DZ, "#b3a888")
    _path(m, [(242, -505), (238, -493), (237, -484)], 1.3, "soil", SOIL_DZ, "#8a7355")
    # ---- link between the two grass courts north of бл. 18/20
    _path(m, [(356, -411), (366, -413), (376, -414)], 1.3, "soil", SOIL_DZ, "#8a7355")
    # ---- wood edge path east, towards бл. 34 yard
    _path(m, [(350, -538), (338, -527), (330, -516)], 1.4, "leaves_ground", LEAF_DZ, "#b3a888")


def place(cell):
    g = lambda x, y: ground(x, y) + .06
    # benches: one by each playground, one in the wood clearing
    for x, y, tx, ty in [(278, -511, 281, -508), (205, -551, 202, -554), (253, -549, 250, -554)]:
        if not _ok(x, y): continue
        rot = math.degrees(math.atan2(ty - y, tx - x))
        yield "furniture/bench", x, y, g(x, y), rot, .95
    # a bin and a recycling bell where the worn path meets the rubbish pens
    if _ok(324, -472, .2): yield "furniture/bin_steel", 324, -472, ground(324, -472) + .06, 0.0, 1.0
    if _ok(268, -465, .2): yield "furniture/bell_green", 268, -465, ground(268, -465) + .06, 30.0, 1.0