"""c-13_02 — deep-forest cell on the south edge of the district: two old huts and one
modern box, reached by forest tracks. What the generic modules leave empty, filled here:
   worn dirt ruts from the nearest track to each hut (long, gently curving),
   gravel clearings raked out around the three buildings,
   a small roadside rest spot where the unclassified lane crosses the forest edge:
   bench, picnic table, steel bin and an info board.
All heights from ground(x, y); nothing in a traffic lane, nothing inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_MAIN = ("primary", "primary_link", "secondary", "secondary_link", "tertiary", "tertiary_link",
         "residential", "service", "unclassified", "living_street")
_TRACK = _MAIN + ("track", "path")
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


def _ctx(cell, kinds):
    key = (cell, kinds)
    c = _cache.get(key)
    if c is None:
        roads = [(LineString([p[:2] for p in r["pts"]]), r) for r in D.roads
                 if r["kind"] in kinds and len(r["pts"]) > 0]
        bs = [b for b in D.buildings if b.cell == cell]
        polys = [(b, Polygon(b.ring)) for b in bs]
        c = _cache[key] = (roads, bs, polys)
    return c


def _road_near(roads, x, y, rad=80):
    p = Point(x, y); best = None; bd = rad
    for g, r in roads:
        d = g.distance(p)
        if d < bd: bd, best = d, (g, r)
    return best


def _grass_at(sf, x, y):
    for k in ("grass", "yard", "bare", "wood"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)): return k
    return None


def _hut_track(m, cell, sf, roads, polys, b, r, lod):
    """worn dirt rut from the nearest track to the hut door; long and gently curving."""
    e = b.main_edge()
    if not e: return
    Rg = list(b.ring); i = e["i"]
    p, q = np.asarray(Rg[i], float), np.asarray(Rg[(i + 1) % len(Rg)], float)
    n = np.asarray(e["normal"], float)
    dx, dy = (p + q) / 2 + n * .8                       # just outside the door wall
    near = _road_near(roads, dx, dy)
    if not near: return
    g, rd = near
    f = g.interpolate(g.project(Point(dx, dy)))
    if math.dist((dx, dy), (f.x, f.y)) > 70: return     # too deep in the forest: no rut
    # 4 intermediate points with lateral jitter, shrinking toward the hut
    N = 5
    vx, vy = dx - f.x, dy - f.y
    nl = math.hypot(vx, vy) or 1
    pts = [(f.x, f.y)]
    for k in range(1, N):
        t = k / N
        j = r.uniform(-2.5, 2.5) * math.sin(t * math.pi)
        pts.append((f.x + vx * t - vy / nl * j, f.y + vy * t + vx / nl * j))
    pts.append((dx, dy))
    if not all(inbox(cell, x, y) for x, y in pts): return
    for a, bb in zip(pts, pts[1:]):
        for u in np.linspace(0, 1, 6):
            x, y = a[0] + (bb[0] - a[0]) * u, a[1] + (bb[1] - a[1]) * u
            if R.in_lane(x, y, .2): return
            for b2, p2 in polys:
                if b2 is not b and p2.contains(Point(x, y)): return
    if _grass_at(sf, *pts[1]) not in ("grass", "yard", "bare", "wood"): return
    m.ribbon("soil", pts, r.uniform(.5, .75), lambda xs, ys: ground(xs, ys) + .08,
             color="#%02x%02x%02x" % (158 + int(r.uniform(-10, 10)), 136 + int(r.uniform(-8, 8)), 108 + int(r.uniform(-8, 8))))


def _clearing(m, cell, b, r, lod):
    """gravel strip raked out along every free wall of the building (no overlap at corners)."""
    dz = .07
    for e in b.edges:
        if e.get("party", 0) > .5: continue
        Rg = list(b.ring); i = e["i"]
        p, q = np.asarray(Rg[i], float), np.asarray(Rg[(i + 1) % len(Rg)], float)
        if math.dist(p, q) < 1.5: continue
        n = np.asarray(e["normal"], float)
        w = r.uniform(3.5, 5.5)
        ring = [tuple(p + n * .12), tuple(q + n * .12), tuple(q + n * w), tuple(p + n * w)]
        if not all(inbox(cell, x, y, .5) for x, y in ring): continue
        z0 = dz + r.uniform(0, .01)
        m.polygon("gravel", ring, lambda xs, ys, z0=z0: ground(xs, ys) + z0,
                  color="#%02x%02x%02x" % (188 + int(r.uniform(-10, 10)), 180 + int(r.uniform(-8, 8)), 164 + int(r.uniform(-8, 8))))


def build(cell, m, lod):
    if lod >= 2: return
    roads, bs, polys = _ctx(cell, _TRACK)
    sf = surfaces(cell)
    r = rng(cell, "det")
    for b in bs:
        _hut_track(m, cell, sf, roads, polys, b, rng(b.id, "rut"), lod)
        _clearing(m, cell, b, rng(b.id, "clr"), lod)


def place(cell):
    roads_m, bs, polys = _ctx(cell, _MAIN)
    r = rng(cell, "place")
    # roadside rest spot on the unclassified lane where it crosses the forest edge
    best = None
    for g, rd in roads_m:
        for t in np.arange(0, g.length, 4.0):
            f = g.interpolate(t)
            if not inbox(cell, f.x, f.y, 2): continue
            best = (g, f)
            break
        if best: break
    if best:
        g, f = best
        t2 = min(g.project(f) + .5, g.length); f2 = g.interpolate(t2)
        dx, dy = f2.x - f.x, f2.y - f.y
        nl = math.hypot(dx, dy) or 1
        side = 1 if r.random() < .5 else -1
        bx = f.x - dy / nl * side * 4.0; by = f.y + dx / nl * side * 4.0
        if not R.in_lane(bx, by, .4) and not any(p.contains(Point(bx, by)) for _, p in polys) \
                and inbox(cell, bx, by, .5):
            sf = surfaces(cell)
            if _grass_at(sf, bx, by) in ("grass", "yard", "bare", "wood"):
                rot = math.degrees(math.atan2(f.y - by, f.x - bx))    # open side to the lane
                z = float(ground(bx, by)) + .06
                tx, ty = dx / nl, dy / nl                             # along the lane
                yield "furniture/bench", bx, by, z, rot, 1.0
                yield "furniture/picnic_table", bx - tx * 3.2, by - ty * 3.2, \
                    float(ground(bx - tx * 3.2, by - ty * 3.2)) + .06, rot + 90, 1.0
                yield "furniture/bin_steel", bx + tx * 2.2, by + ty * 2.2, \
                    float(ground(bx + tx * 2.2, by + ty * 2.2)) + .06, r.uniform(0, 360), 1.0
                yield "furniture/info_board", bx - ty * 2.6, by + tx * 2.6, \
                    float(ground(bx - ty * 2.6, by + tx * 2.6)) + .06, rot, 1.0