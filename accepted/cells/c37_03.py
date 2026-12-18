"""c37_03 — the 1960s towers (Самоков, Пиер Дегейтър, Изток), the 1950s-70s brick blocks and
Гостилница "Мерак" on Самоков 14. The courtyards between the towers are bare lawn and the
restaurant has no terrace: this file puts benches and bins along the paved paths, a terrace
with tables and seats in front of the КАФЕ facade and bins by the tower entrances."""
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
    # paved terrace in front of the КАФЕ facade of Гостилница "Мерак" (south-east long edge)
    mid, d, n = (5717.65, -909.05), (.533, .846), (.846, -.533)
    q = Polygon([(mid[0] + d[0] * u + n[0] * v, mid[1] + d[1] * u + n[1] * v)
                 for u, v in ((-9, .3), (9, .3), (9, 4.2), (-9, 4.2))])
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
    # the Мерак terrace: two tables, two benches, one bin on the paved strip
    mid, d, n = (5717.65, -909.05), (.533, .846), (.846, -.533)
    for u in (-2.5, 2.5):
        x, y = mid[0] + d[0] * u + n[0] * 2.2, mid[1] + d[1] * u + n[1] * 2.2
        if _ok(x, y, sf, bx, park):
            out.append(("furniture/picnic_table", round(x, 2), round(y, 2), round(ground(x, y) + .16, 2),
                        round(math.degrees(math.atan2(d[1], d[0])), 1), 1.0))
    for u in (-6, 6):
        x, y = mid[0] + d[0] * u + n[0] * 2.2, mid[1] + d[1] * u + n[1] * 2.2
        if _ok(x, y, sf, bx, park):
            out.append(("furniture/bench", round(x, 2), round(y, 2), round(ground(x, y) + .16, 2),
                        round(math.degrees(math.atan2(-n[1], -n[0])), 1), 1.0))
    x, y = mid[0] + d[0] * 8 + n[0] * 3.2, mid[1] + d[1] * 8 + n[1] * 3.2
    if _ok(x, y, sf, bx, park):
        out.append(("furniture/bin_steel", round(x, 2), round(y, 2), round(ground(x, y) + .16, 2), 0.0, 1.0))
    # benches and bins by the tower entrances in the courtyards
    for cx, cy in ((5686.4, -972.4), (5651.4, -947.4), (5764.5, -890.4), (5614.0, -806.5)):
        for dx, dy, name in ((0, -7, "furniture/bench"), (6, -6, "furniture/bin_steel")):
            x, y = cx + dx, cy + dy
            if _ok(x, y, sf, bx, park):
                out.append((name, x, y, round(ground(x, y) + _dz(x, y, sf), 2), round(math.degrees(math.atan2(cy - y, cx - x)), 1), 1.0))
    return out