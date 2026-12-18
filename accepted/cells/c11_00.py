"""Cell c11_00 — the four Бс-2-63 slabs and their green courtyards.

Adds the worn everyday layer: dirt paths along the slab entrances towards the
parking rows and the old house on Боянски водопад, plus a bench or two where
the rows meet the wood. Nothing here touches traffic lanes or building interiors.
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
    # along бл.238 (north row) from the west end towards the middle
    ([(360, -1570), (395, -1562), (430, -1555), (465, -1548)], 1.0),
    # бл.237 entrance towards the parking / wood gap
    ([(392, -1524), (420, -1518), (448, -1512)], 0.9),
    # between the 237 and 236 rows, towards the middle playground
    ([(430, -1452), (462, -1447), (492, -1443)], 0.9),
    # бл.236 south entrance towards the Боянски водопад house and office
    ([(540, -1470), (552, -1473), (562, -1475)], 0.8),
    # up the west side of бл.241
    ([(520, -1560), (528, -1540), (534, -1520)], 0.8),
    # small link from the parking towards the 236/237 gap
    ([(470, -1490), (476, -1480), (480, -1470)], 0.7),
]

# extra furniture for place(): (name, x, y, rot, scale)
PROPS = [
    ("furniture/bench", 470.0, -1527.0, 200, 0.95),      # middle playground
    ("furniture/bench", 483.0, -1457.5, 20, 0.95),       # south playground
    ("furniture/bench", 560.0, -1472.5, 250, 0.95),      # by the old house
    ("furniture/bin_steel", 545.0, -1471.0, 0, 1.0),
    ("furniture/bin_steel", 424.0, -1568.5, 0, 1.0),     # north playground
    ("trees/shrub", 566.0, -1466.0, 0, 0.9),
    ("trees/shrub", 569.5, -1465.0, 0, 1.0),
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