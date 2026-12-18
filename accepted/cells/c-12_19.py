"""c-12_19: two houses on the old commercial yard at the edge of the grove.

The mapped pad is a big empty slab; here it gets worn dirt paths between the two doors and
south to a gate, a low post-and-wire fence along the south edge, benches under the grove's
first trees, a picnic table, a green container and a couple of parked vehicles.
"""
import math
from ks import ground, rng

WOOD = "#8a6f52"
WOOD2 = "#77604a"
PATH_A = [(-4063.0, 2216.8), (-4052.0, 2219.2), (-4040.0, 2217.2), (-4030.0, 2214.2), (-4022.0, 2211.9)]
PATH_B = [(-4040.5, 2217.0), (-4041.0, 2209.0), (-4041.0, 2201.5)]
FENCE = [((-4076.0, 2201.2), (-4042.4, 2201.2)), ((-4039.6, 2201.2), (-4002.0, 2201.2))]


def _pts(a, b, step=2.6):
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(1, int(round(L / step)))
    return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]


def _wire_fence(m, a, b, h=1.05):
    """farm wire fence: small wooden posts, three strands"""
    for p in _pts(a, b):
        z = ground(*p)
        m.box("wood", (p[0], p[1], z + h / 2 - .1), (.07, .07, h + .2), 0, WOOD)
    for hz in (.35, .7, 1.0):
        m.tube("metal_dark", [(p[0], p[1], ground(*p) + hz) for p in _pts(a, b)], .012, sides=3, caps=False, color="#6b6b66")


def _patch(m, mat, x0, y0, x1, y1, dz=.09, step=1.5):
    """Worn-ground patch laid on the terrain; the ring is subdivided so the flat
    triangles follow the ground and the edges stay smooth (drape() clips at the
    terrain's 2 m posts and shreds thin strips)."""
    nx = max(1, int(round((x1 - x0) / step)))
    ny = max(1, int(round((y1 - y0) / step)))
    ring = [(x0 + (x1 - x0) * i / nx, y0) for i in range(nx)]
    ring += [(x1, y0 + (y1 - y0) * i / ny) for i in range(ny)]
    ring += [(x1 - (x1 - x0) * i / nx, y1) for i in range(nx)]
    ring += [(x0, y1 - (y1 - y0) * i / ny) for i in range(ny)]
    m.polygon(mat, ring, z=lambda xs, ys: ground(xs, ys) + dz)


def _strip(m, mat, pts, w=1.4, dz=.09):
    """Worn path along a polyline: one mitred ring, no overlapping drape slivers."""
    L, R = [], []
    n = len(pts)
    for i, p in enumerate(pts):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, n - 1)]
        d1 = (p[0] - a[0], p[1] - a[1]) if i else (b[0] - p[0], b[1] - p[1])
        d2 = (b[0] - p[0], b[1] - p[1]) if i < n - 1 else d1
        n1 = math.hypot(*d1) or 1
        n2 = math.hypot(*d2) or 1
        nx, ny = d1[0] / n1, d1[1] / n1
        mx, my = d2[0] / n2, d2[1] / n2
        vx, vy = nx + mx, ny + my
        vl = math.hypot(vx, vy) or 1
        # mitre length so the offset keeps the full half-width on each segment
        cos = max(.35, (vx * nx + vy * ny) / vl)
        k = (w / 2) / cos
        L.append((p[0] - vy / vl * k, p[1] + vx / vl * k))
        R.append((p[0] + vy / vl * k, p[1] - vx / vl * k))
    ring = L + R[::-1]
    m.polygon(mat, ring, z=lambda xs, ys: ground(xs, ys) + dz)


def build(cell, m, lod):
    if lod:
        _strip(m, "gravel", PATH_A, dz=.09)
        _strip(m, "gravel", PATH_B, dz=.11)
        return
    _strip(m, "gravel", PATH_A, dz=.09)
    _strip(m, "gravel", PATH_B, dz=.11)   # 2 cm above PATH_A where they overlap
    # worn apron in front of each door
    _patch(m, "gravel", -4064.5, 2214.8, -4061.5, 2216.6, dz=.13)
    _patch(m, "gravel", -4023.5, 2210.6, -4020.5, 2212.4, dz=.13)
    for a, b in FENCE:
        _wire_fence(m, a, b)
    # gate posts and one leaf open at the path mouth
    for gx in (-4042.4, -4039.6):
        z = ground(gx, 2201.2)
        m.box("wood", (gx, 2201.2, z + .75), (.1, .1, 1.5), 0, WOOD2)
    m.box("wood", (-4038.9, 2201.9, ground(-4038.9, 2201.9) + .62), (1.0, .06, 1.1), 60, WOOD)
    # a couple of stones and a water trough near the container
    r = rng(cell, "yard")
    for i in range(4):
        x, y = -4068.0 + r.uniform(-1.2, 1.2), 2249.0 + r.uniform(-1.0, 1.0)
        m.box("stone", (x, y, ground(x, y) + .06), (.35, .28, .12), r.uniform(0, 90), "#a29b91")


def place(cell):
    g = ground
    yield "furniture/bench", -4076.6, 2274.4, g(-4076.6, 2274.4), 215, 1.0
    yield "furniture/bench", -4041.5, 2309.5, g(-4041.5, 2309.5), 180, 1.0
    yield "furniture/picnic_table", -4036.5, 2226.5, g(-4036.5, 2226.5), 10, 1.0
    yield "furniture/container_green", -4068.5, 2252.0, g(-4068.5, 2252.0), 0, 1.0
    yield "vehicles/hatch", -4046.5, 2222.5, g(-4046.5, 2222.5), 90, 1.0
    yield "vehicles/vaz", -4048.0, 2231.5, g(-4048.0, 2231.5), 90, 1.0
    yield "trees/shrub", -4076.5, 2210.5, g(-4076.5, 2210.5), 0, 1.0
    yield "trees/shrub", -4004.5, 2205.5, g(-4004.5, 2205.5), 0, 0.9
    yield "trees/shrub", -4019.5, 2240.5, g(-4019.5, 2240.5), 0, 0.8