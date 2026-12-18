"""Cell c-4_01 (Ovcha kupel south 2, west): the old workshop-and-garage belt
behind bul. Nikola Petkov. Worn dirt shortcuts between the rows of sheds,
concrete aprons with oil stains in front of the garage row, a dirt loop and a
bench or two in the yard of the ЧОУ "Томас Едисън" school, clothes lines in
the two house yards on the Tsar Boris III side. Nothing tall near a lane."""
import math
import shapely
from shapely.geometry import LineString
from ks import D, ground, rng
import ks.roads as RO

PAVE_Z = 0.12        # worn path above terrain (grass is 0.06, pavement 0.13)
APRON_Z = 0.13
UNPAVE_Z = 0.10

DIRT = ("#c3b9a3", "#b8ad97")
DIRT_DARK = ("#a89c86", "#9d927c")
CONC = "#9b968c"
OIL = ("#7c7870", "#84807a", "#6f6b64", "#8a867e")
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")

# worn dirt shortcuts: polyline through the yards (clipped to free space)
PATHS = [
    # from the Tsar Boris III pavements down between the workshop rows
    ([(-2456, -1380), (-2462, -1368), (-2466, -1352), (-2460, -1336), (-2452, -1322), (-2448, -1308)], 2.2),
    # west yard between the big sheds
    ([(-2534, -1318), (-2520, -1306), (-2506, -1298), (-2492, -1292)], 2.0),
    # south yard by w224203060 / w224203288
    ([(-2534, -1256), (-2544, -1244), (-2552, -1232), (-2556, -1222)], 2.0),
    # school: footway at (-2526,-1201) up to the school gate
    ([(-2526, -1202), (-2522, -1214), (-2520, -1228), (-2518, -1240)], 2.4),
    # school loop around the building (south and west sides)
    ([(-2518, -1240), (-2526, -1244), (-2533, -1248), (-2536, -1244), (-2532, -1236), (-2522, -1232), (-2516, -1236)], 1.8),
]

APRONS = [   # concrete aprons in front of doors, on their open side
    ((-2503.5, -1381.5), (-2477.5, -1374.5)),   # garage row w224204432, south side
    ((-2489.5, -1284.0), (-2470.0, -1276.0)),   # warehouse w224204258, south-west corner
    ((-2531.0, -1256.0), (-2512.0, -1248.0)),   # school yard hardstanding by the gate
]

CLOTHESLINES = [
    ((-2472.5, -1208.0), (-2469.5, -1212.0)),   # house w301894134, side yard SW of it
    ((-2455.5, -1388.0), (-2451.0, -1387.5)),   # house w364582266, yard on its north side
]


# ---------------------------------------------------------------- helpers
def _free(cell):
    """shapely geometry of the cell minus buildings and lanes: where a path may lie."""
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
    m.drape("gravel", g, dz, step, DIRT[0] if patches else DIRT[0])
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
        for (x0, y0), (x1, y1) in APRONS:
            g = shapely.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)).intersection(free)
            if g.is_empty:
                continue
            m.drape("concrete", g, APRON_Z, 8, CONC)
            for _ in range(6):                        # oil stains and patched pours
                cx = r.uniform(min(x0, x1) + 0.4, max(x0, x1) - 0.4)
                cy = r.uniform(min(y0, y1) + 0.4, max(y0, y1) - 0.4)
                s = r.uniform(0.5, 1.6)
                poly = shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7).intersection(g)
                if poly.is_empty or poly.area < 0.2:
                    continue
                m.drape("concrete", poly, APRON_Z + 0.02, 2, r.choice(OIL))
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", -2526.0, -1256.0, 300),   # school yard, by the loop
        ("furniture/bench", -2515.0, -1238.0, 20),         # school yard, south side
        ("furniture/bin_steel", -2530.0, -1258.0, 0),      # school gate
        ("furniture/bike_rack", -2516.0, -1256.0, 90),     # school yard
        ("furniture/bench_iron", -2413.9, -1321.5, 215),   # bus stop (-2413,-1317)
        ("furniture/bin_steel", -2414.9, -1320.4, 0),      # bus stop
        ("furniture/bin_steel", -2503.0, -1377.0, 0),      # garage row apron, west end
        ("furniture/bollard_stone", -2478.0, -1206.0, 0),  # house w301894134 lane head
    ):
        yield n, x, y, ground(x, y) + 0.13, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()