"""c36_08 - Geo Milev north: worn soil trails between the towers and the wood, benches and bins.

The two long towers (бл.103/104) and the 15-storey tower leave bare soil between them and
the wooded slope; residents have worn shortcuts there. Drawn as thin soil ribbons, slightly
above the terrain, plus the few benches the wood gets.
"""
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
    # worn loop through the wood east of the towers: benches and a bike rack sit on it
    m.ribbon("soil", [(5560, 50), (5548, 62), (5532, 62), (5532, 50), (5528, 46)], 1.8, soil)
    # short trail from the 15-storey tower south edge down toward the wood
    m.ribbon("soil", [(5496, 116), (5494, 118), (5494, 132)], 1.6, soil)


def place(cell):
    sf = surfaces(cell)
    for name, x, y, rot in (
        ("furniture/bench", 5535, 64, 270),
        ("furniture/bench", 5545, 52, 0),
        ("furniture/bench", 5544, 157, 0),
        ("furniture/bin_steel", 5540, 58, 0),
        ("furniture/bin_steel", 5516, 155, 0),
        ("furniture/bike_rack", 5530, 66, 0),
    ):
        yield name, x, y, _surface_z(sf, x, y), rot, 1.0