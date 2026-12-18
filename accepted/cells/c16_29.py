"""c16_29 — the tram depot and the garage rows south of it, with the last panel block on the
west edge. Mostly industrial ground; what the cell adds: a worn service path through the depot
yard between the sheds and garages, a bench or two where the grass strip meets the panel block,
and a bin by the panel staircase."""
import math

import shapely
from shapely.geometry import LineString, Point

from ks.data import D, ground, surfaces

PATH_DZ = 0.09
PATH_W = 1.5

ROUTES = [
    [(1420, 4298), (1438, 4304), (1443, 4316), (1443, 4328), (1436, 4342), (1424, 4356), (1410, 4366), (1402, 4372)],
    [(1438, 4304), (1448, 4312), (1458, 4320)],
    [(1443, 4328), (1445.5, 4331.0)],
]
BENCHES = [                                    # x, y, rot: west green strip by the panel, depot yard
    (1406.0, 4252.0, 0.0),
    (1426.0, 4354.0, -120.0),
]
BINS = [
    (1419.4, 4182.0),   # panel 166929205 staircase
]

_CELL = None


def _box(cell, inset=0.4):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return shapely.box(x0 + inset, y0 + inset, x1 - inset, y1 - inset)


def _paths(m, cell, routes, w=PATH_W, step=2.0):
    bx = _box(cell)
    for pts in routes:
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1).intersection(bx)
        if not g.is_empty:
            m.drape("soil", g, PATH_DZ, step)


def build(cell, m, lod):
    if lod > 0:
        return
    _paths(m, cell, ROUTES)


def _z(x, y):
    s = surfaces(_CELL)
    p = Point(x, y)
    for k in ("pavement", "playground", "path_paved"):
        g = s.get(k)
        if g is not None and not g.is_empty and g.contains(p):
            return ground(x, y) + 0.14
    return ground(x, y) + 0.07


def place(cell):
    global _CELL
    _CELL = cell
    from ks import roads as R
    for x, y, rot in BENCHES:
        yield "furniture/bench", x, y, _z(x, y), rot, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.08, 0.0, 1.0
    # more benches under the trees of the green strip, away from the depot traffic
    from ks.data import D as _D
    trees = [p for p in _D.points["tree"] if p.get("cell") == cell]
    s = surfaces(cell)
    hs = shapely.union_all([shapely.Polygon(b["ring"]) for b in _D.in_cell("buildings", cell)])
    got = 0
    for i, t in enumerate(trees):
        if got >= 2:
            break
        if i % 9:
            continue
        x, y = t["x"], t["y"]
        p = Point(x, y)
        if not (1400 <= x <= 1447 and 4200 <= y <= 4264):     # the green strip only
            continue
        if R.in_lane(x, y, 1.5) or hs.contains(p):
            continue
        g = s.get("grass")
        if g is not None and not g.is_empty and not g.contains(p):
            continue
        rot = 0.0
        bx, by = x + 1.6, y
        if R.in_lane(bx, by, 0.6) or hs.contains(Point(bx, by)):
            continue
        yield "furniture/bench", round(bx, 2), round(by, 2), ground(bx, by) + 0.07, rot, 1.0
        got += 1