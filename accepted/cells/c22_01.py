"""c22_01 - Lozenets SW edge: the school with its yard, the big car park, the
block of houses and the wood behind it. What the maps miss: the trodden path
from the school gate across the yard, the game track from the crossing into
the wood, benches at the crossings and in the wood clearing, and the bins by
the school and the parking exit. Standalone.
"""
import math
import numpy as np
from ks import ground, rng, surfaces
from shapely.geometry import Point

PATHS = [
    [(2638.4, -1216.6), (2630.0, -1217.0), (2622.0, -1219.0), (2614.0, -1220.0)],   # school gate -> west
    [(2638.4, -1216.6), (2634.0, -1216.0), (2630.0, -1220.0), (2626.0, -1220.0), (2622.0, -1220.0)],  # school gate -> along the yard
    [(2662.0, -1296.0), (2675.0, -1295.0), (2690.0, -1296.0), (2705.0, -1294.0),
     (2720.0, -1296.0), (2735.0, -1294.0), (2746.0, -1295.0)],                       # crossing -> through the wood
    [(2658.7, -1296.0), (2662.0, -1293.0), (2666.0, -1291.0)],                       # crossing pair -> footway
]
SOIL = ("#8a7e6a", "#918572", "#857a66", "#988e7a")
DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
      "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
      "pitch": 0.06, "flowerbed": 0.06}


def _gz(x, y, dz=0.0):
    return float(ground(x, y)) + dz


def build(cell, m, lod=0):
    if lod > 1:
        return
    for i, s in enumerate(PATHS):
        m.ribbon("soil", s, 1.1 if i < 3 else 0.9,
                 lambda xs, ys: ground(xs, ys) + (0.08, 0.10, 0.08, 0.10)[i],
                 color=SOIL[i % 4])


def place(cell):
    sf = surfaces(cell)
    def z(x, y):
        for k in ("building", "carriageway", "water", "cut", "tram_bed"):
            g = sf.get(k)
            if g is not None and g.covers(Point(x, y)):
                return None
        for k, g in sf.items():
            if g is not None and g.covers(Point(x, y)):
                return _gz(x, y, DZ.get(k, 0.0))
        return _gz(x, y, 0.06)
    out = []
    for x, y, rot in [(2646.0, -1211.0, 180), (2661.0, -1293.5, 40), (2670.0, -1292.0, 80),
                      (2700.0, -1295.0, 0), (2740.0, -1294.0, 90)]:
        if z(x, y) is not None:
            out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    for x, y in [(2634.0, -1212.0), (2663.0, -1294.5)]:
        if z(x, y) is not None:
            out.append(("furniture/bike_rack", x, y, z(x, y), 0.0, 1.0))
    for x, y in [(2640.0, -1212.0), (2673.0, -1293.0)]:
        if z(x, y) is not None:
            out.append(("furniture/bin_steel", x, y, z(x, y), 0.0, 1.0))
    for x, y, rot in [(2698.0, -1296.0, 15), (2743.0, -1296.0, 100)]:
        if z(x, y) is not None:
            out.append(("furniture/picnic_table", x, y, z(x, y), rot, 1.0))
    return out