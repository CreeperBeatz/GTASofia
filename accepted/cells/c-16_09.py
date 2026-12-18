"""c-16_09: the garden-suburb rows (Орхидея / Роза / Димитър Шишманов and the service
lanes between the plots). Worn earth paths from the doors to the street, gravel aprons
before the utility sheds, clothes lines in the backyards, stone gate posts where the
lanes enter the plots, and a bench and bin at the two bus stops. Heights from ground();
nothing raised inside a lane or a building."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

SOIL = "#c9b795"
GRAVEL = "#cfc8ba"
CONCRETE = "#a09c94"
GATE_IDS = ["g1", "g2"]
GATES = [(-4954.41, 201.64), (-4924.13, 287.06)]


def _line(r):
    return LineString([p[:2] for p in r["pts"]])


def _roads(cell):
    near = cell_box(cell).buffer(30)
    return [(r, _line(r)) for r in R.drivable() if _line(r).intersects(near)]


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
        i = ed[0]["edge"]
        at = ed[0].get("at", 0)
        p0, p1 = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p0, p1) or 1.0
        return Point(p0[0] + (p1[0] - p0[0]) / L * at, p0[1] + (p1[1] - p0[1]) / L * at)
    me = b.main_edge()
    if me:
        i = me["i"]
        p0, p1 = ring[i], ring[(i + 1) % len(ring)]
        return Point((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    return None


def _free(x, y, box, bpolys, margin=.6):
    if not box.contains(Point(x, y)):
        return False
    if any(g.contains(Point(x, y)) for g in bpolys):
        return False
    return not R.in_lane(x, y, margin)


def build(cell, m, lod):
    sf = surfaces(cell)
    bx = cell_box(cell)
    box = bx.buffer(1.5)
    roads = _roads(cell)
    car = sf.get("carriageway")
    pav = sf.get("pavement")
    bs = [b for b in D.in_cell("buildings", cell)]
    bpolys = [Polygon(b.ring) for b in bs]
    bunion = shapely.union_all(bpolys)

    # ---- worn earth paths door -> street
    if not lod:
        for b in bs:
            dp = _door_point(b)
            if dp is None:
                continue
            d, L = _nearest(dp, roads)
            if d < 5 or d > 48:
                continue
            q = L.interpolate(L.project(dp))
            u = np.array([q.x - dp.x, q.y - dp.y])
            n = np.linalg.norm(u)
            if n < 1e-6:
                continue
            u /= n
            r = rng(b.id, "path")
            mid = Point((dp.x + q.x) / 2 - u[1] * r.uniform(-1.5, 1.5), (dp.y + q.y) / 2 + u[0] * r.uniform(-1.5, 1.5))
            line = LineString([dp, mid, q]).buffer(.55, cap_style=2, join_style=1)
            g = line.difference(Polygon(b.ring).buffer(.3)).difference(bunion.buffer(.2))
            if car is not None:
                g = g.difference(car.buffer(.15))
            g = g.intersection(box)
            if not g.is_empty and g.area > 3:
                m.drape("soil", g, .02, 8 if lod else 4, SOIL)

    # ---- gravel aprons before the utility sheds
    import ks.build as KB
    for b in bs:
        if KB.arch_of(b) != "utility":
            continue
        g = Polygon(b.ring).buffer(2.4, join_style=2).difference(Polygon(b.ring).buffer(.1))
        if car is not None:
            g = g.difference(car.buffer(.1))
        if pav is not None:
            g = g.difference(pav.buffer(.1))
        g = g.difference(bunion).intersection(box)
        if not g.is_empty and g.area > 4:
            m.drape("gravel", g, .02, 8 if lod else 4, GRAVEL)

    # ---- clothes lines in a few backyards
    if not lod:
        made = 0
        for b in bs:
            if made >= 8:
                break
            r = rng(b.id, "line")
            if r.random() > .30:
                continue
            poly = Polygon(b.ring)
            c = poly.centroid
            d, L = _nearest(c, roads)
            if d < 6:
                continue
            q = L.interpolate(L.project(c))
            u = np.array([c.x - q.x, c.y - q.y])
            n = np.linalg.norm(u)
            if n < 1e-6:
                continue
            u /= n
            t = min(n - 2.5, 12.0)
            if t < 4:
                continue
            px, py = c.x + u[0] * t, c.y + u[1] * t
            v = (-u[1], u[0])
            a = (px + v[0] * 1.6, py + v[1] * 1.6)
            bb = (px - v[0] * 1.6, py - v[1] * 1.6)
            if not (box.contains(Point(*a)) and box.contains(Point(*bb))):
                continue
            if any(R.in_lane(x, y, .4) for x, y in (a, bb)):
                continue
            za, zb = ground(*a), ground(*bb)
            for (x, y), z in ((a, za), (bb, zb)):
                m.box("wood", (x, y, z + .8), (.09, .09, 1.7), 0, "#8a7a68")
            m.tube("rail", [[a[0], a[1], za + 1.62], [bb[0], bb[1], zb + 1.62]], .008, 4)
            for k in range(2):
                f = .3 + .4 * k
                cx = a[0] + (bb[0] - a[0]) * f
                cy = a[1] + (bb[1] - a[1]) * f
                cz = za + (zb - za) * f
                m.quad("fabric", [cx - v[0] * .35, cy - v[1] * .35, cz - .05], [cx + v[0] * .35, cy + v[1] * .35, cz - .05],
                       [cx + v[0] * .3, cy + v[1] * .3, cz - .75], [cx - v[0] * .3, cy - v[1] * .3, cz - .75],
                       r.choice(["#b9c4ce", "#c9b795", "#a8483a", "#e6e0d2"]))
            made += 1

    # ---- stone gate posts where a lane enters the plots
    for g in GATES:
        pt = Point(*g)
        d, L = _nearest(pt, roads)
        if d > 2.5:
            continue
        # tangent of the road at the gate
        i = L.project(pt)
        p0 = L.interpolate(max(0, i - 1.5))
        p1 = L.interpolate(min(L.length, i + 1.5))
        ang = math.atan2(p1.y - p0.y, p1.x - p0.x)
        for s in (-1, 1):
            x = g[0] - math.sin(ang) * 2.4 * s
            y = g[1] + math.cos(ang) * 2.4 * s
            if not _free(x, y, box, bpolys, .5):
                continue
            zg = ground(x, y)
            m.box("concrete", (x, y, zg + .55), (.22, .22, 1.2), math.degrees(ang), CONCRETE)
            m.box("concrete", (x, y, zg + 1.18), (.26, .26, .1), math.degrees(ang), "#b3aea5")
        # one leaf swung open
        x = g[0] - math.sin(ang) * 2.4
        y = g[1] + math.cos(ang) * 2.4
        if _free(x, y, box, bpolys, .5):
            zg = ground(x, y)
            open_ang = math.degrees(ang) + 75
            m.box("metal", (x + math.cos(math.radians(open_ang)) * 1.1, y + math.sin(math.radians(open_ang)) * 1.1, zg + .6),
                  (2.2, .05, 1.1), open_ang, "#77857b")


def place(cell):
    bx = cell_box(cell)
    box = bx.buffer(.5)
    roads = _roads(cell)
    bpolys = [Polygon(b.ring) for b in D.in_cell("buildings", cell)]
    sf = surfaces(cell)
    pav = sf.get("pavement")
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell:
            continue
        pt = Point(p["x"], p["y"])
        d, L = _nearest(pt, roads)
        if d > 12:
            continue
        q = L.interpolate(L.project(pt))
        u = np.array([pt.x - q.x, pt.y - q.y])
        n = np.linalg.norm(u)
        if n < 1e-6:
            u = np.array([1.0, 0.0])
        else:
            u /= n
        tang = (-u[1], u[0])
        sx, sy = q.x + u[0] * 4.0, q.y + u[1] * 4.0
        for name, dx, dy in (("furniture/bench", tang[0] * 2.4, tang[1] * 2.4),
                             ("furniture/bin_steel", -tang[0] * 1.7, -tang[1] * 1.7)):
            x, y = sx + dx, sy + dy
            if not _free(x, y, box, bpolys, .4):
                continue
            z = ground(x, y) + (.13 if pav is not None and pav.contains(Point(x, y)) else .02)
            rot = math.degrees(math.atan2(q.y - y, q.x - x)) + rng(cell, "stop", name).uniform(-8, 8)
            yield name, x, y, z, rot, 1.0