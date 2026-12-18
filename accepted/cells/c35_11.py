"""c35_11 — the Yavorov bl. 50-62 courtyard between Shipchenски проход and Hemus.

Hand-made details: worn dirt footways cutting across the lawn from block to
block (joining the mapped path_paved at the north end), one clothes line in
the yard corner by bl. 50/51, and benches / bins / a bike rack by the paths.
Standalone file: helpers below are copied, not imported from other cells.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces

# ---- copied helpers (standalone) ----
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
PATH_DZ = .10        # worn dirt: 4 cm over the lawn (0.06), 2 cm over the building apron (0.08)
SOIL_T = "#a4bcd0"   # cool tint, same family as ground/terrain's yard soil patches
GRAVEL_T = "#d2d0ca"
CLOTH = ("#8f9a94", "#a89a8c", "#7d8894", "#b0a494", "#96827a")   # sun-faded sheets


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def _z(x, y, sf):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)


def _path(m, pts, w, mat, dz, step, color=None):
    m.drape(mat, LineString(pts).buffer(w / 2, cap_style=2, join_style=2), dz, step, color)


def _patch(m, cx, cy, w, d, rot, mat, dz, color=None):
    r = math.radians(rot); C, S = math.cos(r), math.sin(r)
    ring = [(cx + u * C - v * S, cy + u * S + v * C) for u, v in
            ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    m.drape(mat, Polygon(ring), dz, 2, color)


def _clothesline(m, p, q, r, h=2.0, sag=.16):
    """Two wooden poles, a sagging wire and a few faded sheets hung on it."""
    z0, z1 = float(ground(*p)), float(ground(*q))
    for (x, y), z in ((p, z0), (q, z1)):
        m.tube("wood", [(x, y, z - .05), (x, y, z + h)], .045, sides=6)
    a = np.array([p[0], p[1], z0 + h - .04]); b = np.array([q[0], q[1], z1 + h - .04])
    mid = (a + b) / 2; mid[2] -= sag
    m.tube("metal_dark", [a, mid, b], .012, sides=4, caps=False)
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    for t in (r.uniform(.2, .4), r.uniform(.45, .6), r.uniform(.65, .85)):
        c = a + (b - a) * t; c[2] -= sag * math.sin(math.pi * t) + .02
        w = r.uniform(.55, .85); hgt = r.uniform(.55, .85)
        m.box("flat", (c[0], c[1], c[2] - hgt / 2 - .02), (w, .03, hgt), rot=ang,
              color=r.choice(CLOTH))


# ---- the footways, probed against surfaces(): all on grass/yard, none in a lane ----
PATH_A = [(5259, 659), (5268, 654), (5276, 650)]        # bl. 52 <-> bl. 53 gap
PATH_B = [(5240, 671), (5254, 666), (5268, 662)]        # bl. 51 <-> bl. 52 gap
PATH_C = [(5256, 681), (5260, 676), (5261, 673)]        # joins the mapped path_paved
LINE = ((5248, 670), (5254, 674))                       # yard corner by bl. 50/51


def build(cell, m, lod):
    r = rng(cell, "details")
    step = 2 if lod == 0 else 8
    for pts in (PATH_A, PATH_B, PATH_C):
        _path(m, pts, 1.6, "soil", PATH_DZ, step, SOIL_T)
    if lod == 0:
        for cx, cy, rot in ((5263.0, 656.0, -30), (5272.0, 652.5, -30),
                            (5247.0, 669.0, -20), (5262.0, 664.5, -20), (5259.0, 678.5, 80)):
            _patch(m, cx + r.uniform(-.3, .3), cy + r.uniform(-.3, .3),
                   r.uniform(1.2, 2.2), r.uniform(.7, 1.1), rot + r.uniform(-12, 12),
                   "gravel", PATH_DZ, GRAVEL_T)
        _clothesline(m, *LINE, r)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")
    for name, x, y, rot in (
            ("furniture/bench_iron", 5262.0, 657.0, 90),   # south of path A, facing it
            ("furniture/bin_steel", 5266.0, 655.0, 0),
            ("furniture/bench", 5246.0, 668.0, 90),        # edge of path B
            ("furniture/bin_steel", 5252.0, 665.0, 0),
            ("furniture/bench_iron", 5258.0, 676.0, 0),    # path C by the paved path
            ("furniture/bike_rack", 5256.0, 668.0, 0),
    ):
        yield name, x, y, _z(x, y, sf), rot + r.uniform(-4, 4), 1.0