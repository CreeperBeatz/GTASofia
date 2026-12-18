"""Cell c-4_04: the shopping row of ул. Любляна (Fantastico, Любляна 40/42) and the villa streets
Загребска / Калояново behind it (Ovcha kupel South).

A 1970s brick block, a 2000s retail-and-flats building, big retail boxes with parking, and old
family houses with deep yards and garage rows on the side lanes. What the generic modules leave
empty here: worn paving from the pavement to every front door and shop door, gravel drives to the
garages, front flower beds, clothes lines in the back yards, bins at the shop entrances.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W, PATH_DZ = 1.3, .11
DRIVE_W, DRIVE_DZ = 3.2, .08
POLE_H = 2.3
UTIL_KINDS = ("garage", "carport", "shed", "roof")
VILLA_KINDS = ("house", "yes")
SHOP_KINDS = ("retail", "commercial", "office")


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


def build(cell, m, lod):
    cb = cell_box(cell)
    roads = _road_lines(cell)
    blds = D.in_cell("buildings", cell)
    others = [Polygon(b.ring).buffer(.4) for b in blds if b.kind not in UTIL_KINDS]
    for o in others: shapely.prepare(o)
    step = 2 if lod == 0 else 8

    # ---- front paths (houses) and gravel drives (garages / sheds)
    for b in blds:
        if (b.area or 0) > 430 or (b.levels or 0) > 4: continue
        E = [e for e in (b.edges or []) if e.get("road")]
        if not E or not roads: continue
        e = min(E, key=lambda e: e.get("road_dist", 99))
        if e.get("party", 0) > .5: continue
        r = rng(b.id, "door")
        ring = b.ring; i = e["i"]
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        d = p + (q - p) * (.38 + .24 * r.random())
        n = np.asarray(e["normal"], float)
        L, rec = min(roads, key=lambda t: t[0].distance(Point(d)))
        s = L.project(Point(d)); rp = np.array(L.interpolate(s).coords[0])
        w_road = rec.get("width", 6.0) or 6.0
        t1 = float(np.hypot(*(d - rp))) - w_road / 2 - .35
        is_util = b.kind in UTIL_KINDS
        w, dz, mat, tmin = (DRIVE_W, DRIVE_DZ, "gravel", .8) if is_util else (PATH_W, PATH_DZ, "paving", 1.2)
        if t1 < tmin: continue
        g = _strip(d + n * .25, d + n * t1, w).intersection(cb)
        if g.is_empty or g.area < 1.0: continue
        if any(o.intersects(g) for o in others): continue
        m.drape(mat, g, dz, step)

    # ---- worn paving from the pavement to the shop doors on Любляна / Калояново
    for b in blds:
        if b.kind not in SHOP_KINDS: continue
        E = [e for e in (b.edges or []) if e.get("road")]
        if not E or not roads: continue
        e = min(E, key=lambda e: e.get("road_dist", 99))
        if e.get("party", 0) > .5: continue
        ring = b.ring; i = e["i"]
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        d = p + (q - p) * .5
        L, rec = min(roads, key=lambda t: t[0].distance(Point(d)))
        s = L.project(Point(d)); rp = np.array(L.interpolate(s).coords[0])
        w_road = rec.get("width", 6.0) or 6.0
        t1 = float(np.hypot(*(d - rp))) - w_road / 2 - .35
        if t1 < 1.0: continue
        n = (d - rp) / (float(np.hypot(*(d - rp))) or 1)
        g = _strip(rp + n * (w_road / 2 + .3), d, 2.0).intersection(cb)
        if g.is_empty or g.area < 1.0: continue
        if any(o.intersects(g) for o in others): continue
        m.drape("paving", g, PATH_DZ, step)

    if lod == 0:
        inner = cb.buffer(-3)
        villas = []
        for b in blds:
            if b.kind not in VILLA_KINDS or (b.area or 0) > 300: continue
            E = [e for e in (b.edges or []) if e.get("road")]
            if not E: continue
            e = min(E, key=lambda e: e.get("road_dist", 99))
            if e.get("party", 0) > .5: continue
            villas.append((b, e))

        # ---- front flower beds beside some doors
        for b, e in villas:
            r = rng(b.id, "garden")
            if r.random() > .5: continue
            ring = b.ring; i = e["i"]
            p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
            d = p + (q - p) * (.38 + .24 * rng(b.id, "door").random())
            n = np.asarray(e["normal"], float)
            t = np.array([-n[1], n[0]])
            c = d + n * 1.8 + t * (2.2 + r.random() * 2.5) * (1 if r.random() < .5 else -1)
            g = _strip(c - t * 1.4, c + t * 1.4, 1.5)
            if g is None or not inner.contains(g): continue
            if any(o.intersects(g) for o in others): continue
            m.drape("soil", g, .09, 2, "#8a7a62")

        # ---- clothes lines in the back yards
        for b, e in villas:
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
    """Bins at the shop entrances and by the ATM pair on Любляна."""
    cb = cell_box(cell).buffer(-6)
    S = surfaces(cell)
    spots = []
    for bid, dx, dy in (("w498621144", -10, 14), ("w218455251", 8, -12), ("w167323599", -6, -20)):
        b = D.by_id.get(bid)
        if b: spots.append((np.asarray(b.centre, float) + np.array([dx, dy]), b))
    for p in D.points.get("atm", []):
        if p["cell"] == cell: spots.append((np.array([p["x"], p["y"]]) + np.array([1.5, 0]), None))
    for c, b in spots:
        if not cb.contains(Point(c).buffer(1.2)): continue
        if any(Polygon(bb.ring).buffer(.3).covers(Point(c)) for bb in D.in_cell("buildings", cell)): continue
        p = R.push_out(c[0], c[1], .8)
        if p is None or R.in_lane(p[0], p[1], .3): continue
        z = float(ground(p[0], p[1]))
        if S.get("pavement") is not None and S["pavement"].contains(Point(p)): z += .13
        ang = math.degrees(math.atan2(*(np.array((b["centre"][1] - p[1], b["centre"][0] - p[0]))[::-1]))) if b else 90.0
        yield "furniture/bin_steel", p[0], p[1], z, ang, 1.0