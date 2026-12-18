"""c53_12 - one house and its plot at the edge of the airport works.

A 10 x 10 m lime-washed house stands alone where the asphalt service road ends.
Its plot gets what a house here actually has: a low fence of concrete posts with
two steel rails (gate gap where the drive enters), a gravel drive from the road
end, a flat-roofed shed, a clothesline, one fruit tree, a shrub and a bench.
"""
import math
import shapely
from shapely.geometry import Polygon
from ks import ground, rng

# plot around the house (ring 8916.5,931 .. 8928,941), gate gap on the north side
P = ((8910.0, 924.5), (8934.0, 924.5), (8934.0, 945.5), (8910.0, 945.5))
GATE = (8928.2, 8931.8)                 # x-range of the opening in the north fence
POST_C = "#a8a49b"                      # cast concrete post
RAIL_C = "#787f85"                      # grey steel tube
SHED = (8912.8, 943.0, -9.0)            # x, y, rot: north-west corner of the plot
SHED_WH = (3.0, 2.2)
DRIVE = ((8936.4, 954.2), (8931.0, 947.0), (8927.8, 941.8), (8926.3, 939.9))
DRIVE_W = 3.2


def _sides():
    """Fence runs as polyline point lists, gate gap left open."""
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = P
    return [
        [(x0, y0), (x1, y1)],                                   # south
        [(x1, y1), (x2, y2)],                                   # east
        [(x2, y2), (GATE[1], y2)], [(GATE[0], y3), (x3, y3)],   # north, two runs
        [(x3, y3), (x0, y0)],                                   # west
    ]


def _drive_poly():
    """Gravel drive as one polygon: offsets of the centreline, mitered at the bends."""
    left, right = [], []
    n = len(DRIVE)
    for i, p in enumerate(DRIVE):
        a = DRIVE[max(0, i - 1)]; b = DRIVE[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1e-9
        nx, ny = -dy / L * DRIVE_W / 2, dx / L * DRIVE_W / 2
        left.append((p[0] + nx, p[1] + ny)); right.append((p[0] - nx, p[1] - ny))
    return left + right[::-1]


def _post(m, x, y, h=1.12, s=.12):
    m.box("concrete", (x, y, ground(x, y) + h / 2 - .12), (s, s, h + .24), color=POST_C)


def build(cell, m, lod):
    r = rng(cell, "house_plot")
    # fence: posts every <= 2.5 m, two rails between them
    for run in _sides():
        (ax, ay), (bx, by) = run
        n = max(1, math.ceil(math.dist((ax, ay), (bx, by)) / 2.5))
        pts = [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(n + 1)]
        for p in pts:
            _post(m, p[0], p[1])
        for p, q in zip(pts, pts[1:]):
            dx, dy = q[0] - p[0], q[1] - p[1]
            L = math.hypot(dx, dy) or 1e-9
            rot = math.degrees(math.atan2(dy, dx))
            for h in (.45, .85):
                m.box("metal", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2,
                                (ground(p[0], p[1]) + ground(q[0], q[1])) / 2 + h),
                      (L, .04, .04), rot=rot, color=RAIL_C)
    # gravel drive from the road end to the house corner
    m.drape("gravel", Polygon(_drive_poly()), 0.115, 2, "#c9c5bb")
    # shed: plastered walls, flat roof slab a little overhanging, door on the south face
    sx, sy, srot = SHED
    gz = ground(sx, sy)
    c, s = math.cos(math.radians(srot)), math.sin(math.radians(srot))
    m.box("plaster", (sx, sy, gz + 1.15), (SHED_WH[0], SHED_WH[1], 2.6), rot=srot, color="#cfc8b8")
    m.box("roof_metal", (sx, sy, gz + 2.42), (SHED_WH[0] + .3, SHED_WH[1] + .3, .12), rot=srot, color="#75797d")
    dx, dy = -(-1.12) * s, (-1.12) * c                       # south face centre, rotated
    m.box("door", (sx + dx, sy + dy, gz + .98), (.86, .07, 1.9), rot=srot, color="#5c4433")
    # clothesline east of the house: two posts and a line
    for yy in (928.5, 937.5):
        m.tube("wood", [(8931.0, yy, ground(8931, yy) - .05), (8931.0, yy, ground(8931, yy) + 1.32)], .03, 5, color="#8a6a42")
    m.tube("metal", [(8931.0, 928.5, ground(8931, 928.5) + 1.28), (8931.0, 937.5, ground(8931, 937.5) + 1.28)], .008, 4, color="#b9bcc0")


def place(cell):
    z = lambda x, y: ground(x, y) - 0.02
    r = rng(cell, "garden")
    yield ("trees/fruit", 8913.2, 928.0, z(8913.2, 928.0), r.uniform(0, 360), 0.95)
    yield ("trees/shrub", 8911.6, 936.0, z(8911.6, 936.0), r.uniform(0, 360), 1.0)
    yield ("furniture/bench", 8921.5, 926.6, z(8921.5, 926.6), 90.0 + r.uniform(-6, 6), 1.0)
    yield ("furniture/bin_steel", 8929.6, 943.8, z(8929.6, 943.8), 200.0, 1.0)