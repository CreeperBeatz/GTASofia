"""c-2_38: the yard of the metro depot "Обеля" and the R&R Техника shop at its south edge.

Shared modules leave empty: a footpath from the shop door to the depot service road,
a bin and a container group by the shop, worn dirt at the houses along the north road.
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
    # R&R Техника: door to the service road on the west
    _path(m, [(-2146.0, 6004.0), (-2156.0, 6002.5), (-2164.0, 6001.5)])
    # houses along the north road
    _path(m, [(-2051.0, 6152.0), (-2049.0, 6142.0)], w=.9)
    _path(m, [(-2138.0, 6178.0), (-2136.0, 6168.0)], w=.9)


def place(cell):
    r = rng(cell, "furniture")
    yield "furniture/bin_steel", -2157.0, 6004.0, ground(-2157.0, 6004.0), r.uniform(0, 360), 1.0
    for k in range(2):
        yield "furniture/container", -2168.0 + k * 2.6, 6006.0, ground(-2168.0, 6006.0), 60.0, 1.0