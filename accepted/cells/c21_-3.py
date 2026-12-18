"""c21_-3: the little park by Борис Карадимчев (worn path, flower beds, benches),
the fence of the big building site, the cafe terrace of the "52" shop and the
washing lines and beds behind the two old houses."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng
from ks import roads as R

BOX = (2400.0, -2200.0, 2600.0, -2000.0)
GRANITE = "#8f8b86"
FENCE = "#7d8a92"
FENCE_D = "#5d666d"
POLE = "#79837c"
CANVAS = ["#a8523f", "#5b7c8a", "#b7b19f", "#7a8a5c"]


def _cellpoly():
    x0, y0, x1, y1 = BOX
    return Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def _fence(m, pts, gate_at=None, gate_w=3.5, skip=None):
    """Construction fence: posts every 3 m, a sheet panel between them; one gap for the gate.
    skip(point) True drops a bay (traffic lane, building footprint)."""
    ring = list(pts) + [pts[0]]
    for i in range(len(ring) - 1):
        a, b = ring[i], ring[i + 1]
        L = math.dist(a, b)
        if L < 2.5:
            continue
        n = max(1, int(L // 3.0))
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            p = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
            q = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            if gate_at and math.dist(mid, gate_at) < gate_w / 2:
                continue
            if skip and any(skip(pt) for pt in (p, mid, q)):
                continue
            if _on_box(p) and _on_box(q):
                continue                                     # the cell edge is not a street
            zp, zq = ground(*p), ground(*q)
            m.box("metal", (p[0], p[1], zp + 1.05), (.07, .07, 2.1), 0, color=FENCE_D)
            m.quad("metal", (p[0], p[1], zp + .35), (q[0], q[1], zq + .35),
                   (q[0], q[1], zq + 2.0), (p[0], p[1], zp + 2.0), color=FENCE)
            m.quad("metal", (q[0], q[1], zp + .35), (p[0], p[1], zp + .35),
                   (p[0], p[1], zp + 2.0), (q[0], q[1], zq + 2.0), color=FENCE)


def _on_box(p):
    x0, y0, x1, y1 = BOX
    e = .05
    return abs(p[0] - x0) < e or abs(p[0] - x1) < e or abs(p[1] - y0) < e or abs(p[1] - y1) < e


def _cafe_terrace(m, cell, r):
    """Tables and parasols on the pavement in front of the cafe named in the data."""
    for b in D.in_cell("buildings", cell):
        if b["id"] != "w1240249680":
            continue
        pois = [p for p in b["pois"] if p["kind"] == "amenity=cafe"]
        if not pois:
            continue
        e = b["edges"][pois[0]["edge"]]
        i = e["i"]
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        d = (q[0] - p[0], q[1] - p[1])
        L = math.hypot(*d)
        d = (d[0] / L, d[1] / L)
        n = (d[1], -d[0])                                   # outward for a counter-clockwise ring
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if Polygon(b["ring"]).contains(Point(mid[0] + n[0], mid[1] + n[1])):
            n = (-n[0], -n[1])
        c = (mid[0] + n[0] * 3.2, mid[1] + n[1] * 3.2)
        for k, t in enumerate((-2.0, 2.0)):
            x, y = c[0] + d[0] * t, c[1] + d[1] * t
            z = ground(x, y) + .13
            m.revolve("metal", [(0.04, 0), (0.04, .72), (0.42, .72), (0.42, .75), (0.04, .75)], (x, y, z), 10, "#8d8a84")
            m.tube("metal", [(x, y, z), (x, y, z + 2.3)], .03, 6, color=POLE)
            m.revolve("fabric", [(0.02, 2.3), (1.2, 1.95), (1.2, 1.9), (0.02, 2.25)], (x, y, z), 10, r.choice(CANVAS))
            for sx, sy in ((.8, 0), (-.8, 0), (0, .8), (0, -.8)):
                m.box("plastic", (x + sx, y + sy, z + .22), (.38, .38, .44), 0, color="#6e7071")


def _garden(m, cell, bid, r):
    """Washing line and two kitchen beds behind an old house."""
    b = D.by_id.get(bid) if hasattr(D, "by_id") else next(x for x in D.in_cell("buildings", cell) if x["id"] == bid)
    c = Point(b["centre"])
    bp = [Polygon(x["ring"]) for x in D.in_cell("buildings", cell)]
    x, y = None, None
    def free(tx, ty):
        pts = ((tx, ty), (tx - 3, ty), (tx + 3, ty), (tx - 1, ty - 3), (tx + 1.5, ty - 3.2), (tx + 2.4, ty - 1.8))
        return not R.in_lane(tx, ty, .6) and not any(g.contains(Point(*p)) for p in pts for g in bp)
    for dx, dy in ((5, 5), (-5, 5), (5, -5), (-5, -5), (8, 0), (0, 8), (-8, 0), (0, -8)):
        tx, ty = c.x + dx, c.y + dy
        if free(tx, ty):
            x, y = tx, ty
            break
    if x is None:
        q = R.push_out(c.x + 4, c.y + 4, .6)
        if q is None or any(g.contains(Point(*q)) for g in bp):
            return
        x, y = q
    z = ground(x, y)
    for (px, py) in ((x - 3, y), (x + 3, y)):
        m.tube("metal", [(px, py, ground(px, py)), (px, py, ground(px, py) + 2.0)], .04, 6, color=POLE)
    zl = ground(x - 3, y) + 1.95
    m.tube("metal", [(x - 3, y, zl), (x + 3, y, zl)], .012, 5, color="#4a4a48")
    m.quad("fabric", (x - 1.2, y, zl), (x - .3, y, zl), (x - .3, y, zl - .8), (x - 1.2, y, zl - .8), color="#c9c2b2")
    for (bx, by) in ((x - 1.0, y - 3.0), (x + 1.5, y - 3.2)):
        bed = Polygon([(bx, by), (bx + 2.4, by), (bx + 2.4, by + 1.4), (bx, by + 1.4)])
        m.drape("soil", bed, .12, 1.0)
        for k in range(4):                                    # a few rows of greens
            m.box("flat", (bx + .4 + k * .55, by + .7, ground(bx, by) + .3),
                  (.35, .35, .36), 0, color="#557d49")


def build(cell, m, lod):
    if lod >= 1:
        return                                          # fence and terrace are near-view detail
    r = rng(cell, "detail")
    cellbox = _cellpoly()
    # worn path through the park
    path = [(2405, -2140), (2425, -2128), (2450, -2112), (2472, -2096), (2492, -2082), (2505, -2075)]
    if lod == 0:
        m.ribbon("gravel", path, 1.8, lambda xs, ys: ground(xs, ys) + 0.08)
        for (bx, by) in ((2432, -2122), (2472, -2094)):
            bed = Polygon([(bx + 2.2 * math.cos(a), by + 2.2 * math.sin(a)) for a in
                           [2 * math.pi * k / 12 for k in range(12)]])
            m.drape("soil", bed, .10, 1.0)
            m.prism("stone", [(bx + 2.35 * math.cos(a), by + 2.35 * math.sin(a)) for a in
                              [2 * math.pi * k / 12 for k in range(12)]],
                    ground(bx, by), ground(bx, by) + .18, color=GRANITE, top=False)
    _cafe_terrace(m, cell, r)
    for a in D.in_cell("areas", cell):
        if a["kind"] == "landuse=construction":
            g = Polygon(a["ring"], a["holes"]).intersection(cellbox)
            if g.is_empty:
                continue
            for part in (g.geoms if hasattr(g, "geoms") else [g]):
                if part.geom_type != "Polygon" or part.area < 200:
                    continue
                bp = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
                _fence(m, list(part.exterior.coords), gate_at=(2540, -2112),
                       skip=lambda pt: R.in_lane(pt[0], pt[1], .6) or any(g.contains(Point(*pt)) for g in bp))
    _garden(m, cell, "m2257017845", r)
    _garden(m, cell, "w406671760", r)


def place(cell):
    out = []
    for x, y, rot in ((2424, -2127, 30), (2452, -2110, 30), (2474, -2095, 220), (2494, -2081, 220)):
        out.append(("furniture/bench", x, y, ground(x, y) + .06, rot, 1.0))
    out.append(("furniture/bin_steel", 2430, -2129, ground(2430, -2129) + .06, 0, 1.0))
    out.append(("furniture/bin_steel", 2478, -2098, ground(2478, -2098) + .06, 0, 1.0))
    for x, y in ((2432, -2119.5), (2434.5, -2124), (2429.5, -2124),
                 (2472, -2091.5), (2474.5, -2096), (2469.5, -2096)):
        out.append(("trees/shrub", x, y, ground(x, y) + .06, 0, 1.0))
    return out