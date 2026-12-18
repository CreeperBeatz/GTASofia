"""c36_19 (гара Подуяне and the railway zone): forecourt, staff path, underpass life.

A paved forecourt from the road to the station entrance, a gravel service path
between the station and the yard tracks, a bench and bin at the mouth of the
"Подлез гара Подуяне" footway.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces, cell_box

PAVED_W = 3.0           # station forecourt
PAVED_DZ = 0.10         # yard is 0.06: stay above it
GRAVEL_W = 2.5          # service path station <-> tracks
GRAVEL_DZ = 0.09

FORECOURT = [(5408, 2247), (5448, 2247)]
SERVICE = [(5420, 2296), (5423, 2316)]

BENCH = (5512.0, 2290.0, 0.0)
BINS = [(5516.0, 2288.5), (5432.0, 2252.0)]


def _free(g, S):
    """Cut away everything that is not open ground (tracks are not in surfaces; rail zone stays yard)."""
    cb = cell_box(S["_cell"])
    g = g.intersection(cb)
    for cls in ("building", "carriageway", "pavement", "path_paved", "path_unpaved",
                "steps", "cut", "water", "wood", "parking"):
        geom = S.get(cls)
        if geom is not None and not geom.is_empty:
            g = g.difference(geom.buffer(0.12))
    return g


def build(cell, m, lod):
    if lod > 0:
        return
    S = dict(surfaces(cell)); S["_cell"] = cell

    line = LineString(FORECOURT)
    g = _free(line.buffer(PAVED_W / 2, cap_style=2, join_style=2), S)
    if not g.is_empty and g.area > 4:
        m.drape("paving_slab", g, PAVED_DZ, 3.0)

    line = LineString(SERVICE)
    g = _free(line.buffer(GRAVEL_W / 2, cap_style=2, join_style=2), S)
    if not g.is_empty and g.area > 2:
        m.drape("gravel", g, GRAVEL_DZ, 3.0)


def place(cell):
    x, y, rot = BENCH
    yield "furniture/bench", x, y, ground(x, y) + 0.13, rot, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.13, (x * 29 + y * 11) % 360, 1.0