"""c51_-25: a village house with a plot on the field, and a one-storey industrial hall
with a worn yard in front of it (parked cars, a van, containers, a bin). Two sheds:
one gets its own little yard fence, one stands in the hall yard. No classified roads
near this cell, so nothing has to dodge a lane buffer. Standalone file (no imports
from other cells)."""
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

# plot of m2853013414, gate to the north (yard side); shed m2855513415 gets west+south
FENCE_RUNS = [
    ([(8526.29, -6580.09), (8527.81, -6578.10), (8529.34, -6578.34)], "wire", 1.5),   # NW corner + north, up to the gate
    ([(8532.30, -6578.78), (8533.82, -6579.02), (8534.68, -6581.37)], "wire", 1.5),   # north after the gate + NE corner
    ([(8534.68, -6581.37), (8533.18, -6591.14), (8531.81, -6592.15)], "sheet", 1.7),  # east + SE
    ([(8531.81, -6592.15), (8525.79, -6591.23), (8524.78, -6589.86)], "sheet", 1.7),  # south + SW
    ([(8524.78, -6589.86), (8526.29, -6580.09)], "wire", 1.5),                        # west
    ([(8550.6, -6580.4), (8550.6, -6589.3), (8557.9, -6588.9)], "sheet", 1.6),        # shed yard, west + south
]

PATHS = [
    # (points, width, drape height) -- worn yard track from the gate past the hall corner,
    # a spur west to the shed in the hall yard, an apron in front of the other shed
    ([(8530.8, -6578.2), (8529.5, -6570.0), (8527.5, -6560.0), (8526.3, -6555.5)], 2.4, .05),
    ([(8526.4, -6554.5), (8525.0, -6545.0), (8524.3, -6537.0), (8524.4, -6535.9)], 1.8, .042),
    ([(8554.3, -6580.6), (8554.0, -6577.5)], 1.8, .042),
]

GARDENS = [
    [(8527.9, -6579.7), (8529.2, -6579.9), (8529.1, -6579.0), (8527.8, -6578.8)],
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


def path(m, pts, w, z=.05):
    g = LineString(pts).buffer(w / 2, join_style=2)
    m.drape("paving_slab", g, z, 2.0, "#c4bda9")  # worn dirt-track tone, not clean slabs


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
        for pts, w, z in PATHS:
            path(m, pts, w, z)
        for g in GARDENS:
            m.drape("soil", Polygon(g), .06, 1.5)
            n = len(g)
            tops = [(g[i][0], g[i][1], _gz(*g[i]) + .55) for i in range(n)]
            m.tube("rail", tops + [tops[0]], .012, 4, RAIL)
        clothesline(m, (8531.5, -6576.8), (8535.0, -6576.3), r, lod)


def place(cell):
    g = ground
    yield "vehicles/logan", 8520.0, -6560.0, g(8520.0, -6560.0) + .02, 330, 1
    yield "vehicles/hatch", 8524.0, -6566.0, g(8524.0, -6566.0) + .02, 330, 1
    yield "vehicles/ducato", 8518.0, -6540.0, g(8518.0, -6540.0) + .02, 60, 1
    yield "furniture/container", 8545.0, -6572.0, g(8545.0, -6572.0) + .02, 20, 1
    yield "furniture/container", 8540.0, -6560.0, g(8540.0, -6560.0) + .02, 100, 1
    yield "furniture/bin_steel", 8525.6, -6557.3, g(8525.6, -6557.3) + .02, 0, 1
    yield "furniture/bench", 8529.8, -6576.6, g(8529.8, -6576.6) + .02, 270, 1
    yield "trees/fruit", 8526.5, -6574.0, g(8526.5, -6574.0) + .02, 0, 1
    yield "trees/fruit", 8524.0, -6584.0, g(8524.0, -6584.0) + .02, 30, 1
    yield "trees/shrub", 8528.0, -6593.0, g(8528.0, -6593.0) + .02, 0, 1
    yield "trees/shrub", 8530.0, -6593.2, g(8530.0, -6593.2) + .02, 40, 1
    yield "trees/shrub", 8523.5, -6586.0, g(8523.5, -6586.0) + .02, 10, 1
    yield "lights/lamp_conc", 8522.0, -6577.0, g(8522.0, -6577.0) + .02, 90, 1
    yield "lights/lamp_conc", 8552.0, -6578.0, g(8552.0, -6578.0) + .02, 200, 1