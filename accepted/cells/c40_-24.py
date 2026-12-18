"""Sofia Park quarter, cell c40_-24: yard life of the row-house streets.
Front gardens (soil beds flanking a concrete path), low hedges at the pavement line,
clothes lines and vegetable plots in the back yards, bins at the row ends.
Rows are the identical 3-floor ~100 m2 houses of the 1990s; the bigger 2-floor
houses get a front garden strip instead."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, box as sbox
from ks import D, ground, rng, surfaces

BIG2 = {"w804321082", "w804321083", "w804321084", "w804321089", "w804321090", "w804321092",
        "w171854464", "w171854466", "w171854467", "w804327863", "w804327864", "w804327865"}

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "playground": .06,
       "parking": .0, "carriageway": .0, "bare": .0}


def _z(sf, x, y):
    for k in ("pavement", "path_paved", "path_unpaved", "parking", "carriageway", "grass", "yard", "playground", "wood"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return ground(x, y) + _DZ[k]
    return ground(x, y) + .06


def _front(b):
    """(p, q, n, L) of the edge that faces the street: free, closest to a road."""
    es = [e for e in b.edges if e["party"] < .5] or b.edges
    e = min(es, key=lambda e: (e.get("road_dist", 99), -e["len"]))
    p = np.asarray(b.ring[e["i"]], float); q = np.asarray(b.ring[(e["i"] + 1) % len(b.ring)], float)
    n = np.asarray(e["normal"], float); n = n / (np.linalg.norm(n) or 1)
    return p, q, n, e["len"]


def _ok(pts, bx):
    for x, y, *_ in pts:
        if x < bx[0] - 2 or x > bx[2] + 2 or y < bx[1] - 2 or y > bx[3] + 2:
            return False
    return True


def build(cell, m, lod):
    bx = D.cells[cell]["bounds"]
    for b in D.in_cell("buildings", cell):
        r = rng(b.id, "yard")
        row = b["area"] <= 130 and b["levels"] == 3
        big = b["id"] in BIG2
        if not (row or big):
            continue
        p, q, n, L = _front(b)
        if L < 1.4:
            continue
        d = (q - p) / (np.linalg.norm(q - p) or 1)
        mid = (p + q) / 2
        dep = 1.9 if row else 1.5          # ground.barriers puts the garden fence ~2 m out
        # concrete path from the door to the fence gate
        pw = .65
        path = Polygon([p + d * -pw + n * .2, p + d * pw + n * .2, mid + d * pw + n * dep, mid - d * pw + n * dep])
        if not _ok(list(path.exterior.coords), bx):
            continue
        m.drape("paving_slab", path, .10, 2.0)
        # soil beds flanking the path
        for s in (-1, 1):
            u0, u1 = sorted((s * (pw + .25), s * (L / 2 - .3)))
            bed = Polygon([p + d * u0 + n * .45, p + d * u1 + n * .45, p + d * u1 + n * (dep - .3), p + d * u0 + n * (dep - .3)])
            if _ok(list(bed.exterior.coords), bx):
                m.drape("soil", bed, .10, 2.0)
        # back yard: clothes line or vegetable plot on part of the row
        t = r.random()
        if t < .45:
            off = -2.2
            a0, a1 = -L / 4, L / 4
            A, B = mid + d * a0 - n * off, mid + d * a1 - n * off
            if _ok([(A[0], A[1]), (B[0], B[1])], bx) and lod == 0:
                za, zb = ground(A[0], A[1]), ground(B[0], B[1])
                m.tube("metal", [(A[0], A[1], za), (A[0], A[1], za + 2.1)], .05, 5)
                m.tube("metal", [(B[0], B[1], zb), (B[0], B[1], zb + 2.1)], .05, 5)
                m.tube("metal", [(A[0], A[1], za + 2.0), (B[0], B[1], zb + 2.0)], .012, 4)
                m.tube("metal", [(A[0], A[1], za + 1.7), (B[0], B[1], zb + 1.7)], .012, 4)
        elif t < .7:
            off = -2.6
            g = Polygon([mid - d * 2 - n * off, mid + d * 2 - n * off, mid + d * 2 - n * (off + 2.2), mid - d * 2 - n * (off + 2.2)])
            if _ok(list(g.exterior.coords), bx):
                m.drape("soil", g, .09, 2.0)


def place(cell):
    sf = surfaces(cell)
    out = []
    for b in D.in_cell("buildings", cell):
        if not (b["area"] <= 130 and b["levels"] == 3):
            continue
        r = rng(b.id, "bin")
        if r.random() >= .55:
            continue
        p, q, n, L = _front(b)
        if L < 1.4:
            continue
        x, y = p + (q - p) * .85 + n * 1.1
        out.append(("furniture/bin_steel" if r.random() < .6 else "furniture/bin_stone", x, y, _z(sf, x, y), r.uniform(0, 180), 1.0))
        if r.random() < .3:
            out.append(("furniture/trashbag", x + .5, y + .2, _z(sf, x, y), 0, 1.0))
    out.append(("furniture/container", 6277, -6314, ground(6277, -6314) + .06, 12, 1.0))
    out.append(("furniture/bench", 6283, -6260, _z(sf, 6283, -6260), 90, 1.0))
    out.append(("furniture/bench", 6372, -6262, _z(sf, 6372, -6262), 90, 1.0))
    return out