"""c-14_19: one long farm house on the field road, its back yard, veg beds and the worn
track that runs through the middle of the cell.

The plot behind (north of) the house gets a wooden fence with a vehicle gate on the east
side, a worn gravel path from the gate to the house and on to the mapped track, three veg
beds, a shed by the west gable, a clothes line and a bench under the tree west of the house.
"""
import math
from ks import ground, rng

WOOD = "#8a6f52"
WOOD2 = "#77604a"
FENCE = [((-4579.0, 2200.6), (-4579.0, 2216.0)),          # west
         ((-4579.0, 2216.0), (-4540.0, 2216.0)),          # north
         ((-4540.0, 2216.0), (-4540.0, 2209.0)),          # east, gate gap 2205..2209
         ((-4540.0, 2205.0), (-4540.0, 2200.6))]


def _pts(a, b, step=2.2):
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(1, int(round(L / step)))
    return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]


def _wood_fence(m, a, b, h=1.15):
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    for p in _pts(a, b):
        z = ground(*p)
        m.box("wood", (p[0], p[1], z + h / 2 - .18), (.09, .09, h + .36), ang, WOOD)
    for i in range(len(_pts(a, b)) - 1):
        p, q = _pts(a, b)[i], _pts(a, b)[i + 1]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        z = min(ground(*p), ground(*q))
        for hz in (.5, h - .18):
            m.box("wood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + hz), (L + .05, .05, .12), ang, WOOD2)


def _shed(m, x, y, rot=0.0, w=2.6, d=1.7, h=2.2, rise=.42):
    z = ground(x, y) - .05
    r = math.radians(rot)
    C, S = math.cos(r), math.sin(r)
    Q = lambda u, v, zz: (x + u * C - v * S, y + u * S + v * C, zz)
    m.box("wood", (x, y, z + h / 2), (w, d, h), rot, WOOD)
    p1, p2 = Q(-w / 2 - .15, -d / 2 - .12, z + h), Q(w / 2 + .15, -d / 2 - .12, z + h)
    p3, p4 = Q(w / 2 + .15, d / 2 + .12, z + h + rise), Q(-w / 2 - .15, d / 2 + .12, z + h + rise)
    m.quad("roof_metal", p1, p2, p3, p4, "#7d8288")
    for a, b in ((p1, p4), (p2, p3)):
        m.quad("roof_metal", b, a, (a[0], a[1], a[2] - .1), (b[0], b[1], b[2] - .1), "#6f7478")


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


def _bed(m, x, y, w=2.6, d=1.2, rot=0.0):
    r = math.radians(rot)
    C, S = math.cos(r), math.sin(r)
    ring = [(x + u * C - v * S, y + u * S + v * C) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    m.polygon("soil", ring, z=lambda xs, ys: ground(xs, ys) + .17)   # above the rim boards' shade line
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        m.box("wood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, ground(x, y) + .12), (L, .06, .18),
              math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), WOOD2)


def _line(m, a, b, h=1.8):
    for p in (a, b):
        z = ground(*p)
        m.tube("wood", [(p[0], p[1], z), (p[0], p[1], z + h)], .045, sides=5, color=WOOD)
    m.tube("metal_dark", [(a[0], a[1], ground(*a) + h), (b[0], b[1], ground(*b) + h)], .01,
           sides=3, caps=False, color="#8b8b86")


def build(cell, m, lod):
    if lod:
        _patch(m, "gravel", -4555.0, 2206.4, -4478.0, 2207.6)
        return
    # worn path: house east side -> east gate -> on to the mapped track (one strip)
    _patch(m, "gravel", -4555.5, 2206.3, -4478.0, 2207.7)
    for a, b in FENCE:
        _wood_fence(m, a, b)
    # gate posts with a lintel
    for gy in (2205.0, 2209.0):
        z = ground(-4540.0, gy)
        m.box("wood", (-4540.0, gy, z + .85), (.11, .11, 1.7), 0, WOOD2)
    m.box("wood", (-4540.0, 2207.0, ground(-4540.0, 2207.0) + 1.62), (.08, 4.3, .1), 0, WOOD2)
    # shed by the west gable, clothes line in the east yard, three veg beds north of the path
    _shed(m, -4577.4, 2208.5, 90)
    _line(m, (-4543.5, 2211.0), (-4543.5, 2214.6))
    _bed(m, -4551.0, 2212.5, 2.6, 1.2, 0)
    _bed(m, -4547.8, 2212.5, 2.6, 1.2, 0)
    _bed(m, -4544.6, 2212.5, 2.6, 1.2, 0)
    # a wheelbarrow-ish pile of stones and boards by the shed
    r = rng(cell, "yard")
    for i in range(4):
        x, y = -4577.6 + r.uniform(-0.8, 0.8), 2212.5 + r.uniform(-1.2, 1.2)
        m.box("wood" if i % 2 else "stone", (x, y, ground(x, y) + .08), (.5 + r.uniform(0, .5), .3, .16), r.uniform(0, 90),
              "#8a6f52" if i % 2 else "#a29b91")


def place(cell):
    g = ground
    yield "trees/fruit", -4551.5, 2203.0, g(-4551.5, 2203.0), 0, 1.0
    yield "trees/shrub", -4577.0, 2214.6, g(-4577.0, 2214.6), 0, 0.9
    yield "trees/shrub", -4542.0, 2214.2, g(-4542.0, 2214.2), 0, 1.0
    yield "trees/shrub", -4562.0, 2215.0, g(-4562.0, 2215.0), 0, 0.8
    yield "furniture/bench", -4580.6, 2204.4, g(-4580.6, 2204.4), 55, 1.0
    yield "vehicles/ducato", -4545.8, 2203.4, g(-4545.8, 2203.4), 8, 1.0