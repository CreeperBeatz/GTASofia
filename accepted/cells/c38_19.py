"""c38_19 - Poduyane, west half: the shops row on Ботевградско шосе side (north edge),
the service road + plaza in front of them, the tram line and the empty fringe land
in the south-west.

build(): concrete planters on the shop plaza (the paved "industrial" apron).
place(): benches, bins, bike racks on the plaza, shrubs in the planters,
         one bench + bin by the tram path in the empty south-west.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces

# ----------------------------------------------------------------- named sizes
PLANTER = (1.15, 1.15, 0.55)        # box w, d, h
PLANTER_RIM = 0.06
PLAZA = [                              # planters on the shop apron (out of the lane)
    (5884.0, 2381.0), (5910.0, 2379.0), (5934.0, 2378.2),
]
BENCHES = [                            # (x, y, rot deg) - facing the shops (north)
    (5892.0, 2380.2, 90.0), (5901.0, 2379.4, 90.0),
    (5918.0, 2378.6, 90.0), (5928.0, 2378.0, 90.0),
]
BINS = [(5886.5, 2380.6), (5923.5, 2378.4), (5931.5, 2377.6)]
BIKES = [(5879.0, 2381.5, 0.0), (5925.5, 2379.2, 90.0)]
SW = (5850.0, 2229.5)                  # lone bench by the tram path, south-west

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
       "playground": 0.06, "flowerbed": 0.06}


def _z(sf, x, y):
    """ground + the standing offset of whatever surface is under the point"""
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt):
            return float(ground(x, y)) + _DZ.get(k, 0.0)
    return float(ground(x, y))


# ----------------------------------------------------------------- build
def build(cell, m, lod):
    if cell != "c38_19":
        return
    r = rng("c38_19", "planter")
    for x, y in PLAZA:
        z = float(ground(x, y))
        w, d, h = PLANTER
        # concrete box, rim slightly wider, soil 4 cm below the rim
        m.box("concrete", (x, y, z + h / 2 - 0.05), (w, d, h + 0.1), color="#a5a196")
        m.box("concrete", (x, y, z + h - 0.02), (w + 0.08, d + 0.08, PLANTER_RIM), color="#b0aca1")
        m.polygon("soil", [(x - w / 2 + 0.1, y - d / 2 + 0.1), (x + w / 2 - 0.1, y - d / 2 + 0.1),
                           (x + w / 2 - 0.1, y + d / 2 - 0.1), (x - w / 2 + 0.1, y + d / 2 - 0.1)],
                  z + h - 0.09, color="#6a5a44")


# ----------------------------------------------------------------- place
def place(cell):
    if cell != "c38_19":
        return
    sf = surfaces(cell)
    r = rng("c38_19", "plaza")
    for x, y, rot in BENCHES:
        yield "furniture/bench", x, y, _z(sf, x, y), rot + r.uniform(-4, 4), 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, _z(sf, x, y), r.uniform(0, 360), 1.0
    for x, y, rot in BIKES:
        yield "furniture/bike_rack", x, y, _z(sf, x, y), rot, 1.0
    for i, (x, y) in enumerate(PLAZA):                 # shrub in every planter
        yield "trees/shrub" if i % 2 else "trees/shrub_b", x, y, float(ground(x, y)) + PLANTER[2] - 0.05, r.uniform(0, 360), 0.55
    # lone rest stop where the tram path crosses the empty land
    x, y = SW
    yield "furniture/bench", x, y, _z(sf, x, y), 90.0, 1.0
    yield "furniture/bin_stone", x + 2.2, y + 0.4, _z(sf, x + 2.2, y + 0.4), 0.0, 1.0