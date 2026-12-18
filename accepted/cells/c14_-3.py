"""c14_-3 - north end of zh.k Goce Delchev: bl. 259 (1992 stepped slab) over Todor
Kableshkov, the dm and the 406-ta service lane west of it, and the old Todor Dzhebarov
village rows (1940s-70s houses, garages). Details: worn dirt paths in the yards, plank
front fences along Dzhebarov, clothes lines between dm and bl. 259, a screened waste
corner by the bus stop. Metres; cell box [1000,-2200,1200,-2000]."""
import math
import shapely
from shapely.geometry import Point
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
    """thin posts + two rails: the yard / waste-corner fencing of the panel estates"""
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
    # ---- worn paths: dm <-> bl.259 yard, village street -> yards, houses -> garages
    _worn(m, hs, [(1069, -2046), (1070, -2033), (1074, -2018), (1080, -2004)])
    _worn(m, hs, [(1048.5, -2183), (1043, -2177), (1037, -2171), (1032, -2165)])
    _worn(m, hs, [(1028, -2131), (1033, -2134), (1037, -2137)])
    # ---- plank front fences along Todor Dzhebarov, gate gap at the middle
    _plank(m, hs, [(1047.5, -2193), (1048, -2184)])
    _plank(m, hs, [(1048.5, -2179), (1049.5, -2168)])
    # ---- clothes lines in the dm / bl.259 yard and by the garages
    _clothes(m, hs, (1069.5, -2050), (1083, -2049))
    _clothes(m, hs, (1071, -2031), (1082, -2030))
    _clothes(m, hs, (1032, -2146), (1044, -2144))
    # ---- waste corner by the bus stop, screened on three sides, gate to the north
    _metal(m, hs, [(1068.5, -2157.5), (1068.5, -2163.5), (1077.5, -2164), (1077.5, -2157.5)])


def place(cell):
    hs = _ctx(cell)
    g = ground
    for x, y in ((1072.5, -2039), (1079, -2019)):                     # yard benches between dm and bl.259
        if _free(hs, x, y):
            yield "furniture/bench_iron", x, y, float(g(x, y)) + 0.06, 90.0, 1.0