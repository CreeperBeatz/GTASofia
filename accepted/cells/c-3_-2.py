"""Cell c-3_-2: the villa streets Лунна папрат, Прохлада and Еровете (south-west Sofia edge).

Small family houses of the 1960s-80s with deep gardens, rows of garages and carports on the
service lanes, a few 2000s apartment blocks and a low retail pavilion. What the generic
modules leave empty here: the worn paths people actually walk from the pavement to every
front door, gravel driveways to the garages, small front flower beds, clothes lines in the
back yards, and a couple of benches and bins by the car parks.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W, PATH_DZ = 1.3, .10          # worn footpath: width, height above the terrain
DRIVE_W, DRIVE_DZ = 3.2, .07        # gravel driveway to a garage / carport
POLE_H = 2.3                        # clothes-line poles
UTIL_KINDS = ("garage", "carport", "shed")


def _road_lines(cell):
    """[(LineString, record)] of the roads whose centre lies in this cell."""
    out = []
    for r in D.in_cell("roads", cell):
        pts = [p[:2] for p in r["pts"]]
        if len(pts) > 1: out.append((LineString(pts), r))
    return out


def _strip(a, b, w):
    """Rectangle polygon from a to b, w metres wide."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 1e-6: return None
    n = np.array([-d[1], d[0]]) / L * w / 2
    return Polygon([a - n, b - n, b + n, a + n])


def _fronts(cell):
    """(building, road-facing edge, nearest road line, distance wall->road centre) for every
    small building that faces a street: houses get a footpath, garages a driveway."""
    out = []
    roads = _road_lines(cell)
    for b in D.in_cell("buildings", cell):
        k = b.kind
        if k in ("industrial", "office", "retail", "commercial"): continue
        if (b.area or 0) > 430 or (b.levels or 0) > 4: continue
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
    own = {b.id: Polygon(b.ring).buffer(.4) for b in D.in_cell("buildings", cell)
           if b.kind not in ("garage", "carport", "shed")}
    others = list(own.values())
    for o in others: shapely.prepare(o)
    step = 2 if lod == 0 else 8

    # ---- front paths and gravel driveways
    for b, e, L, w_road in fronts:
        r = rng(b.id, "door")
        ring = b.ring; i = e["i"]
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        d = p + (q - p) * (.38 + .24 * r.random())               # the front door
        n = np.asarray(e["normal"], float)
        s = L.project(Point(d)); rp = np.array(L.interpolate(s).coords[0])
        # the strip only makes sense if the road really lies in front of the door
        v = rp - d; along = float(np.dot(v, n))
        lateral = float(np.hypot(*(v - n * along)))
        if along < 1.0 or lateral > 2.5: continue
        if not cb.contains(Point(rp)): continue                   # road outside the cell: strip would be cut
        t1 = along - w_road / 2 - .35                             # stop at the asphalt edge
        is_util = b.kind in UTIL_KINDS
        w, dz, mat, tmin = (DRIVE_W, DRIVE_DZ, "gravel", .8) if is_util else (PATH_W, PATH_DZ, "paving", 1.2)
        if t1 < tmin or t1 > 35: continue
        g = _strip(d + n * .25, d + n * t1, w).intersection(cb)
        if g.is_empty or g.area < 1.0: continue
        if any(o is not own.get(b.id) and o.intersects(g) for o in others): continue
        m.drape(mat, g, dz, step)

    if lod == 0:
        # ---- front flower beds beside some doors, clothes lines in the back yards
        villas = [(b, e, L) for b, e, L, _ in fronts if b.kind in ("house", "yes") and (b.area or 0) < 300]
        inner = cb.buffer(-3)
        for b, e, L in villas:
            r = rng(b.id, "garden")
            if r.random() > .45: continue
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
        for b, e, L in villas:
            r = rng(b.id, "line")
            if r.random() > .3: continue
            n = np.asarray(e["normal"], float)
            c0 = np.asarray(b.centre, float)
            c = c0 - n * (max(b.box) / 2 + 4.0 + r.random() * 3)   # back yard
            if not cb.buffer(-5).contains(Point(c).buffer(3.2)): continue
            if any(o is not own.get(b.id) and o.distance(Point(c)) < 2.0 for o in others): continue
            if R.in_lane(c[0], c[1], 1.0): continue
            t = np.array([-n[1], n[0]])
            for sgn in (-1, 1):                                    # two wooden poles
                p = c + t * sgn * 2.4
                zb = ground(p[0], p[1]); top = zb + POLE_H; a = .05
                for (u0, v0), (u1, v1) in (((-a, -a), (a, -a)), ((a, -a), (a, a)), ((a, a), (-a, a)), ((-a, a), (-a, -a))):
                    m.quad("wood", (p[0] + u0, p[1] + v0, zb), (p[0] + u1, p[1] + v1, zb),
                           (p[0] + u1, p[1] + v1, top), (p[0] + u0, p[1] + v0, top))
            A, B = c - t * 2.4, c + t * 2.4                        # two clothes lines
            for h in (2.18, 1.72):
                za, zb2 = ground(A[0], A[1]) + h, ground(B[0], B[1]) + h
                nn = np.array([t[1], -t[0]]) * .012
                m.quad("metal_dark", (A[0] - nn[0], A[1] - nn[1], za), (B[0] - nn[0], B[1] - nn[1], zb2),
                       (B[0] + nn[0], B[1] + nn[1], zb2 + .03), (A[0] + nn[0], A[1] + nn[1], za + .03))
                m.quad("metal_dark", (B[0] - nn[0], B[1] - nn[1], zb2), (A[0] - nn[0], A[1] - nn[1], za),
                       (A[0] + nn[0], A[1] + nn[1], za + .03), (B[0] + nn[0], B[1] + nn[1], zb2 + .03))


def place(cell):
    """Benches and bins where people actually stand: by the car parks and the shop row."""
    S = surfaces(cell)
    cb = cell_box(cell).buffer(-6)
    roads = _road_lines(cell)
    parks = S.get("parking")
    n = 0
    if parks is not None and not parks.is_empty:
        for g in (parks.geoms if parks.geom_type == "MultiPolygon" else [parks]):
            if g.area < 200: continue
            c = np.asarray(g.centroid.coords[0], float)
            L, rec = min(roads, key=lambda t: t[0].distance(Point(c)))
            s = L.project(Point(c)); rp = np.array(L.interpolate(s).coords[0])
            v = c - rp; d = float(np.hypot(*v))
            if not (4 < d < 40): continue
            p = c + v / d * 6
            if not cb.contains(Point(p).buffer(1.5)) or R.in_lane(p[0], p[1], .5): continue
            yield "furniture/bench", p[0], p[1], ground(p[0], p[1]) + .13, math.degrees(math.atan2(-v[1], -v[0])), 1.0
            q = p + np.array([-v[1], v[0]]) / d * 3.5
            yield "furniture/bin_steel", q[0], q[1], ground(q[0], q[1]) + .05, 0.0, 1.0
            n += 1
            if n >= 2: break
    # bins at the retail pavilion and the office entrance, on the pavement side
    for bid in ("w430867217", "w430867102"):
        b = D.by_id.get(bid)
        if not b: continue
        c = np.asarray(b.centre, float)
        L, rec = min(roads, key=lambda t: t[0].distance(Point(c)))
        s = L.project(Point(c)); rp = np.array(L.interpolate(s).coords[0])
        v = c - rp; d = float(np.hypot(*v))
        if d < 6: continue
        p = rp + v / d * (rec.get("width", 6.0) / 2 + 2.0)
        p = np.asarray(R.push_out(p[0], p[1], .8) or p, float)
        if R.in_lane(p[0], p[1], .3): continue
        if any(Polygon(bb.ring).buffer(.3).covers(Point(p)) for bb in D.in_cell("buildings", cell)): continue
        z = ground(p[0], p[1])
        if S.get("pavement") is not None and S["pavement"].contains(Point(p)): z += .13
        yield "furniture/bin_steel", p[0], p[1], z, math.degrees(math.atan2(v[1], v[0])), 1.0