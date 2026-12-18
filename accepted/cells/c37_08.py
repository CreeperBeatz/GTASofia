"""c37_08 - Iztok / school 138: paved plaza paths around the memorial, worn trails in the
park to the west, benches, bins, a drinking fountain.

The school yard east of x~5700 gets light paving loops connecting the two memorials and the
football court; the park west of the houses keeps its muddy footpaths as soil ribbons.
"""
import math

import shapely
from shapely.geometry import Point
from ks import ground, surfaces

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}


def _surface_z(sf, x, y):
    """ground height + the dz of whatever surface covers the point (furniture's rule)"""
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt):
            return float(ground(x, y)) + _DZ.get(k, 0.02)
    return float(ground(x, y)) + 0.02


def build(cell, m, lod):
    if lod >= 1:
        return
    pave = lambda xs, ys: ground(xs, ys) + 0.13
    soil = lambda xs, ys: ground(xs, ys) + 0.075

    # school yard: main loop around the memorial court, out to the court and the north gate
    m.ribbon("paving", [(5700, 55), (5724, 54), (5730, 60), (5730, 90), (5730, 86),
                        (5720, 76), (5706, 76), (5702, 80), (5702, 116), (5712, 126),
                        (5720, 128), (5726, 128)], 2.4, pave)
    m.ribbon("paving", [(5702, 116), (5700, 122), (5700, 128), (5702, 131)], 2.0, pave)
    # branch east to the football court
    m.ribbon("paving", [(5730, 60), (5740, 60), (5756, 44), (5770, 44), (5780, 34)], 2.0, pave)
    # memorial roundel in the middle of the loop
    ring = [(5713 + 3.0 * math.cos(t), 67 + 3.0 * math.sin(t)) for t in
            [i * math.pi / 8 for i in range(16)]]
    m.polygon("paving", ring, ground(5713, 67) + 0.13)

    # park west of the houses: worn footpaths
    m.ribbon("soil", [(5630, 90), (5630, 114), (5636, 121), (5644, 130)], 1.8, soil)
    m.ribbon("soil", [(5664, 116), (5654, 116), (5646, 108), (5646, 102), (5652, 96),
                      (5660, 96)], 1.6, soil)
    m.ribbon("soil", [(5612, 140), (5612, 136), (5624, 124)], 1.6, soil)
    m.ribbon("soil", [(5630, 38), (5631, 42), (5632, 44)], 1.6, soil)


def place(cell):
    sf = surfaces(cell)
    for name, x, y, rot in (
        ("furniture/bench", 5724, 60, 90),
        ("furniture/bench", 5724, 80, 0),
        ("furniture/bench", 5708, 67, 0),
        ("furniture/bench", 5708, 120, 0),
        ("furniture/bench", 5631, 130, 270),
        ("furniture/bench", 5645, 130, 180),
        ("furniture/bench", 5629, 106, 0),
        ("furniture/bench", 5633, 45, 270),
        ("furniture/bin_steel", 5637, 127, 0),
        ("furniture/bin_steel", 5666, 108, 0),
        ("furniture/bike_rack", 5727, 92, 0),
        ("furniture/drinking_fountain", 5733, 89, 0),
        ("furniture/container", 5610, 142, 20),
    ):
        yield name, x, y, _surface_z(sf, x, y), rot, 1.0