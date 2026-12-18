"""Cell c-15_-1 — the three long service slabs and the small shop on the wooded
shoulder above the track.

Adds what the map data leaves empty: worn dirt spurs from every doorway down to
the track, a gravel apron in front of the shop, clothes lines by the sheds, a
bench and a bin under the roadside trees, and a few shrubs where gardens were.
Nothing touches traffic lanes or the inside of buildings; heights from ground(x, y).
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point

from ks import D, ground, rng, surfaces

PATH_DZ = 0.09          # worn dirt over yard/grass (both sit at 0.06): 3 cm clear
PATH_W = 0.85
APRON_DZ = 0.07         # gravel apron over yard
POST_H = 1.9
WIRE_R = 0.012
WIRE_Z = 1.72
SAG = 0.07

# worn spurs: (door point on the outline, end at the track edge) — track is path_unpaved
TRACK = [(-4630, -1637), (-4666, -1673), (-4704, -1710), (-4714, -1705), (-4772, -1755)]
TRACK2 = [(-4704, -1710), (-4644, -1772), (-4605, -1738), (-4666, -1673)]

# clothes lines: (post a, post b, n posts)
LINES = [
    ((-4676.0, -1666.0), (-4669.0, -1663.0), 3),
    ((-4684.0, -1646.0), (-4677.0, -1643.0), 2),
]

# extra furniture for place(): (name, x, y, rot, scale)
PROPS = [
    ("furniture/bench", -4772.5, -1766.0, 115, 0.95),
    ("furniture/bin_steel", -4673.0, -1749.0, 0, 1.0),
    ("furniture/bin_steel", -4631.0, -1704.0, 0, 1.0),
    ("trees/shrub", -4650.0, -1657.0, 0, 0.9),
    ("trees/shrub", -4680.0, -1630.0, 0, 1.0),
    ("trees/shrub", -4786.0, -1752.0, 0, 0.85),
]


def _clear_of(sf, x, y, rad=0.4):
    """True if a disc at (x, y) stays out of buildings, roads, parking and water."""
    p = Point(x, y)
    for k in ("building", "carriageway", "pavement", "parking", "water", "steps"):
        g = sf.get(k)
        if g is None or g.is_empty:
            continue
        if shapely.intersects(g, p.buffer(rad)):
            return False
    return True


def _worn(cell, sf, r):
    """Dirt spurs from the slabs' door edges down to the track, plus the shop apron."""
    ground_area = None
    for k in ("yard", "grass"):
        g = sf.get(k)
        if g is not None and not g.is_empty:
            ground_area = g if ground_area is None else shapely.union(ground_area, g)
    if ground_area is None:
        return None, None
    tr = LineString(TRACK + TRACK2[1:])          # the whole loop as one line
    tr2 = LineString(TRACK2)
    worn = []
    for b in [b for b in D.buildings if b.cell == cell]:
        if b.id in ("m1532218332",):
            continue
        ring = b.ring
        best = None
        for i, p in enumerate(ring):
            for g in (tr, tr2):
                d = g.distance(Point(p))
                if best is None or d < best[0]:
                    c = g.interpolate(g.project(Point(p)))
                    best = (d, p, c)
        if best is None or best[0] > 30:
            continue
        _, p, c = best
        n = np.array([p[0] - c.x, p[1] - c.y])
        ln = np.hypot(*n) or 1.0
        n = n / ln
        end = (c.x + n[0] * 1.2, c.y + n[1] * 1.2)          # stop at the track edge
        mid = ((p[0] + end[0]) / 2 + (r.random() - .5) * 1.5, (p[1] + end[1]) / 2 + (r.random() - .5) * 1.5)
        worn.append(LineString([p, mid, end]).buffer(PATH_W, cap_style=2, join_style=2))
    apron = None
    shop = D.by_id.get("w589917909")
    if shop is not None:
        ring = shop.ring
        c = Point(shop.centre)
        # front edge = the one facing the track loop
        i0 = min(range(len(ring)), key=lambda i: min(tr.distance(Point(ring[i])), tr2.distance(Point(ring[i]))))
        p, q = ring[i0], ring[(i0 + 1) % len(ring)]
        m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        n = np.array([m[0] - c.x, m[1] - c.y]); n = n / (np.hypot(*n) or 1)
        out = shapely.buffer(Point(m), 3.2).intersection(
            shapely.buffer(LineString([p, q]).buffer(2.6, cap_style=2), 0.2))
        apron = out if not out.is_empty else None
    worn_g = shapely.intersection(shapely.union_all(worn), ground_area) if worn else None
    if apron is not None:
        apron = shapely.intersection(apron, ground_area)
    return worn_g, apron


def build(cell, m, lod):
    sf = surfaces(cell)
    r = rng(cell, "slabs")
    worn, apron = _worn(cell, sf, r)
    if worn is not None and not worn.is_empty:
        for piece in (worn.geoms if worn.geom_type == "MultiPolygon" else [worn]):
            if piece.area < 3:
                continue
            mat = "soil" if r.random() < .6 else "gravel"
            m.drape(mat, piece, PATH_DZ, 4 if lod == 0 else 10, None if mat == "soil" else "#c4bcae")
    if apron is not None and not apron.is_empty and apron.area > 6:
        m.drape("gravel", apron, APRON_DZ, 4 if lod == 0 else 10, "#c4bcae")

    if lod:                       # lod 1: paths only
        return

    # ---- clothes lines by the sheds
    for (xa, ya), (xb, yb), n in LINES:
        if not all(_clear_of(sf, x, y, .3) for x, y in ((xa, ya), (xb, yb))):
            continue
        ts = [i / (n - 1) for i in range(n)] if n > 1 else [0.0, 1.0]
        posts = [(xa + (xb - xa) * t, ya + (yb - ya) * t) for t in ts]
        for x, y in posts:
            z = ground(x, y)
            m.tube("wood", [(x, y, z), (x, y, z + POST_H)], .045, 6, "#8a7458")
        for i in range(len(posts) - 1):
            x0, y0 = posts[i]; x1, y1 = posts[i + 1]
            z0 = ground(x0, y0) + WIRE_Z; z1 = ground(x1, y1) + WIRE_Z
            zm = (z0 + z1) / 2 - SAG
            m.tube("metal_dark", [(x0, y0, z0), ((x0 + x1) / 2, (y0 + y1) / 2, zm), (x1, y1, z1)],
                   WIRE_R, 4, "#5c5f63", caps=False)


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
