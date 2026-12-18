"""c50_-9 — the wooded slope west of the Metro depot: scrub, old tracks and one
industrial shed. The generic modules leave the clearing at the shed bare, so here: a
trail-head bench and bin on the paved pad by the shed, and the worn branches people cut
through the scrub where the track forks.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box, Wall

CELL = "c50_-9"


def _z(x, y, cell):
    s = surfaces(cell)
    for k, dz in (("pavement", .13), ("path_paved", .13), ("yard", .06), ("grass", .06), ("wood", .06),
                  ("parking", .0), ("industrial", .0), ("carriageway", .0), ("bare", .06)):
        g = s.get(k)
        if g is not None and shapely.contains(g, Point(x, y)):
            return ground(x, y) + dz
    return ground(x, y)


def build(cell, m, lod):
    if lod > 1:
        return
    s = surfaces(cell)
    free = shapely.union_all([s[k] for k in ("grass", "wood", "yard") if k in s])
    box = cell_box(cell)
    ways = []
    for a, b in (((8374.0, -3296.0), (8362.0, -3288.0)), ((8362.0, -3288.0), (8352.0, -3278.0)),
                 ((8362.0, -3288.0), (8366.0, -3276.0))):
        ways.append(LineString([a, b]).buffer(.7, cap_style=2))
    worn = shapely.union_all(ways).intersection(free).intersection(box)
    if not worn.is_empty:
        m.drape("soil", worn, dz=.14, step=2)


def place(cell):
    """Trail head by the shed: a bench facing the slope and a bin for the walkers' litter."""
    yield "furniture/bench", 8378.5, -3297.0, _z(8378.5, -3297.0, cell), 205, 1.0
    yield "furniture/bin_steel", 8381.5, -3293.5, _z(8381.5, -3293.5, cell), 0, 1.0