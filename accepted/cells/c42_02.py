"""c42_02 - the garage and warehouse row behind the Tsarigradsko shose service
road: sheds read as houses in the default classifier, so the cell adds what the
row really is - a worn gravel yard track along the service road to the shed
doors, steel bins and a pair of waste containers where the garages empty into.
The lift gate at the yard mouth is drawn by the barriers module.
"""
import math
from shapely.geometry import LineString
from ks import D, ground, rng

# ---- map facts (probed from the region data, see out/probe_geom.py) -----------
PATHS = [
    ([(6686.8, -1076.5), (6694.0, -1080.5), (6702.0, -1084.0), (6710.0, -1086.5), (6714.6, -1087.5)], 2.0, "gravel", "#a79c8a"),
]
PATH_DZ = 0.10
SPOTS = {                                   # place() objects: x, y, rot, ground offset
    "bin1": (6706.5, -1084.8, 45.0, 0.06),
    "bin2": (6745.5, -1081.5, 0.0, 0.06),
    "cont1": (6747.5, -1084.2, 45.0, 0.06),
    "cont2": (6749.5, -1082.2, 47.0, 0.06),
    "bag": (6744.2, -1082.8, 120.0, 0.06),
}

# ---- helpers (copied into every cell file; cell files never import each other)
def _worn(m, mat, pts, width, dz, color, step):
    g = LineString(pts).buffer(width / 2, cap_style=1, join_style=1, quad_segs=6)
    m.drape(mat, g, dz, step, color)

# ---- the cell ------------------------------------------------------------------
def build(cell, m, lod):
    step = {0: 2, 1: 4}.get(lod, 8)
    for pts, w, mat, col in PATHS:
        _worn(m, mat, pts, w, PATH_DZ, col, step)

def place(cell):
    for k, n in (("bin1", "bin_steel"), ("bin2", "bin_steel"),
                 ("cont1", "container"), ("cont2", "container_green"), ("bag", "trashbag")):
        x, y, rot, dz = SPOTS[k]
        yield "furniture/" + n, x, y, float(ground(x, y)) + dz, rot, 1.0