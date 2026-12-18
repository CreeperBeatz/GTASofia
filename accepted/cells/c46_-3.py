"""c46_-3 - Mladost 1 south-east: the blind side of the big slabs.

The map already gives the streets, the playground surface and the trees; what is
missing here is the life between the blocks: slab connectors across the grass,
the transformer hut every panel estate has, benches on the footpaths and the
bins/containers by the garbage corners.  Nothing new is invented: the paths
follow the gaps between the buildings, the hut stands on the grass strip east
of бл.9, the play equipment sits on the mapped playground.
"""
import math
import shapely
from shapely.geometry import LineString, Point

from ks import D, ground, rng, surfaces


def _strip(m, pts, width, dz, step=2.0, mat="paving"):
    """One footpath: a draped slab band along a polyline (never over a lane)."""
    g = LineString(pts).buffer(width / 2, cap_style=2, join_style=2)
    m.drape(mat, g, dz, step)


def _hut(m, x, y, r):
    """KTP transformer hut: concrete box, steel door, low roof, vent."""
    z = ground(x, y)
    m.box("concrete", (x, y, z + 1.15), (2.6, 1.8, 2.7))
    m.box("concrete", (x, y, z + 2.56), (2.8, 2.0, 0.14))
    m.quad("metal_dark", (x - 0.45, y - 0.92, z + 0.05), (x + 0.45, y - 0.92, z + 0.05),
           (x + 0.45, y - 0.92, z + 1.95), (x - 0.45, y - 0.92, z + 1.95))
    m.tube("metal", [(x + 0.9, y + 0.5, z + 2.62), (x + 0.9, y + 0.5, z + 3.1)], 0.05, sides=6)


def build(cell, m, lod):
    r = rng(cell, "cells")
    if lod == 0:
        # slab connectors across the courtyard grass (dz 0.09: above the grass drape, below the check band)
        _strip(m, [(7517, -2168), (7505, -2155), (7490, -2150), (7486, -2152), (7483, -2156)], 1.8, 0.09)
        _strip(m, [(7490, -2150), (7492, -2138), (7493, -2128)], 1.8, 0.09)
        _strip(m, [(7483, -2156), (7464, -2160), (7464, -2138), (7461, -2128)], 1.6, 0.09)
        _strip(m, [(7552, -2191), (7553, -2175), (7552, -2162)], 2.0, 0.09)
        # concrete pads under the two garbage corners
        for (cx, cy) in ((7464, -2160), (7462, -2158)):
            m.drape("concrete", shapely.box(cx - 1.6, cy - 1.1, cx + 1.6, cy + 1.1), 0.10, 1.0)
        _hut(m, 7536, -2116, r)
    else:
        _hut(m, 7536, -2116, r)


def place(cell):
    g = ground
    # benches on the connectors and by the playground
    yield "furniture/bench", 7500, -2152, g(7500, -2152) + 0.13, 18, 1.0
    yield "furniture/bench", 7489, -2145, g(7489, -2145) + 0.13, -35, 1.0
    yield "furniture/bench_iron", 7549, -2188, g(7549, -2188) + 0.13, 90, 1.0
    yield "furniture/bench", 7545, -2117, g(7545, -2117), 250, 1.0
    # garbage corners: containers on their pads
    yield "furniture/container", 7464, -2160, g(7464, -2160) + 0.10, 12, 1.0
    yield "furniture/container_green", 7462, -2158, g(7462, -2158) + 0.10, 12, 1.0
    # playground and picnic corner
    yield "furniture/picnic_table", 7548, -2190, g(7548, -2190) + 0.13, 20, 1.0
    yield "furniture/slide", 7551, -2192, g(7551, -2192), 140, 1.0
    yield "furniture/swing", 7554, -2194, g(7554, -2194), 140, 1.0
    # a few shrubs to soften the hut and the connectors
    yield "trees/shrub", 7538, -2114, g(7538, -2114), 0, 1.0
    yield "trees/shrub_b", 7543, -2119, g(7543, -2119), 0, 1.0
    yield "trees/shrub", 7467, -2162, g(7467, -2162), 0, 1.0