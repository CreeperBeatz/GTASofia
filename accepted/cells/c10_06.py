"""c10_06 hand-made details: courtyard worn paths, playground links, a low hedge.

The block interiors between Гоце Делчев and Витошка have big shared yards; people
cut their own lines across them. This file lays those lines, a gravel link to the
playgrounds in the south-east corner and benches where the yards meet the paths.
"""
import math
import numpy as np
from shapely.geometry import Point, LineString
from ks import Mesh, D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c10_06"
BOX = (200, -400, 400, -200)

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
    # ---- long worn line through the big west yard, from the north path to the gate
    _path(m, [(262, -320), (252, -302), (243, -282), (238, -262), (236, -240)], 1.4, "soil", SOIL_DZ, "#8a7355")
    # ---- spur from the yard to the parking rows by Хайдушка гора
    _path(m, [(285, -281), (272, -272), (262, -262)], 1.2, "soil", SOIL_DZ, "#8a7355")
    # ---- gravel links to the two south-east playgrounds
    _path(m, [(352, -376), (356, -383), (359, -389)], 1.6, "gravel", GRAVEL_DZ, "#d8cfb4")
    _path(m, [(372, -384), (378, -383), (384, -382)], 1.4, "gravel", GRAVEL_DZ, "#d8cfb4")
    # ---- worn line across the north-east courts between the modern blocks
    _path(m, [(340, -222), (330, -231), (322, -240), (320, -248)], 1.3, "soil", SOIL_DZ, "#8a7355")
    # ---- short path from the west path to the bench row by the school
    _path(m, [(243, -282), (252, -276), (262, -272)], 1.2, "soil", SOIL_DZ, "#8a7355")

    # ---- low stone kerb ring around the bare school yard patch (dz check safe: 0.15 m)
    if not lod:
        for x, y, w, h in [(259.4, -256, 6.0, .3), (290.6, -256, 6.0, .3), (275, -271.7, .3, 6.0), (275, -240.3, .3, 6.0)]:
            if _ok(x, y, .2):
                m.box("kerb", (x, y, ground(x, y) + .09), (w if w > h else h, h if w > h else w, .18), 0.0, color="#b3aa9c", bottom=False)


def place(cell):
    g = lambda x, y: ground(x, y) + .06
    # benches at the south-east playgrounds and in the west yard
    for x, y, tx, ty in [(352, -380, 359, -388), (368, -377, 370, -383), (247, -278, 238, -262), (327, -235, 320, -244)]:
        if not _ok(x, y): continue
        rot = math.degrees(math.atan2(ty - y, tx - x))
        yield "furniture/bench", x, y, g(x, y), rot, .95
    # bins where the worn lines meet the paths
    if _ok(262, -318, .2): yield "furniture/bin_steel", 262, -318, ground(262, -318) + .06, 0.0, 1.0
    if _ok(341, -223, .2): yield "furniture/bell_blue", 341, -223, ground(341, -223) + .06, 20.0, 1.0
    # a few shrubs edging the south-east playground courts
    for x, y in [(347, -372), (352, -371), (365, -371), (371, -373), (358, -394), (366, -393)]:
        if _ok(x, y, .2):
            yield "trees/shrub", x, y, ground(x, y) + .08, rng(x, y, "shrub").uniform(0, 360), rng(x, y, "shrub2").uniform(.9, 1.3)