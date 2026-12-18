"""c09_19: бл. 30 / 30А and the new flats by Пчиня, next to the last corners of the old
village (houses of 1936) with small fenced gardens and clothes lines; the Фантастико
supermarket and the poliklinika at the north edge get their few seats and bins.
(Helpers copied per file on purpose - cell files must stand alone.)"""
import math
import numpy as np
import shapely
from shapely.geometry import Point
from ks import ground, rng, surfaces
from ks.data import D, cell_box
from ks import roads as R

BLOCKS = ("w167325636", "w167325632", "w1241757532", "w258379570")   # panel blocks + 2009 flats
# old-village garden fences: (x0, y0, x1, y1) around two of the 1936 houses
GARDENS = ((42.5, 2283.5, 56.5, 2296.5), (57.5, 2281.5, 72.5, 2295.0))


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
        if not (BOX[0] + 1 <= x <= BOX[2] - 1 and BOX[1] + 1 <= y <= BOX[3] - 1):
            if len(run) >= 2: m.ribbon("gravel", run, width, lambda a, b: ground(a, b) + .025)
            run = []
            continue
        if R.in_lane(x, y, .35) or hs.contains(Point(x, y)):
            if len(run) >= 2: m.ribbon("gravel", run, width, lambda a, b: ground(a, b) + .025)
            run = []
            continue
        k = _class_at(sf, x, y)
        if k in ("building", "cut", "water", "carriageway", "tram_bed", "parking"):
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


def _fence(m, x0, y0, x1, y1, r):
    """Low farm yard: steel posts every ~2.2 m, two bars of wire. Gate left open on one side."""
    h = 1.05
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    gate = r.randrange(4)                                       # one side without wire
    for k in range(4):
        (ax, ay), (bx, by) = corners[k], corners[(k + 1) % 4]
        L = math.dist((ax, ay), (bx, by))
        n = max(1, round(L / 2.2))
        for i in range(n + 1):
            t = i / n
            px, py = ax + (bx - ax) * t, ay + (by - ay) * t
            gz = ground(px, py)
            m.tube("metal_dark", [(px, py, gz), (px, py, gz + h)], .022, 4, "#77706a")
        if k == gate: continue
        for zz in (h - .12, h - .55):
            pts = [(ax + (bx - ax) * t, ay + (by - ay) * t, ground(ax + (bx - ax) * t, ay + (by - ay) * t) + zz)
                   for t in (0.0, .5, 1.0)]
            m.tube("metal_dark", pts, .006, 3, "#5b564f")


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
    # the old lane through the village pocket, and the two fenced plots
    _desire(m, [(43, 2286.5), (50, 2287.5), (57, 2286), (64, 2287), (70, 2289)], 1.8, r, sf, hs)
    for (x0, y0, x1, y1) in GARDENS:
        if not (R.in_lane((x0 + x1) / 2, (y0 + y1) / 2, 1) or hs.contains(Point((x0 + x1) / 2, (y0 + y1) / 2))):
            _fence(m, x0, y0, x1, y1, r)
    for (cx, cy, ang) in ((50, 2292, .2), (63, 2290, -.15), (46, 2277, .5)):
        if not R.in_lane(cx, cy, 1) and not hs.contains(Point(cx, cy)):
            _clothes(m, cx, cy, ang + r.uniform(-.1, .1), 5.5 + 2 * r.random())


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
    # seats by the poliklinika and the supermarket
    for (px, py) in ((93, 2383.5), (99, 2383.5), (165, 2360), (163, 2366)):
        if ok(px, py):
            yield "furniture/bench" if (px + py) % 2 else "furniture/bin_steel", px, py, z(px, py), r.uniform(0, 360), 1.0
    trees = [p for p in D.points["tree"] if p.get("cell") == "c09_19"]
    for p in r.sample(trees, min(2, len(trees))):
        bx, by = p["x"] + r.uniform(-2.5, 2.5), p["y"] + r.uniform(-2.5, 2.5)
        if ok(bx, by):
            yield "furniture/bench", bx, by, z(bx, by), r.uniform(0, 360), 1.0
    for p in [q for q in D.points.get("playground", []) if q.get("cell") == "c09_19"][:1]:
        bx, by = p["x"] + 4, p["y"] - 3
        if ok(bx, by):
            yield "furniture/picnic_table", bx, by, z(bx, by), r.uniform(0, 180), 1.0