"""c08_19: courtyards of бл. 22 / 22А / 23 and tower 34, the shop row by бул. Вардар.
Worn desire-paths from every stairwell door, cross-paths between them, clothes lines by
бл. 22, benches and bins at the doors, seats under the big trees. (Helpers copied per file
on purpose - cell files must stand alone.)"""
import math
import numpy as np
import shapely
from shapely.geometry import Point
from ks import ground, rng, surfaces
from ks.data import D
from ks import roads as R

SLABS = ("w81074904", "w167325553", "w167325544", "w167325765")     # panel blocks + tower 34


def _class_at(sf, x, y):
    for k, g in sf.items():
        if g is not None and g.contains(Point(x, y)): return k
    return None


def _doors(cell, ids):
    """(x, y, outward normal) of every staircase entrance of the given buildings."""
    for bid in ids:
        b = D.by_id.get(bid)
        if not b: continue
        ring, edges = b.ring, b.get("edges") or []
        for e in b.get("entrances") or []:
            i = e.get("edge")
            if i is None or i >= len(ring) or i >= len(edges): continue
            p0, p1 = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p0, p1) or 1.0
            at = min(max(e.get("at", 0.0), 0.6), L - 0.6)
            d = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
            n = edges[i].get("normal") or (d[1], -d[0])
            yield bid, p0[0] + d[0] * at + n[0] * .9, p0[1] + d[1] * at + n[1] * .9, n


BOX = None   # cell bounds, set by build(); paths stay inside


def _desire(m, pts, width, r, sf, hs):
    """A worn dirt path through the given points; dropped where a car drives or a wall stands."""
    P = np.asarray(pts, float)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    n = max(1, int(s[-1] / 1.2))
    t = np.unique(np.r_[np.linspace(0, s[-1], n + 1), s])
    X, Y = np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])
    run = []
    for x, y in zip(X, Y):
        if not (BOX[0] + 1 <= x <= BOX[2] - 1 and BOX[1] + 1 <= y <= BOX[3] - 1) or \
           R.in_lane(x, y, .35) or hs.contains(Point(x, y)) or \
           _class_at(sf, x, y) in ("building", "cut", "water", "carriageway", "tram_bed", "parking"):
            if len(run) >= 2: m.ribbon("gravel", run, width, lambda a, b: ground(a, b) + .025)
            run = []
            continue
        run.append((x, y))
    if len(run) >= 2: m.ribbon("gravel", run, width, lambda a, b: ground(a, b) + .025)


def _clothes(m, x, y, ang, length=7.0):
    """Two steel poles with a sagging line between - the courtyard clothes line."""
    dx, dy = math.cos(ang), math.sin(ang)
    for t in (0.0, 1.0):
        px, py = x + dx * length * t, y + dy * length * t
        gz = ground(px, py)
        m.tube("metal_dark", [(px, py, gz), (px, py, gz + 2.15)], .03, 5, "#6a6f72")
    pts = []
    for i in range(5):
        t = i / 4
        px, py = x + dx * length * t, y + dy * length * t
        pts.append((px, py, ground(px, py) + 2.02 - .22 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, .007, 3, "#4c4f52")


def build(cell, m, lod):
    if lod > 1: return
    from ks.data import cell_box
    sf = surfaces(cell)
    box = cell_box(cell)
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if box.buffer(60).intersects(b.poly())])
    shapely.prepare(hs)
    global BOX; BOX = box.bounds
    r = rng(cell, "paths")

    doors = list(_doors(cell, SLABS))
    ends = []
    for bid, x, y, n in doors:
        L = 9 + 7 * r.random()
        pts = [(x, y), (x + n[0] * L * .45 + r.uniform(-.7, .7), y + n[1] * L * .45 + r.uniform(-.7, .7)),
               (x + n[0] * L, y + n[1] * L)]
        _desire(m, pts, 1.5, r, sf, hs)
        ends.append((x + n[0] * L, y + n[1] * L))
    # cross-paths between near ends (the network people actually walk)
    for i in range(len(ends)):
        for j in range(i + 1, len(ends)):
            a, b = ends[i], ends[j]
            d = math.dist(a, b)
            if 12 < d < 42 and r.random() < .5:
                mx, my = (a[0] + b[0]) / 2 + r.uniform(-1.5, 1.5), (a[1] + b[1]) / 2 + r.uniform(-1.5, 1.5)
                _desire(m, [a, (mx, my), b], 1.3, r, sf, hs)
    # clothes lines in the green by бл. 22 (south face, between it and Рибен буквар)
    for k, (cx, cy, ang) in enumerate(((-46, 2344, .35), (-38, 2346, .1), (-30, 2343, .45))):
        if not R.in_lane(cx, cy, 1) and not hs.contains(Point(cx, cy)):
            _clothes(m, cx, cy, ang + r.uniform(-.1, .1), 6 + 2 * r.random())


def place(cell):
    from ks.data import cell_box
    sf = surfaces(cell)
    box = cell_box(cell)
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if box.buffer(40).intersects(b.poly())])
    shapely.prepare(hs)
    r = rng(cell, "props")

    def ok(x, y):
        if R.in_lane(x, y, .4) or hs.contains(Point(x, y)): return False
        return _class_at(sf, x, y) in ("grass", "yard", "bare", "pavement", "path_paved")

    def z(x, y):
        k = _class_at(sf, x, y)
        return ground(x, y) + (.13 if k in ("pavement", "path_paved", "cycleway") else .06)

    for bid, x, y, n in _doors(cell, SLABS):
        rr = rng(bid, "doorprops")
        if rr.random() < .55:                                   # bench 3 m out from the door
            bx, by = x + n[0] * 3.2, y + n[1] * 3.2
            if ok(bx, by):
                yield "furniture/bench_iron" if rr.random() < .6 else "furniture/bench", bx, by, z(bx, by), \
                    math.degrees(math.atan2(n[1], n[0])) + rr.uniform(-8, 8), 1.0
        if rr.random() < .6:                                    # bin a step from the stairs
            bx, by = x + n[0] * 1.8 + n[1] * 1.2, y + n[1] * 1.8 - n[0] * 1.2
            if ok(bx, by):
                yield "furniture/bin_steel", bx, by, z(bx, by), rr.uniform(0, 360), 1.0
    # seats in the shade of a few big trees
    trees = [p for p in D.points["tree"] if p.get("cell") == "c08_19"]
    for p in r.sample(trees, min(3, len(trees))):
        bx, by = p["x"] + r.uniform(-2.5, 2.5), p["y"] + r.uniform(-2.5, 2.5)
        if ok(bx, by):
            yield "furniture/bench", bx, by, z(bx, by), r.uniform(0, 360), 1.0
    # a table by the playground
    for p in [q for q in D.points.get("playground", []) if q.get("cell") == "c08_19"][:1]:
        bx, by = p["x"] + 4, p["y"] - 3
        if ok(bx, by):
            yield "furniture/picnic_table", bx, by, z(bx, by), r.uniform(0, 180), 1.0