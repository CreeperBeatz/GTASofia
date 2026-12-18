"""c36_07 - Geo Milev south: worn soil paths around the playground and the southern park,
memorial roundel at "Методи Попов", picnic tables, benches.

The playground and the park south of the houses are crossed by service roads, so the paths
only run along their edges - verified clear of every carriageway lane.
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
    soil = lambda xs, ys: ground(xs, ys) + 0.075

    # P1: from the playground's south-west corner around the park to the south edge
    m.ribbon("soil", [(5478, -112), (5476, -124), (5474, -132), (5468, -140),
                      (5458, -147), (5446, -150), (5434, -153), (5430, -160),
                      (5436, -168), (5446, -174), (5450, -180)], 1.8, soil)
    # P2: north along the playground's east side to the bus stop area
    m.ribbon("soil", [(5488, -64), (5488, -34), (5492, -30), (5492, -12), (5488, -8)],
             1.8, soil)
    # spur into the playground, ending at the bin
    m.ribbon("soil", [(5528, -96), (5524, -96), (5508, -80), (5512, -82)], 1.6, soil)
    # short trail in the north-east corner
    m.ribbon("soil", [(5556, -150), (5556, -162), (5554, -166)], 1.6, soil)
    # memorial roundel "Методи Попов"
    ring = [(5408 + 2.2 * math.cos(t), -51 + 2.2 * math.sin(t)) for t in
            [i * math.pi / 8 for i in range(16)]]
    m.polygon("paving", ring, ground(5408, -51) + 0.13)


def place(cell):
    sf = surfaces(cell)
    for name, x, y, rot in (
        ("furniture/bench", 5490, -96, 0),
        ("furniture/bench", 5524, -96, 180),
        ("furniture/bench", 5507, -79, 270),
        ("furniture/bench", 5485, -22, 270),
        ("furniture/bench", 5480, -60, 0),
        ("furniture/bench", 5472, -116, 0),
        ("furniture/bench", 5557, -155, 0),
        ("furniture/bench", 5411.5, -51, 0),
        ("furniture/bench", 5565, -84, 0),
        ("furniture/bin_steel", 5515, -84, 0),
        ("furniture/picnic_table", 5462, -30, 30),
        ("furniture/picnic_table", 5452, -147, 330),
    ):
        yield name, x, y, _surface_z(sf, x, y), rot, 1.0