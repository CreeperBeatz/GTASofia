"""c19_17 - streets and courtyards: the Владайска / бул.Македония quarter.

Hand-made courtyard details the ground modules do not cover:
  * clothes lines in the two open courts between the 1930s-50s brick blocks
  * worn (gravel) courtyard paths
Place: courtyard lamps, a picnic table, benches and shrubs on the green courts.
All positions checked against building footprints and traffic lanes.
"""
import math
from shapely.geometry import box as SB
from shapely import affinity
from ks import ground, rng, roads

POST_H = 2.15                     # clothes-line post height, m
WIRE = "#4a4742"

def _clothesline(m, x, y, ang, ln=8.0, n=3):
    """Two wooden posts, two wires between their tops, a few muted sheets of laundry."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    pts = [(x - ca * ln / 2, y - sa * ln / 2), (x + ca * ln / 2, y + sa * ln / 2)]
    tops = []
    for px, py in pts:
        gz = float(ground(px, py))
        m.box("wood", (px, py, gz + POST_H / 2), (.09, .09, POST_H), ang, color="#6e5138")
        tops.append(gz + POST_H - .06)
    for dz in (0.0, -0.22):
        m.tube("metal_dark", [(pts[0][0], pts[0][1], tops[0] + dz), (pts[1][0], pts[1][1], tops[1] + dz)], .012, 5, color=WIRE)
    r = rng(x, y, "laundry")
    cols = ("#c9c5bb", "#7d8894", "#b3a98f", "#8f6a63", "#5f6e79")
    for i in range(n):
        t = r.uniform(.15, .85); w = r.uniform(.9, 1.4); h = r.uniform(.7, 1.1)
        lx = pts[0][0] + (pts[1][0] - pts[0][0]) * t; ly = pts[0][1] + (pts[1][1] - pts[0][1]) * t
        lz = tops[0] + (tops[1] - tops[0]) * t - .22 - h / 2 - .05
        m.box("fabric", (lx, ly, lz), (w, .025, h), ang + r.uniform(-8, 8), color=r.choice(cols))

def _worn_path(m, x, y, ang, ln, w=1.6):
    """A worn gravel strip across the courtyard."""
    g = affinity.translate(affinity.rotate(SB(-ln / 2, -w / 2, ln / 2, w / 2), ang, origin=(0, 0)), x, y)
    m.drape("gravel", g, .1, 4, color="#948c80")

def build(cell, m, lod):
    if cell != "c19_17": return
    # clothes lines in the two open courts
    _clothesline(m, 2092.0, 1846.0, 20, ln=8, n=3)
    _clothesline(m, 2148.0, 1962.0, 15, ln=6, n=2)
    # worn paths between the blocks and the green court
    _worn_path(m, 2093.0, 1847.0, 90, 14)

def place(cell):
    if cell != "c19_17": return
    def z(x, y, k=.06): return float(ground(x, y)) + k
    # courtyard lamps on and beside the green courts
    for x, y in ((2093.0, 1849.0), (2104.0, 1871.0), (2062.5, 1837.0)):
        if not roads.in_lane(x, y, .5): yield "lights/lamp_park", x, y, z(x, y), 0.0, 1.0
    # a picnic table and benches on the green court
    yield "furniture/picnic_table", 2092.5, 1845.0, z(2092.5, 1845.0), 30.0, 1.0
    for x, y, a in ((2090.5, 1843.0, 210.0), (2061.0, 1840.5, 60.0)):
        if not roads.in_lane(x, y, .5): yield "furniture/bench_iron", x, y, z(x, y), a, 1.0
    # shrubs soften the court corners
    for x, y in ((2094.0, 1850.0), (2090.0, 1843.5), (2150.0, 1963.0)):
        if not roads.in_lane(x, y, .5): yield "trees/shrub", x, y, z(x, y), 0.0, 1.0