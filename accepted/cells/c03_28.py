"""c03_28: the bl.134-142 tower court on bul. Орион, with the water corner, the
playground and the retail pavilions. Detail added here: paved links from every
tower stair to the street, a gravel promenade along the water, a loop path
around the playground, paved forecourts in front of the market pavilions.
Everything is clipped away from lanes and buildings.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, cell_box
from ks import roads as R

GRAVEL = "#d8d4cc"
PAVING = "#b6b2aa"
WIRE = "#5a564e"

TOWERS = ("w317601793", "w317601794", "w317602759", "w317602762", "w317602764",
          "w317602763", "w317602760", "w26669702", "w317602766")
RETAIL = ((-1084, 4167, 12.0, 7.0), (-1098, 4178, 10.0, 6.0), (-1050, 4156, 8.0, 6.0))


def _safe(cell, gap=0.6):
    bx = sbox(*cell_box(cell).bounds)
    near = bx.buffer(30)
    try:
        lanes = [R.line(r).buffer(r["width"] / 2 - 0.1 + gap, cap_style=2)
                 for r in R.drivable() if not r.get("tunnel") and not r.get("bridge") and R.line(r).intersects(near)]
        lane = unary_union(lanes) if lanes else shapely.Point(1e7, 1e7)
        blds = [b.poly().buffer(-0.3) for b in D.buildings if b.poly().intersects(near)]
        hs = unary_union(blds) if blds else shapely.Point(1e7, 1e7)
        return bx.difference(lane).difference(hs)
    except Exception:
        return bx


def _ent_pts(b):
    ring = b["ring"]
    out = []
    for e in b.get("entrances") or []:
        if e.get("kind") not in ("staircase", "yes"):
            continue
        i = e["edge"] % len(ring)
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.0
        t = min(e.get("at", 1.0), L) / L
        out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def _nearest_road(p, dmax=70.0):
    best, bd = None, dmax
    q = Point(p)
    for r in R.drivable():
        if r.get("tunnel") or r.get("bridge"):
            continue
        ln = R.line(r)
        d = ln.distance(q)
        if d < bd:
            bd, best = d, ln.interpolate(ln.project(q))
    return (best.x, best.y) if best else None


def track(m, safe, pts, width=1.8, dz=0.09, mat="gravel", color=GRAVEL, step=3.0):
    g = LineString(pts).buffer(width / 2, cap_style=1, join_style=2).intersection(safe)
    if g.is_empty or g.area < 3:
        return
    if g.geom_type != "Polygon":
        g = max(g.geoms, key=lambda q: q.area)
    m.drape(mat, g, dz, step, color)


def build(cell, m, lod):
    safe = _safe(cell)
    r = rng(cell, "towers")
    by = {b["id"]: b for b in D.in_cell("buildings", cell)}
    step = 3.0 if lod == 0 else 12.0

    # paved links from every tower stair door to the street
    for bid in TOWERS:
        b = by.get(bid)
        if not b:
            continue
        for e in _ent_pts(b)[:4]:
            t = _nearest_road(e)
            if t and 5.0 < math.dist(e, t) < 70.0:
                mid = ((e[0] + t[0]) / 2 + r.uniform(-2.5, 2.5), (e[1] + t[1]) / 2 + r.uniform(-2.5, 2.5))
                track(m, safe, [e, mid, t], width=2.2, dz=0.15, mat="paving", color=PAVING, step=step)

    # gravel promenade along the water's west bank, then over to the playground
    track(m, safe, [(-1031.5, 4003), (-1031, 4014), (-1032, 4026), (-1035, 4036)], width=1.8, step=step)
    track(m, safe, [(-1032, 4012), (-1046, 4010)], width=1.5, step=step)
    # loop path around the playground
    track(m, safe, [(-1066, 4002.5), (-1046, 4002.5), (-1045.5, 4018), (-1065.5, 4018.5), (-1066, 4002.5)],
          width=1.4, step=step)
    # from the promenade north along the industrial strip towards the tower court
    track(m, safe, [(-1035, 4036), (-1040, 4052), (-1048, 4070)], width=1.4, step=step)

    if lod == 0:
        # paved forecourts in front of the market pavilions
        for x, y, w, d in RETAIL:
            g = sbox(x - w / 2, y - d / 2, x + w / 2, y + d / 2).intersection(safe)
            if not g.is_empty and g.area > 4:
                m.drape("paving", g, 0.15, 2.5, PAVING)
        # a few worn gravel shortcuts across the lawn between the towers
        for a, b2 in (((-1118, 4105), (-1118, 4088)), ((-1158, 4110), (-1158, 4094)),
                      ((-1192, 4064), (-1186, 4050)), ((-1177, 4085), (-1170, 4072))):
            if r.random() < 0.7:
                track(m, safe, [a, ((a[0] + b2[0]) / 2 + r.uniform(-2, 2), (a[1] + b2[1]) / 2)], width=1.2, step=step)


def place(cell):
    safe = _safe(cell)
    by = {b["id"]: b for b in D.in_cell("buildings", cell)}
    r = rng(cell, "props")

    def ok(x, y):
        return safe.contains(Point(x, y))

    # a bin by every tower door, a bench now and then
    for i, bid in enumerate(TOWERS):
        b = by.get(bid)
        if not b:
            continue
        eps = _ent_pts(b)
        if not eps:
            continue
        e = eps[0]
        t = _nearest_road(e, 40.0)
        if not t:
            continue
        d = math.dist(e, t) or 1.0
        bx, byy = e[0] + (t[0] - e[0]) / d * 2.6, e[1] + (t[1] - e[1]) / d * 2.6
        if not ok(bx, byy):
            continue
        rot = math.degrees(math.atan2(t[1] - e[1], t[0] - e[0]))
        if i % 3 == 0:
            yield "furniture/bench_iron", round(bx, 2), round(byy, 2), round(ground(bx, byy), 2), round(rot, 1), 1.0
        else:
            yield "furniture/bin_steel", round(bx, 2), round(byy, 2), round(ground(bx, byy), 2), 0, 1.0
    # benches facing the water, on the promenade
    for x, y, rot in ((-1033.5, 4008, 0), (-1033, 4020, 0), (-1035, 4031, 20), (-1044, 4009, 90)):
        if ok(x, y):
            yield "furniture/bench", x, y, round(ground(x, y), 2), rot, 1.0
    # bins and bike racks by the market pavilions
    for x, y in ((-1082, 4162), (-1096, 4173), (-1049, 4152)):
        if ok(x, y):
            yield "furniture/bin_steel", x, y, round(ground(x, y), 2), 0, 1.0
    for x, y in ((-1086, 4161), (-1100, 4172)):
        if ok(x, y):
            yield "furniture/bike_rack", x, y, round(ground(x, y), 2), r.choice((0, 90)), 1.0
    # bollards keeping cars off the water promenade
    for y in range(4004, 4037, 6):
        x = -1029.6
        if ok(x, y):
            yield "furniture/bollard", x, y, round(ground(x, y), 2), 0, 1.0