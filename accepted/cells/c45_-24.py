"""c45_-24 — villa suburb on the Шибил / Клен / Витошки камбани lanes (Mladost 4 South, Камбаните).

The house archetype and the ground modules do the buildings and the mottled yards; this file adds
what a real villa street has between the map and the house: worn front paths to the doors,
gravel driveways to the side gates, one car per yard, a bin by the painter's door, and the
service yard of the Камбаните office block.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PAV = .09          # front path above terrain: >2 cm over the yard patches, under the pavement
DRV = .09          # gravel driveway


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
    """(edge midpoint, outward unit toward the road, nearest road point/angle/width) or None."""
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
    if lod: return                                    # far away: the yards read fine without drives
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
        if rr.random() < .62:                         # worn front path to the door
            g = _strip((mid[0] + u[0] * .7, mid[1] + u[1] * .7),
                       (pt[0] - u[0] * (w / 2 + .4), pt[1] - u[1] * (w / 2 + .4)), 1.0)
            if g:
                g = g.difference(hs.buffer(-.2)).intersection(bx)
                if g.area > 3: m.drape("paving_slab", g, PAV, step=2.5)
        if rr.random() < .5:                          # gravel driveway, parallel to the path
            s0 = np.array([mid[0] + u[0] * 1.2, mid[1] + u[1] * 1.2]) + np.array([nx, ny]) * 2.1
            s1 = np.array([pt[0] - u[0] * (w / 2 + .4), pt[1] - u[1] * (w / 2 + .4)]) + np.array([nx, ny]) * 2.1
            g = _strip(tuple(s0), tuple(s1), 2.6)
            if g:
                g = g.difference(hs.buffer(-.2)).intersection(bx)
                if g.area > 6: m.drape("gravel", g, DRV, step=3, color="#d0cec8")
    # service yard in front of the office: straight worn slabs where the service road bends,
    # not a blob around the block
    off = D.by_id.get("w863131373")
    if off:
        ed = [e for e in off.edges or [] if e.get("road")]
        if ed:
            e = min(ed, key=lambda e: e.get("road_dist") or 99)
            ring = off.ring
            p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            n = e["normal"]
            g = Polygon([(mid[0] + n[0] * .8, mid[1] + n[1] * .8),
                         (mid[0] + n[0] * 4.5, mid[1] + n[1] * 4.5),
                         (mid[0] + n[0] * 4.5 + (q[0] - p[0]) * .6, mid[1] + n[1] * 4.5 + (q[1] - p[1]) * .6),
                         (mid[0] + n[0] * .8 + (q[0] - p[0]) * .6, mid[1] + n[1] * .8 + (q[1] - p[1]) * .6)])
            g = g.intersection(cell_box(cell))
            if g.area > 4: m.drape("asphalt_old", g, .03, step=3, color="#d8d8d6")


def place(cell):
    lines = _lines(cell)
    hs = unary_union([b.poly() for b in D.in_cell("buildings", cell)])
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "yes", "detached"): continue
        rs = _road_side(b, lines)
        if not rs: continue
        mid, u, (d, pt, ang, w) = rs
        rr = rng(b.id, "car")
        if d < 22 and rr.random() < .45:              # one car parked in the yard, nose to the street
            x = y = None
            for lat in (0, 1.6, -1.6, 3.0, -3.0):
                xx = pt[0] - u[0] * (w / 2 + 2.4) + (-u[1]) * lat
                yy = pt[1] - u[1] * (w / 2 + 2.4) + (u[0]) * lat
                if hs.contains(Point(xx, yy)): continue
                if R.in_lane(xx, yy):
                    po = R.push_out(xx, yy)
                    if not po: continue
                    xx, yy = po
                x, y = xx, yy
                break
            if x is None: continue
            yield "vehicles/" + rr.choice(["hatch", "saloon", "logan", "wagon", "compact", "punto", "hatch5", "minivan"]), \
                  round(x, 1), round(y, 1), round(ground(x, y), 2), round(ang, 1), 1.0
        if rr.random() < .30:                         # a bin by the front path
            x = mid[0] + u[0] * 1.6 + (-u[1]) * 1.1
            y = mid[1] + u[1] * 1.6 + (u[0]) * 1.1
            if not R.in_lane(x, y):
                yield "furniture/bin_steel", round(x, 1), round(y, 1), round(ground(x, y), 2), round(ang, 1), 1.0
    # the painter's door on Витошки камбани: a bench and a bin where the sign says work happens
    b = D.by_id["w405200503"]
    e = b.edges[3]
    ring = b.ring
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    t = 8.7 / max(1e-6, math.dist(p, q))
    x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
    n = e["normal"]
    x, y = x + n[0] * 1.3, y + n[1] * 1.3
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    yield "furniture/bench_iron", round(x, 1), round(y, 1), round(ground(x, y), 2), round(ang, 1), 1.0
    yield "furniture/bin_steel", round(x + 1.6, 1), round(y + 1.6, 1), round(ground(x, y), 2), round(ang, 1), 1.0