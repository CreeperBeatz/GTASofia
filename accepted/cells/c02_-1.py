"""c02_-1 Buxton South (Бъкстон юг): low stepped apartment rows along the service lanes,
garage colonies, small houses with gardens along Ген. Суворов, shops on бул. Братя Бъкстон.
Courtyard life: worn gravel paths between the blocks and their garages, clothes lines in the
gardens, a sandbox, benches under the trees by the bus stops, bins at the block entrances."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- worn paths people actually take: polyline, width -------------------------------------------------
PATHS = [
    # service lane between the big 3-floor row (w166214843) and the garage colony to its north
    ([(-1334, -1757), (-1320, -1762), (-1306, -1764), (-1294, -1767), (-1286, -1769)], 2.0),
    # stubs down to the garage doors
    ([(-1320, -1762), (-1319, -1752)], 1.6),
    ([(-1306, -1764), (-1305, -1753)], 1.6),
    ([(-1294, -1767), (-1296, -1755)], 1.6),
    # round the west end of the row towards Равен
    ([(-1336, -1758), (-1345, -1762), (-1352, -1766)], 1.8),
    # courtyard between w166216236 and w166216943 (sandbox + tables)
    ([(-1292, -1737), (-1284, -1742), (-1274, -1748), (-1268, -1752)], 1.8),
    # from the service lane south of w166216747 to the garage row and shops
    ([(-1286, -1677), (-1268, -1681), (-1254, -1676), (-1244, -1672)], 1.8),
    ([(-1268, -1681), (-1262, -1672)], 1.5),
    # house doors along Ген. Суворов towards the street to the west
    ([(-1346, -1614), (-1356, -1613)], 1.5),
    ([(-1348, -1634), (-1358, -1633)], 1.5),
    ([(-1346, -1657), (-1355, -1656)], 1.5),
    ([(-1354, -1681), (-1364, -1680)], 1.5),
    ([(-1360, -1737), (-1370, -1737)], 1.5),
    # restaurant and the 4-floor corner block on Иван Сусанин
    ([(-1231, -1613), (-1240, -1612), (-1248, -1611)], 1.8),
    # along the west foot of the big row to the second row's lane
    ([(-1330, -1760), (-1332, -1748), (-1330, -1740)], 1.6),
]

# ---- clothes lines in the gardens (pole pair, line sag) ------------------------------------------------
LINES = [
    ((-1359, -1747), (-1353, -1747)),           # inside the fenced side yard
    ((-1368, -1730), (-1358, -1730)),
    ((-1348, -1700), (-1338, -1700)),
    ((-1366, -1668), (-1356, -1668)),
]

# ---- low wire gardens: rectangle around a house side yard ---------------------------------------------
GARDENS = [
    ((-1360.5, -1750.5), (-1351.0, -1744.0)),   # side yard south of w313430943
]

def _free():
    s = surfaces("c02_-1")
    g = s.get("yard")
    for k in ("grass", "path_unpaved"):
        if s.get(k) is not None:
            g = g.union(s[k]) if g is not None else s[k]
    return g


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "cell")
    free = _free()
    if free is None or free.is_empty:
        return
    # ---- worn paths: only where the ground is bare yard/grass, never on tarmac or pavement
    for pts, w in PATHS:
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(free)
        if g.is_empty or g.area < 1.0:
            continue
        m.drape("gravel", g, 0.09, 3.0)
    # ---- clothes lines
    for (x0, y0), (x1, y1) in LINES:
        z0, z1 = ground(x0, y0), ground(x1, y1)
        for (x, y, z) in ((x0, y0, z0), (x1, y1, z1)):
            m.box("wood", (x, y, z + .9), (.09, .09, 1.8), 0, "#8a7a62")
        m.tube("rail", [[x0, y0, z0 + 1.72], [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 + 1.66], [x1, y1, z1 + 1.72]], .012, 4, "#8f9294")
        L = math.dist((x0, y0), (x1, y1))
        n = max(2, int(L / 1.6))
        for k in range(n):                                   # a few cloths, sun-faded
            if r.random() < .45:
                continue
            t0, t1 = k / n + .04, (k + 1) / n - .04
            px = lambda t: x0 + (x1 - x0) * t
            py = lambda t: y0 + (y1 - y0) * t
            pz = lambda t: (z0 + (z1 - z0) * t) + 1.66 - .06 * math.sin(math.pi * t)
            h = .8 + r.random() * .5
            col = r.choice(["#c8c2b4", "#b4c6d0", "#d9c9a8", "#a8b0a0", "#c9a8a0", "#e0d9c6"])
            for s2 in (-1, 1):
                m.quad("fabric", [px(t0), py(t0), pz(t0)], [px(t1), py(t1), pz(t1)],
                       [px(t1), py(t1) + .03 * s2, pz(t1) - h], [px(t0), py(t0) + .03 * s2, pz(t0) - h], col)
    # ---- low wire gardens: 4 posts + two wires, gate gap on one side
    for (ax, ay), (bx, by) in GARDENS:
        corners = [(ax, ay), (bx, ay), (bx, by), (ax, by)]
        for i in range(4):
            (x0, y0), (x1, y1) = corners[i], corners[(i + 1) % 4]
            L = math.dist((x0, y0), (x1, y1))
            n = max(1, int(L / 2.2))
            for k in range(n + 1):
                x, y = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
                m.box("wood", (x, y, ground(x, y) + .55), (.07, .07, 1.1), 0, "#7a6a52")
            for h in (.55, .95):
                m.tube("rail", [[x0, y0, ground(x0, y0) + h], [x1, y1, ground(x1, y1) + h]], .008, 4, "#93989c")
    # ---- sandbox in the courtyard between the two middle rows: four open sides, sand inside
    sx, sy = -1285.0, -1748.0
    sz = ground(sx, sy)
    for dx, dy, w, d in ((0, -1.26, 2.6, .08), (0, 1.26, 2.6, .08), (-1.26, 0, .08, 2.6), (1.26, 0, .08, 2.6)):
        m.box("wood", (sx + dx, sy + dy, sz + .13), (w, d, .26), 0, "#9a8264")
    sq = sbox(sx - 1.2, sy - 1.2, sx + 1.2, sy + 1.2)
    m.polygon("sand", [tuple(c) for c in sq.exterior.coords], sz + .1)


def place(cell):
    g = lambda x, y: ground(x, y)
    s = surfaces(cell)
    pave = s.get("pavement")
    def on_pave(x, y):
        return pave is not None and pave.contains(Point(x, y))
    # benches under the trees by the two bus stops on бул. Бъкстон
    for (bx, by, rot) in ((-1213.5, -1744.5, 90), (-1213.8, -1748.5, 90), (-1227.5, -1756.0, 90), (-1227.8, -1760.0, 90)):
        x, y = R.push_out(bx, by, .6) or (bx, by)
        yield "furniture/bench_iron", x, y, g(x, y) + (.13 if on_pave(x, y) else 0), rot, 1.0
    # benches in the courtyards, facing the lane
    for (x, y, rot) in ((-1302, -1761, 200), (-1288, -1741, 300), (-1258, -1675, 120)):
        if R.in_lane(x, y):
            q = R.push_out(x, y, .5)
            if q is None:
                continue
            x, y = q
        yield "furniture/bench", x, y, g(x, y), rot, 1.0
    # picnic table by the sandbox
    yield "furniture/picnic_table", -1288.0, -1752.0, g(-1288.0, -1752.0), 20, 1.0
    # waste containers where the blocks meet their lanes (group of two, along the lane)
    for (x, y, rot) in ((-1312, -1758, 160), (-1298, -1676, 155), (-1240, -1668, 150)):
        if R.in_lane(x, y, .2):
            q = R.push_out(x, y, .8)
            if q is None:
                continue
            x, y = q
        yield "furniture/container", x, y, g(x, y), rot, 1.0
        yield "furniture/container", x + 1.7 * math.cos(math.radians(rot + 90)), y + 1.7 * math.sin(math.radians(rot + 90)), g(x, y), rot, 1.0
    # bins by the shop fronts on the boulevard
    for (x, y, rot) in ((-1220.5, -1663.0, 90), (-1224.5, -1607.0, 90)):
        q = R.push_out(x, y, .6)
        if q is None:
            continue
        x, y = q
        yield "furniture/bin_steel", x, y, g(x, y) + (.13 if on_pave(x, y) else 0), rot, 1.0
    # bike racks by the shops
    for (x, y, rot) in ((-1195.0, -1660.0, 90), (-1221.0, -1606.0, 90)):
        q = R.push_out(x, y, .6)
        if q is None:
            continue
        x, y = q
        yield "furniture/bike_rack", x, y, g(x, y) + (.13 if on_pave(x, y) else 0), rot, 1.0