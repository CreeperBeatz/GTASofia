"""c23_17: the east half of the Garibaldi square, the Mercado garden and the
street corners around it. Hand-made details: flower planters in the garden;
OSM trees/benches/statues are placed by the generic props, this file adds the
park's own trees, benches turned to the lawn and a bench at the Karadja monument.
"""
import math
import shapely
from ks import ground, surfaces

# flower planters on the lawn of the Mercado garden (east half)
_PLANTERS = [(2806.0, 1926.0), (2818.0, 1944.0), (2808.0, 1952.0), (2832.0, 1968.0)]

# benches on the lawn, turned towards the middle of the garden at (2820,1945)
_BENCHES = [(2812.0, 1930.0, 62.0), (2820.0, 1950.0, 270.0), (2830.0, 1965.0, 243.0), (2826.0, 1920.0, 103.0)]

# trees of the garden's empty east half: name, x, y, scale
_TREES = [("lime", 2816.0, 1935.0, 0.85), ("maple", 2830.0, 1945.0, 0.95), ("chestnut", 2824.0, 1962.0, 0.80),
          ("ash", 2836.0, 1955.0, 0.90), ("lime_b", 2812.0, 1972.0, 0.85)]

# one bench on the pavement by the Stefan Karadja monument (2862.2,1834.2)
_MON_BENCH = (2867.0, 1830.0, 139.0)


def _circ(r, n=12):
    return [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _planter(m, x, y, z):
    m.prism("stone", [(x + px, y + py) for px, py in _circ(0.70, 14)], z, z + 0.45)
    m.prism("soil", [(x + px, y + py) for px, py in _circ(0.60, 14)], z + 0.40, z + 0.46)
    m.revolve("grass", [(0.0, 0.44), (0.50, 0.70), (0.36, 0.95), (0.0, 1.02)], (x, y, z), sides=10, color="#4a6a3a")


def build(cell, m, lod):
    sf = surfaces(cell)
    for x, y in _PLANTERS:
        g = ground(x, y)
        q = sf.get("grass")
        z = g + (0.06 if q is not None and not q.is_empty and q.contains(shapely.Point(x, y)) else 0.0)
        _planter(m, x, y, z)


def place(cell):
    sf = surfaces(cell)

    def zz(x, y):
        g = ground(x, y)
        for k, dz in (("path_paved", 0.13), ("pavement", 0.13), ("grass", 0.05), ("yard", 0.05)):
            q = sf.get(k)
            if q is not None and not q.is_empty and q.contains(shapely.Point(x, y)):
                return g + dz
        return g

    for x, y, rot in _BENCHES:
        yield "furniture/bench", x, y, zz(x, y), rot, 1.0
    yield "furniture/bench", _MON_BENCH[0], _MON_BENCH[1], zz(_MON_BENCH[0], _MON_BENCH[1]), _MON_BENCH[2], 1.0
    for n, x, y, k in _TREES:
        yield "trees/" + n, x, y, ground(x, y), 0.0, k