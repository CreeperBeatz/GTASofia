"""c35_19 (Марица / Богдан / shop row by Е. Симидчийска): courtyard paths, shop front life.

Worn gravel paths in the pockets between the 1960s blocks and the old houses,
a paved strip in front of the long shop row, bins where the shops are.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces, cell_box

PATH_W = 2.2            # worn courtyard path, m
PATH_DZ = 0.09          # yard is 0.06: stay 3 cm above, no flicker
PAVED_DZ = 0.10         # paving on top of yard

PATHS = [
    [(5248, 2258), (5264, 2258)],                        # courtyard between the 2000s rows
    [(5236, 2208), (5270, 2208)],                        # south yard by the old houses
    [(5252, 2273), (5280, 2273)],                        # south of the dormitory, to Богдан
    [(5300, 2225), (5340, 2225)],                        # courtyard east of Богдан
]

BINS = [(5240, 2372.5), (5290, 2372.5)]
BENCH = (5268, 2272.5, 270.0)


def _free(g, S):
    """Cut away everything that is not open ground."""
    cb = cell_box(S["_cell"])
    g = g.intersection(cb)
    for cls in ("building", "carriageway", "pavement", "path_paved", "path_unpaved",
                "tram_bed", "steps", "cut", "water", "wood", "industrial", "parking"):
        geom = S.get(cls)
        if geom is not None and not geom.is_empty:
            g = g.difference(geom.buffer(0.12))
    return g


def build(cell, m, lod):
    if lod > 0:
        return
    S = dict(surfaces(cell)); S["_cell"] = cell
    r = rng(cell, "paths")

    for pts in PATHS:
        line = LineString(pts)
        g = _free(line.buffer(PATH_W / 2, cap_style=2, join_style=2), S)
        if g.is_empty or g.area < 2:
            continue
        tone = r.uniform(-0.04, 0.04)
        m.drape("gravel", g, PATH_DZ, 3.0, "#%02x%02x%02x" % (
            int(150 + 24 * tone), int(142 + 24 * tone), int(128 + 24 * tone)))


def place(cell):
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, ground(x, y) + PAVED_DZ, (x * 31 + y * 7) % 360, 1.0
    x, y, rot = BENCH
    yield "furniture/bench", x, y, ground(x, y) + PATH_DZ, rot, 1.0