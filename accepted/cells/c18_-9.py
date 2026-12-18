"""c18_-9 - the old village core of Krastova vada: small houses and gardens on
Gen. Ivan Kolev / Dr Haralan Popov / Dr Boris Valchev, garages and a hall.
The generic modules leave the front gardens as plain lawn: this file adds the worn
dirt desire-lines from every front door to the pavement, a few clothes lines under
the garden trees, benches under the big street trees and the waste containers that
every yard of the quarter has. Nothing is claimed inside the traffic lanes.
"""
import math
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as R

Z_DZ = (("pavement", .13), ("path_paved", .13), ("steps", .13),
        ("grass", .06), ("yard", .06), ("wood", .06), ("playground", .06), ("flowerbed", .06))


def _z(cs, x, y):
    s = surfaces(cs)
    for k, dz in Z_DZ:
        g = s.get(k)
        if g is not None and g.contains(Point(x, y)):
            return float(ground(x, y)) + dz
    return float(ground(x, y))


def _dir(a, b):
    d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
    return (b[0] - a[0]) / d, (b[1] - a[1]) / d, d


def _path(m, cs, pts, width=1.15, zoff=.09):
    """A worn dirt strip along pts, clipped so it never reaches into the carriageway."""
    car = surfaces(cs).get("carriageway")
    line = LineString(pts)
    if car is not None:
        line = line.difference(car.buffer(-.25))
    parts = [line] if line.geom_type == "LineString" else \
        [g for g in line.geoms if g.geom_type == "LineString" and g.length > 1.2]
    for g in parts:
        n = max(2, int(g.length / 2.2))
        P = [g.interpolate(g.length * i / n) for i in range(n + 1)]
        for a, b in zip(P, P[1:]):
            ux, uy, _ = _dir((a.x, a.y), (b.x, b.y))
            px, py = -uy * width / 2, ux * width / 2
            q = [(a.x + px, a.y + py), (b.x + px, b.y + py), (b.x - px, b.y - py), (a.x - px, a.y - py)]
            m.quad("soil", *[(x, y, float(ground(x, y)) + zoff) for x, y in q])


def _clothes(m, x, y, rot, r):
    """Two wooden posts and two wires: a yard clothes line."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    L = 3.4
    for u in (-L / 2, L / 2):
        px, py = x + u * c, y + u * s
        m.box("wood", (px, py, float(ground(px, py)) + 1.0), (.09, .09, 2.0), rot, "#8a7a62")
    for h in (1.75, 1.45):
        p0 = (x - L / 2 * c, y - L / 2 * s, float(ground(x - L / 2 * c, y - L / 2 * s)) + h)
        p1 = (x + L / 2 * c, y + L / 2 * s, float(ground(x + L / 2 * c, y + L / 2 * s)) + h)
        m.tube("rail", [p0, p1], .008, 4)


def build(cell, m, lod):
    if lod: return                                          # lod 1: the courtyard reads fine from far
    r = rng(cell, "c18")
    houses = [b for b in D.buildings if b["cell"] == cell and b["kind"] in
              ("house", "detached", "semidetached_house") and b["area"] > 40]
    # ---- worn desire lines from every front door to the street
    for b in houses:
        e = b.main_edge()
        a = e["normal"]
        ring = b["ring"]
        mid = ((ring[e["i"]][0] + ring[(e["i"] + 1) % len(ring)][0]) / 2,
               (ring[e["i"]][1] + ring[(e["i"] + 1) % len(ring)][1]) / 2)
        nx, ny = a
        start = (mid[0] + nx * .6, mid[1] + ny * .6)
        best, bd = None, 1e9
        for rd in D.in_cell("roads", cell):
            if rd["kind"] not in ("residential", "service"): continue
            g = LineString(rd["pts"])
            d = g.distance(Point(start))
            if d < bd: bd, best = d, g.interpolate(g.project(Point(start)))
        if best is None or bd > 26: continue
        mx, my = _dir(start, (best.x, best.y))[:2]
        _path(m, cell, [start, ((start[0] + best.x) / 2 + my * r.uniform(-1.2, 1.2),
                                (start[1] + best.y) / 2 - mx * r.uniform(-1.2, 1.2)),
                        (best.x, best.y)])
    # ---- clothes lines in a few front gardens
    for b in houses[::5]:
        e = b.main_edge(); ring = b["ring"]
        mid = ((ring[e["i"]][0] + ring[(e["i"] + 1) % len(ring)][0]) / 2,
               (ring[e["i"]][1] + ring[(e["i"] + 1) % len(ring)][1]) / 2)
        nx, ny = e["normal"]
        x, y = mid[0] + nx * 4.5, mid[1] + ny * 4.5
        if R.in_lane(x, y): continue
        _clothes(m, x, y, math.degrees(math.atan2(nx, -ny)) + r.uniform(-8, 8), r)


def place(cell):
    r = rng(cell, "c18p")
    # ---- benches under the big trees of Dr Boris Valchev and Gen Ivan Kolev
    tree = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    roads = [LineString(rd["pts"]) for rd in D.in_cell("roads", cell)
             if rd["kind"] in ("residential", "service")]
    taken = []
    for p in tree:
        if len(taken) >= 3: break
        if not (-3300 < p["y"] < -3220) or not (1840 < p["x"] < 1965): continue
        if any(math.dist((x, y), (p["x"], p["y"])) < 45 for x, y in taken): continue
        g = min(roads, key=lambda g: g.distance(Point(p["x"], p["y"])))
        q = g.interpolate(g.project(Point(p["x"], p["y"])))
        ux, uy, d = _dir((p["x"], p["y"]), (q.x, q.y))
        if d < 4: continue
        x, y = p["x"] + ux * 2.6, p["y"] + uy * 2.6
        if R.in_lane(x, y): x, y = p["x"] + ux * 1.8, p["y"] + uy * 1.8
        if R.in_lane(x, y): continue
        taken.append((x, y))
        yield "furniture/bench_iron", x, y, _z(cell, x, y), math.degrees(math.atan2(uy, ux)), 1.0
    # ---- waste containers by the garages and by the hall, where every yard has them
    for x, y, rot in ((1914.0, -3237.0, 90), (1917.5, -3238.5, 90), (1862.0, -3295.0, 0)):
        if R.in_lane(x, y): x, y = R.push_out(x, y) or (x, y)
        yield "furniture/container", x, y, _z(cell, x, y), rot, 1.0
    yield "furniture/bin_steel", 1902.0, -3206.0, _z(cell, 1902.0, -3206.0), 0, 1.0
