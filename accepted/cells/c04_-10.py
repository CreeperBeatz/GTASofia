"""c04_-10 Boyana East (Кумата / Калоянова крепост / Подграмада): a village-mahala of one-family houses
with yards, two kindergartens and a row of garages on Калоянова крепост.
Cell details: worn gravel footpaths from the street to each front door, concrete aprons in front of the
garages, clotheslines with laundry in side yards, soil flowerbeds with shrubs at the kindergartens.
place(): benches on the pavement under the street trees, bins by the kindergartens and the garages,
a couple of cars parked in the garage yard."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

HOUSE = ("house", "detached", "semidetached_house", "yes")
GARAGE = ("garage", "garages")
KINDER = ("w171190061", "w402789976")
LAUNDRY = ["#d8d3c8", "#b9c4cb", "#c9b8a8", "#a9b0ba", "#cfd6d2"]


def _road_edges(b):
    """Edges that face a street, with midpoint and outward normal."""
    ring = b["ring"]; out = []
    for e in b["edges"]:
        if not e.get("road") and e.get("road_dist", 99) > 25: continue
        i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        out.append((((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), e["normal"], e["len"], math.atan2(q[1] - p[1], q[0] - p[0])))
    return out


def build(cell, m, lod):
    if lod >= 2: return
    sf = surfaces(cell)
    open_g = shapely.union_all([sf[c] for c in ("yard", "grass") if c in sf and not sf[c].is_empty])
    carrs = shapely.union_all([sf[c] for c in ("carriageway", "pavement") if c in sf and not sf[c].is_empty])
    step = 4.0 if lod == 0 else 8.0
    for b in D.in_cell("buildings", cell):
        kind = b["kind"]; edges = _road_edges(b)
        if not edges: continue
        mid, (nx, ny), L, ang = edges[0][0], tuple(edges[0][1]), edges[0][2], edges[0][3]
        tx, ty = math.cos(ang), math.sin(ang)
        r = rng(b["id"], "cell")
        if kind in HOUSE:
            # worn gravel footpath from the yard edge to the front door
            if r.random() < .45:
                g = shapely.LineString([mid, (mid[0] + nx * 12, mid[1] + ny * 12)]).buffer(.65, cap_style=2).intersection(open_g)
                if not g.is_empty and g.area > 2: m.drape("gravel", g, .08, step)
            # clothesline in the side yard
            if lod == 0 and r.random() < .16:
                for s in (1, -1):
                    pt = (mid[0] + tx * s * (L / 2 + 2.0) + nx * 1.6, mid[1] + ty * s * (L / 2 + 2.0) + ny * 1.6)
                    if not open_g.contains(Point(pt)) or Point(pt).distance(carrs) < 1.2: continue
                    z0 = ground(*pt); half = 2.4
                    a = (pt[0] - tx * half, pt[1] - ty * half); bq = (pt[0] + tx * half, pt[1] + ty * half)
                    za, zb = ground(*a), ground(*bq)
                    for (x, y, z) in ((a[0], a[1], za), (bq[0], bq[1], zb)):
                        m.tube("metal_dark", [(x, y, z), (x, y, z + 2.1)], .035, 5)
                    m.tube("metal", [(a[0], a[1], za + 2.05), (bq[0], bq[1], zb + 2.05)], .007, 4)
                    for k in range(3):
                        f = .22 + .28 * k; x = a[0] + (bq[0] - a[0]) * f; y = a[1] + (bq[1] - a[1]) * f
                        z = za + (zb - za) * f + 2.02; h = .9 + .3 * ((k * 7) % 3) / 2
                        m.box("fabric", (x, y, z - h / 2), (.62, .02, h), math.degrees(ang), LAUNDRY[(k + int(r.random() * 5)) % 5])
                    break
        elif kind in GARAGE:
            # concrete apron in front of the garage doors
            g = Polygon([mid, (mid[0] + nx * 0 + tx * L / 2, mid[1] + ny * 0 + ty * L / 2),
                         (mid[0] + nx * 2.6 + tx * L / 2, mid[1] + ny * 2.6 + ty * L / 2),
                         (mid[0] + nx * 2.6 - tx * L / 2, mid[1] + ny * 2.6 - ty * L / 2),
                         (mid[0] - tx * L / 2, mid[1] - ty * L / 2)]).intersection(open_g)
            if not g.is_empty and g.area > 4: m.drape("concrete", g, .08, step)
    # soil flowerbeds with shrubs in front of the two kindergartens
    for kid in KINDER:
        b = D.by_id.get(kid)
        if not b or b["cell"] != cell: continue
        edges = _road_edges(b)
        if not edges: continue
        mid, (nx, ny), L, ang = edges[0][0], tuple(edges[0][1]), edges[0][2], edges[0][3]
        tx, ty = math.cos(ang), math.sin(ang)
        for s in (1, -1):
            u0, u1 = s * L * .12, s * L * .42
            p0 = (mid[0] + tx * u0 + nx * 1.1, mid[1] + ty * u0 + ny * 1.1)
            p1 = (mid[0] + tx * u1 + nx * 1.1, mid[1] + ty * u1 + ny * 1.1)
            p2 = (mid[0] + tx * u1 + nx * 1.9, mid[1] + ty * u1 + ny * 1.9)
            p3 = (mid[0] + tx * u0 + nx * 1.9, mid[1] + ty * u0 + ny * 1.9)
            g = Polygon([p0, p1, p2, p3]).intersection(open_g)
            if g.is_empty or g.area < 1: continue
            m.drape("soil", g, .10, 2.0)
            if lod == 0:
                for k in range(3):
                    f = .2 + .3 * k; x = p0[0] + (p1[0] - p0[0]) * f; y = p0[1] + (p1[1] - p0[1]) * f
                    z = ground(x, y)
                    for da in (ang, ang + math.pi / 2):
                        dx, dy = math.cos(da) * .35, math.sin(da) * .35
                        m.quad("hedge", (x - dx, y - dy, z + .08), (x + dx, y + dy, z + .08),
                               (x + dx, y + dy, z + .55), (x - dx, y - dy, z + .55), uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def place(cell):
    sf = surfaces(cell)
    open_g = shapely.union_all([sf[c] for c in ("yard", "grass") if c in sf and not sf[c].is_empty])
    pav = sf.get("pavement")
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in RO.drivable()
                              if not r["tunnel"] and not r["bridge"]])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b["cell"] == cell])
    def free(x, y, on=None):
        p = Point(x, y)
        return (on is None or on.contains(p)) and not lane.contains(p) and not hs.contains(p)
    # benches on the pavement under two street trees along Калоянова крепост
    trees = sorted([p for p in D.points.get("tree", []) if p["cell"] == cell and -3545 < p["y"] < -3495], key=lambda p: p["x"])
    taken = []
    for t in trees:
        if len(taken) >= 2: break
        if any(abs(t["x"] - q[0]) + abs(t["y"] - q[1]) < 40 for q in taken): continue
        for d in (1.6, 2.2, 2.8, 3.4):
            for sx, sy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                x, y = t["x"] + sx * d, t["y"] + sy * d
                if free(x, y, pav):
                    yield "furniture/bench_iron", x, y, ground(x, y) + .13, math.degrees(math.atan2(-sy, sx)) + 90, 1.0
                    taken.append((t["x"], t["y"]))
                    break
            else: continue
            break
    # bins by the kindergartens and by the garage row
    for kid in KINDER:
        b = D.by_id.get(kid)
        if not b or b["cell"] != cell: continue
        edges = _road_edges(b)
        if not edges: continue
        mid, (nx, ny), L, ang = edges[0][0], tuple(edges[0][1]), edges[0][2], edges[0][3]
        x, y = mid[0] + nx * 1.2 - math.cos(ang) * L * .3, mid[1] + ny * 1.2 - math.sin(ang) * L * .3
        if free(x, y, open_g): yield "furniture/bin_steel", x, y, ground(x, y), math.degrees(ang), 1.0
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in GARAGE: continue
        edges = _road_edges(b)
        if not edges: continue
        mid, (nx, ny), L, ang = edges[0][0], tuple(edges[0][1]), edges[0][2], edges[0][3]
        x, y = mid[0] + nx * 2.0 + math.cos(ang) * (L / 2 - .8), mid[1] + ny * 2.0 + math.sin(ang) * (L / 2 - .8)
        if free(x, y, open_g):
            yield "furniture/bin_steel", x, y, ground(x, y), math.degrees(ang), 1.0
            for car, f in (("vehicles/hatch", -.3), ("vehicles/wagon", .3)):
                cx, cy = mid[0] + nx * 1.7 + math.cos(ang) * f * L, mid[1] + ny * 1.7 + math.sin(ang) * f * L
                if free(cx, cy, open_g): yield car, cx, cy, ground(cx, cy) + .08, math.degrees(ang) + 90, 1.0
                else:
                    cx, cy = mid[0] + nx * 4.5 + math.cos(ang) * f * L, mid[1] + ny * 4.5 + math.sin(ang) * f * L
                    p = Point(cx, cy)
                    if not hs.contains(p):
                        yield car, cx, cy, ground(cx, cy) + (.13 if pav and pav.contains(p) else 0), math.degrees(ang) + 90, 1.0