"""c16_20: the old quarter's yards get clotheslines (posts, sagging wire, a few cloths),
and the ДГ 119 yard strip a small sand play pit with wood edging plus a slide and a swing
that the map does not know about."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point
from ks import D, ground, rng, surfaces

SAND_DZ = .06          # sand bed a hair above the yard surface
PIT_H = .16            # wood edging height
LINES = [              # cx, cy, angle deg, length m (all verified off lanes and buildings)
    (1446.0, 2444.0, 0, 6.5),
    (1430.0, 2471.0, 0, 6.5),
    (1452.0, 2479.0, 60, 6.5),
    (1446.0, 2497.0, 90, 6.0),
]
PIT = (1528.0, 2447.0, 2.2, 1.7)      # cx, cy, rx, ry: sand pit in the ДГ 119 yard
CLOTH = ["#d8d5cc", "#7a9ab5", "#b56a5a", "#8a8f7a", "#cfc4a6", "#5a6a8a", "#d8d5cc"]
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06}


def _line(m, r, cx, cy, ang, L, lod):
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    z0 = ground(cx, cy)
    h = 2.2
    p0 = (cx - ca * L / 2, cy - sa * L / 2)
    p1 = (cx + ca * L / 2, cy + sa * L / 2)
    for p in (p0, p1):
        m.tube("wood", [(p[0], p[1], z0), (p[0], p[1], z0 + h)], .05, sides=5, color="#8a6a4a")
    # sagging wire: three points
    zm = z0 + h - .12
    m.tube("metal_dark", [(p0[0], p0[1], z0 + h), (cx, cy, zm), (p1[0], p1[1], z0 + h)], .012, sides=4)
    if lod: return
    # a few cloths hung over the wire
    n = r.randint(3, 5)
    for k in range(n):
        t = (k + 1) / (n + 1) + r.uniform(-.06, .06)
        t = min(max(t, .08), .92)
        x = p0[0] + (p1[0] - p0[0]) * t
        y = p0[1] + (p1[1] - p0[1]) * t
        # wire height at t (straight between ends, sag in middle ignored for the cloth top)
        zw = z0 + h - .12 * math.sin(math.pi * t)
        w = r.uniform(.8, 1.4); l = r.uniform(1.0, 1.6)
        col = r.choice(CLOTH)
        dx, dy = ca * w / 2, sa * w / 2           # cloth hangs OVER the wire: width along it
        m.quad("fabric", (x - dx, y - dy, zw), (x + dx, y + dy, zw),
               (x + dx, y + dy, zw - l), (x - dx, y - dy, zw - l), col)


def _z(S, x, y):
    pt = Point(x, y)
    for k, g in S.items():
        if g is not None and not g.is_empty and g.covers(pt):
            return float(ground(x, y)) + _DZ.get(k, 0.0)
    return float(ground(x, y))


def build(cell, m, lod):
    r = rng(cell, "lines")
    for cx, cy, ang, L in LINES:
        _line(m, r, cx, cy, ang, L, lod)
    # sand pit in the kindergarten yard
    cx, cy, rx, ry = PIT
    ring = []
    for i in range(16):
        t = 2 * math.pi * i / 16
        ring.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
    m.drape("sand", Polygon(ring), SAND_DZ, 2, "#d9cdb4")
    if not lod:
        m.sweep("wood", [(-.05, 0), (.05, 0), (.05, PIT_H), (-.05, PIT_H)], ring,
                closed=True, z=lambda xs, ys: ground(xs, ys), caps=False, color="#8a6a4a")


def place(cell):
    S = surfaces(cell)
    # kindergarten equipment on the yard strip west of the ДГ 119 bar
    yield "furniture/slide", 1530.5, 2444.5, _z(S, 1530.5, 2444.5), 200.0, 1.0
    yield "furniture/swing", 1528.0, 2449.0, _z(S, 1528.0, 2449.0), 110.0, 1.0
    # a bin at the hospital entrance
    yield "furniture/bin_steel", 1500.0, 2494.5, _z(S, 1500.0, 2494.5), 0.0, 1.0