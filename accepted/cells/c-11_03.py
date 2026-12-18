"""c-11_03 — the quiet south end of Княжевска: a few old villas (1959, 1940s plots)
on Буря and Дъбрава, the two-storey shop row at Княжевска 79, sheds, and mostly wood
crossed by the 110 kV line.
Filled here: a paved forecourt with bench, bin, bike rack in front of the shop row,
worn dirt paths to the villa doors, a picnic table in one garden, clothes lines,
small front gardens with hedges, and a footpath through the wood.
Heights from ground(x, y); nothing in a traffic lane, nothing inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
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
    e = b.main_edge()
    if not e: return None
    Rg = list(b.ring); i = e["i"]
    p, q = np.asarray(Rg[i], float), np.asarray(Rg[(i + 1) % len(Rg)], float)
    mid = (p + q) / 2
    n = np.asarray(e["normal"], float)
    return mid + n * .7, n


def _path(m, box, roads, polys, b, r):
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


def _trail(m, box, r, start, heading):
    x, y = start
    dx, dy = math.cos(heading), math.sin(heading)
    pts = [(x, y)]
    for _ in range(8):
        step = r.uniform(14, 24)
        a = math.atan2(dy, dx) + r.uniform(-.45, .45)
        x, y = x + math.cos(a) * step, y + math.sin(a) * step
        if not box.envelope.contains(Point(x, y)): break
        if R.in_lane(x, y, .5): break
        pts.append((x, y))
        dx, dy = math.cos(a), math.sin(a)
    if len(pts) < 3: return
    m.ribbon("soil", pts, r.uniform(1.0, 1.4), lambda xs, ys: ground(xs, ys) + .07, color="#c8bda6")


def _clothesline(m, b, polys, r):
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


def _forecourt(m, box, roads, polys, b, r):
    """paved forecourt along the street side of the shop row + worn path to its door."""
    near = _road_near(roads, b.centre[0], b.centre[1], 40)
    if not near: return
    g, rd = near
    d = _door(b)
    if not d: return
    (dx, dy), n = d
    f = g.interpolate(g.project(Point(dx, dy)))
    w2 = (rd.get("width") or 8.5) / 2 + 1.0
    side = 1 if (dx - f.x) * n[0] + (dy - f.y) * n[1] >= 0 else -1
    t = np.array([n[1], -n[0]])
    L = min(22.0, g.length * .5)
    a = np.array([f.x, f.y]) - t * L / 2 + n * side * w2
    bq = np.array([f.x, f.y]) + t * L / 2 + n * side * w2
    c2 = bq + n * side * 4.0
    dd = a + n * side * 4.0
    ring = [tuple(a), tuple(bq), tuple(c2), tuple(dd)]
    for pt in ring:
        if R.in_lane(pt[0], pt[1], .1): return
        if not box.envelope.contains(Point(pt[0], pt[1])): return
    m.polygon("paving_slab", ring, lambda xs, ys: ground(xs, ys) + .12, color="#c9c4ba")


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
        if n_cl < 2 and r.random() < .2:
            _clothesline(m, b, polys, rng(b.id, "cl")); n_cl += 1
        if n_ga < 3 and r.random() < .3:
            _garden(m, b, polys, rng(b.id, "ga"), lod); n_ga += 1
    # shop row at Княжевска 79
    shop = D.by_id.get("w176769916")
    if shop:
        _forecourt(m, box, roads, polys, shop, rng(shop.id, "fc"))
    # gravel apron at the warehouse shed
    shed = D.by_id.get("w442672527")
    if shed:
        e = min(shed.edges, key=lambda e: e.get("road_dist") if e.get("road_dist") is not None else 99)
        Rg = list(shed.ring); i = e["i"]
        p, q = np.asarray(Rg[i], float), np.asarray(Rg[(i + 1) % len(Rg)], float)
        n = np.asarray(e["normal"], float)
        ring = [tuple(p - n * .05), tuple(q - n * .05), tuple(q + n * 4.5), tuple(p + n * 4.5)]
        m.polygon("gravel", ring, lambda xs, ys: ground(xs, ys) + .06, color="#d5cfc0")
    # footpath through the wood, from the shop row westwards
    wood = sf.get("wood")
    if wood is not None and not wood.is_empty:
        r2 = rng(cell, "trail")
        _trail(m, box, r2, (-3836, -888), math.radians(185))
        _trail(m, box, r2, (-3877, -970), math.radians(160))


def place(cell):
    roads, bs, polys, box, tree = _ctx(cell)
    sf = surfaces(cell)
    r = rng(cell, "place")
    # shop row: bench, bin, bike rack on the forecourt
    shop = D.by_id.get("w176769916")
    if shop:
        d = _door(shop)
        if d:
            (dx, dy), n = d
            t = np.array([n[1], -n[0]])
            for sgn, name in ((1, "furniture/bench"), (-1, "furniture/bin_steel")):
                bx, by = dx + t[0] * sgn * 3.0 + n[0] * 1.6, dy + t[1] * sgn * 3.0 + n[1] * 1.6
                if R.in_lane(bx, by, .3): continue
                if any(p2.contains(Point(bx, by)) for _, p2 in polys): continue
                z = float(ground(bx, by)) + .13
                if name.endswith("bench"):
                    yield name, bx, by, z, math.degrees(math.atan2(-n[1], -n[0])) + 90, 1.0
                else:
                    yield name, bx, by, z, r.uniform(0, 360), 1.0
            bx, by = dx + t[0] * 5.5 + n[0] * 1.4, dy + t[1] * 5.5 + n[1] * 1.4
            if not R.in_lane(bx, by, .3) and not any(p2.contains(Point(bx, by)) for _, p2 in polys):
                yield "furniture/bike_rack", bx, by, float(ground(bx, by)) + .13, math.degrees(math.atan2(n[1], n[0])), 1.0
    # picnic table in the garden of the 1959 villa on Буря
    villa = D.by_id.get("w176769909")
    if villa:
        d = _door(villa)
        if d:
            (dx, dy), n = d
            t = np.array([n[1], -n[0]])
            bx, by = dx + t[0] * 4.5 - n[0] * 3.0, dy + t[1] * 4.5 - n[1] * 3.0
            if not R.in_lane(bx, by, .3) and not any(p2.contains(Point(bx, by)) for _, p2 in polys):
                pg = sf.get("grass")
                if pg is not None and not pg.is_empty and pg.contains(Point(bx, by)):
                    yield "furniture/picnic_table", bx, by, float(ground(bx, by)) + .06, r.uniform(0, 360), 1.0
    # bench under a big tree where the wood trail starts
    trees = [p for p in D.points.get("tree", ()) if p.get("cell") == cell and (p.get("h") or 0) >= 8]
    for p in sorted(trees, key=lambda q: -(q.get("h") or 0))[:8]:
        bx, by = p["x"] + 1.8, p["y"] - 1.2
        if R.in_lane(bx, by, .4): continue
        if any(p2.contains(Point(bx, by)) for _, p2 in polys): continue
        pg = sf.get("grass")
        ok = pg is not None and not pg.is_empty and pg.contains(Point(bx, by))
        wd = sf.get("wood")
        if not ok and wd is not None and not wd.is_empty: ok = wd.contains(Point(bx, by))
        if not ok: continue
        rot = math.degrees(math.atan2(p["y"] - by, p["x"] - bx)) + 90
        yield "furniture/bench", bx, by, float(ground(bx, by)) + .06, rot, 1.0
        break