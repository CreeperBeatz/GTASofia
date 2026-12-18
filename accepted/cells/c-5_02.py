"""Cell c-5_02: the village grid west of бул. Никола Петков - small houses of the 1930s-70s on
Лазурна / Средорек / Иван Ведър, the row of 1959 kuchnia blocks, the Cantek office with its
mapped parking, and a retail pavilion on the boulevard. What the generic modules leave empty:
worn paving from the pavement to every front door, gravel drives into the yards, front flower
beds, clothes lines, the worn footpath along the kuchnia row, the Cantek entrance paving and
bins by the row doors.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W, PATH_DZ = 1.3, .11          # worn footpath: width, height above the terrain
DRIVE_W, DRIVE_DZ = 3.2, .08        # gravel driveway to a garage / shed
SOIL_DZ = .09
POLE_H = 2.3                        # clothes-line poles
UTIL_KINDS = ("garage", "carport", "shed", "warehouse", "roof")
VILLA_KINDS = ("house", "yes")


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


def _door(b, e):
    """Point on the road-facing edge where the front door / gate is."""
    r = rng(b.id, "door")
    ring = b.ring; i = e["i"]
    p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
    return p + (q - p) * (.38 + .24 * r.random())


def _fronts(cell):
    """(building, road-facing edge, nearest road line, width) for small buildings that face a street."""
    out = []
    roads = _road_lines(cell)
    if not roads: return out
    for b in D.in_cell("buildings", cell):
        if b.kind in ("industrial", "office", "retail", "commercial"): continue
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
    others = [Polygon(b.ring).buffer(.4) for b in D.in_cell("buildings", cell)
              if b.kind not in ("garage", "carport", "shed")]
    for o in others: shapely.prepare(o)
    step = 2 if lod == 0 else 8

    # ---- front paths and gravel drives
    for b, e, L, w_road in fronts:
        r = rng(b.id, "door")
        d = _door(b, e)
        n = np.asarray(e["normal"], float)
        s = L.project(Point(d)); rp = np.array(L.interpolate(s).coords[0])
        t1 = float(np.hypot(*(d - rp))) - w_road / 2 - .35
        is_util = b.kind in UTIL_KINDS
        w, dz, mat, tmin = (DRIVE_W, DRIVE_DZ, "gravel", .8) if is_util else (PATH_W, PATH_DZ, "paving", 1.2)
        if t1 < tmin: continue
        g = _strip(d + n * .25, d + n * t1, w).intersection(cb)
        if g.is_empty or g.area < 1.0: continue
        if any(o.intersects(g) for o in others): continue
        m.drape(mat, g, dz, step)

    # ---- worn footpath along the 1959 kuchnia row (the long low blocks)
    for b in D.in_cell("buildings", cell):
        if (b.area or 0) < 300 or (b.levels or 0) > 3: continue
        E = [e for e in (b.edges or []) if e.get("road") and e.get("party", 0) <= .5]
        if not E: continue
        e = min(E, key=lambda e: e.get("road_dist", 99))
        ring = b.ring; i = e["i"]
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        n = np.asarray(e["normal"], float)
        if float(np.hypot(*(q - p))) < 15: continue
        g = _strip(p + n * 1.6, q + n * 1.6, 1.2).intersection(cb)
        if g.is_empty or g.area < 4: continue
        if any(o.intersects(g) for o in others): continue
        m.drape("gravel", g, .07, step)

    # ---- Cantek entrance paving: door to the parking / pavement
    off = D.by_id.get("w224202746")
    if off is not None:
        E = [e for e in (off.edges or []) if e.get("road")]
        if E:
            e = min(E, key=lambda e: e.get("road_dist", 99))
            ring = off.ring; i = e["i"]
            p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
            d = p + (q - p) * .5
            n = np.asarray(e["normal"], float)
            tgt = np.asarray(d + n * 14, float)
            g = _strip(d + n * .3, tgt, 2.6).intersection(cb)
            if not g.is_empty and g.area > 3 and not any(o.intersects(g) for o in others):
                m.drape("paving", g, PATH_DZ, step)

    if lod == 0:
        inner = cb.buffer(-3)
        villas = [(b, e, L) for b, e, L, _ in fronts if b.kind in VILLA_KINDS and (b.area or 0) < 300]

        # ---- front flower beds beside some doors
        for b, e, L in villas:
            r = rng(b.id, "garden")
            if r.random() > .55: continue
            d = _door(b, e)
            n = np.asarray(e["normal"], float)
            t = np.array([-n[1], n[0]])
            c = d + n * 1.8 + t * (2.2 + r.random() * 2.5) * (1 if r.random() < .5 else -1)
            g = _strip(c - t * 1.4, c + t * 1.4, 1.5)
            if g is None or not inner.contains(g): continue
            if any(o.intersects(g) for o in others): continue
            m.drape("soil", g, SOIL_DZ, 2, "#8a7a62")

        # ---- clothes lines in the back yards
        for b, e, L in villas:
            r = rng(b.id, "line")
            if r.random() > .35: continue
            n = np.asarray(e["normal"], float)
            c0 = np.asarray(b.centre, float)
            c = c0 - n * (max(b.box) / 2 + 4.5 + r.random() * 3)
            if not cb.buffer(-5).contains(Point(c).buffer(3.2)): continue
            if any(o.distance(Point(c)) < 2.0 for o in others): continue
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
                       (B[0] + nn[0], B[1] + nn[1], za + .03), (B[0] + nn[0], B[1] + nn[1], zb2 + .03))


def place(cell):
    """Bins by the kuchnia row doors and the Cantek entrance."""
    cb = cell_box(cell).buffer(-6)
    S = surfaces(cell)
    r = rng(cell, "bins")
    bld = D.in_cell("buildings", cell)

    # one bin per kuchnia block, a bit to the side of its road-facing edge
    for b in bld:
        if (b.area or 0) < 300 or (b.levels or 0) > 3: continue
        E = [e for e in (b.edges or []) if e.get("road") and e.get("party", 0) <= .5]
        if not E: continue
        e = min(E, key=lambda e: e.get("road_dist", 99))
        ring = b.ring; i = e["i"]
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        n = np.asarray(e["normal"], float)
        c = p + (q - p) * (.25 + .5 * rng(b.id, "binpos").random()) + n * 2.2
        if not cb.contains(Point(c).buffer(1.0)): continue
        if any(Polygon(bb.ring).buffer(.4).covers(Point(c)) for bb in bld): continue
        if R.in_lane(c[0], c[1], .5): continue
        q2 = R.push_out(c[0], c[1], .7)
        if q2 is None: continue
        z = float(ground(q2[0], q2[1]))
        if S.get("pavement") is not None and S["pavement"].contains(Point(q2)): z += .13
        yield "furniture/bin_steel", q2[0], q2[1], z, r.uniform(0, 360), 1.0

    # a bin by the Cantek door
    off = D.by_id.get("w224202746")
    if off is not None:
        c = np.asarray(off.centre, float) + np.array([6, -4])
        if cb.contains(Point(c).buffer(1.0)) and not R.in_lane(c[0], c[1], .5) \
           and not any(Polygon(bb.ring).buffer(.4).covers(Point(c)) for bb in bld):
            p = R.push_out(c[0], c[1], .7)
            if p is not None:
                z = float(ground(p[0], p[1]))
                if S.get("pavement") is not None and S["pavement"].contains(Point(p)): z += .13
                yield "furniture/bin_steel", p[0], p[1], z, r.uniform(0, 360), 1.0