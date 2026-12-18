"""c51_13: roadside business by the tangenta - two light-grey canopy decks over
the customer parking, and the field track that leads up to them from the south.

The canopy decks and the parked cars come from the utility archetype and the
generic parking; this file adds the ground-level tidiness: dry-grass verge
patches along the track, shrubs at its edges, bins under the canopy ends and a
work van or two behind the parking.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng

DRY = "#b7ac8e"


def _patch(m, cx, cy, rad, r, lod):
    """One irregular dry-grass patch on the terrain."""
    if lod > 1: return
    pts = []
    for a in np.linspace(0, 2 * math.pi, 9, endpoint=False):
        rr = rad * r.uniform(.6, 1.15)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    m.drape("grass_dry", Polygon(pts), .09, 2.0 if lod == 0 else 6.0, color="#d9cba8")


def build(cell, m, lod):
    r = rng(cell, "roadside")
    # dry-grass verge along the field track that climbs from the south-west
    for cx, cy, rad in ((8418, 1028, 7), (8436, 1052, 9), (8452, 1078, 8), (8466, 1096, 6), (8444, 1040, 5)):
        _patch(m, cx, cy, rad, r, lod)
    if lod == 0:
        # a couple of bins at the ends of the strip canopy, just clear of its footprint
        for x, y in ((8468, 1162.5), (8524, 1193)):
            zb = ground(x, y)
            m.box("metal_dark", (x, y, zb + .36), (.55, .55, .72), color="#5d6a63")
            m.box("metal", (x, y, zb + .76), (.6, .6, .06), color="#77807c")
            m.box("plastic", (x + .5, y + .1, zb + .25), (.4, .35, .5), rot=r.uniform(0, 90), color="#8d8a80")


def place(cell):
    r = rng(cell, "props")
    G = ground
    for name, x, y in (("trees/shrub", 8424, 1038), ("trees/shrub", 8447, 1062), ("trees/shrub", 8461, 1081),
                       ("trees/shrub", 8471, 1090), ("trees/shrub", 8433, 1046)):
        yield name, x, y, G(x, y), r.uniform(0, 360), r.uniform(.7, 1.0)
    yield "furniture/bin_steel", 8530, 1188, G(8530, 1188), 30, 1.0
    yield "vehicles/ducato", 8545, 1180, G(8545, 1180), 30, 1.0
    yield "vehicles/punto", 8558, 1163, G(8558, 1163), 100, 1.0