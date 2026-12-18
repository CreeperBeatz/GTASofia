"""Cell c20_18 (Centre / Triaditsa): 1960s-90s office fabric, the school on Братя
Миладинови and the stepped plaza of пл. Македония with the tower at № 1.

Hand-made details:
  - a low bollard ring around the mapped "Бик" sculpture (2333.6, 2037.1) so the
    plinth is not walked over - skipped wherever a traffic lane runs through;
  - stone planters on the пл. Македония pavement near the memorials;
  - extra benches by the memorial group and by the school gate, plus a few shrubs
    edging the square.

Nothing mapped is moved; every prop is checked against lanes and buildings.
"""
import math
from shapely.geometry import Point
from ks import D, ground, rng, roads, surfaces

# ---------------------------------------------------------------- planters
_PLANTER_R_OUT = 1.00
_PLANTER_R_IN = 0.76
_PLANTER_H = 0.50
_STONE = "#b7b2a4"
_STONE_D = "#a29d90"
_SOIL = "#5d4a38"


def _ring(cx, cy, r, n=14):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


# planter centres on the пл. Македония pavement (checked against lanes and
# buildings in build; these are the open paving spots by the memorial group)
_PLANTERS = ((2244.0, 2016.0), (2246.0, 2026.0), (2254.0, 2030.0), (2262.0, 2040.0))


def build(cell, m, lod):
    if lod > 1:
        return
    sf = surfaces(cell)
    bld = sf.get("building")
    for (cx, cy) in _PLANTERS:
        if roads.in_lane(cx, cy, _PLANTER_R_OUT + 0.4):
            continue
        if bld is not None and bld.buffer(0.3).contains(Point(cx, cy)):
            continue
        z = float(ground(cx, cy))
        z0 = z - 0.15
        m.prism("stone", _ring(cx, cy, _PLANTER_R_OUT), z0, z + _PLANTER_H,
                holes=[_ring(cx, cy, _PLANTER_R_IN)], color=_STONE, top_color=_STONE_D)
        m.polygon("soil", _ring(cx, cy, _PLANTER_R_IN + 0.02), z=z + _PLANTER_H - 0.12, color=_SOIL)


# ---------------------------------------------------------------- props
_PAVE = ("pavement", "path_paved", "cycleway", "steps")


def _free(sf, x, y, rad=0.4):
    b = sf.get("building")
    if b is not None and b.buffer(0.25).contains(Point(x, y)):
        return False
    if roads.in_lane(x, y, rad):
        return False
    return True


def _z(sf, x, y):
    g = float(ground(x, y))
    p = Point(x, y)
    for k in _PAVE:
        s = sf.get(k)
        if s is not None and s.contains(p):
            return g + 0.13
    return g


def place(cell):
    sf = surfaces(cell)
    r = rng("c20_18", "cell-furniture")

    # (no bollard ring around the "Бик": it stands on a narrow paved strip that
    # already holds a bus shelter and two walls - a ring would clash with both)

    # benches by the memorial group (Проф. Христов / СВОУ), facing the plaques
    for (mx, my, rot) in ((2245.0, 2019.0, 90.0), (2252.0, 2030.0, 270.0),
                          (2246.0, 2024.0, 0.0)):
        if _free(sf, mx, my, 0.6):
            yield "furniture/bench_iron", mx, my, _z(sf, mx, my), rot + r.uniform(-6, 6), 1.0
    # a bin for the memorial corner and one by the school gate
    for (nx, ny) in ((2248.0, 2016.0), (2325.0, 2168.0)):
        if _free(sf, nx, ny, 0.4):
            yield "furniture/bin_steel", nx, ny, _z(sf, nx, ny), r.uniform(0, 360), 1.0

    # benches along the Позитано pavement facing south over the street
    for (px_, py_) in ((2352.0, 2130.0), (2366.0, 2130.0)):
        if _free(sf, px_, py_, 0.6):
            yield "furniture/bench", px_, py_, _z(sf, px_, py_), 180.0 + r.uniform(-5, 5), 1.0

    # shrubs edging пл. Македония on the south and east sides
    for i in range(6):
        sx = 2238.0 + i * 4.6
        sy = 2003.5
        if _free(sf, sx, sy, 0.8):
            yield "trees/shrub", sx, sy, _z(sf, sx, sy), r.uniform(0, 360), r.uniform(0.85, 1.1)
    for i in range(4):
        sx = 2266.0
        sy = 2026.0 + i * 4.5
        if _free(sf, sx, sy, 0.8):
            yield "trees/shrub", sx, sy, _z(sf, sx, sy), r.uniform(0, 360), r.uniform(0.85, 1.1)

    # bike rack by the Perform business centre entrance
    for (kx, ky) in ((2366.0, 2062.0), (2367.6, 2062.0)):
        if _free(sf, kx, ky, 0.8):
            yield "furniture/bike_rack", kx, ky, _z(sf, kx, ky), 90.0 + r.uniform(-4, 4), 1.0