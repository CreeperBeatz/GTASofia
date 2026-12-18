"""c14_-2 - the middle of zh.k Goce Delchev: Lidl and its 188-space lot on Todor
Kableshkov, the parallel 8-floor slabs bl.253/254/256/257 along Luis Aiier and 406-ta,
the last village rows (bl.6/10/11, the 406-5 row, garages) and the community centre on
Trotoara. Details: worn paths through the slab and village yards, gravel by the garages,
clothes lines, the playground east of bl.256. Metres; cell box [1000,-2000,1200,-1800]."""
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


def _gravel(m, hs, poly):
    """yard gravel, buildings cut out so no vertex lands inside one"""
    q = poly.difference(hs)
    if q.is_empty:
        return
    m.drape("gravel", q, 0.04, step=4)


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
    from shapely.geometry import box
    hs = _ctx(cell)
    # ---- worn paths: the village rows and the slab yards
    _worn(m, hs, [(1101, -1856), (1097, -1851), (1093, -1847)])          # 406-5 row -> service lane
    _worn(m, hs, [(1096, -1849), (1102, -1844), (1106, -1840)])          # -> bl.10
    _worn(m, hs, [(1092, -1829), (1098, -1827), (1103, -1826)])          # bl.11 <-> bl.10
    _worn(m, hs, [(1143, -1806), (1138, -1811), (1134, -1817)])          # bl.256 west yard
    _worn(m, hs, [(1031, -1805), (1037, -1805.5), (1042, -1803.5)])      # community centre -> Luis Aiier
    _worn(m, hs, [(1046, -1900), (1052, -1903), (1058, -1907)])          # bl.253 south end -> 406-ta
    # ---- gravel aprons at the garages and the 406-5 row
    _gravel(m, hs, box(1078, -1896, 1114, -1868))
    _gravel(m, hs, box(1087, -1880, 1119, -1854))
    # ---- clothes lines in the village yard between the rows
    _clothes(m, hs, (1100, -1850), (1112, -1849))
    _clothes(m, hs, (1098, -1844), (1108, -1843))
    _clothes(m, hs, (1093, -1822), (1102, -1821))


def place(cell):
    hs = _ctx(cell)
    g = ground
    # the mapped playground point east of bl.256 (no playground area, so no set is placed for it)
    for nm, x, y, rot in (("swing", 1177.5, -1845.0, 200.0), ("slide", 1176.0, -1849.0, 20.0),
                          ("seesaw", 1173.0, -1846.5, 90.0)):
        if _free(hs, x, y):
            yield "furniture/" + nm, x, y, float(g(x, y)) + 0.06, rot, 1.0
    for x, y, rot in ((1174.5, -1844.0, 0.0), (1034.0, -1804.0, 90.0), (1097.5, -1848.0, 180.0)):
        if _free(hs, x, y):
            yield "furniture/bench_iron", x, y, float(g(x, y)) + 0.06, rot, 1.0