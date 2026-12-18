"""c30_19 (Centre / Oborishte SE): street details of the block between
бул. Янко Сакъзов, Сър Стивън Рънсиман and Тракия.

What the map data leaves bare and this file adds:
  * bins on the boulevard pavement (no waste_disposal points are mapped here,
    yet every Sofia pavement has them);
  * bins and waste containers with tied bags at Фреш Маркет on Рънсиман;
  * bike racks at the Dondukov office fronts.

Nothing is placed inside a traffic lane or inside a building; every spot is
checked against the mapped surfaces and ks.roads.in_lane before use.
"""
import math
import shapely
from shapely.geometry import Point
from ks import ground, rng, surfaces
from ks import roads as R

# ---- the spots (named so they are easy to audit against the map)
BOUL_EV, BOUL_WW = (4206.0, 2302.0), (4396.0, 2291.5)   # boulevard north kerb line
BIN_STEP = 46.0                                  # a bin every ~50 m of pavement
MKT_FRONT = (4244.0, 2323.5, 4272.0, 2327.0)     # pavement strip south of the market
DONDUKOV = (4214.0, 2370.0, 4246.0, 2380.0)      # pavement in front of the offices
ZD = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "path_unpaved": 0.02,
      "grass": 0.06, "yard": 0.06, "wood": 0.06, "playground": 0.06, "pitch": 0.06,
      "flowerbed": 0.06, "carriageway": 0.0, "parking": 0.0}


def _z(x, y, sf):
    """Prop height: the terrain plus the drape of whatever surface it stands on."""
    for k, dz in ZD.items():
        g = sf.get(k)
        if g is not None and g.contains(shapely.Point(x, y)):
            return ground(x, y) + dz
    return ground(x, y)


def _pavement(sf, x, y, need=0.35):
    g = sf.get("pavement")
    return g is not None and g.contains(Point(x, y)) and not R.in_lane(x, y, need)


def _clear(sf, x, y, rad):
    """Standing spot on pavement or yard, out of any traffic lane."""
    if R.in_lane(x, y, rad):
        return False
    return any(sf.get(k) is not None and sf[k].contains(Point(x, y)) for k in ("pavement", "yard", "path_paved"))


def build(cell, m, lod):
    """No ground geometry of its own: the mapped surfaces already cover this block."""


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "bins")

    # bins along the boulevard pavement, north side (between kerb and the 1950s blocks)
    x0, y0 = BOUL_EV; x1, y1 = BOUL_WW
    n = max(2, int(math.dist(BOUL_EV, BOUL_WW) // BIN_STEP))
    for k in range(n + 1):
        t = (k + 0.5) / (n + 1)
        bx = x0 + (x1 - x0) * t + r.uniform(-2, 2)
        by = y0 + (y1 - y0) * t
        for dy in [i * 0.35 for i in range(-6, 9)]:        # first clear pavement spot
            x, y = bx, by + dy
            if _pavement(sf, x, y):
                yield "furniture/bin_steel", x, y, _z(x, y, sf), r.uniform(0, 360), 1.0
                break

    # market: bins and waste containers on the pavement south of the entrance
    x0, y0 = MKT_FRONT[:2]; x1, y1 = MKT_FRONT[2:]
    for t in (0.2, 0.68):                                  # two bins along the front
        bx = x0 + (x1 - x0) * t
        for y in [y0 + i * 0.35 for i in range(int((y1 - y0) / 0.35) + 1)]:
            if _pavement(sf, bx, y):
                yield "furniture/bin_steel", bx, y, _z(bx, y, sf), r.uniform(0, 360), 1.0
                break
    for nm, x, rot in (("furniture/container", 4242.5, 90),          # by the west corner
                       ("furniture/container_green", 4269.5, 90)):   # by the east corner
        for y in [y0 + i * 0.35 for i in range(int((y1 - y0) / 0.35) + 1)]:
            if _clear(sf, x, y, 0.7):
                yield nm, x, y, _z(x, y, sf), rot, 1.0
                break
    for k in range(3):                                     # tied bags beside the containers
        x = 4241.0 + r.uniform(-0.6, 0.6) if k < 2 else 4268.0 + r.uniform(-0.6, 0.6)
        y = 2325.5 + r.uniform(-0.7, 0.7)
        if _clear(sf, x, y, 0.3):
            yield "furniture/trashbag", x, y, ground(x, y) + 0.06, r.uniform(0, 360), r.uniform(0.85, 1.1)

    # bike racks at the Dondukov office fronts (edge of the pavement, by the kerb)
    x0, y0 = DONDUKOV[:2]; x1, y1 = DONDUKOV[2:]
    for t in (0.25, 0.75):
        bx = x0 + (x1 - x0) * t; by = y0 + (y1 - y0) * t
        for dy in [i * 0.35 for i in range(-8, 13)]:
            x, y = bx, by + dy
            if _pavement(sf, x, y, 0.4):
                yield "furniture/bike_rack", x, y, _z(x, y, sf), r.uniform(0, 180), 1.0
                break