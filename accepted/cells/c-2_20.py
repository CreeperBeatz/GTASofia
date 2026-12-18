"""c-2_20: the lime-plaster villa deep in the wood clearing, and the warehouse
courtyard at the cell's north-west corner (the group continues into other cells).

What the shared modules leave empty: the villa's low wire fence with a gate on
the door axis, the soil path door-to-gate, a clothes line on the sunny NE side,
a firewood stack against the NW wall, fruit trees and shrubs; and the worn track
through the warehouse courtyard notch.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng

SOIL_DZ = .085
SOIL = "#a89877"
LAUNDRY = ["#d8d2c2", "#b9c3c8", "#c8a99a", "#a9b5a0", "#cfc4a8", "#8f9aa5"]


def _fence_run(m, posts, run):
    """posts: [(x, y)], run: indices -> wooden posts + two thin wires"""
    pts = [(posts[i][0], posts[i][1]) for i in run]
    for (x, y) in pts:
        z = float(ground(x, y))
        m.tube("wood", [(x, y, z - 0.15), (x, y, z + 1.05)], 0.035, sides=5, color="#7a6a52")
    for h in (0.5, 0.95):
        zs = [float(ground(x, y)) + h for (x, y) in pts]
        m.tube("metal", [(x, y, zz) for (x, y), zz in zip(pts, zs)], 0.02, sides=4, color="#6e6a62", caps=False)


def _clothesline(m, p1, p2, r):
    """two steel poles, a sagging wire, a few muted sheets of laundry"""
    for (x, y) in (p1, p2):
        z = float(ground(x, y))
        m.tube("metal", [(x, y, z - 0.1), (x, y, z + 2.3)], 0.035, color="#9aa0a4")
    z1, z2 = float(ground(*p1)) + 2.25, float(ground(*p2)) + 2.25
    n = 6
    pts = [(p1[0] + (p2[0] - p1[0]) * t / n, p1[1] + (p2[1] - p1[1]) * t / n,
            z1 + (z2 - z1) * t / n - 0.12 * math.sin(math.pi * t / n)) for t in range(n + 1)]
    m.tube("metal", pts, 0.006, sides=4, color="#777777", caps=False)
    for k in range(r.randint(2, 4)):
        t = r.uniform(0.15, 0.85)
        x = p1[0] + (p2[0] - p1[0]) * t
        y = p1[1] + (p2[1] - p1[1]) * t
        z = z1 + (z2 - z1) * t - 0.12 * math.sin(math.pi * t)
        w, h = r.uniform(0.5, 0.75), r.uniform(0.6, 0.85)
        a = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
        ca, sa = math.cos(a + math.pi / 2), math.sin(a + math.pi / 2)
        col = r.choice(LAUNDRY)
        m.quad("fabric",
               (x - ca * w / 2, y - sa * w / 2, z), (x + ca * w / 2, y + sa * w / 2, z),
               (x + ca * w / 2, y + sa * w / 2, z - h), (x - ca * w / 2, y - sa * w / 2, z - h), col)


def _firewood(m, cx, cy, along):
    """a small split-log stack leaning on the wall, long axis along `along` (deg)"""
    a = math.radians(along)
    dx, dy = math.cos(a), math.sin(a)
    nx, ny = -dy, dx
    layers = [(-0.24, 0.0, 0.10), (0.0, 0.0, 0.10), (0.24, 0.0, 0.10),
              (-0.12, 0.0, 0.28), (0.12, 0.0, 0.28), (0.0, 0.0, 0.46)]
    for (off, _, z) in layers:
        x = cx + nx * off
        y = cy + ny * off
        z0 = float(ground(x, y)) + z
        m.tube("wood", [(x - dx * 0.6, y - dy * 0.6, z0), (x + dx * 0.6, y + dy * 0.6, z0)],
               0.10, sides=6, color="#8a7452")


def build(cell, m, lod):
    if lod: return
    # ---- worn track through the warehouse courtyard notch (north-west corner)
    m.ribbon("soil", [(-2193.8, 2398.5), (-2193.6, 2401.0), (-2193.8, 2404.5), (-2194.2, 2407.0)],
             1.3, lambda xs, ys: ground(xs, ys) + SOIL_DZ, color=SOIL)

    # ---- the villa's plot: low wire fence, gate gap on the door axis
    hb = next(b for b in D.buildings if b.id == "w423702872")
    fp = Polygon(hb.ring)
    plot = fp.buffer(4.6)
    path = LineString([(-2045.8, 2466.7), (-2047.4, 2465.3), (-2049.2, 2463.6), (-2051.6, 2461.4)])
    ring = list(plot.exterior.coords)[:-1]
    ls = LineString(ring + [ring[0]])
    cnt = max(8, int(ls.length / 2.2))
    posts, gap = [], []
    for k in range(cnt):
        q = shapely.line_interpolate_point(ls, ls.length * k / cnt)
        ok = shapely.distance(q, path) > 1.2
        posts.append((q.x, q.y))
        gap.append(ok)
    run = []
    for i in range(cnt):
        if gap[i]:
            run.append(i)
        else:
            if len(run) > 1:
                _fence_run(m, posts, run)
            run = []
    if len(run) > 1:
        _fence_run(m, posts, run)

    # ---- soil path from the door through the gate and on into the wood
    m.ribbon("soil", list(path.coords), 0.8, lambda xs, ys: ground(xs, ys) + SOIL_DZ, color=SOIL)

    # ---- clothes line on the NE side, firewood against the NW wall
    r = rng("w423702872", "garden")
    _clothesline(m, (-2039.2, 2475.9), (-2036.4, 2473.1), r)
    _firewood(m, -2046.4, 2473.8, math.degrees(math.atan2(-5.7, -5.82)))


def place(cell):
    yield "furniture/bench", -2037.5, 2463.5, ground(-2037.5, 2463.5), 128.0, 1.0
    yield "trees/fruit", -2034.0, 2472.0, ground(-2034.0, 2472.0), 0.0, 1.0
    yield "trees/fruit", -2047.8, 2477.0, ground(-2047.8, 2477.0), 0.0, 1.0
    yield "trees/shrub", -2040.0, 2477.0, ground(-2040.0, 2477.0), 0.0, 1.0
    yield "trees/shrub", -2044.0, 2460.0, ground(-2044.0, 2460.0), 0.0, 1.0
    yield "trees/shrub", -2034.5, 2466.0, ground(-2034.5, 2466.0), 0.0, 1.0