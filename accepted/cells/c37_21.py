"""Ground details of c37_21: the north edge of Mladenov (Suhata reka) - panel blocks on the
Botyo Petkov street, the courtyard of bl.220, the kindergarten with its fenced playground,
and the park strip between the pavement and the long slab to the north.

build(): worn dirt footpaths (park crossing, spur to the service road, corner cuts from the
bl.220 doors to the footway), worn spots at the bins and bus stop, the low wire fence of
the kindergarten playground.
place(): benches and bins along the park path, shrubs between the slab and the service
road, shrubs at the playground corners.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box

CELL = "c37_21"

PATH_W = 1.4
PATH_DZ = 0.15        # over the grass and its worn-grass halo (max .115), under the 0.2 lane-check band
SOIL = "#c6cdd6"
SOIL2 = "#ced5dd"
FENCE_H = 0.95        # kindergarten playground fence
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
    """posts with two sagging wires - the low kindergarten playground fence"""
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    if L < 1.2: return
    n = max(2, round(L / 2.4))
    tops = []
    for i in range(n + 1):
        t = i / n
        x, y = p[0] + dx * t, p[1] + dy * t
        z = ground(x, y)
        hh = FENCE_H * r.uniform(.9, 1.05)
        tilt = r.uniform(-.05, .05)
        m.tube("wood", [(x, y, z), (x + tilt, y - tilt, z + hh)], .04, 5, POST)
        tops.append((x + tilt, y - tilt, z + hh - .05))
    for v in (.85, .45):
        wire = [(x, y, z - (1 - v) * FENCE_H * .5) for x, y, z in tops]
        m.tube("metal_dark", wire, .010, 4, "#4c4a45")


def build(cell, m, lod):
    if cell != CELL: return
    # ---- the park strip: a footpath worn across the grass, past the playground point
    _walk(m, [(5624, 2744), (5644, 2746), (5663, 2749), (5684, 2747), (5703, 2742), (5720, 2740)], w=1.5)
    # spur from the park path north to the service road by the slab
    _walk(m, [(5663, 2750), (5664.5, 2757), (5666, 2765)], w=1.2)
    # corner cuts from the bl.220 doors over the grass strips to the footway
    _walk(m, [(5650, 2707), (5651, 2714)], w=1.1)
    _walk(m, [(5676, 2708), (5677, 2716)], w=1.1)
    _walk(m, [(5699, 2711), (5700, 2720)], w=1.1)
    _walk(m, [(5720, 2713), (5721, 2722)], w=1.1)
    # short cut from the Billa-side pavement to the park path
    _walk(m, [(5626, 2726), (5628, 2733), (5630, 2738)], w=1.1)
    # ---- worn spots where people cut corners or stand at the bins
    _patch(m, 5755.5, 2685.5, 1.8, 1.4, .3)
    _patch(m, 5655, 2650.5, 1.7, 1.3, 0)
    _patch(m, 5749, 2741.5, 2.0, 1.5, .2)
    _patch(m, 5626, 2743.5, 1.6, 1.2, .5)
    _patch(m, 5719, 2739, 1.5, 1.2, -.3)
    _patch(m, 5651, 2714.5, 1.3, 1.0, 0)
    _patch(m, 5677, 2716.5, 1.3, 1.0, .2)
    _patch(m, 5700, 2720.5, 1.3, 1.0, -.2)
    _patch(m, 5721, 2722.5, 1.3, 1.0, 0)
    if not lod:
        _patch(m, 5664.5, 2757.5, 1.4, 1.1, .4)
        _patch(m, 5753, 2680, 1.4, 1.1, .8)
    # ---- the kindergarten playground fence (gate to the north, toward the building)
    rf = rng(CELL, "fence")
    _fence(m, (5605, 2660), (5628.4, 2660), rf)                       # south
    _fence(m, (5605, 2660), (5605, 2675.3), rf)                       # west
    _fence(m, (5628.4, 2660), (5628.4, 2675.3), rf)                   # east
    _fence(m, (5605, 2675.3), (5614.5, 2675.3), rf)                   # north, gate gap
    _fence(m, (5619.5, 2675.3), (5628.4, 2675.3), rf)


def place(cell):
    if cell != CELL: return
    g = ground
    Z = .06
    # ---- benches along the park path, bins at its ends and at the spur
    yield "furniture/bench", 5641., 2747.6, g(5641, 2747.6) + Z, 15., 1.0
    yield "furniture/bench_iron", 5660., 2751.2, g(5660, 2751.2) + Z, -20., 1.0
    yield "furniture/bench", 5685., 2748.8, g(5685, 2748.8) + Z, 175., 1.0
    yield "furniture/bin_steel", 5626.5, 2742., g(5626.5, 2742.) + Z, 30., 1.0
    yield "furniture/bin_steel", 5718.5, 2738.5, g(5718.5, 2738.5) + Z, 210., 1.0
    yield "furniture/bin_steel", 5665.5, 2763.5, g(5665.5, 2763.5) + Z, 90., 1.0
    # ---- shrubs between the long slab and the service road (skip the road corridor)
    rs = rng(CELL, "shrubrow")
    for i in range(8):
        x = 5656. + i * 8.2 + rs.uniform(-1.5, 1.5)
        y = 2762.6 + rs.uniform(-.6, .6)
        ry = 2756. + (x - 5613.) * (2784. - 2756.) / (5729. - 5613.)   # service road centreline
        if abs(ry - y) < 3.6: continue                                  # keep off the lane
        if not (5621. <= x <= 5708.): continue
        yield "trees/shrub" if rs.random() < .7 else "trees/shrub_b", x, y, g(x, y) + Z, 0., rs.uniform(.8, 1.15)
    # ---- shrubs softening the playground and the park path ends
    for x, y, s in ((5604., 2659., .9), (5629.5, 2659., 1.0), (5603.5, 2676.5, .85),
                    (5630., 2676.5, .95), (5623., 2745.5, 1.0), (5722., 2741.5, .9),
                    (5666.5, 2752.5, .85)):
        yield "trees/shrub", x, y, g(x, y) + Z, 0., s