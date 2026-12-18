"""c-12_03 — the wooded south-west shoulder of Горна баня: villa plots along Ехо,
Чардаклия and the gravel Мечево усое lane to the north, dense mixed wood below.
Filled here: worn dirt paths from the lane to every front door, two footpaths that
people actually take from the houses down into the wood, side-yard clothes lines,
small front gardens with hedges, a bench and a bin where the trail meets the lane.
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
    """a worn footpath wandering from the houses down into the wood."""
    x, y = start
    dx, dy = math.cos(heading), math.sin(heading)
    pts = [(x, y)]
    for _ in range(7):
        step = r.uniform(14, 22)
        a = math.atan2(dy, dx) + r.uniform(-.5, .5)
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
        if n_cl < 3 and r.random() < .13:
            _clothesline(m, b, polys, rng(b.id, "cl")); n_cl += 1
        if n_ga < 4 and r.random() < .18:
            _garden(m, b, polys, rng(b.id, "ga"), lod); n_ga += 1
    # two footpaths from the house cluster down into the wood
    wood = sf.get("wood")
    if wood is not None and not wood.is_empty:
        r2 = rng(cell, "trail")
        _trail(m, box, r2, (-4092, -856), math.radians(-95))
        _trail(m, box, r2, (-4146, -868), math.radians(-100))


def place(cell):
    roads, bs, polys, box, tree = _ctx(cell)
    sf = surfaces(cell)
    r = rng(cell, "place")
    # bench and bin where the trail from Мечево усое meets the houses
    for x, y, rot in ((-4090.5, -857.5, 20.0), (-4145.0, -869.0, -35.0)):
        if R.in_lane(x, y, .4): continue
        if any(p2.contains(Point(x, y)) for _, p2 in polys): continue
        z = float(ground(x, y)) + .06
        yield "furniture/bench", x, y, z, rot, 1.0
        bx, by = x + 1.8, y + .6
        if not R.in_lane(bx, by, .4) and not any(p2.contains(Point(bx, by)) for _, p2 in polys):
            yield "furniture/bin_steel", bx, by, float(ground(bx, by)) + .06, r.uniform(0, 360), 1.0
    # a bench under a big tree beside Ехо
    trees = [p for p in D.points.get("tree", ()) if p.get("cell") == cell and (p.get("h") or 0) >= 8]
    for p in sorted(trees, key=lambda q: -(q.get("h") or 0))[:6]:
        near = _road_near(roads, p["x"], p["y"], 20)
        if not near: continue
        g, rd = near
        f = g.interpolate(g.project(Point(p["x"], p["y"])))
        d = math.dist((p["x"], p["y"]), (f.x, f.y))
        if not (6 < d < 20): continue
        vx, vy = p["x"] - f.x, p["y"] - f.y
        nl = math.hypot(vx, vy) or 1
        bx, by = p["x"] - vx / nl * 2.0, p["y"] - vy / nl * 2.0
        if R.in_lane(bx, by, .4): continue
        if any(p2.contains(Point(bx, by)) for _, p2 in polys): continue
        pg = sf.get("grass")
        if pg is None or pg.is_empty or not pg.contains(Point(bx, by)): continue
        rot = math.degrees(math.atan2(f.y - by, f.x - bx)) + 90
        yield "furniture/bench", bx, by, float(ground(bx, by)) + .06, rot, 1.0
        break
    # a few cars on the gravel shoulder of Мечево усое
    lane = rd = None
    for g0, r0 in roads:
        if (r0.get("tags") or {}).get("name") == "Мечево усое":
            lane, rd = g0, r0; break
    if lane is not None:
        for s in np.arange(10, lane.length - 10, 26):
            if r.random() < .45: continue
            f = lane.interpolate(float(s))
            a = lane.interpolate(min(lane.length, float(s) + 1)); b2 = lane.interpolate(max(0, float(s) - 1))
            nrm = np.array([-(a.y - b2.y), a.x - b2.x]); nl = np.hypot(*nrm) or 1; nrm /= nl
            for sgn in (1, -1):
                c = np.array([f.x, f.y]) + nrm * sgn * ((rd.get("width") or 6) / 2 + 1.3)
                if R.in_lane(c[0], c[1], .3): continue
                if any(p2.contains(Point(c[0], c[1])) for _, p2 in polys): continue
                rot = math.degrees(math.atan2(nrm[1] * sgn, nrm[0] * sgn)) + 90
                yield "vehicles/" + r.choice(["punto", "hatch", "logan", "wagon", "compact", "saloon", "suzuki", "hatch5"]), \
                    c[0], c[1], float(ground(c[0], c[1])) + .02, rot, 1.0