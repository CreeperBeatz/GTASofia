"""c-11_04 — the built-up edge of Горна баня: 1950s-2010s villas and small apartment
blocks along бул. Никола Петков, Цветан Вучков, Ехо and Княжевска, a garage/warehouse
row by Извор and the Домуз дере wooded slope to the south.
Filled here: worn dirt paths from the pavement to every front door, front gardens with
clipped hedges on the boulevard side, side-yard clothes lines, a gravel court by the
big shed with cars nose-in, a footpath into the wood, benches and a bin by the bus
stop on Княжевска. Heights from ground(x, y); nothing in a traffic lane.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, kit
from ks import roads as R

_MAIN = ("primary", "primary_link", "secondary", "secondary_link", "tertiary", "tertiary_link",
         "residential", "service", "unclassified", "living_street")
HOUSE = ("house", "detached", "semidetached_house", "bungalow")
_cache = {}


def _ctx(cell):
    c = _cache.get(cell)
    if c is None:
        roads = [(LineString([p[:2] for p in r["pts"]]), r) for r in D.roads
                 if r["kind"] in _MAIN and len(r["pts"]) > 1]
        bs = [b for b in D.buildings if b.cell == cell]
        polys = [(b, Polygon(b.ring)) for b in bs]
        bx = D.cells[cell]["bounds"]
        c = _cache[cell] = (roads, bs, polys, SBox(*bx), shapely.STRtree([p for _, p in polys]))
    return c


def _road_near(roads, x, y, rad=50):
    p = Point(x, y); best = None; bd = rad
    for g, r in roads:
        d = g.distance(p)
        if d < bd: bd, best = d, (g, r)
    return best


def _door(b):
    """point in front of the front door: middle of the street-facing wall, 0.7 m out."""
    e = b.main_edge()
    if not e: return None
    Rg = list(b.ring); i = e["i"]
    p, q = np.asarray(Rg[i], float), np.asarray(Rg[(i + 1) % len(Rg)], float)
    mid = (p + q) / 2
    n = np.asarray(e["normal"], float)
    return mid + n * .7, n


def _free(sf, x, y):
    for k in ("grass", "yard", "bare", "wood"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return k
    return None


def _path(m, box, roads, polys, b, r):
    """worn path from the road edge to the front door; skipped when a building blocks it."""
    d = _door(b)
    if d is None: return
    (dx, dy), n = d
    near = _road_near(roads, dx, dy, 30)
    if not near: return
    g, rd = near
    f = g.interpolate(g.project(Point(dx, dy)))
    w2 = (rd.get("width") or 6) / 2 + 1.6
    side = 1 if (dx - f.x) * n[0] + (dy - f.y) * n[1] >= 0 else -1
    t = np.array([n[1], -n[0]])
    s = Point(f.x + t[0] * side * w2 * .35 + n[0] * side * w2 * .75,
              f.y + t[1] * side * w2 * .35 + n[1] * side * w2 * .75)
    mid = np.array([(s.x + dx) / 2, (s.y + dy) / 2]) + np.array([-n[1], n[0]]) * r.uniform(-1.2, 1.2)
    pts = [(s.x, s.y), (mid[0], mid[1]), (dx, dy)]
    for a, bb in zip(pts, pts[1:]):
        for u in np.linspace(0, 1, 6):
            x, y = a[0] + (bb[0] - a[0]) * u, a[1] + (bb[1] - a[1]) * u
            if R.in_lane(x, y, .2): return
            if not box.envelope.contains(Point(x, y)): return
            for b2, p2 in polys:
                if b2 is not b and p2.contains(Point(x, y)): return
    mat = "soil" if r.random() < .65 else "gravel"
    tint = "#cfc4ae" if mat == "soil" else "#d8d2c4"
    m.ribbon(mat, pts, r.uniform(.8, 1.1), lambda xs, ys: ground(xs, ys) + .09, color=tint)


def _clothesline(m, b, polys, r):
    """two poles and a sagging line in the free side yard."""
    free = [e for e in b.edges if e["party"] < .3 and e["len"] > 4]
    if not free: return
    e = r.choice(free)
    Rg = list(b.ring); i = e["i"]
    p, q = np.asarray(Rg[i], float), np.asarray(Rg[(i + 1) % len(Rg)], float)
    n = np.asarray(e["normal"], float)
    a = p + (q - p) * .18 + n * 2.4; bb = p + (q - p) * .82 + n * 2.4
    za, zb = float(ground(*a)), float(ground(*bb))
    if max(za, zb) - min(za, zb) > .8: return
    if any(p2.covers(Point(*a)) or p2.covers(Point(*bb)) for _, p2 in polys): return
    for pt, z in ((a, za), (bb, zb)):
        m.tube("metal", [[pt[0], pt[1], z], [pt[0], pt[1], z + 1.9]], .03, 5, "#8f9294")
    mid = (a + bb) / 2
    m.tube("rail", [[a[0], a[1], za + 1.85], [mid[0], mid[1], za + 1.68], [bb[0], bb[1], zb + 1.85]], .008, 4, "#5d6266")


def _garden(m, b, polys, r, lod):
    """small front garden: soil bed with a clipped hedge on the street side."""
    d = _door(b)
    if d is None: return
    (dx, dy), n = d
    e = b.main_edge()
    Rg = list(b.ring); i = e["i"]
    p, q = np.asarray(Rg[i], float), np.asarray(Rg[(i + 1) % len(Rg)], float)
    t = np.array([n[1], -n[0]])
    sgn = 1 if r.random() < .5 else -1
    c = np.array([dx, dy]) + t * sgn * r.uniform(2.2, 3.4) + n * .2
    w, h = r.uniform(2.6, 3.6), r.uniform(1.8, 2.4)
    a = c - t * sgn * w / 2 - n * h / 2; bq = c + t * sgn * w / 2 - n * h / 2
    cc = c + t * sgn * w / 2 + n * h / 2; dd = c - t * sgn * w / 2 + n * h / 2
    ring = [tuple(a), tuple(bq), tuple(cc), tuple(dd)]
    for pt in ring:
        if R.in_lane(pt[0], pt[1], .2): return
        if any(p2.covers(Point(pt[0], pt[1])) for _, p2 in polys): return
    m.polygon("soil", ring, lambda xs, ys: ground(xs, ys) + .10, color="#8a7355")
    if lod == 0:
        for e0, e1, hh in ((a, bq, .55), (bq, cc, .7)):
            zz = [float(ground(*pt)) + .08 for pt in (e0, e1)]
            kit.hedge(m, [tuple(e0), tuple(e1)], zz, hh, 0, rng(b.id, "hg" + str(hh)))


def build(cell, m, lod):
    if lod >= 2: return
    roads, bs, polys, box, tree = _ctx(cell)
    sf = surfaces(cell)
    r = rng(cell, "det")
    houses = [b for b in bs if b.kind in HOUSE or (b.kind in ("yes", "apartments") and (b.levels or 0) <= 3 and 40 <= (b.area or 0) < 330)]
    for b in houses:
        _path(m, box, roads, polys, b, rng(b.id, "path"))
    n_cl = n_ga = 0
    for b in houses:
        if n_cl < 4 and r.random() < .13:
            _clothesline(m, b, polys, rng(b.id, "cl")); n_cl += 1
        if n_ga < 4 and r.random() < .18:
            _garden(m, b, polys, rng(b.id, "ga"), lod); n_ga += 1
    # gravel court by the big shed on Извор, cars nose-in toward it
    shed = D.by_id.get("w434822615")
    if shed:
        e = min(shed.edges, key=lambda e: e.get("road_dist") if e.get("road_dist") is not None else 99)
        Rg = list(shed.ring); i = e["i"]
        p, q = np.asarray(Rg[i], float), np.asarray(Rg[(i + 1) % len(Rg)], float)
        n = np.asarray(e["normal"], float)
        ring = [tuple(p - n * .05), tuple(q - n * .05), tuple(q + n * 5.5), tuple(p + n * 5.5)]
        m.polygon("gravel", ring, lambda xs, ys: ground(xs, ys) + .06, color="#d5cfc0")
    # a footpath from the yard edge into the Домуз дере wood (south of the cell)
    wood = sf.get("wood")
    if wood is not None and not wood.is_empty:
        r2 = rng(cell, "trail")
        x0 = -3905 + r2.uniform(-8, 8)
        pts = [(x0, -716), (x0 + r2.uniform(-6, 6), -736), (x0 + r2.uniform(-10, 10), -758), (x0 + r2.uniform(-12, 12), -780)]
        for a, bb in zip(pts, pts[1:]):
            for u in np.linspace(0, 1, 5):
                x, y = a[0] + (bb[0] - a[0]) * u, a[1] + (bb[1] - a[1]) * u
                if R.in_lane(x, y, .3): return
        m.ribbon("soil", pts, 1.3, lambda xs, ys: ground(xs, ys) + .07, color="#c8bda6")


def place(cell):
    roads, bs, polys, box, tree = _ctx(cell)
    sf = surfaces(cell)
    r = rng(cell, "place")
    # bus stop on Княжевска at the top of the street: sign, bench, bin on the pavement
    stop = next((p for p in D.points.get("stop", ()) + D.points.get("bus_stop", ()) if p["cell"] == cell), None)
    if stop:
        sx, sy = stop["x"], stop["y"]
        near = _road_near(roads, sx, sy, 20)
        if near:
            g, rd = near
            f = g.interpolate(g.project(Point(sx, sy)))
            nrm = np.array([-(g.interpolate(min(g.length, g.project(Point(sx, sy)) + 1)).y - f.y),
                            g.interpolate(min(g.length, g.project(Point(sx, sy)) + 1)).x - f.x])
            nl = np.hypot(*nrm) or 1; nrm /= nl
            for sgn in (1, -1):
                for off in (2.5, 3.5, 4.5, 6.0):
                    bx, by = sx + nrm[0] * sgn * off, sy + nrm[1] * sgn * off
                    if R.in_lane(bx, by, .3): continue
                    pg = sf.get("pavement")
                    if pg is None or pg.is_empty or not pg.contains(Point(bx, by)): continue
                    z = float(ground(bx, by)) + .13
                    rot = math.degrees(math.atan2(sy - by, sx - bx)) + 90
                    yield "furniture/bus_sign", bx, by, z, rot, 1.0
                    yield "furniture/bench", bx + nrm[0] * sgn * 1.2, by + nrm[1] * sgn * 1.2, z, rot, 1.0
                    yield "furniture/bin_steel", bx - nrm[0] * sgn * 1.6, by - nrm[1] * sgn * 1.6, z, r.uniform(0, 360), 1.0
                    break
                else:
                    continue
                break
    # benches under the big trees beside the boulevard
    trees = [p for p in D.points.get("tree", ()) if p.get("cell") == cell and (p.get("h") or 0) >= 8]
    used = []
    for p in sorted(trees, key=lambda q: -(q.get("h") or 0)):
        if len(used) >= 2: break
        near = _road_near(roads, p["x"], p["y"], 25)
        if not near: continue
        g, rd = near
        f = g.interpolate(g.project(Point(p["x"], p["y"])))
        d = math.dist((p["x"], p["y"]), (f.x, f.y))
        if not (6 < d < 22): continue
        if any(math.dist((p["x"], p["y"]), (q["x"], q["y"])) < 60 for q in used): continue
        vx, vy = p["x"] - f.x, p["y"] - f.y
        nl = math.hypot(vx, vy) or 1
        bx, by = p["x"] - vx / nl * 2.0, p["y"] - vy / nl * 2.0
        if R.in_lane(bx, by, .4): continue
        pg = sf.get("grass")
        ok = pg is not None and not pg.is_empty and pg.contains(Point(bx, by))
        pv = sf.get("pavement")
        if not ok and pv is not None and not pv.is_empty: ok = pv.contains(Point(bx, by))
        if not ok: continue
        rot = math.degrees(math.atan2(f.y - by, f.x - bx)) + 90
        yield "furniture/bench", bx, by, float(ground(bx, by)) + .06, rot, 1.0
        used.append(p)
    # cars nose-in on the gravel court by the shed
    shed = D.by_id.get("w434822615")
    if shed:
        e = min(shed.edges, key=lambda e: e.get("road_dist") if e.get("road_dist") is not None else 99)
        Rg = list(shed.ring); i = e["i"]
        p, q = np.asarray(Rg[i], float), np.asarray(Rg[(i + 1) % len(Rg)], float)
        n = np.asarray(e["normal"], float)
        L = math.dist(p, q); k = max(1, int(L // 3.0))
        for j in range(k):
            if r.random() < .4: continue
            c = p + (q - p) * ((j + .5) / k) + n * 2.2
            if R.in_lane(c[0], c[1], .3): continue
            if any(p2.contains(Point(c[0], c[1])) for _, p2 in polys): continue
            rot = math.degrees(math.atan2(n[1], n[0])) + 90
            yield "vehicles/" + r.choice(["punto", "hatch", "logan", "wagon", "compact", "saloon", "suzuki", "hatch5"]), \
                c[0], c[1], float(ground(c[0], c[1])) + .02, rot, 1.0