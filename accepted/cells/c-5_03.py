"""Cell c-5_03: villa streets Витошка поляна / Любляна behind бул. Никола Петков (Ovcha kupel South).

Old family houses of the 1930s-80s with deep gardens, garages and sheds in the yards, a
kindergarten with its own fenced plot, the район-office row and small shops on Любляна.
What the generic modules leave empty here: worn paving from the pavement to every front
door, gravel drives to the garages, front flower beds, clothes lines in the back yards,
worn footpaths from the yard gates, and the kindergarten sand box.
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

    # ---- worn footpaths from the yard gates to the houses behind them
    gates = [p for p in D.points.get("gate", []) if p["cell"] == cell] + \
            [p for p in D.points.get("lift_gate", []) if p["cell"] == cell]
    houses = [b for b in D.in_cell("buildings", cell) if b.kind in VILLA_KINDS]
    for gp in gates:
        g0 = Point(gp["x"], gp["y"])
        near = min(houses, key=lambda b: g0.distance(Point(b["centre"]))) if houses else None
        if near is None or g0.distance(Point(near["centre"])) > 30: continue
        c = np.asarray(near["centre"], float)
        v = c - np.array([gp["x"], gp["y"]]); dv = float(np.hypot(*v))
        if dv < 4: continue
        end = c - v / dv * min(8, dv * .5)           # stop before the house
        g = _strip((gp["x"], gp["y"]), end, 1.1).intersection(cb)
        if g.is_empty or g.area < 1.0: continue
        if any(o.intersects(g) for o in others): continue
        if R.in_lane(gp["x"], gp["y"], .3): continue
        m.drape("gravel", g, .05, step)

    if lod == 0:
        inner = cb.buffer(-3)
        villas = [(b, e, L) for b, e, L, _ in fronts if b.kind in VILLA_KINDS and (b.area or 0) < 300]

        # ---- front flower beds beside some doors
        for b, e, L in villas:
            r = rng(b.id, "garden")
            if r.random() > .5: continue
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

        # ---- kindergarten sand box (ЧДГ „Цветен ден“): sand plot with timber edge
        kdg = None
        for a in D.in_cell("areas", cell):
            if "Цветен" in str((a.get("tags") or {}).get("name", "")):
                kdg = Polygon(a["ring"]); break
        if kdg is not None and kdg.area > 200:
            kb = Polygon(D.by_id["w176777882"].ring).buffer(1.0) if D.by_id.get("w176777882") else None
            free = kdg.difference(kb) if kb is not None else kdg
            c = np.asarray(free.representative_point().coords[0], float)
            s = 1.9
            box = _strip(c - np.array([s, 0]), c + np.array([s, 0]), 2 * s)
            if box is not None and kdg.contains(box):
                m.drape("sand", box, .15, 2, "#d9c9a2")   # above the grass drape (.06)
                z = ground(c[0], c[1])
                for (ex, ey, sx, sy) in ((0, -s, 2 * s + .1, .1), (s, 0, .1, 2 * s + .1),
                                          (0, s, 2 * s + .1, .1), (-s, 0, .1, 2 * s + .1)):
                    m.box("wood", (c[0] + ex, c[1] + ey, z + .13), (sx, sy, .26), rot=0.0)


def place(cell):
    """Bins by the район building and the Magnum yard; a bench under the trees by Любляна."""
    cb = cell_box(cell).buffer(-6)
    S = surfaces(cell)
    for bid, dx, dy in (("w1036856194", -8, 6), ("w437507669", 6, -8)):
        b = D.by_id.get(bid)
        if not b: continue
        c = np.asarray(b.centre, float) + np.array([dx, dy])
        if not cb.contains(Point(c).buffer(1.2)): continue
        if any(Polygon(bb.ring).buffer(.3).covers(Point(c)) for bb in D.in_cell("buildings", cell)): continue
        p = R.push_out(c[0], c[1], .8)
        if p is None or R.in_lane(p[0], p[1], .3): continue
        z = float(ground(p[0], p[1]))
        if S.get("pavement") is not None and S["pavement"].contains(Point(p)): z += .13
        yield "furniture/bin_steel", p[0], p[1], z, 30.0, 1.0