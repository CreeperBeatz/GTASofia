"""Cell c10_01 — the 1Е/2Е/3Е/4Е rows, the post-2000 block on Ген. Кирил Ботев
and the school / sport yard on the east side.

Adds the worn everyday layer: dirt paths through the school yard towards the
gates and the pitches, a link from the shelter to the tower rows, and benches /
bins where pupils and residents actually stop. Nothing touches traffic lanes or
the inside of buildings.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point

from ks import D, ground, rng, surfaces

PATH_DZ = 0.09          # worn dirt over yard (yard sits at 0.06): 3 cm clear
PATH_W = 1.4

# worn paths: (points, width multiplier) — clipped to the yard
PATHS = [
    # school yard: from the shelter (314,-1371) down past the towers to the pitches
    ([(316, -1368), (322, -1352), (330, -1336), (336, -1320)], 1.0),
    ([(336, -1320), (344, -1304), (348, -1296)], 0.9),
    # across the sport yard towards the south gate (388,-1203)
    ([(348, -1290), (360, -1272), (372, -1252), (384, -1230), (388, -1210)], 1.0),
    # fitness station / small pitch loop
    ([(330, -1287), (322, -1282), (318, -1276), (322, -1270)], 0.8),
    # west gate (255,-1246) into the block courtyard
    ([(256, -1245), (264, -1240), (272, -1236)], 0.8),
    # between 3Е and 4Е towards the 2Е childcare entrance
    ([(250, -1360), (256, -1348), (260, -1336)], 0.8),
    # shop row frontage on Ген. Кирил Ботев
    ([(240, -1290), (246, -1282), (250, -1274)], 0.7),
    # link from the 1Е clinic towards the parking
    ([(305, -1300), (303, -1290), (302, -1282)], 0.7),
]

# extra furniture for place(): (name, x, y, rot, scale)
PROPS = [
    ("furniture/bench", 330.0, -1280.0, 270, 0.95),      # by the big pitch
    ("furniture/bench", 317.0, -1276.5, 0, 0.95),        # fitness station
    ("furniture/bench", 379.0, -1350.0, 200, 0.95),      # east playground
    ("furniture/bin_steel", 316.5, -1369.0, 0, 1.0),     # shelter stop
    ("furniture/bin_steel", 347.0, -1295.0, 0, 1.0),     # pitch entrance
    ("furniture/bin_steel", 262.0, -1238.0, 0, 1.0),     # west gate
    ("trees/shrub", 262.0, -1362.0, 0, 0.9),
    ("trees/shrub", 265.5, -1361.0, 0, 1.0),
    ("trees/shrub", 316.0, -1364.0, 0, 0.9),             # by the shelter
]


def _clear_of(sf, x, y, rad=0.4):
    """True if a disc at (x, y) stays out of buildings, roads and parking."""
    p = Point(x, y)
    for k in ("building", "carriageway", "pavement", "parking", "water", "steps"):
        g = sf.get(k)
        if g is None or g.is_empty:
            continue
        if shapely.intersects(g, p.buffer(rad)):
            return False
    return True


def build(cell, m, lod):
    sf = surfaces(cell)
    yard = sf.get("yard")
    if yard is None or yard.is_empty:
        return
    r = rng(cell, "courtyards")

    for pts, wm in PATHS:
        line = LineString(pts).buffer(PATH_W * wm, cap_style=2, join_style=2)
        worn = line.intersection(yard)
        if worn.is_empty or worn.area < 4:
            continue
        mat = "gravel" if r.random() < 0.5 else "soil"
        # soil reads orange under the sun: keep its tint near-neutral grey-brown
        tint = "#cbc5b6" if mat == "gravel" else "#b0aca2"
        m.drape(mat, worn, PATH_DZ, 4 if lod == 0 else 10, tint)


def place(cell):
    sf = surfaces(cell)
    g = sf.get("yard")
    for name, x, y, rot, sc in PROPS:
        if not _clear_of(sf, x, y, .5):
            continue
        z = ground(x, y)
        if g is not None and not g.is_empty and shapely.contains(g, Point(x, y)):
            z += 0.06
        yield name, x, y, z, rot, sc