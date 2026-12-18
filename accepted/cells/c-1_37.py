"""c-1_37: the village edge of Obelya along buł. Панчо Владигеров, the Schwarzmüller hall
and the strip of grass between the boulevards and the metro depot.

What the shared modules leave empty here:
  - the footways people actually take across the grass (crossing -> bus stop -> parking),
  - street furniture at the bus stop "Хит Маркет Люлин" (bench, bins),
  - a waste-container group by the depot parking,
  - worn dirt at the village house doors.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box, Mesh, Wall
from ks import roads as R

# ---- named sizes
PATH_W = 1.1          # worn footpath width (m)
PATH_DZ = .085        # above the terrain: 2.5 cm over the grass (0.06)
BENCH_AT = [(-1863.5, 5896.5, 250.0), (-1857.0, 5899.0, 250.0)]     # x, y, rot at the bus stop
BIN_AT = [(-1859.5, 5889.5), (-1864.5, 5890.5)]
CONTAINERS = (-1872.0, 5952.0)      # by the parking, facing the service road


def _path(m, pts, w=PATH_W, mat="soil", dz=PATH_DZ):
    m.ribbon(mat, pts, w, lambda xs, ys: ground(xs, ys) + dz)


def build(cell, m, lod):
    if lod: return                                  # far away: nothing to see
    # crossing by the 6 Plus shop down to the bus stop
    _path(m, [(-1837.0, 5915.0), (-1848.0, 5906.0), (-1856.0, 5898.0), (-1861.0, 5893.5)])
    # gate at the depot fence, down the grass strip to the bus stop
    _path(m, [(-1870.0, 5993.0), (-1868.0, 5970.0), (-1864.0, 5945.0), (-1862.0, 5920.0), (-1861.5, 5897.0)])
    # village houses: worn dirt at their doors, a few metres towards the road
    for x, y, a in [(-1932.0, 5850.0, 20.0), (-1989.0, 5823.0, 300.0), (-1828.0, 5898.0, 120.0)]:
        pts = [(x, y), (x + 6 * math.cos(math.radians(a)), y + 6 * math.sin(math.radians(a)))]
        _path(m, pts, w=.9)


def place(cell):
    r = rng(cell, "furniture")
    for x, y, rot in BENCH_AT:
        q = R.push_out(x, y, .4) or (x, y)
        yield "furniture/bench", q[0], q[1], ground(*q), rot + r.uniform(-6, 6), 1.0
    for x, y in BIN_AT:
        q = R.push_out(x, y, .5) or (x, y)
        yield "furniture/bin_steel", q[0], q[1], ground(*q), r.uniform(0, 360), 1.0
    # group of grey containers by the parking, in line with the service road
    x, y = CONTAINERS
    for k in range(2):
        yield "furniture/container", x + k * 2.6, y, ground(x, y), 105.0, 1.0