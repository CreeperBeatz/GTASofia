"""c46_-2 - Hermes Park side: the 54B commercial slab, the fast-food house and
the small utilities along the park.

Adds: parasols and picnic tables on the fast-food terrace strip, benches, bins
and a bike rack in the 54B yard, and a bench/bin/shrub set at the "Хермес парк"
bus stop.  The kiosk and the garages keep their mapped archetypes; nothing here
moves a real object.
"""
from ks import D, ground, rng, surfaces


def _parasol(m, x, y, r):
    """Terrace parasol: steel pole + fabric cone.  Stands on the paved strip
    south of the fast-food house, never in its drive-through lane."""
    z = ground(x, y)
    m.tube("metal", [(x, y, z + 0.05), (x, y, z + 2.45)], 0.035, sides=6)
    m.revolve("fabric", [(0.02, 2.5), (0.06, 2.42), (1.35, 2.02), (1.4, 1.96)], (x, y, z), sides=10)
    m.box("concrete", (x, y, z + 0.06), (0.4, 0.4, 0.12))


def build(cell, m, lod):
    r = rng(cell, "cells")
    if lod == 0:
        _parasol(m, 7436, -1907, r)
        _parasol(m, 7433, -1909, r)


def place(cell):
    g = ground
    # fast-food terrace: picnic tables under the parasols
    yield "furniture/picnic_table", 7437, -1909, g(7437, -1909), 15, 1.0
    yield "furniture/picnic_table", 7434, -1906, g(7434, -1906), 15, 1.0
    # 54B yard: seating corner
    yield "furniture/bench", 7410, -1970, g(7410, -1970) + 0.13, 60, 1.0
    yield "furniture/bin_steel", 7412, -1970, g(7412, -1970), 0, 1.0
    yield "furniture/picnic_table", 7409, -1972, g(7409, -1972), 60, 1.0
    yield "furniture/bike_rack", 7408, -1968, g(7408, -1968), 60, 1.0
    # "Хермес парк" bus stop
    yield "furniture/bench", 7580, -1944, g(7580, -1944) + 0.13, 90, 1.0
    yield "furniture/bin_steel", 7578, -1942, g(7578, -1942), 0, 1.0
    yield "trees/shrub", 7578, -1946, g(7578, -1946), 0, 1.0