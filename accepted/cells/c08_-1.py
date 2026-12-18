"""c08_-1: school yard west of the school, and the old 1968 house's garden.

Two small human stories:
  * the school's fenced yard gets its own paved loop + benches (there are
    no mapped benches in this cell at all),
  * a desire line worn through the grass west of the school, and a worn
    loop + bench + table in the grass east of the single-storey house.
Grass drapes sit at 0.06; my paved loop at 0.15 stays 2 cm clear of the
mapped path_paved (0.13) where the two touch.
"""
import math
from shapely.geometry import LineString
import shapely
from ks import ground, rng, surfaces

PAVE_DZ = 0.15           # 2 cm above the mapped path_paved at 0.13
PAVING = "#b3afa7"
TRAIL_DZ = 0.10          # gravel above the 0.06 grass
GRAVEL = "#d9d5cd"
SOIL = "#c9c2b6"


def _trail(pts, w):
    return LineString(pts).buffer(w / 2, cap_style=1, join_style=1, resolution=4)


def _loop(cx, cy, rx, ry, n, r, wob=0.15):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1 + r.uniform(-wob, wob)
        pts.append((cx + rx * math.cos(a) * k, cy + ry * math.sin(a) * k))
    pts.append(pts[0])
    return pts


def build(cell, m, lod):
    if lod >= 1: return
    r = rng(cell, "yard")
    sf = surfaces(cell)
    blocked = shapely.union_all([sf[k] for k in ("tram_bed", "carriageway", "building")
                                 if k in sf and sf[k] is not None]).buffer(0.4)

    def lay(mat, g, dz, tint):
        g = g.difference(blocked)
        if g.is_empty: return
        m.drape(mat, g, dz, 2, tint)

    # 1. paved loop around the grass west of the school (school at
    #    -125,-1726 .. -84,-1695), tying into the mapped path_paved at
    #    (-148,-1705) and (-155,-1682)
    lay("paving", _trail(_loop(-141, -1681, 10, 15, 14, r), 1.5), PAVE_DZ, PAVING)

    # 2. desire line cut diagonally through the same grass, from the loop's
    #    north end towards the mapped path at (-155,-1682)
    lay("soil", _trail([(-140, -1694), (-143, -1688), (-147, -1681),
                        (-151, -1676)], 1.0), TRAIL_DZ, SOIL)

    # 3. worn loop in the garden east of the 1968 house (house at
    #    -115,-1689 .. -98,-1669; grass patch -96,-1689 .. -68,-1663)
    lay("gravel", _trail(_loop(-86, -1675, 8, 7, 12, r, wob=0.2), 1.4),
        TRAIL_DZ, GRAVEL)


def place(cell):
    g = ground
    # school yard: two benches looking at the school
    yield "furniture/bench", -134, -1676, g(-134, -1676), 0, 1.0
    yield "furniture/bench", -139, -1660, g(-139, -1660), 20, 1.0
    # the old house's garden: bench facing the house, table on the grass
    yield "furniture/bench", -84, -1665, g(-84, -1665), 180, 1.0
    yield "furniture/picnic_table", -88, -1680, g(-88, -1680), 60, 1.0
