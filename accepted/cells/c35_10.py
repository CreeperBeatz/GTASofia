"""c35_10 — NAFA campus yard and the Yavorov bl. 57-61 courtyard.

Hand-made details the map data does not carry: worn dirt footways where people
actually cut across the yard (campus gate row, between the blocks), a few
worn gravel edges, and by them benches, bins and bike racks.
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


# ---- the footways, probed against surfaces(): all on yard/grass, none in a lane ----
CAMPUS = [(5296, 477), (5298, 483), (5300, 489), (5302, 494)]     # shops row -> NAFA gate
YAVOROV_A = [(5218, 548), (5224, 554), (5229, 559), (5231, 561)]  # bl. 59 <-> bl. 58 yard
YAVOROV_B1 = [(5245, 573), (5248, 576)]                           # bl. 58 north, before the service road
YAVOROV_B2 = [(5257, 583), (5262, 586)]                           # ...and after it, towards bl. 57


def build(cell, m, lod):
    r = rng(cell, "details")
    step = 2 if lod == 0 else 8
    for pts, w in ((CAMPUS, 1.8), (YAVOROV_A, 1.6), (YAVOROV_B1, 1.6), (YAVOROV_B2, 1.6)):
        _path(m, pts, w, "soil", PATH_DZ, step, SOIL_T)
    if lod == 0:
        # worn gravel edges where the dirt is scrubbed away, disjoint from the strip
        for cx, cy, rot in ((5298.6, 484.5, 70), (5300.8, 491.5, 70),
                            (5221.5, 551.5, 45), (5228.0, 558.0, 45), (5259.5, 584.5, 30)):
            _patch(m, cx + r.uniform(-.3, .3), cy + r.uniform(-.3, .3),
                   r.uniform(1.2, 2.2), r.uniform(.7, 1.1), rot + r.uniform(-12, 12),
                   "gravel", PATH_DZ, GRAVEL_T)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")
    for name, x, y, rot in (
            ("furniture/bench_iron", 5299.5, 488.5, 190),   # by the campus footway, back to the east
            ("furniture/bin_steel", 5300.5, 486.5, 20),
            ("furniture/bike_rack", 5297.5, 481.5, 20),
            ("furniture/bench", 5222.5, 552.5, -50),        # bl. 58/59 yard
            ("furniture/bin_steel", 5226.5, 556.5, 0),
            ("furniture/bench_iron", 5246.0, 574.0, -50),   # bl. 58 north side
    ):
        yield name, x, y, _z(x, y, sf), rot + r.uniform(-4, 4), 1.0