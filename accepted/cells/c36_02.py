"""c36_02 — the park with the bandstand, the church site and the clinic row (Тинтява / Чарлз Дарвин).
The shared modules already plant the trees, fill the car park and put a playground set on the
playgrounds; what the park still misses is the everyday street furniture: benches along the
paths, a ring of seats around the bandstand and bins at the car park. This file adds those,
plus a small paved plaza so the bandstand stands on something."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, roads, surfaces

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_SEAT = ("grass", "yard", "wood", "path_unpaved", "path_paved", "pavement")


def _cls(x, y, sf):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, pt): return k
    return None


def _ok(x, y, sf, bx, allow, park):
    if not (bx[0] + .6 <= x <= bx[2] - .6 and bx[1] + .6 <= y <= bx[3] - .6): return False
    if roads.in_lane(x, y, .3): return False
    if park is not None and park.buffer(1.2).covers(Point(x, y)): return False
    return _cls(x, y, sf) in allow


def _dz(x, y, sf):
    return _DZ.get(_cls(x, y, sf) or "", 0.0)


def _ring(out, sf, bx, r, cx, cy, rad, n, name, park):
    for i in range(n):
        a = 2 * math.pi * i / n + r.uniform(-.25, .25)
        x, y = cx + rad * math.cos(a), cy + rad * math.sin(a)
        if not _ok(x, y, sf, bx, _SEAT, park): continue
        out.append((name, round(x, 2), round(y, 2), round(ground(x, y) + _dz(x, y, sf), 2),
                    round(math.degrees(math.atan2(cy - y, cx - x)), 1), 1.0))


def _along(out, sf, bx, r, poly, step, off, name, p, park):
    """one object per ~step metres along a path edge, on the side away from the path centre"""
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
            s = 1 if (c.x - x) * (-ty) + (c.y - y) * tx < 0 else -1     # side away from centroid
            xx, yy = x - ty * s * off, y + tx * s * off
            if _ok(xx, yy, sf, bx, _SEAT, park):
                out.append((name, round(xx, 2), round(yy, 2), round(ground(xx, yy) + _dz(xx, yy, sf), 2),
                            round(math.degrees(math.atan2(-s * tx, s * ty)), 1), 1.0))
                break


def build(cell, m, lod):
    if lod > 1: return
    # a paved plaza so the bandstand does not stand on bare grass
    plaza = Point(5476.3, -1179.4).buffer(6.5, 24)
    m.drape("paving", plaza, .16, 2)


def place(cell):
    sf = surfaces(cell); bx = D.cells[cell]["bounds"]
    park = sf.get("parking")
    r = rng(cell, "detail")
    out = []
    # the bandstand: a ring of seats facing the music, two bins at the back
    _ring(out, sf, bx, r, 5476.3, -1179.4, 6.0, 6, "furniture/bench", park)
    _ring(out, sf, bx, r, 5476.3, -1179.4, 8.5, 2, "furniture/bin_steel", park)
    # benches and bins along the park paths
    g = sf.get("path_paved")
    for q in list(getattr(g, "geoms", [g] if g is not None else [])):
        if q is None or q.is_empty or q.area < 60: continue
        _along(out, sf, bx, r, q, 24.0, 1.2, "furniture/bench", .45, park)
        _along(out, sf, bx, r, q, 40.0, 1.0, "furniture/bin_steel", .5, park)
    # bins at the edges of the big car park in the south-east
    for x, y in ((5452, -1082), (5497, -1083), (5545, -1082)):
        if _ok(x, y, sf, bx, _SEAT, park):
            out.append(("furniture/bin_steel", x, y, round(ground(x, y) + _dz(x, y, sf), 2), 0.0, 1.0))
    return out