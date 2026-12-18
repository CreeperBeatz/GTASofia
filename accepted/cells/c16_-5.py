"""Krastova vada NW, cell c16_-5 (Даниил Етрополски / Никола Крушкин-Чолака villa quarter).

build(): worn dirt-and-gravel paths from every house to its street, gravel aprons in front of
the garages and sheds, and the missing support posts under the carport slabs (the shared
carport style only columns the bounding-box grid, which leaves an L-shaped slab floating).
place(): a few cars and wheelie bins in the yards - nothing the generic prop modules
already place from the map data.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point
from ks import D, ground, rng, Mesh, Wall
from ks import roads as R

X0, Y0, X1, Y1 = D.cells["c16_-5"]["bounds"]

HOUSE = {"house", "detached", "semidetached_house", "bungalow", "apartments", "yes"}
OUT = {"garage", "shed"}
CARS = ["logan", "hatch", "wagon", "suzuki", "saloon", "vaz", "hatch5", "compact"]
PATH_DZ = 0.11            # above the 0.08 concrete apron and the 0.06 yard: never buried
APRON_DZ = 0.10
PATH_W = 1.5


def _lane():
    """Traffic lanes near this cell, as one prepared polygon."""
    near = shapely.box(X0 - 30, Y0 - 30, X1 + 30, Y1 + 30)
    parts = [R.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in R.drivable()
             if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    g = shapely.union_all(parts) if parts else Point(1e9, 1e9)
    shapely.prepare(g)
    return g


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _strip(p, q, w):
    """Rectangle polygon from p to q, width w."""
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy)
    if L < .1: return None
    px, py = -dy / L * w / 2, dx / L * w / 2
    return Polygon([(p[0] + px, p[1] + py), (q[0] + px, q[1] + py),
                    (q[0] - px, q[1] - py), (p[0] - px, p[1] - py)])


def _blocked(p, q, others):
    """True where the segment crosses another building."""
    ln = shapely.LineString([p, q])
    return any(poly.intersection(ln).length > .3 for poly in others)


def _trim(p, direction, lane, tmax):
    """Point along `direction` from p, stopping just before the traffic lane."""
    end = None
    for t in np.arange(1.2, tmax, .4):
        q = (p[0] + direction[0] * t, p[1] + direction[1] * t)
        if lane.contains(Point(q)): break
        end = q
    return end


def _edge_mid(b, i):
    ring = b.ring; n = len(ring)
    i %= n; j = (i + 1) % n
    return ((ring[i][0] + ring[j][0]) / 2, (ring[i][1] + ring[j][1]) / 2), (ring[i], ring[j])


def _path(b, m, lane, others):
    """A worn path from the house edge nearest the street to the street edge."""
    r = rng(b.id, "path")
    ring = b.ring; n = len(ring)
    cands = [e for e in (b.edges or []) if e.get("road_dist") is not None and e.get("party", 0) < .5]
    if cands:
        e = min(cands, key=lambda e: e["road_dist"])
        p, _ = _edge_mid(b, e["i"])
        nx, ny = e["normal"]
        start = (p[0] + nx * .3, p[1] + ny * .3)
        tmax = min(e["road_dist"] + 9.0, 34.0)
        end = _trim(start, (nx, ny), lane, tmax)
    else:
        # no road on any edge: walk to the nearest drivable line within 32 m
        cx = sum(q[0] for q in ring) / n; cy = sum(q[1] for q in ring) / n
        best = None
        for rr in R.drivable():
            if rr["tunnel"] or rr["bridge"]: continue
            ln = R.line(rr)
            d = ln.distance(Point(cx, cy))
            if d < 32 and (best is None or d < best[0]): best = (d, ln)
        if best is None: return
        d, ln = best
        q = ln.interpolate(ln.project(Point(cx, cy)))
        i = min(range(n), key=lambda k: math.dist(ring[k], (q.x, q.y)))
        p = ring[i]
        dx, dy = q.x - p[0], q.y - p[1]; L = math.hypot(dx, dy)
        if L < 2: return
        start = (p[0] + dx / L * .3, p[1] + dy / L * .3)
        end = _trim(start, (dx / L, dy / L), lane, min(L + 6.0, 34.0))
    if end is None or math.dist(start, end) < 2.0: return
    if _blocked(start, end, others): return
    w = PATH_W * (.85 + .35 * r.random())
    poly = _strip(start, end, w)
    if poly is None: return
    m.drape("soil" if r.random() < .75 else "gravel", poly, PATH_DZ, 2.0)


def _apron(b, m):
    """Gravel in front of a garage / shed, where cars and wood stand."""
    r = rng(b.id, "yard")
    poly = Polygon(_ccw(b.ring)).buffer(1.4)
    if poly.area < 12: return
    m.drape("gravel", poly, APRON_DZ, 2.0)


def _posts(b, m, lane):
    """Concrete posts under the carport slab wherever the shared style left the slab floating."""
    z0 = float(b.z0); zt = float(b.z1) - .3            # slab underside
    if zt - z0 < 1.2: return
    ring = _ccw(b.ring)
    P = np.array(ring, float)
    # the same bounding frame and column grid gen/arch/utility.py uses
    d = np.roll(P, -1, 0) - P; L = np.hypot(d[:, 0], d[:, 1]); i = int(np.argmax(L))
    ang = math.degrees(math.atan2(d[i, 1], d[i, 0])); c = math.radians(-ang)
    ca, sa = math.cos(c), math.sin(c)
    ctr = (float(P[:, 0].mean()), float(P[:, 1].mean()))
    u = (P[:, 0] - ctr[0]) * ca - (P[:, 1] - ctr[1]) * sa
    v = (P[:, 0] - ctr[0]) * sa + (P[:, 1] - ctr[1]) * ca
    u0, v0, u1, v1 = float(u.min()), float(v.min()), float(u.max()), float(v.max())
    poly = Polygon(ring); inner = poly.buffer(-.5)
    wide = v1 - v0 > 9
    rows = [v0 + .7, v1 - .7] + ([(v0 + v1) / 2] if wide else [])
    have = []
    for vv in rows:
        for uu in np.arange(u0 + .7, u1 - .6, 5.5):
            p = (ctr[0] + uu * ca - vv * sa, ctr[1] + uu * sa + vv * ca)
            if inner.contains(Point(p)): have.append(p)
    if not have:
        have = [(q[0], q[1]) for q in ring]
    # posts every ~3.5 m along the inset outline (0.12 m in: under the slab's overhang, and
    # every box corner stays clear of the 0.3 m interior strip the checker reads as
    # "inside the building"), nowhere near an existing column
    ib = poly.buffer(-.12).exterior
    if ib.is_empty or ib.length < 4: return
    for s in np.arange(0, ib.length, 3.5):
        p = ib.interpolate(s)
        if any(math.dist((p.x, p.y), h) < 1.7 for h in have): continue
        if lane.contains(Point(p.x, p.y)): continue
        m.box("concrete", (p.x, p.y, (z0 + zt) / 2), (.28, .28, zt - z0), 0, "#a5a199", bottom=False)


def build(cell, m, lod):
    lane = _lane()
    bs = D.in_cell("buildings", cell)
    others = [(b, b.poly()) for b in bs]
    for b, poly in others:
        if b.kind in HOUSE:
            _path(b, m, lane, [p for b2, p in others if b2 is not b])
        elif b.kind in OUT:
            _apron(b, m)
        elif b.kind == "carport":
            _posts(b, m, lane)


def place(cell):
    """Cars and bins in the yards; the generic modules already own trees, lights, kerb cars."""
    bs = D.in_cell("buildings", cell)
    polys = [(b, b.poly()) for b in bs]
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", [])]
    lane = _lane()
    for b in bs:
        if b.kind not in HOUSE: continue
        r = rng(b.id, "cars")
        # one car in the yard for some houses, parked parallel to the nearest street
        if r.random() < .45:
            cands = [e for e in (b.edges or []) if e.get("road") and e.get("party", 0) < .5]
            if cands:
                e = min(cands, key=lambda e: e["road_dist"])
                p, _ = _edge_mid(b, e["i"])
                nx, ny = e["normal"]
                for off in (3.0, 4.2, 5.5):
                    x, y = p[0] + nx * off, p[1] + ny * off
                    if lane.contains(Point(x, y)): continue
                    if any(poly.buffer(.9).contains(Point(x, y)) for b2, poly in polys if b2 is not b): continue
                    if any(math.dist((x, y), t) < 2.2 for t in trees): continue
                    rot = math.degrees(math.atan2(ny, nx)) + 90 + r.uniform(-8, 8)
                    yield "vehicles/" + r.choice(CARS), x, y, ground(x, y) + .02, rot, 1.0
                    break
        # a wheelie bin by the path head of some houses
        if r.random() < .3:
            cands = [e for e in (b.edges or []) if e.get("road_dist") is not None and e.get("party", 0) < .5]
            if not cands: continue
            e = min(cands, key=lambda e: e["road_dist"])
            p, _ = _edge_mid(b, e["i"])
            nx, ny = e["normal"]
            x, y = p[0] + nx * 1.1 + ny * 1.2, p[1] + ny * 1.1 - nx * 1.2
            if lane.contains(Point(x, y)): continue
            if any(math.dist((x, y), t) < 1.2 for t in trees): continue
            yield "furniture/bin_steel", x, y, ground(x, y) + .05, r.uniform(0, 360), 1.0