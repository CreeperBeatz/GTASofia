"""c-2_01 — the south-west corner of ж.к. Бъкстон under бул. Цар Борис III.
Hand-made ground: worn dirt shortcuts across the courtyards between the blocks,
gravel yards in front of the garage co-op, two clothes lines, garden beds at the
old village houses, a construction fence and one transformer hut.
Props added here because the map data has no bench/bin points at all in this cell.
"""
import math
from ks import D, ground, surfaces
from ks import roads as R
from shapely.geometry import LineString, Point, Polygon, box
from shapely import unary_union

BOX = box(-2200, -1400, -2000, -1200)

# worn paths: (material, dz above terrain, width m, polyline)
PATHS = [
    ("soil", .08, 2.2, [(-2081, -1368), (-2086, -1380), (-2093, -1392)]),      # бл. 87 yard
    ("soil", .08, 2.0, [(-2133, -1384), (-2125, -1372), (-2119, -1362)]),      # Плевен 6 yard
    ("soil", .08, 2.0, [(-2121, -1352), (-2108, -1342), (-2098, -1334)]),      # Плевен 4/2 yard
    ("soil", .08, 2.2, [(-2062, -1350), (-2049, -1344), (-2044, -1334)]),      # Ветрушка 6 yard
    ("soil", .08, 2.0, [(-2013, -1334), (-2008, -1344), (-2005, -1352)]),      # бл. 70 yard
    ("gravel", .08, 3.5, [(-2177, -1354), (-2160, -1346), (-2148, -1341), (-2142, -1335)]),  # garage co-op
    ("soil", .08, 1.8, [(-2054, -1296), (-2040, -1300), (-2028, -1303), (-2016, -1301)]),    # Ветрушка 3/5А
    ("soil", .08, 2.0, [(-2109, -1293), (-2101, -1287), (-2095, -1282)]),      # Цар Борис III 241
    ("soil", .08, 2.0, [(-2022, -1227), (-2012, -1222), (-2006, -1228)]),      # 233/235 corner
    ("soil", .08, 1.6, [(-2146, -1344), (-2136, -1338), (-2126, -1330)]),      # shed -> Плевен
]
# garden beds at the village houses: (cx, cy, w, h)
BEDS = [(-2176, -1391, 5, 3), (-2008, -1395, 4, 3), (-2161, -1384, 4, 3)]
# clothes lines: (x, y, rotation deg, length, n cloths)
LINES = [(-2100, -1385, 0, 7, 3), (-2100, -1355, 60, 6, 2)]
HUT = (-2170, -1350)                       # transformer / substation box
FENCE = [(-2198, -1230.5), (-2190, -1230.5), (-2184, -1231)]   # construction site, south edge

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
    for cx, cy, w, h in BEDS:
        g = box(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2).intersection(y)
        if not g.is_empty:
            m.drape("soil", g, .10, step=2)
    for x, y, rot, L, n in LINES:
        if _free(cell, x, y, ("yard", "grass")):
            _clothes_lines(m, [(x, y, rot, L, n)])
    if _free(cell, *HUT, ("yard", "grass")):
        _hut(m, HUT)
    _construction_fence(m, FENCE)


def _clothes_lines(m, lines):
    for x, y, rot, L, n in lines:
        a = math.radians(rot)
        dx, dy = math.cos(a), math.sin(a)
        z = ground(x, y) + .06
        for s in (-.5, .5):                                   # two wooden posts
            px, py = x + dx * L * s, y + dy * L * s
            m.prism("wood", [(px - .05, py - .05), (px + .05, py - .05), (px + .05, py + .05), (px - .05, py + .05)], z, z + 2.2)
        zt = z + 2.15
        m.quad("metal_dark", (x - dx * L / 2, y - dy * L / 2, zt), (x + dx * L / 2, y + dy * L / 2, zt),
               (x + dx * L / 2, y + dy * L / 2, zt - .025), (x - dx * L / 2, y - dy * L / 2, zt - .025))
        cols = ["#c8c2b4", "#a8b0b8", "#b5a08e", "#8e9a92"]
        for k in range(n):                                    # a few sheets of laundry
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


def _construction_fence(m, pts):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(1, round(L / 2.0))
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            za = ground(x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0)
            zb = ground(x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)
            a = (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, za)
            b = (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1, zb)
            c = (b[0], b[1], zb + 1.9)
            d = (a[0], a[1], za + 1.9)
            col = "#8d8578" if k % 3 else "#7c6a54"
            m.quad("metal", a, b, c, d, color=col)
            m.quad("metal", a, d, c, b, color=col)                       # back side
            m.prism("metal_dark", [(x0 + (x1 - x0) * t0 - .04, y0 + (y1 - y0) * t0 - .04), (x0 + (x1 - x0) * t0 + .04, y0 + (y1 - y0) * t0 - .04),
                                   (x0 + (x1 - x0) * t0 + .04, y0 + (y1 - y0) * t0 + .04), (x0 + (x1 - x0) * t0 - .04, y0 + (y1 - y0) * t0 + .04)], za, za + 2.0)


def place(cell):
    out = []

    def bench(x, y, rot):
        if _free(cell, x, y):
            out.append(("furniture/bench", x, y, _z(cell, x, y), rot, 1.0))
            bx, by = x + 1.6, y + .4
            if _free(cell, bx, by):
                out.append(("furniture/bin_steel", bx, by, _z(cell, bx, by), rot, 1.0))

    bench(-2125, -1350, 160)          # Плевен 6 yard, facing the path
    bench(-2177, -1356, 90)           # garage co-op
    bench(-2062, -1350, 20)           # Ветрушка 6 yard
    bench(-2109, -1293, 120)          # Цар Борис III 241 yard
    bench(-2020, -1227, 60)           # 233 corner
    bench(-2083, -1372, -60)          # бл. 87 yard
    for x, y in [(-2160, -1347), (-2152, -1341), (-2188, -1353), (-2193, -1363)]:   # cars in the garage yard
        if _free(cell, x, y, ("yard", "grass", "bare")):
            out.append(("vehicles/ducato" if x == -2193 else "vehicles/hatch", x, y, _z(cell, x, y, on_gravel=True), 100 + (x + y) % 40, 1.0))
    for x, y in [(-2151, -1364), (-2035, -1325), (-2011, -1306)]:
        if _free(cell, x, y, ("yard", "grass")):
            out.append(("trees/shrub", x, y, _z(cell, x, y), 0, 1.0))
    for cx, cy, w, h in BEDS:
        if _free(cell, cx, cy, ("yard", "grass")):
            out.append(("trees/shrub", cx, cy, _z(cell, cx, cy), 0, .8))
    if _free(cell, -2092, -1331, ("yard", "grass")):
        out.append(("furniture/cabinet", -2092, -1331, _z(cell, -2092, -1331), 90, 1.0))
    return out