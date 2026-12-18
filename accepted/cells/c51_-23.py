"""c51_-23: a row of village houses on the north side of the ring road, accessed by a
service road from the west. Yards are paved (old industrial asphalt); what the generic
modules leave empty: plot fences with gates, worn paths and driveways to the doors,
clothes lines, small gardens, a bench and a bin by the cluster, parked cars.
Standalone file (no imports from other cells)."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import Wall, ground, rng, D

# ---- palette: weathered fence steel, concrete posts, stone
SHEET = ["#8a8f8c", "#77857b", "#8b8274", "#7c8286", "#96897a", "#6e7a72", "#84705a"]
POST = "#a5a199"
STONE = ["#a29b91", "#aaa398", "#989187", "#aea79b"]
RAIL = "#6d7073"

FENCE_RUNS = [
    # (points, style, height)  -- sub-runs split at gate gaps
    ([(8448.9, -6043.4), (8448.9, -6031.7)], "sheet", 1.7),          # H1 east
    ([(8448.9, -6031.7), (8444.2, -6031.7)], "sheet", 1.7),          # H1 north
    ([(8448.9, -6043.4), (8447.4, -6044.0)], "sheet", 1.7),          # H1 south return
    ([(8436.4, -6031.9), (8436.4, -6024.2)], "wire", 1.5),           # H3 west
    ([(8436.4, -6024.2), (8444.2, -6024.0)], "wire", 1.5),           # H3 north
    ([(8444.2, -6024.0), (8444.2, -6031.7)], "wire", 1.5),           # H3 east
    ([(8419.2, -6040.6), (8419.2, -6029.9)], "brick", 1.6),          # H2 west
    ([(8434.3, -6039.3), (8434.3, -6030.0)], "sheet", 1.7),          # H2 east
    ([(8414.6, -6020.9), (8414.6, -6008.2)], "wire", 1.5),           # H4 west
    ([(8414.6, -6008.2), (8432.6, -6007.9)], "sheet", 1.7),          # H4 north
    ([(8432.6, -6007.9), (8432.9, -6020.9)], "sheet", 1.7),          # H4 east
    ([(8403.8, -6015.4), (8403.8, -6003.9)], "wire", 1.5),           # H5 west
    ([(8403.8, -6003.9), (8413.0, -6003.7)], "wire", 1.5),           # H5 north
    ([(8472.8, -6040.5), (8472.8, -6034.5), (8483.8, -6034.3), (8483.8, -6040.5)], "sheet", 1.6),  # shed yard
]

PATHS = [
    # worn slabs from the doors / cluster to the ring road to the south
    ([(8442.0, -6043.8), (8442.3, -6047.0)], 1.8),
    ([(8427.5, -6041.4), (8427.8, -6045.5)], 1.8),
    ([(8440.5, -6033.6), (8440.6, -6032.2)], 1.6),
    ([(8409.0, -6016.0), (8416.0, -6021.5), (8422.0, -6023.0), (8424.3, -6020.9)], 1.8),
]

GARDENS = [
    # small fenced soil beds in the open paved yard
    [(8417.0, -6033.0), (8418.5, -6033.0), (8418.5, -6031.0), (8417.0, -6031.0)],
    [(8435.0, -6027.5), (8436.2, -6027.5), (8436.2, -6025.5), (8435.0, -6025.5)],
]


def _gz(x, y):
    return ground(x, y)


def fence(m, pts, style, r, h, lod, seen=None):
    """Posts + infill along a polyline, base sunk into the ground. `seen` skips posts
    already placed by an earlier run (corners shared between runs must not double up)."""
    if seen is None:
        seen = set()
    step = 2.6 if lod == 0 else 6.0
    for i in range(len(pts) - 1):
        p, q = pts[i], pts[i + 1]
        L = math.dist(p, q)
        if L < 0.4:
            continue
        n = max(1, round(L / step))
        zs = [_gz(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n + 1)]
        if style == "sheet":
            col = r.choice(SHEET)
            for k in range(n):
                ax, ay, az = p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n, zs[k]
                bx, by, bz = p[0] + (q[0] - p[0]) * (k + 1) / n, p[1] + (q[1] - p[1]) * (k + 1) / n, zs[k + 1]
                c = r.uniform(-.05, .05)
                m.quad("metal", (ax, ay, az - .12), (bx, by, bz - .12),
                       (bx, by, bz + h + c), (ax, ay, az + h + c),
                       col if r.random() < .8 else r.choice(SHEET))
                if lod == 0:
                    key = (round(ax, 1), round(ay, 1))
                    if key not in seen:
                        seen.add(key)
                        m.box("metal_dark", (ax, ay, az + h / 2 - .05), (.06, .06, h + .1), 0, "#5c5f5c")
            if lod == 0:
                tops = [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n, zs[k] + h - .02) for k in range(n + 1)]
                m.tube("metal_dark", tops, .025, 4, "#5c5f5c")
        elif style == "wire":
            for k in range(n + 1):
                x = p[0] + (q[0] - p[0]) * k / n
                y = p[1] + (q[1] - p[1]) * k / n
                key = (round(x, 1), round(y, 1))
                if key in seen:
                    continue
                seen.add(key)
                m.box("concrete", (x, y, zs[k] + h / 2 - .12), (.11, .11, h + .24), 0, POST)
            if lod == 0:
                for hv in (.5, .95, 1.4):
                    tops = [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n, zs[k] + hv) for k in range(n + 1)]
                    m.tube("rail", tops, .014, 4, RAIL)
            else:
                tops = [(p[0], p[1], zs[0] + 1.35), (q[0], q[1], zs[n] + 1.35)]
                m.tube("rail", tops, .014, 4, RAIL)
        else:  # brick: low ashlar wall + metal rails on top
            sc = r.choice(STONE)
            zlo = min(_gz(*p), _gz(*q)) - .25
            zhi = max(_gz(*p), _gz(*q)) + .85
            m.wall("concrete", Wall(p, q, zlo, zhi), color=sc)
            for k in range(n + 1):
                x = p[0] + (q[0] - p[0]) * k / n
                y = p[1] + (q[1] - p[1]) * k / n
                key = (round(x, 1), round(y, 1))
                if key in seen:
                    continue
                seen.add(key)
                m.box("metal", (x, y, zs[k] + 1.15), (.05, .05, .7), 0, RAIL)
            if lod == 0:
                for hv in (1.25, 1.55):
                    tops = [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n, zs[k] + hv) for k in range(n + 1)]
                    m.tube("rail", tops, .016, 4, RAIL)


def path(m, pts, w):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    m.drape("paving_slab", g, .05, 2.0, "#c9c5bb")


def clothesline(m, p, q, r, lod):
    for pt in (p, q):
        z = _gz(*pt)
        m.tube("wood", [(pt[0], pt[1], z - .1), (pt[0], pt[1], z + 2.3)], .045, 5, "#8a6f4d")
    zp, zq = _gz(*p) + 2.25, _gz(*q) + 2.25
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (zp + zq) / 2 - .16)
    m.tube("metal_dark", [(p[0], p[1], zp), mid, (q[0], q[1], zq)], .012, 4, "#5a5d60")
    if lod == 0:
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy)
        d = (dx / L, dy / L)
        for t in (.28, .5, .72):
            if r.random() < .25:
                continue
            x, y = p[0] + dx * t, p[1] + dy * t
            z = zp + (zq - zp) * t - .16
            wd = .55 + r.random() * .3
            m.quad("fabric", (x, y, z), (x + d[0] * wd, y + d[1] * wd, z - .01),
                   (x + d[0] * wd, y + d[1] * wd, z - .8 - r.random() * .3), (x, y, z - .8),
                   r.choice(["#d8d4c8", "#b9c2c6", "#c69a8a", "#8fa0ae", "#d3c6a8"]))


def build(cell, m, lod):
    r = rng(cell, "details")
    seen = set()
    for pts, style, h in FENCE_RUNS:
        fence(m, pts, style, r, h, lod, seen)
    if lod == 0:
        for pts, w in PATHS:
            path(m, pts, w)
        for g in GARDENS:
            m.drape("soil", Polygon(g), .06, 1.5)
            n = len(g)
            tops = [(g[i][0], g[i][1], _gz(*g[i]) + .55) for i in range(n)]
            m.tube("rail", tops + [tops[0]], .012, 4, RAIL)
        clothesline(m, (8416.5, -6028.5), (8416.5, -6022.5), r, lod)
        clothesline(m, (8435.2, -6036.5), (8435.2, -6030.5), r, lod)


def place(cell):
    g = ground
    yield "furniture/bench", 8435.8, -6033.2, g(8435.8, -6033.2) + .02, 115, 1
    yield "furniture/bin_steel", 8434.9, -6035.8, g(8434.9, -6035.8) + .02, 20, 1
    yield "furniture/bin_steel", 8417.5, -6035.5, g(8417.5, -6035.5) + .02, 80, 1
    yield "trees/fruit", 8418.0, -6002.0, g(8418.0, -6002.0) + .02, 0, 1
    yield "trees/fruit", 8426.0, -6002.5, g(8426.0, -6002.5) + .02, 40, 1
    yield "trees/fruit", 8452.8, -6036.8, g(8452.8, -6036.8) + .02, 10, 1
    yield "trees/shrub", 8436.0, -6026.0, g(8436.0, -6026.0) + .02, 0, 1
    yield "trees/shrub", 8417.5, -6032.0, g(8417.5, -6032.0) + .02, 30, 1
    yield "vehicles/logan", 8416.5, -6036.5, g(8416.5, -6036.5) + .02, 4, 1
    yield "vehicles/hatch", 8415.8, -6031.5, g(8415.8, -6031.5) + .02, 2, 1
    yield "vehicles/wagon", 8469.5, -6037.5, g(8469.5, -6037.5) + .02, 8, 1
    yield "lights/lamp_conc", 8436.3, -6034.2, g(8436.3, -6034.2) + .02, 90, 1
    yield "lights/lamp_conc", 8410.0, -6035.0, g(8410.0, -6035.0) + .02, 100, 1