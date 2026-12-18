"""c08_18: the corner of бул. Вардар and бул. Възкресение - tower 87 and 132А, бл. 24,
the row of kiosks and shop blocks, the old garage rows. Desire-paths from the stairwells,
a worn strip along the kiosks, café tables by the restaurant, seats by the tram stop.
(Helpers copied per file on purpose - cell files must stand alone.)"""
import math
import numpy as np
import shapely
from shapely.geometry import Point
from ks import ground, rng, surfaces
from ks.data import D, cell_box
from ks import roads as R

BLOCKS = ("w167325566", "w167326259", "w167325270")             # бл. 24 and the two towers


def _class_at(sf, x, y):
    for k, g in sf.items():
        if g is not None and g.contains(Point(x, y)): return k
    return None


def _doors(cell, ids):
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
    sf = surfaces(cell)
    box = cell_box(cell)
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if box.buffer(60).intersects(b.poly())])
    shapely.prepare(hs)
    global BOX; BOX = box.bounds
    r = rng(cell, "paths")

    doors = list(_doors(cell, BLOCKS))
    ends = []
    for bid, x, y, n in doors:
        L = 9 + 7 * r.random()
        _desire(m, [(x, y), (x + n[0] * L * .45 + r.uniform(-.7, .7), y + n[1] * L * .45 + r.uniform(-.7, .7)),
                    (x + n[0] * L, y + n[1] * L)], 1.5, r, sf, hs)
        ends.append((x + n[0] * L, y + n[1] * L))
    for i in range(len(ends)):
        for j in range(i + 1, len(ends)):
            a, b = ends[i], ends[j]
            if 12 < math.dist(a, b) < 42 and r.random() < .5:
                _desire(m, [a, ((a[0] + b[0]) / 2 + r.uniform(-1.5, 1.5), (a[1] + b[1]) / 2 + r.uniform(-1.5, 1.5)), b],
                        1.3, r, sf, hs)
    # the trooping of the week between the kiosk row and бул. Вардар
    _desire(m, [(-140.5, 2064), (-141.5, 2074), (-141, 2084), (-142, 2094), (-144, 2100)], 2.0, r, sf, hs)
    # worn strip between the two long shop blocks and the road
    _desire(m, [(-96, 2090), (-102, 2092), (-110, 2093), (-118, 2094)], 1.6, r, sf, hs)
    for (cx, cy, ang) in ((-158, 2172, .3), (-152, 2167, .1)):
        if not R.in_lane(cx, cy, 1) and not hs.contains(Point(cx, cy)):
            _clothes(m, cx, cy, ang + r.uniform(-.1, .1), 6 + 2 * r.random())


def place(cell):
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

    for bid, x, y, n in _doors(cell, BLOCKS):
        rr = rng(bid, "doorprops")
        if rr.random() < .55:
            bx, by = x + n[0] * 3.2, y + n[1] * 3.2
            if ok(bx, by):
                yield "furniture/bench_iron" if rr.random() < .6 else "furniture/bench", bx, by, z(bx, by), \
                    math.degrees(math.atan2(n[1], n[0])) + rr.uniform(-8, 8), 1.0
        if rr.random() < .6:
            bx, by = x + n[0] * 1.8 + n[1] * 1.2, y + n[1] * 1.8 - n[0] * 1.2
            if ok(bx, by):
                yield "furniture/bin_steel", bx, by, z(bx, by), rr.uniform(0, 360), 1.0
    # kiosk row: a bench and a bin among the kiosks
    for (px, py, what) in ((-142, 2070, "bench"), (-142, 2086, "bench"), (-143.5, 2078, "bin_steel"),
                           (-143, 2092, "bin_steel")):
        if ok(px, py):
            yield "furniture/" + what, px, py, z(px, py), r.uniform(0, 360), 1.0
    # café tables by the restaurant on Вардар
    for (px, py) in ((-79, 2057), (-76.5, 2055.5)):
        if ok(px, py):
            yield "furniture/picnic_table", px, py, z(px, py), r.uniform(0, 180), 1.0
    trees = [p for p in D.points["tree"] if p.get("cell") == "c08_18"]
    for p in r.sample(trees, min(2, len(trees))):
        bx, by = p["x"] + r.uniform(-2.5, 2.5), p["y"] + r.uniform(-2.5, 2.5)
        if ok(bx, by):
            yield "furniture/bench", bx, by, z(bx, by), r.uniform(0, 360), 1.0