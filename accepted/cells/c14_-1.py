"""c14_-1 - south of the estate: the two EPK towers bl.1 (16 fl, 1967) and bl.115
(14 fl, 1976), Luis Aiier 9, the bl.252 slab, the modern 260A/B/V and the old houses
of Silivria / Luis Aiier 8-19, the little park by Silivria and the memorial corner.
Details: worn paths in the tower yards, the park loop and its bench-free picnic corner,
the playground by bl.252, clothes lines by the old houses. Metres; cell box
[1000,-1800,1200,-1600]."""
import math
import shapely
from shapely.geometry import Point, box
from ks import D, ground, rng, surfaces
from ks import roads as R

_C = {}


def _ctx(cell):
    if cell not in _C:
        x0, y0, x1, y1 = D.cells[cell]["bounds"]
        near = shapely.box(x0 - 30, y0 - 30, x1 + 30, y1 + 30)
        _C[cell] = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
    return _C[cell]


def _free(hs, x, y):
    return not hs.contains(Point(x, y)) and not R.in_lane(x, y, margin=0.0)


def _worn(m, hs, pts, width=1.6):
    """dirt footpath worn across a yard: 1.5 m steps, drops out in lanes and buildings"""
    run = []

    def flush():
        if len(run) > 1:
            m.ribbon("soil", run, width, lambda xs, ys: ground(xs, ys) + 0.085)
        run.clear()

    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(round(math.dist(a, b) / 1.5)))
        for k in range(n + 1):
            t = k / n
            p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            if _free(hs, *p):
                run.append(p)
            else:
                flush()
    flush()


WOOD = ["#84796c", "#8f8474", "#786f63", "#8a7d6c", "#7e7260", "#8b8072"]


def _plank(m, hs, pts, h=1.35):
    """weathered plank fence: one board wall per 2.4 m segment, a post every so often"""
    rr = rng("plank", tuple(pts[0]))
    for a, b in zip(pts[:-1], pts[1:]):
        for run in R.clear([a, b], margin=.2):
            n = max(1, int(round(math.dist(run[0], run[-1]) / 2.4)))
            ang = math.degrees(math.atan2(run[-1][1] - run[0][1], run[-1][0] - run[0][0]))
            for k in range(n):
                t0, t1 = k / n, (k + 1) / n
                p = (run[0][0] + (run[-1][0] - run[0][0]) * t0, run[0][1] + (run[-1][1] - run[0][1]) * t0)
                q = (run[0][0] + (run[-1][0] - run[0][0]) * t1, run[0][1] + (run[-1][1] - run[0][1]) * t1)
                mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                if not (_free(hs, *p) and _free(hs, *q) and _free(hs, mx, my)):
                    continue
                z = float(ground(mx, my))
                hh = h + rr.uniform(-.12, .12)
                m.box("wood", (mx, my, z + hh / 2), (math.dist(p, q) * .97, .05, hh), ang, color=rr.choice(WOOD), bottom=False)
                if rr.random() < .35:
                    m.box("wood", (p[0], p[1], z + (hh + .12) / 2), (.09, .09, hh + .12), 0, color="#6f675c", bottom=False)


def _metal(m, hs, pts, h=1.7):
    """thin posts + two rails: yard fencing"""
    for a, b in zip(pts[:-1], pts[1:]):
        for run in R.clear([a, b], margin=.2):
            n = max(1, int(round(math.dist(run[0], run[-1]) / 3.0)))
            ang = math.degrees(math.atan2(run[-1][1] - run[0][1], run[-1][0] - run[0][0]))
            for k in range(n + 1):
                t = k / n
                p = (run[0][0] + (run[-1][0] - run[0][0]) * t, run[0][1] + (run[-1][1] - run[0][1]) * t)
                if not _free(hs, *p):
                    continue
                z = float(ground(*p))
                m.box("metal_dark", (p[0], p[1], z + h / 2), (.06, .06, h), 0, bottom=False)
            for k in range(n):
                t0, t1 = k / n, (k + 1) / n
                p = (run[0][0] + (run[-1][0] - run[0][0]) * t0, run[0][1] + (run[-1][1] - run[0][1]) * t0)
                q = (run[0][0] + (run[-1][0] - run[0][0]) * t1, run[0][1] + (run[-1][1] - run[0][1]) * t1)
                mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                if not (_free(hs, *p) and _free(hs, *q)):
                    continue
                zm = float(ground(mx, my))
                for zz in (.55, h - .18):
                    m.box("metal_dark", (mx, my, zm + zz), (math.dist(p, q) * .99, .04, .05), ang, bottom=False)


def _clothes(m, hs, a, b):
    """two steel poles, two sagging lines: the yard line every panel block has"""
    if not (_free(hs, *a) and _free(hs, *b)):
        return
    za, zb = float(ground(*a)), float(ground(*b))
    for p, z in ((a, za), (b, zb)):
        m.tube("metal", [(*p, z), (*p, z + 2.3)], .035, sides=5, color="#6f7a80")
    for h in (1.75, 2.1):
        pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                za + (zb - za) * t + h - .18 * math.sin(math.pi * t)) for t in (0, .25, .5, .75, 1)]
        m.tube("metal_dark", pts, .012, sides=4, caps=False)


def build(cell, m, lod):
    if lod:
        return
    hs = _ctx(cell)
    # ---- worn paths: tower yards and the park
    _worn(m, hs, [(1030, -1627), (1022, -1628.5), (1014, -1627)])         # bl.1 south yard
    _worn(m, hs, [(1144, -1626), (1158, -1625), (1174, -1626)])           # strip north of bl.115
    _worn(m, hs, [(1132, -1677), (1138, -1681), (1144, -1683)])           # Luis Aiier 9 south yard
    _worn(m, hs, [(1112, -1630), (1120, -1627), (1130, -1623), (1137, -1616),
                  (1134, -1607), (1124, -1604), (1114, -1607), (1111, -1616), (1112, -1630)])  # park loop
    _worn(m, hs, [(1104, -1652), (1106, -1646), (1108, -1638)])           # playground -> old houses
    # ---- park edges: low rail fence to the street side, gate gaps left by R.clear
    _metal(m, hs, [(1110, -1631.8), (1140, -1631.8)])
    _metal(m, hs, [(1141.6, -1630), (1141.6, -1603)])
    # ---- village: plank fence and clothes lines by the old houses
    _plank(m, hs, [(1105.5, -1743), (1105.5, -1736)])
    _clothes(m, hs, (1100.5, -1636), (1107, -1635))
    _clothes(m, hs, (1106, -1740), (1114, -1739))


def place(cell):
    hs = _ctx(cell)
    g = ground
    # the mapped playground point east of bl.252 (no playground area, so no set is placed for it)
    for nm, x, y, rot in (("swing", 1102.0, -1653.0, 90.0), ("slide", 1104.5, -1656.5, 250.0),
                          ("climbing_frame", 1101.5, -1658.5, 0.0)):
        if _free(hs, x, y):
            yield "furniture/" + nm, x, y, float(g(x, y)) + 0.06, rot, 1.0
    for x, y, rot in ((1100.5, -1654.5, 90.0),          # playground bench
                      (1116.0, -1624.0, 200.0),         # park picnic corner
                      (1020.0, -1626.0, 90.0),          # bl.1 yard bench
                      (1054.0, -1781.0, 134.0)):        # bench facing the memorial
        if _free(hs, x, y):
            yield "furniture/bench_iron", x, y, float(g(x, y)) + 0.06, rot, 1.0
    if _free(hs, 1118.0, -1622.5):
        yield "furniture/picnic_table", 1118.0, -1622.5, float(g(1118.0, -1622.5)) + 0.06, 30.0, 1.0