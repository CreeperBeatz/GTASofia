"""Cell c-15_-2 — a forest shoulder with one track, one hut and 187 mapped trees.

Almost nothing is missing here; the layer that is: a worn spur from the hut door
to the track, a flat gravel standing patch in front of it, one bench under the
nearest tree and two shrubs where a garden was cleared. Nothing touches the
traffic lane; heights from ground(x, y).
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point

from ks import D, ground, rng, surfaces

PATH_DZ = 0.09
PATH_W = 0.62
PAD_DZ = 0.07

TRACK = [(-4668, -1943), (-4722, -1862), (-4764, -1801)]

PROPS = [
    ("furniture/bench", -4783.0, -1963.5, 200, 0.95),
    ("trees/shrub", -4791.0, -1959.0, 0, 0.9),
    ("trees/shrub", -4782.0, -1968.0, 0, 1.0),
]


def _clear_of(sf, x, y, rad=0.4):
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
    r = rng(cell, "hut")
    ground_area = None
    for k in ("yard", "grass", "wood"):
        g = sf.get(k)
        if g is not None and not g.is_empty:
            ground_area = g if ground_area is None else shapely.union(ground_area, g)
    tr = LineString(TRACK)
    worn, pad = None, None
    hut = D.by_id.get("m1521318036")
    if hut is not None:
        ring = hut.ring
        i0 = min(range(len(ring)), key=lambda i: tr.distance(Point(ring[i])))
        p = ring[i0]
        c = tr.interpolate(tr.project(Point(p)))
        n = np.array([p[0] - c.x, p[1] - c.y]); n = n / (np.hypot(*n) or 1)
        end = (c.x + n[0] * 1.3, c.y + n[1] * 1.3)
        mid = ((p[0] + end[0]) / 2 + .6, (p[1] + end[1]) / 2 - .4)
        worn = LineString([p, mid, end]).buffer(PATH_W, cap_style=2).intersection(ground_area)
        pad = shapely.buffer(Point(p), 2.6).intersection(ground_area)
    if worn is not None and not worn.is_empty and worn.area > 3:
        m.drape("soil", worn, PATH_DZ, 4 if lod == 0 else 10, None)
    if lod:                       # lod 1: paths only
        return
    if pad is not None and not pad.is_empty and pad.area > 6:
        m.drape("gravel", pad, PAD_DZ, 4 if lod == 0 else 10, "#c4bcae")


def place(cell):
    sf = surfaces(cell)
    yard = sf.get("yard"); grass = sf.get("grass")
    for name, x, y, rot, sc in PROPS:
        if not _clear_of(sf, x, y, .5):
            continue
        z = ground(x, y)
        for g in (yard, grass):
            if g is not None and not g.is_empty and shapely.contains(g, Point(x, y)):
                z += 0.06
                break
        yield name, x, y, z, rot, sc
