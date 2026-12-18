"""c-16_04: village-style quarter on the slope (Дъга / Планета / Поглед).
Worn earth paths from doors to the road, clothes lines and little fenced kitchen
gardens in the backyards, gravel aprons in front of the garage rows, benches under
the street trees. Heights from ground(); nothing in lanes or inside buildings."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.affinity import rotate as srot, translate as strans
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

# worn paths from these houses towards the nearest street
PATH_IDS = ["w175119839", "w175119741", "w175119777", "w175119692", "w410959813",
            "w175119674", "w175119717", "w410959809", "w175119747", "w175119665",
            "w410959273", "w175119704", "m1513119396", "w175119660", "w175119696",
            "w176146000", "w176145920", "w175119725", "w410670532", "w175119681"]
# clothes lines in the backyards
LINE_IDS = ["w175119839", "w175119747", "w175119665", "w175119704", "w175119717", "w410959813", "w176145920"]
# kitchen gardens: soil bed, low hedge along the sides, two fruit trees
GARDEN_IDS = ["w175119660", "w175119777", "w176145949"]
# gravel aprons in front of the outbuildings
APRON_IDS = ["w441302842", "m1503519296", "m1513119396"]

DZ = .09                  # above the grass sheet (GRASS_DZ = .06), 2 cm clear of it


def _line(r):
    return LineString([p[:2] for p in r["pts"]])


def _roads(cell):
    """every drivable street near this cell, including ones that start in the next cell"""
    near = cell_box(cell).buffer(30)
    out = []
    for r in R.drivable():
        if r.get("kind") in ("footway", "steps"):
            continue
        L = _line(r)
        if L.intersects(near):
            out.append((r, L))
    return out


def _nearest(pt, roads):
    best = None
    for r, L in roads:
        d = pt.distance(L)
        if best is None or d < best[0]:
            best = (d, L)
    return best


def _door_point(b):
    ed = b.get("entrances") or []
    ring = b.ring
    if ed:
        i = ed[0]["edge"]; at = ed[0].get("at", 0)
        p0, p1 = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p0, p1) or 1.0
        return Point(p0[0] + (p1[0] - p0[0]) / L * at, p0[1] + (p1[1] - p0[1]) / L * at)
    me = b.main_edge()
    if me:
        i = me["i"]; p0, p1 = ring[i], ring[(i + 1) % len(ring)]
        return Point((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    return None


def _free_spot(c, u, bpolys, box, r_min=4.0, r_max=24.0):
    """first point along c + u*t that is free ground (outside buildings, out of lanes, inside the cell)"""
    for t in np.arange(r_min, r_max, .7):
        p = (c[0] + u[0] * t, c[1] + u[1] * t)
        if not box.contains(Point(p)):
            continue
        if any(q.contains(Point(p)) for q in bpolys):
            continue
        if R.in_lane(p[0], p[1], .8):
            continue
        return Point(p), t
    return None, None


def _back(c, roads):
    """unit vector from the nearest road towards the building centre"""
    d, L = _nearest(c, roads)
    q = L.interpolate(L.project(c))
    u = np.array([c.x - q.x, c.y - q.y]); n = np.linalg.norm(u)
    if n < 1e-6:
        return None
    return u / n


def build(cell, m, lod):
    sf = surfaces(cell)
    bx = cell_box(cell)
    box = bx.buffer(1.0)
    roads = _roads(cell)
    car = sf.get("carriageway")
    pav = sf.get("pavement")
    bpolys = [Polygon(b.ring) for b in D.in_cell("buildings", cell)]
    bunion = shapely.union_all(bpolys)
    by_id = {b.id: b for b in D.in_cell("buildings", cell)}

    # ---- worn earth paths door -> street
    for bid in PATH_IDS:
        b = by_id.get(bid)
        if b is None:
            continue
        r = rng(bid, "path")
        poly = Polygon(b.ring)
        dp = _door_point(b) or poly.representative_point()
        d, L = _nearest(dp, roads)
        if d < 4.5 or d > 55:
            continue
        q = L.interpolate(L.project(dp))
        u = np.array([q.x - dp.x, q.y - dp.y]); n = np.linalg.norm(u)
        if n < 1e-6:
            continue
        u /= n
        mid = Point((dp.x + q.x) / 2 - u[1] * r.uniform(-1.6, 1.6), (dp.y + q.y) / 2 + u[0] * r.uniform(-1.6, 1.6))
        line = LineString([dp, mid, q]).buffer(.55, cap_style=2, join_style=1)
        g = line.difference(poly.buffer(.3)).difference(bunion.buffer(.2))
        if car is not None:
            g = g.difference(car.buffer(.15))
        if pav is not None:
            g = g.difference(pav.buffer(.15))
        g = g.intersection(bx)
        if g.is_empty or g.area < 3:
            continue
        m.drape("soil", g, DZ, 8 if lod else 4)

    # ---- gravel aprons before the outbuildings
    for bid in APRON_IDS:
        b = by_id.get(bid)
        if b is None:
            continue
        g = Polygon(b.ring).buffer(2.6, join_style=2).difference(Polygon(b.ring).buffer(.1))
        if car is not None:
            g = g.difference(car.buffer(.1))
        if pav is not None:
            g = g.difference(pav.buffer(.1))
        g = g.difference(bunion).intersection(bx)
        if not g.is_empty and g.area > 4:
            m.drape("gravel", g, DZ, 8 if lod else 4)

    # ---- clothes lines behind the houses
    for bid in [] if lod else LINE_IDS:
        b = by_id.get(bid)
        if b is None:
            continue
        r = rng(bid, "line")
        poly = Polygon(b.ring); c = poly.centroid
        u = _back(c, roads)
        if u is None:
            continue
        p, t = _free_spot((c.x, c.y), u, bpolys, box, 3.0, 16.0)
        if p is None:
            continue
        t += 1.2
        px, py = c.x + u[0] * t, c.y + u[1] * t
        v = (-u[1], u[0])
        a = (px + v[0] * 1.6, py + v[1] * 1.6); bb = (px - v[0] * 1.6, py - v[1] * 1.6)
        if not (box.contains(Point(a)) and box.contains(Point(bb))):
            continue                                              # keep the line inside the cell
        za, zb = ground(*a), ground(*bb)
        for (x, y), z in ((a, za), (bb, zb)):
            m.box("wood", (x, y, z + .8), (.09, .09, 1.7), 0, "#8a7a68")
        m.tube("rail", [[a[0], a[1], za + 1.62], [bb[0], bb[1], zb + 1.62]], .008, 4)
        for k in range(2):                                              # a couple of cloths on the line
            f = .3 + .4 * k
            cx = a[0] + (bb[0] - a[0]) * f; cy = a[1] + (bb[1] - a[1]) * f
            cz = za + (zb - za) * f
            m.quad("fabric", [cx - v[0] * .35, cy - v[1] * .35, cz - .05], [cx + v[0] * .35, cy + v[1] * .35, cz - .05],
                   [cx + v[0] * .3, cy + v[1] * .3, cz - .75], [cx - v[0] * .3, cy - v[1] * .3, cz - .75],
                   r.choice(["#b9c4ce", "#c9b795", "#a8483a", "#e6e0d2"]))

    # ---- kitchen gardens: soil bed, hedge along the sides, two fruit trees
    for bid in [] if lod else GARDEN_IDS:
        b = by_id.get(bid)
        if b is None:
            continue
        r = rng(bid, "garden")
        poly = Polygon(b.ring); c = poly.centroid
        u = _back(c, roads)
        if u is None:
            continue
        p, t = _free_spot((c.x, c.y), u, bpolys, box, 3.0, 18.0)
        if p is None:
            continue
        t += 4.5
        gc = (c.x + u[0] * t, c.y + u[1] * t)
        ang = math.degrees(math.atan2(u[1], u[0]))
        bed = strans(srot(shapely.geometry.box(-3.4, -2.2, 3.4, 2.2), ang, origin=(0, 0)), gc[0], gc[1])
        if not box.contains(bed):
            continue
        m.drape("soil", bed, DZ, 2)
        v = (-u[1], u[0])
        for s in (-1, 1):                                               # low hedge just outside the bed
            P = np.array([[gc[0] - u[0] * 3.4 + v[0] * s * 2.45, gc[1] - u[1] * 3.4 + v[1] * s * 2.45],
                          [gc[0] + u[0] * 3.4 + v[0] * s * 2.45, gc[1] + u[1] * 3.4 + v[1] * s * 2.45]])
            z = [ground(*q) for q in P]
            kit.hedge(m, P, z, .85, lod, rng(bid, "hedge", s), half=.35)
        for k in (-1, 1):                                               # two fruit trees in the bed
            tp = (gc[0] + u[0] * k * 2.0 + v[0] * (k if k > 0 else -1) * .9,
                  gc[1] + u[1] * k * 2.0 + v[1] * (k if k > 0 else -1) * .9)
            kit.add(m, "tree/fruit", min(lod, 1), (tp[0], tp[1], ground(*tp) + .05), r.uniform(0, 360), .8 + .3 * r.random())


def place(cell):
    roads = _roads(cell)
    box = cell_box(cell).buffer(.5)
    bpolys = [Polygon(b.ring) for b in D.in_cell("buildings", cell)]
    taken = []
    # benches under the trees that stand by the street
    for p in sorted(D.points["tree"], key=lambda q: (q["x"], q["y"])):
        if p.get("cell") != cell or len(taken) >= 4:
            continue
        tp = Point(p["x"], p["y"])
        d, L = _nearest(tp, roads)
        if d < 3.5 or d > 14:
            continue
        q = L.interpolate(L.project(tp))
        u = np.array([q.x - tp.x, q.y - tp.y]); n = np.linalg.norm(u)
        if n < 1e-6:
            continue
        u /= n
        bp = (tp.x + u[0] * 1.9, tp.y + u[1] * 1.9)
        if not box.contains(Point(bp)) or any(g.contains(Point(bp)) for g in bpolys) or R.in_lane(bp[0], bp[1], .6):
            continue
        if any(math.dist(bp, t) < 14 for t in taken):
            continue
        taken.append(bp)
        yield "furniture/bench", bp[0], bp[1], ground(*bp) + .06, math.degrees(math.atan2(-u[1], -u[0])), .95 + .1 * rng(bp[0], bp[1], "bsc").random()
    # a bin where two paths meet the road
    for bid in ("w175119839", "w175119777"):
        b = D.by_id.get(bid)
        if b is None:
            continue
        poly = Polygon(b.ring); c = poly.centroid
        u = _back(c, roads)
        if u is None:
            continue
        bp = (c.x - u[0] * 6.0, c.y - u[1] * 6.0)
        if box.contains(Point(bp)) and not any(g.contains(Point(bp)) for g in bpolys) and not R.in_lane(bp[0], bp[1], .6):
            yield "furniture/bin_steel", bp[0], bp[1], ground(*bp) + .06, rng(bid, "bin").uniform(0, 360), 1.0