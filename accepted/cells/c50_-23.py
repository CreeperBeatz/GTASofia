"""c50_-23: one village house at a bend of the service road, with a big yard on the
open field side. The road side (west/north) is left open -- the lane buffer hugs the
walls there. What the generic module leaves empty: yard fences with a gate to the
field, a worn apron and path to the door, a paved parking pad, clothes line, small
garden, bench, bin, parked cars, one lamp. Standalone file (no imports from other cells)."""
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

# plot of m2839213993: the west wall is barely outside the service-lane buffer, so the
# road side is left open; the yard is fenced on north (part), east (with a gate) and south
FENCE_RUNS = [
    ([(8388.0, -6001.9), (8388.7, -6000.6), (8398.3, -6003.4)], "wire", 1.5),      # NW stub + north
    ([(8398.3, -6003.4), (8401.8, -6004.6), (8401.6, -6007.7)], "sheet", 1.7),     # NE + east above the gate
    ([(8401.4, -6010.7), (8401.2, -6013.8), (8396.5, -6015.2), (8386.5, -6013.3)], "sheet", 1.7),  # east below the gate + south
]

PATHS = [
    # (points, width, drape height) -- apron through the yard gate, then on to the door side
    ([(8401.5, -6009.2), (8400.0, -6009.7)], 1.8, .05),
    ([(8400.0, -6009.7), (8398.0, -6010.4), (8396.8, -6011.4)], 1.6, .042),
]

PAD = [(8398.7, -6011.0), (8401.0, -6011.8), (8400.5, -6013.3), (8398.4, -6012.5)]  # parking pad, old asphalt

GARDENS = [
    [(8399.0, -6005.0), (8400.6, -6005.5), (8400.4, -6006.8), (8398.8, -6006.3)],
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
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    m.drape("paving_slab", g, z, 2.0, "#c9c5bb")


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
        m.drape("paving_slab", Polygon(PAD), .05, 2.0, "#b6b2a7")
        for g in GARDENS:
            m.drape("soil", Polygon(g), .06, 1.5)
            n = len(g)
            tops = [(g[i][0], g[i][1], _gz(*g[i]) + .55) for i in range(n)]
            m.tube("rail", tops + [tops[0]], .012, 4, RAIL)
        clothesline(m, (8399.8, -6009.0), (8398.0, -6008.7), r, lod)


def place(cell):
    g = ground
    yield "furniture/bench", 8392.0, -6012.6, g(8392.0, -6012.6) + .02, 250, 1
    yield "furniture/bin_steel", 8400.8, -6008.6, g(8400.8, -6008.6) + .02, 30, 1
    yield "vehicles/hatch", 8399.8, -6012.2, g(8399.8, -6012.2) + .02, 165, 1
    yield "vehicles/logan", 8400.4, -6010.4, g(8400.4, -6010.4) + .02, 200, 1
    yield "trees/fruit", 8401.8, -6001.2, g(8401.8, -6001.2) + .02, 0, 1
    yield "trees/fruit", 8394.0, -6016.6, g(8394.0, -6016.6) + .02, 40, 1
    yield "trees/shrub", 8389.5, -6012.4, g(8389.5, -6012.4) + .02, 0, 1
    yield "trees/shrub", 8397.0, -6014.0, g(8397.0, -6014.0) + .02, 20, 1
    yield "lights/lamp_conc", 8401.0, -6012.9, g(8401.0, -6012.9) + .02, 180, 1