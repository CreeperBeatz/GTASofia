"""c-13_18: the little lime-wash cottage off Suhodolska, its yard and the worn ground around it.

The yard strip between the plot and Suhodolska is already mapped (terrain "yard"); here the
plot gets a wooden post-and-rail fence with the gate on the north edge (the road side), a
worn gravel path from the gate over the porch apron, a tool shed, a clothes line, two soil
beds and fruit trees.
"""
import math
import shapely
from ks import ground, rng

WOOD = "#8a6f52"
WOOD2 = "#77604a"
PLOT = (-4297.0, 2001.0, -4276.0, 2013.5)          # x0 y0 x1 y1 of the fenced plot
GATE = (-4288.1, -4285.9)                          # south fence gap around the path


def _pts(a, b, step=2.2):
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(1, int(round(L / step)))
    return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]


def _wood_fence(m, a, b, h=1.1):
    """post-and-rail fence along a-b, posts follow the ground, two boards between"""
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    for p in _pts(a, b):
        z = ground(*p)
        m.box("wood", (p[0], p[1], z + h / 2 - .18), (.09, .09, h + .36), ang, WOOD)
    for i in range(len(_pts(a, b)) - 1):
        p, q = _pts(a, b)[i], _pts(a, b)[i + 1]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        cx, cy = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        z = min(ground(*p), ground(*q))
        for hz in (.5, h - .18):
            m.box("wood", (cx, cy, z + hz), (L + .05, .05, .12), ang, WOOD2)


def _shed(m, x, y, rot=0.0, w=2.4, d=1.6, h=2.1, rise=.4):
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


def _bed(m, x, y, w=2.2, d=1.1, rot=0.0):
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
    x0, y0, x1, y1 = PLOT
    if lod:
        _patch(m, "gravel", -4287.6, 2009.0, -4286.4, 2016.2)   # the worn path only
        return
    # worn path: porch apron, then one strip gate -> north wall -> over the yard strip
    _patch(m, "gravel", -4289.4, 2009.1, -4284.4, 2010.5)
    _patch(m, "gravel", -4287.6, 2010.5, -4286.4, 2016.3)
    # fence: north with the gate gap, west, east, south
    _wood_fence(m, (x0, y1), (GATE[0], y1))
    _wood_fence(m, (GATE[1], y1), (x1, y1))
    _wood_fence(m, (x0, y0), (x0, y1))
    _wood_fence(m, (x1, y0), (x1, y1))
    _wood_fence(m, (x0, y0), (x1, y0))
    # gate posts, a little taller, with a lintel
    for gx in GATE:
        z = ground(gx, y1)
        m.box("wood", (gx, y1, z + .8), (.11, .11, 1.6), 0, WOOD2)
    m.box("wood", ((GATE[0] + GATE[1]) / 2, y1, ground(*GATE) + 1.55), (GATE[1] - GATE[0] + .3, .08, .1), 0, WOOD2)
    # a leaf of the gate standing open, hinged at the west post so it clears the path
    zg = ground(GATE[0], y1)
    m.box("wood", (GATE[0] - .55, y1 - .45, zg + .62), (1.1, .06, 1.15), 65, WOOD)
    # a tidy stack of firewood by the shed, and a worn dirt apron under the vaz
    for i, (dx, dz, ln) in enumerate(((0, 0, 1.3), (.12, .26, 1.1), (-.1, .52, 1.2))):
        m.box("wood", (-4294.6 + dx, 2010.1, ground(-4294.6, 2010.1) + .13 + dz), (ln, .5, .25), 4, WOOD2)
    _patch(m, "soil", -4294.8, 2004.4, -4292.4, 2008.8)
    # shed in the west corner, clothes line between house and east fence, two beds south-east
    _shed(m, -4294.8, 2011.6, 0)
    _line(m, (-4278.6, 2005.6), (-4278.6, 2009.2))
    _bed(m, -4280.2, 2002.3, 2.2, 1.1, 0)
    _bed(m, -4277.9, 2002.3, 1.6, 1.1, 0)
    # a few stones edging the path, never in the same plane as the gravel
    r = rng(cell, "stones")
    for i in range(6):
        x = -4287.85 if i % 2 else -4286.15
        x += r.uniform(-.08, .08)
        y = 2010.2 + i * .62 + r.uniform(-.1, .1)
        m.box("stone", (x, y, ground(x, y) + .05), (.3, .24, .1), r.uniform(0, 90), "#a29b91")


def place(cell):
    g = ground
    yield "trees/fruit", -4294.3, 2003.0, g(-4294.3, 2003.0), 20, 1.0
    yield "trees/fruit", -4278.2, 2011.8, g(-4278.2, 2011.8), 200, 0.9
    yield "trees/shrub", -4289.6, 2002.0, g(-4289.6, 2002.0), 0, 1.0
    yield "trees/shrub", -4296.2, 2008.2, g(-4296.2, 2008.2), 0, 0.8
    yield "trees/shrub", -4290.8, 2014.9, g(-4290.8, 2014.9), 0, 0.9
    yield "trees/shrub", -4283.6, 2015.0, g(-4283.6, 2015.0), 0, 1.0
    yield "vehicles/vaz", -4293.6, 2006.6, g(-4293.6, 2006.6), 90, 1.0