"""c18_18 - streets and courtyards: the old Кrasno Selo core (Марко Балабанов / Екзарх Антим I)
with its 1990s-2010 infill, garages and substations.

Hand-made details:
  * a clothes line with a bench in the small yard between the 1930s villas
  * a gravel apron in front of the garage row (w1533123184/5)
Place: picnic table, bench and shrubs in the same yard.
All positions checked against building footprints and traffic lanes.
"""
import math
from shapely.geometry import box as SB
from ks import ground, rng, roads

POST_H = 2.15

def _clothesline(m, x, y, ang, ln=6.0, n=2):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    pts = [(x - ca * ln / 2, y - sa * ln / 2), (x + ca * ln / 2, y + sa * ln / 2)]
    tops = []
    for px, py in pts:
        gz = float(ground(px, py))
        m.box("wood", (px, py, gz + POST_H / 2), (.09, .09, POST_H), ang, color="#6e5138")
        tops.append(gz + POST_H - .06)
    for dz in (0.0, -0.22):
        m.tube("metal_dark", [(pts[0][0], pts[0][1], tops[0] + dz), (pts[1][0], pts[1][1], tops[1] + dz)], .012, 5, color="#4a4742")
    r = rng(x, y, "laundry")
    for i in range(n):
        t = r.uniform(.2, .8); w = r.uniform(.9, 1.3); h = r.uniform(.7, 1.0)
        lx = pts[0][0] + (pts[1][0] - pts[0][0]) * t; ly = pts[0][1] + (pts[1][1] - pts[0][1]) * t
        lz = tops[0] + (tops[1] - tops[0]) * t - .22 - h / 2 - .05
        m.box("fabric", (lx, ly, lz), (w, .025, h), ang + r.uniform(-8, 8), color=r.choice(("#c9c5bb", "#7d8894", "#b3a98f", "#8f6a63")))

def build(cell, m, lod):
    if cell != "c18_18": return
    # clothes line in the yard between the villas of Марко Балабанов 12/14
    _clothesline(m, 1985.0, 2120.5, 90, ln=4.5, n=2)
    # gravel apron in front of the two garages
    m.drape("gravel", SB(1929.0, 2093.0, 1933.5, 2106.0), .06, 4, color="#918a7e")

def place(cell):
    if cell != "c18_18": return
    def z(x, y, k=.06): return float(ground(x, y)) + k
    yield "furniture/picnic_table", 1986.0, 2121.0, z(1986.0, 2121.0), 80.0, 1.0
    yield "furniture/bench_iron", 1984.0, 2120.0, z(1984.0, 2120.0), 260.0, 1.0
    for x, y in ((1983.0, 2124.0), (1985.5, 2099.0)):
        if not roads.in_lane(x, y, .5): yield "trees/shrub", x, y, z(x, y), 0.0, 1.0
    # shrubs soften the long empty green edge west of the panel slab (Три уши side)
    for x, y in ((1812.0, 2066.0), (1818.0, 2072.0), (1824.0, 2066.0), (1830.0, 2072.0),
                 (1815.0, 2082.0), (1826.0, 2080.0), (1808.0, 2074.0)):
        if not roads.in_lane(x, y, .5): yield "trees/shrub", x, y, z(x, y), 0.0, 1.0