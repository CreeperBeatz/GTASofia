"""Ground details of c36_20: the last village strip of Suhata reka along Petrohan street -
small houses with gardens, the village green, the wooded park in the middle and the new
blocks at the east edge.

build(): worn dirt footpaths (village lane beside Petrohan, green crossing, wood paths,
cuts to the waste points), worn spots at the corners, post-and-wire garden fences and
clothes lines with laundry in the village yards.
place(): benches at the wood path and by the green, bins, picnic tables, shrubs along the
lane and in the garden yards.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box

CELL = "c36_20"

PATH_W = 1.3
PATH_DZ = 0.15        # over the grass and its worn-grass halo (max .115), under the 0.2 lane-check band
SOIL = "#c6cdd6"
SOIL2 = "#ced5dd"
FENCE_H = 1.15        # village garden fence posts
CL_H = 2.2            # clothes-line post
CL_SAG = 0.16
CLOTH = ("#d9d5c9", "#9fb2bd", "#c4ae97", "#8d979f", "#b7c0b2")
POST = "#6f6350"


def _gz(dz):
    return lambda xs, ys: ground(xs, ys) + dz


def _walk(m, pts, w=PATH_W, dz=PATH_DZ, color=SOIL):
    """a worn dirt footpath, slightly bent so it was walked, not drawn"""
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
    m.ribbon("soil", q, w, _gz(dz), color)


def _oval(m, mat, x, y, rx, ry, dz, ang=0.0, color=None, step=2):
    t = np.linspace(0, 2 * math.pi, 12, endpoint=False)
    ca, sa = math.cos(ang), math.sin(ang)
    ring = [(x + rx * math.cos(a) * ca - ry * math.sin(a) * sa,
             y + rx * math.cos(a) * sa + ry * math.sin(a) * ca) for a in t]
    m.drape(mat, Polygon(ring), dz, step, color)


def _patch(m, x, y, rx, ry, ang=0.0):
    _oval(m, "soil", x, y, rx, ry, PATH_DZ, ang, SOIL2)


def _fence(m, p, q, r):
    """wooden posts with two sagging wires - the village garden fence"""
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    if L < 1.2: return
    n = max(2, round(L / 2.6))
    tops = []
    for i in range(n + 1):
        t = i / n
        x, y = p[0] + dx * t, p[1] + dy * t
        z = ground(x, y)
        hh = FENCE_H * r.uniform(.88, 1.06)
        tilt = r.uniform(-.07, .07)
        m.tube("wood", [(x, y, z), (x + tilt, y - tilt, z + hh)], .05, 5, POST)
        tops.append((x + tilt, y - tilt, z + hh - .05))
    for v in (.92, .5):
        wire = [(x, y, z - (1 - v) * FENCE_H * .5) for x, y, z in tops]
        m.tube("metal_dark", wire, .011, 4, "#4c4a45")


def _clothesline(m, p, q, r, lod):
    zp, zq = ground(*p), ground(*q)
    for e, z in ((p, zp), (q, zq)):
        m.tube("metal", [(e[0], e[1], z), (e[0], e[1], z + CL_H)], .035, 5, "#6f7476")
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    if L < .5: return
    wire = []
    for t in np.linspace(0, 1, 5):
        wire.append((p[0] + dx * t, p[1] + dy * t,
                     zp + (zq - zp) * t + CL_H - CL_SAG * math.sin(math.pi * t)))
    m.tube("metal_dark", wire, .012, 4, "#43464a")
    if lod: return
    ux, uy = dx / L, dy / L
    for t in r.sample(np.linspace(.12, .88, 6).tolist(), r.randint(2, 5)):
        if r.random() < .3: continue
        wdt, lng = r.uniform(.5, .8), r.uniform(.55, .85)
        col = r.choice(CLOTH)
        a = (p[0] + dx * t, p[1] + dy * t, zp + (zq - zp) * t + CL_H - CL_SAG * math.sin(math.pi * t) - .02)
        b = (a[0] + ux * wdt, a[1] + uy * wdt, a[2])
        m.quad("fabric", a, b, (b[0], b[1], b[2] - lng), (a[0], a[1], a[2] - lng), col)
        m.quad("fabric", (a[0], a[1], a[2] - lng), (b[0], b[1], b[2] - lng), b, a, col)


def build(cell, m, lod):
    if cell != CELL: return
    # ---- the village lane: a worn footpath along Petrohan, on the green side
    _walk(m, [(5430, 2526), (5442, 2516), (5453, 2505), (5462, 2494), (5469, 2483), (5471, 2474)], w=1.3)
    # cut from the lane across the village green to the west
    _walk(m, [(5441, 2515), (5430, 2509), (5417, 2501), (5406, 2497)], w=1.2)
    # cut from the lane north to the waste point by the service road
    _walk(m, [(5437, 2556), (5440, 2553), (5442.5, 2551.5)], w=1.0)
    # ---- paths through the north wood
    _walk(m, [(5445, 2556), (5452, 2568), (5458, 2580), (5462, 2592)], w=1.2)
    _walk(m, [(5470, 2558), (5480, 2572), (5490, 2584), (5498, 2594)], w=1.2)
    # ---- worn path into the middle wood, from the residential street pavement
    _walk(m, [(5519, 2536), (5516, 2530), (5513, 2522), (5512, 2512)], w=1.2)
    # ---- worn spots where people cut corners or stand at the bins
    _patch(m, 5442., 2551.5, 1.7, 1.3, .2)
    _patch(m, 5564., 2578., 1.8, 1.4, 0)
    _patch(m, 5547., 2497.5, 1.6, 1.2, .4)
    _patch(m, 5430.5, 2526., 1.5, 1.2, -.3)
    _patch(m, 5471., 2474.5, 1.5, 1.2, 0)
    _patch(m, 5406., 2497.5, 1.4, 1.1, .3)
    if not lod:
        _patch(m, 5452.5, 2504.5, 1.3, 1.0, .5)
        _patch(m, 5462.5, 2592.5, 1.3, 1.0, 0)
        _patch(m, 5512.5, 2512.5, 1.3, 1.0, .2)
    # ---- village garden fences (yards of the small houses, off the lanes)
    rf = rng(CELL, "fence")
    _fence(m, (5406.5, 2500.), (5418., 2500.), rf)      # north edge of the west house
    _fence(m, (5406.5, 2500.), (5406.5, 2517.), rf)     # its west edge
    _fence(m, (5431., 2502.5), (5446., 2502.5), rf)     # south edge of the middle house
    _fence(m, (5410., 2443.), (5436., 2443.), rf)       # south edge of the big house
    _fence(m, (5449., 2530.), (5460., 2530.), rf)       # north edge of the east house
    # ---- clothes lines in the village yards
    _clothesline(m, (5411., 2497.), (5417.5, 2496.3), rng(CELL, "cl1"), lod)
    _clothesline(m, (5434., 2499.5), (5440.5, 2498.8), rng(CELL, "cl2"), lod)
    if not lod:
        _clothesline(m, (5419., 2509.), (5425., 2508.5), rng(CELL, "cl4"), lod)


def place(cell):
    if cell != CELL: return
    g = ground
    Z = .06
    # ---- benches: at the wood path, by the green, at the middle-wood cut
    yield "furniture/bench", 5517.5, 2533.5, g(5517.5, 2533.5) + Z, 105., 1.0
    yield "furniture/bench_iron", 5444., 2553.5, g(5444., 2553.5) + Z, 20., 1.0
    yield "furniture/bench", 5421., 2499., g(5421., 2499.) + Z, 55., 1.0
    # ---- bins by the green and at the wood cut
    yield "furniture/bin_steel", 5428., 2498.5, g(5428., 2498.5) + Z, 40., 1.0
    yield "furniture/bin_steel", 5511.5, 2531., g(5511.5, 2531.) + Z, 130., 1.0
    # ---- picnic tables on the village green
    yield "furniture/picnic_table", 5414., 2494.5, g(5414., 2494.5) + Z, 20., 1.0
    yield "furniture/picnic_table", 5424., 2507., g(5424., 2507.) + Z, 110., 1.0
    # ---- shrubs along the lane and in the garden yards
    for x, y, s in ((5429.5, 2523.5, .9), (5440., 2513.5, 1.0), (5450.5, 2502.5, .85),
                    (5459.5, 2491.5, .95), (5466.5, 2480.5, .9),
                    (5411., 2498.5, 1.0), (5435.5, 2500.5, .9),
                    (5413., 2444.5, .95), (5425., 2444.5, .9), (5433., 2444.5, 1.0)):
        yield "trees/shrub" if (x + y) % 3 < 1.5 else "trees/shrub_b", x, y, g(x, y) + Z, 0., s