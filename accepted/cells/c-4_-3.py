"""Cell c-4_-3: the villas of Абанос, Лиляна Барева and the Добри Божилов 26 / 32 row.

A green corner of the quarter: 1-2 floor family houses among big garden trees, a row of
2000s 3-4 floor apartment blocks facing Абанос, one 1970s-80s brick block on Лиляна Барева.
What the generic modules leave empty: worn paths from the pavement to the doors of the row,
small front paths for the villas, clothes lines behind the row houses, a bench and a bin
where the street bends.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W, PATH_DZ = 1.3, .10
POLE_H = 2.3


def _road_lines(cell):
    out = []
    for r in D.in_cell("roads", cell):
        pts = [p[:2] for p in r["pts"]]
        if len(pts) > 1: out.append((LineString(pts), r))
    return out


def _strip(a, b, w):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 1e-6: return None
    n = np.array([-d[1], d[0]]) / L * w / 2
    return Polygon([a - n, b - n, b + n, a + n])


def _fronts(cell):
    out = []
    roads = _road_lines(cell)
    for b in D.in_cell("buildings", cell):
        k = b.kind
        if k in ("industrial", "office", "retail", "commercial"): continue
        if (b.area or 0) > 1000 or (b.levels or 0) > 4: continue
        E = [e for e in (b.edges or []) if e.get("road")]
        if not E: continue
        e = min(E, key=lambda e: e.get("road_dist", 99))
        if e.get("party", 0) > .5: continue
        p = np.asarray(b.ring[e["i"]], float)
        L, rec = min(roads, key=lambda t: t[0].distance(Point(p)))
        out.append((b, e, L, rec.get("width", 6.0) or 6.0))
    return out


def build(cell, m, lod):
    cb = cell_box(cell)
    fronts = _fronts(cell)
    own = {b.id: Polygon(b.ring).buffer(.4) for b in D.in_cell("buildings", cell)}
    others = list(own.values())
    for o in others: shapely.prepare(o)
    step = 2 if lod == 0 else 8

    # ---- worn paths from the pavement to every front door
    for b, e, L, w_road in fronts:
        r = rng(b.id, "door")
        ring = b.ring; i = e["i"]
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        d = p + (q - p) * (.38 + .24 * r.random())
        n = np.asarray(e["normal"], float)
        s = L.project(Point(d)); rp = np.array(L.interpolate(s).coords[0])
        # the strip only makes sense if the road really lies in front of the door
        v = rp - d; along = float(np.dot(v, n))
        lateral = float(np.hypot(*(v - n * along)))
        if along < 1.0 or lateral > 2.5: continue
        if not cb.contains(Point(rp)): continue                   # road outside the cell: strip would be cut
        t1 = along - w_road / 2 - .35                             # stop at the asphalt edge
        if t1 < 1.2 or t1 > 35: continue
        g = _strip(d + n * .25, d + n * t1, PATH_W).intersection(cb)
        if g.is_empty or g.area < 1.0: continue
        if any(o is not own.get(b.id) and o.intersects(g) for o in others): continue
        m.drape("paving", g, PATH_DZ, step)

    if lod == 0:
        inner = cb.buffer(-3)
        villas = [(b, e, L) for b, e, L, _ in fronts if (b.area or 0) < 300 and (b.levels or 0) <= 2]
        for b, e, L in villas:                                    # front flower beds
            r = rng(b.id, "garden")
            if r.random() > .5: continue
            ring = b.ring; i = e["i"]
            p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
            d = p + (q - p) * (.38 + .24 * rng(b.id, "door").random())
            n = np.asarray(e["normal"], float)
            t = np.array([-n[1], n[0]])
            c = d + n * 1.7 + t * (2.0 + r.random() * 2.5) * (1 if r.random() < .5 else -1)
            g = _strip(c - t * 1.3, c + t * 1.3, 1.6)
            if g is None or not inner.contains(g): continue
            if any(o is not own.get(b.id) and o.intersects(g) for o in others): continue
            m.drape("soil", g, .09, 2, "#8a7a62")
        for b, e, L, _ in fronts:                                 # clothes lines behind the row
            r = rng(b.id, "line")
            if r.random() > (b.levels or 2) / 4 * .5: continue
            n = np.asarray(e["normal"], float)
            c0 = np.asarray(b.centre, float)
            c = c0 - n * (max(b.box) / 2 + 4.0 + r.random() * 3)
            if not cb.buffer(-5).contains(Point(c).buffer(3.2)): continue
            if any(o is not own.get(b.id) and o.distance(Point(c)) < 2.0 for o in others): continue
            if R.in_lane(c[0], c[1], 1.0): continue
            t = np.array([-n[1], n[0]])
            for sgn in (-1, 1):
                p = c + t * sgn * 2.4
                zb = ground(p[0], p[1]); top = zb + POLE_H; a = .05
                for (u0, v0), (u1, v1) in (((-a, -a), (a, -a)), ((a, -a), (a, a)), ((a, a), (-a, a)), ((-a, a), (-a, -a))):
                    m.quad("wood", (p[0] + u0, p[1] + v0, zb), (p[0] + u1, p[1] + v1, zb),
                           (p[0] + u1, p[1] + v1, top), (p[0] + u0, p[1] + v0, top))
            A, B = c - t * 2.4, c + t * 2.4
            for h in (2.18, 1.72):
                za, zb2 = ground(A[0], A[1]) + h, ground(B[0], B[1]) + h
                nn = np.array([t[1], -t[0]]) * .012
                m.quad("metal_dark", (A[0] - nn[0], A[1] - nn[1], za), (B[0] - nn[0], B[1] - nn[1], zb2),
                       (B[0] + nn[0], B[1] + nn[1], zb2 + .03), (A[0] + nn[0], A[1] + nn[1], za + .03))
                m.quad("metal_dark", (B[0] - nn[0], B[1] - nn[1], zb2), (A[0] - nn[0], A[1] - nn[1], za),
                       (A[0] + nn[0], A[1] + nn[1], za + .03), (B[0] + nn[0], B[1] + nn[1], zb2 + .03))


def place(cell):
    """A bench where the street bends and a bin by the row of flats."""
    S = surfaces(cell)
    roads = _road_lines(cell)
    cb = cell_box(cell).buffer(-6)
    # bench at the bend of Абанос, on the pavement if there is one
    bend = Point(-2545, -2097)
    L, rec = min(roads, key=lambda t: t[0].distance(bend))
    p = np.asarray(R.push_out(bend.x, bend.y, 2.2) or (bend.x, bend.y), float)
    if not cb.contains(Point(p).buffer(1.5)) and not R.in_lane(p[0], p[1], .5):
        z = ground(p[0], p[1])
        if S.get("pavement") is not None and S["pavement"].contains(Point(p)): z += .13
        s = L.project(Point(p)); rp = np.array(L.interpolate(s).coords[0])
        yield "furniture/bench", p[0], p[1], z, math.degrees(math.atan2(rp[1] - p[1], rp[0] - p[0])), 1.0
    # bin by the middle of the Добри Божилов 26 row
    b = D.by_id.get("w1174569018")
    if b:
        c = np.asarray(b.centre, float)
        L, rec = min(roads, key=lambda t: t[0].distance(Point(c)))
        s = L.project(Point(c)); rp = np.array(L.interpolate(s).coords[0])
        v = c - rp; d = float(np.hypot(*v))
        if d > 6:
            p = rp + v / d * (rec.get("width", 6.0) / 2 + 1.8)
            p = np.asarray(R.push_out(p[0], p[1], .8) or p, float)
            if not R.in_lane(p[0], p[1], .3):
                z = ground(p[0], p[1])
                if S.get("pavement") is not None and S["pavement"].contains(Point(p)): z += .13
                yield "furniture/bin_steel", p[0], p[1], z, math.degrees(math.atan2(v[1], v[0])), 1.0