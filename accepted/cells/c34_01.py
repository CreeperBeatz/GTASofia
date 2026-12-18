"""c34_01: school 105. СУ „Атанас Далчев" yard (north side) and the wood park behind it.

What is here: a paved path in the side yard between the school and the gym hall
(the school porch itself is on the far side of the cell boundary), a worn soil
shortcut into the wood, the flag pole, a basketball hoop, benches, bins and bike
racks; in the wood a gravel walking loop with benches and a picnic table.
Sizes: paved path 2.0 m wide at +0.13; soil path 1.0 m at +0.09; gravel loop
3.0 m wide at +0.09; flag pole 8 m; hoops 3.4 m.
"""
import math
from shapely.geometry import LineString, Point
from ks import ground
from ks.data import surfaces

WALK = [(5151, -1401), (5151, -1372), (5150, -1348), (5150, -1330)]     # side yard, school <-> gym
SOIL = [[(5150, -1330), (5140, -1310), (5132, -1290)]]                  # side yard -> wood loop
WOOD_C = (5135, -1272)
WOOD_AB = (26, 18)                       # outer ellipse of the gravel loop
WOOD_AB_IN = (23, 15)
FLAG = (5151, -1334)
HOOPS = [(5150, -1382)]
BENCHES = [(5147, -1372, 90, "bench"), (5148, -1345, 90, "bench_iron"),
           (5128, -1266, 90, "bench"), (5152, -1280, 200, "bench")]
PICNICS = [(5120, -1278, 10)]
BINS = [(5146, -1336), (5142, -1262)]
RACKS = [(5152, -1360, 0)]


def ellipse(c, ab, n=20):
    cx, cy = c; a, b = ab
    return [(cx + a * math.cos(2 * math.pi * k / n), cy + b * math.sin(2 * math.pi * k / n)) for k in range(n)]


def worn(m, pts, w, mat="soil", dz=0.09):
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, 2)


def build(cell, m, lod):
    if lod != 0:
        return                                     # the far view keeps only buildings
    from shapely.geometry import Polygon
    worn(m, WALK, 2.0, "paving", 0.13)
    for pts in SOIL:
        worn(m, pts, 1.0)
    ring = Polygon(ellipse(WOOD_C, WOOD_AB))
    ring = ring.difference(Polygon(ellipse(WOOD_C, WOOD_AB_IN)))
    m.drape("gravel", ring, 0.09, 2)
    # flag pole with the tricolour
    x, y = FLAG; zg = ground(x, y)
    m.tube("metal", [(x, y, zg - 0.2), (x, y, zg + 8.0)], 0.07, 6)
    for i, col in enumerate(("#e8e6e0", "#5d9484", "#c08a72")):     # white, green, red (muted)
        z0 = zg + 7.6 - i * 0.3
        a = (x + 0.07, y, z0); b = (x + 1.9, y, z0)
        c = (x + 1.9, y, z0 + 0.3); d = (x + 0.07, y, z0 + 0.3)
        m.quad("fabric", a, b, c, d, col); m.quad("fabric", d, c, b, a, col)
    for x, y in HOOPS:                                      # basketball hoops
        zg = ground(x, y)
        m.box("metal", (x, y, zg + 1.7), (0.14, 0.14, 3.6))
        m.box("metal", (x, y + 0.35, zg + 3.15), (1.05, 0.05, 0.7))
        for dx, dy, sx, sy in ((0.22, 0, 0.03, 0.45), (-0.22, 0, 0.03, 0.45), (0, 0.22, 0.45, 0.03), (0, -0.22, 0.45, 0.03)):
            m.box("metal", (x + dx, y + 0.35 + dy, zg + 2.95), (sx, sy, 0.03))


def place(cell):
    sf = surfaces(cell)
    z = lambda x, y: ground(x, y) + (0.13 if any(g is not None and g.contains(Point(x, y)) for g in (sf.get("pavement"), sf.get("path_paved"))) else 0.06)
    for x, y, rot, kind in BENCHES:
        yield "furniture/" + kind, x, y, z(x, y), rot, 1.0
    for x, y, rot in PICNICS:
        yield "furniture/picnic_table", x, y, z(x, y), rot, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, z(x, y), 0.0, 1.0
    for x, y, rot in RACKS:
        yield "furniture/bike_rack", x, y, z(x, y), rot, 1.0