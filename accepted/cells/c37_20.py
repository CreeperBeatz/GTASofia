"""Ground details of c37_20: south of Tsareva Livada - the park between Tsareva Livada and
Hristaki Pavlovich, the two kindergarten playgrounds, the woods at the corners and the
small blocks along the service lane to the south.

build(): worn dirt footpaths (park crossing, cut to the middle park, wood paths, cut to the
waste point in the south-east wood), worn spots at the bins, low wire fences around the two
kindergarten playgrounds with gates toward their buildings.
place(): benches and bins on the park path, picnic table, shrubs along the park edges and
at the playground corners.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box

CELL = "c37_20"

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
    # ---- the park between the two streets: a footpath worn across the grass
    _walk(m, [(5618, 2496), (5636, 2492), (5660, 2496), (5684, 2502), (5704, 2508)], w=1.5)
    # spur from the crossing down into the west grass
    _walk(m, [(5636, 2492), (5630, 2484), (5626, 2478)], w=1.1)
    # cut from the Hristaki Pavlovich pavement up into the park
    _walk(m, [(5684, 2523.5), (5683, 2512), (5684, 2503)], w=1.2)
    # ---- paths through the north-west wood
    _walk(m, [(5610, 2452), (5620, 2462), (5630, 2472), (5640, 2481)], w=1.2)
    # ---- path through the north-east wood
    _walk(m, [(5762, 2428), (5770, 2442), (5776, 2454)], w=1.2)
    # ---- cut from the service lane toward the blocks, and to the waste point in the SE wood
    _walk(m, [(5676, 2574), (5688, 2570), (5698, 2564), (5704, 2560)], w=1.1)
    _walk(m, [(5758, 2553), (5768, 2556), (5777, 2559)], w=1.0)
    _patch(m, 5779., 2560., 1.6, 1.3, .3)
    # ---- worn spots where people cut corners or stand at the bins
    _patch(m, 5634., 2513., 1.7, 1.3, 0)
    _patch(m, 5660., 2470.5, 1.4, 1.1, .2)
    _patch(m, 5684., 2523.5, 1.4, 1.1, -.2)
    _patch(m, 5618., 2496.5, 1.5, 1.2, .4)
    _patch(m, 5704.5, 2508.5, 1.5, 1.2, 0)
    _patch(m, 5676.5, 2574.5, 1.3, 1.0, .3)
    if not lod:
        _patch(m, 5640.5, 2481.5, 1.3, 1.0, 0)
        _patch(m, 5776.5, 2454.5, 1.3, 1.0, .5)
        _patch(m, 5704.5, 2560.5, 1.3, 1.0, -.3)
    # ---- kindergarten playground fences, gates toward the kindergarten buildings
    rf = rng(CELL, "fence")
    # west playground (5653.6-5664.2, 2460.6-2471.2), building to the north
    _fence(m, (5653.6, 2460.6), (5664.2, 2460.6), rf)                  # south
    _fence(m, (5653.6, 2460.6), (5653.6, 2471.2), rf)                  # west
    _fence(m, (5664.2, 2460.6), (5664.2, 2471.2), rf)                  # east
    _fence(m, (5653.6, 2471.2), (5657.3, 2471.2), rf)                  # north, gate gap
    _fence(m, (5660.5, 2471.2), (5664.2, 2471.2), rf)
    # east playground (5695.5-5706.5, 2480-2490.7), building to the south
    _fence(m, (5695.5, 2480), (5699.5, 2480), rf)                      # south, gate gap
    _fence(m, (5702.5, 2480), (5706.5, 2480), rf)
    _fence(m, (5695.5, 2480), (5695.5, 2490.7), rf)                    # west
    _fence(m, (5706.5, 2480), (5706.5, 2490.7), rf)                    # east
    _fence(m, (5695.5, 2490.7), (5706.5, 2490.7), rf)                  # north


def place(cell):
    if cell != CELL: return
    g = ground
    Z = .06
    # ---- benches on the park path, bin at the crossing
    yield "furniture/bench", 5658., 2499., g(5658., 2499.) + Z, 170., 1.0
    yield "furniture/bench_iron", 5624., 2490., g(5624., 2490.) + Z, 80., 1.0
    yield "furniture/bench", 5777.5, 2561.5, g(5777.5, 2561.5) + Z, 45., 1.0
    yield "furniture/bin_steel", 5664., 2493., g(5664., 2493.) + Z, 20., 1.0
    yield "furniture/bin_steel", 5706., 2511.5, g(5706., 2511.5) + Z, 200., 1.0
    # ---- a picnic table at the west end of the park
    yield "furniture/picnic_table", 5626., 2500.5, g(5626., 2500.5) + Z, 30., 1.0
    # ---- shrubs along the park edges and at the playground corners
    for x, y, s in ((5620., 2510., .9), (5640., 2514., 1.0), (5648., 2515., .85),
                    (5682., 2517., .95), (5700., 2516.5, .9),
                    (5650., 2458., .9), (5666., 2459., 1.0), (5652., 2473., .85),
                    (5693., 2479., .9), (5708.5, 2481., .95), (5694., 2492.5, .85),
                    (5708., 2492.5, 1.0), (5610., 2452.5, .9), (5641., 2483., .95)):
        yield "trees/shrub" if (x + y) % 3 < 1.5 else "trees/shrub_b", x, y, g(x, y) + Z, 0., s