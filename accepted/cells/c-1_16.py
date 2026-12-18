"""c-1_16 - Faculty South-West, the village edge: two schools behind the old wall,
one big meadow (school ground) and dense low-rise lanes around it.

What this cell adds (lod 0 only; lod 1 draws nothing):
  * meadow grass over the school ground inside the barrier=wall line, which the
    terrain had left as bare yard dirt, with two drier patches for variation;
  * worn dirt footpaths: village road -> wall corner gate -> along the meadow to
    the schools, and a fainter second track across the western meadow;
  * clotheslines (two poles + slack wires) in the village yards, placed by
    rejection so nothing lands in a traffic lane or inside a house;
  * place(): benches under the mapped trees, a picnic table and bins by the
    school yard, a bike rack at the wall corner.
Sizes in metres; everything hangs off ground() so nothing floats.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox

from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c-1_16"
BOX = sbox(-2000, 1600, -1800, 1800)

# the barrier=wall line of the map data around the school ground (may leave the cell to the north)
WALL = [(-1954, 1735), (-1925, 1800), (-1908, 1818), (-1852, 1841), (-1828, 1796), (-1800, 1749), (-1876, 1696)]
GATE = (-1876, 1696)          # south-west corner of the wall: where the village path arrives

PATH_MAIN = [(-1876, 1697), (-1866, 1706), (-1857, 1715), (-1850, 1725), (-1846, 1736), (-1842, 1752), (-1840, 1768), (-1839, 1778)]
PATH_WEST = [(-1857, 1715), (-1876, 1721), (-1896, 1725), (-1914, 1728), (-1927, 1731)]
PATH_MAIN_W, PATH_WEST_W = 2.0, 1.3

POLE_H, WIRE_R, WIRE_SAG = 2.0, .012, .16       # clothesline
N_LINES = 5


def _field():
    """The school ground inside the wall, clipped to the cell, minus roads and buildings."""
    g = shapely.Polygon(WALL).intersection(BOX)
    S = surfaces(CELL)
    for k in ("building", "carriageway", "pavement"):
        if k in S:
            g = g.difference(S[k])
    return g


def build(cell, m, lod):
    if lod: return                                              # nothing for the far views
    field = _field()

    # meadow grass over the bare yard, a little above it so the two never flicker
    m.drape("grass", field, dz=.085, step=4)
    r = rng(CELL, "meadow")
    for _ in range(3):                                          # drier patches, sun-bleached
        cx, cy = r.uniform(-1940, -1830), r.uniform(1700, 1790)
        blob = Point(cx, cy).buffer(r.uniform(14, 26), 12).intersection(field)
        if blob.area > 120:
            m.drape("grass_dry", blob, dz=.1, step=4)

    # worn footpaths across the meadow, kept off the walls, roads and houses by the field clip
    for pts, w in ((PATH_MAIN, PATH_MAIN_W), (PATH_WEST, PATH_WEST_W)):
        line = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(field)
        m.drape("soil", line, dz=.12, step=2)

    # clotheslines in the village yards: rejected until clear of lanes and houses
    houses = shapely.union_all([b.poly().buffer(.6) for b in D.buildings if b["cell"] == CELL])
    r = rng(CELL, "lines")
    made = 0
    for _ in range(300):
        if made >= N_LINES: break
        x, y = r.uniform(-1995, -1805), r.uniform(1608, 1692)
        a = r.uniform(0, math.pi)
        L = r.uniform(6, 9)
        p, q = (x - math.cos(a) * L / 2, y - math.sin(a) * L / 2), (x + math.cos(a) * L / 2, y + math.sin(a) * L / 2)
        pts = [p, q]
        if any(R.in_lane(*t, margin=.6) for t in pts): continue
        if houses and any(houses.contains(Point(t)) for t in pts): continue
        seg = LineString(pts)
        if houses and seg.intersects(houses): continue
        if not all(BOX.buffer(-3).contains(Point(t)) for t in pts): continue
        made += 1
        z0, z1 = ground(*p), ground(*q)
        for (px, py), pz in ((p, z0), (q, z1)):
            m.box("metal_dark", (px, py, pz + POLE_H / 2 - .1), (.07, .07, POLE_H + .2), 0, "#5d6165")
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (z0 + z1) / 2 + POLE_H - .12)
        for h in (0, -.35):
            m.tube("metal_dark", [(p[0], p[1], z0 + POLE_H - .12 + h),
                                  (mid[0], mid[1], mid[2] + h - WIRE_SAG),
                                  (q[0], q[1], z1 + POLE_H - .12 + h)], WIRE_R, 4, "#6a6e72")


def place(cell):
    """Benches under the mapped trees, school-yard furniture by the wall corner."""
    r = rng(CELL, "furniture")
    inside = BOX
    for t in D.points["tree"]:
        p = Point(t["x"], t["y"])
        if not inside.contains(p) or r.random() < .55: continue
        a = r.uniform(0, 2 * math.pi)
        x, y = t["x"] + math.cos(a) * 2.6, t["y"] + math.sin(a) * 2.6
        if R.in_lane(x, y, margin=.8): continue
        name = r.choice(["furniture/bench", "furniture/bench_iron", "furniture/bench_flat"])
        yield name, x, y, ground(x, y), math.degrees(a) + 90, 1.0
    # a picnic spot under the lime tree where the meadow path forks, and a rest corner
    # by the wall gate on the village side (the bin stands on the pavement: +0.13 there)
    for name, x, y, rot, dz in (("furniture/picnic_table", -1847.0, 1733.0, 20, 0),
                                ("furniture/bin_steel", -1874.5, 1691.0, 0, .13),
                                ("furniture/bike_rack", -1871.0, 1698.5, 90, 0)):
        if not R.in_lane(x, y, margin=.8):
            yield name, x, y, ground(x, y) + dz, rot, 1.0