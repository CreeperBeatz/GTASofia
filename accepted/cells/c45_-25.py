"""c45_-25 — villa rows on the Зефир lane plus the Камбаните wood on the south edge.

Front paths and gravel drives like c45_-24, one car per yard, and where the wood starts a worn
dirt track into the trees with a bench and a bin at the entrance: this is the forest the
neighbourhood walks the dog in.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PAV = .09
DRV = .09


def _lines(cell):
    L = []
    for r in D.in_cell("roads", cell):
        if r.get("kind") in ("residential", "service") and not r.get("bridge"):
            L.append((LineString([p[:2] for p in r["pts"]]), r["width"]))
    return L


def _near(lines, x, y):
    best = None
    for L, w in lines:
        d = L.distance(Point(x, y))
        if best is None or d < best[0]:
            t = L.project(Point(x, y))
            a, b = L.interpolate(max(0, t - .5)), L.interpolate(min(L.length, t + .5))
            p = L.interpolate(t); best = (d, (p.x, p.y), math.degrees(math.atan2(b.y - a.y, b.x - a.x)), w)
    return best


def _strip(p, q, w):
    p, q = np.asarray(p, float), np.asarray(q, float)
    d = q - p
    n = float(np.hypot(*d))
    if n < .4: return None
    d /= n
    nv = np.array([-d[1], d[0]])
    return Polygon([p - nv * w / 2, q - nv * w / 2, q + nv * w / 2, p + nv * w / 2])


def _road_side(b, lines):
    ed = [e for e in b.edges or [] if e.get("road")]
    if not ed: return None
    e = min(ed, key=lambda e: e.get("road_dist") or 99)
    ring = b.ring
    i = e["i"]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    near = _near(lines, *mid)
    if not near or near[0] > 26: return None
    cx = sum(x for x, _ in ring) / len(ring)
    cy = sum(y for _, y in ring) / len(ring)
    ux, uy = near[1][0] - cx, near[1][1] - cy
    n = math.hypot(ux, uy) or 1
    return mid, (ux / n, uy / n), near


def build(cell, m, lod):
    if lod: return
    bx = cell_box(cell)
    lines = _lines(cell)
    bs = D.in_cell("buildings", cell)
    hs = unary_union([b.poly() for b in bs])
    for b in bs:
        if b.get("kind") not in ("house", "yes", "detached"): continue
        rs = _road_side(b, lines)
        if not rs: continue
        mid, u, (d, pt, ang, w) = rs
        rr = rng(b.id, "drive")
        nx, ny = -u[1], u[0]
        if rr.random() < .62:
            g = _strip((mid[0] + u[0] * .7, mid[1] + u[1] * .7),
                       (pt[0] - u[0] * (w / 2 + .4), pt[1] - u[1] * (w / 2 + .4)), 1.0)
            if g:
                g = g.difference(hs.buffer(-.2)).intersection(bx)
                if g.area > 3: m.drape("paving_slab", g, PAV, step=2.5)
        if rr.random() < .5:
            s0 = np.array([mid[0] + u[0] * 1.2, mid[1] + u[1] * 1.2]) + np.array([nx, ny]) * 2.1
            s1 = np.array([pt[0] - u[0] * (w / 2 + .4), pt[1] - u[1] * (w / 2 + .4)]) + np.array([nx, ny]) * 2.1
            g = _strip(tuple(s0), tuple(s1), 2.6)
            if g:
                g = g.difference(hs.buffer(-.2)).intersection(bx)
                if g.area > 6: m.drape("gravel", g, DRV, step=3, color="#d0cec8")
    # the wood: a worn track from the service road into the trees, 1.2 m wide, dirt
    wp = None
    for a in D.in_cell("areas", cell):
        if a["area"] > 20000 and a.get("ring"):
            wp = Polygon(a["ring"])
    if wp:
        svc = [t for t in lines if t[0].length > 60] or lines
        d0, pt0, ang0, w0 = _near(svc, wp.centroid.x, wp.centroid.y)
        entry = wp.exterior.interpolate(wp.exterior.project(Point(pt0)))
        ux, uy = wp.centroid.x - entry.x, wp.centroid.y - entry.y
        n = math.hypot(ux, uy) or 1
        ux, uy = ux / n, uy / n
        deep = (entry.x + ux * 22, entry.y + uy * 22)
        q = LineString([(pt0[0] - ux * (w0 / 2 + .3), pt0[1] - uy * (w0 / 2 + .3)), entry, deep])
        g = q.buffer(0.6, cap_style=2).intersection(bx)
        if g.area > 3: m.drape("gravel", g, .05, step=2.5, color="#dcd8d0")


def place(cell):
    lines = _lines(cell)
    hs = unary_union([b.poly() for b in D.in_cell("buildings", cell)])
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes", "detached"): continue
        rs = _road_side(b, lines)
        if not rs: continue
        mid, u, (d, pt, ang, w) = rs
        rr = rng(b.id, "car")
        if d < 22 and rr.random() < .45:
            x = pt[0] - u[0] * (w / 2 + 2.4) + (-u[1]) * (rr.random() * 2 - 1) * 1.5
            y = pt[1] - u[1] * (w / 2 + 2.4) + (u[0]) * (rr.random() * 2 - 1) * 1.5
            if R.in_lane(x, y):
                po = R.push_out(x, y)
                if not po: continue
                x, y = po
            yield "vehicles/" + rr.choice(["hatch", "saloon", "logan", "wagon", "compact", "punto", "hatch5", "minivan"]), \
                  round(x, 1), round(y, 1), round(ground(x, y), 2), round(ang, 1), 1.0
        if rr.random() < .30:
            x = mid[0] + u[0] * 1.6 + (-u[1]) * 1.1
            y = mid[1] + u[1] * 1.6 + (u[0]) * 1.1
            if not R.in_lane(x, y):
                yield "furniture/bin_steel", round(x, 1), round(y, 1), round(ground(x, y), 2), round(ang, 1), 1.0
    # the transport shed on the lane: a bus shelter and a bin
    tb = D.by_id.get("w405202908")
    if tb:
        rs = _road_side(tb, lines)
        if rs:
            mid, u, (d, pt, ang, w) = rs
            x, y = mid[0] + u[0] * 3.2, mid[1] + u[1] * 3.2
            if not R.in_lane(x, y):
                yield "furniture/shelter", round(x, 1), round(y, 1), round(ground(x, y), 2), round(ang, 1), 1.0
                yield "furniture/bin_steel", round(x + 1.5, 1), round(y + .4, 1), round(ground(x, y), 2), round(ang, 1), 1.0
    # bench + bin at the head of the wood track, on the grass beside it
    for a in D.in_cell("areas", cell):
        if a.get("ring") and a["area"] > 20000:
            wp = Polygon(a["ring"])
            svc = [t for t in lines if t[0].length > 60] or lines
            d0, pt0, ang0, w0 = _near(svc, wp.centroid.x, wp.centroid.y)
            entry = wp.exterior.interpolate(wp.exterior.project(Point(pt0)))
            ux, uy = wp.centroid.x - entry.x, wp.centroid.y - entry.y
            n = math.hypot(ux, uy) or 1
            x, y = entry.x - uy / n * 2.0 + ux / n * 1.0, entry.y + ux / n * 2.0 + uy / n * 1.0
            yield "furniture/bench_iron", round(x, 1), round(y, 1), round(ground(x, y), 2), round(ang0, 1), 1.0
            yield "furniture/bin_steel", round(x - uy / n * 1.2, 1), round(y + ux / n * 1.2, 1), round(ground(x, y), 2), round(ang0, 1), 1.0
            break