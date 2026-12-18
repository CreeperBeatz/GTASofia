"""c-9_-6: the Belovoditsa villa estate on the slope.
A worn gravel path from the winding service road up to the north face of the big
1981 villa, soil flower beds with shrubs along its front wall, two benches facing
the valley from the south garden, a bin at the path head, and a gravel apron along
the west side of the flat-roof brick house by the road. All heights from
ground(x, y); nothing in the traffic lane."""
import math
import numpy as np
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces

CELL = "c-9_-6"
VILLA = "w169801287"
BRICK = "m1647617213"
PATH_W = 1.2
APRON_D = 4.0
SOIL = "#6b5844"


def _class_at(sf, q):
    q = q if isinstance(q, Point) else Point(*q)
    for k, g in sf.items():
        if k in ("building", "cut"): continue
        try:
            if g.contains(q): return k
        except Exception: pass
    return None


def _open(sf, q, ok=("yard", "grass", "bare")):
    return _class_at(sf, q) in ok


def _nearest_road(cell, q, cap=40.0):
    best = None
    for r in D.in_cell("roads", cell):
        L = LineString([p[:2] for p in r["pts"]])
        d = L.distance(Point(q))
        if d < cap and (best is None or d < best[0]): best = (d, L, r)
    return best


def _villa_north_edge():
    """The villa's street-facing north edge as (p, q, outward normal, length)."""
    ring = [tuple(p[:2]) for p in D.by_id[VILLA]["ring"]]
    nr = _nearest_road(CELL, (-3455, -2745), cap=25)
    if nr is None: return None
    _, L, _ = nr
    best = None
    for i in range(len(ring)):
        p, q = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
        mid = (p + q) / 2
        d = L.distance(Point(mid))
        if best is None or d < best[0]: best = (d, p, q, mid)
    d, p, q, mid = best
    e = q - p; nlen = np.linalg.norm(e); e = e / nlen
    n = np.array([e[1], -e[0]])                             # outward for a CCW ring
    # make sure the normal points away from the villa centre
    c = np.array(D.by_id[VILLA]["centre"][:2])
    if n @ (mid - c) < 0: n = -n
    return p, q, n, nlen


def _front_beds(sf):
    """Two soil beds along the villa's north wall; returns [(poly points), ...]."""
    ed = _villa_north_edge()
    if ed is None: return []
    p, q, n, nlen = ed
    out = []
    for u0, u1 in ((1.2, 7.0), (8.6, nlen - 1.2)):
        if u1 - u0 < 1.5: continue
        a, b = p + (q - p) / nlen * u0, p + (q - p) / nlen * u1
        c, d = b + n * 1.35, a + n * 1.35
        mids = ((a + b) / 2 + n * .7, (c + d) / 2)
        if all(_open(sf, m) for m in mids):
            out.append([tuple(a), tuple(b), tuple(c), tuple(d)])
    return out


def _apron(m, sf, bid):
    """Gravel apron along the side of a house nearest a road."""
    b = D.by_id[bid]
    ring = [tuple(p[:2]) for p in b["ring"]]
    best = None
    for r in D.in_cell("roads", b["cell"]):
        L = LineString([q[:2] for q in r["pts"]])
        for i in range(len(ring)):
            p, q = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
            d = L.distance(Point((p + q) / 2))
            if best is None or d < best[0]: best = (d, p, q, L)
    if best is None or best[0] > 25: return
    d, p, q, L = best
    e = q - p; e = e / np.linalg.norm(e)
    n = np.array([e[1], -e[0]])
    c = np.array(b["centre"][:2])
    if n @ ((p + q) / 2 - c) < 0: n = -n
    a, b2 = p + n * .15, p + n * APRON_D
    c2, d2 = q + n * APRON_D, q + n * .15
    if not _open(sf, (a + b2) / 2) or not _open(sf, (c2 + d2) / 2): return
    m.polygon("gravel", [tuple(a), tuple(b2), tuple(c2), tuple(d2)], lambda xs, ys: ground(xs, ys) + .02)


def build(cell, m, lod):
    if lod: return                                          # estate details: near view only
    sf = surfaces(cell)
    # ---- worn gravel path: service road -> villa north face
    ed = _villa_north_edge()
    if ed is not None:
        p, q, n, nlen = ed
        wall = (p + q) / 2 + n * .3
        nr = _nearest_road(CELL, tuple(wall), cap=25)
        if nr is not None:
            L = nr[1]
            s = L.project(Point(wall)); road_pt = np.array(L.interpolate(s).coords[0])
            a = wall + n * .0
            u = (road_pt - a); u = u / (np.linalg.norm(u) or 1)
            r = rng(cell, "path")
            mid1 = a + u * np.linalg.norm(road_pt - a) * .35 + np.array([-u[1], u[0]]) * r.uniform(-1.5, 1.5)
            mid2 = a + u * np.linalg.norm(road_pt - a) * .7 + np.array([-u[1], u[0]]) * r.uniform(-1.5, 1.5)
            end = road_pt - u * (nr[2].get("width", 4.0) / 2 + .2)
            m.ribbon("gravel", [tuple(a), tuple(mid1), tuple(mid2), tuple(end)], PATH_W,
                     lambda xs, ys: ground(xs, ys) + .02)
    # ---- flower beds along the villa front
    for poly in _front_beds(sf):
        m.polygon("soil", poly, lambda xs, ys: ground(xs, ys) + .06, color=SOIL)
    # ---- gravel apron by the brick house
    _apron(m, sf, BRICK)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "estate")
    # shrubs in the flower beds (same deterministic layout as the soil polygons)
    for poly in _front_beds(sf):
        a, b, c, d = [np.array(p) for p in poly]
        n = (c - b) / np.linalg.norm(c - b)
        t = (b - a) / np.linalg.norm(b - a)
        for u in (.18, .5, .82):
            q = a + t * np.linalg.norm(b - a) * u + n * .65
            if not _open(sf, q): continue
            x, y = float(q[0]), float(q[1])
            yield "trees/shrub", x, y, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.7, 1.05)
    # two benches on the south garden, facing the valley
    ring = [tuple(p[:2]) for p in D.by_id[VILLA]["ring"]]
    s_edge = max(ring, key=lambda p: -p[1])                 # southernmost corner
    for k, dx in enumerate((-2.2, 2.2)):
        q = np.array(s_edge) + np.array([dx, -4.5])
        if not _open(sf, q): continue
        x, y = float(q[0]), float(q[1])
        yield "furniture/bench", x, y, ground(x, y) + .06, -90.0 + r.uniform(-6, 6), 1.0
    # bin at the path head by the road
    ed = _villa_north_edge()
    if ed is not None:
        p, q, n, nlen = ed
        wall = (p + q) / 2 + n * .3
        nr = _nearest_road(CELL, tuple(wall), cap=25)
        if nr is not None:
            L = nr[1]
            road_pt = np.array(L.interpolate(L.project(Point(wall))).coords[0])
            u = (wall - road_pt); u = u / (np.linalg.norm(u) or 1)
            side = np.array([-u[1], u[0]])
            bpos = road_pt + u * (nr[2].get("width", 4.0) / 2 + 1.2) + side * 1.6
            if _open(sf, bpos):
                x, y = float(bpos[0]), float(bpos[1])
                yield "furniture/bin_steel", x, y, ground(x, y) + .06, r.uniform(0, 360), 1.0