"""c20_25: the 1960-70s estate south of бул. Христо Ботев - long panel blocks (Struma, Kavala,
Софроний Врачански side) around shared courtyards of grass, trees and worn dirt paths.

No extra geometry (the courtyards, paths and hedges are already drawn by the ground modules);
this file adds only the estate furniture the map data lacks: benches at the block entrances and
by the paths, bike racks under the windows of the ground floors, and bins where the containers
stand. Nothing in a traffic lane, nothing inside a building.
"""
from ks import D, ground, rng


def build(cell, m, lod):
    """No extra geometry; the courtyards, paths and hedges come from the ground modules."""


def place(cell):
    r = rng(cell, "place")
    items = [
        # courtyard of the long slabs between Странджа and Клокотница
        ("furniture/bench_iron", 2290.0, 3468.0, .06, 200),
        ("furniture/bench", 2264.0, 3462.0, .06, 20),
        ("furniture/bin_steel", 2266.0, 3460.0, .06, 0),
        ("furniture/bike_rack", 2256.0, 3438.0, .06, 0),
        # courtyard between the Kavala slabs and Струma
        ("furniture/bench", 2300.0, 3530.0, .06, 320),
        ("furniture/bench_iron", 2294.0, 3542.0, .06, 140),
        ("furniture/bike_rack", 2288.0, 3524.0, .06, 90),
        ("furniture/bin_steel", 2298.0, 3536.0, .06, 0),
        # north-west corner by Охрид / Клокотница
        ("furniture/bench", 2240.0, 3420.0, .06, 60),
        ("furniture/bench_iron", 2247.0, 3428.0, .06, 90),
        ("furniture/bin_steel", 2238.0, 3424.0, .06, 0),
        # yard by Софроний Врачански
        ("furniture/bench", 2268.0, 3548.0, .06, 250),
        ("furniture/bench_iron", 2222.0, 3552.0, .06, 80),
        # east green strip along the paved path to the Кавала shops
        ("furniture/bench_iron", 2350.0, 3478.0, .06, 170),
        ("furniture/bench", 2366.0, 3488.0, .06, 200),
        ("furniture/bike_rack", 2372.0, 3478.0, .13, 90),
        ("furniture/bin_steel", 2370.0, 3482.0, .06, 0),
    ]
    for name, x, y, dz, rot in items:
        yield name, x, y, ground(x, y) + dz, rot + r.uniform(-4, 4), 1.0