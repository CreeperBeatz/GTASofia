"""c52_12 - the Megatron trade base on Iztochna tangenta and the bare construction
plot to its south.

The plot (landuse=construction, map ring w1116088626) is fenced along its north
edge with site fencing: grey-blue steel panels on square posts, one gate gap.
Its west edge is the tangenta carriageway itself, so no fence there. What the
place misses otherwise: a line of parked cars between the shop facade and the
service road, two site containers on the bare plot, bins flanking the yard gate
and three lamps on the road side.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon
from ks import ground, rng

# north edge of the construction plot, from the map ring, clipped to x <= 8800
FA, FB = (8683.0, 872.6), (8800.0, 858.8)
GATE_X = (8694.0, 8698.0)                 # gate opening; heavier posts at both ends
PANELS = ("#66707a", "#6e7680", "#5f6a74", "#727b83", "#5a646d")   # dusty steel blues
POST_C = "#7e858b"

# service road w1090326691 centreline, from (8716, 892.8) to (8803, 884.8)
RD = ((8716.0, 892.8), (8803.0, 884.8))
CAR_X = (8721.0, 8726.5, 8734.0, 8742.5, 8749.0, 8757.0, 8764.5, 8772.0, 8780.5, 8789.0, 8797.0)
CARS = ("punto", "compact", "hatch", "hatch5", "logan", "suzuki", "saloon", "merc", "wagon", "tucson", "minivan", "vaz", "ducato")


def _line_pt(x):
    (x0, y0), (x1, y1) = RD
    return x, y0 + (x - x0) * (y1 - y0) / (x1 - x0)


def _posts(a, b, step=2.5):
    n = max(1, math.ceil(math.dist(a, b) / step))
    return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]


def _panel(m, p, q, col, h0=.12, h1=1.95, t=.02):
    """One steel panel between two posts, following the ground, seen from both sides."""
    z0, z1 = ground(p[0], p[1]), ground(q[0], q[1])
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1e-9
    ox, oy = -dy / L * t, dx / L * t
    for s in (1, -1):
        ax, ay = p[0] + s * ox, p[1] + s * oy
        bx, by = q[0] + s * ox, q[1] + s * oy
        m.quad("metal", (ax, ay, z0 + h0), (bx, by, z1 + h0), (bx, by, z1 + h1), (ax, ay, z0 + h1), color=col)
        m.quad("metal", (ax, ay, z0 + h1), (bx, by, z1 + h1), (bx, by, z1 + h0), (ax, ay, z0 + h0), color=col)


def build(cell, m, lod):
    r = rng(cell, "site_fence")
    # posts along the two segments around the gate
    segs = [_posts(FA, (GATE_X[0], FA[1] + (GATE_X[0] - FA[0]) * (FB[1] - FA[1]) / (FB[0] - FA[0]))),
            _posts((GATE_X[1], FA[1] + (GATE_X[1] - FA[0]) * (FB[1] - FA[1]) / (FB[0] - FA[0])), FB)]
    for si, pts in enumerate(segs):
        for i, p in enumerate(pts):
            heavy = (si == 0 and i == len(pts) - 1) or (si == 1 and i == 0)
            s = .09 if heavy else .06
            h = 2.05 if heavy else 1.98
            m.box("metal", (p[0], p[1], ground(p[0], p[1]) + h / 2 - .15), (s, s, h + .3), color=POST_C)
        for p, q in zip(pts, pts[1:]):
            _panel(m, p, q, r.choice(PANELS))


def place(cell):
    z = lambda x, y: ground(x, y) - 0.02
    r = rng(cell, "cars")
    # a line of cars between the road and the shop facade, mixed ways of parking
    for i, x in enumerate(CAR_X):
        cx, cy = _line_pt(x)
        cx += .35; cy += 3.8                       # 3.8 m north of the centreline: off the lane
        rot = -5.3 if r.random() < .7 else 174.7
        yield ("vehicles/" + r.choice(CARS), cx, cy, z(cx, cy), rot + r.uniform(-2, 2), 1.0)
    # site containers on the bare plot, behind the fence line
    yield ("furniture/container", 8698.0, 851.0, z(8698, 851), 182.0, 1.0)
    yield ("furniture/container_green", 8705.5, 848.5, z(8705.5, 848.5), 186.0, 1.0)
    # bins flanking the yard gate at (8691.1, 921.1)
    yield ("furniture/bin_steel", 8694.5, 918.2, z(8694.5, 918.2), 20.0, 1.0)
    yield ("furniture/bin_steel", 8688.0, 918.5, z(8688.0, 918.5), 340.0, 1.0)
    # lamps south of the service road, 4.3 m off the centreline (lane buffer is wider)
    yield ("lights/lamp_steel", 8730.0, 887.2, z(8730, 887.2), 90.0, 1.0)
    yield ("lights/lamp_steel", 8760.0, 884.4, z(8760, 884.4), 90.0, 1.0)
    yield ("lights/lamp_steel", 8790.0, 881.7, z(8790, 881.7), 90.0, 1.0)