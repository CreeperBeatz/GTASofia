"""Streets and courtyards of c05_-4 (Ралевица 61А/Б/В, the construction site east).

The 61А-Б-В courtyard behind the seven-floor row gets a worn footpath, a clothes
line and shrubs. The construction site (landuse=construction) gets what a real
site has around the new frames: a gravel haul road, concrete slabs where the
slabs are poured, soil heaps and a sheet-metal fence with a gate. The waste
containers standing on grass get concrete pads.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box, roads

CELL = "c05_-4"

PATH_W = 1.3
PATH_DZ = 0.09
SOIL = "#c6cdd6"
SOIL2 = "#ced5dd"
GRAVEL_DZ = 0.07
CL_H = 2.2
CL_SAG = 0.16
CLOTH = ("#d9d5c9", "#9fb2bd", "#c4ae97", "#8d979f")
FENCE = "#5f6e66"          # faded grey-green site sheeting
FENCE_POST = "#4c504e"
CONC = "#96928a"


def _gz(dz):
    return lambda xs, ys: ground(xs, ys) + dz


def _path(m, pts, w=PATH_W, color=SOIL):
    r = rng(pts[0], pts[-1], "path")
    q = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / 3.5))
        for k in range(1, n + 1):
            t = k / n
            j = r.uniform(-.5, .5) if k < n else 0.
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy) or 1.
            q.append((a[0] + dx * t - dy / L * j, a[1] + dy * t + dx / L * j))
    m.ribbon("soil", q, w, _gz(PATH_DZ), color)


def _patch(m, x, y, rx, ry, ang=0.0, color=SOIL2):
    t = np.linspace(0, 2 * math.pi, 9, endpoint=False)
    ca, sa = math.cos(ang), math.sin(ang)
    ring = [(x + rx * math.cos(a) * ca - ry * math.sin(a) * sa,
             y + rx * math.cos(a) * sa + ry * math.sin(a) * ca) for a in t]
    m.drape("soil", Polygon(ring), PATH_DZ, 2, color)


def _clothesline(m, p, q, r, lod):
    zp, zq = ground(*p), ground(*q)
    for e, z in ((p, zp), (q, zq)):
        m.tube("metal", [(e[0], e[1], z), (e[0], e[1], z + CL_H)], .035, 5, "#6f7476")
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    wire = [(p[0] + dx * t, p[1] + dy * t, zp + (zq - zp) * t + CL_H - CL_SAG * math.sin(math.pi * t))
            for t in np.linspace(0, 1, 5)]
    m.tube("metal_dark", wire, .012, 4, "#43464a")
    if lod: return
    ux, uy = dx / L, dy / L
    for t in r.sample(np.linspace(.12, .88, 6).tolist(), r.randint(2, 4)):
        wdt, lng = r.uniform(.5, .8), r.uniform(.55, .85)
        col = r.choice(CLOTH)
        a = (p[0] + dx * t, p[1] + dy * t, zp + (zq - zp) * t + CL_H - CL_SAG * math.sin(math.pi * t) - .02)
        b = (a[0] + ux * wdt, a[1] + uy * wdt, a[2])
        m.quad("fabric", a, b, (b[0], b[1], b[2] - lng), (a[0], a[1], a[2] - lng), col)
        m.quad("fabric", (a[0], a[1], a[2] - lng), (b[0], b[1], b[2] - lng), b, a, col)


def _slab(m, x, y, w, d, ang):
    """a poured concrete slab on the bare site"""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ring = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in
            ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    m.drape("concrete", Polygon(ring), .06, 4, CONC)


def _heap(m, x, y, r, h, mat, color):
    """a spoil heap: a soft cone of soil or crushed brick"""
    prof = [(0.02, 0.0), (r * .75, h * .35), (r * .38, h * .8), (0.02, h)]
    m.revolve(mat, prof, (x, y, ground(x, y)), 9, color)


def _site_fence(m, a, b, gate=None):
    """sheet-metal panels with posts; a = start, b = end; gate = (t0, t1) fraction left open"""
    L = math.dist(a, b)
    n = max(1, int(L / 2.4))
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    for k in range(n):
        t0, t1 = k / n, (k + 1) / n
        if gate and t1 > gate[0] and t0 < gate[1]: continue
        mx, my = a[0] + (b[0] - a[0]) * (t0 + t1) / 2, a[1] + (b[1] - a[1]) * (t0 + t1) / 2
        if roads.in_lane(mx, my, .2): continue
        z = ground(mx, my)
        m.box("metal", (mx, my, z + .95), (L / n - .12, .05, 1.8), ang, FENCE)
        px, py = a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0
        m.tube("metal_dark", [(px, py, ground(px, py)), (px, py, ground(px, py) + 2.0)], .045, 5, FENCE_POST)


def build(cell, m, lod):
    if cell != CELL: return
    # ---- the 61А/Б/В courtyard: worn path parallel to the row, patches, clothes line
    _path(m, [(-733, -2316), (-715, -2322), (-700, -2328), (-685, -2334)])
    _patch(m, -731, -2317, 2.2, 1.6, .3)
    _patch(m, -707, -2325, 2.4, 1.7, -.2)
    if not lod: _patch(m, -690, -2332, 1.8, 1.4, .4)
    _clothesline(m, (-712, -2320), (-706, -2323), rng(CELL, "cl"), lod)

    # ---- waste containers on grass get concrete pads
    for x, y in ((-761, -2314), (-684, -2393)):
        ca, sa = math.cos(.3), math.sin(.3)
        ring = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in
                ((-1.9, -1.3), (1.9, -1.3), (1.9, 1.3), (-1.9, 1.3))]
        m.drape("concrete", Polygon(ring), .05, 2, "#9a968e")

    # ---- the construction site (the frames fill most of it; everything goes in the gaps)
    # haul road from the pavement, through a gap in the west sheet fence
    m.ribbon("gravel", [(-684.5, -2276.5), (-672, -2270), (-660, -2263), (-650, -2257)],
             4.5, _gz(GRAVEL_DZ), "#d2d0ca")
    _slab(m, -622, -2224, 16, 10, -15)                  # poured slab in the south-east pocket
    _slab(m, -662, -2279, 12, 7, 0)                     # slab west of the frames
    if not lod:
        _heap(m, -674, -2277, 1.8, 1.2, "soil", "#bcc4cd")
        _heap(m, -658, -2253, 2.0, 1.1, "gravel", "#d4d2cc")
        _heap(m, -630, -2244, 2.0, 1.0, "soil", "#b8c0c9")
    # sheet fence: the west edge in runs (gaps where houses and the haul road cross),
    # plus a run along the north and a short one at the south edge
    _site_fence(m, (-682.6, -2287), (-682.6, -2278.3))
    _site_fence(m, (-682.6, -2272.7), (-682.6, -2267))
    _site_fence(m, (-682.6, -2264), (-682.6, -2255))
    _site_fence(m, (-682.6, -2242), (-682.6, -2227))
    _site_fence(m, (-671, -2208.6), (-637, -2208.6))
    _site_fence(m, (-631, -2307.4), (-616, -2307.4))


def place(cell):
    if cell != CELL: return
    g = ground
    yield "furniture/bench", -724.5, -2320.5, g(-724.5, -2320.5) + .06, 115., 1.0
    yield "furniture/bin_steel", -700.5, -2325.5, g(-700.5, -2325.5) + .06, 20., 1.0
    for x, y, s in ((-728.5, -2320.5, .95), (-710.5, -2330.5, .85), (-692.5, -2330.5, .9),
                    (-718.5, -2318.5, .8)):
        yield "trees/shrub", x, y, g(x, y) + .06, 0., s