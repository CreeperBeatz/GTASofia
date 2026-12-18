"""c-1_01 — the heart of ж.к. Бъкстон: blocks 65-79 around the old village street
Света Екатерина, бул. Александър Пушкин on the east, the church and its yard in the
south. Hand-made ground: worn courtyard paths, gravel in front of the two garage
rows, a paved path to the church, the restaurant "Витоша" terrace and a clothes
line in the block 79 yard.
"""
import math
from ks import D, ground, surfaces
from ks import roads as R
from shapely.geometry import LineString, Point, Polygon, box
from shapely import unary_union

BOX = box(-2000, -1400, -1800, -1200)

# worn paths: (material, dz above terrain, width m, polyline)
PATHS = [
    ("soil", .08, 2.2, [(-1893, -1353), (-1888, -1360), (-1881, -1367)]),     # бл. 77 yard
    ("soil", .08, 2.0, [(-1915, -1344), (-1907, -1348), (-1900, -1350)]),     # бл. 78 yard
    ("soil", .08, 2.2, [(-1978, -1272), (-1968, -1268), (-1959, -1264)]),     # бл. 79 yard
    ("soil", .08, 2.0, [(-1984, -1370), (-1972, -1360), (-1957, -1362)]),     # бл. 69 / Ветрушка
    ("gravel", .08, 3.5, [(-1954, -1328), (-1944, -1330), (-1939, -1336)]),   # garage row (Ветрушка side)
    ("gravel", .08, 3.0, [(-1914, -1241), (-1908, -1234), (-1904, -1230)]),   # garage row (Света Екатерина)
    ("soil", .08, 1.8, [(-1927, -1390), (-1917, -1392), (-1907, -1390)]),     # Ветрушка 15/17
    ("soil", .08, 1.8, [(-1934, -1316), (-1934, -1304), (-1935, -1296)]),     # Света Екатерина 12/10
    ("paving", .10, 2.5, [(-1928, -1213), (-1918, -1211), (-1908, -1212)]),   # church path
    ("paving", .10, 3.0, [(-1849, -1254), (-1846, -1251)]),                   # restaurant terrace
]
LINES = [(-1975, -1264, 0, 7, 3)]                     # clothes line, block 79 yard
HUT = (-1931, -1244)                                   # transformer box

_DZ = {"yard": .06, "grass": .06, "pavement": .13, "path_paved": .13, "bare": .0,
       "parking": .0, "path_unpaved": .02, "carriageway": .0, "industrial": .0}


def _open(cell, kinds=("yard", "grass")):
    g = None
    sf = surfaces(cell)
    for k in kinds:
        if k in sf:
            g = sf[k] if g is None else g.union(sf[k])
    return g or Point()


def _cls(cell, x, y):
    for k, g in surfaces(cell).items():
        if g.contains(Point(x, y)):
            return k
    return None


_BLDS = {}


def _free(cell, x, y, kinds=("yard", "grass", "pavement", "path_paved")):
    """A spot where nothing may stand: open ground, no lane, no building footprint."""
    if cell not in _BLDS:
        _BLDS[cell] = unary_union([Polygon(b["ring"], b.get("holes") or []) for b in D.in_cell("buildings", cell)])
    if _BLDS[cell].contains(Point(x, y)):
        return False
    return _cls(cell, x, y) in kinds and not R.in_lane(x, y)


def _free_all(cell, pts, kinds=("yard", "grass")):
    return all(_free(cell, x, y, kinds) for x, y in pts)


def _corners(x, y, w, h):
    return [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]


def _z(cell, x, y, on_gravel=False):
    c = _cls(cell, x, y)
    if on_gravel and c in ("yard", "grass"):
        return ground(x, y) + .08
    return ground(x, y) + _DZ.get(c, .06)


def build(cell, m, lod):
    y = _open(cell)
    step = 2 if lod == 0 else 4
    for mat, dz, w, pts in PATHS:
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(y).intersection(BOX)
        if not g.is_empty:
            m.drape(mat, g, dz, step=step)
    if lod > 1:
        return
    for x, y, rot, L, n in LINES:
        if _free(cell, x, y, ("yard", "grass")):
            _clothes_line(m, [(x, y, rot, L, n)])
    if _free(cell, *HUT, ("yard", "grass")):
        _hut(m, HUT)


def _clothes_line(m, lines):
    for x, y, rot, L, n in lines:
        a = math.radians(rot)
        dx, dy = math.cos(a), math.sin(a)
        z = ground(x, y) + .06
        for s in (-.5, .5):
            px, py = x + dx * L * s, y + dy * L * s
            m.prism("wood", [(px - .05, py - .05), (px + .05, py - .05), (px + .05, py + .05), (px - .05, py + .05)], z, z + 2.2)
        zt = z + 2.15
        q = [(x - dx * L / 2, y - dy * L / 2), (x + dx * L / 2, y + dy * L / 2)]
        m.quad("metal_dark", (q[0][0], q[0][1], zt), (q[1][0], q[1][1], zt), (q[1][0], q[1][1], zt - .025), (q[0][0], q[0][1], zt - .025))
        cols = ["#c8c2b4", "#a8b0b8", "#b5a08e", "#8e9a92"]
        for k in range(n):
            t = (k + .5) / n - .5
            px, py = x + dx * L * t, y + dy * L * t
            w = .8 if k % 2 else 1.1
            m.quad("fabric", (px - dy * w / 2, py + dx * w / 2, zt - .05), (px + dy * w / 2, py - dx * w / 2, zt - .05),
                   (px + dy * w / 2, py - dx * w / 2, zt - .05 - 1.0), (px - dy * w / 2, py + dx * w / 2, zt - .05 - 1.0),
                   color=cols[k % len(cols)])


def _hut(m, xy):
    x, y = xy
    z = ground(x, y) + .06
    ring = [(x - 1.1, y - .8), (x + 1.1, y - .8), (x + 1.1, y + .8), (x - 1.1, y + .8)]
    m.prism("concrete", ring, z, z + 2.3)
    m.prism("roof_metal", [(x - 1.2, y - .9), (x + 1.2, y - .9), (x + 1.2, y + .9), (x - 1.2, y + .9)], z + 2.25, z + 2.45)
    m.quad("metal_dark", (x - .45, y - .82, z), (x + .45, y - .82, z), (x + .45, y - .82, z + 1.9), (x - .45, y - .82, z + 1.9))


def place(cell):
    out = []

    def ok(x, y, kinds=("yard", "grass", "pavement", "path_paved")):
        return _free(cell, x, y, kinds)

    def bench(x, y, rot):
        if ok(x, y):
            out.append(("furniture/bench", x, y, _z(cell, x, y), rot, 1.0))

    bench(-1910, -1213, 90)            # church yard, facing the path
    bench(-1849, -1210, 180)           # by the fenced service passage gate
    bench(-1959, -1264, 20)            # block 79 yard
    if ok(-1908, -1212):
        out.append(("furniture/bin_steel", -1908, -1212, _z(cell, -1908, -1212), 0, 1.0))
    if ok(-1847, -1211):
        out.append(("furniture/bin_steel", -1847, -1211, _z(cell, -1847, -1211), 0, 1.0))
    if ok(-1845.5, -1210.5):
        out.append(("furniture/bike_rack", -1845.5, -1210.5, _z(cell, -1845.5, -1210.5), 0, 1.0))
    # restaurant "Витоша" terrace: two tables and two benches on the paving
    for x, y, rot in [(-1848.5, -1252.5, 30), (-1846.5, -1250.5, -60)]:
        if ok(x, y):
            out.append(("furniture/picnic_table", x, y, _z(cell, x, y), rot, 1.0))
    for x, y, rot in [(-1845, -1255, 90), (-1852, -1246, -90)]:
        if ok(x, y):
            out.append(("furniture/bench", x, y, _z(cell, x, y), rot, 1.0))
    if ok(-1852, -1247):
        out.append(("furniture/bin_stone", -1852, -1247, _z(cell, -1852, -1247), 0, 1.0))
    for x, y, rot in [(-1952, -1327, 170), (-1944, -1329, 170), (-1912, -1240, 80), (-1906, -1232, 80)]:
        if _free(cell, x, y, ("yard", "grass", "bare")):
            out.append(("vehicles/compact", x, y, _z(cell, x, y, on_gravel=True), rot, 1.0))
    for x, y in [(-1925, -1272), (-1935, -1259), (-1893, -1353), (-1971, -1292)]:
        if _free(cell, x, y, ("yard", "grass")):
            out.append(("trees/shrub", x, y, _z(cell, x, y), 0, 1.0))
    return out