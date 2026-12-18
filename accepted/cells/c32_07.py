"""c32_07: tennis club "Академик" court fields, Зала София and the Джуджето beer garden.

build(): gravel terrace for the biergarten with a low plank fence on its two open sides,
worn dirt shortcuts between the court groups.
place(): picnic tables and bins on the terrace.
"""
import math
import shapely
from shapely.geometry import LineString, Polygon, Point

from ks import D, ground, rng

# beer garden: outside of edge1 of w111765957 (4751,-111)->(4758.6,-103.3), 4 m out
_BC = (4754.8, -107.15)                      # edge1 midpoint
_U = (0.7071, 0.7071)                        # along the edge
_V = (0.7071, -0.7071)                       # outward normal
_TC = (_BC[0] + 4.2 * _V[0], _BC[1] + 4.2 * _V[1])   # terrace centre
_TU, _TV = 4.5, 3.0                          # terrace half sizes along u / v

PATHS = [
    ([(4770.0, -16.0), (4762.0, -24.0), (4752.0, -32.0), (4744.0, -40.0)], 1.2),
    ([(4691.0, -24.0), (4699.0, -32.0), (4707.0, -40.0), (4714.0, -48.0)], 1.2),
    ([(4760.0, -112.0), (4766.0, -118.0), (4770.0, -124.0)], 1.2),
]


def _tp(u, v, z=0.0):
    """terrace-local (u along edge, v outward) -> world xy"""
    return (_TC[0] + u * _U[0] + v * _V[0], _TC[1] + u * _U[1] + v * _V[1])


def _path_poly(pts, w):
    return LineString(pts).buffer(w / 2.0, cap_style=2, join_style=2)


def build(cell, m, lod):
    step = 2.0 if lod == 0 else 6.0
    for pts, w in PATHS:
        m.drape("soil", _path_poly(pts, w), 0.09, step)
    # terrace: gravel pad, then plank fence on the outer side and both ends (house side open)
    pad = Polygon([_tp(-_TU, -_TV), _tp(_TU, -_TV), _tp(_TU, _TV), _tp(-_TU, _TV)])
    m.drape("gravel", pad, 0.08, step)
    if lod == 0:
        ang = math.degrees(math.atan2(_U[1], _U[0]))
        runs = [((-_TU, _TV), (_TU, _TV)), ((-_TU, -_TV), (-_TU, _TV)), ((_TU, -_TV), (_TU, _TV))]
        for (u0, v0), (u1, v1) in runs:
            L = math.hypot(u1 - u0, v1 - v0)
            a = math.degrees(math.atan2(v1 - v0, u1 - u0))
            n = max(2, int(L / 2.5) + 1)
            for k in range(n):                                   # posts
                t = k / (n - 1)
                x, y = _tp(u0 + (u1 - u0) * t, v0 + (v1 - v0) * t)
                m.box("wood", (x, y, ground(x, y) + 0.45), (0.09, 0.09, 1.0), a, "#6f5f4c")
            for hgt in (0.42, 0.78):                             # two plank rails
                mx, my = _tp((u0 + u1) / 2, (v0 + v1) / 2)
                m.box("wood", (mx, my, ground(mx, my) + hgt), (L, 0.06, 0.14), a, "#7a6a52")


def place(cell):
    r = rng("c32_07", "detail")
    out = []
    for u, v, rot in ((-3.0, -1.2, 20.0), (0.2, -1.4, -15.0), (3.0, -1.0, 35.0), (-1.5, 1.3, 80.0), (2.2, 1.4, 65.0)):
        x, y = _tp(u, v)
        out.append(("furniture/picnic_table", x, y, ground(x, y) + 0.08, rot + r.uniform(-6, 6), 1.0))
    x, y = _tp(4.0, 2.4)
    out.append(("furniture/bin_steel", x, y, ground(x, y) + 0.02, r.uniform(0, 360), 1.0))
    x, y = _tp(-4.0, 2.4)
    out.append(("furniture/bin_steel", x, y, ground(x, y) + 0.02, r.uniform(0, 360), 1.0))
    for item in out:
        yield item