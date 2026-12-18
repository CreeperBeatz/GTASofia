"""c02_09 - the village edge north of Славия: sports hall + long low block at Хайдушко
изворче 28, Пътна помощ office, a few houses under the wood by Владайска река, Момкова баня
street under reconstruction.

Added: worn desire-lines to the house doors and the Пътна помощ entrance, a clothes line
and a small fenced garden at the 3-floor house, a bench by the footway in the wood.
"""
import math
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

DZ = 0.10
PATH_W = 1.4


def _zfun(off=DZ):
    def f(xs, ys):
        return ground(xs, ys) + off
    return f


def _densify(pts, step=4.0):
    out = []
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(math.dist(a, b) / step))
        for i in range(n):
            out.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n))
    out.append(tuple(pts[-1]))
    return out


def _path(m, pts, w=PATH_W, off=DZ):
    m.ribbon("soil", _densify(pts), w, _zfun(off))


def build(cell, m, lod):
    if lod > 0:
        return
    # ---- worn paths ------------------------------------------------------------
    # end of the footway -> house doors (w392855197, w392855201)
    _path(m, [(-1265.0, 335.0), (-1256.0, 331.0), (-1250.0, 328.5)])
    _path(m, [(-1252.0, 330.0), (-1245.0, 334.0), (-1240.0, 338.0)], w=1.2)
    # footway -> the 3-floor house up the slope (stops at its south-west wall)
    _path(m, [(-1266.0, 336.0), (-1250.0, 344.0), (-1235.0, 352.0), (-1229.0, 349.5)], w=1.2)
    # service road -> Пътна помощ door on its east wall
    _path(m, [(-1374.5, 303.0), (-1379.0, 306.0), (-1383.0, 308.0)], w=1.2)
    # Момкова баня street end -> waste corner and the wood footway
    _path(m, [(-1387.0, 379.0), (-1390.0, 378.0)], w=1.2)

    # ---- clothes line and fenced garden in the open strip east of the house ----
    _clothesline(m, (-1211.0, 351.5), (-1206.5, 352.5), 2.1)
    _garden(m, [(-1212.0, 349.5), (-1205.5, 349.5), (-1205.5, 363.0), (-1212.0, 363.0)])


def _clothesline(m, a, b, h):
    """Two leaning poles and a sagging wire between them."""
    za, zb = ground(*a), ground(*b)
    for (x, y), z in ((a, za), (b, zb)):
        m.tube("metal_dark", [(x, y, z), (x + 0.25 * (b[0] - a[0]) / math.dist(a, b), y + 0.25 * (b[1] - a[1]) / math.dist(a, b), z + h)], 0.035, sides=5)
    # wire sags 12 cm in the middle
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2 + h - 0.12)
    m.tube("metal_dark", [(a[0], a[1], za + h), mid, (b[0], b[1], zb + h)], 0.012, sides=4)


def _garden(m, ring):
    """Low wire fence: wooden posts every 2.5 m, two wires, along the given ring (open sides allowed)."""
    pts = _densify(list(ring) + [ring[0]], step=2.5)
    top = []
    for i, (x, y) in enumerate(pts):
        z = ground(x, y)
        m.tube("wood", [(x, y, z - 0.1), (x, y, z + 0.95)], 0.045, sides=5)
        top.append((x, y, z + 0.85))
    for k, h in ((0, 0.0), (1, -0.35)):
        m.tube("metal_dark", [(x, y, z + h) for x, y, z in top], 0.01, sides=4)


_SURF = {}


def _z(cell, x, y):
    if cell not in _SURF:
        _SURF[cell] = surfaces(cell)
    S = _SURF[cell]
    for k in ("pavement", "path_paved", "steps"):
        g = S.get(k)
        if g is not None and g.contains(Point(x, y)):
            return ground(x, y) + 0.13
    return ground(x, y) + 0.06


def place(cell):
    # bench on the footway where it crosses the wood path
    yield "furniture/bench_iron", -1300.5, 356.5, _z(cell, -1300.5, 356.5), 250.0, 1.0
    # bench by the waste corner at the top of Момкова баня (off the carriageway)
    yield "furniture/bench", -1390.5, 378.0, _z(cell, -1390.5, 378.0), 70.0, 1.0