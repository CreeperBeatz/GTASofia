"""c16_-8, garage colony at the wood's edge: the base ground picture already mottles
the yards; the cell adds clothes lines, one fenced kitchen garden, bench and bins."""
import math
from shapely.geometry import Polygon
from ks import ground


def _clothes(m, p, q, h=2.0):
    (x0, y0), (x1, y1) = p, q
    L = math.hypot(x1 - x0, y1 - y0); ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    for (px, py) in (p, q):
        m.box("wood", (px, py, ground(px, py) + h / 2.0 - .05), (.09, .09, h))
    for dz in (h - .08, h - .55):
        m.box("metal_dark", (mx, my, ground(mx, my) + dz), (L, .015, .015), rot=ang)


def _garden(m, x0, y0, x1, y1):
    """Kitchen garden: soil plot, wooden posts and three wires of a low fence."""
    m.drape("soil", Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), .12, 1.0)
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        p, q = corners[i], corners[(i + 1) % 4]
        L = math.hypot(q[0] - p[0], q[1] - p[1]); ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        n = max(2, round(L / 2.0))
        for k in range(n + 1):
            px, py = p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n
            m.box("wood", (px, py, ground(px, py) + .55), (.07, .07, 1.1))
        for h in (.35, .7, 1.0):
            m.box("metal_dark", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, ground(p[0], p[1]) + h), (L, .012, .012), rot=ang)


def build(cell, m, lod):
    if lod > 0:
        return
    # the ground picture (yard and bare patches of ground/terrain.py) already covers
    # the colony; the cell only adds what the base never draws: fenced garden, lines, furniture
    # ---- clothes lines in the yards
    _clothes(m, (1493, -3063), (1497, -3068), 2.0)
    _clothes(m, (1543, -3041), (1548, -3045), 2.0)
    # ---- kitchen garden behind the house on the village street
    _garden(m, 1526, -3050, 1532, -3044)


def place(cell):
    g = ground
    yield "furniture/bench", 1508, -3062, g(1508, -3062), 90, 1.0
    yield "furniture/bin_steel", 1510.5, -3061, g(1510.5, -3061), 90, 1.0
    yield "furniture/bench", 1560, -3036, g(1560, -3036), 200, 1.0
    yield "furniture/picnic_table", 1550, -3033, g(1550, -3033), 30, 1.0