"""Cell c-3_01 (Ovcha kupel south 2, east): the block between bul. Цар Борис III
and bul. Никола Петков. Dirt driveways and clothes lines in the old Despot
Slav house row, a worn shortcut through the workshop yard by the kiosk row,
a path from the crossing down to the row of kiosk pavilions, benches by
the tram and bus stops."""
import math
import shapely
from shapely.geometry import LineString
from ks import D, ground, rng
import ks.roads as RO

PAVE_Z = 0.12
UNPAVE_Z = 0.10

DIRT = ("#c3b9a3", "#b8ad97")
DIRT_DARK = ("#a89c86", "#9d927c")
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")

# worn dirt shortcuts: polyline, width (clipped to free space)
PATHS = [
    # from the crossing footways down between the house rows of Despot Slav
    ([(-2206, -1399), (-2212, -1392), (-2216, -1384)], 2.2),
    ([(-2244, -1384), (-2240, -1377), (-2236, -1372)], 2.2),
    ([(-2256, -1396), (-2255, -1390)], 2.2),
    # kiosk row: from the footway (-2353,-1354) down past the pavilions
    ([(-2354, -1352), (-2362, -1342), (-2370, -1332), (-2376, -1318), (-2380, -1306)], 2.2),
    # workshop yard west of w364584042, between the kiosk row and the sheds
    ([(-2359, -1317), (-2352, -1313), (-2345, -1308)], 2.4),
]

CLOTHESLINES = [
    ((-2239.0, -1384.0), (-2239.0, -1379.5)),   # house w313024968, side yard
    ((-2253.0, -1368.5), (-2253.0, -1364.0)),   # open strip north of Despot Slav
    ((-2214.0, -1399.0), (-2214.0, -1394.5)),   # SE corner, between w313024981 / w313024954
]


# ---------------------------------------------------------------- helpers
def _free(cell):
    bx = D.cells[cell]["bounds"]
    box = shapely.box(*bx)
    near = box.buffer(40)
    bs = shapely.union_all([b.poly().buffer(0.35) for b in D.buildings if b.cell == cell])
    lanes = shapely.union_all([RO.line(r).buffer(r["width"] / 2 + 0.3, cap_style=2)
                               for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
                               and RO.line(r).intersects(near)] or [shapely.Point(1e7, 1e7)])
    return box.difference(bs).difference(lanes)


def _ribbon(m, pts, w, free, dz, step, r, patches):
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).intersection(free)
    if g.is_empty:
        return
    m.drape("gravel", g, dz, step, DIRT[0])
    if not patches:
        return
    line = LineString(pts)
    for _ in range(max(2, int(line.length / 12))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.4)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape("gravel", poly, dz + 0.02, 2, r.choice(DIRT_DARK) if r.random() < .6 else DIRT[1])


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        pts.append((x, y, g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    free = _free(cell)
    for pts, w in PATHS:
        _ribbon(m, pts, w, free, UNPAVE_Z, step, r, fine)
    if fine:
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", -2274.0, -1346.0, 315),   # tram stop (-2272,-1348)
        ("furniture/bin_steel", -2273.0, -1345.0, 0),
        ("furniture/bench_iron", -2320.0, -1366.0, 135),   # tram stop (-2318,-1368)
        ("furniture/bench", -2249.0, -1330.0, 200),        # bus stop (-2254,-1331)
        ("furniture/bin_steel", -2253.0, -1329.0, 0),
        ("furniture/bin_steel", -2397.0, -1289.0, 0),      # bus stop (-2399,-1291)
        ("furniture/picnic_table", -2368.0, -1326.0, 25),  # kiosk row, by the path
        ("furniture/bin_steel", -2372.0, -1330.0, 0),      # kiosk row
        ("furniture/bike_rack", -2277.0, -1350.0, 90),     # tram stop
        ("furniture/bench_iron", -2352.0, -1315.0, 180),   # workshop yard, by the path
    ):
        yield n, x, y, ground(x, y) + 0.13, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()