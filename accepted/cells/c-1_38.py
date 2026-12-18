"""c-1_38: the metro depot "Обеля" workshop hall and the last village houses of Obelya
to its north-east.

Shared modules leave empty: worn paths from the house doors to the depot service road,
a bench and bins by the houses, a transformer cabinet by the hall.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box, Mesh, Wall
from ks import roads as R

PATH_W = 1.0
PATH_DZ = .085


def _path(m, pts, w=PATH_W, mat="soil", dz=PATH_DZ):
    m.ribbon(mat, pts, w, lambda xs, ys: ground(xs, ys) + dz)


def build(cell, m, lod):
    if lod: return
    # house m1811026081: door side to the depot service road
    _path(m, [(-1889.0, 6077.0), (-1897.0, 6070.0), (-1906.0, 6062.0)])
    # the two little houses at the west edge
    _path(m, [(-1986.0, 6172.0), (-1984.0, 6160.0), (-1982.0, 6148.0)], w=.9)
    _path(m, [(-1998.0, 6099.0), (-1994.0, 6093.0)], w=.9)


def place(cell):
    r = rng(cell, "furniture")
    for x, y in [(-1878.0, 6186.0)]:
        yield "furniture/bench", x, y, ground(x, y), 20.0 + r.uniform(-5, 5), 1.0
    for x, y in [(-1884.0, 6064.0), (-1985.0, 6172.0)]:
        yield "furniture/bin_steel", x, y, ground(x, y), r.uniform(0, 360), 1.0
    # electric cabinet by the hall wall
    yield "furniture/cabinet", -1946.0, 6094.0, ground(-1946.0, 6094.0), 200.0, 1.0