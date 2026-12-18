"""c13_08 (Mila rodina / bul. Bulgaria): the worn courtyard path from the Mila
rodina doors up to the playground, and the benches the blocks north of the
playground are missing."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces

WORN = "#c2bcae"
WORN_DZ = 0.10

DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
      "pitch": .06, "flowerbed": .06, "yard": .06, "parking": .0}


def _z(cell, x, y):
    pt = Point(x, y)
    for k, g in surfaces(cell).items():
        if g is not None and shapely.covers(g, pt):
            return float(ground(x, y)) + DZ.get(k, 0.0)
    return float(ground(x, y))


def _rot(x, y, tx, ty):
    return math.degrees(math.atan2(ty - y, tx - x))


def _worn(m, pts, width=2.0):
    m.drape("gravel", LineString(pts).buffer(width / 2, cap_style="flat", join_style=1), WORN_DZ, 2.0, WORN)


def build(cell, m, lod):
    if lod:
        return
    # ---- courtyard -> playground, and the branch west towards the bul. Bulgaria 13 door
    _worn(m, [(916, 44), (920, 52), (926, 60), (931, 70), (935, 80), (937, 90)])
    _worn(m, [(920, 52), (912, 50), (905, 51), (898, 58), (893, 66), (892.5, 71)], 1.7)


def place(cell):
    G = _z
    yield "furniture/bench", 930, 92, G(cell, 930, 92), _rot(930, 92, 937, 94), 1.0
    yield "furniture/bin_steel", 933.5, 94, G(cell, 933.5, 94), 0, 1.0
    yield "furniture/bench", 940, 117, G(cell, 940, 117), _rot(940, 117, 944, 120), .96
    yield "furniture/bench", 893, 86, G(cell, 893, 86), _rot(893, 86, 886, 84), 1.0