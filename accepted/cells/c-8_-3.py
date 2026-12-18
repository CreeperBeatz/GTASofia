"""Hand-made details of cell c-8_-3 (Gardena Glava West): clothes lines in the Войнягово
front yards, small soil/vegetable patches, and street furniture (benches, bins, postbox,
hydrant, container with trash bags by the construction site).

Nothing here is mapped; everything is placed by hand from the survey photos: the mahane
yards have laundry lines and small vegetable patches, the unfinished house at (-3364,-2094)
gets a waste container with bags, and the street gets a postbox with a bin and a cabinet.
The east strip of Петко войвода stays clear: its pavement is used for parking.
"""
import math
import numpy as np
import shapely
from ks import ground, rng

# ---------------------------------------------------------------- clothes lines (south side of Войнягово)
LINE_Y = -2184.6                       # front yards between house wall and pavement fence
LINES = [(-3319.0, -3310.5), (-3327.5, -3319.5), (-3337.0, -3328.5)]
POLE_H = 2.05                          # wooden poles
SAG = 0.22                             # wire sag in the middle
CLOTH = [("#b9c4cc", 0.30), ("#c9b795", 0.45), ("#8f9aa5", 0.25)]   # shirts/sheets, muted

# ---------------------------------------------------------------- small garden patches (x, y, w, h, material)
PATCHES = [(-3323.0, -2184.8, 3.0, 1.8, "soil"), (-3331.0, -2185.0, 2.4, 1.6, "soil"),
           (-3315.5, -2184.6, 2.0, 1.4, "grass_dry")]

# ---------------------------------------------------------------- placed street furniture
# (name, x, y, rot, dz-on-ground class): pavement +0.13, grass/yard +0.06
SPOTS = [("furniture/postbox", -3279.0, -2115.5, 90, 0.06),
         ("furniture/bin_steel", -3279.9, -2116.3, 0, 0.06),
         ("furniture/cabinet", -3370.0, -2054.0, 90, 0.06),
         ("furniture/hydrant", -3243.5, -2137.5, 0, 0.06),
         ("furniture/container", -3362.0, -2103.0, 20, 0.06),
         ("furniture/trashbag", -3364.5, -2101.3, 0, 0.06),
         ("furniture/trashbag", -3363.4, -2102.6, 40, 0.06),
         ("furniture/trashbag", -3365.6, -2102.1, 10, 0.06)]


def _pole(m, x, y, z, h, r=.06):
    m.tube("wood", [[x, y, z - .1], [x, y, z + h]], r, 6)


def _line(m, x0, x1, y, z, lod):
    """Two poles + two sagging wires; on the middle line a few pieces of laundry."""
    xm = (x0 + x1) / 2
    for x in (x0, x1):
        _pole(m, x, y, z, POLE_H)
    seg = 2 if lod == 0 else 1
    for dz, r in ((POLE_H - .05, .014), (POLE_H - .45, .014)):
        pts = [[x0, y, z + dz], [xm, y, z + dz - SAG], [x1, y, z + dz - .02]] if seg == 2 else \
              [[x0, y, z + dz], [x1, y, z + dz]]
        m.tube("rail", pts, r, 4)
    if lod == 0:                                        # laundry on the upper wire
        for i, (col, wd) in enumerate(CLOTH):
            u = x0 + (x1 - x0) * (.3 + .2 * i)
            zz = z + POLE_H - .05 - SAG * (1 - abs(2 * (u - xm) / (x1 - x0)))
            m.quad("fabric", [u - wd / 2, y - .02, zz], [u + wd / 2, y - .02, zz],
                   [u + wd / 2, y - .02, zz - .62], [u - wd / 2, y - .02, zz - .62], color=col)


def build(cell, m, lod):
    for x0, x1 in LINES:
        z = ground((x0 + x1) / 2, LINE_Y)
        _line(m, x0, x1, LINE_Y, z, lod)
    for x, y, w, h, mat in PATCHES:
        m.drape(mat, shapely.geometry.box(x - w / 2, y - h / 2, x + w / 2, y + h / 2), .03, 2)


def place(cell):
    for name, x, y, rot, dz in SPOTS:
        yield name, x, y, ground(x, y) + dz, rot, 1.0