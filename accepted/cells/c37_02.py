"""c37_02 — the police (Пътна полиция) long block, the 1950s houses of Тинтява and the
towers of Самоков 1 / Изток 3. The yard in front of the police station and the paths between
the towers are bare: this file puts benches and bins along the paved paths and a row of seats
on the police forecourt, and lays a small paved apron so the forecourt reads as a plaza."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, roads, surfaces

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}
_SEAT = ("grass", "yard", "wood", "path_unpaved", "path_paved", "pavement")


def _cls(x, y, sf):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, pt): return k
    return None


def _ok(x, y, sf, bx, park):
    if not (bx[0] + .6 <= x <= bx[2] - .6 and bx[1] + .6 <= y <= bx[3] - .6): return False
    if roads.in_lane(x, y, .3): return False
    if park is not None and park.buffer(1.2).covers(Point(x, y)): return False
    return _cls(x, y, sf) in _SEAT


def _dz(x, y, sf):
    return _DZ.get(_cls(x, y, sf) or "", 0.0)


def _along(out, sf, bx, r, poly, step, off, name, p, park):
    ring = list(poly.exterior.coords)[:-1]
    for i in range(len(ring)):
        p0, p1 = ring[i], ring[(i + 1) % len(ring)]
        d = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if d < step * .5: continue
        c = poly.centroid
        for k in range(int(d // step)):
            if r.random() > p: continue
            t = (k + r.uniform(.25, .75)) * step / d
            x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            tx, ty = (p1[0] - p0[0]) / d, (p1[1] - p0[1]) / d
            s = 1 if (c.x - x) * (-ty) + (c.y - y) * tx < 0 else -1
            xx, yy = x - ty * s * off, y + tx * s * off
            if _ok(xx, yy, sf, bx, park):
                out.append((name, round(xx, 2), round(yy, 2), round(ground(xx, yy) + _dz(xx, yy, sf), 2),
                            round(math.degrees(math.atan2(-s * tx, s * ty)), 1), 1.0))
                break


def build(cell, m, lod):
    if lod > 1: return
    # paved apron on the south-west face of the police block, so the forecourt is a plaza
    a, b = (5698.8, -1146.3), (5720.9, -1180.9)                 # edge 7 of the ring, entrance side
    d = ((b[0] - a[0]) / 41.1, (b[1] - a[1]) / 41.1)
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    n = (-.844, -.537)                                           # away from the building
    q = Polygon([(mid[0] + d[0] * u + n[0] * v, mid[1] + d[1] * u + n[1] * v)
                 for u, v in ((-16, 0), (16, 0), (16, 3.5), (-16, 3.5))])
    m.drape("paving", q, .16, 2)


def place(cell):
    sf = surfaces(cell); bx = D.cells[cell]["bounds"]
    park = sf.get("parking")
    r = rng(cell, "detail")
    out = []
    # benches and bins along the paved paths
    g = sf.get("path_paved")
    for q in list(getattr(g, "geoms", [g] if g is not None else [])):
        if q is None or q.is_empty or q.area < 60: continue
        _along(out, sf, bx, r, q, 26.0, 1.2, "furniture/bench", .4, park)
        _along(out, sf, bx, r, q, 45.0, 1.0, "furniture/bin_steel", .5, park)
    # a row of seats on the police forecourt, facing the plaza
    a, b = (5698.8, -1146.3), (5720.9, -1180.9)
    d = ((b[0] - a[0]) / 41.1, (b[1] - a[1]) / 41.1)
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    n = (-.844, -.537)
    for u in (-12, -4, 4, 12):
        x, y = mid[0] + d[0] * u + n[0] * 1.8, mid[1] + d[1] * u + n[1] * 1.8
        if _ok(x, y, sf, bx, park):
            out.append(("furniture/bench", round(x, 2), round(y, 2), round(ground(x, y) + .16, 2),
                        round(math.degrees(math.atan2(n[1], n[0])), 1), 1.0))
    for u in (-8, 8):
        x, y = mid[0] + d[0] * u + n[0] * 2.6, mid[1] + d[1] * u + n[1] * 2.6
        if _ok(x, y, sf, bx, park):
            out.append(("furniture/bin_steel", round(x, 2), round(y, 2), round(ground(x, y) + .16, 2), 0.0, 1.0))
    # bins at the two ends of the car park
    for x, y in ((5633, -1090), (5754, -1090)):
        if _ok(x, y, sf, bx, park):
            out.append(("furniture/bin_steel", x, y, round(ground(x, y) + _dz(x, y, sf), 2), 0.0, 1.0))
    return out