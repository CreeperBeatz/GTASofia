"""c18_19: Krasno Selo old town / Centre edge — low pre-war houses in tight blocks.

Narrow yards between the houses: bare-earth plots, a few grass garden patches,
worn footpaths from gate to gate, small vegetable plots by the grass. This
module lays those worn paths, gravels two yard gates, adds four small garden
plots, and places the benches/bins the map has no points for (two pavement
corners near the tram loop, one by Strandja street).
"""
import math
from shapely.geometry import Point
from ks import ground, rng
from props.furniture import _Site


def _track(m, pts, w=1.5, dz=.09, color="#b9c2cb"):
    """A worn dirt footpath following the terrain (above the yard patches, <= .06)."""
    m.ribbon("soil", pts, w, lambda xs, ys: ground(xs, ys) + dz, color)


def _plot(m, x, y, rot, w=2.6, d=1.8):
    """A small raised vegetable plot: worn-earth ridge with tilled soil inside."""
    z = float(ground(x, y))
    m.box("soil", (x, y, z + .11), (w + .3, d + .3, .22), rot, "#b9c2cb")
    m.box("soil", (x, y, z + .10), (w, d, .20), rot, "#aab6c2")


def build(cell, m, lod):
    r = rng(cell, "cells")
    # ---- west block yards: worn path north-south through the bare plots
    _track(m, [(1820, 2226), (1830, 2240), (1836, 2256), (1834, 2272), (1830, 2284)], 1.5)
    _track(m, [(1822, 2232), (1832, 2234), (1842, 2238)], 1.3, color="#b3bcc6")   # spur east
    # ---- east block: two short worn paths in the open yard pockets
    _track(m, [(1916, 2252), (1924, 2258), (1932, 2262)], 1.5)
    _track(m, [(1916, 2214), (1908, 2214), (1904, 2216)], 1.3, color="#b3bcc6")
    if lod == 0:
        # gravel at the two most-used yard gates
        for x, y in [(1836, 2245), (1924, 2258)]:
            m.drape("gravel", Point(x, y).buffer(1.8, 8), .10, 2.0)
        # small vegetable plots in the grass patch by the west yards
        for x, y, rot in [(1820, 2276, 5), (1828, 2279, -8), (1837, 2276, 12), (1845, 2280, -4)]:
            _plot(m, x, y, rot + r.uniform(-6, 6))


def place(cell):
    S = _Site(cell)
    def z(x, y):
        return S.z(x, y, S.cls(x, y))

    # ---- pavement corner by the tram loop (near the mapped bike parking)
    x, y = 1916.0, 2291.3
    yield "furniture/bench", x, y, z(x, y), S.face(x, y), 1.0
    yield "furniture/bin_steel", x + 1.7, y + .1, z(x + 1.7, y + .1), 0, 1.0
    # ---- pavement corner at the waste-point end of the street
    x, y = 1951.0, 2305.2
    yield "furniture/bench_iron", x, y, z(x, y), S.face(x, y), 1.0
    yield "furniture/bin_steel", x + 1.6, y - .1, z(x + 1.6, y - .1), 180, 1.0
    # ---- Strandja street: bench on the pavement by the corner house
    x, y = 1868.0, 2233.3
    yield "furniture/bench", x, y, z(x, y), S.face(x, y), 1.0