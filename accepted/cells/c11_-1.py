"""c11_-1: the kindergarten yard, the Гунди pitch and its strip, the big grass field between
Kosteets and Todor Kableshkov, and the shop frontage of the long slab to the north."""
import math
from shapely.geometry import Point, LineString, box as _box
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes (m)
PATH_W, PATH_DZ = 1.7, 0.05
FENCE_H = 1.10
POLE_H = 2.3

_BL = None


def _clear(cell, x, y, margin=.5):
    global _BL
    if R.in_lane(x, y, margin):
        return False
    if _BL is None:
        near = _box(*D.cells[cell]["bounds"]).buffer(30)
        _BL = [(b["id"], b.poly()) for b in D.buildings if b.poly().intersects(near)]
    p = Point(x, y)
    return all(not poly.buffer(-.3).contains(p) for _, poly in _BL)


def _z(cell, x, y):
    sf = surfaces(cell)
    for k, d in (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
                 ("playground", .06), ("pitch", .06), ("flowerbed", .06), ("grass", .06), ("wood", .06),
                 ("path_unpaved", .02), ("bare", .02), ("yard", .02), ("parking", .0)):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return ground(x, y) + d
    return ground(x, y)


def _path(m, pts, w=PATH_W, mat="gravel"):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    m.drape(mat, g, PATH_DZ, 2.0, "#a89a82")


def _fence_run(cell, m, pts, h=FENCE_H, mat="metal_dark", col="#77807f", bars=True):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if L < .4:
            continue
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        if not _clear(cell, mx, my, .5):
            continue
        a = math.degrees(math.atan2(y1 - y0, x1 - x0))
        z0 = ground(mx, my)
        for v in (.10, h - .05):
            m.box(mat, (mx, my, z0 + v), (L, .05, .05), a, col)
        n = max(1, int(L / 2.5))
        for i in range(n + 1):
            t = i / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            m.box(mat, (x, y, ground(x, y) + h / 2), (.07, .07, h), a, col)
        if bars:
            nb = max(2, int(L / .28))
            for i in range(1, nb):
                t = i / nb
                x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                m.box(mat, (x, y, ground(x, y) + h / 2 - .05), (.02, .02, h - .3), a, col)


def _sandbox(m, x, y, a=0, s=3.0):
    """Wooden sandbox frame with a sand fill."""
    zg = ground(x, y)
    m.box("wood", (x, y, zg + .16), (s, s, .32), a, "#96795a")
    m.box("sand", (x, y, zg + .14), (s - .3, s - .3, .22), a, "#cbb98f")


def build(cell, m, lod):
    if lod > 0:
        return

    # ---- 1. the kindergarten yard (w166215341): fence with a gate gap, sandbox, swings
    #        yard sits NE of the building, between it and the road at x≈510
    _fence_run(cell, m, [(497.5, -1624.5), (507.5, -1620.5), (509.5, -1610.5), (509.5, -1601.5)], 1.0)
    _fence_run(cell, m, [(488.5, -1606.0), (497.0, -1602.5), (509.5, -1601.5)], 1.0)
    _path(m, [(492, -1615), (498, -1612), (504, -1608)], 1.3, "soil")
    if _clear(cell, 500, -1616, 1.2):
        _sandbox(m, 500, -1616, 15)
    if _clear(cell, 505, -1605.5, 1.2):
        _sandbox(m, 505, -1605.5, -20, 2.2)

    # ---- 2. the Гунди pitch: worn strip around the west and south ends, benches outside
    _path(m, [(431.5, -1631), (431.5, -1616), (432, -1601)], 1.6, "soil")
    _path(m, [(432, -1630.5), (450, -1631.5), (468, -1630.5)], 1.6, "soil")
    _path(m, [(468, -1630.5), (477, -1626), (478, -1612)], 1.4, "soil")

    # ---- 3. the big grass field: worn paths from the crossings to the shop frontage
    _path(m, [(410, -1687), (430, -1690), (452, -1693), (470, -1692)], 1.6, "soil")
    _path(m, [(470, -1692), (492, -1696), (512, -1694), (528, -1690)], 1.5, "soil")
    _path(m, [(452, -1693), (456, -1710), (452, -1728)], 1.3, "soil")
    _path(m, [(512, -1694), (516, -1712), (514, -1730)], 1.3, "soil")

    # ---- 4. the shop frontage of the long slab faces the road to the south-west,
    #        which the road module already kerbs and pavements; nothing to add here

    # ---- 5. the fuel station forecourt corner: a bin and a bin by the crossings
    _fence_run(cell, m, [(540, -1745), (556, -1742)], 1.0)

    m.cover("w166215341")


def place(cell):
    out = [
        # kindergarten yard: picnic tables, a small slide, a bin by the gate
        ("furniture/picnic_table", 496, -1620, 30, 0.85),
        ("furniture/picnic_table", 503, -1613, 120, 0.85),
        ("furniture/slide", 506.5, -1618, 200, 0.8),
        ("furniture/bin_steel", 495.5, -1611, 0, 1.0),
        # pitch: benches and a bin by the south strip
        ("furniture/bench", 440, -1633.5, 90, 1.0),
        ("furniture/bench", 460, -1633.5, 90, 1.0),
        ("furniture/bin_steel", 470, -1632.5, 0, 1.0),
        # grass field: benches on the worn paths
        ("furniture/bench", 431.5, -1689, 260, 1.0),
        ("furniture/bench", 492.5, -1694.5, 275, 1.0),
        ("furniture/bin_steel", 456.5, -1709, 0, 1.0),
        # shop frontage: bins at the ends of the walk
        ("furniture/bin_steel", 488.5, -1778, 0, 1.0),
        ("furniture/bin_steel", 524.5, -1777, 0, 1.0),
    ]
    for n, x, y, rot, k in out:
        if not _clear(cell, x, y, .4):
            continue
        yield n, x, y, _z(cell, x, y), rot, k