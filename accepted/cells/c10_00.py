"""Cell c10_00 — streets and courtyards around бл. 231/232/11Е/10Е and the CBA shop.

Adds the worn everyday layer the map data does not carry: dirt paths worn between
the tower blocks, the bus stop, the two playgrounds and the shop front door.
Nothing here touches traffic lanes or the inside of buildings.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as SBox

from ks import D, ground, rng, surfaces

# ------------------------------------------------------------------ constants
PATH_DZ = 0.09          # worn dirt over yard (yard sits at 0.06): 3 cm clear
PATH_W = 1.4            # half-width of the worn ribbon

# worn paths: (points, width multiplier) — clipped to the yard, so roads are safe
PATHS = [
    # bus stop (264,-1561) down to the north playground
    ([(266, -1560), (276, -1554), (284, -1547), (285, -1540)], 1.0),
    # north playground to бл.231 entrance
    ([(283, -1530), (270, -1523), (258, -1516), (250, -1509)], 0.9),
    # бл.231 west side across to the бл.11Е shop row
    ([(244, -1508), (234, -1500), (222, -1494), (214, -1492)], 0.9),
    # 11Е courtyard down to бл.10Е
    ([(212, -1491), (215, -1480), (217, -1470), (219, -1463)], 0.8),
    # east playground / fitness station loop, on to бл.232
    ([(291, -1490), (300, -1487), (308, -1484)], 0.8),
    ([(308, -1484), (307, -1474), (306, -1467)], 0.8),
    # up to the CBA shop from the south
    ([(383, -1433), (379, -1429), (374, -1426)], 0.8),
    # 239 entrance towards the wood edge
    ([(330, -1557), (336, -1552), (340, -1546)], 0.7),
]

# extra furniture for place(): (name, x, y, rot, scale)
PROPS = [
    ("furniture/bench", 283.0, -1490.0, 90, 0.95),      # east playground
    ("furniture/bench", 312.5, -1486.5, 250, 0.95),     # fitness station
    ("furniture/bin_steel", 374.5, -1425.0, 0, 1.0),    # CBA front door
    ("furniture/bin_steel", 219.5, -1462.5, 0, 1.0),    # 10Е entrance
    ("furniture/bin_steel", 285.5, -1538.0, 0, 1.0),    # north playground
    ("trees/shrub", 320.0, -1556.5, 0, 1.0),
    ("trees/shrub", 324.5, -1556.0, 0, 0.85),
    ("trees/shrub", 249.0, -1509.5, 0, 0.9),            # 231 entrance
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

    # ---- worn dirt paths, draped 3 cm over the yard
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
            z += 0.06                                      # stands on the yard, not the dirt
        yield name, x, y, z, rot, sc