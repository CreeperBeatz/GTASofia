"""Cell c00_-4 hand details: the kindergarten yard gets a small playground
(slide, swing, climbing frame on the paved yard) and the residence laundry gets
its waste corner (two grey containers + bags) on the paved service yard.

Everything else in this cell (fences, gates, the bus-side bins) is built by the
automatic ground/props modules; this file adds only what no map data carries.
"""
import math
from shapely.geometry import Point
from ks import D, ground, rng, surfaces


def build(cell, m, lod):
    pass  # nothing hand-built in this cell; the props below carry the detail


def place(cell):
    r = rng(-1730, -2219, "yard4")
    yd = ground(-1730, -2219)          # yard ground, all playground spots ~equal
    # ---- kindergarten playground (yard to the south of w484823778)
    for name, x, y, rot in (("slide", -1736, -2218, 95),
                            ("swing", -1730, -2219.5, 78),
                            ("climbing_frame", -1722.5, -2221, 8)):
        yield "furniture/" + name, x, y, ground(x, y) + .06, rot + r.uniform(-8, 8), 1.0

    # ---- waste corner of the residence laundry (w484823856), on path_paved
    wp = ground(-1688, -2245) + .13     # paved yard height
    ang = 352 + r.uniform(-5, 5)        # along the service road (E-W here)
    yield "furniture/container", -1688.3, -2244.3, wp, ang, 1.0
    yield "furniture/container", -1686.6, -2245.7, wp, ang + r.uniform(-6, 6), 1.0
    for i in range(2):                  # bags that did not fit in
        x = -1689.6 + i * 2.1
        y = -2246.1 + i * 2.0
        yield "furniture/trashbag", x, y, ground(x, y) + .13, r.uniform(0, 360), r.uniform(.85, 1.1)