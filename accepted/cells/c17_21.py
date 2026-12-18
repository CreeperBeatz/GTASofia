"""c17_21: the church forecourt of Св. Николай Софийски, the park roundabout and the
drinking-fountain plaza get planted flowerbeds with kerbs and clumps of flowers; a couple
of benches and a bin that the map does not know about are placed with place()."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point
from ks import D, ground, rng, surfaces

# ---- sizes (metres)
SOIL_DZ = .10          # soil raised a hand above the grass it lies on (grass drape is +.06)
KERB_H = .24           # low kerb ring around each bed
BEDS = [               # cx, cy, rx, ry, angle deg, keep-out radius (tree trunk)
    (1756.5, 2661.5, 2.1, 1.4, 10, 0.0),   # church forecourt, west bed
    (1766.8, 2660.0, 1.7, 1.7, 0, 0.7),    # church forecourt, round bed round the tree
    (1717.0, 2748.0, 2.3, 2.3, 0, 0.0),    # park roundabout island
    (1727.5, 2670.0, 1.7, 1.2, 25, 0.0),   # beside the drinking fountain
]
FLOWERS = ["#a84a4a", "#c09a3b", "#d8d3c8", "#9a5a80", "#b06a4a"]   # blooms, used sparsely
BUSH = ["#7a8a5a", "#6a7a4a", "#8a9a6a", "#75855a"]                 # green clumps, the rest
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06}


def _dbl(m, mat, a, b, c, d, color=None):
    """double-sided quad: two triangles one way, two the other"""
    m.tri(mat, [a, b, c, a, c, d, c, b, a, d, c, a], None, color)


def _clump(m, x, y, z, w, h, color):
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        _dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z),
             (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


def _bed(m, r, cx, cy, rx, ry, ang, keep, lod):
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    ring = []
    for i in range(18):
        t = 2 * math.pi * i / 18
        u, v = rx * math.cos(t), ry * math.sin(t)
        ring.append((cx + u * ca - v * sa, cy + u * sa + v * ca))
    poly = Polygon(ring)
    m.drape("soil", poly, SOIL_DZ, 2)
    if lod: return
    m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, KERB_H), (-.06, KERB_H)], ring,
            closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)
    inner = poly.buffer(-.2)
    x0, y0, x1, y1 = inner.bounds
    for k in range(max(20, min(90, int(poly.area / .8)))):
        for _ in range(6):
            px, py = r.uniform(x0, x1), r.uniform(y0, y1)
            if inner.contains(Point(px, py)) and math.dist((px, py), (cx, cy)) > keep: break
        else: continue
        col = r.choice(FLOWERS) if r.random() < .35 else r.choice(BUSH)
        _clump(m, px, py, ground(px, py) + SOIL_DZ, r.uniform(.24, .42), r.uniform(.14, .26), col)


def _z(S, x, y):
    pt = Point(x, y)
    for k, g in S.items():
        if g is not None and not g.is_empty and g.covers(pt):
            return float(ground(x, y)) + _DZ.get(k, 0.0)
    return float(ground(x, y))


def build(cell, m, lod):
    r = rng(cell, "beds")
    for cx, cy, rx, ry, ang, keep in BEDS:
        _bed(m, r, cx, cy, rx, ry, ang, keep, lod)


def place(cell):
    S = surfaces(cell)
    # benches on the church forecourt, turned towards the church
    for x, y in ((1760.0, 2665.0), (1765.0, 2665.0)):
        yield "furniture/bench_iron", x, y, _z(S, x, y), 90.0, 1.0
    # a bin by the school bus stop, on the pavement edge
    yield "furniture/bin_steel", 1632.0, 2662.5, _z(S, 1632.0, 2662.5), 0.0, 1.0