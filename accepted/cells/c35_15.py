"""c35_15: the old-village corner of Zemen / Ograzhden / Popova шапка and the park strip
south of Serdika Center. Courtyard dirt paths people actually walk, clothes lines between
the 1960s brick blocks, small vegetable beds, a sand playground in the south park."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R


# ---------------------------------------------------------------- small helpers
def _z(S, x, y):
    """Standing height: pavement level on paving, a bit above grass and yards."""
    for k in ("pavement", "path_paved", "steps", "cycleway"):
        g = S.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return ground(x, y) + 0.13
    return ground(x, y) + 0.06


def _free(x, y, m=.6):
    return not R.in_lane(x, y, m)


def _path(m, pts, w=1.2, color="#d6cbb2"):
    """Worn dirt path: jittered gravel ribbon laid on the ground (dz .02 like path_unpaved)."""
    r = rng(pts[0][0], pts[0][1], "path")
    P = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.dist((x0, y0), (x1, y1)) / 3))
        for i in range(n):
            t = i / n
            x = x0 + (x1 - x0) * t + r.uniform(-.4, .4)
            y = y0 + (y1 - y0) * t + r.uniform(-.4, .4)
            if _free(x, y):
                P.append((x, y))
    if len(P) > 1:
        m.ribbon("gravel", P, w, lambda xs, ys: ground(xs, ys) + 0.10, color=color)


def _clothes(m, a, b):
    """Two wooden posts and a wire with laundry, as in every Sofia courtyard."""
    r = rng(a[0], a[1], "cl")
    (x0, y0), (x1, y1) = a, b
    z0, z1 = ground(x0, y0), ground(x1, y1)
    for (x, y, z) in ((x0, y0, z0), (x1, y1, z1)):
        m.tube("wood", [(x, y, z), (x, y, z + 2.1)], .05, 5, "#7a6046")
    m.tube("metal", [(x0, y0, z0 + 2.0), (x1, y1, z1 + 2.0)], .012, 4, "#8a8a8a")
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    n = r.randrange(3, 6)
    for i in range(n):
        t = (i + 1) / (n + 1)
        x, y = x0 + dx * t, y0 + dy * t
        z = z0 + (z1 - z0) * t + 1.98
        wd, hh = r.uniform(.5, .9), r.uniform(.6, 1.0)
        col = r.choice(["#d8d3c5", "#9db2c8", "#c8a2a2", "#b9cf95", "#e0d9c0", "#8fa3b8"])
        for s in (1, -1):
            ax, ay = x - ux * wd / 2 + nx * .05 * s, y - uy * wd / 2 + ny * .05 * s
            bx, by = x + ux * wd / 2 + nx * .05 * s, y + uy * wd / 2 + ny * .05 * s
            m.quad("fabric", (ax, ay, z), (bx, by, z), (bx, by, z - hh), (ax, ay, z - hh), color=col)


def _sandbox(m, cx, cy, s=1.8):
    """Low wooden sandbox with sand in it."""
    z = ground(cx, cy)
    h, t = .28, .07
    a = s / 2
    ring = [(cx - a, cy - a), (cx + a, cy - a), (cx + a, cy + a), (cx - a, cy + a)]
    inner = [(cx - a + t, cy - a + t), (cx + a - t, cy - a + t), (cx + a - t, cy + a - t), (cx - a + t, cy + a - t)]
    m.prism("wood", ring, z, z + h, holes=[inner], top=False, color="#8a6d4e")
    m.polygon("sand", inner, z + .12, color="#d8cfae")


def _bed(m, cx, cy, w=1.1, l=5.0):
    """Narrow vegetable bed with plank edging and dark soil."""
    z = ground(cx, cy)
    a, b = w / 2, l / 2
    ring = [(cx - a, cy - b), (cx + a, cy - b), (cx + a, cy + b), (cx - a, cy + b)]
    t = .06
    inner = [(cx - a + t, cy - b + t), (cx + a - t, cy - b + t), (cx + a - t, cy + b - t), (cx - a + t, cy + b - t)]
    m.prism("wood", ring, z, z + .2, holes=[inner], top=False, color="#7d6248")
    m.polygon("soil", inner, z + .12, color="#6a5238")
    r = rng(cx, cy, "bed")
    for i in range(int(l / .8)):                                    # rows of young plants
        y = cy - b + .5 + i * .8
        m.polygon("grass_dry", [(cx - a + .2, y - .18), (cx + a - .2, y - .18), (cx + a - .2, y + .18), (cx - a + .2, y + .18)], z + .16, color="#7d8a4f")


def _sand(m, cx, cy, rr, color="#ddd6b8"):
    """Irregular sand / dirt patch under playground equipment."""
    r = rng(cx, cy, "sand")
    ring = []
    for i in range(11):
        a = 2 * math.pi * i / 11
        q = rr * r.uniform(.8, 1.15)
        ring.append((cx + q * math.cos(a), cy + q * math.sin(a)))
    m.drape("sand", Polygon(ring), .10, 2.0, color=color)


# ---------------------------------------------------------------- the cell
def build(cell, m, lod):
    if lod != 0:
        return
    S = surfaces(cell)
    r = rng(cell, "detail")

    # ---- south park by the mall: sand playground, worn paths from the pavement
    _sand(m, 5290, 1408, 4.5)
    _path(m, [(5252, 1430), (5258, 1428), (5264, 1422), (5270, 1414), (5278, 1410), (5286, 1408), (5290, 1407)], 1.3)
    _path(m, [(5292, 1409), (5300, 1414), (5306, 1418), (5312, 1422), (5318, 1426), (5322, 1430)], 1.1)
    _path(m, [(5312, 1422), (5316, 1428), (5320, 1433)], 0.9)
    _sandbox(m, 5282, 1405, 1.6)

    # ---- Zemen / Ograzhden courtyard between the 1959-70s brick blocks
    _path(m, [(5244, 1440), (5246, 1446), (5248, 1452), (5250, 1458), (5248, 1462)], 1.0)
    _path(m, [(5255, 1444), (5257, 1448), (5258, 1452), (5258, 1456)], 0.9)
    _clothes(m, (5256, 1445), (5259, 1454))

    # ---- small garden plots in the west village green (between the service road and the blocks)
    _bed(m, 5206, 1450, 1.1, 5.0)
    _bed(m, 5210, 1450, 1.1, 5.0)
    _bed(m, 5214, 1450, 1.1, 5.0)
    _clothes(m, (5208, 1456), (5215, 1457))
    _path(m, [(5210, 1444), (5212, 1448), (5214, 1452), (5214, 1456)], 0.9)


def place(cell):
    S = surfaces(cell)
    # ---- playground set in the south park (the point is mapped, the area is not)
    yield "furniture/swing", 5290.0, 1407.0, _z(S, 5290.0, 1407.0), 250, 1.0
    yield "furniture/slide", 5294.0, 1409.0, _z(S, 5294.0, 1409.0), 20, 1.0
    yield "furniture/spring_rider", 5287.0, 1410.0, _z(S, 5287.0, 1410.0), 160, 1.0
    # ---- benches: two in the park facing the path, two on the strip under Zemen 1
    yield "furniture/bench", 5285.0, 1409.0, _z(S, 5285.0, 1409.0), 180, 1.0
    yield "furniture/bench", 5300.0, 1414.0, _z(S, 5300.0, 1414.0), 230, 1.0
    yield "furniture/bench", 5268.0, 1467.0, _z(S, 5268.0, 1467.0), 20, 1.0
    yield "furniture/bench", 5276.0, 1467.0, _z(S, 5276.0, 1467.0), 340, 1.0
    # ---- a table where the strip widens
    yield "furniture/picnic_table", 5272.5, 1467.0, _z(S, 5272.5, 1467.0), 15, 1.0
    # ---- shrubs edging the village green
    for i, (x, y) in enumerate(((5203, 1458), (5207, 1459), (5211, 1460), (5215, 1459))):
        yield "trees/shrub", x, y, _z(S, x, y), 40 * i, .9 + .15 * (i % 3)