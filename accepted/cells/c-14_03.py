"""c-14_03 — villas and garage rows on the Кристал / Пладнище / Дъга / Маркова бара lanes.
What the generic modules leave empty, filled here:
  worn dirt-and-gravel paths from the pavement to every front door,
  concrete aprons in front of the garage rows with cars parked nose-in,
  a few side-yard clothes lines, small fenced front gardens with hedges,
  benches under the big trees of the Пладнище green, bins by the shop.
All heights from ground(x, y); nothing in a traffic lane, nothing inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

_MAIN = ("primary", "primary_link", "secondary", "secondary_link", "tertiary", "tertiary_link",
         "residential", "service", "unclassified", "living_street")
HOUSE = ("house", "detached", "semidetached_house", "bungalow")
_cache = {}


def _box(cell):
    b = _cache.get(("box", cell))
    if b is None:
        x0, y0, x1, y1 = cell_box(cell).bounds
        b = _cache[("box", cell)] = (x0, y0, x1, y1)
    return b


def inbox(cell, x, y, mg=1.0):
    x0, y0, x1, y1 = _box(cell)
    return x0 - mg <= x <= x1 + mg and y0 - mg <= y <= y1 + mg


def _ctx(cell):
    c = _cache.get(cell)
    if c is None:
        roads = [(LineString([p[:2] for p in r["pts"]]), r) for r in D.roads
                 if r["kind"] in _MAIN and len(r["pts"]) > 1]
        bs = [b for b in D.buildings if b.cell == cell]
        polys = [(b, Polygon(b.ring)) for b in bs]
        c = _cache[cell] = (roads, bs, polys, shapely.STRtree([p for _, p in polys]))
    return c


def _road_near(roads, x, y, rad=50):
    p = Point(x, y); best = None; bd = rad
    for g, r in roads:
        d = g.distance(p)
        if d < bd: bd, best = d, (g, r)
    return best


def _door(b):
    """point in front of the front door: middle of the street-facing wall, 0.6 m out."""
    e = b.main_edge()
    if not e: return None
    Rg = list(b.ring); i = e["i"]
    p, q = np.asarray(Rg[i], float), np.asarray(Rg[(i + 1) % len(Rg)], float)
    mid = (p + q) / 2
    n = np.asarray(e["normal"], float)
    return mid + n * .6, n


def _grass_at(sf, x, y):
    for k in ("grass", "yard", "bare", "wood"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)): return k
    return None


def _path(m, cell, sf, roads, polys, tree, b, r, lod):
    """worn path from the pavement edge to the front door; skipped when a building blocks it."""
    d = _door(b)
    if d is None: return
    (dx, dy), n = d
    near = _road_near(roads, dx, dy)
    if not near: return
    g, rd = near
    f = g.interpolate(g.project(Point(dx, dy)))
    vx, vy = dx - f.x, dy - f.y
    nl = math.hypot(vx, vy) or 1
    off = (rd.get("width") or 6) / 2 + 2.0
    s = (f.x + vx / nl * off, f.y + vy / nl * off)
    j = r.uniform(-1.2, 1.2)
    mid = ((s[0] + dx) / 2 - vy / nl * j, (s[1] + dy) / 2 + vx / nl * j)
    pts = [s, mid, (dx, dy)]
    if not all(inbox(cell, x, y) for x, y in pts): return
    for a, bb in zip(pts, pts[1:]):
        for u in np.linspace(0, 1, 6):
            x, y = a[0] + (bb[0] - a[0]) * u, a[1] + (bb[1] - a[1]) * u
            if R.in_lane(x, y, .2): return
            for b2, p2 in polys:
                if b2 is not b and p2.contains(Point(x, y)): return
    if _grass_at(sf, mid[0], mid[1]) not in ("grass", "yard", "bare"): return
    if r.random() < .7:
        m.ribbon("soil", pts, r.uniform(.8, 1.15), lambda xs, ys: ground(xs, ys) + .09,
                 color="#%02x%02x%02x" % (150 + int(r.uniform(-12, 12)), 128 + int(r.uniform(-10, 10)), 96 + int(r.uniform(-8, 8))))
    else:
        m.ribbon("gravel", pts, r.uniform(.8, 1.15), lambda xs, ys: ground(xs, ys) + .09,
                 color="#%02x%02x%02x" % (168 + int(r.uniform(-10, 10)), 160 + int(r.uniform(-8, 8)), 146 + int(r.uniform(-8, 8))))


def _apron(m, cell, b, r, lod):
    """concrete apron in front of a garage row + the wall it stands on."""
    e = min(b.edges, key=lambda e: e.get("road_dist") if e.get("road_dist") is not None else 99)
    Rg = list(b.ring); i = e["i"]
    p, q = np.asarray(Rg[i], float), np.asarray(Rg[(i + 1) % len(Rg)], float)
    n = np.asarray(e["normal"], float)
    L = math.dist(p, q)
    d0, d1 = 4.6, 4.6
    ring = [tuple(p + n * .03), tuple(q + n * .03), tuple(q + n * d1), tuple(p + n * d0)]
    if not all(inbox(cell, x, y, .5) for x, y in ring): return
    m.polygon("concrete", ring, lambda xs, ys: ground(xs, ys) + .10, color="#b7b3a9")
    return p, q, n


def _car_at(m, x, y, rot, r):
    pass


def _clothesline(m, cell, b, r):
    """two poles and a sagging line in the free side yard."""
    free = [e for e in b.edges if e["party"] < .3 and e["len"] > 4]
    if not free: return
    e = r.choice(free)
    Rg = list(b.ring); i = e["i"]
    p, q = np.asarray(Rg[i], float), np.asarray(Rg[(i + 1) % len(Rg)], float)
    n = np.asarray(e["normal"], float)
    u0, u1 = .15, .85
    a = p + (q - p) * u0 + n * 2.3; bb = p + (q - p) * u1 + n * 2.3
    za, zb = float(ground(*a)), float(ground(*bb))
    if max(za, zb) - min(za, zb) > .8: return
    if not (inbox(cell, *a) and inbox(cell, *bb)): return
    if R.in_lane(a[0], a[1], .5) or R.in_lane(bb[0], bb[1], .5): return
    for pt, z in ((a, za), (bb, zb)):
        m.tube("metal", [[pt[0], pt[1], z], [pt[0], pt[1], z + 2.0]], .03, 5, "#8f9294")
    mid = (a + bb) / 2
    m.tube("rail", [[a[0], a[1], za + 1.95], [mid[0], mid[1], za + 1.8], [bb[0], bb[1], zb + 1.95]], .008, 4, "#5d6266")


def _garden(m, cell, b, r, lod):
    """small front garden: soil bed with a clipped hedge on the street side and one side."""
    d = _door(b)
    if d is None: return
    (dx, dy), n = d
    e = b.main_edge()
    Rg = list(b.ring); i = e["i"]
    p, q = np.asarray(Rg[i], float), np.asarray(Rg[(i + 1) % len(Rg)], float)
    t = np.array([n[1], -n[0]])                      # along the wall
    sgn = 1 if r.random() < .5 else -1
    w, h = r.uniform(2.6, 3.6), r.uniform(1.8, 2.6)
    c = np.array([dx, dy]) + t * sgn * r.uniform(2.4, 3.6) + n * (h / 2 - .25)
    a = c - t * sgn * w / 2 - n * h / 2; bq = c + t * sgn * w / 2 - n * h / 2
    cc = c + t * sgn * w / 2 + n * h / 2; dd = c - t * sgn * w / 2 + n * h / 2
    ring = [tuple(a), tuple(bq), tuple(cc), tuple(dd)]
    for pt in ring:
        if R.in_lane(pt[0], pt[1], .2) or not inbox(cell, pt[0], pt[1], .5): return
    m.polygon("soil", ring, lambda xs, ys: ground(xs, ys) + .10,
              color="#%02x%02x%02x" % (146 + int(r.uniform(-10, 10)), 116 + int(r.uniform(-8, 8)), 86 + int(r.uniform(-8, 8))))
    if lod == 0:
        edge = [tuple(dd), tuple(cc)]                      # street side
        zz = [float(ground(*pt)) + .08 for pt in edge]
        kit.hedge(m, edge, zz, .6, 0, rng(b.id, "hg"))
        edge2 = [tuple(bq), tuple(cc)]                     # one side
        zz2 = [float(ground(*pt)) + .08 for pt in edge2]
        kit.hedge(m, edge2, zz2, .7, 0, rng(b.id, "hg2"))


def build(cell, m, lod):
    if lod >= 2: return
    roads, bs, polys, tree = _ctx(cell)
    sf = surfaces(cell)
    r = rng(cell, "det")
    houses = [b for b in bs if b.kind in HOUSE or (b.kind in ("yes", "apartments") and (b.levels or 0) <= 3 and 40 <= b.area < 320)]
    for b in houses:
        _path(m, cell, sf, roads, polys, tree, b, rng(b.id, "path"), lod)
    for b in bs:
        if b.kind in ("garage", "garages"):
            _apron(m, cell, b, rng(b.id, "apron"), lod)
    # clothes lines and front gardens on a few houses only
    n_cl = n_ga = 0
    for b in houses:
        if n_cl < 4 and r.random() < .12:
            _clothesline(m, cell, b, rng(b.id, "cl")); n_cl += 1
        if n_ga < 5 and r.random() < .15:
            _garden(m, cell, b, rng(b.id, "ga"), lod); n_ga += 1


def place(cell):
    roads, bs, polys, tree = _ctx(cell)
    sf = surfaces(cell)
    r = rng(cell, "place")
    # benches under the big trees on the Пладнище green, facing the street
    trees = [p for p in D.points.get("tree", ()) if p.get("cell") == cell and (p.get("h") or 0) >= 7]
    near_road = []
    for p in trees:
        near = _road_near(roads, p["x"], p["y"], 25)
        if not near: continue
        g, rd = near
        f = g.interpolate(g.project(Point(p["x"], p["y"])))
        d = math.dist((p["x"], p["y"]), (f.x, f.y))
        if 6 < d < 22: near_road.append((p, f, d))
    used = []
    for p, f, d in sorted(near_road, key=lambda q: -q[0]["h"]):
        if len(used) >= 3: break
        if any(math.dist((p["x"], p["y"]), (q["x"], q["y"])) < 40 for q in used): continue
        vx, vy = p["x"] - f.x, p["y"] - f.y
        nl = math.hypot(vx, vy) or 1
        bx, by = p["x"] - vx / nl * 1.9, p["y"] - vy / nl * 1.9
        if R.in_lane(bx, by, .4): continue
        if not (sf.get("grass") is not None and sf["grass"].contains(Point(bx, by)) or
                sf.get("pavement") is not None and sf["pavement"].contains(Point(bx, by))):
            continue
        rot = math.degrees(math.atan2(f.y - by, f.x - bx))   # open side to the street, back to the tree
        z = float(ground(bx, by)) + .06
        if inbox(cell, bx, by, .5): yield "furniture/bench", bx, by, z, rot, 1.0
        used.append(p)
    # the shop on Пладнище: a bench and a bin by the facade, worn path to the door
    shop = D.by_id.get("w410370904")
    if shop:
        d = _door(shop)
        if d:
            (dx, dy), n = d
            t = np.array([n[1], -n[0]])
            for sgn in (1, -1):
                bx, by = dx + t[0] * sgn * 2.6 + n[0] * .8, dy + t[1] * sgn * 2.6 + n[1] * .8
                if R.in_lane(bx, by, .3): continue
                if any(p.contains(Point(bx, by)) for _, p in polys): continue
                z = float(ground(bx, by)) + .06
                if sgn > 0 and inbox(cell, bx, by, .5):
                    yield "furniture/bench", bx, by, z, math.degrees(math.atan2(n[1], n[0])), 1.0
                elif inbox(cell, bx, by, .5):
                    yield "furniture/bin_steel", bx, by, z, r.uniform(0, 360), 1.0
    # cars nose-in on the garage aprons
    for b in bs:
        if b.kind not in ("garage", "garages"): continue
        e = min(b.edges, key=lambda e: e.get("road_dist") if e.get("road_dist") is not None else 99)
        Rg = list(b.ring); i = e["i"]
        p, q = np.asarray(Rg[i], float), np.asarray(Rg[(i + 1) % len(Rg)], float)
        n = np.asarray(e["normal"], float)
        L = math.dist(p, q); k = max(1, int(L // 3.2))
        for j in range(k):
            if r.random() < .35: continue
            c = p + (q - p) * ((j + .5) / k) + n * 2.0
            if R.in_lane(c[0], c[1], .3): continue
            rot = math.degrees(math.atan2(-n[1], -n[0]))      # nose toward the garage door
            if inbox(cell, c[0], c[1], .5):
                yield "vehicles/" + r.choice(["punto", "hatch", "logan", "wagon", "compact", "saloon", "suzuki", "hatch5"]), \
                    c[0], c[1], float(ground(c[0], c[1])) + .02, rot, 1.0
